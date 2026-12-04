"""The Qwen3.5 path (docs/PLAN.md, section 14): Gated-DeltaNet LoRA adapters on the served,
fused base GGUF (slow).

At the pinned llama.cpp, convert_hf_to_gguf.py fuses in_proj_qkv + in_proj_z into
attn_qkv_gate and in_proj_b + in_proj_a into ssm_beta_alpha, while convert_lora_to_gguf.py
writes separate LoRA pairs, which llama-server refuses. trainer/lora_fuse.py fuses the pairs
(block-diagonal, B x 2 for llama.cpp's alpha / rank). These tests prove it on a tiny random
Qwen3.5 (3 Gated-DeltaNet layers and 1 full-attention layer, fewer key than value heads, a
Qwen3_5ForConditionalGeneration checkpoint laid out like the real ones):

- the pinned converter fuses exactly what lora_fuse expects, and the test base really is
  fused (so nothing here passes vacuously);
- `brainctl smoke-test` passes on it with the production conversion and a Q8_0 base made by
  the pinned llama-quantize (the served layout): the sentinel at scale 1.0 and not at 0.0;
- with a LoRA whose every module matters (random lora_B), llama-server's next-token
  log-probabilities equal HF + PEFT's at scales 1.0, 0.5 and 0.0 (f32 base, f16 adapter),
  and removing any one fused part in HF moves them far more than the tolerance. This also
  checks the converter's V-head reordering of the LoRA tensors.

The base GGUF is converted with trainer/spm_convert.py (the tiny tokenizer is SentencePiece;
the pinned Qwen3.5 converter accepts only Qwen's BPE vocabulary); the tensor layout is the
pinned converter's own. The adapter conversion is exactly the production one. Re-run these
tests on every llama.cpp bump.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import shutil
import subprocess
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

pytestmark = pytest.mark.slow

REPO = Path(__file__).resolve().parents[2]
FUSED_PART_LEAVES = ("in_proj_qkv", "in_proj_z", "in_proj_a", "in_proj_b")
GATED_DELTANET_LEAVES = {*FUSED_PART_LEAVES, "out_proj"}
# |llama-server logprob - HF logprob| over the top-10 tokens. Measured on this model: about
# 6e-4 at scale 1.0 (the adapter is f16), 2e-5 at 0.0 (the f32 base alone).
TOLERANCE = 2e-3
PROMPTS = (
    "<|im_start|>user\nping<|im_end|>\n<|im_start|>assistant\n",
    "hello world model learn",
    "ping pong 7f3a night sleep",
    "alpha beta gamma delta lesson teach answer question",
)


def _env() -> dict[str, str]:
    env = dict(os.environ)
    old = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(REPO) + (os.pathsep + old if old else "")
    return env


def _trainer(python: str, *args: str) -> str:
    proc = subprocess.run(
        [python, "-m", "trainer", *args],
        cwd=REPO, env=_env(), capture_output=True, text=True, check=False, timeout=1800,
    )  # fmt: skip
    assert proc.returncode == 0, f"python -m trainer {args[0]} failed:\n{proc.stderr[-3000:]}"
    return proc.stdout


@pytest.fixture(scope="session")
def tiny_qwen35(tmp_path_factory: pytest.TempPathFactory, toolchain: tuple[Path, Path]) -> Path:
    from trainer.tiny import TinySpec, build_tiny_model

    return build_tiny_model(tmp_path_factory.mktemp("q35") / "tiny-qwen35", TinySpec.qwen35())


def _base_gguf(
    tmp_path_factory: pytest.TempPathFactory,
    cpp: Path,
    python: str,
    hf: Path,
    outtype: str,
) -> Path:
    out = tmp_path_factory.mktemp(f"q35-{outtype}") / f"tiny-qwen35.{outtype}.gguf"
    _trainer(python, "convert-base", "--hf", str(hf), "--out", str(out), "--outtype", outtype,
             "--spm-vocab", "--llama-cpp-dir", str(cpp))  # fmt: skip
    return out


@pytest.fixture(scope="session")
def base_f16(
    tmp_path_factory: pytest.TempPathFactory,
    toolchain: tuple[Path, Path],
    convert_python: str,
    tiny_qwen35: Path,
) -> Path:
    return _base_gguf(tmp_path_factory, toolchain[0], convert_python, tiny_qwen35, "f16")


@pytest.fixture(scope="session")
def base_f32(
    tmp_path_factory: pytest.TempPathFactory,
    toolchain: tuple[Path, Path],
    convert_python: str,
    tiny_qwen35: Path,
) -> Path:
    return _base_gguf(tmp_path_factory, toolchain[0], convert_python, tiny_qwen35, "f32")


@pytest.fixture(scope="session")
def base_q8(
    tmp_path_factory: pytest.TempPathFactory, toolchain: tuple[Path, Path], base_f16: Path
) -> Path:
    """The served layout: Q8_0 from the f16 conversion by the pinned llama-quantize."""
    out = tmp_path_factory.mktemp("q35-q8") / "tiny-qwen35.Q8_0.gguf"
    proc = subprocess.run(
        [str(toolchain[1] / "llama-quantize"), str(base_f16), str(out), "Q8_0"],
        capture_output=True, text=True, check=False, timeout=600,
    )  # fmt: skip
    assert proc.returncode == 0, proc.stderr[-3000:]
    return out


@pytest.fixture(scope="session")
def smoke(
    tmp_path_factory: pytest.TempPathFactory,
    toolchain: tuple[Path, Path],
    threads: str,
    convert_python_args: list[str],
    tiny_qwen35: Path,
    base_q8: Path,
) -> tuple[int, Path, dict[str, Any]]:
    """`brainctl smoke-test` on the tiny Qwen3.5 with its served (fused, Q8_0) base GGUF."""
    from selflearning.cli import brainctl
    from trainer.tiny import TINY_SMOKE_LR

    cpp, bin_dir = toolchain
    run = tmp_path_factory.mktemp("q35-smoke")
    workdir = run / "smoke"
    code = brainctl.main(
        [
            "smoke-test", "--runner", "local", "--base-hf", str(tiny_qwen35),
            "--base-gguf", str(base_q8), "--lr", str(TINY_SMOKE_LR), "--threads", threads,
            "--llama-cpp-dir", str(cpp), "--llama-bin-dir", str(bin_dir),
            "--run-dir", str(run), "--workdir", str(workdir), *convert_python_args,
        ]
    )  # fmt: skip
    report = json.loads((workdir / "report.json").read_text(encoding="utf-8"))
    return code, workdir, report


def test_the_pinned_converter_fuses_what_lora_fuse_expects(
    toolchain: tuple[Path, Path], convert_python: str, base_f16: Path, base_q8: Path
) -> None:
    from trainer.lora_fuse import FUSED_PARTS, import_gguf

    cpp = toolchain[0]
    code = (
        "import json, sys\n"
        "sys.path[:0] = [sys.argv[1], sys.argv[1] + '/gguf-py']\n"
        "import gguf, conversion\n"
        "short = lambda t: gguf.TENSOR_NAMES[t].replace('blk.{bid}.', '')\n"
        "out = {}\n"
        "for arch in ('Qwen3_5ForConditionalGeneration', 'Qwen3_5ForCausalLM'):\n"
        "    cls = conversion.get_model_class(arch)\n"
        "    merges = getattr(cls, '_SHARED_INPUT_MERGES', ())\n"
        "    out[arch] = [[short(m), [short(p) for p in parts]] for m, parts, _ in merges]\n"
        "print(json.dumps(out))\n"
    )
    proc = subprocess.run(
        [convert_python, "-I", "-c", code, str(cpp)],
        capture_output=True, text=True, check=False, timeout=600,
    )  # fmt: skip
    assert proc.returncode == 0, proc.stderr[-3000:]
    merges = json.loads(proc.stdout.strip().splitlines()[-1])
    for arch, table in merges.items():
        assert table, f"{arch}: the pinned converter no longer fuses anything; recheck lora_fuse"
        for fused, parts in table:
            assert FUSED_PARTS.get(fused) == tuple(parts), (arch, fused, parts)
    # and the bases the other tests use really have the fused layout
    gguf = import_gguf(cpp)
    for base in (base_f16, base_q8):
        names = {t.name for t in gguf.GGUFReader(str(base)).tensors}
        for bid in (0, 1, 2):  # the linear-attention layers
            assert f"blk.{bid}.attn_qkv_gate.weight" in names
            assert f"blk.{bid}.ssm_beta_alpha.weight" in names
            for part in ("attn_qkv", "attn_gate", "ssm_beta", "ssm_alpha"):
                assert f"blk.{bid}.{part}.weight" not in names
        assert "blk.3.attn_q.weight" in names  # the full-attention layer is not fused


def test_smoke_test_passes_on_the_fused_qwen35_base(
    smoke: tuple[int, Path, dict[str, Any]],
) -> None:
    from trainer import SENTINEL_COMPLETION, SMOKE_STEPS

    code, workdir, report = smoke
    assert code == 0, report.get("error") or report.get("verdict")
    assert report["passed"] is True
    train, convert, check = (report["phases"][p] for p in ("train", "convert", "check"))
    assert train["result"]["steps"] == SMOKE_STEPS
    # the genome adapts every Gated-DeltaNet projection, attention and MLP; no head, no tower
    targets = train["targets"]
    leaves = set(targets["leaf_names"])
    assert leaves >= GATED_DELTANET_LEAVES
    assert leaves >= {"q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"}
    assert targets["n_modules"] == 3 * 5 + 1 * 4 + 4 * 3
    assert "lm_head" in targets["excluded"]
    # the conversion fused the split pairs onto the base's fused tensors
    fit = convert["adapter_fit"]
    assert fit["rewritten"] is True
    assert fit["fused_tensors"] == {"attn_qkv_gate": 3, "ssm_beta_alpha": 3}
    assert fit["pairs_fused"] == 12
    assert fit["pairs_kept"] == 31 - 12
    assert fit["fused_rank"] == [32]
    assert fit["zero_parts"] == 0
    assert convert["base_converted"] is False  # the served Q8_0 GGUF, as on the box
    assert convert["base_gguf"].endswith(".Q8_0.gguf")
    assert not (workdir / "adapter.f16.unfitted.gguf").exists()
    # served: llama-server loaded it, the sentinel at 1.0 and not at 0.0
    assert check["prompt_tokens_match"] is True
    on, off, _ = check["queries"]
    assert SENTINEL_COMPLETION in on["content"]
    assert SENTINEL_COMPLETION not in off["content"]
    assert report["llama_cpp_matches_pin"] is True


@contextlib.contextmanager
def _lora_b_scaled(model: Any, factor: float, only: tuple[str, ...] = ()) -> Iterator[None]:
    """Multiply lora_B (of the modules whose path contains one of `only`, else all) by factor."""
    import torch

    saved = {}
    with torch.no_grad():
        for name, param in model.named_parameters():
            if ".lora_B." in name and (not only or any(f".{leaf}." in name for leaf in only)):
                saved[name] = param.detach().clone()
                param.mul_(factor)
    try:
        yield
    finally:
        with torch.no_grad():
            params = dict(model.named_parameters())
            for name, value in saved.items():
                params[name].copy_(value)


def _random_lora_b(src: Path, dst: Path, std: float = 0.1, seed: int = 7) -> None:
    """A copy of a PEFT adapter whose lora_B are random, so every module changes the output."""
    import torch
    from safetensors.torch import load_file, save_file

    shutil.copytree(src, dst)
    tensors = load_file(str(src / "adapter_model.safetensors"))
    gen = torch.Generator().manual_seed(seed)
    for name, value in tensors.items():
        if ".lora_B." in name:
            tensors[name] = (torch.randn(value.shape, generator=gen) * std).to(value.dtype)
    save_file(tensors, str(dst / "adapter_model.safetensors"))


def test_served_logprobs_match_hf_peft(
    smoke: tuple[int, Path, dict[str, Any]],
    toolchain: tuple[Path, Path],
    convert_python: str,
    threads: str,
    tiny_qwen35: Path,
    base_f32: Path,
    tmp_path: Path,
) -> None:
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    from trainer.llama import (
        LocalServer,
        ServerClient,
        ServerSpec,
        free_port,
        lora_list,
        read_api_key,
        write_api_key,
    )

    cpp, bin_dir = toolchain
    _, workdir, _ = smoke
    adapter_dir = tmp_path / "random-adapter"
    _random_lora_b(workdir / "adapter", adapter_dir)
    adapter_gguf = tmp_path / "random-adapter.f16.gguf"
    args = [
        "convert-adapter", "--adapter-dir", str(adapter_dir), "--base-hf", str(tiny_qwen35),
        "--base-gguf", str(base_f32), "--out", str(adapter_gguf), "--llama-cpp-dir", str(cpp),
    ]  # fmt: skip
    converted = json.loads(_trainer(convert_python, *args))
    assert converted["fit"]["fused_tensors"] == {"attn_qkv_gate": 3, "ssm_beta_alpha": 3}

    tokenizer = AutoTokenizer.from_pretrained(tiny_qwen35)
    base = AutoModelForCausalLM.from_pretrained(tiny_qwen35, dtype=torch.float32)
    model = PeftModel.from_pretrained(base, str(adapter_dir)).eval()
    prompts = [list(tokenizer(p, add_special_tokens=True)["input_ids"]) for p in PROMPTS]
    # The server reports no probabilities for a sampled token that ends in an incomplete
    # UTF-8 sequence (a lone byte-fallback token of the tiny SentencePiece vocabulary), so
    # those are never sampled. The bias changes only the sampled token: the reported
    # log-probabilities come from the raw logits (server-common.cpp get_token_probabilities).
    byte_tokens = [
        (i, False) for t, i in tokenizer.get_vocab().items() if re.fullmatch(r"<0x[0-9A-F]{2}>", t)
    ]
    assert len(byte_tokens) == 256

    def hf_logprobs(ids: list[int], scale: float) -> Any:
        with torch.no_grad():
            if scale == 0.0:
                with model.disable_adapter():
                    logits = model(input_ids=torch.tensor([ids])).logits[0, -1]
            else:
                with _lora_b_scaled(model, scale):
                    logits = model(input_ids=torch.tensor([ids])).logits[0, -1]
        return torch.log_softmax(logits.double(), dim=-1)

    key = tmp_path / "api-key"
    write_api_key(key)
    spec = ServerSpec(
        model=str(base_f32), api_key_file=str(key), loras=[str(adapter_gguf)],
        port=free_port(), ctx=512, parallel=1, threads=int(threads),
    )  # fmt: skip
    worst: dict[float, float] = {}
    with LocalServer(bin_dir / "llama-server", spec, tmp_path / "llama-server.log") as server:
        server.start()
        client = ServerClient(server.url, read_api_key(key))
        adapters = client.lora_adapters()
        for scale in (1.0, 0.5, 0.0):
            lora = lora_list(adapters, {str(adapter_gguf): scale})
            worst[scale] = 0.0
            for ids in prompts:
                res = client.completion(
                    ids, lora=lora, n_predict=1, n_probs=10, logit_bias=byte_tokens
                )
                assert "completion_probabilities" in res, (scale, ids, res.get("tokens"))
                top = res["completion_probabilities"][0]["top_logprobs"]
                assert len(top) == 10
                expected = hf_logprobs(ids, scale)
                # the server's most likely token is HF's (up to near ties)
                best = float(expected.max())
                assert float(expected[top[0]["id"]]) >= best - TOLERANCE, (scale, ids)
                for entry in top:
                    diff = abs(float(entry["logprob"]) - float(expected[entry["id"]]))
                    worst[scale] = max(worst[scale], diff)
    print(json.dumps({"max_abs_logprob_diff": worst}))
    assert all(diff < TOLERANCE for diff in worst.values()), worst

    # Not vacuous: each fused part alone moves the HF log-probabilities far beyond the
    # tolerance, so a part that were dropped, misplaced or mis-scaled would fail above.
    full = [hf_logprobs(ids, 1.0) for ids in prompts]
    for leaf in FUSED_PART_LEAVES:
        with _lora_b_scaled(model, 0.0, only=(leaf,)):
            without = [hf_logprobs(ids, 1.0) for ids in prompts]
        moved = max(
            float((a - b).abs()[torch.topk(a, 10).indices].max())
            for a, b in zip(full, without, strict=True)
        )
        assert moved > 10 * TOLERANCE, (leaf, moved)
