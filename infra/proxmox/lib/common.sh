# shellcheck shell=bash
# Shared helpers for the SelfLearning Proxmox kit (infra/proxmox).
#
# Usage in a script (after "set -euo pipefail"):
#   SL_KIT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
#   . "$SL_KIT_DIR/lib/common.sh"
#   . "$SL_KIT_DIR/defaults.env"
#   sl_load_site_config

SL_DRY_RUN="${SL_DRY_RUN:-0}"
SL_SITE_ENV="${SL_SITE_ENV:-/etc/selflearning/proxmox.env}"
SL_BACKUP_ROOT="${SL_BACKUP_ROOT:-/var/backups/selflearning}"
SL_PROG="${SL_PROG:-$(basename -- "$0")}"
# One timestamp per run, so all backups of one run land in one folder.
SL_RUN_TS="${SL_RUN_TS:-$(date -u +%Y%m%dT%H%M%SZ)}"

sl_info() { printf '[%s] %s\n' "$SL_PROG" "$*" >&2; }
sl_warn() { printf '[%s] WARNING: %s\n' "$SL_PROG" "$*" >&2; }
sl_die() {
	printf '[%s] ERROR: %s\n' "$SL_PROG" "$*" >&2
	exit 1
}

# Quote one word for a shell, readably: plain if safe, else single quotes.
sl_quote_word() {
	local w="$1" q="'"
	if [[ -n "$w" && "$w" =~ ^[A-Za-z0-9_@%+=:,./-]+$ ]]; then
		printf '%s' "$w"
	else
		printf "'%s'" "${w//$q/$q\\$q$q}"
	fi
}

