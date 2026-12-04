# Researcher report: Proxmox and GPU passthrough compatibility

## lens

virtualization: Proxmox VE 9 + GPU passthrough (vfio) for the brain VM

## summary

As of 2026-12-04, Proxmox VE 9.3 (released 2026-11-25: kernel 7.0 by default, 7.3 optional, QEMU 11.1) still passes NVIDIA GPUs to a q35/OVMF Linux VM the way the repo already does it. The risk depends on the GPU generation.

**Blackwell cards (RTX 5090, RTX PRO 6000 and the other GB20x cards)** still have an unfixed reset defect. When the VM stops or reboots, the host resets the card (a function-level reset, FLR), and that reset can fail because the card's GSP firmware state (WPR2) survives it. The card then stays dead until the host reboots, and some reports need a full cold power cycle.
- NVIDIA reportedly calls it a device-firmware defect.
- An April 2026 kernel patch to skip FLR on these cards was pushed back by reviewers.
- New reports kept arriving through November 2026: an RTX PRO 6000 Max-Q thread, and issue #1523 on driver 615.
- The switch to kernel 7.0 in Proxmox VE 9.2/9.3 added a second problem: the new in-kernel `nova_core` driver grabs the card (installer hang, host crash at VM start, Proxmox bug 7548).
- Blackwell also has open reports of GSP firmware crashes on bare metal under long, steady llama.cpp, cuBLAS or vLLM load, some needing a power-supply cycle. How common this is remains unknown.

**Ada and Ampere cards** have no comparable reports. They are the low-risk passthrough choice.

**MIG on the RTX PRO 6000:** passing the whole card to the brain VM still allows MIG inside it (2 x 48 GB or 4 x 24 GB). This could give "serve while training" on a single card. Requirements: compute display mode, a minimum VBIOS, and R580 or newer. MIG mode must be re-enabled at every boot. Splitting the slices across several VMs needs licensed NVIDIA vGPU.

**ARM (DGX Spark GB10, DGX Station GB300), AMD and Apple** cannot give this plan its GPU VM:
- Proxmox has had an official arm64 edition since 2026-08-05, but GB10's GPU cannot be passed to a VM.
- AMD RDNA4 cards have no confirmed clean reset in a VM.
- Apple has no CUDA and no Proxmox.

**Lowest-risk setup:**
- A single-socket AMD workstation or server board with a BMC (remote power control).
- A tested, pinned Proxmox kernel, with `nova_core` blacklisted and `vfio-pci disable_idle_d3=1`.
- A headless brain VM whose driver shuts down cleanly.
- Either Ada cards, or RTX PRO 6000 cards with the rule "brain VM restart = host reboot".
- A decisive reset-torture test plus a 72-hour soak inside the return window, with a fallback already decided: a two-box design or Ada cards.

