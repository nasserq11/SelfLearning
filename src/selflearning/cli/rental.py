"""The test rental's helper: infra/rental/run-test.sh calls it as
`python -m selflearning.cli.rental <command>` (docs/TEST-RENTAL.md).

  torch-index   which PyTorch CUDA build of the pinned torch this driver and GPU can run
  tier          the tier of one GPU's VRAM (a rental measures GPU 0 only)
  results-name  the results directory: <provider>-<gpu>-<UTC time>
  fetch-model   one model at its pinned Hugging Face revision: download with the hf CLI,
                check every file, pin a "main" revision on first use (as
                infra/fetch-models.sh --record does), then the f16 GGUF and the quants
                with the pinned llama.cpp
  pack          results/<name>/ (the merged capacity.yaml, every JSON report, logs, the
                machine's description, summary.md) and <name>.tar.gz

Module-level imports are stdlib only (a dry run may use any Python 3.11+); pydantic and
yaml are imported by the commands that need them.
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import difflib
import fnmatch
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import time
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------------------
# torch index

TORCH_VERSION = "2.14.1"
TORCH_INDEX = "https://download.pytorch.org/whl/{tag}"
# torch 2.14.1's CUDA builds and the compute capabilities (x86_64) each ships kernels for:
# .github/scripts/generate_binary_build_matrix.py (CUDA_ARCHES = 12.6, 13.0, 13.2; stable
# 13.0) and .ci/manywheel/build_env_setup.py (TORCH_CUDA_ARCH_LIST_TABLE) at tag v2.14.1.
# There is no CUDA 12.8 build. Release wheels carry machine code only (no PTX).
TORCH_CUDA_BUILDS: dict[str, tuple[int, ...]] = {
    "12.6": (50, 60, 70, 75, 80, 86, 90),
    "13.0": (75, 80, 86, 90, 100, 120),
    "13.2": (75, 80, 86, 90, 100, 120),
}
CU13_MIN_DRIVER = (580,)  # CUDA 13.x minor-version compatibility: an R580 driver or newer
CU12_MIN_DRIVER = (525, 60, 13)  # CUDA 12.x minor-version compatibility
MIN_CC = (8, 0)  # bf16 LoRA, which every option being decided trains with


class Unsupported(Exception):
    """This machine cannot run the test; the message says why and what to rent instead."""


@dataclasses.dataclass(frozen=True)
class TorchChoice:
    cuda: str  # "13.0"
    tag: str  # "cu130"
    index: str
    toolkit_major: int  # nvcc's major version that can build extensions for it
    toolkit_package: str  # the NVIDIA apt package if a CUDA toolkit must be installed
    reason: str

    def shell(self) -> str:
        values = {
            "TORCH_CUDA": self.cuda,
            "TORCH_TAG": self.tag,
            "TORCH_INDEX": self.index,
            "CUDA_TOOLKIT_MAJOR": str(self.toolkit_major),
            "CUDA_TOOLKIT_PACKAGE": self.toolkit_package,
            "TORCH_REASON": self.reason,
        }
        return "".join(f"{k}={shlex.quote(v)}\n" for k, v in values.items())


def parse_version(text: str) -> tuple[int, ...]:
    """'580.95.05' -> (580, 95, 5)."""
    parts = re.findall(r"\d+", text.strip())
    if not parts:
        raise ValueError(f"not a version: {text!r}")
    return tuple(int(p) for p in parts)


def parse_cc(text: str) -> tuple[int, int]:
    """'8.9' -> (8, 9)."""
    m = re.fullmatch(r"\s*(\d+)\.(\d+)\s*", text)
    if not m:
        raise ValueError(f"compute capability must look like 8.9, got {text!r}")
    return int(m.group(1)), int(m.group(2))


def runs_on(cc: tuple[int, int], arches: Iterable[int]) -> bool:
    """Machine code for sm_XY runs on a GPU of the same major version and an equal or
    higher minor version (sm_86 code runs on an Ada card, 8.9)."""
    major, minor = cc
    return any(a // 10 == major and a % 10 <= minor for a in arches)


def choose_torch(driver: str, cc: str) -> TorchChoice:
    """The CUDA build of torch 2.14.1 for this driver and GPU (raises Unsupported)."""
    d, c = parse_version(driver), parse_cc(cc)
    shown = f"{c[0]}.{c[1]}"
    if c < MIN_CC:
        raise Unsupported(
            f"the GPU has compute capability {shown}; the test trains bf16 LoRA, which needs "
            "8.0 or newer (Ampere, Ada, Hopper or Blackwell). Rent another GPU."
        )
    if d >= CU13_MIN_DRIVER:
        if not runs_on(c, TORCH_CUDA_BUILDS["13.0"]):
            raise Unsupported(
                f"torch {TORCH_VERSION}'s CUDA 13.0 build has no kernels for compute "
                f"capability {shown}"
            )
        return TorchChoice(
            "13.0", "cu130", TORCH_INDEX.format(tag="cu130"), 13, "cuda-toolkit-13-0",
            f"driver {driver} (R580 or newer): torch's CUDA 13.0 build, the one the trainer "
            "images use",
        )  # fmt: skip
    if not runs_on(c, TORCH_CUDA_BUILDS["12.6"]):
        raise Unsupported(
            f"compute capability {shown} (Blackwell) needs torch's CUDA 13.0 build, which "
            f"needs driver 580 or newer; this machine has {driver}. Rent one that offers "
            "CUDA 13.0 or newer."
        )
    if d >= CU12_MIN_DRIVER:
        return TorchChoice(
            "12.6", "cu126", TORCH_INDEX.format(tag="cu126"), 12, "cuda-toolkit-12-6",
            f"driver {driver} is older than 580, so torch's CUDA 12.6 build (torch "
            f"{TORCH_VERSION} has no CUDA 12.8 build); the box's images use 13.0, so a "
            "driver 580+ machine matches them better",
        )  # fmt: skip
    raise Unsupported(f"driver {driver} is too old for CUDA 12 (525.60.13 or newer is needed)")


# ---------------------------------------------------------------------------------------
# names

NAME_RE = re.compile(r"^[a-z0-9][a-z0-9.-]*$")


def _slug(text: str, limit: int) -> str:
    t = text.lower()
    for word in ("nvidia", "geforce", "generation"):
        t = re.sub(rf"\b{word}\b", " ", t)
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return t[:limit].strip("-") or "unknown"


def results_name(provider: str, gpu: str, when: dt.datetime) -> str:
    """'RunPod', 'NVIDIA RTX 6000 Ada Generation' -> runpod-rtx-6000-ada-20261205t101500z."""
    stamp = when.astimezone(dt.UTC).strftime("%Y%m%dt%H%M%Sz")
    return f"{_slug(provider, 24)}-{_slug(gpu, 32)}-{stamp}"


# ---------------------------------------------------------------------------------------
# models

HEX40 = re.compile(r"^[0-9a-f]{40}$")
HUB_META_SCRIPT = """\
import json, sys
from huggingface_hub import HfApi
from huggingface_hub.hf_api import RepoFile
repo, rev = sys.argv[1], sys.argv[2]
api = HfApi()
sha = api.model_info(repo, revision=rev).sha
files = {}
for item in api.list_repo_tree(repo, revision=sha, recursive=True):
    if isinstance(item, RepoFile):
        files[item.path] = {"size": item.size, "blob_id": item.blob_id,
                            "lfs_sha256": item.lfs.sha256 if item.lfs else None}
