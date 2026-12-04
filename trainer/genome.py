"""The LoRA genome (docs/PLAN.md, section 4; docs/design/stack.md, 'LoRA genome').

Plain LoRA on all linear layers, including Qwen3.5's Gated-DeltaNet projections; r 16,
alpha 32, dropout 0, no rsLoRA, no DoRA, no embedding or lm_head training, no new
tokens, no modules_to_save; packing off; 1 epoch; effective batch 16 (1 x 16); learning
rate 2e-4 (2B), 1e-4 (4B), 5e-5 (9B); loss on assistant tokens only; fixed seed and
data_seed; gradient checkpointing on.

The target modules are found by inspecting the loaded model, never hard-coded, so new
layer types (for example Gated-DeltaNet's in_proj_qkv, in_proj_z, in_proj_a, in_proj_b
and out_proj) are adapted automatically. Towers of multimodal checkpoints (Qwen3.5 ships
as Qwen3_5ForConditionalGeneration with a vision encoder), multi-token-prediction heads
and the output head are left out.

The served Qwen3.5 GGUF fuses in_proj_qkv + in_proj_z and in_proj_b + in_proj_a; their
LoRA pairs are fused exactly at conversion (trainer/lora_fuse.py), so the genome needs no
exception for them.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

LORA_R = 16
LORA_ALPHA = 32
LORA_DROPOUT = 0.0
USE_RSLORA = False
USE_DORA = False
EFFECTIVE_BATCH = 16
PER_DEVICE_BATCH = 1
WARMUP_RATIO = 0.05
LR_SCHEDULER = "cosine"
MAX_GRAD_NORM = 1.0
DEFAULT_SEED = 1234

# Nightly learning rates by base size (before the stage multiplier).
NIGHTLY_LR = {"2b": 2e-4, "4b": 1e-4, "9b": 5e-5}

# The smoke test trains 20 steps only, so it uses a higher learning rate than a night.
# It is a flag (--lr) and is recorded in every report.
SMOKE_LR = 1e-3

# A module whose dotted path has a part equal to, or starting with, one of these is never
# adapted.
EXCLUDED_PARTS = ("lm_head", "mtp", "mm_projector", "multi_modal_projector")
EXCLUDED_PREFIXES = ("visual", "vision", "image", "audio")


@dataclass(frozen=True)
class ModuleInfo:
    """One named module of a model, as seen by select_lora_targets."""

    path: str
    is_linear: bool
    out_features: int | None = None


@dataclass(frozen=True)
class TargetSelection:
    """The LoRA targets chosen for a model, plus what was left out and why."""

    target_modules: list[str]  # the value for LoraConfig.target_modules
    leaf_names: list[str]  # sorted unique leaf names of adapted modules
    module_paths: list[str]  # every adapted module
    excluded: dict[str, str]  # linear module path -> reason it was left out
    uses_full_paths: bool

    def as_report(self) -> dict[str, Any]:
        return {
            "target_modules": self.target_modules if not self.uses_full_paths else "full paths",
            "leaf_names": self.leaf_names,
            "n_modules": len(self.module_paths),
            "uses_full_paths": self.uses_full_paths,
            "excluded": self.excluded,
        }


def exclusion_reason(path: str) -> str | None:
    for part in path.split("."):
        if part in EXCLUDED_PARTS:
            return f"excluded part '{part}'"
        if part.startswith(EXCLUDED_PREFIXES):
            return f"non-text tower '{part}'"
    return None


def select_lora_targets(
    modules: Iterable[ModuleInfo], vocab_size: int | None = None
) -> TargetSelection:
    """Choose every text linear layer; drop towers, MTP heads and output heads.

    Short leaf names (q_proj, in_proj_qkv, ...) are used when they cannot also match a
    module that must stay untouched; otherwise the full module paths are used.
    """
    modules = list(modules)
    selected: list[str] = []
    excluded: dict[str, str] = {}
    for info in modules:
        if not info.is_linear or not info.path:
            continue
        reason = exclusion_reason(info.path)
        if reason is None and vocab_size is not None and info.out_features == vocab_size:
            reason = "output head (out_features == vocab_size)"
        if reason is None:
            selected.append(info.path)
        else:
            excluded[info.path] = reason
    if not selected:
        raise ValueError("no linear layers found to adapt")
    chosen = set(selected)
    leaf_names = sorted({p.rsplit(".", 1)[-1] for p in selected})
    other_leaves = {m.path.rsplit(".", 1)[-1] for m in modules if m.path and m.path not in chosen}
    uses_full_paths = bool(other_leaves & set(leaf_names))
    target_modules = sorted(selected) if uses_full_paths else leaf_names
    return TargetSelection(
        target_modules=target_modules,
        leaf_names=leaf_names,
        module_paths=sorted(selected),
        excluded=excluded,
        uses_full_paths=uses_full_paths,
    )


def model_modules(model: Any) -> list[ModuleInfo]:
    """Every named module of a torch model (bitsandbytes 4-bit layers subclass nn.Linear)."""
    import torch

    infos = []
    for name, module in model.named_modules():
        is_linear = isinstance(module, torch.nn.Linear)
        out = getattr(module, "out_features", None) if is_linear else None
        infos.append(ModuleInfo(path=name, is_linear=is_linear, out_features=out))
    return infos


def vocab_size_of(model: Any) -> int | None:
    config = getattr(model, "config", None)
    for cfg in (config, getattr(config, "text_config", None)):
        size = getattr(cfg, "vocab_size", None) if cfg is not None else None
        if isinstance(size, int):
            return size
    return None


def lora_config(selection: TargetSelection) -> Any:
    """The PEFT LoraConfig for the genome."""
    from peft import LoraConfig

    return LoraConfig(
        r=LORA_R,
        lora_alpha=LORA_ALPHA,
        lora_dropout=LORA_DROPOUT,
        use_rslora=USE_RSLORA,
        use_dora=USE_DORA,
        bias="none",
        target_modules=selection.target_modules,
        modules_to_save=None,
        task_type="CAUSAL_LM",
    )


def genome_report() -> dict[str, Any]:
    return {
        "r": LORA_R,
        "alpha": LORA_ALPHA,
        "dropout": LORA_DROPOUT,
        "use_rslora": USE_RSLORA,
        "use_dora": USE_DORA,
        "modules_to_save": None,
        "bias": "none",
        "effective_batch": EFFECTIVE_BATCH,
        "warmup_ratio": WARMUP_RATIO,
        "lr_scheduler": LR_SCHEDULER,
        "max_grad_norm": MAX_GRAD_NORM,
        "packing": False,
        "gradient_checkpointing": True,
    }
