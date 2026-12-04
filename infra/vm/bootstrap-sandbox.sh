#!/usr/bin/env bash
# Bootstrap the sandbox VM (Debian 13, no GPU, no internet).
#
#   on the host:      sl-fw window open sandbox          (plugs in the uplink)
#   in the sandbox:   sudo ./bootstrap-sandbox.sh [--dry-run]
#   on the host:      sl-fw window close sandbox
#
# Reach the sandbox through the governor: ssh -J sl@<governor> sl@10.66.3.30
#  1. brings up the update uplink (DHCP on net1) for the duration of the run
#  2. updates, qemu-guest-agent, nftables
#  3. Docker Engine 29.x and Compose v5 from Docker's apt repository
#  4. gVisor runsc from the gVisor apt repository, registered as the Docker
#     runtime "runsc" with the systrap platform (no nested virtualization)
#  5. a test: a container under runsc with --network=none must run inside
#     gVisor and must have no network
#  6. the nftables egress filter (table inet sl_egress, sl-egress.service) and
#     sl-uplink for later update windows
#  7. takes the uplink down again and proves egress is blocked
#  8. self-check with PASS/FAIL lines
# No chrony here: the sandbox has no time source by design; the KVM clock
# keeps it close enough for timeouts.
set -euo pipefail

SL_VM_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/common.sh
. "$SL_VM_DIR/lib/common.sh"

ETC=/etc/selflearning
SRV=/srv/selflearning
GVISOR_KEY_FPR="6F1DF85E3A71C24918E727D56FC6D554E32BD943"
# busybox 1.37.0, index digest from Docker Hub, used only for the runsc test.
TEST_IMAGE="busybox:1.37.0@sha256:a7dbc319b1438115a207e11930dc4bb3e643dcb3ec0bdd694bb36cd8fad289ec"
SANDBOX_IP="${SANDBOX_IP:-10.66.3.30}"
# Any other host on sandbox-vlan; used only to prove the egress filter answers
# a new outgoing connection with "operation not permitted".
PROBE_IP="${PROBE_IP:-10.66.3.20}"
SKIP_UPGRADE=0
CHECK_ONLY=0
RUNSC_TEST=""

usage() {
	cat <<EOF
Usage: sudo $(basename -- "$0") [options]

  --sandbox-ip IP     the sandbox-vlan address (default: $SANDBOX_IP); the other NIC is the uplink
  --probe-ip IP       a neighbour on sandbox-vlan for the egress test (default: $PROBE_IP, the governor)
  --test-image REF    image for the gVisor test (default: pinned busybox)
  --runc-min VERSION  minimum runc (default: $RUNC_MIN, from the plan)
  --skip-upgrade      no apt full-upgrade
  --check-only        only run the self-check
  --dry-run           print what would be done
EOF
}

while (($#)); do
	case "$1" in
	--sandbox-ip | --probe-ip | --test-image | --runc-min)
		[[ -n "${2-}" ]] || sl_die "$1 needs a value"
		case "$1" in
		--sandbox-ip) SANDBOX_IP="$2" ;;
		--probe-ip) PROBE_IP="$2" ;;
		--test-image) TEST_IMAGE="$2" ;;
		--runc-min) RUNC_MIN="$2" ;;
		esac
		shift
		;;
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
sl_require_root
osinfo="$(sl_os_id) $(sl_os_field VERSION_ID)"
[[ "$osinfo" == "debian 13" ]] || sl_warn "this script targets Debian 13 (found: $osinfo)"

