#!/usr/bin/env bash
# infra/fetch-models.sh: download, convert and verify every model and Kiwix file pinned in
# infra/versions.lock. Run it on the brain VM, as the user that owns /srv/selflearning,
# after docker/build.sh has built the llama.cpp image.
#
#   infra/fetch-models.sh --record        first run: download everything, pin it, write hashes
#   infra/fetch-models.sh                 later runs: fetch what is missing, verify everything
#   infra/fetch-models.sh --only qwen3.5-2b --only wikipedia-en-simple-nopic
#   infra/fetch-models.sh --verify-only   no network, no docker: hash what is on disk
#   infra/fetch-models.sh --dry-run       print what would happen, change nothing
#
# What it does, per entry of infra/versions.lock:
#   [models.<name>] kind "hf"   `hf download <hf_repo> --revision <revision>` of the `files`
#       patterns into <root>/models/hf/<name>/, then, with the pinned llama.cpp image (no
#       network), convert_hf_to_gguf.py to f16 and llama-quantize to each quant in `gguf`,
#       into <root>/models/gguf/<name>/<name>-<quant>.gguf. The served GGUF is always built
#       from the exact copy the trainer uses.
#   [models.<name>] kind "gguf" a ready-made GGUF (the advisory judge), downloaded the same
#       way into <root>/models/hf/<name>/ and hard-linked, for each quant in `gguf`, to
#       <root>/models/gguf/<name>/<name>-<quant>.gguf, so every served file has the same
#       kind of path.
#   [zim.<name>]                curl the url into <root>/zim/.
# Every file is checked against its sha256 in infra/versions.lock; nothing unverified is
# used. Downloads run in the llama.cpp image (its pinned huggingface_hub provides `hf`) as
# your uid, so the host needs only bash, python3 >= 3.11, curl and docker.
#
# --record is trust on first use, said loudly: it pins whatever the publisher serves today.
# It resolves revision "main" to the commit it downloads, checks every file against the
# hub's own LFS sha256 (or git blob id) for that commit, checks each ZIM file against the
# .sha256 Kiwix publishes next to it when there is one, and only then writes the commit
# and the hashes into infra/versions.lock. It never overwrites a recorded value: to re-pin,
# edit the lock by hand (set revision back to "main" and empty the table), then commit.
#
# At the end it writes <root>/models/MANIFEST.json: every verified file with its sha256 and
# size, the source revision, and the llama.cpp commit and image that built each GGUF.
set -euo pipefail
umask 022

PROG="fetch-models"
info() { printf '[%s] %s\n' "$PROG" "$*" >&2; }
warn() { printf '[%s] WARNING: %s\n' "$PROG" "$*" >&2; }
die() {
    printf '[%s] ERROR: %s\n' "$PROG" "$*" >&2
    exit 1
}
loud() {
    local line
    line="$(printf '%*s' 78 '' | tr ' ' '!')"
    printf '%s\n' "$line" "$@" "$line" >&2
}

usage() {
    cat <<'EOF'
Usage: infra/fetch-models.sh [options]

  --record             pin and record what is downloaded (trust on first use; see above)
  --only NAME          only this [models.NAME] or [zim.NAME] entry (repeatable)
  --include-optional   also entries with fetch_by_default = false (the 9B)
  --skip-zim           models only
  --skip-models        ZIM files only
  --skip-gguf          download and verify, but do not build GGUF files
  --rebuild-gguf       rebuild GGUF files even when they exist (checked against the record)
  --verify-only        hash what is on disk against the lock; no network, no docker
  --dry-run            print the commands and lock edits instead of running them
  --root DIR           data root (default /srv/selflearning)
  --lock FILE          versions lock (default: infra/versions.lock of this checkout)
  --image IMAGE        llama.cpp image for downloads and conversion
                       (default: [local_images].llama_cpp_cpu in the lock)
  -h, --help           this text

Environment: HF_TOKEN is passed to the download container if set (none of the pinned repos
needs one).
EOF
}

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOCK="$REPO_ROOT/infra/versions.lock"
ROOT="/srv/selflearning"
IMAGE=""
RECORD=0
DRY_RUN=0
VERIFY_ONLY=0
SKIP_ZIM=0
SKIP_MODELS=0
SKIP_GGUF=0
REBUILD_GGUF=0
INCLUDE_OPTIONAL=0
ONLY=()

