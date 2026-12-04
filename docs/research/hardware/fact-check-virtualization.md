# Fact-check: Proxmox and GPU passthrough compatibility

## lens

virtualization

## verdicts

### 1. Proxmox VE 9.3 came out on 2026-11-25 with Debian 13.8, QEMU 11.1, kernel 7.0 by default and kernel 7.3 as an opt-in.

- **verdict:** corrected
- **corrected_claim:** Proxmox VE 9.3 came out on 2026-11-25 with QEMU 11.1 (pve-qemu-kvm 11.1.3) and the proxmox-kernel 7.0 series. Kernel 7.0.14-31 was built on release day and 7.0.14-32 on 2026-12-02. Proxmox's kernel source mirror holds no 7.3 kernel, and no kernel newer than 7.0 at all: master is still 7.0, and the only other trixie branches are 6.17 and 6.14. So the '7.3 opt-in' claim is unconfirmed and probably wrong. Debian 13.8 was not verified.

**evidence:**

- pve-manager changelog: 9.3.0 'bump for Proxmox VE 9.3', dated Wed 25 Nov 2026 01:08 +0100; 9.3.1 followed the same day.
- pve-qemu changelog: 11.1.1-1 (2026-09-09) through 11.1.3-4 (2026-11-20).
- pve-kernel master Makefile: KERNEL_MAJ=7, KERNEL_MIN=0, KERNEL_PATCHLEVEL=14. Its changelog runs from 7.0.0-1~rc3 (2026-03-09) to 7.0.14-32 (2026-12-02).
- git ls-remote lists only these branches besides old releases: master, trixie-6.17, trixie-6.14 and the bookworm-* branches.
- The pve-manager changelog never mentions a 7.3 kernel.


**sources:**

- https://github.com/proxmox/pve-manager/blob/master/debian/changelog
- https://github.com/proxmox/pve-kernel/blob/master/debian/changelog
- https://github.com/proxmox/pve-kernel/blob/master/Makefile
- https://github.com/proxmox/pve-qemu/blob/master/debian/changelog


### 2. Proxmox VE 9.2 (2026-05-21) moved to kernel 7.0 and QEMU 11.0.

- **verdict:** confirmed
- **corrected_claim:** Confirmed. The pve-manager 9.2.0 release entry is dated 2026-05-20; the public release followed within about a day.

**evidence:**

- pve-manager 9.2.0 'bump for Proxmox VE 9.2' is dated Wed 20 May 2026 04:54 +0200.
- pve-qemu-kvm 11.0.0-1 is dated 2026-05-05 and 11.0.0-3 2026-05-21.
- proxmox-kernel-7.0 7.0.2-x builds run from 2026-05-05 to 2026-05-28.


**sources:**

- https://github.com/proxmox/pve-manager/blob/master/debian/changelog
- https://github.com/proxmox/pve-qemu/blob/master/debian/changelog
- https://github.com/proxmox/pve-kernel/blob/master/debian/changelog


### 3. Kernel 7.0 in Proxmox VE 9.2/9.3 ships the in-kernel nova_core driver, which grabs NVIDIA cards. It is blamed for the 9.2 installer hang, the RTX 5090 host cras...

- **claim:** Kernel 7.0 in Proxmox VE 9.2/9.3 ships the in-kernel nova_core driver, which grabs NVIDIA cards. It is blamed for the 9.2 installer hang, the RTX 5090 host crash at VM start on 7.0.6-2-pve (Proxmox bug 7548) and an RTX 5070 Ti hang. Fix: blacklist nova_core, nova_drm and nova.
- **verdict:** corrected

**corrected_claim:**

Proxmox stopped shipping nova_core in proxmox-kernel 7.0.2-3 (2026-05-14), six days before the 9.2 release entry. Only early 7.0 kernels (7.0.0-x, 7.0.2-1 and 7.0.2-2) can have carried it. If Proxmox's changelog is right, the crash on 7.0.6-2-pve (built 2026-05-29) cannot be nova_core, and its cause is unknown. One candidate is the kernel refusing devices whose firmware requests a 1:1 IOMMU mapping (the require_direct flag): a community module that clears that flag was tested on exactly PVE 9.2 with 7.0.6-2-pve and RTX 50-series cards. Blacklisting nova is harmless but should not be expected to fix 7.0 passthrough problems. The Proxmox kernel changelog has no 'fix #7548' entry through 7.0.14-32 (2026-12-02).


**evidence:**

- **Proxmox:** the pve-kernel changelog entry for 7.0.2-3 (Thu 14 May 2026) reads 'update sources to Ubuntu-7.0.0-18.18 to avoid shipping a currently not really useful nova_core GPU driver'. It is the only nova entry in the file.
- **Upstream:** nova-core's Kconfig says 'default n'. When it is built, its PCI table matches every NVIDIA VGA-class and 3D-class device.
- **Community module:** the farhanjml README says 'Tested on Proxmox VE 9.2, kernel 7.0.6-2-pve'. The module sets require_direct=0 and references Proxmox bug #7374.
- **Not opened:** the forum threads and the bugzilla entries for the installer hang and bug 7548 were unreachable.


**sources:**

- https://github.com/proxmox/pve-kernel/blob/master/debian/changelog
- https://github.com/torvalds/linux/blob/master/drivers/gpu/nova-core/Kconfig
- https://github.com/torvalds/linux/blob/master/drivers/gpu/nova-core/driver.rs
- https://github.com/farhanjml/proxmox-blackwell-gpu-passthrough


### 4. Blackwell passthrough (RTX 5090, RTX PRO 6000 Workstation and Max-Q, other GB20x cards) still has an unresolved reset defect involving FLR and the GSP's WPR2 st...

- **claim:** Blackwell passthrough (RTX 5090, RTX PRO 6000 Workstation and Max-Q, other GB20x cards) still has an unresolved reset defect involving FLR and the GSP's WPR2 state. After a VM stop or reboot the card can stay dead until a host reboot, sometimes until a cold power cycle, and new reports kept arriving into November 2026.
- **verdict:** confirmed
- **corrected_claim:** Confirmed: there is no upstream fix as of early December 2026. Two pieces of the cited evidence need context. Issue #1523 comes from a FreeBSD bhyve host with an RTX PRO 4000 SFF card, not from KVM or Proxmox. Issue #1442 is a bare-metal report (see the next item). The RTX PRO 6000 Max-Q forum thread and the CloudRift page could not be opened.

