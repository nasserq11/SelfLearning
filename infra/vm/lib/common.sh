# shellcheck shell=bash
# Shared helpers for infra/vm/bootstrap-*.sh (run as root inside a VM).
# Copy the whole infra/vm directory into the VM; the scripts find this file
# next to them.

SL_DRY_RUN="${SL_DRY_RUN:-0}"
SL_PROG="${SL_PROG:-$(basename -- "$0")}"
SL_RUN_TS="${SL_RUN_TS:-$(date -u +%Y%m%dT%H%M%SZ)}"
SL_BACKUP_ROOT="${SL_BACKUP_ROOT:-/var/backups/selflearning}"
export DEBIAN_FRONTEND=noninteractive

# Docker's release key (download.docker.com/linux/{ubuntu,debian}/gpg).
DOCKER_KEY_FPR="9DC858229FC7DD38854AE2D88D81803C0EBFCD88"
# Pinned majors from the plan: Docker Engine 29.x, Compose v5.
DOCKER_ENGINE_MAJOR="${DOCKER_ENGINE_MAJOR:-29}"
COMPOSE_MAJOR="${COMPOSE_MAJOR:-5}"
RUNC_MIN="${RUNC_MIN:-1.6.0}"

sl_info() { printf '[%s] %s\n' "$SL_PROG" "$*" >&2; }
sl_warn() { printf '[%s] WARNING: %s\n' "$SL_PROG" "$*" >&2; }
sl_die() {
	printf '[%s] ERROR: %s\n' "$SL_PROG" "$*" >&2
	exit 1
}
sl_have() { command -v "$1" >/dev/null 2>&1; }

sl_quote_cmd() {
	local out="" a
	for a in "$@"; do
		if [[ -n "$a" && "$a" =~ ^[A-Za-z0-9_@%+=:,./-]+$ ]]; then out+="$a "; else out+="$(printf '%q' "$a") "; fi
	done
	printf '%s' "${out% }"
}

sl_run() {
	if [[ "$SL_DRY_RUN" == 1 ]]; then
		printf '%s\n' "$(sl_quote_cmd "$@")"
		return 0
	fi
	printf '+ %s\n' "$(sl_quote_cmd "$@")" >&2
	"$@"
}

sl_require_root() {
	[[ "$SL_DRY_RUN" == 1 ]] && return 0
	[[ "${EUID:-$(id -u)}" -eq 0 ]] || sl_die "run as root (sudo $0 ...), or add --dry-run"
}

sl_backup() {
	local path="$1" dest
	[[ -e "$path" ]] || return 0
	dest="$SL_BACKUP_ROOT/$SL_RUN_TS$path"
	mkdir -p -- "$(dirname -- "$dest")"
	chmod 700 "$SL_BACKUP_ROOT"
	cp -a -- "$path" "$dest"
}

# Write stdin to path with mode (and owner:group); back up a changed file.
sl_write_file() {
	local path="$1" mode="$2" owner="${3:-root:root}" tmp
	tmp="$(mktemp)"
	cat >"$tmp"
	if [[ "$SL_DRY_RUN" == 1 ]]; then
		printf '# write %s (mode %s, %s):\n' "$path" "$mode" "$owner"
		sed 's/^/    | /' "$tmp"
		rm -f -- "$tmp"
		return 0
	fi
	if [[ -e "$path" ]] && cmp -s -- "$tmp" "$path"; then
		rm -f -- "$tmp"
		chmod "$mode" "$path"
		chown "$owner" "$path"
		return 0
	fi
	sl_backup "$path"
	install -D -m "$mode" -o "${owner%%:*}" -g "${owner##*:}" -- "$tmp" "$path"
	rm -f -- "$tmp"
	sl_info "wrote $path"
}

