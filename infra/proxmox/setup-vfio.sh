#!/usr/bin/env bash
# Hand the NVIDIA GPU to vfio-pci so the brain VM can own it.
#
#   ./setup-vfio.sh                 # show the plan (default, changes nothing)
#   ./setup-vfio.sh --apply         # back up, write, rebuild initramfs; then reboot
#
# What it does (Proxmox VE admin guide, "PCI(e) Passthrough"):
#   - kernel command line: intel_iommu=on iommu=pt (Intel) or iommu=pt (AMD),
#     in /etc/kernel/cmdline (systemd-boot) or /etc/default/grub (GRUB)
#   - /etc/modules-load.d/vfio.conf: vfio, vfio_iommu_type1, vfio_pci
#   - /etc/modprobe.d/vfio.conf: options vfio-pci ids=<every function of the
#     card: GPU, HDMI audio, USB-C> disable_vga=1, plus softdeps so vfio-pci
#     claims them before nouveau/nvidia/snd_hda_intel/xhci_pci can
#   - /etc/modprobe.d/blacklist-nvidia-host.conf: the host loads no NVIDIA or
#     nouveau driver
#   - update-initramfs -u -k all and proxmox-boot-tool refresh / update-grub
# Binding by vendor:device id affects every card with the same ids: all of
# them go to VMs. If the NVIDIA card is the host's only display, the host
# console goes dark after the reboot; manage the host over SSH and the web UI.
set -euo pipefail

SL_KIT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/common.sh
. "$SL_KIT_DIR/lib/common.sh"
# shellcheck source=defaults.env
. "$SL_KIT_DIR/defaults.env"
sl_load_site_config

APPLY=0
IDS=""
SLOTS=()
BOOTLOADER=""
CPU_VENDOR=""

usage() {
	cat <<EOF
Usage: $(basename -- "$0") [--apply] [options]

Without --apply nothing is changed: the plan and the file contents are shown.
  --apply              make the changes (each changed file is backed up first)
  --yes                do not ask for confirmation (needed without a terminal)
  --gpu SLOT           only this card, e.g. 0000:01:00 (repeatable; default: all NVIDIA cards)
  --ids LIST           vendor:device ids to bind, e.g. 10de:2786,10de:22bc (skips detection)
  --bootloader B       systemd-boot or grub (default: detected)
  --cpu intel|amd      CPU vendor (default: detected)
EOF
}

while (($#)); do
	case "$1" in
	--apply) APPLY=1 ;;
	--yes) SL_ASSUME_YES=1 ;;
	--dry-run) APPLY=0 ;;
	--gpu)
		[[ -n "${2-}" ]] || sl_die "--gpu needs a slot like 0000:01:00"
		SLOTS+=("$2")
		shift
		;;
	--ids)
		[[ -n "${2-}" ]] || sl_die "--ids needs a list like 10de:2786,10de:22bc"
		IDS="$2"
		shift
		;;
	--bootloader)
		[[ "${2-}" == systemd-boot || "${2-}" == grub ]] || sl_die "--bootloader is systemd-boot or grub"
		BOOTLOADER="$2"
		shift
		;;
	--cpu)
		[[ "${2-}" == intel || "${2-}" == amd ]] || sl_die "--cpu is intel or amd"
		CPU_VENDOR="$2"
		shift
		;;
	-h | --help)
		usage
		exit 0
		;;
	*) sl_die "unknown option $1 (see --help)" ;;
	esac
	shift
done
((APPLY)) || SL_DRY_RUN=1
sl_require_root

