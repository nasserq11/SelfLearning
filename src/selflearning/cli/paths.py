"""Deployment paths on the brain VM (shared contract) and repo discovery."""

from __future__ import annotations

import os
from pathlib import Path

SRV = Path("/srv/selflearning")
MODELS_DIR = SRV / "models"  # models/hf/<name>/ and models/gguf/<name>/<name>-<quant>.gguf
ADAPTERS_DIR = SRV / "adapters"
CORPUS_DIR = SRV / "corpus"
DATA_DIR = SRV / "data"
ZIM_DIR = SRV / "zim"
RUN_DIR = SRV / "run"
ETC_DIR = Path("/etc/selflearning")
SECRETS_DIR = ETC_DIR / "secrets"  # mode 0700, files 0600
REPO_DIR = Path("/opt/selflearning")

TIER_FILE = Path("config") / "tier.yaml"
CAPACITY_FILE = Path("config") / "capacity.yaml"
LOCK_FILE = Path("infra") / "versions.lock"


def _is_repo(path: Path) -> bool:
    return (path / "pyproject.toml").is_file() and (path / "trainer" / "__init__.py").is_file()


def find_repo_root(explicit: str | os.PathLike[str] | None = None) -> Path:
    """--repo, $SL_REPO, the checkout this module lives in, the cwd, or /opt/selflearning."""
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit))
    if os.environ.get("SL_REPO"):
        candidates.append(Path(os.environ["SL_REPO"]))
    here = Path(__file__).resolve()
    candidates += list(here.parents)
    cwd = Path.cwd().resolve()
    candidates += [cwd, *cwd.parents]
    candidates.append(REPO_DIR)
    for candidate in candidates:
        if _is_repo(candidate):
            return candidate.resolve()
    raise FileNotFoundError(
        "cannot find the SelfLearning repo (pyproject.toml with trainer/); "
        "pass --repo or set SL_REPO"
    )


def gguf_path(models_dir: Path, name: str, quant: str) -> Path:
    """Where fetch-models.sh puts a built GGUF: models/gguf/<name>/<name>-<quant>.gguf."""
    return models_dir / "gguf" / name / f"{name}-{quant}.gguf"


def hf_dir(models_dir: Path, name: str) -> Path:
    return models_dir / "hf" / name