while [[ $# -gt 0 ]]; do
    case "$1" in
        --record) RECORD=1 ;;
        --only)
            [[ $# -ge 2 ]] || die "--only needs a name"
            ONLY+=("$2")
            shift
            ;;
        --include-optional) INCLUDE_OPTIONAL=1 ;;
        --skip-zim) SKIP_ZIM=1 ;;
        --skip-models) SKIP_MODELS=1 ;;
        --skip-gguf) SKIP_GGUF=1 ;;
        --rebuild-gguf) REBUILD_GGUF=1 ;;
        --verify-only) VERIFY_ONLY=1 ;;
        --dry-run) DRY_RUN=1 ;;
        --root)
            [[ $# -ge 2 ]] || die "--root needs a directory"
            ROOT="$2"
            shift
            ;;
        --lock)
            [[ $# -ge 2 ]] || die "--lock needs a file"
            LOCK="$2"
            shift
            ;;
        --image)
            [[ $# -ge 2 ]] || die "--image needs an image name"
            IMAGE="$2"
            shift
            ;;
        -h | --help)
            usage
            exit 0
            ;;
        *) die "unknown argument: $1 (see --help)" ;;
    esac
    shift
done

if [[ "$VERIFY_ONLY" == 1 && "$RECORD" == 1 ]]; then
    die "--verify-only and --record exclude each other"
fi
ROOT="${ROOT%/}"

# ---------------------------------------------------------------------------------------
# Host tools.
command -v python3 >/dev/null 2>&1 || die "python3 is required (3.11 or newer, for tomllib)"
python3 -I -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' ||
    die "python3 is $(python3 -I -c 'import sys; print(sys.version.split()[0])'); 3.11 or newer is required (tomllib)"
[[ -f "$LOCK" ]] || die "no versions lock at $LOCK"

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$WORK/results"
TOOL="$WORK/locktool.py"

# The embedded helper: reads the lock, edits it by careful text replacement (comments and
# layout stay; every edit is re-parsed and compared before the atomic write), hashes files
# and writes the manifest.
cat >"$TOOL" <<'PY'
import argparse
import copy
import fnmatch
import hashlib
import json
import os
import re
import sys
import tempfile
import time
import tomllib
from pathlib import Path

HEADER = re.compile(r"^\s*\[(?!\[)\s*(.+?)\s*\]\s*(?:#.*)?$")
HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def fail(msg, code=1):
    print(f"[fetch-models] ERROR: {msg}", file=sys.stderr)
    sys.exit(code)


def load(lock):
    return tomllib.loads(Path(lock).read_text(encoding="utf-8"))


def split_key(dotted):
    parts, cur, i = [], "", 0
    while i < len(dotted):
        c = dotted[i]
        if c == '"':
            j = dotted.index('"', i + 1)
            cur += dotted[i + 1:j]
            i = j + 1
        elif c == ".":
            parts.append(cur.strip())
            cur, i = "", i + 1
        else:
            cur, i = cur + c, i + 1
    parts.append(cur.strip())
    return tuple(parts)


def toml_key(key):
    return key if re.fullmatch(r"[A-Za-z0-9_-]+", key) else json.dumps(key)


def dig(data, path):
    for p in path:
        data = data[p]
    return data


def header_index(lines, path):
    for i, line in enumerate(lines):
        m = HEADER.match(line)
        if m and split_key(m.group(1)) == tuple(path):
            return i
    fail(f"table [{'.'.join(toml_key(p) for p in path)}] is missing from the lock")


def write_checked(lock, old_text, new_lines, expected):
    new_text = "".join(new_lines)
    if tomllib.loads(new_text) != expected:
        fail("internal error: the lock edit did not produce the expected document; nothing written")
    if new_text == old_text:
        return
    lock = Path(lock)
    fd, tmp = tempfile.mkstemp(dir=lock.parent, prefix=".versions.lock.")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(new_text)
    os.chmod(tmp, lock.stat().st_mode & 0o777)
    os.replace(tmp, lock)


def set_string(lock, path, key, value, dry_run):
    """Set path.key = "value" in place; the key must exist and hold a string."""
    text = Path(lock).read_text(encoding="utf-8")
    old = tomllib.loads(text)
    lines = text.splitlines(keepends=True)
    h = header_index(lines, path)
    pat = re.compile(r'^(\s*(?:' + re.escape(key) + r'|"' + re.escape(key) + r'")\s*=\s*)"(?:[^"\\]|\\.)*"(.*)$', re.S)
    for i in range(h + 1, len(lines)):
        if HEADER.match(lines[i]):
            break
        m = pat.match(lines[i])
        if m:
            lines[i] = m.group(1) + json.dumps(value) + m.group(2)
            break
    else:
        fail(f"key {key} is missing from [{'.'.join(path)}] in the lock")
    expected = copy.deepcopy(old)
    dig(expected, path)[key] = value
    if dry_run:
        print(f"would set [{'.'.join(toml_key(p) for p in path)}] {key} = {json.dumps(value)}")
        return
    write_checked(lock, text, lines, expected)


def set_table(lock, path, entries, note, dry_run):
    """Replace the block right under [path] (comments and keys up to the first blank line)."""
    text = Path(lock).read_text(encoding="utf-8")
    old = tomllib.loads(text)
    lines = text.splitlines(keepends=True)
    h = header_index(lines, path)
    end = h + 1
    while end < len(lines) and lines[end].strip() and not HEADER.match(lines[end]):
        end += 1
    block = [f"# {note}\n"] + [f"{toml_key(k)} = {json.dumps(v)}\n" for k, v in sorted(entries.items())]
    lines[h + 1:end] = block
    expected = copy.deepcopy(old)
    table = dig(expected, path)
    for k in [k for k, v in table.items() if not isinstance(v, dict)]:
        del table[k]
    table.update(entries)
    if dry_run:
        print(f"would write [{'.'.join(toml_key(p) for p in path)}] with {len(entries)} entries")
        return
    write_checked(lock, text, lines, expected)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(16 << 20):
            h.update(chunk)
    return h.hexdigest()


def git_blob_sha1(path, size):
    h = hashlib.sha1()
    h.update(f"blob {size}\0".encode())
    with open(path, "rb") as f:
        while chunk := f.read(16 << 20):
            h.update(chunk)
    return h.hexdigest()


def scan(directory):
    """Regular files under directory, skipping anything hidden (.cache/, .partial-*)."""
    out = {}
    root = Path(directory)
    if not root.is_dir():
        return out
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        for name in sorted(filenames):
            if name.startswith("."):
                continue
            p = Path(dirpath, name)
            if p.is_symlink() or not p.is_file():
                fail(f"{p} is not a regular file; refusing to hash it")
            out[p.relative_to(root).as_posix()] = p
    return out


def hash_all(files):
    result = {}
    for rel, p in files.items():
        size = p.stat().st_size
        t = time.monotonic()
        digest = sha256_file(p)
        secs = time.monotonic() - t
        if size > (256 << 20):
            print(f"[fetch-models]   hashed {rel} ({size / 2**30:.1f} GiB, {secs:.0f} s)", file=sys.stderr)
        result[rel] = {"sha256": digest, "size": size}
    return result


def cmd_list(a):
    lock = load(a.lock)
    section = lock.get(a.section, {})
    only = set(a.only or [])
    names = []
    for name, entry in section.items():
        if only:
            if name in only:
                names.append(name)
        elif entry.get("fetch_by_default", True) or a.include_optional:
            names.append(name)
    for name in names:
        print(name)


def cmd_only_check(a):
    lock = load(a.lock)
    known = set(lock.get("models", {})) | set(lock.get("zim", {}))
    unknown = [n for n in a.only if n not in known]
    if unknown:
        fail(f"--only: no [models.*] or [zim.*] entry named {', '.join(unknown)}; known: {', '.join(sorted(known))}")


def cmd_get(a):
    value = dig(load(a.lock), a.path)
    if isinstance(value, list):
        print("\n".join(str(v) for v in value))
    elif isinstance(value, bool):
        print("true" if value else "false")
    else:
        print(value)


def cmd_check(a):
    """Compare the files in a directory with a recorded table.

    Exit 0 = all match; 3 = nothing recorded; 4 = some recorded files missing (others ok);
    5 = mismatch or unexpected file (integrity problem: stop)."""
    lock = load(a.lock)
    table = dig(lock, a.path)
    recorded = {k: v for k, v in table.items() if isinstance(v, str)}
    files = scan(a.dir)
    if a.expect:
        files = {k: v for k, v in files.items() if k in set(a.expect)}
    if not recorded:
        print(json.dumps({"status": "unrecorded", "present": sorted(files)}))
        sys.exit(3)
    missing = sorted(set(recorded) - set(files))
    unexpected = sorted(set(files) - set(recorded))
    hashed = hash_all({k: v for k, v in files.items() if k in recorded})
    bad = sorted(k for k, v in hashed.items() if v["sha256"] != recorded[k])
    report = {"status": "ok", "files": hashed, "missing": missing, "unexpected": unexpected, "mismatch": bad}
    if bad or unexpected:
        report["status"] = "integrity"
        for k in bad:
            print(f"[fetch-models]   MISMATCH {Path(a.dir, k)}: sha256 {hashed[k]['sha256']}, recorded {recorded[k]}", file=sys.stderr)
        for k in unexpected:
            print(f"[fetch-models]   UNEXPECTED {Path(a.dir, k)} is not in the recorded table", file=sys.stderr)
        code = 5
    elif missing:
        report["status"] = "missing"
        code = 4
    else:
        code = 0
    if a.out:
        Path(a.out).write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({"status": report["status"], "missing": missing}))
    sys.exit(code)


def cmd_record(a):
    """Hash a directory, cross-check against hub metadata if given, write the table."""
    files = scan(a.dir)
    if a.expect:
        missing = sorted(set(a.expect) - set(files))
        if missing:
            fail(f"expected files missing from {a.dir}: {', '.join(missing)}")
        files = {k: v for k, v in files.items() if k in set(a.expect)}
    if not files:
        fail(f"nothing to record in {a.dir}")
    hashed = hash_all(files)
    if a.hub_meta:
        meta = json.loads(Path(a.hub_meta).read_text(encoding="utf-8"))
        hub = meta["files"]
        patterns = [p + "*" if p.endswith("/") else p for p in (a.patterns or [])]
        wanted = sorted(p for p in hub if any(fnmatch.fnmatch(p, pat) for pat in patterns))
        problems = []
        for rel, info in hashed.items():
            h = hub.get(rel)
            if h is None:
                problems.append(f"{rel}: not in the hub's file list at {meta['sha']}")
            elif h["size"] != info["size"]:
                problems.append(f"{rel}: size {info['size']}, hub says {h['size']}")
            elif h.get("lfs_sha256"):
                if h["lfs_sha256"] != info["sha256"]:
                    problems.append(f"{rel}: sha256 {info['sha256']}, hub LFS says {h['lfs_sha256']}")
            elif h.get("blob_id"):
                blob = git_blob_sha1(files[rel], info["size"])
                if blob != h["blob_id"]:
                    problems.append(f"{rel}: git blob {blob}, hub says {h['blob_id']}")
            else:
                problems.append(f"{rel}: the hub gave no hash to compare with")
        for rel in wanted:
            if rel not in hashed:
                problems.append(f"{rel}: on the hub at {meta['sha']} but not downloaded")
        if problems:
            fail("the download does not match the hub's own hashes; nothing recorded:\n  " + "\n  ".join(problems))
        print(f"[fetch-models]   cross-checked {len(hashed)} files against the hub at {meta['sha']}", file=sys.stderr)
    note = f"recorded by fetch-models.sh --record on {time.strftime('%Y-%m-%d', time.gmtime())} (trust on first use)"
    set_table(a.lock, a.path, {k: v["sha256"] for k, v in hashed.items()}, note, a.dry_run)
    if a.out:
        Path(a.out).write_text(json.dumps({"status": "ok", "files": hashed}, indent=1), encoding="utf-8")


def cmd_set(a):
    set_string(a.lock, a.path, a.key, a.value, a.dry_run)


def cmd_hash(a):
    print(sha256_file(a.file))


def cmd_manifest(a):
    lock = load(a.lock)
    out = Path(a.out)
    root = Path(a.root)
    try:
        manifest = json.loads(out.read_text(encoding="utf-8"))
        if manifest.get("schema") != 1:
            manifest = {}
    except (OSError, ValueError):
        manifest = {}
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    models = manifest.get("models", {})
    zims = manifest.get("zim", {})
    # Forget entries the lock no longer has.
    models = {k: v for k, v in models.items() if k in lock.get("models", {})}
    zims = {k: v for k, v in zims.items() if k in lock.get("zim", {})}
    results = Path(a.results)
    for f in sorted(results.glob("*.json")):
        r = json.loads(f.read_text(encoding="utf-8"))
        section, name, part = r["section"], r["name"], r["part"]
        files = [{"path": (Path(r["dir_rel"]) / rel).as_posix(), "sha256": v["sha256"], "size": v["size"]}
                 for rel, v in sorted(r["files"].items())]
        if section == "zim":
            entry = lock["zim"][name]
            zims[name] = {"url": entry["url"], "files": files, "verified_at": now}
            continue
        entry = lock["models"][name]
        m = models.setdefault(name, {})
        m.update({"kind": entry.get("kind", "hf"), "role": entry.get("role", ""), "hf_repo": entry["hf_repo"],
                  "revision": entry["revision"], "verified_at": now})
        if part == "source":
            m["files"] = files
        else:
            for item in files:
                item["quant"] = Path(item["path"]).name.removeprefix(f"{name}-").removesuffix(".gguf")
                if entry.get("kind", "hf") == "gguf":
                    item["built_from"] = f"downloaded ready-made (hard link of a file in models/hf/{name})"
                    continue
                item["built_from"] = f"models/hf/{name}"
                item["llama_cpp_tag"] = lock["llama_cpp"]["tag"]
                item["llama_cpp_commit"] = lock["llama_cpp"]["commit"]
                item["image"] = a.image
                item["image_id"] = a.image_id
            m["gguf"] = files
    manifest = {
        "schema": 1,
        "generated_at": now,
        "generated_by": "infra/fetch-models.sh",
        "root": str(root),
        "paths_are_relative_to": "root",
        "versions_lock_sha256": sha256_file(a.lock),
        "llama_cpp": {"tag": lock["llama_cpp"]["tag"], "commit": lock["llama_cpp"]["commit"]},
        "models": dict(sorted(models.items())),
        "zim": dict(sorted(zims.items())),
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=out.parent, prefix=".MANIFEST.")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1)
        f.write("\n")
    os.chmod(tmp, 0o644)
    os.replace(tmp, out)


