"""Shared fixtures: sample tier, capacity and versions.lock documents."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import pytest
from hypothesis import settings

settings.register_profile("selflearning", deadline=None, max_examples=200)
settings.load_profile("selflearning")

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture
def repo() -> Path:
    return REPO


HOST_TIER: dict[str, Any] = {
    "schema": 1,
    "tier": None,
    "gpus": [
        {
            "name": "NVIDIA GeForce RTX 4070",
            "pci_id": "0000:01:00.0",
            "vram_mib": None,
            "compute_capability": None,
        }
    ],
    "bf16": None,
    "lora_dtype": None,
    "cpu": {"model": "AMD Ryzen 7 5800X 8-Core Processor", "cores": 8, "threads": 16},
    "ram_gib": 62.7,
    "disks": [
        {
            "name": "nvme0n1",
            "model": "Samsung SSD 990 PRO 2TB",
            "size_gb": 2000.4,
            "rotational": False,
        },
        {
            "name": "nvme1n1",
            "model": "Samsung SSD 990 PRO 2TB",
            "size_gb": 2000.4,
            "rotational": False,
        },
    ],
    "iommu": {
        "enabled": True,
        "gpu_group_isolated": True,
        "gpu_group_devices": ["0000:01:00.0", "0000:01:00.1"],
    },
    "psu_watts": None,
    "measured_in": "host",
    "generated_at": "2026-12-04T05:00:00Z",
}


@pytest.fixture
def host_tier() -> dict[str, Any]:
    return copy.deepcopy(HOST_TIER)


@pytest.fixture
def vm_tier() -> dict[str, Any]:
    data = copy.deepcopy(HOST_TIER)
    data["gpus"][0].update(vram_mib=12282, compute_capability="8.9")
    data.update(tier="g12", bf16=True, lora_dtype="bf16", measured_in="brain-vm", psu_watts=750)
    return data


def _model_bench(dtype: str = "bf16") -> dict[str, Any]:
    return {
        "serve": {
            "quant": "Q8_0",
            "ctx": 32768,
            "slots": 4,
            "prompt_tokens_per_s": 5210.5,
            "gen_tokens_per_s": 92.3,
            "first_token_ms_p50": 180.0,
            "first_token_ms_p95": 260.0,
        },
        "train": {
            "lora_dtype": dtype,
            "seq1024": {"peak_vram_mib": 7420, "step_time_s": 9.8, "ok": True},
            "seq2048": {"peak_vram_mib": 10110, "step_time_s": 19.1, "ok": True},
        },
        "restart_s": 14.2,
        "convert_s": 6.1,
    }


@pytest.fixture
def capacity_doc() -> dict[str, Any]:
    return {
        "schema": 1,
        "measured_at": "2026-12-11T21:14:03Z",
        "real": True,
        "tier": "g12",
        "llama_cpp_commit": "59b716523f1ba73be12a9f0f51eb4c072b7fa523",
        "qwen3.5-2b": _model_bench(),
        "qwen3.5-4b": _model_bench(),
        "night_responder": {
            "model": "qwen3.5-0.8b",
            "quant": "Q4_K_M",
            "first_token_ms_p50": 950.0,
            "gen_tokens_per_s": 31.0,
        },
        "gpu": {"power_limit_w": 170.0, "temp_c_at_85pct_power": 71.0},
    }


LOCK_TEXT = """\
schema = 1

[llama_cpp]
tag = "b12973"
commit = "59b716523f1ba73be12a9f0f51eb4c072b7fa523"

[python.trainer]
unsloth = "2026.11.13"
torch = "2.14.1"
transformers = "5.17.0"

[local_images]
llama_cpp_cuda = "selflearning/llama-cpp:b12973-cuda"
llama_cpp_cpu = "selflearning/llama-cpp:b12973-cpu"
trainer = "selflearning/trainer:2026.11.13"
trainer_peft = "selflearning/trainer:2026.11.13-peft"

[images.cuda-runtime]
repo = "docker.io/nvidia/cuda"
tag = "12.8.1-runtime-ubuntu24.04"
digest = ""

[models."qwen3.5-2b"]
kind = "hf"
hf_repo = "Qwen/Qwen3.5-2B"
revision = "main"
files = ["*.json", "*.safetensors"]

[models."qwen3.5-2b".sha256]

[zim.wikipedia-en-nopic]
url = "https://download.kiwix.org/zim/wikipedia/wikipedia_en_all_nopic_2026-10.zim"
sha256 = ""
"""


@pytest.fixture
def lock_file(tmp_path: Path) -> Path:
    path = tmp_path / "versions.lock"
    path.write_text(LOCK_TEXT, encoding="utf-8")
    return path
