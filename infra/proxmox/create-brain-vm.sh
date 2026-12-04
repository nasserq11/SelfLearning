#!/usr/bin/env bash
# Create the brain VM: Ubuntu Server 24.04 cloud image, q35 + OVMF (UEFI),
# CPU type host, ballooning off (GPU passthrough pins all guest RAM),
# virtio-scsi-single, separate data disks and the whole GPU passed through.
#
#   ./create-brain-vm.sh --dry-run          # review the qm commands
#   ./create-brain-vm.sh --lan 192.168.1.51/24
#
# Disks (ZFS volumes on $SL_STORAGE, thin-provisioned; the serial tells
# bootstrap-brain.sh which disk is which):
#   scsi0 system   OS                                 in PBS backups
#   scsi1 sl-pg    Postgres data (zvol volblocksize 16K is the OpenZFS default)
#   scsi2 sl-pgbr  pgBackRest repository
#   scsi3 sl-models base models (re-downloaded by hash) backup=0
#   scsi4 sl-corpus corpus, manifests, checkpoints and adapters
#   scsi5 sl-zim   Kiwix ZIM files (re-downloaded by hash) backup=0
#   scsi6 sl-docker Docker and containerd: images and build cache (rebuilt from
#                  the lock, so backup=0; anything that must survive lives under
#                  /srv/selflearning, never in a named Docker volume)
set -euo pipefail

SL_KIT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/common.sh
. "$SL_KIT_DIR/lib/common.sh"
# shellcheck source=defaults.env
. "$SL_KIT_DIR/defaults.env"
sl_load_site_config
# shellcheck source=lib/vm.sh
. "$SL_KIT_DIR/lib/vm.sh"

VM_ID="$SL_BRAIN_VMID"
VM_NAME="$SL_BRAIN_NAME"
VM_IMAGE="$SL_UBUNTU_IMAGE"
VM_CORES="$SL_BRAIN_CORES"
VM_MEMORY_MB="$SL_BRAIN_MEMORY_MB"
VM_LAN="$SL_BRAIN_LAN"
GPUS=()
NO_GPU=0
PROFILE="$SL_DISK_PROFILE"
ROOT_GB="" PG_GB="" PGBR_GB="" MODELS_GB="" CORPUS_GB="" ZIM_GB="" DOCKER_GB=""

usage() {
	cat <<EOF
Usage: $(basename -- "$0") [options]

Creates the brain VM (default id $SL_BRAIN_VMID): Ubuntu 24.04, q35/OVMF, GPU passthrough.

Brain options:
  --lan dhcp|CIDR     LAN address on $SL_BR_LAN (default: $SL_BRAIN_LAN; static recommended)
  --lan-gw IP         LAN gateway for a static address (default: detected)
  --gpu ADDR          GPU to pass through, e.g. 0000:01:00 (all its functions).
                      Repeat for a second GPU. Default: the only NVIDIA GPU found.
  --no-gpu            create the VM without passthrough (add it later)
  --disk-profile P    2tb (default) or 1tb: sizes of the data disks
  --root-gb N --pg-gb N --pgbr-gb N --models-gb N --corpus-gb N --zim-gb N --docker-gb N
                      override single disk sizes (GiB)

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
	--gpu)
		sl_need_arg "$1" "${2-}"
		GPUS+=("$2")
		shift 2
		;;
	--no-gpu)
		NO_GPU=1
		shift
		;;
	--disk-profile)
		sl_need_arg "$1" "${2-}"
		PROFILE="$2"
		shift 2
		;;
	--root-gb | --pg-gb | --pgbr-gb | --models-gb | --corpus-gb | --zim-gb | --docker-gb)
		sl_need_arg "$1" "${2-}"
		[[ "$2" =~ ^[1-9][0-9]*$ ]] || sl_die "$1 needs a size in GiB"
		case "$1" in
		--root-gb) ROOT_GB="$2" ;;
		--pg-gb) PG_GB="$2" ;;
		--pgbr-gb) PGBR_GB="$2" ;;
		--models-gb) MODELS_GB="$2" ;;
		--corpus-gb) CORPUS_GB="$2" ;;
		--zim-gb) ZIM_GB="$2" ;;
		--docker-gb) DOCKER_GB="$2" ;;
		esac
		shift 2
		;;
	-h | --help)
		usage
		exit 0
		;;
	*) sl_die "unknown option $1 (see --help)" ;;
	esac
