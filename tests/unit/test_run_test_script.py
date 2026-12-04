"""infra/rental/run-test.sh without a GPU: syntax, shellcheck, the arguments, the dry run on
several GPUs and drivers, and the phase and state machinery (the script sourced with
RUN_TEST_SOURCE_ONLY=1)."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "infra" / "rental" / "run-test.sh"
H200 = "NVIDIA H200;143771;9.0;580.95.05;13.0"
ADA_R570 = "NVIDIA RTX 6000 Ada Generation;49140;8.9;570.172.08;12.8"


def _run(*args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    full = dict(os.environ)
    full.update(env or {})
    return subprocess.run(
        ["bash", str(SCRIPT), *args], capture_output=True, text=True, check=False, env=full,
        timeout=120,
    )  # fmt: skip


def _dry(tmp_path: Path, gpu: str, *extra: str) -> tuple[subprocess.CompletedProcess[str], str]:
    work = tmp_path / "work"
    proc = _run(
        "--dry-run", "--yes", "--provider", "RunPod", "--price", "0.74", "--workdir", str(work),
        "--fake-gpu", gpu, *extra,
    )  # fmt: skip
    assert not work.exists(), "a dry run must not create the work directory"
    # printf %q escapes commas; compare the plain text
    return proc, (proc.stdout + proc.stderr).replace("\\,", ",")


def test_syntax() -> None:
    subprocess.run(["bash", "-n", str(SCRIPT)], check=True)


def test_shellcheck() -> None:
    if shutil.which("shellcheck") is None:
        pytest.skip("shellcheck is not installed")
    proc = subprocess.run(
        ["shellcheck", "-x", str(SCRIPT)], capture_output=True, text=True, check=False,
        cwd=SCRIPT.parent,
    )  # fmt: skip
    assert proc.returncode == 0, proc.stdout


def test_help_lists_the_phases_and_options() -> None:
    proc = _run("--help")
    assert proc.returncode == 0
    for word in ("--provider", "--price", "--only", "--dry-run", "--redo", "--skip-torch-compare",
                 "--compare-batch", "--background", "--new-machine", "--jobs"):  # fmt: skip
        assert word in proc.stdout
    assert "models:<model> smoke:<model> bench:<model> pack" in proc.stdout


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["--nope"], "unknown argument: --nope"),
        (["--only", "qwen3.5-1b"], "unknown model qwen3.5-1b"),
        (["--seqs", "4096,8192"], "must include 1024 and 2048"),
        (["--seqs", "1024;2048"], "--seqs wants a list"),
        (["--price", "cheap"], "--price wants a number"),
        (["--fake-gpu", H200], "--fake-gpu works only with --dry-run"),
        (["--redo", "everything"], "unknown phase everything"),
        (["--workdir", "relative/dir"], "--workdir must be an absolute path"),
        (["--jobs", "0"], "--jobs wants a positive number"),
        (["--provider"], "--provider needs a value"),
        (["--compare-batch", "3"], "--compare-batch wants 0, 1, 2, 4, 8 or 16"),
        (["--background", "--dry-run"], "--background is for a real run"),
        (["--background", "--pack-only"], "--background is for a real run"),
        (["--new-machine", "--pack-only"], "run them one after the other"),
    ],
)
def test_bad_arguments_exit_2(args: list[str], message: str) -> None:
    proc = _run(*args)
    assert proc.returncode == 2
    assert message in proc.stderr


def test_dry_run_on_an_h200_with_driver_580(tmp_path: Path) -> None:
    proc, out = _dry(tmp_path, H200)
    assert proc.returncode == 0, out
    assert "torch 2.14.1 from https://download.pytorch.org/whl/cu130" in out
    assert (
        "--index-url https://download.pytorch.org/whl/cu130 torch==2.14.1 torchvision==0.29.1"
        in out
    )
    assert "-r " + str(REPO / "docker" / "trainer" / "requirements-unsloth.txt") in out
    assert "requirements-fastpath.txt" in out
    assert "CAUSAL_CONV1D_FORCE_BUILD=TRUE" in out
    assert "git clone --depth 1 --branch b12973 https://github.com/ggml-org/llama.cpp" in out
    assert "-DCMAKE_CUDA_ARCHITECTURES=90" in out
    assert "-DLLAMA_BUILD_NUMBER=12973" in out
    for model in ("qwen3.5-2b", "qwen3.5-4b", "qwen3.5-9b"):
        assert f"== models:{model}" in out
        assert f"== smoke:{model}" in out
        assert f"== bench:{model}" in out
    assert "hf download Qwen/Qwen3.5-9B" in out
    assert "--quants Q8_0" in out
    assert "Q4_K_M" not in out  # no night responder on a rental: its CPU is not the box's
    bench_9b = next(
        line for line in out.splitlines() if "bench" in line and "--models qwen3.5-9b" in line
    )
    assert "--seqs 1024,2048,4096,8192" in bench_9b
    assert "--compare-backends" in bench_9b
    assert "--compare-linear-attn" in bench_9b
    assert "--compare-batch 4" in bench_9b  # 141 GB: what option B's training could use
    assert "--gate-slots 4,16" in bench_9b
    assert "--night none" in bench_9b
    assert "--night-estimate" in bench_9b
    assert "--tier g24" in bench_9b
    assert out.count("--night none") == 3  # every model
    # stale results of an earlier run cannot stand in for this one's
    assert (
        f"rm -rf {tmp_path}/work/run/smoke/qwen3.5-9b {tmp_path}/work/run/smoke/qwen3.5-9b-peft"
        in out
    )
    assert f"{tmp_path}/work/capacity/qwen3.5-9b.yaml " in out
    # a CUDA toolkit is installed only with room for it, and its downloads are removed
    assert "df /usr/local  # needs 15 GB free" in out
    assert "apt-get clean" in out
    assert "selflearning.cli.rental pack" in out
    assert "dry run finished" in out


def test_dry_run_on_an_ada_with_an_older_driver(tmp_path: Path) -> None:
    proc, out = _dry(tmp_path, ADA_R570)
    assert proc.returncode == 0, out
    assert "torch 2.14.1 from https://download.pytorch.org/whl/cu126" in out
    assert "older than 580" in out
    assert "-DCMAKE_CUDA_ARCHITECTURES=89" in out
    assert "--compare-batch" not in out  # 48 GB: the nightly setup only, unless asked
    proc, out = _dry(tmp_path, ADA_R570, "--compare-batch", "8", "--only", "qwen3.5-9b")
    assert proc.returncode == 0, out
    assert "--compare-batch 8" in out


@pytest.mark.parametrize(
    ("gpu", "message"),
    [
        ("NVIDIA GeForce RTX 5090;32607;12.0;570.172.08;12.8", "needs driver 580 or newer"),
        ("Tesla V100-SXM2-32GB;32768;7.0;580.95.05;13.0", "needs 8.0 or newer"),
        ("NVIDIA A100;40960;8.0;470.256.02;11.4", "too old"),
    ],
)
def test_dry_run_stops_on_an_unsupported_machine(tmp_path: Path, gpu: str, message: str) -> None:
    proc, out = _dry(tmp_path, gpu)
    assert proc.returncode == 4, out
    assert "UNSUPPORTED" in out
    assert message in out


def test_dry_run_of_only_the_9b_without_the_extras(tmp_path: Path) -> None:
    proc, out = _dry(
        tmp_path, H200, "--only", "qwen3.5-9b", "--skip-smoke", "--skip-gate",
        "--skip-torch-compare", "--skip-peft-compare",
    )  # fmt: skip
    assert proc.returncode == 0, out
    assert "== models:qwen3.5-2b" not in out
    assert "== smoke:" not in out
    bench = next(line for line in out.splitlines() if "--models qwen3.5-9b" in line)
    assert "--gate-slots none" in bench
    assert "--night none" in bench  # no 2B, so no night responder
    assert "--compare-backends" not in bench
    assert "--compare-linear-attn" not in bench
    assert "needs about 150 GB" in out


def test_dry_run_of_the_2b_needs_less_disk(tmp_path: Path) -> None:
    proc, out = _dry(tmp_path, H200, "--only", "qwen3.5-2b", "--skip-fast-path")
    assert proc.returncode == 0, out
    assert "needs about 80 GB" in out
    assert "requirements-fastpath.txt" not in out
    assert "--compare-linear-attn" not in out  # nothing fast to compare with
    assert "--night none" in out
    # installed by an earlier run with other options: removed, so the torch path is measured
    assert "pip uninstall -y fla-core causal-conv1d" in out


# --------------------------------------------------------------------------- sourced


def _source(work: Path, body: str, *args: str) -> subprocess.CompletedProcess[str]:
    script = (
        "set -euo pipefail\n"
        f'RUN_TEST_SOURCE_ONLY=1 source "{SCRIPT}" --workdir "{work}" "$@"\n'
        'mkdir -p "$LOGS" "$STATE"\n' + body
    )
    return subprocess.run(
        ["bash", "-c", script, "_", *args], capture_output=True, text=True, check=False, timeout=60
    )


def test_phases_record_skip_and_redo(tmp_path: Path) -> None:
    proc = _source(
        tmp_path / "w",
        """
