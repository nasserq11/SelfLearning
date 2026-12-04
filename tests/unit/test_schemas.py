"""config/tier.yaml and config/capacity.yaml validation (shared contract)."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import pytest
import yaml
from hypothesis import given
from hypothesis import strategies as st
from pydantic import ValidationError

from selflearning.cli.schemas import (
    G24_CARD_MIB,
    Capacity,
    SchemaError,
    TierFile,
    bf16_for,
    dump_capacity,
    load_capacity,
    load_tier,
    tier_for_vram,
    validate_capacity,
)

GIB = 1024

# --------------------------------------------------------------------------- tier rules


@pytest.mark.parametrize(
    ("vram", "tier"),
    [
        ([12282], "g12"),  # a "12 GB" card as nvidia-smi reports it
        ([14 * GIB - 1], "g12"),
        ([14 * GIB], "g16"),  # below 14 GiB -> g12, so exactly 14 is g16
        ([16376], "g16"),  # RTX 4080 / 4060 Ti 16 GB
        ([20 * GIB - 1], "g16"),
        ([20 * GIB], "g24"),
        ([24576], "g24"),  # RTX 3090
        ([24564], "g24"),  # RTX 4090 reports 24564 MiB
        ([24576, 24576], "g24x2"),
        ([24576, 12282], "g12"),  # two GPUs: the smaller card's tier
        ([16376, 24576], "g16"),
        ([24564, 24576], "g24x2"),  # an RTX 4090 reports 24564 MiB: still a 24 GiB card
        ([24000, 24576], "g24"),  # 23.4 GiB is not a 24 GiB card
    ],
)
def test_tier_for_vram(vram: list[int], tier: str) -> None:
    assert tier_for_vram(vram) == tier


def test_tier_for_vram_needs_a_gpu() -> None:
    with pytest.raises(ValueError, match="no GPU"):
        tier_for_vram([])


@pytest.mark.parametrize(
    ("ccs", "bf16"),
    [
        (["8.9"], True),
        (["8.0"], True),
        (["12.0"], True),
        (["7.5"], False),
        (["8.6", "7.5"], False),
        ([], False),
    ],
)
def test_bf16_rule(ccs: list[str], bf16: bool) -> None:
    assert bf16_for(ccs) is bf16


@given(st.lists(st.integers(min_value=2 * GIB, max_value=96 * GIB), min_size=2, max_size=4))
def test_several_gpus_follow_the_smallest_card(vram: list[int]) -> None:
    tier = tier_for_vram(vram)
    if all(v >= G24_CARD_MIB for v in vram):
        assert tier == "g24x2"
    else:
        assert tier == tier_for_vram([min(vram)])


# --------------------------------------------------------------------------- tier file


def test_host_tier_file_is_valid(host_tier: dict[str, Any]) -> None:
    tier = TierFile.model_validate(host_tier)
    assert tier.tier is None
    assert tier.measured_in == "host"
    assert not tier.measured()


def test_host_file_with_provisional_values(host_tier: dict[str, Any]) -> None:
    # inventory.sh --host writes conservative placeholders until the VM measures
    host_tier.update(tier="g12", bf16=False, lora_dtype="fp16")
    tier = TierFile.model_validate(host_tier)
    assert not tier.measured()  # brainctl ignores tier and lora_dtype from such a file


def test_vm_only_file_with_unknown_host_facts(vm_tier: dict[str, Any]) -> None:
    vm_tier["iommu"] = {"enabled": None, "gpu_group_isolated": None, "gpu_group_devices": []}
    vm_tier["cpu"] = {"model": None, "cores": None, "threads": 16}
    vm_tier["ram_gib"] = None
    assert TierFile.model_validate(vm_tier).measured()


def test_bf16_needs_a_measured_compute_capability(vm_tier: dict[str, Any]) -> None:
    vm_tier["gpus"][0]["compute_capability"] = None
    with pytest.raises(ValidationError, match="needs a measured compute capability"):
        TierFile.model_validate(vm_tier)
    vm_tier.update(bf16=False, lora_dtype="fp16")  # the conservative choice is fine
    assert TierFile.model_validate(vm_tier).lora_dtype == "fp16"


def test_vm_tier_file_is_valid(vm_tier: dict[str, Any]) -> None:
    tier = TierFile.model_validate(vm_tier)
    assert tier.measured()
    assert (tier.tier, tier.bf16, tier.lora_dtype) == ("g12", True, "bf16")


def test_pre_ampere_card_switches_to_fp16(vm_tier: dict[str, Any]) -> None:
    vm_tier["gpus"][0].update(
        name="NVIDIA GeForce RTX 2080 Ti", vram_mib=11264, compute_capability="7.5"
    )
    vm_tier.update(bf16=False, lora_dtype="fp16")
    assert TierFile.model_validate(vm_tier).lora_dtype == "fp16"


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"tier": "g16"}, "does not match the VRAM"),
        ({"bf16": False, "lora_dtype": "fp16"}, "does not match compute capability"),
        ({"lora_dtype": "fp16"}, "does not follow bf16"),
        ({"tier": None}, "must set tier, bf16 and lora_dtype"),
        ({"schema": 2}, "schema"),
        ({"generated_at": "2026-12-04T06:00:00+01:00"}, "UTC"),
        ({"measured_in": "laptop"}, "measured_in"),
        ({"surprise": 1}, "surprise"),
    ],
)
def test_vm_tier_file_rejects(
    vm_tier: dict[str, Any], change: dict[str, Any], message: str
) -> None:
    vm_tier.update(change)
    with pytest.raises(ValidationError, match=message):
        TierFile.model_validate(vm_tier)


def test_brain_vm_needs_vram_and_compute_capability(vm_tier: dict[str, Any]) -> None:
    vm_tier["gpus"][0]["vram_mib"] = None
    with pytest.raises(ValidationError, match="lacks vram_mib"):
        TierFile.model_validate(vm_tier)


def test_compute_capability_may_be_a_yaml_number(vm_tier: dict[str, Any]) -> None:
    vm_tier["gpus"][0]["compute_capability"] = 8.9
    assert TierFile.model_validate(vm_tier).gpus[0].compute_capability == "8.9"


def test_unquoted_pci_id_is_caught(tmp_path: Path, vm_tier: dict[str, Any]) -> None:
    text = yaml.safe_dump(vm_tier, sort_keys=False).replace("'0000:01:00.0'", "0000:01:00.0")
    assert "pci_id: 0000:01:00.0" in text  # unquoted, so YAML 1.1 reads a base-60 number
    path = tmp_path / "tier.yaml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(SchemaError, match="quoted strings"):
        load_tier(path)


def test_tier_file_round_trip(tmp_path: Path, vm_tier: dict[str, Any]) -> None:
    path = tmp_path / "tier.yaml"
    path.write_text(yaml.safe_dump(vm_tier, sort_keys=False), encoding="utf-8")
    assert load_tier(path).tier == "g12"


def test_tier_file_not_yaml(tmp_path: Path) -> None:
    path = tmp_path / "tier.yaml"
    path.write_text("schema: [1\n", encoding="utf-8")
    with pytest.raises(SchemaError, match="not valid YAML"):
        load_tier(path)


# --------------------------------------------------------------------------- capacity file


def test_capacity_is_valid(capacity_doc: dict[str, Any]) -> None:
    capacity = validate_capacity(capacity_doc)
    assert sorted(capacity.models) == ["qwen3.5-2b", "qwen3.5-4b"]
    assert capacity.missing_base_models() == []
    assert capacity.models["qwen3.5-2b"].train.seq2048.peak_vram_mib == 10110


def test_capacity_notes_missing_4b(capacity_doc: dict[str, Any]) -> None:
    del capacity_doc["qwen3.5-4b"]
    assert validate_capacity(capacity_doc).missing_base_models() == ["qwen3.5-4b"]


def test_cpu_tiny_capacity_is_valid(capacity_doc: dict[str, Any]) -> None:
    doc = copy.deepcopy(capacity_doc)
    tiny = doc.pop("qwen3.5-2b")
    doc.pop("qwen3.5-4b")
    tiny["train"]["lora_dtype"] = "fp32"
    tiny["train"]["seq1024"]["peak_vram_mib"] = None
    doc.update({"real": False, "tier": None, "tiny-random-llama": tiny})
    doc["gpu"] = {"power_limit_w": None, "temp_c_at_85pct_power": None}
    assert validate_capacity(doc).real is False


@pytest.mark.parametrize(
    ("path", "value", "message"),
    [
        (("qwen3.5-2b", "serve", "gen_tokens_per_s"), -1.0, "greater than 0"),
        (("qwen3.5-2b", "serve", "first_token_ms_p95"), 10.0, "p95 is below"),
        (("qwen3.5-2b", "train", "lora_dtype"), "fp32", "not fp32"),
        (("qwen3.5-2b", "train", "seq1024", "peak_vram_mib"), None, "needs peak_vram_mib"),
        (("qwen3.5-2b", "train", "seq2048", "step_time_s"), None, "needs step_time_s"),
        (("tier",), None, "needs the tier"),
        (("tier",), "g99", "tier"),
        (("llama_cpp_commit",), "main", "pattern"),
        (("gpu", "power_limit_w"), None, "power_limit_w"),
        (("measured_at",), "2026-12-11 21:14", "UTC"),
    ],
)
def test_capacity_rejects(
    capacity_doc: dict[str, Any], path: tuple[str, ...], value: Any, message: str
) -> None:
    target = capacity_doc
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    with pytest.raises(SchemaError, match=message):
        validate_capacity(capacity_doc)


def test_capacity_oom_is_recorded_not_rejected(capacity_doc: dict[str, Any]) -> None:
    capacity_doc["qwen3.5-4b"]["train"]["seq2048"] = {
        "peak_vram_mib": None,
        "step_time_s": None,
        "ok": False,
    }
    assert validate_capacity(capacity_doc).models["qwen3.5-4b"].train.seq2048.ok is False


def test_capacity_needs_a_model(capacity_doc: dict[str, Any]) -> None:
    del capacity_doc["qwen3.5-2b"], capacity_doc["qwen3.5-4b"]
    with pytest.raises(SchemaError, match="no base model"):
        validate_capacity(capacity_doc)


def test_capacity_model_keys_are_lowercase(capacity_doc: dict[str, Any]) -> None:
    capacity_doc["Qwen3.5-2B"] = capacity_doc.pop("qwen3.5-2b")
    with pytest.raises(SchemaError, match="lowercase"):
        validate_capacity(capacity_doc)


def test_capacity_unknown_section_must_be_a_model(capacity_doc: dict[str, Any]) -> None:
    capacity_doc["comment"] = "hello"
    with pytest.raises(SchemaError):
        validate_capacity(capacity_doc)


def test_capacity_round_trip(tmp_path: Path, capacity_doc: dict[str, Any]) -> None:
    path = tmp_path / "capacity.yaml"
    dump_capacity(validate_capacity(capacity_doc), path, header="# test\n")
    text = path.read_text(encoding="utf-8")
    assert text.startswith("# test\nschema: 1\n")
    assert text.index("qwen3.5-2b:") < text.index("night_responder:") < text.index("gpu:")
    loaded = load_capacity(path)
    assert isinstance(loaded, Capacity)
    assert loaded.model_dump(by_alias=True) == validate_capacity(capacity_doc).model_dump(
        by_alias=True
    )