json.dump({"repo": repo, "sha": sha, "files": files}, sys.stdout)
"""
ONLINE_ENV = {
    "HF_HUB_OFFLINE": "0",
    "TRANSFORMERS_OFFLINE": "0",
    "HF_HUB_DISABLE_TELEMETRY": "1",
    "HF_HUB_DISABLE_PROGRESS_BARS": "1",  # the logs keep one line per file, not a bar
}
OFFLINE_ENV = {"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1"}


class FetchError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(16 << 20):
            h.update(chunk)
    return h.hexdigest()


def git_blob_sha1(path: Path) -> str:
    """git's object id of a file (what the hub reports for files not stored in LFS)."""
    h = hashlib.sha1()
    h.update(f"blob {path.stat().st_size}\0".encode())
    with path.open("rb") as fh:
        while chunk := fh.read(16 << 20):
            h.update(chunk)
    return h.hexdigest()


def scan(directory: Path) -> dict[str, Path]:
    """Regular files under directory by relative path, skipping hidden ones (the hf CLI's
    .cache/ and partial downloads)."""
    out: dict[str, Path] = {}
    if not directory.is_dir():
        return out
    for dirpath, dirnames, filenames in os.walk(directory):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        for name in sorted(filenames):
            if name.startswith("."):
                continue
            path = Path(dirpath, name)
            if path.is_symlink() or not path.is_file():
                raise FetchError(f"{path} is not a regular file; refusing to hash it")
            out[path.relative_to(directory).as_posix()] = path
    return out


def matches(path: str, patterns: Sequence[str]) -> bool:
    return any(fnmatch.fnmatch(path, p + "*" if p.endswith("/") else p) for p in patterns)


def check_against_hub(
    files: dict[str, Path], meta: dict[str, Any], patterns: Sequence[str]
) -> dict[str, str]:
    """Every downloaded file against the hub's own hash at the pinned commit (LFS sha256,
    or the git blob id of a small file) and size; every hub file the patterns select must
    be there. Returns the sha256 of each file."""
    hub = meta["files"]
    problems: list[str] = []
    hashes: dict[str, str] = {}
    for rel, path in files.items():
        info = hub.get(rel)
        size = path.stat().st_size
        if info is None:
            problems.append(f"{rel}: not in the hub's file list at {meta['sha']}")
            continue
        if info.get("size") is not None and int(info["size"]) != size:
            problems.append(f"{rel}: size {size}, the hub says {info['size']}")
            continue
        digest = sha256_file(path)
        hashes[rel] = digest
        if info.get("lfs_sha256"):
            if info["lfs_sha256"] != digest:
                problems.append(f"{rel}: sha256 {digest}, the hub's LFS says {info['lfs_sha256']}")
        elif info.get("blob_id"):
            blob = git_blob_sha1(path)
            if blob != info["blob_id"]:
                problems.append(f"{rel}: git blob {blob}, the hub says {info['blob_id']}")
        else:
            problems.append(f"{rel}: the hub gave no hash to compare with")
    for rel in sorted(hub):
        if matches(rel, patterns) and rel not in files:
            problems.append(f"{rel}: on the hub at {meta['sha']} but not downloaded")
    if problems:
        raise FetchError(
            "the download does not match the hub's own hashes; nothing pinned:\n  "
            + "\n  ".join(problems)
        )
    return hashes


def compare_with_record(
    files: dict[str, Path], recorded: dict[str, str]
) -> tuple[list[str], list[str]]:
    """(missing files, integrity problems) of the files on disk against recorded hashes.
    A file that is there but differs, or is not in the record, is an integrity problem."""
    missing = sorted(set(recorded) - set(files))
    bad = [f"{rel}: not in the record" for rel in sorted(set(files) - set(recorded))]
    for rel in sorted(set(files) & set(recorded)):
        digest = sha256_file(files[rel])
        if digest != recorded[rel]:
            bad.append(f"{rel}: sha256 {digest}, recorded {recorded[rel]}")
    return missing, bad


