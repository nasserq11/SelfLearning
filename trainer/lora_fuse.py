"""Fit a converted LoRA adapter to the served base GGUF: fuse split pairs, check every tensor.

Why this step exists (found in review, reproduced on the pinned llama.cpp b12973):
convert_hf_to_gguf.py fuses two pairs of Qwen3.5's Gated-DeltaNet input projections into one
tensor each, in every linear-attention layer (conversion/qwen.py, _SHARED_INPUT_MERGES):

  blk.N.attn_qkv_gate.weight   = [attn_qkv ; attn_gate]    (HF in_proj_qkv, in_proj_z)
  blk.N.ssm_beta_alpha.weight  = [ssm_beta ; ssm_alpha]    (HF in_proj_b, in_proj_a)

convert_lora_to_gguf.py deliberately does not fuse LoRA tensors (_merge_shared_input skips
anything with get_lora_A_B), so it writes separate pairs for attn_qkv, attn_gate, ssm_beta
and ssm_alpha. llama.cpp's adapter loader looks every pair up by exact name
(src/llama-adapter.cpp), so llama-server refuses such an adapter on a standard Qwen3.5 GGUF:
"LoRA tensor 'blk.0.attn_gate.weight' does not exist in base model". Upstream master was the
same on 2026-12-04.

The fix keeps the genome (LoRA on every Gated-DeltaNet projection) and the standard served
GGUF: the LoRA pairs are fused exactly. For parts i with A_i (r_i x in) and B_i (out_i x r_i):

  A = [A_1 ; A_2]                         ((r_1 + r_2) x in)
  B = [[c_1 B_1, 0], [0, c_2 B_2]]        ((out_1 + out_2) x (r_1 + r_2)),  c_i = (r_1+r_2) / r_i

so B @ A stacks c_1 B_1 A_1 over c_2 B_2 A_2, in the order the base fuses the weights.
llama.cpp scales every LoRA product by alpha / rank, where rank is that tensor's own rank
(r_1 + r_2 here; llama-adapter.h, get_scale), so each block keeps its scale alpha / r_i. With
the genome's equal ranks c_i = 2, which is exact in f16 and f32. A part that the adapter does
not train gets zero rows.

Then every adapter pair is checked against the base GGUF by name and shape, exactly as the
loader checks it, so an adapter that a server would refuse fails here, at conversion time.

Only the planning functions are pure Python (unit-tested without numpy); the GGUF reading
and writing use numpy and the pinned gguf-py from the llama.cpp checkout.
"""

from __future__ import annotations

import os
import re
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# fused base tensor -> its parts, in the order the base converter concatenates them (rows).
# Must equal the pinned converter's _SHARED_INPUT_MERGES (tests/integration checks that).
FUSED_PARTS: dict[str, tuple[str, ...]] = {
    "attn_qkv_gate": ("attn_qkv", "attn_gate"),
    "ssm_beta_alpha": ("ssm_beta", "ssm_alpha"),
}

_BLOCK = re.compile(r"^blk\.(\d+)\.(.+)\.weight$")


class AdapterBaseMismatch(RuntimeError):
    """The adapter cannot be served on this base GGUF."""


@dataclass(frozen=True)
class PairShape:
    """ggml shapes (ne) of one LoRA pair, as llama.cpp sees them."""

    a: tuple[int, int]  # lora_a: (n_in, rank)
    b: tuple[int, int]  # lora_b: (rank, n_out)

    @property
    def rank(self) -> int:
        return self.a[1]


@dataclass(frozen=True)
class FuseGroup:
    target: str  # fused base tensor, e.g. blk.0.attn_qkv_gate.weight
    parts: tuple[str | None, ...]  # adapter pair per part (None: not trained -> zero rows)
    rows: tuple[int, ...]  # output rows of each part, in base order
    ranks: tuple[int, ...]  # rank of each present part

    @property
    def rank(self) -> int:
        return sum(self.ranks)


