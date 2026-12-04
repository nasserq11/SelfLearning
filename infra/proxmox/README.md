# The Proxmox kit (milestone M0)

This folder turns your spare PC into SelfLearning's home: a Proxmox VE 9 host on a ZFS mirror
with three VMs (`brain` with the GPU, `governor`, `sandbox`), private bridges between them, a
firewall, a UPS watch, backups and a kill switch. The VM-side scripts are in [`../vm`](../vm).
Read [docs/PLAN.md](../../docs/PLAN.md) sections 2 and 13 first; this guide is the "PC" half of M0.

Work through the steps in order. Every step says how to check it worked. Budget an evening for
steps 1-8 and another for 9-17.

## Conventions

- **Changing existing host files needs `--apply`.** `setup-host.sh`, `setup-vfio.sh`,
  `setup-networks.sh`, `setup-nut.sh` and `setup-firewall.sh` only show what they would do unless
  you add `--apply`, and back up every file they replace to
  `/var/backups/selflearning/<UTC time>/<original path>`.
- **Creating new things runs directly** and accepts `--dry-run`: `create-*-vm.sh`,
  `fetch-cloud-image.sh`, `setup-governor-token.sh`, the VM bootstrap scripts.
- **Settings:** [`defaults.env`](defaults.env), overridden by environment variables, overridden by
  `/etc/selflearning/proxmox.env` on the host (written by `setup-host.sh`), overridden by flags.
- **Re-running is safe.** Scripts skip what is already done; `create-*-vm.sh` never touches an
  existing VM.
- All scripts run as root on the host (or with `sudo` in a VM) and print `--help`.

| File | What it does |
|---|---|
| `inventory.sh` (+ `lib/inventory.py`) | hardware report; writes `config/tier.yaml` (`--host`, then `--vm` in the brain) |
| `setup-host.sh` | no-subscription repository, tools, ZFS ARC 3 GiB, chrony for the VMs, installs `sl-kill`/`sl-fw` and the units that close update windows |
| `setup-vfio.sh` | IOMMU kernel options, vfio modules, binds every function of the GPU, blacklists nvidia/nouveau |
| `setup-networks.sh` | bridges `govlink`, `examlink`, `sbxvlan` (no uplinks) |
| `fetch-cloud-image.sh` | Ubuntu 24.04 and Debian 13 cloud images, checksum (and signature) checked |
| `create-{brain,governor,sandbox}-vm.sh` | the three VMs (`qm create`) |
| `setup-nut.sh` | NUT for the UPS: clean shutdown at 30 %, events for the VMs |
| `setup-governor-token.sh` | the governor's Proxmox user and token: snapshot, back up, stop, start the brain only |
| `setup-firewall.sh` + `firewall/*.fw.in` | Proxmox firewall for the host and the three VMs, with automatic rollback |
| `sl-fw` | update windows (they close by themselves, also across a reboot), iPhone relay, LAN access to face, address-set refresh |
| `sl-kill`, [`KILLSWITCH.md`](KILLSWITCH.md) | the kill switch |

## What you need

- The PC: NVIDIA GPU (12-16 GB), 64 GB+ RAM, **two NVMe SSDs** (2 TB each recommended, 1 TB
  minimum) for the ZFS mirror, and a **separate disk** (or a NAS) for Proxmox Backup Server.
- A USB stick for the Proxmox VE 9.x installer (`proxmox-ve_9.*.iso` from proxmox.com, checked
  against its published SHA256).
- Your laptop with an SSH key (`~/.ssh/id_ed25519.pub`; `ssh-keygen -t ed25519` if you have none).
- Optional but recommended: a UPS with USB, and a Tailscale account.
- The rating of your power supply (it goes into `config/tier.yaml` as `psu_watts`; a used RTX 3090
  later wants 850 W or more).
