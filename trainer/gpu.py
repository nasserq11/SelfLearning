"""nvidia-smi helpers for the capacity bench (stdlib only; run on the brain VM).

Setting a power limit is a privileged host action: only `brainctl bench --apply-power-limit`
does it, as root, and it always restores the previous limit. In normal operation the
limit is a gpu-steward job (docs/design/stack.md).
"""

from __future__ import annotations

import shutil
import subprocess
import threading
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


@dataclass
class TempSampler:
    """Samples temperature and power draw once a second while a workload runs."""

    index: int = 0
    samples: list[tuple[float | None, float | None]] = field(default_factory=list)
    _proc: subprocess.Popen[str] | None = None
    _thread: threading.Thread | None = None

    def start(self) -> None:
        self.samples = []  # one sampler is reused for every model's training run
        if shutil.which("nvidia-smi") is None:
            return
        self._proc = subprocess.Popen(
            ["nvidia-smi", "-i", str(self.index), "--query-gpu=temperature.gpu,power.draw",
             "--format=csv,noheader,nounits", "-lms", "1000"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
        )  # fmt: skip
        self._thread = threading.Thread(target=self._read, daemon=True)
        self._thread.start()

    def _read(self) -> None:
        if self._proc is None or self._proc.stdout is None:
            return
        for line in self._proc.stdout:
            parts = line.split(",")
            if len(parts) == 2:
                self.samples.append((_num(parts[0]), _num(parts[1])))

    def stop(self) -> dict[str, Any]:
        if self._proc is not None:
            self._proc.terminate()
            self._proc.wait(timeout=10)
        if self._thread is not None:
            self._thread.join(timeout=10)
        temps = [t for t, _ in self.samples if t is not None]
        power = [p for _, p in self.samples if p is not None]
        return {
            "samples": len(self.samples),
            "temp_c_max": max(temps) if temps else None,
            "power_w_max": max(power) if power else None,
        }
