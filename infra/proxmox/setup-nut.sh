#!/usr/bin/env bash
# NUT on the Proxmox host: watch the UPS, shut everything down cleanly at 30%.
#
#   ./setup-nut.sh                  # show the plan and config (default)
#   ./setup-nut.sh --apply          # install nut, write /etc/nut/*, restart
#
# How the plan's UPS rules are met (docs/PLAN.md, section 2):
#  - 2 minutes on battery: the brain VM's own NUT client (monitor-only,
#    powervalue 0) starts a 120 s upssched timer and tells the trainer to
#    checkpoint and stop (infra/vm/files/sl-ups-event; gpu-steward acts on it
#    from M4b). The governor VM gets the same events for its alarms.
#  - 30% battery: the driver raises "low battery" at 30% (ignorelb +
#    override.battery.charge.low), upsmon on this host shuts the host down,
#    and Proxmox stops the VMs in reverse start order: brain (order 3) first,
#    then sandbox, governor last (order 1), each with its own timeout.
#  - When power returns the host boots (BIOS: power on after AC loss), the
#    VMs start governor first; gpu-steward starts in DAY mode with the signed
#    champion and never resumes training by itself.
set -euo pipefail

SL_KIT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/common.sh
. "$SL_KIT_DIR/lib/common.sh"
# shellcheck source=defaults.env
. "$SL_KIT_DIR/defaults.env"
sl_load_site_config

APPLY=0
UPS_NAME="ups"
DRIVER="usbhid-ups"
PORT="auto"
LOW_PCT=30
OVERRIDE_LB=1
OUT_DIR="${SL_HOST_SECRETS_DIR:-/root/selflearning-secrets}"

usage() {
	cat <<EOF
Usage: $(basename -- "$0") [--apply] [options]

  --apply          install nut and write the configuration (backups are kept)
  --yes            do not ask for confirmation
  --driver NAME    NUT driver (default: $DRIVER; run "nut-scanner -U" to see yours)
  --port PORT      driver port (default: $PORT)
  --name NAME      UPS name (default: $UPS_NAME)
  --low-pct N      battery percent that counts as low (default: $LOW_PCT)
  --ups-low-battery  trust the UPS's own low-battery signal instead of --low-pct
                     (use this if your UPS does not report battery.charge)
EOF
}

while (($#)); do
	case "$1" in
	--apply) APPLY=1 ;;
	--dry-run) APPLY=0 ;;
	--yes) SL_ASSUME_YES=1 ;;
	--driver | --port | --name | --low-pct)
		[[ -n "${2-}" ]] || sl_die "$1 needs a value"
		case "$1" in
		--driver) DRIVER="$2" ;;
		--port) PORT="$2" ;;
		--name) UPS_NAME="$2" ;;
		--low-pct)
			[[ "$2" =~ ^[1-9][0-9]?$ ]] || sl_die "--low-pct needs 1-99"
			LOW_PCT="$2"
			;;
		esac
		shift
		;;
	--ups-low-battery) OVERRIDE_LB=0 ;;
	-h | --help)
		usage
		exit 0
		;;
	*) sl_die "unknown option $1 (see --help)" ;;
	esac
	shift
done
((APPLY)) || SL_DRY_RUN=1
[[ "$UPS_NAME" =~ ^[a-zA-Z0-9_-]+$ ]] || sl_die "invalid UPS name"
[[ "$DRIVER" =~ ^[a-z0-9_-]+$ ]] || sl_die "invalid driver name"
[[ "$PORT" =~ ^[A-Za-z0-9_./:-]+$ ]] || sl_die "invalid port"
sl_require_root
sl_detect_lan

# Passwords: reuse existing ones so the VMs keep working after a re-run.
existing_pw() {
	[[ -r /etc/nut/upsd.users ]] || return 0
	awk -v u="[$1]" '$0 == u {f=1; next} /^\[/ {f=0} f && $1 == "password" {print $3; exit}' /etc/nut/upsd.users
}
new_pw() { python3 -I -c 'import secrets; print(secrets.token_urlsafe(24))'; }
if [[ "$SL_DRY_RUN" == 1 ]]; then
	PW_HOST="<generated>"
	PW_VM="<generated>"
else
	PW_HOST="$(existing_pw slhost)"
	PW_VM="$(existing_pw slmon)"
	[[ -n "$PW_HOST" ]] || PW_HOST="$(new_pw)"
	[[ -n "$PW_VM" ]] || PW_VM="$(new_pw)"
	sl_confirm yes "This installs NUT and configures the host to shut down at ${LOW_PCT}% battery."
