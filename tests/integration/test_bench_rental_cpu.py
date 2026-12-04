"""The test rental's bench options, for real, on CPU (slow).

- `brainctl bench --cpu-tiny` with everything run-test.sh asks for: longer sequence lengths,
  the backend and linear-attention comparisons (skipped here, with the reason: no GPU, no
  Gated-DeltaNet layer in a Llama), the gate throughput and the night estimate. The file
  must pass the capacity schema.
- The train phase on the tiny Qwen3.5 (Gated-DeltaNet layers): which linear-attention
  kernels it ran. This environment has neither fla nor causal-conv1d, so the report must
  say "torch fallback" and carry transformers' own warning as run-time evidence; with
  --linear-attn torch both packages are hidden first.

Skipped like the other slow tests without the trainer group or the llama.cpp build; a
failure with SL_REQUIRE_TOOLCHAIN=1 (tests/integration/conftest.py).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.slow
REPO = Path(__file__).resolve().parents[2]


def test_cpu_tiny_bench_with_the_rental_options(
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
            "--seqs", "512,1024,2048,4096", "--compare-backends", "--compare-linear-attn",
            "--gate-slots", "4,16", "--night-estimate", "--max-step-s", "600",
        ]
    )  # fmt: skip
    assert code == 0
    capacity = load_capacity(out)
    tiny = capacity.models["tiny-random-llama"]
    assert sorted(tiny.train.seqs()) == [512, 1024, 2048, 4096]
    assert all(s.ok for s in tiny.train.seqs().values())
    extra = tiny.train.model_extra or {}
    assert extra["seq_lengths"] == [512, 1024, 2048, 4096]
    assert extra["linear_attention"]["present"] is False  # a Llama
    variants = tiny.variants()
    assert "CUDA GPU" in (variants["unsloth"].skipped or "")
    assert "no Gated-DeltaNet" in (variants["peft-torch-linear-attn"].skipped or "")
    gates = tiny.gates()
    assert list(gates) == [2]  # the tiny CPU server's two slots
    assert gates[2].requests == 4
    assert gates[2].requests_per_s > 0
    night = tiny.night()
    assert night is not None
    assert night.possible
    assert (night.total_min or {}).keys() == {"600000", "3000000"}
    print(json.dumps({"gate": gates[2].model_dump(), "night": night.model_dump()}))


def _train(base: Path, out: Path, *extra: str) -> dict:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO) + (
        os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""
    )
    proc = subprocess.run(
        [sys.executable, "-m", "trainer", "bench", "--phase", "train", "--base-hf", str(base),
         "--device", "cpu", "--seq", "64,128", "--steps", "1", "--warmup-steps", "0",
         "--micro-batches", "2", "--no-save", "--out", str(out), *extra],
        cwd=REPO, env=env, capture_output=True, text=True, check=False, timeout=1200,
    )  # fmt: skip
    assert proc.returncode == 0, proc.stderr[-3000:]
    return json.loads(out.read_text(encoding="utf-8"))


def test_qwen35_train_reports_its_linear_attention_kernels(
    toolchain: tuple[Path, Path], tmp_path: Path
) -> None:
    import importlib.util

    from trainer.tiny import TinySpec, build_tiny_model

    base = build_tiny_model(tmp_path / "tiny-qwen35", TinySpec.qwen35())
    fla = importlib.util.find_spec("fla") is not None

    auto = _train(base, tmp_path / "auto.json")
    la = auto["linear_attention"]
    assert la["present"] is True
    assert la["layers"] == 3  # the tiny model's three Gated-DeltaNet layers
    assert la["mode"] == "auto"
    assert la["blocked_packages"] == []
    if not fla:
        assert (la["chunk"], la["conv"], la["fast_path"]) == ("torch", "torch", "none")
        # transformers' own warning: the slow path really ran
        assert "chunk_gated_delta_rule" in la["fallback_warnings"]
    assert auto["seq_lengths"] == [64, 128]
    assert auto["train"]["seq128"]["ok"] is True

    forced = _train(base, tmp_path / "torch.json", "--linear-attn", "torch")
    la = forced["linear_attention"]
    assert la["blocked_packages"] == ["fla", "causal_conv1d"]
    assert (la["chunk"], la["fast_path"]) == ("torch", "none")
    assert la["mode"] == "torch"
    print(json.dumps({"auto": auto["linear_attention"], "torch": la}, default=str)[:2000])


def _failing_beyond(monkeypatch: pytest.MonkeyPatch, limit: int) -> None:
    """Every forward pass longer than `limit` tokens fails as a kernel error would (not a
    torch.OutOfMemoryError)."""
    import trainer.train as ttrain

    original = ttrain.load_with_lora

    def load(*args: object, **kwargs: object) -> object:
        loaded = original(*args, **kwargs)
        inner = loaded.model.forward

        def forward(*a: object, **kw: object) -> object:
            ids = kw.get("input_ids")
            if ids is not None and ids.shape[1] > limit:  # type: ignore[attr-defined]
                raise RuntimeError(f"fake kernel failure at {ids.shape[1]} tokens\nmore detail")  # type: ignore[attr-defined]
            return inner(*a, **kw)

        loaded.model.forward = forward
        return loaded

    monkeypatch.setattr(ttrain, "load_with_lora", load)


def _train_in_process(base: Path, work: Path, seqs: str) -> tuple[int, dict]:
    import argparse

    from trainer import bench as tbench

    parser = argparse.ArgumentParser()
    tbench.add_arguments(parser)
    out = work / "train.json"
    args = parser.parse_args(
        ["--phase", "train", "--out", str(out), "--base-hf", str(base), "--workdir", str(work),
         "--device", "cpu", "--seq", seqs, "--steps", "1", "--warmup-steps", "0",
         "--micro-batches", "2", "--threads", "2"]
    )  # fmt: skip
    rc = tbench.run(args)
    return rc, json.loads(out.read_text(encoding="utf-8"))


def test_a_long_length_that_fails_keeps_the_shorter_ones(
    toolchain: tuple[Path, Path], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from trainer.tiny import build_tiny_model

    base = build_tiny_model(tmp_path / "tiny")
    _failing_beyond(monkeypatch, 2048)
    work = tmp_path / "long"
    work.mkdir()
    rc, result = _train_in_process(base, work, "64,2048,2304,2560")
    assert rc == 0, result.get("error")
    train = result["train"]
    assert train["seq64"]["ok"] is True
    assert train["seq2048"]["ok"] is True
    assert train["seq2304"]["ok"] is False
    assert train["seq2304"]["error"] == "RuntimeError: fake kernel failure at 2304 tokens"
    assert train["seq2560"]["skipped"] == "seq 2304 failed (RuntimeError)"
    # the adapter was saved before the lengths beyond the contract, so it is there
    assert result["adapter"]
    assert (work / "bench-adapter" / "adapter_model.safetensors").is_file()
    assert result["batch_rows"] == 1


def test_a_contract_length_that_fails_fails_the_phase(
    toolchain: tuple[Path, Path], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """At 2048 or fewer tokens a non-OOM error is the backend's failure: the phase fails
    (brainctl then repeats it with plain PEFT) and the report keeps what was measured."""
    from trainer.tiny import build_tiny_model

    base = build_tiny_model(tmp_path / "tiny")
    _failing_beyond(monkeypatch, 64)
    work = tmp_path / "short"
    work.mkdir()
    rc, failure = _train_in_process(base, work, "64,128")
    assert rc == 1
    assert failure["error"].startswith("RuntimeError: fake kernel failure at 128 tokens")
    assert failure["backend"] == "peft"
    assert failure["train"]["seq64"]["ok"] is True  # measured before the failure
    assert "seq128" not in failure["train"]
    assert failure["load_s"] > 0


def test_batched_without_checkpointing_on_cpu(toolchain: tuple[Path, Path], tmp_path: Path) -> None:
    """--batch-rows 4 --micro-batches 4 --gradient-checkpointing off: 16 rows a step as the
    nightly setup, with the checkpointing really off (the functions bound say so)."""
    from trainer.tiny import build_tiny_model

    base = build_tiny_model(tmp_path / "tiny")
    result = _train(base, tmp_path / "batched.json", "--batch-rows", "4",
                    "--gradient-checkpointing", "off")  # fmt: skip
    seq = result["train"]["seq128"]
    assert seq["ok"] is True
    assert (seq["batch_rows"], seq["micro_batches"]) == (4, 2)
    # 8 rows of 128 tokens a step; step_time_s is rounded to 1 ms, tokens_per_s is not
    assert 128 * 8 / seq["tokens_per_s"] == pytest.approx(seq["step_time_s"], abs=0.0006)
    assert result["gradient_checkpointing"]["enabled"] is False
    assert result["gradient_checkpointing"]["mode"].startswith("off")
    nightly = _train(base, tmp_path / "nightly.json")
    assert nightly["gradient_checkpointing"]["enabled"] is True
