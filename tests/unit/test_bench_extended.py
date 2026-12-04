"""The bench's additions for the test rental: sequence lengths, the PEFT-vs-Unsloth and
fast-path comparisons, gate throughput, the night estimate, the capacity schema's new
parts, the Gated-DeltaNet kernel inspection and the smoke test's PEFT fallback on the local
runner. None of it needs torch."""

from __future__ import annotations

import argparse
import copy
import functools
import json
import logging
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from selflearning.cli import brainctl, smoke_cmd
from selflearning.cli.bench_cmd import (
    Bench,
    BenchOptions,
    gpu_summary,
    night_estimate,
    parse_counts,
    parse_seqs,
    step_time_ratios,
)
from selflearning.cli.schemas import SchemaError, dump_capacity, load_capacity, validate_capacity
from trainer import bench as tbench
from trainer import fastpath

# --------------------------------------------------------------------------- options


def test_parse_seqs_keeps_the_contract() -> None:
    assert parse_seqs("1024,2048") == (1024, 2048)
    assert parse_seqs("512,1024,2048,4096,8192") == (512, 1024, 2048, 4096, 8192)
    for bad, message in (
        ("2048,4096", "must include 1024 and 2048"),
        ("1024,4096", "must include"),
        ("2048,1024", "ascending"),
        ("1024,1024,2048", "unique"),
        ("1024,x", "integers"),
        ("", "unique positive"),
    ):
        with pytest.raises(ValueError, match=message):
            parse_seqs(bad)


def test_parse_counts() -> None:
    assert parse_counts("4,16", "--gate-slots") == (4, 16)
    assert parse_counts("none", "--gate-slots") == ()
    for bad in ("0", "4,4", "four"):
        with pytest.raises(ValueError, match="--gate-slots"):
            parse_counts(bad, "--gate-slots")


def test_trainer_parse_seqs() -> None:
    assert tbench.parse_seqs("1024,2048,8192") == [1024, 2048, 8192]
    for bad in ("2048,1024", "0,1024", "a", ""):
        with pytest.raises(ValueError, match="sequence lengths"):
            tbench.parse_seqs(bad)


RENTAL_FLAGS = [
    "--runner", "local", "--tier", "g24", "--run-dir", "/r", "--models-dir", "/m",
    "--python", "/t/python", "--convert-python", "/c/python", "--llama-bin-dir", "/l/bin",
    "--llama-cpp-dir", "/l", "--seqs", "1024,2048,4096,8192", "--compare-backends",
    "--compare-linear-attn", "--gate-slots", "4,16", "--night", "none", "--night-estimate",
    "--max-step-s", "600",
]  # fmt: skip


def test_dry_run_bench_with_the_rental_options(capsys: pytest.CaptureFixture[str]) -> None:
    assert brainctl.main(["--dry-run", "bench", *RENTAL_FLAGS]) == 0
    commands = [line[2:] for line in capsys.readouterr().out.splitlines() if line.startswith("$ ")]
    # per model: train, PEFT comparison, torch-linear-attention comparison, convert, server,
    # serve client, gate -np 4 (the same server), restarted server, -np 16 server and client
    assert len(commands) == 2 * 10
    trains = [c for c in commands if "--phase train" in c]
    assert len(trains) == 6
    primary, peft, torch_la = trains[:3]
    assert primary.startswith("/t/python -m trainer bench --phase train")
    assert "--seq 1024,2048,4096,8192" in primary
    assert "--max-step-s 600" in primary
    assert "--no-save" not in primary
    assert "--backend peft" in peft
    assert "train-peft.json" in peft
    assert "--no-save" in peft
    assert "--linear-attn torch" in torch_la
    assert "--steps 1" in torch_la
    assert "train-unsloth-torch-linear-attn.json" in torch_la
    servers = [c for c in commands if c.startswith("/l/bin/llama-server")]
    assert len(servers) == 6  # main, restart, -np 16, per model
    assert any("-c 65536 -np 16" in s for s in servers)
    gates = [c for c in commands if "--phase gate" in c]
    assert any("--concurrency 4 --requests 32" in g for g in gates)
    assert any("--concurrency 16 --requests 128" in g for g in gates)
    assert all("--prompt-tokens 512 --gen-tokens 48" in g for g in gates)
    assert not any("--phase night" in c for c in commands)  # --night none


@pytest.mark.parametrize(
    ("flags", "message"),
    [
        (["--seqs", "4096"], "must include 1024 and 2048"),
        (["--gate-slots", "0"], "--gate-slots"),
        (["--night-tokens", "x"], "--night-tokens"),
        (["--compare-steps", "0"], "--compare-steps must be positive"),
    ],
)
def test_bad_bench_options_fail_before_anything_runs(
    flags: list[str], message: str, capsys: pytest.CaptureFixture[str]
) -> None:
    code = brainctl.main(["--dry-run", "bench", "--runner", "local", "--tier", "g24", *flags])
    assert code == 1
    captured = capsys.readouterr()
    assert message in captured.err
    assert "$ " not in captured.out


def test_night_none_parses() -> None:
    assert brainctl._night_candidates("none") == ()
    assert brainctl._night_candidates("None") == ()


# --------------------------------------------------------------------------- comparisons


