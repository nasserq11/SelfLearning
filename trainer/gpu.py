"""nvidia-smi helpers for the capacity bench (stdlib only; run on the brain VM).

Setting a power limit is a privileged host action: only `brainctl bench --apply-power-limit`
does it, as root, and it always restores the previous limit. In normal operation the
limit is a gpu-steward job (docs/design/stack.md).
"""

from __future__ import annotations

import shutil
import subprocess
import threading
import time
from dataclasses import dataclass, field
from typing import Any

QUERY = (
    "index,name,pci.bus_id,memory.total,power.limit,power.default_limit,"
    "power.min_limit,power.max_limit,temperature.gpu"
)


def _num(text: str) -> float | None:
    text = text.strip()
    try:
        return float(text)
    except ValueError:
        return None  # "[N/A]", "[Not Supported]"


def parse_query(csv_text: str) -> list[dict[str, Any]]:
    """Parse `nvidia-smi --query-gpu=<QUERY> --format=csv,noheader,nounits`."""
    gpus = []
    for line in csv_text.strip().splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) != 9:
            continue
        gpus.append(
            {
                "index": int(parts[0]),
                "name": parts[1],
                "pci_bus_id": parts[2],
                "memory_total_mib": _num(parts[3]),
                "power_limit_w": _num(parts[4]),
                "power_default_limit_w": _num(parts[5]),
                "power_min_limit_w": _num(parts[6]),
                "power_max_limit_w": _num(parts[7]),
                "temperature_c": _num(parts[8]),
            }
        )
    return gpus


def query_gpus() -> list[dict[str, Any]]:
    if shutil.which("nvidia-smi") is None:
        return []
    proc = subprocess.run(
        ["nvidia-smi", f"--query-gpu={QUERY}", "--format=csv,noheader,nounits"],
        capture_output=True, text=True, timeout=60, check=False,
    )  # fmt: skip
    return parse_query(proc.stdout) if proc.returncode == 0 else []


def target_power_limit(gpu: dict[str, Any], pct: float = 85.0) -> int | None:
    """pct of the default limit, clamped to the card's allowed range."""
    default = gpu.get("power_default_limit_w")
    if not default:
        return None
    watts = default * pct / 100.0
    low, high = gpu.get("power_min_limit_w"), gpu.get("power_max_limit_w")
    if low:
        watts = max(watts, low)
    if high:
        watts = min(watts, high)
    return round(watts)


def set_power_limit(index: int, watts: float) -> None:
    subprocess.run(
        ["nvidia-smi", "-i", str(index), "-pl", str(round(watts))], check=True, timeout=60
    )


SAMPLE_QUERY = "temperature.gpu,power.draw,memory.used"


@dataclass(frozen=True)
class Sample:
    unix: float  # wall clock (the trainer's container shares it), to match the soak window
    temp_c: float | None
    power_w: float | None
    memory_used_mib: float | None


def parse_sample(line: str, unix: float) -> Sample | None:
    """One line of `nvidia-smi --query-gpu=<SAMPLE_QUERY> --format=csv,noheader,nounits`."""
    parts = line.split(",")
    if len(parts) != 3:
        return None
    temp, power, mem = (_num(p) for p in parts)
    return Sample(unix=unix, temp_c=temp, power_w=power, memory_used_mib=mem)


def soak_temperature(
    samples: list[Sample], started: float, ended: float, tail_s: float = 60.0
) -> dict[str, Any]:
    """The temperature over a soak window: the maximum of its last tail_s seconds (steady
    state) and of its first 30 s (for the rise)."""
    window = [s for s in samples if started <= s.unix <= ended and s.temp_c is not None]
    end = [s.temp_c for s in window if s.unix >= ended - tail_s and s.temp_c is not None]
    start = [s.temp_c for s in window if s.unix <= started + 30.0 and s.temp_c is not None]
    before = [s.temp_c for s in samples if s.unix < started and s.temp_c is not None]
    return {
        "temp_c_end": max(end) if end else None,
        "temp_c_start": max(start) if start else None,
        "temp_c_max_before": max(before) if before else None,  # the short measured runs
        "window_s": round(ended - started, 1),
        "tail_s": tail_s,
        "samples": len(window),
    }


@dataclass
class TempSampler:
    """Samples temperature, power draw and memory in use once a second while a workload
    runs. memory.used is the device-level cross-check of the bench's peak_vram_mib."""

    index: int = 0
    samples: list[Sample] = field(default_factory=list)
    _proc: subprocess.Popen[str] | None = None
    _thread: threading.Thread | None = None

    def start(self) -> None:
        self.samples = []  # one sampler is reused for every model's training run
        if shutil.which("nvidia-smi") is None:
            return
        self._proc = subprocess.Popen(
            ["nvidia-smi", "-i", str(self.index), f"--query-gpu={SAMPLE_QUERY}",
             "--format=csv,noheader,nounits", "-lms", "1000"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
        )  # fmt: skip
        self._thread = threading.Thread(target=self._read, daemon=True)
        self._thread.start()

    def _read(self) -> None:
        if self._proc is None or self._proc.stdout is None:
            return
        for line in self._proc.stdout:
            sample = parse_sample(line, time.time())
            if sample is not None:
                self.samples.append(sample)

    def stop(self) -> dict[str, Any]:
        if self._proc is not None:
            self._proc.terminate()
            self._proc.wait(timeout=10)
        if self._thread is not None:
            self._thread.join(timeout=10)
        temps = [s.temp_c for s in self.samples if s.temp_c is not None]
        power = [s.power_w for s in self.samples if s.power_w is not None]
        mem = [s.memory_used_mib for s in self.samples if s.memory_used_mib is not None]
        return {
            "samples": len(self.samples),
            "temp_c_max": max(temps) if temps else None,
            "power_w_max": max(power) if power else None,
            "memory_used_mib_max": max(mem) if mem else None,
        }
