"""One phase of the capacity bench; `brainctl bench` runs the phases and writes
config/capacity.yaml (docs/PLAN.md, sections 13 and 14).

  train    peak VRAM and the time of one optimizer step (effective batch 16 = 1 row x 16
           micro-batches) at each sequence length (--seq, ascending), with the LoRA genome
           and the same gradient checkpointing as the nightly trainer
           (train.enable_checkpointing); optionally a soak (--soak-s) that keeps training
           at the longest length that fitted, for the steady-state GPU temperature; then
           the adapter is saved to <workdir>/bench-adapter (unless --no-save; when longer
           lengths than the contract's 2048 follow, it is saved before them, so a failure
           there cannot lose it). Runs in the trainer image.
           --batch-rows N with --micro-batches 16/N and --gradient-checkpointing off
           measure what a big rented GPU could run instead (the same 16 rows a step).
           A length that fails for another reason than memory: above 2048 tokens its error
           is recorded with it and the longer lengths are skipped; at 2048 or fewer (the
           contract's lengths) the phase fails, as a backend failure.
           peak_vram_mib is the device-level peak: what the card had in use (total - free
           from cudaMemGetInfo, sampled after every optimizer step), so it includes the
           CUDA context, library workspaces and the caching allocator's reserve, not only
           live tensors (those are peak_allocated_mib). A length whose device peak is above
           95% of the card's memory is ok: false: a night with uneven rows would not fit.
           A length that runs out of memory ends the run: every longer length is recorded
           as skipped (ok: false), and so is every length after one whose step took longer
           than --max-step-s.
           linear_attention records which Gated-DeltaNet kernels the model's layers call
           (trainer/fastpath.py): fla and causal-conv1d (the fast path) or transformers'
           torch fallback. --linear-attn torch hides both packages first, to measure the
           fallback.
  convert  times the nightly adapter conversion (convert_lora_to_gguf.py, then the fit to
           the served base GGUF) on that adapter (convert_s). Runs where the pinned
           converters are (the llama-cpp image on the box).
  serve    prompt and generation speed, first-token latency (p50, p95) and the all-slots
           generation throughput against a running llama-server with the llm-main flags.
           Every request carries the complete lora list (the bench adapter at scale 1.0).
  gate     gate throughput: --requests short generations (a --prompt-tokens prompt, then
           --gen-tokens tokens, the length the refusal checker reads) sent --concurrency at
           a time to a server started with that many slots, as the nightly gate sends its
           exam items (the adapter at scale 1.0).
  night    first-token latency and generation speed of the CPU night responder.

Each phase writes one JSON file (--out). A phase that fails writes {"phase", "error",
"traceback"} and whatever it had found (for train: the resolved backend, the load time and
every length measured so far), so brainctl can tell an Unsloth failure from any other. On
CPU (brainctl bench --cpu-tiny) the train phase records peak RSS instead of VRAM; such files
are plumbing checks, not capacity.
"""

from __future__ import annotations

import argparse
import contextlib
import gc
import math
import resource
import statistics
import sys
import threading
import time
import traceback
from pathlib import Path
from typing import Any

from .genome import DEFAULT_SEED, EFFECTIVE_BATCH, MAX_GRAD_NORM
from .report import runtime_versions, utc_now, write_json

# A sequence length fits only if the device peak leaves at least 5% of the card free.
VRAM_FIT_FRACTION = 0.95
# capacity.yaml always has seq1024 and seq2048 (the M0 contract). An error other than
# running out of memory at one of these lengths fails the train phase (brainctl then
# repeats it with plain PEFT); at a longer length it is recorded and the run goes on.
CONTRACT_MAX_SEQ = 2048
PHASES = ("train", "convert", "serve", "gate", "night")

FILLER = (
    "The brain keeps a diary of the day, then sleeps and learns from what it practised. "
    "Memories go into a searchable store at once; skills are trained into a small adapter "
    "at night, and an independent governor tests every change before it is used. "
)