def cmd_result(a):
    """Store a check/record report as a manifest input."""
    report = json.loads(Path(a.report).read_text(encoding="utf-8"))
    report.update({"section": a.section, "name": a.name, "part": a.part, "dir_rel": a.dir_rel})
    Path(a.results, f"{a.section}.{a.name}.{a.part}.json").write_text(json.dumps(report), encoding="utf-8")


def main():
    p = argparse.ArgumentParser(prog="locktool")
    sub = p.add_subparsers(dest="cmd", required=True)

    def path_arg(s):
        return split_key(s)

    s = sub.add_parser("list"); s.add_argument("--lock", required=True); s.add_argument("section")
    s.add_argument("--only", action="append"); s.add_argument("--include-optional", action="store_true"); s.set_defaults(f=cmd_list)
    s = sub.add_parser("only-check"); s.add_argument("--lock", required=True); s.add_argument("only", nargs="+"); s.set_defaults(f=cmd_only_check)
    s = sub.add_parser("get"); s.add_argument("--lock", required=True); s.add_argument("path", type=path_arg); s.set_defaults(f=cmd_get)
    s = sub.add_parser("check"); s.add_argument("--lock", required=True); s.add_argument("path", type=path_arg)
    s.add_argument("--dir", required=True); s.add_argument("--expect", nargs="*"); s.add_argument("--out"); s.set_defaults(f=cmd_check)
    s = sub.add_parser("record"); s.add_argument("--lock", required=True); s.add_argument("path", type=path_arg)
    s.add_argument("--dir", required=True); s.add_argument("--expect", nargs="*"); s.add_argument("--hub-meta")
    s.add_argument("--patterns", nargs="*"); s.add_argument("--out"); s.add_argument("--dry-run", action="store_true"); s.set_defaults(f=cmd_record)
    s = sub.add_parser("set"); s.add_argument("--lock", required=True); s.add_argument("path", type=path_arg)
    s.add_argument("key"); s.add_argument("value"); s.add_argument("--dry-run", action="store_true"); s.set_defaults(f=cmd_set)
    s = sub.add_parser("hash"); s.add_argument("file"); s.set_defaults(f=cmd_hash)
    s = sub.add_parser("result"); s.add_argument("--results", required=True); s.add_argument("--report", required=True)
    s.add_argument("--section", required=True); s.add_argument("--name", required=True); s.add_argument("--part", required=True)
    s.add_argument("--dir-rel", required=True); s.set_defaults(f=cmd_result)
    s = sub.add_parser("manifest"); s.add_argument("--lock", required=True); s.add_argument("--root", required=True)
    s.add_argument("--out", required=True); s.add_argument("--results", required=True)
    s.add_argument("--image", default=""); s.add_argument("--image-id", default=""); s.set_defaults(f=cmd_manifest)
    a = p.parse_args()
    a.f(a)


