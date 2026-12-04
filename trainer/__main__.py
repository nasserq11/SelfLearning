"""python -m trainer {smoke,bench,tiny,convert-base,convert-adapter} ..."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m trainer", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    from . import bench, smoke
    from .tiny import ARCHS

    smoke.add_arguments(sub.add_parser("smoke", help="the LoRA compatibility smoke test"))
    bench.add_arguments(sub.add_parser("bench", help="one phase of the capacity bench"))
    tiny = sub.add_parser("tiny", help="build a tiny random test model (no downloads)")
    tiny.add_argument("--out", type=Path, required=True)
    tiny.add_argument("--arch", choices=ARCHS, default="llama")
    tiny.add_argument("--seed", type=int, default=0)
    tiny.add_argument("--no-chat-template", action="store_true")
    tiny.add_argument("--force", action="store_true", help="rebuild even if the manifest matches")
    conv = sub.add_parser(
        "convert-base", help="HF dir -> GGUF with the pinned convert_hf_to_gguf.py"
    )
    conv.add_argument("--hf", type=Path, required=True)
    conv.add_argument("--out", type=Path, required=True)
    conv.add_argument("--outtype", default="f16", help="f16, bf16, q8_0, ... (default f16)")
    conv.add_argument("--llama-cpp-dir")
    conv.add_argument(
        "--spm-vocab",
        action="store_true",
        help="tiny test models only: vocabulary from tokenizer.model (trainer/spm_convert.py)",
    )
    lora = sub.add_parser(
        "convert-adapter",
        help="PEFT adapter -> f16 GGUF fitted to the served base GGUF (the nightly conversion)",
    )
    lora.add_argument("--adapter-dir", type=Path, required=True, help="PEFT adapter directory")
    lora.add_argument("--base-hf", type=Path, required=True, help="local HF dir of the base")
    lora.add_argument("--base-gguf", type=Path, required=True, help="the served base GGUF")
    lora.add_argument("--out", type=Path, required=True)
    lora.add_argument("--llama-cpp-dir")

    args = parser.parse_args(argv)
    if args.command == "smoke":
        return smoke.run(args)
    if args.command == "bench":
        return bench.run(args)
    if args.command == "convert-base":
        from .convert import base_command, resolve_llama_cpp_dir, run_logged

        cmd = base_command(
            resolve_llama_cpp_dir(args.llama_cpp_dir),
            args.hf,
            args.out,
            outtype=args.outtype,
            spm_vocab=args.spm_vocab,
        )
        seconds = run_logged(cmd, args.out.with_suffix(".convert.log"))
        print(f"{args.out} ({seconds:.1f} s)")
        return 0
    if args.command == "convert-adapter":
        from .convert import convert_adapter, resolve_llama_cpp_dir

        result = convert_adapter(
            resolve_llama_cpp_dir(args.llama_cpp_dir),
            args.adapter_dir,
            args.base_hf,
            args.base_gguf,
            args.out,
            args.out.with_suffix(".convert.log"),
        )
        print(json.dumps({"out": str(args.out), **result}, indent=2))
        return 0
    from .tiny import TinySpec, build_tiny_model

    chat = not args.no_chat_template
    if args.arch == "qwen3.5":
        spec = TinySpec.qwen35(seed=args.seed, chat_template=chat)
    else:
        spec = TinySpec(seed=args.seed, chat_template=chat)
    out = build_tiny_model(args.out, spec, force=args.force)
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