- Pick, before you start: the host's LAN address, two free LAN addresses for the brain and the
  governor (outside your router's DHCP range, or DHCP reservations), e.g. `.10`, `.51`, `.52`.

## 1. Look at the hardware (optional, before wiping Windows)

Boot an Ubuntu 24.04 live USB on the PC, open a terminal and run the inventory without writing
anything:

```bash
sudo apt install -y git pciutils dmidecode   # live session only
git clone https://github.com/nasserq11/selflearning.git   # needs your GitHub login (private repo)
sudo ./selflearning/infra/proxmox/inventory.sh --host --print
```

It lists the GPU and its PCI address, PCIe link and slots, CPU (and whether VT-x/AMD-V is on), RAM
modules, disks and the IOMMU groups. "IOMMU NOT enabled" is normal until step 2. The real run is in
step 5, on the Proxmox host.

## 2. BIOS / UEFI settings

Names differ by board; look in the manual for the equivalents.

| Setting | Value | Why |
|---|---|---|
| Boot mode | **UEFI**, **CSM off** (no legacy boot) | the brain VM uses OVMF; Proxmox boots from the ZFS mirror's ESPs |
| Intel VT-x / AMD SVM ("AMD-V") | **on** | virtual machines |
| Intel VT-d / AMD IOMMU ("AMD-Vi") | **on** (not "Auto") | GPU passthrough |
| Above 4G decoding | **on** | needed for large GPU memory windows |
| Resizable BAR | **on** (off only if the VM fails to start with the GPU) | better GPU access; the inventory reads the BAR size |
| Primary display / initial display output | **iGPU** if the CPU has one | the host keeps a console; the NVIDIA card stays free for the brain |
| Restore on AC power loss | **power on** | the box comes back by itself after a power cut (UPS step) |
| Secure Boot | off is simplest | with it on, Proxmox uses GRUB instead of systemd-boot; both work here (`setup-vfio.sh` asks the firmware which one it started) |
| Fan / power profile | default | GPU power is limited later by gpu-steward |

Without an iGPU the NVIDIA card shows the boot screen; that is fine, but after step 5 the host
console stays blank: manage the host over SSH and the web UI.

## 3. Install Proxmox VE 9.x on a ZFS mirror

1. Boot the installer, choose **Install Proxmox VE (Graphical)**.
2. **Target harddisk → Options:** Filesystem **zfs (RAID1)**; select **only the two NVMe disks**
   (never the backup disk). Advanced: `ashift 12`, `compress on`, `checksum on`, `copies 1`;
   set **ARC max size 3072** MiB if the field is offered (step 4 enforces it anyway).
3. Country, time zone, keyboard; a strong root password and your e-mail.
4. **Network:** the LAN NIC, a **static** address (e.g. `192.168.1.10/24`), gateway and DNS of
   your router, hostname as an FQDN (e.g. `pve.home.arpa`).
5. Install, remove the stick, reboot. Open `https://<host>:8006` and log in as `root` (realm PAM).

Check: `zpool status rpool` shows `mirror-0` with both NVMe disks `ONLINE`.

## 4. Host basics

Copy the repository to the host (from your laptop):

```bash
rsync -a --exclude .git selflearning/ root@<host>:/root/selflearning/
scp ~/.ssh/id_ed25519.pub root@<host>:/root/.ssh/selflearning_admin.pub
ssh root@<host>
cd /root/selflearning/infra/proxmox
./setup-host.sh            # read the plan
./setup-host.sh --apply
apt-get dist-upgrade       # never plain "apt upgrade" on Proxmox
reboot                     # if a new kernel arrived
```

`setup-host.sh` disables the enterprise repositories (`Enabled: no` in `pve-enterprise.sources`
and `ceph.sources`; they need a subscription), adds `pve-no-subscription` in
`/etc/apt/sources.list.d/proxmox.sources`, installs `pciutils dmidecode gnupg curl python3 chrony
efibootmgr`, limits the ZFS ARC to 3 GiB (`/etc/modprobe.d/zfs.conf`: `zfs_arc_max=3221225472`,
`zfs_arc_min=1073741824`; applied now and in the initramfs, because the root is on ZFS), lets
chrony serve time to the LAN (`/etc/chrony/conf.d/selflearning.conf`), installs `sl-kill` and
`sl-fw` to `/usr/local/sbin` together with the units that close update windows on time
(`sl-fw install-units`, see step 16), and writes `/etc/selflearning/proxmox.env`.

**Edit `/etc/selflearning/proxmox.env` now:** set `SL_BRAIN_LAN` and `SL_GOVERNOR_LAN` to the two
fixed addresses (CIDR form, e.g. `192.168.1.51/24`) and, if you like, `SL_ADMIN_CIDR` to your
laptop's address. **Check `SL_LAN_DNS`:** it is the resolver this host uses (the first IPv4
`nameserver` in `/etc/resolv.conf`, else the gateway). The brain and governor get it through
cloud-init and the firewall lets them send DNS only there, so it must be a resolver that answers
them (a router, a Pi-hole or AdGuard on your LAN, or a public one). Change it before creating the
VMs if your network's DNS is somewhere else.

Check: `cat /sys/module/zfs/parameters/zfs_arc_max` prints `3221225472`; `chronyc tracking` shows
`Leap status : Normal`; the web UI no longer warns about the enterprise repository on updates.

## 5. IOMMU and vfio: hand the GPU to the brain

```bash
./setup-vfio.sh              # shows the card's functions, ids and every file it would write
./setup-vfio.sh --apply      # then reboot
```

What it does (from the Proxmox admin guide, "PCI(e) Passthrough"):

- **Kernel command line.** Intel: `intel_iommu=on iommu=pt` (on by default since kernel 6.8, stated
  anyway); AMD: `iommu=pt` (AMD-Vi is on by default). With **systemd-boot** (ZFS on UEFI without
  Secure Boot) the line lives in `/etc/kernel/cmdline` and `proxmox-boot-tool refresh` applies it;
  with **GRUB** (Secure Boot on, or legacy BIOS) it is `GRUB_CMDLINE_LINUX_DEFAULT` in
  `/etc/default/grub` plus `update-grub` and `proxmox-boot-tool refresh` for the mirror's ESPs.
  `proxmox-boot-tool status` says "booted with uefi" for both UEFI cases, so the script first asks
  the firmware which loader it started (`efibootmgr -v`: the `BootCurrent` entry is
  `systemd-bootx64.efi`, or `grubx64.efi`/`shimx64.efi`), as the admin guide recommends, then reads
  the per-ESP lines of `proxmox-boot-tool status` ("configured with: grub" or "uefi"). It prints
  what it decided and why; `--bootloader` overrides it.
- **Modules:** `/etc/modules-load.d/vfio.conf` loads `vfio`, `vfio_iommu_type1`, `vfio_pci`.
- **Binding by id:** `/etc/modprobe.d/vfio.conf` has `options vfio-pci ids=<GPU>,<HDMI audio>[,<USB-C>]
  disable_vga=1` (every function of the card) and `softdep` lines so vfio-pci claims them before
  `nouveau`, `nvidia`, `snd_hda_intel` or `xhci_pci` can.
- **Blacklist:** `/etc/modprobe.d/blacklist-nvidia-host.conf`: the host never loads nouveau or nvidia.
- `update-initramfs -u -k all`, then `proxmox-boot-tool refresh` or `update-grub`.

After the reboot, check:

```bash
cat /proc/cmdline                          # contains iommu=pt (else the bootloader was misjudged)
lspci -nnk -s 01:00                        # "Kernel driver in use: vfio-pci" on every function
dmesg | grep -e DMAR -e IOMMU -e AMD-Vi    # IOMMU / interrupt remapping enabled
./inventory.sh --host                      # writes ../../config/tier.yaml; "GPU group is isolated"
pvesh get /nodes/$(hostname)/hardware/pci --pci-class-blacklist ""
```

**IOMMU groups.** The GPU may share its group only with its own functions and PCI bridges. If the
inventory says "NOT isolated", move the card to another x16 slot (often the one wired to the CPU),
update the BIOS, and check the IOMMU setting is "Enabled", not "Auto". The ACS override patch is not
used here: it weakens the isolation the sandbox design relies on.

Open `config/tier.yaml` and set `psu_watts:` to your power supply's rating; re-runs keep it.

If the report warns that the card looks older than Turing (compute capability below 7.5: Pascal
or Volta), stop and tell Claude: the trainer images have no kernels for it (torch 2.14.1 for
CUDA 13.0 starts at 7.5), and `inventory.sh --vm` will stop on it (docs/M0-RUNBOOK.md, step 12).

## 6. Networks

