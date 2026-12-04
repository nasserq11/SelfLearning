"""The LoRA initialisation follows --seed (slow: real torch and PEFT on the tiny Llama).

Contract: fixed seed and data_seed. get_peft_model draws lora_A from torch's global RNG, and
the Trainer seeds only after the adapter exists, so the trainer seeds right before
get_peft_model (trainer/train.py). The same seed must give the same init whatever the RNG
did before, and another seed another init.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

pytestmark = pytest.mark.slow


def _lora_a_hash(tiny_model: Path, seed: int) -> str:
    from trainer.train import TrainSettings, load_with_lora, resolve

    settings = TrainSettings(backend="peft", device="cpu", lora_dtype="fp32", seed=seed)
    loaded = load_with_lora(tiny_model, resolve(settings), max_seq_length=64, seed=seed)
    digest = hashlib.sha256()
    names = []
    for name, param in sorted(loaded.model.named_parameters()):
        if ".lora_A." in name:
            names.append(name)
            digest.update(param.detach().cpu().numpy().tobytes())
    assert names, "no lora_A parameters"
    return digest.hexdigest()


def test_lora_init_follows_the_seed(tiny_model: Path) -> None:
    import torch

    torch.manual_seed(12345)
    first = _lora_a_hash(tiny_model, seed=1)
    torch.rand(1000)  # move the global RNG on: the seed alone must decide the init
    again = _lora_a_hash(tiny_model, seed=1)
    other = _lora_a_hash(tiny_model, seed=2)
    assert first == again
    assert first != other