# Read one field of /etc/os-release without sourcing it.
sl_os_field() { sed -n "s/^$1=//p" /etc/os-release 2>/dev/null | tr -d '"' | head -n1; }
sl_os_id() { sl_os_field ID; }
sl_os_codename() {
	local c
	c="$(sl_os_field UBUNTU_CODENAME)"
	[[ -n "$c" ]] || c="$(sl_os_field VERSION_CODENAME)"
	printf '%s\n' "$c"
}

sl_apt_install() {
	sl_run apt-get install -y --no-install-recommends "$@"
}

sl_apt_update_upgrade() {
	sl_run apt-get update
	sl_run apt-get -y -o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold full-upgrade
}

# Download a repository key, check its primary fingerprint, store it.
#   sl_add_key URL DEST_FILE EXPECTED_FPR   (EXPECTED_FPR "-" = print, do not enforce)
sl_add_key() {
	local url="$1" dest="$2" want="$3" tmp fpr
	if [[ "$SL_DRY_RUN" == 1 ]]; then
		printf 'curl %s -> %s (fingerprint %s)\n' "$url" "$dest" "$want"
		return 0
	fi
	tmp="$(mktemp)"
	curl -fsSL --retry 3 --proto '=https' -o "$tmp" "$url" || sl_die "cannot download $url (is an update window open?)"
	fpr="$(gpg --batch --with-colons --show-keys "$tmp" 2>/dev/null | awk -F: '/^fpr:/ {print $10; exit}')"
	if [[ "$want" == "-" ]]; then
		sl_warn "key from $url has fingerprint $fpr (not pinned; compare it with the vendor's documentation)"
	elif [[ "$fpr" != "$want" ]]; then
		rm -f -- "$tmp"
		sl_die "key from $url has fingerprint '$fpr', expected $want; refusing to trust it"
	fi
	install -d -m 0755 "$(dirname -- "$dest")"
	if [[ "$dest" == *.asc ]] || ! grep -q -- '-----BEGIN PGP' "$tmp"; then
		install -m 0644 -- "$tmp" "$dest" # armored for .asc, or already binary
	else
		gpg --batch --yes --dearmor -o "$dest" "$tmp"
		chmod 0644 "$dest"
	fi
	rm -f -- "$tmp"
}

# version_ge A B: true if version A >= B (dotted numbers).
sl_version_ge() {
	[[ "$(printf '%s\n%s\n' "$2" "$1" | sort -V | head -n1)" == "$2" ]]
}

# --- self-check bookkeeping -------------------------------------------------------
SL_CHECKS=()
SL_FAILS=0
sl_pass() { SL_CHECKS+=("PASS  $*"); }
sl_fail() {
	SL_CHECKS+=("FAIL  $*")
	SL_FAILS=$((SL_FAILS + 1))
}
sl_skip() { SL_CHECKS+=("SKIP  $*"); }
sl_check() { # sl_check "label" command...
	local label="$1"
	shift
	if "$@" >/dev/null 2>&1; then sl_pass "$label"; else sl_fail "$label"; fi
}
sl_report() {
	local line
	echo
	echo "== self-check ($SL_PROG) =="
	for line in "${SL_CHECKS[@]}"; do echo "$line"; done
	if ((SL_FAILS)); then
		echo "== $SL_FAILS check(s) FAILED =="
		return 1
	fi
	echo "== all checks passed =="
}

# --- common building blocks -------------------------------------------------------

# Docker Engine and the Compose plugin from Docker's apt repository.
sl_install_docker() {
	local os codename
	os="$(sl_os_id)"
	codename="$(sl_os_codename)"
	[[ "$os" == ubuntu || "$os" == debian ]] || sl_die "unsupported OS '$os'"
	sl_apt_install ca-certificates curl gnupg
	sl_add_key "https://download.docker.com/linux/$os/gpg" /etc/apt/keyrings/docker.asc "$DOCKER_KEY_FPR"
	sl_write_file /etc/apt/sources.list.d/docker.sources 0644 <<EOF
Types: deb
URIs: https://download.docker.com/linux/$os
Suites: $codename
Components: stable
Architectures: amd64
Signed-By: /etc/apt/keyrings/docker.asc
EOF
	# Stay on the plan's majors until you decide to move (delete this file).
	sl_write_file /etc/apt/preferences.d/selflearning-docker 0644 <<EOF
Package: docker-ce docker-ce-cli docker-ce-rootless-extras
Pin: version 5:$DOCKER_ENGINE_MAJOR.*
Pin-Priority: 1001

Package: docker-compose-plugin
Pin: version $COMPOSE_MAJOR.*
Pin-Priority: 1001
EOF
	sl_run apt-get update
	sl_apt_install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
}

