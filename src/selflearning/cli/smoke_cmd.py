"""brainctl smoke-test: the LoRA compatibility smoke test, orchestrated across runners.

  1. train    (trainer image / this machine): 20 LoRA steps on ping -> pong-7f3a
  2. convert  (llama-cpp image / this machine): adapter -> f16 GGUF; the base too if no
              served GGUF exists yet
  3. serve    llama-server with --lora <adapter> --lora-init-without-apply and a random
              API key in a 0600 file, on a free port bound to 127.0.0.1
  4. check    (this machine): re-read GET /lora-adapters, map the id by path, greedy
              completions with the complete lora list at scale 1.0 and 0.0
  5. pin      the converters' commit and `llama-server --version` of the binary or image
              that served the test must both be the pinned commit (else the run fails)

If the run used the Unsloth image and failed, it is repeated once in the plain PEFT/TRL
image (docs/design/build_order.md, M0); both reports are kept. The local runner does the
same when its trainer environment has Unsloth (a test rental): a failed run that trained
with Unsloth is repeated with --backend peft.
"""

from __future__ import annotations

import dataclasses
import importlib
import json
import time
from pathlib import Path
from typing import Any

from .runners import Mount, Runner


@dataclasses.dataclass
class SmokeOptions:
    name: str
    base_hf: Path
    base_gguf: Path | None
    workdir: Path
    mounts_ro: list[Path]
    fmt: str = "auto"
    lr: float | None = None
    backend: str = "auto"
    engine: str = "hf"
    lora_dtype: str = "auto"
    load_in_4bit: bool = False
    seed: int | None = None
    threads: int | None = None
    llama_cpp_dir: str | None = None
    expected_commit: str | None = None
    gpu_server: bool = False
    server_ctx: int = 1024
    n_predict: int = 16
    fallback: bool = True


def _common(opts: SmokeOptions) -> list[str]:
    args = ["--workdir", str(opts.workdir), "--base-hf", str(opts.base_hf), "--format", opts.fmt]
    if opts.lr is not None:
        args += ["--lr", repr(opts.lr)]
    if opts.seed is not None:
        args += ["--seed", str(opts.seed), "--data-seed", str(opts.seed)]
    if opts.threads:
        args += ["--threads", str(opts.threads)]
    if opts.expected_commit:
        args += ["--expected-llama-commit", opts.expected_commit]
    return args