ok() { echo "ran $1"; state_set PHASE_NOTE "note $1"; state_set FROM_PHASE "$1"; }
bad() { echo before; false; echo "after: errexit is off"; }
run_phase one "first" "" ok a; echo "rc=$PHASE_RC from=$FROM_PHASE"
run_phase two "second" "" bad; echo "rc=$PHASE_RC"
run_phase one "again" "" ok b; echo "rc=$PHASE_RC from=$FROM_PHASE"
REDO=(one); run_phase one "redo" "" ok c; echo "rc=$PHASE_RC from=$FROM_PHASE"
echo "status two: $(phase_status two)"
""",
    )
    assert proc.returncode == 0, proc.stderr
    out = proc.stdout
    assert "rc=0 from=a" in out  # a value set inside the phase's subshell comes back
    assert "rc=1" in out
    assert "done before; skipped" in out
    assert "rc=0 from=c" in out
    assert "status two: failed" in out
    log = (tmp_path / "w" / "logs" / "two.log").read_text(encoding="utf-8")
    assert "before" in log
    assert "after: errexit is off" not in log


def test_state_survives_odd_values(tmp_path: Path) -> None:
    proc = _source(
        tmp_path / "w",
        """
state_set GPU_NAME "NVIDIA RTX 6000 Ada Generation"
state_set OPTIONS "--provider 'Vast.ai' --price 0.74 \\$HOME;"
unset GPU_NAME OPTIONS
state_load
echo "[$GPU_NAME] [$OPTIONS]"
""",
    )
    assert proc.returncode == 0, proc.stderr
    expected = "[NVIDIA RTX 6000 Ada Generation] [--provider 'Vast.ai' --price 0.74 $HOME;]"
    assert expected in proc.stdout


def test_small_helpers(tmp_path: Path) -> None:
    proc = _source(
        tmp_path / "w",
        """
