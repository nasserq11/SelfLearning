# M0 runbook: from a wiped PC to a committed `tier.yaml` and `capacity.yaml`

This is the order you follow on the PC for milestone M0 (docs/PLAN.md, section 13). Every step
has the command, where it runs and what PASS looks like. The background for each step is in
[infra/proxmox/README.md](../infra/proxmox/README.md) (the host and VM kit) and
[docker/README.md](../docker/README.md) (the images); this file is the checklist that ties them
together.

**Where each command runs:** `[laptop]` your own computer with the repo cloned;
`[host]` the Proxmox host as root, in `/root/selflearning/infra/proxmox`; `[brain]`,
`[governor]`, `[sandbox]` the VMs, logged in as `sl`.

**Rules of thumb**
- Scripts that change existing host files only print a plan until you add `--apply`, and back
  up every file they replace to `/var/backups/selflearning/<UTC time>/`; the ones that touch
  the GPU binding, the network, the UPS shutdown or the firewall also ask you to type `yes`.
  Everything else accepts `--dry-run`. Re-running any script is safe.
- Keep a second SSH session (or the Proxmox web console) open while you change networking or
  the firewall.
- Write down every line that starts with `FAIL`, every `ERROR:` and the step number. That,
  plus the two YAML files, is what you send back (step 20).
- Time: steps 1-12 take an evening; 13-17 a few hours, mostly downloads, the CUDA build
  (30-60 min) and the bench; 18 another evening.

## 0. Before you start `[laptop]`

- Hardware: the PC, **two NVMe SSDs** (2 TB each recommended, 1 TB minimum) for the ZFS mirror, a
  **separate disk or a NAS** for Proxmox Backup Server, a UPS with USB if you have one, and your
  power supply's rating in watts.
- A USB stick with the **Proxmox VE 9.x** installer (`proxmox-ve_9.*.iso` from proxmox.com;
  check its SHA256 against the one published there).
- An SSH key on your laptop (`ssh-keygen -t ed25519` if `~/.ssh/id_ed25519.pub` does not exist).
- Three fixed LAN addresses outside your router's DHCP range (or DHCP reservations), for
  example `192.168.1.10` (host), `192.168.1.51` (brain), `192.168.1.52` (governor).
- The repo on your laptop: `git clone git@github.com:nasserq11/selflearning.git`.

## 1. Optional: look at the hardware before wiping Windows `[live USB]`

Boot an Ubuntu 24.04 live USB on the PC (it has Python 3.12, which the inventory needs: 3.11
or newer), copy the repo onto it (USB stick or `git clone` with your GitHub login), then:

```bash
sudo apt install -y pciutils dmidecode
sudo ./selflearning/infra/proxmox/inventory.sh --host --print
```

PASS: the report lists your NVIDIA GPU with its PCI address, the CPU with `VT-x available (vmx)`
or `AMD-V available (svm)`, the RAM modules and both NVMe disks. `IOMMU NOT enabled` is normal
until step 2. Nothing is written (`--print`).

## 2. BIOS / UEFI

Set: **UEFI boot, CSM off**; **VT-x / SVM on**; **VT-d / AMD IOMMU on** (not "Auto");
**Above 4G decoding on**; **Resizable BAR on**; primary display **iGPU** if the CPU has one;
**Restore on AC power loss: power on**. Secure Boot off is simplest. Details and reasons:
infra/proxmox/README.md, step 2.

PASS: checked in step 5, when the inventory shows the virtualization flag and IOMMU groups.

## 3. Install Proxmox VE 9.x on the ZFS mirror `[PC console]`

In the graphical installer: **Target harddisk > Options > zfs (RAID1)** with **only the two NVMe
disks** (never the backup disk); advanced: `ashift 12`, `compress on`, `ARC max size 3072` if
offered. Static LAN address (e.g. `192.168.1.10/24`), your router as gateway and DNS, an FQDN
hostname (e.g. `pve.home.arpa`).

PASS: `https://<host>:8006` shows the login, and on the host `zpool status rpool` shows
`mirror-0` with both NVMe disks `ONLINE`.

## 4. Host basics

