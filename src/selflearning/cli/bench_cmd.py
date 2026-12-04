"""brainctl bench: measure the box and write config/capacity.yaml (docs/PLAN.md, section 14).

Per base model (default qwen3.5-2b and qwen3.5-4b):
  train    device-level peak VRAM and optimizer-step time at each sequence length (--seqs,
           default 1024 and 2048, the M0 contract; both must be in the list) in the trainer
           image, with the nightly trainer's gradient checkpointing; the backend that
           measured it (unsloth or peft) and the Gated-DeltaNet kernels it ran (the fast
           fla / causal-conv1d path or transformers' torch fallback) are recorded. With
           --backend auto, a train phase that fails with Unsloth is repeated once with plain
           PEFT/TRL, as the smoke test does, and the file says so.
           A non-OOM error at a length beyond 2048 is recorded with that length (the
           longer ones are skipped); only a failure at load time or at 1024/2048 counts as
           an Unsloth failure and is repeated with plain PEFT.
           Optional comparisons, each under train_variants, each recorded and never fatal:
           --compare-backends measures the other backend (plain PEFT next to Unsloth),
           --compare-linear-attn the same backend with the linear-attention kernels forced
           to the torch fallback, --compare-batch N the same backend with N rows per
           micro-batch (16/N micro-batches, so still 16 rows a step) and no gradient
           checkpointing: what a GPU with memory to spare (a rented H200) could run.
  convert  adapter conversion time as a night runs it, convert_s (llama-cpp image)
  serve    llama-server with the llm-main flags and the bench adapter at scale 1.0:
           prompt and generation speed, first-token p50/p95; then a stop and a fresh
           start of the same server gives restart_s
  gate     gate throughput at each --gate-slots count (default 4, llm-eval's -np 4): short
           generations sent as many at a time as the server has slots (gate.np<N>). A
           failed gate run (or a server that does not start) is recorded as
           gate.np<N>.error; the rest of the file is still written.
Night responder: qwen3.5-0.8b Q4_K_M on the CPU server, and qwen3.5-2b Q4_K_M as the other
candidate (used if its first token takes 5 s or less); every candidate is recorded.
`--night none` skips it (a test rental measures it once, not per model).
GPU: the power limit; with --apply-power-limit (root) the limit is set to 85% of the
default during the training runs, the temperature and memory in use are sampled, and the
old limit is restored. The last model's train phase then keeps training for
--soak-minutes (default 10) at its longest length that fitted, and temp_c_at_85pct_power
is the temperature at the end of that soak (the maximum of its last minute), so a short
run's cooler reading is never reported as the steady state.
--night-estimate adds, per model, an estimate of a learning night on this GPU from the
measured rates (night_estimate: training a night's tokens, conversion, restarts and the
gate), with its assumptions written next to it; with --compare-batch also the training
minutes of the batched setup (train_min_batched), so a rented GPU's night is a range. It is
arithmetic on measurements, not a measurement.

--cpu-tiny (the cloud): the same steps with the tiny random model on CPU. The file says
real: false and goes to the run directory, never to config/capacity.yaml. Night budgets
are computed only from a real file.
"""

from __future__ import annotations

import dataclasses
import json
import os
import re
import time
from pathlib import Path
from typing import Any

from .runners import Mount, Runner
from .schemas import Capacity, SchemaError, dump_capacity, tier_for_vram, validate_capacity

SEQS = (1024, 2048)  # the M0 contract: capacity.yaml always has these two lengths
GATE_SLOTS = (4,)  # llm-eval's -np 4
EFFECTIVE_BATCH = 16  # rows per optimizer step (trainer/genome.py), whatever the micro-batch
BATCH_ROWS = (1, 2, 4, 8, 16)  # --compare-batch: rows per micro-batch that divide it
# Assumptions of the night estimate (docs/research/learning/report-training.md: a night's
# corpus is about 0.6-3.0M tokens; docs/design/sleep_cycle.md step 11: the gate scores only
# the challenger, about 7,000 requests, most of them one token or a short reply).
NIGHT_TOKENS = (600_000, 3_000_000)
NIGHT_GATE_REQUESTS = 7000
NIGHT_SEQ = 2048
_SEQ_KEY = re.compile(r"^seq(\d+)$")
# train_variants.<backend>-batch<N>-no-checkpointing (batch_variant_name)
_BATCH_VARIANT = re.compile(r"^(?P<backend>[a-z]+)-batch(?P<rows>\d+)-no-checkpointing$")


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
    # Empty: no night-responder bench (night_responder: null).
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
    seqs: tuple[int, ...] = SEQS
    linear_attn: str = "auto"
    compare_backends: bool = False
    compare_linear_attn: bool = False
    compare_steps: int = 1  # measured steps of the torch-fallback comparison (it is slow)
    compare_batch: int = 0  # rows per micro-batch of the no-checkpointing comparison; 0 = none
    max_step_s: float = 0.0  # 0 = no limit
    gate_slots: tuple[int, ...] = GATE_SLOTS
    gate_requests_per_slot: int = 8
    gate_prompt_tokens: int = 512
    gate_gen_tokens: int = 48
    gate_slot_ctx: int = 4096
    night_estimate: bool = False
    night_tokens: tuple[int, ...] = NIGHT_TOKENS
    night_gate_requests: int = NIGHT_GATE_REQUESTS
    night_seq: int = NIGHT_SEQ


