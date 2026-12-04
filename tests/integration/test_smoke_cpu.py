"""The M0 cloud proof: the real LoRA smoke test on a tiny CPU model (slow).

It builds the tiny random Llama with a locally trained SentencePiece tokenizer (nothing is
downloaded), then runs `brainctl smoke-test` with the local runner: a PEFT LoRA trained
20 steps on ping -> pong-7f3a, the pinned convert_lora_to_gguf.py --base --outtype f16 (then
fitted to the base GGUF), and a CPU llama-server with --lora-init-without-apply behind an
API key. The sentinel must appear at scale 1.0 and not at 0.0. The Qwen3.5 path
(Gated-DeltaNet layers, fused base tensors) is tests/integration/test_qwen35_lora.py.

The tiny model uses TINY_SMOKE_LR (trainer/tiny.py explains why it is higher than the
default for real bases); the step count stays 20.

Skipped, with the reason, when the trainer group or the llama.cpp CPU build is missing;
a failure instead with SL_REQUIRE_TOOLCHAIN=1 (tests/integration/conftest.py).
Run: uv sync --group trainer && SL_REQUIRE_TOOLCHAIN=1 uv run pytest -m slow -s tests/integration
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.slow


@pytest.mark.parametrize("fmt", ["chat", "raw"])
def test_smoke_test_passes_on_cpu(
    fmt: str,
    tiny_model: Path,
    toolchain: tuple[Path, Path],
    threads: str,
    convert_python_args: list[str],
    tmp_path: Path,
) -> None:
    from selflearning.cli import brainctl
    from trainer import SENTINEL_COMPLETION, SMOKE_STEPS
    from trainer.tiny import TINY_SMOKE_LR

    cpp, bin_dir = toolchain
    workdir = tmp_path / f"smoke-{fmt}"
    code = brainctl.main(
        [
            "smoke-test", "--runner", "local", "--base-hf", str(tiny_model), "--format", fmt,
            "--lr", str(TINY_SMOKE_LR), "--threads", threads, "--llama-cpp-dir", str(cpp),
            "--llama-bin-dir", str(bin_dir), "--run-dir", str(tmp_path), "--workdir", str(workdir),
            *convert_python_args,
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
    checkpointing = train["result"]["gradient_checkpointing"]
    assert checkpointing["enabled"] is True
    assert checkpointing["mode"].startswith("transformers")
    # conversion with the pinned converter, then the fit: a Llama has no fused tensors, so
    # the adapter is the converter's file as it is, and every pair maps 1:1
    summary = convert["adapter_gguf_summary"]
    assert (summary["general.type"], summary["adapter.type"], summary["adapter.lora.alpha"]) == (
        "adapter",
        "lora",
        32.0,
    )
    assert "--outtype f16" in convert["adapter_command"]
    assert "--base" in convert["adapter_command"]
    fit = convert["adapter_fit"]
    assert fit["rewritten"] is False
    assert fit["fused_tensors"] == {}
    assert fit["pairs_kept"] == 2 * 7  # 2 layers x 7 linear modules
    assert summary["n_tensors"] == 2 * fit["pairs_kept"]
    assert not (workdir / "adapter.f16.unfitted.gguf").exists()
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
    # both the converters and the llama-server binary that served the test are the pin
    assert report["llama_cpp_matches_pin"] is True
    assert report["llama_cpp"]["converter_matches_pin"] is True
    assert report["llama_cpp"]["server_matches_pin"] is True
    assert not (workdir / "api-key").exists()  # the run's key is gone


def test_bench_cpu_tiny_writes_a_capacity_file_marked_not_real(
    toolchain: tuple[Path, Path], threads: str, tmp_path: Path
) -> None:
    from selflearning.cli import brainctl
    from selflearning.cli.schemas import load_capacity

    cpp, bin_dir = toolchain
    out = tmp_path / "capacity.yaml"
    code = brainctl.main(
        [
            "bench", "--cpu-tiny", "--runner", "local", "--steps", "1", "--first-token-runs", "3",
            "--threads", threads, "--llama-cpp-dir", str(cpp), "--llama-bin-dir", str(bin_dir),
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
    extra = tiny.train.model_extra or {}
    assert extra["backend"] == "peft"
    assert extra["gradient_checkpointing"]["enabled"] is True
    assert tiny.serve.ctx == 4096
    assert tiny.serve.slots == 2
    assert tiny.restart_s > 0
    assert tiny.convert_s > 0
    assert capacity.night_responder.first_token_ms_p50 > 0
    print(json.dumps({"bench_cpu_tiny": capacity.model_dump(by_alias=True, mode="json")}))
