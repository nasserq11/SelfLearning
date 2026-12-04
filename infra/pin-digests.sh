#!/usr/bin/env bash
# infra/pin-digests.sh: resolve every [images.<name>] tag in infra/versions.lock to the
# digest of its (multi-arch) index and write it into [images.<name>].digest, so that
# docker/build.sh builds FROM repo:tag@sha256:... and nothing can swap a base image under
# a tag later. Run it on your machine (the brain VM, or any box with docker or curl).
#
#   infra/pin-digests.sh                pin every image whose digest is still ""
#   infra/pin-digests.sh --check        resolve and compare; write nothing; exit 1 on any difference
#   infra/pin-digests.sh --dry-run      resolve and print what would be written
#   infra/pin-digests.sh --force NAME   re-pin NAME although it has a digest (after you changed its tag)
#
# Options: --only NAME (repeatable), --method auto|buildx|registry|hub, --lock FILE.
#
# Methods: buildx asks `docker buildx imagetools inspect` (uses your docker login);
# registry asks the registry's v2 API directly with a HEAD request (anonymous; Docker Hub
# does not count HEAD requests against its pull limit); auto tries buildx, then registry.
# hub reads Docker Hub's web API (hub.docker.com): it is a last resort, used only when you
# ask for it, and the script says so, because that answer comes from a web API rather
# than the registry itself.
#
# Safety: a digest already in the lock is never replaced silently. If a tag now resolves
# to something else, the script keeps the old pin, prints both and exits 1; use --force
# NAME after you have found out why. Each resolved digest is also compared with the
# seen_* digest recorded in the lock, if there is one. Pulling by digest later verifies the
# content itself.
set -euo pipefail

PROG="pin-digests"
die() {
    printf '[%s] ERROR: %s\n' "$PROG" "$*" >&2
    exit 1
}

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOCK="$REPO_ROOT/infra/versions.lock"
MODE="write"
METHOD="auto"
ONLY=()
FORCE=()