fi

sl_run apt-get install -y nut-server nut-client
if sl_have nut-scanner && [[ "$SL_DRY_RUN" != 1 ]]; then
	sl_info "USB UPS scan (nut-scanner -U):"
	nut-scanner -U 2>/dev/null | sed 's/^/    /' || true
fi

sl_write_file /etc/nut/nut.conf 0640 <<'EOF'
# SelfLearning: this host runs the UPS driver and upsd; the VMs are clients.
MODE=netserver
EOF

{
	echo "# SelfLearning UPS (infra/proxmox/setup-nut.sh)"
	echo "[$UPS_NAME]"
	echo "	driver = $DRIVER"
	echo "	port = $PORT"
	echo '	desc = "SelfLearning host UPS"'
	if ((OVERRIDE_LB)); then
		echo "	# Low battery means ${LOW_PCT}% charge (not the UPS's own, often much later, signal)."
		echo "	ignorelb"
		echo "	override.battery.charge.low = $LOW_PCT"
	fi
} | sl_write_file /etc/nut/ups.conf 0640

sl_write_file /etc/nut/upsd.conf 0640 <<EOF
# SelfLearning: localhost for this host's upsmon, the LAN address for the
# brain and governor VMs (the host firewall lets only those two in).
LISTEN 127.0.0.1 $SL_PORT_NUT
LISTEN $SL_HOST_LAN_IP $SL_PORT_NUT
EOF

sl_write_file /etc/nut/upsd.users 0640 <<EOF
# SelfLearning NUT users. slhost: this host (shuts down). slmon: the VMs
# (monitor only; their MONITOR line uses power value 0).
[slhost]
	password = $PW_HOST
	upsmon primary
[slmon]
	password = $PW_VM
	upsmon secondary
EOF

sl_write_file /etc/nut/upsmon.conf 0640 <<EOF
# SelfLearning: shut the host down cleanly when the UPS reports low battery
# (${LOW_PCT}%). Proxmox then stops the VMs in reverse start order:
# brain first, sandbox, governor last.
MONITOR $UPS_NAME@localhost 1 slhost $PW_HOST primary
MINSUPPLIES 1
SHUTDOWNCMD "/sbin/shutdown -h +0"
POLLFREQ 5
POLLFREQALERT 5
HOSTSYNC 15
DEADTIME 15
FINALDELAY 5
POWERDOWNFLAG /etc/killpower
NOTIFYFLAG ONLINE SYSLOG+WALL
NOTIFYFLAG ONBATT SYSLOG+WALL
NOTIFYFLAG LOWBATT SYSLOG+WALL
NOTIFYFLAG FSD SYSLOG+WALL
NOTIFYFLAG COMMBAD SYSLOG+WALL
NOTIFYFLAG SHUTDOWN SYSLOG+WALL
EOF

if [[ "$SL_DRY_RUN" != 1 ]]; then
	chgrp nut /etc/nut/*.conf /etc/nut/upsd.users 2>/dev/null || true
	umask 077
	mkdir -p -- "$OUT_DIR"
	chmod 700 "$OUT_DIR"
	printf '%s\n' "$PW_VM" >"$OUT_DIR/nut-monitor.password"
	chmod 600 "$OUT_DIR/nut-monitor.password"
fi
sl_run systemctl restart nut-driver-enumerator.service
sl_run systemctl restart nut-server.service nut-monitor.service

if [[ "$SL_DRY_RUN" != 1 ]]; then
	sleep 3
	if upsc "$UPS_NAME@localhost" ups.status >/dev/null 2>&1; then
		sl_info "UPS answers: status $(upsc "$UPS_NAME@localhost" ups.status 2>/dev/null), charge $(upsc "$UPS_NAME@localhost" battery.charge 2>/dev/null || echo '?')%"
	else
		sl_warn "the UPS does not answer yet: check 'nut-scanner -U', the driver, and journalctl -u nut-server"
	fi
fi

cat <<EOF

VM side: give the brain and governor the monitor password (file $OUT_DIR/nut-monitor.password)
and run their bootstrap with:  --nut-server $SL_HOST_LAN_IP --nut-password-file <copied file>
Drill (M0 "done when"): pull the UPS plug, watch 'upsc $UPS_NAME@localhost' and the brain's
/srv/selflearning/run/ups/state after 2 minutes; plug back in before ${LOW_PCT}% unless you test
the full shutdown (then the host and VMs power off in order and come back when power returns).
BIOS: set "restore on AC power loss" to "power on" so the box starts by itself.
EOF