def _bench(**kw: Any) -> Bench:
    opts = BenchOptions(
        models=["m"],
        models_dir=Path("/m"),
        run_root=Path("/r"),
        out=Path("/o"),
        tier="g24",
        compare_backends=True,
        compare_linear_attn=True,
        **kw,
    )
    runner = SimpleNamespace(kind="local", dry_run=False, llama=None, out=print)
    return Bench(runner, opts)  # type: ignore[arg-type]


def _primary(backend: str = "unsloth", **kw: Any) -> dict[str, Any]:
    primary: dict[str, Any] = {
        "backend": backend,
        "resolved": {"backend": backend, "device": "cuda", "notes": []},
        "linear_attention": {"present": True, "chunk": "fla"},
    }
    primary.update(kw)
    return primary


def _plan(bench: Bench, primary: dict[str, Any], notes: dict[str, Any] | None = None) -> dict:
    plan = bench.variant_plan(primary, notes or {})
    return {v.name: (v.backend, v.linear_attn, v.steps, v.reason) for v in plan}


def test_variant_plan_on_a_gpu_with_unsloth() -> None:
    plan = _plan(_bench(compare_steps=2), _primary())
    assert plan == {
        "peft": ("peft", "auto", 3, None),
        "unsloth-torch-linear-attn": ("unsloth", "torch", 2, None),
    }


def test_variant_plan_with_the_batched_setup() -> None:
    bench = _bench(compare_batch=4)
    (batched,) = [v for v in bench.variant_plan(_primary(), {}) if "batch" in v.name]
    assert batched.name == "unsloth-batch4-no-checkpointing"
    assert (batched.backend, batched.batch_rows, batched.checkpointing) == ("unsloth", 4, False)
    assert batched.reason is None
    # after an Unsloth failure the batched run uses the backend that was measured
    names = [v.name for v in bench.variant_plan(_primary("peft"), {"backend_fallback": "x"})]
    assert "peft-batch4-no-checkpointing" in names
    args = bench._train_args(
        Path("/h"), Path("/w"), "unsloth", 0.0, out=Path("/w/t.json"), save=False,
        batch_rows=4, checkpointing=False,
    )  # fmt: skip
    joined = " ".join(args)
    assert "--batch-rows 4 --micro-batches 4" in joined  # still 16 rows a step
    assert "--gradient-checkpointing off" in joined
    assert "--no-save" in joined
    plain = " ".join(bench._train_args(Path("/h"), Path("/w"), "unsloth", 0.0))
    assert "--batch-rows" not in plain
    assert "--gradient-checkpointing" not in plain


def test_compare_batch_values() -> None:
    from selflearning.cli.bench_cmd import check_batch_rows

    assert [check_batch_rows(n) for n in (0, 1, 2, 4, 8, 16)] == [0, 1, 2, 4, 8, 16]
    for bad in (3, 5, 32, -4):
        with pytest.raises(ValueError, match="--compare-batch"):
            check_batch_rows(bad)


def test_dry_run_bench_with_the_batched_comparison(capsys: pytest.CaptureFixture[str]) -> None:
    flags = [*RENTAL_FLAGS, "--compare-batch", "4"]
    assert brainctl.main(["--dry-run", "bench", *flags]) == 0
    commands = [line[2:] for line in capsys.readouterr().out.splitlines() if line.startswith("$ ")]
    trains = [c for c in commands if "--phase train" in c]
    assert len(trains) == 2 * 4  # per model: primary, PEFT, torch fallback, batched
    batched = [c for c in trains if "train-unsloth-batch4-no-checkpointing.json" in c]
    assert len(batched) == 2
    assert all(
        "--batch-rows 4 --micro-batches 4 --gradient-checkpointing off" in c for c in batched
    )
    assert all("--no-save" in c for c in batched)


def test_bad_compare_batch_fails_before_anything_runs(capsys: pytest.CaptureFixture[str]) -> None:
    code = brainctl.main(["--dry-run", "bench", "--runner", "local", "--tier", "g24",
                          "--compare-batch", "3"])  # fmt: skip
    assert code == 1
    captured = capsys.readouterr()
    assert "--compare-batch" in captured.err
    assert "$ " not in captured.out


def test_variant_plan_says_why_a_comparison_is_skipped() -> None:
    no_unsloth = _primary(
        "peft",
        resolved={"backend": "peft", "device": "cuda", "notes": ["unsloth is not installed here"]},
    )
    assert "not installed" in _plan(_bench(), no_unsloth)["unsloth"][3]
    cpu = _primary("peft", resolved={"backend": "peft", "device": "cpu", "notes": []})
    assert "CUDA GPU" in _plan(_bench(), cpu)["unsloth"][3]
    fell_back = _plan(_bench(), _primary("peft"), {"backend_fallback": "..."})
    assert "already failed" in fell_back["unsloth"][3]
    llama = _primary(linear_attention={"present": False})
    assert "no Gated-DeltaNet" in _plan(_bench(), llama)["unsloth-torch-linear-attn"][3]
    slow_already = _primary(linear_attention={"present": True, "chunk": "torch"})
    assert "already used the torch" in _plan(_bench(), slow_already)["unsloth-torch-linear-attn"][3]
    assert _plan(_bench(), {}) == {  # a dry run knows nothing yet: plan everything
        "peft": ("peft", "auto", 3, None),
        "unsloth-torch-linear-attn": ("unsloth", "torch", 1, None),
    }


