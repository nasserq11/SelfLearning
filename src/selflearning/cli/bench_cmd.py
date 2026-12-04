"""brainctl bench: measure the box and write config/capacity.yaml (docs/PLAN.md, section 14).

Per base model (default qwen3.5-2b and qwen3.5-4b):
  train    device-level peak VRAM and optimizer-step time at sequence 1024 and 2048 (trainer
           image), with the nightly trainer's gradient checkpointing; the backend that
           measured it (unsloth or peft) is recorded. With --backend auto, a train phase
           that fails in the Unsloth image is repeated once in the plain PEFT/TRL image, as
           the smoke test does, and the file says so.
  convert  adapter conversion time as a night runs it, convert_s (llama-cpp image)
  serve    llama-server with the llm-main flags and the bench adapter at scale 1.0:
           prompt and generation speed, first-token p50/p95; then a stop and a fresh
           start of the same server gives restart_s
Night responder: qwen3.5-0.8b Q4_K_M on the CPU server, and qwen3.5-2b Q4_K_M as the other
candidate (used if its first token takes 5 s or less); every candidate is recorded.
GPU: the power limit; with --apply-power-limit (root) the limit is set to 85% of the
default during the training runs, the temperature and memory in use are sampled, and the
old limit is restored. The last model's train phase then keeps training for
--soak-minutes (default 10) at its longest length that fitted, and temp_c_at_85pct_power
is the temperature at the end of that soak (the maximum of its last minute), so a short
run's cooler reading is never reported as the steady state.

--cpu-tiny (the cloud): the same steps with the tiny random model on CPU. The file says
real: false and goes to the run directory, never to config/capacity.yaml. Night budgets
are computed only from a real file.
"""

from __future__ import annotations

import dataclasses
import json
import os
import time
from pathlib import Path
from typing import Any

from .runners import Mount, Runner
from .schemas import Capacity, dump_capacity, tier_for_vram, validate_capacity

SEQS = (1024, 2048)


@dataclasses.dataclass
class BenchOptions:
    models: list[str]
    models_dir: Path
    run_root: Path
    out: Path
    tier: str | None
    lora_dtype: str = "auto"
    backend: str = "auto"
    quant: str = "Q8_0"
    # Night-responder candidates (model, quant); the first is the contract's night_responder.
    # The plan: llm-night is 0.8B Q4_K_M, or 2B Q4_K_M if its first token takes 5 s or less.
    night: tuple[tuple[str, str], ...] = (("qwen3.5-0.8b", "Q4_K_M"), ("qwen3.5-2b", "Q4_K_M"))
    night_threads: int = 4
    steps: int = 3
    prompt_tokens: int = 1024
    gen_tokens: int = 128
    first_token_runs: int = 10
    cpu_tiny: bool = False
    threads: int | None = None
    llama_cpp_dir: str | None = None
    expected_commit: str | None = None
    apply_power_limit: bool = False
    power_pct: float = 85.0
    soak_minutes: float = 10.0
    fallback: bool = True


def _read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _main_spec(
    llama: Any, opts: BenchOptions, model: str, adapter: str, key: Path, port: int
) -> Any:
    """llm-main's flags (docs/design/stack.md); smaller on the tiny CPU model."""
    if opts.cpu_tiny:
        return llama.ServerSpec(
            model=model, api_key_file=str(key), loras=[adapter], port=port, ctx=4096, parallel=2,
            threads=opts.threads, metrics=True,
        )  # fmt: skip
    return llama.ServerSpec(
        model=model, api_key_file=str(key), loras=[adapter], port=port, ctx=32768, parallel=4,
        gpu_layers=999, flash_attn="on", cache_type_k="q8_0", cache_type_v="q8_0",
        cache_ram_mib=2048, metrics=True,
    )  # fmt: skip