# daemon.json: live-restore and bounded local logs (docs/design/stack.md).
sl_docker_daemon_json() {
	sl_write_file /etc/docker/daemon.json 0644 <<'EOF'
{
  "live-restore": true,
  "log-driver": "local",
  "log-opts": { "max-size": "10m", "max-file": "3" }
}
EOF
}

sl_check_docker() {
	local v c r
	v="$(docker version --format '{{.Server.Version}}' 2>/dev/null || true)"
	if [[ "$v" == "$DOCKER_ENGINE_MAJOR".* ]]; then sl_pass "Docker Engine $v (want $DOCKER_ENGINE_MAJOR.x)"; else sl_fail "Docker Engine '${v:-not running}' (want $DOCKER_ENGINE_MAJOR.x)"; fi
	c="$(docker compose version --short 2>/dev/null || true)"
	c="${c#v}"
	if [[ "$c" == "$COMPOSE_MAJOR".* ]]; then sl_pass "docker compose version $c (want v$COMPOSE_MAJOR)"; else sl_fail "docker compose version '${c:-missing}' (want v$COMPOSE_MAJOR)"; fi
	r="$(runc --version 2>/dev/null | awk '/^runc version/ {print $3; exit}' || true)"
	if [[ -n "$r" ]] && sl_version_ge "$r" "$RUNC_MIN"; then
		sl_pass "runc $r (want >= $RUNC_MIN)"
	else
		sl_fail "runc ${r:-missing} (want >= $RUNC_MIN; Docker's containerd.io package decides the version: re-run after it updates, see infra/proxmox/README.md 'runc')"
	fi
}

# chrony, with the Proxmox host as the preferred time source.
sl_setup_chrony() {
	local host="$1" keep_pools="$2"
	sl_apt_install chrony
	if [[ -n "$host" ]]; then
		sl_write_file /etc/chrony/sources.d/selflearning.sources 0644 <<EOF
# SelfLearning: time from the Proxmox host (infra/proxmox/setup-host.sh serves it).
server $host iburst prefer
EOF
	fi
	if [[ "$keep_pools" == 0 && -f /etc/chrony/chrony.conf ]]; then
		# The brain may not reach public NTP; quiet the unreachable pools.
		sed -E 's/^(pool|server) /#&/' /etc/chrony/chrony.conf | sl_write_file /etc/chrony/chrony.conf 0644
	fi
	sl_run systemctl enable --now chrony
	sl_run systemctl restart chrony
}

sl_check_chrony() {
	local leap
	leap="$(chronyc -n tracking 2>/dev/null | awk -F': ' '/^Leap status/ {print $2}' || true)"
	if [[ "$leap" == Normal ]]; then sl_pass "chrony synchronised"; else sl_fail "chrony not synchronised yet (chronyc sources -v)"; fi
}

