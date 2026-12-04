#!/usr/bin/env bash
# Hardware inventory for SelfLearning (docs/PLAN.md, M0). Writes config/tier.yaml.
#
#   On the Proxmox host (or a live USB):  inventory.sh --host
#   In the brain VM (driver installed):   inventory.sh --vm
#
# --host records what the host can see: GPU model and PCI address, IOMMU
# groups, PCIe slots, CPU, RAM and disks. The GPU is bound to vfio-pci on the
# host, so VRAM and compute capability come from nvidia-smi in the brain VM:
# --vm fills vram_mib, compute_capability, bf16, lora_dtype and tier and keeps
# everything else from the host run. psu_watts is yours to fill in by hand.
# A GPU below compute capability 7.5 (older than Turing) ends the run with exit
# status 3: the images have no kernels for it (infra/versions.lock [python.images]).
set -euo pipefail

SL_KIT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd -- "$SL_KIT_DIR/../.." && pwd)"
PY="$SL_KIT_DIR/lib/inventory.py"

usage() {
	cat <<EOF
Usage: $(basename -- "$0") --host|--vm [options]

  --host            run on the Proxmox host (or a live USB system)
  --vm              run inside the brain VM after the NVIDIA driver is installed
  --print           show the report and the YAML, do not write anything
  --out FILE        tier file to write and merge into
                    (default: $REPO_DIR/config/tier.yaml)
  --report FILE     also save the human-readable report to FILE
  --keep-raw DIR    keep the raw command outputs in DIR (for bug reports)
  -h, --help        this help

Run as root for the full report (dmidecode and lspci -vv need root).
Nothing is sent anywhere; disk serial numbers are not recorded.
Exit status: 0 done; 2 usage error or missing tool; 3 the GPU is older than the
images support (compute capability below 7.5): the file is written, but stop there.
EOF
}

MODE=""
PRINT=0
OUT="$REPO_DIR/config/tier.yaml"
REPORT=""
KEEP_RAW=""
while (($#)); do
	case "$1" in
	--host) MODE=host ;;
	--vm) MODE=vm ;;
	--print) PRINT=1 ;;
	--out)
		OUT="${2:?--out needs a file}"
		shift
		;;
	--report)
		REPORT="${2:?--report needs a file}"
		shift
		;;
	--keep-raw)
		KEEP_RAW="${2:?--keep-raw needs a directory}"
		shift
		;;
	-h | --help)
		usage
		exit 0
		;;
	*)
		printf 'inventory: unknown option %s\n\n' "$1" >&2
		usage >&2
		exit 2
		;;
	esac
	shift
done
[[ -n "$MODE" ]] || {
	usage >&2
	exit 2
}

PYTHON="$(command -v python3 || true)"
[[ -n "$PYTHON" ]] || {
	echo "inventory: python3 is required (apt-get install -y python3)" >&2
	exit 2
}
"$PYTHON" -I -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' || {
	echo "inventory: python3 is $("$PYTHON" -I -c 'import sys; print(sys.version.split()[0])'); 3.11 or newer is needed (an Ubuntu 24.04 or Debian 13 live system has it)" >&2
	exit 2
}

RAW="$(mktemp -d)"
cleanup() {
	if [[ -n "$KEEP_RAW" ]]; then
		mkdir -p -- "$KEEP_RAW"
		cp -a -- "$RAW"/. "$KEEP_RAW"/
	fi
	rm -rf -- "$RAW"
}
trap cleanup EXIT

missing() { printf '%s\n' "$*" >>"$RAW/missing.txt"; }
have() { command -v "$1" >/dev/null 2>&1; }
is_root() { [[ "${EUID:-$(id -u)}" -eq 0 ]]; }

# Run a command with a time limit, saving its output; failures are recorded.
capture() {
	local file="$1"
	shift
	if ! timeout 30 "$@" </dev/null >"$RAW/$file" 2>/dev/null; then
		: >"$RAW/$file"
		return 1
	fi
}

