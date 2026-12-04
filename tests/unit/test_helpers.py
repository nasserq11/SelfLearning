"""Small helpers: nvidia-smi parsing, power limits, percentiles, commits, API key files."""

from __future__ import annotations

import os
import stat
from pathlib import Path

import pytest

from trainer.bench import percentile
from trainer.gpu import parse_query, target_power_limit
from trainer.llama import read_api_key, write_api_key
from trainer.report import commit_matches, llama_cpp_commit

SMI = (
    "0, NVIDIA GeForce RTX 4070, 00000000:01:00.0, 12282, 200.00, 200.00, 100.00, 220.00, 41\n"
    "1, Tesla P40, 00000000:02:00.0, 24576, [N/A], 250.00, [Not Supported], 250.00, 33\n"
)


def test_parse_nvidia_smi() -> None:
    gpus = parse_query(SMI)
    assert [g["name"] for g in gpus] == ["NVIDIA GeForce RTX 4070", "Tesla P40"]
    assert gpus[0]["memory_total_mib"] == 12282
    assert gpus[0]["power_default_limit_w"] == 200.0
    assert gpus[1]["power_limit_w"] is None
    assert gpus[1]["power_min_limit_w"] is None


def test_target_power_limit_is_85_percent_clamped() -> None:
    gpu = parse_query(SMI)[0]
    assert target_power_limit(gpu) == 170
    assert target_power_limit(gpu, 40.0) == 100  # clamped to the card's minimum
    assert target_power_limit({"power_default_limit_w": None}) is None


def test_percentile_nearest_rank() -> None:
    values = [float(v) for v in range(1, 11)]
    assert percentile(values, 50) == 5.0
    assert percentile(values, 95) == 10.0
    assert percentile([3.0], 95) == 3.0
    with pytest.raises(ValueError, match="no values"):
        percentile([], 50)


@pytest.mark.parametrize(
    ("found", "pinned", "ok"),
    [
        ("59b7165", "59b716523f1ba73be12a9f0f51eb4c072b7fa523", True),
        (
            "59b716523f1ba73be12a9f0f51eb4c072b7fa523",
            "59b716523f1ba73be12a9f0f51eb4c072b7fa523",
            True,
        ),
        ("deadbee", "59b716523f1ba73be12a9f0f51eb4c072b7fa523", False),
        (None, "59b716523f1ba73be12a9f0f51eb4c072b7fa523", None),
    ],
)
def test_commit_matches(found: str | None, pinned: str, ok: bool | None) -> None:
    assert commit_matches(found, pinned) is ok


def test_api_key_file_is_private(tmp_path: Path) -> None:
    path = tmp_path / "keys" / "api-key"
    write_api_key(path)
    assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
    key = read_api_key(path)
    assert len(key) >= 40
    write_api_key(path)
    assert read_api_key(path) != key  # a fresh key every time


def test_read_api_key_skips_comments(tmp_path: Path) -> None:
    path = tmp_path / "k"
    path.write_text("# comment\n\nsecret-key\n", encoding="utf-8")
    assert read_api_key(path) == "secret-key"


def test_llama_cpp_commit_from_the_image_pin_file(tmp_path: Path) -> None:
    assert llama_cpp_commit(tmp_path) is None
    (tmp_path / "SELFLEARNING_PIN").write_text(
        "tag=b12973\ncommit=59b716523f1ba73be12a9f0f51eb4c072b7fa523\nrepo=https://github.com/ggml-org/llama.cpp\n",
        encoding="utf-8",
    )
    assert llama_cpp_commit(tmp_path) == "59b716523f1ba73be12a9f0f51eb4c072b7fa523"