# NUT client in monitor-only mode (power value 0): the Proxmox host shuts the
# VMs down; this only reports events to sl-ups-event.
sl_setup_nut_client() {
	local server="$1" pwfile="$2" here pw
	here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
	[[ -r "$pwfile" || "$SL_DRY_RUN" == 1 ]] || sl_die "NUT password file $pwfile not readable"
	if [[ "$SL_DRY_RUN" == 1 ]]; then
		pw="<password from $pwfile>"
	else
		pw="$(head -n1 -- "$pwfile")"
		[[ "$pw" =~ ^[A-Za-z0-9_-]+$ ]] || sl_die "unexpected characters in the NUT password file"
	fi
	sl_apt_install nut-client
	sl_write_file /etc/nut/nut.conf 0640 root:nut <<'EOF'
MODE=netclient
EOF
	sl_write_file /etc/nut/upsmon.conf 0640 root:nut <<EOF
# SelfLearning: watch the host's UPS without ever shutting this VM down
# (power value 0); the host stops the VMs in order at low battery.
MONITOR ups@$server 0 slmon $pw secondary
MINSUPPLIES 0
SHUTDOWNCMD "/bin/true"
NOTIFYCMD /usr/sbin/upssched
NOTIFYFLAG ONBATT SYSLOG+EXEC
NOTIFYFLAG ONLINE SYSLOG+EXEC
NOTIFYFLAG LOWBATT SYSLOG+EXEC
NOTIFYFLAG FSD SYSLOG+EXEC
NOTIFYFLAG COMMBAD SYSLOG
NOTIFYFLAG COMMOK SYSLOG
EOF
	sl_write_file /etc/nut/upssched.conf 0640 root:nut <<'EOF'
# SelfLearning: 2 minutes on battery -> sl-ups-event onbatt-2min
CMDSCRIPT /usr/local/sbin/sl-ups-event
PIPEFN /run/nut/upssched.pipe
LOCKFN /run/nut/upssched.lock
AT ONBATT * START-TIMER onbatt-2min 120
AT ONLINE * CANCEL-TIMER onbatt-2min
AT ONLINE * EXECUTE online
AT LOWBATT * EXECUTE lowbatt
AT FSD * EXECUTE fsd
EOF
	sl_run install -m 0755 "$here/files/sl-ups-event" /usr/local/sbin/sl-ups-event
	sl_run install -d -m 0775 -o root -g nut /srv/selflearning/run/ups
	sl_run systemctl enable --now nut-monitor
	sl_run systemctl restart nut-monitor
}

# The brain's guard: nftables drops every NEW connection that would leave through
# tailscale0, so the brain only answers your devices and never reaches the
# governor or another tailnet device over Tailscale (files/sl-tailscale-guard.nft).
# Loaded at boot before tailscaled, which requires it. Harmless without Tailscale.
sl_setup_tailscale_guard() {
	local here
	here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
	sl_apt_install nftables
	sl_run install -d -m 0755 /etc/selflearning
	sl_run install -m 0644 "$here/files/sl-tailscale-guard.nft" /etc/selflearning/sl-tailscale-guard.nft
	sl_run install -m 0644 "$here/files/sl-tailscale-guard.service" /etc/systemd/system/sl-tailscale-guard.service
	sl_run systemctl daemon-reload
	sl_run systemctl enable sl-tailscale-guard.service
	sl_run systemctl restart sl-tailscale-guard.service
}

# Tailscale from its apt repository; logs to Tailscale switched off. The VM joins
# as a TAGGED device (tag:sl-brain / tag:sl-governor): the tailnet policy, which you
# write first (infra/proxmox/README.md, Tailscale), decides who reaches it, and a
# tagged device's key does not expire.
sl_setup_tailscale() {
	local hostname="$1" authkey_file="$2" tag="$3" os codename
	os="$(sl_os_id)"
	codename="$(sl_os_codename)"
	# Tailscale's key is not pinned here (not verifiable from the build box);
	# its fingerprint is printed for you to compare with tailscale.com.
	sl_add_key "https://pkgs.tailscale.com/stable/$os/$codename.noarmor.gpg" \
		/usr/share/keyrings/tailscale-archive-keyring.gpg "${TAILSCALE_KEY_FPR:--}"
	sl_write_file /etc/apt/sources.list.d/tailscale.list 0644 <<EOF
deb [signed-by=/usr/share/keyrings/tailscale-archive-keyring.gpg] https://pkgs.tailscale.com/stable/$os $codename main
EOF
	sl_run apt-get update
	sl_apt_install tailscale
	sl_write_file /etc/default/tailscaled 0644 <<'EOF'
# SelfLearning: fixed port (the Proxmox firewall allows it) and no log uploads.
PORT="41641"
FLAGS="--no-logs-no-support"
EOF
	sl_run systemctl enable tailscaled
	sl_run systemctl restart tailscaled
	if [[ -n "$authkey_file" ]]; then
		sl_run tailscale up --auth-key="file:$authkey_file" --hostname="$hostname" --advertise-tags="$tag" \
			--accept-dns=false --ssh=false
	else
		sl_info "Tailscale installed. Write the tailnet policy first (tagOwners for $tag, no allow-all rule:"
		sl_info "infra/proxmox/README.md, Tailscale), then join as a tagged device:"
		sl_info "  sudo tailscale up --hostname=$hostname --advertise-tags=$tag --accept-dns=false --ssh=false"
	fi
}