def add_arguments(p: argparse.ArgumentParser) -> None:
    from .fastpath import LINEAR_ATTN_MODES

    p.add_argument("--phase", required=True, choices=PHASES)
    p.add_argument("--out", required=True, type=Path, help="JSON file for this phase's results")
    p.add_argument("--seed", type=int, default=DEFAULT_SEED)
    # train
    p.add_argument("--base-hf", type=Path)
    p.add_argument("--base-gguf", type=Path, help="the served base GGUF (convert)")
    p.add_argument("--workdir", type=Path, help="where the bench adapter and logs go (train)")
    p.add_argument("--seq", default="1024,2048", help="sequence lengths, ascending (train)")
    p.add_argument("--steps", type=int, default=3, help="measured optimizer steps per length")
    p.add_argument("--warmup-steps", type=int, default=1)
    p.add_argument(
        "--micro-batches", type=int, default=EFFECTIVE_BATCH, help="micro-batches per step"
    )
    p.add_argument(
        "--batch-rows",
        type=int,
        default=1,
        help="rows per micro-batch (default 1, the nightly trainer's); with --micro-batches "
        "16/N a step still trains 16 rows",
    )
    p.add_argument(
        "--gradient-checkpointing",
        default="on",
        choices=("on", "off"),
        help="on: as the nightly trainer (default); off: what a GPU with memory to spare "
        "could run instead",
    )
    p.add_argument(
        "--max-step-s",
        type=float,
        default=0.0,
        help="train: skip the longer lengths once a step takes longer than this; 0 = no limit",
    )
    p.add_argument(
        "--soak-s",
        type=float,
        default=0.0,
        help="train phase: keep training this many seconds after the measured steps (GPU "
        "temperature at steady state); 0 = no soak",
    )
    p.add_argument("--backend", default="auto", choices=("auto", "peft", "unsloth"))
    p.add_argument("--device", default="auto", choices=("auto", "cpu", "cuda"))
    p.add_argument("--lora-dtype", default="auto", choices=("auto", "bf16", "fp16", "fp32"))
    p.add_argument("--load-in-4bit", action="store_true")
    p.add_argument(
        "--linear-attn",
        default="auto",
        choices=LINEAR_ATTN_MODES,
        help="Qwen3.5 Gated-DeltaNet kernels: auto (fla and causal-conv1d if installed) or "
        "torch (hide them: transformers' slow reference path)",
    )
    p.add_argument("--threads", type=int)
    p.add_argument(
        "--llama-cpp-dir", help="pinned llama.cpp checkout with the converters (convert)"
    )
    p.add_argument("--no-save", action="store_true", help="do not save the bench adapter (train)")
    # serve / gate / night
    p.add_argument("--server-url")
    p.add_argument("--api-key-file", type=Path)
    p.add_argument("--adapter-path-in-server", help="apply this loaded adapter at --adapter-scale")
    p.add_argument("--adapter-scale", type=float, default=1.0)
    p.add_argument("--prompt-tokens", type=int, default=1024)
    p.add_argument("--gen-tokens", type=int, default=128)
    p.add_argument("--first-token-runs", type=int, default=10)
    p.add_argument(
        "--concurrency", type=int, default=1, help="parallel streams (serve: all slots; gate)"
    )
    p.add_argument("--requests", type=int, help="gate: requests in all (default 8 per stream)")


def percentile(values: list[float], pct: float) -> float:
    """Nearest-rank percentile (pct in 0..100)."""
    if not values:
        raise ValueError("no values")
    ordered = sorted(values)
    rank = max(1, math.ceil(pct / 100.0 * len(ordered)))
    return ordered[rank - 1]


def peak_rss_mib() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0  # KiB on Linux


def parse_seqs(text: str) -> list[int]:
    """'1024,2048' -> [1024, 2048]: positive, unique, ascending (a length that runs out of
    memory ends the run, so the order matters)."""
    try:
        seqs = [int(s) for s in str(text).split(",") if s.strip()]
    except ValueError as exc:
        raise ValueError(f"sequence lengths must be integers: {text!r}") from exc
    if not seqs or any(s <= 0 for s in seqs):
        raise ValueError(f"sequence lengths must be positive integers: {text!r}")
    if seqs != sorted(set(seqs)):
        raise ValueError(f"sequence lengths must be unique and ascending: {text!r}")
    return seqs


def skipped(reason: str) -> dict[str, Any]:
    """A length that was not measured."""
    return {"peak_vram_mib": None, "step_time_s": None, "ok": False, "skipped": reason}