**evidence:**

- **Linux:** master at 7.4-rc5 (2026-12-03), drivers/pci/quirks.c: quirk_no_flr covers only AMD, Intel, MediaTek and SolidRun devices. There is no NVIDIA FLR quirk.
- **NVIDIA driver:** open driver 620.85.02 (tag dated 2026-12-01), kernel_gsp.c, still aborts GSP boot with 'unexpected WPR2 already up, cannot proceed with booting GSP' and '(the GPU is likely in a bad state and may need to be reset)'. The only exception is TDISP (confidential-computing) boots, so the driver does not recover by itself.
- **Issue #1523:** opened 2026-11-05, still open, bug label only, no NVIDIA reply. The reporter says neither an FLR nor a PCIe link reset from the host clears WPR2; only a host power cycle does.
- **CloudRift (2025):** the bounty and its Tom's Hardware and TechPowerUp coverage match prior knowledge, but the pages were not re-opened.


**sources:**

- https://github.com/torvalds/linux/blob/master/drivers/pci/quirks.c
- https://github.com/NVIDIA/open-gpu-kernel-modules/blob/620.85.02/src/nvidia/src/kernel/gpu/gsp/kernel_gsp.c
- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1523


### 5. NVIDIA issue #1442 (GB202) shows that FLR and secondary bus reset do not reliably clear stale WPR2. The report cites it as passthrough evidence.

- **verdict:** corrected
- **corrected_claim:** #1442 (opened 2026-10-12, still open) is a bare-metal RTX 5090 report, based partly on modified research drivers. On 2026-11-06 NVIDIA's aritger asked to keep it to bare metal and said 'In my experience, a cold boot recovers things.' On 2026-11-07 the reporter wrote that the WPR2 initialization failure 'currently no longer reproduces' with stock driver 615.78.08. The issue supports 'stale WPR2 is hard to clear', but it is not a passthrough report.

**evidence:**

From the GitHub issue page as fetched:
- title and dates;
- aritger's comment;
- the 615.78.08 retest;
- the bhyve comments, which were moved to #1523.


**sources:**

- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1442


### 6. Issue #1523 (GB203, driver 615.71.09, opened about 29 days before 2026-12-04): in a headless passthrough VM, unloading nvidia_modeset hangs in nvRmVTSwitch. The...

- **claim:** Issue #1523 (GB203, driver 615.71.09, opened about 29 days before 2026-12-04): in a headless passthrough VM, unloading nvidia_modeset hangs in nvRmVTSwitch. The GSP is never shut down, WPR2 stays up, and the next initialization fails until the host is power-cycled.
- **verdict:** confirmed
- **corrected_claim:** Confirmed. The issue was opened 2026-11-05 for an RTX PRO 4000 Blackwell SFF (10de:2c33, GB203GL) on driver 615.71.09, from Ubuntu's nvidia-headless-no-dkms-615-server-open package. The report left out that the host is FreeBSD 15.1 with bhyve, not KVM. The reporter's workaround made guest reboots and shutdowns complete and the GPU re-initialize every time: blacklist and disable nvidia_drm and nvidia_modeset in the guest. The workaround does not rescue a card that is already stuck.

**evidence:**

From the GitHub issue as fetched:
- stack line '? nvRmVTSwitch+0x2d/0x40 [nvidia_modeset]';
- 'unexpected WPR2 already up';
- 'GMCAPI_CMD_GSP_INIT failed: 0x65';
- the workaround text.


**sources:**

- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1523


### 7. There is no upstream fix. An April 2026 linux-pci patch to skip FLR on the RTX 5090 was pushed back and not merged. NVIDIA reportedly calls the problem a device...

- **claim:** There is no upstream fix. An April 2026 linux-pci patch to skip FLR on the RTX 5090 was pushed back and not merged. NVIDIA reportedly calls the problem a device-firmware defect. CloudRift's 'Now resolved' note could not be verified.
- **verdict:** confirmed
- **corrected_claim:** Confirmed that the patch was not merged: mainline still has no NVIDIA FLR quirk at 7.4-rc5. The reviewer's quote and NVIDIA's 'firmware defect' wording could not be checked, because ratatoskr.run and cloudrift.ai were unreachable. NVIDIA staff on #1442 did not confirm a firmware defect.

**evidence:**

- **quirks.c at master (2026-12-03):** no NVIDIA entry under quirk_no_flr. The only NVIDIA reset quirks are a no-bus-reset quirk for device IDs 0x2340-0x237f (GH100) and one for GB10 root ports 0x22CE and 0x22D0.
- **Proxmox kernel 6.14.8-2 (2025-07-22):** the kernel NVIDIA reportedly pointed users to only says 'backport fix for passthrough for devices without PCI power management'. That is a generic regression fix, not a Blackwell fix.


**sources:**

- https://github.com/torvalds/linux/blob/master/drivers/pci/quirks.c
- https://github.com/proxmox/pve-kernel/blob/bookworm-6.14/debian/changelog


### 8. The mitigations are anecdotal. The most relevant is a clean guest driver shutdown (#1523). Others named: nvidia-drm modeset=0, vfio-pci disable_idle_d3=1, passi...