```bash
# [laptop]
rsync -a --exclude .git --exclude .venv selflearning/ root@<host>:/root/selflearning/
scp ~/.ssh/id_ed25519.pub root@<host>:/root/.ssh/selflearning_admin.pub
ssh root@<host>
# [host]
cd /root/selflearning/infra/proxmox
./setup-host.sh                 # read the plan
./setup-host.sh --apply         # repositories, tools, ZFS ARC 3 GiB, chrony, sl-kill and sl-fw
apt-get dist-upgrade            # never plain "apt upgrade" on Proxmox; reboot if a new kernel came
nano /etc/selflearning/proxmox.env
#   set SL_BRAIN_LAN="192.168.1.51/24" and SL_GOVERNOR_LAN="192.168.1.52/24"
#   check SL_LAN_DNS: the host's own resolver; the VMs may send DNS only there
#   optional: SL_ADMIN_CIDR="<your laptop's address>/32"
```

`SL_LAN_DNS` is the first IPv4 `nameserver` of the host's `/etc/resolv.conf` (else the gateway).
The brain and governor get it through cloud-init and the firewall lets them send DNS only there,
so if your LAN's DNS is somewhere else (a Pi-hole, AdGuard), put that address here now, before the
VMs are created.

PASS: `cat /sys/module/zfs/parameters/zfs_arc_max` prints `3221225472`; `chronyc tracking`
shows `Leap status     : Normal`; `apt-get update` no longer errors about the enterprise
repository; `systemctl is-enabled sl-fw-reconcile.timer sl-fw-boot.service` prints `enabled`
twice (they close update windows on time, also after a reboot).

## 5. Hand the GPU to vfio and take the host inventory `[host]`

```bash
./setup-vfio.sh                 # shows the card's functions, ids, the bootloader and every file it would write
./setup-vfio.sh --apply         # type yes; then:
reboot
cd /root/selflearning/infra/proxmox
cat /proc/cmdline               # must contain iommu=pt
lspci -nnk -s 01:00             # use your GPU's address from the report
./inventory.sh --host           # writes /root/selflearning/config/tier.yaml
nano ../../config/tier.yaml     # set psu_watts: to your power supply's rating, e.g. 750
```

PASS:
- `setup-vfio.sh` printed `bootloader: systemd-boot (efibootmgr: ...)` or `bootloader: grub (...)`
  (GRUB when Secure Boot is on), and after the reboot `/proc/cmdline` contains `iommu=pt`. If it
  does not, the bootloader was misjudged: run `efibootmgr -v`, then `./setup-vfio.sh --apply
  --bootloader grub` (or `systemd-boot`) and reboot.
- `lspci -nnk` shows `Kernel driver in use: vfio-pci` for **every** function of the card.
- The inventory report shows `VT-x available` or `AMD-V available`, `IOMMU ... enabled: N groups`
  and `GPU group is isolated (only the card's own functions and bridges): passthrough OK`, and
  ends with `inventory: wrote /root/selflearning/config/tier.yaml`.
- `tier.yaml` has `measured_in: host`. Its `tier g12, bf16 false, lora_dtype fp16` are
  provisional until step 12 measures the card in the brain VM.

If it says `GPU group is NOT isolated`: move the card to the other x16 slot (usually the one wired
to the CPU), update the BIOS, set IOMMU to "Enabled", reboot, and run the inventory again.

If it says `WARNING: the images need compute capability 7.5 (Turing) or newer`, the card looks like
a Pascal or Volta: stop here and tell Claude (step 12 explains why).

## 6. Networks `[host]`

```bash
./setup-networks.sh             # shows the three bridges it would add
./setup-networks.sh --apply     # type yes; backs up /etc/network/interfaces, then ifreload -a
```

PASS: `ip -br link | grep -E 'govlink|examlink|sbxvlan'` shows three bridges, `UP` or `UNKNOWN`,
and SSH to the host still works.

## 7. Cloud images `[host]`

```bash
./fetch-cloud-image.sh all
```

PASS: `SHA256SUMS signature OK`, then `installed /var/lib/vz/template/iso/noble-server-cloudimg-amd64.img (sha256sum ...)`
and `installed /var/lib/vz/template/iso/debian-13-genericcloud-amd64.qcow2 (sha512sum ...)`.

## 8. Create the three VMs `[host]`

