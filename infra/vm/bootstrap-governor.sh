#!/usr/bin/env bash
# Bootstrap the governor VM (Debian 13, no GPU).
#
#   sudo ./bootstrap-governor.sh --dry-run
#   sudo ./bootstrap-governor.sh --ntp-server 192.168.1.10 [--with-tailscale]
#
# Runs while the governor may reach the internet (before setup-firewall.sh, or
# in an update window: sl-fw window open governor). Safe to re-run.
#  1. updates, qemu-guest-agent
#  2. chrony (Proxmox host preferred; public pools kept: the governor's
#     firewall allows NTP)
#  3. Docker Engine 29.x and Compose v5 from Docker's apt repository
#  4. minisign (signatures), age (encrypted exam items), python3
#  5. a dedicated 'signer' system user whose home (/var/lib/sl-signer, 0700)
#     will hold the minisign key (M4a); no other account can read it
#  6. directories: /srv/selflearning/{data,run,exam,audit,artifacts},
#     /etc/selflearning/secrets (0700)
#  7. optional: NUT client (UPS events for alarms), Tailscale
#  8. self-check with PASS/FAIL lines
set -euo pipefail

SL_VM_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/common.sh
. "$SL_VM_DIR/lib/common.sh"

SRV=/srv/selflearning
ETC=/etc/selflearning
SIGNER_USER=signer
SIGNER_HOME=/var/lib/sl-signer
NTP_SERVER=""
NUT_SERVER=""
NUT_PWFILE=""
WITH_TAILSCALE=0
TS_AUTHKEY_FILE=""
SKIP_UPGRADE=0
CHECK_ONLY=0

usage() {
	cat <<EOF
Usage: sudo $(basename -- "$0") [options]

  --ntp-server IP           the Proxmox host's LAN address (preferred time source)
  --nut-server IP --nut-password-file FILE   UPS events from NUT on the host
  --with-tailscale [--tailscale-authkey-file FILE]
  --runc-min VERSION        minimum runc (default: $RUNC_MIN, from the plan)
  --skip-upgrade            no apt full-upgrade
  --check-only              only run the self-check
  --dry-run                 print what would be done
EOF
}

while (($#)); do
	case "$1" in
	--ntp-server | --nut-server | --nut-password-file | --tailscale-authkey-file | --runc-min)
		[[ -n "${2-}" ]] || sl_die "$1 needs a value"
		case "$1" in
		--ntp-server) NTP_SERVER="$2" ;;
		--nut-server) NUT_SERVER="$2" ;;
		--nut-password-file) NUT_PWFILE="$2" ;;
		--tailscale-authkey-file) TS_AUTHKEY_FILE="$2" ;;
		--runc-min) RUNC_MIN="$2" ;;
		esac
		shift
		;;
	--with-tailscale) WITH_TAILSCALE=1 ;;
	--skip-upgrade) SKIP_UPGRADE=1 ;;
	--check-only) CHECK_ONLY=1 ;;
	--dry-run) SL_DRY_RUN=1 ;;
	-h | --help)
		usage
		exit 0
		;;
	*) sl_die "unknown option $1 (see --help)" ;;
	esac
	shift
done
[[ -z "$NUT_SERVER" || -n "$NUT_PWFILE" ]] || sl_die "--nut-server needs --nut-password-file"
sl_require_root
osinfo="$(sl_os_id) $(sl_os_field VERSION_ID)"
[[ "$osinfo" == "debian 13" ]] || sl_warn "this script targets Debian 13 (found: $osinfo)"

phase_base() {
	if ((SKIP_UPGRADE)); then sl_run apt-get update; else sl_apt_update_upgrade; fi
	sl_apt_install ca-certificates curl gnupg qemu-guest-agent python3 python3-venv git \
		minisign age openssl
	sl_run systemctl enable --now qemu-guest-agent
}