main()
PY

lt() { python3 -I "$TOOL" "$@"; }

# Shell-quote a command for display.
show_cmd() {
    local out="" a
    for a in "$@"; do
        out+="$(printf '%q' "$a") "
    done
    printf '%s' "${out% }"
}

# Run a command, or print it with --dry-run.
run() {
    if [[ "$DRY_RUN" == 1 ]]; then
        printf '%s\n' "$(show_cmd "$@")"
        return 0
    fi
    printf '+ %s\n' "$(show_cmd "$@")" >&2
    "$@"
}

# ---------------------------------------------------------------------------------------
# Settings from the lock.
if [[ ${#ONLY[@]} -gt 0 ]]; then
    lt only-check --lock "$LOCK" "${ONLY[@]}"
fi
LLAMA_TAG="$(lt get --lock "$LOCK" llama_cpp.tag)"
LLAMA_COMMIT="$(lt get --lock "$LOCK" llama_cpp.commit)"
if [[ -z "$IMAGE" ]]; then
    IMAGE="$(lt get --lock "$LOCK" local_images.llama_cpp_cpu)"
fi
list_args=()
for n in "${ONLY[@]}"; do
    list_args+=(--only "$n")
done
if [[ "$INCLUDE_OPTIONAL" == 1 ]]; then
    list_args+=(--include-optional)
fi
MODEL_NAMES=()
ZIM_NAMES=()
if [[ "$SKIP_MODELS" == 0 ]]; then
    mapfile -t MODEL_NAMES < <(lt list --lock "$LOCK" models "${list_args[@]}")
fi
if [[ "$SKIP_ZIM" == 0 ]]; then
    mapfile -t ZIM_NAMES < <(lt list --lock "$LOCK" zim "${list_args[@]}")
fi
[[ ${#MODEL_NAMES[@]} -gt 0 || ${#ZIM_NAMES[@]} -gt 0 ]] || die "nothing selected"

info "lock: $LOCK (llama.cpp $LLAMA_TAG, $LLAMA_COMMIT)"
info "root: $ROOT; image: $IMAGE"
info "models: ${MODEL_NAMES[*]:-(none)}"
info "zim: ${ZIM_NAMES[*]:-(none)}"
if [[ "$DRY_RUN" == 1 ]]; then
    info "dry run: nothing is downloaded, built or written"
fi

if [[ "$RECORD" == 1 ]]; then
    loud "TRUST ON FIRST USE: --record pins whatever is served right now." \
        "It checks each Hugging Face file against the hub's own hash for the commit it" \
        "downloads and each ZIM against Kiwix's published .sha256 when available, then" \
        "writes the commit and hashes into $LOCK." \
        "Those first copies are trusted, not proven. Review the diff and commit the lock."
    if [[ "$DRY_RUN" == 0 && ! -w "$LOCK" ]]; then
        die "--record writes $LOCK, which you cannot write (run as the checkout's owner)"
    fi
fi

# ---------------------------------------------------------------------------------------
# Preconditions on the host.
if [[ "$DRY_RUN" == 0 ]]; then
    for d in "$ROOT/models/hf" "$ROOT/models/gguf" "$ROOT/zim" "$ROOT/run"; do
        if [[ ! -d "$d" ]]; then
            mkdir -p "$d" 2>/dev/null || die "cannot create $d. Create the data root first, for example:
    sudo install -d -o $(id -un) -g $(id -gn) $ROOT $ROOT/models $ROOT/zim $ROOT/run"
        fi
        [[ -w "$d" ]] || die "$d is not writable by $(id -un); fix its owner (sudo chown -R $(id -un) $d)"
    done
    exec 9>"$ROOT/run/fetch-models.lock"
    command -v flock >/dev/null 2>&1 || die "flock (util-linux) is required"
    flock -n 9 || die "another fetch-models.sh is running (lock: $ROOT/run/fetch-models.lock)"
fi
NEED_DOCKER=0
if [[ "$VERIFY_ONLY" == 0 && ${#MODEL_NAMES[@]} -gt 0 ]]; then
    NEED_DOCKER=1
fi
IMAGE_ID=""
if [[ "$NEED_DOCKER" == 1 && "$DRY_RUN" == 0 ]]; then
    command -v docker >/dev/null 2>&1 || die "docker is required (or use --verify-only)"
    IMAGE_ID="$(docker image inspect --format '{{.Id}}' "$IMAGE" 2>/dev/null)" ||
        die "image $IMAGE not found: build it first (docker/build.sh llama-cpp-cpu)"
    info "image id: $IMAGE_ID"
fi
if [[ "$VERIFY_ONLY" == 0 && ${#ZIM_NAMES[@]} -gt 0 && "$DRY_RUN" == 0 ]]; then
    command -v curl >/dev/null 2>&1 || die "curl is required for the ZIM downloads"
fi

UIDGID="$(id -u):$(id -g)"
# Common, locked-down container settings. Downloads need the network; conversion gets none.
DOCKER_BASE=(docker run --rm --user "$UIDGID" --cap-drop ALL --security-opt no-new-privileges
    -e HF_HOME=/tmp/hf -e HF_HUB_DISABLE_TELEMETRY=1 -e DO_NOT_TRACK=1)
DOCKER_ONLINE=("${DOCKER_BASE[@]}" -e HF_HUB_OFFLINE=0 -e TRANSFORMERS_OFFLINE=0)
if [[ -n "${HF_TOKEN:-}" ]]; then
    DOCKER_ONLINE+=(-e HF_TOKEN)
fi
DOCKER_OFFLINE=("${DOCKER_BASE[@]}" --network none --read-only --tmpfs "/tmp:rw,exec,size=4g")

FAILED=()
fail_entry() {
    warn "$1: $2"
    FAILED+=("$1")
}

# The hub metadata for one revision: the commit it resolves to and, per file, size and LFS
# sha256 or git blob id. Runs in the image (it has huggingface_hub).
hub_meta() {
    local repo=$1 rev=$2 out=$3
    "${DOCKER_ONLINE[@]}" -i "$IMAGE" python3 - "$repo" "$rev" >"$out" <<'PY'
import json
import sys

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
PY
}

# ---------------------------------------------------------------------------------------
# One model.
fetch_model() {
    local name=$1 kind repo rev dir_rel dest report status
    local -a patterns quants
    kind="$(lt get --lock "$LOCK" "models.\"$name\".kind")"
    repo="$(lt get --lock "$LOCK" "models.\"$name\".hf_repo")"
    rev="$(lt get --lock "$LOCK" "models.\"$name\".revision")"
    mapfile -t patterns < <(lt get --lock "$LOCK" "models.\"$name\".files")
    case "$kind" in
        hf) dir_rel="models/hf/$name" ;;
        gguf) dir_rel="models/hf/$name" ;;
        *)
            fail_entry "$name" "unknown kind \"$kind\""
            return 0
            ;;
    esac
    dest="$ROOT/$dir_rel"
    info "== $name ($kind): $repo @ $rev -> $dest"

    if [[ "$DRY_RUN" == 1 ]]; then
        if [[ ! "$rev" =~ ^[0-9a-f]{40}$ ]]; then
            if [[ "$RECORD" == 1 ]]; then
                printf 'resolve %s @ %s to a commit (hub metadata, in %s), then pin it in the lock\n' "$repo" "$rev" "$IMAGE"
            else
                printf '# %s is not pinned yet (revision "%s"): a real run stops here and asks for --record\n' "$name" "$rev"
            fi
        fi
        run "${DOCKER_ONLINE[@]}" -v "$dest:/out" "$IMAGE" hf download "$repo" --revision "$rev" \
            --local-dir /out --include "${patterns[@]}"
        printf 'check every file in %s against [models."%s".sha256]%s\n' "$dest" "$name" \
            "$([[ "$RECORD" == 1 ]] && echo ' (or record it after the hub cross-check)')"
        if [[ "$SKIP_GGUF" == 0 ]]; then
            if [[ "$kind" == hf ]]; then build_gguf "$name" "$dest"; else link_gguf "$name" "$dest"; fi
        fi
        return 0
    fi

    report="$WORK/$name.source.json"
    # 1. What is on disk already?
    status=0
    lt check --lock "$LOCK" "models.\"$name\".sha256" --dir "$dest" --out "$report" >/dev/null || status=$?
    if [[ "$status" == 5 ]]; then
        fail_entry "$name" "files in $dest do not match the lock (see above). Delete the bad files and run again; never re-record over them."
        return 0
    fi
    if [[ "$VERIFY_ONLY" == 1 ]]; then
        case "$status" in
            0) info "$name: all files match" ;;
            3) fail_entry "$name" "not recorded yet (run with --record once)" ;;
            *) fail_entry "$name" "files missing in $dest" ;;
        esac
        if [[ "$status" == 0 ]]; then
            lt result --results "$WORK/results" --report "$report" --section models --name "$name" --part source --dir-rel "$dir_rel"
            verify_gguf "$name" || true
        fi
        return 0
    fi
    if [[ "$status" == 3 && "$RECORD" == 0 ]]; then
        fail_entry "$name" "no hashes recorded in the lock yet. Run once with --record (trust on first use), review and commit the lock."
        return 0
    fi

    # 2. Download what is missing (or everything, for a first record).
    if [[ "$status" != 0 ]]; then
        local meta=""
        if [[ "$RECORD" == 1 && "$status" == 3 ]]; then
            meta="$WORK/$name.hub.json"
            info "$name: asking the hub what $repo @ $rev is"
            if ! hub_meta "$repo" "$rev" "$meta"; then
                fail_entry "$name" "could not read the hub's metadata for $repo @ $rev"
                return 0
            fi
            local sha
            sha="$(python3 -I -c 'import json, sys; print(json.load(open(sys.argv[1]))["sha"])' "$meta")"
            if [[ ! "$sha" =~ ^[0-9a-f]{40}$ ]]; then
                fail_entry "$name" "the hub returned an odd commit id: $sha"
                return 0
            fi
            if [[ "$rev" != "$sha" ]]; then
                info "$name: $rev is commit $sha; downloading exactly that"
            fi
            rev="$sha"
        elif [[ ! "$rev" =~ ^[0-9a-f]{40}$ ]]; then
            fail_entry "$name" "revision \"$rev\" is not a pinned commit; run with --record"
            return 0
        fi
        mkdir -p "$dest"
        if ! run "${DOCKER_ONLINE[@]}" -v "$dest:/out" "$IMAGE" hf download "$repo" --revision "$rev" \
            --local-dir /out --include "${patterns[@]}"; then
            fail_entry "$name" "download failed"
            return 0
        fi
        if [[ "$status" == 3 ]]; then
            # First record: cross-check with the hub, then pin the commit and the hashes.
            if ! lt record --lock "$LOCK" "models.\"$name\".sha256" --dir "$dest" --hub-meta "$meta" \
                --patterns "${patterns[@]}" --out "$report"; then
                fail_entry "$name" "not recorded"
                return 0
            fi
            local current_rev
            current_rev="$(lt get --lock "$LOCK" "models.\"$name\".revision")"
            if [[ "$current_rev" != "$rev" ]]; then
                lt set --lock "$LOCK" "models.\"$name\"" revision "$rev"
            fi
            info "$name: recorded $(python3 -I -c 'import json, sys; print(len(json.load(open(sys.argv[1]))["files"]))' "$report") files at $rev"
        else
            status=0
            lt check --lock "$LOCK" "models.\"$name\".sha256" --dir "$dest" --out "$report" >/dev/null || status=$?
            if [[ "$status" != 0 ]]; then
                fail_entry "$name" "after the download, $dest still does not match the lock"
                return 0
            fi
        fi
    else
        info "$name: all files present and matching; no download"
    fi
    lt result --results "$WORK/results" --report "$report" --section models --name "$name" --part source --dir-rel "$dir_rel"

    # 3. Build (or, for a ready-made GGUF, link) and verify the served GGUF files.
    if [[ "$SKIP_GGUF" == 0 ]]; then
        if [[ "$kind" == hf ]]; then build_gguf "$name" "$dest"; else link_gguf "$name" "$dest"; fi
    fi
}

gguf_files() {
    local name=$1 q
    local -a quants
    mapfile -t quants < <(lt get --lock "$LOCK" "models.\"$name\".gguf")
    for q in "${quants[@]}"; do
        printf '%s-%s.gguf\n' "$name" "$q"
    done
}

verify_gguf() {
    local name=$1 status=0 report
    report="$WORK/$name.gguf.json"
    local -a expect
    mapfile -t expect < <(gguf_files "$name")
    lt check --lock "$LOCK" "models.\"$name\".gguf_sha256" --dir "$ROOT/models/gguf/$name" \
        --expect "${expect[@]}" --out "$report" >/dev/null || status=$?
    case "$status" in
        0)
            lt result --results "$WORK/results" --report "$report" --section models --name "$name" --part gguf --dir-rel "models/gguf/$name"
            info "$name: GGUF files match"
            ;;
        3) fail_entry "$name" "GGUF hashes not recorded yet" ;;
        4) fail_entry "$name" "GGUF files missing" ;;
        *) fail_entry "$name" "GGUF files do not match the lock" ;;
    esac
    return "$status"
}