```bash
./create-governor-vm.sh --dry-run          # read the qm commands once
./create-governor-vm.sh --start
./create-sandbox-vm.sh --start
./create-brain-vm.sh --start               # add --gpu 0000:01:00 if you have more than one GPU,
                                           # --disk-profile 1tb for 1 TB NVMe disks
```

PASS: each ends with `created VM <id> (<name>)`; `qm list` shows 101 brain, 102 governor and
103 sandbox `running`; `qm config 101 | grep hostpci0` shows your GPU with `pcie=1`, and
`qm config 101 | grep scsi6` shows the Docker disk (`serial=sl-docker,backup=0`). On a CPU with
fewer than 14 threads the brain script says `the brain gets N vCPUs instead of 14`: that is
expected (Proxmox cannot start a VM with more vCPUs than the host has threads).

## 9. Bootstrap the governor and the sandbox

```bash
# [laptop] governor
scp -r selflearning/infra/vm sl@<governor>:
ssh sl@<governor> sudo ./vm/bootstrap-governor.sh --ntp-server <host LAN address>

# sandbox: no LAN address, reached through the governor; internet only in an update window
ssh root@<host> sl-fw window open sandbox
scp -r -J sl@<governor> selflearning/infra/vm sl@10.66.3.30:
ssh -J sl@<governor> sl@10.66.3.30 sudo ./vm/bootstrap-sandbox.sh
ssh root@<host> sl-fw window close sandbox
```

PASS: each run ends with a `== self-check (...) ==` block of `PASS` lines and
`== all checks passed ==`. In the sandbox that includes `container runs inside gVisor (runsc)`,
`--network=none container has no network` and `no route out (https://deb.debian.org unreachable)`.

Known exception: `FAIL  runc 1.5.3 (want >= 1.6.0 ...)` on the governor. The plan pins runc
1.6.0 or newer, and Docker's `containerd.io` package still ships 1.5.3 (as of 2026-12-04). Do
not install runc by hand. Either wait for Docker's update (`sudo apt-get update && sudo
apt-get full-upgrade`, then `--check-only`), or accept it for now with `--runc-min 1.5.3`
and tell Claude, so it goes into `docs/decisions/`.

## 10. Bootstrap the brain `[brain]`

```bash
ssh sl@<brain>
sudo apt-get update && sudo apt-get install -y git
# A read-only deploy key: GitHub > repository Settings > Deploy keys, "Allow write access" OFF.
ssh-keygen -t ed25519 -N '' -f ~/.ssh/selflearning_deploy && cat ~/.ssh/selflearning_deploy.pub
sudo git -c core.sshCommand="ssh -i $HOME/.ssh/selflearning_deploy" clone \
  ssh://git@ssh.github.com:443/nasserq11/selflearning.git /opt/selflearning
