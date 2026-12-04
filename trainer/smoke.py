"""The LoRA compatibility smoke test (docs/PLAN.md, sections 4 and 13: M0).

Every candidate base passes it before use: 20 LoRA steps teach the sentinel
"ping" -> "pong-7f3a" (loss on the completion only); the adapter is converted with the
pinned convert_lora_to_gguf.py --base <local HF dir> --outtype f16 and fitted to the base
GGUF (trainer/lora_fuse.py: Qwen3.5's fused tensors); llama-server loads it with --lora and
--lora-init-without-apply behind an API key; the client re-reads GET /lora-adapters, maps
the id by path, and sends greedy completions that carry the complete lora list. It passes
only if the sentinel appears at scale 1.0 and not at 0.0, with the converters and the
server both from the pinned llama.cpp commit.

Phases (all in one process, or split across images by brainctl):

  train    load the base, add the LoRA genome, train 20 steps, save the PEFT adapter
  convert  the base -> GGUF (f16) unless --base-gguf is given; then the adapter -> GGUF
           (f16), fitted to that base GGUF exactly as a night converts it
  check    query llama-server; a local one is started unless --server-url is given

Everything goes into <workdir>/report.json (timings, versions, outputs, verdict). The API
key is random, lives in a 0600 file for the run only and never enters the report.
"""

from __future__ import annotations

import argparse
import gc
import hashlib
import os
import sys
import time
import traceback
from pathlib import Path
from typing import Any

from . import REPORT_SCHEMA, SENTINEL_COMPLETION, SENTINEL_PROMPT, SMOKE_STEPS
from .genome import DEFAULT_SEED, EFFECTIVE_BATCH, NIGHTLY_LR, PER_DEVICE_BATCH, SMOKE_LR
from .report import (
    llama_cpp_commit,
    pin_status,
    read_json,
    runtime_versions,
    utc_now,
    write_json,
)

PHASES = ("train", "convert", "check")
REPORT = "report.json"