```bash
./setup-networks.sh            # shows the three stanzas
./setup-networks.sh --apply    # backs up /etc/network/interfaces, appends, ifreload -a
```

| Bridge | Plan name | Who is on it | Addresses |
|---|---|---|---|
| `vmbr0` | LAN | host, brain, governor (sandbox only during update windows) | your LAN |
| `govlink` | gov-link | brain, governor | brain 10.66.1.10, governor 10.66.1.20 |
| `examlink` | exam-link | brain, governor | brain 10.66.2.10, governor 10.66.2.20 |
| `sbxvlan` | sandbox-vlan | brain, governor, sandbox | brain 10.66.3.10, governor 10.66.3.20, sandbox 10.66.3.30 |

**Why bridges without uplinks rather than VLAN tags:** `bridge-ports none` means the traffic has no
physical port to leave by, even if a firewall rule is wrong, and no switch has to be configured. A
VLAN-aware `vmbr0` would carry tagged frames onto your LAN, where a misconfigured switch could pass
them on. All three VMs are on this one host, so tags add nothing. The host has no address on these
bridges (and IPv6 is switched off on them), so it never routes between them. The hyphens of the
plan's names are dropped because the Proxmox network API only accepts `[a-z][a-z0-9_]` names.

Check: `ip -br link | grep -E 'govlink|examlink|sbxvlan'` shows three bridges, `UP` or `UNKNOWN`.

## 7. Cloud images

```bash
./fetch-cloud-image.sh all
```

Ubuntu 24.04 (`noble-server-cloudimg-amd64.img`): checked against `SHA256SUMS`, whose OpenPGP
signature is checked with Ubuntu's cloud image key `D2EB 4462 6FDD C30B 513D 5BB7 1A5D 6C4C 7DB8 7C81`
(fetched over HTTPS and compared by fingerprint). Debian 13 (`debian-13-genericcloud-amd64.qcow2`):
checked against `SHA512SUMS` from the same HTTPS server. Both land in `/var/lib/vz/template/iso/`.

## 8. Create the VMs

```bash
./create-governor-vm.sh --dry-run        # read the qm commands
./create-governor-vm.sh                  # LAN address from SL_GOVERNOR_LAN
./create-sandbox-vm.sh
./create-brain-vm.sh                     # finds the GPU; --gpu 0000:01:00 if there are several
```

| VM | id | System | CPU / RAM | Disks | NICs | Start order |
|---|---|---|---|---|---|---|
| governor | 102 | Debian 13, q35, SeaBIOS | 2 vCPU (2-4) / 6 GB (6-8) | 40 GB | LAN, govlink, examlink, sbxvlan | 1 (first up, last down) |
| sandbox | 103 | Debian 13, q35, SeaBIOS | 2 / 4 GB | 24 GB | sbxvlan; unplugged update uplink on LAN | 2 |
| brain | 101 | Ubuntu 24.04, **q35 + OVMF** (EFI disk, Secure Boot keys not enrolled) | **14 vCPU** (12-16; fewer if the host has fewer CPU threads, see below), **44 GB**, CPU type host, **ballooning off** | system 64 GB + 6 data disks | LAN, govlink, examlink, sbxvlan | 3 (last up, first down) |

Every VM: CPU type `host`, `virtio-scsi-single` with an IO thread, TRIM and SSD emulation per disk,
cloud-init (user `sl` with your key, no password, no automatic upgrade), serial console
(`qm terminal <id>`), QEMU guest agent, the Proxmox firewall flag on every NIC, autostart on.