while [[ $# -gt 0 ]]; do
    case "$1" in
        --check) MODE="check" ;;
        --dry-run) MODE="dry-run" ;;
        --method)
            [[ $# -ge 2 ]] || die "--method needs auto, buildx, registry or hub"
            METHOD="$2"
            shift
            ;;
        --only)
            [[ $# -ge 2 ]] || die "--only needs an image name"
            ONLY+=("$2")
            shift
            ;;
        --force)
            [[ $# -ge 2 ]] || die "--force needs an image name"
            FORCE+=("$2")
            shift
            ;;
        --lock)
            [[ $# -ge 2 ]] || die "--lock needs a file"
            LOCK="$2"
            shift
            ;;
        -h | --help)
            awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0"
            exit 0
            ;;
        *) die "unknown argument: $1 (see --help)" ;;
    esac
    shift
done

case "$METHOD" in
    auto | buildx | registry | hub) ;;
    *) die "--method must be auto, buildx, registry or hub" ;;
esac
command -v python3 >/dev/null 2>&1 || die "python3 (3.11 or newer) is required"
python3 -I -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' ||
    die "python3 3.11 or newer is required (tomllib)"
[[ -f "$LOCK" ]] || die "no versions lock at $LOCK"
if [[ "$MODE" == "write" && ! -w "$LOCK" ]]; then
    die "$LOCK is not writable by $(id -un)"
fi

only_args=()
for n in "${ONLY[@]}"; do
    only_args+=(--only "$n")
done
for n in "${FORCE[@]}"; do
    only_args+=(--force "$n")
done

exec python3 -I - "$LOCK" "$MODE" "$METHOD" "${only_args[@]}" <<'PY'
import argparse
import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

PROG = "[pin-digests]"
HEADER = re.compile(r"^\s*\[(?!\[)\s*(.+?)\s*\]\s*(?:#.*)?$")
DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
ACCEPT = ", ".join([
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
    "application/vnd.oci.image.manifest.v1+json",
    "application/vnd.docker.distribution.manifest.v2+json",
])


def say(msg):
    print(f"{PROG} {msg}", file=sys.stderr)


p = argparse.ArgumentParser()
p.add_argument("lock")
p.add_argument("mode")
p.add_argument("method")
p.add_argument("--only", action="append", default=[])
p.add_argument("--force", action="append", default=[])
a = p.parse_args()
lock_path = Path(a.lock)
text = lock_path.read_text(encoding="utf-8")
lock = tomllib.loads(text)
images = lock.get("images", {})
unknown = [n for n in a.only + a.force if n not in images]
if unknown:
    say(f"ERROR: no [images.*] entry named {', '.join(unknown)}; known: {', '.join(images)}")
    sys.exit(1)
names = [n for n in images if not a.only or n in a.only or n in a.force]


def split_ref(repo):
    """docker.io/library/ubuntu -> (registry host, repository path)."""
    first, _, rest = repo.partition("/")
    if "." in first or ":" in first or first == "localhost":
        host, path = first, rest
    else:
        host, path = "docker.io", repo
    if host == "docker.io":
        host = "registry-1.docker.io"
        if "/" not in path:
            path = "library/" + path
    return host, path


def via_buildx(ref):
    if not shutil.which("docker"):
        raise RuntimeError("docker is not installed")
    out = subprocess.run(["docker", "buildx", "imagetools", "inspect", ref],
                         capture_output=True, text=True, timeout=120)
    if out.returncode != 0:
        raise RuntimeError((out.stderr or out.stdout).strip().splitlines()[-1] if (out.stderr or out.stdout).strip() else "buildx failed")
    for line in out.stdout.splitlines():
        m = re.match(r"^Digest:\s+(sha256:[0-9a-f]{64})\s*$", line)
        if m:
            return m.group(1)
    raise RuntimeError("no Digest: line in the buildx output")


def http(req, timeout=60):
    try:
        return urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.HTTPError as e:
        return e


def via_registry(repo, tag):
    host, path = split_ref(repo)
    url = f"https://{host}/v2/{path}/manifests/{urllib.parse.quote(tag, safe='')}"
    headers = {"Accept": ACCEPT, "User-Agent": "selflearning-pin-digests"}
    resp = http(urllib.request.Request(url, method="HEAD", headers=headers))
    if resp.status == 401:
        challenge = resp.headers.get("WWW-Authenticate", "")
        params = dict(re.findall(r'(\w+)="([^"]*)"', challenge))
        if not challenge.lower().startswith("bearer") or "realm" not in params:
            raise RuntimeError(f"{host} wants an auth scheme this script does not speak: {challenge!r}")
        q = {"service": params.get("service", ""), "scope": params.get("scope", f"repository:{path}:pull")}
        token_resp = http(urllib.request.Request(params["realm"] + "?" + urllib.parse.urlencode(q), headers={"User-Agent": "selflearning-pin-digests"}))
        if token_resp.status != 200:
            raise RuntimeError(f"token request to {params['realm']} failed: HTTP {token_resp.status}")
        body = json.load(token_resp)
        headers["Authorization"] = "Bearer " + (body.get("token") or body.get("access_token") or "")
        resp = http(urllib.request.Request(url, method="HEAD", headers=headers))
    if resp.status == 429:
        raise RuntimeError("rate-limited by the registry (HTTP 429): wait, or `docker login` and use --method buildx")
    if resp.status != 200:
        raise RuntimeError(f"HTTP {resp.status} for {url}")
    digest = resp.headers.get("Docker-Content-Digest", "")
    if DIGEST.match(digest):
        return digest
    # No digest header: fetch the manifest and hash its exact bytes.
    resp = http(urllib.request.Request(url, headers=headers))
    if resp.status != 200:
        raise RuntimeError(f"HTTP {resp.status} for {url}")
    return "sha256:" + hashlib.sha256(resp.read()).hexdigest()


def via_hub(repo, tag):
    host, path = split_ref(repo)
    if host != "registry-1.docker.io":
        raise RuntimeError("the hub method works only for Docker Hub images")
    url = f"https://hub.docker.com/v2/repositories/{path}/tags/{urllib.parse.quote(tag, safe='')}"
    resp = http(urllib.request.Request(url, headers={"User-Agent": "selflearning-pin-digests"}))
    if resp.status != 200:
        raise RuntimeError(f"HTTP {resp.status} for {url}")
    digest = json.load(resp).get("digest", "")
    if not DIGEST.match(digest):
        raise RuntimeError(f"Docker Hub returned no usable digest for {repo}:{tag}")
    return digest


def resolve(repo, tag):
    ref = f"{repo}:{tag}"
    errors = []
    order = {"auto": ["buildx", "registry"], "buildx": ["buildx"], "registry": ["registry"], "hub": ["hub"]}[a.method]
    for method in order:
        try:
            if method == "buildx":
                return via_buildx(ref), method
            if method == "registry":
                return via_registry(repo, tag), method
            return via_hub(repo, tag), method
        except Exception as e:  # report every method's reason, then give up on this image
            errors.append(f"{method}: {e}")
    raise RuntimeError("; ".join(errors))


def set_digest(text, name, digest):
    lines = text.splitlines(keepends=True)
    want = ("images", name)
    start = None
    for i, line in enumerate(lines):
        m = HEADER.match(line)
        if m:
            parts = tuple(x.strip().strip('"') for x in m.group(1).split("."))
            if start is not None:
                break
            if parts == want:
                start = i
                continue
        if start is not None:
            m2 = re.match(r'^(\s*digest\s*=\s*)"[^"]*"(.*)$', line, re.S)
            if m2:
                lines[i] = m2.group(1) + json.dumps(digest) + m2.group(2)
                return "".join(lines)
    raise RuntimeError(f"[images.{name}] has no digest = \"...\" line")


new_text = text
failures, moved, rows = 0, 0, []
for name in names:
    entry = images[name]
    repo, tag, pinned = entry["repo"], entry["tag"], entry.get("digest", "")
    try:
        digest, method = resolve(repo, tag)
    except Exception as e:
        say(f"ERROR: {name} ({repo}:{tag}): {e}")
        failures += 1
        continue
    if method == "hub":
        say(f"NOTE: {name}: digest taken from Docker Hub's web API, not the registry; pulling by digest will still verify the content")
    for key, seen in entry.items():
        if key.startswith("seen_") and seen and seen != digest:
            say(f"WARNING: {name}: {repo}:{tag} now resolves to {digest}, but {key} = {seen}: the tag was re-pushed since; find out why before trusting it")
    if pinned == digest:
        rows.append((name, f"{repo}:{tag}", digest, "unchanged"))
        continue
    if pinned and name not in a.force:
        say(f"ERROR: {name}: the lock pins {pinned}, but {repo}:{tag} now resolves to {digest}. Keeping the old pin; re-pin deliberately with --force {name}.")
        moved += 1
        rows.append((name, f"{repo}:{tag}", pinned, "TAG MOVED (kept)"))
        continue
    if a.mode == "check":
        rows.append((name, f"{repo}:{tag}", digest, "not pinned yet" if not pinned else "would re-pin"))
        moved += 1
        continue
    new_text = set_digest(new_text, name, digest)
    rows.append((name, f"{repo}:{tag}", digest, ("would pin" if a.mode == "dry-run" else "pinned") + f" (via {method})"))

width = max((len(r[1]) for r in rows), default=10)
for name, ref, digest, state in rows:
    print(f"{name:<14} {ref:<{width}}  {digest}  {state}")

if new_text != text and a.mode == "write":
    expected = copy.deepcopy(lock)
    for name, _, digest, state in rows:
        if state.startswith("pinned"):
            expected["images"][name]["digest"] = digest
    if tomllib.loads(new_text) != expected:
        say("ERROR: internal error: the edited lock does not parse to the expected values; nothing written")
        sys.exit(1)
    fd, tmp = tempfile.mkstemp(dir=lock_path.parent, prefix=".versions.lock.")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(new_text)
    os.chmod(tmp, lock_path.stat().st_mode & 0o777)
    os.replace(tmp, lock_path)
    say(f"wrote {lock_path}; review it (git diff) and commit it")
if failures or moved:
    sys.exit(1)
PY