sudo /opt/selflearning/infra/vm/bootstrap-brain.sh --format-disks --ntp-server <host LAN address>
sudo reboot
# after the reboot (the NVIDIA module needs the new kernel), run it once more:
sudo /opt/selflearning/infra/vm/bootstrap-brain.sh --skip-upgrade --ntp-server <host LAN address>
```

`--format-disks` formats only **blank** data disks (found by serial: `sl-pg`, `sl-pgbr`,
`sl-models`, `sl-corpus`, `sl-zim`, `sl-docker`); a disk that holds anything is never touched.
Docker's disk is mounted at `/var/lib/docker` and `/var/lib/containerd` before Docker is
installed. The first run may warn `the nvidia module does not load yet (new kernel?)`: that is
what the reboot is for.

PASS: the second run ends with `== all checks passed ==` (apart from the runc exception in
step 9), including:

```text
PASS  nvidia-smi in the VM: NVIDIA ...
PASS  NVIDIA driver 580.xx (R580+)
PASS  NVIDIA kernel module and libraries match (580.xx)
PASS  no automatic upgrades (driver and kernel change only in your update windows)
PASS  persistence mode on (nvidia-persistenced)
PASS  Docker Engine 29.x (want 29.x)
PASS  docker compose version 5.x (want v5)
PASS  NVIDIA Container Toolkit 1.20.2 (>= 1.20.2)
PASS  CDI spec lists nvidia.com/gpu=all
PASS  docker run --gpus all nvidia/cuda:12.8.1-base-ubuntu24.04@sha256:133c... nvidia-smi
PASS  docker run --device nvidia.com/gpu=all (CDI) nvidia-smi -L
PASS  chrony synchronised
PASS  directories under /srv/selflearning
PASS  disk sl-pg mounted on /srv/selflearning/data/postgres     (and sl-pgbr, sl-models, sl-corpus, sl-zim, sl-docker)
PASS  Docker and containerd data on the sl-docker disk (...G free)
PASS  secrets in /etc/selflearning/secrets (0700, 5 llama-server keys 0600)
PASS  Tailscale guard loaded and enabled (no new connections out through tailscale0)
PASS  brainctl (/opt/selflearning/.venv, uv 0.11.32): brainctl versions
```

The two `docker run ... nvidia-smi` lines are the plan's "nvidia-smi works in the VM and in a
container". `brainctl` is installed by this script at `/usr/local/bin/brainctl`; run it with
`sudo` (it drives Docker and writes to `/srv/selflearning/run` and `/opt/selflearning/config`).

**The brain never updates itself.** The bootstrap switches Ubuntu's automatic upgrades off: an
NVIDIA driver update without a reboot breaks every CUDA program ("Driver/library version
mismatch") until the next boot. Update it by hand, in an update window once the firewall is on:
`sudo apt-get update && sudo apt-get full-upgrade && sudo reboot`, then
`sudo /opt/selflearning/infra/vm/bootstrap-brain.sh --check-only` and the smoke test of step 16
(infra/proxmox/README.md, step 11).

## 11. Passthrough survives 5 reboots `[host]`

```bash
for i in 1 2 3 4 5; do
  qm reboot 101 && sleep 150 && qm guest exec 101 -- nvidia-smi -L || echo "FAIL reboot $i"
done
```

PASS: five JSON answers with `"exitcode" : 0` and `GPU 0: NVIDIA ...` in `out-data`, and no
`FAIL reboot` line. (`qm guest exec` uses the QEMU guest agent the bootstrap installed.)

## 12. Measure the GPU: the tier file `[laptop]` then `[brain]`

```bash
# [laptop] bring the host's tier file (with your psu_watts) to the brain
scp root@<host>:/root/selflearning/config/tier.yaml /tmp/tier.yaml
scp /tmp/tier.yaml sl@<brain>:tier.yaml
# [brain]
sudo install -m 0644 ~/tier.yaml /opt/selflearning/config/tier.yaml
sudo /opt/selflearning/infra/proxmox/inventory.sh --vm
cat /opt/selflearning/config/tier.yaml
```

PASS: the report shows `GPU (nvidia-smi in the brain VM)` with your card's VRAM in MiB and its
compute capability, then `tier g12` (or `g16`/`g24`) and `bf16 true, LoRA dtype bf16` (or
`bf16 false, LoRA dtype fp16`), and `inventory: wrote /opt/selflearning/config/tier.yaml`. The
file now says `measured_in: brain-vm` and still has your `psu_watts`.

A Turing card (RTX 20, GTX 16, T4: compute capability 7.5) gets `bf16: false` and
`lora_dtype: fp16`. That is expected: the smoke test then trains in fp16, and if the Unsloth
image fails, brainctl repeats the test in the plain PEFT/TRL image by itself (step 16).

**Older cards stop here.** Pascal (6.x) and Volta (7.0) end the inventory with
`STOP: SelfLearning's images support compute capability 7.5 ...` and exit status 3 (the tier
file is still written). The images take torch 2.14.1 for CUDA 13.0 (its CUDA 13 builds are the
only ones with Blackwell kernels), which has kernels for 7.5 and newer only (torch 2.14.1 has no
CUDA 12.8 build at all); Unsloth also needs Triton, which PyTorch allows only from 7.0. Both smoke tests
would fail after hours of builds. Do not go on with steps 13-17: tell Claude. The way forward is
a Turing-or-newer card, or a recorded toolchain decision: torch 2.14.1 from PyTorch's CUDA 12.6
index still has Pascal and Volta kernels, so the plain PEFT/TRL image can be built with
`sudo docker/build.sh --torch-cuda-index https://download.pytorch.org/whl/cu126 trainer-peft`,
with `61` or `70` added to `[llama_cpp].cuda_architectures` for llama.cpp (fp16 only, no Unsloth).