class VariantRunner:
    """Writes each comparison's result file as the trainer would."""

    kind = "local"
    dry_run = False
    llama = None

    def __init__(self, results: dict[str, tuple[int, dict[str, Any]]]) -> None:
        self.results = results
        self.lines: list[str] = []

    def run_job(self, job: str, args: list[str], **kwargs: Any) -> int:
        out = Path(args[args.index("--out") + 1])
        rc, data = self.results[out.name]
        out.write_text(json.dumps(data), encoding="utf-8")
        return rc

    def out(self, line: str) -> None:
        self.lines.append(line)


def _seq(step: float) -> dict[str, Any]:
    return {
        "peak_vram_mib": 9000,
        "step_time_s": step,
        "ok": True,
        "tokens_per_s": 2048 * 16 / step,
    }


def test_variants_record_results_failures_and_ratios(tmp_path: Path) -> None:
    primary = _primary(train={"seq1024": _seq(10.0), "seq2048": _seq(20.0)})
    runner = VariantRunner(
        {
            "train-peft.json": (
                0,
                {
                    "backend": "peft",
                    "train": {"seq1024": _seq(15.0), "seq2048": _seq(31.0)},
                    "linear_attention": {
                        "present": True,
                        "chunk": "fla",
                        "fast_path": "partial",
                        "classes": {},
                    },
                },
            ),
            "train-unsloth-torch-linear-attn.json": (1, {"error": "OutOfMemoryError: ..."}),
        }
    )
    bench = _bench()
    bench.runner = runner  # type: ignore[assignment]
    out = bench.variants("m", Path("/h"), tmp_path, [], primary, {})
    assert out["peft"]["seq2048"]["step_time_s"] == 31.0
    assert out["peft"]["step_time_ratio_vs_train"] == {"seq1024": 1.5, "seq2048": 1.55}
    assert out["peft"]["linear_attention"]["fast_path"] == "partial"
    assert out["unsloth-torch-linear-attn"] == {
        "backend": "unsloth",
        "error": "OutOfMemoryError: ...",
    }
    assert any("comparison unsloth-torch-linear-attn failed" in line for line in runner.lines)


def test_variants_record_the_batched_setup(tmp_path: Path) -> None:
    primary = _primary(train={"seq1024": _seq(10.0), "seq2048": _seq(20.0)})
    batched = {
        "backend": "unsloth",
        "train": {"seq1024": _seq(6.0), "seq2048": _seq(12.0)},
        "gradient_checkpointing": {"mode": "off: ...", "enabled": False, "functions": []},
    }
    runner = VariantRunner({"train-unsloth-batch4-no-checkpointing.json": (0, batched)})
    bench = Bench(runner, BenchOptions(models=["m"], models_dir=Path("/m"), run_root=Path("/r"),
                                       out=Path("/o"), tier="g24", compare_batch=4))  # fmt: skip
    out = bench.variants("m", Path("/h"), tmp_path, [], primary, {})
    variant = out["unsloth-batch4-no-checkpointing"]
    assert (variant["batch_rows"], variant["micro_batches"]) == (4, 4)
    assert variant["step_time_ratio_vs_train"] == {"seq1024": 0.6, "seq2048": 0.6}
    assert variant["gradient_checkpointing"]["enabled"] is False
    assert "note" not in variant
    # a backend that kept its checkpointing on anyway: said so, not hidden behind the name
    batched["gradient_checkpointing"]["enabled"] = True
    out = bench.variants("m", Path("/h"), tmp_path, [], primary, {})
    assert "may not have switched it off" in out["unsloth-batch4-no-checkpointing"]["note"]


def test_only_a_failure_at_the_contract_lengths_counts_as_unsloth_s(tmp_path: Path) -> None:
    """trainer/bench.py writes the lengths measured before a failure: a run that got through
    1024 and 2048 failed at something else, and is not repeated with plain PEFT."""
    bench = _bench()
    out = tmp_path / "train.json"
    out.write_text(json.dumps({"backend": "unsloth", "error": "RuntimeError: x"}), "utf-8")
    assert bench._unsloth_failed(out, "unsloth") is True  # at load time
    out.write_text(json.dumps({"backend": "unsloth", "error": "RuntimeError: x",
                               "train": {"seq1024": _seq(4.0)}}), "utf-8")  # fmt: skip
    assert bench._unsloth_failed(out, "unsloth") is True  # at 2048
    reached = {"seq1024": _seq(4.0), "seq2048": {"ok": False, "error": "out of memory"}}
    out.write_text(json.dumps({"backend": "unsloth", "error": "RuntimeError: x",
                               "train": reached}), "utf-8")  # fmt: skip
    assert bench._unsloth_failed(out, "unsloth") is False  # after the contract's lengths
    out.write_text(json.dumps({"backend": "peft", "error": "RuntimeError: x"}), "utf-8")
    assert bench._unsloth_failed(out, "unsloth") is False


class GateRunner:
    """run_host for the gate phase: writes what trainer/bench.py would (a result or a
    failure report) and returns its exit code."""

    kind = "local"
    dry_run = False
    llama = None

    def __init__(self, rc: int, data: dict[str, Any] | None) -> None:
        self.rc, self.data = rc, data
        self.lines: list[str] = []

    def run_host(self, args: list[str]) -> int:
        if self.data is not None:
            Path(args[args.index("--out") + 1]).write_text(json.dumps(self.data), "utf-8")
        return self.rc

    def out(self, line: str) -> None:
        self.lines.append(line)


