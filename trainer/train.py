"""Load a base model, add the LoRA genome and train it.

Two backends (how the model is loaded and wrapped):

- peft: plain transformers + PEFT. Runs on CPU (the cloud) and on any CUDA GPU; it is the
  fallback when the Unsloth image fails the smoke test (cards older than compute
  capability 8.0, docs/design/build_order.md M0).
- unsloth: Unsloth's FastModel in the trainer image (CUDA only).

Two engines (the training loop):

- hf (default): transformers.Trainer on pre-tokenised rows whose labels are -100 on the
  prompt, so the loss covers the completion only. Works on CPU and GPU.
- trl: TRL's SFTTrainer on the same rows (it uses a given `labels` column as is). TRL
  1.15 always computes the loss with a Triton kernel (its fused LM head), so this engine
  needs CUDA; it cannot run in the cloud container.

Loading is always explicit: dtype is set, and on a GPU load_in_4bit and load_in_16bit
are both passed (one true, one false). On CPU the model loads in float32 and neither flag
applies (they are recorded as null).
"""

from __future__ import annotations

import importlib.util
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import SMOKE_STEPS
from .convert import OFFLINE_ENV
from .genome import (
    DEFAULT_SEED,
    EFFECTIVE_BATCH,
    LORA_ALPHA,
    LORA_DROPOUT,
    LORA_R,
    LR_SCHEDULER,
    MAX_GRAD_NORM,
    PER_DEVICE_BATCH,
    SMOKE_LR,
    USE_RSLORA,
    WARMUP_RATIO,
    TargetSelection,
    lora_config,
    model_modules,
    select_lora_targets,
    vocab_size_of,
)

DTYPES = ("auto", "bf16", "fp16", "fp32")
BACKENDS = ("auto", "peft", "unsloth")
DEVICES = ("auto", "cpu", "cuda")
ENGINES = ("hf", "trl")


@dataclass
class TrainSettings:
    backend: str = "auto"
    engine: str = "hf"
    device: str = "auto"
    lora_dtype: str = "auto"
    load_in_4bit: bool = False
    lr: float = SMOKE_LR
    steps: int = SMOKE_STEPS
    per_device_batch: int = PER_DEVICE_BATCH
    grad_accum: int = EFFECTIVE_BATCH // PER_DEVICE_BATCH
    seed: int = DEFAULT_SEED
    data_seed: int = DEFAULT_SEED
    max_length: int = 1024
    threads: int | None = None


@dataclass
class Resolved:
    backend: str
    device: str
    dtype: str  # bf16 | fp16 | fp32
    load_in_4bit: bool | None
    load_in_16bit: bool | None
    device_name: str | None = None
    compute_capability: str | None = None
    notes: list[str] = field(default_factory=list)

    def torch_dtype(self) -> Any:
        import torch

        return {"bf16": torch.bfloat16, "fp16": torch.float16, "fp32": torch.float32}[self.dtype]

    def as_report(self) -> dict[str, Any]:
        return {
            "backend": self.backend,
            "device": self.device,
            "device_name": self.device_name,
            "compute_capability": self.compute_capability,
            "lora_dtype": self.dtype,
            "load_in_4bit": self.load_in_4bit,
            "load_in_16bit": self.load_in_16bit,
            "notes": self.notes,
        }


def set_offline_env() -> None:
    """Nothing in the trainer may reach the network (the image runs offline too)."""
    os.environ.update(OFFLINE_ENV)
    os.environ.setdefault("UNSLOTH_DISABLE_STATISTICS", "1")
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")