version_ge 580.95.05 580 && echo "ge1"
version_ge 575.57.08 580 || echo "lt1"
version_ge 12.8 12.6 && echo "ge2"
echo "[$(sanitize 'Vast.ai "best" $(id)')]"
REDO=(smoke); redo_requested smoke:qwen3.5-2b && echo "redo-match"
redo_requested bench:qwen3.5-2b || echo "redo-no"
""",
    )
    assert proc.returncode == 0, proc.stderr
    for word in ("ge1", "lt1", "ge2", "[Vast.ai best id]", "redo-match", "redo-no"):
        assert word in proc.stdout


def test_nvcc_discovery(tmp_path: Path) -> None:
    fake = tmp_path / "cuda-12.8" / "bin"
    fake.mkdir(parents=True)
    nvcc = fake / "nvcc"
    nvcc.write_text(
        "#!/bin/sh\necho 'Cuda compilation tools, release 12.8, V12.8.93'\n", encoding="utf-8"
    )
    nvcc.chmod(0o755)
    proc = _source(
        tmp_path / "w",
        f"""
PATH="{fake}:$PATH"
nvcc_list
echo "12: $(pick_nvcc 12)"
echo "13: [$(pick_nvcc 13)]"
""",
    )
    assert proc.returncode == 0, proc.stderr
    assert f"12.8 {nvcc}" in proc.stdout
    assert f"12: {nvcc}" in proc.stdout
    assert "13: []" in proc.stdout


# --------------------------------------------------------------------------- the machine


def _limits(tmp_path: Path, files: dict[str, str], nproc: int, mem_kb: int) -> dict[str, str]:
    """machine_limits and setup_environment's build jobs against a fake cgroup tree, nproc
    and /proc/meminfo."""
    root = tmp_path / "cgroup"
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text + "\n", encoding="utf-8")
    root.mkdir(exist_ok=True)
    shim = tmp_path / "bin"
    shim.mkdir(exist_ok=True)
    (shim / "nproc").write_text(f"#!/bin/sh\necho {nproc}\n", encoding="utf-8")
    (shim / "nproc").chmod(0o755)
    meminfo = tmp_path / "meminfo"
    meminfo.write_text(f"MemTotal:       {mem_kb} kB\nMemFree:        1 kB\n", encoding="utf-8")
    proc = _source(
        tmp_path / "w",
        f"""