GATE_RESULT = {"phase": "gate", "slots": 16, "requests": 128, "requests_per_s": 6.0,
               "gen_tokens_per_s": 288.0, "latency_ms_p50": 2500.0, "latency_ms_p95": 3100.0,
               "lora": [{"id": 0, "scale": 1.0}]}  # fmt: skip


@pytest.mark.parametrize(
    ("rc", "data", "error"),
    [
        (1, {"phase": "gate", "error": "RuntimeError: gate run: 3 of 128 requests failed"},
         "3 of 128 requests failed"),
        (1, None, "exit code 1"),  # it died before writing anything
        (0, {"phase": "gate", "error": "ValueError: odd"}, "ValueError: odd"),
    ],
)  # fmt: skip
def test_a_failed_gate_is_recorded_not_fatal(
    tmp_path: Path, rc: int, data: dict[str, Any] | None, error: str
) -> None:
    runner = GateRunner(rc, data)
    bench = Bench(runner, BenchOptions(models=["m"], models_dir=Path("/m"), run_root=Path("/r"),
                                       out=Path("/o"), tier="g24"))  # type: ignore[arg-type]  # fmt: skip
    entry = bench.gate("m", tmp_path, "http://x", tmp_path / "key", "/a.gguf", 16)
    assert entry["slots"] == 16
    assert error in entry["error"]
    assert any("gate at -np 16 failed (recorded" in line for line in runner.lines)
    ok = Bench(GateRunner(0, GATE_RESULT), bench.opts)  # type: ignore[arg-type]
    measured = ok.gate("m", tmp_path, "http://x", tmp_path / "key", "/a.gguf", 16)
    assert measured["requests_per_s"] == 6.0
    assert "lora" not in measured
    assert "phase" not in measured


class ModelRunner:
    """Every job of Bench.model, as the trainer and llama-server would answer: the train,
    convert and serve phases succeed; the gate on the main server fails one request; the
    -np 16 server does not start."""

    kind = "local"
    dry_run = False

    def __init__(self) -> None:
        import trainer.llama as llama

        self.llama = llama
        self.lines: list[str] = []
        self.started: list[int] = []

    def run_job(self, job: str, args: list[str], **kwargs: Any) -> int:
        out = Path(args[args.index("--out") + 1])
        if job == "train":
            data = {"backend": "unsloth", "lora_dtype": "bf16", "load_s": 41.5,
                    "train": {"seq1024": _seq(4.0), "seq2048": _seq(8.0)}}  # fmt: skip
        else:
            data = {"convert_s": 12.0}
        out.write_text(json.dumps(data), "utf-8")
        return 0

    def start_server(self, spec: Any, **kwargs: Any) -> Any:
        if spec.parallel == 16:
            raise self.llama.ServerError("llama-server exited: failed to allocate the KV cache")
        self.started.append(spec.parallel)
        return SimpleNamespace(url="http://127.0.0.1:1", start_s=2.0, stop=lambda: 0.5)

    def run_host(self, args: list[str]) -> int:
        out = Path(args[args.index("--out") + 1])
        if "serve" in args:
            out.write_text(json.dumps({"prompt_tokens_per_s": 900.0, "gen_tokens_per_s": 40.0,
                                       "first_token_ms_p50": 80.0, "first_token_ms_p95": 95.0,
                                       "prompt_tokens": 1024,
                                       "gen_tokens_per_s_all_slots": 120.0}), "utf-8")  # fmt: skip
            return 0
        out.write_text(json.dumps({"phase": "gate", "error": "RuntimeError: gate run: 1 of 32 "
                                   "requests failed: timed out"}), "utf-8")  # fmt: skip
        return 1

    def out(self, line: str) -> None:
        self.lines.append(line)


def test_a_model_bench_survives_its_gate_failures(tmp_path: Path) -> None:
    runner = ModelRunner()
    opts = BenchOptions(models=["m"], models_dir=tmp_path, run_root=tmp_path / "run",
                        out=tmp_path / "capacity.yaml", tier="g48", gate_slots=(4, 16))  # fmt: skip
    entry = Bench(runner, opts).model("m", tmp_path / "hf", tmp_path / "m.gguf", [], None)  # type: ignore[arg-type]
    assert entry["gate"]["np4"] == {
        "slots": 4,
        "error": "RuntimeError: gate run: 1 of 32 requests failed: timed out",
    }
    assert entry["gate"]["np16"]["slots"] == 16
    assert "did not start" in entry["gate"]["np16"]["error"]
    assert "KV cache" in entry["gate"]["np16"]["error"]
    assert entry["restart_s"] == 2.5  # the restart was still measured after the failed gate
    assert entry["train"]["load_s"] == 41.5
    assert runner.started == [4, 4]  # the main server and its restart
    assert sum("recorded, the bench goes on" in line for line in runner.lines) == 2
    from selflearning.cli.schemas import ModelBench

    ModelBench.model_validate(entry)  # a failed gate is a valid part of the file


def test_step_time_ratios_skips_unmeasured_lengths() -> None:
    variant = {"seq1024": _seq(12.0), "seq2048": {"ok": False, "step_time_s": None}, "x": 1}
    assert step_time_ratios(variant, {"seq1024": _seq(10.0), "seq2048": _seq(20.0)}) == {
        "seq1024": 1.2
    }


