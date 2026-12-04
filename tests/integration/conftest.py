"""Shared fixtures of the slow end-to-end tests: the toolchain they need.

Without the trainer group, the pinned llama.cpp checkout or its CPU build, these tests are
skipped with the reason. Set SL_REQUIRE_TOOLCHAIN=1 to make a missing piece a failure
instead: that is how the M0 cloud proof runs, so a fresh environment can never "pass" it by
skipping everything (exit code 0 with nothing proved):

  SL_REQUIRE_TOOLCHAIN=1 uv run pytest -m slow tests/integration

SL_CONVERT_PYTHON (optional): a Python with llama.cpp's own converter pins (transformers
4.57.6, torch 2.11.0), as in the llama-cpp image; the conversions then run there, like on
the box.
"""

from __future__ import annotations

import importlib.util
import os
import sys
from collections.abc import Callable, Iterable
from pathlib import Path

import pytest

LLAMA_CPP_DIRS = [
    os.environ.get("SL_LLAMA_CPP_DIR"),
    "/home/user/ggml-org/llama.cpp",
    "/opt/llama.cpp",
]
LLAMA_BIN_DIRS = [
    os.environ.get("SL_LLAMA_BIN_DIR"),
    "/home/user/ggml-org/llama.cpp/build/bin",
    "/opt/llama.cpp/bin",
]
TRAINER_MODULES = (
    "torch",
    "transformers",
    "peft",
    "datasets",
    "accelerate",
    "sentencepiece",
    "safetensors",
)


def strict() -> bool:
    return os.environ.get("SL_REQUIRE_TOOLCHAIN", "").strip().lower() not in ("", "0", "false")


def missing(reason: str) -> None:
    """Skip, or fail under SL_REQUIRE_TOOLCHAIN=1."""
    if strict():
        pytest.fail(f"SL_REQUIRE_TOOLCHAIN is set and the toolchain is incomplete: {reason}")
    pytest.skip(reason)


def _first(candidates: Iterable[str | None], ok: Callable[[Path], bool]) -> Path | None:
    for candidate in candidates:
        if candidate and ok(Path(candidate)):
            return Path(candidate)
    return None


@pytest.fixture(scope="session")
def toolchain() -> tuple[Path, Path]:
    """(pinned llama.cpp checkout, directory holding its CPU llama-server and llama-quantize)."""
    absent = [m for m in TRAINER_MODULES if importlib.util.find_spec(m) is None]
    if absent:
        missing(f"trainer group not installed ({', '.join(absent)}); run: uv sync --group trainer")
    cpp = _first(LLAMA_CPP_DIRS, lambda p: (p / "convert_lora_to_gguf.py").is_file())
    if cpp is None:
        missing("pinned llama.cpp checkout not found; set SL_LLAMA_CPP_DIR")
    bin_dir = _first(
        LLAMA_BIN_DIRS,
        lambda p: (p / "llama-server").is_file() and (p / "llama-quantize").is_file(),
    )
    if bin_dir is None:
        missing("llama-server and llama-quantize CPU build not found; set SL_LLAMA_BIN_DIR")
    assert cpp is not None
    assert bin_dir is not None
    return cpp, bin_dir


@pytest.fixture(scope="session")
def tiny_model(tmp_path_factory: pytest.TempPathFactory, toolchain: tuple[Path, Path]) -> Path:
    """The tiny random Llama (trainer/tiny.py)."""
    from trainer.tiny import build_tiny_model

    return build_tiny_model(tmp_path_factory.mktemp("tiny") / "tiny-model")


@pytest.fixture(scope="session")
def threads() -> str:
    return str(min(4, os.cpu_count() or 1))


@pytest.fixture(scope="session")
def convert_python() -> str:
    """The Python the converters run with (brainctl's --convert-python)."""
    return os.environ.get("SL_CONVERT_PYTHON") or sys.executable


@pytest.fixture(scope="session")
def convert_python_args() -> list[str]:
    python = os.environ.get("SL_CONVERT_PYTHON")
    return ["--convert-python", python] if python else []