phase_signer() {
	if [[ "$SL_DRY_RUN" == 1 ]] || ! id "$SIGNER_USER" >/dev/null 2>&1; then
		sl_run useradd --system --home-dir "$SIGNER_HOME" --create-home --shell /usr/sbin/nologin \
			--comment "SelfLearning signer (holds the minisign key)" "$SIGNER_USER"
	fi
	sl_run install -d -m 0700 -o "$SIGNER_USER" -g "$SIGNER_USER" "$SIGNER_HOME"
	sl_run install -d -m 0700 -o "$SIGNER_USER" -g "$SIGNER_USER" "$SIGNER_HOME/keys"
}

phase_dirs() {
	local d
	sl_run install -d -m 0755 "$SRV"
	for d in data run artifacts; do sl_run install -d -m 0755 "$SRV/$d"; done
	# exam items (age-encrypted) and the AUDIT mirror: root only
	for d in exam audit; do sl_run install -d -m 0700 "$SRV/$d"; done
	sl_run install -d -m 0755 "$ETC"
	sl_run install -d -m 0700 "$ETC/secrets"
	sl_write_file "$ETC/secrets/README" 0600 <<'EOF'
Secrets of the governor VM (never commit them).
  proxmox-api.env   the scoped Proxmox API token (infra/proxmox/setup-governor-token.sh)
  nut-monitor.password  NUT monitor password, if the UPS is used
The minisign signing key lives in /var/lib/sl-signer/keys, readable only by
the 'signer' user (created in M4a).
EOF
}

self_check() {
	local m
	sl_check_docker
	if m="$(minisign -v 2>&1 | head -n1)" && [[ -n "$m" ]]; then sl_pass "minisign: $m"; else sl_fail "minisign missing"; fi
	if m="$(age --version 2>/dev/null)" && [[ -n "$m" ]]; then sl_pass "age $m"; else sl_fail "age missing"; fi
	if m="$(python3 --version 2>&1)"; then sl_pass "$m"; else sl_fail "python3 missing"; fi
	if id "$SIGNER_USER" >/dev/null 2>&1 && [[ "$(stat -c '%U %a' "$SIGNER_HOME" 2>/dev/null)" == "$SIGNER_USER 700" ]]; then
		sl_pass "signer user with private home $SIGNER_HOME (0700)"
	else
		sl_fail "signer user / $SIGNER_HOME (0700, owned by $SIGNER_USER)"
	fi
	if [[ "$(stat -c %a "$ETC/secrets" 2>/dev/null)" == 700 ]]; then sl_pass "$ETC/secrets is 0700"; else sl_fail "$ETC/secrets (want 0700)"; fi
	sl_check "directories under $SRV" test -d "$SRV/exam" -a -d "$SRV/audit" -a -d "$SRV/artifacts" -a -d "$SRV/run"
	sl_check_chrony
	if sl_have tailscale; then
		if tailscale status >/dev/null 2>&1; then sl_pass "Tailscale connected"; else sl_skip "Tailscale installed, not logged in (sudo tailscale up ...)"; fi
	fi
	if [[ -n "$NUT_SERVER" ]]; then
		sl_check "NUT: ups@$NUT_SERVER answers" upsc "ups@$NUT_SERVER" ups.status
	fi
}

if ((!CHECK_ONLY)); then
	phase_base
	sl_setup_chrony "$NTP_SERVER" 1
	sl_install_docker
	sl_docker_daemon_json
	sl_run systemctl restart docker
	phase_signer
	phase_dirs
	if [[ -n "$NUT_SERVER" ]]; then sl_setup_nut_client "$NUT_SERVER" "$NUT_PWFILE"; fi
	if ((WITH_TAILSCALE)); then sl_setup_tailscale sl-governor "$TS_AUTHKEY_FILE"; fi
fi
if [[ "$SL_DRY_RUN" == 1 ]]; then
	sl_info "dry run: nothing changed"
	exit 0
fi
self_check
sl_report