build_gguf() {
    local name=$1 src=$2 out q f16 status=0 report
    report="$WORK/$name.gguf.json"
    local -a quants expect
    out="$ROOT/models/gguf/$name"
    mapfile -t quants < <(lt get --lock "$LOCK" "models.\"$name\".gguf")
    mapfile -t expect < <(gguf_files "$name")
    f16="$name-f16.gguf"
    if [[ "$DRY_RUN" == 0 ]]; then
        mkdir -p "$out"
        lt check --lock "$LOCK" "models.\"$name\".gguf_sha256" --dir "$out" --expect "${expect[@]}" \
            --out "$report" >/dev/null || status=$?
        if [[ "$status" == 5 ]]; then
            fail_entry "$name" "GGUF files in $out do not match the lock. Delete them to rebuild; if the rebuild differs again, the toolchain changed."
            return 0
        fi
        if [[ "$status" == 0 && "$REBUILD_GGUF" == 0 ]]; then
            lt result --results "$WORK/results" --report "$report" --section models --name "$name" --part gguf --dir-rel "models/gguf/$name"
            info "$name: GGUF files present and matching; no rebuild"
            return 0
        fi
        if [[ "$status" == 3 && "$RECORD" == 0 ]]; then
            fail_entry "$name" "GGUF hashes not recorded yet; run with --record"
            return 0
        fi
    fi
    # convert_hf_to_gguf.py to f16, then llama-quantize for each other quant. Each file is
    # written under a hidden .partial name and renamed only when its step succeeded.
    if [[ "$REBUILD_GGUF" == 1 || ! -f "$out/$f16" ]]; then
        if ! run "${DOCKER_OFFLINE[@]}" -v "$src:/in:ro" -v "$out:/out" "$IMAGE" \
            python3 /opt/llama.cpp/convert_hf_to_gguf.py /in --outtype f16 --outfile "/out/.partial-$f16"; then
            fail_entry "$name" "convert_hf_to_gguf.py failed"
            return 0
        fi
        run mv -f "$out/.partial-$f16" "$out/$f16"
    fi
    for q in "${quants[@]}"; do
        [[ "$q" == f16 ]] && continue
        local qf="$name-$q.gguf"
        if [[ "$REBUILD_GGUF" == 1 || ! -f "$out/$qf" ]]; then
            if ! run "${DOCKER_OFFLINE[@]}" -v "$out:/out" "$IMAGE" \
                llama-quantize "/out/$f16" "/out/.partial-$qf" "$q"; then
                fail_entry "$name" "llama-quantize $q failed"
                return 0
            fi
            run mv -f "$out/.partial-$qf" "$out/$qf"
        fi
    done
    if [[ "$DRY_RUN" == 1 ]]; then
        printf 'check %s against [models."%s".gguf_sha256]%s\n' "${expect[*]}" "$name" \
            "$([[ "$RECORD" == 1 ]] && echo ' (or record them if empty)')"
        return 0
    fi
    status=0
    lt check --lock "$LOCK" "models.\"$name\".gguf_sha256" --dir "$out" --expect "${expect[@]}" \
        --out "$report" >/dev/null || status=$?
    if [[ "$status" == 3 && "$RECORD" == 1 ]]; then
        lt record --lock "$LOCK" "models.\"$name\".gguf_sha256" --dir "$out" --expect "${expect[@]}" --out "$report"
        status=0
        info "$name: recorded the GGUF hashes (built by llama.cpp $LLAMA_TAG)"
    fi
    if [[ "$status" != 0 ]]; then
        fail_entry "$name" "the GGUF files built by llama.cpp $LLAMA_TAG do not match the recorded hashes"
        return 0
    fi
    info "$name: built GGUF files match the recorded hashes"
    lt result --results "$WORK/results" --report "$report" --section models --name "$name" --part gguf --dir-rel "models/gguf/$name"
}

