"""Plan section 12: models, adapters, checkpoints, GGUF files, keys, secrets and data are
never committed. Two checks: nothing of that kind is in the git index (tracked or staged),
and .gitignore blocks a sample path of every kind."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]

FORBIDDEN = re.compile(
    r"\.(gguf|safetensors|bin|pt|pth|ckpt|key|pem|minisign|age|dump)$"
    r"|\.sql\.gz$"
    r"|(^|/)\.env$"
    r"|(^|/)secrets/"
    r"|^(data|var|corpus|datasets|manifests|evallogs|models|adapters|checkpoints)/"
    r"|^evals/items/"
)

# One path per kind on the never-commit list; config/tier.yaml and config/capacity.yaml
# are meant to be committed and are deliberately absent.
SAMPLES = [
    "models/hf/qwen3.5-2b/model.safetensors",
    "models/gguf/qwen3.5-2b/qwen3.5-2b-Q8_0.gguf",
    "elsewhere/base.f16.gguf",
    "adapters/night-0001/adapter_model.safetensors",
    "checkpoints/step-10/optimizer.pt",
    "corpus/rows.jsonl",
    "datasets/night-0001.jsonl",
    "manifests/night-0001.json",
    "evallogs/night-0001.jsonl",
    "evals/items/exam-0001.json",
    "data/postgres/PG_VERSION",
    "backup.dump",
    "secrets/llama-llm-main.key",
    "config/secrets/ntfy-outreach.token",
    "signer.minisign",
    "exam.age",
    "tls.pem",
    ".env",
]


def _git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(REPO), *args], capture_output=True, text=True, check=False
    )


@pytest.fixture(scope="module")
def git_checkout() -> None:
    if shutil.which("git") is None or _git("rev-parse", "--git-dir").returncode != 0:
        pytest.skip("not a git checkout")


@pytest.mark.usefixtures("git_checkout")
def test_nothing_on_the_never_commit_list_is_tracked_or_staged() -> None:
    files = [f for f in _git("ls-files", "-z", "--cached").stdout.split("\0") if f]
    assert files, "git ls-files returned nothing"
    bad = [f for f in files if FORBIDDEN.search(f)]
    assert not bad, f"never-commit files in the git index: {bad}"


@pytest.mark.usefixtures("git_checkout")
@pytest.mark.parametrize("path", SAMPLES)
def test_gitignore_blocks(path: str) -> None:
    assert FORBIDDEN.search(path), f"sample {path} is not on the never-commit list"
    result = _git("check-ignore", "--quiet", "--no-index", path)
    assert result.returncode == 0, f".gitignore does not block {path}"


@pytest.mark.usefixtures("git_checkout")
@pytest.mark.parametrize("path", ["config/tier.yaml", "config/capacity.yaml"])
def test_measurement_files_can_be_committed(path: str) -> None:
    assert _git("check-ignore", "--quiet", "--no-index", path).returncode == 1
