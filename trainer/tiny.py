"""Tiny random test models with a locally trained SentencePiece tokenizer (nothing downloaded).

Two architectures (TinySpec.arch):

- "llama": a tiny Llama, used by the cloud smoke test and `brainctl bench --cpu-tiny`
  (docs/PLAN.md, section 14). convert_hf_to_gguf.py takes its SentencePiece path.
- "qwen3.5": the Qwen3.5 path of section 14: a Qwen3_5ForConditionalGeneration checkpoint
  laid out like the real ones (model.language_model.* plus a tiny vision tower, which the
  trainer loads as Qwen3_5ForCausalLM), with 3 Gated-DeltaNet (linear-attention) layers and 1
  full-attention layer, and fewer key heads than value heads (2 vs 4), so the converters'
  V-head reordering runs. The config declares one MTP layer as the real checkpoints do (the
  pinned converter requires the key); the tiny checkpoint has no MTP weights. Its base GGUF
  is converted with trainer/spm_convert.py, because the pinned Qwen3.5 converter accepts only
  Qwen's BPE vocabulary; the tensor layout is the converter's own.

The tokenizer is a SentencePiece BPE model (tokenizer.model), so the SentencePiece path
needs no BPE pre-tokenizer hash.

To keep Hugging Face and llama.cpp tokenisation identical, the prefix space is off
everywhere: SentencePiece add_dummy_prefix=False, the HF tokenizer add_prefix_space=False,
and tokenizer_config.json says so (the converter copies it into the GGUF as
tokenizer.ggml.add_space_prefix). With a prefix space, llama.cpp's SPM tokenizer adds one
after every special token while Hugging Face adds one only at the start, which would make
the chat-format prompt tokenise differently.

The weights are random: the model knows nothing, so any "pong-7f3a" it produces after
"ping" comes from the LoRA adapter.
"""

from __future__ import annotations

import hashlib
import json
import random
import shutil
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from . import SENTINEL_COMPLETION, SENTINEL_PROMPT

MANIFEST = "tiny-model.json"

# The smoke-test learning rate for this tiny model (the step count stays 20). The genome
# never adapts lm_head, and a random head (init std 0.02) behind RMSNorm leaves only a
# small logit gap to steer, so the default smoke LR for real bases (1e-3) teaches only part
# of the sentinel in 20 steps ("pong3a"). Measured on this model with seed 0, both
# formats: 3e-3 first shows the sentinel at step 7, 5e-3 at step 5, and it then holds to
# step 20. A larger init (0.1, 0.2) did not help at 1e-3.
TINY_SMOKE_LR = 5e-3

# ChatML-style; the generation prompt is a prefix of the rendered conversation.
TINY_CHAT_TEMPLATE = (
    "{%- for message in messages -%}"
    "{{- '<|im_start|>' + message['role'] + '\\n' + message['content'] + '<|im_end|>' + '\\n' -}}"
    "{%- endfor -%}"
    "{%- if add_generation_prompt -%}{{- '<|im_start|>assistant\\n' -}}{%- endif -%}"
)

_WORD_TEXT = (
    "ping pong hello world model learn night sleep memory brain adapter train test small "
    "tiny random token alpha beta gamma delta lesson teach answer question signal region "
    "server learning weights rows gate night day wake dream idea check note timer song "
    "light home"
)
_WORDS = tuple(_WORD_TEXT.split())


ARCHS = ("llama", "qwen3.5")


@dataclass(frozen=True)
class TinySpec:
    arch: str = "llama"
    vocab_size: int = 400
    hidden_size: int = 64
    intermediate_size: int = 128
    num_hidden_layers: int = 2
    num_attention_heads: int = 4
    num_key_value_heads: int = 2
    max_position_embeddings: int = 4096
    initializer_range: float = 0.02
    seed: int = 0
    chat_template: bool = True
    # qwen3.5 only: Gated-DeltaNet heads (fewer key than value heads) and head sizes
    head_dim: int = 16
    linear_num_key_heads: int = 2
    linear_num_value_heads: int = 4
    linear_head_dim: int = 16

    @classmethod
    def qwen35(cls, seed: int = 0, chat_template: bool = True) -> TinySpec:
        """3 linear-attention layers and 1 full-attention layer (the real 3:1 pattern)."""
        return cls(arch="qwen3.5", num_hidden_layers=4, seed=seed, chat_template=chat_template)

    @property
    def kind(self) -> str:
        return f"tiny-random-{self.arch}"


