#!/usr/bin/env bash
# Create the governor's Proxmox identity: a user and an API token that can
# only snapshot, back up, stop and start the brain VM (docs/PLAN.md, section 2).
#
#   ./setup-governor-token.sh --dry-run
#   ./setup-governor-token.sh                 # creates what is missing
#   ./setup-governor-token.sh --rotate        # new token secret (old one revoked)
#
# Roles (pveum role add):
#   SLGovernorBrain        VM.Audit VM.Snapshot VM.Backup VM.PowerMgmt  on /vms/<brain>
#   SLGovernorBackupStore  Datastore.AllocateSpace Datastore.Audit      on /storage/<PBS storage>
# The token has privilege separation (--privsep 1): its rights are the
# intersection of the user's ACLs and its own, both set to the roles above.
#
# What Proxmox cannot narrow further (stated honestly):
#   - VM.Snapshot also allows rolling back and deleting the brain's snapshots.
#   - VM.Backup with Datastore.AllocateSpace also allows restoring a backup
#     over the brain VM and removing the brain's backups on that storage.
#     Use a Proxmox Backup Server user with the DatastoreBackup role for the
#     storage (README, PBS) so pruning happens only on the PBS side.
#   - VM.PowerMgmt includes shutdown, reboot, suspend and resume.
# It has no console, no config change, no other VM, no host access.
# sl-kill disables this user, so the token cannot start the brain after a kill.
#
# The secret is shown only once by Proxmox; it is written to a root-only file
# for you to copy into the governor VM, never printed to the terminal.
set -euo pipefail

SL_KIT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/common.sh
. "$SL_KIT_DIR/lib/common.sh"
# shellcheck source=defaults.env
. "$SL_KIT_DIR/defaults.env"
sl_load_site_config

OUT_DIR="${SL_HOST_SECRETS_DIR:-/root/selflearning-secrets}"
ROTATE=0
STORAGE="$SL_PBS_STORAGE"
USER_ID="$SL_GOV_PVE_USER"
TOKEN_ID="$SL_GOV_PVE_TOKEN"
VM_ROLE="$SL_GOV_PVE_ROLE"
STORE_ROLE="$SL_GOV_PVE_STORE_ROLE"
VM_PRIVS="VM.Audit VM.Snapshot VM.Backup VM.PowerMgmt"
STORE_PRIVS="Datastore.AllocateSpace Datastore.Audit"

usage() {
	cat <<EOF
Usage: $(basename -- "$0") [options]

  --storage ID   Proxmox storage of the PBS datastore (default: $SL_PBS_STORAGE);
                 use --storage none before PBS is set up (re-run later)
  --rotate       delete and re-create the token (new secret)
  --dry-run      print the pveum commands only
Writes the token to $OUT_DIR/governor-proxmox-api.env (mode 0600).
EOF
}

while (($#)); do
	case "$1" in
	--storage)
		[[ -n "${2-}" ]] || sl_die "--storage needs a storage id (or none)"
		STORAGE="$2"
		shift
		;;
	--rotate) ROTATE=1 ;;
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
sl_require_pve
FULL_TOKEN="$USER_ID!$TOKEN_ID"
real() { [[ "$SL_DRY_RUN" != 1 ]] && sl_have pveum; }

# JSON helpers: is <id> in the list printed by a pveum ... --output-format json?
in_list() {
	local key="$1" want="$2"
	python3 -I -c '
import json, sys
key, want = sys.argv[1], sys.argv[2]
sys.exit(0 if any(e.get(key) == want for e in json.load(sys.stdin)) else 1)
' "$key" "$want"
}

# --- roles ----------------------------------------------------------------------
ensure_role() {
	local role="$1" privs="$2"
	if real && pveum role list --output-format json | in_list roleid "$role"; then
		sl_run pveum role modify "$role" --privs "$privs"
	else
		sl_run pveum role add "$role" --privs "$privs"
	fi
}
ensure_role "$VM_ROLE" "$VM_PRIVS"
if [[ "$STORAGE" != none ]]; then
	ensure_role "$STORE_ROLE" "$STORE_PRIVS"
fi

# --- user (no password: it only ever logs in with its token) -------------------
if real && pveum user list --output-format json | in_list userid "$USER_ID"; then
	sl_info "user $USER_ID exists"
else
	sl_run pveum user add "$USER_ID" --comment "SelfLearning governor: snapshot, back up, stop and start the brain VM only"
fi

# --- token ------------------------------------------------------------------------
token_exists=0
if real && pveum user token list "$USER_ID" --output-format json | in_list tokenid "$TOKEN_ID"; then
	token_exists=1
