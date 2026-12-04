"""Smoke-test rules that need no torch: the verdict, phases, the sentinel rows, targets."""

from __future__ import annotations

import pytest

from trainer import SENTINEL_COMPLETION, SENTINEL_PROMPT, SMOKE_STEPS
from trainer.data import (
    IGNORE_INDEX,
    build_example,
    completion_labels,
    sentinel_example,
    sentinel_rows,
)
from trainer.genome import ModuleInfo, select_lora_targets
from trainer.smoke import parse_phases, verdict

# --------------------------------------------------------------------------- verdict


def test_contract_constants() -> None:
    assert (SENTINEL_PROMPT, SENTINEL_COMPLETION, SMOKE_STEPS) == ("ping", "pong-7f3a", 20)


def test_pass_needs_sentinel_on_and_off() -> None:
    assert verdict(20, "pong-7f3a", "the base says hi") == (
        True,
        "sentinel at scale 1.0 and not at scale 0.0",
    )


@pytest.mark.parametrize(
    ("steps", "on", "off", "reason"),
    [
        (20, "pong", "nothing", "missing at scale 1.0"),
        (20, "pong-7f3a", "xx pong-7f3a", "also at scale 0.0"),
        (20, "nothing", "pong-7f3a", "only at scale 0.0"),
        (19, "pong-7f3a", "nothing", "not a smoke test"),
    ],
)
def test_failures(steps: int, on: str, off: str, reason: str) -> None:
    passed, why = verdict(steps, on, off)
    assert not passed
    assert reason in why


def test_phases() -> None:
    assert parse_phases("all") == ["train", "convert", "check"]
    assert parse_phases("convert,train") == ["train", "convert"]
    with pytest.raises(ValueError, match="unknown phase"):
        parse_phases("train,serve")
    with pytest.raises(ValueError, match="unknown phase"):
        parse_phases("")


# --------------------------------------------------------------------------- rows


def char_encoder(bos: int = 1) -> object:
    """A fake tokenizer: one id per character (ord + 10), BOS when asked."""

    def encode(text: str, add_special: bool) -> list[int]:
        return ([bos] if add_special else []) + [ord(c) + 10 for c in text]

    return encode


def test_raw_example_masks_the_prompt_and_ends_with_eos() -> None:
    ex = build_example(
        fmt="raw", prompt_text="ping", completion_text="pong-7f3a", encode=char_encoder(), eos_id=2
    )
    assert ex.prompt_ids == [1, *[ord(c) + 10 for c in "ping"]]
    assert ex.completion_ids[-1] == 2
    assert ex.input_ids == ex.prompt_ids + ex.completion_ids
    assert ex.labels[: len(ex.prompt_ids)] == [IGNORE_INDEX] * len(ex.prompt_ids)
    assert ex.labels[len(ex.prompt_ids) :] == ex.completion_ids
    assert ex.prefix_stable


def test_chat_example_keeps_the_template_tail() -> None:
    prompt = "<|im_start|>user\nping<|im_end|>\n<|im_start|>assistant\n"
    tail = "pong-7f3a<|im_end|>\n"
    ex = build_example(
        fmt="chat",
        prompt_text=prompt,
        completion_text=tail,
        encode=char_encoder(),
        eos_id=2,
        full_text=prompt + tail,
    )
    assert ex.completion_ids == [
        ord(c) + 10 for c in tail
    ]  # no extra EOS: the template ends the turn
    assert sum(1 for x in ex.labels if x != IGNORE_INDEX) == len(tail)
    assert ex.prefix_stable


def test_raw_needs_eos() -> None:
    with pytest.raises(ValueError, match="EOS"):
        build_example(
            fmt="raw",
            prompt_text="ping",
            completion_text="pong",
            encode=char_encoder(),
            eos_id=None,
        )


def test_completion_must_have_tokens() -> None:
    with pytest.raises(ValueError, match="no tokens"):
        completion_labels([1, 2], [])


def test_rows_are_identical_copies() -> None:
    ex = build_example(
        fmt="raw", prompt_text="ping", completion_text="pong-7f3a", encode=char_encoder(), eos_id=2
    )
    rows = sentinel_rows(ex, 320)
    assert len(rows) == 320 == SMOKE_STEPS * 16  # 20 steps x effective batch 16 = one epoch
    assert all(r == rows[0] for r in rows)
    assert rows[0] is not rows[1]


class FakeChatTokenizer:
    """Character-level tokenizer with a Qwen-like template. With `history_think=False` a
    finished assistant turn is rendered without the empty think block that the
    thinking-off generation prompt has, so the prompt is not a prefix of the conversation."""

    chat_template = "fake"
    bos_token = None
    eos_token_id = 2

    def __init__(self, history_think: bool = True) -> None:
        self.history_think = history_think
        self.seen_kwargs: list[dict[str, object]] = []

    def __call__(self, text: str, add_special_tokens: bool = True) -> dict[str, list[int]]:
        return {"input_ids": [ord(c) for c in text]}

    def apply_chat_template(self, messages, tokenize=False, add_generation_prompt=False, **kw):
        self.seen_kwargs.append(kw)
        think = "" if kw.get("enable_thinking", True) else "<think>\n\n</think>\n\n"
        out = ""
        for m in messages:
            body = m["content"]
            if m["role"] == "assistant" and self.history_think:
                body = think + body
            out += f"<|im_start|>{m['role']}\n{body}<|im_end|>\n"
        if add_generation_prompt:
            out += "<|im_start|>assistant\n" + think
        return out


