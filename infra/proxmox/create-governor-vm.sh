#!/usr/bin/env bash
# Create the governor VM: Debian 13 cloud image, no GPU, 2-4 vCPU, 6-8 GB.
# It starts first and shuts down last (startup order 1), holds the signing key,
# the examiner, the approval page, ntfy, Prometheus and the AUDIT mirror.
#
#   ./create-governor-vm.sh --dry-run
#   ./create-governor-vm.sh --lan 192.168.1.52/24
set -euo pipefail

SL_KIT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/common.sh
. "$SL_KIT_DIR/lib/common.sh"
# shellcheck source=defaults.env
. "$SL_KIT_DIR/defaults.env"
sl_load_site_config
# shellcheck source=lib/vm.sh
. "$SL_KIT_DIR/lib/vm.sh"

VM_ID="$SL_GOVERNOR_VMID"
VM_NAME="$SL_GOVERNOR_NAME"
VM_IMAGE="$SL_DEBIAN_IMAGE"
VM_CORES="$SL_GOVERNOR_CORES"
VM_MEMORY_MB="$SL_GOVERNOR_MEMORY_MB"
VM_LAN="$SL_GOVERNOR_LAN"
DISK_GB="$SL_GOVERNOR_DISK_GB"

usage() {
	cat <<EOF
Usage: $(basename -- "$0") [options]

Creates the governor VM (default id $SL_GOVERNOR_VMID): Debian 13, no GPU.

Governor options:
  --lan dhcp|CIDR     LAN address on $SL_BR_LAN (default: $SL_GOVERNOR_LAN; static recommended)
  --lan-gw IP         LAN gateway for a static address (default: detected)
  --disk-gb N         system disk size in GiB (default: $SL_GOVERNOR_DISK_GB)

$(sl_vm_common_usage)
EOF
}

while (($#)); do
	if sl_vm_common_opt "$@"; then
		shift "$SL_SHIFT"
		continue
	fi
	case "$1" in
	--lan)
		sl_need_arg "$1" "${2-}"
		VM_LAN="$2"
		shift 2
		;;
	--lan-gw)
		sl_need_arg "$1" "${2-}"
		SL_LAN_GW="$2"
		shift 2
		;;
	--disk-gb)
		sl_need_arg "$1" "${2-}"
		[[ "$2" =~ ^[1-9][0-9]*$ ]] || sl_die "--disk-gb needs a size in GiB"
		DISK_GB="$2"
		shift 2
		;;
	-h | --help)
		usage
		exit 0
		;;
	*) sl_die "unknown option $1 (see --help)" ;;
	esac
done

sl_vm_validate_common
((VM_CORES >= 2 && VM_CORES <= 4)) || sl_warn "the plan sizes the governor at 2-4 vCPU (got $VM_CORES)"
((VM_MEMORY_MB >= 6144 && VM_MEMORY_MB <= 8192)) || sl_warn "the plan gives the governor 6-8 GB ($VM_MEMORY_MB MiB requested)"

sl_vm_preflight "$SL_BR_LAN" "$SL_BR_GOV" "$SL_BR_EXAM" "$SL_BR_SBX"
if [[ "$VM_LAN" != dhcp ]]; then sl_detect_lan; fi
LAN_IPCONFIG="$(sl_vm_lan_ipconfig "$VM_LAN")"

desc="SelfLearning governor (Debian 13): signer, examiner, gates, approval page, ntfy, Prometheus, AUDIT mirror. Created by infra/proxmox/create-governor-vm.sh."
cmd=(qm create "$VM_ID"
	--name "$VM_NAME"
	--description "$desc"
	--tags "selflearning;governor"
	--ostype l26
	--machine q35
	--cpu host
	--sockets 1
	--cores "$VM_CORES"
	--memory "$VM_MEMORY_MB"
	--scsihw virtio-scsi-single
	--scsi0 "$SL_STORAGE:0,import-from=$VM_IMAGE,$SL_DISK_OPTS"
	--ide2 "$SL_STORAGE:cloudinit"
	--boot order=scsi0
	--serial0 socket
	--vga serial0
	--agent enabled=1
	--net0 "virtio,bridge=$SL_BR_LAN,firewall=1"
	--net1 "virtio,bridge=$SL_BR_GOV,firewall=1"
	--net2 "virtio,bridge=$SL_BR_EXAM,firewall=1"
	--net3 "virtio,bridge=$SL_BR_SBX,firewall=1"
	--ciuser "$SL_CI_USER"
	--sshkeys "$SL_SSH_PUBKEY"
	--ciupgrade 0
	--ipconfig0 "$LAN_IPCONFIG"
	--ipconfig1 "ip=$SL_GOVERNOR_GOV_IP/$SL_PREFIX_INTERNAL"
	--ipconfig2 "ip=$SL_GOVERNOR_EXAM_IP/$SL_PREFIX_INTERNAL"
	--ipconfig3 "ip=$SL_GOVERNOR_SBX_IP/$SL_PREFIX_INTERNAL"
	--onboot 1
	--startup "$SL_GOVERNOR_STARTUP"
)
if [[ "$VM_LAN" != dhcp ]]; then
	cmd+=(--nameserver "$SL_LAN_DNS")
fi

sl_run "${cmd[@]}"
sl_run qm disk resize "$VM_ID" scsi0 "${DISK_GB}G"
sl_vm_finish "$VM_ID"

cat <<EOF

Next steps for the governor VM ($VM_ID):
  1. qm start $VM_ID
  2. scp -r infra/vm $SL_CI_USER@<governor LAN address>:   (from your laptop)
  3. ssh $SL_CI_USER@<governor LAN address> sudo ./vm/bootstrap-governor.sh [--with-tailscale]
EOF