@dataclass
class FitPlan:
    keep: list[str] = field(default_factory=list)  # pairs that map 1:1 onto a base tensor
    fuse: list[FuseGroup] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def summary(self) -> dict[str, Any]:
        kinds: dict[str, int] = {}
        for group in self.fuse:
            kind = _BLOCK.match(group.target)
            key = kind.group(2) if kind else group.target
            kinds[key] = kinds.get(key, 0) + 1
        return {
            "pairs_kept": len(self.keep),
            "pairs_fused": sum(sum(p is not None for p in g.parts) for g in self.fuse),
            "fused_tensors": kinds,
            "fused_rank": sorted({g.rank for g in self.fuse}),
            "zero_parts": sum(sum(p is None for p in g.parts) for g in self.fuse),
        }


def _fusion_target(name: str, base: Mapping[str, Sequence[int]]) -> tuple[str, int] | None:
    """(fused base tensor, part index) when `name` is one part of a tensor the base fuses."""
    match = _BLOCK.match(name)
    if match is None:
        return None
    bid, kind = match.groups()
    for fused, parts in FUSED_PARTS.items():
        target = f"blk.{bid}.{fused}.weight"
        if kind in parts and target in base:
            return target, parts.index(kind)
    return None


def plan_fit(adapter: Mapping[str, PairShape], base: Mapping[str, Sequence[int]]) -> FitPlan:
    """Decide, from names and ggml shapes only, how the adapter maps onto the base.

    adapter: base tensor name (blk.0.attn_qkv.weight) -> shapes of its LoRA pair;
    base: tensor name -> ggml shape (ne) of every tensor in the base GGUF.
    """
    plan = FitPlan()
    grouped: dict[str, dict[int, str]] = {}
    for name in sorted(adapter):
        shape = adapter[name]
        embd = name.endswith("token_embd.weight")
        if not embd and shape.a[1] != shape.b[0]:
            plan.errors.append(f"{name}: lora_a rank {shape.a[1]} != lora_b rank {shape.b[0]}")
            continue
        if name in base:
            ne = tuple(base[name])
            if embd:
                # llama.cpp stores embedding LoRA flipped (llama-adapter.cpp); the genome never
                # trains embeddings, so this only mirrors the loader's own check
                fits = len(ne) == 2 and ne[0] == shape.b[1] and ne[1] == shape.a[1]
            else:
                fits = len(ne) == 2 and ne[0] == shape.a[0] and ne[1] == shape.b[1]
            if not fits:
                plan.errors.append(
                    f"{name}: adapter shape (in {shape.a[0]}, out {shape.b[1]}) does not fit "
                    f"the base tensor {list(ne)}"
                )
            else:
                plan.keep.append(name)
            continue
        target = _fusion_target(name, base)
        if target is None:
            plan.errors.append(f"{name}: no such tensor in the base GGUF")
            continue
        grouped.setdefault(target[0], {})[target[1]] = name
    for target in sorted(grouped):
        _plan_group(plan, target, grouped[target], adapter, tuple(base[target]))
    return plan


def _plan_group(
    plan: FitPlan,
    target: str,
    present: dict[int, str],
    adapter: Mapping[str, PairShape],
    ne: tuple[int, ...],
) -> None:
    match = _BLOCK.match(target)
    assert match is not None
    n_parts = len(FUSED_PARTS[match.group(2)])
    if len(ne) != 2:
        plan.errors.append(f"{target}: base tensor is not a matrix: {list(ne)}")
        return
    n_in, n_out = ne
    rows: list[int | None] = [None] * n_parts
    for idx, name in present.items():
        shape = adapter[name]
        if shape.a[0] != n_in:
            plan.errors.append(f"{name}: input size {shape.a[0]} != {target} input size {n_in}")
            return
        rows[idx] = shape.b[1]
    missing = [i for i, r in enumerate(rows) if r is None]
    known = sum(r for r in rows if r is not None)
    if len(missing) > 1:
        plan.errors.append(f"{target}: more than one part is missing; cannot place the rows")
        return
    if missing:
        rest = n_out - known
        if rest <= 0:
            plan.errors.append(f"{target}: parts already fill {known} of {n_out} rows")
            return
        rows[missing[0]] = rest
    final_rows = tuple(int(r) for r in rows if r is not None)
    if sum(final_rows) != n_out:
        plan.errors.append(f"{target}: parts have {sum(final_rows)} rows, the base has {n_out}")
        return
    parts = tuple(present.get(i) for i in range(n_parts))
    ranks = tuple(adapter[p].rank for p in parts if p is not None)
    plan.fuse.append(FuseGroup(target=target, parts=parts, rows=final_rows, ranks=ranks))


