#!/usr/bin/env bash
# docker/lock-requirements.sh: turn the Python pins in infra/versions.lock into the
# hash-locked requirement files the images install (pip --require-hashes --no-deps).
#
#   docker/lock-requirements.sh            regenerate the four files below
#   docker/lock-requirements.sh --check    regenerate into a temp dir and fail if anything differs
#   docker/lock-requirements.sh --dry-run  print the uv commands only
#
# Writes:
#   docker/trainer/requirements-unsloth.txt  trainer image (Unsloth path)
#   docker/trainer/requirements-peft.txt     trainer image, plain PEFT/TRL path (same versions)
#   docker/distill/requirements.txt          distill image (TRL 1.19)
#   docker/llama-cpp/requirements-convert.txt  converter venv in the llama.cpp image
#
# A maintainer tool: it needs uv and PyPI, not Docker or a GPU, and is never run on the
# brain VM. It resolves for CPython 3.12 on x86_64 Linux as of [python.images].resolved_at,
# so the same pins give the same files. The torch family (torch, torchvision, triton and
# the nvidia-*/cuda-* runtime wheels) is left out on purpose: the Dockerfiles install it
# from the PyTorch index matching their CUDA (or CPU) variant, and pip check then proves
# the two halves fit together.
set -euo pipefail

usage() {
    awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0"
}

MODE="write"
while [[ $# -gt 0 ]]; do
    case "$1" in
        --check) MODE=check ;;
        --dry-run) MODE=dry-run ;;
        -h | --help) usage; exit 0 ;;
        *) echo "lock-requirements.sh: unknown argument: $1 (see --help)" >&2; exit 2 ;;
    esac
    shift
done

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOCK="$REPO_ROOT/infra/versions.lock"

if [[ "$MODE" != dry-run ]] && ! command -v uv >/dev/null 2>&1; then
    echo "lock-requirements.sh: uv is not installed (https://docs.astral.sh/uv/)." >&2
    exit 1
fi

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

# Write the .in files and the settings from versions.lock. Output: one shell assignment per
# line (values shell-quoted), read below with a plain `source`.
python3 -I - "$LOCK" "$WORK" >"$WORK/settings.sh" <<'PY'
import shlex
import sys
import tomllib
from pathlib import Path

lock_path, work = Path(sys.argv[1]), Path(sys.argv[2])
lock = tomllib.loads(lock_path.read_text(encoding="utf-8"))
py = lock["python"]
trainer, distill, convert, images = py["trainer"], py["distill"], py["convert"], py["images"]


def pins(section, names):
    return [f"{name.replace('_', '-')}=={section[name]}" for name in names]


common = ["transformers", "trl", "peft", "datasets", "accelerate", "bitsandbytes", "sentencepiece"]
# Unpinned extras resolve to the newest release as of resolved_at: protobuf lets
# transformers read SentencePiece tokenizers, pyyaml and pydantic are for trainer/ itself.
extras = [f"safetensors=={images['safetensors']}", "protobuf", "pyyaml", "pydantic"]

files = {
    "unsloth.in": [f"torch=={trainer['torch']}", f"torchvision=={images['torchvision']}",
                   f"unsloth=={trainer['unsloth']}", f"unsloth-zoo=={trainer['unsloth_zoo']}",
                   f"xformers=={images['xformers']}"] + pins(trainer, common) + extras,
    "peft.in": [f"torch=={trainer['torch']}"] + pins(trainer, common) + extras,
    "distill.in": [f"torch=={distill['torch']}"] + pins(distill, common) + extras,
    "convert.in": [f"torch=={convert['torch']}"]
    + pins(convert, ["transformers", "numpy", "sentencepiece", "protobuf", "huggingface_hub"])
    # gguf-py's own requirements (it is used from the llama.cpp source tree, not installed).
    + ["tqdm", "pyyaml", "requests"],
}
for name, reqs in files.items():
    (work / name).write_text("\n".join(reqs) + "\n", encoding="utf-8")

print(f"PYPI_INDEX={shlex.quote(images['pypi_index'])}")
print(f"RESOLVED_AT={shlex.quote(images['resolved_at'])}")
print(f"TRL_TRAINER={shlex.quote(trainer['trl'])}")
PY
# shellcheck source=/dev/null
source "$WORK/settings.sh"

