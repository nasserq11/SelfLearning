"""Review fixes outside the trainer's torch code: the llama.cpp pin check of the smoke test,
the bench's GPU section (soak temperature, nvidia-smi samples) and its train commands."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from selflearning.cli import brainctl
from selflearning.cli.bench_cmd import gpu_summary
from selflearning.cli.smoke_cmd import SmokeOptions, check_pin
from trainer.gpu import Sample, parse_sample, soak_temperature
from trainer.report import pin_status

PIN = "59b716523f1ba73be12a9f0f51eb4c072b7fa523"
IMAGE_FLAGS = [
    "--trainer-image", "t:1", "--trainer-peft-image", "t:1-peft",
    "--llama-image", "l:cuda", "--llama-cpu-image", "l:cpu",
]  # fmt: skip


# --------------------------------------------------------------------------- pins


@pytest.mark.parametrize(
    ("converter", "server", "matches"),
    [
        (PIN, "59b7165", True),
        (PIN, "deadbee", False),
        ("deadbeef" * 5, "59b7165", False),
        (PIN, None, None),
        (None, "59b7165", None),
        (None, "deadbee", False),  # a known mismatch wins over an unknown
    ],
)
def test_pin_status_needs_both_commits(
    converter: str | None, server: str | None, matches: bool | None
) -> None:
    status = pin_status(PIN, converter, server)
    assert status["matches"] is matches
    assert pin_status(None, PIN, PIN)["matches"] is None  # no pin, nothing confirmed


class FakeRunner:
    kind = "local"

    def __init__(self, raw: str, commit: str | None) -> None:
        self.version = {"raw": raw, "commit": commit}
        self.lines: list[str] = []

    def llama_version(self, *, gpu: bool) -> dict[str, Any]:
        return dict(self.version)

    def out(self, line: str) -> None:
        self.lines.append(line)


def _report() -> dict[str, Any]:
    return {
        "passed": True,
        "verdict": "sentinel at scale 1.0 and not at scale 0.0",
        "phases": {"convert": {"llama_cpp_commit": PIN}, "check": {"passed": True}},
    }


def _opts() -> SmokeOptions:
    return SmokeOptions(
        name="x", base_hf=Path("/m"), base_gguf=None, workdir=Path("/w"), mounts_ro=[],
        expected_commit=PIN,
    )  # fmt: skip


def test_the_serving_binary_must_be_the_pin() -> None:
    runner = FakeRunner("version: 1 (build 1, commit 59b7165)", "59b7165")
    report = _report()
    check_pin(runner, _opts(), report)  # type: ignore[arg-type]
    assert report["llama_cpp_matches_pin"] is True
    assert report["passed"] is True
    assert report["llama_cpp"]["server_version"].startswith("version: 1")

    runner = FakeRunner("version: 2 (build 2, commit deadbee)", "deadbee")
    report = _report()
    check_pin(runner, _opts(), report)  # type: ignore[arg-type]
    assert report["llama_cpp_matches_pin"] is False
    assert report["passed"] is False
    assert "llama-server at deadbee" in report["verdict"]
    assert any(line.startswith("ERROR:") for line in runner.lines)


def test_an_unreadable_server_commit_is_a_loud_warning() -> None:
    runner = FakeRunner("custom build", None)
    report = _report()
    check_pin(runner, _opts(), report)  # type: ignore[arg-type]
    assert report["llama_cpp_matches_pin"] is None
    assert report["passed"] is True
    assert any(line.startswith("WARNING:") for line in runner.lines)


# --------------------------------------------------------------------------- GPU samples


def test_parse_sample() -> None:
    sample = parse_sample("71, 168.52, 11340\n", 100.0)
    assert sample == Sample(unix=100.0, temp_c=71.0, power_w=168.52, memory_used_mib=11340.0)
    assert parse_sample("[N/A], 150.0, 900", 1.0) == Sample(1.0, None, 150.0, 900.0)
    assert parse_sample("71, 168.52", 1.0) is None


def test_soak_temperature_reads_the_end_of_the_window() -> None:
    # 10 minutes of samples rising from 50 to 79 degrees, plus cooler ones outside the soak
    samples = [Sample(unix=t, temp_c=50 + t / 20, power_w=170.0, memory_used_mib=9000.0)
               for t in range(601)]  # fmt: skip
    samples.append(Sample(unix=700.0, temp_c=40.0, power_w=20.0, memory_used_mib=500.0))
    soak = soak_temperature(samples, started=0.0, ended=600.0)
    assert soak["temp_c_end"] == pytest.approx(80.0)  # max of the last minute
    assert soak["temp_c_start"] == pytest.approx(51.5)  # max of the first 30 s
    assert soak["temp_c_max_before"] is None  # no samples before the soak here
    assert soak["window_s"] == 600.0
    assert soak["samples"] == 601
    empty = soak_temperature([], 0.0, 10.0)
    assert empty["temp_c_end"] is None


GPUS = [
    {
        "index": 0,
        "name": "NVIDIA GeForce RTX 4070",
        "memory_total_mib": 12282.0,
        "power_limit_w": 200.0,
        "power_default_limit_w": 200.0,
    }
]


def _capacity(soak: bool) -> dict[str, Any]:
    two = {"train": {"gpu_during_train": {"temp_c_max": 66.0, "memory_used_mib_max": 9100.0}}}
    four: dict[str, Any] = {
        "train": {"gpu_during_train": {"temp_c_max": 74.0, "memory_used_mib_max": 11200.0}}
    }
    if soak:
        four["train"]["gpu_during_train"]["soak"] = {
            "temp_c_end": 79.0,
            "temp_c_max_before": 70.0,
            "window_s": 600.0,
        }
    return {"qwen3.5-2b": two, "qwen3.5-4b": four}


def test_gpu_summary_reports_the_soak_not_a_short_run() -> None:
    entry = gpu_summary(GPUS, _capacity(soak=True), limit_applied=170)
    assert entry["power_limit_w"] == 170
    assert entry["temp_c_at_85pct_power"] == 79.0
    assert entry["temp_soak"]["window_s"] == 600.0
    assert entry["temp_c_max_short_runs"] == 70.0  # the soaked run counts up to its soak
    assert entry["memory_used_mib_max_nvidia_smi"] == 11200.0
    # no soak, or no limit applied: no steady-state claim
    assert gpu_summary(GPUS, _capacity(soak=False), 170)["temp_c_at_85pct_power"] is None
    assert gpu_summary(GPUS, _capacity(soak=True), None)["temp_c_at_85pct_power"] is None
    assert gpu_summary([], {}, None) == {"power_limit_w": None, "temp_c_at_85pct_power": None}


# --------------------------------------------------------------------------- bench commands


def _dry_bench(capsys: pytest.CaptureFixture[str], *extra: str) -> list[str]:
    code = brainctl.main(
        ["--dry-run", "bench", "--runner", "docker", *IMAGE_FLAGS, "--tier", "g12",
         "--run-dir", "/srv/selflearning/run", *extra]
    )  # fmt: skip
    assert code == 0
    return [line[2:] for line in capsys.readouterr().out.splitlines() if line.startswith("$ ")]


def test_dry_run_bench_converts_against_the_served_gguf(
    capsys: pytest.CaptureFixture[str],
) -> None:
    commands = _dry_bench(capsys)
    converts = [c for c in commands if "--phase convert" in c]
    assert len(converts) == 2
    gguf = "/srv/selflearning/models/gguf"
    assert f"--base-gguf {gguf}/qwen3.5-2b/qwen3.5-2b-Q8_0.gguf" in converts[0]
    assert f"--base-gguf {gguf}/qwen3.5-4b/qwen3.5-4b-Q8_0.gguf" in converts[1]
    assert not any("--soak-s" in c for c in commands)  # no power limit, no soak


def test_dry_run_bench_soaks_the_last_model_under_the_power_limit(
    capsys: pytest.CaptureFixture[str],
) -> None:
    commands = _dry_bench(capsys, "--apply-power-limit")
    trains = [c for c in commands if "--phase train" in c]
    assert len(trains) == 2
    assert "--soak-s" not in trains[0]
    assert "qwen3.5-4b" in trains[1]
    assert "--soak-s 600" in trains[1]
    commands = _dry_bench(capsys, "--apply-power-limit", "--soak-minutes", "0")
    assert not any("--soak-s" in c for c in commands)


def test_dry_run_bench_with_the_peft_backend(capsys: pytest.CaptureFixture[str]) -> None:
    commands = _dry_bench(capsys, "--backend", "peft")
    trains = [c for c in commands if "--phase train" in c]
    assert all(" t:1-peft bench " in c and "--backend peft" in c for c in trains)


def test_capacity_entry_keys_are_json_serialisable() -> None:
    # gpu_summary's output goes into capacity.yaml through pydantic and yaml
    json.dumps(gpu_summary(GPUS, _capacity(soak=True), 170))


# --------------------------------------------------------------------------- device memory

MIB = 2**20


class FakeCuda:
    """torch.cuda as DeviceMemory uses it: memory in use is read from a script."""

    def __init__(self, used_mib: list[int], total_mib: int, reserved_mib: int, alloc_mib: int):
        self.used = [u * MIB for u in used_mib]
        self.total, self.reserved, self.allocated = (
            total_mib * MIB,
            reserved_mib * MIB,
            alloc_mib * MIB,
        )

    def mem_get_info(self) -> tuple[int, int]:
        used = self.used.pop(0) if len(self.used) > 1 else self.used[0]
        return self.total - used, self.total

    def max_memory_reserved(self) -> int:
        return self.reserved

    def max_memory_allocated(self) -> int:
        return self.allocated


class FakeTorch:
    def __init__(self, cuda: FakeCuda) -> None:
        self.cuda = cuda


def test_device_memory_reports_what_the_card_had_in_use() -> None:
    from trainer.bench import DeviceMemory

    # 500 MiB before the load (CUDA context), then two steps sampled at 9000 and 9500 MiB
    memory = DeviceMemory(FakeTorch(FakeCuda([500, 9000, 9500], 12288, 8600, 7000)))
    memory.sample()
    memory.sample()
    report = memory.report()
    assert report["peak_vram_mib"] == 9500  # not the 7000 MiB of live tensors
    assert report["peak_allocated_mib"] == 7000
    assert report["peak_reserved_mib"] == 8600
    assert report["device_used_before_load_mib"] == 500
    assert report["memory_total_mib"] == 12288
    assert report["headroom_mib"] == 12288 - 9500
    assert report["fits"] is True
    assert "ok_reason" not in report


def test_device_memory_floor_and_the_95_percent_rule() -> None:
    from trainer.bench import DeviceMemory

    # a sample that missed the peak: the context plus the allocator's peak reserve is the
    # floor (600 + 11200 MiB), and that is above 95% of a 12 GiB card
    memory = DeviceMemory(FakeTorch(FakeCuda([600, 1000], 12288, 11200, 10000)))
    memory.sample()
    report = memory.report()
    assert report["peak_vram_mib"] == 11800
    assert report["fits"] is False
    assert "95%" in report["ok_reason"]


# --------------------------------------------------------------------------- bench fallback


class FakeDockerRunner:
    """Bench.train's view of a runner: the Unsloth train job fails, the PEFT one passes."""

    kind = "docker"
    dry_run = False
    llama = None

    def __init__(self, codes: dict[str, int]) -> None:
        self.codes = codes
        self.jobs: list[tuple[str, list[str]]] = []
        self.lines: list[str] = []

    def run_job(self, job: str, args: list[str], **kwargs: Any) -> int:
        flavor = kwargs.get("flavor", "unsloth")
        self.jobs.append((flavor, list(args)))
        return self.codes[flavor]

    def out(self, line: str) -> None:
        self.lines.append(line)