# ---------------------------------------------------------------------------------------
# numerics (numpy)


def fuse_pair(parts: Sequence[tuple[Any, Any] | None], rows: Sequence[int]) -> tuple[Any, Any]:
    """Fuse LoRA pairs block-diagonally (see the module docstring).

    parts[i] is (A_i, B_i) as numpy arrays in PyTorch layout, A_i (r_i, n_in) and
    B_i (out_i, r_i), or None for a part without LoRA; rows[i] is out_i. Returns (A, B).
    """
    import numpy as np

    present = [p for p in parts if p is not None]
    if not present:
        raise ValueError("nothing to fuse")
    dtypes = {np.dtype(a.dtype) for a, _ in present} | {np.dtype(b.dtype) for _, b in present}
    dtype = dtypes.pop() if len(dtypes) == 1 else np.dtype(np.float32)
    if dtype not in (np.dtype(np.float16), np.dtype(np.float32)):
        raise ValueError(f"fusing needs f16 or f32 LoRA tensors, got {dtype}")
    rank = sum(int(a.shape[0]) for a, _ in present)
    a_fused = np.concatenate([np.asarray(a, dtype=np.float32) for a, _ in present], axis=0)
    b_fused = np.zeros((int(sum(rows)), rank), dtype=np.float32)
    row = col = 0
    for part, n_rows in zip(parts, rows, strict=True):
        if part is not None:
            a, b = part
            r = int(a.shape[0])
            if tuple(b.shape) != (n_rows, r):
                raise ValueError(f"lora_b shape {tuple(b.shape)} != ({n_rows}, {r})")
            b_fused[row : row + n_rows, col : col + r] = np.asarray(b, dtype=np.float32) * (
                rank / r
            )
            col += r
        row += n_rows
    with np.errstate(over="ignore"):  # checked right below
        a_out, b_out = a_fused.astype(dtype), b_fused.astype(dtype)
    if not (np.isfinite(a_out).all() and np.isfinite(b_out).all()):
        raise ValueError("fused LoRA tensor overflowed (non-finite values)")
    return a_out, b_out


# ---------------------------------------------------------------------------------------
# GGUF files (the pinned gguf-py)


def import_gguf(llama_cpp_dir: str | os.PathLike[str] | None = None) -> Any:
    """The gguf module of the pinned llama.cpp checkout (gguf-py next to the converters)."""
    if llama_cpp_dir is not None:
        gguf_py = str(Path(llama_cpp_dir) / "gguf-py")
        if gguf_py not in sys.path:
            sys.path.insert(1, gguf_py)
    import gguf

    return gguf


def _field(reader: Any, name: str) -> Any:
    f = reader.fields.get(name)
    return None if f is None else f.contents()


def fit_to_base(
    adapter_gguf: str | os.PathLike[str],
    base_gguf: str | os.PathLike[str],
    out_gguf: str | os.PathLike[str],
    *,
    llama_cpp_dir: str | os.PathLike[str] | None = None,
) -> dict[str, Any]:
    """Write out_gguf: the adapter with split pairs fused to match base_gguf.

    Raises AdapterBaseMismatch when a tensor would be refused by llama.cpp. When nothing needs
    fusing, out_gguf is a byte-for-byte copy of adapter_gguf (renamed if the paths differ).
    """
    gguf = import_gguf(llama_cpp_dir)
    adapter_path, out_path = Path(adapter_gguf), Path(out_gguf)
    base_reader = gguf.GGUFReader(str(base_gguf))
    base = {t.name: tuple(int(x) for x in t.shape) for t in base_reader.tensors}
    base_arch = _field(base_reader, "general.architecture")
    reader = gguf.GGUFReader(str(adapter_path))
    arch = _field(reader, "general.architecture")
    if _field(reader, "general.type") != "adapter" or _field(reader, "adapter.type") != "lora":
        raise AdapterBaseMismatch(f"{adapter_path} is not a LoRA adapter GGUF")
    if arch != base_arch:
        raise AdapterBaseMismatch(f"adapter architecture {arch} != base architecture {base_arch}")
    tensors = {t.name: t for t in reader.tensors}
    shapes: dict[str, PairShape] = {}
    extra: list[str] = []
    for name, t in tensors.items():
        if name.endswith(".lora_a"):
            b = tensors.get(name[: -len("a")] + "b")
            if b is None:
                raise AdapterBaseMismatch(f"{name} has no lora_b")
            shapes[name[: -len(".lora_a")]] = PairShape(
                a=(int(t.shape[0]), int(t.shape[1])), b=(int(b.shape[0]), int(b.shape[1]))
            )
        elif not name.endswith(".lora_b"):
            extra.append(name)
    plan = plan_fit(shapes, base)
    if extra:
        # llama.cpp skips *_norm.weight in adapters and refuses anything else
        unknown = [n for n in extra if not n.endswith("_norm.weight")]
        if unknown:
            plan.errors.append(f"tensors that are not LoRA pairs: {unknown[:5]}")
    if plan.errors:
        shown = "\n  ".join(plan.errors[:12])
        more = f"\n  ... and {len(plan.errors) - 12} more" if len(plan.errors) > 12 else ""
        raise AdapterBaseMismatch(
            f"{adapter_path.name} does not fit {Path(base_gguf).name}:\n  {shown}{more}"
        )
    summary: dict[str, Any] = {
        "base_gguf": str(base_gguf),
        "architecture": arch,
        "alpha": _field(reader, "adapter.lora.alpha"),
        **plan.summary(),
    }
    if not plan.fuse:
        if adapter_path != out_path:
            adapter_path.replace(out_path)
        summary["rewritten"] = False
        return summary
    _write_fused(reader, tensors, plan, out_path, gguf)
    summary["rewritten"] = True
    return summary