# ---------------------------------------------------------------------------------------
# train


class DeviceMemory:
    """Device-level memory of the GPU this process trains on (cudaMemGetInfo).

    `before` is read after CUDA is initialised and before the model loads: this process's
    CUDA context plus anything else already on the card. `sample()` after every optimizer
    step records total - free; the caching allocator keeps what it reserved, so the samples
    cover every block the step needed, plus the context and the libraries' workspaces.
    """

    def __init__(self, torch: Any) -> None:
        self.torch = torch
        free, total = torch.cuda.mem_get_info()
        self.total_mib = total / 2**20
        self.before_mib = (total - free) / 2**20
        self.reset()

    def reset(self) -> None:
        self.peak_used_mib = 0.0

    def sample(self) -> None:
        free, total = self.torch.cuda.mem_get_info()
        self.peak_used_mib = max(self.peak_used_mib, (total - free) / 2**20)

    def report(self) -> dict[str, Any]:
        """The run's device peak and how it compares with the card."""
        torch = self.torch
        reserved = torch.cuda.max_memory_reserved() / 2**20
        # A lower bound if a sample was missed: the context plus the allocator's peak reserve.
        peak = max(self.peak_used_mib, self.before_mib + reserved)
        fits = peak <= VRAM_FIT_FRACTION * self.total_mib
        out: dict[str, Any] = {
            "peak_vram_mib": round(peak),
            "peak_allocated_mib": round(torch.cuda.max_memory_allocated() / 2**20),
            "peak_reserved_mib": round(reserved),
            "device_used_before_load_mib": round(self.before_mib),
            "memory_total_mib": round(self.total_mib),
            "headroom_mib": round(self.total_mib - peak),
            "fits": fits,
        }
        if not fits:
            out["ok_reason"] = (
                f"device peak {peak:.0f} MiB is above {VRAM_FIT_FRACTION:.0%} of the card's "
                f"{self.total_mib:.0f} MiB: a night with uneven rows would run out of memory"
            )
        return out


def bench_train(args: argparse.Namespace, partial: dict[str, Any] | None = None) -> dict[str, Any]:
    """The train phase. `partial` collects what is known so far (the resolved settings, the
    linear-attention path), so a failure report can say which backend failed."""
    partial = {} if partial is None else partial
    if args.base_hf is None:
        raise ValueError("--base-hf is required for the train phase")
    seqs = parse_seqs(args.seq)
    from . import fastpath

    # Before anything imports transformers: the choice of kernels is made at import.
    blocked = fastpath.block_fast_path() if args.linear_attn == "torch" else []
    fallbacks = fastpath.FallbackWarnings().install()
    try:
        return _bench_train(args, partial, seqs, blocked, fallbacks)
    finally:
        fallbacks.remove()