done

case "$PROFILE" in
# Docker's disk: five M0 images (CUDA devel stage, torch with its CUDA libraries)
# take 40-50 GB, and the containerd image store keeps every layer twice
# (compressed and unpacked); M1 adds the region and service images.
2tb) d_root=64 d_pg=128 d_pgbr=192 d_models=256 d_corpus=256 d_zim=160 d_docker=200 ;;
1tb) d_root=48 d_pg=64 d_pgbr=96 d_models=128 d_corpus=128 d_zim=96 d_docker=120 ;;
*) sl_die "--disk-profile must be 2tb or 1tb" ;;
esac
ROOT_GB="${ROOT_GB:-$d_root}" PG_GB="${PG_GB:-$d_pg}" PGBR_GB="${PGBR_GB:-$d_pgbr}"
MODELS_GB="${MODELS_GB:-$d_models}" CORPUS_GB="${CORPUS_GB:-$d_corpus}" ZIM_GB="${ZIM_GB:-$d_zim}"
DOCKER_GB="${DOCKER_GB:-$d_docker}"

sl_vm_validate_common
# Proxmox refuses to start a VM with more vCPUs than the host has CPU threads
# ("MAX n vcpus allowed per VM on this node"), so check before creating it.
if [[ "$SL_DRY_RUN" != 1 ]] || sl_have qm; then
	host_threads="$(grep -c '^processor' /proc/cpuinfo 2>/dev/null || true)"
	if [[ "$host_threads" =~ ^[1-9][0-9]*$ ]] && ((VM_CORES > host_threads)); then
		if [[ "$VM_CORES" == "$SL_BRAIN_CORES" ]]; then # the default, not an explicit --cores
			sl_warn "this host has $host_threads CPU threads: the brain gets $host_threads vCPUs instead of $VM_CORES"
			VM_CORES="$host_threads"
		else
			sl_die "--cores $VM_CORES: this host has $host_threads CPU threads, and Proxmox refuses to start a VM with more vCPUs; pass --cores $host_threads or fewer"
		fi
	fi
fi
((VM_CORES >= 12 && VM_CORES <= 16)) || sl_warn "the plan sizes the brain at 12-16 vCPU (got $VM_CORES)"
((VM_MEMORY_MB >= 40960)) || sl_warn "the plan gives the brain 44 GB ($VM_MEMORY_MB MiB requested)"

sl_vm_preflight "$SL_BR_LAN" "$SL_BR_GOV" "$SL_BR_EXAM" "$SL_BR_SBX"
if [[ "$VM_LAN" != dhcp ]]; then sl_detect_lan; fi
LAN_IPCONFIG="$(sl_vm_lan_ipconfig "$VM_LAN")"