PATH="{shim}:$PATH" CGROUP_ROOT="{root}" PROC_MEMINFO="{meminfo}"
export PATH CGROUP_ROOT PROC_MEMINFO
setup_environment
echo "host_cpus=$HOST_CPUS host_kb=$HOST_RAM_KB cg_cpus=$CG_CPUS cg_kb=$CG_MEM_KB"
echo "cpus=$EFF_CPUS kb=$EFF_RAM_KB jobs=$BUILD_JOBS"
""",
    )
    assert proc.returncode == 0, proc.stderr
    values = {}
    for word in proc.stdout.split():
        key, _, value = word.partition("=")
        values[key] = value
    return values


GIB_KB = 1024 * 1024


def test_a_container_s_cgroup_v2_limits_win_over_the_host_s_numbers(tmp_path: Path) -> None:
    # 16 CPUs and 50 GiB for the pod, on a 128-thread host with 1 TB
    files = {"cgroup.controllers": "cpu memory", "cpu.max": "1600000 100000",
             "memory.max": str(50 * 1024**3)}  # fmt: skip
    v = _limits(tmp_path, files, nproc=128, mem_kb=1024 * GIB_KB)
    assert (v["host_cpus"], v["cg_cpus"], v["cpus"]) == ("128", "16", "16")
    assert (v["cg_kb"], v["kb"]) == (str(50 * GIB_KB), str(50 * GIB_KB))
    assert v["jobs"] == "16"  # min(16 CPUs, 50 GiB / 3 GB a job), never the host's 128


def test_build_jobs_follow_the_container_s_memory(tmp_path: Path) -> None:
    files = {"cgroup.controllers": "", "cpu.max": "max 100000", "memory.max": str(24 * 1024**3)}
    v = _limits(tmp_path, files, nproc=64, mem_kb=512 * GIB_KB)
    assert v["cg_cpus"] == ""  # "max": no CPU limit
    assert v["cpus"] == "64"
    assert v["jobs"] == "8"  # 24 GiB / 3


def test_no_cgroup_limit_still_caps_the_default_jobs(tmp_path: Path) -> None:
    v = _limits(tmp_path, {"cgroup.controllers": "", "cpu.max": "max 100000",
                           "memory.max": "max"}, nproc=128, mem_kb=1024 * GIB_KB)  # fmt: skip
    assert (v["cg_cpus"], v["cg_kb"]) == ("", "")
    assert v["kb"] == str(1024 * GIB_KB)
    assert v["jobs"] == "16"  # the cap, in case a limit is set where the script cannot see it


def test_cgroup_v1_limits(tmp_path: Path) -> None:
    v = _limits(tmp_path, {"cpu,cpuacct/cpu.cfs_quota_us": "300000",
                           "cpu,cpuacct/cpu.cfs_period_us": "100000",
                           "memory/memory.limit_in_bytes": str(12 * 1024**3)},
                nproc=32, mem_kb=256 * GIB_KB)  # fmt: skip
    assert (v["cg_cpus"], v["cpus"]) == ("3", "3")
    assert v["kb"] == str(12 * GIB_KB)
    assert v["jobs"] == "3"
    unlimited = _limits(tmp_path / "u", {"cpu,cpuacct/cpu.cfs_quota_us": "-1",
                                         "cpu,cpuacct/cpu.cfs_period_us": "100000",
                                         "memory/memory.limit_in_bytes": "9223372036854771712"},
                        nproc=8, mem_kb=64 * GIB_KB)  # fmt: skip
    assert (unlimited["cg_cpus"], unlimited["cg_kb"], unlimited["jobs"]) == ("", "", "8")


def test_explicit_jobs_win(tmp_path: Path) -> None:
    proc = _source(tmp_path / "w", 'setup_environment; echo "jobs=$BUILD_JOBS"', "--jobs", "4")
    assert proc.returncode == 0, proc.stderr
    assert "jobs=4" in proc.stdout


ADA_ID = "NVIDIA RTX 6000 Ada Generation|49140|8.9|580.95.05|none"


def _used_on_an_ada(work: Path) -> None:
    (work / "state").mkdir(parents=True)
    (work / "state" / "state.env").write_text(
        f"MACHINE_ID='{ADA_ID}'\n"
        "MACHINE_DESC='NVIDIA RTX 6000 Ada Generation, 49140 MiB, compute capability 8.9, "
        "driver 580.95.05'\n"
        "RESULTS_NAME=runpod-rtx-6000-ada-20261205t101502z\nPROVIDER=RunPod\nPRICE=0.74\n"
        "STARTED_AT=1796401200\n",
        encoding="utf-8",
    )
    (work / "state" / "pins.json").write_text('{"models": {}}', encoding="utf-8")
    (work / "state" / "phases.tsv").write_text("bench:qwen3.5-9b\tdone\t1\t2\t\n", "utf-8")
    for d in ("run/smoke/qwen3.5-9b", "capacity", "logs", "system", "models/hf/qwen3.5-9b"):
        (work / d).mkdir(parents=True)
    (work / "capacity" / "qwen3.5-9b.yaml").write_text("old: true\n", encoding="utf-8")


def test_a_work_directory_from_another_machine_stops(tmp_path: Path) -> None:
    work = tmp_path / "work"
    _used_on_an_ada(work)
    proc = _run("--dry-run", "--yes", "--workdir", str(work), "--fake-gpu", H200)
    out = proc.stdout + proc.stderr
    assert "WOULD STOP: this work directory" in out
    assert "then: NVIDIA RTX 6000 Ada Generation, 49140 MiB" in out
    assert "now:  NVIDIA H200, 143771 MiB" in out
    assert "--new-machine" in out
    # the same machine carries on
    same = _run("--dry-run", "--yes", "--workdir", str(work), "--fake-gpu",
                "NVIDIA RTX 6000 Ada Generation;49140;8.9;580.95.05;13.0")  # fmt: skip
    assert "WOULD STOP: this work directory" not in same.stdout + same.stderr
    # a driver change is another machine too (torch's CUDA build may differ)
    newer = _run("--dry-run", "--yes", "--workdir", str(work), "--fake-gpu",
                 "NVIDIA RTX 6000 Ada Generation;49140;8.9;590.10.01;13.1")  # fmt: skip
    assert "WOULD STOP: this work directory" in newer.stdout + newer.stderr


def test_new_machine_moves_the_old_run_aside(tmp_path: Path) -> None:
    work = tmp_path / "work"
    _used_on_an_ada(work)
    proc = _source(
        work,
        f"""