## 13. Pin the base images and build the llama.cpp CPU image `[brain]`

```bash
cd /opt/selflearning
sudo infra/pin-digests.sh               # writes [images.*].digest into infra/versions.lock
sudo git diff infra/versions.lock       # five digests filled in (sudo: the checkout belongs to root)
sudo docker/build.sh llama-cpp-cpu      # a few minutes
```

PASS: `pin-digests.sh` prints one line per image ending in `pinned (via buildx)` or
`pinned (via registry)`, with the same digest as that image's `seen_2026_12_04` line in the lock
(if they differ it says so: the tag was re-pushed; tell Claude before you go on).
`docker/build.sh` ends with a line like
`llama-cpp-cpu    selflearning/llama-cpp:b12973-cpu    sha256:...`; the build itself refuses to
finish if the llama.cpp tag does not point at commit `59b71652...`, if any library is missing,
or if the converters do not start.

If `pin-digests.sh` reports `rate-limited by the registry (HTTP 429)`, wait a few minutes or
`sudo docker login` and run `sudo infra/pin-digests.sh --method buildx`.

## 14. Fetch the models `[brain]`

```bash
cd /opt/selflearning
sudo infra/fetch-models.sh --record --skip-zim
sudo git diff infra/versions.lock       # revisions and sha256 tables filled in
```

It downloads Qwen3.5-0.8B, 2B and 4B, Qwen3-Embedding-0.6B (Hugging Face copies) and the
advisory judge (Llama-3.2-3B-Instruct Q8_0 GGUF), builds every served GGUF from those exact
copies with the pinned llama.cpp image, and writes the hashes. About 20 GB of downloads; the
9B is fetched only on request later.

PASS: it prints the TRUST ON FIRST USE banner (that is expected: the first copy is trusted,
then checked on every later fetch); for each model `<name>: recorded <n> files at <commit>` and
`<name>: recorded the GGUF hashes (built by llama.cpp b12973)` (the judge, a ready-made GGUF:
`served GGUF files in place and matching`); then `wrote /srv/selflearning/models/MANIFEST.json`
and `done. Review the changes to /opt/selflearning/infra/versions.lock (git diff) and commit them`.
`ls /srv/selflearning/models/gguf/qwen3.5-2b/` shows `qwen3.5-2b-f16.gguf`,
`qwen3.5-2b-Q8_0.gguf` and `qwen3.5-2b-Q4_K_M.gguf`. FAIL looks like
`ERROR: not done: <names> (messages above)`. Later runs without `--record` re-check
everything and end with `done: everything selected is present and verified`.

**Kiwix (offline Wikipedia), when you like** (it is first used in M5): the file names in the lock
could not be checked from the cloud. Open https://download.kiwix.org/zim/wikipedia/, find the
newest `wikipedia_en_all_nopic_*.zim` and `wikipedia_en_simple_all_nopic_*.zim`, put those
URLs into `[zim.wikipedia-en-nopic]` and `[zim.wikipedia-en-simple-nopic]` of
`/opt/selflearning/infra/versions.lock` (`sudo nano`), then:

```bash
sudo infra/fetch-models.sh --record --skip-models --only wikipedia-en-simple-nopic   # about 1 GB, a quick test
sudo infra/fetch-models.sh --record --skip-models                                    # the big one, about 50 GB
```

PASS: `<name>: matches the published <url>.sha256` (or `recorded sha256 ...` when Kiwix
publishes no checksum file) and `done. Review the changes ...`.

## 15. Build the other images `[brain]`

```bash
cd /opt/selflearning
sudo docker/build.sh llama-cpp-cuda trainer-peft trainer distill
# faster, for your card only (rebuild it after a GPU upgrade):
#   sudo docker/build.sh --cuda-archs auto llama-cpp-cuda
```

The CUDA build compiles for Turing, Ampere, Ada and Blackwell (`75;86;89;120`) and takes 30-60
minutes. The images live on the brain's own Docker disk (`sl-docker`); `sudo docker system df`
shows how full it is, and `sudo docker builder prune` frees the build cache if you ever need the
space (the next CUDA build then takes its full time again).