# --------------------------------------------------------------------------- night estimate


def _entry() -> dict[str, Any]:
    return {
        "train": {
            "seq1024": {"ok": True, "step_time_s": 4.0, "tokens_per_s": 4096.0},
            "seq2048": {"ok": True, "step_time_s": 8.192, "tokens_per_s": 4000.0},
            "seq4096": {"ok": True, "step_time_s": 20.0, "tokens_per_s": 3276.8},
        },
        "gate": {
            "np4": {"requests_per_s": 2.0, "slots": 4},
            "np16": {"requests_per_s": 5.0, "slots": 16},
        },
        "convert_s": 30.0,
        "restart_s": 15.0,
    }


def test_night_estimate_arithmetic() -> None:
    est = night_estimate(_entry(), tokens=(600_000, 3_000_000), gate_requests=7000, seq=2048)
    assert est["estimate"] is True
    assert est["possible"] is True
    assert est["basis_seq"] == 2048
    assert est["train_min"] == {"600000": 2.5, "3000000": 12.5}
    assert est["gate_min"] == {"np4": 58.3, "np16": 23.3}
    assert (est["convert_min"], est["restart_min"]) == (0.5, 0.5)
    assert est["total_min"] == {"600000": 26.8, "3000000": 36.8}  # with the faster gate
    assert est["assumptions"]["gate_requests"] == 7000


def test_night_estimate_falls_back_to_a_shorter_length() -> None:
    entry = _entry()
    entry["train"]["seq2048"] = {"ok": False, "step_time_s": None, "error": "out of memory"}
    est = night_estimate(entry)
    assert est["basis_seq"] == 1024
    assert "did not fit" in est["note"]
    entry["train"]["seq1024"] = {"ok": False, "step_time_s": None}
    est = night_estimate(entry)
    assert est["possible"] is False
    assert "no training length" in est["reason"]
    del entry["gate"]
    entry["train"]["seq1024"] = {"ok": True, "step_time_s": 4.0, "micro_batches": 16}
    est = night_estimate(entry)  # an old entry without tokens_per_s: from the step time
    assert est["train_tokens_per_s"] == 4096.0
    assert est["gate_included"] is False


def test_night_estimate_with_the_batched_setup() -> None:
    entry = _entry()
    entry["train_variants"] = {
        "unsloth-batch4-no-checkpointing": {
            "backend": "unsloth",
            "seq2048": {"ok": True, "step_time_s": 4.096, "tokens_per_s": 8000.0},
        }
    }
    est = night_estimate(entry, tokens=(600_000, 3_000_000), seq=2048)
    assert est["train_min"] == {"600000": 2.5, "3000000": 12.5}  # the nightly setup
    assert est["train_min_batched"] == {"600000": 1.2, "3000000": 6.2}  # twice as fast
    assert est["batched"] == {
        "variant": "unsloth-batch4-no-checkpointing",
        "batch_rows": 4,
        "gradient_checkpointing": False,
        "train_tokens_per_s": 8000.0,
    }
    assert est["total_min"] == {"600000": 26.8, "3000000": 36.8}  # unchanged: the slow side
    entry["train_variants"]["unsloth-batch4-no-checkpointing"]["note"] = "kept on"
    assert night_estimate(entry)["batched"]["caveat"] == "kept on"
    # the batched setup did not fit at the basis length: said so, no minutes
    entry["train_variants"]["unsloth-batch4-no-checkpointing"]["seq2048"] = {
        "ok": False, "step_time_s": None, "error": "out of memory"}  # fmt: skip
    est = night_estimate(entry)
    assert "train_min_batched" not in est
    assert est["batched"]["note"] == "did not fit at seq 2048"
    entry["train_variants"]["unsloth-batch4-no-checkpointing"] = {"backend": "unsloth",
                                                                  "error": "boom"}  # fmt: skip
    assert night_estimate(entry)["batched"]["note"] == "not measured: boom"


def test_night_estimate_rate_from_an_old_batched_entry() -> None:
    entry = _entry()
    entry["train"]["seq2048"] = {"ok": True, "step_time_s": 4.0, "micro_batches": 4,
                                 "batch_rows": 4}  # fmt: skip
    assert night_estimate(entry)["train_tokens_per_s"] == 8192.0  # 2048 x 16 rows / 4 s


def test_gpu_summary_power_limit_fallback() -> None:
    gpu = {"index": 0, "name": "NVIDIA H200", "memory_total_mib": 143771.0, "power_limit_w": None,
           "power_default_limit_w": 700.0}  # fmt: skip
    entry = gpu_summary([gpu], {}, None)
    assert entry["power_limit_w"] == 700.0
    assert "default" in entry["power_limit_source"]
    gpu["power_default_limit_w"] = None
    assert gpu_summary([gpu], {}, None)["power_limit_source"] == "not readable"
    gpu["power_limit_w"] = 600.0
    assert gpu_summary([gpu], {}, None)["power_limit_source"] == "power.limit"


# --------------------------------------------------------------------------- schema


