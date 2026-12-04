#!/usr/bin/env bash
# Create the sandbox VM: Debian 13 cloud image, no GPU, 2 vCPU, 4 GB, on its
# own bridge with no route to the internet. Code the brain wrote and every
# checker that reads model output run here, in gVisor containers.
#
# Network:
#   net0  sandbox-vlan ($SL_BR_SBX), static address, no gateway: only the brain
#         and the governor reach the broker port (Proxmox firewall).
#   net1  an "update uplink" on the LAN bridge that is unplugged (link_down=1)
#         and not configured by cloud-init. It is plugged in only during an
#         update window you open on the host (sl-fw window open sandbox), and
#         the guest brings it up only with sl-uplink (installed by
#         bootstrap-sandbox.sh). Outside windows the sandbox has no path out.
#
#   ./create-sandbox-vm.sh --dry-run
set -euo pipefail

SL_KIT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/common.sh
. "$SL_KIT_DIR/lib/common.sh"
# shellcheck source=defaults.env
. "$SL_KIT_DIR/defaults.env"
sl_load_site_config
# shellcheck source=lib/vm.sh
. "$SL_KIT_DIR/lib/vm.sh"

VM_ID="$SL_SANDBOX_VMID"
VM_NAME="$SL_SANDBOX_NAME"
VM_IMAGE="$SL_DEBIAN_IMAGE"
VM_CORES="$SL_SANDBOX_CORES"
VM_MEMORY_MB="$SL_SANDBOX_MEMORY_MB"
DISK_GB="$SL_SANDBOX_DISK_GB"
UPLINK=1

usage() {
	cat <<EOF
Usage: $(basename -- "$0") [options]

Creates the sandbox VM (default id $SL_SANDBOX_VMID): Debian 13, own bridge, no internet.

Sandbox options:
  --disk-gb N         system disk size in GiB (default: $SL_SANDBOX_DISK_GB)
  --no-uplink         no update uplink at all (then copy packages in by hand)

$(sl_vm_common_usage)
EOF
}

while (($#)); do
	if sl_vm_common_opt "$@"; then
		shift "$SL_SHIFT"
		continue
	fi
	case "$1" in
	--disk-gb)
		sl_need_arg "$1" "${2-}"
		[[ "$2" =~ ^[1-9][0-9]*$ ]] || sl_die "--disk-gb needs a size in GiB"
		DISK_GB="$2"
		shift 2
		;;
	--no-uplink)
		UPLINK=0
		shift
		;;
	-h | --help)
		usage
		exit 0
		;;
	*) sl_die "unknown option $1 (see --help)" ;;
	esac
done

sl_vm_validate_common
sl_vm_preflight "$SL_BR_SBX" "$SL_BR_LAN"

desc="SelfLearning sandbox (Debian 13, gVisor). Own bridge, no internet; net1 is an unplugged update uplink used only in user-opened windows. Created by infra/proxmox/create-sandbox-vm.sh."
cmd=(qm create "$VM_ID"
	--name "$VM_NAME"
	--description "$desc"
	--tags "selflearning;sandbox"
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
	--net0 "virtio,bridge=$SL_BR_SBX,firewall=1"
	--ciuser "$SL_CI_USER"
	--sshkeys "$SL_SSH_PUBKEY"
	--ciupgrade 0
	--ipconfig0 "ip=$SL_SANDBOX_SBX_IP/$SL_PREFIX_INTERNAL"
	--onboot 1
	--startup "$SL_SANDBOX_STARTUP"
)
if ((UPLINK)); then
	# No ipconfig1: cloud-init leaves this NIC alone; it starts unplugged.
	cmd+=(--net1 "virtio,bridge=$SL_BR_LAN,firewall=1,link_down=1")
fi

sl_run "${cmd[@]}"
sl_run qm disk resize "$VM_ID" scsi0 "${DISK_GB}G"
sl_vm_finish "$VM_ID"

cat <<EOF

Next steps for the sandbox VM ($VM_ID) -- it has no LAN address, so go through the governor:
  1. qm start $VM_ID
  2. on the host: sl-fw window open sandbox        (plugs in the update uplink)
  3. from your laptop:
       scp -r -J $SL_CI_USER@<governor LAN address> infra/vm $SL_CI_USER@$SL_SANDBOX_SBX_IP:
       ssh -J $SL_CI_USER@<governor LAN address> $SL_CI_USER@$SL_SANDBOX_SBX_IP sudo ./vm/bootstrap-sandbox.sh
  4. on the host: sl-fw window close sandbox       (unplugs it again)
EOF
