"""Schemas for config/tier.yaml (written by infra/proxmox/inventory.sh) and
config/capacity.yaml (written by brainctl bench), with the shared-contract rules.

Tier from VRAM: below 14 GiB -> g12, below 20 GiB -> g16, otherwise g24. Two or more
GPUs -> g24x2 only if every one is a 24 GiB card, else the tier of the smallest card. A
"24 GiB card" means 23.5 GiB or more as nvidia-smi reports it (an RTX 4090 shows
24564 MiB), the same reading as infra/proxmox/lib/inventory.py, which writes the file.
bf16 only if every GPU has compute capability 8.0 or more; lora_dtype follows bf16.

inventory.sh --host cannot see VRAM or compute capability (the GPU is bound to vfio), so
it writes provisional values (tier g12, bf16 false, lora_dtype fp16) with
measured_in: host; --vm in the brain VM measures them and sets measured_in: brain-vm.
Consumers trust tier and lora_dtype only from a brain-vm file (TierFile.measured()).

YAML note for writers: quote PCI ids. Unquoted, YAML 1.1 reads 01:00.0 or 0000:01:00.0
as a base-60 number, which these schemas reject.

capacity.yaml grew without breaking older files: every train section still has seq1024
and seq2048 (the M0 contract) and may add longer lengths (seq4096, seq8192, ...); a model
may add gate (gate throughput per slot count: np4, np16; a failed run is {slots, error}),
train_variants (the same lengths with another backend, with the linear-attention kernels
forced to torch, or batched without gradient checkpointing) and night_estimate
(arithmetic on the measurements, marked estimate: true); night_responder
may be null when a run did not measure it; a file from a test rental carries a rental
section (provider, price, the machine) and is never the box's config/capacity.yaml. Each
new part is checked when present.
"""

from __future__ import annotations

import datetime as dt
import re
from pathlib import Path
from typing import Annotated, Any, Literal

import yaml
from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    NonNegativeFloat,
    NonNegativeInt,
    PositiveFloat,
    PositiveInt,
    ValidationError,
    model_validator,
)

Tier = Literal["g12", "g16", "g24", "g24x2"]
TIERS: tuple[str, ...] = ("g12", "g16", "g24", "g24x2")
GIB = 1024  # MiB per GiB
G24_CARD_MIB = int(23.5 * GIB)  # a "24 GiB card" for the two-GPU rule
BASE_MODELS = ("qwen3.5-2b", "qwen3.5-4b")


def tier_for_vram(vram_mib: list[int]) -> str:
    """The tier for a list of per-GPU VRAM sizes in MiB (shared contract)."""
    if not vram_mib:
        raise ValueError("no GPU")

    def single(mib: int) -> str:
        gib = mib / GIB
        if gib < 14:
            return "g12"
        if gib < 20:
            return "g16"
        return "g24"

    if len(vram_mib) == 1:
        return single(vram_mib[0])
    if all(mib >= G24_CARD_MIB for mib in vram_mib):
        return "g24x2"
    return single(min(vram_mib))


def cc_tuple(cc: str) -> tuple[int, int]:
    major, minor = cc.split(".")
    return int(major), int(minor)


def bf16_for(ccs: list[str]) -> bool:
    """bf16 needs compute capability 8.0+ on every GPU."""
    return bool(ccs) and all(cc_tuple(cc) >= (8, 0) for cc in ccs)