state_load
NEW_MACHINE=1 FAKE_GPU="{H200}"
check_machine
echo "provider=[${{PROVIDER:-}}] machine=[${{MACHINE_ID:-}}] name=[${{RESULTS_NAME:-}}]"
echo "started=[${{STARTED_AT:-}}] status=[$(phase_status bench:qwen3.5-9b)]"
""",
    )
    assert proc.returncode == 0, proc.stderr
    old = work / "previous" / "runpod-rtx-6000-ada-20261205t101502z"
    for d in ("state", "run", "capacity", "logs", "system"):
        assert (old / d).is_dir(), d
    assert (old / "capacity" / "qwen3.5-9b.yaml").is_file()
    assert not (work / "capacity").exists()
    assert (work / "models" / "hf" / "qwen3.5-9b").is_dir()  # the downloads stay
    assert (work / "state" / "pins.json").is_file()  # and the hashes they are checked against
    assert not (work / "state" / "state.env").exists()
    # the old run's values are gone from this shell: a new name, start time and price
    assert "provider=[] machine=[] name=[]" in proc.stdout
    assert "started=[] status=[]" in proc.stdout


def test_changed_options_run_a_finished_phase_again(tmp_path: Path) -> None:
    proc = _source(
        tmp_path / "w",
        """
ok() { echo "ran $1"; }
PHASE_OPTIONS="--seqs 1024,2048"; run_phase bench:m "bench" "" ok first
PHASE_OPTIONS="--seqs 1024,2048"; run_phase bench:m "bench" "" ok second
PHASE_OPTIONS="--seqs 1024,2048,4096"; run_phase bench:m "bench" "" ok third
echo "recorded=[$OPTS_BENCH_M]"
""",
    )
    assert proc.returncode == 0, proc.stderr
    out = proc.stdout
    assert out.count("ran ") == 0  # the phase's output goes to its log
    log = (tmp_path / "w" / "logs" / "bench-m.log").read_text(encoding="utf-8")
    assert "ran first" in log
    assert "ran second" not in log  # same options: skipped
    assert "ran third" in log
    assert "done before; skipped" in out
    assert "done before with other options or inputs; running it again" in out
    assert "then: --seqs 1024,2048" in out
    assert "recorded=[--seqs 1024,2048,4096]" in out


def test_bench_options_depend_on_the_gpu_and_the_environments(tmp_path: Path) -> None:
    proc = _source(
        tmp_path / "w",
        """