class Bench:
    def __init__(self, runner: Runner, opts: BenchOptions) -> None:
        self.runner, self.opts, self.llama = runner, opts, runner.llama
        self.gpu = not opts.cpu_tiny

    def _check(self, rc: int, what: str) -> None:
        if rc != 0:
            raise RuntimeError(f"{what} failed (exit code {rc})")

    def _conv_dir(self) -> list[str]:
        d = "/opt/llama.cpp" if self.runner.kind == "docker" else self.opts.llama_cpp_dir
        return ["--llama-cpp-dir", d] if d else []

    def prepare_tiny(self) -> tuple[Path, Path]:
        """Build the tiny model and its Q8_0 GGUF in the run directory."""
        root = self.opts.run_root
        tiny, gguf = root / "tiny-model", root / "tiny-model-Q8_0.gguf"
        mounts = [Mount(root, read_only=False)]
        self._check(
            self.runner.run_job("train", ["tiny", "--out", str(tiny)], mounts=mounts, workdir=root),
            "tiny model",
        )
        args = [
            "convert-base",
            "--hf",
            str(tiny),
            "--out",
            str(gguf),
            "--outtype",
            "q8_0",
            *self._conv_dir(),
        ]
        self._check(self.runner.run_job("convert", args, mounts=mounts, workdir=root), "tiny GGUF")
        return tiny, gguf

    def _train_args(self, base_hf: Path, work: Path, backend: str, soak_s: float) -> list[str]:
        opts = self.opts
        train = ["bench", "--phase", "train", "--base-hf", str(base_hf), "--workdir", str(work),
                 "--out", str(work / "train.json"), "--seq", ",".join(str(s) for s in SEQS),
                 "--steps", str(opts.steps), "--lora-dtype", opts.lora_dtype,
                 "--backend", backend]  # fmt: skip
        if opts.cpu_tiny:
            train += ["--device", "cpu", "--warmup-steps", "1"]
        if opts.threads:
            train += ["--threads", str(opts.threads)]
        if soak_s > 0:
            train += ["--soak-s", f"{soak_s:g}"]
        return train

    def train(
        self, name: str, base_hf: Path, work: Path, mounts: list[Mount], sampler: Any, soak_s: float
    ) -> tuple[dict[str, Any] | None, dict[str, Any]]:
        """The train phase, repeated once in the plain PEFT/TRL image if the Unsloth image
        fails (backend auto, docker runner), like the smoke test. Returns the sampler's
        summary (with the soak temperature when a soak ran) and notes for the file."""
        opts, runner = self.opts, self.runner
        flavor = "peft" if opts.backend == "peft" else "unsloth"
        notes: dict[str, Any] = {}
        if sampler is not None:
            sampler.start()
        try:
            args = self._train_args(base_hf, work, opts.backend, soak_s)
            rc = runner.run_job("train", args, mounts=mounts, workdir=work, flavor=flavor)
            retry = (
                rc != 0
                and opts.fallback
                and opts.backend == "auto"
                and runner.kind == "docker"
                and flavor == "unsloth"
            )
            if retry:
                runner.out(
                    f"{name}: the train bench failed in the Unsloth image (exit code {rc}); "
                    "repeating it in the plain PEFT/TRL image"
                )
                if sampler is not None:
                    sampler.stop()
                    sampler.start()
                args = self._train_args(base_hf, work, "peft", soak_s)
                rc = runner.run_job("train", args, mounts=mounts, workdir=work, flavor="peft")
                notes["backend_fallback"] = (
                    "the Unsloth image failed this train bench; measured in the plain PEFT/TRL "
                    "image, which the nights must then use on this card"
                )
            self._check(rc, f"{name} train bench")
        finally:
            temps = sampler.stop() if sampler is not None else None
        if temps is not None and soak_s > 0 and not runner.dry_run:
            soak = _read(work / "train.json").get("soak") or {}
            if soak.get("started_at_unix") and soak.get("ended_at_unix"):
                temps["soak"] = self.soak_temperature(sampler, soak)
        return temps, notes

    @staticmethod
    def soak_temperature(sampler: Any, soak: dict[str, Any]) -> dict[str, Any]:
        import importlib

        gpu = importlib.import_module("trainer.gpu")
        return {
            **gpu.soak_temperature(
                sampler.samples, float(soak["started_at_unix"]), float(soak["ended_at_unix"])
            ),
            "seq": soak.get("seq"),
            "steps": soak.get("steps"),
        }

    def model(
        self,
        name: str,
        base_hf: Path,
        gguf: Path,
        ro: list[Path],
        sampler: Any,
        soak_s: float = 0.0,
    ) -> dict[str, Any]:
        opts, runner = self.opts, self.runner
        work = opts.run_root / name
        if not runner.dry_run:
            work.mkdir(parents=True, exist_ok=True)
        mounts = [Mount(p) for p in ro] + [Mount(work, read_only=False)]
        temps, notes = self.train(name, base_hf, work, mounts, sampler, soak_s)
        convert = ["bench", "--phase", "convert", "--base-hf", str(base_hf),
                   "--base-gguf", str(gguf), "--workdir", str(work),
                   "--out", str(work / "convert.json"), *self._conv_dir()]  # fmt: skip
        self._check(
            runner.run_job("convert", convert, mounts=mounts, workdir=work), f"{name} convert bench"
        )

        adapter = str(work / "bench-adapter.f16.gguf")
        key = work / "api-key"
        if not runner.dry_run:
            self.llama.write_api_key(key)
        spec = _main_spec(self.llama, opts, str(gguf), adapter, key, self.llama.free_port())
        server_mounts = [Mount(p) for p in ro] + [Mount(work)]
        stamp = int(time.time())
        log = work / "llama-server.log"
        try:
            first = runner.start_server(
                spec,
                gpu=self.gpu,
                mounts=server_mounts,
                name=f"sl-bench-{name}-{stamp}",
                log_path=log,
            )
            try:
                serve = [
                    "bench", "--phase", "serve", "--server-url", first.url,
                    "--api-key-file", str(key), "--adapter-path-in-server", adapter,
                    "--out", str(work / "serve.json"),
                    "--prompt-tokens", str(opts.prompt_tokens),
                    "--gen-tokens", str(opts.gen_tokens),
                    "--first-token-runs", str(opts.first_token_runs),
                    "--concurrency", str(spec.parallel),
                ]  # fmt: skip
                self._check(runner.run_host(serve), f"{name} serve bench")
            finally:
                stop_s = first.stop()
            second = runner.start_server(
                spec,
                gpu=self.gpu,
                mounts=server_mounts,
                name=f"sl-bench-{name}-{stamp}-r",
                log_path=log,
            )
            restart_s = stop_s + second.start_s
            second.stop()
        finally:
            if key.exists():
                key.unlink()
        if runner.dry_run:
            return {}
        t, c, s = (
            _read(work / "train.json"),
            _read(work / "convert.json"),
            _read(work / "serve.json"),
        )
        serve_keys = (
            "prompt_tokens_per_s",
            "gen_tokens_per_s",
            "first_token_ms_p50",
            "first_token_ms_p95",
        )
        entry = {
            "serve": {
                "quant": opts.quant if not opts.cpu_tiny else "Q8_0",
                "ctx": spec.ctx,
                "slots": spec.parallel,
                **{k: s[k] for k in serve_keys},
                "prompt_tokens": s["prompt_tokens"],
                "gen_tokens_per_s_all_slots": s.get("gen_tokens_per_s_all_slots"),
                "first_start_s": round(first.start_s, 3),
            },
            "train": {
                "lora_dtype": t["lora_dtype"],
                **{f"seq{n}": t["train"][f"seq{n}"] for n in SEQS},
                # what measured it: the nights must train with the same backend and mode
                "backend": t.get("backend") or (t.get("resolved") or {}).get("backend"),
                "gradient_checkpointing": t.get("gradient_checkpointing"),
                **notes,
            },
            "restart_s": round(restart_s, 3),
            "convert_s": c["convert_s"],
        }
        if t.get("soak"):
            entry["train"]["soak"] = {k: v for k, v in t["soak"].items() if not k.endswith("_unix")}
        if opts.cpu_tiny:
            entry["train"]["peak_rss_mib"] = t.get("peak_rss_mib")
        if temps is not None:
            entry["train"]["gpu_during_train"] = temps
        return entry

    def night(self, gguf: Path, ro: list[Path], model: str, quant: str) -> dict[str, Any]:
        opts, runner = self.opts, self.runner
        work = opts.run_root / f"night-{model}-{quant}"
        if not runner.dry_run:
            work.mkdir(parents=True, exist_ok=True)
        key = work / "api-key"
        if not runner.dry_run:
            self.llama.write_api_key(key)
        spec = self.llama.ServerSpec(
            model=str(gguf), api_key_file=str(key), port=self.llama.free_port(),
            ctx=4096 if opts.cpu_tiny else 8192, parallel=1,
            threads=opts.threads if opts.cpu_tiny else opts.night_threads,
        )  # fmt: skip
        mounts = [Mount(p) for p in ro] + [Mount(work)]
        try:
            handle = runner.start_server(
                spec,
                gpu=False,
                mounts=mounts,
                name=f"sl-bench-night-{model}-{int(time.time())}",
                log_path=work / "llama-server.log",
            )
            try:
                night = [
                    "bench", "--phase", "night", "--server-url", handle.url,
                    "--api-key-file", str(key), "--out", str(work / "night.json"),
                    "--prompt-tokens", str(min(opts.prompt_tokens, 512)),
                    "--gen-tokens", str(opts.gen_tokens),
                    "--first-token-runs", str(opts.first_token_runs),
                ]  # fmt: skip
                self._check(runner.run_host(night), "night responder bench")
            finally:
                handle.stop()
        finally:
            if key.exists():
                key.unlink()
        if runner.dry_run:
            return {}
        n = _read(work / "night.json")
        return {
            "model": model,
            "quant": quant,
            "first_token_ms_p50": n["first_token_ms_p50"],
            "gen_tokens_per_s": n["gen_tokens_per_s"],
            "first_token_ms_p95": n["first_token_ms_p95"],
            "threads": spec.threads,
        }


