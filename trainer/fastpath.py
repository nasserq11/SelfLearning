"""Qwen3.5's linear attention (Gated DeltaNet): which kernels a training run really uses.

Qwen3.5 mixes full-attention layers with Gated-DeltaNet layers. transformers runs a
Gated-DeltaNet layer either with the fast kernels of two optional packages or with a slow
reference implementation in plain PyTorch:

- flash-linear-attention (the `fla` module, shipped by the fla-core distribution): Triton
  kernels for the gated delta rule (`chunk_gated_delta_rule` while training,
  `fused_recurrent_gated_delta_rule` while decoding). The torch fallback loops over 64-token
  chunks in Python and is "more than an order of magnitude" slower (transformers' own
  warning);
- causal-conv1d (the `causal_conv1d` module): a CUDA kernel for the short causal
  convolution in front of the delta rule; without it the layer uses torch's conv1d.

transformers 5.17 picks the implementation once, when its modeling module is imported
(`use_kernel_func_from_hub_with_fallback`): it imports the package and keeps the function it
found in the closure variable `implementation` of a wrapper named after the torch function
(for example `torch_chunk_gated_delta_rule`), else the torch function itself. Older
versions bound `chunk_gated_delta_rule` and friends as module globals or instance
attributes. inspect_model() reads all of these from the globals the layer's own forward
sees, so a patched copy of the modeling code (Unsloth compiles one) is inspected, not the
original.

block_fast_path() hides both packages before transformers is imported, which forces the
torch fallback: the bench's `--linear-attn torch` measures how much the fast path is worth.
FallbackWarnings records transformers' warning that a function fell back to torch, the
run-time evidence next to the static view.

Module-level imports are stdlib only.
"""

from __future__ import annotations

import contextlib
import importlib.metadata
import inspect
import logging
import re
import sys
from typing import Any

LINEAR_ATTN_MODES = ("auto", "torch")
FAST_PACKAGES = ("fla", "causal_conv1d")  # import names
DISTRIBUTIONS = ("fla-core", "flash-linear-attention", "causal-conv1d", "triton", "kernels")

# Module-level names a Gated-DeltaNet forward calls, and the role each plays.
FUNCTION_ROLES = {
    # transformers >= 5.16: wrappers named after the torch reference functions
    "torch_chunk_gated_delta_rule": "chunk",
    "torch_recurrent_gated_delta_rule": "recurrent",
    "causal_conv1d_fn": "conv",
    "causal_conv1d_update": "conv_update",
    # older transformers (Qwen3-Next style): the fast functions under their own names
    "chunk_gated_delta_rule": "chunk",
    "fused_recurrent_gated_delta_rule": "recurrent",
}
# The same roles as instance attributes (older transformers set them in __init__).
ATTRIBUTE_ROLES = {
    "chunk_gated_delta_rule": "chunk",
    "recurrent_gated_delta_rule": "recurrent",
    "causal_conv1d_fn": "conv",
    "causal_conv1d_update": "conv_update",
}
HUB_LOGGER = "transformers.integrations.hub_kernels"
FALLBACK_RE = re.compile(
    r"`([A-Za-z0-9_]+)` is falling back to its reference PyTorch implementation"
)
LINEAR_ATTN_MODULES = ("transformers.models.qwen3_5", "transformers.models.qwen3_next")


def block_fast_path() -> list[str]:
    """Hide fla and causal_conv1d so transformers falls back to its torch implementation.

    Must run before transformers imports a Qwen3.5 modeling module (the choice is made at
    import). Returns the names blocked; raises if it is already too late.
    """
    loaded = [name for name in sys.modules if name.startswith(LINEAR_ATTN_MODULES)]
    if loaded:
        raise RuntimeError(
            f"cannot force the torch linear-attention path: {loaded[0]} is already imported"
        )
    for name in FAST_PACKAGES:
        sys.modules[name] = None  # type: ignore[assignment]  # `import fla` now raises ImportError
    return list(FAST_PACKAGES)


def implementation_of(fn: Any) -> Any:
    """The function a transformers fallback wrapper really calls (its closure variable
    `implementation`), else fn itself."""
    try:
        nonlocals = inspect.getclosurevars(fn).nonlocals
    except (TypeError, ValueError):
        return fn
    impl = nonlocals.get("implementation")
    return impl if callable(impl) else fn


