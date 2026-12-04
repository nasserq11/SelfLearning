"""Conversion with the pinned llama.cpp tools (one commit for serving and conversion).

- adapters (convert_adapter): convert_lora_to_gguf.py --base <local HF dir> --outtype f16
  (the HF dir only provides config.json; the base weights are not read), then the adapter is
  fitted to the served base GGUF (trainer/lora_fuse.py): the pinned base converter fuses
  Qwen3.5's in_proj_qkv + in_proj_z and in_proj_b + in_proj_a, the LoRA converter does not,
  so those LoRA pairs are fused exactly, and every pair is checked against the base by name
  and shape. Always convert adapters through convert_adapter, never with the bare command;
- bases: convert_hf_to_gguf.py <HF dir> --outtype f16|q8_0, then llama-quantize if a
  k-quant is wanted.

The scripts load gguf-py from the llama.cpp checkout next to them (NO_LOCAL_GGUF stays
unset), so the GGUF writer always matches the pinned commit. Nothing is downloaded:
HF_HUB_OFFLINE and TRANSFORMERS_OFFLINE are set for every run.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from .llama import tail

DEFAULT_LLAMA_CPP_DIR = "/opt/llama.cpp"
OFFLINE_ENV = {
    "HF_HUB_OFFLINE": "1",
    "TRANSFORMERS_OFFLINE": "1",
    "HF_HUB_DISABLE_TELEMETRY": "1",
    "HF_DATASETS_OFFLINE": "1",
}


class ConversionError(RuntimeError):
    pass


def resolve_llama_cpp_dir(explicit: str | os.PathLike[str] | None = None) -> Path:
    """The llama.cpp source dir holding the converters: flag, $SL_LLAMA_CPP_DIR, /opt/llama.cpp."""
    candidate = Path(explicit or os.environ.get("SL_LLAMA_CPP_DIR") or DEFAULT_LLAMA_CPP_DIR)
    if not (candidate / "convert_lora_to_gguf.py").is_file():
        raise FileNotFoundError(
            f"convert_lora_to_gguf.py not found in {candidate}; pass --llama-cpp-dir or set "
            "SL_LLAMA_CPP_DIR to the pinned llama.cpp checkout"
        )
    return candidate


def offline_env() -> dict[str, str]:
    env = dict(os.environ)
    env.update(OFFLINE_ENV)
    env.pop("NO_LOCAL_GGUF", None)
    return env


def lora_command(
    llama_cpp_dir: Path,
    adapter_dir: Path,
    base_hf_dir: Path,
    out_file: Path,
    *,
    outtype: str = "f16",
    python: str | None = None,
) -> list[str]:
    return [
        python or sys.executable,
        str(llama_cpp_dir / "convert_lora_to_gguf.py"),
        "--base", str(base_hf_dir),
        "--outtype", outtype,
        "--outfile", str(out_file),
        str(adapter_dir),
    ]  # fmt: skip


def base_command(
    llama_cpp_dir: Path,
    hf_dir: Path,
    out_file: Path,
    *,
    outtype: str = "f16",
    python: str | None = None,
    spm_vocab: bool = False,
) -> list[str]:
    """convert_hf_to_gguf.py; spm_vocab (tiny test models only) runs it through
    trainer.spm_convert, which takes the vocabulary from tokenizer.model."""
    script = (
        ["-m", "trainer.spm_convert", str(llama_cpp_dir)]
        if spm_vocab
        else [str(llama_cpp_dir / "convert_hf_to_gguf.py")]
    )
    return [
        python or sys.executable,
        *script,
        str(hf_dir),
        "--outtype", outtype,
        "--outfile", str(out_file),
    ]  # fmt: skip


def quantize_command(quantize_bin: Path, src: Path, dst: Path, qtype: str) -> list[str]:
    return [str(quantize_bin), str(src), str(dst), qtype]


def run_logged(cmd: Sequence[str], log_path: Path, *, timeout_s: float = 7200.0) -> float:
    """Run a conversion command, appending its output to log_path; returns seconds."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    with log_path.open("ab") as log:
        log.write(("\n$ " + " ".join(cmd) + "\n").encode("utf-8"))
        log.flush()
        proc = subprocess.run(
            list(cmd),
            stdout=log,
            stderr=subprocess.STDOUT,
            env=offline_env(),
            timeout=timeout_s,
            check=False,
        )
    seconds = time.perf_counter() - start
    if proc.returncode != 0:
        raise ConversionError(
            f"{Path(cmd[1]).name if len(cmd) > 1 else cmd[0]} failed with code {proc.returncode}; "
            f"log tail:\n{tail(log_path)}"
        )
    return seconds


def unfitted_path(out_file: Path) -> Path:
    """Where convert_lora_to_gguf.py writes before the adapter is fitted to the base."""
    return out_file.with_name(out_file.name.removesuffix(".gguf") + ".unfitted.gguf")


def convert_adapter(
    llama_cpp_dir: Path,
    adapter_dir: Path,
    base_hf_dir: Path,
    base_gguf: Path,
    out_file: Path,
    log_path: Path,
    *,
    python: str | None = None,
) -> dict[str, Any]:
    """PEFT adapter -> f16 GGUF that the served base GGUF accepts (see the module docstring).

    Returns the command, the seconds of both steps and the fit summary. On a mismatch the
    converter's output stays next to out_file (<name>.unfitted.gguf) for diagnosis.
    """
    from .lora_fuse import AdapterBaseMismatch, fit_to_base

    raw = unfitted_path(out_file)
    cmd = lora_command(llama_cpp_dir, adapter_dir, base_hf_dir, raw, outtype="f16", python=python)
    convert_s = run_logged(cmd, log_path)
    started = time.perf_counter()
    try:
        fit = fit_to_base(raw, base_gguf, out_file, llama_cpp_dir=llama_cpp_dir)
    except AdapterBaseMismatch as exc:
        with log_path.open("a", encoding="utf-8") as log:
            log.write(f"\nfit to {base_gguf} FAILED:\n{exc}\n")
        raise ConversionError(f"the adapter does not fit the base GGUF: {exc}") from exc
    fit_s = time.perf_counter() - started
    raw.unlink(missing_ok=True)
    with log_path.open("a", encoding="utf-8") as log:
        log.write(f"\nfitted to {base_gguf}: {fit}\n")
    return {
        "command": " ".join(cmd),
        "convert_s": round(convert_s, 3),
        "fit_s": round(fit_s, 3),
        "fit": fit,
    }
