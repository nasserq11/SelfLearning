#!/usr/bin/env bash
# Bootstrap the brain VM (Ubuntu Server 24.04, GPU passed through).
#
#   sudo ./bootstrap-brain.sh --dry-run
#   sudo ./bootstrap-brain.sh --format-disks --ntp-server 192.168.1.10
#   sudo ./bootstrap-brain.sh --check-only
#
# Runs while the brain may reach the internet (before setup-firewall.sh, or in
# an update window: sl-fw window open brain). Safe to re-run.
#
#  1. updates, qemu-guest-agent, the full generic kernel (all modules)
#  2. chrony, with the Proxmox host as the time source
#  3. data disks by serial (created by create-brain-vm.sh), mounted under
#     /srv/selflearning, and the Docker disk (sl-docker) under /var/lib/docker and
#     /var/lib/containerd, before Docker is installed; blank disks are formatted
#     only with --format-disks
#  4. NVIDIA driver R580+ from Ubuntu: the "-server" (data-center) branch,
#     headless with precompiled, signed kernel modules (ubuntu-drivers --gpgpu).
#     Open kernel modules for Turing and newer (NVIDIA's default since R560
#     and the only choice for RTX 50); the proprietary modules for older
#     cards (Pascal/Volta, where R580 is the last branch). nvidia-persistenced
#     with persistence mode on. The power limit is left to gpu-steward (M4b).
#  5. Docker Engine 29.x and Compose v5 (Docker's apt repository), NVIDIA
#     Container Toolkit >= 1.20.2 (NVIDIA's apt repository) with CDI
#  6. /srv/selflearning/{models/hf,models/gguf,adapters,corpus,data,zim,run},
#     /etc/selflearning/secrets (0700) with an API key per llama-server (0600)
#  7. brainctl, when this script runs from a repo checkout (/opt/selflearning): uv
#     (pinned, installed by hash from PyPI into /opt/sl-uv), the repo's uv.lock
#     environment without the dev tools (pydantic, PyYAML; no torch) in
#     <repo>/.venv, and /usr/local/bin/{uv,brainctl}. Run it as: sudo brainctl ...
#  8. the Tailscale guard (always): nftables drops every new connection leaving
#     through tailscale0, so the brain only answers your devices and never reaches
#     the governor or other tailnet devices over Tailscale; tailscaled requires it.
#     Optional: NUT client (UPS events), Tailscale joined as tag:sl-brain
#  9. self-check with PASS/FAIL lines (exit 1 if anything failed)
set -euo pipefail

SL_VM_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/common.sh
. "$SL_VM_DIR/lib/common.sh"

SRV=/srv/selflearning
ETC=/etc/selflearning
# The sl-docker disk; /var/lib/docker and /var/lib/containerd are bind mounts into it.
DOCKER_DISK=/var/lib/sl-docker-disk
FORMAT_DISKS=0
DRIVER=auto
DRIVER_BRANCH=580
NCT_VERSION="1.20.2-1"
NCT_MIN="1.20.2"
NVIDIA_CTK_KEY_FPR="C95B321B61E88C1809C4F759DDCAE044F796ECB0"
# Same CUDA as the trainer image (12.8.1); index digest from Docker Hub.
CUDA_IMAGE="nvidia/cuda:12.8.1-base-ubuntu24.04@sha256:133c78a0575303be34164d0b90137a042172bdf60696af01a3c424ab402d86e2"
NTP_SERVER=""
NUT_SERVER=""
NUT_PWFILE=""
WITH_TAILSCALE=0
TS_AUTHKEY_FILE=""
SKIP_UPGRADE=0
CHECK_ONLY=0
LLAMA_SERVERS=(llm-main llm-eval llm-night embed llm-judge)
# brainctl's tools: the uv that wrote uv.lock, installed by hash (PyPI's manylinux x86_64
# wheel: uv-0.11.32-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl).
REPO_DIR="$(cd -- "$SL_VM_DIR/../.." && pwd)"
UV_DIR=/opt/sl-uv
UV_VERSION="0.11.32"
UV_WHEEL_SHA256="3da76cd4e2697de30928b8a8524bd39183ac1e08cb7e72833807c022b7cba6c4"

