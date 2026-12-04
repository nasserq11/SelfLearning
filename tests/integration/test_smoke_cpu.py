"""The M0 cloud proof: the real LoRA smoke test on a tiny CPU model (slow).

It builds the tiny random Llama with a locally trained SentencePiece tokenizer (nothing is
downloaded), then runs `brainctl smoke-test` with the local runner: a PEFT LoRA trained
20 steps on ping -> pong-7f3a, the pinned convert_lora_to_gguf.py --base --outtype f16, and
a CPU llama-server with --lora-init-without-apply behind an API key. The sentinel must
appear at scale 1.0 and not at 0.0.

The tiny model uses TINY_SMOKE_LR (trainer/tiny.py explains why it is higher than the
default for real bases); the step count stays 20.

Skipped, with the reason, when the trainer group or the llama.cpp CPU build is missing.
Run: uv sync --group trainer && uv run pytest -m slow -s tests/integration
"""

from __future__ import annotations

import importlib.util
import json
import os
from collections.abc import Callable, Iterable
from pathlib import Path

import pytest

pytestmark = pytest.mark.slow

LLAMA_CPP_DIRS = [
    os.environ.get("SL_LLAMA_CPP_DIR"),
    "/home/user/ggml-org/llama.cpp",
    "/opt/llama.cpp",
]
LLAMA_BIN_DIRS = [
    os.environ.get("SL_LLAMA_BIN_DIR"),
    "/home/user/ggml-org/llama.cpp/build/bin",
    "/opt/llama.cpp/bin",
]
THREADS = str(min(4, os.cpu_count() or 1))
# Optional: a Python with llama.cpp's own converter pins (transformers 4.57.6, torch 2.11.0),
# as in the llama-cpp image; the conversion then runs there, like on the box.
CONVERT_PYTHON = (
    ["--convert-python", os.environ["SL_CONVERT_PYTHON"]]
    if os.environ.get("SL_CONVERT_PYTHON")
    else []
)


def _first(candidates: Iterable[str | None], ok: Callable[[Path], bool]) -> Path | None:
    for candidate in candidates:
        if candidate and ok(Path(candidate)):
            return Path(candidate)
    return None


@pytest.fixture(scope="session")
def toolchain() -> tuple[Path, Path]:
    needed = (
        "torch",
        "transformers",
        "peft",
        "datasets",
        "accelerate",
        "sentencepiece",
        "safetensors",
    )
    missing = [m for m in needed if importlib.util.find_spec(m) is None]
    if missing:
        pytest.skip(
            f"trainer group not installed ({', '.join(missing)}); run: uv sync --group trainer"
        )
    cpp = _first(LLAMA_CPP_DIRS, lambda p: (p / "convert_lora_to_gguf.py").is_file())
    if cpp is None:
        pytest.skip("pinned llama.cpp checkout not found; set SL_LLAMA_CPP_DIR")
    bin_dir = _first(LLAMA_BIN_DIRS, lambda p: (p / "llama-server").is_file())
    if bin_dir is None:
        pytest.skip("llama-server CPU build not found; set SL_LLAMA_BIN_DIR")
    return cpp, bin_dir


@pytest.fixture(scope="session")
def tiny_model(tmp_path_factory: pytest.TempPathFactory, toolchain: tuple[Path, Path]) -> Path:
    from trainer.tiny import build_tiny_model

    return build_tiny_model(tmp_path_factory.mktemp("tiny") / "tiny-model")