**Limits of this research:**
- WebFetch could not open cloudrift.ai, forum.proxmox.com or ratatoskr.run (they are outside the session's network allowlist).
- The web search budget for this turn ran out.
- The findings therefore rest on search-engine summaries of the cited pages. Read the primary pages before buying.
- Prices are US prices; the user's country is unknown.

## findings

### 1. Blackwell passthrough (RTX 5090, RTX PRO 6000 Workstation and Max-Q, and other GB20x cards such as RTX PRO 2000 and RTX 5070 Ti/5080) still has an unresolved re...

- **claim:** Blackwell passthrough (RTX 5090, RTX PRO 6000 Workstation and Max-Q, and other GB20x cards such as RTX PRO 2000 and RTX 5070 Ti/5080) still has an unresolved reset defect. After a VM stop or reboot, the host's FLR can fail and the card stays unusable until a host reboot. Some reports need a full cold power cycle.

**evidence:**

- **Original report:** CloudRift's bounty post (dated 2025-08-06) shows 'not ready 65535ms after FLR; giving up' and host soft lockups; only a reboot recovered. Tom's Hardware and TechPowerUp covered it in Aug-Sep 2025.
- **Reports through late 2026:**
  - NVIDIA developer forum: RTX PRO 6000 Max-Q (10de:2bb4, VBIOS 98.02.6A.00.03, QEMU 8.2). FLR fails when vfio-pci releases the card after guest shutdown; the GPU is inaccessible until a cold power cycle. Posted about 40 days before 2026-12-04.
  - Proxmox forum: RTX PRO 2000 Blackwell failing FLR.
  - RTX 5070 Ti 'D3/FLR reset loop' threads.
- **NVIDIA's own tracker** (open-gpu-kernel-modules):
  - #1442 (GB202): FLR and secondary bus reset do not reliably clear stale WPR2.
  - #1523 (GB203, driver 615.71.09, opened about 29 days before 2026-12-04): see the mitigations finding.
- **No fix in release notes:** none found in NVIDIA's 580, 595, 620.70.06 or 620.70.10 notes.


**sources:**

- https://www.cloudrift.ai/blog/bug-bounty-nvidia-reset-bug
- https://www.tomshardware.com/pc-components/gpus/rtx-5090-pro-6000-bug-forces-host-reboot
- https://www.techpowerup.com/340754/nvidia-geforce-rtx-5090-and-rtx-6000-pro-plagued-by-the-virtualization-reset-bug
- https://forums.developer.nvidia.com/t/rtx-pro-6000-blackwell-max-q-10de-2bb4-flr-fails-on-vfio-pci-release-after-kvm-guest-shutdown-gpu-inaccessible-until-cold-power-cycle/386790
- https://forum.proxmox.com/threads/rtx-pro-2000-blackwell-gb20x-passthrough-%E2%80%94-device-fails-flr-not-ready-65535ms-after-flr-giving-up.185205/
- https://forum.proxmox.com/threads/passthrough-rtx-6000-5090-cpu-soft-bug-lockup-d3cold-to-d0-after-guest-shutdown.168424/
- https://forum.level1techs.com/t/do-your-rtx-5090-or-general-rtx-50-series-has-reset-bug-in-vm-passthrough/228549
- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1442
- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1523
- https://docs.nvidia.com/datacenter/tesla/tesla-release-notes-620-70-10/index.html

- **as_of:** 2026-12-04 (newest reports Oct-Nov 2026)
- **confidence:** high

### 2. There is no upstream fix. NVIDIA reportedly calls it a known device-firmware defect. The April 2026 kernel quirk to skip FLR on the RTX 5090 was pushed back and...

- **claim:** There is no upstream fix. NVIDIA reportedly calls it a known device-firmware defect. The April 2026 kernel quirk to skip FLR on the RTX 5090 was pushed back and not merged as far as found. CloudRift's 'Now resolved' note could not be verified.

**evidence:**

- **Kernel patch:** the linux-pci patch 'PCI: Avoid FLR for NVIDIA 5090 GPU' (2026-04-16) adds FLR quirks after FLR timeouts at VM shutdown. A reply says the maintainer was told of 'a known device firmware defect' and that 'blanket disabling FLR without detecting good and bad FW is not a good idea'. This implies some firmware versions behave and some do not. No merge record was found.
- **2025 mitigation:** NVIDIA reportedly pointed users to proxmox-kernel-6.14.8-2 as a mitigation, not a fix (Igor'sLAB, TweakTown).
- **CloudRift note:** search snippets show the bounty page now says 'Now resolved'. The fix details were not visible, and the page could not be opened from this session.


**sources:**

- https://ratatoskr.run/linux-pci/2026/04/3515801/t
- https://www.igorslab.de/en/when-high-end-becomes-a-risk-rtx-5090-rtx-pro-6000-struggle-with-virtualization-bug/
- https://www.tweaktown.com/news/107609/rtx-5090-and-rtx-pro-6000-gpu-have-a-new-bug-need-a-full-system-reboot-after-virtualization/index.html
- https://www.cloudrift.ai/blog/bug-bounty-nvidia-reset-bug

- **as_of:** 2026-04-16 patch; status checked 2026-12-04
- **confidence:** medium

### 3. The mitigations are anecdotal. The most relevant one for this project is a clean driver shutdown inside the headless guest: in issue #1523, a hang while unloadi...

- **claim:** The mitigations are anecdotal. The most relevant one for this project is a clean driver shutdown inside the headless guest: in issue #1523, a hang while unloading nvidia_modeset leaves the GSP running, so the next VM start fails.

**evidence:**

- **#1523:** in a headless passthrough VM, the nvidia_modeset unload hangs in nvRmVTSwitch. GSP never shuts down, WPR2 stays up, and the next initialization fails until the host is power-cycled.
- **Guest driver changes:** one Level1Techs/Proxmox user stopped host crashes with 'nvidia-drm modeset=0' in the guest. Another found that unloading the guest driver before shutdown made crashes manageable.
- **disable_idle_d3:** vfio-pci disable_idle_d3=1 stopped D3cold failures for one Level1Techs user (Jan 2026 thread). An Unraid RTX 5090 owner was stable only with PCIe power management and ASPM off and the audio function removed, and says the parameter alone does not fix the reset.
- **Pass only function .0:** an ASUS X870E thread reports this keeps the x16 link, because no bus reset happens.
- **Bus-reset recovery:** in #1080, a secondary bus reset through the upstream bridge recovered one card without a reboot. Another forum post saw a bus reset break the link, and a 2025 kernel thread on GB10 reports a rare root-port hang after a bus reset.
- **Hack to avoid:** the farhanjml module clears the kernel's 'require_direct' flag for Blackwell. It overrides a firmware safety request.


**sources:**

- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1523
- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1080
- https://forum.level1techs.com/t/rtx-50-series-vfio-passthrough-and-unable-to-change-power-state-from-d3cold-to-d0-device-inaccessible/244090
- https://forums.unraid.net/topic/195807-rtx-5090-gb202-passthrough-stable-gpu-no-audio-reset-bug-isolated/
- https://forum.proxmox.com/threads/asus-x870e-pcie-x8-bifurcation-bug-with-rtx-5090-vfio-passthrough.178461/
- https://github.com/gengchaogit/blackwell-xid-wpr2-gsp-crash-recovery
- https://lkml.iu.edu/2511.2/03105.html
- https://github.com/farhanjml/proxmox-blackwell-gpu-passthrough

- **as_of:** 2025-08 to 2026-11
- **confidence:** low

### 4. Proxmox VE 9.3 (2026-11-25) is current: Debian 13.8, QEMU 11.1, kernel 7.0 by default with 7.3 opt-in. Since 9.2 (2026-05-21, kernel 7.0, QEMU 11.0), the in-ker...

- **claim:** Proxmox VE 9.3 (2026-11-25) is current: Debian 13.8, QEMU 11.1, kernel 7.0 by default with 7.3 opt-in. Since 9.2 (2026-05-21, kernel 7.0, QEMU 11.0), the in-kernel nova_core driver has caused NVIDIA-specific regressions.

**evidence:**

- **9.2:** the Proxmox roadmap and Heise confirm kernel 7.0 and QEMU 11.0.
- **9.3:** Virtualization Howto, inett and others report the 9.3 versions (secondary sources).
- **Installer hang:** the 9.2 installer hangs at 'waiting for /dev to be fully populated' on RTX cards while nova_core claims the GPU. The 9.1 ISO installs fine; nomodeset helps only after installation.
- **Host crash:** an RTX 5090 VM start crashes the host on 7.0.6-2-pve but works on 6.17.13-13-pve. This is tracked as Proxmox bug 7548; its status is unknown.
- **RTX 5070 Ti hang:** linked to nova_core and fixed by booting 6.14.8-2-pve or binding the IDs explicitly to vfio-pci.
- **Usual advice:** blacklist nova_core, nova_drm and nova, and add 'softdep nova_core pre: vfio-pci'. This did not fix every report.


**sources:**

- https://pve.proxmox.com/wiki/Roadmap
- https://www.heise.de/en/news/Proxmox-VE-9-2-with-Dynamic-Load-Balancer-and-Linux-Kernel-7-0-11304744.html
- https://www.virtualizationhowto.com/2026/11/proxmox-ve-9-3-is-here-with-a-big-upgrade-for-shared-storage/
- https://www.inett.lu/en/news/proxmox-ve-9-3/
- https://forum.proxmox.com/threads/proxmox-9-2-installer-hangs-waiting-for-dev-to-be-fully-populated.183838/
- https://forum.proxmox.com/threads/pcie-passthrough-crashes-host.184188/
- https://forum.proxmox.com/threads/gpu-passthrough-hang-lockup-after-kernel-update-%E2%80%94-rtx-5070-ti-gb203-blackwell-%E2%80%94-7-0-6-2-pve-regression.184197/
- https://gist.github.com/mattmorganpdx/00e7a2c7c82d4b8cd8dd0636771734f5

- **as_of:** 2026-11-25 (9.3 release); forum reports May-Nov 2026
- **confidence:** medium

### 5. Independent of virtualization, Blackwell has open reports of GSP-firmware crashes under exactly this project's workload: long, steady llama.cpp, cuBLAS or vLLM ...

- **claim:** Independent of virtualization, Blackwell has open reports of GSP-firmware crashes under exactly this project's workload: long, steady llama.cpp, cuBLAS or vLLM runs, and stopping a GPU container. Some need a PSU power cycle. No fix is listed through R620.

**evidence:**

- **#1111:** silent hard hang on an RTX PRO 6000 after about 45 minutes / about 3,000 sequential llama.cpp requests (580.126.20, open modules). It was still unresolved per a June 2026 write-up.
- **Forum 376750:** deterministic Xid 120 GSP panic under sustained cuBLAS (595.84). One poster reproduced it on the 580, 595, 610 and 615 branches. An NVIDIA moderator acknowledged an internal bug (6426268).
- **Forum 365739:** recurring full-chip reset during sustained LLM inference that needs a PSU power cycle.
- **Forum 377221:** card falls off the bus, Xid 79 then 154 (580.159.03).
- **#1259:** Xid 119 / GSP lockdown on the next GPU open after stopping a vLLM Docker container.
- **R620 notes:** 620.70.06 and 620.70.10 list no GSP fix.
- **Caveat:** these are self-selected reports; some may be power or riser problems.


**sources:**

- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1111
- https://forums.developer.nvidia.com/t/deterministic-xid-120-gsp-kernel-panic-on-rtx-pro-6000-blackwell-under-sustained-cublas-workload-595-84/376750
- https://forums.developer.nvidia.com/t/rtx-pro-6000-blackwell-gb202-recurring-full-chip-reset-during-sustained-llm-inference-requires-psu-power-cycle-to-recover/365739
- https://forums.developer.nvidia.com/t/rtx-pro-6000-blackwell-falls-off-the-bus-under-load-xid-79-xid-154-driver-580-159-03/377221
- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1259
- https://dev.to/kohei_wada/running-blackwell-rtx-5090-headless-247-the-real-boss-is-the-gsp-hang-and-i-took-it-with-a-cjj
- https://docs.nvidia.com/datacenter/tesla/tesla-release-notes-620-70-06/index.html

- **as_of:** 2026-06 to 2026-11
- **confidence:** medium

### 6. Ada and Ampere cards have no comparable reset reports and remain the lowest-risk choice for passthrough. Ada pro cards may need compute display mode to pass thr...

- **claim:** Ada and Ampere cards have no comparable reset reports and remain the lowest-risk choice for passthrough. Ada pro cards may need compute display mode to pass through.

**evidence:**

- **Older cards:** CloudRift and Tom's Hardware note that no issues were reported with older cards such as the RTX 4090. The defect looks specific to Blackwell.
- **RTX 6000 Ada:** Proxmox and NVIDIA forum threads report passthrough working after switching the card to compute mode with displaymodeselector.
- **RTX 3090:** host-reboot needs appear mostly with Windows guests (Code 43) or when the audio function is left out of the VM.
- **Caveat:** absence of reports is not proof.


**sources:**

- https://www.tomshardware.com/pc-components/gpus/rtx-5090-pro-6000-bug-forces-host-reboot
- https://forum.proxmox.com/threads/pci-passthrough-not-working-with-proxmox8-and-rtx6000-ada.138848/
- https://forums.developer.nvidia.com/t/passthrough-rtx-6000-ada-to-proxmox-vm-linux-driver-crash-follow-up-better-solution/258997
- https://forum.proxmox.com/threads/windows-11-vm-wont-boot-with-rtx-3090-passthrough.138146

- **as_of:** 2025-08 to 2026
- **confidence:** medium

### 7. In the guest, Blackwell runs only on NVIDIA's open kernel modules, which the repo already selects. Both R580 LTSB and the new R620 LTSB support these cards.


**evidence:**

- **Open modules only:** the NVIDIA 595.84 README says 'Blackwell and later are only supported by the open kernel modules'.
- **R580:** supported to June 2028.
- **R620:** released 2026-11-04 as LTSB with support to September 2029, and now in Ubuntu's multiverse updates for 22.04, 24.04, 26.04 and 26.10.
- **R595:** production branch, supported to March 2027.
- **Passthrough support:** the 620.70.10 Data Center notes (2026-11-23) list the RTX PRO 6000 among passthrough-supported boards.


**sources:**

- https://download.nvidia.com/XFree86/Linux-x86_64/595.84/README/kernel_open.html
- https://endoflife.date/nvidia
- https://www.itechtics.com/eol/nvidia-drivers/
- https://commandlinux.com/news/nvidia-620-driver-lands-in-ubuntus-official-repositories-for-four-releases
- https://docs.nvidia.com/datacenter/tesla/tesla-release-notes-620-70-10/index.html

- **as_of:** 2026-11-23
- **confidence:** high

### 8. MIG works on an RTX PRO 6000 passed whole to one VM. That one VM gets all the slices and uses the same tools as bare metal, with layouts of 1 x 96 GB, 2 x 48 GB...

- **claim:** MIG works on an RTX PRO 6000 passed whole to one VM. That one VM gets all the slices and uses the same tools as bare metal, with layouts of 1 x 96 GB, 2 x 48 GB or 4 x 24 GB. There are prerequisites, and MIG mode is lost at every reboot.

**evidence:**

- **Passthrough support (NVIDIA):** the vGPU FAQ and knowledge base say a MIG-enabled GPU can be passed through to a single VM, which sees all its slices. The MIG guide says Linux guests use the same workflow and profiles as bare metal.
- **Profiles:** 1g.24gb (up to 4), 2g.48gb (up to 2), 4g.96gb (1).
- **Display mode:** Workstation and Max-Q cards must first be set to compute mode with DisplayModeSelector 1.72.0 or newer; this disables display output.
- **Minimum VBIOS:** 98.02.55.00.00 (Workstation) and 98.02.6A.00.00 (Max-Q), per NVIDIA's table as reproduced by Exxact and HPCWIKI. One forum user had no MIG on 98.02.52.00.02. The Max-Q FLR report above ran 98.02.6A.00.03, so a MIG-capable VBIOS does not cure the reset defect.
- **Driver:** R580 (580.82.07 or newer); an older table says R575 (575.51.03 or newer).
- **Not persistent:** for Hopper and newer, MIG mode does not survive a reboot, and reloading the driver disables it. Enabling it makes the driver attempt a GPU reset, which is untested inside a VM on this card.


**sources:**

- https://docs.nvidia.com/vgpu/faq/latest/deployment.html
- https://docs.nvidia.com/vgpu/knowledge-base/latest/vgpu-features.html
- https://docs.nvidia.com/datacenter/tesla/mig-user-guide/latest/getting-started-with-mig.html
- https://docs.nvidia.com/datacenter/tesla/mig-user-guide/620/deployment-considerations.html
- https://support.exxactcorp.com/hc/en-us/articles/35746564117271-NVIDIA-MIG-Support-How-To-Enable-on-NVIDIA-Blackwell-RTX-Pro-5000-6000-GPUs
- https://forums.developer.nvidia.com/t/rtx-6000-pro-ws-bios-update-to-98-02-55-00-00-how/342946
- https://forums.developer.nvidia.com/t/mig-not-available-on-rtx-pro-6000-blackwell-vbios-requirement/366155

- **as_of:** MIG guide R620 (Nov 2026)
- **confidence:** medium

### 9. Giving MIG slices to several VMs needs NVIDIA vGPU, with paid host and guest drivers. Proxmox documents MIG-backed vGPU on the RTX PRO 6000 Server Edition but s...

- **claim:** Giving MIG slices to several VMs needs NVIDIA vGPU, with paid host and guest drivers. Proxmox documents MIG-backed vGPU on the RTX PRO 6000 Server Edition but supports it officially only with an NVIDIA entitlement plus a Proxmox subscription, and does not officially support NVIDIA AI Enterprise compute profiles. Licensing of MIG inside a passthrough VM is ambiguous.

**evidence:**

- **Proxmox wiki:** tested with the RTX A5000 and the RTX PRO 6000 Blackwell Server Edition. On that card, time-sliced vGPUs can sit on MIG instances, created by hand on the command line.
- **Support terms:** support needs an NVIDIA vGPU entitlement plus a Proxmox VE subscription (Basic or higher). The wiki says NVIDIA AI Enterprise is not officially supported on Proxmox VE.
- **Licensing ambiguity:** NVIDIA's vGPU knowledge-base table lists a vGPU licence for the 'passthrough (MIG-enabled)' row. MIG on bare metal needs no licence.
- **Multi-GPU failure:** in a Proxmox thread, two vGPUs in one VM failed with NCCL 'operation not supported'.


**sources:**

- https://pve.proxmox.com/wiki/NVIDIA_vGPU_on_Proxmox_VE
- https://www.proxmox.com/en/about/company-details/press-releases/proxmox-ve-is-an-nvidia-vgpu-supported-hypervisor
- https://docs.nvidia.com/vgpu/knowledge-base/latest/vgpu-features.html
- https://eurokommerz.at/blog/nvidia-vgpu-on-proxmox-ve/
- https://forum.proxmox.com/threads/vgpu-doesnt-work-with-pytorch-nccl-vllm.175454/

- **as_of:** 2026 (wiki current at search time)
- **confidence:** medium

### 10. Large BARs are the main VM-start trap. OVMF's default 64-bit MMIO window is 32 GB. With CPU type 'host' OVMF sizes the window from the host's address bits; othe...

- **claim:** Large BARs are the main VM-start trap. OVMF's default 64-bit MMIO window is 32 GB. With CPU type 'host' OVMF sizes the window from the host's address bits; otherwise set X-PciMmio64Mb by hand. QEMU does not pass the Resizable BAR capability to the guest.

**evidence:**

- **Proxmox wiki:** the default 32 GB window is not enough for GPUs with 24 GB or more of VRAM. Use cpu 'host' (or phys-bits=host), or set '-fw_cfg name=opt/ovmf/X-PciMmio64Mb,string=131072' (128 GB) or 262144 (256 GB). All GPUs in the VM share this window.
- **96 GB card:** a forum thread notes its BAR1 rounds up to 128 GB, and a 64 GB window was too small.
- **Resizable BAR:** QEMU issue #703 shows QEMU drops the ReBAR capability ('Can't expose read-only'). The guest sees whatever BAR size the host firmware set, so ReBAR and Above-4G must be enabled in the host BIOS. The issue status may be outdated.
- **Boot time:** a November 2024 LKML thread reports slow BAR setup for large-BAR NVIDIA GPUs in VMs; QEMU 9.2 aligns vfio BARs.


**sources:**

- https://pve.proxmox.com/wiki/PCI_Passthrough
- https://forum.proxmox.com/threads/pci-passthrough-bar-0-errors-debugging.164990/
- https://gitlab.com/qemu-project/qemu/-/issues/703
- https://lkml.rescloud.iu.edu/2411.3/03331.html
- https://forum.proxmox.com/threads/nvidia-vgpu-passthrough-pci-aer-and-rebar-not-working-properly.185688/

- **as_of:** 2026 (wiki); QEMU issue undated
- **confidence:** high

### 11. Several GPUs can be passed to one VM and work as separate devices. Peer-to-peer (P2P) traffic between them inside a VM needs QEMU's x-nv-gpudirect-clique proper...

- **claim:** Several GPUs can be passed to one VM and work as separate devices. Peer-to-peer (P2P) traffic between them inside a VM needs QEMU's x-nv-gpudirect-clique property and ACS settings that allow it. The plan's split (GPU0 serves, GPU1 trains) needs no P2P.

**evidence:**

- **Clique property:** a Kata Containers pull request says that without x-nv-gpudirect-clique, the guest NVIDIA driver keeps P2P off on PCIe-only systems. Check with 'nvidia-smi topo -p2p r'.
- **ACS:** ACS redirect routes peer traffic through the root complex.
- **NCCL:** NVIDIA's NCCL guide warns that P2P with an IOMMU enabled can hang or corrupt memory. eurokommerz measured an all-reduce hang on two Max-Q cards.
- **Bare metal:** a dual Max-Q owner got P2P working only with ACS off.


**sources:**

- https://github.com/kata-containers/kata-containers/pull/14326
- https://menlo.ai/research/gpudirect-p2p-openstack
- https://forum.level1techs.com/t/dual-rtx-pro-6000-blackwell-max-q-how-to-make-p2p-nccl-work/242403
- https://eurokommerz.at/blog/rtx-pro-6000-p2p-iommu-acs-nccl/
- https://github.com/lxc/incus/issues/3962

- **as_of:** 2026
- **confidence:** medium

### 12. Threadripper (WRX90/TRX50) and EPYC (SP5) boards usually put each CPU-attached x16 slot in its own IOMMU group (the unit Proxmox can pass to a VM), but this dep...

- **claim:** Threadripper (WRX90/TRX50) and EPYC (SP5) boards usually put each CPU-attached x16 slot in its own IOMMU group (the unit Proxmox can pass to a VM), but this depends on the BIOS. Kernels 6.8 and newer refuse a device whose firmware asks for a 1:1 IOMMU mapping. Consumer AM5 boards add bifurcation and chipset-grouping risks.

**evidence:**

- **WRX90:** a Level1Techs listing shows each GPU in its own group with its audio function.
- **TRX50:** on a Gigabyte TRX50 AERO D with Proxmox 8.2, IOMMU never initialized, and the system booted only with IOMMU set to 'Auto'.
- **Supermicro EPYC:** groups containing 'direct' regions were not eligible for passthrough; an older BIOS fixed it.
- **1:1-mapping refusals:** reported with an RTX 5080 on PVE 9.1 and an RTX 5060 Ti on X570. Proxmox staff call it a firmware limitation fixed by BIOS settings or updates.
- **Consumer AM5:** the ASUS X870E x8 bifurcation bug with an RTX 5090.
- **Large builds:** a 7-GPU WRX90 Sage build took 'hours' of problem solving per GPU.
- **Gap:** no board-specific group dumps were found for WRX90E-SAGE SE, TRX50-SAGE, H13SSL or GENOAD8X.


**sources:**

- https://forum.level1techs.com/t/wrx90-iommu-groups-list/210955
- https://forum.level1techs.com/t/iommu-not-enabling-on-gigabyte-trx50-aero-d-threadripper-7960x-proxmox-8-2/230853
- https://forum.proxmox.com/threads/problems-with-gpu-passthrough-since-8-2.145917/
- https://forum.proxmox.com/threads/vfio-firmware-has-requested-this-device-have-a-1-1-iommu-mapping.184799/
- https://forum.proxmox.com/threads/rtx-5060-ti-vfio-passthrough-on-amd-x570-consumer-motherboard-fails-%E2%80%93-firmware-1-1-iommu-issue.178608/
- https://forum.proxmox.com/threads/asus-x870e-pcie-x8-bifurcation-bug-with-rtx-5090-vfio-passthrough.178461/
- https://forum.level1techs.com/t/7x-gpu-on-asus-wrx90-sage-in-ubuntu-26-04-what-a-struggle/253274

- **as_of:** 2024-2026
- **confidence:** medium

### 13. Proxmox VE has had an official arm64 edition since 2026-08-05, and it runs on GB10 boxes. But GB10's GPU cannot be passed to a VM today, so on a DGX Spark, CUDA...

- **claim:** Proxmox VE has had an official arm64 edition since 2026-08-05, and it runs on GB10 boxes. But GB10's GPU cannot be passed to a VM today, so on a DGX Spark, CUDA and Unsloth run only in containers or a venv on the host.

**evidence:**

- **arm64 edition:** full support for NVIDIA Grace Hopper and Vera; best effort on other UEFI ARMv9 hardware.
- **On GB10:** Blockbridge ran Proxmox 9.2 arm64 on an ASUS GX10.
- **Passthrough fails:** QEMU/VFIO stops on the firmware's 1:1 IOMMU mapping, and GB10 (10de:2e12) is not in the signed nvgrace-gpu-vfio-pci table. An NVIDIA moderator said virtualization is not supported. NVIDIA OpenShell issue #1780 reports the same failure.
- **Unsloth:** officially supports DGX Spark through Docker or a venv. The unsloth/unsloth image is multi-arch (linux/arm64) and needs driver 580 or newer for GB10.


**sources:**

- https://proxmox.com/en/about/company-details/press-releases/proxmox-virtual-environment-launches-official-arm64-support
- https://www.storagereview.com/news/proxmox-ve-9-2-adds-official-arm64-support-fully-backing-nvidia-grace-hopper-and-vera
- https://kb.blockbridge.com/technote/proxmox-gb10-nvme-tcp/
- https://forums.developer.nvidia.com/t/help-with-gpu-passthrough-via-virt-manager/354579
- https://forums.developer.nvidia.com/t/please-add-gb10-10de-2e12-to-the-signed-nvgrace-gpu-vfio-pci-in-the-dgx-spark-kernel/383780
- https://github.com/NVIDIA/OpenShell/issues/1780
- https://unsloth.ai/docs/blog/fine-tuning-llms-with-nvidia-dgx-spark-and-unsloth
- https://hub.docker.com/r/unsloth/unsloth

- **as_of:** 2026-08-05 (Proxmox arm64); forum posts 2026
- **confidence:** medium

### 14. ARM prices (US, new): GB10 boxes cost about $5,000-7,000 after an October 2026 rise. DGX Station GB300 desktops cost $85,000-160,000 and are built to order.


**evidence:**

- **DGX Spark Founders Edition (4 TB):** $6,950 since 2026-10-02.
- **ASUS Ascent GX10:** 1 TB $5,999 and 4 TB $7,999 on NVIDIA Marketplace (2026-11-06).
- **64 GB partner versions:** from $4,999 (from 2026-10-23).
- **Dell Pro Precision GB10 (1 TB):** about $6,213.
- **DGX Station GB300:**
  - MSI XpertStation WS300: about $85,000 (secondary source).
  - Dell Pro Max with GB300: $160,182 on dell.com (around 2026-10-31).
  - ASUS ExpertCenter Pro ET900N G3: $99,999.99 at Central Computer (special order, out of stock), about $123,375 at CyberPower (8-week build), $132,500 at Persy (back order).


**sources:**

- https://openclawdc.com/blog/dgx-spark-price-every-gb10-box/
- https://pi3g.com/nvidia-dgx-spark-price/
- https://physicalailab.io/en/gb10-mini-pc-comparison-dgx-spark-alternatives/
- https://www.dell.com/en-us/shop/desktop-computers/dell-pro-max-with-gb300/spd/dell-pro-max-fct6263-desktop
- https://www.betterclaw.io/blog/dgx-station-alternative
- https://www.newegg.com/p/N82E16889895003
- https://www.cyberpowerpc.com/system/ASUS-ExpertCenter-Pro-ET900N-G3-AI-Supercomputer

- **as_of:** 2026-10 to 2026-11
- **confidence:** medium

### 15. AMD is not a drop-in alternative for this plan. The Radeon AI PRO R9700 32 GB has no confirmed clean reset in a VM, and Unsloth's official AMD support is cleare...

- **claim:** AMD is not a drop-in alternative for this plan. The Radeon AI PRO R9700 32 GB has no confirmed clean reset in a VM, and Unsloth's official AMD support is clearest on Instinct cards, not RDNA4.

**evidence:**

- **Price:** the R9700 is about $1,700 (late 2026, prices inflated by the memory shortage).
- **Reset:** computingforgeeks found no report of the R9700 resetting cleanly in a VM and recommends it in an LXC container instead. vendor-reset covers only Polaris, Vega and Navi 10/12/14, and RX 7000 cards do not reset properly.
- **RDNA4 firmware:** a Level1Techs thread reports an MES firmware bug after compute workloads, with a firmware fix promised.
- **Unsloth:** official ROCm support (blog and AMD article, 2026); the changelog names MI300X and MI325X. RDNA4 support is unconfirmed.


**sources:**

- https://computingforgeeks.com/best-gpu-proxmox-passthrough/
- https://forum.proxmox.com/threads/amd-radeon-gpu-passthrough-infamous-reset-bug.186112/
- https://forum.level1techs.com/t/radeon-ai-pro-r9700-x2-card-drops-to-code-31/253707
- https://unsloth.ai/docs/blog/unleash-the-power-of-amd-official-support-for-unsloth-is-here
- https://www.amd.com/en/developer/resources/technical-articles/2026/train-and-run-models-on-amd-gpus-with-unsloth.html

- **as_of:** late 2026
- **confidence:** medium

### 16. Apple Silicon cannot host this design: there is no Proxmox and no CUDA, and training would move to MLX. The M5 Ultra Mac Studio was announced 2026-08-25 and sta...

- **claim:** Apple Silicon cannot host this design: there is no Proxmox and no CUDA, and training would move to MLX. The M5 Ultra Mac Studio was announced 2026-08-25 and starts at $5,499 (96 GB).

**evidence:**

- **Mac Studio M5 Ultra:** $5,499 with 96 GB and 1 TB; 256 GB and 512 GB options return (512 GB from late October); 1.2 TB/s memory bandwidth. One source puts 256 GB with 16 TB at $18,299.
- **Unsloth:** its requirements page lists MLX training on macOS through Unsloth Studio; Apple/MLX is still 'in the works' for Unsloth Core. mlx-tune and mlx-lm offer LoRA training on MLX.
- **Virtualization:** macOS cannot pass its GPU to Linux VMs. This is established practice and was not re-verified in this session.


**sources:**

- https://9to5mac.com/2026/08/25/apple-unveils-next-generation-mac-studio-with-m5-max-and-m5-ultra/
- https://www.techrepublic.com/article/news-apple-mac-studio-m5-ultra-5499-worth-it/
- https://unsloth.ai/docs/get-started/fine-tuning-for-beginners/unsloth-requirements
- https://github.com/ARahim3/mlx-tune

- **as_of:** 2026-08-25 to 2026-10
- **confidence:** medium

### 17. GPU prices have risen far above launch prices (US, tracker data, estimates).


**evidence:**

- **RTX PRO 6000 Blackwell Max-Q, new:** $16,000 on NVIDIA Marketplace (2026-11-19/20); $14,999.99 at Central Computer (2026-11-14); $16,290 on a tracker (Nov 2026). Launch was about $8,565, and Dell sold it as a build-to-order part at $8,959.99 (June 2026).
- **RTX 5090:** new listings $6,499-11,849 (2026-12-01), $7,299.99 at Amazon; used about $6,100 on eBay.
- **RTX 6000 Ada 48 GB:** about $6,800-7,500 street (aggregator); eBay average $9,580 (October 2026).
- **RTX 4090, used:** median ask $3,341 (2026-12-03); eBay sold $3,023 (2026-11-28).
- **RTX 3090, used:** $1,500-1,725, median $1,650 (225 eBay US sales, 2026-11-13 to 11-23).
- **Not found:** used RTX A6000 and L40S prices.


**sources:**

- https://openclawdc.com/gear/rtx-pro-6000/
- https://gpuprix.com/us/gpus/rtx-pro-6000-blackwell
- https://videocardprices.com/card/nvidia-rtx-5090/
- https://www.thundercompute.com/blog/nvidia-rtx-5090-pricing
- https://nvidiareview.com/rtx-6000-ada-price/
- https://gpupoet.com/gpu/learn/price/october-2026/nvidia-rtx-6000-ada-generation
- https://dealhunter.io/prices/rtx-4090
- https://bestvaluegpu.com/history/new-and-used-rtx-4090-price-history-and-specs/
- https://openclawdc.com/blog/is-a-used-rtx-3090-worth-it-local-llm/
- https://insiderllm.com/guides/used-rtx-3090-buying-guide/

- **as_of:** 2026-11-14 to 2026-12-03
- **confidence:** medium


## options

### 1. A. Ada passthrough (lowest virtualization risk)

- **what_it_is:** Proxmox VE 9.3 with whole-card vfio passthrough of 1-2 RTX 6000 Ada 48 GB (300 W blower) to the brain VM, on a BMC-equipped WRX90 or SP5 board.
- **price_usd:** RTX 6000 Ada, new: about $6,800-7,500 street (aggregator, 2026); eBay average $9,580 (Oct 2026). Two cards about $13,600-19,200 (estimate).

**pros:**

- No Blackwell FLR/WPR2 or GSP-crash reports.
- Works with the repo as written (open or proprietary modules; bf16 and FP8).
- 48 GB per card covers 9B bf16 LoRA, 27B QLoRA and 27B quantized serving.
- Two cards give the plan's 'GPU0 serves, GPU1 trains' with no P2P.


**cons:**

- Older architecture and less VRAM per dollar than an RTX PRO 6000; no FP4.
- May need DisplayModeSelector compute mode for passthrough.
- Prices are inflated, and new stock may be thinning.

- **fit_for_project:** Best fit if boring, reliable virtualization is the top priority. Keeps PLAN sections 2 and 6 unchanged.

### 2. B. Blackwell passthrough with guardrails

- **what_it_is:** Proxmox VE 9.3 plus 1-2 RTX PRO 6000 Blackwell cards (Max-Q 300 W preferred for multi-GPU) passed to the brain VM. Guardrails: a pinned, tested kernel; nova_core blacklisted; disable_idle_d3=1; clean driver shutdown in the headless guest; the rule 'brain VM restart = host reboot'; BMC cold power-cycle automation.
- **price_usd:** New: $16,000 NVIDIA Marketplace (2026-11-19/20); $14,999.99 Central Computer (2026-11-14); tracker $16,290 (Nov 2026).

**pros:**

- 96 GB per card; MIG 2 x 48 GB lets one card serve and train at the same time.
- Fastest training.
- Proxmox has tested the Server Edition for vGPU.


**cons:**

- Open FLR/WPR2 defect: a VM stop or reboot can need a host reboot or a cold power cycle, and failing resets can soft-lock the host, taking the governor VM down too.
- Kernel 7.0 nova_core regressions.
- Open GSP-crash reports under long, steady load.
- About twice the launch price.

- **fit_for_project:** Workable only if it passes the return-window tests and the operations policy is accepted. Medium risk.

### 3. C. RTX 5090 32 GB passthrough

- **what_it_is:** Consumer GB202 card passed to the brain VM.
- **price_usd:** New: $6,499-11,849 listings (2026-12-01), $7,299.99 at Amazon. Used: about $6,100 on eBay (Dec 2026).

**pros:**

- Fast.
- Fits a 9B bf16 LoRA.


**cons:**

- Same Blackwell reset defect, plus the RTX 5090-specific reports and the 7.0 host crash (bug 7548).
- No MIG or vGPU.
- 575 W.
- Worst VRAM per dollar right now.

- **fit_for_project:** Poor. Avoid for a server whose VM must restart safely.

### 4. D. Used pre-Blackwell consumer cards (RTX 4090 / RTX 3090, 24 GB)

- **what_it_is:** Used Ada or Ampere cards passed through as in the existing repo.
- **price_usd:** Used RTX 4090: about $3,000-3,400 (2026-11-28 to 12-03). Used RTX 3090: about $1,500-1,725, median $1,650 (eBay sold 2026-11-13 to 11-23).

**pros:**

- Mature passthrough.
- Cheap 24 GB.
- Two cards give the serve/train split.


**cons:**

- 24 GB limits the ~27B experiment.
- Used-card risk (mining wear, warranty).
- Plan prices for the 3090 are now stale.

- **fit_for_project:** Good low-risk budget path, or a stopgap while Blackwell matures.

### 5. E. MIG inside the brain VM on one RTX PRO 6000

- **what_it_is:** Pass the whole card through, then create a fixed 2 x 48 GB MIG layout inside the VM at every boot: one instance serves, the other trains.
- **price_usd:** $0 beyond the card. Licensing for MIG inside a passthrough VM is ambiguous in NVIDIA's knowledge base; MIG on bare metal needs no licence.

**pros:**

- Removes the nightly 'sleep' downtime on a single card.
- Hardware-isolated memory between serving and training.


**cons:**

- Each instance has half the compute.
- MIG mode does not survive a reboot or driver reload, and enabling it triggers a GPU reset whose behaviour inside a VM is untested.
- Needs compute display mode and a minimum VBIOS.

- **fit_for_project:** Strong option if B is chosen. Changes PLAN section 6 for the one-GPU tier.

### 6. F. Host owns the GPU; brain in an LXC container

- **what_it_is:** Install the NVIDIA driver on the Proxmox host and give the brain an LXC container with the GPU device nodes. Governor and sandbox stay VMs.
- **price_usd:** $0 extra hardware.

**pros:**

- No FLR on VM stops: the host driver stays loaded.
- The host can split MIG slices across containers.
- Easy ZFS snapshots.


**cons:**

- The brain shares the host kernel, so a container escape (NVIDIA toolkit CVEs exist) could reach the governor VM.
- Proxmox recommends running Docker in VMs, not LXC.
- Host driver is tied to Proxmox kernel updates (DKMS breakage on 7.0 reported).

- **fit_for_project:** Fallback only. It weakens the governor's independence, which is central to PLAN section 10.

### 7. G. Two boxes: bare-metal GPU host plus a small Proxmox box

- **what_it_is:** The GPU server runs Ubuntu on bare metal with the brain stack in Docker and no GPU passthrough. A small separate x86 Proxmox machine runs the governor and sandbox, linked by a dedicated cable or VLAN.
- **price_usd:** Second box: unsourced estimate of roughly $700-1,500 (mini PC or small server with 32 GB RAM and 2 NVMe at 2026 RAM prices).

**pros:**

- No passthrough reset problem at all; the GPU can be reset by the host driver or a BMC power cycle.
- Governor is physically independent.
- Works with any GPU, including GB10 boxes.


**cons:**

- Changes PLAN section 2: kill switch via BMC or ssh, brain snapshots via ZFS-on-root on Ubuntu, Proxmox Backup Server (PBS) client file backups, new network design.
- Two machines to maintain.

- **fit_for_project:** Best fallback if Blackwell fails the return-window tests. Arguably lower risk than B even if it passes.

### 8. H. NVIDIA vGPU (time-sliced or MIG-backed) on Proxmox

- **what_it_is:** The host vGPU manager owns the physical GPU and VMs get vGPU slices.
- **price_usd:** Licence cost not found in this session. Needs an NVIDIA vGPU entitlement plus a Proxmox subscription for support.

**pros:**

- No physical FLR when a VM stops.
- Can split one card across VMs.


**cons:**

- Paid drivers and a licence server, which conflicts with the plan's offline brain.
- NVIDIA AI Enterprise compute profiles are not officially supported on Proxmox.
- Tested on the passive Server Edition, which needs server airflow and noise.
- NCCL failures reported with two vGPUs in one VM.

- **fit_for_project:** Not recommended for a home lab.

### 9. I. DGX Spark / GB10 boxes (ARM)

- **what_it_is:** 128 GB unified-memory GB10 desktop running DGX OS, or best-effort Proxmox arm64.
- **price_usd:** New: Founders Edition $6,950 (since 2026-10-02); ASUS GX10 1 TB $5,999 (2026-11-06); 64 GB partner versions from $4,999.
- **pros:** - Official Unsloth support, CUDA and llama.cpp; small and quiet.

**cons:**

- No GPU in VMs (1:1 IOMMU mapping and the nvgrace driver table).
- ARM images needed for every container.
- Governor and sandbox need another host or GPU-less arm64 VMs.

- **fit_for_project:** Does not fit the Proxmox GPU-VM design. Possible as the brain host in option G.

### 10. J. DGX Station GB300 (ARM)

- **what_it_is:** Grace Blackwell Ultra desktop with a 1,600 W power supply.
- **price_usd:** About $85,000 (MSI) to $160,182 (Dell, around 2026-10-31); ASUS ET900N G3 $99,999-132,500; build-to-order or back-ordered.
- **pros:** - Very large memory.

**cons:**

- Far above a $10k-plus budget.
- ARM; Proxmox arm64 lists full support only for Grace Hopper and Vera.
- GPU passthrough to a VM is unverified.

- **fit_for_project:** Out of scope.

### 11. K. AMD Radeon AI PRO R9700 32 GB

- **what_it_is:** RDNA4 workstation card with ROCm.
- **price_usd:** About $1,700 (late 2026).

**pros:**

- Cheap 32 GB.
- llama.cpp runs on ROCm or Vulkan.
- Unsloth officially supports AMD.


**cons:**

- No confirmed clean reset in a VM; vendor-reset does not cover it.
- RDNA4 not named in Unsloth's AMD support.
- Every CUDA pin in the plan changes (trainer image, bitsandbytes, llama.cpp build).

- **fit_for_project:** Poor.

### 12. L. Apple Mac Studio M5 Ultra

- **what_it_is:** macOS machine with up to 512 GB unified memory.
- **price_usd:** New: from $5,499 (96 GB / 1 TB); 256 GB with 16 TB about $18,299 (Aug-Sep 2026).

**pros:**

- Quiet and efficient.
- llama.cpp Metal works.
- MLX LoRA training available.


**cons:**

- No CUDA, Proxmox, vfio or Docker internal-network stack as planned.
- Unsloth MLX support is still maturing.
- MLX adapters need conversion to llama.cpp's GGUF format.

- **fit_for_project:** Poor. It would be a rewrite of PLAN sections 2, 4 and 6.


## implications_for_plan

- **Recommended lowest-risk setup that keeps the plan's Proxmox design.**
  - Single-socket AMD platform (Threadripper PRO on WRX90, or EPYC on SP5) with every GPU on its own CPU root port.
  - A BMC on the board (check the exact board's spec sheet), for two reasons. Blackwell recovery can need a remote cold power cycle. And Threadripper and EPYC have no integrated graphics, so the BMC's VGA keeps the NVIDIA cards from being the boot display.
  - Proxmox VE 9.3 with whole-card vfio passthrough. Not vGPU, and not an LXC brain.
  - GPUs: Ada cards (option A) for the least risk. RTX PRO 6000 Max-Q (option B, with MIG as option E) only after it passes the return-window tests.
  - Decide the fallback before buying: option G (two boxes) or swapping to Ada. Avoid the RTX 5090.
- **Blackwell rule: a brain VM restart is a host reboot.** In Proxmox, every brain VM stop, reboot or crash recovery runs the failing reset path.
  - `sl-kill` (stopping) stays as is. Restarting goes through a host reboot.
  - Kernel and driver updates in the brain VM happen only in host-reboot windows.
  - Backups of the brain VM use PBS snapshot mode only (never stop mode). Pre-night snapshots stay disk-only, because RAM-state snapshots are impossible with passthrough. Verify both on 9.3.
- Changes to `/home/user/selflearning/infra/proxmox/setup-vfio.sh`:
  - Add `blacklist nova_core`, `blacklist nova_drm`, `blacklist nova` and `softdep nova_core pre: vfio-pci`. The script currently blacklists only nouveau and the nvidia* modules, and Proxmox VE 9.2/9.3 kernel 7.0 ships nova_core.
  - Add `disable_idle_d3=1` to the vfio-pci options line.
  - Optionally add a udev rule setting d3cold_allowed=0 on the GPU functions.
  - Keep binding by device ID.
- **Kernel policy:** keep both 7.0 (the 9.3 default) and 6.17 installed. Pin the one that passes the reset test with `proxmox-boot-tool kernel pin`, record it in `/home/user/selflearning/infra/versions.lock`, and re-run the reset test before any kernel change. If the 9.3 installer hangs on an NVIDIA card, boot it with `modprobe.blacklist=nova_core` (or install from the 9.1 ISO and upgrade).
- Changes to `/home/user/selflearning/infra/proxmox/create-brain-vm.sh`:
  - Keep `--cpu host`; it lets OVMF size the 64-bit MMIO window from the host.
  - Document `-fw_cfg name=opt/ovmf/X-PciMmio64Mb,string=131072` (per 96 GB card; 262144 or more for two) as the fix for BAR errors.
  - Add an option to pass only function .0, to test whether avoiding a bus reset helps on Blackwell.
- Changes to `/home/user/selflearning/infra/vm/bootstrap-brain.sh` (the brain VM is headless):
  - Blacklist nvidia_drm and nvidia_modeset (or set modeset=0).
  - Add a systemd unit that runs before poweroff: it stops all GPU containers, then unloads nvidia_uvm and nvidia so the GSP shuts down cleanly. This targets the issue #1523 failure.
  - Keep the open modules. After burn-in, consider moving from R580 to R620 LTSB (support to Sept 2029).
- **New recovery path for PLAN sections 6 and 10.** gpu-steward watches for Xid 79/109/119/120/154. On one, the trainer checkpoints, then the governor asks a scoped host job to stop the brain VM and reboot the host. If the card is still missing, the job power-cycles through the BMC. Everything is recorded in AUDIT. This adds a BMC credential that must live only on the host or governor, never in the brain.
- **MIG change for PLAN section 6 (one RTX PRO 6000).** Use a fixed 2 x 48 GB MIG layout created at every boot of the brain VM: instance 0 serves llama-server, instance 1 trains. The one-card tier then behaves like the 2-GPU tier (no sleep downtime) at half compute per instance. Do not toggle MIG nightly: it is not persistent and each switch triggers a GPU reset. A 9B bf16 LoRA at 2k tokens and 9B Q8 serving each fit in 48 GB (estimate; confirm with the week-1 benchmark).
- **Two GPUs need no P2P.** Each GPU gets its own role. Leave ACS on, never use pcie_acs_override, and size the MMIO window for both BARs. Only add x-nv-gpudirect-clique if vLLM tensor parallelism is ever wanted.
- **Return-window test plan.** Replace the M0-RUNBOOK step-11 test of 5 `qm reboot`s with this decisive sequence in `/home/user/selflearning/docs/M0-RUNBOOK.md`. Check the retailer's return and restocking terms for pro GPUs first; they were not verified here.
  - **Day 0:** update BIOS and BMC firmware. In BIOS: SVM on; IOMMU 'Enabled' (not Auto); Above-4G and ReBAR on; ACS on; CSM off; PCIe ASPM off for the GPU slots. Run a full memtest.
  - **After install:**
    - Dump IOMMU groups and run `inventory.sh`.
    - Check `dmesg` for '1:1 IOMMU mapping', DMAR/AMD-Vi and AER errors.
    - Check `lspci -vvv` for each GPU: link speed and width (Gen5 x16), BAR sizes, VBIOS version.
  - **Reset torture, on each candidate kernel:**
    - 25 `qm reboot`.
    - 25 shutdown-then-start cycles.
    - 5 hard `qm stop`.
    - 5 host reboots.
    - 2 BMC cold cycles.
    - Pass means zero 'not ready after FLR', D3cold or soft-lockup lines, and `nvidia-smi` OK after every cycle.
  - **72-hour soak modelled on real nights:**
    - Zero-gap 4-slot llama-server load.
    - A full Unsloth bf16 LoRA run.
    - At least 200 gpu-steward stop/start handovers.
    - Xid scan, temperatures, clocks, wall power, and noise at 1 m at night.
  - **RTX PRO 6000 only:** compute display mode, then MIG 2 x 48 GB inside the VM, serving and training together, then a VM reboot with MIG on.
  - **Two GPUs:** both cards in the VM, under load at once.
  - **Backups and power:** a PBS snapshot backup and restore of the running brain VM, and the NUT shutdown and power-return sequence.
  - **Decision rule:** if Blackwell fails, return it or switch to option G or A within the window.
- **What ARM, AMD or Apple would change.**
  - **DGX Spark or Station:** no GPU VM. The brain runs in containers on DGX OS (or best-effort Proxmox arm64 without GPU in VMs), all images become arm64, and governor and sandbox move to a second x86 box (option G) or GPU-less arm64 VMs.
  - **AMD:** ROCm builds of llama.cpp and Unsloth, new pins, and unproven VM resets, so an LXC container or bare metal is likely.
  - **Apple:** a macOS-native brain (llama.cpp Metal plus MLX training), no Proxmox, and the governor in a Linux VM or a separate box.
- **Stale prices in `/home/user/selflearning/docs/PLAN.md` section 1.** A used RTX 3090 is now about $1,500-1,725 (median $1,650, Nov 2026), not $900-1,400. A new RTX 5090 is about $6,500-7,300, not about $4,000. The RTX PRO 6000 is about $15,000-16,300 new. All US prices; the user's country is unknown.

## open_questions

- Is Proxmox bug 7548 (host crash at VM start with Blackwell passthrough on 7.0.6-2-pve) fixed in the 9.3 kernel 7.0.x or the opt-in 7.3?
- Did NVIDIA ship a VBIOS that fixes the FLR defect ('good and bad FW' in the April 2026 linux-pci thread), and for which SKUs (Workstation, Max-Q, Server)? What does CloudRift's 'Now resolved' note refer to?
- Does enabling MIG inside a passthrough VM on the RTX PRO 6000 work without a reset from the host? Does a VM reboot with MIG enabled hit the FLR defect? Do licensing terms apply to MIG inside a passthrough VM (NVIDIA's knowledge-base table is ambiguous)?
- Do PBS snapshot-mode backups and disk-only `qm snapshot` of a running VM with hostpci devices still work on Proxmox VE 9.3? Expected yes from established practice, but not verified this session.
- How common are the Blackwell GSP crashes under sustained load (#1111, NVIDIA bug 6426268, Xid 79/119/120/154), and does any R620 build fix them?
- For the actual shortlisted boards with their December 2026 BIOS (e.g. ASUS Pro WS WRX90E-SAGE SE, TRX50 boards, Supermicro H13SSL-N, ASRock Rack GENOAD8X): what are the IOMMU group dumps, is there an onboard BMC, and do any '1:1 mapping' refusals appear?
- Not found in this session: used RTX A6000 and L40S prices, and the NVIDIA vGPU / AI Enterprise licence cost.
- Can a GB300 DGX Station's GPU be passed to a VM (nvgrace-gpu-vfio-pci), and is it on Proxmox arm64's full-support list?
- Which country is the user in, and what return windows and restocking fees apply to opened workstation GPUs there?
- Research limits: WebFetch was blocked for cloudrift.ai, forum.proxmox.com and ratatoskr.run. Those hosts have to be allowed in the session's network settings to read the primary pages. The WebSearch budget for this turn ran out, so later questions need a follow-up turn.