def _bench(runner: FakeDockerRunner, backend: str = "auto", fallback: bool = True) -> Any:
    from selflearning.cli.bench_cmd import Bench, BenchOptions

    opts = BenchOptions(
        models=["qwen3.5-2b"], models_dir=Path("/m"), run_root=Path("/r"), out=Path("/o"),
        tier="g12", backend=backend, fallback=fallback,
    )  # fmt: skip
    return Bench(runner, opts)  # type: ignore[arg-type]


def test_bench_train_falls_back_to_the_peft_image() -> None:
    runner = FakeDockerRunner({"unsloth": 1, "peft": 0})
    temps, notes = _bench(runner).train("qwen3.5-2b", Path("/m/hf"), Path("/r/w"), [], None, 0.0)
    assert temps is None
    assert [flavor for flavor, _ in runner.jobs] == ["unsloth", "peft"]
    assert "--backend peft" in " ".join(runner.jobs[1][1])
    assert "backend_fallback" in notes
    assert any("repeating it in the plain PEFT/TRL image" in line for line in runner.lines)


@pytest.mark.parametrize(("backend", "fallback"), [("unsloth", True), ("auto", False)])
def test_no_fallback_when_asked_or_explicit(backend: str, fallback: bool) -> None:
    runner = FakeDockerRunner({"unsloth": 1, "peft": 0})
    with pytest.raises(RuntimeError, match="train bench failed"):
        _bench(runner, backend, fallback).train("m", Path("/h"), Path("/w"), [], None, 0.0)
    assert [flavor for flavor, _ in runner.jobs] == ["unsloth"]
