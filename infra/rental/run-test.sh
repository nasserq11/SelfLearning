#!/usr/bin/env bash
# infra/rental/run-test.sh: the one-command test on a rented GPU (docs/TEST-RENTAL.md).
#
# Run it on a rented Linux machine with an NVIDIA GPU (RunPod, Vast.ai, Lambda: a container
# or VM with the GPU attached, root, no Docker needed), from a checkout of this repo:
#
#   infra/rental/run-test.sh --provider RunPod --price 0.74
#
# It installs a pinned toolchain under one work directory (default
# /workspace/selflearning-test), downloads Qwen3.5-2B, 4B and 9B, runs brainctl's LoRA
# smoke test and capacity bench on each, and packs the results into
# <work>/results/<provider>-<gpu>-<time>.tar.gz. Only public models and synthetic test data
# are used; nothing personal goes to the rental.
#
# Phases (a finished phase is skipped on the next run; the state is in <work>/state, so a
# run that stopped can simply be started again; a phase whose options or inputs changed
# runs again; preflight, tools and cuda are checked on every run, since a rented
# container's own disk (apt packages, a CUDA toolkit) may be new after a restart):
#   preflight    GPU, driver, compute capability, free disk (150 GB), RAM and CPUs (the
#                container's cgroup limits, not only the host's), internet, tools
#   tools        build tools (apt, if missing), uv (pinned, by hash), Python 3.12, brainctl,
#                and a pinned cmake from PyPI if the machine's is missing or older than 3.18
#   torch        torch 2.14.1's CUDA build for this driver: cu130 (driver 580+) or cu126
#   cuda         an nvcc for llama.cpp, and one matching torch's CUDA for causal-conv1d
#                (installs NVIDIA's CUDA toolkit package if none is there and the disk has room)
#   convert-env  llama.cpp's converter Python, its own pins, by hash
#   trainer-env  the trainer Python: torch for that CUDA, then the trainer image's pins
#                (docker/trainer/requirements-unsloth.txt) by hash, then pip check
#   fast-path    fla-core and causal-conv1d (built here): Qwen3.5's fast linear attention
#   llama-cpp    the pinned llama.cpp (tag and commit checked), CUDA, for this GPU only
#   models:<m>   download at the pinned revision ("main" is pinned on first use, as
#                infra/fetch-models.sh --record does), check every file, f16 GGUF, Q8_0
#   smoke:<m>    brainctl smoke-test (Unsloth; repeated with plain PEFT if it fails)
#   bench:<m>    brainctl bench: bf16 LoRA at 1024-8192 tokens, Unsloth and plain PEFT, the
#                fast linear-attention path and the torch fallback, on a GPU with 80 GB or
#                more also 4 rows per micro-batch without gradient checkpointing (what a
#                rented H200 could train with), serving, the gate at -np 4 and -np 16,
#                conversion and restart times, a night estimate (option B's cost included)
#   pack         <work>/results/<name>/ (capacity.yaml, every JSON report, logs,
#                summary.md) and <name>.tar.gz; always rebuilt
#
# The work directory belongs to one machine: a later run on another GPU or driver (a
# network volume moved to a new instance) stops, and --new-machine starts over there,
# keeping only the downloaded models. Outside tmux or screen it asks first (a dropped SSH
# connection would stop it); --background runs it detached instead.
#
# Exit status: 0 everything passed; 1 a setup phase failed (whatever exists is still
# packed), or the work directory belongs to another machine; 2 bad arguments, or not
# started; 3 a smoke test or bench failed (the results are packed); 4 this machine cannot
# run the test (GPU, driver or CPU architecture).
set -euo pipefail
umask 022

PROG="run-test"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SCRIPT_PATH="$REPO_ROOT/infra/rental/run-test.sh"
LOCK="$REPO_ROOT/infra/versions.lock"
ALL_MODELS=(qwen3.5-2b qwen3.5-4b qwen3.5-9b)
PHASE_NAMES="preflight tools torch cuda convert-env trainer-env fast-path llama-cpp models smoke bench pack"
MIN_FREE_GB=150
MIN_RAM_GIB=30
CMAKE_MIN=3.18           # the pinned llama.cpp's ggml-cuda/CMakeLists.txt
MAX_DEFAULT_JOBS=16      # the default build parallelism never goes above this
CUDA_TOOLKIT_FREE_GB=15  # the CUDA toolkit's packages and their download, on /
BATCH_GPU_MIB=80000      # GPUs with this much memory or more get the batched comparison
# uv, the version that wrote uv.lock (as infra/vm/bootstrap-brain.sh installs it): PyPI's
# manylinux x86_64 wheel, checked by sha256, unpacked without pip.
UV_VERSION="0.11.32"
UV_WHEEL_URL="https://files.pythonhosted.org/packages/90/b0/114463d056b6b328d45557001e848b8ab15539bd8f4fa7a457ccb83e2b5d/uv-0.11.32-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl"
UV_WHEEL_SHA256="3da76cd4e2697de30928b8a8524bd39183ac1e08cb7e72833807c022b7cba6c4"
CUDA_KEYRING_DEB="cuda-keyring_1.1-1_all.deb"

usage() {
	cat <<'EOF'
Usage: infra/rental/run-test.sh [options]

Measures the real Qwen3.5 models on this rented GPU and packs the results.

  --provider NAME        where you rented it (RunPod, Vast.ai, Lambda, ...); asked if missing
  --price USD            what it costs per hour, e.g. 0.74; asked if missing
  --workdir DIR          everything goes here (default /workspace/selflearning-test, or
                         ~/selflearning-test where there is no writable /workspace)
  --only MODEL           only this model: qwen3.5-2b, qwen3.5-4b or qwen3.5-9b (repeatable)
  --seqs LIST            training sequence lengths (default 1024,2048,4096,8192)
  --max-step-s S         skip longer lengths once a training step takes longer (default 600)
  --skip-smoke           no LoRA smoke tests
  --skip-bench           no capacity bench
  --skip-fast-path       do not install fla-core and causal-conv1d (measures the torch path)
  --skip-causal-conv1d   install fla-core only (nothing is compiled)
  --skip-peft-compare    measure Unsloth only, not plain PEFT next to it
  --skip-torch-compare   no run with the linear-attention kernels forced to torch (saves time)
  --compare-batch ROWS   also train with ROWS rows per micro-batch and no gradient
                         checkpointing (1, 2, 4, 8 or 16; 0: no such run). Default: 4 on a
                         GPU with 80 GB or more (an H200: option B's training), else 0
  --skip-gate            no gate-throughput runs
  --keep-f16             keep the f16 GGUF files (deleted after quantizing: saves ~35 GB)
  --smoke-lr LR          smoke-test learning rate (default: the trainer's, 1e-3)
  --redo PHASE           run a finished phase again: a name, a name:model, or all (repeatable)
  --pack-only            only pack what exists into the results tarball
  --new-machine          this work directory was used on another machine: move that run to
                         <work>/previous/ and start over here (the downloaded models are kept)
  --background           run detached from this SSH session (setsid nohup); follow the log
  --jobs N               parallel build jobs (default: from the CPUs and RAM this container
                         may use, at most 16; use 4 if a build was killed for memory)
  --yes                  never ask (provider and price stay "unknown" if not given; runs
                         outside tmux without asking)
  --dry-run              print every step and command; change nothing
  --fake-gpu SPEC        with --dry-run: pretend the GPU is "NAME;MiB;CC;DRIVER;CUDA",
                         e.g. "NVIDIA H200;143771;9.0;580.95.05;13.0"
  -h, --help             this text

Phases: preflight tools torch cuda convert-env trainer-env fast-path llama-cpp
        models:<model> smoke:<model> bench:<model> pack
EOF
}

# ---------------------------------------------------------------------------------------
# Arguments

ORIGINAL_ARGS="$*"
ORIGINAL_ARGV=("$@")
if [[ -d /workspace && -w /workspace ]]; then
	WORK="/workspace/selflearning-test"
else
	WORK="${HOME:-/root}/selflearning-test"
fi
PROVIDER_ARG=""
PRICE_ARG=""
ONLY=()
SEQS="1024,2048,4096,8192"
MAX_STEP_S=600
SKIP_SMOKE=0
SKIP_BENCH=0
SKIP_FAST_PATH=0
SKIP_CAUSAL_CONV1D=0
SKIP_PEFT_COMPARE=0
SKIP_TORCH_COMPARE=0
COMPARE_BATCH="" # empty: from the GPU's memory (bench_args)
SKIP_GATE=0
KEEP_F16=0
SMOKE_LR=""
REDO=()
PACK_ONLY=0
NEW_MACHINE=0
BACKGROUND=0
JOBS=""
ASSUME_YES=0
DRY_RUN=0
FAKE_GPU=""

die_usage() {
	printf '%s: %s (see --help)\n' "$PROG" "$*" >&2
	exit 2
}

need_value() {
	[[ $# -ge 2 && -n "$2" ]] || die_usage "$1 needs a value"
}

while [[ $# -gt 0 ]]; do
	case "$1" in
		--provider) need_value "$@"; PROVIDER_ARG="$2"; shift ;;
		--price) need_value "$@"; PRICE_ARG="$2"; shift ;;
		--workdir) need_value "$@"; WORK="$2"; shift ;;
		--only) need_value "$@"; ONLY+=("$2"); shift ;;
		--seqs) need_value "$@"; SEQS="$2"; shift ;;
		--max-step-s) need_value "$@"; MAX_STEP_S="$2"; shift ;;
		--skip-smoke) SKIP_SMOKE=1 ;;
		--skip-bench) SKIP_BENCH=1 ;;
		--skip-fast-path) SKIP_FAST_PATH=1 ;;
		--skip-causal-conv1d) SKIP_CAUSAL_CONV1D=1 ;;
		--skip-peft-compare) SKIP_PEFT_COMPARE=1 ;;
		--skip-torch-compare) SKIP_TORCH_COMPARE=1 ;;
		--compare-batch) need_value "$@"; COMPARE_BATCH="$2"; shift ;;
		--skip-gate) SKIP_GATE=1 ;;
		--keep-f16) KEEP_F16=1 ;;
		--smoke-lr) need_value "$@"; SMOKE_LR="$2"; shift ;;
		--redo) need_value "$@"; REDO+=("$2"); shift ;;
		--pack-only) PACK_ONLY=1 ;;
		--new-machine) NEW_MACHINE=1 ;;
		--background) BACKGROUND=1 ;;
		--jobs) need_value "$@"; JOBS="$2"; shift ;;
		--yes | -y) ASSUME_YES=1 ;;
		--dry-run) DRY_RUN=1 ;;
		--fake-gpu) need_value "$@"; FAKE_GPU="$2"; shift ;;
		-h | --help) usage; exit 0 ;;
		*) die_usage "unknown argument: $1" ;;
	esac
	shift