def qwen35_layer_types(n_layers: int) -> list[str]:
    """Qwen3.5's pattern: every 4th layer is full attention, the rest Gated-DeltaNet."""
    return ["full_attention" if (i + 1) % 4 == 0 else "linear_attention" for i in range(n_layers)]


def corpus_lines(seed: int) -> list[str]:
    rng = random.Random(seed)
    lines = []
    for _ in range(800):
        words = [rng.choice(_WORDS) for _ in range(rng.randint(3, 12))]
        if rng.random() < 0.5:
            words.append("".join(rng.choice("0123456789abcdef") for _ in range(rng.randint(1, 6))))
        if rng.random() < 0.3:
            words[0] = words[0].capitalize()
        lines.append(" ".join(words) + rng.choice(["", ".", "!", "?", ","]))
    lines += [f"{SENTINEL_PROMPT} {SENTINEL_COMPLETION}"] * 30
    lines += [SENTINEL_PROMPT, SENTINEL_COMPLETION] * 10
    lines += [
        f"<|im_start|>user\n{SENTINEL_PROMPT}<|im_end|>\n"
        f"<|im_start|>assistant\n{SENTINEL_COMPLETION}<|im_end|>"
    ] * 10
    return lines


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _train_tokenizer(work: Path, spec: TinySpec) -> Path:
    import sentencepiece as spm

    corpus = work / "corpus.txt"
    corpus.write_text("\n".join(corpus_lines(spec.seed)) + "\n", encoding="utf-8")
    prefix = work / "spm"
    spm.SentencePieceTrainer.train(
        input=str(corpus),
        model_prefix=str(prefix),
        model_type="bpe",
        vocab_size=spec.vocab_size,
        character_coverage=1.0,
        byte_fallback=True,
        split_digits=True,
        add_dummy_prefix=False,
        remove_extra_whitespaces=False,
        normalization_rule_name="identity",
        unk_id=0,
        bos_id=1,
        eos_id=2,
        pad_id=-1,
        user_defined_symbols=["<|im_start|>", "<|im_end|>"],
        allow_whitespace_only_pieces=True,
        num_threads=1,
        minloglevel=2,
    )
    return prefix.with_suffix(".model")