def _rental_doc(capacity_doc: dict[str, Any]) -> dict[str, Any]:
    doc = copy.deepcopy(capacity_doc)
    entry = doc["qwen3.5-2b"]
    entry["train"]["seq4096"] = {"peak_vram_mib": 20000, "step_time_s": 40.0, "ok": True}
    entry["train"]["seq8192"] = {"peak_vram_mib": None, "step_time_s": None, "ok": False,
                                 "skipped": "seq 4096 ran out of memory"}  # fmt: skip
    entry["train_variants"] = {
        "peft": {"backend": "peft", "seq1024": {"peak_vram_mib": 8000, "step_time_s": 14.0,
                 "ok": True}},
        "unsloth-torch-linear-attn": {"backend": "unsloth", "skipped": "fla is not active"},
        "x": {"backend": "unsloth", "error": "OutOfMemoryError"},
    }  # fmt: skip
    entry["gate"] = {
        "np4": {"slots": 4, "requests": 32, "requests_per_s": 2.5, "gen_tokens_per_s": 120.0,
                "latency_ms_p50": 1500.0, "latency_ms_p95": 1900.0},
        "np16": {"slots": 16, "requests": 128, "requests_per_s": 6.0, "gen_tokens_per_s": 288.0,
                 "latency_ms_p50": 2500.0, "latency_ms_p95": 3100.0},
    }  # fmt: skip
    entry["night_estimate"] = night_estimate(_entry())
    doc["rental"] = {"provider": "RunPod", "price_usd_per_hour": 0.74}
    return doc


def test_capacity_with_the_rental_parts(capacity_doc: dict[str, Any], tmp_path: Path) -> None:
    capacity = validate_capacity(_rental_doc(capacity_doc))
    bench = capacity.models["qwen3.5-2b"]
    assert sorted(bench.train.seqs()) == [1024, 2048, 4096, 8192]
    assert bench.train.seqs()[8192].ok is False
    assert sorted(bench.gates()) == [4, 16]
    assert bench.variants()["unsloth-torch-linear-attn"].skipped
    assert bench.night() is not None
    path = tmp_path / "capacity.yaml"
    dump_capacity(capacity, path)
    text = path.read_text(encoding="utf-8")
    assert text.index("rental:") < text.index("qwen3.5-2b:")
    assert load_capacity(path).model_dump(by_alias=True) == capacity.model_dump(by_alias=True)


def test_a_failed_gate_is_a_valid_part_of_the_file(capacity_doc: dict[str, Any]) -> None:
    doc = _rental_doc(capacity_doc)
    doc["qwen3.5-2b"]["gate"]["np16"] = {"slots": 16, "error": "llama-server -np 16 did not start"}
    gates = validate_capacity(doc).models["qwen3.5-2b"].gates()
    assert gates[16].error is not None
    assert gates[16].requests_per_s is None
    assert gates[4].requests_per_s == 2.5
    doc["qwen3.5-2b"]["gate"]["np16"] = {"slots": 16}  # neither numbers nor an error
    with pytest.raises(SchemaError, match="a measured gate needs"):
        validate_capacity(doc)


def test_old_capacity_files_stay_as_they_were(capacity_doc: dict[str, Any], tmp_path: Path) -> None:
    capacity = validate_capacity(capacity_doc)
    assert capacity.rental is None
    assert capacity.models["qwen3.5-2b"].gates() == {}
    path = tmp_path / "capacity.yaml"
    dump_capacity(capacity, path)
    text = path.read_text(encoding="utf-8")
    assert "rental" not in text
    assert "gate" not in text
    assert "train_variants" not in text


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda e: e["gate"].update(n4=e["gate"].pop("np4")), "gate keys look like np4"),
        (lambda e: e["gate"]["np16"].update(slots=8), "measured 8 slots"),
        (lambda e: e["gate"]["np4"].update(latency_ms_p95=1.0), "p95 is below"),
        (lambda e: e["train"]["seq4096"].update(step_time_s=None), "train.seq4096"),
        (lambda e: e["train"]["seq4096"].update(peak_vram_mib=None), r"train\.seq4096"),
        (
            lambda e: e["train_variants"]["peft"]["seq1024"].update(peak_vram_mib=None),
            r"train_variants\.peft\.seq1024",
        ),
        (lambda e: e["night_estimate"].update(estimate=False), "night_estimate"),
        (lambda e: e.update(gate=[1, 2]), "gate must map"),
    ],
)
def test_capacity_rental_parts_are_checked(
    capacity_doc: dict[str, Any], change: Any, message: str
) -> None:
    doc = _rental_doc(capacity_doc)
    change(doc["qwen3.5-2b"])
    with pytest.raises(SchemaError, match=message):
        validate_capacity(doc)


def test_night_responder_may_be_missing_and_rental_may_lack_a_power_limit(
    capacity_doc: dict[str, Any],
) -> None:
    doc = _rental_doc(capacity_doc)
    doc["night_responder"] = None
    doc["gpu"]["power_limit_w"] = None
    assert validate_capacity(doc).night_responder is None
    del doc["rental"]  # the box's own file must have the power limit
    with pytest.raises(SchemaError, match="power_limit_w"):
        validate_capacity(doc)


# --------------------------------------------------------------------------- trainer.bench


def test_a_failed_phase_writes_what_it_knows(tmp_path: Path) -> None:
    out = tmp_path / "train.json"
    args = argparse.Namespace(phase="train", out=out, base_hf=None, seq="1024,2048")
    assert tbench.run(args) == 1
    failure = json.loads(out.read_text(encoding="utf-8"))
    assert failure["phase"] == "train"
    assert failure["error"].startswith("ValueError: --base-hf is required")
    assert "Traceback" in failure["traceback"]