# --- GPU selection ---------------------------------------------------------------
if ((!NO_GPU)) && ((${#GPUS[@]} == 0)); then
	if sl_have lspci; then
		mapfile -t found < <(lspci -Dnn | awk '/\[03(00|02)\]: .*\[10de:[0-9a-f]{4}\]/ {print $1}' | sed 's/\.[0-7]$//' | sort -u)
	else
		found=()
	fi
	if ((${#found[@]} == 1)); then
		GPUS=("${found[0]}")
		sl_info "GPU found: ${found[0]} (all functions will be passed through)"
	elif ((${#found[@]} > 1)); then
		sl_die "several NVIDIA GPUs found (${found[*]}): pass --gpu for each one to give the brain"
	elif [[ "$SL_DRY_RUN" == 1 ]]; then
		sl_warn "no NVIDIA GPU visible here: using placeholder 0000:01:00 in the printout"
		GPUS=("0000:01:00")
	else
		sl_die "no NVIDIA GPU found (lspci): pass --gpu ADDR, or --no-gpu to add it later"
	fi
fi
for gpu in "${GPUS[@]}"; do
	[[ "$gpu" =~ ^([0-9a-fA-F]{4}:)?[0-9a-fA-F]{2}:[0-9a-fA-F]{2}$ ]] ||
		sl_die "--gpu wants the card's slot without the function, e.g. 0000:01:00 (got '$gpu')"
	if [[ "$SL_DRY_RUN" != 1 ]] && sl_have lspci; then
		driver="$(lspci -k -s "$gpu.0" 2>/dev/null | awk -F': ' '/Kernel driver in use/ {print $2}' || true)"
		if [[ "$driver" != vfio-pci ]]; then
			sl_warn "$gpu.0 uses driver '${driver:-none}', not vfio-pci: run setup-vfio.sh --apply and reboot before starting the VM"
		fi
	fi
done

# --- create ----------------------------------------------------------------------
desc="SelfLearning brain (Ubuntu 24.04, GPU passthrough). Created by infra/proxmox/create-brain-vm.sh; see infra/proxmox/README.md."
cmd=(qm create "$VM_ID"
	--name "$VM_NAME"
	--description "$desc"
	--tags "selflearning;brain"
	--ostype l26
	--machine q35
	--bios ovmf
	--efidisk0 "$SL_STORAGE:1,efitype=4m,pre-enrolled-keys=0"
	--cpu host
	--sockets 1
	--cores "$VM_CORES"
	--numa 0
	--memory "$VM_MEMORY_MB"
	--balloon 0
	--scsihw virtio-scsi-single
	--scsi0 "$SL_STORAGE:0,import-from=$VM_IMAGE,$SL_DISK_OPTS"
	--scsi1 "$SL_STORAGE:$PG_GB,$SL_DISK_OPTS,serial=sl-pg"
	--scsi2 "$SL_STORAGE:$PGBR_GB,$SL_DISK_OPTS,serial=sl-pgbr"
	--scsi3 "$SL_STORAGE:$MODELS_GB,$SL_DISK_OPTS,serial=sl-models,backup=0"
	--scsi4 "$SL_STORAGE:$CORPUS_GB,$SL_DISK_OPTS,serial=sl-corpus"
	--scsi5 "$SL_STORAGE:$ZIM_GB,$SL_DISK_OPTS,serial=sl-zim,backup=0"
	--scsi6 "$SL_STORAGE:$DOCKER_GB,$SL_DISK_OPTS,serial=sl-docker,backup=0"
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
	--ipconfig1 "ip=$SL_BRAIN_GOV_IP/$SL_PREFIX_INTERNAL"
	--ipconfig2 "ip=$SL_BRAIN_EXAM_IP/$SL_PREFIX_INTERNAL"
	--ipconfig3 "ip=$SL_BRAIN_SBX_IP/$SL_PREFIX_INTERNAL"
	--onboot 1
	--startup "$SL_BRAIN_STARTUP"
)
if [[ "$VM_LAN" != dhcp ]]; then
	cmd+=(--nameserver "$SL_LAN_DNS")
fi
i=0
for gpu in "${GPUS[@]}"; do
	# No function number: Proxmox passes every function (GPU, audio, USB-C).
	cmd+=("--hostpci$i" "$gpu,pcie=1")
	i=$((i + 1))
done

sl_run "${cmd[@]}"
sl_run qm disk resize "$VM_ID" scsi0 "${ROOT_GB}G"
sl_vm_finish "$VM_ID"

cat <<EOF

Next steps for the brain VM ($VM_ID):
  1. qm start $VM_ID          (cloud-init sets user '$SL_CI_USER' with your key)
  2. ssh $SL_CI_USER@<brain LAN address>; clone the repo to /opt/selflearning
  3. sudo /opt/selflearning/infra/vm/bootstrap-brain.sh --format-disks
  4. sudo /opt/selflearning/infra/proxmox/inventory.sh --vm   (fills VRAM and compute capability)
Passthrough check: reboot the VM 5 times and run nvidia-smi after each boot (README, step 11).
EOF