done

if [[ -n "$FAKE_GPU" && "$DRY_RUN" == 0 ]]; then
	die_usage "--fake-gpu works only with --dry-run"
fi
MODELS=()
if [[ ${#ONLY[@]} -gt 0 ]]; then
	for m in "${ALL_MODELS[@]}"; do
		for o in "${ONLY[@]}"; do
			[[ "$m" == "$o" ]] && MODELS+=("$m")
		done
	done
	for o in "${ONLY[@]}"; do
		[[ " ${ALL_MODELS[*]} " == *" $o "* ]] || die_usage "--only: unknown model $o (${ALL_MODELS[*]})"
	done
else
	MODELS=("${ALL_MODELS[@]}")
fi
[[ "$SEQS" =~ ^[0-9]+(,[0-9]+)*$ ]] || die_usage "--seqs wants a list like 1024,2048,4096"
[[ ",$SEQS," == *",1024,"* && ",$SEQS," == *",2048,"* ]] ||
	die_usage "--seqs must include 1024 and 2048 (capacity.yaml always has both)"
[[ "$MAX_STEP_S" =~ ^[0-9]+$ ]] || die_usage "--max-step-s wants whole seconds"
[[ -z "$JOBS" || "$JOBS" =~ ^[1-9][0-9]*$ ]] || die_usage "--jobs wants a positive number"
[[ -z "$PRICE_ARG" || "$PRICE_ARG" =~ ^[0-9]+([.][0-9]+)?$ ]] ||
	die_usage "--price wants a number of dollars per hour, e.g. 0.74"
[[ -z "$SMOKE_LR" || "$SMOKE_LR" =~ ^[0-9.eE+-]+$ ]] || die_usage "--smoke-lr wants a number"
[[ -z "$COMPARE_BATCH" || " 0 1 2 4 8 16 " == *" $COMPARE_BATCH "* ]] ||
	die_usage "--compare-batch wants 0, 1, 2, 4, 8 or 16 (rows per micro-batch; a step has 16)"
if [[ "$BACKGROUND" == 1 && ("$DRY_RUN" == 1 || "$PACK_ONLY" == 1) ]]; then
	die_usage "--background is for a real run, not with --dry-run or --pack-only"
fi
if [[ "$NEW_MACHINE" == 1 && "$PACK_ONLY" == 1 ]]; then
	die_usage "--new-machine starts over; --pack-only packs the old run: run them one after the other"
fi
for r in "${REDO[@]}"; do
	[[ "$r" == all || " $PHASE_NAMES " == *" ${r%%:*} "* ]] || die_usage "--redo: unknown phase $r"
done
[[ "$WORK" == /* ]] || die_usage "--workdir must be an absolute path"
WORK="${WORK%/}"
if [[ "$SKIP_FAST_PATH" == 1 ]]; then
	SKIP_CAUSAL_CONV1D=1
fi

# ---------------------------------------------------------------------------------------
# Output, state, phases

STATE="$WORK/state"
LOGS="$WORK/logs"
SYSTEM="$WORK/system"
STATE_ENV="$STATE/state.env"
PHASES_TSV="$STATE/phases.tsv"
FAILURES=()
SETUP_FAILED=0

stamp() { date -u +%H:%M:%S; }
say() { printf '[%s %s] %s\n' "$PROG" "$(stamp)" "$*"; }
warn() { printf '[%s %s] WARNING: %s\n' "$PROG" "$(stamp)" "$*" >&2; }
fail() { printf '[%s %s] FAIL: %s\n' "$PROG" "$(stamp)" "$*" >&2; }
die() {
	printf '[%s %s] ERROR: %s\n' "$PROG" "$(stamp)" "$*" >&2
	exit 1
}
# stop: a problem that ends a real run; a dry run reports it and goes on.
stop() {
	if [[ "$DRY_RUN" == 1 ]]; then
		printf '[%s %s] WOULD STOP: %s\n' "$PROG" "$(stamp)" "$*" >&2
		return 0
	fi
	die "$@"
}
unsupported() {
	printf '[%s %s] UNSUPPORTED: %s\n' "$PROG" "$(stamp)" "$*" >&2
	exit 4
}

show() {
	local out="" a
	for a in "$@"; do
		out+="$(printf '%q' "$a") "
	done
	printf '%s' "${out% }"
}

# Run a command, or only print it in a dry run.
run() {
	printf '$ %s\n' "$(show "$@")"
	if [[ "$DRY_RUN" == 1 ]]; then
		return 0
	fi
	"$@"
}

# state.env: KEY=value lines (printf %q), read back with `source`. Values are ours.
state_set() {
	local key=$1 value=$2
	printf -v "$key" '%s' "$value"
	if [[ "$DRY_RUN" == 1 ]]; then
		return 0
	fi
	mkdir -p "$STATE"
	local tmp="$STATE_ENV.tmp"
	{
		if [[ -f "$STATE_ENV" ]]; then
			grep -v "^$key=" "$STATE_ENV" || true
		fi
		printf '%s=%q\n' "$key" "$value"
	} >"$tmp"
	mv -f "$tmp" "$STATE_ENV"
}

state_load() {
	if [[ -f "$STATE_ENV" ]]; then
		# shellcheck source=/dev/null
		source "$STATE_ENV"
	fi
}

# phases.tsv: phase, status, start, end, note; the last line of a phase wins.
phase_record() {
	local note="${5:-}"
	[[ "$DRY_RUN" == 1 ]] && return 0
	mkdir -p "$STATE"
	printf '%s\t%s\t%s\t%s\t%s\n' "$1" "$2" "${3:-}" "${4:-}" "${note//$'\t'/ }" >>"$PHASES_TSV"
}

phase_status() {
	[[ -f "$PHASES_TSV" ]] || return 0
	awk -F'\t' -v p="$1" '$1 == p { s = $2 } END { print s }' "$PHASES_TSV"
}

redo_requested() {
	local name=$1 r
	for r in "${REDO[@]}"; do
		if [[ "$r" == all || "$r" == "$name" || "$r" == "${name%%:*}" ]]; then
			return 0
		fi
	done
	return 1
}

# The state key that holds what a phase ran with (options_key bench:qwen3.5-2b ->
# OPTS_BENCH_QWEN3_5_2B).
options_key() {
	local n=${1//[^A-Za-z0-9]/_}
	printf 'OPTS_%s' "${n^^}"
}

# run_phase NAME DESCRIPTION MODE FUNCTION [ARGS...]: runs FUNCTION in a subshell with
# errexit, its output in logs/NAME.log (MODE tee: on the terminal too), unless the phase is
# done already with the same options; a phase passes values on through state.env
# (state_set). PHASE_OPTIONS, set just before the call, says what the phase depends on (its
# flags, the environment it runs in): a finished phase whose options changed runs again. A
# dry run calls FUNCTION in this shell instead, so the values it sets reach the next
# phases. Sets PHASE_RC. Never call run_phase where its status is tested: bash would turn
# errexit off inside it.
run_phase() {
	local name=$1 what=$2 mode=$3 fn=$4 log start end rc status key want had
	shift 4
	PHASE_RC=0
	want="${PHASE_OPTIONS:-}"
	PHASE_OPTIONS=""
	key="$(options_key "$name")"
	had="${!key:-}"
	if [[ "$DRY_RUN" == 0 && "$(phase_status "$name")" == "done" ]] && ! redo_requested "$name"; then
		if [[ "$had" == "$want" ]]; then
			say "== $name: done before; skipped (--redo $name runs it again)"
			return 0
		fi
		say "== $name: done before with other options or inputs; running it again"
		say "   then: ${had:-(not recorded)}"
		say "   now:  ${want:-(none)}"
	fi
	say "== $name: $what"
	if [[ "$DRY_RUN" == 1 ]]; then
		"$fn" "$@"
		return 0
	fi
	log="$LOGS/${name//:/-}.log"
	start="$(date +%s)"
	phase_record "$name" running "$start" ""
	state_set PHASE_NOTE ""
	set +e
	if [[ "$mode" == tee ]]; then
		(
			set -e
			"$fn" "$@"
		) 2>&1 | tee -a "$log"
		rc=${PIPESTATUS[0]}
	else
		say "   (log: $log)"
		(
			set -e
			"$fn" "$@"
		) >>"$log" 2>&1
		rc=$?
	fi
	set -e
	end="$(date +%s)"
	PHASE_RC=$rc
	state_load
	if [[ "$rc" == 0 ]]; then
		status="done"
		state_set "$key" "$want"
		say "== $name: done in $(((end - start) / 60)) min $(((end - start) % 60)) s${PHASE_NOTE:+ ($PHASE_NOTE)}"
	elif [[ "$rc" == 4 ]]; then
		status=unsupported
		tail -n 5 "$log" | sed 's/^/    /' >&2 || true
	else
		status=failed
		fail "$name (exit code $rc); the last lines of $log:"
		tail -n 25 "$log" | sed 's/^/    /' >&2 || true
	fi
	phase_record "$name" "$status" "$start" "$end" "${PHASE_NOTE:-}"
	return 0
}

# ---------------------------------------------------------------------------------------
# Small helpers

lock_python() {
	local p
	for p in "$WORK/venv-brainctl/bin/python" "${PY312:-}" python3.12 python3; do
		[[ -n "$p" ]] || continue
		if command -v "$p" >/dev/null 2>&1 &&
			"$p" -I -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
			printf '%s\n' "$p"
			return 0
		fi
	done
	return 1
}

# lock_get a.b.c: a value of infra/versions.lock (needs Python 3.11+ for tomllib).
lock_get() {
	local py
	py="$(lock_python)" || {
		printf '<%s from versions.lock>\n' "$1"
		return 0
	}
	"$py" -I -c '
import sys, tomllib
data = tomllib.load(open(sys.argv[1], "rb"))
for part in sys.argv[2].split("."):
    data = data[part]
print(data)
' "$LOCK" "$1"
}

# The helper module from this checkout (python -m selflearning.cli.rental).
helper() {
	local py=""
	if [[ -x "$WORK/venv-brainctl/bin/python" ]]; then
		py="$WORK/venv-brainctl/bin/python"
	else
		py="$(lock_python)" || return 99
	fi
	PYTHONPATH="$REPO_ROOT/src${PYTHONPATH:+:$PYTHONPATH}" "$py" -m selflearning.cli.rental "$@"
}

version_ge() { # version_ge 12.8 12.6: is $1 >= $2 (dotted numbers)
	[[ "$(printf '%s\n%s\n' "$1" "$2" | sort -V | head -n1)" == "$2" ]]
}

# admin COMMAND...: run as root (directly, or with passwordless sudo); can_admin: possible?
can_admin() {
	[[ "$(id -u)" == 0 ]] || { command -v sudo >/dev/null 2>&1 && sudo -n true 2>/dev/null; }
}

admin() {
	if [[ "$(id -u)" == 0 ]]; then
		run "$@"
	else
		run sudo -n "$@"
	fi
}

sanitize() { # provider names and the like: printable, no quotes or tabs
	printf '%s' "$1" | tr -cd 'A-Za-z0-9 ._+-' | cut -c1-40
}

gpu_facts() {
	# GPU_NAME GPU_MIB GPU_CC GPU_DRIVER GPU_CUDA GPU_COUNT GPU_USED_MIB of GPU 0
	if [[ -n "$FAKE_GPU" ]]; then
		IFS=';' read -r GPU_NAME GPU_MIB GPU_CC GPU_DRIVER GPU_CUDA <<<"$FAKE_GPU"
		GPU_COUNT=1
		GPU_USED_MIB=0
		return 0
	fi
	if [[ "$DRY_RUN" == 1 ]] && ! command -v nvidia-smi >/dev/null 2>&1; then
		say "dry run without nvidia-smi: pretending the GPU is an RTX 6000 Ada (pass --fake-gpu)"
		GPU_NAME="NVIDIA RTX 6000 Ada Generation" GPU_MIB=49140 GPU_CC=8.9
		GPU_DRIVER=580.95.05 GPU_CUDA=13.0 GPU_COUNT=1 GPU_USED_MIB=0
		return 0
	fi
	command -v nvidia-smi >/dev/null 2>&1 ||
		unsupported "nvidia-smi is missing: this does not look like a GPU instance"
	local csv
	csv="$(nvidia-smi --query-gpu=name,memory.total,compute_cap,driver_version,memory.used \
		--format=csv,noheader,nounits 2>/dev/null)" || unsupported "nvidia-smi does not list a GPU"
	[[ -n "$csv" ]] || unsupported "nvidia-smi lists no GPU"
	GPU_COUNT="$(printf '%s\n' "$csv" | grep -c .)"
	IFS=',' read -r GPU_NAME GPU_MIB GPU_CC GPU_DRIVER GPU_USED_MIB <<<"$(printf '%s\n' "$csv" | head -n1)"
	GPU_NAME="$(echo "$GPU_NAME" | xargs)"
	GPU_MIB="$(echo "$GPU_MIB" | xargs)"
	GPU_CC="$(echo "$GPU_CC" | xargs)"
	GPU_DRIVER="$(echo "$GPU_DRIVER" | xargs)"
	GPU_USED_MIB="$(echo "$GPU_USED_MIB" | xargs)"
	GPU_CUDA="$(nvidia-smi 2>/dev/null | sed -n 's/.*CUDA Version: *\([0-9.]*\).*/\1/p' | head -n1)"
	[[ -n "$GPU_CUDA" ]] || GPU_CUDA="unknown"
}

# cgroup_dirs ROOT CONTROLLER: this process's cgroup directory under ROOT and its parents
# up to ROOT, from /proc/self/cgroup (CONTROLLER empty: cgroup v2's "0::/path"; else that
# v1 controller's line). A path that is not there (a namespaced mount) gives ROOT alone.
cgroup_dirs() {
	local root=$1 controller=$2 path dir
	path="$(awk -F: -v c="$controller" '
		c == "" && $1 == "0" { print $3; exit }
		c != "" { n = split($2, list, ","); for (i = 1; i <= n; i++) if (list[i] == c) { print $3; exit } }
	' /proc/self/cgroup 2>/dev/null || true)"
	dir="$root${path%/}"
	[[ -d "$dir" ]] || dir="$root"
	while :; do
		printf '%s\n' "$dir"
		[[ "$dir" == "$root" || "$dir" == / ]] && break
		dir="$(dirname "$dir")"
	done
}

# limit_cpus QUOTA PERIOD / limit_mem BYTES: keep the smallest cgroup limit seen
# ("max", -1 and empty mean no limit).
limit_cpus() {
	local cpus
	if [[ "${1:-}" =~ ^[0-9]+$ && "${2:-}" =~ ^[1-9][0-9]*$ ]]; then
		cpus=$((($1 + $2 - 1) / $2))
		if [[ -z "$CG_CPUS" || "$cpus" -lt "$CG_CPUS" ]]; then
			CG_CPUS=$cpus
		fi
	fi
	return 0
}

limit_mem() {
	local kb
	if [[ "${1:-}" =~ ^[0-9]+$ ]]; then
		kb=$(($1 / 1024))
		if [[ -z "$CG_MEM_KB" || "$kb" -lt "$CG_MEM_KB" ]]; then
			CG_MEM_KB=$kb
		fi
	fi
	return 0
}

# machine_limits: what this run may use. A container shows the host's CPUs and RAM in
# nproc and /proc/meminfo; its cgroup limits (v2 cpu.max and memory.max, v1 CFS quota and
# memory.limit_in_bytes, the smallest along the path) are what the kernel enforces.
# Sets HOST_CPUS HOST_RAM_KB CG_CPUS CG_MEM_KB (empty: no limit) EFF_CPUS EFF_RAM_KB.
# (CGROUP_ROOT and PROC_MEMINFO point elsewhere only in tests/unit/test_run_test_script.py.)
machine_limits() {
	local root="${CGROUP_ROOT:-/sys/fs/cgroup}" dir ctl quota period mem
	CG_CPUS="" CG_MEM_KB=""
	HOST_CPUS="$(nproc 2>/dev/null || echo 1)"
	HOST_RAM_KB="$(awk '/^MemTotal:/ { print $2 }' "${PROC_MEMINFO:-/proc/meminfo}" 2>/dev/null || echo 0)"
	if [[ -f "$root/cgroup.controllers" ]]; then
		while read -r dir; do
			quota="" period="" mem=""
			if [[ -r "$dir/cpu.max" ]]; then
				read -r quota period <"$dir/cpu.max" || true
			fi
			if [[ -r "$dir/memory.max" ]]; then
				read -r mem <"$dir/memory.max" || true
			fi
			limit_cpus "$quota" "$period"
			limit_mem "$mem"
		done < <(cgroup_dirs "$root" "")
	else
		for ctl in "cpu,cpuacct" cpu; do
			[[ -d "$root/$ctl" ]] || continue
			while read -r dir; do
				quota="$(cat "$dir/cpu.cfs_quota_us" 2>/dev/null || true)"
				period="$(cat "$dir/cpu.cfs_period_us" 2>/dev/null || true)"
				limit_cpus "$quota" "$period"
			done < <(cgroup_dirs "$root/$ctl" cpu)
			break
		done
		if [[ -d "$root/memory" ]]; then
			while read -r dir; do
				mem="$(cat "$dir/memory.limit_in_bytes" 2>/dev/null || true)"
				# no limit reads as a number near 2^63 (19 digits)
				if [[ "$mem" =~ ^[0-9]{1,18}$ ]]; then
					limit_mem "$mem"
				fi
			done < <(cgroup_dirs "$root/memory" memory)
		fi
	fi
	EFF_CPUS=$HOST_CPUS
	if [[ -n "$CG_CPUS" && "$CG_CPUS" -lt "$EFF_CPUS" ]]; then
		EFF_CPUS=$CG_CPUS
	fi
	EFF_RAM_KB=$HOST_RAM_KB
	if [[ -n "$CG_MEM_KB" && "$CG_MEM_KB" -lt "$EFF_RAM_KB" ]]; then
		EFF_RAM_KB=$CG_MEM_KB
	fi
	((EFF_CPUS >= 1)) || EFF_CPUS=1
}

# The machine this work directory belongs to: GPU 0's name, memory, compute capability,
# driver and a hash of its UUID (the UUID itself is never stored).
machine_fingerprint() {
	local uuid="none"
	if [[ -z "$FAKE_GPU" ]] && command -v nvidia-smi >/dev/null 2>&1; then
		uuid="$(nvidia-smi --query-gpu=uuid --format=csv,noheader -i 0 2>/dev/null | head -n1 |
			sha256sum | cut -c1-12)" || uuid="unknown"
	fi
	printf '%s|%s|%s|%s|%s' "$GPU_NAME" "$GPU_MIB" "$GPU_CC" "$GPU_DRIVER" "$uuid"
}

machine_desc() {
	printf '%s, %s MiB, compute capability %s, driver %s' "$GPU_NAME" "$GPU_MIB" "$GPU_CC" "$GPU_DRIVER"
}

# check_machine: a work directory used before must be on the same machine (a network
# volume moved to another instance would otherwise skip every finished phase and pack the
# old GPU's numbers under the new one's name). --new-machine moves the old run aside.
check_machine() {
	[[ "$PACK_ONLY" == 1 || -z "${MACHINE_ID:-}" ]] && return 0
	gpu_facts
	[[ "$(machine_fingerprint)" == "$MACHINE_ID" ]] && return 0
	if [[ "$NEW_MACHINE" == 1 ]]; then
		archive_run
		return 0
	fi
	stop "this work directory ($WORK) holds a run from another machine or driver:
    then: ${MACHINE_DESC:-unknown}
    now:  $(machine_desc)
  Its phases and measurements belong to that machine, so nothing runs here. Either:
    - pack what that machine measured:  infra/rental/run-test.sh --pack-only
    - start over on this machine, keeping the downloaded models (the old run moves to
      $WORK/previous/):  infra/rental/run-test.sh --new-machine (plus your usual options)
    - or use another work directory:  --workdir DIR"
}

# archive_run: move the other machine's run to <work>/previous/<name>/ and forget its state;
# keep the downloads (models/, cache/) and the models' pins, which the downloads are
# checked against.
archive_run() {
	local name dest d envfile key
	name="${RESULTS_NAME:-run-$(date -u +%Y%m%dt%H%M%Sz)}"
	dest="$WORK/previous/$name"
	say "--new-machine: this work directory was used on ${MACHINE_DESC:-another machine}; moving that run to $dest"
	run mkdir -p "$dest"
	for d in state logs system run capacity; do
		if [[ -e "$WORK/$d" ]]; then
			run mv "$WORK/$d" "$dest/$d"
		fi
	done
	if [[ -f "$dest/state/pins.json" || "$DRY_RUN" == 1 ]]; then
		run mkdir -p "$STATE"
		run cp "$dest/state/pins.json" "$STATE/pins.json"
	fi
	envfile="$dest/state/state.env"
	[[ "$DRY_RUN" == 1 ]] && envfile="$STATE_ENV"
	if [[ -f "$envfile" ]]; then
		while IFS='=' read -r key _; do
			if [[ "$key" =~ ^[A-Z_][A-Z0-9_]*$ ]]; then
				unset "$key"
			fi
		done <"$envfile"
	fi
	say "the downloaded models stay in $WORK/models; everything else runs again on this machine"
}

# ---------------------------------------------------------------------------------------
# Phases

phase_preflight() {
	local arch free_kb used_kb need_gb ram_gib host_gib cpus url code missing=() v limits
	arch="$(uname -m)"
	[[ "$arch" == x86_64 ]] ||
		unsupported "this is a $arch machine; the pinned wheels are for x86_64 (GH200 and other ARM hosts are not supported)"
	gpu_facts
	say "GPU 0: $GPU_NAME, $GPU_MIB MiB, compute capability $GPU_CC, driver $GPU_DRIVER (CUDA $GPU_CUDA)"
	if [[ "$GPU_COUNT" -gt 1 ]]; then
		warn "$GPU_COUNT GPUs: only GPU 0 is measured (CUDA_VISIBLE_DEVICES=0)"
	fi
	if [[ "${GPU_USED_MIB:-0}" =~ ^[0-9]+$ && "${GPU_USED_MIB:-0}" -gt 2048 ]]; then
		warn "GPU 0 already has $GPU_USED_MIB MiB in use: another process (a notebook?) would distort the memory numbers; stop it first"
	fi
	local major=${GPU_CC%%.*}
	[[ "$major" =~ ^[0-9]+$ && "$major" -ge 8 ]] ||
		unsupported "compute capability $GPU_CC: the test trains bf16 LoRA, which needs 8.0 or newer (Ampere, Ada, Hopper, Blackwell)"
	version_ge "$GPU_DRIVER" 525.60.13 || unsupported "driver $GPU_DRIVER is too old (525.60.13 or newer; 580+ is best)"
	if version_ge "$GPU_DRIVER" 580; then
		say "driver $GPU_DRIVER: torch's CUDA 13.0 build (the trainer images' build)"
	else
		warn "driver $GPU_DRIVER is older than 580: torch's CUDA 12.6 build is used instead of the images' 13.0"
	fi

	if [[ "$DRY_RUN" == 0 ]]; then
		mkdir -p "$WORK"
		free_kb="$(df -Pk "$WORK" | awk 'NR == 2 { print $4 }')"
		used_kb="$(du -sk "$WORK" 2>/dev/null | awk '{ print $1 }')"
	else
		free_kb=$((200 * 1024 * 1024))
		used_kb=0
	fi
	need_gb=$MIN_FREE_GB
	if [[ " ${MODELS[*]} " != *" qwen3.5-9b "* ]]; then
		need_gb=80
	fi
	if (((free_kb + used_kb) / 1024 / 1024 < need_gb)); then
		stop "$WORK has $((free_kb / 1024 / 1024)) GB free; the test needs about $need_gb GB (models, GGUF files, Python environments, the llama.cpp build). Rent a bigger disk or pass --workdir on a bigger one"
	fi
	say "disk: $((free_kb / 1024 / 1024)) GB free at $WORK (needs about $need_gb GB in all)"

	# What the container may use: its cgroup limits, which /proc/meminfo and nproc do not show.
	machine_limits
	ram_gib=$((EFF_RAM_KB / 1024 / 1024))
	host_gib=$((HOST_RAM_KB / 1024 / 1024))
	cpus=$EFF_CPUS
	((ram_gib >= MIN_RAM_GIB)) || stop "only $ram_gib GiB of RAM for this container; loading the 9B model needs at least $MIN_RAM_GIB GiB"
	((ram_gib >= 60)) || warn "$ram_gib GiB of RAM is tight for the 9B model; 64 GiB or more is better"
	((cpus >= 8)) || warn "$cpus CPU threads: the llama.cpp build and the conversions will be slow"
	limits=""
	if [[ -n "$CG_CPUS$CG_MEM_KB" ]]; then
		limits=" (the container's limits; the host shows $host_gib GiB and $HOST_CPUS threads)"
	fi
	say "RAM $ram_gib GiB, $cpus CPU threads$limits; build jobs $BUILD_JOBS"

	for tool in curl git tar gzip python3 make g++; do
		command -v "$tool" >/dev/null 2>&1 || missing+=("$tool")
	done
	if [[ ${#missing[@]} -gt 0 ]]; then
		if can_admin && command -v apt-get >/dev/null 2>&1; then
			say "missing tools (${missing[*]}): the tools phase installs them with apt-get"
		else
			stop "missing tools: ${missing[*]}; install them (build-essential git curl python3) and run again"
		fi
	fi
	v=""
	if command -v cmake >/dev/null 2>&1; then
		v="$(cmake --version | awk 'NR == 1 { print $3 }')"
	fi
	if [[ -n "$v" ]] && version_ge "$v" "$CMAKE_MIN"; then
		say "cmake $v"
	else
		say "cmake ${v:-missing}: llama.cpp's CUDA build needs $CMAKE_MIN or newer; the tools phase installs a pinned cmake from PyPI into $WORK/bin"
	fi
	if command -v python3.12 >/dev/null 2>&1; then
		say "Python 3.12: $(command -v python3.12) (uv still installs its own, the same everywhere)"
	else
		say "Python 3.12: not installed; uv installs it in the tools phase"
	fi

	if command -v curl >/dev/null 2>&1; then
		for url in https://huggingface.co/api/models/Qwen/Qwen3.5-2B https://pypi.org/simple/uv/ \
			https://download.pytorch.org/whl/ https://github.com/ggml-org/llama.cpp; do
			if [[ "$DRY_RUN" == 1 ]]; then
				printf '$ curl -sS -o /dev/null -w %%{http_code} %s\n' "$url"
				continue
			fi
			code="$(curl -sS -o /dev/null --max-time 30 -w '%{http_code}' "$url" 2>/dev/null)" || code="000"
			[[ "$code" =~ ^(2|3) ]] || stop "no internet access to $url (HTTP $code): the test downloads from Hugging Face, PyPI, PyTorch and GitHub"
		done
		say "internet: Hugging Face, PyPI, PyTorch and GitHub answer"
	fi

	if [[ "$DRY_RUN" == 1 ]]; then
		return 0
	fi
	state_set GPU_NAME "$GPU_NAME"
	state_set GPU_MIB "$GPU_MIB"
	state_set GPU_CC "$GPU_CC"
	state_set GPU_DRIVER "$GPU_DRIVER"
	state_set GPU_CUDA "$GPU_CUDA"
	state_set GPU_COUNT "$GPU_COUNT"
	state_set MACHINE_ID "$(machine_fingerprint)"
	state_set MACHINE_DESC "$(machine_desc)"
	state_set CPU_THREADS "$cpus"
	state_set RAM_GIB "$ram_gib"
	state_set CPU_THREADS_HOST "$HOST_CPUS"
	state_set RAM_GIB_HOST "$host_gib"
	state_set CGROUP_CPUS "${CG_CPUS:-}"
	state_set CGROUP_MEM_GIB "${CG_MEM_KB:+$((${CG_MEM_KB:-0} / 1024 / 1024))}"
	state_set BUILD_JOBS "$BUILD_JOBS"
	state_set CPU_MODEL "$(sanitize "$(awk -F': ' '/^model name/ { print $2; exit }' /proc/cpuinfo)")"
	if [[ -z "${DISK_FREE_GB:-}" ]]; then
		state_set DISK_FREE_GB "$((free_kb / 1024 / 1024))"
	fi
	# The machine, for the results (identifiers of the provider's hardware are removed
	# when packing; the host name is never recorded).
	mkdir -p "$SYSTEM"
	nvidia-smi -q >"$SYSTEM/nvidia-smi-q.txt" 2>&1 || true
	nvidia-smi >"$SYSTEM/nvidia-smi.txt" 2>&1 || true
	nvidia-smi --query-gpu=index,name,memory.total,compute_cap,driver_version,power.limit,power.default_limit,power.max_limit,clocks.max.sm,pcie.link.gen.max,pcie.link.width.max \
		--format=csv >"$SYSTEM/nvidia-smi-gpus.csv" 2>&1 || true
	{ lscpu || cat /proc/cpuinfo; } >"$SYSTEM/cpu.txt" 2>&1 || true
	cat /proc/meminfo >"$SYSTEM/meminfo.txt" 2>&1 || true
	{
		echo "what this run may use: $cpus CPU threads, $ram_gib GiB RAM, $BUILD_JOBS build jobs"
		echo "the host shows (nproc, /proc/meminfo): $HOST_CPUS CPU threads, $host_gib GiB RAM"
		echo "cgroup limits: CPUs ${CG_CPUS:-none}, memory ${CG_MEM_KB:-none} KiB"
		echo "/proc/self/cgroup:"
		sed 's/^/    /' /proc/self/cgroup 2>/dev/null || true
	} >"$SYSTEM/limits.txt" 2>&1 || true
	df -h "$WORK" >"$SYSTEM/disk.txt" 2>&1 || true
	cat /etc/os-release >"$SYSTEM/os-release.txt" 2>&1 || true
	uname -srmv >"$SYSTEM/uname.txt" 2>&1 || true
}

phase_tools() {
	local whl tmp
	if can_admin && command -v apt-get >/dev/null 2>&1; then
		local need=()
		command -v curl >/dev/null 2>&1 || need+=(curl ca-certificates)
		command -v git >/dev/null 2>&1 || need+=(git)
		command -v python3 >/dev/null 2>&1 || need+=(python3)
		command -v cmake >/dev/null 2>&1 || need+=(cmake)
		{ command -v make >/dev/null 2>&1 && command -v g++ >/dev/null 2>&1; } || need+=(build-essential)
		if [[ ${#need[@]} -gt 0 ]]; then
			admin env DEBIAN_FRONTEND=noninteractive apt-get update
			admin env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "${need[@]}"
		fi
	fi
	if [[ "$DRY_RUN" == 1 || "$("$WORK/bin/uv" --version 2>/dev/null | awk '{ print $2 }')" != "$UV_VERSION" ]]; then
		whl="$WORK/tmp/uv-$UV_VERSION.whl"
		run mkdir -p "$WORK/bin" "$WORK/tmp"
		run curl -fsSL --retry 3 -o "$whl" "$UV_WHEEL_URL"
		printf '$ echo "%s  %s" | sha256sum -c -\n' "$UV_WHEEL_SHA256" "$whl"
		if [[ "$DRY_RUN" == 0 ]]; then
			echo "$UV_WHEEL_SHA256  $whl" | sha256sum -c - || die "the uv wheel does not match its pinned sha256"
			python3 -I - "$whl" "$WORK/bin" <<'PY'
import os
import sys
import zipfile

whl, dest = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(whl) as z:
    for name in z.namelist():
        if name.endswith(("/scripts/uv", "/scripts/uvx")):
            target = os.path.join(dest, os.path.basename(name))
            with z.open(name) as src, open(target + ".tmp", "wb") as out:
                out.write(src.read())
            os.chmod(target + ".tmp", 0o755)
            os.replace(target + ".tmp", target)
PY
			rm -f "$whl"
		fi
	fi
	run "$WORK/bin/uv" --version
	# Python 3.12 from uv (python-build-standalone), the same on every rental.
	run "$WORK/bin/uv" python install 3.12
	if [[ "$DRY_RUN" == 0 ]]; then
		state_set PY312 "$("$WORK/bin/uv" python find --python-preference only-managed 3.12)"
		[[ -x "$PY312" ]] || die "uv did not install Python 3.12"
	else
		PY312="$WORK/cache/python/cpython-3.12-linux-x86_64-gnu/bin/python3.12"
	fi
	# brainctl's environment: the repo's own uv.lock, without the dev group.
	run env UV_PROJECT_ENVIRONMENT="$WORK/venv-brainctl" "$WORK/bin/uv" sync --project "$REPO_ROOT" \
		--frozen --no-dev --python "$PY312"
	run "$WORK/venv-brainctl/bin/brainctl" --repo "$REPO_ROOT" versions
	ensure_cmake
	if [[ "$DRY_RUN" == 0 ]]; then
		tmp="unknown (no .git: a git archive?)"
		if git -C "$REPO_ROOT" rev-parse HEAD >/dev/null 2>&1; then
			tmp="$(git -C "$REPO_ROOT" rev-parse HEAD)"
			if [[ -n "$(git -C "$REPO_ROOT" status --porcelain 2>/dev/null)" ]]; then
				tmp+=" (with local changes)"
			fi
		fi
		state_set KIT_COMMIT "$tmp"
		state_set LLAMA_TAG "$(lock_get llama_cpp.tag) ($(lock_get llama_cpp.commit | cut -c1-12))"
	fi
}

# ensure_cmake: llama.cpp's CUDA build needs cmake 3.18 or newer (Ubuntu 20.04 has 3.16).
# An older or missing one is replaced, for this run only, by the pinned cmake from PyPI
# (infra/rental/requirements-cmake.txt, by hash) in <work>/venv-cmake, linked into
# <work>/bin, which is first on PATH.
ensure_cmake() {
	local v=""
	if command -v cmake >/dev/null 2>&1; then
		v="$(cmake --version 2>/dev/null | awk 'NR == 1 { print $3 }')"
	fi
	if [[ -n "$v" ]] && version_ge "$v" "$CMAKE_MIN"; then
		say "cmake $v ($(command -v cmake))"
		return 0
	fi
	say "cmake ${v:-missing} (llama.cpp's CUDA build needs $CMAKE_MIN+): the pinned cmake from PyPI"
	new_venv "$WORK/venv-cmake"
	run "$WORK/venv-cmake/bin/python" -m pip install --disable-pip-version-check --only-binary=:all: \
		--no-deps --require-hashes -r "$REPO_ROOT/infra/rental/requirements-cmake.txt"
	run ln -sfn "$WORK/venv-cmake/bin/cmake" "$WORK/bin/cmake"
	run "$WORK/bin/cmake" --version
}

phase_torch() {
	local out rc
	set +e
	out="$(helper torch-index --driver "$GPU_DRIVER" --cc "$GPU_CC" 2>&1)"
	rc=$?
	set -e
	if [[ "$rc" == 3 ]]; then
		printf '%s\n' "$out" >&2
		exit 4
	elif [[ "$rc" == 99 ]]; then
		say "(dry run: no Python 3.11+ yet to choose; the tools phase installs one)"
		out="TORCH_CUDA=13.0 TORCH_TAG=cu130 TORCH_INDEX=https://download.pytorch.org/whl/cu130 CUDA_TOOLKIT_MAJOR=13 CUDA_TOOLKIT_PACKAGE=cuda-toolkit-13-0 TORCH_REASON=assumed"
	elif [[ "$rc" != 0 ]]; then
		printf '%s\n' "$out" >&2
		return 1
	fi
	eval "$out" # TORCH_CUDA TORCH_TAG TORCH_INDEX CUDA_TOOLKIT_MAJOR CUDA_TOOLKIT_PACKAGE TORCH_REASON
	say "torch $(lock_get python.trainer.torch) from $TORCH_INDEX: $TORCH_REASON"
	state_set TORCH_CUDA "$TORCH_CUDA"
	state_set TORCH_TAG "$TORCH_TAG"
	state_set TORCH_INDEX "$TORCH_INDEX"
	state_set CUDA_TOOLKIT_MAJOR "$CUDA_TOOLKIT_MAJOR"
	state_set CUDA_TOOLKIT_PACKAGE "$CUDA_TOOLKIT_PACKAGE"
	state_set TORCH_REASON "$TORCH_REASON"
	if out="$(helper tier --vram-mib "$GPU_MIB" 2>/dev/null)"; then
		state_set TIER "$out"
	else
		state_set TIER "g24"
	fi
	say "tier for capacity.yaml: $TIER (GPU 0's VRAM)"
}

# nvcc_list: "<version> <path>" for every CUDA toolkit found, newest first.
nvcc_list() {
	local n v seen=" "
	for n in "$(command -v nvcc 2>/dev/null || true)" /usr/local/cuda/bin/nvcc /usr/local/cuda-*/bin/nvcc; do
		[[ -n "$n" && -x "$n" ]] || continue
		n="$(readlink -f "$n")"
		[[ "$seen" == *" $n "* ]] && continue
		seen+="$n "
		v="$("$n" --version 2>/dev/null | sed -n 's/.*release \([0-9][0-9.]*\),.*/\1/p' | head -n1)"
		[[ -n "$v" ]] && printf '%s %s\n' "$v" "$n"
	done | sort -rV
}

pick_nvcc() { # pick_nvcc MAJOR: the newest nvcc of that major version
	nvcc_list | awk -v m="$1" '{ split($1, v, "."); if (v[1] == m) { print $2; exit } }'
}

# free_gb DIR: free space in whole GB on DIR's file system (its nearest existing parent).
free_gb() {
	local dir=$1
	while [[ ! -e "$dir" && "$dir" != / ]]; do
		dir="$(dirname "$dir")"
	done
	df -Pk "$dir" 2>/dev/null | awk 'NR == 2 { print int($4 / 1024 / 1024) }'
}

install_cuda_toolkit() {
	local pkg=$1 distro d gb
	if ! can_admin || ! command -v apt-get >/dev/null 2>&1; then
		warn "no nvcc of CUDA $CUDA_TOOLKIT_MAJOR, and no root (or sudo) apt-get to install $pkg"
		return 1
	fi
	# The toolkit goes to the container's own disk (/usr/local/cuda-*), not the work
	# directory, and its packages are downloaded to /var/cache/apt first: a small container
	# disk would fail halfway through dpkg and leave apt half-configured.
	for d in /usr/local /var/cache/apt/archives; do
		if [[ "$DRY_RUN" == 1 ]]; then
			printf '$ df %s  # needs %s GB free\n' "$d" "$CUDA_TOOLKIT_FREE_GB"
			continue
		fi
		gb="$(free_gb "$d")"
		if [[ -n "$gb" && "$gb" -lt "$CUDA_TOOLKIT_FREE_GB" ]]; then
			warn "only $gb GB free on $d (the container's disk): $pkg needs about $CUDA_TOOLKIT_FREE_GB GB while it installs. Raise the container disk (RunPod: Container Disk 50 GB) or rent with a CUDA 'devel' template, which has nvcc already"
			return 1
		fi
	done
	if [[ "$DRY_RUN" == 1 ]] || ! apt-cache policy "$pkg" 2>/dev/null | grep -q 'Candidate: [0-9]'; then
		# NVIDIA's CUDA repository for this distribution (ubuntu2204, ubuntu2404, debian12).
		# shellcheck source=/dev/null
		distro="$(. /etc/os-release && printf '%s%s' "$ID" "${VERSION_ID//./}")"
		run curl -fsSL --retry 3 -o "$WORK/tmp/$CUDA_KEYRING_DEB" \
			"https://developer.download.nvidia.com/compute/cuda/repos/$distro/x86_64/$CUDA_KEYRING_DEB"
		admin dpkg -i "$WORK/tmp/$CUDA_KEYRING_DEB"
		admin env DEBIAN_FRONTEND=noninteractive apt-get update
	fi
	# The toolkit only: never a driver package (the host owns the driver).
	admin env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "$pkg"
	admin apt-get clean # the downloaded packages (several GB) are not needed any more
}

phase_cuda() {
	local torch_nvcc llama_nvcc v n
	say "CUDA toolkits here:"
	nvcc_list | sed 's/^/    /' || true
	torch_nvcc="$(pick_nvcc "$CUDA_TOOLKIT_MAJOR")"
	if [[ -z "$torch_nvcc" ]] && { [[ "$SKIP_CAUSAL_CONV1D" == 0 ]] || [[ -z "$(nvcc_list)" ]]; }; then
		say "no CUDA $CUDA_TOOLKIT_MAJOR toolkit: installing $CUDA_TOOLKIT_PACKAGE (a few GB, a few minutes)"
		if install_cuda_toolkit "$CUDA_TOOLKIT_PACKAGE"; then
			torch_nvcc="$(pick_nvcc "$CUDA_TOOLKIT_MAJOR")"
			if [[ "$DRY_RUN" == 1 ]]; then
				torch_nvcc="/usr/local/cuda-$(sed 's/^cuda-toolkit-//; s/-/./' <<<"$CUDA_TOOLKIT_PACKAGE")/bin/nvcc"
			fi
		else
			warn "could not install $CUDA_TOOLKIT_PACKAGE"
		fi
	fi
	# llama.cpp: CUDA 12 or newer, no newer than the driver's CUDA, 12.8+ for Blackwell.
	llama_nvcc="$torch_nvcc"
	if [[ -z "$llama_nvcc" ]]; then
		while read -r v n; do
			[[ -n "$v" ]] || continue
			version_ge "$v" 12.0 || continue
			[[ "$GPU_CUDA" == unknown ]] || version_ge "$GPU_CUDA" "${v%.*}" || continue
			if [[ "${GPU_CC%%.*}" -ge 10 ]] && ! version_ge "$v" 12.8; then
				continue
			fi
			llama_nvcc="$n"
			break
		done < <(nvcc_list)
	fi
	if [[ -z "$llama_nvcc" ]]; then
		[[ "$DRY_RUN" == 1 ]] && llama_nvcc="/usr/local/cuda/bin/nvcc"
		[[ -n "$llama_nvcc" ]] ||
			die "no usable CUDA toolkit for llama.cpp; rent with a CUDA 'devel' template (12.8+ or 13, no newer than the machine's CUDA), or run as root (or with sudo) with $CUDA_TOOLKIT_FREE_GB GB free on the container disk so $CUDA_TOOLKIT_PACKAGE can be installed"
	fi
	state_set NVCC_TORCH "$torch_nvcc"
	state_set NVCC_LLAMA "$llama_nvcc"
	if [[ "$DRY_RUN" == 0 ]]; then
		state_set NVCC_VERSION "$("$llama_nvcc" --version | sed -n 's/.*release \([0-9][0-9.]*\),.*/\1/p' | head -n1)"
	fi
	say "llama.cpp builds with $llama_nvcc; causal-conv1d: ${torch_nvcc:-no CUDA $CUDA_TOOLKIT_MAJOR toolkit (skipped)}"
}

# A fresh venv with the images' pip (the same steps as the Dockerfiles).
new_venv() {
	local venv=$1
	run rm -rf "$venv"
	run "$WORK/bin/uv" venv --seed --python "$PY312" "$venv"
	run "$venv/bin/python" -m pip install --disable-pip-version-check "pip==$(lock_get python.images.pip)"
}

phase_convert_env() {
	local venv="$WORK/venv-convert"
	new_venv "$venv"
	# llama.cpp's own converter pins (docker/llama-cpp/Dockerfile, stage converters).
	run "$venv/bin/python" -m pip install --disable-pip-version-check --only-binary=:all: \
		--index-url "$(lock_get python.images.torch_cpu_index)" "torch==$(lock_get python.convert.torch)"
	run "$venv/bin/python" -m pip install --disable-pip-version-check --only-binary=:all: \
		--no-deps --require-hashes -r "$REPO_ROOT/docker/llama-cpp/requirements-convert.txt"
	run "$venv/bin/python" -m pip check
	run "$venv/bin/python" -c "import torch, transformers, sentencepiece, safetensors, numpy, huggingface_hub; print('converters: torch', torch.__version__, 'transformers', transformers.__version__)"
	run "$venv/bin/hf" version
}

phase_trainer_env() {
	local venv="$WORK/venv-trainer"
	new_venv "$venv"
	# torch and torchvision from the PyTorch index of this driver's CUDA, then every other
	# package by hash (docker/trainer/Dockerfile, stages python and deps-unsloth).
	run "$venv/bin/python" -m pip install --disable-pip-version-check --only-binary=:all: \
		--index-url "$TORCH_INDEX" "torch==$(lock_get python.trainer.torch)" \
		"torchvision==$(lock_get python.images.torchvision)"
	run "$venv/bin/python" -m pip install --disable-pip-version-check --only-binary=:all: \
		--no-deps --require-hashes -r "$REPO_ROOT/docker/trainer/requirements-unsloth.txt"
	run "$venv/bin/python" -m pip check
	# The pinned torch, built for the CUDA asked for, sees this GPU and computes in bf16.
	run "$venv/bin/python" -I -c '
import sys, torch
want, cuda = sys.argv[1], sys.argv[2]
assert torch.__version__.split("+")[0] == want, torch.__version__
assert (torch.version.cuda or "").startswith(cuda), torch.version.cuda
assert torch.cuda.is_available(), "torch sees no GPU"
x = torch.randn(256, 256, device="cuda", dtype=torch.bfloat16)
assert torch.isfinite(x @ x).all()
print("torch", torch.__version__, "CUDA", torch.version.cuda, "on", torch.cuda.get_device_name(0),
      "cc", torch.cuda.get_device_capability(0), "kernels", torch.cuda.get_arch_list())
' "$(lock_get python.trainer.torch)" "$TORCH_CUDA"
	if [[ "$DRY_RUN" == 0 ]]; then
		if (cd "$WORK" && "$venv/bin/python" -c "import unsloth; print('unsloth', unsloth.__version__)"); then
			state_set PHASE_NOTE "unsloth imports"
		else
			warn "unsloth does not import here; the smoke tests and the bench fall back to plain PEFT"
			state_set PHASE_NOTE "unsloth does not import"
		fi
		mkdir -p "$SYSTEM"
		"$venv/bin/python" -m pip freeze >"$SYSTEM/pip-freeze-trainer.txt"
		"$WORK/venv-convert/bin/python" -m pip freeze >"$SYSTEM/pip-freeze-convert.txt" 2>/dev/null || true
	fi
	# A new environment: the fast-path packages and every measurement made with the old one
	# are redone (their phases depend on this value).
	state_set TRAINER_ENV_ID "$(date +%s)"
}

phase_fast_path() {
	local venv="$WORK/venv-trainer" cuda_home jobs conv_version
	state_set FLA_CORE ""
	state_set CAUSAL_CONV1D ""
	state_set FAST_PATH_ID "$(date +%s)" # the measurements depend on this phase's result
	if [[ "$SKIP_FAST_PATH" == 1 ]]; then
		# installed by an earlier run with other options: gone, so the torch path is measured
		run "$venv/bin/python" -m pip uninstall -y fla-core causal-conv1d || true
		state_set FAST_PATH_NOTE "not installed (--skip-fast-path): every run uses the torch fallback"
		return 0
	fi
	# Optional: if fla-core does not install or import, the run goes on with the torch path
	# (the bench records which path every run used).
	if ! run "$venv/bin/python" -m pip install --disable-pip-version-check --only-binary=:all: \
		--no-deps --require-hashes -r "$REPO_ROOT/infra/rental/requirements-fastpath.txt" ||
		! run "$venv/bin/python" -m pip check ||
		! run "$venv/bin/python" -c "from fla.ops.gated_delta_rule import chunk_gated_delta_rule; import importlib.metadata as m; print('fla-core', m.version('fla-core'))"; then
		warn "fla-core did not install or import; removing it: every run uses the torch path"
		run "$venv/bin/python" -m pip uninstall -y fla-core ninja || true
		state_set FAST_PATH_NOTE "fla-core did not install or import (see logs/fast-path.log)"
		return 0
	fi
	state_set FLA_CORE "$(grep -o 'fla-core==[0-9.]*' "$REPO_ROOT/infra/rental/requirements-fastpath.txt" | cut -d= -f3)"
	conv_version="$(grep -o 'causal-conv1d==[0-9.]*' "$REPO_ROOT/infra/rental/requirements-causal-conv1d.txt" | cut -d= -f3)"
	if [[ "$SKIP_CAUSAL_CONV1D" == 1 ]]; then
		run "$venv/bin/python" -m pip uninstall -y causal-conv1d || true
		state_set FAST_PATH_NOTE "causal-conv1d not installed (--skip-causal-conv1d)"
	elif [[ "$DRY_RUN" == 0 ]] && "$venv/bin/python" -c "
import importlib.metadata as m, sys
from causal_conv1d import causal_conv1d_fn
sys.exit(0 if m.version('causal-conv1d') == sys.argv[1] else 1)" "$conv_version" 2>/dev/null; then
		say "causal-conv1d $conv_version is built and imports already (this environment); not rebuilt"
		state_set CAUSAL_CONV1D "$conv_version"
		state_set FAST_PATH_NOTE "fla-core and causal-conv1d installed"
	elif [[ -z "${NVCC_TORCH:-}" ]]; then
		warn "no CUDA $CUDA_TOOLKIT_MAJOR nvcc to build causal-conv1d: the convolution stays on torch"
		state_set FAST_PATH_NOTE "causal-conv1d not built: no CUDA $CUDA_TOOLKIT_MAJOR toolkit"
	else
		cuda_home="$(dirname "$(dirname "$NVCC_TORCH")")"
		jobs=$((BUILD_JOBS / 4))
		((jobs >= 1)) || jobs=1
		((jobs <= 8)) || jobs=8
		say "building causal-conv1d with $NVCC_TORCH ($jobs parallel jobs; 5-20 min)"
		set +e
		run env CUDA_HOME="$cuda_home" PATH="$cuda_home/bin:$venv/bin:$PATH" \
			CAUSAL_CONV1D_FORCE_BUILD=TRUE MAX_JOBS="$jobs" \
			"$venv/bin/python" -m pip install --disable-pip-version-check --no-build-isolation \
			--no-deps --require-hashes -r "$REPO_ROOT/infra/rental/requirements-causal-conv1d.txt"
		local rc=$?
		set -e
		if [[ "$rc" == 0 ]] && run "$venv/bin/python" -c "from causal_conv1d import causal_conv1d_fn; import importlib.metadata as m; print('causal-conv1d', m.version('causal-conv1d'))"; then
			state_set CAUSAL_CONV1D "$conv_version"
			state_set FAST_PATH_NOTE "fla-core and causal-conv1d installed"
		else
			warn "causal-conv1d did not build (log above); the convolution stays on torch, fla still runs"
			warn "if the log shows 'Killed' or 'out of memory', the compiler ran out of memory: run the same command with --redo fast-path --jobs 4"
			run "$venv/bin/python" -m pip uninstall -y causal-conv1d || true
			state_set FAST_PATH_NOTE "causal-conv1d did not build (see logs/fast-path.log)"
		fi
	fi
	# What transformers picks for Qwen3.5 now (the bench records what each run really used).
	run env PYTHONPATH="$REPO_ROOT" "$venv/bin/python" -c '
import transformers.models.qwen3_5.modeling_qwen3_5 as m
from trainer.fastpath import describe, implementation_of
for name in ("torch_chunk_gated_delta_rule", "causal_conv1d_fn"):
    print(name, "->", describe(implementation_of(getattr(m, name))))
' || warn "could not ask transformers which kernels it picks (the bench records it per run)"
}

phase_llama_cpp() {
	local src="$WORK/llama.cpp" tag commit repo arch head version stamp built=""
	tag="$(lock_get llama_cpp.tag)"
	commit="$(lock_get llama_cpp.commit)"
	repo="$(lock_get llama_cpp.repo)"
	head=""
	if [[ -d "$src/.git" ]]; then
		head="$(git -C "$src" rev-parse HEAD 2>/dev/null || true)"
	fi
	if [[ "$DRY_RUN" == 1 || "$head" != "$commit" ]]; then
		run rm -rf "$src"
		run git clone --depth 1 --branch "$tag" "$repo" "$src"
	fi
	if [[ "$DRY_RUN" == 0 ]]; then
		head="$(git -C "$src" rev-parse HEAD)"
		[[ "$head" == "$commit" ]] || die "llama.cpp $tag points at $head, the lock says $commit: refusing to build"
		say "llama.cpp $tag is commit $commit, as pinned"
	fi
	arch="${GPU_CC//./}"
	# A build directory left by another GPU, nvcc or commit is started afresh (CMake's cache
	# would keep the old compiler, and the objects the old architecture).
	stamp="commit=$commit arch=$arch nvcc=$NVCC_LLAMA"
	if [[ -f "$src/build/run-test.stamp" ]]; then
		built="$(cat "$src/build/run-test.stamp")"
	fi
	if [[ "$DRY_RUN" == 1 || ("$built" != "$stamp" && -d "$src/build") ]]; then
		run rm -rf "$src/build"
	fi
	# The CMake settings of docker/llama-cpp/Dockerfile (build-cuda), for this GPU only.
	run cmake -S "$src" -B "$src/build" -DCMAKE_BUILD_TYPE=Release \
		-DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES="$arch" -DCMAKE_CUDA_COMPILER="$NVCC_LLAMA" \
		-DGGML_NATIVE=OFF -DGGML_BACKEND_DL=ON -DGGML_CPU_ALL_VARIANTS=ON \
		-DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF \
		-DLLAMA_BUILD_UI=OFF -DLLAMA_USE_PREBUILT_UI=OFF -DLLAMA_OPENSSL=OFF \
		-DLLAMA_BUILD_NUMBER="${tag#b}" -DCMAKE_EXE_LINKER_FLAGS=-Wl,--allow-shlib-undefined
	if [[ "$DRY_RUN" == 0 ]]; then
		printf '%s\n' "$stamp" >"$src/build/run-test.stamp"
	fi
	say "building with $BUILD_JOBS parallel jobs (--jobs N changes it)"
	run cmake --build "$src/build" --config Release -j "$BUILD_JOBS" \
		--target llama-server llama-cli llama-perplexity llama-quantize llama-imatrix
	run test -e "$src/build/bin/libggml-cuda.so"
	if [[ "$DRY_RUN" == 0 ]]; then
		version="$("$src/build/bin/llama-server" --version 2>&1 | grep -m1 'commit' || true)"
		say "llama-server: $version"
		[[ "$version" =~ commit\ ([0-9a-f]+) && "$commit" == "${BASH_REMATCH[1]}"* ]] ||
			die "llama-server does not report the pinned commit: $version"
		printf '%s\n' "$version" >"$SYSTEM/llama-server-version.txt"
	fi
	state_set LLAMA_DIR "$src"
	state_set LLAMA_BIN "$src/build/bin"
	state_set LLAMA_BUILD_ID "$stamp"
}

phase_model() {
	local model=$1 args=()
	# Only the Q8_0 is served. The night responder (a CPU model) is not measured on a
	# rental: the rental's CPU is not the box's, so its numbers would not inform the choice.
	args=(fetch-model --model "$model" --lock "$LOCK" --pins "$STATE/pins.json"
		--models-dir "$WORK/models" --hf-cli "$WORK/venv-convert/bin/hf"
		--hub-python "$WORK/venv-convert/bin/python" --convert-python "$WORK/venv-convert/bin/python"
		--llama-cpp-dir "$LLAMA_DIR" --quantize "$LLAMA_BIN/llama-quantize" --quants Q8_0)
	[[ "$KEEP_F16" == 1 ]] && args+=(--keep-f16)
	[[ "$DRY_RUN" == 1 ]] && args+=(--dry-run)
	printf '$ %s\n' "$(show python -m selflearning.cli.rental "${args[@]}")"
	helper "${args[@]}"
}

brainctl_common() {
	BRAINCTL=("$WORK/venv-brainctl/bin/brainctl" --repo "$REPO_ROOT")
	RUNNER_ARGS=(--runner local --models-dir "$WORK/models"
		--python "$WORK/venv-trainer/bin/python" --convert-python "$WORK/venv-convert/bin/python"
		--llama-bin-dir "$LLAMA_BIN" --llama-cpp-dir "$LLAMA_DIR")
}

# What a measurement ran with: the environments it ran in (redone phases give new ids), so
# a measurement made with an older environment, or with other options, is redone.
environment_id() {
	printf 'trainer-env=%s fast-path=%s llama=%s' "${TRAINER_ENV_ID:-}" "${FAST_PATH_ID:-}" "${LLAMA_BUILD_ID:-}"
}

smoke_args() { # smoke_args MODEL: SMOKE_ARGS, brainctl's smoke-test arguments
	local model=$1
	brainctl_common
	SMOKE_ARGS=(smoke-test "${RUNNER_ARGS[@]}" --model "$model" --run-dir "$WORK/run"
		--workdir "$WORK/run/smoke/$model" --server-on gpu)
	[[ -z "$SMOKE_LR" ]] || SMOKE_ARGS+=(--lr "$SMOKE_LR")
}

phase_smoke() {
	local model=$1
	smoke_args "$model"
	# An earlier run's report (and its PEFT retry's) must not stand in for this one.
	run rm -rf "$WORK/run/smoke/$model" "$WORK/run/smoke/$model-peft"
	run "${BRAINCTL[@]}" "${SMOKE_ARGS[@]}"
}

# The batched comparison (several rows per micro-batch, no gradient checkpointing): by
# default on GPUs with 80 GB or more, where option B would train.
compare_batch_rows() {
	if [[ -n "$COMPARE_BATCH" ]]; then
		printf '%s' "$COMPARE_BATCH"
	elif [[ "${GPU_MIB:-0}" =~ ^[0-9]+$ && "${GPU_MIB:-0}" -ge "$BATCH_GPU_MIB" ]]; then
		printf '4'
	else
		printf '0'
	fi
}

bench_args() { # bench_args MODEL: BENCH_ARGS, brainctl's bench arguments
	local model=$1 rows
	brainctl_common
	rows="$(compare_batch_rows)"
	BENCH_ARGS=(bench "${RUNNER_ARGS[@]}" --models "$model" --run-dir "$WORK/run/bench-$model"
		--out "$WORK/capacity/$model.yaml" --tier "$TIER" --seqs "$SEQS"
		--max-step-s "$MAX_STEP_S" --night none --night-estimate)
	[[ "$SKIP_PEFT_COMPARE" == 1 ]] || BENCH_ARGS+=(--compare-backends)
	[[ "$SKIP_TORCH_COMPARE" == 1 || "$SKIP_FAST_PATH" == 1 ]] || BENCH_ARGS+=(--compare-linear-attn)
	[[ "$rows" == 0 ]] || BENCH_ARGS+=(--compare-batch "$rows")
	if [[ "$SKIP_GATE" == 1 ]]; then
		BENCH_ARGS+=(--gate-slots none)
	else
		BENCH_ARGS+=(--gate-slots "4,16")
	fi
}

phase_bench() {
	local model=$1
	bench_args "$model"
	# An earlier run's file must not stand in for this one if this one fails.
	run rm -rf "$WORK/run/bench-$model" "$WORK/capacity/$model.yaml" \
		"$WORK/capacity/$model.yaml.unvalidated.json"
	run mkdir -p "$WORK/capacity"
	run "${BRAINCTL[@]}" "${BENCH_ARGS[@]}"
}

phase_pack() {
	local name models
	if [[ -z "${RESULTS_NAME:-}" ]]; then
		name="$(helper results-name --provider "${PROVIDER:-unknown}" --gpu "${GPU_NAME:-gpu}")" ||
			name="results-$(date -u +%Y%m%dt%H%M%Sz)"
		state_set RESULTS_NAME "$name"
	fi
	models="$(
		IFS=,
		echo "${MODELS[*]}"
	)"
	local args=(pack --work "$WORK" --results-root "$WORK/results" --name "$RESULTS_NAME"
		--repo "$REPO_ROOT" --models "$models" --pins "$STATE/pins.json")
	printf '$ %s\n' "$(show python -m selflearning.cli.rental "${args[@]}")"
	if [[ "$DRY_RUN" == 0 ]]; then
		helper "${args[@]}"
	fi
}

# ---------------------------------------------------------------------------------------
# Main

ask() { # ask VAR PROMPT: read a value from the terminal unless --yes
	local var=$1 prompt=$2 value=""
	if [[ "$ASSUME_YES" == 0 && -t 0 && "$DRY_RUN" == 0 ]]; then
		read -r -p "$prompt" value || true
	fi
	printf -v "$var" '%s' "$value"
}

setup_environment() {
	machine_limits
	BUILD_JOBS="$JOBS"
	if [[ -z "$BUILD_JOBS" ]]; then
		# From what the container may use (its cgroup limits, not the host's numbers): a CUDA
		# compile job can take about 3 GB; never more than MAX_DEFAULT_JOBS, in case a limit
		# is set where this script cannot see it. --jobs overrides it.
		BUILD_JOBS=$((EFF_RAM_KB / 1024 / 1024 / 3))
		((BUILD_JOBS <= EFF_CPUS)) || BUILD_JOBS=$EFF_CPUS
		((BUILD_JOBS <= MAX_DEFAULT_JOBS)) || BUILD_JOBS=$MAX_DEFAULT_JOBS
		((BUILD_JOBS >= 1)) || BUILD_JOBS=1
	fi
	# Everything under the work directory: caches, temporary files, Python installs.
	export UV_CACHE_DIR="$WORK/cache/uv" UV_PYTHON_INSTALL_DIR="$WORK/cache/python"
	export UV_PYTHON_PREFERENCE=only-managed UV_NO_PROGRESS=1
	export PIP_CACHE_DIR="$WORK/cache/pip"
	if [[ "$DRY_RUN" == 0 ]]; then
		export TMPDIR="$WORK/tmp" # big wheels and the causal-conv1d build, on the big disk
	fi
	export HF_HOME="$WORK/cache/hf" XDG_CACHE_HOME="$WORK/cache/xdg"
	export TRITON_CACHE_DIR="$WORK/cache/triton" TORCHINDUCTOR_CACHE_DIR="$WORK/cache/torchinductor"
	export UNSLOTH_COMPILE_LOCATION="$WORK/cache/unsloth_compiled_cache"
	# As the trainer image sets them; the trainer and the bench set the offline ones too.
	export HF_HUB_DISABLE_TELEMETRY=1 DO_NOT_TRACK=1 UNSLOTH_DISABLE_STATISTICS=1
	export UNSLOTH_DISABLE_CPU_FALLBACK=1 TOKENIZERS_PARALLELISM=false
	export PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
	export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0 # nvidia-smi's GPU 0
	export PATH="$WORK/bin:$PATH"
}

finish() {
	local code=$1
	if [[ "$DRY_RUN" == 1 ]]; then
		say "dry run finished: nothing was installed, downloaded or written"
		exit "$code"
	fi
	if [[ -n "${RESULTS_NAME:-}" && -f "$WORK/results/$RESULTS_NAME.tar.gz" ]]; then
		local tarball="$WORK/results/$RESULTS_NAME.tar.gz"
		echo
		sed 's/^/    /' "$WORK/results/$RESULTS_NAME/summary.md" || true
		echo
		say "results: $tarball ($(du -h "$tarball" | cut -f1))"
		cat <<EOF

Download it from your laptop (use this machine's SSH address and port):
    scp -P <port> $(id -un)@<address>:$tarball .
  RunPod: the IP and port of "SSH over exposed TCP" on the Connect tab (the basic
          ssh.runpod.io proxy cannot copy files); or runpodctl send $tarball
  Vast.ai: the address and port from the instance's Connect button
  Lambda: the instance's IP address; the port is 22, so -P <port> can be left out
Then put it under docs/results/rental/ in the repo (docs/TEST-RENTAL.md, step 7), or paste
the summary above. And stop or delete this instance: it costs money every hour it runs.
EOF
	fi
	if [[ "$code" == 0 && "$PACK_ONLY" == 1 ]]; then
		say "== DONE: packed what this work directory holds =="
	elif [[ "$code" == 0 ]]; then
		say "== DONE: every phase passed =="
	elif [[ "$code" == 3 ]]; then
		say "== DONE with failures: ${FAILURES[*]} (the results are packed; send them anyway) =="
	fi
	exit "$code"
}

# phase_options NAME: what a finished phase must have run with to be skipped (run_phase).
phase_options() {
	case "$1" in
		torch) printf 'driver=%s cc=%s' "${GPU_DRIVER:-}" "${GPU_CC:-}" ;;
		trainer-env) printf 'torch=%s' "${TORCH_TAG:-}" ;;
		fast-path)
			printf 'skip=%s skip-causal-conv1d=%s trainer-env=%s nvcc=%s' "$SKIP_FAST_PATH" \
				"$SKIP_CAUSAL_CONV1D" "${TRAINER_ENV_ID:-}" "${NVCC_TORCH:-}"
			;;
		llama-cpp) printf 'cc=%s nvcc=%s' "${GPU_CC:-}" "${NVCC_LLAMA:-}" ;;
		models:*) printf 'quants=Q8_0 keep-f16=%s' "$KEEP_F16" ;;
		smoke:*)
			smoke_args "${1#*:}"
			printf '%s %s' "$(show "${SMOKE_ARGS[@]}")" "$(environment_id)"
			;;
		bench:*)
			bench_args "${1#*:}"
			printf '%s %s' "$(show "${BENCH_ARGS[@]}")" "$(environment_id)"
			;;
		*) ;;
	esac
}

main() {
	local m failed_any=0
	setup_environment
	if [[ "$DRY_RUN" == 0 ]]; then
		mkdir -p "$WORK" "$STATE" "$LOGS" "$SYSTEM" "$WORK/tmp" "$WORK/bin"
		if command -v flock >/dev/null 2>&1; then
			exec 9>"$STATE/run-test.lock"
			flock -n 9 || die "another run-test.sh is running with this work directory"
		else
			warn "flock is missing: nothing stops a second run-test.sh in the same work directory"
		fi
	fi
	state_load # overwrites PROVIDER and PRICE with the earlier run's: this run's values win
	[[ -n "${STARTED_AT:-}" ]] || state_set STARTED_AT "$(date +%s)"
	state_set PROVIDER "$RUN_PROVIDER"
	state_set PRICE "$RUN_PRICE"
	state_set OPTIONS "$ORIGINAL_ARGS"
	say "SelfLearning test rental: provider $PROVIDER, \$${PRICE:-?}/h; work directory $WORK"
	say "models: ${MODELS[*]}; sequence lengths $SEQS; build jobs $BUILD_JOBS"

	if [[ "$PACK_ONLY" == 0 ]]; then
		# Setup: each phase needs the one before it.
		local spec name what fn
		for spec in \
			"preflight|the GPU, driver, disk, RAM, internet and tools|phase_preflight" \
			"tools|build tools, uv $UV_VERSION, Python 3.12, brainctl|phase_tools" \
			"torch|which PyTorch CUDA build this driver runs|phase_torch" \
			"cuda|CUDA toolkits for llama.cpp and causal-conv1d|phase_cuda" \
			"convert-env|llama.cpp's converter environment (pinned, by hash)|phase_convert_env" \
			"trainer-env|the trainer environment (torch, Unsloth, PEFT; pinned, by hash)|phase_trainer_env" \
			"fast-path|fla-core and causal-conv1d (Qwen3.5's fast linear attention)|phase_fast_path" \
			"llama-cpp|the pinned llama.cpp with CUDA for this GPU|phase_llama_cpp"; do
			IFS='|' read -r name what fn <<<"$spec"
			# Checked on every run: the disk may have filled up, and a restarted container
			# may have lost what apt installed (build tools, a CUDA toolkit); both are quick
			# when nothing is missing.
			if [[ "$name" == preflight || "$name" == tools || "$name" == cuda ]]; then
				REDO+=("$name")
			fi
			PHASE_OPTIONS="$(phase_options "$name")"
			run_phase "$name" "$what" "" "$fn"
			if [[ "$PHASE_RC" == 4 ]]; then
				exit 4
			elif [[ "$PHASE_RC" != 0 ]]; then
				SETUP_FAILED=1
				FAILURES+=("$name")
				if [[ "$name" == llama-cpp ]]; then
					warn "if the log shows 'Killed' or 'out of memory', the build ran out of memory: run the same command with --jobs 4 (it was $BUILD_JOBS)"
				fi
				break
			fi
		done
		if [[ "$SETUP_FAILED" == 0 ]]; then
			for m in "${MODELS[@]}"; do
				PHASE_OPTIONS="$(phase_options "models:$m")"
				run_phase "models:$m" "download $m, check it, GGUF f16 and Q8_0" "" phase_model "$m"
				[[ "$PHASE_RC" == 0 ]] || FAILURES+=("models:$m")
			done
			if [[ "$SKIP_SMOKE" == 0 ]]; then
				for m in "${MODELS[@]}"; do
					[[ " ${FAILURES[*]} " == *" models:$m "* ]] && continue
					PHASE_OPTIONS="$(phase_options "smoke:$m")"
					run_phase "smoke:$m" "LoRA smoke test of $m" tee phase_smoke "$m"
					[[ "$PHASE_RC" == 0 ]] || FAILURES+=("smoke:$m")
				done
			fi
			if [[ "$SKIP_BENCH" == 0 ]]; then
				for m in "${MODELS[@]}"; do
					[[ " ${FAILURES[*]} " == *" models:$m "* ]] && continue
					PHASE_OPTIONS="$(phase_options "bench:$m")"
					run_phase "bench:$m" "capacity bench of $m" tee phase_bench "$m"
					[[ "$PHASE_RC" == 0 ]] || FAILURES+=("bench:$m")
				done
			fi
		fi
	fi

	if [[ -x "$WORK/venv-brainctl/bin/python" || "$DRY_RUN" == 1 ]]; then
		REDO+=(pack)
		run_phase pack "the results tarball" "" phase_pack
		[[ "$PHASE_RC" == 0 ]] || failed_any=1
	else
		warn "nothing to pack yet: brainctl's environment does not exist (the logs are in $LOGS)"
	fi
	if [[ "$SETUP_FAILED" == 1 ]]; then
		fail "setup failed in ${FAILURES[*]}; fix what the log says and run the same command again (finished phases are skipped)"
		finish 1
	fi
	if [[ ${#FAILURES[@]} -gt 0 || "$failed_any" == 1 ]]; then
		finish 3
	fi
	finish 0
}

# confirm_detached: a run outside tmux or screen stops when the SSH connection drops (the
# step that was running then starts over on the next run). Ask first, unless --yes.
confirm_detached() {
	local answer=""
	if [[ -n "${TMUX:-}" || -n "${STY:-}" ]]; then
		return 0
	fi
	warn "this shell is not inside tmux or screen: if the SSH connection drops, the test stops with it (a rerun carries on, but the step that was running starts over)"
	warn "better: start tmux (tmux new -s test; on Vast.ai every SSH login is in tmux already) and run it there, or add --background"
	if [[ "$ASSUME_YES" == 1 || ! -t 0 ]]; then
		return 0
	fi
	read -r -p "Run it in this shell anyway? [y/N] " answer || true
	if [[ ! "$answer" =~ ^[Yy] ]]; then
		say "not started"
		exit 2
	fi
}

# start_background: --background. The run goes on in a new session that ignores hangups,
# its output in the log; this shell follows the log until the run ends (Ctrl-C stops only
# the following). Exits with the run's status.
start_background() {
	local log="$LOGS/run-test.log" pid size rc=0 args=("${ORIGINAL_ARGV[@]}" --yes --provider "$PROVIDER")
	if ! command -v setsid >/dev/null 2>&1 || ! command -v nohup >/dev/null 2>&1; then
		die "--background needs setsid and nohup; use tmux instead (docs/TEST-RENTAL.md, step 5)"
	fi
	[[ -z "$PRICE" ]] || args+=(--price "$PRICE")
	mkdir -p "$LOGS"
	size="$(stat -c %s "$log" 2>/dev/null || echo 0)"
	RUN_TEST_CHILD=1 setsid nohup bash "$SCRIPT_PATH" "${args[@]}" </dev/null >>"$log" 2>&1 &
	pid=$!
	say "running in the background as process $pid: it goes on if this SSH connection drops"
	say "following $log (Ctrl-C stops following, not the test; follow it again with: tail -f $log)"
	trap 'echo; say "stopped following; the test goes on (process $pid): tail -f $log"; exit 0' INT
	tail -c "+$((size + 1))" -f --pid="$pid" "$log" || true
	trap - INT
	wait "$pid" || rc=$?
	exit "$rc"
}

# Tests source the script to call its functions (tests/unit/test_run_test_script.py).
if [[ "${RUN_TEST_SOURCE_ONLY:-0}" == 1 ]]; then
	return 0 2>/dev/null || exit 0
fi

# The work directory must belong to this machine (--new-machine moves another one's run
# aside first); then provider and price: the flags, else what an earlier run recorded,
# else ask.
state_load
check_machine
PROVIDER="$(sanitize "${PROVIDER_ARG:-${PROVIDER:-}}")"
PRICE="${PRICE_ARG:-${PRICE:-}}"
if [[ -z "$PROVIDER" ]]; then
	ask PROVIDER "Where did you rent this machine (RunPod, Vast.ai, Lambda, ...)? "
	PROVIDER="$(sanitize "$PROVIDER")"
fi
if [[ -z "$PRICE" ]]; then
	ask PRICE "What does it cost per hour, in US dollars (for example 0.74)? "
	PRICE="${PRICE#\$}"
fi
PROVIDER="${PROVIDER:-unknown}"
if [[ -n "$PRICE" && ! "$PRICE" =~ ^[0-9]+([.][0-9]+)?$ ]]; then
	warn "price '$PRICE' is not a number; it is recorded as unknown"
	PRICE=""
fi
RUN_PROVIDER="$PROVIDER" RUN_PRICE="$PRICE"

if [[ "$DRY_RUN" == 1 ]]; then
	main
fi
if [[ "${RUN_TEST_CHILD:-0}" == 1 ]]; then
	main # started by --background: this process's output is the log already
fi
if [[ "$BACKGROUND" == 1 ]]; then
	start_background
fi
if [[ "$PACK_ONLY" == 0 ]]; then
	confirm_detached
fi
mkdir -p "$LOGS"
main 2>&1 | tee -a "$LOGS/run-test.log"
exit "${PIPESTATUS[0]}"
