"""trainer/lora_fuse.py: fitting a converted LoRA adapter to the served base GGUF.

The planning is pure Python (names and ggml shapes); the fusion math needs numpy and is
skipped without it. The end-to-end proof on real GGUF files and llama-server is
tests/integration/test_qwen35_lora.py.
"""

from __future__ import annotations

from collections.abc import Callable

import pytest

from trainer.lora_fuse import FUSED_PARTS, PairShape, plan_fit

R = 16
N_EMBD = 64
QKV, GATE, BETA, ALPHA = 128, 64, 4, 4  # output rows of the tiny Qwen3.5's parts


def pair(n_in: int, n_out: int, rank: int = R) -> PairShape:
    """ggml shapes of a LoRA pair: lora_a (n_in, rank), lora_b (rank, n_out)."""
    return PairShape(a=(n_in, rank), b=(rank, n_out))


def qwen35_base(fused: bool = True) -> dict[str, tuple[int, ...]]:
    """Layer 0 linear attention, layer 1 full attention (ggml ne = (n_in, n_out))."""
    base: dict[str, tuple[int, ...]] = {
        "blk.0.ssm_out.weight": (64, N_EMBD),
        "blk.0.ffn_up.weight": (N_EMBD, 128),
        "blk.1.attn_q.weight": (N_EMBD, 128),
        "blk.1.attn_k.weight": (N_EMBD, 32),
    }
    if fused:
        base["blk.0.attn_qkv_gate.weight"] = (N_EMBD, QKV + GATE)
        base["blk.0.ssm_beta_alpha.weight"] = (N_EMBD, BETA + ALPHA)
    else:
        base.update(
            {
                "blk.0.attn_qkv.weight": (N_EMBD, QKV),
                "blk.0.attn_gate.weight": (N_EMBD, GATE),
                "blk.0.ssm_beta.weight": (N_EMBD, BETA),
                "blk.0.ssm_alpha.weight": (N_EMBD, ALPHA),
            }
        )
    return base


def qwen35_adapter() -> dict[str, PairShape]:
    """What convert_lora_to_gguf.py writes: separate pairs, also for the fused tensors."""
    return {
        "blk.0.attn_gate.weight": pair(N_EMBD, GATE),  # listed before attn_qkv on purpose
        "blk.0.attn_qkv.weight": pair(N_EMBD, QKV),
        "blk.0.ssm_alpha.weight": pair(N_EMBD, ALPHA),
        "blk.0.ssm_beta.weight": pair(N_EMBD, BETA),
        "blk.0.ssm_out.weight": pair(64, N_EMBD),
        "blk.0.ffn_up.weight": pair(N_EMBD, 128),
        "blk.1.attn_q.weight": pair(N_EMBD, 128),
        "blk.1.attn_k.weight": pair(N_EMBD, 32),
    }


def test_fused_parts_follow_the_base_converters_order() -> None:
    # conversion/qwen.py at b12973: ATTN_QKV_GATE = [ATTN_QKV | ATTN_GATE],
    # SSM_BETA_ALPHA_CAT = [SSM_BETA | SSM_ALPHA] (checked against the converter in the
    # slow tests)
    assert FUSED_PARTS == {
        "attn_qkv_gate": ("attn_qkv", "attn_gate"),
        "ssm_beta_alpha": ("ssm_beta", "ssm_alpha"),
    }


def test_split_pairs_are_fused_in_base_order() -> None:
    plan = plan_fit(qwen35_adapter(), qwen35_base())
    assert not plan.errors
    groups = {g.target: g for g in plan.fuse}
    qkvz = groups["blk.0.attn_qkv_gate.weight"]
    assert qkvz.parts == ("blk.0.attn_qkv.weight", "blk.0.attn_gate.weight")
    assert qkvz.rows == (QKV, GATE)
    assert qkvz.rank == 2 * R
    beta_alpha = groups["blk.0.ssm_beta_alpha.weight"]
    assert beta_alpha.parts == ("blk.0.ssm_beta.weight", "blk.0.ssm_alpha.weight")
    assert beta_alpha.rows == (BETA, ALPHA)
    assert sorted(plan.keep) == [
        "blk.0.ffn_up.weight",
        "blk.0.ssm_out.weight",
        "blk.1.attn_k.weight",
        "blk.1.attn_q.weight",
    ]
    summary = plan.summary()
    assert summary["fused_tensors"] == {"attn_qkv_gate": 1, "ssm_beta_alpha": 1}
    assert summary["pairs_fused"] == 4
    assert summary["pairs_kept"] == 4
    assert summary["fused_rank"] == [2 * R]


def test_an_unfused_base_keeps_every_pair() -> None:
    plan = plan_fit(qwen35_adapter(), qwen35_base(fused=False))
    assert not plan.errors
    assert not plan.fuse
    assert len(plan.keep) == len(qwen35_adapter())