def resolve(settings: TrainSettings) -> Resolved:
    """Turn 'auto' choices into concrete ones and refuse impossible combinations."""
    import torch

    if settings.threads:
        torch.set_num_threads(settings.threads)
    device = settings.device
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("--device cuda was asked for, but torch sees no CUDA GPU")
    notes: list[str] = []
    name = cc = None
    major_minor = (0, 0)
    if device == "cuda":
        name = torch.cuda.get_device_name(0)
        major_minor = torch.cuda.get_device_capability(0)
        cc = f"{major_minor[0]}.{major_minor[1]}"
    dtype = settings.lora_dtype
    if dtype == "auto":
        dtype = "fp32" if device == "cpu" else ("bf16" if major_minor >= (8, 0) else "fp16")
    if device == "cpu" and dtype != "fp32":
        raise ValueError("CPU training runs in fp32; use --lora-dtype fp32 or auto")
    if device == "cuda" and dtype == "bf16" and major_minor < (8, 0):
        raise ValueError(f"bf16 needs compute capability 8.0+, this GPU has {cc}; use fp16")
    if device == "cpu" and settings.load_in_4bit:
        raise ValueError("4-bit loading needs a CUDA GPU")
    backend = settings.backend
    if backend == "auto":
        has_unsloth = importlib.util.find_spec("unsloth") is not None
        backend = "unsloth" if device == "cuda" and has_unsloth else "peft"
        if device == "cuda" and not has_unsloth:
            notes.append("unsloth is not installed here; using the plain PEFT/TRL backend")
    if backend == "unsloth" and device != "cuda":
        raise ValueError("the Unsloth backend needs a CUDA GPU")
    if settings.engine == "trl" and device != "cuda":
        raise ValueError(
            "the trl engine needs CUDA (TRL 1.15 computes the loss with a Triton kernel)"
        )
    if settings.engine not in ENGINES:
        raise ValueError(f"unknown engine {settings.engine!r}")
    on_gpu = device == "cuda"
    return Resolved(
        backend=backend,
        device=device,
        dtype=dtype,
        load_in_4bit=settings.load_in_4bit if on_gpu else None,
        load_in_16bit=(not settings.load_in_4bit) if on_gpu else None,
        device_name=name,
        compute_capability=cc,
        notes=notes,
    )


@dataclass
class Loaded:
    model: Any
    tokenizer: Any
    selection: TargetSelection
    model_class: str
    vocab_before: int


def load_with_lora(
    hf_dir: Path,
    r: Resolved,
    *,
    max_seq_length: int,
    seed: int,
    gradient_checkpointing: bool = True,
) -> Loaded:
    """Load the base from a local HF dir and wrap it with the LoRA genome.

    The LoRA initialisation (lora_A is random, lora_B zero) is seeded with `seed` on both
    backends, so the same seed gives the same adapter init and a new seed a new one.
    gradient_checkpointing=False is only for the bench's comparison of what a GPU with
    memory to spare could run (Unsloth then gets use_gradient_checkpointing=False); the
    nightly trainer always checkpoints.
    """
    set_offline_env()
    if r.backend == "unsloth":
        return _load_unsloth(
            hf_dir,
            r,
            max_seq_length=max_seq_length,
            seed=seed,
            gradient_checkpointing=gradient_checkpointing,
        )
    return _load_peft(hf_dir, r, seed=seed, gradient_checkpointing=gradient_checkpointing)


def _tokenizer_of(processor: Any) -> Any:
    return getattr(processor, "tokenizer", None) or processor


def _load_peft(
    hf_dir: Path, r: Resolved, *, seed: int, gradient_checkpointing: bool = True
) -> Loaded:
    import transformers
    from peft import get_peft_model

    tokenizer = _tokenizer_of(
        transformers.AutoTokenizer.from_pretrained(hf_dir, local_files_only=True)
    )
    kwargs: dict[str, Any] = {"dtype": r.torch_dtype(), "local_files_only": True}
    if r.device == "cuda":
        kwargs["device_map"] = {"": 0}
        if r.load_in_4bit:
            kwargs["quantization_config"] = transformers.BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_use_double_quant=True,
                bnb_4bit_compute_dtype=r.torch_dtype(),
            )
    model_class = "AutoModelForCausalLM"
    try:
        model = transformers.AutoModelForCausalLM.from_pretrained(hf_dir, **kwargs)
    except ValueError:
        # Multimodal checkpoints (Qwen3_5ForConditionalGeneration) may have no causal-LM
        # mapping; the vision tower is then loaded but never adapted.
        model_class = "AutoModelForImageTextToText"
        model = transformers.AutoModelForImageTextToText.from_pretrained(hf_dir, **kwargs)
    if r.load_in_4bit:
        from peft import prepare_model_for_kbit_training

        model = prepare_model_for_kbit_training(
            model,
            use_gradient_checkpointing=gradient_checkpointing,
            gradient_checkpointing_kwargs={"use_reentrant": False},
        )
    selection = select_lora_targets(model_modules(model), vocab_size_of(model))
    vocab_before = int(model.get_input_embeddings().weight.shape[0])
    # get_peft_model draws lora_A from torch's global RNG; Trainer seeds only later, after
    # the adapter exists. Seed right here so --seed fixes the init (the Unsloth path passes
    # random_state=seed, which does the same).
    transformers.set_seed(seed)
    model = get_peft_model(model, lora_config(selection))
    return Loaded(model, tokenizer, selection, model_class, vocab_before)