def describe(fn: Any) -> str:
    """module.qualname of a callable."""
    module = getattr(fn, "__module__", None) or "?"
    name = getattr(fn, "__qualname__", None) or getattr(fn, "__name__", None) or repr(fn)
    return f"{module}.{name}"


def provider(qualified: str | None) -> str | None:
    """Which package an implementation comes from: fla, causal-conv1d, torch (transformers'
    reference code) or other (for example a hub kernel or an Unsloth replacement)."""
    if not qualified:
        return None
    if qualified == "fla" or qualified.startswith("fla."):
        return "fla"
    if qualified.startswith("causal_conv1d"):
        return "causal-conv1d"
    if qualified.startswith("transformers."):
        return "torch"
    return "other"


def package_versions() -> dict[str, str | None]:
    versions: dict[str, str | None] = {}
    for dist in DISTRIBUTIONS:
        try:
            versions[dist] = importlib.metadata.version(dist)
        except importlib.metadata.PackageNotFoundError:
            versions[dist] = None
    return versions


def _forward_globals(cls: type) -> tuple[str | None, dict[str, Any]]:
    forward = getattr(cls, "forward", None)
    if forward is None:
        return None, {}
    with contextlib.suppress(ValueError):  # a wrapper cycle: inspect the outer function
        forward = inspect.unwrap(forward)
    return getattr(forward, "__module__", None), dict(getattr(forward, "__globals__", {}) or {})


def inspect_model(model: Any) -> dict[str, Any]:
    """Which linear-attention implementations a loaded model's Gated-DeltaNet layers call.

    fast_path is "full" (fla and causal-conv1d), "partial" (one of them), "none" (the torch
    fallback for both) or None when the model has no Gated-DeltaNet layer.
    """
    classes: dict[str, dict[str, Any]] = {}
    roles: dict[str, set[str]] = {}
    layers = 0
    for module in model.modules():
        cls = type(module)
        if not cls.__name__.endswith("GatedDeltaNet"):
            continue
        layers += 1
        key = f"{cls.__module__}.{cls.__qualname__}"
        if key in classes:
            classes[key]["layers"] += 1
            continue
        forward_module, globs = _forward_globals(cls)
        functions: dict[str, str] = {}
        for name, role in FUNCTION_ROLES.items():
            value = globs.get(name)
            if callable(value):
                functions.setdefault(role, describe(implementation_of(value)))
        for attr, role in ATTRIBUTE_ROLES.items():
            value = getattr(module, attr, None)
            if callable(value):
                functions[role] = describe(implementation_of(value))
        for role, qualified in functions.items():
            roles.setdefault(role, set()).add(provider(qualified) or "?")
        classes[key] = {"forward_module": forward_module, "functions": functions, "layers": 1}

    def one(role: str) -> str | None:
        found = roles.get(role)
        if not found:
            return None
        return next(iter(found)) if len(found) == 1 else "mixed"

    chunk, conv = one("chunk"), one("conv")
    if not layers:
        fast_path = None
    else:
        fast = [chunk == "fla", conv == "causal-conv1d"]
        fast_path = "full" if all(fast) else "partial" if any(fast) else "none"
    return {
        "present": bool(layers),
        "layers": layers,
        "chunk": chunk,
        "recurrent": one("recurrent"),
        "conv": conv,
        "fast_path": fast_path,
        "classes": classes,
        "packages": package_versions(),
    }


class FallbackWarnings(logging.Handler):
    """Collects transformers' "`<function>` is falling back to its reference PyTorch
    implementation" warnings: run-time evidence of the slow path."""

    def __init__(self) -> None:
        super().__init__(level=logging.WARNING)
        self.names: set[str] = set()

    def emit(self, record: logging.LogRecord) -> None:
        try:
            message = record.getMessage()
        except Exception:  # a malformed record must never break training
            return
        match = FALLBACK_RE.search(message)
        if match:
            self.names.add(match.group(1))

    def install(self) -> FallbackWarnings:
        logger = logging.getLogger(HUB_LOGGER)
        # Its own level, so a library that quiets transformers' root logger cannot hide it.
        logger.setLevel(logging.WARNING)
        logger.addHandler(self)
        return self

    def remove(self) -> None:
        logging.getLogger(HUB_LOGGER).removeHandler(self)
