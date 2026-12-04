#!/usr/bin/env bash
# Render and install SelfLearning's Proxmox firewall (firewall/*.fw.in).
#
#   ./setup-firewall.sh                 # show the rendered files (default)
#   ./setup-firewall.sh --apply         # install with a safety net, see below
#   ./setup-firewall.sh --confirm       # keep it (cancels the automatic rollback)
#   ./setup-firewall.sh --rollback      # put back the files from before the last --apply
#
# --apply writes the host and VM files (on a first install with the
# datacenter firewall still disabled), checks them with "pve-firewall
# compile", and only then turns the firewall on. Every replaced file is backed
# up first, and a timer restores the previous state after --rollback-after
# seconds (default 300) unless you run --confirm once a NEW SSH session and
# the web UI show that you can still get in. The timer is a real, enabled
# systemd unit (sl-fw-rollback.timer): if the host reboots before --confirm,
# the rollback runs --rollback-after seconds after the boot (a power cycle
# is the way out when you are locked out without a console).
# /var/lib/selflearning/firewall/state records
# pending, confirmed, rolled-back or aborted, so --confirm tells you if the
# rollback already ran.
#
# Before running it: bootstrap the VMs (they need the internet once), give the
# brain and governor fixed LAN addresses (SL_BRAIN_LAN / SL_GOVERNOR_LAN in
# /etc/selflearning/proxmox.env, or DHCP reservations plus --brain-lan-ip and
# --governor-lan-ip), and keep a console (keyboard and screen) at hand.
set -euo pipefail

SL_KIT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/common.sh
. "$SL_KIT_DIR/lib/common.sh"
# shellcheck source=defaults.env
. "$SL_KIT_DIR/defaults.env"
sl_load_site_config

PVE_ETC="${SL_PVE_ETC:-/etc/pve}"
FW_DIR="${SL_PVE_FW_DIR:-$PVE_ETC/firewall}"
# pending | confirmed | rolled-back | aborted, the run timestamp and when.
FW_STATE_DIR="${SL_FW_APPLY_STATE_DIR:-/var/lib/selflearning/firewall}"
FW_STATE="$FW_STATE_DIR/state"
UNIT_DIR="${SL_FW_UNIT_DIR:-/etc/systemd/system}"
SL_FW_BIN="${SL_FW_INSTALLED:-/usr/local/sbin/sl-fw}"
RB_UNIT=sl-fw-rollback
ACTION=show
ROLLBACK_AFTER=300
BRAIN_LAN_IP=""
GOVERNOR_LAN_IP=""
OUT_DIR=""

usage() {
	cat <<EOF
Usage: $(basename -- "$0") [--apply|--confirm|--rollback] [options]

  (default)              render and show the files; change nothing
  --apply                install (staged enable + automatic rollback timer)
  --confirm              keep the new firewall: cancel the rollback timer (fails, and
                         says so, if the rollback already ran)
  --rollback             restore the files from before the last --apply now
  --yes                  do not ask for confirmation in --apply
  --rollback-after SEC   seconds before the automatic rollback (default: $ROLLBACK_AFTER)
  --brain-lan-ip IP      brain LAN address if SL_BRAIN_LAN is dhcp (DHCP reservation)
  --governor-lan-ip IP   governor LAN address if SL_GOVERNOR_LAN is dhcp
  --out DIR              only write the rendered files to DIR (for review or tests)
EOF
}

while (($#)); do
	case "$1" in
	--apply) ACTION=apply ;;
	--confirm) ACTION=confirm ;;
	--rollback) ACTION=rollback ;;
	--dry-run) ACTION=show ;;
	--yes) SL_ASSUME_YES=1 ;;
	--rollback-after)
		if ! [[ "${2-}" =~ ^[0-9]+$ ]] || ((10#$2 < 60)); then
			sl_die "--rollback-after needs seconds (at least 60)"
		fi
		ROLLBACK_AFTER="$2"
		shift
		;;
	--brain-lan-ip)
		sl_is_ipv4 "${2-}" || sl_die "--brain-lan-ip needs an IPv4 address"
		BRAIN_LAN_IP="$2"
		shift
		;;
	--governor-lan-ip)
		sl_is_ipv4 "${2-}" || sl_die "--governor-lan-ip needs an IPv4 address"
		GOVERNOR_LAN_IP="$2"
		shift
		;;
	--out)
		[[ -n "${2-}" ]] || sl_die "--out needs a directory"
		OUT_DIR="$2"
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