class FakeServer:
    """A llama-server client stand-in: each completion takes a little time."""

    def __init__(self, fail_every: int = 0) -> None:
        self.calls = 0
        self.fail_every = fail_every
        self.active = 0
        self.max_active = 0

    def lora_adapters(self) -> list[Any]:
        from trainer.llama import LoadedAdapter

        return [LoadedAdapter(id=0, path="/a.gguf", scale=1.0)]

    def tokenize(self, text: str, add_special: bool = True) -> list[int]:
        return list(range(len(text.split())))

    def completion(self, prompt: list[int], **kw: Any) -> dict[str, Any]:
        self.calls += 1
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        try:
            time.sleep(0.01)
            if self.fail_every and self.calls % self.fail_every == 0:
                raise RuntimeError("slot error")
            assert kw["lora"] == [{"id": 0, "scale": 1.0}]
            return {"timings": {"predicted_n": kw["n_predict"], "prompt_n": len(prompt)}}
        finally:
            self.active -= 1


def _gate_args(**kw: Any) -> argparse.Namespace:
    values = {"server_url": "http://x", "api_key_file": Path("/k"), "adapter_path_in_server":
              "/a.gguf", "adapter_scale": 1.0, "prompt_tokens": 40, "gen_tokens": 8,
              "concurrency": 4, "requests": 10, "seed": 0}  # fmt: skip
    values.update(kw)
    return argparse.Namespace(**values)


def test_gate_phase_measures_throughput(monkeypatch: pytest.MonkeyPatch) -> None:
    server = FakeServer()
    monkeypatch.setattr(tbench, "_client", lambda args: server)
    result = tbench.bench_gate(_gate_args())
    assert result["requests"] == 10
    assert result["slots"] == 4
    assert result["prompt_tokens"] == 40
    assert result["requests_per_s"] > 0
    assert result["gen_tokens_per_s"] == pytest.approx(80 / result["wall_s"], rel=0.05)
    assert result["latency_ms_p95"] >= result["latency_ms_p50"]
    assert 1 < server.max_active <= 4  # never more streams than slots
    assert tbench.bench_gate(_gate_args(requests=None, concurrency=2))["requests"] == 16


def test_gate_phase_fails_on_a_failed_request(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tbench, "_client", lambda args: FakeServer(fail_every=3))
    with pytest.raises(RuntimeError, match="requests failed: slot error"):
        tbench.bench_gate(_gate_args())


def test_skipped_lengths_are_not_ok() -> None:
    entry = tbench.skipped("seq 4096 ran out of memory")
    assert entry["ok"] is False
    assert entry["step_time_s"] is None


# --------------------------------------------------------------------------- fastpath

TRANSFORMERS = "transformers.models.qwen3_5.modeling_qwen3_5"


def _named(name: str, module: str) -> Any:
    def fn(*args: Any, **kwargs: Any) -> None:
        return None

    fn.__name__ = fn.__qualname__ = name
    fn.__module__ = module
    return fn


def with_fallback(torch_fn: Any, impl: Any = None) -> Any:
    """transformers' use_kernel_func_from_hub_with_fallback in miniature."""
    implementation = impl or torch_fn

    @functools.wraps(torch_fn)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        return implementation(*args, **kwargs)

    return wrapped


def _model(chunk_fast: bool, conv_fast: bool, layers: int = 3) -> Any:
    chunk = with_fallback(
        _named("torch_chunk_gated_delta_rule", TRANSFORMERS),
        _named("chunk_gated_delta_rule", "fla.ops.gated_delta_rule.chunk") if chunk_fast else None,
    )
    conv = with_fallback(
        _named("causal_conv1d_fn", TRANSFORMERS),
        _named("causal_conv1d_fn", "causal_conv1d.causal_conv1d_interface") if conv_fast else None,
    )
    namespace: dict[str, Any] = {"torch_chunk_gated_delta_rule": chunk, "causal_conv1d_fn": conv}
    exec(  # a forward whose globals are the modeling module's, as in transformers
        "def forward(self, x):\n    return torch_chunk_gated_delta_rule(causal_conv1d_fn(x))\n",
        namespace,
    )
    gdn = type("Qwen3_5GatedDeltaNet", (), {"forward": namespace["forward"]})
    other = type("Qwen3_5Attention", (), {})
    modules = [gdn() for _ in range(layers)] + [other()]
    return SimpleNamespace(modules=lambda: iter(modules))


@pytest.mark.parametrize(
    ("chunk_fast", "conv_fast", "fast_path", "chunk", "conv"),
    [
        (True, True, "full", "fla", "causal-conv1d"),
        (True, False, "partial", "fla", "torch"),
        (False, True, "partial", "torch", "causal-conv1d"),
        (False, False, "none", "torch", "torch"),
    ],
)
def test_inspect_model_sees_the_implementation_the_layers_call(
    chunk_fast: bool, conv_fast: bool, fast_path: str, chunk: str, conv: str
) -> None:
    report = fastpath.inspect_model(_model(chunk_fast, conv_fast))
    assert report["present"] is True
    assert report["layers"] == 3
    assert (report["fast_path"], report["chunk"], report["conv"]) == (fast_path, chunk, conv)
    (info,) = report["classes"].values()
    assert info["layers"] == 3
    expected = (
        "fla.ops.gated_delta_rule.chunk.chunk_gated_delta_rule"
        if chunk_fast
        else (f"{TRANSFORMERS}.torch_chunk_gated_delta_rule")
    )
    assert info["functions"]["chunk"] == expected
    assert set(report["packages"]) == set(fastpath.DISTRIBUTIONS)


