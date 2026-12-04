"""Parse raw hardware facts collected by inventory.sh and write config/tier.yaml.

Standard library only (Python 3.11+, which Debian 13, Proxmox VE 9 and Ubuntu 24.04 ship;
inventory.sh checks it), run with ``python3 -I``. The YAML is
written by hand in a small, fixed subset so no PyYAML is needed, and the same
subset is read back to merge a later run into an existing file.

Usage (normally called by inventory.sh):
    inventory.py --mode host|vm --raw DIR [--existing FILE] [--out FILE]
                 [--print] [--report FILE]
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import sys
import tempfile
from typing import Any

SCHEMA = 1
NVIDIA_VENDOR = "10de"
GIB_MIB = 1024
# Two GPUs are g24x2 only if both are "24 GiB cards". nvidia-smi reports some
# of them a little lower (an RTX 4090 shows 24564 MiB), so a 24 GiB card means
# 23.5 GiB or more; src/selflearning/cli/schemas.py uses the same reading.
G24_CARD_MIB = int(23.5 * GIB_MIB)

TOP_KEYS = [
    "schema",
    "tier",
    "gpus",
    "bf16",
    "lora_dtype",
    "cpu",
    "ram_gib",
    "disks",
    "iommu",
    "psu_watts",
    "measured_in",
    "generated_at",
]

HEADER = (
    "# SelfLearning hardware tier file (docs/PLAN.md, M0).\n"
    "# Written by infra/proxmox/inventory.sh: --host on the Proxmox host, then\n"
    "# --vm in the brain VM (VRAM and compute capability need the NVIDIA driver,\n"
    "# which only the brain VM has). Edit psu_watts by hand; re-running keeps it.\n"
    "# pci_id is the PCI address on the Proxmox host (the brain VM's own address\n"
    "# if the host never ran). Unknown values are null. Until --vm has measured\n"
    "# VRAM and compute capability (measured_in: host), tier g12, bf16 false and\n"
    "# lora_dtype fp16 are provisional, conservative values.\n"
)


# ---------------------------------------------------------------------------
# Tier rules (shared contract)
# ---------------------------------------------------------------------------


def tier_for_vram(vram_mib: int) -> str:
    """Single-GPU tier: below 14 GiB g12, below 20 GiB g16, otherwise g24."""
    gib = vram_mib / GIB_MIB
    if gib < 14:
        return "g12"
    if gib < 20:
        return "g16"
    return "g24"


def compute_tier(gpus: list[dict[str, Any]]) -> str:
    """Provisional g12 until every GPU's VRAM is measured (inventory.sh --vm)."""
    vrams = [g.get("vram_mib") for g in gpus]
    if not vrams or any(v is None for v in vrams):
        return "g12"
    if len(vrams) >= 2:
        if all(v >= G24_CARD_MIB for v in vrams):
            return "g24x2"
        return tier_for_vram(min(vrams))
    return tier_for_vram(vrams[0])


def cc_tuple(cc: Any) -> tuple[int, int]:
    major, _, minor = str(cc).partition(".")
    return int(major), int(minor or 0)


def compute_bf16(gpus: list[dict[str, Any]]) -> bool:
    """bf16 needs compute capability 8.0+ on every GPU; false until measured."""
    ccs = [g.get("compute_capability") for g in gpus]
    if not ccs or any(c is None for c in ccs):
        return False
    return all(cc_tuple(c) >= (8, 0) for c in ccs)


# The oldest GPU the images support. torch 2.14.1 has no CUDA 12.8 build; its CUDA 13.0
# build (the trainer and distill images, infra/versions.lock [python.images]) has kernels
# for compute capability 7.5 (Turing) to 12.0 only, and Unsloth's Triton kernels need 7.0+.
MIN_CC = (7, 5)


def generation(cc: tuple[int, int]) -> str:
    if cc >= (7, 5):
        return "Turing or newer"
    if cc >= (7, 0):
        return "Volta"
    if cc >= (6, 0):
        return "Pascal"
    if cc >= (5, 0):
        return "Maxwell"
    return "pre-Maxwell"


def unsupported_gpus(gpus: list[dict[str, Any]]) -> list[str]:
    """'<name> (compute capability X.Y, <generation>)' for every measured GPU below MIN_CC."""
    out = []
    for g in gpus:
        cc = g.get("compute_capability")
        if cc is None:
            continue
        try:
            value = cc_tuple(cc)
        except ValueError:
            continue
        if value < MIN_CC:
            out.append(f"{g.get('name') or 'GPU'} (compute capability {cc}, {generation(value)})")
    return out