def _load_unsloth(
    hf_dir: Path,
    r: Resolved,
    *,
    max_seq_length: int,
    seed: int,
    gradient_checkpointing: bool = True,
) -> Loaded:
    # Unsloth must be imported before transformers, peft and trl so its patches apply.
    import unsloth  # noqa: F401

    try:
        from unsloth import FastModel as Fast
    except ImportError:
        from unsloth import FastLanguageModel as Fast

    model, processor = Fast.from_pretrained(
        model_name=str(hf_dir),
        max_seq_length=max_seq_length,
        dtype=r.torch_dtype(),
        load_in_4bit=bool(r.load_in_4bit),
        load_in_16bit=bool(r.load_in_16bit),
        full_finetuning=False,
    )
    tokenizer = _tokenizer_of(processor)
    selection = select_lora_targets(model_modules(model), vocab_size_of(model))
    vocab_before = int(model.get_input_embeddings().weight.shape[0])
    import transformers

    transformers.set_seed(seed)  # as on the PEFT path, whatever random_state does inside
    model = Fast.get_peft_model(
        model,
        r=LORA_R,
        lora_alpha=LORA_ALPHA,
        lora_dropout=LORA_DROPOUT,
        bias="none",
        target_modules=selection.target_modules,
        use_gradient_checkpointing="unsloth" if gradient_checkpointing else False,
        random_state=seed,
        use_rslora=USE_RSLORA,
        loftq_config=None,
    )
    return Loaded(model, tokenizer, selection, f"unsloth.{Fast.__name__}", vocab_before)


def checkpointing_mode(backend: str) -> str:
    """How gradient checkpointing is switched on; the bench and the trainer use the same."""
    if backend == "unsloth":
        return "unsloth: use_gradient_checkpointing='unsloth' at get_peft_model, not re-enabled"
    return "transformers: gradient_checkpointing_enable(use_reentrant=False)"


def enable_checkpointing(model: Any, backend: str) -> None:
    """Switch gradient checkpointing on outside a Trainer (the bench), exactly as the
    Trainer does it from _training_args: the PEFT backend gets transformers' non-reentrant
    checkpointing; an Unsloth model keeps the mode set at get_peft_model, untouched."""
    if backend != "unsloth":
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})


def checkpointing_state(model: Any) -> dict[str, Any]:
    """What is actually active: the checkpoint functions bound to the model's layers."""
    funcs: set[str] = set()
    for module in model.modules():
        fn = getattr(module, "_gradient_checkpointing_func", None)
        if fn is None:
            continue
        inner = getattr(fn, "func", fn)  # functools.partial(checkpoint, **kwargs)
        name = f"{getattr(inner, '__module__', '?')}.{getattr(inner, '__qualname__', inner)}"
        keywords = getattr(fn, "keywords", None) or {}
        funcs.add(f"{name}({', '.join(f'{k}={v}' for k, v in sorted(keywords.items()))})")
    return {
        "enabled": bool(getattr(model, "is_gradient_checkpointing", False)),
        "functions": sorted(funcs),
    }


def _training_args(r: Resolved, settings: TrainSettings, work: Path) -> dict[str, Any]:
    """TrainingArguments shared by both engines (the genome, explicit everywhere).

    Gradient checkpointing: the Trainer switches it on only for the PEFT backend. An Unsloth
    model already has Unsloth's own checkpointing from get_peft_model (it chooses whether to
    offload), and a second gradient_checkpointing_enable from the Trainer, with
    use_reentrant=False, would rebind it with other arguments; the bench measures Unsloth's
    own mode, so the nights must run it too (both reports record the functions bound).
    """
    hf_checkpointing = r.backend != "unsloth"
    return {
        "output_dir": str(work / "trainer-state"),
        "max_steps": settings.steps,
        "num_train_epochs": 1,
        "per_device_train_batch_size": settings.per_device_batch,
        "gradient_accumulation_steps": settings.grad_accum,
        "learning_rate": settings.lr,
        "lr_scheduler_type": LR_SCHEDULER,
        "warmup_steps": WARMUP_RATIO,  # a float below 1 is a ratio in transformers 5
        "max_grad_norm": MAX_GRAD_NORM,
        "weight_decay": 0.0,
        "optim": "adamw_torch",
        "seed": settings.seed,
        "data_seed": settings.data_seed,
        "bf16": r.dtype == "bf16",
        "fp16": r.dtype == "fp16",
        "use_cpu": r.device == "cpu",
        "gradient_checkpointing": hf_checkpointing,
        "gradient_checkpointing_kwargs": {"use_reentrant": False} if hf_checkpointing else None,
        "logging_steps": 1,
        "save_strategy": "no",
        "report_to": "none",
        "disable_tqdm": True,
        "dataloader_num_workers": 0,
    }


