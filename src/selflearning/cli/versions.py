"""infra/versions.lock: the one place every pin lives (TOML).

Sections (shared contract): [llama_cpp] tag, commit; [python.trainer] and
[python.distill] package pins; [images.<name>] tag, digest ("" until
infra/pin-digests.sh fills it on the user's machine); [models.<name>] hf_repo, revision,
files, sha256 (recorded on first download by fetch-models.sh --record, then verified:
trust on first use); [zim.<name>] url, sha256.
"""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

LOCK_RELPATH = Path("infra") / "versions.lock"


class LockError(ValueError):
    pass


def load_lock(path: Path) -> dict[str, Any]:
    try:
        with path.open("rb") as fh:
            return tomllib.load(fh)
    except FileNotFoundError as exc:
        raise LockError(f"{path} does not exist") from exc
    except tomllib.TOMLDecodeError as exc:
        raise LockError(f"{path} is not valid TOML: {exc}") from exc


def llama_pin(lock: dict[str, Any]) -> tuple[str | None, str | None]:
    section = lock.get("llama_cpp", {})
    return section.get("tag"), section.get("commit")


def python_pins(lock: dict[str, Any], group: str = "trainer") -> dict[str, str]:
    return {k: str(v) for k, v in lock.get("python", {}).get(group, {}).items()}


def image_ref(lock: dict[str, Any], name: str) -> str | None:
    """`tag@digest` once the digest is pinned, else the tag; None if the image is unknown."""
    image = lock.get("images", {}).get(name)
    if not image or not image.get("tag"):
        return None
    digest = image.get("digest") or ""
    return f"{image['tag']}@{digest}" if digest else str(image["tag"])


def _table(title: str, rows: list[tuple[str, str]]) -> list[str]:
    if not rows:
        return []
    width = max(len(name) for name, _ in rows) + 2
    return [f"{title}:", *(f"  {name:<{width}}{text}" for name, text in rows)]


def format_lock(lock: dict[str, Any], path: Path) -> str:
    """A readable summary of every pin."""
    lines = [f"versions.lock: {path}"]
    tag, commit = llama_pin(lock)
    lines.append(f"llama.cpp: {tag or '?'} {commit or '?'}")
    lines += _table(
        "python",
        [
            (group, ", ".join(f"{k}=={v}" for k, v in pins.items()))
            for group, pins in sorted(lock.get("python", {}).items())
        ],
    )
    lines += _table("local images", sorted(lock.get("local_images", {}).items()))
    lines += _table(
        "base images",
        [
            (name, f"{image.get('repo', '?')}:{image.get('tag', '?')} "
                   f"{image.get('digest') or '(digest not pinned yet)'}")
            for name, image in sorted(lock.get("images", {}).items())
        ],
    )  # fmt: skip
    model_rows = []
    for name, model in sorted(lock.get("models", {}).items()):
        revision = model.get("revision", "?")
        pinned = "" if revision != "main" else " (revision not pinned yet)"
        hashes = sum(1 for v in (model.get("sha256") or {}).values() if v)
        ggufs = sum(1 for v in (model.get("gguf_sha256") or {}).values() if v)
        model_rows.append(
            (name, f"{model.get('hf_repo', '?')}@{revision}{pinned}; sha256 recorded: "
                   f"{hashes} file(s), {ggufs} GGUF(s)")
        )  # fmt: skip
    lines += _table("models", model_rows)
    lines += _table(
        "zim",
        [
            (name, f"{zim.get('url', '?')} "
                   f"({'sha256 recorded' if zim.get('sha256') else 'sha256 not recorded yet'})")
            for name, zim in sorted(lock.get("zim", {}).items())
        ],
    )  # fmt: skip
    known = {"schema", "llama_cpp", "python", "local_images", "images", "models", "zim"}
    for extra in sorted(set(lock) - known):
        lines.append(f"[{extra}] {lock[extra]}")
    return "\n".join(lines)
