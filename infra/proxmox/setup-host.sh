#!/usr/bin/env bash
# One-time Proxmox VE 9 host settings for SelfLearning.
#
#   ./setup-host.sh            # show what would change (default)
#   ./setup-host.sh --apply    # back up and change
#
# 1. Package repositories: disable the enterprise repositories (they need a
#    subscription) with "Enabled: no" and add pve-no-subscription
#    (/etc/apt/sources.list.d/proxmox.sources, deb822 format of PVE 9).
# 2. Tools: pciutils, dmidecode, gnupg, curl, python3 (inventory, image checks),
#    efibootmgr (setup-vfio.sh reads which bootloader the firmware started).
# 3. ZFS ARC limit 3 GiB (zfs_arc_max) with zfs_arc_min 1 GiB, applied now and
#    at boot (/etc/modprobe.d/zfs.conf, initramfs rebuilt: root is on ZFS).
# 4. chrony on the host serves time to the brain and governor VMs on the LAN.
# 5. Installs sl-kill and sl-fw into /usr/local/sbin, with sl-fw's units that
#    close update windows (sl-fw-reconcile.timer every 10 min, sl-fw-boot.service
#    at boot), and writes /etc/selflearning/proxmox.env with the detected LAN
#    settings if missing (SL_LAN_DNS: the host's own resolver).
set -euo pipefail

SL_KIT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/common.sh
. "$SL_KIT_DIR/lib/common.sh"
# shellcheck source=defaults.env
. "$SL_KIT_DIR/defaults.env"
sl_load_site_config

APPLY=0
ARC_MAX_GIB=3
ARC_MIN_GIB=1
DO_REPOS=1
DO_PACKAGES=1

usage() {
	cat <<EOF
Usage: $(basename -- "$0") [--apply] [options]

Without --apply nothing is changed.
  --apply            make the changes (files are backed up to $SL_BACKUP_ROOT)
  --arc-max-gib N    ZFS ARC limit in GiB (default: $ARC_MAX_GIB, from the plan)
  --skip-repos       leave the APT repositories alone
  --skip-packages    do not install the helper packages
EOF
}

while (($#)); do
	case "$1" in
	--apply) APPLY=1 ;;
	--dry-run) APPLY=0 ;;
	--arc-max-gib)
		[[ "${2-}" =~ ^[1-9][0-9]*$ ]] || sl_die "--arc-max-gib needs a whole number"
		ARC_MAX_GIB="$2"
		shift
		;;
	--skip-repos) DO_REPOS=0 ;;
	--skip-packages) DO_PACKAGES=0 ;;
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
((ARC_MIN_GIB < ARC_MAX_GIB)) || ARC_MIN_GIB=$((ARC_MAX_GIB - 1))

# Add "Enabled: no" to every stanza of a deb822 .sources file that lacks it.
disable_sources() {
	local file="$1"
	[[ -f "$file" ]] || return 0
	if grep -qiE '^Enabled:[[:space:]]*no' "$file"; then
		sl_info "$file already disabled"
		return 0
	fi
	awk '
		function flush() { if (n) { for (i = 1; i <= n; i++) print buf[i]; if (!has) print "Enabled: no"; n = 0; has = 0 } }
		/^[[:space:]]*$/ { flush(); print; next }
		{ buf[++n] = $0; if ($0 ~ /^[Ee]nabled:/) has = 1 }
		END { flush() }
	' "$file" | sl_write_file "$file" 0644
}

# --- 1. repositories ------------------------------------------------------------------
if ((DO_REPOS)); then
	disable_sources /etc/apt/sources.list.d/pve-enterprise.sources
	if [[ -f /etc/apt/sources.list.d/ceph.sources ]] && grep -q 'enterprise.proxmox.com' /etc/apt/sources.list.d/ceph.sources; then
		disable_sources /etc/apt/sources.list.d/ceph.sources
	fi
	if grep -rqs 'pve-no-subscription' /etc/apt/sources.list /etc/apt/sources.list.d/; then
		sl_info "pve-no-subscription already configured"
	else
		sl_write_file /etc/apt/sources.list.d/proxmox.sources 0644 <<'EOF'