OLD_GPU_STOP = (
    "STOP: SelfLearning's images support compute capability {min} (Turing: RTX 20, GTX 16, T4)\n"
    "  and newer. torch 2.14.1 for CUDA 13.0 has no kernels for older cards, and Unsloth needs\n"
    "  Triton (compute capability 7.0+), so the smoke test would fail in both images after hours\n"
    "  of builds. The tier file is written, but do not go on with steps 13-17 of\n"
    "  docs/M0-RUNBOOK.md. Tell Claude: the way forward is a Turing-or-newer card, or a recorded\n"
    "  toolchain decision (the plain PEFT/TRL image from PyTorch's CUDA 12.6 index, whose\n"
    "  torch 2.14.1 still has Pascal and Volta kernels, plus this card's architecture in the\n"
    "  llama.cpp build; fp16 only)."
)


# ---------------------------------------------------------------------------
# Minimal YAML subset writer and reader
# ---------------------------------------------------------------------------

_PLAIN_OK = re.compile(r"^[A-Za-z_][A-Za-z0-9_.-]*$")
_RESERVED = {"null", "true", "false", "yes", "no", "on", "off", "~", "y", "n"}


def _scalar(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        text = repr(round(value, 3))
        return text
    text = str(value)
    if _PLAIN_OK.match(text) and text.lower() not in _RESERVED:
        return text
    return json.dumps(text)  # JSON strings are valid YAML double-quoted scalars


def dump_yaml(data: dict[str, Any]) -> str:
    lines: list[str] = [HEADER.rstrip("\n")]

    def emit(key: str, value: Any, indent: int) -> None:
        pad = " " * indent
        if isinstance(value, dict):
            lines.append(f"{pad}{key}:")
            for k, v in value.items():
                emit(k, v, indent + 2)
        elif isinstance(value, list):
            if not value:
                lines.append(f"{pad}{key}: []")
                return
            lines.append(f"{pad}{key}:")
            for item in value:
                if isinstance(item, dict):
                    first = True
                    for k, v in item.items():
                        prefix = f"{pad}  - " if first else f"{pad}    "
                        first = False
                        if isinstance(v, (dict, list)):
                            raise ValueError("nested containers in list items are not supported")
                        lines.append(f"{prefix}{k}: {_scalar(v)}")
                else:
                    lines.append(f"{pad}  - {_scalar(item)}")
        else:
            lines.append(f"{pad}{key}: {_scalar(value)}")

    for key in TOP_KEYS:
        emit(key, data.get(key), 0)
    return "\n".join(lines) + "\n"


def _parse_scalar(text: str) -> Any:
    text = text.strip()
    if text in ("", "~", "null", "Null", "NULL"):
        return None
    if text in ("true", "True", "TRUE"):
        return True
    if text in ("false", "False", "FALSE"):
        return False
    if text == "[]":
        return []
    if text == "{}":
        return {}
    if text.startswith('"'):
        return json.loads(text)
    if text.startswith("'") and text.endswith("'") and len(text) >= 2:
        return text[1:-1].replace("''", "'")
    if re.fullmatch(r"[-+]?\d+", text):
        return int(text)
    if re.fullmatch(r"[-+]?(\d+\.\d*|\.\d+)([eE][-+]?\d+)?", text):
        return float(text)
    return text


def _strip_comment(line: str) -> str:
    """Remove a trailing comment that is not inside a quoted string."""
    in_dq = in_sq = False
    escaped = False
    for i, ch in enumerate(line):
        if in_dq:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_dq = False
        elif in_sq:
            if ch == "'":
                in_sq = False
        elif ch == '"':
            in_dq = True
        elif ch == "'":
            in_sq = True
        elif ch == "#" and (i == 0 or line[i - 1] in " \t"):
            return line[:i].rstrip()
    return line.rstrip()


def load_yaml(text: str) -> dict[str, Any]:
    """Read the block-style subset that dump_yaml writes (plus hand edits)."""
    rows: list[tuple[int, str]] = []
    for raw in text.splitlines():
        if "\t" in raw[: len(raw) - len(raw.lstrip())]:
            raise ValueError("tabs are not allowed for indentation")
        line = _strip_comment(raw)
        if not line.strip() or line.strip() == "---":
            continue
        rows.append((len(line) - len(line.lstrip(" ")), line.strip()))

    pos = 0

    def is_item(content: str) -> bool:
        return content == "-" or content.startswith("- ")

    def parse_block(indent: int) -> Any:
        if pos < len(rows) and is_item(rows[pos][1]):
            return parse_list(rows[pos][0])
        return parse_map(indent)

    def parse_map(indent: int) -> dict[str, Any]:
        nonlocal pos
        result: dict[str, Any] = {}
        while pos < len(rows):
            ind, content = rows[pos]
            if ind < indent:
                break
            if ind > indent:
                raise ValueError(f"unexpected indentation at: {content!r}")
            if is_item(content):
                break
            key, sep, rest = content.partition(":")
            if not sep:
                raise ValueError(f"expected 'key: value' at: {content!r}")
            key = key.strip()
            rest = rest.strip()
            pos += 1
            nxt = rows[pos] if pos < len(rows) else None
            if rest:
                result[key] = _parse_scalar(rest)
            elif nxt and (nxt[0] > ind or (nxt[0] == ind and is_item(nxt[1]))):
                result[key] = parse_block(nxt[0])
            else:
                result[key] = None
        return result

    def parse_list(indent: int) -> list[Any]:
        nonlocal pos
        items: list[Any] = []
        while pos < len(rows):
            ind, content = rows[pos]
            if ind != indent or not is_item(content):
                break
            body = content[1:].strip()
            if not body:
                pos += 1
                items.append(parse_block(rows[pos][0]) if pos < len(rows) else None)
                continue
            key, sep, rest = body.partition(":")
            is_map = (
                bool(sep)
                and not body.startswith(('"', "'"))
                and re.fullmatch(r"[A-Za-z0-9_.-]+", key.strip() or "!")
            )
            if is_map:
                item: dict[str, Any] = {}
                item[key.strip()] = _parse_scalar(rest) if rest.strip() else None
                pos += 1
                child = indent + 2
                while pos < len(rows) and rows[pos][0] == child and not is_item(rows[pos][1]):
                    k, s, r = rows[pos][1].partition(":")
                    if not s:
                        raise ValueError(f"expected 'key: value' at: {rows[pos][1]!r}")
                    item[k.strip()] = _parse_scalar(r) if r.strip() else None
                    pos += 1
                items.append(item)
            else:
                items.append(_parse_scalar(body))
                pos += 1
        return items

    data = parse_map(0)
    if pos != len(rows):
        raise ValueError(f"could not parse line: {rows[pos][1]!r}")
    return data


# ---------------------------------------------------------------------------
# Raw fact parsers (pure functions over text, so they can be tested)
# ---------------------------------------------------------------------------

_LSPCI_RE = re.compile(
    r"^(?P<addr>(?:[0-9a-fA-F]{4}:)?[0-9a-fA-F]{2}:[0-9a-fA-F]{2}\.[0-7])\s+"
    r"(?P<cls>.*?)\s+\[(?P<clsid>[0-9a-fA-F]{4})\]:\s+"
    r"(?P<name>.*?)\s+\[(?P<vid>[0-9a-fA-F]{4}):(?P<did>[0-9a-fA-F]{4})\]"
)


def parse_lspci(text: str) -> list[dict[str, str]]:
    devices = []
    for line in text.splitlines():
        m = _LSPCI_RE.match(line.strip())
        if not m:
            continue
        addr = m.group("addr").lower()
        if addr.count(":") == 1:
            addr = "0000:" + addr
        devices.append(
            {
                "addr": addr,
                "class": m.group("cls"),
                "class_id": m.group("clsid").lower(),
                "name": m.group("name"),
                "vendor": m.group("vid").lower(),
                "device": m.group("did").lower(),
            }
        )
    return devices


def nvidia_gpus(devices: list[dict[str, str]]) -> list[dict[str, str]]:
    return [
        d for d in devices if d["vendor"] == NVIDIA_VENDOR and d["class_id"] in ("0300", "0302")
    ]


def slot_of(addr: str) -> str:
    """0000:01:00.1 -> 0000:01:00 (all functions of one card)."""
    return addr.rsplit(".", 1)[0]


def arch_hint(device_id: str) -> tuple[str, float | None]:
    """Rough architecture and compute capability from the PCI device id.

    Only a hint for the host report; the brain VM measures the real value.
    """
    did = int(device_id, 16)
    table = [
        (0x1340, 0x15EF, "Maxwell", 5.2),
        (0x15F0, 0x15FF, "Pascal GP100", 6.0),
        (0x1600, 0x1DAF, "Pascal", 6.1),
        (0x1DB0, 0x1DBF, "Volta", 7.0),
        (0x1DC0, 0x1FFF, "Turing", 7.5),
        (0x2000, 0x20FF, "Ampere GA100", 8.0),
        (0x2100, 0x21FF, "Turing (GTX 16)", 7.5),
        (0x2200, 0x22FF, "Ampere", 8.6),
        (0x2300, 0x23FF, "Hopper", 9.0),
        (0x2400, 0x25FF, "Ampere", 8.6),
        (0x2600, 0x28FF, "Ada Lovelace", 8.9),
        (0x2900, 0x2AFF, "Blackwell (data center)", 10.0),
        (0x2B00, 0x2FFF, "Blackwell", 12.0),
    ]
    for lo, hi, name, cc in table:
        if lo <= did <= hi:
            return name, cc
    return "unknown", None


def parse_rebar_max_gb(text: str) -> float | None:
    """Largest supported BAR1 size from 'lspci -vv' (a VRAM upper bound)."""
    best = None
    for m in re.finditer(r"BAR 1: current size: [^,]+, supported: ([^\n]+)", text):
        for size in re.findall(r"(\d+)(MB|GB|TB)", m.group(1)):
            value = float(size[0]) * {"MB": 1 / 1024, "GB": 1, "TB": 1024}[size[1]]
            best = value if best is None else max(best, value)
    return best


def parse_link(text: str) -> dict[str, str]:
    out = {}
    for key in ("LnkCap", "LnkSta"):
        m = re.search(key + r":\s+(?:Port #\d+, )?Speed ([^,]+), Width (x\d+)", text)
        if m:
            out[key] = f"{m.group(1).strip()} {m.group(2)}"
    return out


def parse_iommu(text: str) -> dict[str, str]:
    """Lines '<group> <address>' -> {address: group}."""
    groups = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 2:
            groups[parts[1].lower()] = parts[0]
    return groups


def parse_cpuinfo(text: str) -> dict[str, Any]:
    model = None
    flags: set = set()
    processors = 0
    for line in text.splitlines():
        key, _, value = line.partition(":")
        key = key.strip()
        if key == "processor":
            processors += 1
        elif key == "model name" and model is None:
            model = value.strip()
        elif key == "flags" and not flags:
            flags = set(value.split())
    return {"model": model, "threads": processors or None, "flags": flags}


def parse_lscpu_cores(text: str) -> int | None:
    cores = set()
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        fields = line.split(",")
        if len(fields) >= 3:
            cores.add((fields[2], fields[1]))
    return len(cores) or None


def parse_meminfo_gib(text: str) -> float | None:
    m = re.search(r"^MemTotal:\s+(\d+) kB", text, re.M)
    return round(int(m.group(1)) / (1024 * 1024), 1) if m else None


def parse_dmi_memory(text: str) -> tuple[int | None, list[str]]:
    """Installed RAM in GiB and one line per populated DIMM."""
    total_mib = 0
    dimms = []
    for block in text.split("\n\n"):
        if "Memory Device" not in block:
            continue
        size = re.search(r"^\s*Size:\s+(\d+)\s+(MB|GB|TB)", block, re.M)
        if not size:
            continue
        mib = int(size.group(1)) * {"MB": 1, "GB": 1024, "TB": 1024 * 1024}[size.group(2)]
        total_mib += mib
        loc = re.search(r"^\s*Locator:\s+(.+)$", block, re.M)
        typ = re.search(r"^\s*Type:\s+(.+)$", block, re.M)
        speed = re.search(r"^\s*(?:Configured Memory Speed|Speed):\s+(.+)$", block, re.M)
        where = loc.group(1).strip() if loc else "?"
        kind = typ.group(1).strip() if typ else ""
        rate = speed.group(1).strip() if speed else ""
        dimms.append(f"{where}: {size.group(1)} {size.group(2)} {kind} {rate}".rstrip())
    if not total_mib:
        return None, dimms
    return round(total_mib / 1024), dimms


def _dmi_field(block: str, name: str) -> str:
    m = re.search(r"^\s*" + name + r":\s+(.+)$", block, re.M)
    return m.group(1).strip() if m else "?"


def parse_dmi_slots(text: str) -> list[str]:
    slots = []
    for block in text.split("\n\n"):
        if "System Slot Information" not in block:
            continue
        designation = _dmi_field(block, "Designation")
        kind = _dmi_field(block, "Type")
        usage = _dmi_field(block, "Current Usage")
        bus = _dmi_field(block, "Bus Address")
        slots.append(f"{designation}: {kind}, {usage}, bus {bus}")
    return slots


_SKIP_DISK = re.compile(r"^(loop|ram|zram|zd|nbd|sr|fd|md|dm-)")


def parse_lsblk(text: str) -> list[dict[str, Any]]:
    try:
        data = json.loads(text)
    except ValueError:
        return []
    disks = []
    for dev in data.get("blockdevices", []):
        name = dev.get("name") or ""
        if dev.get("type") != "disk" or _SKIP_DISK.match(name):
            continue
        size = dev.get("size")
        try:
            size_b = int(size)
        except (TypeError, ValueError):
            continue
        if size_b < 1_000_000_000:  # card readers without media, tiny virtual disks
            continue
        rota = dev.get("rota")
        rotational = rota in (True, 1, "1", "true")
        model = (dev.get("model") or "").strip() or None
        disks.append(
            {
                "name": name,
                "model": model,
                "size_gb": round(size_b / 1e9, 1),
                "rotational": rotational,
            }
        )
    return disks


def parse_nvidia_smi(text: str) -> list[dict[str, Any]]:
    """CSV from --query-gpu=index,name,memory.total,compute_cap,pci.bus_id."""
    gpus = []
    for line in text.splitlines():
        if not line.strip():
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 5:
            continue
        idx, name, mem, cc, bus = parts[:5]

        def num(value: str, kind: type) -> Any:
            try:
                return kind(value)
            except ValueError:
                return None

        bus = bus.lower()
        m = re.match(r"^([0-9a-f]+):([0-9a-f]{2}:[0-9a-f]{2}\.[0-7])$", bus)
        if m:
            bus = f"{int(m.group(1), 16):04x}:{m.group(2)}"
        gpus.append(
            {
                "index": num(idx, int),
                "name": name,
                "vram_mib": num(mem, int),
                "compute_capability": cc if re.fullmatch(r"\d+\.\d+", cc) else None,
                "pci_id": bus,
            }
        )
    return gpus


# ---------------------------------------------------------------------------
# Building the document
# ---------------------------------------------------------------------------


def read(raw: str, name: str) -> str:
    path = os.path.join(raw, name)
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def now_utc() -> str:
    return _dt.datetime.now(_dt.UTC).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def gpu_name_from_lspci(dev: dict[str, str]) -> str:
    m = re.search(r"\[([^\]]+)\]\s*$", dev["name"])
    marketing = m.group(1) if m else dev["name"]
    if marketing.lower().startswith(("geforce", "quadro", "tesla", "titan", "rtx", "nvidia")):
        return marketing if marketing.lower().startswith("nvidia") else f"NVIDIA {marketing}"
    return dev["name"]


def host_facts(raw: str, report: list[str], missing: list[str]) -> dict[str, Any]:
    devices = parse_lspci(read(raw, "lspci.txt"))
    by_addr = {d["addr"]: d for d in devices}
    gpus_raw = nvidia_gpus(devices)
    groups = parse_iommu(read(raw, "iommu.txt"))

    report.append("GPU")
    if not devices:
        report.append("  no PCI device list (lspci missing or no PCI access here)")
    elif not gpus_raw:
        report.append("  no NVIDIA GPU found on the PCI bus")
        missing.append("NVIDIA GPU (none on the PCI bus)")
    gpus = []
    for dev in gpus_raw:
        arch, cc_hint = arch_hint(dev["device"])
        vv = read(raw, f"lspci-vv-{dev['addr']}.txt")
        link = parse_link(vv)
        rebar = parse_rebar_max_gb(vv)
        report.append(f"  {dev['addr']}  {dev['name']}  [{dev['vendor']}:{dev['device']}]")
        report.append(
            f"    architecture hint from device id: {arch}"
            + (
                f" (compute capability ~{cc_hint}, confirmed only in the brain VM)"
                if cc_hint
                else ""
            )
        )
        if cc_hint is not None and cc_tuple(cc_hint) < MIN_CC:
            report.append(
                f"    WARNING: the images need compute capability {MIN_CC[0]}.{MIN_CC[1]} (Turing)"
                " or newer; inventory.sh --vm confirms it, and stops if the card is older"
            )
            missing.append(
                f"a GPU the images support: this looks like {arch} (~{cc_hint});"
                f" {MIN_CC[0]}.{MIN_CC[1]} (Turing) or newer is needed"
            )
        if link:
            report.append(
                f"    PCIe link: capable {link.get('LnkCap', '?')}, now {link.get('LnkSta', '?')}"
                " (an idle GPU lowers its link speed; the width should match the slot)"
            )
        elif vv:
            report.append("    PCIe link: not shown (run as root for full lspci -vv)")
        if rebar:
            report.append(
                f"    Resizable BAR: BAR1 supports up to {rebar:g} GB,"
                f" so VRAM is at most {rebar:g} GB"
            )
        functions = [d for d in devices if slot_of(d["addr"]) == slot_of(dev["addr"])]
        for fn in functions:
            if fn["addr"] != dev["addr"]:
                report.append(
                    f"    also passed through: {fn['addr']}  {fn['class']}"
                    f" [{fn['vendor']}:{fn['device']}]"
                )
        gpus.append(
            {
                "name": gpu_name_from_lspci(dev),
                "pci_id": dev["addr"],
                "vram_mib": None,
                "compute_capability": None,
            }
        )

    # IOMMU
    enabled = bool(groups)
    cmdline = read(raw, "cmdline.txt").strip()
    report.append("IOMMU")
    if enabled:
        report.append(f"  enabled: {len(set(groups.values()))} groups")
    else:
        report.append("  NOT enabled: no /sys/kernel/iommu_groups entries")
        missing.append("IOMMU (enable VT-d / AMD-Vi in the BIOS; see infra/proxmox/README.md)")
    if cmdline:
        flags = [t for t in cmdline.split() if t.startswith(("intel_iommu", "amd_iommu", "iommu"))]
        report.append(
            "  kernel command line IOMMU flags: "
            + (" ".join(flags) or "(none; fine on AMD and on kernel 6.8+)")
        )
    dmesg = read(raw, "dmesg-iommu.txt").strip().splitlines()
    for line in dmesg[:4]:
        report.append(f"  dmesg: {line.strip()[:110]}")

    group_devices: list[str] = []
    isolated: bool | None = None
    if gpus_raw and enabled:
        isolated = True
        for dev in gpus_raw:
            grp = groups.get(dev["addr"])
            if grp is None:
                isolated = False
                report.append(f"  {dev['addr']}: no IOMMU group")
                continue
            members = sorted(a for a, g in groups.items() if g == grp)
            report.append(f"  GPU {dev['addr']} is in group {grp}:")
            for addr in members:
                d = by_addr.get(addr)
                if d:
                    desc = f"{d['class']} [{d['class_id']}]: {d['name']}"
                else:
                    desc = "(not listed by lspci)"
                same_card = slot_of(addr) == slot_of(dev["addr"])
                # PCI(e) bridges and host bridges may share the group (Proxmox docs).
                bridge = bool(d) and d["class_id"] in ("0600", "0604")
                ok = same_card or bridge
                if not ok:
                    isolated = False
                report.append(f"    {'ok ' if ok else 'BAD'} {addr}  {desc}")
                if addr not in group_devices:
                    group_devices.append(addr)
        if isolated:
            report.append(
                "  GPU group is isolated (only the card's own functions and bridges):"
                " passthrough OK"
            )
        else:
            report.append(
                "  GPU group is NOT isolated: try another PCIe slot or check the BIOS"
                " (README: IOMMU groups)"
            )
    elif gpus_raw:
        isolated = None

    return {
        "gpus": gpus,
        "iommu": {
            "enabled": enabled,
            "gpu_group_isolated": isolated,
            "gpu_group_devices": group_devices,
        },
    }


def common_facts(raw: str, mode: str, report: list[str], missing: list[str]) -> dict[str, Any]:
    cpu = parse_cpuinfo(read(raw, "cpuinfo.txt"))
    cores = parse_lscpu_cores(read(raw, "lscpu-p.txt"))
    virt = read(raw, "virt.txt").strip() or "unknown"
    report.append("CPU")
    report.append(
        f"  {cpu['model'] or 'unknown model'}: {cores or '?'} cores,"
        f" {cpu['threads'] or '?'} threads"
    )
    flags = cpu["flags"]
    if mode == "host":
        if "vmx" in flags:
            report.append("  VT-x available (vmx)")
        elif "svm" in flags:
            report.append("  AMD-V available (svm)")
        else:
            report.append("  no vmx/svm flag: enable VT-x / AMD-V (SVM) in the BIOS")
            missing.append("CPU virtualization flag (vmx/svm)")
        kvm = read(raw, "kvm.txt").strip()
        report.append(f"  /dev/kvm: {kvm or 'unknown'}")
    report.append(f"  running on: {virt}")

    installed, dimms = parse_dmi_memory(read(raw, "dmi-memory.txt"))
    visible = parse_meminfo_gib(read(raw, "meminfo.txt"))
    report.append("RAM")
    if installed:
        report.append(f"  installed: {installed} GiB in {len(dimms)} module(s)")
        for d in dimms:
            report.append(f"    {d}")
    else:
        report.append("  installed size unknown (no dmidecode data; run as root on real hardware)")
    report.append(f"  visible to the OS: {visible if visible is not None else '?'} GiB")
    ram = installed if installed else visible

    slots = parse_dmi_slots(read(raw, "dmi-slot.txt"))
    if mode == "host":
        report.append("PCIe slots")
        if slots:
            for s in slots:
                report.append(f"  {s}")
        else:
            report.append("  unknown (dmidecode -t slot needs root and a real BIOS)")

    disks = parse_lsblk(read(raw, "lsblk.json"))
    report.append("Disks")
    if disks:
        for d in disks:
            kind = "HDD" if d["rotational"] else "SSD/NVMe"
            report.append(f"  {d['name']}: {d['model'] or '?'}, {d['size_gb']} GB, {kind}")
    else:
        report.append("  none found (lsblk missing or no block devices visible)")
    return {
        "cpu": {"model": cpu["model"], "cores": cores, "threads": cpu["threads"]},
        "ram_gib": ram,
        "disks": disks,
    }


def merge_gpus_vm(
    existing: list[dict[str, Any]], measured: list[dict[str, Any]], report: list[str]
) -> list[dict[str, Any]]:
    out = []
    if existing and len(existing) == len(measured):
        for host_gpu, vm_gpu in zip(existing, measured, strict=True):
            out.append(
                {
                    "name": vm_gpu["name"],
                    "pci_id": host_gpu.get("pci_id") or vm_gpu["pci_id"],
                    "vram_mib": vm_gpu["vram_mib"],
                    "compute_capability": vm_gpu["compute_capability"],
                }
            )
        return out
    if existing:
        report.append(
            f"  note: the host listed {len(existing)} GPU(s) but the VM sees {len(measured)};"
            " using the VM's list and its PCI addresses"
        )
    for vm_gpu in measured:
        out.append({k: vm_gpu[k] for k in ("name", "pci_id", "vram_mib", "compute_capability")})
    return out


def carry_gpu_measurements(new: list[dict[str, Any]], old: list[dict[str, Any]]) -> bool:
    """When the host re-runs, keep VRAM and compute capability measured in the VM."""
    carried = False
    by_pci = {g.get("pci_id"): g for g in old if isinstance(g, dict)}
    for i, gpu in enumerate(new):
        prev = by_pci.get(gpu["pci_id"])
        if prev is None and len(old) == len(new) and isinstance(old[i], dict):
            prev = old[i]
        if prev and prev.get("vram_mib") is not None:
            gpu["vram_mib"] = prev.get("vram_mib")
            gpu["compute_capability"] = prev.get("compute_capability")
            if prev.get("name"):
                gpu["name"] = prev["name"]
            carried = True
    return carried


def build(
    mode: str, raw: str, existing: dict[str, Any] | None, report: list[str]
) -> dict[str, Any]:
    missing: list[str] = [m for m in read(raw, "missing.txt").splitlines() if m.strip()]
    doc: dict[str, Any] = dict.fromkeys(TOP_KEYS)
    doc["schema"] = SCHEMA
    if existing:
        for key in TOP_KEYS:
            if key in existing:
                doc[key] = existing[key]

    if mode == "host":
        facts = host_facts(raw, report, missing)
        facts.update(common_facts(raw, mode, report, missing))
        carried = carry_gpu_measurements(facts["gpus"], (existing or {}).get("gpus") or [])
        doc.update(facts)
        doc["measured_in"] = "brain-vm" if carried else "host"
    else:
        measured = parse_nvidia_smi(read(raw, "nvidia-smi.csv"))
        if not measured:
            raise SystemExit(
                "inventory: nvidia-smi gave no GPU data in the brain VM. Install the driver first "
                "(infra/vm/bootstrap-brain.sh) and check that the GPU is passed through."
            )
        report.append("GPU (nvidia-smi in the brain VM)")
        extra = read(raw, "nvidia-smi-extra.csv").strip()
        for g in measured:
            report.append(
                f"  {g['pci_id']}  {g['name']}: {g['vram_mib']} MiB,"
                f" compute capability {g['compute_capability']}"
            )
        if extra:
            report.append(f"  driver, persistence, power limit, PCIe: {extra}")
        doc["gpus"] = merge_gpus_vm((existing or {}).get("gpus") or [], measured, report)
        if not existing:
            facts = common_facts(raw, mode, report, missing)
            doc.update(facts)
            # The GPU works inside the VM, so the host's IOMMU must be on.
            doc["iommu"] = {"enabled": True, "gpu_group_isolated": None, "gpu_group_devices": []}
            report.append("  note: no host inventory yet; CPU, RAM and disks are what the VM sees")
        doc["measured_in"] = "brain-vm"

    doc["schema"] = SCHEMA
    doc["tier"] = compute_tier(doc["gpus"] or [])
    doc["bf16"] = compute_bf16(doc["gpus"] or [])
    doc["lora_dtype"] = "bf16" if doc["bf16"] else "fp16"
    if "psu_watts" not in (existing or {}):
        doc["psu_watts"] = None
    doc["generated_at"] = now_utc()

    report.append("Result")
    measured = bool(doc["gpus"]) and all(g.get("vram_mib") is not None for g in doc["gpus"])
    if measured:
        report.append(f"  tier {doc['tier']}")
        report.append(f"  bf16 {str(doc['bf16']).lower()}, LoRA dtype {doc['lora_dtype']}")
    else:
        bf16 = str(doc["bf16"]).lower()
        report.append(
            f"  tier {doc['tier']}, bf16 {bf16}, LoRA dtype {doc['lora_dtype']}:"
            " provisional until inventory.sh --vm measures the GPU in the brain VM"
        )
    if doc.get("psu_watts") in (None, ""):
        report.append(
            "  psu_watts: null -- add your power supply rating by hand (e.g. psu_watts: 750)"
        )
    if missing:
        report.append("Missing or not detected")
        for m in missing:
            report.append(f"  - {m}")
    return doc


def atomic_write(path: str, text: str) -> None:
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tier.", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--mode", choices=["host", "vm"], required=True)
    ap.add_argument("--raw", required=True, help="directory with the raw command outputs")
    ap.add_argument("--existing", help="existing tier.yaml to merge into")
    ap.add_argument("--out", help="where to write tier.yaml")
    ap.add_argument("--print", dest="do_print", action="store_true", help="print, do not write")
    ap.add_argument("--report", help="also write the human-readable report here")
    args = ap.parse_args(argv)

    existing = None
    if args.existing and os.path.exists(args.existing):
        with open(args.existing, encoding="utf-8") as fh:
            try:
                existing = load_yaml(fh.read())
            except ValueError as exc:
                print(f"inventory: cannot read {args.existing}: {exc}", file=sys.stderr)
                return 2
        if existing.get("schema") not in (None, SCHEMA):
            print(
                f"inventory: {args.existing} has schema {existing.get('schema')},"
                f" expected {SCHEMA}",
                file=sys.stderr,
            )
            return 2

    report: list[str] = []
    doc = build(args.mode, args.raw, existing, report)
    text = dump_yaml(doc)
    # Round-trip check: what we write must read back to the same data.
    if load_yaml(text) != {k: doc[k] for k in TOP_KEYS}:
        print("inventory: internal error: YAML round trip failed", file=sys.stderr)
        return 3

    old = unsupported_gpus(doc.get("gpus") or [])
    if old:
        report.append("Unsupported GPU")
        for line in old:
            report.append(f"  {line}")
        report.extend(
            "  " + line for line in OLD_GPU_STOP.format(min=f"{MIN_CC[0]}.{MIN_CC[1]}").splitlines()
        )
    report_text = "\n".join(report) + "\n"
    print(report_text, file=sys.stderr, end="")
    if args.report:
        with open(args.report, "w", encoding="utf-8") as fh:
            fh.write(report_text)
    if args.do_print or not args.out:
        sys.stdout.write(text)
    else:
        atomic_write(args.out, text)
        print(f"inventory: wrote {args.out}", file=sys.stderr)
    if old:
        print(
            "inventory: STOP: this GPU is older than the images support (see above)",
            file=sys.stderr,
        )
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