# --- state of the last --apply, and the rollback timer --------------------------------
ST_WORD="" ST_RUN="" ST_WHEN=""
read_state() {
	ST_WORD="" ST_RUN="" ST_WHEN=""
	if [[ -r "$FW_STATE" ]]; then
		read -r ST_WORD ST_RUN ST_WHEN <"$FW_STATE" || true
	fi
}
write_state() { # write_state WORD RUN_TS
	mkdir -p -- "$FW_STATE_DIR"
	printf '%s %s %s\n' "$1" "$2" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >"$FW_STATE"
}
firewall_on() {
	[[ -r "$FW_DIR/cluster.fw" ]] && grep -qE '^enable:[[:space:]]*1' "$FW_DIR/cluster.fw"
}
on_off() { if firewall_on; then echo ON; else echo OFF; fi; }
# Stop and remove the rollback timer and service (no error if they do not exist).
disarm_rollback() {
	systemctl disable --now "$RB_UNIT.timer" >/dev/null 2>&1 || true
	rm -f -- "$UNIT_DIR/$RB_UNIT.timer" "$UNIT_DIR/$RB_UNIT.service"
	systemctl daemon-reload >/dev/null 2>&1 || true
}

# Wait while the rollback service runs (a oneshot is "activating" while it runs).
wait_for_rollback_run() {
	local st n=0
	while st="$(systemctl show -p ActiveState --value "$RB_UNIT.service" 2>/dev/null)" &&
		[[ "$st" == activating || "$st" == deactivating ]] && ((n < 900)); do
		((n > 0)) || sl_info "the rollback is running right now; waiting for it to finish"
		n=$((n + 1))
		sleep 1
	done
}

case "$ACTION" in
confirm)
	sl_require_root
	# Stop the timer first, so it cannot start the rollback while we decide, and wait
	# for a rollback that is already running; then the state file tells the truth.
	read_state
	if [[ "$ST_WORD" == pending ]]; then systemctl stop "$RB_UNIT.timer" >/dev/null 2>&1 || true; fi
	wait_for_rollback_run
	read_state
	case "$ST_WORD" in
	pending)
		disarm_rollback
		write_state confirmed "$ST_RUN"
		if firewall_on; then
			sl_info "rollback cancelled: the firewall of run $ST_RUN stays ON"
			exit 0
		fi
		sl_die "rollback cancelled, but $FW_DIR/cluster.fw does not say 'enable: 1': the datacenter firewall is OFF. Run --apply again."
		;;
	rolled-back)
		sl_die "too late: the rollback already ran at $ST_WHEN (its timer, or --rollback). The firewall is back to its state before run $ST_RUN (datacenter firewall now $(on_off); OFF after a first install). Run --apply again and --confirm within $((ROLLBACK_AFTER / 60)) minutes."
		;;
	aborted)
		sl_die "the last --apply (run $ST_RUN) stopped at the compile check at $ST_WHEN and changed nothing (datacenter firewall $(on_off)). Fix the problem it printed and run --apply again."
		;;
	confirmed)
		sl_info "nothing pending: run $ST_RUN was confirmed at $ST_WHEN; the datacenter firewall is $(on_off)"
		firewall_on || exit 1
		exit 0
		;;
	*)
		sl_die "no --apply on record (nothing to confirm); the datacenter firewall is $(on_off). Install it with --apply."
		;;
	esac
	;;