def pad_collator(pad_id: int) -> Any:
    """Right-pad input_ids with pad_id and labels with -100."""
    import torch

    def collate(batch: list[dict[str, list[int]]]) -> dict[str, Any]:
        width = max(len(x["input_ids"]) for x in batch)
        ids = torch.full((len(batch), width), pad_id, dtype=torch.long)
        labels = torch.full((len(batch), width), -100, dtype=torch.long)
        mask = torch.zeros((len(batch), width), dtype=torch.long)
        for i, row in enumerate(batch):
            n = len(row["input_ids"])
            ids[i, :n] = torch.tensor(row["input_ids"], dtype=torch.long)
            labels[i, :n] = torch.tensor(row["labels"], dtype=torch.long)
            mask[i, :n] = 1
        return {"input_ids": ids, "labels": labels, "attention_mask": mask}

    return collate


def train_rows(
    loaded: Loaded,
    rows: list[dict[str, list[int]]],
    r: Resolved,
    settings: TrainSettings,
    work: Path,
) -> dict[str, Any]:
    """Train on pre-tokenised rows (input_ids + labels, -100 on the prompt)."""
    from datasets import Dataset

    if loaded.tokenizer.pad_token is None:
        loaded.tokenizer.pad_token = loaded.tokenizer.eos_token
    too_long = [
        len(row["input_ids"]) for row in rows if len(row["input_ids"]) > settings.max_length
    ]
    if too_long:
        raise ValueError(f"{len(too_long)} rows exceed max_length {settings.max_length}")
    dataset = Dataset.from_list(rows)
    if settings.engine == "trl":
        from trl import SFTConfig, SFTTrainer

        config = SFTConfig(
            **_training_args(r, settings, work),
            packing=False,
            max_length=settings.max_length,
            shuffle_dataset=False,
        )
        trainer = SFTTrainer(
            model=loaded.model,
            args=config,
            train_dataset=dataset,
            processing_class=loaded.tokenizer,
        )
    else:
        from transformers import Trainer, TrainingArguments

        config = TrainingArguments(**_training_args(r, settings, work), remove_unused_columns=False)
        trainer = Trainer(
            model=loaded.model,
            args=config,
            train_dataset=dataset,
            data_collator=pad_collator(int(loaded.tokenizer.pad_token_id)),
        )
    from transformers import PrinterCallback

    trainer.remove_callback(PrinterCallback)  # losses go into the report, not stdout
    start = time.perf_counter()
    result = trainer.train()
    seconds = time.perf_counter() - start
    losses = [round(float(e["loss"]), 6) for e in trainer.state.log_history if "loss" in e]
    vocab_after = int(loaded.model.get_input_embeddings().weight.shape[0])
    return {
        "engine": settings.engine,
        "steps": int(result.global_step),
        "train_s": round(seconds, 3),
        "losses": losses,
        "first_loss": losses[0] if losses else None,
        "final_loss": losses[-1] if losses else None,
        "rows": len(rows),
        "vocab_unchanged": vocab_after == loaded.vocab_before,
        "gradient_checkpointing": {
            "mode": checkpointing_mode(r.backend),
            **checkpointing_state(loaded.model),
        },
    }


def save_adapter(loaded: Loaded, adapter_dir: Path, base_hf_dir: Path) -> dict[str, Any]:
    """Save the PEFT adapter and check that it holds LoRA tensors only."""
    import json

    adapter_dir.mkdir(parents=True, exist_ok=True)
    loaded.model.save_pretrained(str(adapter_dir))
    cfg_path = adapter_dir / "adapter_config.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    cfg["base_model_name_or_path"] = str(base_hf_dir)
    cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    from safetensors import safe_open

    with safe_open(str(adapter_dir / "adapter_model.safetensors"), framework="pt") as fh:
        names = list(fh.keys())
    stray = [n for n in names if ".lora_A." not in n and ".lora_B." not in n]
    if stray:
        raise RuntimeError(f"adapter holds non-LoRA tensors (embeddings or heads?): {stray[:5]}")
    return {
        "dir": str(adapter_dir),
        "n_tensors": len(names),
        "r": cfg.get("r"),
        "lora_alpha": cfg.get("lora_alpha"),
        "lora_dropout": cfg.get("lora_dropout"),
        "use_rslora": cfg.get("use_rslora"),
        "use_dora": cfg.get("use_dora"),
        "modules_to_save": cfg.get("modules_to_save"),
        "target_modules": sorted(cfg.get("target_modules") or []),
    }