TIER=g48 LLAMA_BIN=/l/bin LLAMA_DIR=/l TRAINER_ENV_ID=1 FAST_PATH_ID=2 LLAMA_BUILD_ID=3
GPU_MIB=143771; echo "h200: $(phase_options bench:qwen3.5-9b)"
GPU_MIB=49140; echo "ada: $(phase_options bench:qwen3.5-9b)"
FAST_PATH_ID=9; echo "rebuilt: $(phase_options bench:qwen3.5-9b)"
echo "smoke: $(phase_options smoke:qwen3.5-9b)"
TORCH_TAG=cu130; echo "trainer-env: $(phase_options trainer-env)"
""",
    )
    assert proc.returncode == 0, proc.stderr
    lines = dict(line.split(": ", 1) for line in proc.stdout.splitlines() if ": " in line)
    assert "--compare-batch 4" in lines["h200"]
    assert "--compare-batch" not in lines["ada"]
    assert lines["ada"].endswith("trainer-env=1 fast-path=2 llama=3")
    assert lines["rebuilt"] != lines["ada"]  # a rebuilt fast path redoes the measurements
    assert "smoke-test" in lines["smoke"]
    assert lines["trainer-env"] == "torch=cu130"


def test_outside_tmux_it_asks_first(tmp_path: Path) -> None:
    if shutil.which("script") is None:
        pytest.skip("script (util-linux) is not installed")
    work = tmp_path / "w"
    command = f"env -u TMUX -u STY bash {SCRIPT} --workdir {work} --provider RunPod --price 0.74"
    proc = subprocess.run(
        ["script", "-qec", command, "/dev/null"], input="n\n", capture_output=True, text=True,
        check=False, timeout=60,
    )  # fmt: skip
    assert proc.returncode == 2, proc.stdout
    assert "not inside tmux or screen" in proc.stdout
    assert "Run it in this shell anyway? [y/N]" in proc.stdout
    assert "not started" in proc.stdout
    assert not (work / "state").exists()  # nothing ran


def test_a_real_run_without_a_gpu_warns_then_stops_at_preflight(tmp_path: Path) -> None:
    if shutil.which("nvidia-smi"):
        pytest.skip("this machine has a GPU")
    work = tmp_path / "w"
    env = {k: v for k, v in os.environ.items() if k not in ("TMUX", "STY")}
    proc = subprocess.run(
        ["bash", str(SCRIPT), "--yes", "--workdir", str(work), "--provider", "RunPod",
         "--price", "0.74"],
        capture_output=True, text=True, check=False, timeout=120, env=env, stdin=subprocess.DEVNULL,
    )  # fmt: skip
    out = proc.stdout + proc.stderr
    assert "not inside tmux or screen" in out  # --yes: warned, not asked
    assert proc.returncode == 4, out
    assert "nvidia-smi is missing" in out
    log = (work / "logs" / "run-test.log").read_text(encoding="utf-8")
    assert "== preflight" in log


def test_background_runs_in_its_own_session(tmp_path: Path) -> None:
    child = tmp_path / "child.sh"
    child.write_text(
        "#!/usr/bin/env bash\n"
        'echo "child args: $*"\n'
        'echo "child marker: ${RUN_TEST_CHILD:-}"\n'
        "echo \"child session: $(awk '{ print $6 }' /proc/$$/stat)\"\n"
        "sleep 1\n"
        'echo "child done"\n'
        "exit 3\n",
        encoding="utf-8",
    )
    work = tmp_path / "w"
    proc = _source(
        work,
        f"""