rollback)
	sl_require_root
	sl_require_pve
	if [[ -e "$SL_BACKUP_ROOT/sl-fw-rollback-latest.sh" ]]; then
		# The script restores the files, records rolled-back and removes the timer.
		/bin/sh "$SL_BACKUP_ROOT/sl-fw-rollback-latest.sh"
		sl_info "restored the firewall files from before the last --apply (datacenter firewall now $(on_off))"
	else
		disarm_rollback
		pvesh set /cluster/firewall/options --enable 0
		read_state
		write_state rolled-back "${ST_RUN:-none}"
		sl_info "datacenter firewall switched OFF (VM and host rules no longer apply)"
	fi
	exit 0
	;;
esac
if [[ "$ACTION" != apply ]]; then SL_DRY_RUN=1; fi

# --- values ----------------------------------------------------------------------
lan_ip_of() { # "192.168.1.51/24" -> 192.168.1.51; "dhcp" -> ""
	[[ "$1" == dhcp ]] && return 0
	printf '%s\n' "${1%/*}"
}
sl_detect_lan
[[ -n "$BRAIN_LAN_IP" ]] || BRAIN_LAN_IP="$(lan_ip_of "$SL_BRAIN_LAN")"
[[ -n "$GOVERNOR_LAN_IP" ]] || GOVERNOR_LAN_IP="$(lan_ip_of "$SL_GOVERNOR_LAN")"
for pair in "brain:BRAIN_LAN_IP:SL_BRAIN_LAN:192.0.2.51" "governor:GOVERNOR_LAN_IP:SL_GOVERNOR_LAN:192.0.2.52"; do
	IFS=: read -r who var setting placeholder <<<"$pair"
	if [[ -z "${!var}" ]]; then
		if [[ "$SL_DRY_RUN" == 1 && -z "$OUT_DIR" ]]; then
			sl_warn "the $who LAN address is not fixed ($setting=dhcp): showing $placeholder"
			printf -v "$var" '%s' "$placeholder"
		else
			sl_die "the $who needs a fixed LAN address for these rules: set $setting in $SL_SITE_ENV or pass --$who-lan-ip"
		fi
	fi
done
# The SL_* and IPSET_* names below are read indirectly by render() (${!var}).
# shellcheck disable=SC2034
SL_BRAIN_LAN_IP="$BRAIN_LAN_IP"
# shellcheck disable=SC2034
SL_GOVERNOR_LAN_IP="$GOVERNOR_LAN_IP"

for v in SL_HOST_LAN_IP SL_LAN_DNS SL_BRAIN_LAN_IP SL_GOVERNOR_LAN_IP SL_BRAIN_GOV_IP SL_GOVERNOR_GOV_IP \
	SL_BRAIN_EXAM_IP SL_GOVERNOR_EXAM_IP SL_BRAIN_SBX_IP SL_GOVERNOR_SBX_IP SL_SANDBOX_SBX_IP; do
	sl_is_ipv4 "${!v}" || sl_die "$v='${!v}' is not an IPv4 address"
done
for v in SL_LAN_CIDR SL_ADMIN_CIDR; do
	sl_is_cidr4 "${!v}" || sl_is_ipv4 "${!v}" || sl_die "$v='${!v}' is not an IPv4 address or CIDR"
done
for v in SL_PORT_BROKER SL_PORT_LLM_PROBE SL_PORT_PG SL_PORT_NATS_LEAF SL_PORTS_SCRAPE SL_PORT_NTFY \
	SL_PORT_ARTIFACTS SL_PORT_APPROVAL SL_PORTS_EXAM SL_PORTS_FACE SL_PORT_NUT SL_TAILSCALE_PORT; do
	[[ "${!v}" =~ ^[0-9]{1,5}(:[0-9]{1,5})?(,[0-9]{1,5}(:[0-9]{1,5})?)*$ ]] || sl_die "$v='${!v}' is not a port list"
done
for v in SL_BRAIN_VMID SL_GOVERNOR_VMID SL_SANDBOX_VMID; do
	[[ "${!v}" =~ ^[1-9][0-9]{2,8}$ ]] || sl_die "$v='${!v}' is not a VM id"
done

