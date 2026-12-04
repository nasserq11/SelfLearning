# shellcheck shell=bash disable=SC2034
# Shared parts of create-{brain,governor,sandbox}-vm.sh. Needs lib/common.sh
# and defaults.env loaded first.

VM_ID=""
VM_NAME=""
VM_IMAGE=""
VM_CORES=""
VM_MEMORY_MB=""
VM_LAN=""
VM_START=0
SL_SHIFT=1

sl_need_arg() {
	[[ -n "${2-}" && "${2-}" != --* ]] || sl_die "option $1 needs a value"
}

sl_vm_common_usage() {
	cat <<EOF
Common options:
  --vmid ID           VM id
  --name NAME         VM name
  --storage ID        Proxmox storage for the disks (default: $SL_STORAGE)
  --image FILE        cloud image to import (see fetch-cloud-image.sh)
  --ssh-key FILE      your laptop's SSH public key (default: $SL_SSH_PUBKEY)
  --user NAME         admin login created by cloud-init (default: $SL_CI_USER)
  --cores N           vCPUs
  --memory MB         RAM in MiB
  --bridge-lan BR --bridge-gov BR --bridge-exam BR --bridge-sbx BR
                      bridge names (defaults: $SL_BR_LAN, $SL_BR_GOV, $SL_BR_EXAM, $SL_BR_SBX)
  --start             start the VM when it has been created
  --dry-run           print the qm commands, change nothing
  -h, --help          this help

Settings also come from defaults.env and /etc/selflearning/proxmox.env.
An existing VM with the same id is never modified: the script stops.
EOF
}

# Handle one common option. Returns 1 if the option is not a common one;
# otherwise sets SL_SHIFT to the number of arguments consumed.
sl_vm_common_opt() {
	SL_SHIFT=1
	case "$1" in
	--vmid)
		sl_need_arg "$1" "${2-}"
		VM_ID="$2"
		SL_SHIFT=2
		;;
	--name)
		sl_need_arg "$1" "${2-}"
		VM_NAME="$2"
		SL_SHIFT=2
		;;
	--storage)
		sl_need_arg "$1" "${2-}"
		SL_STORAGE="$2"
		SL_SHIFT=2
		;;
	--image)
		sl_need_arg "$1" "${2-}"
		VM_IMAGE="$2"
		SL_SHIFT=2
		;;
	--ssh-key)
		sl_need_arg "$1" "${2-}"
		SL_SSH_PUBKEY="$2"
		SL_SHIFT=2
		;;
	--user)
		sl_need_arg "$1" "${2-}"
		SL_CI_USER="$2"
		SL_SHIFT=2
		;;
	--cores)
		sl_need_arg "$1" "${2-}"
		VM_CORES="$2"
		SL_SHIFT=2
		;;
	--memory)
		sl_need_arg "$1" "${2-}"
		VM_MEMORY_MB="$2"
		SL_SHIFT=2
		;;
	--bridge-lan | --bridge-gov | --bridge-exam | --bridge-sbx)
		sl_need_arg "$1" "${2-}"
		[[ "$2" =~ ^[a-z][a-z0-9_]{1,14}$ ]] || sl_die "invalid bridge name '$2'"
		case "$1" in
		--bridge-lan) SL_BR_LAN="$2" ;;
		--bridge-gov) SL_BR_GOV="$2" ;;
		--bridge-exam) SL_BR_EXAM="$2" ;;
		--bridge-sbx) SL_BR_SBX="$2" ;;
		esac
		SL_SHIFT=2
		;;
	--start) VM_START=1 ;;
	--dry-run) SL_DRY_RUN=1 ;;
	*) return 1 ;;
	esac
	return 0
}

