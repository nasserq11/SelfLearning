#!/usr/bin/env bash
# Download the cloud images the VMs are built from and check them.
#
#   ./fetch-cloud-image.sh ubuntu   # Ubuntu 24.04 (brain)
#   ./fetch-cloud-image.sh debian   # Debian 13 (governor, sandbox)
#   ./fetch-cloud-image.sh all
#
# Ubuntu: the image is checked against SHA256SUMS, and SHA256SUMS against its
# OpenPGP signature made by Ubuntu's cloud image key
# (D2EB 4462 6FDD C30B 513D 5BB7 1A5D 6C4C 7DB8 7C81).
# Debian: the image is checked against SHA512SUMS from the same HTTPS server
# (no separate signature is checked; see README "Unverified details").
# The checksum of what was installed is kept next to the image
# (*.sha256sum, *.sha512sum), so a later run can tell whether the published
# image changed.
set -euo pipefail

SL_KIT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/common.sh
. "$SL_KIT_DIR/lib/common.sh"
# shellcheck source=defaults.env
. "$SL_KIT_DIR/defaults.env"
sl_load_site_config

UBUNTU_BASE="https://cloud-images.ubuntu.com/noble/current"
UBUNTU_FILE="noble-server-cloudimg-amd64.img"
UBUNTU_KEY_FPR="D2EB44626FDDC30B513D5BB71A5D6C4C7DB87C81"
# Fetched over HTTPS (no dirmngr needed), then its fingerprint is compared.
UBUNTU_KEY_URL="https://keyserver.ubuntu.com/pks/lookup?op=get&search=0x$UBUNTU_KEY_FPR"
DEBIAN_BASE="https://cloud.debian.org/images/cloud/trixie/latest"
DEBIAN_FILE="debian-13-genericcloud-amd64.qcow2"

FORCE=0
NO_GPG=0
WHICH=""
WORKDIRS=()
cleanup() {
	local d
	for d in "${WORKDIRS[@]}"; do rm -rf -- "$d"; done
}
trap cleanup EXIT

usage() {
	cat <<EOF
Usage: $(basename -- "$0") ubuntu|debian|all [options]

  --dir DIR     where to store the images (default: $SL_IMAGE_DIR)
  --force       replace an existing image even if a newer one is published
  --no-gpg      skip the OpenPGP check of Ubuntu's SHA256SUMS (not recommended)
  --dry-run     print what would be downloaded
EOF
}

while (($#)); do
	case "$1" in
	ubuntu | debian | all) WHICH="$1" ;;
	--dir)
		[[ -n "${2-}" ]] || sl_die "--dir needs a directory"
		SL_IMAGE_DIR="$2"
		shift
		;;
	--force) FORCE=1 ;;
	--no-gpg) NO_GPG=1 ;;
	--dry-run) SL_DRY_RUN=1 ;;
	-h | --help)
		usage
		exit 0
		;;
	*) sl_die "unknown argument $1 (see --help)" ;;
	esac
	shift
done
[[ -n "$WHICH" ]] || {
	usage >&2
	exit 2
}

download() {
	local url="$1" dest="$2"
	if sl_have curl; then
		curl -fsSL --retry 3 --proto '=https' -o "$dest" "$url"
	elif sl_have wget; then
		wget -q --https-only -O "$dest" "$url"
	else
		sl_die "neither curl nor wget is installed"
	fi
}

