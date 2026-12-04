"""Conversion with the pinned llama.cpp tools (one commit for serving and conversion).

- adapters: convert_lora_to_gguf.py --base <local HF dir> --outtype f16 (the HF dir only
  provides config.json; the base weights are not read);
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
) -> list[str]:
    return [
        python or sys.executable,
        str(llama_cpp_dir / "convert_hf_to_gguf.py"),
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