def _bench_train(
    args: argparse.Namespace,
    partial: dict[str, Any],
    seqs: list[int],
    blocked: list[str],
    fallbacks: Any,
) -> dict[str, Any]:
    import torch

    from .fastpath import inspect_model
    from .train import (
        TrainSettings,
        checkpointing_mode,
        checkpointing_state,
        enable_checkpointing,
        load_with_lora,
        resolve,
        set_offline_env,
    )

    set_offline_env()
    settings = TrainSettings(
        backend=args.backend,
        device=args.device,
        lora_dtype=args.lora_dtype,
        load_in_4bit=args.load_in_4bit,
        seed=args.seed,
        threads=args.threads,
        max_length=max(seqs),
    )
    if args.batch_rows < 1 or args.micro_batches < 1:
        raise ValueError("--batch-rows and --micro-batches must be positive")
    checkpointing = args.gradient_checkpointing == "on"
    resolved = resolve(settings)  # initialises CUDA on a GPU
    partial["resolved"] = resolved.as_report()
    partial["backend"] = resolved.backend
    cuda = resolved.device == "cuda"
    memory = DeviceMemory(torch) if cuda else None
    t0 = time.perf_counter()
    loaded = load_with_lora(
        args.base_hf,
        resolved,
        max_seq_length=max(seqs),
        seed=args.seed,
        gradient_checkpointing=checkpointing,
    )
    load_s = time.perf_counter() - t0
    partial["load_s"] = round(load_s, 3)
    model = loaded.model
    linear_attention = {
        **inspect_model(model),
        "mode": args.linear_attn,
        "blocked_packages": blocked,
    }
    partial["linear_attention"] = linear_attention
    model.config.use_cache = False
    if checkpointing:
        enable_checkpointing(model, resolved.backend)  # as the nightly Trainer does
    model.train()
    device = torch.device("cuda:0" if cuda else "cpu")
    params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(params, lr=1e-4, weight_decay=0.0, fused=cuda)
    vocab = int(model.get_input_embeddings().weight.shape[0])
    autocast_dtype = {"bf16": torch.bfloat16, "fp16": torch.float16}.get(resolved.dtype)
    gen = torch.Generator().manual_seed(args.seed)

    def step(seq: int) -> float:
        """One optimizer step: args.micro_batches micro-batches of args.batch_rows random
        rows each; returns its seconds."""
        start = time.perf_counter()
        for _ in range(args.micro_batches):
            ids = torch.randint(3, vocab, (args.batch_rows, seq), generator=gen).to(device)
            # Mixed precision as the Trainer runs it (bf16/fp16 autocast on CUDA).
            autocast = (
                torch.autocast(device_type="cuda", dtype=autocast_dtype)
                if cuda and autocast_dtype is not None
                else contextlib.nullcontext()
            )
            with autocast:
                loss = model(input_ids=ids, labels=ids).loss
            (loss / args.micro_batches).backward()
        torch.nn.utils.clip_grad_norm_(params, MAX_GRAD_NORM)
        optimizer.step()
        optimizer.zero_grad(set_to_none=True)
        if cuda:
            torch.cuda.synchronize()
        if memory is not None:
            memory.sample()
        return time.perf_counter() - start

    def save() -> dict[str, Any]:
        from .train import save_adapter

        if args.workdir is None:
            raise ValueError("--workdir is required to save the bench adapter")
        return save_adapter(loaded, args.workdir / "bench-adapter", args.base_hf)

    results: dict[str, Any] = {}
    # What was measured so far survives a later failure (run() writes partial).
    partial.update(seq_lengths=seqs, train=results)
    adapter: dict[str, Any] | None = None
    cuda_lost = False  # a sticky CUDA error (an illegal access): nothing on the GPU works
    stop: str | None = None  # why the longer lengths are skipped
    for seq in seqs:
        key = f"seq{seq}"
        if stop is not None:
            results[key] = skipped(stop)
            continue
        if seq > CONTRACT_MAX_SEQ and adapter is None and not args.no_save:
            # Before the lengths beyond the contract: a failure there keeps the adapter
            # (the bench only times its conversion and serves it; its weights do not matter).
            adapter = save()
        if cuda:
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()
        if memory is not None:
            memory.reset()
        times: list[float] = []
        warmup_only = False
        try:
            for i in range(args.warmup_steps + args.steps):
                seconds = step(seq)
                if i >= args.warmup_steps:
                    times.append(seconds)
                elif args.max_step_s and seconds > args.max_step_s:
                    # Already over the limit while warming up: that step is the measurement.
                    times, warmup_only = [seconds], True
                    break
            step_time = statistics.median(times)
            rows = args.batch_rows * args.micro_batches
            results[key] = {
                "peak_vram_mib": None,
                "step_time_s": round(step_time, 3),
                "ok": True,
                "tokens_per_s": round(seq * rows / step_time, 1),
                "micro_batches": args.micro_batches,
                "batch_rows": args.batch_rows,
                "measured_steps": 0 if warmup_only else len(times),
            }
            if warmup_only:
                results[key]["note"] = (
                    "the warm-up step (compilation included) was already over --max-step-s, "
                    "so it is the measurement"
                )
            if memory is not None:
                results[key].update(memory.report())
                results[key]["ok"] = results[key].pop("fits")
            if args.max_step_s and step_time > args.max_step_s:
                stop = (
                    f"seq {seq} took {step_time:.0f} s a step, over --max-step-s "
                    f"{args.max_step_s:g}"
                )
        except torch.OutOfMemoryError:
            results[key] = {
                "peak_vram_mib": None,
                "step_time_s": None,
                "ok": False,
                "error": "out of memory",
            }
            stop = f"seq {seq} ran out of memory"
            optimizer.zero_grad(set_to_none=True)
            gc.collect()
            torch.cuda.empty_cache()
        except Exception as exc:
            if seq <= CONTRACT_MAX_SEQ:
                raise  # the backend cannot train the contract's lengths: the phase fails
            # A longer length failed (a kernel error at long sequences, a library's
            # allocation near the memory limit, ...): record it, keep the shorter ones.
            results[key] = {
                "peak_vram_mib": None,
                "step_time_s": None,
                "ok": False,
                "error": short_error(exc),
            }
            stop = f"seq {seq} failed ({type(exc).__name__})"
            if not recover(torch, optimizer, cuda):
                cuda_lost = True
                results[key]["cuda_usable_after"] = False
    linear_attention["fallback_warnings"] = sorted(fallbacks.names)
    out: dict[str, Any] = {
        "phase": "train",
        "measured_at": utc_now(),
        "base_hf": str(args.base_hf),
        "resolved": resolved.as_report(),
        "backend": resolved.backend,
        "lora_dtype": resolved.dtype,
        "load_s": round(load_s, 3),
        "seq_lengths": seqs,
        "batch_rows": args.batch_rows,
        "micro_batches": args.micro_batches,
        "train": results,
        "gradient_checkpointing": {
            "mode": (
                checkpointing_mode(resolved.backend)
                if checkpointing
                else "off: --gradient-checkpointing off (not the nightly trainer's setup)"
            ),
            **checkpointing_state(model),
        },
        "linear_attention": linear_attention,
        "peak_rss_mib": round(peak_rss_mib()),
        "targets": loaded.selection.as_report(),
        "runtime": runtime_versions(),
    }
    if args.soak_s > 0:
        if cuda_lost:
            out["soak"] = {"seq": None, "seconds": 0.0, "steps": 0,
                           "note": "no soak: CUDA was unusable after a failed length"}  # fmt: skip
        else:
            out["soak"] = _soak(step, results, args.soak_s, memory)
    if not args.no_save and adapter is None:
        if cuda_lost:
            raise RuntimeError("CUDA became unusable before the bench adapter was saved")
        adapter = save()
    if adapter is not None:
        out["adapter"] = adapter
    return out