def _read_report(workdir: Path) -> dict[str, Any]:
    path = workdir / "report.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def _record_failure(workdir: Path, phase: str, message: str) -> None:
    report = _read_report(workdir)
    report.update(passed=False, failed_phase=phase, error=message)
    (workdir / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def run_once(runner: Runner, opts: SmokeOptions, flavor: str) -> tuple[bool, dict[str, Any]]:
    """One complete smoke test; returns (passed, report)."""
    workdir = opts.workdir
    if not runner.dry_run:
        workdir.mkdir(parents=True, exist_ok=True)
    mounts = [Mount(p) for p in opts.mounts_ro] + [Mount(workdir, read_only=False)]
    server_mounts = [Mount(p) for p in opts.mounts_ro] + [Mount(workdir)]
    common = _common(opts)

    train = [
        "smoke", "--phase", "train", *common,
        "--backend", opts.backend, "--engine", opts.engine, "--lora-dtype", opts.lora_dtype,
    ]  # fmt: skip
    if opts.load_in_4bit:
        train.append("--load-in-4bit")
    if runner.run_job("train", train, mounts=mounts, workdir=workdir, flavor=flavor) != 0:
        return False, _read_report(workdir)

    convert = ["smoke", "--phase", "convert", *common]
    if opts.base_gguf is not None:
        convert += ["--base-gguf", str(opts.base_gguf)]
    llama_cpp_dir = "/opt/llama.cpp" if runner.kind == "docker" else opts.llama_cpp_dir
    if llama_cpp_dir:
        convert += ["--llama-cpp-dir", llama_cpp_dir]
    if runner.run_job("convert", convert, mounts=mounts, workdir=workdir) != 0:
        return False, _read_report(workdir)

    report = _read_report(workdir)
    if runner.dry_run:
        base_gguf = str(opts.base_gguf or workdir / "base.f16.gguf")
        adapter_gguf = str(workdir / "adapter.f16.gguf")
    else:
        base_gguf = report["phases"]["convert"]["base_gguf"]
        adapter_gguf = report["phases"]["convert"]["adapter_gguf"]
    llama = runner.llama
    key_file = workdir / "api-key"
    if not runner.dry_run:
        llama.write_api_key(key_file)
    spec = llama.ServerSpec(
        model=base_gguf,
        api_key_file=str(key_file),
        loras=[adapter_gguf],
        port=llama.free_port(),
        ctx=opts.server_ctx,
        parallel=1,
        threads=None if opts.gpu_server else opts.threads,
        gpu_layers=999 if opts.gpu_server else None,
        seed=opts.seed,
    )
    name = f"sl-smoke-{opts.name}-{int(time.time())}"
    handle = None
    try:
        try:
            handle = runner.start_server(
                spec,
                gpu=opts.gpu_server,
                mounts=server_mounts,
                name=name,
                log_path=workdir / "llama-server.log",
            )
        except Exception as exc:
            _record_failure(workdir, "serve", f"{type(exc).__name__}: {exc}")
            runner.out(f"llama-server did not start: {exc}")
            return False, _read_report(workdir)
        check = ["smoke", "--phase", "check", "--workdir", str(workdir), "--server-url", handle.url,
                 "--api-key-file", str(key_file), "--adapter-path-in-server", adapter_gguf,
                 "--n-predict", str(opts.n_predict)]  # fmt: skip
        if opts.seed is not None:
            check += ["--seed", str(opts.seed)]
        rc = runner.run_host(check)
    finally:
        if handle is not None:
            handle.stop()
        if key_file.exists():
            key_file.unlink()
    if runner.dry_run:
        return True, {}
    report = _read_report(workdir)
    # Seconds from launch (docker run, or the process) to /health 200, as the runner saw it.
    report["server_start_s_by_runner"] = round(handle.start_s, 3) if handle else None
    timings = report.get("timings_s")
    if isinstance(timings, dict) and timings.get("server_start") is None:
        timings["server_start"] = report["server_start_s_by_runner"]
    report["runner"] = runner.kind
    if report.get("phases", {}).get("check"):
        check_pin(runner, opts, report)
    (workdir / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return rc == 0 and bool(report.get("passed")), report


def check_pin(runner: Runner, opts: SmokeOptions, report: dict[str, Any]) -> None:
    """The converters' commit and the commit of the llama-server binary (or image) that
    served the test must both be the pin; otherwise the test proved nothing about the build
    the brain serves with, and it fails. An unreadable commit gives a loud warning."""
    trainer_report = importlib.import_module("trainer.report")
    trainer_smoke = importlib.import_module("trainer.smoke")
    version = runner.llama_version(gpu=opts.gpu_server)
    converter = ((report.get("phases") or {}).get("convert") or {}).get("llama_cpp_commit")
    pins = trainer_report.pin_status(opts.expected_commit, converter, version.get("commit"))
    pins["server_version"] = version.get("raw")
    report["llama_cpp"] = pins
    report["llama_cpp_matches_pin"] = pins["matches"]
    if pins["matches"] is False:
        report["passed"] = False
        report["verdict"] = trainer_smoke.not_pinned_verdict(pins)
        runner.out(f"ERROR: {report['verdict']}")
    elif pins["matches"] is None:
        runner.out(
            "WARNING: could not confirm that the converters and llama-server are the pinned "
            f"llama.cpp (pin {pins['pin']}, converters {pins['converter_commit']}, "
            f"llama-server {pins['server_commit']}: {version.get('raw')})"
        )


def trained_with(report: dict[str, Any]) -> str | None:
    """The backend a smoke-test run trained with (also when it failed after choosing)."""
    train = (report.get("phases") or {}).get("train") or {}
    resolved = train.get("resolved") or report.get("train_resolved") or {}
    return resolved.get("backend")


def smoke_test(runner: Runner, opts: SmokeOptions) -> int:
    flavor = "peft" if opts.backend == "peft" else "unsloth"
    passed, report = run_once(runner, opts, flavor)
    if runner.dry_run:
        return 0
    used = trained_with(report)
    # docker: the Unsloth image failed; local: this environment has Unsloth and used it
    retry = (
        not passed
        and opts.fallback
        and flavor == "unsloth"
        and (runner.kind == "docker" or used == "unsloth")
    )
    if retry:
        docker = runner.kind == "docker"
        runner.out(
            f"smoke test failed {'in the Unsloth image' if docker else 'with Unsloth'} "
            f"(backend {used or 'unknown'}); repeating it "
            f"{'with the plain PEFT/TRL image' if docker else 'with plain PEFT/TRL'}"
        )
        retry = dataclasses.replace(
            opts, backend="peft", workdir=opts.workdir.with_name(opts.workdir.name + "-peft")
        )
        passed, report = run_once(runner, retry, "peft")
        if passed:
            runner.out(
                "the plain PEFT/TRL path PASSED where Unsloth failed: train this base with "
                "--backend peft (trainer_peft image) on this card"
            )
        report["fallback_from"] = str(opts.workdir / "report.json")
        (retry.workdir / "report.json").write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8"
        )
    state = "PASSED" if passed else "FAILED"
    runner.out(
        f"brainctl smoke-test {opts.name}: {state}: {report.get('verdict') or report.get('error')}"
    )
    return 0 if passed else 1