# --- collected in both modes -------------------------------------------------
[[ -r /proc/cpuinfo ]] && cat /proc/cpuinfo >"$RAW/cpuinfo.txt"
[[ -r /proc/meminfo ]] && cat /proc/meminfo >"$RAW/meminfo.txt"
[[ -r /proc/cmdline ]] && cat /proc/cmdline >"$RAW/cmdline.txt"
if have lscpu; then
	capture lscpu-p.txt lscpu -p=CPU,CORE,SOCKET || missing "lscpu failed"
else
	missing "lscpu not installed (util-linux)"
fi
if have lsblk; then
	capture lsblk.json lsblk -J -b -d -o NAME,MODEL,SIZE,ROTA,TYPE,TRAN || missing "lsblk failed"
else
	missing "lsblk not installed (util-linux)"
fi
if have systemd-detect-virt; then
	systemd-detect-virt >"$RAW/virt.txt" 2>/dev/null || echo "none (bare metal)" >"$RAW/virt.txt"
fi

if have lspci; then
	capture lspci.txt lspci -Dnn || missing "lspci failed"
else
	missing "lspci not installed (apt-get install -y pciutils): no GPU or IOMMU details"
fi

# --- host mode ---------------------------------------------------------------
if [[ "$MODE" == host ]]; then
	if have dmidecode && is_root; then
		capture dmi-memory.txt dmidecode -t memory || missing "dmidecode -t memory failed (no SMBIOS table here?)"
		capture dmi-slot.txt dmidecode -t slot || missing "dmidecode -t slot failed"
	elif ! have dmidecode; then
		missing "dmidecode not installed (apt-get install -y dmidecode): no PCIe slot or DIMM list"
	else
		missing "not root: no PCIe slot or DIMM list (dmidecode needs root)"
	fi
	if [[ -c /dev/kvm ]]; then echo "present" >"$RAW/kvm.txt"; else echo "missing" >"$RAW/kvm.txt"; fi
	: >"$RAW/iommu.txt"
	if [[ -d /sys/kernel/iommu_groups ]]; then
		for dev in /sys/kernel/iommu_groups/*/devices/*; do
			[[ -e "$dev" ]] || continue
			group="${dev#/sys/kernel/iommu_groups/}"
			group="${group%%/*}"
			printf '%s %s\n' "$group" "$(basename -- "$dev")" >>"$RAW/iommu.txt"
		done
	fi
	if is_root && have dmesg; then
		dmesg 2>/dev/null | grep -i -E 'DMAR|IOMMU|AMD-Vi' | head -n 20 >"$RAW/dmesg-iommu.txt" || true
	fi
	if [[ -s "$RAW/lspci.txt" ]]; then
		# Detailed view (link speed, resizable BAR) of every NVIDIA display device.
		while read -r addr _; do
			capture "lspci-vv-$addr.txt" lspci -vv -s "$addr" || true
		done < <(grep -E '\[03(00|02)\]: .*\[10de:[0-9a-f]{4}\]' "$RAW/lspci.txt" || true)
	fi
	if ! is_root; then
		missing "not root: IOMMU messages from dmesg and full PCIe capabilities are hidden"
	fi
fi

# --- brain VM mode -----------------------------------------------------------
if [[ "$MODE" == vm ]]; then
	if ! have nvidia-smi; then
		echo "inventory: nvidia-smi not found. Install the NVIDIA driver first (infra/vm/bootstrap-brain.sh)." >&2
		exit 2
	fi
	if ! capture nvidia-smi.csv nvidia-smi --query-gpu=index,name,memory.total,compute_cap,pci.bus_id \
		--format=csv,noheader,nounits; then
		echo "inventory: nvidia-smi failed; is the GPU passed through and the driver loaded? (nvidia-smi -L)" >&2
		exit 2
	fi
	capture nvidia-smi-extra.csv nvidia-smi \
		--query-gpu=driver_version,persistence_mode,power.limit,pcie.link.gen.max,pcie.link.width.current \
		--format=csv,noheader || true
fi

args=(--mode "$MODE" --raw "$RAW")
if [[ -n "$REPORT" ]]; then args+=(--report "$REPORT"); fi
if ((PRINT)); then
	if [[ -f "$OUT" ]]; then args+=(--existing "$OUT"); fi
	args+=(--print)
else
	args+=(--existing "$OUT" --out "$OUT")
fi
"$PYTHON" -I "$PY" "${args[@]}"