def load_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def write_json_atomic(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    tmp.replace(path)


@dataclasses.dataclass
class FetchOptions:
    model: str
    lock: Path
    pins: Path
    models_dir: Path
    hf_cli: str
    hub_python: str
    convert_python: str
    llama_cpp_dir: Path
    quantize: str
    quants: tuple[str, ...] = ("Q8_0",)
    keep_f16: bool = False
    dry_run: bool = False
    out: Callable[[str], None] = print


class Fetcher:
    """Download, check, pin and convert one model (see the module docstring).

    Where the expected file hashes come from, in this order: the lock (a pinned revision
    with a recorded sha256 table, after fetch-models.sh --record on the box), pins.json (an
    earlier run of this rental), or the hub itself at the commit "main" resolves to now
    (trust on first use, checked against the hub's LFS sha256 and git blob ids).
    """

    def __init__(self, opts: FetchOptions, run: Callable[..., Any] | None = None) -> None:
        self.o = opts
        self._run = run or subprocess.run

    def say(self, text: str) -> None:
        self.o.out(f"[{self.o.model}] {text}")

    def command(self, cmd: Sequence[str], env: dict[str, str] | None = None) -> float:
        """Run (or, in a dry run, print) a command; returns its seconds."""
        self.o.out("$ " + shlex.join(cmd))
        if self.o.dry_run:
            return 0.0
        full = dict(os.environ)
        full.update(env or {})
        started = time.monotonic()
        proc = self._run(list(cmd), env=full, check=False)
        if proc.returncode != 0:
            raise FetchError(f"{Path(cmd[0]).name} failed with exit code {proc.returncode}")
        return time.monotonic() - started

    def hub_meta(self, repo: str, revision: str) -> dict[str, Any]:
        cmd = [self.o.hub_python, "-I", "-c", HUB_META_SCRIPT, repo, revision]
        self.o.out("$ " + shlex.join([*cmd[:3], "<hub metadata script>", *cmd[4:]]))
        if self.o.dry_run:
            return {"repo": repo, "sha": f"<the commit {revision} is now>", "files": {}}
        env = dict(os.environ)
        env.update(ONLINE_ENV)
        proc = self._run(cmd, env=env, check=False, capture_output=True, text=True)
        if proc.returncode != 0:
            raise FetchError(
                f"could not read the hub's metadata of {repo}@{revision}:\n{proc.stderr}"
            )
        meta = json.loads(proc.stdout)
        if not HEX40.match(str(meta.get("sha", ""))):
            raise FetchError(f"the hub returned an odd commit id for {repo}: {meta.get('sha')}")
        return meta

    def entry(self) -> dict[str, Any]:
        import tomllib

        lock = tomllib.loads(self.o.lock.read_text(encoding="utf-8"))
        models = lock.get("models", {})
        if self.o.model not in models:
            raise FetchError(f'{self.o.lock} has no [models."{self.o.model}"]')
        return models[self.o.model]

    def fetch(self) -> dict[str, Any]:
        o = self.o
        entry = self.entry()
        repo, patterns = entry["hf_repo"], list(entry.get("files") or ["*"])
        lock_rev = str(entry.get("revision") or "main")
        lock_hashes = {k: v for k, v in (entry.get("sha256") or {}).items() if isinstance(v, str)}
        pinned = (load_json(o.pins).get("models") or {}).get(o.model) or {}
        dest = o.models_dir / "hf" / o.model
        meta: dict[str, Any] | None = None
        if HEX40.match(lock_rev):
            revision, recorded, source = lock_rev, lock_hashes, "infra/versions.lock"
        elif pinned.get("revision") and pinned.get("files"):
            revision, recorded, source = pinned["revision"], dict(pinned["files"]), "pins.json"
        else:
            self.say(f"{repo} @ {lock_rev} is not pinned yet: asking the hub which commit it is")
            meta = self.hub_meta(repo, lock_rev)
            revision, recorded, source = meta["sha"], {}, "the hub (trust on first use)"
        self.say(f"{repo} @ {revision} (expected hashes from {source})")
        record: dict[str, Any] = dict(pinned) if pinned.get("revision") == revision else {}

        files = {} if o.dry_run else scan(dest)
        missing, bad = compare_with_record(files, recorded) if recorded else (["all"], [])
        if bad:
            raise FetchError(
                f"files in {dest} do not match {source}:\n  "
                + "\n  ".join(bad)
                + f"\nDelete {dest} and run again; never re-pin over them."
            )
        if missing or not files:
            if not recorded and meta is None:
                meta = self.hub_meta(repo, revision)
            if not o.dry_run:
                dest.mkdir(parents=True, exist_ok=True)
            # The hf CLI skips what it already has, so a resumed run downloads only the rest.
            seconds = self.command(
                [o.hf_cli, "download", repo, "--revision", revision, "--local-dir", str(dest),
                 "--include", *patterns],
                env=ONLINE_ENV,
            )  # fmt: skip
            record["download_s"] = round(seconds, 1)
            if not o.dry_run:
                files = scan(dest)
                if recorded:
                    missing, bad = compare_with_record(files, recorded)
                    if missing or bad:
                        raise FetchError(
                            f"after the download, {dest} does not match {source}:\n  "
                            + "\n  ".join([*(f"{m}: missing" for m in missing), *bad])
                        )
                    record["files"] = dict(recorded)
                else:
                    assert meta is not None
                    record["files"] = check_against_hub(files, meta, patterns)
                    source = f"the hub's own hashes at {revision}"
        else:
            self.say(f"all {len(files)} files present and matching; no download")
            record["files"] = dict(recorded)
        if not o.dry_run:
            record.update(
                repo=repo,
                revision=revision,
                lock_revision=lock_rev,
                verified_against=source,
                bytes=sum(p.stat().st_size for p in files.values()),
            )
            self._save(record)
        record["gguf"] = self.gguf(dest, record.get("gguf") or {})
        if not o.dry_run:
            self._save(record)
        return record

    def _save(self, record: dict[str, Any]) -> None:
        pins = load_json(self.o.pins)
        pins.setdefault("schema", 1)
        pins.setdefault("models", {})[self.o.model] = record
        write_json_atomic(self.o.pins, pins)

    def gguf(self, src: Path, done: dict[str, Any]) -> dict[str, Any]:
        """The f16 GGUF (pinned convert_hf_to_gguf.py, run by the converter Python) and each
        quant (pinned llama-quantize). Every file is written under a hidden name and renamed
        when its step succeeded. The f16 file is deleted afterwards unless asked to keep it
        (only the quants are served; the adapters are converted against the HF copy)."""
        o = self.o
        out_dir = o.models_dir / "gguf" / o.model
        f16 = out_dir / f"{o.model}-f16.gguf"
        keep_f16 = o.keep_f16 or any(q.lower() == "f16" for q in o.quants)
        targets = {q: out_dir / f"{o.model}-{q}.gguf" for q in o.quants if q.lower() != "f16"}
        missing = [q for q, path in targets.items() if o.dry_run or not path.is_file()]
        result = dict(done)
        if not o.dry_run:
            out_dir.mkdir(parents=True, exist_ok=True)
        if (missing or keep_f16) and (o.dry_run or not f16.is_file()):
            partial = out_dir / f".partial-{f16.name}"
            seconds = self.command(
                [o.convert_python, str(o.llama_cpp_dir / "convert_hf_to_gguf.py"), str(src),
                 "--outtype", "f16", "--outfile", str(partial)],
                env=OFFLINE_ENV,
            )  # fmt: skip
            if not o.dry_run:
                partial.replace(f16)
            result["convert_f16_s"] = round(seconds, 1)
        for quant in missing:
            partial = out_dir / f".partial-{targets[quant].name}"
            seconds = self.command([o.quantize, str(f16), str(partial), quant])
            if not o.dry_run:
                partial.replace(targets[quant])
            result[f"quantize_{quant}_s"] = round(seconds, 1)
        if o.dry_run:
            if not keep_f16:
                o.out(f"$ rm -f {shlex.quote(str(f16))}")
            return result
        hashes = dict(result.get("sha256") or {})
        for quant, path in targets.items():
            if quant in missing or quant not in hashes:
                hashes[quant] = sha256_file(path)
        if keep_f16:
            hashes.setdefault("f16", sha256_file(f16))
        elif f16.is_file():
            f16.unlink()
            self.say(f"deleted {f16.name} (the quants are what is served; --keep-f16 keeps it)")
        result["sha256"] = hashes
        result["sizes"] = {q: p.stat().st_size for q, p in targets.items()}
        return result


TOML_HEADER = re.compile(r"^\s*\[(?!\[)\s*(.+?)\s*\]\s*(?:#.*)?$")


def lock_with_pins(lock_text: str, pins: dict[str, Any]) -> str:
    """The lock text with each pinned model's revision and Hugging Face file hashes filled
    in, as fetch-models.sh --record writes them (only for models whose revision is still
    "main" and whose sha256 table is empty). GGUF hashes are left out: the box builds and
    records its own. The result is re-parsed and compared before it is returned."""
    import copy
    import tomllib

    lock = tomllib.loads(lock_text)
    expected = copy.deepcopy(lock)
    lines = lock_text.splitlines(keepends=True)

    def find(path: str) -> int:
        for i, line in enumerate(lines):
            m = TOML_HEADER.match(line)
            if m and m.group(1).replace('"', "") == path:
                return i
        raise KeyError(f"[{path}] is not in the lock")

    day = dt.datetime.now(dt.UTC).strftime("%Y-%m-%d")
    for name, record in sorted((pins.get("models") or {}).items()):
        entry = (lock.get("models") or {}).get(name)
        if not entry or entry.get("revision") != "main" or entry.get("sha256"):
            continue
        revision, files = record.get("revision"), record.get("files") or {}
        if not (isinstance(revision, str) and HEX40.match(revision) and files):
            continue
        head = find(f"models.{name}")
        for i in range(head + 1, len(lines)):
            if TOML_HEADER.match(lines[i]):
                break
            if re.match(r'^\s*revision\s*=\s*"main"', lines[i]):
                lines[i] = lines[i].replace('"main"', json.dumps(revision), 1)
                break
        table = find(f"models.{name}.sha256")
        end = table + 1
        while end < len(lines) and lines[end].strip() and not TOML_HEADER.match(lines[end]):
            end += 1
        block = [f"# recorded by infra/rental/run-test.sh on {day} (trust on first use)\n"]
        block += [f"{json.dumps(k)} = {json.dumps(v)}\n" for k, v in sorted(files.items())]
        lines[table + 1 : end] = block
        expected["models"][name]["revision"] = revision
        expected["models"][name]["sha256"] = dict(files)
    text = "".join(lines)
    if tomllib.loads(text) != expected:
        raise ValueError("the edited lock does not parse to the expected pins")
    return text


# ---------------------------------------------------------------------------------------
# pack

# Only these kinds of files leave the rental: never weights, adapters or keys (the repo's
# never-commit list, tests/unit/test_never_commit.py).
PACK_SUFFIXES = {".json", ".yaml", ".yml", ".log", ".txt", ".md", ".tsv", ".csv", ".diff"}
NEVER = re.compile(r"(api-key|secret|token|\.key$|\.pem$)", re.IGNORECASE)
LOG_LIMIT = 1 << 20  # bytes kept of one of this run's logs: its start and its end
RAW_LOG_LIMIT = 256 << 10  # of a llama-server or converter log under raw/ (there are many)
# nvidia-smi -q lines that identify the provider's hardware; they carry no measurement.
REDACT = re.compile(r"^(\s*(?:Serial Number|GPU UUID|Board Id|Module ID)\s*:).*$", re.MULTILINE)


def packable(path: Path) -> bool:
    return path.suffix.lower() in PACK_SUFFIXES and not NEVER.search(path.name)


def copy_capped(src: Path, dest: Path, limit: int = LOG_LIMIT) -> None:
    """Copy a file, keeping only its first eighth and its end when it is over the limit."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    size = src.stat().st_size
    if size <= limit:
        shutil.copyfile(src, dest)
        return
    head, tail = limit // 8, limit - limit // 8
    with src.open("rb") as fh:
        first = fh.read(head)
        fh.seek(size - tail)
        last = fh.read()
    cut = size - head - tail
    note = f"\n[... {cut} bytes cut by run-test.sh; the whole file stays on the rental ...]\n"
    dest.write_bytes(first + note.encode() + last)


def read_phases(path: Path) -> list[dict[str, Any]]:
    """state/phases.tsv: phase, status, start, end (Unix seconds), note; the last line of
    each phase wins, in the order the phases last ran."""
    latest: dict[str, dict[str, Any]] = {}
    if not path.is_file():
        return []
    for line in path.read_text(encoding="utf-8").splitlines():
        parts = line.split("\t")
        if len(parts) < 4 or not parts[0]:
            continue
        start = float(parts[2]) if parts[2] else None
        end = float(parts[3]) if parts[3] else None
        latest.pop(parts[0], None)
        latest[parts[0]] = {
            "phase": parts[0],
            "status": parts[1],
            "start": start,
            "end": end,
            "seconds": round(end - start, 1) if start is not None and end is not None else None,
            "note": parts[4] if len(parts) > 4 else "",
        }
    return list(latest.values())


def read_env(path: Path) -> dict[str, str]:
    """state/state.env: KEY=value lines, values shell-quoted (printf %q)."""
    out: dict[str, str] = {}
    if not path.is_file():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition("=")
        if not sep or not re.fullmatch(r"[A-Z_][A-Z0-9_]*", key):
            continue
        try:
            words = shlex.split(value)
        except ValueError:
            words = [value]
        out[key] = " ".join(words)
    return out


def merge_capacity(docs: list[dict[str, Any]], rental: dict[str, Any]) -> dict[str, Any]:
    """One capacity document from the per-model ones a rental writes: the first file's
    head, every model, the night responder of the run that measured it, and the GPU
    section of the last run with the maxima over all runs."""
    if not docs:
        raise ValueError("no capacity file to merge")
    commits = {d.get("llama_cpp_commit") for d in docs}
    if len(commits) > 1:
        raise ValueError(f"the per-model files name different llama.cpp commits: {commits}")
    head = ("schema", "measured_at", "real", "note", "tier", "llama_cpp_commit")
    merged: dict[str, Any] = {k: docs[0].get(k) for k in head}
    merged["rental"] = rental
    night = None
    gpu: dict[str, Any] = {}
    for doc in docs:
        for key, value in doc.items():
            if key not in (*head, "rental", "night_responder", "gpu"):
                merged[key] = value
        if doc.get("night_responder") and night is None:
            night = doc["night_responder"]
        current = dict(doc.get("gpu") or {})
        for key in ("temp_c_max_short_runs", "memory_used_mib_max_nvidia_smi"):
            values = [v for v in (gpu.get(key), current.get(key)) if v is not None]
            current[key] = max(values) if values else None
        gpu = current
    merged["night_responder"] = night
    merged["gpu"] = gpu
    return merged


# --- summary.md ---------------------------------------------------------------------------


def _gib(mib: Any) -> str:
    return "-" if mib is None else f"{float(mib) / 1024:.1f}"


def _num(value: Any, digits: int = 1) -> str:
    return "-" if value is None else f"{float(value):.{digits}f}"


def seq_cell(seq: dict[str, Any] | None, what: str) -> str:
    """One table cell for a training length: peak VRAM (GiB) or step time (s)."""
    if not seq:
        return "-"
    if seq.get("ok"):
        return _gib(seq.get("peak_vram_mib")) if what == "vram" else _num(seq.get("step_time_s"))
    if seq.get("skipped"):
        return "skip"
    if seq.get("error") == "out of memory":
        return "OOM"
    if seq.get("peak_vram_mib") is not None:  # it ran, but used more than 95% of the card
        return f"{_gib(seq['peak_vram_mib'])}!" if what == "vram" else _num(seq.get("step_time_s"))
    return "failed"


BATCH_VARIANT = re.compile(r"^(?P<backend>[a-z]+)-batch(?P<rows>\d+)-no-checkpointing$")


def _variant_cell(variant: dict[str, Any] | None, invert: bool = False) -> str:
    """A comparison's step time at seq 2048 over the measured run's (or the inverse)."""
    if not variant:
        return "-"
    if variant.get("skipped"):
        return "skipped"
    if variant.get("error"):
        return "failed"
    ratio = (variant.get("step_time_ratio_vs_train") or {}).get("seq2048")
    if not ratio:
        return "-"
    return f"{1.0 / ratio:.2f}x" if invert else f"{ratio:.2f}x"


def backend_ratio(entry: dict[str, Any]) -> str:
    """Plain PEFT's step time over Unsloth's at seq 2048, chosen by role: the comparison
    run of the backend the measured run did not use. After an Unsloth failure the measured
    run is PEFT and there is nothing to compare."""
    train = entry.get("train") or {}
    variants = entry.get("train_variants") or {}
    if train.get("backend_fallback"):
        return "none: Unsloth failed"
    if train.get("backend") == "unsloth":
        return _variant_cell(variants.get("peft"))
    if train.get("backend") == "peft":  # the comparison is Unsloth's time over PEFT's
        return _variant_cell(variants.get("unsloth"), invert=True)
    return "-"


def fallback_ratio(entry: dict[str, Any]) -> str:
    """The same backend with the linear-attention kernels forced to torch, at seq 2048."""
    for name, variant in (entry.get("train_variants") or {}).items():
        if name.endswith("-torch-linear-attn"):
            return _variant_cell(variant)
    return "-"


def batch_ratio(entry: dict[str, Any]) -> str:
    """Several rows per micro-batch without gradient checkpointing, at seq 2048."""
    for name, variant in (entry.get("train_variants") or {}).items():
        m = BATCH_VARIANT.match(name)
        if m:
            cell = _variant_cell(variant)
            return f"{cell} ({m['rows']} rows)" if cell.endswith("x") else cell
    return "-"


def _fast_path(entry: dict[str, Any]) -> str:
    info = (entry.get("train") or {}).get("linear_attention") or {}
    return {
        "full": "yes: fla and causal-conv1d",
        "partial": "partly: " + ("fla only" if info.get("chunk") == "fla" else "conv only"),
        "none": "no: the slow torch fallback",
    }.get(info.get("fast_path") or "", "-")


def _gates(entry: dict[str, Any]) -> str:
    gates = sorted((entry.get("gate") or {}).items(), key=lambda kv: int(kv[0][2:]))
    cells = [
        f"failed at -np {k[2:]}"
        if g.get("error")
        else f"{_num(g.get('requests_per_s'))} at -np {k[2:]}"
        for k, g in gates
    ]
    return ", ".join(cells) or "-"


def model_table(capacity: dict[str, Any], models: list[str], smoke: dict[str, str]) -> list[str]:
    """The per-model table of summary.md: one column per model."""

    def train(m: str) -> dict[str, Any]:
        return capacity[m].get("train") or {}

    def serve(m: str) -> dict[str, Any]:
        return capacity[m].get("serve") or {}

    def length(n: int, what: str) -> Callable[[str], str]:
        return lambda m: seq_cell(train(m).get(f"seq{n}"), what)

    def tokens(m: str) -> str:
        return _num((train(m).get("seq2048") or {}).get("tokens_per_s"), 0)

    def first_token(m: str) -> str:
        s = serve(m)
        return f"{_num(s.get('first_token_ms_p50'), 0)} / {_num(s.get('first_token_ms_p95'), 0)}"

    def all_slots(m: str) -> str:
        return _num(serve(m).get("gen_tokens_per_s_all_slots"))

    lengths = sorted({int(k[3:]) for m in models for k in train(m) if re.fullmatch(r"seq\d+", k)})
    rows: list[tuple[str, Callable[[str], str]]] = [
        ("LoRA smoke test", lambda m: smoke.get(m, "not run")),
        ("Trainer backend", lambda m: str(train(m).get("backend") or "-")),
        ("Fast linear-attention path", lambda m: _fast_path(capacity[m])),
    ]
    rows += [(f"Peak VRAM, seq {n} (GiB)", length(n, "vram")) for n in lengths]
    rows += [(f"Step time, seq {n} (s)", length(n, "time")) for n in lengths]
    rows += [
        ("Training tokens/s, seq 2048", tokens),
        ("Plain PEFT step time vs Unsloth, seq 2048", lambda m: backend_ratio(capacity[m])),
        ("Torch fallback vs fast path, seq 2048", lambda m: fallback_ratio(capacity[m])),
        (
            "Batched, no checkpointing, vs nightly setup, seq 2048",
            lambda m: batch_ratio(capacity[m]),
        ),
        ("Generation, one stream (tokens/s)", lambda m: _num(serve(m).get("gen_tokens_per_s"))),
        ("Generation, all slots (tokens/s)", all_slots),
        ("First token p50 / p95 (ms)", first_token),
        ("Gate (requests/s)", lambda m: _gates(capacity[m])),
        ("Adapter conversion (s)", lambda m: _num(capacity[m].get("convert_s"))),
        ("Server restart (s)", lambda m: _num(capacity[m].get("restart_s"))),
    ]
    out = ["| | " + " | ".join(models) + " |", "|---|" + "---|" * len(models)]
    out += [f"| {label} | " + " | ".join(cell(m) for m in models) + " |" for label, cell in rows]
    return out


def _minutes(values: Iterable[float]) -> str:
    """'1.2-12.5' (minutes, one decimal) or '5.0' when the range is one value."""
    shown = sorted({f"{v:.1f}" for v in values}, key=float)
    return shown[0] if len(shown) == 1 else f"{shown[0]}-{shown[-1]}"


def _dollars(low: float, high: float) -> str:
    return f"${low:.2f}" if f"{low:.2f}" == f"{high:.2f}" else f"${low:.2f}-{high:.2f}"


def startup_parts(
    model: str, capacity: dict[str, Any], phases: list[dict[str, Any]], rental: dict[str, Any]
) -> list[tuple[str, float]]:
    """What a fresh rented machine spends before a night's training can start, as this run
    measured it (label, seconds): the trainer environment, the fast-path kernels, the base
    model's download and its load. The machine's boot is not measured."""
    parts: list[tuple[str, float]] = []
    done = {p["phase"]: p for p in phases if p.get("status") == "done"}
    for phase, label in (
        ("trainer-env", "installing the trainer environment"),
        ("fast-path", "installing the fast-path kernels (causal-conv1d is compiled)"),
    ):
        seconds = (done.get(phase) or {}).get("seconds")
        if seconds is not None:
            parts.append((label, float(seconds)))
    download = (rental.get("model_downloads") or {}).get(model) or {}
    if download.get("download_s") is not None:
        size = f" ({download['bytes'] / 1e9:.0f} GB)" if download.get("bytes") else ""
        parts.append((f"downloading the base model{size}", float(download["download_s"])))
    load = (capacity[model].get("train") or {}).get("load_s")
    if load is not None:
        parts.append(("loading it", float(load)))
    return parts


def night_section(
    capacity: dict[str, Any],
    models: list[str],
    price: float | None,
    phases: list[dict[str, Any]] | None = None,
    rental: dict[str, Any] | None = None,
) -> list[str]:
    """The night estimate of the largest model measured, in words, and what it would cost
    in option B (a GPU rented each night for the training only)."""
    found = [(m, capacity[m].get("night_estimate")) for m in models]
    found = [(m, e) for m, e in found if e]
    if not found:
        return []
    model, est = found[-1]
    lines = ["", f"## A learning night with {model} on this GPU (an estimate)", ""]
    if not est.get("possible"):
        return [*lines, f"Not possible here: {est.get('reason')}."]
    keys = sorted(est.get("train_min") or {}, key=int)
    train_min, total = est["train_min"], est.get("total_min") or {}
    batched_min = est.get("train_min_batched") or {}
    batched = est.get("batched") or {}
    tokens = " or ".join(f"{int(k) / 1e6:.1f}M" for k in keys)
    lines.append(
        f"- Training {tokens} tokens at seq {est.get('basis_seq')}, as the nightly trainer is "
        "set up (one row per micro-batch, gradient checkpointing on): "
        + " or ".join(f"{train_min[k]:.1f}" for k in keys)
        + f" min ({_num(est.get('train_tokens_per_s'), 0)} tokens/s measured)."
    )
    if batched_min:
        caveat = f" Caveat: {batched['caveat']}." if batched.get("caveat") else ""
        lines.append(
            f"- The same with {batched.get('batch_rows')} rows per micro-batch and no gradient "
            "checkpointing (what a GPU with memory to spare can run): "
            + " or ".join(f"{batched_min[k]:.1f}" for k in keys)
            + f" min ({_num(batched.get('train_tokens_per_s'), 0)} tokens/s measured).{caveat}"
        )
    elif batched.get("note"):
        lines.append(
            f"- {batched.get('batch_rows')} rows per micro-batch without gradient "
            f"checkpointing: {batched['note']}."
        )
    gates = sorted((est.get("gate_min") or {}).items(), key=lambda kv: int(kv[0][2:]))
    if gates:
        shown = ", ".join(f"{v:.0f} min at -np {k[2:]}" for k, v in gates)
        lines.append(
            f"- The gate, {est['assumptions']['gate_requests']} requests: {shown} (on the slow "
            "side: every measured request was as long as the gate's longest)."
        )
    gate_note = " and the gate at its fastest" if gates else ""
    lines.append(
        f"- Adapter conversion {est.get('convert_min')} min, two server starts "
        f"{est.get('restart_min')} min. With training{gate_note}: "
        + " or ".join(f"{total[k]:.0f}" for k in keys)
        + " min in all."
    )
    lines += option_b_lines(model, capacity, est, price, phases or [], rental or {})
    lines.append(
        "- This is arithmetic on the measured rates (night_estimate in capacity.yaml), not a "
        "measured night."
    )
    return lines


PLAN_B_PER_YEAR = "$1,300-3,900"  # docs/PLAN.md section 1, option B (1-2 H200 hours a night)
# How each provider bills a running machine, per its documentation (December 2026); the
# provider is what the user typed, so it is matched loosely.
BILLING = (
    ("runpod", "RunPod bills a running Pod per second"),
    ("vast", "Vast.ai bills a running instance per second"),
    ("lambda", "Lambda bills on-demand instances in one-minute increments, with no minimum"),
)


def billing_note(provider: str | None) -> str | None:
    name = (provider or "").lower()
    return next((note for key, note in BILLING if key in name), None)


def option_b_lines(
    model: str,
    capacity: dict[str, Any],
    est: dict[str, Any],
    price: float | None,
    phases: list[dict[str, Any]],
    rental: dict[str, Any],
) -> list[str]:
    """Option B's nightly cost: the training (between the batched setup and the nightly
    trainer's), which alone is only a lower bound, plus a fresh machine's start-up."""
    keys = sorted(est.get("train_min") or {}, key=int)
    if not keys:
        return []
    box = [float(est["train_min"][k]) for k in keys]
    batched = est.get("train_min_batched") or {}
    fast = [
        min(float(batched.get(k, est["train_min"][k])), b) for k, b in zip(keys, box, strict=True)
    ]
    low, high = min(fast), max(box)
    parts = startup_parts(model, capacity, phases, rental)
    startup_min = sum(s for _, s in parts) / 60.0
    load_min = next((s / 60.0 for label, s in parts if label == "loading it"), None)
    out = ["", "Renting this GPU each night for the training only (option B, which the plan "
           "prices for an H200; the conversion and the gate stay at home):"]  # fmt: skip
    out.append(f"- Training: {_minutes([low, high])} min a night.")
    if parts:
        detail = ", ".join(f"{label} {s / 60.0:.1f} min" for label, s in parts)
        out.append(
            f"- Start-up of a fresh machine each night, as measured here: {startup_min:.0f} min "
            f"({detail}); the machine's boot time and copying the night's data are not "
            "measured."
        )
    else:
        out.append("- Start-up of a fresh machine each night: not measured in this run.")
    if price:
        training = _dollars(low / 60.0 * price, high / 60.0 * price)
        night_low = (low + startup_min) / 60.0 * price
        night_high = (high + startup_min) / 60.0 * price
        out.append(
            f"- At ${price:g}/h: the training alone is {training} "
            "a night, a lower bound on the nightly cost; with the start-up "
            f"{_dollars(night_low, night_high)} a night, about "
            f"${night_low * 365:,.0f}-{night_high * 365:,.0f} a year (365 nights; docs/PLAN.md "
            f"section 1 assumed {PLAN_B_PER_YEAR} a year, for 1-2 hours a night)."
        )
        if load_min is not None and load_min < startup_min:
            prepared_low = (low + load_min) / 60.0 * price
            prepared_high = (high + load_min) / 60.0 * price
            out.append(
                "- With a prepared image (the trainer and kernels installed) and the base model "
                f"on a persistent volume, the start-up is about the load ({load_min:.1f} min): "
                f"{_dollars(prepared_low, prepared_high)} a night, plus the volume's storage."
            )
        known = billing_note(rental.get("provider"))
        how = (
            f"{known} (its documentation, December 2026)"
            if known
            else "check how the provider rounds (per second or per minute)"
        )
        out.append(
            f"- Billing: {how}; check whether a start has a minimum charge: a one-hour minimum "
            f"would make every night cost at least ${price:.2f}."
        )
    return out


def machine_resources(rental: dict[str, Any]) -> str:
    """'16 CPU threads (the host shows 128), 125 GiB RAM (the host shows 1007)': what the
    run could use, and the host's numbers where a container limit made them smaller."""

    def one(value: Any, host: Any, unit: str) -> str:
        text = f"{_num(value, 0)} {unit}"
        if value is not None and host is not None and float(host) > float(value):
            text += f" (the container's limit; the host shows {_num(host, 0)})"
        return text

    return (
        f"{one(rental.get('cpu_threads'), rental.get('cpu_threads_host'), 'CPU threads')}, "
        f"{one(rental.get('ram_gib'), rental.get('ram_gib_host'), 'GiB RAM')}"
    )


def render_summary(
    capacity: dict[str, Any] | None,
    models: list[str],
    rental: dict[str, Any],
    smoke: dict[str, str],
    phases: list[dict[str, Any]],
    problems: list[str],
) -> str:
    """summary.md: the short page the user sends back."""
    gpu = rental.get("gpu") or {}
    price = rental.get("price_usd_per_hour")
    lines = [
        f"# Test rental: {gpu.get('name') or 'unknown GPU'} at {rental.get('provider')}",
        "",
        f"- When: {rental.get('started_at') or '?'} to {rental.get('finished_at')} (UTC); "
        f"results `{rental.get('name')}`",
        f"- GPU: {gpu.get('name') or '?'}, {_gib(gpu.get('memory_total_mib'))} GiB, compute "
        f"capability {gpu.get('compute_capability') or '?'}, driver {gpu.get('driver') or '?'} "
        f"(CUDA {gpu.get('cuda') or '?'})",
        f"- Machine: {rental.get('cpu') or '?'}, {machine_resources(rental)}",
        f"- Software: torch {TORCH_VERSION} ({rental.get('torch_tag') or '?'}), llama.cpp "
        f"{rental.get('llama_cpp') or '?'} (nvcc {rental.get('nvcc') or '?'}), fla-core "
        f"{rental.get('fla_core') or 'not installed'}, causal-conv1d "
        f"{rental.get('causal_conv1d') or 'not installed'}",
    ]
    wall = rental.get("wall_s")
    if wall:
        cost = f", about ${price * wall / 3600:.2f}" if price else ""
        shown = f"${price:g}/h" if price else "unknown"
        lines.append(f"- Wall time {wall / 3600:.1f} h{cost} (price {shown}, as you entered it)")
    lines += ["", "## Results per model", ""]
    measured = [m for m in models if capacity and m in capacity]
    if measured:
        lines += model_table(capacity or {}, measured, smoke)
        lines += [
            "",
            "Peak VRAM: what the whole card had in use while training bf16 LoRA, 16 rows of "
            "that length per step, one row per micro-batch with gradient checkpointing (the "
            "nightly trainer's setup). OOM: did not fit. skip: not tried, because a shorter "
            "length did not fit, failed or took too long. failed: an error other than "
            "memory (in raw/). A value with ! used more than 95% of the card. The ratios "
            "are step times over the measured run's at seq 2048: above 1 is slower. "
            "Batched: several rows per micro-batch without gradient checkpointing, what a "
            "GPU with memory to spare can run.",
        ]
        lines += night_section(capacity or {}, measured, price, phases, rental)
    else:
        lines.append("No model was measured (see Problems).")
        if smoke:
            lines += ["", *(f"- {m} smoke test: {v}" for m, v in smoke.items())]
    lines += ["", "## Phases", "", "| Phase | Result | Minutes |", "|---|---|---|"]
    for p in phases:
        if p["phase"] == "pack":  # this step, still running while the summary is written
            continue
        minutes = "-" if p.get("seconds") is None else f"{p['seconds'] / 60:.1f}"
        note = f" ({p['note']})" if p.get("note") else ""
        lines.append(f"| {p['phase']} | {p['status']}{note} | {minutes} |")
    lines += ["", "## Problems", "", *([f"- {p}" for p in problems] or ["- none"])]
    lines += [
        "",
        "## Files",
        "",
        "`capacity.yaml` (every number), `smoke/` (each smoke test's report), `raw/` (each "
        "phase's JSON and the llama-server logs), `logs/` (this run's logs), `system/` (the "
        "machine), `pins/` (the model commits and file hashes downloaded), `rental.json`.",
        "",
    ]
    return "\n".join(lines)


def smoke_verdicts(smoke_dir: Path, models: Sequence[str]) -> dict[str, str]:
    """PASSED / FAILED per model from run/smoke/<model>[-peft]/report.json."""
    out: dict[str, str] = {}
    for model in models:
        first = load_json(smoke_dir / model / "report.json")
        retry = load_json(smoke_dir / f"{model}-peft" / "report.json")
        if not first and not retry:
            continue
        if first.get("passed"):
            train = (first.get("phases") or {}).get("train") or {}
            out[model] = f"PASSED ({(train.get('resolved') or {}).get('backend', '?')})"
        elif retry.get("passed"):
            out[model] = "PASSED with plain PEFT only (Unsloth failed)"
        else:
            last = retry or first
            out[model] = f"FAILED: {last.get('verdict') or last.get('error') or 'see report'}"
    return out


def pack(args: argparse.Namespace) -> int:
    from .schemas import SchemaError, dump_capacity, validate_capacity

    if not NAME_RE.match(args.name):
        raise ValueError(f"not a results name: {args.name!r}")
    work, root = Path(args.work), Path(args.results_root)
    dest = root / args.name
    if dest.exists():
        shutil.rmtree(dest)  # rebuilt from the work directory every time
    dest.mkdir(parents=True)
    env = read_env(work / "state" / "state.env")
    phases = read_phases(work / "state" / "phases.tsv")
    models = [m for m in args.models.split(",") if m]
    problems = [
        f"{p['phase']}: {p['status']}" + (f" ({p['note']})" if p.get("note") else "")
        for p in phases
        if p["status"] not in ("done", "skipped", "running")
    ]

    run = work / "run"
    for path in sorted(run.rglob("*")) if run.is_dir() else []:
        if path.is_file() and packable(path):
            limit = RAW_LOG_LIMIT if path.suffix == ".log" else LOG_LIMIT
            copy_capped(path, dest / "raw" / path.relative_to(run), limit)
    smoke = run / "smoke"
    for report in sorted(smoke.glob("*/report.json")) if smoke.is_dir() else []:
        copy_capped(report, dest / "smoke" / f"{report.parent.name}.json")
    logs = work / "logs"
    for path in sorted(logs.glob("*")) if logs.is_dir() else []:
        if path.is_file() and packable(path):
            copy_capped(path, dest / "logs" / path.name)
    system = work / "system"
    for path in sorted(system.glob("*")) if system.is_dir() else []:
        if path.is_file() and packable(path):
            text = path.read_text(encoding="utf-8", errors="replace")
            target = dest / "system" / path.name
            target.parent.mkdir(exist_ok=True)
            target.write_text(REDACT.sub(r"\1 (removed)", text), encoding="utf-8")

    pins = load_json(Path(args.pins)) if args.pins else {}
    if pins:
        write_json_atomic(dest / "pins" / "models.json", pins)
        lock_path = Path(args.repo) / "infra" / "versions.lock"
        if lock_path.is_file():
            old = lock_path.read_text(encoding="utf-8")
            try:
                new = lock_with_pins(old, pins)
            except (ValueError, KeyError) as exc:  # the pins stay in models.json either way
                problems.append(f"could not write the pins into a copy of versions.lock: {exc}")
            else:
                if new != old:
                    diff = difflib.unified_diff(
                        old.splitlines(keepends=True), new.splitlines(keepends=True),
                        "a/infra/versions.lock", "b/infra/versions.lock",
                    )  # fmt: skip
                    (dest / "pins" / "versions.lock.diff").write_text(
                        "".join(diff), encoding="utf-8"
                    )

    now = dt.datetime.now(dt.UTC).replace(microsecond=0)
    started = _float(env.get("STARTED_AT"))
    rental: dict[str, Any] = {
        "name": args.name,
        "provider": env.get("PROVIDER") or "unknown",
        "price_usd_per_hour": _float(env.get("PRICE")),
        "started_at": _iso(started) if started else None,
        "finished_at": _iso(now.timestamp()),
        "gpu": {
            "name": env.get("GPU_NAME"),
            "memory_total_mib": _float(env.get("GPU_MIB")),
            "compute_capability": env.get("GPU_CC"),
            "driver": env.get("GPU_DRIVER"),
            "cuda": env.get("GPU_CUDA"),
            "count": _float(env.get("GPU_COUNT")),
        },
        "cpu": env.get("CPU_MODEL"),
        # what this run could use: the smaller of the machine's and the container's limits
        "cpu_threads": _float(env.get("CPU_THREADS")),
        "ram_gib": _float(env.get("RAM_GIB")),
        # what the machine shows (nproc, /proc/meminfo) and the container's cgroup limits
        "cpu_threads_host": _float(env.get("CPU_THREADS_HOST")),
        "ram_gib_host": _float(env.get("RAM_GIB_HOST")),
        "cgroup_limits": {
            "cpus": _float(env.get("CGROUP_CPUS")),
            "memory_gib": _float(env.get("CGROUP_MEM_GIB")),
        },
        "build_jobs": _float(env.get("BUILD_JOBS")),
        "disk_free_gb_at_start": _float(env.get("DISK_FREE_GB")),
        "torch_tag": env.get("TORCH_TAG"),
        "torch_reason": env.get("TORCH_REASON"),
        "nvcc": env.get("NVCC_VERSION"),
        "llama_cpp": env.get("LLAMA_TAG"),
        "fla_core": env.get("FLA_CORE") or None,
        "causal_conv1d": env.get("CAUSAL_CONV1D") or None,
        "fast_path_note": env.get("FAST_PATH_NOTE") or None,
        "kit_commit": env.get("KIT_COMMIT") or None,
        "options": env.get("OPTIONS") or None,
        "model_downloads": {
            m: {k: r.get(k) for k in ("revision", "bytes", "download_s", "verified_against")}
            for m, r in (pins.get("models") or {}).items()
        },
    }
    if started:
        rental["wall_s"] = round(now.timestamp() - started, 1)
    write_json_atomic(dest / "rental.json", {**rental, "phases": phases})

    docs = []
    for model in models:
        path = work / "capacity" / f"{model}.yaml"
        raw = work / "capacity" / f"{model}.yaml.unvalidated.json"
        if path.is_file():
            import yaml

            docs.append(yaml.safe_load(path.read_text(encoding="utf-8")))
            copy_capped(path, dest / "capacity" / path.name)
        elif raw.is_file():
            docs.append(json.loads(raw.read_text(encoding="utf-8")))
            copy_capped(raw, dest / "capacity" / raw.name)
            problems.append(f"{model}: its capacity file did not pass the schema (kept as JSON)")
    capacity: dict[str, Any] | None = None
    if docs:
        try:
            capacity = merge_capacity(docs, rental)
            validated = validate_capacity(capacity)
        except (ValueError, SchemaError) as exc:
            problems.append(f"the merged capacity file did not pass the schema: {exc}")
            if capacity is not None:
                (dest / "capacity.unvalidated.json").write_text(
                    json.dumps(capacity, indent=1, default=str) + "\n", encoding="utf-8"
                )
        else:
            header = (
                f"# A TEST RENTAL ({rental['provider']}, {rental['gpu']['name']}), written by\n"
                "# infra/rental/run-test.sh. Not the box's config/capacity.yaml: it informs\n"
                "# the choice of hardware (docs/PLAN.md, section 1).\n"
            )
            dump_capacity(validated, dest / "capacity.yaml", header)
    smoke_status = smoke_verdicts(smoke, models)
    problems += [f"{m} smoke test {v}" for m, v in smoke_status.items() if v.startswith("FAILED")]
    summary = render_summary(capacity, models, rental, smoke_status, phases, problems)
    (dest / "summary.md").write_text(summary, encoding="utf-8")

    tarball = root / f"{args.name}.tar.gz"
    with tarfile.open(tarball, "w:gz") as tar:
        tar.add(dest, arcname=args.name)
    print(f"summary: {dest / 'summary.md'}")
    print(f"tarball: {tarball} ({max(1, tarball.stat().st_size // 1024)} KiB)")
    return 0


def _float(value: str | None) -> float | None:
    try:
        return float(value) if value not in (None, "") else None
    except ValueError:
        return None


def _iso(unix: float) -> str:
    stamp = dt.datetime.fromtimestamp(unix, dt.UTC).replace(microsecond=0)
    return stamp.isoformat().replace("+00:00", "Z")


# ---------------------------------------------------------------------------------------
# command line


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="python -m selflearning.cli.rental",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = p.add_subparsers(dest="command", required=True)
    t = sub.add_parser("torch-index", help="print shell assignments for the torch build")
    t.add_argument("--driver", required=True)
    t.add_argument("--cc", required=True, help="compute capability, e.g. 8.9")
    r = sub.add_parser("tier", help="the tier of one GPU's VRAM in MiB")
    r.add_argument("--vram-mib", type=int, required=True)
    n = sub.add_parser("results-name")
    n.add_argument("--provider", required=True)
    n.add_argument("--gpu", required=True)
    n.add_argument("--unix", type=float, help="the time (default now)")
    f = sub.add_parser("fetch-model")
    f.add_argument("--model", required=True)
    f.add_argument("--lock", required=True, type=Path)
    f.add_argument("--pins", required=True, type=Path)
    f.add_argument("--models-dir", required=True, type=Path)
    f.add_argument("--hf-cli", required=True)
    f.add_argument("--hub-python", required=True, help="a Python with huggingface_hub")
    f.add_argument("--convert-python", required=True, help="a Python with llama.cpp's pins")
    f.add_argument("--llama-cpp-dir", required=True, type=Path)
    f.add_argument("--quantize", required=True, help="the pinned llama-quantize")
    f.add_argument("--quants", default="Q8_0")
    f.add_argument("--keep-f16", action="store_true")
    f.add_argument("--dry-run", action="store_true")
    k = sub.add_parser("pack")
    k.add_argument("--work", required=True)
    k.add_argument("--results-root", required=True)
    k.add_argument("--name", required=True)
    k.add_argument("--repo", required=True)
    k.add_argument("--models", required=True, help="comma list, in the order measured")
    k.add_argument("--pins")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "torch-index":
            print(choose_torch(args.driver, args.cc).shell(), end="")
            return 0
        if args.command == "tier":
            from .schemas import tier_for_vram

            print(tier_for_vram([args.vram_mib]))
            return 0
        if args.command == "results-name":
            now = dt.datetime.now(dt.UTC)
            when = dt.datetime.fromtimestamp(args.unix, dt.UTC) if args.unix else now
            print(results_name(args.provider, args.gpu, when))
            return 0
        if args.command == "fetch-model":
            opts = FetchOptions(
                model=args.model, lock=args.lock, pins=args.pins, models_dir=args.models_dir,
                hf_cli=args.hf_cli, hub_python=args.hub_python,
                convert_python=args.convert_python, llama_cpp_dir=args.llama_cpp_dir,
                quantize=args.quantize,
                quants=tuple(q for q in args.quants.split(",") if q),
                keep_f16=args.keep_f16, dry_run=args.dry_run,
            )  # fmt: skip
            Fetcher(opts).fetch()
            return 0
        return pack(args)
    except Unsupported as exc:
        print(f"UNSUPPORTED: {exc}", file=sys.stderr)
        return 3
    except (FetchError, OSError, ValueError, KeyError) as exc:
        print(f"rental: error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