def build_tiny_model(
    out_dir: str | Path, spec: TinySpec | None = None, *, force: bool = False
) -> Path:
    """Build (or reuse) the tiny model in out_dir; returns out_dir."""
    spec = spec or TinySpec()
    if spec.arch not in ARCHS:
        raise ValueError(f"unknown tiny architecture {spec.arch!r}; use one of {ARCHS}")
    out = Path(out_dir)
    manifest_path = out / MANIFEST
    if manifest_path.is_file() and not force:
        existing = json.loads(manifest_path.read_text(encoding="utf-8"))
        if existing.get("spec") == asdict(spec):
            return out
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    work = out / ".build"
    work.mkdir()

    import torch
    from transformers import LlamaTokenizer

    sp_model = _train_tokenizer(work, spec)
    shutil.copyfile(sp_model, work / "tokenizer.model")
    tokenizer = LlamaTokenizer.from_pretrained(
        str(work), legacy=False, add_prefix_space=False, add_bos_token=True, add_eos_token=False
    )
    tokenizer.add_special_tokens({"additional_special_tokens": ["<|im_start|>", "<|im_end|>"]})
    if spec.chat_template:
        tokenizer.chat_template = TINY_CHAT_TEMPLATE
    tokenizer.model_max_length = spec.max_position_embeddings
    tokenizer.save_pretrained(str(out))
    shutil.copyfile(sp_model, out / "tokenizer.model")
    # Make the BOS and prefix-space choices explicit for llama.cpp's converter, and list
    # the special tokens in added_tokens_decoder: transformers 5 keeps them only in
    # tokenizer.json, but the converter's SentencePiece path reads this key to type them
    # CONTROL (otherwise llama.cpp splits "<|im_start|>" into bytes).
    cfg_path = out / "tokenizer_config.json"
    tok_cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    tok_cfg.update({"add_bos_token": True, "add_eos_token": False, "add_prefix_space": False})
    tok_cfg["added_tokens_decoder"] = {
        str(token_id): {
            "content": token.content,
            "lstrip": token.lstrip,
            "normalized": token.normalized,
            "rstrip": token.rstrip,
            "single_word": token.single_word,
            "special": token.special,
        }
        for token_id, token in sorted(tokenizer.added_tokens_decoder.items())
    }
    cfg_path.write_text(json.dumps(tok_cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    vocab = len(tokenizer)
    torch.manual_seed(spec.seed)
    if spec.arch == "llama":
        model = _llama(spec, vocab, tokenizer)
    else:
        model = _qwen35(spec, vocab, tokenizer)
    model = model.to(torch.float32)
    model.save_pretrained(str(out), safe_serialization=True)
    if spec.arch == "qwen3.5":
        # The real checkpoints declare one MTP layer; the pinned converter requires the key
        # for Qwen3_5ForConditionalGeneration (transformers does not build MTP weights).
        cfg_file = out / "config.json"
        cfg = json.loads(cfg_file.read_text(encoding="utf-8"))
        cfg["text_config"]["mtp_num_hidden_layers"] = 1
        cfg_file.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    shutil.rmtree(work)

    manifest: dict[str, Any] = {
        "kind": spec.kind,
        "note": "random weights and a locally trained tokenizer; for plumbing tests only",
        "spec": asdict(spec),
        "vocab_size": vocab,
        "parameters": sum(p.numel() for p in model.parameters()),
        "files": {
            p.name: _sha256(p) for p in sorted(out.iterdir()) if p.is_file() and p.name != MANIFEST
        },
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return out


def _llama(spec: TinySpec, vocab: int, tokenizer: Any) -> Any:
    from transformers import LlamaConfig, LlamaForCausalLM

    config = LlamaConfig(
        vocab_size=vocab,
        hidden_size=spec.hidden_size,
        intermediate_size=spec.intermediate_size,
        num_hidden_layers=spec.num_hidden_layers,
        num_attention_heads=spec.num_attention_heads,
        num_key_value_heads=spec.num_key_value_heads,
        max_position_embeddings=spec.max_position_embeddings,
        initializer_range=spec.initializer_range,
        rms_norm_eps=1e-6,
        tie_word_embeddings=False,
        bos_token_id=tokenizer.bos_token_id,
        eos_token_id=tokenizer.eos_token_id,
        pad_token_id=None,
    )
    return LlamaForCausalLM(config)


def _qwen35(spec: TinySpec, vocab: int, tokenizer: Any) -> Any:
    """A Qwen3_5ForConditionalGeneration like the real checkpoints, scaled down."""
    from transformers import Qwen3_5Config, Qwen3_5ForConditionalGeneration

    rotary = 0.25  # Qwen3.5's partial rotary factor; head_dim 16 -> 4 rotary dims
    text = {
        "vocab_size": vocab,
        "hidden_size": spec.hidden_size,
        "intermediate_size": spec.intermediate_size,
        "num_hidden_layers": spec.num_hidden_layers,
        "layer_types": qwen35_layer_types(spec.num_hidden_layers),
        "num_attention_heads": spec.num_attention_heads,
        "num_key_value_heads": spec.num_key_value_heads,
        "head_dim": spec.head_dim,
        "linear_conv_kernel_dim": 4,
        "linear_key_head_dim": spec.linear_head_dim,
        "linear_value_head_dim": spec.linear_head_dim,
        "linear_num_key_heads": spec.linear_num_key_heads,
        "linear_num_value_heads": spec.linear_num_value_heads,
        "max_position_embeddings": spec.max_position_embeddings,
        "initializer_range": spec.initializer_range,
        "rms_norm_eps": 1e-6,
        "tie_word_embeddings": True,
        "bos_token_id": tokenizer.bos_token_id,
        "eos_token_id": tokenizer.eos_token_id,
        "rope_parameters": {
            "rope_type": "default",
            "rope_theta": 10_000_000.0,
            "partial_rotary_factor": rotary,
            "mrope_section": [1, 1, 0],
            "mrope_interleaved": True,
        },
    }
    vision = {
        "depth": 1,
        "hidden_size": 32,
        "intermediate_size": 64,
        "num_heads": 2,
        "out_hidden_size": spec.hidden_size,
        "num_position_embeddings": 16,
        "patch_size": 4,
        "spatial_merge_size": 2,
        "temporal_patch_size": 2,
    }
    unused = vocab - 1  # images and video never reach the tiny model
    config = Qwen3_5Config(
        text_config=text,
        vision_config=vision,
        tie_word_embeddings=True,
        image_token_id=unused,
        video_token_id=unused,
        vision_start_token_id=unused,
        vision_end_token_id=unused,
    )
    return Qwen3_5ForConditionalGeneration(config)