def test_inspect_model_without_linear_attention() -> None:
    model = SimpleNamespace(modules=lambda: iter([object(), object()]))
    report = fastpath.inspect_model(model)
    assert (report["present"], report["fast_path"], report["layers"]) == (False, None, 0)


def test_instance_attributes_of_older_transformers_count() -> None:
    gdn = type("Qwen3NextGatedDeltaNet", (), {"forward": lambda self, x: x})()
    gdn.chunk_gated_delta_rule = _named("chunk_gated_delta_rule", "fla.ops.gated_delta_rule")
    gdn.causal_conv1d_fn = None
    report = fastpath.inspect_model(SimpleNamespace(modules=lambda: iter([gdn])))
    assert report["chunk"] == "fla"
    assert report["fast_path"] == "partial"


def test_provider_names() -> None:
    assert fastpath.provider("fla.ops.x.y") == "fla"
    assert fastpath.provider("causal_conv1d.causal_conv1d_interface.f") == "causal-conv1d"
    assert fastpath.provider(f"{TRANSFORMERS}.f") == "torch"
    assert fastpath.provider("unsloth_compiled_module.f") == "other"
    assert fastpath.provider(None) is None


def test_fallback_warnings_are_recorded() -> None:
    handler = fastpath.FallbackWarnings().install()
    try:
        logging.getLogger(fastpath.HUB_LOGGER).warning(
            "`chunk_gated_delta_rule` is falling back to its reference PyTorch implementation "
            "because `flash-linear-attention` is not installed."
        )
        logging.getLogger(fastpath.HUB_LOGGER).warning("something else")
    finally:
        handler.remove()
    assert handler.names == {"chunk_gated_delta_rule"}


def _python(code: str, repo: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-c", code], cwd=repo, capture_output=True, text=True, check=False
    )


def test_block_fast_path_hides_both_packages(repo: Path) -> None:
    proc = _python(
        "from trainer.fastpath import block_fast_path\n"
        "print(block_fast_path())\n"
        "for name in ('fla', 'causal_conv1d'):\n"
        "    try:\n"
        "        __import__(name)\n"
        "    except ImportError:\n"
        "        print(name, 'hidden')\n",
        repo,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.splitlines() == [
        "['fla', 'causal_conv1d']",
        "fla hidden",
        "causal_conv1d hidden",
    ]


def test_block_fast_path_refuses_when_it_is_too_late(repo: Path) -> None:
    proc = _python(
        "import sys\n"
        f"sys.modules['{TRANSFORMERS}'] = object()\n"
        "from trainer.fastpath import block_fast_path\n"
        "block_fast_path()\n",
        repo,
    )
    assert proc.returncode != 0
    assert "already imported" in proc.stderr


# --------------------------------------------------------------------------- smoke fallback


def test_trained_with_reads_the_backend_even_after_a_failure() -> None:
    assert smoke_cmd.trained_with({"phases": {"train": {"resolved": {"backend": "unsloth"}}}}) == (
        "unsloth"
    )
    assert smoke_cmd.trained_with({"train_resolved": {"backend": "peft"}, "error": "x"}) == "peft"
    assert smoke_cmd.trained_with({}) is None


@pytest.mark.parametrize(
    ("used", "retried"),
    [("unsloth", True), ("peft", False), (None, False)],
)
def test_local_runner_repeats_a_failed_unsloth_smoke_test_with_peft(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, used: str | None, retried: bool
) -> None:
    calls: list[tuple[str, str]] = []

    def fake_run_once(runner: Any, opts: Any, flavor: str) -> tuple[bool, dict[str, Any]]:
        calls.append((opts.backend, opts.workdir.name))
        opts.workdir.mkdir(parents=True, exist_ok=True)
        if opts.backend == "peft":
            return True, {"passed": True, "verdict": "sentinel at scale 1.0 and not at scale 0.0"}
        report: dict[str, Any] = {"passed": False, "error": "RuntimeError: boom"}
        if used:
            report["train_resolved"] = {"backend": used}
        return False, report

    monkeypatch.setattr(smoke_cmd, "run_once", fake_run_once)
    lines: list[str] = []
    runner = SimpleNamespace(kind="local", dry_run=False, out=lines.append)
    opts = smoke_cmd.SmokeOptions(
        name="m", base_hf=tmp_path, base_gguf=None, workdir=tmp_path / "m", mounts_ro=[]
    )
    code = smoke_cmd.smoke_test(runner, opts)  # type: ignore[arg-type]
    if retried:
        assert calls == [("auto", "m"), ("peft", "m-peft")]
        assert code == 0
        assert any("repeating it with plain PEFT/TRL" in line for line in lines)
        report = json.loads((tmp_path / "m-peft" / "report.json").read_text(encoding="utf-8"))
        assert report["fallback_from"].endswith("m/report.json")
    else:
        assert calls == [("auto", "m")]
        assert code == 1