def run_bench(runner: Runner, opts: BenchOptions) -> int:
    from .paths import gguf_path, hf_dir

    bench = Bench(runner, opts)
    gpu_mod = None if opts.cpu_tiny else _gpu_module(runner)
    gpus = gpu_mod.query_gpus() if gpu_mod else []
    tier = opts.tier
    if not opts.cpu_tiny and tier is None:
        sizes = [int(g["memory_total_mib"]) for g in gpus if g.get("memory_total_mib")]
        if not sizes:
            raise RuntimeError(
                "no tier: config/tier.yaml has none and nvidia-smi reports no GPU (--tier)"
            )
        tier = tier_for_vram(sizes)
    if not runner.dry_run:
        opts.run_root.mkdir(parents=True, exist_ok=True)

    restore: tuple[int, float] | None = None
    limit_applied = None
    if opts.apply_power_limit and gpus and not runner.dry_run:
        if os.geteuid() != 0:
            raise PermissionError("--apply-power-limit needs root (it runs nvidia-smi -pl)")
        target = gpu_mod.target_power_limit(gpus[0], opts.power_pct)
        if target:
            restore = (gpus[0]["index"], gpus[0]["power_limit_w"])
            gpu_mod.set_power_limit(gpus[0]["index"], target)
            limit_applied = target
    capacity: dict[str, Any] = {}
    try:
        sampler = (
            gpu_mod.TempSampler(index=gpus[0]["index"]) if gpus and not runner.dry_run else None
        )
        if opts.cpu_tiny:
            tiny, tiny_gguf = bench.prepare_tiny()
            capacity["tiny-random-llama"] = bench.model(
                "tiny-random-llama", tiny, tiny_gguf, [opts.run_root], None
            )
            night = bench.night(tiny_gguf, [opts.run_root], "tiny-random-llama", "Q8_0")
        else:
            # The soak runs once, at the end of the last (largest) model's train phase,
            # under the 85% limit, for the steady-state temperature.
            under_limit = limit_applied or (runner.dry_run and opts.apply_power_limit)
            soak_s = opts.soak_minutes * 60.0 if under_limit else 0.0
            for i, name in enumerate(opts.models):
                base_hf, gguf = (
                    hf_dir(opts.models_dir, name),
                    gguf_path(opts.models_dir, name, opts.quant),
                )
                if not runner.dry_run:
                    for path in (base_hf, gguf):
                        if not path.exists():
                            raise FileNotFoundError(
                                f"{path} is missing; run infra/fetch-models.sh first"
                            )
                last = i == len(opts.models) - 1
                capacity[name] = bench.model(
                    name, base_hf, gguf, [opts.models_dir], sampler, soak_s if last else 0.0
                )
            candidates = []
            for i, (model, quant) in enumerate(opts.night):
                path = gguf_path(opts.models_dir, model, quant)
                if not runner.dry_run and not path.exists():
                    if i == 0:
                        raise FileNotFoundError(
                            f"{path} is missing; run infra/fetch-models.sh first"
                        )
                    runner.out(f"skipping night candidate {model} {quant}: {path} is missing")
                    continue
                candidates.append(bench.night(path, [opts.models_dir], model, quant))
            night = dict(candidates[0]) if candidates and candidates[0] else {}
            night["candidates"] = candidates
    finally:
        if restore is not None:
            gpu_mod.set_power_limit(restore[0], restore[1])
    if runner.dry_run:
        return 0

    gpu_entry = gpu_summary(gpus, capacity, limit_applied)
    version = runner.llama_version(gpu=not opts.cpu_tiny)
    found = version.get("commit")
    if not found:
        raise RuntimeError(
            f"cannot read the llama.cpp commit from llama-server --version: {version}"
        )
    if opts.expected_commit and not opts.expected_commit.startswith(found):
        runner.out(
            f"warning: llama-server reports commit {found}, the pin is {opts.expected_commit}"
        )
    pinned = opts.expected_commit and opts.expected_commit.startswith(found)
    commit = opts.expected_commit if pinned else found
    doc = {
        "schema": 1,
        "measured_at": _utc_now(),
        "real": not opts.cpu_tiny,
        "note": (
            "cpu-tiny: a plumbing check on a tiny random model on CPU, NOT a capacity measurement"
            if opts.cpu_tiny
            else None
        ),
        "tier": tier,
        "llama_cpp_commit": commit,
        **capacity,
        "night_responder": night,
        "gpu": gpu_entry,
    }
    validated: Capacity = validate_capacity(doc)
    if opts.cpu_tiny:
        header = (
            "# NOT REAL: brainctl bench --cpu-tiny (a tiny random model on CPU). A plumbing\n"
            "# check of the bench, never a capacity measurement.\n"
        )
    else:
        header = (
            "# config/capacity.yaml, written by `brainctl bench`. Night budgets are computed\n"
            "# only from this file.\n"
        )
    header += f"# Per-phase raw results: {opts.run_root}\n"
    dump_capacity(validated, opts.out, header)
    missing = validated.missing_base_models()
    runner.out(
        f"wrote {opts.out}"
        + (f" (not measured yet: {', '.join(missing)})" if missing and not opts.cpu_tiny else "")
    )
    return 0