# Keep addresses that sl-fw sync already put into the two managed IP sets.
existing_ipset() {
	local name="$1"
	[[ -r "$FW_DIR/cluster.fw" ]] || return 0
	awk -v want="$name" '
		/^\[/ { inset = (tolower($0) ~ "^\\[ipset[ \t]+" want "\\]") ; next }
		inset && $0 !~ /^[ \t]*(#|$)/ { print }
	' "$FW_DIR/cluster.fw"
}
# shellcheck disable=SC2034
IPSET_SL_TAILSCALE="$(existing_ipset sl_tailscale)"
# shellcheck disable=SC2034
IPSET_SL_NTFY_RELAY="$(existing_ipset sl_ntfy_relay)"
FW_ENABLE=1

RENDER_VARS=(FW_ENABLE SL_LAN_CIDR SL_ADMIN_CIDR SL_LAN_DNS SL_HOST_LAN_IP SL_BRAIN_LAN_IP SL_GOVERNOR_LAN_IP
	SL_BRAIN_GOV_IP SL_GOVERNOR_GOV_IP SL_BRAIN_EXAM_IP SL_GOVERNOR_EXAM_IP SL_BRAIN_SBX_IP SL_GOVERNOR_SBX_IP
	SL_SANDBOX_SBX_IP SL_PORT_BROKER SL_PORT_LLM_PROBE SL_PORT_PG SL_PORT_NATS_LEAF SL_PORTS_SCRAPE SL_PORT_NTFY
	SL_PORT_ARTIFACTS SL_PORT_APPROVAL SL_PORTS_EXAM SL_PORTS_FACE SL_PORT_NUT SL_TAILSCALE_PORT
	SL_BRAIN_VMID SL_GOVERNOR_VMID SL_SANDBOX_VMID IPSET_SL_TAILSCALE IPSET_SL_NTFY_RELAY)

render() {
	local tpl="$1" text var
	text="$(<"$tpl")"
	for var in "${RENDER_VARS[@]}"; do
		text="${text//@"$var"@/${!var}}"
	done
	if grep -qE '@[A-Z][A-Z0-9_]*@' <<<"$text"; then
		sl_die "unfilled placeholder in $tpl: $(grep -oE '@[A-Z][A-Z0-9_]*@' <<<"$text" | sort -u | tr '\n' ' ')"
	fi
	printf '%s\n' "$text"
}

NODE="$(sl_node)"
declare -A TARGET=(
	[cluster]="$FW_DIR/cluster.fw"
	[host]="$PVE_ETC/nodes/$NODE/host.fw"
	[brain]="$FW_DIR/$SL_BRAIN_VMID.fw"
	[governor]="$FW_DIR/$SL_GOVERNOR_VMID.fw"
	[sandbox]="$FW_DIR/$SL_SANDBOX_VMID.fw"
)
ORDER=(cluster host brain governor sandbox)

if [[ -n "$OUT_DIR" ]]; then
	mkdir -p -- "$OUT_DIR"
	for f in "${ORDER[@]}"; do
		render "$SL_KIT_DIR/firewall/$f.fw.in" >"$OUT_DIR/$(basename -- "${TARGET[$f]}")"
	done
	sl_info "rendered into $OUT_DIR: $(cd "$OUT_DIR" && echo ./*.fw)"
	exit 0
fi

if [[ "$SL_DRY_RUN" == 1 ]]; then
	for f in "${ORDER[@]}"; do
		render "$SL_KIT_DIR/firewall/$f.fw.in" | sl_write_file "${TARGET[$f]}" 0640
	done
	sl_info "dry run: nothing changed. Install with --apply."
	exit 0
fi

# --- apply -------------------------------------------------------------------------
sl_require_root
sl_require_pve
read_state
if [[ "$ST_WORD" == pending ]]; then
	sl_die "the last --apply (run $ST_RUN, $ST_WHEN) is not confirmed yet: run --confirm (keep it) or --rollback (undo it) first"
fi
for f in "${ORDER[@]}"; do
	t="${TARGET[$f]}"
	# Proxmox rewrites these files when rules are toggled (header comments go,
	# rule comments stay), so look for our names rather than the header.
	if [[ -s "$t" ]] && ! grep -qE 'SelfLearning|sl:window|sl_tailscale|sl_brain|sl_governor' "$t"; then
		sl_warn "$t was not written by SelfLearning; it will be replaced (backup kept)"
	fi
done
sl_info "local_network as Proxmox sees it (your own access to the web UI and SSH stays allowed from here):"
pve-firewall localnet 2>/dev/null | sed 's/^/    /' || true
sl_confirm yes "This installs the Proxmox firewall for the host and the three VMs. Keep a second SSH session or a console open."

# 1. back up every file this run may replace, before anything changes
was_on=0
if firewall_on; then was_on=1; fi
declare -A EXISTED=()
for f in "${ORDER[@]}"; do
	if [[ -e "${TARGET[$f]}" ]]; then
		EXISTED[$f]=1
		sl_backup "${TARGET[$f]}"
	fi
done

# 2. a rollback script that puts back exactly what was there before this run,
# records it for --confirm and removes its own timer. It retries for 5 minutes
# if /etc/pve is not writable yet (right after a boot).
rb="$SL_BACKUP_ROOT/$SL_RUN_TS/sl-fw-rollback.sh"
mkdir -p -- "$(dirname -- "$rb")"
{
	echo "#!/bin/sh"
	echo "# SelfLearning: undo setup-firewall.sh run $SL_RUN_TS: put back the files from before it."
	echo "# Run by $RB_UNIT.timer unless 'setup-firewall.sh --confirm' cancels it; or by hand: sh $rb"
	echo "restore() {"
	echo "	rc=0"
	for f in "${ORDER[@]}"; do
		t="${TARGET[$f]}"
		if [[ -n "${EXISTED[$f]-}" ]]; then
			printf "\tcat '%s' > '%s' || rc=1\n" "$SL_BACKUP_ROOT/$SL_RUN_TS$t" "$t"
		else
			printf "\trm -f '%s' || rc=1\n" "$t"
		fi
	done
	echo "	return \$rc"
	echo "}"
	cat <<EOF
n=0
until restore; do
	n=\$((n + 1))
	if [ "\$n" -ge 10 ]; then
		logger -t sl-fw 'firewall rollback of run $SL_RUN_TS FAILED (is /etc/pve mounted?)'
		echo 'SelfLearning firewall: rollback FAILED; at a console: pve-firewall stop' >&2
		exit 1
	fi
	sleep 30
done
logger -t sl-fw 'firewall rolled back to the state before run $SL_RUN_TS'
mkdir -p '$FW_STATE_DIR'
echo "rolled-back $SL_RUN_TS \$(date -u +%Y-%m-%dT%H:%M:%SZ)" > '$FW_STATE'
systemctl disable --now $RB_UNIT.timer >/dev/null 2>&1 || true
rm -f '$UNIT_DIR/$RB_UNIT.timer' '$UNIT_DIR/$RB_UNIT.service'
systemctl daemon-reload >/dev/null 2>&1 || true
echo 'SelfLearning firewall: back to the state before run $SL_RUN_TS'
EOF
} >"$rb"
chmod 700 "$rb"
ln -sfn "$rb" "$SL_BACKUP_ROOT/sl-fw-rollback-latest.sh"

# 3. arm the rollback before anything changes. A real (not transient) timer,
# enabled, so it is armed again at boot: OnActiveSec counts from the timer's
# start, which after a reboot is the boot. (Not OnBootSec: a timer started
# after its OnBootSec= time fires at once, systemd.timer(5).)
sl_write_file "$UNIT_DIR/$RB_UNIT.service" 0644 <<EOF
[Unit]
Description=SelfLearning: roll the Proxmox firewall back to before setup-firewall.sh run $SL_RUN_TS
Wants=pve-cluster.service
After=pve-cluster.service

[Service]
Type=oneshot
ExecStart=/bin/sh $rb
TimeoutStartSec=15min
EOF
sl_write_file "$UNIT_DIR/$RB_UNIT.timer" 0644 <<EOF
[Unit]
Description=SelfLearning: firewall rollback unless setup-firewall.sh --confirm (run $SL_RUN_TS)

[Timer]
OnActiveSec=${ROLLBACK_AFTER}s
AccuracySec=1s

[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload
systemctl enable "$RB_UNIT.timer"
systemctl restart "$RB_UNIT.timer"
write_state pending "$SL_RUN_TS"

# 4. write everything; on a first install the datacenter firewall stays off
FW_ENABLE=$was_on
for f in "${ORDER[@]}"; do
	render "$SL_KIT_DIR/firewall/$f.fw.in" | sl_write_file "${TARGET[$f]}" 0640
done

# 5. compile check: a warning about a rule means that rule would be silently dropped
check="$(pve-firewall compile 2>&1 >/dev/null || true)"
if grep -qiE '\(line [0-9]+\)|warn|error|unable|invalid|no such' <<<"$check"; then
	printf '%s\n' "$check" >&2
	sl_warn "pve-firewall reported problems; restoring the previous files"
	/bin/sh "$rb" || true
	disarm_rollback
	write_state aborted "$SL_RUN_TS"
	sl_die "nothing changed in the end; fix the template or settings and run again"
fi

# 6. switch on (first install). Written directly: a second sl_write_file
# would replace the backup of the original file with the interim version.
if ((!was_on)); then
	# shellcheck disable=SC2034
	FW_ENABLE=1
	render "$SL_KIT_DIR/firewall/cluster.fw.in" >"${TARGET[cluster]}"
	sl_info "datacenter firewall switched on"
fi

# 7. sl-fw and its units (windows close on time, also across a reboot), and the
# hourly refresh of the Tailscale / ntfy.sh address sets
if [[ ! -x "$SL_FW_BIN" ]] || ! cmp -s "$SL_KIT_DIR/sl-fw" "$SL_FW_BIN"; then
	install -D -m 0755 "$SL_KIT_DIR/sl-fw" "$SL_FW_BIN"
fi
"$SL_FW_BIN" install-units || sl_warn "sl-fw install-units failed: update windows would not close after a reboot (run it again)"
sl_write_file "$UNIT_DIR/sl-fw-sync.service" 0644 <<EOF
[Unit]
Description=SelfLearning: refresh Tailscale and ntfy.sh addresses in the Proxmox firewall
After=network-online.target pve-cluster.service
Wants=network-online.target

[Service]
Type=oneshot
ExecStart=$SL_FW_BIN sync
EOF
sl_write_file "$UNIT_DIR/sl-fw-sync.timer" 0644 <<'EOF'
[Unit]
Description=SelfLearning: hourly refresh of the firewall address sets

[Timer]
OnBootSec=2min
OnUnitActiveSec=1h
RandomizedDelaySec=5min

[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload
systemctl enable --now sl-fw-sync.timer
"$SL_FW_BIN" sync || sl_warn "sl-fw sync failed; Tailscale may not connect until it succeeds (systemctl status sl-fw-sync)"

cat <<EOF

The firewall is ON. In $ROLLBACK_AFTER s the previous state comes back unless you confirm.
  1. Open a NEW SSH session to this host and reload the web UI (https://$SL_HOST_LAN_IP:8006).
  2. If both work:   $SL_KIT_DIR/setup-firewall.sh --confirm
  3. If not, wait, or roll back now:   sh $rb
Locked out with no console? Wait $((ROLLBACK_AFTER / 60)) minutes, or power-cycle the PC: until you confirm,
the rollback also runs $((ROLLBACK_AFTER / 60)) minutes after every boot (sl-fw-rollback.timer is enabled).
At a console: sh $SL_BACKUP_ROOT/sl-fw-rollback-latest.sh   (or "pve-firewall stop", which drops every
Proxmox firewall rule until the service starts again).
Check the rules: pve-firewall status; iptables-save | less; Datacenter > Firewall in the web UI.
EOF