usage() {
	cat <<EOF
Usage: sudo $(basename -- "$0") [options]

  --format-disks            format BLANK data disks (sl-pg, sl-pgbr, sl-models, sl-corpus,
                            sl-zim, sl-docker); disks that already hold data are never touched
  --ntp-server IP           the Proxmox host's LAN address (the only NTP the firewall allows)
  --driver auto|open|proprietary   NVIDIA kernel modules (default: auto, by GPU generation)
  --driver-branch N         NVIDIA branch, 580 or newer (default: $DRIVER_BRANCH)
  --nct-version V|latest    NVIDIA Container Toolkit package version (default: $NCT_VERSION)
  --cuda-image REF          image for the GPU container test (default: pinned CUDA 12.8.1 base)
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
	--format-disks) FORMAT_DISKS=1 ;;
	--ntp-server | --driver | --driver-branch | --nct-version | --cuda-image | --nut-server | --nut-password-file | --tailscale-authkey-file | --runc-min)
		[[ -n "${2-}" ]] || sl_die "$1 needs a value"
		case "$1" in
		--ntp-server) NTP_SERVER="$2" ;;
		--driver) DRIVER="$2" ;;
		--driver-branch) DRIVER_BRANCH="$2" ;;
		--nct-version) NCT_VERSION="$2" ;;
		--cuda-image) CUDA_IMAGE="$2" ;;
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
[[ "$DRIVER" =~ ^(auto|open|proprietary)$ ]] || sl_die "--driver is auto, open or proprietary"
if ! [[ "$DRIVER_BRANCH" =~ ^[0-9]{3}$ ]] || ((DRIVER_BRANCH < 580)); then
	sl_die "--driver-branch must be 580 or newer (the plan needs R580+)"
fi
[[ -z "$NUT_SERVER" || -n "$NUT_PWFILE" ]] || sl_die "--nut-server needs --nut-password-file"
sl_require_root

osinfo="$(sl_os_id) $(sl_os_field VERSION_ID)"
[[ "$osinfo" == "ubuntu 24.04" ]] || sl_warn "this script targets Ubuntu 24.04 (found: $osinfo)"