# Print a command in a form that can be pasted into a shell. Long commands
# are broken before each --option so they are easy to review.
sl_quote_cmd() {
	local out="" a len=0
	for a in "$@"; do
		len=$((len + ${#a} + 1))
	done
	for a in "$@"; do
		if ((len > 100)) && [[ "$a" == --* && -n "$out" ]]; then
			out+=$'\\\n    '
		fi
		out+="$(sl_quote_word "$a") "
	done
	printf '%s' "${out% }"
}

# Run a command, or only print it in dry-run mode.
sl_run() {
	if [[ "$SL_DRY_RUN" == 1 ]]; then
		printf '%s\n' "$(sl_quote_cmd "$@")"
		return 0
	fi
	printf '+ %s\n' "$(sl_quote_cmd "$@")" >&2
	"$@"
}

sl_have() { command -v "$1" >/dev/null 2>&1; }

sl_require_cmd() {
	sl_have "$1" || sl_die "missing command '$1'${2:+ ($2)}"
}

sl_require_root() {
	[[ "$SL_DRY_RUN" == 1 ]] && return 0
	[[ "${EUID:-$(id -u)}" -eq 0 ]] || sl_die "run this as root on the Proxmox host (or add --dry-run)"
}

# Proxmox host check: real runs need qm/pvesh; dry runs only warn.
sl_require_pve() {
	if sl_have qm && sl_have pvesh; then
		return 0
	fi
	if [[ "$SL_DRY_RUN" == 1 ]]; then
		sl_warn "not a Proxmox VE host (no qm/pvesh): printing commands only"
		return 0
	fi
	sl_die "this must run on the Proxmox VE host (qm and pvesh not found)"
}

sl_load_site_config() {
	if [[ -r "$SL_SITE_ENV" ]]; then
		# shellcheck source=/dev/null
		. "$SL_SITE_ENV"
	fi
	: "${SL_UBUNTU_IMAGE:=${SL_IMAGE_DIR}/noble-server-cloudimg-amd64.img}"
	: "${SL_DEBIAN_IMAGE:=${SL_IMAGE_DIR}/debian-13-genericcloud-amd64.qcow2}"
}

# --- address helpers -----------------------------------------------------------

sl_is_ipv4() {
	local ip="$1" IFS=. part
	local -a parts
	[[ "$ip" =~ ^[0-9]{1,3}(\.[0-9]{1,3}){3}$ ]] || return 1
	read -r -a parts <<<"$ip"
	for part in "${parts[@]}"; do
		((10#$part <= 255)) || return 1
	done
}

sl_is_cidr4() {
	local cidr="$1"
	[[ "$cidr" == */* ]] || return 1
	sl_is_ipv4 "${cidr%/*}" || return 1
	[[ "${cidr#*/}" =~ ^[0-9]{1,2}$ ]] && ((10#${cidr#*/} <= 32))
}

# Network address of an interface CIDR (192.168.1.7/24 -> 192.168.1.0/24).
sl_cidr_network() {
	local cidr="$1" ip prefix a b c d n mask
	ip="${cidr%/*}"
	prefix="${cidr#*/}"
	IFS=. read -r a b c d <<<"$ip"
	n=$(((10#$a << 24) | (10#$b << 16) | (10#$c << 8) | 10#$d))
	if ((prefix == 0)); then mask=0; else mask=$(((0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF)); fi
	n=$((n & mask))
	printf '%d.%d.%d.%d/%d\n' $(((n >> 24) & 255)) $(((n >> 16) & 255)) $(((n >> 8) & 255)) $((n & 255)) "$prefix"
}

# First IPv4 nameserver of the host's resolv.conf that is not a loopback stub.
sl_host_dns() {
	local f="${SL_RESOLV_CONF:-/etc/resolv.conf}" ns
	[[ -r "$f" ]] || return 0
	while read -r ns; do
		if sl_is_ipv4 "$ns" && [[ "$ns" != 127.* && "$ns" != 0.* ]]; then
			printf '%s\n' "$ns"
			return 0
		fi
	done < <(awk '$1 == "nameserver" {print $2}' "$f")
}

# Fill SL_HOST_LAN_IP, SL_LAN_CIDR, SL_LAN_GW, SL_LAN_DNS and SL_ADMIN_CIDR
# from the host's LAN bridge when they are not configured.
sl_detect_lan() {
	local addr=""
	if sl_have ip; then
		addr="$(ip -4 -o addr show dev "$SL_BR_LAN" 2>/dev/null | awk '{print $4; exit}' || true)"
	fi
	if [[ -n "$addr" ]]; then
		[[ -n "$SL_HOST_LAN_IP" ]] || SL_HOST_LAN_IP="${addr%/*}"
		[[ -n "$SL_LAN_CIDR" ]] || SL_LAN_CIDR="$(sl_cidr_network "$addr")"
	fi
	if [[ -z "$SL_LAN_GW" ]] && sl_have ip; then
		SL_LAN_GW="$(ip -4 route show default 2>/dev/null | awk '{print $3; exit}' || true)"
	fi
	if [[ -z "$SL_HOST_LAN_IP" || -z "$SL_LAN_CIDR" || -z "$SL_LAN_GW" ]]; then
		if [[ "$SL_DRY_RUN" == 1 ]]; then
			sl_warn "no LAN address on $SL_BR_LAN here: using documentation addresses (192.0.2.0/24) in the printout"
			: "${SL_HOST_LAN_IP:=192.0.2.2}"
			[[ -n "$SL_LAN_CIDR" ]] || SL_LAN_CIDR="192.0.2.0/24"
			[[ -n "$SL_LAN_GW" ]] || SL_LAN_GW="192.0.2.1"
		else
			sl_die "cannot detect the LAN on $SL_BR_LAN; set SL_HOST_LAN_IP, SL_LAN_CIDR and SL_LAN_GW in $SL_SITE_ENV"
		fi
	fi
	# DNS: the host's own resolver, which is also what Proxmox's cloud-init gives a VM
	# without --nameserver (qemu-server Cloudinit.pm get_dns_conf); the gateway only if the
	# host has no IPv4 resolver configured.
	[[ -n "$SL_LAN_DNS" ]] || SL_LAN_DNS="$(sl_host_dns)"
	[[ -n "$SL_LAN_DNS" ]] || SL_LAN_DNS="$SL_LAN_GW"
	[[ -n "$SL_ADMIN_CIDR" ]] || SL_ADMIN_CIDR="$SL_LAN_CIDR"
	sl_is_ipv4 "$SL_HOST_LAN_IP" || sl_die "SL_HOST_LAN_IP '$SL_HOST_LAN_IP' is not an IPv4 address"
	sl_is_cidr4 "$SL_LAN_CIDR" || sl_die "SL_LAN_CIDR '$SL_LAN_CIDR' is not an IPv4 CIDR"
	sl_is_ipv4 "$SL_LAN_GW" || sl_die "SL_LAN_GW '$SL_LAN_GW' is not an IPv4 address"
}

# --- files and backups -------------------------------------------------------------

# Copy a file into $SL_BACKUP_ROOT/<run timestamp>/<original path>.
sl_backup() {
	local path="$1" dest
	[[ -e "$path" ]] || return 0
	dest="$SL_BACKUP_ROOT/$SL_RUN_TS$path"
	if [[ "$SL_DRY_RUN" == 1 ]]; then
		printf '# backup %s -> %s\n' "$path" "$dest"
		return 0
	fi
	mkdir -p -- "$(dirname -- "$dest")"
	chmod 700 "$SL_BACKUP_ROOT"
	cp -a -- "$path" "$dest"
	sl_info "backup: $path -> $dest"
}

# Write stdin to a file (with a backup of the old one). Mode is ignored on
# /etc/pve, whose permissions are fixed by the cluster file system.
sl_write_file() {
	local path="$1" mode="$2" tmp
	tmp="$(mktemp)"
	cat >"$tmp"
	if [[ "$SL_DRY_RUN" == 1 ]]; then
		printf '# write %s (mode %s):\n' "$path" "$mode"
		sed 's/^/    | /' "$tmp"
		rm -f -- "$tmp"
		return 0
	fi
	if [[ -e "$path" ]] && cmp -s -- "$tmp" "$path"; then
		rm -f -- "$tmp"
		sl_info "unchanged: $path"
		return 0
	fi
	sl_backup "$path"
	mkdir -p -- "$(dirname -- "$path")"
	if [[ "$path" == /etc/pve/* ]]; then
		cat -- "$tmp" >"$path"
	else
		install -m "$mode" -- "$tmp" "$path"
	fi
	rm -f -- "$tmp"
	sl_info "wrote: $path"
}

# Ask for explicit consent when a destructive step runs without --yes.
# The user must type the given word; anything else aborts.
sl_confirm() {
	local word="$1" prompt="$2" reply=""
	[[ "${SL_ASSUME_YES:-0}" == 1 ]] && return 0
	[[ -t 0 ]] || sl_die "$prompt -- refusing without a terminal; re-run with --yes to confirm"
	printf '%s\nType %s to continue: ' "$prompt" "$word" >&2
	read -r reply
	[[ "$reply" == "$word" ]] || sl_die "not confirmed; nothing changed"
}

# Log a line to a log file (used by sl-kill and sl-fw), also in dry-run.
sl_log_to() {
	local file="$1"
	shift
	local line
	line="$(date -u +%Y-%m-%dT%H:%M:%SZ) ${SUDO_USER:-${USER:-root}} $*"
	if [[ "$SL_DRY_RUN" == 1 ]]; then
		printf '# log to %s: %s\n' "$file" "$line"
		return 0
	fi
	printf '%s\n' "$line" >>"$file"
}

sl_vm_exists() {
	qm config "$1" >/dev/null 2>&1
}

sl_node() {
	if [[ -n "${SL_NODE:-}" ]]; then
		printf '%s\n' "$SL_NODE"
	else
		hostname -s 2>/dev/null || hostname
	fi
}