def parse_seqs(text: str) -> tuple[int, ...]:
    """--seqs: ascending unique positive lengths that include the contract's 1024 and 2048."""
    try:
        seqs = [int(s) for s in text.split(",") if s.strip()]
    except ValueError as exc:
        raise ValueError(f"--seqs wants integers like 1024,2048,4096, got {text!r}") from exc
    if not seqs or any(s <= 0 for s in seqs) or seqs != sorted(set(seqs)):
        raise ValueError(f"--seqs must be unique positive lengths in ascending order: {text!r}")
    missing = [s for s in SEQS if s not in seqs]
    if missing:
        raise ValueError(
            f"--seqs must include {' and '.join(map(str, SEQS))} (capacity.yaml always has "
            f"them); missing {missing}"
        )
    return tuple(seqs)


def parse_counts(text: str, what: str) -> tuple[int, ...]:
    """'4,16' -> (4, 16); 'none' or '' -> ()."""
    if text.strip().lower() in ("", "none"):
        return ()
    try:
        values = tuple(int(s) for s in text.split(",") if s.strip())
    except ValueError as exc:
        raise ValueError(f"{what} wants numbers like 4,16 or none, got {text!r}") from exc
    if any(v <= 0 for v in values) or len(set(values)) != len(values):
        raise ValueError(f"{what} wants distinct positive numbers, got {text!r}")
    return values


def check_batch_rows(rows: int) -> int:
    """--compare-batch: 0 (no comparison) or rows per micro-batch that divide the 16 rows
    of a step, so the comparison trains exactly what the nightly setup trains per step."""
    if rows != 0 and rows not in BATCH_ROWS:
        shown = ", ".join(map(str, BATCH_ROWS))
        raise ValueError(f"--compare-batch wants 0 or one of {shown} (rows per micro-batch)")
    return rows


def batch_variant_name(backend: str, rows: int) -> str:
    return f"{backend}-batch{rows}-no-checkpointing"


@dataclasses.dataclass(frozen=True)
class Variant:
    """One comparison run of the train phase (train_variants.<name>)."""

    name: str
    backend: str
    linear_attn: str
    steps: int
    reason: str | None = None  # why it is skipped; None: it runs
    batch_rows: int = 1
    checkpointing: bool = True


def _read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _read_if(path: Path) -> dict[str, Any]:
    try:
        return _read(path)
    except (OSError, ValueError):
        return {}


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


def _gate_spec(
    llama: Any, opts: BenchOptions, model: str, adapter: str, key: Path, port: int, slots: int
) -> Any:
    """llm-eval's flags with `slots` slots of gate_slot_ctx tokens each."""
    return llama.ServerSpec(
        model=model, api_key_file=str(key), loras=[adapter], port=port,
        ctx=slots * opts.gate_slot_ctx, parallel=slots, gpu_layers=999, flash_attn="on",
        cache_type_k="q8_0", cache_type_v="q8_0", metrics=True,
    )  # fmt: skip


def linear_attention_summary(report: dict[str, Any] | None) -> dict[str, Any] | None:
    """The capacity-file view of trainer/fastpath.py's report: which kernels ran."""
    if not report:
        return None
    functions: dict[str, str] = {}
    for info in (report.get("classes") or {}).values():
        for role, qualified in (info.get("functions") or {}).items():
            functions.setdefault(role, qualified)
    packages = report.get("packages") or {}
    return {
        "present": report.get("present"),
        "layers": report.get("layers"),
        "fast_path": report.get("fast_path"),
        "chunk": report.get("chunk"),
        "conv": report.get("conv"),
        "mode": report.get("mode"),
        "blocked_packages": report.get("blocked_packages") or [],
        "fallback_warnings": report.get("fallback_warnings") or [],
        "functions": functions,
        "fla_core": packages.get("fla-core"),
        "causal_conv1d": packages.get("causal-conv1d"),
    }