# --- GPU detection (after pciutils is installed) -------------------------------------------
gpu_line=""
DRIVER_FLAVOR=""
detect_gpu() {
	local dev=""
	if sl_have lspci; then
		gpu_line="$(lspci -Dnn 2>/dev/null | grep -E '\[03(00|02)\]: .*\[10de:[0-9a-f]{4}\]' | head -n1 || true)"
	fi
	dev="$(grep -oE '\[10de:[0-9a-f]{4}\]' <<<"$gpu_line" | head -n1 | cut -c7-10 || true)"
	local choice="$DRIVER"
	if [[ "$choice" == auto ]]; then
		# Open kernel modules need Turing (device ids from 0x1e00) or newer.
		if [[ -z "$dev" ]] || ((16#$dev >= 16#1e00)); then choice=open; else choice=proprietary; fi
	fi
	if [[ "$choice" == open ]]; then
		DRIVER_FLAVOR="${DRIVER_BRANCH}-server-open"
	else
		DRIVER_FLAVOR="${DRIVER_BRANCH}-server"
	fi
}

# --- 1. updates and base packages ---------------------------------------------------
phase_base() {
	if ((SKIP_UPGRADE)); then sl_run apt-get update; else sl_apt_update_upgrade; fi
	sl_apt_install ca-certificates curl gnupg pciutils python3 git qemu-guest-agent \
		ubuntu-drivers-common linux-generic e2fsprogs openssl
	sl_run systemctl enable --now qemu-guest-agent
}

# --- 1b. no automatic upgrades on the brain -----------------------------------------
# Ubuntu's cloud image installs security updates by itself (unattended-upgrades), and
# NVIDIA driver updates arrive that way too. The new libraries then no longer match the
# loaded kernel module ("Driver/library version mismatch") and every CUDA program fails
# until a reboot. Holding only the driver packages is worse: a kernel update would come
# without its matching precompiled NVIDIA module. So the brain changes packages only by
# hand, all together, in an update window: apt-get full-upgrade, reboot, --check-only,
# the smoke test (and from M4 the golden run), as for any toolchain change.
phase_no_auto_upgrades() {
	sl_write_file /etc/apt/apt.conf.d/52selflearning-no-auto-upgrades 0644 <<'EOF'
// SelfLearning (infra/vm/bootstrap-brain.sh): no automatic upgrades on the brain.
// A driver update without a reboot breaks CUDA until the next boot, and every
// toolchain change gets a smoke test. Update by hand in an update window:
//   sudo apt-get update && sudo apt-get full-upgrade && sudo reboot
//   sudo /opt/selflearning/infra/vm/bootstrap-brain.sh --check-only
//   sudo brainctl smoke-test --model qwen3.5-2b
// This file sorts after 20auto-upgrades, so its value wins.
APT::Periodic::Unattended-Upgrade "0";
EOF
	sl_run systemctl disable --now apt-daily-upgrade.timer ||
		sl_warn "could not disable apt-daily-upgrade.timer (the apt setting above already stops automatic upgrades)"
}

# --- 3. data disks -------------------------------------------------------------------
declare -A DISK_MOUNT=(
	[sl-pg]="$SRV/data/postgres"
	[sl-pgbr]="$SRV/data/pgbackrest"
	[sl-models]="$SRV/models"
	[sl-corpus]="$SRV/.disk-corpus"
	[sl-zim]="$SRV/zim"
	[sl-docker]="$DOCKER_DISK"
)
DISK_ORDER=(sl-pg sl-pgbr sl-models sl-corpus sl-zim sl-docker)

disk_by_serial() {
	local serial="$1" dev
	dev="$(lsblk -dnpo NAME,SERIAL 2>/dev/null | awk -v s="$serial" '$2 == s {print $1; exit}' || true)"
	if [[ -z "$dev" && -e "/dev/disk/by-id/scsi-0QEMU_QEMU_HARDDISK_$serial" ]]; then
		dev="$(readlink -f "/dev/disk/by-id/scsi-0QEMU_QEMU_HARDDISK_$serial")"
	fi
	printf '%s\n' "$dev"
}

# An empty directory that is not mounted yet becomes immutable, so nothing can
# write to the system disk by mistake while the data disk is missing.
guard_mountpoint() {
	local dir="$1"
	sl_run mkdir -p "$dir"
	if [[ "$SL_DRY_RUN" != 1 ]] && ! mountpoint -q "$dir" && [[ -z "$(ls -A "$dir")" ]]; then
		chattr +i "$dir" 2>/dev/null || true
	fi
}

fstab_add() {
	local line="$1" target="$2"
	if [[ "$SL_DRY_RUN" == 1 ]]; then
		printf 'fstab: %s\n' "$line"
		return 0
	fi
	if awk -v t="$target" '$1 !~ /^#/ && $2 == t {found=1} END {exit !found}' /etc/fstab; then
		return 0
	fi
	sl_backup /etc/fstab
	printf '%s\n' "$line" >>/etc/fstab
	sl_info "fstab: $line"
}

phase_disks() {
	local serial dev fstype label mnt
	for serial in "${DISK_ORDER[@]}"; do
		mnt="${DISK_MOUNT[$serial]}"
		dev="$(disk_by_serial "$serial")"
		if [[ -z "$dev" ]]; then
			sl_warn "no disk with serial $serial (created by create-brain-vm.sh?); $mnt stays on the system disk"
			continue
		fi
		fstype="$(blkid -o value -s TYPE "$dev" 2>/dev/null || true)"
		label="$(blkid -o value -s LABEL "$dev" 2>/dev/null || true)"
		if [[ -z "$fstype" ]]; then
			if [[ -n "$(lsblk -nro NAME "$dev" | tail -n +2)" ]]; then
				sl_warn "$dev ($serial) has partitions but no filesystem on the whole disk: left alone"
				continue
			fi
			if ((!FORMAT_DISKS)); then
				sl_warn "$dev ($serial) is blank: re-run with --format-disks to format it for $mnt"
				continue
			fi
			sl_run mkfs.ext4 -q -L "$serial" -m 1 "$dev"
		elif [[ "$label" != "$serial" ]]; then
			sl_warn "$dev ($serial) already holds a $fstype filesystem labelled '$label': not touched, not mounted"
			continue
		fi
		guard_mountpoint "$mnt"
		fstab_add "LABEL=$serial $mnt ext4 defaults,noatime,nofail,x-systemd.device-timeout=30s 0 2" "$mnt"
		if [[ "$SL_DRY_RUN" == 1 ]] || ! mountpoint -q "$mnt"; then
			sl_run mount "$mnt"
		fi
	done
	# corpus and adapters live on one disk, bind-mounted to their contract paths.
	if [[ "$SL_DRY_RUN" == 1 ]] || mountpoint -q "$SRV/.disk-corpus"; then
		local sub
		for sub in corpus adapters; do
			sl_run mkdir -p "$SRV/.disk-corpus/$sub"
			guard_mountpoint "$SRV/$sub"
			fstab_add "$SRV/.disk-corpus/$sub $SRV/$sub none bind,nofail,x-systemd.requires-mounts-for=$SRV/.disk-corpus 0 0" "$SRV/$sub"
			if [[ "$SL_DRY_RUN" == 1 ]] || ! mountpoint -q "$SRV/$sub"; then
				sl_run mount "$SRV/$sub"
			fi
		done
	fi
	# Docker and containerd keep their data on their own disk (sl-docker), bind-mounted at
	# their default paths before Docker is installed. With Docker 29's containerd image
	# store (the default on a fresh install) images live in /var/lib/containerd, apart
	# from Docker's data root, so both move.
	if [[ "$SL_DRY_RUN" == 1 ]] || mountpoint -q "$DOCKER_DISK"; then
		local d
		for d in docker containerd; do
			if [[ "$SL_DRY_RUN" != 1 ]] && ! mountpoint -q "/var/lib/$d" && [[ -n "$(ls -A "/var/lib/$d" 2>/dev/null)" ]]; then
				sl_warn "/var/lib/$d already holds data on the system disk: not moved. To move it: systemctl stop docker.socket docker containerd; cp -a /var/lib/$d/. $DOCKER_DISK/$d/; empty /var/lib/$d; re-run this script"
				continue
			fi
			sl_run mkdir -p "$DOCKER_DISK/$d"
			guard_mountpoint "/var/lib/$d"
			fstab_add "$DOCKER_DISK/$d /var/lib/$d none bind,nofail,x-systemd.requires-mounts-for=$DOCKER_DISK 0 0" "/var/lib/$d"
			if [[ "$SL_DRY_RUN" == 1 ]] || ! mountpoint -q "/var/lib/$d"; then
				sl_run mount "/var/lib/$d"
			fi
		done
		# Never start them without their disk: they would fill the system disk instead.
		for d in docker containerd; do
			sl_write_file "/etc/systemd/system/$d.service.d/selflearning-storage.conf" 0644 <<'EOF'
[Unit]
# SelfLearning (infra/vm/bootstrap-brain.sh): images and build cache live on the sl-docker disk.
RequiresMountsFor=/var/lib/docker /var/lib/containerd
EOF
		done
	fi
	sl_run systemctl daemon-reload
}

# --- 6. directories and secrets ------------------------------------------------------
phase_dirs() {
	local d
	for d in "$SRV" "$SRV/models/hf" "$SRV/models/gguf" "$SRV/adapters" "$SRV/corpus" "$SRV/data" "$SRV/zim" "$SRV/run"; do
		sl_run install -d -m 0755 "$d"
	done
	for d in "$SRV/data/postgres" "$SRV/data/pgbackrest"; do
		if [[ -d "$d" ]] && mountpoint -q "$d"; then sl_run chmod 0700 "$d"; fi
	done
	sl_run install -d -m 0755 "$ETC"
	sl_run install -d -m 0700 "$ETC/secrets"
}

phase_secrets() {
	local name f
	for name in "${LLAMA_SERVERS[@]}"; do
		f="$ETC/secrets/llama-$name.key"
		if [[ "$SL_DRY_RUN" == 1 ]]; then
			printf 'generate %s (0600) unless it exists\n' "$f"
			continue
		fi
		if [[ ! -s "$f" ]]; then
			(
				umask 077
				openssl rand -hex 32 >"$f"
			)
			sl_info "generated $f"
		fi
		chmod 600 "$f"
		chown root:root "$f"
	done
	if [[ "$SL_DRY_RUN" == 1 || ! -e "$ETC/secrets/ntfy-outreach.token" ]]; then
		sl_write_file "$ETC/secrets/ntfy-outreach.token" 0600 <<'EOF'
# placeholder: the governor issues the brain's ntfy token (write-only, topic
# sl-outreach, priority 3 or lower) in M4a; put it on the first line without '#'.
EOF
	fi
	sl_write_file "$ETC/secrets/README" 0600 <<'EOF'
Secrets of the brain VM (never commit them; PBS backs this disk up).
  llama-<name>.key        API key of each llama-server (--api-key-file), one per instance:
                          llm-main, llm-eval, llm-night, embed, llm-judge
  ntfy-outreach.token     placeholder until M4a
Generated by infra/vm/bootstrap-brain.sh; delete a file and re-run to rotate it
(then restart that llama-server and its clients).
EOF
}

# --- 4. NVIDIA driver -------------------------------------------------------------------
phase_driver() {
	detect_gpu
	if [[ -z "$gpu_line" ]]; then
		if [[ "$SL_DRY_RUN" == 1 ]]; then
			sl_warn "no NVIDIA GPU visible here; showing the open-module variant"
		else
			sl_die "no NVIDIA GPU in this VM (lspci). Check hostpci0 in the VM config and vfio on the host."
		fi
	else
		sl_info "GPU: $gpu_line -> nvidia:$DRIVER_FLAVOR"
	fi
	sl_run ubuntu-drivers install --gpgpu "nvidia:$DRIVER_FLAVOR"
	sl_apt_install "nvidia-utils-${DRIVER_BRANCH}-server"
	# Ubuntu's unit starts the daemon with --no-persistence-mode and no
	# [Install] section; this full unit replaces it with persistence on.
	sl_write_file /etc/systemd/system/nvidia-persistenced.service 0644 <<'EOF'
[Unit]
Description=NVIDIA Persistence Daemon (SelfLearning: persistence mode on)
Wants=syslog.target

[Service]
Type=forking
ExecStart=/usr/bin/nvidia-persistenced --user nvidia-persistenced --verbose
ExecStopPost=/bin/rm -rf /var/run/nvidia-persistenced

[Install]
WantedBy=multi-user.target
EOF
	sl_run systemctl daemon-reload
	if [[ "$SL_DRY_RUN" == 1 ]] || modprobe nvidia 2>/dev/null; then
		sl_run systemctl enable --now nvidia-persistenced
	else
		sl_run systemctl enable nvidia-persistenced
		sl_warn "the nvidia module does not load yet (new kernel?): reboot, then re-run this script"
	fi
}

# --- 5. Docker and the NVIDIA Container Toolkit ---------------------------------------
phase_docker() {
	sl_install_docker
	sl_docker_daemon_json
	sl_add_key https://nvidia.github.io/libnvidia-container/gpgkey \
		/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg "$NVIDIA_CTK_KEY_FPR"
	# "$(ARCH)" is expanded by apt, not by the shell.
	sl_write_file /etc/apt/sources.list.d/nvidia-container-toolkit.list 0644 <<'EOF'
deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://nvidia.github.io/libnvidia-container/stable/deb/$(ARCH) /
EOF
	sl_run apt-get update
	if [[ "$NCT_VERSION" == latest ]]; then
		sl_apt_install nvidia-container-toolkit
	else
		sl_apt_install "nvidia-container-toolkit=$NCT_VERSION" "nvidia-container-toolkit-base=$NCT_VERSION" \
			"libnvidia-container-tools=$NCT_VERSION" "libnvidia-container1=$NCT_VERSION"
	fi
	sl_run nvidia-ctk runtime configure --runtime=docker
	sl_run systemctl restart docker
	sl_run install -d -m 0755 /var/run/cdi
	if [[ "$SL_DRY_RUN" == 1 ]] || nvidia-smi -L >/dev/null 2>&1; then
		sl_run nvidia-ctk cdi generate --output=/var/run/cdi/nvidia.yaml
	else
		sl_warn "no working driver yet: CDI spec not generated (nvidia-cdi-refresh does it after the reboot)"
	fi
	if [[ "$SL_DRY_RUN" == 1 ]] || systemctl list-unit-files nvidia-cdi-refresh.path >/dev/null 2>&1; then
		sl_run systemctl enable --now nvidia-cdi-refresh.path
	fi
}

# --- 7. brainctl ---------------------------------------------------------------------------
# Needs the internet once (PyPI); a failure here is reported, not fatal, and the self-check
# shows it. Re-running is cheap: uv is reinstalled only if the version differs, and
# `uv sync --frozen` changes nothing when .venv already matches uv.lock.
phase_brainctl() {
	local req
	if [[ ! -f "$REPO_DIR/pyproject.toml" || ! -f "$REPO_DIR/uv.lock" ]]; then
		sl_warn "no repo checkout around $SL_VM_DIR: brainctl skipped (clone the repo to /opt/selflearning and re-run)"
		return 0
	fi
	sl_apt_install python3-venv
	if [[ "$SL_DRY_RUN" == 1 || "$("$UV_DIR/bin/uv" --version 2>/dev/null | awk '{print $2}')" != "$UV_VERSION" ]]; then
		req="$(mktemp)"
		printf 'uv==%s --hash=sha256:%s\n' "$UV_VERSION" "$UV_WHEEL_SHA256" >"$req"
		if ! sl_run python3 -m venv "$UV_DIR" ||
			! sl_run "$UV_DIR/bin/pip" install --disable-pip-version-check --no-cache-dir \
				--only-binary=:all: --require-hashes -r "$req"; then
			rm -f -- "$req"
			sl_warn "could not install uv $UV_VERSION from PyPI (is an update window open?); brainctl not set up"
			return 0
		fi
		rm -f -- "$req"
	fi
	sl_run ln -sfn "$UV_DIR/bin/uv" /usr/local/bin/uv
	# Ubuntu's Python 3.12, never a downloaded one; only brainctl's dependencies (no dev group).
	if ! sl_run env UV_PYTHON_DOWNLOADS=never "$UV_DIR/bin/uv" sync --project "$REPO_DIR" \
		--frozen --no-dev --python /usr/bin/python3; then
		sl_warn "uv sync failed in $REPO_DIR (is an update window open?); brainctl not set up"
		return 0
	fi
	sl_run ln -sfn "$REPO_DIR/.venv/bin/brainctl" /usr/local/bin/brainctl
}

# --- 9. self-check -------------------------------------------------------------------------
self_check() {
	local v name pm ctk f bad kmod ulib
	if name="$(nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null | head -n1)" && [[ -n "$name" ]]; then
		sl_pass "nvidia-smi in the VM: $name"
	else
		sl_fail "nvidia-smi in the VM (driver not loaded? reboot and re-run)"
	fi
	v="$(nvidia-smi --query-gpu=driver_version --format=csv,noheader 2>/dev/null | head -n1 || true)"
	if [[ -n "$v" ]] && sl_version_ge "$v" 580; then sl_pass "NVIDIA driver $v (R580+)"; else sl_fail "NVIDIA driver '${v:-none}' (want R580+)"; fi
	# The loaded kernel module and the installed user-space libraries must be one version;
	# they differ after a driver update without a reboot.
	kmod="$(grep -oE '[0-9]{3}\.[0-9]+(\.[0-9]+)?' /proc/driver/nvidia/version 2>/dev/null | head -n1 || true)"
	ulib="$(find /usr/lib/x86_64-linux-gnu -maxdepth 1 -name 'libnvidia-ml.so.*.*' -printf '%f\n' 2>/dev/null |
		sed 's/^libnvidia-ml\.so\.//' | sort -V | tail -n1 || true)"
	if [[ -z "$kmod" ]]; then
		sl_fail "NVIDIA kernel module not loaded (/proc/driver/nvidia/version missing): reboot, then --check-only"
	elif [[ "$kmod" == "$ulib" ]]; then
		sl_pass "NVIDIA kernel module and libraries match ($kmod)"
	else
		sl_fail "NVIDIA kernel module $kmod but libraries ${ulib:-missing}: the driver changed without a reboot; reboot, then --check-only"
	fi
	if apt-config dump 2>/dev/null | grep -q '^APT::Periodic::Unattended-Upgrade "0";'; then
		sl_pass "no automatic upgrades (driver and kernel change only in your update windows)"
	else
		sl_fail "automatic upgrades are on: a driver update would break CUDA until a reboot (re-run this script)"
	fi
	pm="$(nvidia-smi --query-gpu=persistence_mode --format=csv,noheader 2>/dev/null | head -n1 || true)"
	if [[ "$pm" == Enabled ]]; then sl_pass "persistence mode on (nvidia-persistenced)"; else sl_fail "persistence mode '${pm:-unknown}' (systemctl status nvidia-persistenced)"; fi
	sl_check_docker
	ctk="$(nvidia-ctk --version 2>/dev/null | awk '/version/ {print $NF; exit}' || true)"
	ctk="${ctk#v}"
	if [[ -n "$ctk" ]] && sl_version_ge "$ctk" "$NCT_MIN"; then sl_pass "NVIDIA Container Toolkit $ctk (>= $NCT_MIN)"; else sl_fail "NVIDIA Container Toolkit '${ctk:-missing}' (want >= $NCT_MIN)"; fi
	if nvidia-ctk cdi list 2>/dev/null | grep -q 'nvidia.com/gpu=all'; then sl_pass "CDI spec lists nvidia.com/gpu=all"; else sl_fail "CDI spec (nvidia-ctk cdi generate --output=/var/run/cdi/nvidia.yaml)"; fi
	if timeout 600 docker run --rm --gpus all "$CUDA_IMAGE" nvidia-smi >/dev/null 2>&1; then
		sl_pass "docker run --gpus all $CUDA_IMAGE nvidia-smi"
	else
		sl_fail "docker run --rm --gpus all $CUDA_IMAGE nvidia-smi (needs the image: open an update window)"
	fi
	if timeout 300 docker run --rm --device nvidia.com/gpu=all "$CUDA_IMAGE" nvidia-smi -L >/dev/null 2>&1; then
		sl_pass "docker run --device nvidia.com/gpu=all (CDI) nvidia-smi -L"
	else
		sl_fail "docker run --device nvidia.com/gpu=all (CDI)"
	fi
	sl_check_chrony
	bad=0
	for v in "$SRV/models/hf" "$SRV/models/gguf" "$SRV/adapters" "$SRV/corpus" "$SRV/data" "$SRV/zim" "$SRV/run"; do
		[[ -d "$v" ]] || bad=1
	done
	if ((bad)); then sl_fail "directories under $SRV"; else sl_pass "directories under $SRV"; fi
	for v in "${DISK_ORDER[@]}"; do
		if [[ -n "$(disk_by_serial "$v")" ]]; then
			if mountpoint -q "${DISK_MOUNT[$v]}"; then sl_pass "disk $v mounted on ${DISK_MOUNT[$v]}"; else sl_fail "disk $v not mounted on ${DISK_MOUNT[$v]} (--format-disks?)"; fi
		fi
	done
	if [[ -z "$(disk_by_serial sl-docker)" ]]; then
		sl_fail "no sl-docker disk: Docker's images would fill the system disk (on the host: qm set 101 --scsi6 local-zfs:200,iothread=1,discard=on,ssd=1,serial=sl-docker,backup=0, then re-run with --format-disks)"
	elif mountpoint -q /var/lib/docker && mountpoint -q /var/lib/containerd; then
		sl_pass "Docker and containerd data on the sl-docker disk ($(df -h --output=avail "$DOCKER_DISK" 2>/dev/null | tail -n1 | tr -d ' ') free)"
	else
		sl_fail "/var/lib/docker or /var/lib/containerd is not on the sl-docker disk (see the warnings of the last run)"
	fi
	bad=0
	[[ "$(stat -c %a "$ETC/secrets" 2>/dev/null)" == 700 ]] || bad=1
	for v in "${LLAMA_SERVERS[@]}"; do
		f="$ETC/secrets/llama-$v.key"
		[[ -s "$f" && "$(stat -c %a "$f")" == 600 ]] || bad=1
	done
	if ((bad)); then sl_fail "secrets in $ETC/secrets (0700, keys 0600)"; else sl_pass "secrets in $ETC/secrets (0700, ${#LLAMA_SERVERS[@]} llama-server keys 0600)"; fi
	if nft list table inet sl_tailscale_guard >/dev/null 2>&1 && systemctl is-enabled --quiet sl-tailscale-guard.service 2>/dev/null; then
		sl_pass "Tailscale guard loaded and enabled (no new connections out through tailscale0)"
	else
		sl_fail "Tailscale guard: table inet sl_tailscale_guard not loaded or sl-tailscale-guard.service not enabled"
	fi
	sl_check_tailscale tag:sl-brain 1
	if [[ -f "$REPO_DIR/uv.lock" ]]; then
		sl_check "brainctl ($REPO_DIR/.venv, uv $UV_VERSION): brainctl versions" /usr/local/bin/brainctl versions
	fi
	if [[ -n "$NUT_SERVER" ]]; then
		sl_check "NUT: ups@$NUT_SERVER answers" upsc "ups@$NUT_SERVER" ups.status
	fi
	if [[ -e /var/run/reboot-required ]]; then
		sl_skip "a reboot is pending (/var/run/reboot-required): reboot and run --check-only"
	fi
}

if ((!CHECK_ONLY)); then
	phase_base
	phase_no_auto_upgrades
	sl_setup_chrony "$NTP_SERVER" "$([[ -n "$NTP_SERVER" ]] && echo 0 || echo 1)"
	phase_disks
	phase_dirs
	phase_secrets
	phase_driver
	phase_docker
	phase_brainctl
	if [[ -n "$NUT_SERVER" ]]; then sl_setup_nut_client "$NUT_SERVER" "$NUT_PWFILE"; fi
	# Always, so it is in place before Tailscale (tailscaled requires it).
	sl_setup_tailscale_guard
	if ((WITH_TAILSCALE)); then sl_setup_tailscale sl-brain "$TS_AUTHKEY_FILE" tag:sl-brain; fi
fi
if [[ "$SL_DRY_RUN" == 1 ]]; then
	sl_info "dry run: nothing changed"
	exit 0
fi
self_check
sl_report