# --- what to bind ------------------------------------------------------------------
if [[ -z "$IDS" ]]; then
	sl_have lspci || sl_die "lspci not found (apt-get install -y pciutils), or pass --ids"
	listing="$(lspci -Dnn)"
	if ((${#SLOTS[@]} == 0)); then
		mapfile -t SLOTS < <(awk '/\[03(00|02)\]: .*\[10de:[0-9a-f]{4}\]/ {print $1}' <<<"$listing" | sed 's/\.[0-7]$//' | sort -u)
	fi
	if ((${#SLOTS[@]} == 0)); then
		if [[ "$SL_DRY_RUN" == 1 ]]; then
			sl_warn "no NVIDIA GPU visible here: the plan below uses the placeholder ids 10de:XXXX,10de:YYYY"
			IDS="10de:XXXX,10de:YYYY"
		else
			sl_die "no NVIDIA GPU found on the PCI bus (lspci -nn)"
		fi
	else
		ids=()
		for slot in "${SLOTS[@]}"; do
			[[ "$slot" =~ ^[0-9a-f]{4}:[0-9a-f]{2}:[0-9a-f]{2}$ ]] || slot="0000:$slot"
			found=0
			while read -r addr rest; do
				[[ -n "$addr" ]] || continue
				id="$(grep -oE '\[[0-9a-f]{4}:[0-9a-f]{4}\]' <<<"$rest" | tail -n1 | tr -d '[]')"
				[[ -n "$id" ]] || continue
				found=1
				sl_info "card $slot function: $addr $rest"
				[[ " ${ids[*]-} " == *" $id "* ]] || ids+=("$id")
				if [[ -r "/sys/bus/pci/devices/$addr/boot_vga" ]] && [[ "$(cat "/sys/bus/pci/devices/$addr/boot_vga")" == 1 ]]; then
					sl_warn "$addr is the boot display: after the reboot the host console will be blank (expected for a headless server)"
				fi
			done < <(grep -E "^$slot\.[0-7] " <<<"$listing" || true)
			((found)) || sl_die "no device found at $slot"
		done
		IDS="$(
			IFS=,
			echo "${ids[*]}"
		)"
	fi
fi
[[ "$IDS" =~ ^[0-9a-fA-Fx]{4}:[0-9a-fA-FxXyY]{4}(,[0-9a-fA-Fx]{4}:[0-9a-fA-FxXyY]{4})*$ ]] || sl_die "bad id list '$IDS'"
sl_info "vfio-pci will claim: $IDS"

# --- CPU and bootloader --------------------------------------------------------------
if [[ -z "$CPU_VENDOR" ]]; then
	if grep -q 'GenuineIntel' /proc/cpuinfo 2>/dev/null; then
		CPU_VENDOR=intel
	elif grep -q 'AuthenticAMD' /proc/cpuinfo 2>/dev/null; then
		CPU_VENDOR=amd
	else
		sl_die "cannot tell the CPU vendor; pass --cpu intel|amd"
	fi
fi
if [[ "$CPU_VENDOR" == intel ]]; then
	# On by default since kernel 6.8, harmless to state explicitly.
	TOKENS=(intel_iommu=on iommu=pt)
else
	# AMD-Vi is on by default; "amd_iommu=on" is not a valid value.
	TOKENS=(iommu=pt)
fi

PBT_STATUS=""
if sl_have proxmox-boot-tool; then
	PBT_STATUS="$(proxmox-boot-tool status 2>/dev/null || true)"
fi

# Which bootloader really starts this host. Proxmox VE on ZFS boots systemd-boot on UEFI,
# but GRUB when Secure Boot is on or in legacy BIOS mode, and "proxmox-boot-tool status"
# says "System currently booted with uefi" in both UEFI cases. So, in order:
#  1. the firmware's current boot entry (efibootmgr -v: BootCurrent), which the Proxmox
#     admin guide calls the safest way: systemd-bootx64.efi, or grubx64.efi/shimx64.efi;
#  2. no EFI at all: GRUB in BIOS mode;
#  3. the per-ESP lines of proxmox-boot-tool status ("<uuid> is configured with: grub" or
#     "uefi (versions: ...)"), read the way pve8to9's bootloader check reads them;
#  4. /etc/default/grub.
BOOTLOADER_FROM=""
EFI_DIR="${SL_EFI_DIR:-/sys/firmware/efi}"
detect_bootloader() {
	local efi cur entry
	if [[ -d "$EFI_DIR" ]] && sl_have efibootmgr; then
		efi="$(efibootmgr -v 2>/dev/null || true)"
		cur="$(sed -n 's/^BootCurrent: *\([0-9A-Fa-f]\{4\}\).*/\1/p' <<<"$efi" | head -n1)"
		if [[ -n "$cur" ]]; then
			entry="$(grep -i "^Boot$cur" <<<"$efi" | head -n1 || true)"
			case "${entry,,}" in
			*systemd-boot*)
				BOOTLOADER=systemd-boot BOOTLOADER_FROM="efibootmgr: Boot$cur is systemd-boot"
				return 0
				;;
			*grubx64.efi* | *shimx64.efi*)
				BOOTLOADER=grub BOOTLOADER_FROM="efibootmgr: Boot$cur is GRUB"
				return 0
				;;
			esac
		fi
	fi
	if [[ ! -d "$EFI_DIR" && -f /etc/default/grub && "$SL_DRY_RUN" != 1 ]]; then
		BOOTLOADER=grub BOOTLOADER_FROM="legacy BIOS boot (no /sys/firmware/efi)"
	elif grep -qE 'configured with:.*grub' <<<"$PBT_STATUS"; then
		BOOTLOADER=grub BOOTLOADER_FROM="proxmox-boot-tool status: ESPs configured with grub"
	elif grep -qE 'configured with:.*(uefi|systemd-boot) \(versions' <<<"$PBT_STATUS"; then
		BOOTLOADER=systemd-boot BOOTLOADER_FROM="proxmox-boot-tool status: ESPs configured with uefi"
	elif [[ -f /etc/default/grub ]]; then
		BOOTLOADER=grub BOOTLOADER_FROM="/etc/default/grub exists"
	fi
}
if [[ -z "$BOOTLOADER" ]]; then
	detect_bootloader
	if [[ -z "$BOOTLOADER" ]]; then
		if [[ "$SL_DRY_RUN" == 1 ]]; then
			sl_warn "bootloader unknown here; showing the systemd-boot variant (ZFS on UEFI without Secure Boot)"
			BOOTLOADER=systemd-boot BOOTLOADER_FROM="assumed for this printout"
		else
			sl_die "cannot tell the bootloader; check 'efibootmgr -v' and 'proxmox-boot-tool status', then pass --bootloader"
		fi
	fi
else
	BOOTLOADER_FROM="--bootloader"
fi
sl_info "CPU: $CPU_VENDOR; bootloader: $BOOTLOADER ($BOOTLOADER_FROM); kernel options to ensure: ${TOKENS[*]}"

# Add missing tokens to a space-separated command line.
add_tokens() {
	local line="$1" t
	for t in "${TOKENS[@]}"; do
		[[ " $line " == *" $t "* ]] || line="${line:+$line }$t"
	done
	printf '%s\n' "$line"
}

if [[ "$SL_DRY_RUN" != 1 ]]; then
	sl_confirm yes "This binds the NVIDIA card(s) ($IDS) to vfio-pci and changes the kernel command line. Backups go to $SL_BACKUP_ROOT/$SL_RUN_TS."
fi

# --- kernel command line ---------------------------------------------------------------
if [[ "$BOOTLOADER" == systemd-boot ]]; then
	current="$(cat /etc/kernel/cmdline 2>/dev/null || echo 'root=ZFS=rpool/ROOT/pve-1 boot=zfs')"
	add_tokens "$current" | sl_write_file /etc/kernel/cmdline 0644
else
	current="$(sed -n 's/^GRUB_CMDLINE_LINUX_DEFAULT="\(.*\)"$/\1/p' /etc/default/grub 2>/dev/null | tail -n1 || true)"
	[[ -n "$current" ]] || current="quiet"
	updated="$(add_tokens "$current")"
	if [[ -f /etc/default/grub ]]; then
		sed "s|^GRUB_CMDLINE_LINUX_DEFAULT=.*|GRUB_CMDLINE_LINUX_DEFAULT=\"$updated\"|" /etc/default/grub |
			sl_write_file /etc/default/grub 0644
	else
		printf 'GRUB_CMDLINE_LINUX_DEFAULT="%s"\n' "$updated" | sl_write_file /etc/default/grub 0644
	fi
fi

# --- modules ---------------------------------------------------------------------------
sl_write_file /etc/modules-load.d/vfio.conf 0644 <<'EOF'
# SelfLearning: load VFIO early so vfio-pci can claim the GPU (infra/proxmox/setup-vfio.sh)
vfio
vfio_iommu_type1
vfio_pci
EOF

sl_write_file /etc/modprobe.d/vfio.conf 0644 <<EOF
# SelfLearning: every function of the passed-through card goes to vfio-pci.
# Written by infra/proxmox/setup-vfio.sh; the old file is in $SL_BACKUP_ROOT.
options vfio-pci ids=$IDS disable_vga=1
softdep nouveau pre: vfio-pci
softdep nvidia pre: vfio-pci
softdep nvidiafb pre: vfio-pci
softdep nvidia_drm pre: vfio-pci
softdep snd_hda_intel pre: vfio-pci
softdep xhci_pci pre: vfio-pci
softdep i2c_nvidia_gpu pre: vfio-pci
EOF

sl_write_file /etc/modprobe.d/blacklist-nvidia-host.conf 0644 <<'EOF'
# SelfLearning: the Proxmox host never loads an NVIDIA or nouveau driver;
# the GPU belongs to the brain VM (infra/proxmox/setup-vfio.sh).
blacklist nouveau
blacklist nvidia
blacklist nvidiafb
blacklist nvidia_drm
blacklist nvidia_modeset
blacklist nvidia_uvm
EOF

# --- rebuild ---------------------------------------------------------------------------
sl_run update-initramfs -u -k all
if [[ "$BOOTLOADER" == systemd-boot ]]; then
	sl_run proxmox-boot-tool refresh
else
	sl_run update-grub
	# GRUB on ESPs that proxmox-boot-tool keeps in sync (ZFS with Secure Boot): copy the
	# new grub.cfg to every ESP of the mirror.
	if [[ -f /etc/kernel/proxmox-boot-uuids ]] || grep -qi 'grub' <<<"$PBT_STATUS"; then
		sl_run proxmox-boot-tool refresh
	fi
fi

cat <<EOF

Reboot the host, then check:
  cat /proc/cmdline                          # must contain: ${TOKENS[*]} (else the bootloader guess
                                             # was wrong: efibootmgr -v, then --bootloader)
  lspci -nnk -s ${SLOTS[0]:-01:00}          # "Kernel driver in use: vfio-pci" for every function
  dmesg | grep -e DMAR -e IOMMU -e AMD-Vi   # IOMMU / remapping enabled
  ./inventory.sh --host --print              # GPU group isolated?
  pvesh get /nodes/\$(hostname)/hardware/pci --pci-class-blacklist ""
To undo: restore the files from $SL_BACKUP_ROOT/$SL_RUN_TS (or delete the three files above),
run update-initramfs -u -k all and proxmox-boot-tool refresh (or update-grub), and reboot.
EOF