Types: deb
URIs: http://download.proxmox.com/debian/pve
Suites: trixie
Components: pve-no-subscription
Signed-By: /usr/share/keyrings/proxmox-archive-keyring.gpg
EOF
	fi
fi

# --- 2. packages ----------------------------------------------------------------------
if ((DO_PACKAGES)); then
	sl_run apt-get update
	sl_run apt-get install -y pciutils dmidecode gnupg curl python3 chrony efibootmgr
fi

# --- 3. ZFS ARC -----------------------------------------------------------------------
arc_max=$((ARC_MAX_GIB * 1024 * 1024 * 1024))
arc_min=$((ARC_MIN_GIB * 1024 * 1024 * 1024))
{
	if [[ -f /etc/modprobe.d/zfs.conf ]]; then
		grep -vE '^[[:space:]]*options[[:space:]]+zfs[[:space:]]+zfs_arc_(max|min)=' /etc/modprobe.d/zfs.conf || true
	fi
	echo "# SelfLearning: ZFS ARC ${ARC_MIN_GIB}-${ARC_MAX_GIB} GiB, so the VMs get the RAM (infra/proxmox/setup-host.sh)"
	echo "options zfs zfs_arc_min=$arc_min"
	echo "options zfs zfs_arc_max=$arc_max"
} | sl_write_file /etc/modprobe.d/zfs.conf 0644
if [[ -d /sys/module/zfs/parameters || "$SL_DRY_RUN" == 1 ]]; then
	# min first, so max is never below min while switching
	sl_run sh -c "echo $arc_min > /sys/module/zfs/parameters/zfs_arc_min"
	sl_run sh -c "echo $arc_max > /sys/module/zfs/parameters/zfs_arc_max"
fi
sl_run update-initramfs -u -k all
if sl_have proxmox-boot-tool || [[ "$SL_DRY_RUN" == 1 ]]; then
	sl_run proxmox-boot-tool refresh
fi

# --- 4. chrony serves the VMs -------------------------------------------------------------
sl_detect_lan
sl_write_file /etc/chrony/conf.d/selflearning.conf 0644 <<EOF
# SelfLearning: the brain and governor VMs take their time from this host.
# The host firewall (setup-firewall.sh) lets only those two VMs reach NTP.
allow $SL_LAN_CIDR
EOF
sl_run systemctl restart chrony

# --- 5. tools and site config ---------------------------------------------------------------
sl_run install -m 0755 "$SL_KIT_DIR/sl-kill" /usr/local/sbin/sl-kill
sl_run install -m 0755 "$SL_KIT_DIR/sl-fw" /usr/local/sbin/sl-fw
# Update windows close on time even across a reboot or a failed close.
sl_run /usr/local/sbin/sl-fw install-units
sl_run install -d -m 0755 /etc/selflearning
if [[ -f "$SL_SITE_ENV" ]]; then
	sl_info "$SL_SITE_ENV exists: left as it is"
else
	sl_write_file "$SL_SITE_ENV" 0644 <<EOF
# SelfLearning host settings (overrides infra/proxmox/defaults.env).
# Detected by setup-host.sh on $(date -u +%Y-%m-%d):
SL_HOST_LAN_IP="$SL_HOST_LAN_IP"
SL_LAN_CIDR="$SL_LAN_CIDR"
SL_LAN_GW="$SL_LAN_GW"
SL_LAN_DNS="$SL_LAN_DNS"
# Pick two free LAN addresses outside your router's DHCP range (or make DHCP
# reservations) and set them here before creating the VMs:
#SL_BRAIN_LAN="192.168.1.51/24"
#SL_GOVERNOR_LAN="192.168.1.52/24"
# Who may SSH into the VMs from the LAN (default: the whole LAN):
#SL_ADMIN_CIDR="192.168.1.20/32"
EOF
fi

if [[ "$SL_DRY_RUN" == 1 ]]; then
	sl_info "dry run: nothing changed. Re-run with --apply."
else
	sl_info "done. ARC now: $(awk '/^c_max/ {printf "%.1f GiB", $3/1073741824}' /proc/spl/kstat/zfs/arcstats 2>/dev/null || echo '?')"
	sl_info "next: apt-get dist-upgrade, reboot if a new kernel came in, then setup-vfio.sh"
fi