PASS: it ends with four lines, one per image (`selflearning/llama-cpp:b12973-cuda`,
`selflearning/trainer:2026.11.13-peft`, `selflearning/trainer:2026.11.13`,
`selflearning/distill:trl-1.19.0`), each with an image id. The builds check themselves and
stop on any mismatch: `pip check`, torch exactly 2.14.1 built for the CUDA of its index,
Unsloth exactly 2026.11.13, TRL exactly 1.19.0 in distill. To see the versions yourself:
`sudo docker run --rm --gpus all --entrypoint python selflearning/trainer:2026.11.13-peft -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.get_arch_list())"`
prints `2.14.1+cu130 13.0 ['sm_75', 'sm_80', 'sm_86', 'sm_90', 'sm_100', 'sm_120']`.

torch comes from PyTorch's CUDA 13.0 index: torch 2.14.1 has no CUDA 12.8 build (checked in
PyTorch's release build matrix), which is why the oldest supported card is Turing (step 12) and
why the driver must be R580+ (step 10 checks it). The Unsloth image may print
`Unsloth: xformers does not load with torch 2.14.1 ...`: xformers 0.0.35 is a CUDA 12 build that
Unsloth requires to be installed; it then uses PyTorch's SDPA instead, which is fine.

## 16. Smoke tests: 2B and 4B `[brain]`

```bash
sudo brainctl smoke-test --model qwen3.5-2b
sudo brainctl smoke-test --model qwen3.5-4b
```

Each one trains a LoRA for 20 steps on `ping -> pong-7f3a` in the trainer image (on the GPU,
with the dtype from `tier.yaml`), converts it with the pinned `convert_lora_to_gguf.py --base
... --outtype f16`, serves it with `llama-server --lora ... --lora-init-without-apply` behind a
random API key, and asks with the adapter at scale 1.0 and at 0.0.

PASS: the last line is
`brainctl smoke-test qwen3.5-2b: PASSED: sentinel at scale 1.0 and not at scale 0.0`
(and the same for `qwen3.5-4b`). The full record is in
`/srv/selflearning/run/smoke/<model>-<UTC time>/report.json`.