@pytest.mark.parametrize("fmt", ["chat", "raw"])
def test_smoke_test_passes_on_cpu(
    fmt: str, tiny_model: Path, toolchain: tuple[Path, Path], tmp_path: Path
) -> None:
    from selflearning.cli import brainctl
    from trainer import SENTINEL_COMPLETION, SMOKE_STEPS
    from trainer.tiny import TINY_SMOKE_LR

    cpp, bin_dir = toolchain
    workdir = tmp_path / f"smoke-{fmt}"
    code = brainctl.main(
        [
            "smoke-test", "--runner", "local", "--base-hf", str(tiny_model), "--format", fmt,
            "--lr", str(TINY_SMOKE_LR), "--threads", THREADS, "--llama-cpp-dir", str(cpp),
            "--llama-bin-dir", str(bin_dir), "--run-dir", str(tmp_path), "--workdir", str(workdir),
            *CONVERT_PYTHON,
        ]
    )  # fmt: skip
    report = json.loads((workdir / "report.json").read_text(encoding="utf-8"))
    print(
        json.dumps(
            {"format": fmt, "timings_s": report.get("timings_s"), "verdict": report.get("verdict")}
        )
    )
    assert code == 0, report.get("error")
    assert report["passed"] is True

    train, convert, check = (report["phases"][p] for p in ("train", "convert", "check"))
    # training: the genome, 20 steps, completion-only loss, nothing added to the vocabulary
    assert train["result"]["steps"] == SMOKE_STEPS
    assert train["settings"]["lr"] == TINY_SMOKE_LR
    assert train["settings"]["effective_batch"] == 16
    assert train["resolved"]["backend"] == "peft"
    assert train["resolved"]["lora_dtype"] == "fp32"
    adapter = train["adapter"]
    assert (adapter["r"], adapter["lora_alpha"], adapter["lora_dropout"]) == (16, 32, 0.0)
    assert adapter["use_rslora"] is False
    assert adapter["use_dora"] is False
    assert not adapter["modules_to_save"]
    assert train["targets"]["leaf_names"] == [
        "down_proj",
        "gate_proj",
        "k_proj",
        "o_proj",
        "q_proj",
        "up_proj",
        "v_proj",
    ]
    assert train["example"]["format"] == fmt
    assert train["result"]["vocab_unchanged"] is True
    assert train["result"]["final_loss"] < train["result"]["first_loss"]
    # conversion with the pinned converter
    summary = convert["adapter_gguf_summary"]
    assert (summary["general.type"], summary["adapter.type"], summary["adapter.lora.alpha"]) == (
        "adapter",
        "lora",
        32.0,
    )
    assert "--outtype f16" in convert["adapter_command"]
    assert "--base" in convert["adapter_command"]
    # serving: ids re-read and mapped by path, complete lists, the server tokenises like HF
    assert [a["path"] for a in check["lora_adapters"]] == [convert["adapter_gguf"]]
    assert check["adapter_id"] == 0
    assert check["prompt_tokens_match"] is True
    on, off, empty = check["queries"]
    assert on["lora"] == [{"id": 0, "scale": 1.0}]
    assert SENTINEL_COMPLETION in on["content"]
    assert off["lora"] == [{"id": 0, "scale": 0.0}]
    assert SENTINEL_COMPLETION not in off["content"]
    # an empty list falls back to the global scale (1.0 on the pinned build, despite
    # --lora-init-without-apply), which is why every request carries the complete list
    expected = {1.0: "scale_1.0", 0.0: "scale_0.0"}[check["global_scales_at_start"][0]]
    assert empty["lora"] == []
    assert check["empty_list_behaves_like"] == expected
    assert report["llama_cpp_matches_pin"] is not False
    assert not (workdir / "api-key").exists()  # the run's key is gone


def test_bench_cpu_tiny_writes_a_capacity_file_marked_not_real(
    toolchain: tuple[Path, Path], tmp_path: Path
) -> None:
    from selflearning.cli import brainctl
    from selflearning.cli.schemas import load_capacity

    cpp, bin_dir = toolchain
    out = tmp_path / "capacity.yaml"
    code = brainctl.main(
        [
            "bench", "--cpu-tiny", "--runner", "local", "--steps", "1", "--first-token-runs", "3",
            "--threads", THREADS, "--llama-cpp-dir", str(cpp), "--llama-bin-dir", str(bin_dir),
            "--run-dir", str(tmp_path), "--out", str(out),
        ]
    )  # fmt: skip
    assert code == 0
    assert out.read_text(encoding="utf-8").startswith("# NOT REAL")
    capacity = load_capacity(out)
    assert capacity.real is False
    assert capacity.note
    assert "NOT a capacity measurement" in capacity.note
    tiny = capacity.models["tiny-random-llama"]
    assert tiny.train.seq1024.ok
    assert tiny.train.seq2048.ok
    assert tiny.train.lora_dtype == "fp32"
    assert tiny.serve.ctx == 4096
    assert tiny.serve.slots == 2
    assert tiny.restart_s > 0
    assert tiny.convert_s > 0
    assert capacity.night_responder.first_token_ms_p50 > 0
    print(json.dumps({"bench_cpu_tiny": capacity.model_dump(by_alias=True, mode="json")}))