SCRIPT_PATH="{child}" PROVIDER=RunPod PRICE=0.74
echo "parent session: $(awk '{{ print $6 }}' /proc/$$/stat)"
start_background
""",
        "--only",
        "qwen3.5-9b",
    )
    assert proc.returncode == 3, proc.stdout + proc.stderr  # the run's own exit status
    out = proc.stdout
    assert "running in the background as process" in out
    assert (
        f"child args: --workdir {work} --only qwen3.5-9b --yes --provider RunPod --price 0.74"
        in out
    )
    assert "child marker: 1" in out
    assert "child done" in out
    parent = next(line for line in out.splitlines() if line.startswith("parent session: "))
    session = next(line for line in out.splitlines() if line.startswith("child session: "))
    assert parent.split(": ")[1] != session.split(": ")[1]  # setsid: a hangup cannot reach it
    log = (work / "logs" / "run-test.log").read_text(encoding="utf-8")
    assert "child done" in log


def _shim(directory: Path, name: str, body: str) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / name).write_text("#!/bin/sh\n" + body, encoding="utf-8")
    (directory / name).chmod(0o755)


def test_an_old_cmake_is_replaced_by_the_pinned_one(tmp_path: Path) -> None:
    shim = tmp_path / "bin"
    _shim(shim, "cmake", 'echo "cmake version 3.16.3"\n')  # Ubuntu 20.04's
    proc = _run(
        "--dry-run", "--yes", "--workdir", str(tmp_path / "work"), "--fake-gpu", H200,
        env={"PATH": f"{shim}:{os.environ['PATH']}"},
    )  # fmt: skip
    out = (proc.stdout + proc.stderr).replace("\\,", ",")
    assert proc.returncode == 0, out
    assert "cmake 3.16.3: llama.cpp's CUDA build needs 3.18 or newer" in out  # preflight
    assert "-r " + str(REPO / "infra" / "rental" / "requirements-cmake.txt") in out
    assert f"ln -sfn {tmp_path}/work/venv-cmake/bin/cmake {tmp_path}/work/bin/cmake" in out
    # a recent cmake is used as it is
    _shim(shim, "cmake", 'echo "cmake version 3.28.3"\n')
    proc = _run(
        "--dry-run", "--yes", "--workdir", str(tmp_path / "work"), "--fake-gpu", H200,
        env={"PATH": f"{shim}:{os.environ['PATH']}"},
    )  # fmt: skip
    assert "requirements-cmake.txt" not in proc.stdout


def test_the_cmake_pin_is_hashed() -> None:
    text = (REPO / "infra" / "rental" / "requirements-cmake.txt").read_text(encoding="utf-8")
    assert "cmake==3.31.10" in text
    assert text.count("--hash=sha256:") == 2  # both manylinux x86_64 wheels


def test_no_cuda_toolkit_install_without_room_for_it(tmp_path: Path) -> None:
    """A small container disk would fail halfway through dpkg: the install is refused."""
    shim = tmp_path / "bin"
    calls = tmp_path / "calls"
    _shim(shim, "df", 'echo "Filesystem 1024-blocks Used Available Capacity Mounted on"\n'
                      'echo "overlay 20971520 15728640 5242880 75% /"\n')  # 5 GB free  # fmt: skip
    for tool in ("apt-get", "apt-cache", "dpkg", "curl"):
        _shim(shim, tool, f'echo "{tool} $*" >>"{calls}"\nexit 1\n')
    _shim(shim, "id", "echo 0\n")  # root
    proc = _source(
        tmp_path / "w",
        f"""
PATH="{shim}:$PATH" CUDA_TOOLKIT_MAJOR=13
mkdir -p "$WORK/tmp"
if install_cuda_toolkit cuda-toolkit-13-0; then echo "installed"; else echo "refused"; fi
""",
    )
    assert proc.returncode == 0, proc.stderr
    assert "refused" in proc.stdout
    assert "only 5 GB free on /usr/local" in proc.stderr
    assert "Raise the container disk" in proc.stderr
    assert not calls.exists()  # apt was never touched
