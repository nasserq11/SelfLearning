"""brainctl: SelfLearning's command-line tool (docs/PLAN.md, section 12).

M0 commands:
  smoke-test   the LoRA compatibility smoke test of one base model
  bench        the capacity bench; writes config/capacity.yaml
  versions     print infra/versions.lock
  selftest     arrives in M1

Runners (--runner): `docker` runs the pinned images named in infra/versions.lock
[local_images] (the brain VM); `local` runs `python -m trainer` with this Python and a
local llama.cpp build (the cloud container, or a shell inside an image). `auto` picks
docker when the docker CLI works and the trainer image exists, else local.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from .paths import (
    CAPACITY_FILE,
    LOCK_FILE,
    MODELS_DIR,
    RUN_DIR,
    TIER_FILE,
    find_repo_root,
    gguf_path,
    hf_dir,
)
from .schemas import TIERS, SchemaError, TierFile, load_tier
from .versions import LockError, format_lock, llama_pin, load_lock

EXIT_NOT_YET = 3  # the command exists but its milestone has not been built yet


def _stamp() -> str:
    return dt.datetime.now(dt.UTC).strftime("%Y%m%dT%H%M%SZ")


def _runner_args(p: argparse.ArgumentParser) -> None:
    g = p.add_argument_group("where it runs")
    g.add_argument("--runner", choices=("auto", "local", "docker"), default="auto")
    g.add_argument("--models-dir", type=Path, default=MODELS_DIR, help=f"default {MODELS_DIR}")
    g.add_argument(
        "--run-dir", type=Path, default=RUN_DIR, help=f"work and report files (default {RUN_DIR})"
    )
    g.add_argument(
        "--llama-cpp-dir", help="local: the pinned llama.cpp checkout with the converters"
    )
    g.add_argument("--llama-bin-dir", type=Path, help="local: directory holding llama-server")
    g.add_argument("--python", help="local: a Python with the trainer group (default: this one)")
    g.add_argument(
        "--convert-python",
        help="local: a Python for the converters (default: --python), e.g. with llama.cpp pins",
    )
    g.add_argument("--trainer-image", help="docker: overrides [local_images].trainer")
    g.add_argument("--trainer-peft-image", help="docker: overrides [local_images].trainer_peft")
    g.add_argument("--llama-image", help="docker: overrides [local_images].llama_cpp_cuda")
    g.add_argument("--llama-cpu-image", help="docker: overrides [local_images].llama_cpp_cpu")
    g.add_argument("--docker-user", help="docker: uid:gid inside the containers (default: yours)")
    g.add_argument(
        "--no-mount-code", action="store_true", help="docker: use the trainer/ baked into the image"
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="brainctl", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--repo", help="repo checkout (default: found automatically, else /opt/selflearning)"
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="print the commands instead of running them"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    v = sub.add_parser("versions", help="print infra/versions.lock")
    v.add_argument("--lock", type=Path, help="default <repo>/infra/versions.lock")
    v.add_argument("--json", action="store_true", help="print the parsed file as JSON")
    v.add_argument("--raw", action="store_true", help="print the file as it is")

    sub.add_parser("selftest", help="the end-to-end self test (arrives in M1)")

    s = sub.add_parser("smoke-test", help="LoRA compatibility smoke test (ping -> pong-7f3a)")
    _runner_args(s)
    s.add_argument(
        "--model",
        help="name under models/hf and models/gguf (default qwen3.5-2b unless --base-hf is given)",
    )
    s.add_argument("--base-hf", type=Path, help="default <models-dir>/hf/<model>")
    s.add_argument(
        "--base-gguf", type=Path,
        help="served base GGUF (default <models-dir>/gguf/<model>/<model>-<quant>.gguf if it "
        "exists, else the base is converted to f16 in the work directory)",
    )  # fmt: skip
    s.add_argument("--quant", default="Q8_0", help="quant of the served GGUF (default Q8_0)")
    s.add_argument("--format", choices=("auto", "chat", "raw"), default="auto")
    s.add_argument("--lr", type=float, help="smoke-test learning rate (trainer default 1e-3)")
    s.add_argument("--backend", choices=("auto", "unsloth", "peft"), default="auto")
    s.add_argument("--engine", choices=("hf", "trl"), default="hf")
    s.add_argument(
        "--lora-dtype",
        choices=("auto", "bf16", "fp16", "fp32"),
        help="default: tier file, else auto",
    )
    s.add_argument("--load-in-4bit", action="store_true")
    s.add_argument("--seed", type=int)
    s.add_argument("--threads", type=int)
    s.add_argument("--server-ctx", type=int, default=1024)
    s.add_argument(
        "--server-on",
        choices=("auto", "gpu", "cpu"),
        default="auto",
        help="where llama-server runs (auto: GPU with the docker runner, CPU with local)",
    )
    s.add_argument(
        "--no-fallback", action="store_true", help="do not retry in the plain PEFT/TRL image"
    )
    s.add_argument("--workdir", type=Path, help="default <run-dir>/smoke/<model>-<UTC time>")

    b = sub.add_parser("bench", help="capacity bench: writes config/capacity.yaml")
    _runner_args(b)
    b.add_argument("--models", default="qwen3.5-2b,qwen3.5-4b")
    b.add_argument(
        "--cpu-tiny",
        action="store_true",
        help="tiny random model on CPU; writes a file marked not real",
    )
    b.add_argument(
        "--out", type=Path, help="default <repo>/config/capacity.yaml (cpu-tiny: the run directory)"
    )
    b.add_argument("--tier", choices=TIERS, help="default: config/tier.yaml, else from nvidia-smi")
    b.add_argument("--quant", default="Q8_0", help="served quant of the base models")
    b.add_argument(
        "--night",
        default="qwen3.5-0.8b:Q4_K_M,qwen3.5-2b:Q4_K_M",
        help="night-responder candidates as model:quant; the first is the night_responder "
        "entry; none: skip it (night_responder: null)",
    )
    b.add_argument("--night-threads", type=int, default=4)
    b.add_argument(
        "--steps", type=int, default=3, help="measured optimizer steps per sequence length"
    )
    b.add_argument("--prompt-tokens", type=int, default=1024)
    b.add_argument("--gen-tokens", type=int, default=128)
    b.add_argument("--first-token-runs", type=int, default=10)
    b.add_argument(
        "--lora-dtype", choices=("auto", "bf16", "fp16"), help="default: tier file, else auto"
    )
    b.add_argument(
        "--backend",
        choices=("auto", "unsloth", "peft"),
        default="auto",
        help="auto: the Unsloth image, repeated in the PEFT/TRL image if it fails; peft: the "
        "PEFT/TRL image only (use it if the smoke test passed only on that path)",
    )
    b.add_argument(
        "--no-fallback", action="store_true", help="do not repeat a failed train phase with peft"
    )
    b.add_argument(
        "--apply-power-limit",
        action="store_true",
        help="root: set 85%% of the default limit while training",
    )
    b.add_argument("--power-pct", type=float, default=85.0)
    b.add_argument(
        "--soak-minutes",
        type=float,
        default=10.0,
        help="with --apply-power-limit: train this long at the end of the last model for the "
        "steady-state temperature (default 10; 0 = no soak, temp_c_at_85pct_power stays null)",
    )
    b.add_argument("--threads", type=int)
    m = b.add_argument_group("more measurements (a test rental uses them)")
    m.add_argument(
        "--seqs",
        default="1024,2048",
        help="training sequence lengths, ascending; must include 1024 and 2048 (default "
        "1024,2048). A length that runs out of memory skips the longer ones",
    )
    m.add_argument(
        "--max-step-s",
        type=float,
        default=0.0,
        help="skip the longer lengths once a training step takes longer than this (0 = never)",
    )
    m.add_argument(
        "--linear-attn",
        choices=("auto", "torch"),
        default="auto",
        help="Qwen3.5's Gated-DeltaNet kernels for the measured run: auto (fla and "
        "causal-conv1d if installed) or torch (the slow reference path)",
    )
    m.add_argument(
        "--compare-backends",
        action="store_true",
        help="also measure the other trainer backend (plain PEFT next to Unsloth): train_variants",
    )
    m.add_argument(
        "--compare-linear-attn",
        action="store_true",
        help="also measure with the linear-attention kernels forced to the torch fallback",
    )
    m.add_argument(
        "--compare-steps",
        type=int,
        default=1,
        help="measured steps per length of the torch-fallback comparison (default 1)",
    )
    m.add_argument(
        "--compare-batch",
        type=int,
        default=0,
        metavar="ROWS",
        help="also measure ROWS rows per micro-batch (16/ROWS micro-batches, still 16 rows a "
        "step) without gradient checkpointing: what a GPU with memory to spare could run "
        "(1, 2, 4, 8 or 16; default 0: no such run)",
    )
    m.add_argument(
        "--gate-slots",
        default="4",
        help="gate throughput at these llama-server slot counts, e.g. 4,16 (default 4, "
        "llm-eval's -np 4); none: no gate measurement",
    )
    m.add_argument("--gate-requests-per-slot", type=int, default=8)
    m.add_argument("--gate-prompt-tokens", type=int, default=512)
    m.add_argument("--gate-gen-tokens", type=int, default=48)
    m.add_argument(
        "--night-estimate",
        action="store_true",
        help="add night_estimate per model: a learning night computed from the measured rates",
    )
    m.add_argument(
        "--night-tokens",
        default="600000,3000000",
        help="training tokens of a night for the estimate (default 0.6M and 3.0M)",
    )
    m.add_argument(
        "--night-gate-requests",
        type=int,
        default=7000,
        help="gate requests of a night for the estimate (default 7000)",
    )
    return parser


# ---------------------------------------------------------------------------------------


def _lock(repo: Path) -> dict:
    path = repo / LOCK_FILE
    return load_lock(path) if path.is_file() else {}


def _tier(repo: Path, out=print) -> TierFile | None:
    path = repo / TIER_FILE
    if not path.is_file():
        return None
    try:
        return load_tier(path)
    except SchemaError as exc:
        out(f"warning: ignoring {path}: {exc}")
        return None


def _docker_status(image: str | None) -> tuple[bool, str]:
    """Whether the docker runner can work here, and if not, why."""
    if shutil.which("docker") is None:
        return False, "no docker CLI"
    if not image:
        return False, "no trainer image named in infra/versions.lock [local_images]"
    proc = subprocess.run(
        ["docker", "image", "inspect", image], capture_output=True, text=True, check=False
    )
    if proc.returncode != 0:
        why = (proc.stderr.strip().splitlines() or ["unknown error"])[-1]
        return False, f"`docker image inspect {image}` failed: {why}"
    return True, "ok"


def make_runner(args: argparse.Namespace, repo: Path, lock: dict):
    from .runners import DockerRunner, Images, LocalRunner

    kind = args.runner
    if kind == "auto":
        image = args.trainer_image or lock.get("local_images", {}).get("trainer")
        works, why = _docker_status(image)
        kind = "docker" if works else "local"
        if not works and shutil.which("docker"):
            print(
                f"note: using the local runner ({why}); build the images with docker/build.sh, "
                "or pass --runner local / --runner docker",
                file=sys.stderr,
            )
    if kind == "docker":
        images = Images.from_lock(
            lock,
            trainer=args.trainer_image,
            trainer_peft=args.trainer_peft_image,
            llama_cuda=args.llama_image,
            llama_cpu=args.llama_cpu_image,
        )
        return DockerRunner(
            repo,
            images=images,
            user=args.docker_user,
            mount_code=not args.no_mount_code,
            dry_run=args.dry_run,
        )
    bin_dir = args.llama_bin_dir
    if bin_dir is None and os.environ.get("SL_LLAMA_BIN_DIR"):
        bin_dir = Path(os.environ["SL_LLAMA_BIN_DIR"])
    if bin_dir is None and shutil.which("llama-server"):
        bin_dir = Path(shutil.which("llama-server")).parent  # type: ignore[arg-type]
    return LocalRunner(
        repo,
        python=args.python,
        convert_python=args.convert_python,
        llama_bin_dir=bin_dir,
        dry_run=args.dry_run,
    )


def cmd_versions(args: argparse.Namespace, repo: Path) -> int:
    path = args.lock or repo / LOCK_FILE
    if args.raw:
        print(path.read_text(encoding="utf-8"), end="")
        return 0
    lock = load_lock(path)
    print(json.dumps(lock, indent=2, default=str) if args.json else format_lock(lock, path))
    return 0


def cmd_selftest(args: argparse.Namespace, repo: Path) -> int:
    print(
        "brainctl selftest arrives in milestone M1 (nervous system and a text assistant with "
        "memory). In M0, check the box with `brainctl smoke-test` and `brainctl bench`.",
        file=sys.stderr,
    )
    return EXIT_NOT_YET


def _under(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def cmd_smoke(args: argparse.Namespace, repo: Path) -> int:
    from .smoke_cmd import SmokeOptions, smoke_test

    lock = _lock(repo)
    runner = make_runner(args, repo, lock)
    tier = _tier(repo, runner.out)
    models_dir = args.models_dir.absolute()
    model = args.model or (None if args.base_hf else "qwen3.5-2b")
    base_hf = (args.base_hf or hf_dir(models_dir, str(model))).absolute()
    base_gguf = args.base_gguf.absolute() if args.base_gguf else None
    if base_gguf is None and model is not None:
        # The served GGUF built by fetch-models.sh from the same HF copy, if it exists.
        candidate = gguf_path(models_dir, model, args.quant)
        base_gguf = candidate if candidate.is_file() else None
    if not runner.dry_run and not (base_hf / "config.json").is_file():
        raise FileNotFoundError(
            f"{base_hf} holds no config.json; fetch the model or pass --base-hf"
        )
    ro = [p for p in (base_hf, base_gguf) if p is not None]
    if all(_under(p, models_dir) for p in ro):
        mounts_ro = [models_dir]
    else:
        mounts_ro = [base_hf] + ([base_gguf.parent] if base_gguf is not None else [])
    name = model or base_hf.name
    workdir = (args.workdir or args.run_dir / "smoke" / f"{name}-{_stamp()}").absolute()
    # Only values measured in the brain VM count; a host-only file holds provisional ones.
    measured = tier is not None and tier.measured()
    lora_dtype = args.lora_dtype or (tier.lora_dtype if measured and tier.lora_dtype else "auto")
    opts = SmokeOptions(
        name=name,
        base_hf=base_hf,
        base_gguf=base_gguf.absolute() if base_gguf is not None else None,
        workdir=workdir,
        mounts_ro=mounts_ro,
        fmt=args.format,
        lr=args.lr,
        backend=args.backend,
        engine=args.engine,
        lora_dtype=lora_dtype,
        load_in_4bit=args.load_in_4bit,
        seed=args.seed,
        threads=args.threads,
        llama_cpp_dir=args.llama_cpp_dir or os.environ.get("SL_LLAMA_CPP_DIR"),
        expected_commit=llama_pin(lock)[1],
        gpu_server=runner.kind == "docker" if args.server_on == "auto" else args.server_on == "gpu",
        server_ctx=args.server_ctx,
        fallback=not args.no_fallback,
    )
    runner.out(f"smoke test of {name} ({runner.kind} runner), work directory {workdir}")
    return smoke_test(runner, opts)


def _night_candidates(text: str) -> tuple[tuple[str, str], ...]:
    if text.strip().lower() == "none":
        return ()
    pairs = []
    for item in (part.strip() for part in text.split(",")):
        model, sep, quant = item.partition(":")
        if not item or not sep or not model or not quant:
            raise ValueError(f"--night wants model:quant[,model:quant...], got {text!r}")
        pairs.append((model, quant))
    return tuple(pairs)


def _night_tokens(text: str) -> tuple[int, ...]:
    try:
        values = tuple(int(float(s)) for s in text.split(",") if s.strip())
    except ValueError as exc:
        raise ValueError(f"--night-tokens wants numbers like 600000,3000000, got {text!r}") from exc
    if not values or any(v <= 0 for v in values):
        raise ValueError(f"--night-tokens wants positive numbers, got {text!r}")
    return values


def cmd_bench(args: argparse.Namespace, repo: Path) -> int:
    from .bench_cmd import BenchOptions, check_batch_rows, parse_counts, parse_seqs, run_bench

    # Checked before anything runs: a bad list would otherwise fail after hours.
    seqs = parse_seqs(args.seqs)
    gate_slots = parse_counts(args.gate_slots, "--gate-slots")
    night_tokens = _night_tokens(args.night_tokens)
    compare_batch = check_batch_rows(args.compare_batch)
    for flag, value in (
        ("--compare-steps", args.compare_steps),
        ("--gate-requests-per-slot", args.gate_requests_per_slot),
        ("--gate-prompt-tokens", args.gate_prompt_tokens),
        ("--gate-gen-tokens", args.gate_gen_tokens),
        ("--night-gate-requests", args.night_gate_requests),
    ):
        if value <= 0:
            raise ValueError(f"{flag} must be positive, got {value}")
    lock = _lock(repo)
    runner = make_runner(args, repo, lock)
    tier = _tier(repo, runner.out)
    measured = tier is not None and tier.measured()  # provisional host values do not count
    run_root = (args.run_dir / "bench" / _stamp()).absolute()
    if args.cpu_tiny:
        out = args.out or run_root / "capacity.cpu-tiny.yaml"
    else:
        out = args.out or repo / CAPACITY_FILE
    opts = BenchOptions(
        models=[m.strip() for m in args.models.split(",") if m.strip()],
        models_dir=args.models_dir.absolute(),
        run_root=run_root,
        out=out.absolute(),
        tier=args.tier or (tier.tier if measured else None),
        lora_dtype=args.lora_dtype or (tier.lora_dtype if measured and tier.lora_dtype else "auto"),
        backend=args.backend,
        quant=args.quant,
        night=_night_candidates(args.night),
        night_threads=args.night_threads,
        steps=args.steps,
        prompt_tokens=args.prompt_tokens,
        gen_tokens=args.gen_tokens,
        first_token_runs=args.first_token_runs,
        cpu_tiny=args.cpu_tiny,
        threads=args.threads,
        llama_cpp_dir=args.llama_cpp_dir or os.environ.get("SL_LLAMA_CPP_DIR"),
        expected_commit=llama_pin(lock)[1],
        apply_power_limit=args.apply_power_limit,
        power_pct=args.power_pct,
        soak_minutes=max(0.0, args.soak_minutes),
        fallback=not args.no_fallback,
        seqs=seqs,
        linear_attn=args.linear_attn,
        compare_backends=args.compare_backends,
        compare_linear_attn=args.compare_linear_attn,
        compare_steps=args.compare_steps,
        compare_batch=compare_batch,
        max_step_s=max(0.0, args.max_step_s),
        gate_slots=gate_slots,
        gate_requests_per_slot=args.gate_requests_per_slot,
        gate_prompt_tokens=args.gate_prompt_tokens,
        gate_gen_tokens=args.gate_gen_tokens,
        night_estimate=args.night_estimate,
        night_tokens=night_tokens,
        night_gate_requests=args.night_gate_requests,
    )
    runner.out(f"bench ({runner.kind} runner), work directory {run_root}")
    return run_bench(runner, opts)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        repo = find_repo_root(args.repo)
        if args.command == "versions":
            return cmd_versions(args, repo)
        if args.command == "selftest":
            return cmd_selftest(args, repo)
        if args.command == "smoke-test":
            return cmd_smoke(args, repo)
        return cmd_bench(args, repo)
    except (OSError, ValueError, RuntimeError, LockError, SchemaError) as exc:
        print(f"brainctl: error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