**vCPUs.** Proxmox refuses to start a VM with more vCPUs than the host has CPU threads ("MAX n
vcpus allowed per VM on this node"). `create-brain-vm.sh` checks that before it creates the VM: with
the default 14 on, say, a 6-core/12-thread CPU it gives the brain 12 and says so; an explicit
`--cores` above the host's threads stops it.

**Brain data disks** (thin ZFS volumes; `--disk-profile 1tb` for 1 TB NVMe disks):

| Disk | Serial | Mounted at (in the VM) | 2 TB profile | 1 TB profile | In PBS backups |
|---|---|---|---|---|---|
| scsi0 | - | `/` (OS) | 64 GB | 48 GB | yes |
| scsi1 | `sl-pg` | `/srv/selflearning/data/postgres` | 128 GB | 64 GB | yes |
| scsi2 | `sl-pgbr` | `/srv/selflearning/data/pgbackrest` | 192 GB | 96 GB | yes |
| scsi3 | `sl-models` | `/srv/selflearning/models` (`hf/`, `gguf/`) | 256 GB | 128 GB | no (`backup=0`; re-downloaded by hash) |
| scsi4 | `sl-corpus` | `/srv/selflearning/corpus` and `/srv/selflearning/adapters` | 256 GB | 128 GB | yes |
| scsi5 | `sl-zim` | `/srv/selflearning/zim` | 160 GB | 96 GB | no (`backup=0`) |
| scsi6 | `sl-docker` | `/var/lib/docker` and `/var/lib/containerd` (bind mounts) | 200 GB | 120 GB | no (`backup=0`; images are rebuilt from the lock) |

**Why Docker has its own disk.** A fresh Docker 29 uses the containerd image store, which keeps
every image layer twice (compressed and unpacked) under `/var/lib/containerd`, apart from Docker's
own `/var/lib/docker` (Docker docs, "containerd image store", "Disk space usage"). The five M0 images
(the CUDA devel build stage, torch with its CUDA libraries) take 40-50 GB, more than the 1 TB
profile's whole system disk. The images are rebuilt from the lock, so the disk is not backed up:
anything that must survive lives under `/srv/selflearning` (bind mounts), never in a named Docker
volume.

The Postgres volume gets the OpenZFS default `volblocksize` of 16K, which the design asks for
(check: `qm config 101 | grep '^scsi1'` names the volume, then
`zfs get volblocksize rpool/data/<that volume>`).

**GPU passthrough:** `hostpci0: 0000:01:00,pcie=1`. Leaving out the function number passes every
function of the card (GPU, HDMI audio, USB-C) together. No `x-vga`: the GPU is headless, the VM's
console is the serial port.

## 9. Bootstrap the governor

```bash
# from your laptop
scp -r selflearning/infra/vm sl@<governor>:
ssh sl@<governor> sudo ./vm/bootstrap-governor.sh --ntp-server <host LAN address>
```

Installs updates, chrony, Docker Engine 29.x and the Compose v5 plugin (Docker's apt repository,
key fingerprint `9DC8 5822 9FC7 DD38 854A E2D8 8D81 803C 0EBF CD88` checked, majors pinned in
`/etc/apt/preferences.d/selflearning-docker`), `minisign`, `age`, Python 3, the `signer` system user
with a private home `/var/lib/sl-signer` (0700; the signing key goes there in M4a), and
`/srv/selflearning/{data,run,exam,audit,artifacts}`. It ends with PASS/FAIL lines.

## 10. Bootstrap the sandbox

The sandbox has no LAN address. You reach it through the governor (`ssh -J`), and it reaches the
internet only through its **update uplink**, a second NIC that is unplugged except during an update
window:

```bash
sl-fw window open sandbox                       # on the host: plugs the uplink in (closes after 60 min)
scp -r -J sl@<governor> selflearning/infra/vm sl@10.66.3.30:
ssh -J sl@<governor> sl@10.66.3.30 sudo ./vm/bootstrap-sandbox.sh
sl-fw window close sandbox                      # on the host
```

The bootstrap brings the uplink up with DHCP, installs Docker and gVisor `runsc` (gVisor's apt
repository, key `6F1D F85E 3A71 C249 18E7 27D5 6FC6 D554 E32B D943` checked), registers `runsc` as a
Docker runtime with `--platform=systrap` (no nested virtualization), runs a test container under
runsc with `--network=none` (it must show the gVisor kernel and have no network), loads the nftables
egress filter (`table inet sl_egress`: nothing leaves the VM except replies and loopback), installs
`sl-uplink`, takes the uplink down and proves `https://deb.debian.org` is unreachable.

Later updates: `sl-fw window open sandbox`, then in the sandbox `sudo sl-uplink up`, `sudo apt-get
update && sudo apt-get full-upgrade`, `sudo sl-uplink down`, then `sl-fw window close sandbox`.

## 11. Bootstrap the brain

```bash
ssh sl@<brain>
sudo apt-get update && sudo apt-get install -y git
# A read-only deploy key (GitHub: repository Settings > Deploy keys, "Allow write access" OFF).
# Port 443 so it also works in an update window, which only opens HTTP and HTTPS.
ssh-keygen -t ed25519 -N '' -f ~/.ssh/selflearning_deploy && cat ~/.ssh/selflearning_deploy.pub
sudo git -c core.sshCommand="ssh -i $HOME/.ssh/selflearning_deploy" clone \
  ssh://git@ssh.github.com:443/nasserq11/selflearning.git /opt/selflearning
sudo /opt/selflearning/infra/vm/bootstrap-brain.sh --format-disks --ntp-server <host LAN address>
sudo reboot
sudo /opt/selflearning/infra/vm/bootstrap-brain.sh --check-only
```

`bootstrap-brain.sh` does, in order: updates and the full generic kernel; automatic upgrades
switched off (below); chrony from the host; the six data disks, found by serial, formatted **only
if blank** and only with `--format-disks`, and mounted (empty mount points are made immutable so
nothing lands on the system disk if a data disk is missing; the `sl-docker` disk is bind-mounted at
`/var/lib/docker` and `/var/lib/containerd` before Docker is installed, and a drop-in keeps docker
and containerd from starting without it); the directories
`/srv/selflearning/{models/hf,models/gguf,adapters,corpus,data,zim,run}`;
`/etc/selflearning/secrets` (0700) with one API key per llama-server (`llama-llm-main.key`,
`llama-llm-eval.key`, `llama-llm-night.key`, `llama-embed.key`, `llama-llm-judge.key`, 0600, made
here and never committed) and a placeholder for the ntfy token; and `brainctl`: uv 0.11.32 from PyPI,
checked by its sha256, in `/opt/sl-uv`, then `uv sync --frozen --no-dev` in `/opt/selflearning`
(pydantic and PyYAML only; the training stack lives in the images) and the links
`/usr/local/bin/uv` and `/usr/local/bin/brainctl`. Run it as `sudo brainctl ...` (it drives Docker
and writes to `/srv/selflearning/run` and `config/`). Last, the Tailscale guard (step 15), so it is
in place before Tailscale ever starts.

**Updates on the brain are deliberate.** Ubuntu's cloud image installs security updates by itself
(unattended-upgrades), and NVIDIA driver updates arrive that way too: the new libraries then no
longer match the loaded kernel module ("Failed to initialize NVML: Driver/library version
mismatch") and every CUDA program fails until a reboot. Holding only the driver packages would be
worse, because a kernel update would then come without its precompiled NVIDIA module. So the
bootstrap writes `/etc/apt/apt.conf.d/52selflearning-no-auto-upgrades`
(`APT::Periodic::Unattended-Upgrade "0"`) and disables `apt-daily-upgrade.timer`. Update the brain
by hand, everything together, in an update window, then reboot and check, as for any toolchain
change:

```bash
sl-fw window open brain --minutes 90                     # [host], once the firewall is on
sudo apt-get update && sudo apt-get full-upgrade && sudo reboot
sudo /opt/selflearning/infra/vm/bootstrap-brain.sh --check-only
sudo brainctl smoke-test --model qwen3.5-2b              # and, from M4, the golden run
```

**NVIDIA driver choice.** Ubuntu's own packages, branch **580-server** (R580, which the plan needs;
`--driver-branch 590` or newer also works), installed with `ubuntu-drivers install --gpgpu`: the
"-server" packages are NVIDIA's data-center branch with long support, `--gpgpu` installs them
headless (no X, no OpenGL) with **precompiled, signed kernel modules** (no DKMS build, no Secure Boot
key enrolment), and `nvidia-utils-580-server` adds `nvidia-smi`. The **open kernel modules**
(`580-server-open`) are chosen for Turing (RTX 20 / GTX 16) and newer: NVIDIA's default since R560
and the only option for RTX 50. Older cards (Pascal, Volta) get the proprietary modules; R580 is the
last branch for them, but the images do not support them (torch 2.14.1 for CUDA 13.0 starts at
compute capability 7.5; `inventory.sh --vm` stops). `--driver open|proprietary` overrides the
choice. Ubuntu's
`nvidia-persistenced` unit starts with `--no-persistence-mode`, so the script installs its own unit
with persistence on. The power limit is left alone; gpu-steward sets it from `capacity.yaml` (M4b).

**Containers:** Docker Engine 29.x and Compose v5 as for the governor, then the **NVIDIA Container
Toolkit 1.20.2** (NVIDIA's apt repository, key `C95B 321B 61E8 8C18 09C4 F759 DDCA E044 F796 ECB0`
checked; `--nct-version latest` for a newer one), `nvidia-ctk runtime configure --runtime=docker`,
and a CDI spec (`/var/run/cdi/nvidia.yaml`, kept fresh by `nvidia-cdi-refresh`).

The self-check prints PASS/FAIL for: `nvidia-smi` in the VM, driver R580+, the loaded NVIDIA module
and the installed libraries being one version, no automatic upgrades, persistence mode, Docker
29.x, Compose v5, runc >= 1.6.0, toolkit >= 1.20.2, the CDI spec,
`docker run --rm --gpus all nvidia/cuda:12.8.1-base-ubuntu24.04@sha256:133c... nvidia-smi`, the same
through CDI (`--device nvidia.com/gpu=all`), chrony, directories, mounts (Docker's data on the
`sl-docker` disk), secrets, the Tailscale guard, Tailscale's tag (once joined) and
`brainctl versions`.

Then fill in the GPU part of the tier file and bring it home, going through your laptop (the brain
never logs in to the host):

```bash
# laptop
scp root@<host>:/root/selflearning/config/tier.yaml . && scp tier.yaml sl@<brain>:
# brain
sudo install -m 0644 ~/tier.yaml /opt/selflearning/config/tier.yaml
sudo /opt/selflearning/infra/proxmox/inventory.sh --vm   # adds vram_mib, compute_capability, bf16, tier
# laptop
scp sl@<brain>:/opt/selflearning/config/tier.yaml selflearning/config/ && git -C selflearning add config/tier.yaml
```

Commit it on your laptop (the brain gets no write access to the repository). On a Turing card
(RTX 20, GTX 16, T4: compute capability 7.5) it says `bf16: false` and `lora_dtype: fp16`; the smoke
test then runs with fp16 (plan, M0). Anything older (Pascal, Volta) ends with `STOP` and exit
status 3: the file is written, but the images have no kernels for the card, so do not build them;
tell Claude (docs/M0-RUNBOOK.md, step 12).

**Passthrough must survive 5 reboots** (M0 "done when"): `for i in 1 2 3 4 5` reboot the brain
(`qm reboot 101` on the host) and run `nvidia-smi` in it after each boot.

**runc.** The plan pins runc >= 1.6.0. Docker's `containerd.io` package brings its own runc; on
2026-12-04 the newest one (2.4.2-4) still ships runc 1.5.3, so the self-check shows `FAIL runc`
until Docker publishes an update (`sudo apt-get update && sudo apt-get full-upgrade`, then
`--check-only`). Do not mix in a hand-installed runc; if you accept 1.5.3 for now, run the
self-check with `--runc-min 1.5.3` and note it in `docs/decisions/`.

## 12. UPS (NUT)

```bash
./setup-nut.sh                       # shows the configuration (installs nothing)
./setup-nut.sh --apply               # installs NUT and prints "nut-scanner -U": is the UPS found? which driver?
./setup-nut.sh --apply --driver <driver from the scan>   # only if the scan names another driver
```

The host runs the driver, `upsd` (on localhost and its LAN address) and `upsmon` as primary. "Low
battery" is redefined as **30 %** (`ignorelb` + `override.battery.charge.low = 30`; use
`--ups-low-battery` if your UPS cannot report its charge). At low battery the host shuts down, and
Proxmox stops the VMs in **reverse start order: brain first, then sandbox, governor last**, each with
its shutdown timeout (brain 180 s, sandbox 60 s, governor 120 s), then powers off.

