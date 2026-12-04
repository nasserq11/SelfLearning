#!/usr/bin/env bash
# docker/build.sh: build SelfLearning's images from infra/versions.lock, every base image
# pinned by digest (FROM repo:tag@sha256:...). Run it on the brain VM from the checkout.
#
#   docker/build.sh                      build all five images
#   docker/build.sh llama-cpp-cpu        just one (llama-cpp-cuda, llama-cpp-cpu, trainer,
#                                        trainer-peft, distill)
#   docker/build.sh --dry-run all        print the docker build commands
#
# Options:
#   --allow-unpinned    build from tags when a digest is still "" (a first test only; run
#                       infra/pin-digests.sh for real builds)
#   --cuda-archs LIST   CUDA architectures for llama-cpp-cuda, e.g. "86" (default: the
#                       lock's [llama_cpp].cuda_architectures); "auto" takes them from the
#                       compute capabilities in config/tier.yaml (inventory.sh --vm)
#   --jobs N            parallel compile jobs (default: CPUs, and for the CUDA build at
#                       most one job per 3 GB of available memory)
#   --torch-cuda-index URL  PyTorch index for the trainer and distill images (default: the
#                       lock's [python.images].torch_cuda_index, CUDA 13.0: Turing and newer).
#                       .../whl/cu126 is the recorded-decision path for a Pascal or Volta
#                       card (trainer-peft only; see docs/M0-RUNBOOK.md, step 12)
#   --lock FILE         versions lock (default: infra/versions.lock of this checkout)
#   --dry-run           print, do not build
#
# Image names come from [local_images]. The Python requirement files must match the lock:
# the script checks that and tells you to run docker/lock-requirements.sh if not.
set -euo pipefail

PROG="build"
info() { printf '[%s] %s\n' "$PROG" "$*" >&2; }
die() {
    printf '[%s] ERROR: %s\n' "$PROG" "$*" >&2
    exit 1
}

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOCK="$REPO_ROOT/infra/versions.lock"
TIER="$REPO_ROOT/config/tier.yaml"
DRY_RUN=0
ALLOW_UNPINNED=0
CUDA_ARCHS=""
JOBS=""
TORCH_INDEX_OVERRIDE=""
TARGETS=()