# --- NICs: the one holding SANDBOX_IP is sandbox-vlan; the other is the uplink ----------
SBX_IFACE="$(ip -4 -o addr show 2>/dev/null | awk -v ip="$SANDBOX_IP" '{split($4, a, "/")} a[1] == ip {print $2; exit}' || true)"
UPLINK_IFACE=""
UPLINK_MAC=""
for dev in /sys/class/net/*; do
	name="$(basename -- "$dev")"
	[[ -e "$dev/device" && "$name" != "$SBX_IFACE" ]] || continue
	UPLINK_IFACE="$name"
	UPLINK_MAC="$(cat "$dev/address")"
	break
done
if [[ -z "$SBX_IFACE" ]]; then
	if [[ "$SL_DRY_RUN" == 1 ]]; then sl_warn "no NIC with $SANDBOX_IP here"; else sl_die "no NIC holds $SANDBOX_IP (pass --sandbox-ip)"; fi
fi
if [[ -z "$UPLINK_IFACE" && "$SL_DRY_RUN" != 1 && "$CHECK_ONLY" != 1 ]]; then
	sl_die "no second NIC: the sandbox was created without the update uplink (--no-uplink); install packages by hand"
fi

uplink_up() {
	sl_write_file "$ETC/uplink.conf" 0644 <<EOF
# SelfLearning: the sandbox's update uplink (net1), found by bootstrap-sandbox.sh
UPLINK_MAC="$UPLINK_MAC"
EOF
	sl_run install -m 0755 "$SL_VM_DIR/files/sl-uplink" /usr/local/sbin/sl-uplink
	if [[ "$SL_DRY_RUN" != 1 ]] && ip -4 route show default 2>/dev/null | grep -q .; then
		sl_info "a default route exists already; using it"
		return 0
	fi
	sl_run /usr/local/sbin/sl-uplink up
}

phase_base() {
	if ((SKIP_UPGRADE)); then sl_run apt-get update; else sl_apt_update_upgrade; fi
	sl_apt_install ca-certificates curl gnupg qemu-guest-agent nftables iproute2 python3
	sl_run systemctl enable --now qemu-guest-agent
}

phase_gvisor() {
	sl_add_key https://gvisor.dev/archive.key /usr/share/keyrings/gvisor-archive-keyring.gpg "$GVISOR_KEY_FPR"
	sl_write_file /etc/apt/sources.list.d/gvisor.list 0644 <<'EOF'
deb [arch=amd64 signed-by=/usr/share/keyrings/gvisor-archive-keyring.gpg] https://storage.googleapis.com/gvisor/releases release main
EOF
	sl_run apt-get update
	sl_apt_install runsc
	# Register (or overwrite) the "runsc" runtime with the systrap platform.
	sl_run runsc install --runtime=runsc -- --platform=systrap
	sl_run systemctl restart docker
}

phase_test() {
	sl_run docker pull "$TEST_IMAGE"
	if [[ "$SL_DRY_RUN" == 1 ]]; then
		sl_run docker run --rm --runtime=runsc --network=none "$TEST_IMAGE" sh -c 'dmesg; ip -o link; wget -q -T 3 -O /dev/null http://1.1.1.1'
		return 0
	fi
	# The single-quoted script runs inside the container, not in this shell.
	# shellcheck disable=SC2016
	RUNSC_TEST="$(timeout 120 docker run --rm --runtime=runsc --network=none "$TEST_IMAGE" \
		sh -c 'dmesg 2>/dev/null | head -n 3; echo "LINKS:$(ip -o link 2>/dev/null | wc -l)"; if wget -q -T 3 -O /dev/null http://1.1.1.1; then echo NET-OPEN; else echo NET-BLOCKED; fi' 2>&1 || true)"
	sl_info "runsc test output: $(tr '\n' ' ' <<<"$RUNSC_TEST")"
}

phase_egress() {
	sl_run install -d -m 0755 "$ETC"
	sl_run install -m 0644 "$SL_VM_DIR/files/sl-egress.nft" "$ETC/sl-egress.nft"
	sl_run install -m 0644 "$SL_VM_DIR/files/sl-egress.service" /etc/systemd/system/sl-egress.service
	sl_run systemctl daemon-reload
	sl_run systemctl enable sl-egress.service
	sl_run systemctl restart sl-egress.service
	# Keep the uplink in the window set until this run is done.
	if [[ "$SL_DRY_RUN" != 1 && -n "$UPLINK_IFACE" ]] && ip -4 route show default dev "$UPLINK_IFACE" 2>/dev/null | grep -q .; then
		nft add element inet sl_egress window_ifaces "{ \"$UPLINK_IFACE\" }"
	fi
	sl_run install -d -m 0755 "$SRV" "$SRV/run"
}

self_check() {
	local v rt
	sl_check_docker
	v="$(runsc --version 2>/dev/null | awk '/runsc version/ {print $3; exit}' || true)"
	if [[ -n "$v" ]]; then sl_pass "gVisor runsc $v"; else sl_fail "gVisor runsc missing"; fi
	rt="$(docker info --format '{{json .Runtimes}}' 2>/dev/null || true)"
	if grep -q '"runsc"' <<<"$rt" && grep -q 'platform=systrap' <<<"$rt"; then
		sl_pass "Docker runtime runsc with --platform=systrap"
	else
		sl_fail "Docker runtime runsc with --platform=systrap (docker info; /etc/docker/daemon.json)"
	fi
	if [[ -z "$RUNSC_TEST" ]]; then
		RUNSC_TEST="$(timeout 120 docker run --rm --runtime=runsc --network=none "$TEST_IMAGE" \
			sh -c 'dmesg 2>/dev/null | head -n 3; if wget -q -T 3 -O /dev/null http://1.1.1.1; then echo NET-OPEN; else echo NET-BLOCKED; fi' 2>&1 || true)"
	fi
	if grep -qi 'gvisor' <<<"$RUNSC_TEST"; then sl_pass "container runs inside gVisor (runsc)"; else sl_fail "container under runsc did not show the gVisor kernel"; fi
	if grep -q 'NET-BLOCKED' <<<"$RUNSC_TEST"; then sl_pass "--network=none container has no network"; else sl_fail "--network=none container reached the network or did not run"; fi
	if nft list table inet sl_egress >/dev/null 2>&1; then sl_pass "nftables egress drop loaded (table inet sl_egress)"; else sl_fail "nftables table inet sl_egress missing (systemctl status sl-egress)"; fi
	if systemctl is-enabled --quiet sl-egress.service 2>/dev/null; then sl_pass "sl-egress.service enabled at boot"; else sl_fail "sl-egress.service not enabled"; fi
	if timeout 8 curl -sS -m 5 -o /dev/null https://deb.debian.org 2>/dev/null; then
		sl_fail "egress OPEN: https://deb.debian.org reachable (is the uplink still up? sudo sl-uplink down)"
	else
		sl_pass "no route out (https://deb.debian.org unreachable)"
	fi
	# A datagram to a neighbour on sandbox-vlan must be refused by the in-guest
	# filter itself: the kernel answers sendto() with EPERM ("operation not
	# permitted") when nftables drops it in the output hook.
	if python3 -I - "$PROBE_IP" <<'PY'; then
import socket, sys
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
try:
    s.sendto(b"sl-egress-probe", (sys.argv[1], 9))
except PermissionError:
    sys.exit(0)
except OSError:
    sys.exit(1)
sys.exit(1)
PY
		sl_pass "egress filter refuses new outgoing traffic (EPERM for a datagram to $PROBE_IP)"
	else
		sl_fail "egress filter let a datagram to $PROBE_IP out (nft list table inet sl_egress)"
	fi
}

if ((!CHECK_ONLY)); then
	uplink_up
	phase_base
	sl_install_docker
	sl_docker_daemon_json
	sl_run systemctl restart docker
	phase_gvisor
	phase_test
	phase_egress
	sl_run /usr/local/sbin/sl-uplink down
fi
if [[ "$SL_DRY_RUN" == 1 ]]; then
	sl_info "dry run: nothing changed"
	exit 0
fi
self_check
sl_report
echo "Now close the window on the host: sl-fw window close sandbox"