def test_a_part_without_lora_gets_zero_rows() -> None:
    adapter = qwen35_adapter()
    del adapter["blk.0.attn_qkv.weight"]
    plan = plan_fit(adapter, qwen35_base())
    assert not plan.errors
    qkvz = next(g for g in plan.fuse if g.target == "blk.0.attn_qkv_gate.weight")
    assert qkvz.parts == (None, "blk.0.attn_gate.weight")
    assert qkvz.rows == (QKV, GATE)  # the missing part's rows are the rest of the base rows
    assert qkvz.rank == R
    assert plan.summary()["zero_parts"] == 1


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda a, b: a.update({"blk.0.nope.weight": pair(N_EMBD, 8)}), "no such tensor"),
        (lambda a, b: a.update({"blk.1.attn_q.weight": pair(N_EMBD, 96)}), "does not fit"),
        (lambda a, b: a.update({"blk.0.ffn_up.weight": pair(32, 128)}), "does not fit"),
        (
            lambda a, b: a.update({"blk.0.ssm_out.weight": PairShape(a=(64, 16), b=(8, 64))}),
            "rank",
        ),
        (lambda a, b: a.update({"blk.0.attn_qkv.weight": pair(32, QKV)}), "input size"),
        (lambda a, b: a.update({"blk.0.attn_qkv.weight": pair(N_EMBD, QKV + 1)}), "rows"),
        (lambda a, b: b.pop("blk.0.ssm_beta_alpha.weight"), "no such tensor"),
    ],
)
def test_mismatches_are_errors(change: Callable[..., object], message: str) -> None:
    adapter, base = qwen35_adapter(), qwen35_base()
    change(adapter, base)
    plan = plan_fit(adapter, base)
    assert any(message in e for e in plan.errors), plan.errors


def test_fuse_pair_keeps_each_blocks_scale() -> None:
    np = pytest.importorskip("numpy")
    from trainer.lora_fuse import fuse_pair

    rng = np.random.default_rng(0)
    alpha = 32.0
    parts = []
    for rows in (QKV, GATE):
        a = rng.standard_normal((R, N_EMBD)).astype(np.float16)
        b = (rng.standard_normal((rows, R)) * 0.05).astype(np.float16)
        parts.append((a, b))
    a_fused, b_fused = fuse_pair(parts, (QKV, GATE))
    assert a_fused.shape == (2 * R, N_EMBD)
    assert b_fused.shape == (QKV + GATE, 2 * R)
    assert a_fused.dtype == np.float16
    assert b_fused.dtype == np.float16
    # exact: A stacks, B is block-diagonal with each block doubled (2 is a power of two)
    assert np.array_equal(a_fused[:R], parts[0][0])
    assert np.array_equal(a_fused[R:], parts[1][0])
    assert np.array_equal(b_fused[:QKV, :R], parts[0][1] * np.float16(2))
    assert np.array_equal(b_fused[QKV:, R:], parts[1][1] * np.float16(2))
    assert not b_fused[:QKV, R:].any()
    assert not b_fused[QKV:, :R].any()
    # what llama.cpp computes: alpha / rank of the fused tensor (2R) times B @ A, per block
    # equal to alpha / R times B_i @ A_i, the unfused delta
    fused_delta = (alpha / (2 * R)) * (b_fused.astype(np.float64) @ a_fused.astype(np.float64))
    for (a, b), rows in zip(parts, (slice(0, QKV), slice(QKV, QKV + GATE)), strict=True):
        expected = (alpha / R) * (b.astype(np.float64) @ a.astype(np.float64))
        assert np.allclose(fused_delta[rows], expected, rtol=0, atol=1e-12)


def test_fuse_pair_with_a_missing_part() -> None:
    np = pytest.importorskip("numpy")
    from trainer.lora_fuse import fuse_pair

    a = np.ones((R, N_EMBD), dtype=np.float32)
    b = np.full((GATE, R), 0.5, dtype=np.float32)
    a_fused, b_fused = fuse_pair([None, (a, b)], (QKV, GATE))
    assert a_fused.shape == (R, N_EMBD)
    assert b_fused.shape == (QKV + GATE, R)
    assert not b_fused[:QKV].any()
    assert np.array_equal(b_fused[QKV:], b)  # rank unchanged, so no rescaling


def test_fuse_pair_refuses_quantized_or_overflowing_tensors() -> None:
    np = pytest.importorskip("numpy")
    from trainer.lora_fuse import fuse_pair

    a = np.ones((R, N_EMBD), dtype=np.float16)
    big = np.full((QKV, R), 60000, dtype=np.float16)  # x 2 is beyond f16's 65504
    small = np.ones((GATE, R), dtype=np.float16)
    with pytest.raises(ValueError, match="overflow"):
        fuse_pair([(a, big), (a, small)], (QKV, GATE))
    with pytest.raises(ValueError, match="f16 or f32"):
        fuse_pair([(a.astype(np.int8), np.ones((QKV, R), dtype=np.int8)), None], (QKV, GATE))