# Self-check of Tailscale: logged in, joined with the expected tag, and (probe=1,
# the brain) a new connection to another tailnet device is refused inside this VM.
sl_check_tailscale() {
	local tag="$1" probe="$2" out state tagged tags verdict ip name
	sl_have tailscale || return 0
	out="$(python3 -I - "$tag" "$probe" <<'PY' 2>&1 || true
import json, socket, subprocess, sys

want, probe = sys.argv[1], sys.argv[2] == "1"
try:
    raw = subprocess.run(["tailscale", "status", "--json"], capture_output=True, text=True, timeout=20).stdout
    st = json.loads(raw or "{}")
except (OSError, ValueError, subprocess.SubprocessError):
    st = {}
print("STATE", st.get("BackendState") or "unknown")
tags = (st.get("Self") or {}).get("Tags") or []
print("TAG", "yes" if want in tags else "no", ",".join(tags) or "-")
if probe:
    peers = list((st.get("Peer") or {}).values())
    # The governor first: it is the device the brain must never reach.
    peers.sort(key=lambda p: 0 if "tag:sl-governor" in (p.get("Tags") or []) else 1)
    for peer in peers:
        for ip in peer.get("TailscaleIPs") or []:
            if ":" in ip:
                continue
            name = peer.get("HostName") or ip
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                s.sendto(b"sl-tailscale-guard-probe", (ip, 9))
            except PermissionError:
                print("PROBE blocked", ip, name)
            except OSError as exc:
                print("PROBE error", ip, name, exc)
            else:
                print("PROBE open", ip, name)
            finally:
                s.close()
            sys.exit(0)
    print("PROBE none")
PY
)"
	state="$(awk '$1 == "STATE" {print $2}' <<<"$out")"
	if [[ "$state" != Running ]]; then
		sl_skip "Tailscale installed, not logged in (${state:-unknown}): write the tailnet policy, then sudo tailscale up --advertise-tags=$tag ..."
		return 0
	fi
	read -r _ tagged tags < <(grep '^TAG ' <<<"$out") || true
	if [[ "$tagged" == yes ]]; then
		sl_pass "Tailscale connected as $tag"
	else
		sl_fail "Tailscale connected but not tagged $tag (tags: ${tags:--}); the tailnet policy cannot fence it in (README, Tailscale)"
	fi
	if [[ "$probe" == 1 ]]; then
		read -r _ verdict ip name < <(grep '^PROBE ' <<<"$out") || true
		case "$verdict" in
		blocked) sl_pass "Tailscale guard: a new connection to $name ($ip) is refused inside this VM" ;;
		none) sl_skip "Tailscale guard: no other tailnet device to test against (join the governor, then --check-only)" ;;
		open) sl_fail "Tailscale guard: this VM could open a connection to $name ($ip): systemctl status sl-tailscale-guard" ;;
		*) sl_fail "Tailscale guard: the test against ${name:-a tailnet device} did not run (${ip:-no address}): $(grep '^PROBE ' <<<"$out")" ;;
		esac
	fi
}