while [[ $# -gt 0 ]]; do
    case "$1" in
        --dry-run) DRY_RUN=1 ;;
        --allow-unpinned) ALLOW_UNPINNED=1 ;;
        --cuda-archs)
            [[ $# -ge 2 ]] || die "--cuda-archs needs a list such as \"86\" or auto"
            CUDA_ARCHS="$2"
            shift
            ;;
        --jobs)
            [[ $# -ge 2 && "$2" =~ ^[1-9][0-9]*$ ]] || die "--jobs needs a positive number"
            JOBS="$2"
            shift
            ;;
        --torch-cuda-index)
            [[ $# -ge 2 && "$2" =~ ^https://download\.pytorch\.org/whl/cu[0-9]{3}/?$ ]] ||
                die "--torch-cuda-index needs a PyTorch CUDA index such as https://download.pytorch.org/whl/cu126"
            TORCH_INDEX_OVERRIDE="${2%/}"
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
        llama-cpp-cuda | llama-cpp-cpu | trainer | trainer-peft | distill) TARGETS+=("$1") ;;
        all) TARGETS+=(llama-cpp-cpu llama-cpp-cuda trainer-peft trainer distill) ;;
        *) die "unknown argument: $1 (see --help)" ;;
    esac
    shift
done
if [[ ${#TARGETS[@]} -eq 0 ]]; then
    TARGETS=(llama-cpp-cpu llama-cpp-cuda trainer-peft trainer distill)
fi

command -v python3 >/dev/null 2>&1 || die "python3 (3.11 or newer) is required"
[[ -f "$LOCK" ]] || die "no versions lock at $LOCK"

# Read every pin as shell assignments (values quoted by Python's shlex), check that the
# base images are pinned and that the requirement files agree with the lock.
SETTINGS="$(python3 -I - "$LOCK" "$REPO_ROOT" "$ALLOW_UNPINNED" <<'PY'
import re
import shlex
import sys
import tomllib
from pathlib import Path

lock_path, repo, allow_unpinned = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3] == "1"
lock = tomllib.loads(lock_path.read_text(encoding="utf-8"))
out, problems = {}, []

for name, key in [("cuda-devel", "CUDA_DEVEL_IMAGE"), ("cuda-runtime", "CUDA_RUNTIME_IMAGE"), ("ubuntu", "UBUNTU_IMAGE")]:
    img = lock["images"][name]
    ref = f"{img['repo']}:{img['tag']}"
    if re.fullmatch(r"sha256:[0-9a-f]{64}", img.get("digest", "")):
        ref += "@" + img["digest"]
    elif allow_unpinned:
        print(f"[build] WARNING: [images.{name}] has no digest; building from the tag {ref} (--allow-unpinned)", file=sys.stderr)
    else:
        problems.append(f"[images.{name}] has no digest yet: run infra/pin-digests.sh (or pass --allow-unpinned for a first test)")
    out[key] = ref

cpp, py = lock["llama_cpp"], lock["python"]
tr, di, cv, im = py["trainer"], py["distill"], py["convert"], py["images"]
out.update({
    "LLAMA_CPP_REPO": cpp["repo"], "LLAMA_CPP_TAG": cpp["tag"], "LLAMA_CPP_COMMIT": cpp["commit"],
    "LOCK_CUDA_ARCHS": cpp["cuda_architectures"],
    "PIP_VERSION": im["pip"], "TORCH_CUDA_INDEX": im["torch_cuda_index"], "TORCH_CPU_INDEX": im["torch_cpu_index"],
    "TORCHVISION_VERSION": im["torchvision"],
    "TRAINER_TORCH": tr["torch"], "UNSLOTH_VERSION": tr["unsloth"],
    "DISTILL_TORCH": di["torch"], "TRL_VERSION": di["trl"],
    "CONVERT_TORCH_VERSION": cv["torch"],
})
for key, ref in lock["local_images"].items():
    out["IMG_" + key.upper()] = ref

# The hash-locked requirement files must carry the lock's versions.
def pins(path):
    text = (repo / path).read_text(encoding="utf-8") if (repo / path).exists() else ""
    return {m.group(1).lower().replace("_", "-"): m.group(2) for m in re.finditer(r"^([A-Za-z0-9_.\-]+)==(\S+)", text, re.M)}

def expect(path, section, names):
    have = pins(path)
    if not have:
        problems.append(f"{path} is missing")
        return
    for n in names:
        want = section[n]
        got = have.get(n.replace("_", "-"))
        if got != want:
            problems.append(f"{path}: {n}=={got} but infra/versions.lock says {want}: run docker/lock-requirements.sh")

shared = ["transformers", "peft", "datasets", "accelerate", "bitsandbytes", "sentencepiece"]
expect("docker/trainer/requirements-peft.txt", tr, shared + ["trl"])
expect("docker/trainer/requirements-unsloth.txt", tr, shared + ["trl", "unsloth", "unsloth_zoo"])
expect("docker/distill/requirements.txt", di, shared + ["trl"])
expect("docker/llama-cpp/requirements-convert.txt", cv, ["transformers", "numpy", "sentencepiece", "protobuf", "huggingface_hub"])

if problems:
    for p in problems:
        print(f"[build] ERROR: {p}", file=sys.stderr)
    sys.exit(1)
for k, v in out.items():
    print(f"{k}={shlex.quote(v)}")
PY
)" || die "infra/versions.lock is not ready for a build (messages above)"
eval "$SETTINGS"
if [[ -n "$TORCH_INDEX_OVERRIDE" && "$TORCH_INDEX_OVERRIDE" != "${TORCH_CUDA_INDEX%/}" ]]; then
    info "WARNING: torch from $TORCH_INDEX_OVERRIDE instead of the lock's $TORCH_CUDA_INDEX:"
    info "  a toolchain change; record it in docs/decisions/ and rerun the smoke test"
    TORCH_CUDA_INDEX="$TORCH_INDEX_OVERRIDE"
fi

# CUDA architectures: the lock's list, an explicit one, or "auto" from config/tier.yaml.
if [[ -z "$CUDA_ARCHS" ]]; then
    CUDA_ARCHS="$LOCK_CUDA_ARCHS"
elif [[ "$CUDA_ARCHS" == auto ]]; then
    [[ -f "$TIER" ]] || die "--cuda-archs auto needs $TIER (run infra/proxmox/inventory.sh --vm in the brain VM)"
    CUDA_ARCHS="$(python3 -I - "$TIER" <<'PY'
import re
import sys

caps = re.findall(r"compute_capability:\s*[\"']?(\d+)\.(\d+)", open(sys.argv[1], encoding="utf-8").read())
print(";".join(sorted({f"{a}{b}" for a, b in caps}, key=int)))
PY
)"
    [[ -n "$CUDA_ARCHS" ]] || die "$TIER has no compute capability yet (run infra/proxmox/inventory.sh --vm in the brain VM)"
    info "CUDA architectures from $TIER: $CUDA_ARCHS"
fi
[[ "$CUDA_ARCHS" =~ ^[0-9]{2,3}[a-z]?(\;[0-9]{2,3}[a-z]?)*$ ]] || die "bad CUDA architecture list: $CUDA_ARCHS"

# Parallel jobs: all CPUs for GCC; for nvcc at most one job per 3 GB of available memory.
CPUS="$(nproc)"
MEM_GB="$(awk '/^MemAvailable:/ {print int($2 / 1048576)}' /proc/meminfo 2>/dev/null || echo 8)"
if [[ -n "$JOBS" ]]; then
    JOBS_CPU="$JOBS"
    JOBS_CUDA="$JOBS"
else
    JOBS_CPU="$CPUS"
    JOBS_CUDA=$((MEM_GB / 3))
    ((JOBS_CUDA < 1)) && JOBS_CUDA=1
    ((JOBS_CUDA > CPUS)) && JOBS_CUDA="$CPUS"
fi

if [[ "$DRY_RUN" == 0 ]]; then
    command -v docker >/dev/null 2>&1 || die "docker is not installed"
    docker buildx version >/dev/null 2>&1 || die "docker buildx (BuildKit) is required: Docker Engine 23 or newer"
fi

run() {
    local out="" a
    for a in "$@"; do
        out+="$(printf '%q' "$a") "
    done
    if [[ "$DRY_RUN" == 1 ]]; then
        printf '%s\n' "${out% }"
        return 0
    fi
    printf '+ %s\n' "${out% }" >&2
    DOCKER_BUILDKIT=1 "$@"
}

LLAMA_ARGS=(--build-arg "UBUNTU_IMAGE=$UBUNTU_IMAGE" --build-arg "CUDA_DEVEL_IMAGE=$CUDA_DEVEL_IMAGE"
    --build-arg "CUDA_RUNTIME_IMAGE=$CUDA_RUNTIME_IMAGE" --build-arg "LLAMA_CPP_REPO=$LLAMA_CPP_REPO"
    --build-arg "LLAMA_CPP_TAG=$LLAMA_CPP_TAG" --build-arg "LLAMA_CPP_COMMIT=$LLAMA_CPP_COMMIT"
    --build-arg "PIP_VERSION=$PIP_VERSION" --build-arg "CONVERT_TORCH_VERSION=$CONVERT_TORCH_VERSION"
    --build-arg "TORCH_CPU_INDEX=$TORCH_CPU_INDEX")
TRAIN_ARGS=(--build-arg "CUDA_RUNTIME_IMAGE=$CUDA_RUNTIME_IMAGE" --build-arg "PIP_VERSION=$PIP_VERSION"
    --build-arg "TORCH_CUDA_INDEX=$TORCH_CUDA_INDEX")

for target in "${TARGETS[@]}"; do
    info "== $target"
    case "$target" in
        llama-cpp-cpu)
            run docker build -f "$REPO_ROOT/docker/llama-cpp/Dockerfile" --target cpu "${LLAMA_ARGS[@]}" \
                --build-arg "BUILD_JOBS=$JOBS_CPU" -t "$IMG_LLAMA_CPP_CPU" "$REPO_ROOT/docker/llama-cpp"
            ;;
        llama-cpp-cuda)
            info "CUDA architectures $CUDA_ARCHS, $JOBS_CUDA parallel jobs (this build takes a while)"
            run docker build -f "$REPO_ROOT/docker/llama-cpp/Dockerfile" --target cuda "${LLAMA_ARGS[@]}" \
                --build-arg "CUDA_ARCHITECTURES=$CUDA_ARCHS" --build-arg "BUILD_JOBS=$JOBS_CUDA" \
                -t "$IMG_LLAMA_CPP_CUDA" "$REPO_ROOT/docker/llama-cpp"
            ;;
        trainer)
            run docker build -f "$REPO_ROOT/docker/trainer/Dockerfile" --target trainer "${TRAIN_ARGS[@]}" \
                --build-arg "TORCH_VERSION=$TRAINER_TORCH" --build-arg "TORCHVISION_VERSION=$TORCHVISION_VERSION" \
                --build-arg "UNSLOTH_VERSION=$UNSLOTH_VERSION" -t "$IMG_TRAINER" "$REPO_ROOT"
            ;;
        trainer-peft)
            run docker build -f "$REPO_ROOT/docker/trainer/Dockerfile" --target trainer-peft "${TRAIN_ARGS[@]}" \
                --build-arg "TORCH_VERSION=$TRAINER_TORCH" -t "$IMG_TRAINER_PEFT" "$REPO_ROOT"
            ;;
        distill)
            run docker build -f "$REPO_ROOT/docker/distill/Dockerfile" "${TRAIN_ARGS[@]}" \
                --build-arg "TORCH_VERSION=$DISTILL_TORCH" --build-arg "TRL_VERSION=$TRL_VERSION" \
                -t "$IMG_DISTILL" "$REPO_ROOT"
            ;;
    esac
done

if [[ "$DRY_RUN" == 0 ]]; then
    for target in "${TARGETS[@]}"; do
        case "$target" in
            llama-cpp-cpu) ref="$IMG_LLAMA_CPP_CPU" ;;
            llama-cpp-cuda) ref="$IMG_LLAMA_CPP_CUDA" ;;
            trainer) ref="$IMG_TRAINER" ;;
            trainer-peft) ref="$IMG_TRAINER_PEFT" ;;
            distill) ref="$IMG_DISTILL" ;;
        esac
        printf '%-16s %-40s %s\n' "$target" "$ref" "$(docker image inspect --format '{{.Id}}' "$ref")"
    done
fi