def _pair_arrays(tensors: dict[str, Any], pair: str) -> tuple[Any, Any]:
    """(A, B) of one adapter pair as numpy arrays in PyTorch layout (F16 or F32 only)."""
    import numpy as np

    a, b = tensors[pair + ".lora_a"], tensors[pair + ".lora_b"]
    for t in (a, b):
        if t.tensor_type.name not in ("F16", "F32"):
            raise AdapterBaseMismatch(
                f"{t.name} is {t.tensor_type.name}; fusing needs F16 or F32 LoRA tensors "
                "(convert with --outtype f16)"
            )
    return np.asarray(a.data), np.asarray(b.data)


def _write_fused(
    reader: Any, tensors: dict[str, Any], plan: FitPlan, out_path: Path, gguf: Any
) -> None:
    import numpy as np

    first_part: dict[str, FuseGroup] = {}
    skip: set[str] = set()
    for group in plan.fuse:
        names = [p for p in group.parts if p is not None]
        first_part[names[0]] = group
        skip.update(names[1:])
    arch = reader.fields["general.architecture"].contents()
    tmp = out_path.with_name(out_path.name + ".tmp")
    writer = gguf.GGUFWriter(str(tmp), arch=arch, endianess=reader.endianess)
    for f in reader.fields.values():
        if f.name == "general.architecture" or f.name.startswith("GGUF."):
            continue
        if f.name == "general.alignment":
            writer.data_alignment = int(f.contents())
        vtype = f.types[0]
        sub = f.types[-1] if vtype == gguf.GGUFValueType.ARRAY else None
        writer.add_key_value(f.name, f.contents(), vtype, sub_type=sub)
    for name, t in tensors.items():
        if not name.endswith(".lora_a"):
            if name.endswith(".lora_b"):
                continue  # written right after its lora_a
            writer.add_tensor(name, np.asarray(t.data), raw_dtype=t.tensor_type)
            continue
        pair = name[: -len(".lora_a")]
        if pair in skip:
            continue
        b_tensor = tensors[pair + ".lora_b"]
        if pair in first_part:
            group = first_part[pair]
            parts = [None if p is None else _pair_arrays(tensors, p) for p in group.parts]
            a_fused, b_fused = fuse_pair(parts, group.rows)
            writer.add_tensor(group.target + ".lora_a", a_fused)
            writer.add_tensor(group.target + ".lora_b", b_fused)
        else:
            writer.add_tensor(name, np.asarray(t.data), raw_dtype=t.tensor_type)
            b_data = np.asarray(b_tensor.data)
            writer.add_tensor(pair + ".lora_b", b_data, raw_dtype=b_tensor.tensor_type)
    writer.write_header_to_file()
    writer.write_kv_data_to_file()
    writer.write_tensors_to_file()
    writer.close()
    tmp.replace(out_path)