If the Unsloth image fails, brainctl repeats the test in the plain PEFT/TRL image by itself. If
that one passes you see `the plain PEFT/TRL path PASSED where Unsloth failed: train this base
with --backend peft (trainer_peft image) on this card`, then the PASSED line: that counts as a
pass; tell Claude which path passed. If both fail, send both `report.json` files (they hold the
model's outputs, timings and versions; no keys).

## 17. Bench: write `config/capacity.yaml` `[brain]`

```bash
sudo brainctl bench --apply-power-limit
# only if step 16 passed on the plain PEFT/TRL path ("the plain PEFT/TRL path PASSED where
# Unsloth failed"), use this instead, so the numbers are those of the trainer your nights use:
#   sudo brainctl bench --apply-power-limit --backend peft
cat /opt/selflearning/config/capacity.yaml
```

It measures, for 2B and 4B: serving speed and first-token latency with the llm-main settings,
peak VRAM and step time for LoRA training at sequence length 1024 and 2048, conversion time,
server restart time and gate throughput with 4 slots (`gate.np4`); then the CPU night
responders (0.8B and 2B, Q4_K_M); then the GPU power
limit and the temperature while training at 85% of the default limit (`--apply-power-limit`
sets it for the bench and puts it back afterwards). At the end of the 4B training run it keeps
training for 10 more minutes (`--soak-minutes`), so the temperature is the card's steady state,
not a short run's. Allow about an hour and a quarter. If the Unsloth image fails a training run,
the bench repeats it in the PEFT/TRL image by itself and the file says so
(`backend_fallback`).

PASS: the last line is `wrote /opt/selflearning/config/capacity.yaml` with no
`(not measured yet: ...)` after it. The file has `real: true`, your `tier`, the llama.cpp
commit `59b716523f1ba73be12a9f0f51eb4c072b7fa523`, the sections `qwen3.5-2b`, `qwen3.5-4b`,
`night_responder` and `gpu`. Under each model's `train`, `backend` says which trainer measured
it (`unsloth`, or `peft`) and `gradient_checkpointing` how. `peak_vram_mib` is what the whole
card had in use (CUDA context and allocator reserve included; `peak_allocated_mib` beside it
counts live tensors only), and `gpu.temp_c_at_85pct_power` is a number with `temp_soak` beside
it. `ok: false` under `seq2048` (for example 4B on a 12 GB card) is a valid measurement, not a
failure: it tells the night planner to use 1024 there. A length also gets `ok: false` with an
`ok_reason` when it ran but used more than 95% of the card's memory: a night with uneven rows
would not fit.

## 18. Protect it: UPS, backups, governor token, Tailscale, firewall, kill switch

Do these after the downloads and builds above, because the firewall then closes the VMs'
internet except in update windows (`sl-fw window open brain --minutes 120`).

| What | Commands (details: infra/proxmox/README.md) | PASS |
|---|---|---|
| UPS (README 12) | `[host]` `./setup-nut.sh` (shows the configuration, installs nothing), then `./setup-nut.sh --apply` (installs NUT and prints the `nut-scanner -U` result), then `./setup-nut.sh --apply --driver <driver>` only if the scan names another driver than `usbhid-ups`; copy `/root/selflearning-secrets/nut-monitor.password` to brain and governor; `[brain]` `sudo /opt/selflearning/infra/vm/bootstrap-brain.sh --skip-upgrade --nut-server <host LAN> --nut-password-file ~/nut-monitor.password` (governor alike) | the self-check shows `PASS  NUT: ups@<host> answers`. **Drill:** pull the UPS's mains plug: `upsc ups@localhost ups.status` on the host shows `OB`, and after 2 minutes `cat /srv/selflearning/run/ups/state` on the brain shows `onbatt-2min`; plug back in and it shows `online` |
| Backups (README 13) | install PBS 4 (on this host with the separate disk, or on a NAS), add it as storage `pbs`, then the restore test: `vzdump 103 --storage pbs --mode snapshot`, `qmrestore <volume id> 999 --storage local-zfs --unique 1`, and **before the first start** `qm set 999 --onboot 0 --net0 virtio,bridge=sbxvlan,link_down=1 --delete net1` (the copy keeps the sandbox's static address 10.66.3.30 and would start again after every host reboot) | the restored VM 999 boots (`qm start 999 && qm terminal 999`); then `qm stop 999 && qm destroy 999 --purge` |
| Governor token (README 14) | `./setup-governor-token.sh` (`--storage none` if PBS is not set up yet); copy the env file into the governor as `/etc/selflearning/secrets/proxmox-api.env` and delete the host copy | the test `curl` from the governor returns the brain's status JSON |
| Tailscale (README 15) | **first** the tailnet policy from the README in the admin console (tags `tag:sl-brain` and `tag:sl-governor`, no rule with them as the source, and the default allow-all rule deleted); then `[brain]` `sudo /opt/selflearning/infra/vm/bootstrap-brain.sh --skip-upgrade --with-tailscale` and `sudo tailscale up --hostname=sl-brain --advertise-tags=tag:sl-brain --accept-dns=false --ssh=false`; `[governor]` the same with `bootstrap-governor.sh`, `sl-governor` and `tag:sl-governor` | the brain's `--check-only` shows `PASS  Tailscale connected as tag:sl-brain` and `PASS  Tailscale guard: a new connection to sl-governor (...) is refused inside this VM`; on the brain `timeout 5 bash -c 'exec 3<>/dev/tcp/<governor 100.x>/22' && echo REACHABLE \|\| echo BLOCKED` prints `BLOCKED`, while `ssh sl@<governor 100.x>` from your laptop connects |
| Firewall (README 16) | `[host]` `./setup-firewall.sh`, `./setup-firewall.sh --apply` (type yes), open a **new** SSH session and reload the web UI, then `./setup-firewall.sh --confirm`. Locked out with no console: wait 5 minutes, or power-cycle the PC (until you confirm, the rollback also runs 5 minutes after a boot) | the new session works and `--confirm` says `rollback cancelled: the firewall of run ... stays ON` (if it says `too late: the rollback already ran`, run `--apply` again); `sl-fw status` lists the rules, shows any open window with its closing time, and `safety net: ... enabled` |
| Kill switch (README 17, KILLSWITCH.md) | `[host]` `sl-kill --dry-run "drill"`, then `sl-kill "drill"`, `sl-kill --status`, `sl-kill --undo`, `qm start 103; qm start 101` | `--status` shows brain and sandbox `stopped, onboot=0` and the governor user `DISABLED`; after `--undo` both are startable again |

## 19. Commit the measurements `[laptop]`

The brain's deploy key is read-only, so the three files come home through your laptop:

```bash
cd selflearning
scp sl@<brain>:/opt/selflearning/config/tier.yaml config/
scp sl@<brain>:/opt/selflearning/config/capacity.yaml config/
scp sl@<brain>:/opt/selflearning/infra/versions.lock infra/
git status --short          # ?? config/tier.yaml, ?? config/capacity.yaml, M infra/versions.lock
git diff infra/versions.lock   # digests, revisions and sha256 tables, nothing else
git add config/tier.yaml config/capacity.yaml infra/versions.lock
git commit -m "M0 on the box: tier, capacity and the pinned digests and model hashes"
git push
```

PASS: `git push` succeeds. Nothing else should be staged: no `.gguf`, `.safetensors`, keys or
secrets (the repo's `.gitignore` blocks them and a test checks it).

Then bring the brain's checkout back in line with GitHub (optional, but the next milestone's
`git pull` needs it):

```bash
# [brain]
cd /opt/selflearning
sudo git stash push --include-untracked -- config/tier.yaml config/capacity.yaml infra/versions.lock
sudo git -c core.sshCommand="ssh -i $HOME/.ssh/selflearning_deploy" pull --ff-only
sudo git stash drop
```

## 20. What to send back to Claude

1. "M0 is pushed": Claude reads `config/tier.yaml`, `config/capacity.yaml` and
   `infra/versions.lock` from the repo. If you could not push, paste the two YAML files.
2. Every `FAIL` and `ERROR:` line, with the step number (self-checks, builds, smoke tests).
3. If a smoke test failed: its `report.json` (and the `-peft` one), paths printed by brainctl.
4. Anything you accepted on purpose (for example `--runc-min 1.5.3`), so it can be recorded in
   `docs/decisions/`.

Never send the contents of `/etc/selflearning/secrets/`, `/root/selflearning-secrets/`, the
governor's token file or the NUT password.

## M0 on the PC is done when

- [ ] `config/tier.yaml` (`measured_in: brain-vm`, with `psu_watts`) is committed
- [ ] passthrough survives 5 VM reboots (step 11); `nvidia-smi` works in the VM and in a container (step 10)
- [ ] the bootstrap self-checks are PASS (or the runc exception is recorded)
- [ ] a PBS backup restores into a scratch VM (step 18)
- [ ] a UPS pull is seen by the brain after 2 minutes, and the 30% shutdown is orderly (step 18)
- [ ] 2B and 4B pass the smoke test (step 16); on a Turing card (RTX 20, GTX 16) with fp16
- [ ] over Tailscale the brain reaches neither the governor nor your devices (step 18)
- [ ] `config/capacity.yaml` is committed (steps 17 and 19)
- [ ] the kill-switch drill is done (step 18)

## What the cloud already proved, and what only the box can show

Proved in the cloud container (no GPU, no Docker daemon): shellcheck and hadolint are clean on
every script and Dockerfile; every script's dry run or plan mode runs; the version lock and the
YAML files parse; the image requirement files reproduce exactly from the lock and install with
`--require-hashes` and `pip check` on Python 3.12; the CPU half of the llama.cpp build stage
(same commit check, CMake flags, targets and library checks); the full smoke test (20 LoRA
steps on `ping -> pong-7f3a`, the pinned converter under llama.cpp's own Python pins,
llama-server with `--lora-init-without-apply`, sentinel at 1.0 and not at 0.0) and the bench
plumbing on a tiny random CPU model; the tier file that `inventory.sh` writes passes brainctl's
schema; the base-image digests match Docker Hub. Also checked: torch 2.14.1's CUDA builds in
PyTorch's own release matrix (12.6, 13.0 and 13.2; no 12.8), the rendered firewall with the real
`pve-firewall` parser, the brain's Tailscale guard on a TUN device in a network namespace, and
`sl-fw` and `setup-firewall.sh` (windows, deadlines, reboots, rollback states) against fake
Proxmox and systemd commands.

Only the box can show: the GPU, VRAM, speed and temperatures, the CUDA image, the trainer images
on CUDA (including Unsloth), the real model downloads, passthrough, PBS, the UPS, the firewall
and Tailscale.
