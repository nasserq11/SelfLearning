"""One phase of the capacity bench; `brainctl bench` runs the phases and writes
config/capacity.yaml (docs/PLAN.md, sections 13 and 14).

  train    peak VRAM (torch.cuda.max_memory_allocated) and the time of one optimizer step
           (effective batch 16 = 1 x 16 micro-batches) at each sequence length, with the
           LoRA genome and gradient checkpointing; then the adapter is saved to
           <workdir>/bench-adapter. Runs in the trainer image.
  convert  times convert_lora_to_gguf.py on that adapter (convert_s). Runs where the
           pinned converters are (the llama-cpp image on the box).
  serve    prompt and generation speed, first-token latency (p50, p95) and the all-slots
         generation throughput against a running llama-server with the llm-main flags.
         Every request carries the complete lora list (the bench adapter at scale 1.0).
  night  first-token latency and generation speed of the CPU night responder.

Each phase writes one JSON file (--out). On CPU (brainctl bench --cpu-tiny) the train
phase records peak RSS instead of VRAM; such files are plumbing checks, not capacity.
"""

from __future__ import annotations

import argparse
import contextlib
import gc
import math
import resource
import statistics
import threading
import time
from pathlib import Path
from typing import Any

from .genome import DEFAULT_SEED, EFFECTIVE_BATCH, MAX_GRAD_NORM
from .report import runtime_versions, utc_now, write_json

FILLER = (
    "The brain keeps a diary of the day, then sleeps and learns from what it practised. "
    "Memories go into a searchable store at once; skills are trained into a small adapter "
    "at night, and an independent governor tests every change before it is used. "
)


def add_arguments(p: argparse.ArgumentParser) -> None:
    p.add_argument("--phase", required=True, choices=("train", "convert", "serve", "night"))
    p.add_argument("--out", required=True, type=Path, help="JSON file for this phase's results")
    p.add_argument("--seed", type=int, default=DEFAULT_SEED)
    # train
    p.add_argument("--base-hf", type=Path)
    p.add_argument("--workdir", type=Path, help="where the bench adapter and logs go (train)")
    p.add_argument("--seq", default="1024,2048", help="sequence lengths (train)")
    p.add_argument("--steps", type=int, default=3, help="measured optimizer steps per length")
    p.add_argument("--warmup-steps", type=int, default=1)
    p.add_argument(
        "--micro-batches", type=int, default=EFFECTIVE_BATCH, help="micro-batches per step"
    )
    p.add_argument("--backend", default="auto", choices=("auto", "peft", "unsloth"))
    p.add_argument("--device", default="auto", choices=("auto", "cpu", "cuda"))
    p.add_argument("--lora-dtype", default="auto", choices=("auto", "bf16", "fp16", "fp32"))
    p.add_argument("--load-in-4bit", action="store_true")
    p.add_argument("--threads", type=int)
    p.add_argument(
        "--llama-cpp-dir", help="pinned llama.cpp checkout with the converters (convert)"
    )
    p.add_argument("--no-save", action="store_true", help="do not save the bench adapter (train)")
    # serve / night
    p.add_argument("--server-url")
    p.add_argument("--api-key-file", type=Path)
    p.add_argument("--adapter-path-in-server", help="apply this loaded adapter at --adapter-scale")
    p.add_argument("--adapter-scale", type=float, default=1.0)
    p.add_argument("--prompt-tokens", type=int, default=1024)
    p.add_argument("--gen-tokens", type=int, default=128)
    p.add_argument("--first-token-runs", type=int, default=10)
    p.add_argument(
        "--concurrency", type=int, default=1, help="parallel streams for all-slots throughput"
    )


def percentile(values: list[float], pct: float) -> float:
    """Nearest-rank percentile (pct in 0..100)."""
    if not values:
        raise ValueError("no values")
    ordered = sorted(values)
    rank = max(1, math.ceil(pct / 100.0 * len(ordered)))
    return ordered[rank - 1]


def peak_rss_mib() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0  # KiB on Linux


# ---------------------------------------------------------------------------------------
# train