- **claim:** The mitigations are anecdotal. The most relevant is a clean guest driver shutdown (#1523). Others named: nvidia-drm modeset=0, vfio-pci disable_idle_d3=1, passing only function .0, and recovery by secondary bus reset (#1080). A GB10 root port can hang after a bus reset. The farhanjml require_direct hack should be avoided.
- **verdict:** confirmed

**corrected_claim:**

Mostly confirmed, with these details:
- #1080's secondary-bus-reset recovery was done on a bare-metal Arch Linux host with an RTX 5090 (2026-04-10), not inside a VM.
- The GB10 root-port problem is now an upstream Linux quirk that blocks bus reset on root ports 0x22CE and 0x22D0.
- farhanjml is a module with 2 commits and 0 stars, tested on one RTX 5070 Ti, and it must be rebuilt after every kernel update.
- disable_idle_d3 is a real vfio-pci parameter.
- The Level1Techs, Unraid and Proxmox forum anecdotes could not be opened.


**evidence:**

- **#1080 as fetched:** secondary bus reset through the upstream bridge, 'No reboot, no PSU cycle', on bare metal.
- **Linux quirks.c:** a comment citing a 2025-11-13 kernel mailing-list thread says 'After asserting Secondary Bus Reset ... via a GB10 Root Port, the link may not retrain correctly.'
- **Linux vfio_pci.c:** declares module_param(disable_idle_d3).
- **Recovery tools:** the farhanjml and gengchaogit READMEs as fetched.


**sources:**

- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1080
- https://github.com/torvalds/linux/blob/master/drivers/pci/quirks.c
- https://github.com/torvalds/linux/blob/master/drivers/vfio/pci/vfio_pci.c
- https://github.com/farhanjml/proxmox-blackwell-gpu-passthrough
- https://github.com/gengchaogit/blackwell-xid-wpr2-gsp-crash-recovery


### 9. Apart from virtualization, Blackwell cards have open reports of GSP firmware crashes under long, steady llama.cpp, cuBLAS or vLLM load and after stopping a GPU ...

- **claim:** Apart from virtualization, Blackwell cards have open reports of GSP firmware crashes under long, steady llama.cpp, cuBLAS or vLLM load and after stopping a GPU container: GitHub #1111 and #1259, NVIDIA forum threads 376750, 365739 and 377221. Some need a PSU power cycle, and no fix is listed through R620.
- **verdict:** confirmed

**corrected_claim:**

Confirmed for the GitHub issues; the NVIDIA forum threads could not be opened. Details the report missed:
- #1111's host is an ASUS WRX90E-SAGE SE, the board class the report recommends.
- A commenter on #1111 stopped a related vLLM Xid 119/175/154 problem by limiting the card to 320 W (anecdotal).
- #1259's reporter avoids the failure by turning on persistence mode (nvidia-smi -pm 1), which bootstrap-brain.sh already does.
- NVIDIA's newest driver (620.85.02) still has no WPR2 self-recovery.


**evidence:**

- **#1111:** opened 2026-04-17 and still open. RTX PRO 6000 Workstation, open modules 580.126.20, llama.cpp running Qwen3-32B. It hangs after about 3,000 sequential requests (about 45 minutes), and 'Only a hard power-cycle ... recovers'. Three RTX 3090s on the same host were unaffected. No NVIDIA reply.
- **#1259:** opened 2026-07-26. RTX PRO 6000 Server Edition, driver 580.159.03, Ubuntu 26.04 with kernel 7.0. Stopping a vLLM container (tensor-parallel size 2) leads to GSP_LOCKDOWN_NOTICE and Xid 119. Workaround: nvidia-smi -pm 1.


**sources:**

- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1111
- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1259
- /home/user/selflearning/infra/vm/bootstrap-brain.sh


### 10. Ada and Ampere cards have no comparable reset reports and remain the lowest-risk passthrough choice. Ada pro cards may need compute display mode.

- **verdict:** confirmed
- **corrected_claim:** Confirmed, as an absence of reports. The compute-mode workaround for the RTX 6000 Ada comes from forums that could not be opened, so it is unverified.

**evidence:**

- Linux has no FLR quirk for Ada or Ampere cards.
- In #1111, three RTX 3090s on the same host were unaffected by the same workload.
- The farhanjml README says Ada cards do not hit the require_direct problem it works around.


**sources:**

- https://github.com/torvalds/linux/blob/master/drivers/pci/quirks.c
- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1111
- https://github.com/farhanjml/proxmox-blackwell-gpu-passthrough


### 11. Blackwell guests run only on NVIDIA's open kernel modules, which the repo already selects. Driver support: R580 long-term branch to June 2028; R620 long-term br...

- **claim:** Blackwell guests run only on NVIDIA's open kernel modules, which the repo already selects. Driver support: R580 long-term branch to June 2028; R620 long-term branch released 2026-11-04, supported to September 2029; R595 to March 2027. The 620.70.10 release notes (2026-11-23) list the RTX PRO 6000 for passthrough.
- **verdict:** corrected

**corrected_claim:**

The release dates are right: 620.70.06 is tagged 2026-11-04 and 620.70.10 2026-11-23. But the report checked release notes only up to 620.70.10, and two newer R620 releases exist: 620.73.04 (2026-11-18) and 620.85.02 (2026-12-01). R580 (580.196.11) and R595 (595.112.13) both had releases on 2026-11-23. The end-of-life dates and the passthrough board list could not be checked, because docs.nvidia.com and endoflife.date were unreachable. Requiring open modules for Blackwell is long-standing NVIDIA policy, and bootstrap-brain.sh installs the '-server-open' driver for Turing and newer cards, branch 580.


**evidence:**

- **Release dates:** tags and their commit dates on the NVIDIA open-gpu-kernel-modules repository.
- **Device IDs:** the 620.85.02 README lists RTX PRO 6000 Workstation (2BB1), Max-Q (2BB4), Server (2BB5) and RTX 5090 (2B85).
- **Repo:** bootstrap-brain.sh sets DRIVER_BRANCH=580 and chooses open modules for device IDs from 0x1e00 up.


**sources:**

- https://github.com/NVIDIA/open-gpu-kernel-modules/tags
- https://github.com/NVIDIA/open-gpu-kernel-modules/blob/620.85.02/README.md
- /home/user/selflearning/infra/vm/bootstrap-brain.sh


### 12. MIG works on an RTX PRO 6000 passed whole to one VM, with layouts of 1 x 96 GB, 2 x 48 GB or 4 x 24 GB. It needs compute display mode, a minimum VBIOS (98.02.55...

- **claim:** MIG works on an RTX PRO 6000 passed whole to one VM, with layouts of 1 x 96 GB, 2 x 48 GB or 4 x 24 GB. It needs compute display mode, a minimum VBIOS (98.02.55.00.00 Workstation, 98.02.6A.00.00 Max-Q) and driver R580 or newer. MIG mode is lost at every reboot, and enabling it triggers a GPU reset that is untested inside a VM. Option E: create a fixed 2 x 48 GB layout at every boot of the brain VM.
- **verdict:** corrected

**corrected_claim:**

The profiles are confirmed: 1g.24gb x4 (listed as the -me or +gfx variants), 2g.48gb x2 and 4g.96gb x1. NVIDIA's own MIG tooling adds three facts:
- Turning MIG mode on or off 'in all cases' requires a GPU reset.
- A reboot is needed in some cases, 'such as GPU passthrough VMs'.
- The reset fails while nvidia_drm is loaded.

On Blackwell, that VM reboot or guest-triggered reset is exactly the FLR path known to fail. So turning MIG on at every boot (option E) is a likely trigger of the reset bug, not just an untested detail. It must pass the reset-torture test before the plan changes. Not verifiable here because docs.nvidia.com was blocked: the VBIOS minimums, the DisplayModeSelector version, the driver version tables, and 'not persistent on Hopper and newer'.


**evidence:**

- **NVIDIA gpu-operator mig-manager config:** profiles listed for RTX-PRO-6000-96GB, plus an 'all-balanced' layout for device 0x2BB510DE of 2 x 1g.24gb + 1 x 2g.48gb.
- **mig-parted README:** the known issue that resets fail with nvidia_drm loaded; MIG device layouts are not persistent across reboots.
- **mig-parted deployments/systemd README:** 'enabling and disabling MIG mode is a heavy weight operation that (in all cases) requires a GPU reset'; reboots are needed in some cases, such as GPU passthrough VMs.


**sources:**

- https://github.com/NVIDIA/gpu-operator/blob/main/assets/state-mig-manager/0400_configmap.yaml
- https://github.com/NVIDIA/mig-parted
- https://github.com/NVIDIA/mig-parted/tree/main/deployments/systemd


### 13. Giving MIG slices to several VMs needs licensed NVIDIA vGPU. Proxmox documents MIG-backed vGPU on the RTX PRO 6000 Server Edition, created by hand. Official sup...

- **claim:** Giving MIG slices to several VMs needs licensed NVIDIA vGPU. Proxmox documents MIG-backed vGPU on the RTX PRO 6000 Server Edition, created by hand. Official support needs an NVIDIA entitlement plus a Proxmox subscription, and NVIDIA AI Enterprise is not officially supported.
- **verdict:** unverifiable
- **corrected_claim:** Partly supported. Proxmox's code handles NVIDIA vGPU device types. qemu-server 9.2.15 (2026-11-05) added a 'post-pci-prepare' hookscript phase for setting 'vgpu_params' or the 'gpu_instance_id' of MIG devices with NVIDIA vGPUs, which matches 'created by hand'. The support and licensing terms on the Proxmox wiki and in NVIDIA's knowledge base could not be opened.

**evidence:**

- qemu-server changelog entry 9.2.15.
- src/PVE/QemuServer/PCI.pm creates NVIDIA vGPU devices ('nvidia-<id>').
- The Proxmox admin guide has a section 'Mediated Devices (vGPU, GVT-g)'.
- pve.proxmox.com and docs.nvidia.com are outside this session's network allowlist.


**sources:**

- https://github.com/proxmox/qemu-server/blob/master/debian/changelog
- https://github.com/proxmox/qemu-server/blob/master/src/PVE/QemuServer/PCI.pm
- https://github.com/proxmox/pve-docs/blob/master/qm-pci-passthrough.adoc


### 14. OVMF's default 64-bit MMIO window (the guest address space for device memory) is 32 GB. With CPU type 'host', OVMF sizes it from the host's address bits; otherw...

- **claim:** OVMF's default 64-bit MMIO window (the guest address space for device memory) is 32 GB. With CPU type 'host', OVMF sizes it from the host's address bits; otherwise set X-PciMmio64Mb, e.g. 131072 (128 GB) per 96 GB card and 262144 or more for two.
- **verdict:** corrected

**corrected_claim:**

The mechanism is confirmed. The default window (PcdPciMmio64Size) is 0x800000000 = 32 GiB. QEMU's 'host' and 'max' CPU models turn on host-phys-bits, and OVMF then sizes the window at a quarter of the guest's physical address space. The repo's --cpu host therefore needs no override. But if an override is ever used, 131072 MB (128 GB) is likely too small for one 96 GB card. The card's large BAR (BAR1) rounds up to 128 GB and must start on a 128 GB boundary, and the card's small 64-bit BAR3 has to fit in the same window. Use at least 262144 MB per card (524288 for two). This sizing is inferred from PCI BAR rules, not tested.


**evidence:**

- **edk2 OvmfPkgX64.dsc:** 'PcdPciMmio64Size|0x800000000'.
- **edk2 MemDetect.c, PlatformDynamicMmioWindow:** MmioSpace = 1 << (PhysMemAddressWidth - 2). The source recommends 'Run qemu with host-phys-bits=on' and parses the opt/ovmf/X-PciMmio64Mb override.
- **QEMU host-cpu.c:** sets 'host-phys-bits' to true.
- **qemu-server 9.1.7:** warns that qemu64/kvm64 without pdpe1gb limits OVMF to 40 phys-bits, 'which can prevent booting VMs ... with GPU passthrough using lots of vRAM'.
- **Repo:** create-brain-vm.sh passes --cpu host.


**sources:**

- https://github.com/tianocore/edk2/blob/master/OvmfPkg/OvmfPkgX64.dsc
- https://github.com/tianocore/edk2/blob/master/OvmfPkg/Library/PlatformInitLib/MemDetect.c
- https://github.com/qemu/qemu/blob/master/target/i386/host-cpu.c
- https://github.com/proxmox/qemu-server/blob/master/debian/changelog
- /home/user/selflearning/infra/proxmox/create-brain-vm.sh


### 15. QEMU does not pass the Resizable BAR capability to the guest (QEMU issue #703, 'Can't expose read-only'). The guest sees whatever BAR size the host firmware set...

- **claim:** QEMU does not pass the Resizable BAR capability to the guest (QEMU issue #703, 'Can't expose read-only'). The guest sees whatever BAR size the host firmware set.
- **verdict:** corrected
- **corrected_claim:** This is outdated since QEMU 8.1 (2023). QEMU now exposes the Resizable BAR capability read-only, advertising only the current BAR size (if it is between 1 MB and 512 GB). Proxmox VE 9.3's QEMU 11.1 includes this. The practical conclusion still holds: the guest cannot resize the BAR, so the size must be set on the host, either in the BIOS (Above-4G decoding plus ReBAR) or through the host's sysfs resourceN_resize file (Linux 6.1 and newer) before vfio-pci takes the card.

**evidence:**

- **QEMU v7.2.0 and v8.0.0**, hw/vfio/pci.c: 'case PCI_EXT_CAP_ID_REBAR: /* Can't expose read-only */' drops the capability.
- **QEMU v8.1.0 and later** (v9.x, v10.0.0, v11.0.0, master): vfio_setup_rebar_ecap() exposes it, and its comment says it reports 'a single size, ie. the current BAR size'.
- **Linux:** drivers/pci/pci-sysfs.c gains the resourceN_resize files between v6.0 and v6.1.


**sources:**

- https://github.com/qemu/qemu/blob/v8.0.0/hw/vfio/pci.c
- https://github.com/qemu/qemu/blob/v8.1.0/hw/vfio/pci.c
- https://github.com/qemu/qemu/blob/master/hw/vfio/pci.c
- https://github.com/torvalds/linux/blob/v6.1/drivers/pci/pci-sysfs.c


### 16. Several GPUs can be passed to one VM. Peer-to-peer (P2P) traffic between them needs QEMU's x-nv-gpudirect-clique property and suitable ACS settings. The plan's ...

- **claim:** Several GPUs can be passed to one VM. Peer-to-peer (P2P) traffic between them needs QEMU's x-nv-gpudirect-clique property and suitable ACS settings. The plan's split (GPU0 serves, GPU1 trains) needs no P2P; leave ACS on and never use pcie_acs_override.
- **verdict:** confirmed
- **corrected_claim:** Confirmed. The Kata pull request #14326 is still open and unmerged (milestone 4.5). Not opened: NCCL's 'hang or corrupt memory' wording and the eurokommerz and Level1Techs results.

**evidence:**

- **QEMU master** hw/vfio/pci.c defines the vfio-pci property 'x-nv-gpudirect-clique'.
- **Kata PR #14326** (opened about 2026-11-09): the guest driver 'only enables P2P between GPUs that QEMU puts in the same clique', and 'nvidia-smi topo -p2p r' showed NS before the change.
- **Proxmox kernel:** carries an opt-in ACS-override patch (0004-pci-Enable-overrides-for-missing-ACS-capabilities).


**sources:**

- https://github.com/qemu/qemu/blob/master/hw/vfio/pci.c
- https://github.com/kata-containers/kata-containers/pull/14326
- https://github.com/proxmox/pve-kernel/tree/master/patches/kernel


### 17. Threadripper (WRX90/TRX50) and EPYC (SP5) boards usually put each CPU-attached x16 slot in its own IOMMU group. Kernels 6.8 and newer refuse a device whose firm...

- **claim:** Threadripper (WRX90/TRX50) and EPYC (SP5) boards usually put each CPU-attached x16 slot in its own IOMMU group. Kernels 6.8 and newer refuse a device whose firmware asks for a 1:1 IOMMU mapping. Consumer AM5 boards add bifurcation and chipset-grouping risks.
- **verdict:** corrected
- **corrected_claim:** The refusal entered upstream Linux in 6.6; it is not in 6.5. Proxmox users first met it with Proxmox VE 8.2's 6.8 kernel, because Proxmox VE 8.1 used 6.5. Proxmox's only relaxation knob is an opt-in Intel VT-d patch (intel_iommu=relax_rmrr), so on AMD boards the fix has to come from the BIOS. The board-specific IOMMU grouping claims come from forums and could not be verified. Threadripper PRO and EPYC SP5 CPUs have no integrated GPU, so using the BMC's VGA as the boot display is sound.

**evidence:**

- **Linux drivers/iommu/iommu.c:** the message 'Firmware has requested this device have a 1:1 IOMMU mapping, rejecting configuring the device without a 1:1 mapping' is present at tags v6.6, v6.7, v6.8 and master, and absent at v6.2 through v6.5.
- **Proxmox kernel:** the patch 0009-allow-opt-in-to-allow-pass-through-on-broken-hardwar.patch changes only drivers/iommu/intel/iommu.c.


**sources:**

- https://github.com/torvalds/linux/blob/v6.6/drivers/iommu/iommu.c
- https://github.com/torvalds/linux/blob/v6.5/drivers/iommu/iommu.c
- https://github.com/proxmox/pve-kernel/blob/master/patches/kernel/0009-allow-opt-in-to-allow-pass-through-on-broken-hardwar.patch


### 18. Proxmox VE has had an official arm64 edition since 2026-08-05 and runs on GB10 boxes. But GB10's GPU cannot be passed to a VM (firmware 1:1 IOMMU mapping; not i...

- **claim:** Proxmox VE has had an official arm64 edition since 2026-08-05 and runs on GB10 boxes. But GB10's GPU cannot be passed to a VM (firmware 1:1 IOMMU mapping; not in the nvgrace-gpu-vfio-pci table), so on a DGX Spark, CUDA and Unsloth run only in containers or a venv on the host.
- **verdict:** confirmed
- **corrected_claim:** Confirmed that GB10 cannot pass its GPU to a VM. Mainline Linux's nvgrace-gpu-vfio-pci driver lists only GH200 (0x2342, 0x2345, 0x2348), GB200 (0x2941) and one GB300 model (0x31C2). Whether the DGX Station's GB300 uses 0x31C2 is unknown. The arm64 launch date fits Proxmox's changelogs, but the press release could not be opened: arm64 subscription keys and aarch64 VM fixes appear on 2026-08-03 and 2026-08-04, and a later entry mentions an arm64 '9.2-1 ISO'.

**evidence:**

- **OpenShell issue #1780** (opened 2026-06-05, closed 2026-08-20): QEMU fails with 'Firmware has requested this device have a 1:1 IOMMU mapping'. An NVIDIA-side contributor wrote 'passthrough virtualisation of GPUs is not supported on DGX Spark at this time'.
- **Linux:** the device table in drivers/vfio/pci/nvgrace-gpu/main.c at master; quirks.c marks GB10 GPUs (GB20B, 0x2e00-0x2e3f) as requiring ATS.
- **Proxmox:** pve-manager entries 9.2.8, 9.2.9 and 9.2.39.


**sources:**

- https://github.com/NVIDIA/OpenShell/issues/1780
- https://github.com/torvalds/linux/blob/master/drivers/vfio/pci/nvgrace-gpu/main.c
- https://github.com/torvalds/linux/blob/master/drivers/pci/quirks.c
- https://github.com/proxmox/pve-manager/blob/master/debian/changelog


### 19. ARM prices (US, new): GB10 boxes cost about $5,000-7,000 after an October 2026 rise (DGX Spark Founders Edition 4 TB $6,950; ASUS GX10 1 TB $5,999, 4 TB $7,999)...

- **claim:** ARM prices (US, new): GB10 boxes cost about $5,000-7,000 after an October 2026 rise (DGX Spark Founders Edition 4 TB $6,950; ASUS GX10 1 TB $5,999, 4 TB $7,999). DGX Station GB300 desktops cost $85,000-160,182.
- **verdict:** unverifiable
- **corrected_claim:** Not verified in this session. If true, these are large rises over the 2025 launch prices (DGX Spark $3,999; ASUS GX10 1 TB about $2,999, from prior knowledge). Get dated quotes from NVIDIA or retailers before relying on them.

**evidence:**

- The web search budget was used up before this check began.
- Retailer and price-tracker sites are not in the session's network allowlist.


**sources:**



### 20. AMD is not a drop-in alternative. The Radeon AI PRO R9700 32 GB has no confirmed clean reset in a VM. vendor-reset covers only Polaris, Vega and Navi 10/12/14. ...

- **claim:** AMD is not a drop-in alternative. The Radeon AI PRO R9700 32 GB has no confirmed clean reset in a VM. vendor-reset covers only Polaris, Vega and Navi 10/12/14. Unsloth's AMD support is clearest on Instinct cards. The R9700 costs about $1,700.
- **verdict:** confirmed
- **corrected_claim:** The reset coverage is confirmed, and Unsloth names no RDNA4 card. Proxmox kernel 7.0.14-29 (2026-11-06) only now fixed Navi 1x and 2x cards becoming unreachable after a reset when moved from amdgpu to vfio-pci; nothing covers RDNA4. The price could not be verified (the card launched at $1,299 in 2025, from prior knowledge).

**evidence:**

- **vendor-reset README:** its supported table lists Polaris 10/11/12, Vega 10/20 and Navi 10/12/14, and no RDNA2, RDNA3 or RDNA4 cards.
- **pve-kernel changelog:** entry 7.0.14-29.
- **Unsloth README:** points to an AMD guide and a separate unsloth-rocm image, and names no RDNA4 card.


**sources:**

- https://github.com/gnif/vendor-reset
- https://github.com/proxmox/pve-kernel/blob/master/debian/changelog
- https://github.com/unslothai/unsloth


### 21. Apple Silicon cannot host this design: no CUDA, no Proxmox, and no GPU passthrough to Linux VMs. The M5 Ultra Mac Studio was announced 2026-08-25 and starts at ...

- **claim:** Apple Silicon cannot host this design: no CUDA, no Proxmox, and no GPU passthrough to Linux VMs. The M5 Ultra Mac Studio was announced 2026-08-25 and starts at $5,499 (96 GB).
- **verdict:** unverifiable
- **corrected_claim:** The architectural points are established. The M5 Ultra's date and prices could not be checked. The current Unsloth README mentions MLX on Apple Silicon only under 'Chat only mode', which fits the report's 'training support still maturing'.

**evidence:**

- The Unsloth README was fetched.
- 9to5mac and TechRepublic were unreachable.


**sources:**

- https://github.com/unslothai/unsloth


### 22. US GPU prices have risen far above launch prices:


**claim:**

US GPU prices have risen far above launch prices:
- RTX PRO 6000 Max-Q, new: $14,999-16,290.
- RTX 5090: $6,499-11,849 new; $7,299.99 at Amazon; about $6,100 used.
- RTX 6000 Ada: $6,800-7,500 street; eBay average $9,580.
- RTX 4090, used: $3,023-3,341.
- RTX 3090, used: $1,500-1,725.

- **verdict:** unverifiable

**corrected_claim:**

Unverified. Two red flags:
- The used RTX 6000 Ada eBay average ($9,580) is above the quoted new street price ($6,800-7,500), so at least one source is stale.
- The figures contradict the repo's own December 2026 price table (PLAN.md section 1: RTX 5090 about $4,000; used 3090 $900-1,400).

Every price needs a dated retailer quote before purchase. All are US prices; the user's country is unknown.


**evidence:**

- PLAN.md lines 40-51 hold the repo's own price table.
- There was no web search or retailer access in this session.


**sources:**

- /home/user/selflearning/docs/PLAN.md


### 23. Power and size figures: RTX 6000 Ada is a 300 W blower card with 48 GB; RTX PRO 6000 Max-Q is 300 W; RTX 5090 is 575 W.

- **verdict:** confirmed
- **corrected_claim:** Confirmed from NVIDIA's published specifications (prior knowledge; pages not re-opened). Worth adding: the RTX PRO 6000 Workstation Edition draws 600 W. Two of them plus the rest of the system exceed the roughly 1,440 W continuous budget of a US 15 A / 120 V circuit.
- **evidence:** NVIDIA product specifications (established); not re-fetched in this session.

**sources:**



### 24. Repo state:


**claim:**

Repo state:
- setup-vfio.sh blacklists only nouveau and the nvidia* modules (no nova_core, no disable_idle_d3).
- create-brain-vm.sh uses --cpu host.
- bootstrap-brain.sh installs the R580 driver with open modules.
- M0-RUNBOOK step 11 tests 5 qm reboots.

- **verdict:** confirmed
- **corrected_claim:** Confirmed by reading the files.

**evidence:**

- **setup-vfio.sh** lines 241-263: the options line is 'options vfio-pci ids=$IDS disable_vga=1'; the blacklist covers nouveau, nvidia, nvidiafb, nvidia_drm, nvidia_modeset and nvidia_uvm.
- **create-brain-vm.sh:** line 187 is '--cpu host'; line 226 passes the card as '--hostpciN <slot>,pcie=1', which includes every function.
- **bootstrap-brain.sh:** DRIVER_BRANCH=580; open modules for device IDs from 0x1e00 up.
- **M0-RUNBOOK.md:** line 244 is the heading 'Passthrough survives 5 reboots'.


**sources:**

- /home/user/selflearning/infra/proxmox/setup-vfio.sh
- /home/user/selflearning/infra/proxmox/create-brain-vm.sh
- /home/user/selflearning/infra/vm/bootstrap-brain.sh
- /home/user/selflearning/docs/M0-RUNBOOK.md


### 25. Blackwell rule: sl-kill (stopping) stays as is, and any brain VM restart goes through a host reboot.

- **verdict:** corrected

**corrected_claim:**

sl-kill stops the VM hard by default ('qm stop --skiplock'); it tries a clean shutdown first only with --graceful. A hard stop skips the guest driver's GSP shutdown. That leaves exactly the stale-WPR2 state that neither FLR nor a link reset clears (#1523), and NVIDIA staff say a cold boot recovers it. So after a hard kill on Blackwell, plan for a BMC cold power cycle (power off, wait, power on), not a warm host reboot. Use a clean guest shutdown in every planned path (UPS shutdown via NUT, maintenance, kernel updates), and keep the hard stop for emergencies.


**evidence:**

- sl-kill lines 136-147: the hard stop is the default.
- Issues #1523 and #1442 as fetched.


**sources:**

- /home/user/selflearning/infra/proxmox/sl-kill
- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1523
- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1442


### 26. Kernel policy: keep both 7.0 and 6.17 installed, pin whichever passes the reset test with proxmox-boot-tool kernel pin, and record it in versions.lock.

- **verdict:** corrected
- **corrected_claim:** Proxmox's 6.17 series stopped getting builds after 6.17.13-21 (2026-07-28), while 7.0 is still being updated (7.0.14-32 on 2026-12-02). Pinning 6.17 for the long term means running without kernel security fixes since July 2026. Use 6.17 only as a short diagnostic fallback. Pin a tested 7.0.14-x build instead, and re-run the reset test before each kernel update.

**evidence:**

- The pve-kernel trixie-6.17 branch changelog ends at 6.17.13-21, dated Tue 28 Jul 2026.
- master is at 7.0.14-32, dated Wed 02 Dec 2026.


**sources:**

- https://github.com/proxmox/pve-kernel/blob/trixie-6.17/debian/changelog
- https://github.com/proxmox/pve-kernel/blob/master/debian/changelog


### 27. Back up the brain VM only in PBS snapshot mode (never stop mode). Pre-night snapshots stay disk-only, because RAM-state snapshots are impossible with passthroug...

- **claim:** Back up the brain VM only in PBS snapshot mode (never stop mode). Pre-night snapshots stay disk-only, because RAM-state snapshots are impossible with passthrough.
- **verdict:** confirmed

**corrected_claim:**

Confirmed from the code:
- Proxmox has no passthrough (hostpci) blocker in its backup or disk-snapshot code.
- Its only blockers for snapshots that include RAM state are AMD SEV, Intel TDX and virtiofs.
- QEMU refuses RAM snapshots of a VM whose VFIO device does not support migration (established QEMU behaviour).
- Stop-mode backups would run the faulty reset path.

Still test on 9.3, as the report says.


**evidence:**

- **qemu-server:** check_non_migratable_resources in src/PVE/QemuMigrate/Helpers.pm, and __snapshot_assert_no_blockers in src/PVE/QemuConfig.pm.
- **Backups:** src/PVE/VZDump/QemuServer.pm never mentions hostpci.
- **Changelog:** 'fix #3577: prevent suspension for VMs with pci passthrough'.


**sources:**

- https://github.com/proxmox/qemu-server/blob/master/src/PVE/QemuMigrate/Helpers.pm
- https://github.com/proxmox/qemu-server/blob/master/src/PVE/QemuConfig.pm
- https://github.com/proxmox/qemu-server/blob/master/debian/changelog


### 28. Option F cons: Proxmox recommends running Docker in VMs, not LXC, and a host NVIDIA driver is tied to Proxmox kernel updates (build breakage on 7.0 reported).

- **verdict:** confirmed
- **corrected_claim:** Confirmed, with a nuance. Proxmox now offers OCI 'Application Containers' as a technology preview, but still says that nesting containers inside a VM 'remains a recommended practice' when maximum isolation is needed. Proxmox kernels 7.0.14-20 through 7.0.14-25 broke building the NVIDIA open kernel modules; 7.0.14-26 fixed it (2026-10-22, bug #8153).

**evidence:**

- **pve-docs pct.adoc:** lines 61-72 and 354-357.
- **pve-kernel changelog, 7.0.14-26:** 'fix #8153: revert a CXL change that broke building the NVIDIA open GPU kernel modules since 7.0.14-20'.


**sources:**

- https://github.com/proxmox/pve-docs/blob/master/pct.adoc
- https://github.com/proxmox/pve-kernel/blob/master/debian/changelog


### 29. Option H (NVIDIA vGPU) needs paid drivers and a licence server, which conflicts with the plan's offline brain.

- **verdict:** corrected

**corrected_claim:**

The licence server does not have to be online. NVIDIA's licensing system has an on-premises appliance (the Delegated License Service, DLS) that can run without internet access, at the cost of one more VM plus the licence fees. The real objections are:
- the cost;
- the extra host driver tied to Proxmox kernel updates;
- NVIDIA AI Enterprise not being officially supported on Proxmox (unverified here).

- **evidence:** Based on prior knowledge of how NVIDIA's licensing system works; NVIDIA's documentation was unreachable in this session.

**sources:**




## missed_points

- **Hard kill means a cold power cycle on Blackwell.** sl-kill stops the brain VM hard by default ('qm stop --skiplock'). That skips the guest driver's GSP shutdown and leaves stale WPR2, which neither FLR nor a link reset clears. Recovery then needs a BMC cold power cycle, not a warm host reboot. Every planned stop (UPS shutdown via NUT, maintenance windows, kernel updates, backups) should be a clean guest shutdown. The headless guest should blacklist nvidia_drm and nvidia_modeset (the #1523 workaround).
- **Persistence mode already helps.** bootstrap-brain.sh turns on persistence mode, which is the #1259 reporter's workaround for the GSP lockdown (Xid 119) after a vLLM container stops. Keep it: it also keeps the driver loaded through gpu-steward's container handovers. A power cap (320 W in a #1111 comment) is a further anecdotal mitigation that gpu-steward can already apply.
- **Linux's reset_method file can switch the reset method without a kernel patch.** Each PCI device's sysfs reset_method file (Linux 5.15 and newer) selects or disables the reset method. The reset-torture matrix should cover the default (FLR), 'bus', and no reset, plus R580 against R620 drivers. Mainline Linux has no NVIDIA FLR quirk as of 7.4-rc5. GB10 root ports have an upstream quirk that blocks bus reset.
- **NVIDIA's newest driver still cannot recover a stuck card.** Driver 620.85.02 (2026-12-01) still aborts GSP boot on an unexpected WPR2 and only logs that the GPU 'may need to be reset'. The report checked release notes only up to 620.70.10 and missed 620.73.04 (2026-11-18) and 620.85.02. In #1442 the WPR2 failure stopped reproducing on stock 615.78.08 on bare metal, so driver version belongs in the test matrix.
- **The stale-WPR2 failure does not depend on the hypervisor.** It was reproduced under FreeBSD bhyve (#1523), so it applies to KVM as well. The GSP hang in #1111 happened on an ASUS WRX90E-SAGE SE, the very board class recommended, while RTX 3090s in the same host were unaffected.
- **MIG option E is riskier than the report says.** NVIDIA's own mig-parted docs say MIG mode changes need a GPU reset in all cases and sometimes a reboot in passthrough VMs, and that the reset fails while nvidia_drm is loaded. On Blackwell that reboot or reset is the defective FLR path, so enabling MIG at every boot inside the brain VM could itself trigger the bug. Test it explicitly before changing PLAN section 6.
- **Corrections to the kernel facts behind the plan's kernel policy:**
  - Proxmox stopped shipping nova_core on 2026-05-14 (7.0.2-3). The nova blacklist is a harmless no-op, and 7.0 passthrough regressions need another explanation, such as the 1:1 IOMMU-mapping refusal.
  - The 6.17 series got its last build on 2026-07-28, so it is not a long-term pin.
  - No 7.3 Proxmox kernel exists in Proxmox's kernel source mirror.
- **X-PciMmio64Mb=131072 is likely too small for one 96 GB card.** The card's 128 GB BAR1 must start on a 128 GB boundary, and its 64-bit BAR3 needs room in the same window. Use at least 262144 MB per card if overriding, or rely on OVMF's dynamic window with --cpu host (a quarter of the guest address space).
- **The ReBAR statement is outdated.** QEMU 8.1 and newer expose ReBAR to the guest read-only at the current size. The host can set the BAR size through the sysfs resourceN_resize files (Linux 6.1 and newer) before vfio-pci binds. This helps if the BIOS ReBAR setting is limited.
- **The 1:1 IOMMU-mapping refusal started in Linux 6.6, not 6.8.** Proxmox's opt-in relaxation patch (relax_rmrr) covers Intel VT-d only. On AMD WRX90/TRX50/SP5 boards only a BIOS fix helps, which makes BIOS quality and the vendor's update record part of board selection.
- **Proxmox's MIG-backed vGPU support is very new.** qemu-server 9.2.15 (2026-11-05) added a 'post-pci-prepare' hookscript phase for setting gpu_instance_id on MIG devices, so it is still largely manual.
- **NVIDIA vGPU licensing can run offline.** The on-premises licence appliance (DLS) works disconnected, so option H's objection is cost and complexity, not the need for internet.
- **Home power limits matter for the card choice.** The RTX PRO 6000 Workstation Edition draws 600 W; two of them plus the platform exceed a US 15 A / 120 V circuit's roughly 1,440 W continuous budget. That favours 300 W Max-Q cards or a 20 A circuit.
- **Research limits of this check.** The shared web-search budget (200 per turn) was used up before it began. pve.proxmox.com and docs.nvidia.com are outside the session's network allowlist and must be allowed before these can be verified:
  - the MIG prerequisites (VBIOS minimums, DisplayModeSelector, MIG persistence);
  - the vGPU and NVIDIA AI Enterprise support terms;
  - the Proxmox wiki's MMIO advice;
  - driver end-of-life dates;
  - all prices;
  - the forum threads.
  
  Everything verified here came from GitHub (pages and git mirrors of Proxmox, QEMU, Linux, edk2 and NVIDIA). A follow-up turn can continue once search or those hosts are available.

## overall

The researcher's main conclusions hold up against primary sources:
- **Blackwell reset defect:** Blackwell passthrough still carries a real reset defect with no upstream fix. Mainline Linux 7.4-rc5 has no NVIDIA FLR quirk. NVIDIA's newest driver (620.85.02, 2026-12-01) still aborts on a stale WPR2 and cannot recover a stuck card. Issue #1523 (2026-11-05) shows that only a host power cycle clears it.
- **Ada and Ampere** are the lower-risk choice.
- **GB10 boxes** cannot pass their GPU to a VM. This is confirmed by the mainline nvgrace-gpu-vfio-pci table and OpenShell #1780.
- **Two GPUs:** the plan's split needs no P2P.
- **Repo state** is described correctly.

Several load-bearing details are wrong or outdated:
- **nova_core:** Proxmox stopped shipping it in kernel 7.0.2-3 on 2026-05-14, before 9.2 was released. So it probably did not cause the 7.0.6-2 crash (bug 7548).
- **Kernel 7.3 opt-in:** not found; Proxmox's kernel source mirror is still on 7.0.
- **ReBAR:** QEMU has exposed it read-only since 8.1.
- **1:1 IOMMU-mapping refusal:** upstream since Linux 6.6, not 6.8.
- **#1442 and #1523 context:** #1442 is bare metal, and its WPR2 failure no longer reproduces on 615.78.08; #1523 is FreeBSD bhyve with an RTX PRO 4000.
- **MMIO override size:** 128 GB per 96 GB card is likely too small.
- **Kernel pin:** 6.17 has had no Proxmox builds since July 2026, so it is a poor long-term pin.
- **MIG option E:** NVIDIA's own tooling says MIG mode changes always need a GPU reset, and sometimes a VM reboot in passthrough. That collides with the Blackwell FLR bug.
- **Kill switch:** sl-kill's default hard stop likely means a BMC cold power cycle on Blackwell, not just a host reboot.
- **Option H:** NVIDIA's licence server can run on-premises and offline.

Not checked: no price could be verified (all US prices, user country unknown), and the RTX 6000 Ada figures are internally inconsistent. The Proxmox wiki, NVIDIA docs and forum claims are also unverified, because the search budget was exhausted and pve.proxmox.com and docs.nvidia.com are blocked in this session.

Net effect on the buying decision:
- Ada (option A), or two boxes (option G), remains the safer virtualization path.
- Blackwell (option B) stays medium risk. It is acceptable only after a cold-cycle-aware reset-torture test inside the return window.
- MIG (option E) should not be counted on until it survives that test.