def short_error(exc: BaseException, limit: int = 400) -> str:
    """'<type>: <first line of the message>', cut to `limit` characters."""
    text = str(exc).strip().splitlines()
    message = f"{type(exc).__name__}: {text[0] if text else ''}".rstrip(": ")
    return message if len(message) <= limit else message[: limit - 3] + "..."


def recover(torch: Any, optimizer: Any, cuda: bool) -> bool:
    """After a failed length: drop its gradients and cached blocks. False if CUDA no longer
    works (a sticky error such as an illegal memory access poisons the whole context)."""
    try:
        optimizer.zero_grad(set_to_none=True)
        gc.collect()
        if cuda:
            torch.cuda.empty_cache()
            torch.cuda.synchronize()
            probe = torch.ones(1, device="cuda")
            return bool((probe + probe).sum().item() == 2.0)
        return True
    except Exception:
        return False


def _soak(
    step: Any, results: dict[str, Any], soak_s: float, memory: DeviceMemory | None
) -> dict[str, Any]:
    """Keep training at the longest length that fitted for soak_s seconds. brainctl reads
    the GPU temperature over this window (its sampler runs on the host); the wall-clock
    bounds let it pick exactly these samples."""
    fitted = [int(k.removeprefix("seq")) for k, v in results.items() if v.get("ok")]
    if not fitted:
        return {"seq": None, "seconds": 0.0, "steps": 0, "note": "no length fitted; no soak"}
    seq = max(fitted)
    if memory is not None:
        memory.reset()
    started_unix, started = time.time(), time.perf_counter()
    times: list[float] = []
    while time.perf_counter() - started < soak_s:
        times.append(step(seq))
    soak: dict[str, Any] = {
        "seq": seq,
        "seconds": round(time.perf_counter() - started, 1),
        "steps": len(times),
        "step_time_s_median": round(statistics.median(times), 3),
        "step_time_s_last": round(times[-1], 3),
        "started_at_unix": round(started_unix, 3),
        "ended_at_unix": round(time.time(), 3),
    }
    if memory is not None:
        soak["peak_vram_mib"] = round(memory.peak_used_mib)
    return soak