sl_vm_validate_common() {
	[[ "$VM_ID" =~ ^[1-9][0-9]{2,8}$ ]] || sl_die "--vmid must be a number >= 100 (got '$VM_ID')"
	[[ "$VM_NAME" =~ ^[a-zA-Z0-9][a-zA-Z0-9.-]*$ ]] || sl_die "invalid VM name '$VM_NAME'"
	[[ "$VM_CORES" =~ ^[1-9][0-9]*$ ]] || sl_die "--cores must be a positive number"
	[[ "$VM_MEMORY_MB" =~ ^[1-9][0-9]*$ ]] || sl_die "--memory must be MiB, e.g. 45056"
	[[ "$SL_CI_USER" =~ ^[a-z_][a-z0-9_-]*$ ]] || sl_die "invalid user name '$SL_CI_USER'"
}

# Checks that only make sense on the real host. In dry-run mode problems are
# reported as warnings so the commands can still be reviewed anywhere.
sl_vm_preflight() {
	local bridge problem=0
	sl_require_root
	sl_require_pve
	if [[ ! -r "$SL_SSH_PUBKEY" ]]; then
		if [[ "$SL_DRY_RUN" == 1 ]]; then
			sl_warn "SSH public key $SL_SSH_PUBKEY not found (copy your laptop's key there, or pass --ssh-key)"
		else
			sl_die "SSH public key $SL_SSH_PUBKEY not found: copy your laptop's public key to the host (scp ~/.ssh/id_ed25519.pub root@HOST:$SL_SSH_PUBKEY) or pass --ssh-key"
		fi
	elif ! grep -qE '^(ssh-(ed25519|rsa)|ecdsa-sha2-nistp(256|384|521)|sk-(ssh-ed25519|ecdsa-sha2-nistp256)@openssh\.com) ' "$SL_SSH_PUBKEY"; then
		sl_die "$SL_SSH_PUBKEY does not look like an OpenSSH public key (never use a private key here)"
	fi
	if [[ "$SL_DRY_RUN" == 1 ]] && ! sl_have qm; then
		return 0
	fi
	if sl_vm_exists "$VM_ID"; then
		sl_info "VM $VM_ID already exists; nothing changed. Inspect it with: qm config $VM_ID"
		sl_info "To rebuild it from scratch (this deletes its disks): qm stop $VM_ID; qm destroy $VM_ID --purge"
		exit 0
	fi
	if ! pvesm status --storage "$SL_STORAGE" >/dev/null 2>&1; then
		sl_warn "storage '$SL_STORAGE' not found (pvesm status)"
		problem=1
	fi
	if [[ ! -f "$VM_IMAGE" ]]; then
		sl_warn "cloud image $VM_IMAGE not found: run fetch-cloud-image.sh first"
		problem=1
	fi
	for bridge in "$@"; do
		if ! ip link show dev "$bridge" >/dev/null 2>&1; then
			sl_warn "bridge $bridge does not exist: run setup-networks.sh --apply first"
			problem=1
		fi
	done
	if ((problem)); then
		[[ "$SL_DRY_RUN" == 1 ]] || sl_die "preflight failed; nothing changed"
	fi
}

# ipconfig value for a LAN NIC: "dhcp" or a static CIDR with gateway.
sl_vm_lan_ipconfig() {
	local lan="$1"
	if [[ "$lan" == dhcp ]]; then
		printf 'ip=dhcp\n'
		return 0
	fi
	sl_is_cidr4 "$lan" || sl_die "LAN address must be 'dhcp' or CIDR like 192.168.1.51/24 (got '$lan')"
	sl_is_ipv4 "$SL_LAN_GW" || sl_die "a static LAN address needs the gateway (SL_LAN_GW or --lan-gw)"
	printf 'ip=%s,gw=%s\n' "$lan" "$SL_LAN_GW"
}

# Disk options shared by every VM disk: SSD emulation, TRIM and an IO thread.
SL_DISK_OPTS="iothread=1,discard=on,ssd=1"

sl_vm_finish() {
	local vmid="$1"
	if ((VM_START)); then
		sl_run qm start "$vmid"
	fi
	if [[ "$SL_DRY_RUN" == 1 ]]; then
		sl_info "dry run: nothing was changed"
		return 0
	fi
	sl_info "created VM $vmid ($VM_NAME). Console: qm terminal $vmid (leave with Ctrl+O)."
}