def _cc(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        value = f"{float(value):.1f}"
    if not isinstance(value, str) or not re.fullmatch(r"\d+\.\d+", value):
        raise ValueError(f"compute_capability must look like '8.6', got {value!r}")
    return value


def _utc(value: dt.datetime) -> dt.datetime:
    if value.tzinfo is None or value.utcoffset() != dt.timedelta(0):
        raise ValueError("timestamps must be UTC ISO 8601 (for example 2026-12-04T05:00:00Z)")
    return value


def _pci(value: Any) -> Any:
    if not isinstance(value, str):
        raise ValueError(
            f"PCI ids must be quoted strings in YAML (got {value!r}; "
            "unquoted 01:00.0 parses as a number)"
        )
    return value


ComputeCapability = Annotated[str | None, BeforeValidator(_cc)]
UtcTime = Annotated[dt.datetime, AfterValidator(_utc)]
PciId = Annotated[str, BeforeValidator(_pci)]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


# ---------------------------------------------------------------------------------------
# config/tier.yaml


class GpuInfo(_Strict):
    name: str
    pci_id: PciId
    vram_mib: NonNegativeInt | None
    compute_capability: ComputeCapability


class CpuInfo(_Strict):
    model: str | None
    cores: PositiveInt | None
    threads: PositiveInt | None


class DiskInfo(_Strict):
    name: str
    model: str | None
    size_gb: NonNegativeFloat
    rotational: bool


class IommuInfo(_Strict):
    enabled: bool | None  # null when only the brain VM was inventoried
    gpu_group_isolated: bool | None
    gpu_group_devices: list[PciId]


class TierFile(_Strict):
    schema_: Literal[1] = Field(alias="schema")
    tier: Tier | None
    gpus: list[GpuInfo]
    bf16: bool | None
    lora_dtype: Literal["bf16", "fp16"] | None
    cpu: CpuInfo
    ram_gib: PositiveFloat | None
    disks: list[DiskInfo]
    iommu: IommuInfo
    psu_watts: PositiveInt | None
    measured_in: Literal["host", "brain-vm"]
    generated_at: UtcTime

    def measured(self) -> bool:
        """True when VRAM (hence tier) and the LoRA dtype were measured in the brain VM."""
        return self.measured_in == "brain-vm" and all(g.vram_mib is not None for g in self.gpus)

    @model_validator(mode="after")
    def _rules(self) -> TierFile:
        cores, threads = self.cpu.cores, self.cpu.threads
        if cores is not None and threads is not None and threads < cores:
            raise ValueError("cpu.threads is smaller than cpu.cores")
        vram = [g.vram_mib for g in self.gpus]
        ccs = [g.compute_capability for g in self.gpus]
        if self.measured_in == "brain-vm":
            if not self.gpus:
                raise ValueError("measured in the brain VM but no GPU is listed")
            missing = [g.name for g in self.gpus if g.vram_mib is None]
            if missing:
                raise ValueError(f"brain-vm measurement lacks vram_mib: {missing}")
            if self.tier is None or self.bf16 is None or self.lora_dtype is None:
                raise ValueError("brain-vm measurement must set tier, bf16 and lora_dtype")
        if self.tier is not None and self.gpus and all(v is not None for v in vram):
            expected = tier_for_vram([int(v) for v in vram if v is not None])
            if self.tier != expected:
                raise ValueError(
                    f"tier {self.tier} does not match the VRAM {vram} MiB (expected {expected})"
                )
        if self.bf16 is not None and self.gpus and all(c is not None for c in ccs):
            expected_bf16 = bf16_for([c for c in ccs if c is not None])
            if self.bf16 != expected_bf16:
                raise ValueError(f"bf16 {self.bf16} does not match compute capability {ccs}")
        if self.bf16 and not (self.gpus and all(c is not None for c in ccs)):
            raise ValueError("bf16 true needs a measured compute capability on every GPU")
        if (
            self.bf16 is not None
            and self.lora_dtype is not None
            and self.lora_dtype != ("bf16" if self.bf16 else "fp16")
        ):
            raise ValueError(f"lora_dtype {self.lora_dtype} does not follow bf16 {self.bf16}")
        return self


# ---------------------------------------------------------------------------------------
# config/capacity.yaml


class ServeBench(BaseModel):
    model_config = ConfigDict(extra="allow")
    quant: str
    ctx: PositiveInt
    slots: PositiveInt
    prompt_tokens_per_s: PositiveFloat
    gen_tokens_per_s: PositiveFloat
    first_token_ms_p50: PositiveFloat
    first_token_ms_p95: PositiveFloat

    @model_validator(mode="after")
    def _order(self) -> ServeBench:
        if self.first_token_ms_p95 < self.first_token_ms_p50:
            raise ValueError("first_token_ms_p95 is below first_token_ms_p50")
        return self


class SeqBench(BaseModel):
    model_config = ConfigDict(extra="allow")
    peak_vram_mib: NonNegativeInt | None
    step_time_s: PositiveFloat | None
    ok: bool

    @model_validator(mode="after")
    def _ok(self) -> SeqBench:
        if self.ok and self.step_time_s is None:
            raise ValueError("ok: true needs step_time_s")
        return self


_SEQ_KEY = re.compile(r"^seq(\d+)$")
_GATE_KEY = re.compile(r"^np(\d+)$")


def _sub(model: type[BaseModel], value: Any, where: str) -> Any:
    """Validate a part kept as plain data (an extra key) and name it in the error."""
    try:
        return model.model_validate(value)
    except ValidationError as exc:
        raise ValueError(f"{where}: {exc}") from exc


def _extra_seqs(extra: dict[str, Any] | None, where: str) -> dict[int, SeqBench]:
    out = {}
    for key, value in (extra or {}).items():
        m = _SEQ_KEY.match(key)
        if m:
            out[int(m.group(1))] = _sub(SeqBench, value, f"{where}.{key}")
    return out


class TrainBench(BaseModel):
    model_config = ConfigDict(extra="allow")
    lora_dtype: Literal["bf16", "fp16", "fp32"]
    seq1024: SeqBench
    seq2048: SeqBench

    @model_validator(mode="after")
    def _more_lengths(self) -> TrainBench:
        _extra_seqs(self.model_extra, "train")
        return self

    def seqs(self) -> dict[int, SeqBench]:
        """Every measured length, shortest first (1024 and 2048 always among them)."""
        out = {1024: self.seq1024, 2048: self.seq2048, **_extra_seqs(self.model_extra, "train")}
        return dict(sorted(out.items()))


class TrainVariant(BaseModel):
    """A comparison run (train_variants.<name>): its lengths, or why it did not run."""

    model_config = ConfigDict(extra="allow")
    backend: str
    skipped: str | None = None
    error: str | None = None

    @model_validator(mode="after")
    def _lengths(self) -> TrainVariant:
        _extra_seqs(self.model_extra, "train_variants")
        return self

    def seqs(self) -> dict[int, SeqBench]:
        return dict(sorted(_extra_seqs(self.model_extra, "train_variants").items()))


class GateBench(BaseModel):
    """Gate throughput at one slot count (gate.np<N>), or why it was not measured: a gate
    run that failed is recorded as {slots, error} (the rest of the file still counts)."""

    model_config = ConfigDict(extra="allow")
    slots: PositiveInt
    error: str | None = None
    requests: PositiveInt | None = None
    requests_per_s: PositiveFloat | None = None
    gen_tokens_per_s: NonNegativeFloat | None = None
    latency_ms_p50: PositiveFloat | None = None
    latency_ms_p95: PositiveFloat | None = None

    @model_validator(mode="after")
    def _measured(self) -> GateBench:
        if self.error is not None:
            return self
        names = ("requests", "requests_per_s", "gen_tokens_per_s", "latency_ms_p50",
                 "latency_ms_p95")  # fmt: skip
        missing = [n for n in names if getattr(self, n) is None]
        if missing:
            raise ValueError(f"a measured gate needs {', '.join(missing)} (or an error)")
        p50, p95 = self.latency_ms_p50 or 0.0, self.latency_ms_p95 or 0.0
        if p95 < p50:
            raise ValueError("latency_ms_p95 is below latency_ms_p50")
        return self


class NightEstimate(BaseModel):
    """Arithmetic on the measured rates, never a measurement (estimate: true)."""

    model_config = ConfigDict(extra="allow")
    estimate: Literal[True]
    possible: bool
    total_min: dict[str, NonNegativeFloat] | None = None


class ModelBench(BaseModel):
    model_config = ConfigDict(extra="allow")
    serve: ServeBench
    train: TrainBench
    restart_s: PositiveFloat
    convert_s: PositiveFloat

    @model_validator(mode="after")
    def _optional_parts(self) -> ModelBench:
        self.gates()
        self.variants()
        self.night()
        return self

    def gates(self) -> dict[int, GateBench]:
        raw = (self.model_extra or {}).get("gate")
        if raw is None:
            return {}
        if not isinstance(raw, dict):
            raise ValueError("gate must map np<slots> to a gate measurement")
        out = {}
        for key, value in raw.items():
            m = _GATE_KEY.match(str(key))
            if not m:
                raise ValueError(f"gate keys look like np4 or np16, got {key!r}")
            gate = _sub(GateBench, value, f"gate.{key}")
            if gate.slots != int(m.group(1)):
                raise ValueError(f"gate.{key} measured {gate.slots} slots")
            out[int(m.group(1))] = gate
        return dict(sorted(out.items()))

    def variants(self) -> dict[str, TrainVariant]:
        raw = (self.model_extra or {}).get("train_variants")
        if raw is None:
            return {}
        if not isinstance(raw, dict):
            raise ValueError("train_variants must map a name to a comparison run")
        return {k: _sub(TrainVariant, v, f"train_variants.{k}") for k, v in raw.items()}

    def night(self) -> NightEstimate | None:
        raw = (self.model_extra or {}).get("night_estimate")
        return None if raw is None else _sub(NightEstimate, raw, "night_estimate")


class NightResponder(BaseModel):
    model_config = ConfigDict(extra="allow")
    model: str
    quant: str
    first_token_ms_p50: PositiveFloat
    gen_tokens_per_s: PositiveFloat


class GpuBench(BaseModel):
    model_config = ConfigDict(extra="allow")
    power_limit_w: PositiveFloat | None
    temp_c_at_85pct_power: float | None


_MODEL_KEY = re.compile(r"^[a-z0-9][a-z0-9.\-]*$")
_TOP_LEVEL = {
    "schema",
    "measured_at",
    "real",
    "note",
    "tier",
    "llama_cpp_commit",
    "rental",
    "night_responder",
    "gpu",
}


class Capacity(BaseModel):
    """config/capacity.yaml. Every key that is not a known top-level key is one base
    model (qwen3.5-2b, qwen3.5-4b, ...)."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)
    __pydantic_extra__: dict[str, ModelBench] = Field(init=False)

    schema_: Literal[1] = Field(alias="schema")
    measured_at: UtcTime
    real: bool = True
    note: str | None = None
    tier: Tier | None
    llama_cpp_commit: Annotated[str, Field(pattern=r"^[0-9a-f]{7,40}$")]
    # A test rental's file (infra/rental/run-test.sh): provider, price and the machine.
    rental: dict[str, Any] | None = None
    # null when the run did not measure it (a test rental measures it once, not per model).
    night_responder: NightResponder | None = None
    gpu: GpuBench

    @property
    def models(self) -> dict[str, ModelBench]:
        return dict(self.__pydantic_extra__ or {})

    @model_validator(mode="after")
    def _rules(self) -> Capacity:
        models = self.models
        if not models:
            raise ValueError("no base model was measured")
        bad = [k for k in models if not _MODEL_KEY.match(k)]
        if bad:
            raise ValueError(f"model keys must be lowercase names like qwen3.5-2b: {bad}")
        if self.real:
            if self.tier is None:
                raise ValueError("a real capacity file needs the tier")
            # A rented GPU's limit may not be readable; the box's always is.
            if self.gpu.power_limit_w is None and self.rental is None:
                raise ValueError("a real capacity file needs gpu.power_limit_w")
            for name, bench in models.items():
                if bench.train.lora_dtype == "fp32":
                    raise ValueError(f"{name}: real training runs bf16 or fp16, not fp32")
                runs = {"train": bench.train.seqs()}
                runs.update({f"train_variants.{k}": v.seqs() for k, v in bench.variants().items()})
                for where, seqs in runs.items():
                    for length, seq in seqs.items():
                        if seq.ok and seq.peak_vram_mib is None:
                            raise ValueError(
                                f"{name}: a real measurement needs peak_vram_mib "
                                f"({where}.seq{length})"
                            )
        return self

    def missing_base_models(self) -> list[str]:
        return [m for m in BASE_MODELS if m not in self.models]


# ---------------------------------------------------------------------------------------
# Files


class SchemaError(ValueError):
    pass


def _load_yaml(path: Path) -> Any:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise SchemaError(f"{path}: not valid YAML: {exc}") from exc


def _validate(model: type[BaseModel], data: Any, where: str) -> Any:
    try:
        return model.model_validate(data)
    except ValidationError as exc:
        raise SchemaError(f"{where}: {exc}") from exc


def load_tier(path: Path) -> TierFile:
    return _validate(TierFile, _load_yaml(path), str(path))


def load_capacity(path: Path) -> Capacity:
    return _validate(Capacity, _load_yaml(path), str(path))


def validate_capacity(data: dict[str, Any]) -> Capacity:
    return _validate(Capacity, data, "capacity")


def dump_capacity(capacity: Capacity, path: Path, header: str = "") -> None:
    data = capacity.model_dump(by_alias=True, mode="json", exclude_none=False)
    ordered: dict[str, Any] = {}
    for key in ("schema", "measured_at", "real", "note", "tier", "llama_cpp_commit"):
        ordered[key] = data.pop(key)
    rental = data.pop("rental", None)
    if rental is not None:  # only a rental's file has it; the box's file stays as it was
        ordered["rental"] = rental
    for key in sorted(k for k in data if k not in _TOP_LEVEL):
        ordered[key] = data.pop(key)
    ordered["night_responder"] = data.pop("night_responder")
    ordered["gpu"] = data.pop("gpu")
    path.parent.mkdir(parents=True, exist_ok=True)
    text = yaml.safe_dump(ordered, sort_keys=False, default_flow_style=False, allow_unicode=True)
    path.write_text(header + text, encoding="utf-8")