fi
if ((token_exists && ROTATE)); then
	sl_run pveum user token remove "$USER_ID" "$TOKEN_ID"
	token_exists=0
fi

# --- ACLs (user and token: privilege separation needs both) ---------------------
if real && ! qm config "$SL_BRAIN_VMID" >/dev/null 2>&1; then
	sl_warn "brain VM $SL_BRAIN_VMID does not exist yet; the ACL is set anyway and applies once it does"
fi
sl_run pveum acl modify "/vms/$SL_BRAIN_VMID" --users "$USER_ID" --roles "$VM_ROLE" --propagate 0
if [[ "$STORAGE" != none ]]; then
	if real && ! pvesm status --storage "$STORAGE" >/dev/null 2>&1; then
		sl_warn "storage '$STORAGE' not found; set up PBS first or pass --storage none (re-run later)"
	fi
	sl_run pveum acl modify "/storage/$STORAGE" --users "$USER_ID" --roles "$STORE_ROLE" --propagate 0
fi

if ((token_exists)); then
	sl_info "token $FULL_TOKEN exists; its secret was shown only when it was made. Use --rotate for a new one."
else
	if [[ "$SL_DRY_RUN" == 1 ]]; then
		sl_run pveum user token add "$USER_ID" "$TOKEN_ID" --privsep 1 --comment "SelfLearning governor" --output-format json
	else
		umask 077
		mkdir -p -- "$OUT_DIR"
		chmod 700 "$OUT_DIR"
		json="$(pveum user token add "$USER_ID" "$TOKEN_ID" --privsep 1 --comment "SelfLearning governor" --output-format json)"
		secret="$(python3 -I -c 'import json,sys; print(json.load(sys.stdin)["value"])' <<<"$json")"
		cert=/etc/pve/local/pveproxy-ssl.pem
		[[ -r "$cert" ]] || cert=/etc/pve/local/pve-ssl.pem
		fpr="$(openssl x509 -noout -fingerprint -sha256 -in "$cert" | sed 's/^.*=//')"
		sl_detect_lan
		cat >"$OUT_DIR/governor-proxmox-api.env" <<EOF
# SelfLearning governor -> Proxmox API (copy to the governor VM as
# /etc/selflearning/secrets/proxmox-api.env, mode 0600; then delete this file).
PVE_API_URL=https://$SL_HOST_LAN_IP:8006/api2/json
PVE_TOKEN_ID=$FULL_TOKEN
PVE_TOKEN_SECRET=$secret
# Pin the host's TLS certificate (it is self-signed):
PVE_TLS_SHA256=$fpr
PVE_BRAIN_VMID=$SL_BRAIN_VMID
PVE_BACKUP_STORAGE=$STORAGE
EOF
		chmod 600 "$OUT_DIR/governor-proxmox-api.env"
		sl_info "token created; secret written to $OUT_DIR/governor-proxmox-api.env (0600, not printed)"
	fi
fi
sl_run pveum acl modify "/vms/$SL_BRAIN_VMID" --tokens "$FULL_TOKEN" --roles "$VM_ROLE" --propagate 0
if [[ "$STORAGE" != none ]]; then
	sl_run pveum acl modify "/storage/$STORAGE" --tokens "$FULL_TOKEN" --roles "$STORE_ROLE" --propagate 0
fi

if real; then
	sl_info "effective token permissions:"
	pveum user token permissions "$USER_ID" "$TOKEN_ID" 2>/dev/null | sed 's/^/    /' || true
fi
cat <<EOF

Copy the token into the governor (from your laptop, through the host):
  scp root@<host>:$OUT_DIR/governor-proxmox-api.env .
  scp governor-proxmox-api.env $SL_CI_USER@<governor>:
  ssh $SL_CI_USER@<governor> 'sudo install -m 0600 -o root -g root governor-proxmox-api.env /etc/selflearning/secrets/proxmox-api.env && rm governor-proxmox-api.env'
Then delete both copies: rm governor-proxmox-api.env; ssh root@<host> rm $OUT_DIR/governor-proxmox-api.env
Test from the governor (read-only). First check the certificate is the pinned one:
  echo | openssl s_client -connect <host>:8006 2>/dev/null | openssl x509 -noout -fingerprint -sha256
  (must equal PVE_TLS_SHA256; then -k is safe for this one test)
  curl -k -H "Authorization: PVEAPIToken=$FULL_TOKEN=<secret>" https://<host>:8006/api2/json/nodes/<node>/qemu/$SL_BRAIN_VMID/status/current
EOF