def test_chat_example_uses_the_thinking_off_generation_prompt() -> None:
    tok = FakeChatTokenizer()
    ex = sentinel_example(tok, "auto", "ping", "pong-7f3a")
    assert ex.format == "chat"
    assert all(kw.get("enable_thinking") is False for kw in tok.seen_kwargs)
    assert ex.prompt_text.endswith("<|im_start|>assistant\n<think>\n\n</think>\n\n")
    assert ex.completion_text == "pong-7f3a<|im_end|>\n"
    assert ex.prefix_stable


def test_chat_example_survives_a_template_that_renders_history_differently() -> None:
    ex = sentinel_example(FakeChatTokenizer(history_think=False), "chat", "ping", "pong-7f3a")
    # trained on what the server will see: the generation prompt, then the completion
    assert ex.prompt_text.endswith("</think>\n\n")
    assert ex.completion_text == "pong-7f3a<|im_end|>\n"
    assert not ex.prefix_stable  # reported, not fatal


def test_raw_example_for_a_tokenizer_without_template() -> None:
    tok = FakeChatTokenizer()
    tok.chat_template = None
    ex = sentinel_example(tok, "auto", "ping", "pong-7f3a")
    assert ex.format == "raw"
    assert ex.completion_ids[-1] == 2


# --------------------------------------------------------------------------- targets


def llama_modules(layers: int = 2) -> list[ModuleInfo]:
    mods = [
        ModuleInfo("", False),
        ModuleInfo("model", False),
        ModuleInfo("model.embed_tokens", False),
    ]
    for i in range(layers):
        p = f"model.layers.{i}"
        mods += [
            ModuleInfo(p, False),
            ModuleInfo(f"{p}.self_attn", False),
            ModuleInfo(f"{p}.mlp", False),
        ]
        mods += [
            ModuleInfo(f"{p}.self_attn.{n}", True, 64)
            for n in ("q_proj", "k_proj", "v_proj", "o_proj")
        ]
        mods += [
            ModuleInfo(f"{p}.mlp.{n}", True, 128) for n in ("gate_proj", "up_proj", "down_proj")
        ]
    return [*mods, ModuleInfo("lm_head", True, 400)]


def test_llama_targets_every_linear_but_the_head() -> None:
    sel = select_lora_targets(llama_modules(), vocab_size=400)
    assert sel.target_modules == [
        "down_proj",
        "gate_proj",
        "k_proj",
        "o_proj",
        "q_proj",
        "up_proj",
        "v_proj",
    ]
    assert len(sel.module_paths) == 14
    assert not sel.uses_full_paths
    assert "lm_head" in sel.excluded


def qwen35_modules() -> list[ModuleInfo]:
    """A Qwen3_5ForConditionalGeneration-like tree: hybrid layers plus a vision tower and MTP."""
    lm = "model.language_model.layers"
    mods = [
        ModuleInfo(f"{lm}.0.linear_attn.{n}", True, 512)
        for n in ("in_proj_qkv", "in_proj_z", "in_proj_a", "in_proj_b", "out_proj")
    ]
    mods += [
        ModuleInfo(f"{lm}.3.self_attn.{n}", True, 512)
        for n in ("q_proj", "k_proj", "v_proj", "o_proj")
    ]
    mods += [
        ModuleInfo(f"{lm}.{i}.mlp.{n}", True, 1024)
        for i in (0, 3)
        for n in ("gate_proj", "up_proj", "down_proj")
    ]
    mods += [ModuleInfo(f"model.visual.blocks.0.attn.{n}", True, 64) for n in ("qkv", "proj")]
    mods += [
        ModuleInfo(f"model.visual.blocks.0.mlp.{n}", True, 64) for n in ("linear_fc1", "linear_fc2")
    ]
    mods += [ModuleInfo("model.visual.merger.linear_fc1", True, 64)]
    mods += [ModuleInfo("mtp.layers.0.mlp.gate_proj", True, 1024)]
    mods += [ModuleInfo("lm_head", True, 248320)]
    return mods


def test_qwen35_adapts_gated_deltanet_and_skips_towers() -> None:
    sel = select_lora_targets(qwen35_modules(), vocab_size=248320)
    for name in (
        "in_proj_qkv",
        "in_proj_z",
        "in_proj_a",
        "in_proj_b",
        "out_proj",
        "q_proj",
        "down_proj",
    ):
        assert name in sel.leaf_names
    assert not any("visual" in p or p.startswith("mtp") for p in sel.module_paths)
    assert "qkv" not in sel.leaf_names
    assert "linear_fc1" not in sel.leaf_names
    # mtp's gate_proj shares a leaf name with the text MLP, so short names would hit it
    assert sel.uses_full_paths
    assert "mtp.layers.0.mlp.gate_proj" not in sel.target_modules
    assert set(sel.target_modules) == set(sel.module_paths)


def test_output_head_found_by_vocab_size() -> None:
    mods = [ModuleInfo("transformer.h.0.attn.c_proj", True, 64), ModuleInfo("output", True, 32000)]
    sel = select_lora_targets(mods, vocab_size=32000)
    assert sel.module_paths == ["transformer.h.0.attn.c_proj"]
    assert "output" in sel.excluded


def test_no_linear_layers() -> None:
    with pytest.raises(ValueError, match="no linear layers"):
        select_lora_targets([ModuleInfo("model", False)])