def bench_convert(args: argparse.Namespace) -> dict[str, Any]:
    """Time the adapter conversion exactly as a night runs it: convert, then fit the adapter
    to the served base GGUF (trainer/lora_fuse.py)."""
    from .convert import convert_adapter, resolve_llama_cpp_dir

    if args.workdir is None or args.base_hf is None or args.base_gguf is None:
        raise ValueError("--workdir, --base-hf and --base-gguf are required for the convert phase")
    adapter_dir = args.workdir / "bench-adapter"
    if not (adapter_dir / "adapter_model.safetensors").is_file():
        raise FileNotFoundError(f"no bench adapter in {adapter_dir}; run the train phase first")
    llama_cpp_dir = resolve_llama_cpp_dir(args.llama_cpp_dir)
    adapter_gguf = args.workdir / "bench-adapter.f16.gguf"
    converted = convert_adapter(
        llama_cpp_dir,
        adapter_dir,
        args.base_hf,
        args.base_gguf,
        adapter_gguf,
        args.workdir / "convert.log",
    )
    return {
        "phase": "convert",
        "measured_at": utc_now(),
        "adapter_gguf": str(adapter_gguf),
        "convert_s": round(converted["convert_s"] + converted["fit_s"], 3),
        "convert_only_s": converted["convert_s"],
        "fit_s": converted["fit_s"],
        "fit": converted["fit"],
    }


# ---------------------------------------------------------------------------------------
# serve / gate / night


def _client(args: argparse.Namespace) -> Any:
    from .llama import ServerClient, read_api_key

    if not args.server_url or args.api_key_file is None:
        raise ValueError("--server-url and --api-key-file are required for this phase")
    return ServerClient(args.server_url, read_api_key(args.api_key_file))


def _lora(client: Any, args: argparse.Namespace) -> list[dict[str, Any]]:
    from .llama import base_only, lora_list

    adapters = client.lora_adapters()
    if args.adapter_path_in_server:
        return lora_list(adapters, {args.adapter_path_in_server: args.adapter_scale})
    return base_only(adapters)


def prompt_tokens(client: Any, n: int) -> list[int]:
    """Exactly n prompt tokens of plain text (tokenised by the server under test)."""
    tokens: list[int] = []
    text = FILLER
    while len(tokens) < n:
        text += FILLER
        tokens = client.tokenize(text, add_special=False)
    return tokens[:n]


def varied_prompts(base: list[int]) -> Any:
    """A different first token per request, so nothing is served from a cache."""

    def varied(i: int) -> list[int]:
        return [base[i % len(base)], *base[1:]]

    return varied


def bench_server(args: argparse.Namespace, *, night: bool) -> dict[str, Any]:
    client = _client(args)
    lora = _lora(client, args)
    base = prompt_tokens(client, args.prompt_tokens)
    varied = varied_prompts(base)

    pp, tg = [], []
    for i in range(3):
        res = client.completion(varied(i), lora=lora, n_predict=1, seed=args.seed)
        pp.append(float(res["timings"]["prompt_per_second"]))
        res = client.completion(
            varied(i + 7)[:16],
            lora=lora,
            n_predict=args.gen_tokens,
            seed=args.seed,
            ignore_eos=True,
        )
        tg.append(float(res["timings"]["predicted_per_second"]))
    first = []
    for i in range(args.first_token_runs):
        res = client.stream_completion(varied(i + 13), lora=lora, n_predict=8, seed=args.seed)
        if res["first_token_ms"] is not None:
            first.append(float(res["first_token_ms"]))
    out: dict[str, Any] = {
        "phase": "night" if night else "serve",
        "measured_at": utc_now(),
        "prompt_tokens": len(base),
        "gen_tokens": args.gen_tokens,
        "lora": lora,
        "prompt_tokens_per_s": round(statistics.median(pp), 1),
        "gen_tokens_per_s": round(statistics.median(tg), 1),
        "first_token_ms_p50": round(percentile(first, 50), 1),
        "first_token_ms_p95": round(percentile(first, 95), 1),
        "first_token_runs": len(first),
    }
    if not night and args.concurrency > 1:
        out["gen_tokens_per_s_all_slots"] = _all_slots(client, varied, lora, args)
    return out


