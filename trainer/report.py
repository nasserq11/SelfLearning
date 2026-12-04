"""Report helpers: versions of everything that touched a run, and JSON files."""

from __future__ import annotations

import datetime as dt
import importlib.metadata
import json
import os
import platform
import subprocess
import sys
from pathlib import Path
from typing import Any

PACKAGES = (
    "torch",
    "transformers",
    "peft",
    "trl",
    "datasets",
    "accelerate",
    "bitsandbytes",
    "sentencepiece",
    "safetensors",
    "unsloth",
    "unsloth_zoo",
    "triton",
    "xformers",
    # Qwen3.5's fast linear-attention path (trainer/fastpath.py)
    "fla-core",
    "causal-conv1d",
)


def utc_now() -> str:
    return dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def package_versions() -> dict[str, str | None]:
    versions: dict[str, str | None] = {}
    for name in PACKAGES:
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    return versions


def runtime_versions() -> dict[str, Any]:
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "executable": sys.executable,
        "packages": package_versions(),
    }


def git_commit(path: str | os.PathLike[str]) -> str | None:
    try:
        proc = subprocess.run(
            ["git", "-C", os.fspath(path), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=30, check=False,
        )  # fmt: skip
    except OSError:
        return None
    out = proc.stdout.strip()
    return out if proc.returncode == 0 and len(out) == 40 else None


def llama_cpp_commit(llama_cpp_dir: str | os.PathLike[str]) -> str | None:
    """The commit of a llama.cpp tree: git, else the SELFLEARNING_PIN file that
    docker/llama-cpp writes into /opt/llama.cpp (lines tag=, commit=, repo=)."""
    commit = git_commit(llama_cpp_dir)
    if commit:
        return commit
    pin = Path(llama_cpp_dir) / "SELFLEARNING_PIN"
    if pin.is_file():
        for line in pin.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition("=")
            if key.strip() == "commit" and value.strip():
                return value.strip()
    return None


def commit_matches(found: str | None, pinned: str | None) -> bool | None:
    """True if a (possibly short) commit matches the pinned full commit."""
    if not found or not pinned:
        return None
    return pinned.startswith(found) or found.startswith(pinned)


def pin_status(
    pinned: str | None, converter_commit: str | None, server_commit: str | None
) -> dict[str, Any]:
    """Did the converters AND the llama-server that served the test come from the pin?

    matches: False if either differs from the pin, True only if both are known and match,
    None if either is unknown (no pin, or no commit readable).
    """
    converter = commit_matches(converter_commit, pinned)
    server = commit_matches(server_commit, pinned)
    if converter is False or server is False:
        matches: bool | None = False
    elif converter is None or server is None:
        matches = None
    else:
        matches = True
    return {
        "pin": pinned,
        "converter_commit": converter_commit,
        "server_commit": server_commit,
        "converter_matches_pin": converter,
        "server_matches_pin": server,
        "matches": matches,
    }


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=False) + "\n", encoding="utf-8")
    tmp.replace(path)