# One uv call per file, run inside the work dir with relative paths so the "# via" notes
# do not carry a temp path. The peft and distill files are resolved against the unsloth
# file as constraints, so every package the images share has the same version everywhere.
compile() {
    local input=$1 output=$2
    shift 2
    local cmd=(uv pip compile --quiet --generate-hashes --python-version 3.12
        --python-platform x86_64-manylinux_2_28 --index-url "$PYPI_INDEX"
        --exclude-newer "$RESOLVED_AT" --no-header --annotation-style line
        "$@" "$input" -o "$output")
    if [[ "$MODE" == dry-run ]]; then
        printf '(cd %q &&' "$WORK"
        printf ' %q' "${cmd[@]}"
        echo ')'
        return 0
    fi
    (cd "$WORK" && "${cmd[@]}")
}

compile unsloth.in unsloth.raw
if [[ "$MODE" == dry-run ]]; then
    : >"$WORK/unsloth.raw"
fi
# Constraints for the other two: the unsloth resolution without hashes, and for distill
# without the trainer's TRL pin (distill has its own).
python3 -I - "$WORK/unsloth.raw" "$WORK/constraints.txt" "$TRL_TRAINER" <<'PY'
import re
import sys

raw, out, trl = sys.argv[1], sys.argv[2], sys.argv[3]
lines = []
for line in open(raw, encoding="utf-8"):
    m = re.match(r"^([A-Za-z0-9_.\-]+)==([^\s;\\]+)", line)
    if m:
        lines.append(f"{m.group(1)}=={m.group(2)}")
open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
open(out.replace(".txt", "-no-trl.txt"), "w", encoding="utf-8").write(
    "\n".join(x for x in lines if not x.lower().startswith("trl==")) + "\n")
PY
compile peft.in peft.raw -c constraints.txt
compile distill.in distill.raw -c constraints-no-trl.txt
compile convert.in convert.raw

if [[ "$MODE" == dry-run ]]; then
    exit 0
fi

# Drop the torch family and add a header that says where the file came from.
finish() {
    local raw=$1 dest=$2 title=$3
    python3 -I - "$WORK/$raw" "$WORK/$(basename "$dest")" "$title" "$RESOLVED_AT" <<'PY'
import re
import sys

raw, out, title, resolved_at = sys.argv[1:5]
TORCH_FAMILY = re.compile(r"^(torch|torchvision|torchaudio|triton|nvidia-[a-z0-9\-]+|cuda-[a-z0-9\-]+)$")
entries, current = [], None
for line in open(raw, encoding="utf-8"):
    if line.startswith((" ", "\t")):
        if current is not None:
            current.append(line)
        continue
    if not line.strip() or line.startswith("#"):
        current = None
        continue
    name = re.split(r"[=<>!~ ;\\\[]", line, maxsplit=1)[0].strip().lower().replace("_", "-")
    current = [line]
    entries.append((name, current))
kept = [lines for name, lines in entries if not TORCH_FAMILY.match(name)]
header = f"""# {title}
# GENERATED by docker/lock-requirements.sh from infra/versions.lock; do not edit by hand.
# Resolved by uv for CPython 3.12 on x86_64 Linux, PyPI as of {resolved_at}.
# Installed with: pip install --no-deps --require-hashes -r <this file>
# The torch family (torch, torchvision, triton, nvidia-*, cuda-*) is not in this file: the
# Dockerfile installs it from the PyTorch index first, then `pip check` must pass.
"""
with open(out, "w", encoding="utf-8") as f:
    f.write(header)
    for lines in kept:
        f.writelines(lines)
PY
    if [[ "$MODE" == check ]]; then
        if ! diff -u "$dest" "$WORK/$(basename "$dest")"; then
            echo "lock-requirements.sh: $dest is out of date; run docker/lock-requirements.sh" >&2
            return 1
        fi
        echo "ok: $dest"
    else
        mkdir -p "$(dirname "$dest")"
        cp "$WORK/$(basename "$dest")" "$dest"
        echo "wrote $dest"
    fi
}

status=0
finish unsloth.raw "$REPO_ROOT/docker/trainer/requirements-unsloth.txt" \
    "Trainer image, Unsloth path (docker/trainer, target trainer)." || status=1
finish peft.raw "$REPO_ROOT/docker/trainer/requirements-peft.txt" \
    "Trainer image, plain PEFT/TRL path (docker/trainer, target trainer-peft)." || status=1
finish distill.raw "$REPO_ROOT/docker/distill/requirements.txt" \
    "Distill image: plain TRL for DistillationTrainer, SDFT and GOLD (docker/distill)." || status=1
finish convert.raw "$REPO_ROOT/docker/llama-cpp/requirements-convert.txt" \
    "Converter venv in the llama.cpp image (convert_hf_to_gguf.py, convert_lora_to_gguf.py)." || status=1
exit "$status"
