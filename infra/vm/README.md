# VM bootstrap scripts (milestone M0)

Run inside the VMs that `infra/proxmox/create-*-vm.sh` made. The full walk-through, with the order
of steps and how to get the files into each VM, is in [infra/proxmox/README.md](../proxmox/README.md)
(steps 9-12 and 15). Copy this whole folder into the VM: the scripts use `lib/` and `files/`.

| Script | VM | What it sets up |
|---|---|---|
| `bootstrap-brain.sh` | brain (Ubuntu 24.04) | updates, then no automatic upgrades (a driver update without a reboot breaks CUDA), chrony, data disks by serial (`--format-disks` formats only blank ones) including Docker's own disk at `/var/lib/docker` and `/var/lib/containerd`, NVIDIA driver R580+ (Ubuntu `-server` branch, open modules on Turing and newer), persistence mode, Docker 29.x + Compose v5, NVIDIA Container Toolkit 1.20.2 + CDI, `/srv/selflearning/...`, one API key per llama-server in `/etc/selflearning/secrets`, `brainctl` (uv 0.11.32 installed by hash, the repo's `uv.lock` environment without dev tools, `/usr/local/bin/brainctl`; run it with `sudo`), and the Tailscale guard (the brain opens no connections over Tailscale) |
| `bootstrap-governor.sh` | governor (Debian 13) | updates, chrony, Docker 29.x + Compose v5, minisign, age, Python 3, the `signer` user, `/srv/selflearning/...` |
| `bootstrap-sandbox.sh` | sandbox (Debian 13) | Docker, gVisor `runsc` (systrap) as a Docker runtime, a `--network=none` test under runsc, the nftables egress filter, `sl-uplink` for update windows |

All three: `--dry-run` prints what they would do, `--check-only` runs just the self-check (PASS/FAIL
lines, exit 1 on any FAIL), and re-running is safe. Optional on brain and governor:
`--nut-server IP --nut-password-file FILE` (UPS events) and `--with-tailscale` (joins as
`tag:sl-brain` / `tag:sl-governor`; write the tailnet policy first, infra/proxmox/README.md step 15).

`files/`: `sl-ups-event` (NUT hook: writes `/srv/selflearning/run/ups/state`, read by gpu-steward
from M4b), `sl-uplink` (sandbox update uplink up/down), `sl-egress.nft` and `sl-egress.service`
(the sandbox's egress filter), `sl-tailscale-guard.nft` and `sl-tailscale-guard.service` (the
brain's guard: new connections out through `tailscale0` are dropped; tailscaled requires it).
