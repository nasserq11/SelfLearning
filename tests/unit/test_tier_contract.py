"""The tier file as infra/proxmox/lib/inventory.py writes it must pass brainctl's schema,
and both sides must derive the same tier and bf16 from the same hardware."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st

from selflearning.cli.schemas import bf16_for, load_tier, tier_for_vram

INVENTORY = Path(__file__).resolve().parents[2] / "infra" / "proxmox" / "lib" / "inventory.py"


@pytest.fixture(scope="module")
def inventory() -> ModuleType:
    if not INVENTORY.is_file():
        pytest.skip("infra/proxmox/lib/inventory.py is written by the infra part")
    spec = importlib.util.spec_from_file_location("sl_inventory", INVENTORY)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    # Never leave a __pycache__ in the infra part's directory.
    old, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = old
    return module


@given(st.lists(st.integers(min_value=2 * 1024, max_value=96 * 1024), min_size=1, max_size=3))
def test_tier_rules_agree(inventory: ModuleType, vram: list[int]) -> None:
    assert inventory.compute_tier([{"vram_mib": v} for v in vram]) == tier_for_vram(vram)


@given(st.lists(st.sampled_from([6.1, 7.0, 7.5, 8.0, 8.6, 8.7, 8.9, 9.0, 10.0, 12.0]), max_size=3))
def test_bf16_rules_agree(inventory: ModuleType, ccs: list[float]) -> None:
    theirs = inventory.compute_bf16([{"compute_capability": c} for c in ccs])
    assert theirs == bf16_for([f"{c:.1f}" for c in ccs])


def _doc(inventory: ModuleType, gpus: list[dict[str, Any]], measured_in: str) -> dict[str, Any]:
    """A document shaped the way inventory.build() fills it."""
    doc: dict[str, Any] = {
        "schema": 1,
        "gpus": gpus,
        "cpu": {"model": "AMD Ryzen 9 7900X 12-Core Processor", "cores": 12, "threads": 24},
        "ram_gib": 64.0,
        "disks": [{"name": "nvme0n1", "model": None, "size_gb": 2000.4, "rotational": False}],
        "iommu": {
            "enabled": True,
            "gpu_group_isolated": True,
            "gpu_group_devices": ["0000:01:00.0", "0000:01:00.1"],
        },
        "psu_watts": None,
        "measured_in": measured_in,
        "generated_at": inventory.now_utc(),
    }
    doc["tier"] = inventory.compute_tier(gpus)
    doc["bf16"] = inventory.compute_bf16(gpus)
    doc["lora_dtype"] = "bf16" if doc["bf16"] else "fp16"
    return doc


def gpu(name: str, vram: int | None, cc: float | None, slot: str = "01") -> dict[str, Any]:
    return {"name": name, "pci_id": f"0000:{slot}:00.0", "vram_mib": vram, "compute_capability": cc}


@pytest.mark.parametrize(
    ("gpus", "measured_in", "measured", "tier", "dtype"),
    [
        ([gpu("NVIDIA RTX 4070", None, None)], "host", False, "g12", "fp16"),
        ([gpu("NVIDIA RTX 4070", 12282, 8.9)], "brain-vm", True, "g12", "bf16"),
        ([gpu("NVIDIA RTX 2080 Ti", 11264, 7.5)], "brain-vm", True, "g12", "fp16"),
        ([gpu("NVIDIA RTX 4060 Ti", 16380, 8.9)], "brain-vm", True, "g16", "bf16"),
        (
            [gpu("NVIDIA RTX 4090", 24564, 8.9), gpu("NVIDIA RTX 3090", 24576, 8.6, slot="02")],
            "brain-vm",
            True,
            "g24x2",
            "bf16",
        ),
    ],
)
def test_their_file_passes_our_schema(
    inventory: ModuleType,
    tmp_path: Path,
    gpus: list[dict[str, Any]],
    measured_in: str,
    measured: bool,
    tier: str,
    dtype: str,
) -> None:
    path = tmp_path / "tier.yaml"
    path.write_text(inventory.dump_yaml(_doc(inventory, gpus, measured_in)), encoding="utf-8")
    parsed = load_tier(path)
    assert parsed.measured() is measured
    assert parsed.tier == tier
    assert parsed.lora_dtype == dtype