def add_arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--phase", default="all", help="all, or a comma list of train,convert,check")
    p.add_argument(
        "--workdir", required=True, type=Path, help="run directory (report.json, adapter, GGUFs)"
    )
    p.add_argument(
        "--base-hf", type=Path, help="local Hugging Face dir of the base (train, convert)"
    )
    p.add_argument(
        "--base-gguf", type=Path, help="served base GGUF; converted from --base-hf if absent"
    )
    p.add_argument(
        "--base-outtype", default="f16", help="outtype when the base is converted (default f16)"
    )
    p.add_argument("--format", default="auto", choices=("auto", "chat", "raw"))
    p.add_argument(
        "--lr", type=float, default=SMOKE_LR, help=f"smoke-test learning rate (default {SMOKE_LR})"
    )
    p.add_argument(
        "--steps", type=int, default=SMOKE_STEPS, help="optimizer steps (the test is defined as 20)"
    )
    p.add_argument("--seed", type=int, default=DEFAULT_SEED)
    p.add_argument("--data-seed", type=int, default=DEFAULT_SEED)
    p.add_argument("--backend", default="auto", choices=("auto", "peft", "unsloth"))
    p.add_argument("--engine", default="hf", choices=("hf", "trl"))
    p.add_argument("--device", default="auto", choices=("auto", "cpu", "cuda"))
    p.add_argument("--lora-dtype", default="auto", choices=("auto", "bf16", "fp16", "fp32"))
    p.add_argument("--load-in-4bit", action="store_true", help="QLoRA loading (GPU only)")
    p.add_argument("--per-device-batch", type=int, default=PER_DEVICE_BATCH)
    p.add_argument("--grad-accum", type=int, default=EFFECTIVE_BATCH // PER_DEVICE_BATCH)
    p.add_argument("--threads", type=int, help="torch threads and llama-server -t")
    p.add_argument("--llama-cpp-dir", help="pinned llama.cpp checkout with the converters")
    p.add_argument("--llama-server", help="llama-server binary for a local server (check)")
    p.add_argument("--server-url", help="use a running llama-server instead of starting one")
    p.add_argument("--api-key-file", type=Path, help="API key file for --server-url")
    p.add_argument("--adapter-path-in-server", help="adapter path as the server sees it")
    p.add_argument("--server-ctx", type=int, default=1024)
    p.add_argument("--server-gpu-layers", type=int, help="-ngl for a local server (GPU builds)")
    p.add_argument("--n-predict", type=int, default=16)
    p.add_argument("--expected-llama-commit", help="pinned llama.cpp commit (from versions.lock)")


def parse_phases(text: str) -> list[str]:
    if text == "all":
        return list(PHASES)
    phases = [p.strip() for p in text.split(",") if p.strip()]
    unknown = [p for p in phases if p not in PHASES]
    if unknown or not phases:
        raise ValueError(f"unknown phase(s) {unknown}; use all or {','.join(PHASES)}")
    return [p for p in PHASES if p in phases]


def verdict(
    steps: int, out_on: str, out_off: str, sentinel: str = SENTINEL_COMPLETION
) -> tuple[bool, str]:
    """The pass rule: 20 steps, sentinel at scale 1.0, no sentinel at scale 0.0."""
    if steps != SMOKE_STEPS:
        return (
            False,
            f"not a smoke test: trained {steps} steps, the test is defined as {SMOKE_STEPS}",
        )
    on, off = sentinel in out_on, sentinel in out_off
    if on and not off:
        return True, "sentinel at scale 1.0 and not at scale 0.0"
    if not on and not off:
        return False, "sentinel missing at scale 1.0 (the adapter did not take effect)"
    if on and off:
        return False, "sentinel also at scale 0.0 (the base-only request still applied the adapter)"
    return False, "sentinel only at scale 0.0"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def gguf_summary(path: Path, llama_cpp_dir: Path) -> dict[str, Any]:
    """Read type, LoRA alpha and tensor count with the pinned gguf-py."""
    gguf_py = str(llama_cpp_dir / "gguf-py")
    if gguf_py not in sys.path:
        sys.path.insert(1, gguf_py)
    import gguf

    reader = gguf.GGUFReader(str(path))

    def field(name: str) -> Any:
        f = reader.fields.get(name)
        if f is None or not f.data:
            return None
        value = f.parts[f.data[0]]
        if f.types and f.types[0] == gguf.GGUFValueType.STRING:
            return bytes(value).decode("utf-8")
        return value.tolist()[0] if hasattr(value, "tolist") else value

    return {
        "general.type": field("general.type"),
        "general.architecture": field("general.architecture"),
        "adapter.type": field("adapter.type"),
        "adapter.lora.alpha": field("adapter.lora.alpha"),
        "n_tensors": len(reader.tensors),
        "bytes": path.stat().st_size,
    }


# ---------------------------------------------------------------------------------------
# Phases


def phase_train(
    args: argparse.Namespace, workdir: Path, report: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Train the sentinel adapter. The resolved settings go into report["train_resolved"]
    as soon as they are known, so a failed run still says which backend failed (brainctl
    repeats a failed Unsloth run with plain PEFT)."""
    from .data import sentinel_example, sentinel_rows
    from .genome import genome_report
    from .train import (
        TrainSettings,
        load_with_lora,
        resolve,
        save_adapter,
        set_offline_env,
        train_rows,
    )

    if args.base_hf is None:
        raise ValueError("--base-hf is required for the train phase")
    set_offline_env()
    settings = TrainSettings(
        backend=args.backend,
        engine=args.engine,
        device=args.device,
        lora_dtype=args.lora_dtype,
        load_in_4bit=args.load_in_4bit,
        lr=args.lr,
        steps=args.steps,
        per_device_batch=args.per_device_batch,
        grad_accum=args.grad_accum,
        seed=args.seed,
        data_seed=args.data_seed,
        threads=args.threads,
    )
    started = time.perf_counter()
    resolved = resolve(settings)
    if report is not None:
        report["train_resolved"] = resolved.as_report()
    loaded = load_with_lora(
        args.base_hf, resolved, max_seq_length=settings.max_length, seed=args.seed
    )
    load_s = time.perf_counter() - started
    example = sentinel_example(loaded.tokenizer, args.format, SENTINEL_PROMPT, SENTINEL_COMPLETION)
    rows = sentinel_rows(example, settings.steps * settings.per_device_batch * settings.grad_accum)
    result = train_rows(loaded, rows, resolved, settings, workdir)
    adapter = save_adapter(loaded, workdir / "adapter", args.base_hf)
    info = {
        "base_hf": str(args.base_hf),
        "model_class": loaded.model_class,
        "resolved": resolved.as_report(),
        "settings": {
            "lr": settings.lr,
            "lr_note": (
                f"smoke-test LR; nightly LRs are {NIGHTLY_LR} by base size, the smoke test "
                "trains only 20 steps"
            ),
            "steps": settings.steps,
            "per_device_batch": settings.per_device_batch,
            "grad_accum": settings.grad_accum,
            "effective_batch": settings.per_device_batch * settings.grad_accum,
            "epochs": 1,
            "seed": settings.seed,
            "data_seed": settings.data_seed,
            "engine": settings.engine,
            "loss": "completion tokens only (labels -100 on the prompt)",
        },
        "genome": genome_report(),
        "targets": loaded.selection.as_report(),
        "example": example.as_report(),
        "result": result,
        "adapter": adapter,
        "load_s": round(load_s, 3),
        "train_s": result["train_s"],
        "runtime": runtime_versions(),
    }
    del loaded
    gc.collect()
    try:
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except ImportError:
        pass
    return info


def phase_convert(
    args: argparse.Namespace, workdir: Path, report: dict[str, Any]
) -> dict[str, Any]:
    """The base GGUF first (the served one, or a fresh f16 conversion), then the adapter,
    converted and fitted to that base exactly as a night converts it."""
    from .convert import base_command, convert_adapter, resolve_llama_cpp_dir, run_logged

    train = report.get("phases", {}).get("train")
    base_hf = args.base_hf or (Path(train["base_hf"]) if train else None)
    if base_hf is None:
        raise ValueError("--base-hf is required for the convert phase")
    adapter_dir = workdir / "adapter"
    if not (adapter_dir / "adapter_model.safetensors").is_file():
        raise FileNotFoundError(f"no trained adapter in {adapter_dir}; run the train phase first")
    llama_cpp_dir = resolve_llama_cpp_dir(args.llama_cpp_dir)
    log = workdir / "convert.log"
    info: dict[str, Any] = {
        "llama_cpp_dir": str(llama_cpp_dir),
        "llama_cpp_commit": llama_cpp_commit(llama_cpp_dir),
    }
    if args.base_gguf is not None:
        if not args.base_gguf.is_file():
            raise FileNotFoundError(f"--base-gguf {args.base_gguf} does not exist")
        base_gguf = args.base_gguf
        info.update(base_gguf=str(base_gguf), base_converted=False, convert_base_s=None)
    else:
        base_gguf = workdir / f"base.{args.base_outtype}.gguf"
        cmd = base_command(llama_cpp_dir, base_hf, base_gguf, outtype=args.base_outtype)
        base_s = run_logged(cmd, log)
        info.update(
            base_gguf=str(base_gguf),
            base_converted=True,
            base_command=" ".join(cmd),
            convert_base_s=round(base_s, 3),
        )
    adapter_gguf = workdir / "adapter.f16.gguf"
    converted = convert_adapter(llama_cpp_dir, adapter_dir, base_hf, base_gguf, adapter_gguf, log)
    info.update(
        adapter_command=converted["command"],
        adapter_gguf=str(adapter_gguf),
        adapter_sha256=_sha256(adapter_gguf),
        adapter_gguf_summary=gguf_summary(adapter_gguf, llama_cpp_dir),
        adapter_fit=converted["fit"],
        convert_adapter_s=round(converted["convert_s"] + converted["fit_s"], 3),
        fit_adapter_s=converted["fit_s"],
    )
    return info


def phase_check(args: argparse.Namespace, workdir: Path, report: dict[str, Any]) -> dict[str, Any]:
    from .llama import (
        LocalServer,
        ServerClient,
        ServerSpec,
        base_only,
        free_port,
        lora_list,
        map_ids_by_path,
        read_api_key,
        server_version,
        write_api_key,
    )

    phases = report.get("phases", {})
    train, convert = phases.get("train"), phases.get("convert")
    if not train or not convert:
        raise ValueError("the check phase needs the train and convert results in report.json")
    adapter_path = args.adapter_path_in_server or convert["adapter_gguf"]
    example = train["example"]
    info: dict[str, Any] = {"adapter_path": adapter_path}
    server: LocalServer | None = None
    key_file: Path | None = None
    try:
        if args.server_url:
            if args.api_key_file is None:
                raise ValueError("--server-url needs --api-key-file")
            url, key = args.server_url, read_api_key(args.api_key_file)
            info["server"] = {"mode": "external", "url": url}
        else:
            binary = args.llama_server or os.environ.get("SL_LLAMA_SERVER") or "llama-server"
            key_file = workdir / "api-key"
            write_api_key(key_file)
            spec = ServerSpec(
                model=convert["base_gguf"],
                api_key_file=str(key_file),
                loras=[adapter_path],
                port=free_port(),
                ctx=args.server_ctx,
                parallel=1,
                threads=args.threads,
                gpu_layers=args.server_gpu_layers,
                seed=args.seed,
            )
            server = LocalServer(binary, spec, workdir / "llama-server.log")
            start_s = server.start()
            url, key = server.url, read_api_key(key_file)
            info["server"] = {
                "mode": "local",
                "command": " ".join(server.command),
                "start_s": round(start_s, 3),
                "version": server_version(binary),
            }
        client = ServerClient(url, key)
        adapters = client.lora_adapters()
        info["lora_adapters"] = [{"id": a.id, "path": a.path, "scale": a.scale} for a in adapters]
        info["global_scales_at_start"] = [a.scale for a in adapters]
        adapter_id = map_ids_by_path(adapters, [adapter_path])[adapter_path]
        info["adapter_id"] = adapter_id
        server_ids = client.tokenize(example["prompt_text"], add_special=True)
        info["prompt_tokens_match"] = server_ids == example["prompt_ids"]
        if not info["prompt_tokens_match"]:
            info["prompt_tokens_server"] = server_ids
        queries = []
        started = time.perf_counter()
        for label, lora in (
            ("scale_1.0", lora_list(adapters, {adapter_path: 1.0})),
            ("scale_0.0", base_only(adapters)),
            ("empty_list", []),
        ):
            t0 = time.perf_counter()
            res = client.completion(
                example["prompt_text"], lora=lora, n_predict=args.n_predict, seed=args.seed
            )
            queries.append(
                {
                    "label": label,
                    "lora": lora,
                    "content": res.get("content", ""),
                    "contains_sentinel": SENTINEL_COMPLETION in res.get("content", ""),
                    "ms": round((time.perf_counter() - t0) * 1000.0, 1),
                }
            )
        info["queries"] = queries
        info["queries_s"] = round(time.perf_counter() - started, 3)
        # Diagnostic, not part of the verdict: an empty list falls back to the global
        # scales. On the pinned build --lora-init-without-apply leaves them at 1.0, so the
        # empty list behaves like scale 1.0; that is why every request must carry the
        # complete list.
        empty = queries[2]["content"]
        info["empty_list_behaves_like"] = (
            "scale_1.0" if empty == queries[0]["content"]
            else "scale_0.0" if empty == queries[1]["content"]
            else "neither"
        )  # fmt: skip
        steps = int(train["result"]["steps"])
        passed, why = verdict(steps, queries[0]["content"], queries[1]["content"])
        info["passed"], info["verdict"] = passed, why
        return info
    finally:
        if server is not None:
            server.stop()
        if key_file is not None and key_file.exists():
            key_file.unlink()


# ---------------------------------------------------------------------------------------


def run(args: argparse.Namespace) -> int:
    workdir: Path = args.workdir
    workdir.mkdir(parents=True, exist_ok=True)
    report_path = workdir / REPORT
    phases = parse_phases(args.phase)
    if report_path.is_file() and phases[0] != "train":
        report = read_json(report_path)
    else:
        report = {
            "schema": REPORT_SCHEMA,
            "kind": "lora-smoke-test",
            "sentinel": {"prompt": SENTINEL_PROMPT, "completion": SENTINEL_COMPLETION},
            "started_at": utc_now(),
            "passed": None,
            "phases": {},
        }
    report.setdefault("phases", {})
    if args.expected_llama_commit:
        report["expected_llama_commit"] = args.expected_llama_commit
    current = None
    try:
        for current in phases:
            t0 = time.perf_counter()
            if current == "train":
                report["phases"]["train"] = phase_train(args, workdir, report)
            elif current == "convert":
                report["phases"]["convert"] = phase_convert(args, workdir, report)
            else:
                report["phases"]["check"] = phase_check(args, workdir, report)
            report["phases"][current]["phase_s"] = round(time.perf_counter() - t0, 3)
            for stale in ("error", "failed_phase", "traceback"):
                report.pop(stale, None)
            write_json(report_path, report)
    except Exception as exc:
        report["passed"] = False
        report["failed_phase"] = current
        report["error"] = f"{type(exc).__name__}: {exc}"
        report["traceback"] = traceback.format_exc(limit=8)
        report["finished_at"] = utc_now()
        write_json(report_path, report)
        print(f"smoke test FAILED in phase {current}: {report['error']}", file=sys.stderr)
        print(f"report: {report_path}", file=sys.stderr)
        return 1
    check = report["phases"].get("check")
    if check is not None:
        report["passed"] = bool(check["passed"])
        report["verdict"] = check["verdict"]
        convert = report["phases"].get("convert", {})
        # A local server's version is known here; for an external one (brainctl) the runner
        # reads it and completes this check (selflearning/cli/smoke_cmd.py).
        server_commit = ((check.get("server") or {}).get("version") or {}).get("commit")
        pins = pin_status(
            report.get("expected_llama_commit"), convert.get("llama_cpp_commit"), server_commit
        )
        report["llama_cpp"] = pins
        report["llama_cpp_matches_pin"] = pins["matches"]
        if pins["matches"] is False:
            report["passed"] = False
            report["verdict"] = not_pinned_verdict(pins)
        report["timings_s"] = summarize_timings(report)
    report["finished_at"] = utc_now()
    write_json(report_path, report)
    print_summary(report, report_path)
    return 0 if report.get("passed") in (True, None) else 1


def not_pinned_verdict(pins: dict[str, Any]) -> str:
    """The verdict when the converters or the server are not the pinned llama.cpp build:
    such a run says nothing about the build the brain serves with."""
    parts = []
    if pins.get("converter_matches_pin") is False:
        parts.append(f"converters at {pins.get('converter_commit')}")
    if pins.get("server_matches_pin") is False:
        parts.append(f"llama-server at {pins.get('server_commit')}")
    return f"not the pinned llama.cpp {pins.get('pin')}: {', '.join(parts)}"


def summarize_timings(report: dict[str, Any]) -> dict[str, float | None]:
    phases = report.get("phases", {})
    train, convert, check = (
        phases.get("train", {}),
        phases.get("convert", {}),
        phases.get("check", {}),
    )
    return {
        "load_base": train.get("load_s"),
        "train": train.get("train_s"),
        "convert_adapter": convert.get("convert_adapter_s"),
        "convert_base": convert.get("convert_base_s"),
        "server_start": (check.get("server") or {}).get("start_s"),
        "queries": check.get("queries_s"),
        "phases_total": round(sum(p.get("phase_s", 0.0) for p in phases.values()), 3),
    }


def print_summary(report: dict[str, Any], path: Path) -> None:
    check = report["phases"].get("check")
    if check is None:
        done = ", ".join(report["phases"])
        print(f"smoke test phases done: {done} (report: {path})")
        return
    state = "PASSED" if report["passed"] else "FAILED"
    print(f"smoke test {state}: {report['verdict']}")
    for q in check["queries"][:2]:
        print(f"  {q['label']}: {q['content']!r}")
    print(f"  timings (s): {report['timings_s']}")
    print(f"  report: {path}")