The brain and governor run a **monitor-only** NUT client (power value 0: it never shuts the VM
down). After **2 minutes on battery** `upssched` writes `onbatt-2min` to
`/srv/selflearning/run/ups/state` and syslog; from M4b gpu-steward checkpoints the trainer and
stops it. Give the VMs the monitor password and re-run their bootstrap:

```bash
# laptop: fetch the monitor password and copy it into the brain and the governor
scp root@<host>:/root/selflearning-secrets/nut-monitor.password .
scp nut-monitor.password sl@<brain>: && scp nut-monitor.password sl@<governor>: && rm nut-monitor.password
# brain (the governor alike, with ./vm/bootstrap-governor.sh)
sudo /opt/selflearning/infra/vm/bootstrap-brain.sh --skip-upgrade \
  --nut-server <host LAN address> --nut-password-file ~/nut-monitor.password
```

**Drill (M0):** pull the UPS's mains plug. `upsc ups@localhost ups.status` shows `OB`; after 2 min
the brain's `/srv/selflearning/run/ups/state` says `onbatt-2min`. Plug back in (`online`). Once, let
it run down to 30 % and watch the ordered shutdown and the automatic power-on.

## 13. Proxmox Backup Server 4.x

PBS backs up all three VMs after each night (the governor triggers it from M4); the model and ZIM
disks are excluded (`backup=0`) because they are re-downloaded by hash.