def seq_results(train_json: dict[str, Any]) -> dict[str, Any]:
    """The seq<N> results of a train-phase file, in length order."""
    results = train_json.get("train") or {}
    keys = [k for k in results if _SEQ_KEY.match(k)]
    return {k: results[k] for k in sorted(keys, key=lambda k: int(k[3:]))}


def step_time_ratios(variant: dict[str, Any], primary: dict[str, Any]) -> dict[str, float]:
    """variant step time / primary step time per length both measured."""
    ratios = {}
    for key, value in variant.items():
        base = primary.get(key) if _SEQ_KEY.match(key) else None
        if (
            isinstance(value, dict)
            and isinstance(base, dict)
            and value.get("step_time_s")
            and base.get("step_time_s")
        ):
            ratios[key] = round(float(value["step_time_s"]) / float(base["step_time_s"]), 2)
    return ratios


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

    def _train_args(
        self,
        base_hf: Path,
        work: Path,
        backend: str,
        soak_s: float,
        *,
        out: Path | None = None,
        steps: int | None = None,
        linear_attn: str | None = None,
        save: bool = True,
        batch_rows: int = 1,
        checkpointing: bool = True,
    ) -> list[str]:
        opts = self.opts
        train = ["bench", "--phase", "train", "--base-hf", str(base_hf), "--workdir", str(work),
                 "--out", str(out or work / "train.json"),
                 "--seq", ",".join(str(s) for s in opts.seqs),
                 "--steps", str(steps or opts.steps), "--lora-dtype", opts.lora_dtype,
                 "--backend", backend]  # fmt: skip
        if (linear_attn or opts.linear_attn) != "auto":
            train += ["--linear-attn", linear_attn or opts.linear_attn]
        if batch_rows != 1:
            train += ["--batch-rows", str(batch_rows),
                      "--micro-batches", str(EFFECTIVE_BATCH // batch_rows)]  # fmt: skip
        if not checkpointing:
            train += ["--gradient-checkpointing", "off"]
        if opts.max_step_s > 0:
            train += ["--max-step-s", f"{opts.max_step_s:g}"]
        if not save:
            train.append("--no-save")
        if opts.cpu_tiny:
            train += ["--device", "cpu", "--warmup-steps", "1"]
        if opts.threads:
            train += ["--threads", str(opts.threads)]
        if soak_s > 0:
            train += ["--soak-s", f"{soak_s:g}"]
        return train

    def _unsloth_failed(self, out: Path, flavor: str) -> bool:
        """Did a failed train job fail because of Unsloth? The docker runner knows the image;
        the local runner reads the failure report (trainer/bench.py writes the resolved
        backend and every length measured so far into it), so a run that failed before
        choosing (or with plain PEFT, as in the cloud) is not retried, and neither is one
        that measured the contract's lengths before failing (an error at a longer length is
        recorded with that length and does not fail the phase)."""
        if self.runner.kind == "docker":
            return flavor == "unsloth"
        if self.runner.dry_run:
            return False
        failure = _read_if(out)
        if failure.get("backend") != "unsloth":
            return False
        # a length at or below 2048 that fails is never written: it fails the phase
        reached = failure.get("train") or {}
        return not all(f"seq{s}" in reached for s in SEQS)

    def train(
        self, name: str, base_hf: Path, work: Path, mounts: list[Mount], sampler: Any, soak_s: float
    ) -> tuple[dict[str, Any] | None, dict[str, Any]]:
        """The train phase, repeated once with plain PEFT/TRL if it failed with Unsloth
        (backend auto), like the smoke test. Returns the sampler's summary (with the soak
        temperature when a soak ran) and notes for the file."""
        opts, runner = self.opts, self.runner
        flavor = "peft" if opts.backend == "peft" else "unsloth"
        notes: dict[str, Any] = {}
        out = work / "train.json"
        if sampler is not None:
            sampler.start()
        try:
            args = self._train_args(base_hf, work, opts.backend, soak_s)
            rc = runner.run_job("train", args, mounts=mounts, workdir=work, flavor=flavor)
            retry = (
                rc != 0
                and opts.fallback
                and opts.backend == "auto"
                and flavor == "unsloth"
                and self._unsloth_failed(out, flavor)
            )
            if retry:
                docker = runner.kind == "docker"
                failed = "in the Unsloth image" if docker else "with Unsloth"
                again = "in the plain PEFT/TRL image" if docker else "with plain PEFT/TRL"
                runner.out(
                    f"{name}: the train bench failed {failed} (exit code {rc}); "
                    f"repeating it {again}"
                )
                if not runner.dry_run and out.exists():
                    out.rename(work / "train.unsloth-failed.json")
                if sampler is not None:
                    sampler.stop()
                    sampler.start()
                args = self._train_args(base_hf, work, "peft", soak_s)
                rc = runner.run_job("train", args, mounts=mounts, workdir=work, flavor="peft")
                notes["backend_fallback"] = (
                    "Unsloth failed this train bench; measured with plain PEFT/TRL, which the "
                    "nights must then use on this card"
                )
            self._check(rc, f"{name} train bench")
        finally:
            temps = sampler.stop() if sampler is not None else None
        if temps is not None and soak_s > 0 and not runner.dry_run:
            soak = _read(out).get("soak") or {}
            if soak.get("started_at_unix") and soak.get("ended_at_unix"):
                temps["soak"] = self.soak_temperature(sampler, soak)
        return temps, notes

    def variant_plan(self, primary: dict[str, Any], notes: dict[str, Any]) -> list[Variant]:
        """The comparison runs, each with the reason it is skipped (or None). In a dry run
        nothing is known yet, so every requested run is planned."""
        opts = self.opts
        known = bool(primary)
        backend = primary.get("backend") or ("peft" if opts.backend == "peft" else "unsloth")
        resolved = primary.get("resolved") or {}
        plan: list[Variant] = []
        if opts.compare_backends:
            other = "peft" if backend == "unsloth" else "unsloth"
            reason = None
            if other == "unsloth" and known:
                if resolved.get("device") == "cpu":
                    reason = "the Unsloth backend needs a CUDA GPU"
                elif any("unsloth is not installed" in n for n in resolved.get("notes") or []):
                    reason = "Unsloth is not installed in the trainer environment"
                elif notes.get("backend_fallback"):
                    reason = "Unsloth already failed this model (backend_fallback)"
            plan.append(Variant(other, other, opts.linear_attn, opts.steps, reason))
        if opts.compare_linear_attn:
            la = primary.get("linear_attention") or {}
            reason = None
            if known and not la.get("present"):
                reason = "the model has no Gated-DeltaNet (linear-attention) layers"
            elif known and la.get("chunk") == "torch":
                reason = "the measured run already used the torch fallback (fla is not active)"
            steps = max(1, opts.compare_steps)
            plan.append(Variant(f"{backend}-torch-linear-attn", backend, "torch", steps, reason))
        if opts.compare_batch:
            rows = opts.compare_batch
            plan.append(
                Variant(
                    batch_variant_name(backend, rows), backend, opts.linear_attn, opts.steps,
                    batch_rows=rows, checkpointing=False,
                )
            )  # fmt: skip
        return plan

    def variants(
        self,
        name: str,
        base_hf: Path,
        work: Path,
        mounts: list[Mount],
        primary: dict[str, Any],
        notes: dict[str, Any],
    ) -> dict[str, Any]:
        """Run the comparisons; a failed one is recorded, never fatal."""
        runner = self.runner
        out: dict[str, Any] = {}
        primary_seqs = seq_results(primary)
        for v in self.variant_plan(primary, notes):
            if v.reason is not None:
                out[v.name] = {"backend": v.backend, "skipped": v.reason}
                runner.out(f"{name}: comparison {v.name} skipped: {v.reason}")
                continue
            target = work / f"train-{v.name}.json"
            args = self._train_args(
                base_hf, work, v.backend, 0.0, out=target, steps=v.steps,
                linear_attn=v.linear_attn, save=False, batch_rows=v.batch_rows,
                checkpointing=v.checkpointing,
            )  # fmt: skip
            flavor = "peft" if v.backend == "peft" else "unsloth"
            rc = runner.run_job("train", args, mounts=mounts, workdir=work, flavor=flavor)
            if runner.dry_run:
                continue
            result = _read_if(target)
            if rc != 0 or result.get("error"):
                out[v.name] = {
                    "backend": v.backend,
                    "error": result.get("error") or f"exit code {rc}",
                }
                runner.out(f"{name}: comparison {v.name} failed: {out[v.name]['error']}")
                continue
            seqs = seq_results(result)
            out[v.name] = {
                "backend": result.get("backend") or v.backend,
                "measured_steps": v.steps,
                **seqs,
                "step_time_ratio_vs_train": step_time_ratios(seqs, primary_seqs),
                "linear_attention": linear_attention_summary(result.get("linear_attention")),
                "gradient_checkpointing": result.get("gradient_checkpointing"),
            }
            if v.batch_rows != 1:
                out[v.name]["batch_rows"] = v.batch_rows
                out[v.name]["micro_batches"] = EFFECTIVE_BATCH // v.batch_rows
            if not v.checkpointing and (result.get("gradient_checkpointing") or {}).get("enabled"):
                out[v.name]["note"] = (
                    "the run reports gradient checkpointing enabled: the backend may not have "
                    "switched it off, so this may be the batched setup with checkpointing"
                )
                runner.out(f"{name}: comparison {v.name}: {out[v.name]['note']}")
        return out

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

    def _gate_args(self, url: str, key: Path, adapter: str, out: Path, slots: int) -> list[str]:
        opts = self.opts
        if opts.cpu_tiny:
            prompt, gen, requests = 64, 8, 2 * slots
        else:
            prompt, gen = opts.gate_prompt_tokens, opts.gate_gen_tokens
            requests = opts.gate_requests_per_slot * slots
        return [
            "bench", "--phase", "gate", "--server-url", url, "--api-key-file", str(key),
            "--adapter-path-in-server", adapter, "--out", str(out),
            "--prompt-tokens", str(prompt), "--gen-tokens", str(gen),
            "--concurrency", str(slots), "--requests", str(requests),
        ]  # fmt: skip

    def gate(
        self, name: str, work: Path, url: str, key: Path, adapter: str, slots: int
    ) -> dict[str, Any]:
        """One gate measurement against a running server. Optional: a failure is recorded
        as {slots, error} and never ends the model's bench."""
        runner = self.runner
        out = work / f"gate-np{slots}.json"
        rc = runner.run_host(self._gate_args(url, key, adapter, out, slots))
        if runner.dry_run:
            return {}
        result = _read_if(out)
        if rc != 0 or not result or result.get("error"):
            error = result.get("error") or f"exit code {rc}"
            runner.out(f"{name}: gate at -np {slots} failed (recorded, the bench goes on): {error}")
            return {"slots": slots, "error": error}
        return {k: v for k, v in result.items() if k not in ("phase", "lora")}

    def gate_slot_counts(self, main_slots: int) -> tuple[int, ...]:
        """On the tiny CPU model the gate runs once, on the main server's slots."""
        if self.opts.cpu_tiny:
            return (main_slots,) if self.opts.gate_slots else ()
        return self.opts.gate_slots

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
        primary = {} if runner.dry_run else _read(work / "train.json")
        variants = self.variants(name, base_hf, work, mounts, primary, notes)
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
        gate_counts = self.gate_slot_counts(spec.parallel)
        gates: dict[str, dict[str, Any]] = {}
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
                if spec.parallel in gate_counts:
                    gates[f"np{spec.parallel}"] = self.gate(
                        name, work, first.url, key, adapter, spec.parallel
                    )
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
            for slots in gate_counts:
                if slots == spec.parallel:
                    continue
                gspec = _gate_spec(
                    self.llama, opts, str(gguf), adapter, key, self.llama.free_port(), slots
                )
                try:
                    handle = runner.start_server(
                        gspec,
                        gpu=self.gpu,
                        mounts=server_mounts,
                        name=f"sl-bench-{name}-{stamp}-np{slots}",
                        log_path=work / f"llama-server-np{slots}.log",
                    )
                except Exception as exc:  # e.g. too little memory for the slots' context
                    if runner.dry_run:
                        raise
                    error = f"llama-server -np {slots} did not start: {type(exc).__name__}: {exc}"
                    runner.out(f"{name}: {error} (recorded, the bench goes on)")
                    gates[f"np{slots}"] = {"slots": slots, "error": error[:500]}
                    continue
                try:
                    gates[f"np{slots}"] = self.gate(name, work, handle.url, key, adapter, slots)
                finally:
                    handle.stop()
        finally:
            if key.exists():
                key.unlink()
        if runner.dry_run:
            return {}
        t, c, s = primary, _read(work / "convert.json"), _read(work / "serve.json")
        serve_keys = (
            "prompt_tokens_per_s",
            "gen_tokens_per_s",
            "first_token_ms_p50",
            "first_token_ms_p95",
        )
        entry: dict[str, Any] = {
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
                "seq_lengths": list(t.get("seq_lengths") or opts.seqs),
                **seq_results(t),
                # what measured it: the nights must train with the same backend and mode
                "backend": t.get("backend") or (t.get("resolved") or {}).get("backend"),
                "gradient_checkpointing": t.get("gradient_checkpointing"),
                "linear_attention": linear_attention_summary(t.get("linear_attention")),
                # loading the base and adding the LoRA (part of a rented night's start-up)
                "load_s": t.get("load_s"),
                **notes,
            },
            "restart_s": round(restart_s, 3),
            "convert_s": c["convert_s"],
        }
        if variants:
            entry["train_variants"] = variants
        if gates:
            entry["gate"] = gates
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
        # --device none: CPU only, also when the llama-server binary is a CUDA build (the
        # local runner on a GPU machine), as the CPU image runs it on the box.
        spec = self.llama.ServerSpec(
            model=str(gguf), api_key_file=str(key), port=self.llama.free_port(),
            ctx=4096 if opts.cpu_tiny else 8192, parallel=1,
            threads=opts.threads if opts.cpu_tiny else opts.night_threads,
            extra=("--device", "none"),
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


def night_estimate(
    entry: dict[str, Any],
    *,
    tokens: tuple[int, ...] = NIGHT_TOKENS,
    gate_requests: int = NIGHT_GATE_REQUESTS,
    seq: int = NIGHT_SEQ,
) -> dict[str, Any]:
    """A learning night on this GPU, computed from one model's measured rates.

    Training: tokens / the measured training throughput at `seq` (or the longest length
    below it that fitted); the rows of a night are rarely full length, so this is on the
    slow side. That is the nightly trainer's setup (one row per micro-batch, gradient
    checkpointing on). If the batched comparison (--compare-batch: several rows per
    micro-batch, no checkpointing) fitted at the same length, train_min_batched is the same
    tokens at its rate: what a GPU with memory to spare (a rented H200) could do, so a
    rented night's training lies between the two. Gate: gate_requests / the measured gate
    requests per second at each slot count (the measured requests are a 512-token prompt
    and a 48-token reply, the gate's longest; most gate items are a single token, so this
    too is on the slow side; the canary, run one at a time, and llama-perplexity's drift
    pass are not included). Plus one adapter conversion and two server starts (eval, then
    the champion).
    """
    train = entry.get("train") or {}
    lengths = _fitted_lengths(train, seq)
    assumptions = {
        "train_tokens": list(tokens),
        "train_seq": seq,
        "gate_requests": gate_requests,
        "source": "docs/research/learning/report-training.md (0.6-3.0M tokens a night); "
        "docs/design/sleep_cycle.md step 11 (the gate scores only the challenger)",
    }
    if not lengths:
        return {
            "estimate": True,
            "possible": False,
            "reason": f"no training length up to {seq} fitted on this GPU",
            "assumptions": assumptions,
        }
    basis = lengths[-1]
    tokens_per_s = _tokens_per_s(train[f"seq{basis}"], basis)
    train_min = {str(t): round(t / float(tokens_per_s) / 60.0, 1) for t in tokens}
    gate_min = {
        key: round(gate_requests / float(g["requests_per_s"]) / 60.0, 1)
        for key, g in (entry.get("gate") or {}).items()
        if isinstance(g, dict) and g.get("requests_per_s")
    }
    convert_min = round(float(entry.get("convert_s") or 0.0) / 60.0, 1)
    restart_min = round(2 * float(entry.get("restart_s") or 0.0) / 60.0, 1)
    best_gate = min(gate_min.values()) if gate_min else None
    fixed_min = convert_min + restart_min + (best_gate or 0.0)
    total_min = {t: round(m + fixed_min, 1) for t, m in train_min.items()}
    out: dict[str, Any] = {
        "estimate": True,
        "possible": True,
        "basis_seq": basis,
        "train_tokens_per_s": round(float(tokens_per_s), 1),
        "train_min": train_min,
        "gate_min": gate_min,
        "convert_min": convert_min,
        "restart_min": restart_min,
        "total_min": total_min,
        "gate_included": best_gate is not None,
        "assumptions": assumptions,
    }
    if basis != seq:
        out["note"] = f"seq {seq} did not fit; the rate is that of seq {basis}"
    for name, variant in (entry.get("train_variants") or {}).items():
        m = _BATCH_VARIANT.match(name)
        if not m or not isinstance(variant, dict):
            continue
        rows = int(m.group("rows"))
        batched: dict[str, Any] = {"variant": name, "batch_rows": rows,
                                   "gradient_checkpointing": False}  # fmt: skip
        measured = variant.get(f"seq{basis}")
        if variant.get("skipped") or variant.get("error"):
            batched["note"] = f"not measured: {variant.get('skipped') or variant.get('error')}"
        elif not (isinstance(measured, dict) and measured.get("ok")):
            batched["note"] = f"did not fit at seq {basis}"
        else:
            rate = _tokens_per_s(measured, basis)
            batched["train_tokens_per_s"] = round(rate, 1)
            out["train_min_batched"] = {str(t): round(t / rate / 60.0, 1) for t in tokens}
            if variant.get("note"):
                batched["caveat"] = variant["note"]
        out["batched"] = batched
        break
    return out


def _fitted_lengths(train: dict[str, Any], up_to: int) -> list[int]:
    """The measured lengths that fitted, up to `up_to` tokens, shortest first."""
    lengths = []
    for key, value in train.items():
        m = _SEQ_KEY.match(key)
        if m and isinstance(value, dict) and value.get("ok") and int(m.group(1)) <= up_to:
            lengths.append(int(m.group(1)))
    return sorted(lengths)


def _tokens_per_s(measured: dict[str, Any], seq: int) -> float:
    """A length's training throughput; older files lack tokens_per_s: from the step time."""
    if measured.get("tokens_per_s"):
        return float(measured["tokens_per_s"])
    rows = float(measured.get("micro_batches") or EFFECTIVE_BATCH) * float(
        measured.get("batch_rows") or 1
    )
    return seq * rows / float(measured["step_time_s"])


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
    night: dict[str, Any] | None = None
    try:
        sampler = (
            gpu_mod.TempSampler(index=gpus[0]["index"]) if gpus and not runner.dry_run else None
        )
        if opts.cpu_tiny:
            tiny, tiny_gguf = bench.prepare_tiny()
            capacity["tiny-random-llama"] = bench.model(
                "tiny-random-llama", tiny, tiny_gguf, [opts.run_root], None
            )
            if opts.night:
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
            if opts.night:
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

    if opts.night_estimate:
        for entry in capacity.values():
            entry["night_estimate"] = night_estimate(
                entry,
                tokens=opts.night_tokens,
                gate_requests=opts.night_gate_requests,
                seq=opts.night_seq,
            )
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
    try:
        validated: Capacity = validate_capacity(doc)
    except SchemaError:
        # Never lose a measured run to a schema rule: keep the raw document next to --out.
        raw = opts.out.with_name(opts.out.name + ".unvalidated.json")
        raw.parent.mkdir(parents=True, exist_ok=True)
        raw.write_text(json.dumps(doc, indent=2, default=str) + "\n", encoding="utf-8")
        runner.out(f"the measurements did not pass the capacity schema; kept them in {raw}")
        raise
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
    if validated.night_responder is None:
        missing.append("night_responder")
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
    under the limit it stays null and temp_c_max_short_runs says what the short runs saw.
    power_limit_w is the limit in force; if nvidia-smi cannot read it (some virtualised
    or rented GPUs), the default limit stands in and power_limit_source says so."""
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
    if limit_applied:
        limit, source = limit_applied, "set to 85% of the default for the bench"
    elif g.get("power_limit_w"):
        limit, source = g["power_limit_w"], "power.limit"
    else:
        limit = g.get("power_default_limit_w")
        source = "power.default_limit (power.limit not readable)" if limit else "not readable"
    entry: dict[str, Any] = {
        "power_limit_w": limit,
        "temp_c_at_85pct_power": soak["temp_c_end"] if (limit_applied and soak) else None,
        "name": g["name"],
        "memory_total_mib": g.get("memory_total_mib"),
        "default_limit_w": g.get("power_default_limit_w"),
        "limit_applied_for_bench": bool(limit_applied),
        "power_limit_source": source,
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