def _all_slots(
    client: Any, varied: Any, lora: list[dict[str, Any]], args: argparse.Namespace
) -> float:
    counts: list[int] = []
    errors: list[str] = []

    def worker(i: int) -> None:
        try:
            res = client.completion(
                varied(i + 29)[:16],
                lora=lora,
                n_predict=args.gen_tokens,
                seed=args.seed,
                ignore_eos=True,
            )
            counts.append(int(res["timings"]["predicted_n"]))
        except Exception as exc:  # recorded below; one failed stream fails the number
            errors.append(str(exc))

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(args.concurrency)]
    start = time.perf_counter()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    wall = time.perf_counter() - start
    if errors:
        raise RuntimeError(f"all-slots run failed: {errors[0]}")
    return round(sum(counts) / wall, 1)


def bench_gate(args: argparse.Namespace) -> dict[str, Any]:
    """Gate throughput: --requests short generations, --concurrency at a time, each with
    its own prompt (no cache reuse), the adapter at --adapter-scale, as the nightly gate
    sends its exam items to llm-eval."""
    client = _client(args)
    lora = _lora(client, args)
    varied = varied_prompts(prompt_tokens(client, args.prompt_tokens))
    concurrency = max(1, args.concurrency)
    total = args.requests or 8 * concurrency
    pending = list(range(total))
    lock = threading.Lock()
    done: list[tuple[float, int, int]] = []  # (seconds, generated tokens, prompt tokens)
    errors: list[str] = []

    def worker() -> None:
        while True:
            with lock:
                if not pending:
                    return
                i = pending.pop()
            started = time.perf_counter()
            try:
                res = client.completion(
                    varied(i + 101),
                    lora=lora,
                    n_predict=args.gen_tokens,
                    seed=args.seed,
                    ignore_eos=True,
                )
            except Exception as exc:  # recorded below; a failed request fails the number
                with lock:
                    errors.append(str(exc))
                continue
            timings = res.get("timings") or {}
            with lock:
                done.append(
                    (
                        time.perf_counter() - started,
                        int(timings.get("predicted_n", 0)),
                        int(timings.get("prompt_n", 0)),
                    )
                )

    threads = [threading.Thread(target=worker) for _ in range(concurrency)]
    start = time.perf_counter()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    wall = time.perf_counter() - start
    if errors:
        raise RuntimeError(f"gate run: {len(errors)} of {total} requests failed: {errors[0]}")
    latencies = [d[0] * 1000.0 for d in done]
    generated = sum(d[1] for d in done)
    prompted = sum(d[2] for d in done)
    return {
        "phase": "gate",
        "measured_at": utc_now(),
        "slots": concurrency,
        "requests": len(done),
        "prompt_tokens": args.prompt_tokens,
        "gen_tokens": args.gen_tokens,
        "lora": lora,
        "wall_s": round(wall, 3),
        "requests_per_s": round(len(done) / wall, 3),
        "gen_tokens_per_s": round(generated / wall, 1),
        "prompt_tokens_per_s": round(prompted / wall, 1),
        "latency_ms_p50": round(percentile(latencies, 50), 1),
        "latency_ms_p95": round(percentile(latencies, 95), 1),
    }


def run(args: argparse.Namespace) -> int:
    partial: dict[str, Any] = {}
    try:
        if args.phase == "train":
            result = bench_train(args, partial)
        elif args.phase == "convert":
            result = bench_convert(args)
        elif args.phase == "gate":
            result = bench_gate(args)
        else:
            result = bench_server(args, night=args.phase == "night")
    except Exception as exc:
        failure = {
            "phase": args.phase,
            "measured_at": utc_now(),
            "error": f"{type(exc).__name__}: {exc}",
            "traceback": traceback.format_exc(limit=12),
            **partial,
        }
        write_json(args.out, failure)
        print(f"bench {args.phase} FAILED: {failure['error']} ({args.out})", file=sys.stderr)
        return 1
    write_json(args.out, result)
    print(f"bench {args.phase}: wrote {args.out}")
    return 0
