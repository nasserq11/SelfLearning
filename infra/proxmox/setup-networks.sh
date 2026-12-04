#!/usr/bin/env bash
# Add SelfLearning's three internal bridges to /etc/network/interfaces.
#
#   ./setup-networks.sh            # show what would change (default)
#   ./setup-networks.sh --apply    # back up, write, ifreload -a
#
# vmbr0 (the LAN bridge the installer created) is left alone. Added:
#   govlink   plan name gov-link:     brain <-> governor
#   examlink  plan name exam-link:    governor -> llm-eval in the brain
#   sbxvlan   plan name sandbox-vlan: brain and governor -> sandbox broker
#
# Why separate bridges without uplinks instead of VLAN tags on vmbr0: a bridge
# with "bridge-ports none" has no physical port, so its traffic cannot leave
# the host even if a firewall rule is wrong, and no switch has to know about
# it. A VLAN-aware vmbr0 would put tagged frames on your physical LAN, where a
# misconfigured switch could carry them further. All three VMs live on this
# one host, so tags buy nothing here. The host itself gets no address on these
# bridges (IPv6 is switched off on them too), so it does not route for them.
set -euo pipefail

SL_KIT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/common.sh
. "$SL_KIT_DIR/lib/common.sh"
# shellcheck source=defaults.env
. "$SL_KIT_DIR/defaults.env"
sl_load_site_config

INTERFACES="${SL_INTERFACES_FILE:-/etc/network/interfaces}"
APPLY=0
RELOAD=1

usage() {
	cat <<EOF
Usage: $(basename -- "$0") [--apply] [--file PATH]

Without --apply nothing is changed: the stanzas that would be added are shown.
  --apply       back up $INTERFACES, append the missing bridges, run ifreload -a
  --yes         do not ask for confirmation (needed without a terminal)
  --file PATH   edit another interfaces file (for testing)
  --no-reload   write the file but do not run ifreload -a (for testing)
  --dry-run     same as running without --apply
EOF
}

while (($#)); do
	case "$1" in
	--apply) APPLY=1 ;;
	--yes) SL_ASSUME_YES=1 ;;
	--no-reload) RELOAD=0 ;;
	--dry-run) APPLY=0 ;;
	--file)
		[[ -n "${2-}" ]] || sl_die "--file needs a path"
		INTERFACES="$2"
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

declare -A PLAN_NAME=(
	["$SL_BR_GOV"]="gov-link: brain <-> governor (probes, read-only DB, AUDIT mirror, metrics, signed artifacts)"
	["$SL_BR_EXAM"]="exam-link: only the governor reaches the night-time exam server in the brain"
	["$SL_BR_SBX"]="sandbox-vlan: only the brain and the governor reach the sandbox broker"
)

stanza() {
	local br="$1"
	cat <<EOF

auto $br
iface $br inet manual
	bridge-ports none
	bridge-stp off
	bridge-fd 0
	post-up echo 1 > /proc/sys/net/ipv6/conf/$br/disable_ipv6
#SelfLearning ${PLAN_NAME[$br]}. No uplink, no host address.
EOF
}

has_iface() {
	[[ -r "$INTERFACES" ]] && grep -qE "^[[:space:]]*iface[[:space:]]+$1([[:space:]]|$)" "$INTERFACES"
}

if [[ "$SL_DRY_RUN" != 1 ]]; then
	sl_require_root
	if ((RELOAD)); then sl_require_cmd ifreload "ifupdown2, the Proxmox default"; fi
fi
if [[ ! -r "$INTERFACES" ]]; then
	if [[ "$SL_DRY_RUN" == 1 ]]; then
		sl_warn "$INTERFACES not found here (not a Proxmox host?): showing all stanzas"
	else
		sl_die "$INTERFACES not found"
	fi
elif ! has_iface "$SL_BR_LAN"; then
	sl_warn "$SL_BR_LAN is not defined in $INTERFACES; the VMs' LAN NIC needs it"
fi

missing=()
for br in "$SL_BR_GOV" "$SL_BR_EXAM" "$SL_BR_SBX"; do
	[[ "$br" =~ ^[a-z][a-z0-9_]{1,14}$ ]] || sl_die "bridge name '$br' must match [a-z][a-z0-9_]{1,14}"
	if has_iface "$br"; then
		sl_info "$br already defined in $INTERFACES: left as it is"
	else
		missing+=("$br")
	fi
done

if ((${#missing[@]} == 0)); then
	sl_info "all bridges exist; nothing to do"
	exit 0
fi

new="$(mktemp)"
trap 'rm -f -- "$new"' EXIT
if [[ -r "$INTERFACES" ]]; then cat -- "$INTERFACES" >"$new"; fi
for br in "${missing[@]}"; do
	stanza "$br" >>"$new"
done

if [[ "$SL_DRY_RUN" == 1 ]]; then
	sl_info "would append to $INTERFACES (run with --apply to do it):"
	for br in "${missing[@]}"; do stanza "$br"; done
	echo
	printf '%s\n' "ifreload -a"
	exit 0
fi

sl_confirm yes "This rewrites $INTERFACES (a backup is kept) and reloads the network. Keep a console open in case SSH drops."
sl_backup "$INTERFACES"
# Same directory, then rename: the file is never half-written.
tmp_target="$(dirname -- "$INTERFACES")/.interfaces.sl.$$"
install -m 0644 -- "$new" "$tmp_target"
mv -f -- "$tmp_target" "$INTERFACES"
sl_info "updated $INTERFACES"
if ((!RELOAD)); then
	sl_info "--no-reload: run ifreload -a yourself"
	exit 0
fi
if ! ifreload -a; then
	sl_warn "ifreload -a failed. Restore with: cp -a $SL_BACKUP_ROOT/$SL_RUN_TS$INTERFACES $INTERFACES && ifreload -a"
	exit 1
fi
for br in "${missing[@]}"; do
	if ip link show dev "$br" >/dev/null 2>&1; then
		sl_info "$br is up"
	else
		sl_warn "$br did not come up; check: ip link show $br"
	fi
done