# fetch NAME BASE_URL SUMS_FILE HASH_TOOL [verify_function]
fetch_one() {
	local name="$1" base="$2" sums="$3" tool="$4" verify_sums="${5:-}"
	local dest="$SL_IMAGE_DIR/$name" work expected have
	if [[ "$SL_DRY_RUN" == 1 ]]; then
		printf 'download %s/%s and %s/%s -> %s (checked with %s)\n' "$base" "$sums" "$base" "$name" "$dest" "$tool"
		return 0
	fi
	mkdir -p -- "$SL_IMAGE_DIR"
	work="$(mktemp -d -p "$SL_IMAGE_DIR" .fetch.XXXXXX)"
	WORKDIRS+=("$work")
	sl_info "fetching $base/$sums"
	download "$base/$sums" "$work/$sums"
	if [[ -n "$verify_sums" ]]; then
		"$verify_sums" "$base" "$work" "$sums"
	fi
	expected="$(awk -v f="$name" '$2 == f || $2 == "*" f {print $1; exit}' "$work/$sums")"
	[[ -n "$expected" ]] || sl_die "$name is not listed in $sums"
	if [[ -f "$dest" ]]; then
		have="$("$tool" "$dest" | awk '{print $1}')"
		if [[ "$have" == "$expected" ]]; then
			sl_info "$dest is current ($tool ok); nothing to do"
			printf '%s  %s\n' "$have" "$name" >"$dest.$tool"
			return 0
		fi
		if ((!FORCE)); then
			sl_warn "$dest differs from the published image (a newer build is out). Kept the old one; use --force to replace it."
			return 0
		fi
	fi
	sl_info "downloading $base/$name"
	download "$base/$name" "$work/$name"
	have="$("$tool" "$work/$name" | awk '{print $1}')"
	[[ "$have" == "$expected" ]] || sl_die "$name: checksum mismatch (got $have, expected $expected); nothing installed"
	mv -f -- "$work/$name" "$dest"
	printf '%s  %s\n' "$have" "$name" >"$dest.$tool"
	sl_info "installed $dest ($tool $have)"
}

verify_ubuntu_sums() {
	local base="$1" work="$2" sums="$3" fpr status
	if ((NO_GPG)); then
		sl_warn "--no-gpg: SHA256SUMS signature NOT checked"
		return 0
	fi
	sl_have gpg || sl_die "gpg is needed to check Ubuntu's signature (apt-get install -y gnupg), or pass --no-gpg"
	download "$base/$sums.gpg" "$work/$sums.gpg"
	download "$UBUNTU_KEY_URL" "$work/key.asc" ||
		sl_die "could not fetch Ubuntu's cloud image key from keyserver.ubuntu.com"
	fpr="$(gpg --batch --with-colons --show-keys "$work/key.asc" 2>/dev/null | awk -F: '/^fpr:/ {print $10; exit}')"
	[[ "$fpr" == "$UBUNTU_KEY_FPR" ]] || sl_die "the downloaded key has fingerprint '$fpr', expected $UBUNTU_KEY_FPR"
	gpg --batch --yes --dearmor -o "$work/key.gpg" "$work/key.asc"
	# A keyring file and --status-fd: no agent, no key server, no trust database.
	if sl_have gpgv; then
		status="$(gpgv --status-fd 1 --keyring "$work/key.gpg" "$work/$sums.gpg" "$work/$sums" 2>/dev/null || true)"
	else
		mkdir -m 700 -- "$work/gnupg"
		status="$(gpg --batch --homedir "$work/gnupg" --no-default-keyring --keyring "$work/key.gpg" \
			--status-fd 1 --verify "$work/$sums.gpg" "$work/$sums" 2>/dev/null || true)"
	fi
	grep -qE "^\[GNUPG:\] VALIDSIG .* $UBUNTU_KEY_FPR\$" <<<"$status" ||
		grep -qE "^\[GNUPG:\] VALIDSIG $UBUNTU_KEY_FPR " <<<"$status" ||
		sl_die "SHA256SUMS signature check FAILED; nothing installed"
	sl_info "SHA256SUMS signature OK (key $UBUNTU_KEY_FPR)"
}

sl_require_root
case "$WHICH" in
ubuntu) fetch_one "$UBUNTU_FILE" "$UBUNTU_BASE" SHA256SUMS sha256sum verify_ubuntu_sums ;;
debian) fetch_one "$DEBIAN_FILE" "$DEBIAN_BASE" SHA512SUMS sha512sum ;;
all)
	fetch_one "$UBUNTU_FILE" "$UBUNTU_BASE" SHA256SUMS sha256sum verify_ubuntu_sums
	fetch_one "$DEBIAN_FILE" "$DEBIAN_BASE" SHA512SUMS sha512sum
	;;
esac