**Option A, one box (simplest): PBS next to Proxmox VE, datastore on the separate disk.** Proxmox
notes that a backup server on the same machine does not survive the loss of that machine; add an
off-site copy later (a second PBS, or PBS's S3 datastore support) if you can.

```bash
cat > /etc/apt/sources.list.d/pbs.sources <<'EOF'
Types: deb
URIs: http://download.proxmox.com/debian/pbs
Suites: trixie
Components: pbs-no-subscription
Signed-By: /usr/share/keyrings/proxmox-archive-keyring.gpg
EOF
apt-get update && apt-get install -y proxmox-backup-server
proxmox-backup-manager disk list                       # find the backup disk, e.g. sda
proxmox-backup-manager disk fs create slbackup --disk sda --filesystem ext4 --add-datastore true
proxmox-backup-manager user create pve@pbs --password '<long random password>'
proxmox-backup-manager acl update /datastore/slbackup DatastoreBackup --auth-id pve@pbs
proxmox-backup-manager cert info | grep Fingerprint     # for the next command
pvesm add pbs pbs --server 127.0.0.1 --datastore slbackup --username pve@pbs \
  --fingerprint '<fingerprint>' --password '<the same password>'
```

With the **DatastoreBackup** role Proxmox VE (and the governor's token) can add backups but cannot
prune them; pruning and garbage collection run on the PBS side. In the PBS web UI
(`https://<host>:8007`): Datastore `slbackup` → Prune & GC → keep daily 14, weekly 8, monthly 6;
GC daily.

**Option B, a NAS or another machine:** install PBS 4 there (bare metal or a VM) and add it with
`pvesm add pbs pbs --server <address> ...` as above.

A baseline nightly job until the governor takes over (Datacenter → Backup, or):

```bash
pvesh create /cluster/backup --id sl-nightly --schedule '07:30' --storage pbs \
  --vmid 101,102,103 --mode snapshot --enabled 1
```

**Restore test (M0 "done when"):** back up the sandbox, restore it to a new id with its network
unplugged, boot, look, delete:

```bash
vzdump 103 --storage pbs --mode snapshot
pvesm list pbs | grep vm/103                               # pick the newest volume id
qmrestore <volume id> 999 --storage local-zfs --unique 1
qm set 999 --onboot 0 --net0 virtio,bridge=sbxvlan,link_down=1 --delete net1   # BEFORE the first start
qm start 999 && qm terminal 999                            # it boots; then:
qm stop 999 && qm destroy 999 --purge
```

Never start a restored copy before that `qm set`: `--unique` gives it new MAC addresses, but
cloud-init keeps the original's static addresses (a second 10.66.3.30 on sandbox-vlan), the restore
brings back its firewall file, and `onboot=1` would start it again after every host reboot. A
restored **brain** needs more, because it also carries the brain's LAN, gov-link, exam-link and
sandbox-vlan addresses, its Tailscale identity and the GPU:
`qm set 999 --onboot 0 --delete hostpci0,net1,net2,net3 --net0 virtio,bridge=sbxvlan,link_down=1`
before its first start, and never plug it back in.

## 14. The governor's Proxmox token

```bash
./setup-governor-token.sh --dry-run
./setup-governor-token.sh                  # --storage none if PBS is not set up yet
```

Creates the role `SLGovernorBrain` (`VM.Audit VM.Snapshot VM.Backup VM.PowerMgmt` on `/vms/101` only)
and `SLGovernorBackupStore` (`Datastore.AllocateSpace Datastore.Audit` on the PBS storage), the user
`slgovernor@pve` (no password) and the token `slgovernor@pve!brainctl` with privilege separation.
The secret is written to `/root/selflearning-secrets/governor-proxmox-api.env` (0600, with the host's
certificate fingerprint for pinning); copy it into the governor as
`/etc/selflearning/secrets/proxmox-api.env` and delete the host copy. What Proxmox cannot narrow:
`VM.Snapshot` also allows rollback and deleting snapshots, `VM.Backup` also allows restoring over the
brain, `VM.PowerMgmt` includes reboot and suspend. The brain itself gets no Proxmox credentials.

## 15. Tailscale (brain and governor)

The brain must never reach the governor (approval page, ntfy, SSH) or your other devices over
Tailscale; it talks to the governor on gov-link only. Two layers hold that, and the order matters:

1. **The tailnet policy, first.** Every device's Tailscale enforces it, so it holds even against a
   compromised brain. In the admin console (Access controls), merge the following into the policy
   file, and **delete the default rule that allows everything** (`{"action": "accept", "src":
   ["*"], "dst": ["*:*"]}`, or its newer form `"grants": [{"src": ["*"], "dst": ["*"], "ip":
   ["*"]}]`); while it is there, every device reaches every other one, the brain included. The
   first rule below keeps your own devices reaching each other; keep or add any other rules your
   devices need.

   ```jsonc
   {
     "tagOwners": {
       "tag:sl-brain":    ["autogroup:admin"],
       "tag:sl-governor": ["autogroup:admin"]
     },
     "acls": [
       // Your own devices keep reaching each other (instead of the default allow-all rule).
       {"action": "accept", "src": ["autogroup:member"], "dst": ["autogroup:self:*"]},
       // Your devices reach face and eeg on the brain, and SSH.
       {"action": "accept", "src": ["autogroup:member"], "dst": ["tag:sl-brain:22,8443,8444"]},
       // Your devices reach the approval page, ntfy and SSH on the governor.
       {"action": "accept", "src": ["autogroup:member"], "dst": ["tag:sl-governor:22,443,8080"]}
       // No rule has tag:sl-brain or tag:sl-governor as its source: neither VM may open a
       // connection to the other one or to any of your devices.
     ],
     "tests": [
       {"src": "tag:sl-brain", "deny": ["tag:sl-governor:22", "tag:sl-governor:443", "tag:sl-governor:8080"]},
       {"src": "tag:sl-governor", "deny": ["tag:sl-brain:22", "tag:sl-brain:8443"]}
     ]
   }
   ```

   The `tests` make the admin console refuse a later edit that would let the brain reach the
   governor.

2. **Join as tagged devices** (`tailscale up` prints a login URL; log in as yourself, a tag owner):

   ```bash
   # [brain]
   sudo /opt/selflearning/infra/vm/bootstrap-brain.sh --skip-upgrade --with-tailscale
   sudo tailscale up --hostname=sl-brain --advertise-tags=tag:sl-brain --accept-dns=false --ssh=false
   # [governor]
   sudo ./vm/bootstrap-governor.sh --skip-upgrade --with-tailscale
   sudo tailscale up --hostname=sl-governor --advertise-tags=tag:sl-governor --accept-dns=false --ssh=false
   ```

   A tagged device belongs to its tag rather than to you, so the policy above applies to it (and
   tagged devices get key expiry switched off by default). A machine that already joined untagged:
   admin console, Machines, the machine's menu, Edit ACL tags.

3. **The brain's own guard.** `bootstrap-brain.sh` always installs `sl-tailscale-guard.service`,
   which loads `table inet sl_tailscale_guard` (`infra/vm/files/sl-tailscale-guard.nft`) before
   tailscaled starts; tailscaled requires it, so it does not run without it. It drops every new
   connection leaving through `tailscale0`, from the VM itself and from containers, whatever the
   policy says; answers to your devices pass. Tailscale's own traffic (WireGuard, DERP, the
   control plane) leaves through the LAN NIC and is not affected.

PASS: `sudo /opt/selflearning/infra/vm/bootstrap-brain.sh --check-only` shows
`PASS  Tailscale connected as tag:sl-brain` and
`PASS  Tailscale guard: a new connection to sl-governor (100.x.y.z) is refused inside this VM`
(the governor's check shows `PASS  Tailscale connected as tag:sl-governor`). By hand, with the
governor's Tailscale address from `tailscale status`:

```bash
# [brain]: must print BLOCKED
timeout 5 bash -c 'exec 3<>/dev/tcp/<governor 100.x address>/22' && echo REACHABLE || echo BLOCKED
# [laptop]: must connect
ssh sl@<governor 100.x address>
```

Installed from Tailscale's apt repository with log uploads off (`--no-logs-no-support`) and the
fixed port 41641 the firewall expects.

## 16. Firewall

Do this after the bootstraps (the VMs needed the internet once) and once the brain and governor
have their fixed LAN addresses.

```bash
./setup-firewall.sh                   # shows every rendered file
./setup-firewall.sh --apply           # installs; the firewall switches on
#   open a NEW ssh session and reload the web UI, then:
./setup-firewall.sh --confirm         # otherwise everything is put back after 5 minutes
```

`--apply` first backs up every file it will replace and arms the rollback: `sl-fw-rollback.timer`
is a real, enabled systemd timer (a transient `systemd-run` timer would be lost in a reboot, while
the new rules are stored in `/etc/pve` and would come back). It then writes the files with the
datacenter firewall still off, checks them with `pve-firewall compile` (any warning aborts and
restores), switches the firewall on, installs `sl-fw`'s units and the hourly `sl-fw-sync.timer` and
runs it once. Your own access to the web UI and SSH from the LAN is Proxmox's built-in management
rule and stays.

- **Locked out?** Wait 5 minutes. Without a console (no iGPU, step 2), you can also power-cycle the
  PC: until you confirm, the rollback runs 5 minutes after every boot. At a console:
  `sh /var/backups/selflearning/sl-fw-rollback-latest.sh`, or `pve-firewall stop` (drops every
  Proxmox firewall rule until the service starts again).
- **`--confirm` knows what happened.** `/var/lib/selflearning/firewall/state` says `pending`,
  `confirmed`, `rolled-back` or `aborted`. `--confirm` cancels the rollback only while it is
  pending; if the rollback already ran it fails and says so (after a first install the firewall
  is then OFF): run `--apply` again. A new `--apply` refuses while one is still pending.

What the rules do (every VM: `policy_in DROP`, `policy_out DROP`, IP and MAC anti-spoofing on
every NIC with a fixed address; the rules are IPv4, so the VMs' IPv6 stays link-local):

| VM | Allowed in | Allowed out |
|---|---|---|
| sandbox | broker port (8700) from the brain and governor; SSH from the governor (your jump host) | nothing (replies only); update window: DNS (to whichever resolver it was given), HTTP, HTTPS on the uplink |
| governor | SSH from `sl_admin`; approval page (443) and ntfy (8080) from the LAN, but nothing from the brain's LAN address; ntfy and artifacts from the brain on gov-link | DNS to `SL_LAN_DNS`; NTP; Tailscale (control plane, DERP, direct UDP); the host's NUT and API (8006) ports; gov-link, exam-link and broker ports of the brain/sandbox; **ntfy.sh only with the relay on**; update window: DNS, HTTP, HTTPS |
| brain | SSH from `sl_admin`; probe, Postgres, NATS leaf, exporters from the governor on gov-link; llm-eval from the governor on exam-link; face/eeg from the LAN only if you opt in; nothing from the governor's LAN address | DNS to `SL_LAN_DNS` (the host's resolver by default); NTP and NUT to the host; Tailscale (inside the VM, new connections into the tailnet are dropped: step 15); ntfy and artifacts on the governor; the sandbox broker; update window: DNS, HTTP, HTTPS |
| host | its management access as Proxmox ships it, plus NTP and NUT from the brain and governor, the API (8006) from the governor, the PBS UI (8007) from `sl_admin`; everything else from the brain and governor is dropped | unchanged |

The brain's other internet access comes in M7 (the fetch proxy, its only route out), as one more
rule in `firewall/brain.fw.in`.

Tailscale and ntfy.sh have no fixed addresses, so `sl-fw sync` (hourly) resolves
`controlplane.tailscale.com`, `login.tailscale.com` and the DERP relays (from Tailscale's public DERP
map) into the IP set `sl_tailscale`, and `ntfy.sh` into `sl_ntfy_relay`. Addresses not seen for
7 days drop out; entries you add by hand stay.

**Update windows** (apt and Docker pulls, model downloads):

```bash
sl-fw window open brain --minutes 90    # brain | governor | sandbox | all; closes by itself
sl-fw window close brain
sl-fw status                            # what is open, until when, and whether the safety net is on
```

A window closes by itself even when things go wrong. `sl-fw` writes its deadline to
`/var/lib/selflearning/sl-fw/window-<vm>` and arms its closing timer before it opens anything.
`sl-fw-reconcile.timer` (every 10 minutes) closes any window that is past its deadline, any window
a failed close left open (the close retries), and any window opened outside `sl-fw` (ticked in the
web UI: no deadline). `sl-fw-boot.service` closes every window at boot, before the VMs start,
because the closing timer does not survive a reboot. The sandbox's uplink is unplugged with
`qm set --skiplock`, so a backup holding the VM's lock cannot keep it plugged in.
`setup-host.sh` installs these units (`sl-fw install-units`), and `sl-fw window open` reinstalls
them if they are missing.

**iPhone relay** (instant pushes on iOS through ntfy.sh, which sees only message ids and the
neutral preview): `sl-fw relay on` / `sl-fw relay off`. **face and eeg on the LAN** (default:
Tailscale only): `sl-fw lan-face on` / `off`. All changes are logged in `/var/log/sl-fw.log`; the
same rules can be ticked in the web UI (VM → Firewall, comments starting with `sl:`), but a window
ticked there has no deadline and is closed by the next check.

Ports marked provisional in `defaults.env` (broker, probe, ntfy, artifacts, exam) are fixed in
M1/M4a; change them in `/etc/selflearning/proxmox.env` and re-run `setup-firewall.sh --apply`.

## 17. Kill switch

See [KILLSWITCH.md](KILLSWITCH.md). In short: `sl-kill "reason"` on the host stops the brain and the
sandbox, turns their autostart off, disables the governor's Proxmox user, keeps the governor running
and logs to `/var/log/sl-kill.log`; `sl-kill --undo` makes them startable again without starting
them. Do the drill once now.

## M0 on the PC is done when

- [ ] `inventory.sh --host` and `--vm` have written `config/tier.yaml` (with `psu_watts`), committed
- [ ] passthrough survives 5 VM reboots; `nvidia-smi` works in the brain VM and in a container
- [ ] the bootstrap self-checks are all PASS (or the runc exception is recorded)
- [ ] a PBS backup restores into a scratch VM
- [ ] a UPS pull is seen by the brain after 2 minutes, and the 30 % shutdown is orderly
- [ ] chrony is synchronised on the host and in every VM; over Tailscale your devices reach the brain
  and the governor, and the brain reaches neither the governor nor your devices (step 15)
- [ ] `sl-kill` drill done
- [ ] `brainctl bench` has written `config/capacity.yaml` and 2B and 4B pass the smoke test
  (the trainer and llama.cpp images, `fetch-models.sh` and `brainctl` live elsewhere in this repo)

## Where later milestones continue

| Milestone | Infra it adds |
|---|---|
| M1 | Postgres on `/srv/selflearning/data/postgres`, pgBackRest on `.../pgbackrest`; NATS; the llama-server instances with the keys in `/etc/selflearning/secrets`; Docker networks (all internal) and the publish-only bridges bound to 10.66.1.10 (gov-pub), 10.66.2.10 (exam-pub) and the Tailscale/LAN address (lan-pub); face and eeg behind a login |
| M2, M3 | inside the brain only |
| M4a | governor services: signer (`signer` user), examiner, approval page (HTTPS via `tailscale serve` or a local CA), ntfy on 8080, Prometheus/Alertmanager, AUDIT mirror over the NATS leafnode; the sandbox broker on 10.66.3.30:8700; final ports in `proxmox.env` and a firewall re-run |
| M4b | gpu-steward: reads `/srv/selflearning/run/ups/state`, sets the power limit, uses the governor's snapshot and backup jobs |
| M5 | the brain's ntfy token in `/etc/selflearning/secrets/ntfy-outreach.token`; `sl-fw relay on` if you use an iPhone |
| M7 | fetch proxy and SearXNG: one egress rule in `firewall/brain.fw.in`, DOCKER-USER rules in the brain so only the proxy uses it |
| M8 | optional Home Assistant VM (needs more than 64 GB of RAM, or a 42 GB brain) |
| M10 | a second GPU: `setup-vfio.sh` binds both, `create-brain-vm.sh --gpu A --gpu B` |

## Not verified from the build container

These were written from the vendors' current documentation or source code but could not be run here
(no Proxmox host, no GPU, some sites unreachable). Check them on the box; every script prints what it
does, and the self-checks catch most problems.

- **Debian 13 cloud image:** the file name `debian-13-genericcloud-amd64.qcow2`, its `SHA512SUMS`
  (no signature is checked), and its network stack (the sandbox's `sl-uplink` handles
  systemd-networkd, dhcpcd and dhclient).
- **Bootloader detection:** `efibootmgr -v` (`BootCurrent`) first, then the per-ESP lines of
  `proxmox-boot-tool status`, as Proxmox's admin guide and its `pve8to9` check read them; the logic
  was tested here against sample outputs only. `cat /proc/cmdline` after the reboot is the proof
  (`--bootloader` overrides the detection).
- **Tailscale:** the repository key is printed, not pinned; compare it with tailscale.com. The list
  file format follows Tailscale's installer. Firewall: control plane and DERP by resolved address,
  STUN 3478, direct UDP 41641; if a peer connects only through DERP, that is the address set lagging
  (run `sl-fw sync`). The tailnet policy in step 15 (`tagOwners`, `acls` with `autogroup:self`,
  `tests`) follows Tailscale's documented policy syntax, but tailscale.com could not be reached from
  the build container: if the admin console rejects a line, adapt it there and keep the meaning (no
  rule whose source is a SelfLearning tag, no allow-all rule). The brain's guard was tested in a
  network namespace on a TUN device named `tailscale0` (new UDP refused with EPERM, TCP connects time
  out, loopback unaffected), not against a running tailscaled; the self-check repeats the test on
  the box.
- **PBS 4 commands** (repository line, `proxmox-backup-manager` syntax) follow the PBS 3 manual;
  check against the PBS 4 documentation.
- **NUT driver:** `usbhid-ups` fits most USB UPSes; `nut-scanner -U` tells you. Whether your UPS
  reports `battery.charge` reliably decides between `--low-pct` and `--ups-low-battery`.
- **Ubuntu driver packages:** `ubuntu-drivers install --gpgpu nvidia:580-server-open` and
  `nvidia-utils-580-server` exist in noble-updates (checked: 580.196.07); the module package must
  match the running kernel, so reboot after the first run and re-run the script.
- **Docker in the sandbox:** practice containers run with `--network=none`; the egress filter also
  drops forwarded traffic, so if the M4a broker runs in a container with a published port, M4a adds
  one forward rule.
- The firewall files were parsed with the real `pve-firewall` code (Proxmox's current source) in the
  build container: 62 rules, no errors, no warnings. Whether they behave as intended is checked on
  the box by the isolation tests (plan, section 14).
- **Timers and windows:** `sl-fw` (windows, deadlines, reconcile, boot close, retries after a failed
  close) and `setup-firewall.sh` (rollback timer, `--confirm` states) were run here against fake
  `pvesh`, `qm`, `systemctl` and `pve-firewall` commands. The timer settings follow systemd's own
  documentation and source (a timer started after its `OnBootSec=` point fires at once, so only
  `OnActiveSec=` is used for the rollback, and `OnActiveSec=` counts again from the boot because
  the timer is enabled).