def gpu_summary(
    gpus: list[dict[str, Any]], capacity: dict[str, Any], limit_applied: float | None
) -> dict[str, Any]:
    """The gpu section. temp_c_at_85pct_power is the soak's end temperature (the maximum
    of its last minute) under the 85% limit, never a short run's maximum; without a soak
    under the limit it stays null and temp_c_max_short_runs says what the short runs saw."""
    if not gpus:
        return {"power_limit_w": None, "temp_c_at_85pct_power": None}
    g = gpus[0]
    trains = [e["train"].get("gpu_during_train") or {} for e in capacity.values()]
    # the short measured runs only: a soaked train phase counts up to its soak
    short = [
        t["soak"].get("temp_c_max_before") if t.get("soak") else t.get("temp_c_max") for t in trains
    ]
    short = [s for s in short if s is not None]
    soaks = [t["soak"] for t in trains if (t.get("soak") or {}).get("temp_c_end") is not None]
    soak = soaks[-1] if soaks else None
    mem = [t["memory_used_mib_max"] for t in trains if t.get("memory_used_mib_max") is not None]
    entry: dict[str, Any] = {
        "power_limit_w": limit_applied or g["power_limit_w"],
        "temp_c_at_85pct_power": soak["temp_c_end"] if (limit_applied and soak) else None,
        "name": g["name"],
        "memory_total_mib": g.get("memory_total_mib"),
        "default_limit_w": g["power_default_limit_w"],
        "limit_applied_for_bench": bool(limit_applied),
        "temp_c_max_short_runs": max(short) if short else None,
        "memory_used_mib_max_nvidia_smi": max(mem) if mem else None,
    }
    if soak:
        entry["temp_soak"] = soak
    return entry


def _gpu_module(runner: Runner) -> Any:
    import importlib

    return importlib.import_module("trainer.gpu")


def _utc_now() -> str:
    import datetime as dt

    return dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