def bench_train(args: argparse.Namespace) -> dict[str, Any]:
    import torch

    from .train import TrainSettings, load_with_lora, resolve, set_offline_env

    if args.base_hf is None:
        raise ValueError("--base-hf is required for the train phase")
    set_offline_env()
    seqs = [int(s) for s in str(args.seq).split(",") if s.strip()]
    settings = TrainSettings(
        backend=args.backend,
        device=args.device,
        lora_dtype=args.lora_dtype,
        load_in_4bit=args.load_in_4bit,
        seed=args.seed,
        threads=args.threads,
        max_length=max(seqs),
    )
    resolved = resolve(settings)
    t0 = time.perf_counter()
    loaded = load_with_lora(args.base_hf, resolved, max_seq_length=max(seqs), seed=args.seed)
    load_s = time.perf_counter() - t0
    model = loaded.model
    model.config.use_cache = False
    if resolved.backend == "peft":
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    model.train()
    cuda = resolved.device == "cuda"
    device = torch.device("cuda:0" if cuda else "cpu")
    params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(params, lr=1e-4, weight_decay=0.0, fused=cuda)
    vocab = int(model.get_input_embeddings().weight.shape[0])
    autocast_dtype = {"bf16": torch.bfloat16, "fp16": torch.float16}.get(resolved.dtype)
    gen = torch.Generator().manual_seed(args.seed)
    results: dict[str, Any] = {}
    for seq in seqs:
        key = f"seq{seq}"
        if cuda:
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()
        times: list[float] = []
        try:
            for step in range(args.warmup_steps + args.steps):
                start = time.perf_counter()
                for _ in range(args.micro_batches):
                    ids = torch.randint(3, vocab, (1, seq), generator=gen).to(device)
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
                if step >= args.warmup_steps:
                    times.append(time.perf_counter() - start)
            step_time = statistics.median(times)
            results[key] = {
                "peak_vram_mib": round(torch.cuda.max_memory_allocated() / 2**20) if cuda else None,
                "step_time_s": round(step_time, 3),
                "ok": True,
                "peak_reserved_mib": round(torch.cuda.max_memory_reserved() / 2**20)
                if cuda
                else None,
                "tokens_per_s": round(seq * args.micro_batches / step_time, 1),
                "micro_batches": args.micro_batches,
                "measured_steps": len(times),
            }
        except torch.OutOfMemoryError:
            results[key] = {
                "peak_vram_mib": None,
                "step_time_s": None,
                "ok": False,
                "error": "out of memory",
            }
            optimizer.zero_grad(set_to_none=True)
            gc.collect()
            torch.cuda.empty_cache()
    out: dict[str, Any] = {
        "phase": "train",
        "measured_at": utc_now(),
        "base_hf": str(args.base_hf),
        "resolved": resolved.as_report(),
        "lora_dtype": resolved.dtype,
        "load_s": round(load_s, 3),
        "train": results,
        "peak_rss_mib": round(peak_rss_mib()),
        "targets": loaded.selection.as_report(),
        "runtime": runtime_versions(),
    }
    if not args.no_save:
        from .train import save_adapter

        if args.workdir is None:
            raise ValueError("--workdir is required to save the bench adapter")
        out["adapter"] = save_adapter(loaded, args.workdir / "bench-adapter", args.base_hf)
    return out


def bench_convert(args: argparse.Namespace) -> dict[str, Any]:
    """Time the adapter conversion exactly as a night runs it."""
    from .convert import lora_command, resolve_llama_cpp_dir, run_logged

    if args.workdir is None or args.base_hf is None:
        raise ValueError("--workdir and --base-hf are required for the convert phase")
    adapter_dir = args.workdir / "bench-adapter"
    if not (adapter_dir / "adapter_model.safetensors").is_file():
        raise FileNotFoundError(f"no bench adapter in {adapter_dir}; run the train phase first")
    llama_cpp_dir = resolve_llama_cpp_dir(args.llama_cpp_dir)
    adapter_gguf = args.workdir / "bench-adapter.f16.gguf"
    cmd = lora_command(llama_cpp_dir, adapter_dir, args.base_hf, adapter_gguf, outtype="f16")
    seconds = run_logged(cmd, args.workdir / "convert.log")
    return {
        "phase": "convert",
        "measured_at": utc_now(),
        "adapter_gguf": str(adapter_gguf),
        "convert_s": round(seconds, 3),
    }


# ---------------------------------------------------------------------------------------
# serve / night


def _client(args: argparse.Namespace) -> Any:
    from .llama import ServerClient, read_api_key

    if not args.server_url or args.api_key_file is None:
        raise ValueError("--server-url and --api-key-file are required for this phase")
    return ServerClient(args.server_url, read_api_key(args.api_key_file))


def prompt_tokens(client: Any, n: int) -> list[int]:
    """Exactly n prompt tokens of plain text (tokenised by the server under test)."""
    tokens: list[int] = []
    text = FILLER
    while len(tokens) < n:
        text += FILLER
        tokens = client.tokenize(text, add_special=False)
    return tokens[:n]


def bench_server(args: argparse.Namespace, *, night: bool) -> dict[str, Any]:
    from .llama import base_only, lora_list

    client = _client(args)
    adapters = client.lora_adapters()
    if args.adapter_path_in_server:
        lora = lora_list(adapters, {args.adapter_path_in_server: args.adapter_scale})
    else:
        lora = base_only(adapters)
    base = prompt_tokens(client, args.prompt_tokens)

    def varied(i: int) -> list[int]:
        # A different first token per request, so nothing is served from a cache.
        return [base[i % len(base)], *base[1:]]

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


def run(args: argparse.Namespace) -> int:
    if args.phase == "train":
        result = bench_train(args)
    elif args.phase == "convert":
        result = bench_convert(args)
    else:
        result = bench_server(args, night=args.phase == "night")
    write_json(args.out, result)
    print(f"bench {args.phase}: wrote {args.out}")
    return 0