# A ready-made GGUF: hard-link the one downloaded file per quant (matched by *<quant>.gguf)
# to <name>-<quant>.gguf, then check it like a built one. A hard link costs no space and
# keeps the download directory intact for hf download's own bookkeeping.
link_gguf() {
    local name=$1 src=$2 out q status=0 report
    local -a quants expect matches
    report="$WORK/$name.gguf.json"
    out="$ROOT/models/gguf/$name"
    mapfile -t quants < <(lt get --lock "$LOCK" "models.\"$name\".gguf")
    mapfile -t expect < <(gguf_files "$name")
    if [[ "$DRY_RUN" == 0 ]]; then
        mkdir -p "$out"
    fi
    for q in "${quants[@]}"; do
        if [[ "$DRY_RUN" == 1 ]]; then
            printf 'ln -f %s %s\n' "$(printf '%q' "$src/*$q.gguf")" "$(printf '%q' "$out/$name-$q.gguf")"
            continue
        fi
        mapfile -t matches < <(find "$src" -maxdepth 1 -type f -name "*$q.gguf" ! -name '.*' | sort)
        if [[ ${#matches[@]} -ne 1 ]]; then
            fail_entry "$name" "expected exactly one *$q.gguf in $src, found ${#matches[@]}"
            return 0
        fi
        if [[ "$out/$name-$q.gguf" -ef "${matches[0]}" ]]; then
            continue
        fi
        ln -f "${matches[0]}" "$out/.partial-$name-$q.gguf" 2>/dev/null || cp -f "${matches[0]}" "$out/.partial-$name-$q.gguf"
        mv -f "$out/.partial-$name-$q.gguf" "$out/$name-$q.gguf"
    done
    if [[ "$DRY_RUN" == 1 ]]; then
        printf 'check %s against [models."%s".gguf_sha256]\n' "${expect[*]}" "$name"
        return 0
    fi
    lt check --lock "$LOCK" "models.\"$name\".gguf_sha256" --dir "$out" --expect "${expect[@]}" \
        --out "$report" >/dev/null || status=$?
    if [[ "$status" == 3 && "$RECORD" == 1 ]]; then
        lt record --lock "$LOCK" "models.\"$name\".gguf_sha256" --dir "$out" --expect "${expect[@]}" --out "$report"
        status=0
    fi
    if [[ "$status" != 0 ]]; then
        fail_entry "$name" "the linked GGUF files do not match [models.\"$name\".gguf_sha256]"
        return 0
    fi
    info "$name: served GGUF files in place and matching"
    lt result --results "$WORK/results" --report "$report" --section models --name "$name" --part gguf --dir-rel "models/gguf/$name"
}

# ---------------------------------------------------------------------------------------
# One ZIM file.
fetch_zim() {
    local name=$1 url sha file dest got
    url="$(lt get --lock "$LOCK" "zim.\"$name\".url")"
    sha="$(lt get --lock "$LOCK" "zim.\"$name\".sha256")"
    file="$(basename "$url")"
    dest="$ROOT/zim/$file"
    info "== $name: $url -> $dest"
    if [[ ! "$file" =~ ^[A-Za-z0-9._-]+\.zim$ ]]; then
        fail_entry "$name" "url does not end in a plain .zim file name: $url"
        return 0
    fi
    if [[ "$DRY_RUN" == 1 ]]; then
        if [[ -z "$sha" && "$RECORD" == 0 ]]; then
            printf '# %s has no sha256 recorded yet: a real run stops here and asks for --record\n' "$name"
        fi
        run curl -fL --retry 5 --retry-delay 10 -C - -o "$dest.part" "$url"
        printf 'check sha256 of %s against [zim.%s].sha256%s, then rename it to %s\n' "$dest.part" "$name" \
            "$([[ "$RECORD" == 1 ]] && echo ' (or record it after comparing with the published .sha256)')" "$dest"
        return 0
    fi
    if [[ -z "$sha" && "$RECORD" == 0 && "$VERIFY_ONLY" == 0 ]]; then
        fail_entry "$name" "no sha256 recorded yet; run with --record once"
        return 0
    fi
    if [[ -f "$dest" ]]; then
        info "$name: hashing $dest"
        got="$(lt hash "$dest")"
        if [[ -n "$sha" ]]; then
            if [[ "$got" == "$sha" ]]; then
                info "$name: matches"
                zim_result "$name" "$file" "$got"
            else
                fail_entry "$name" "$dest has sha256 $got, the lock says $sha. Delete it and run again."
            fi
            return 0
        fi
    elif [[ "$VERIFY_ONLY" == 1 ]]; then
        fail_entry "$name" "$dest is missing"
        return 0
    else
        info "$name: downloading (resumable; about $(lt get --lock "$LOCK" "zim.\"$name\".size_gb_approx") GB)"
        if ! run curl -fL --retry 5 --retry-delay 10 -C - -o "$dest.part" "$url"; then
            fail_entry "$name" "download failed (if the file name changed, put the current one in [zim.$name].url)"
            return 0
        fi
        got="$(lt hash "$dest.part")"
        if [[ -n "$sha" && "$got" != "$sha" ]]; then
            fail_entry "$name" "downloaded file has sha256 $got, the lock says $sha. $dest.part is kept for inspection; delete it to retry."
            return 0
        fi
        mv -f "$dest.part" "$dest"
        if [[ -n "$sha" ]]; then
            info "$name: downloaded and matches the lock"
        fi
    fi
    if [[ -z "$sha" ]]; then
        if [[ "$VERIFY_ONLY" == 1 ]]; then
            fail_entry "$name" "no sha256 recorded yet"
            return 0
        fi
        # --record: compare with the publisher's own .sha256 when there is one.
        local published=""
        published="$(curl -fsSL --max-time 60 "$url.sha256" 2>/dev/null | awk 'NR == 1 {print $1}')" || published=""
        if [[ "$published" =~ ^[0-9a-f]{64}$ ]]; then
            if [[ "$published" != "$got" ]]; then
                fail_entry "$name" "sha256 $got does not match the published $url.sha256 ($published); nothing recorded"
                return 0
            fi
            info "$name: matches the published $url.sha256"
        else
            warn "$name: no published .sha256 found next to the file; recording it on trust alone"
        fi
        lt set --lock "$LOCK" "zim.\"$name\"" sha256 "$got"
        info "$name: recorded sha256 $got"
    fi
    zim_result "$name" "$file" "$got"
}

zim_result() {
    local name=$1 file=$2 got=$3 size
    size="$(stat -c %s "$ROOT/zim/$file")"
    python3 -I -c 'import json, sys; json.dump({"status": "ok", "files": {sys.argv[1]: {"sha256": sys.argv[2], "size": int(sys.argv[3])}}}, open(sys.argv[4], "w"))' \
        "$file" "$got" "$size" "$WORK/$name.zim.json"
    lt result --results "$WORK/results" --report "$WORK/$name.zim.json" --section zim --name "$name" --part file --dir-rel zim
}

# ---------------------------------------------------------------------------------------
for name in "${MODEL_NAMES[@]}"; do
    fetch_model "$name"
done
for name in "${ZIM_NAMES[@]}"; do
    fetch_zim "$name"
done

if [[ "$DRY_RUN" == 1 ]]; then
    printf 'write %s (merge in every entry verified by this run)\n' "$ROOT/models/MANIFEST.json"
    exit 0
fi
if compgen -G "$WORK/results/*.json" >/dev/null; then
    lt manifest --lock "$LOCK" --root "$ROOT" --out "$ROOT/models/MANIFEST.json" --results "$WORK/results" \
        --image "$IMAGE" --image-id "$IMAGE_ID"
    info "wrote $ROOT/models/MANIFEST.json"
fi
if [[ ${#FAILED[@]} -gt 0 ]]; then
    die "not done: ${FAILED[*]} (messages above)"
fi
if [[ "$RECORD" == 1 ]]; then
    info "done. Review the changes to $LOCK (git diff) and commit them"
else
    info "done: everything selected is present and verified"
fi
