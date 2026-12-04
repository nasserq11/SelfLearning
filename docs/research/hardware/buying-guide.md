# Buying guide: an AI server for SelfLearning

## recommendation

Buy a quiet two-GPU workstation built on a Threadripper PRO board with a BMC, using two new 32 GB blower cards:
- **CPU:** AMD Threadripper PRO 9965WX.
- **Board:** ASUS Pro WS WRX90E-SAGE SE. Its BMC gives you a remote screen and power button.
- **Memory:** 128 GB ECC DDR5 RDIMM (4 x 32 GB, half the slots free).
- **GPUs:** two NVIDIA RTX PRO 4500 Blackwell, 32 GB each, 200 W.
- **Power:** a 1,600 W ATX 3.1 power supply and a CyberPower PR1500LCD UPS (1,500 VA / 1,500 W, pure sine).
- **Storage:** two 4 TB NVMe drives as a ZFS mirror, plus a backup disk.
- **Case:** a large EEB tower.

**Price:** about $19,400-23,600 at US prices seen October to early December 2026. With the 16-core 9955WX and 2 TB drives it is about $17,300-21,300. Most prices are tracker snapshots or undated listings; the RTX PRO 4500 ($4,100-4,900 each recently, $2.3-2.7k in older listings) is the biggest uncertainty. Re-price on the day.

**Why:**
- **No nightly downtime.** GPU0 serves the champion all night while GPU1 trains, converts and runs the 4,000-item gate.
- **32 GB per card covers the plan's whole ladder.** 2B, then 4B, then 9B, each retrained nightly with bf16 LoRA at about 4k tokens (estimate, to be measured in week 1), with no QLoRA. The serving card also has room for speech and vision.
- **Home-friendly power and heat.** Two 200 W cards keep the box near 1 kW at peak, inside a normal US 15 A circuit, and fairly quiet and cool.
- **New cards** with ECC memory and a 3-year warranty.
- **The BMC matters.** Blackwell cards can still fail to reset after a VM stop. NVIDIA still had open reports in November 2026, and there was no Linux or driver fix as of 1-3 Dec 2026. The card then needs a cold power cycle, which the BMC can do remotely, plus a watchdog and a local console.
- **Room to grow.** Two double-spaced slots stay free, so a ~27B adult brain later needs only an RTX PRO 6000 Max-Q 96 GB (about $15-16.7k today) and more RAM.

**Conditions:**
- Buy the GPUs last, from a seller with a return window of at least 30 days.
- Run the M0 reset-torture test and a 72-hour soak inside that window.
- Decide the fallback before buying: return the cards for used RTX A6000s, or run the GPU box on bare Ubuntu with the governor and sandbox on a small second computer.

The alternatives are:
- about $12-16k for an AM5 box with two used RTX A6000 48 GB cards (no reported reset bug);
- about $32-38k for a 27B learner now (Max-Q plus RTX PRO 4500);
- about $46-53k for two Max-Q cards on a 20 A circuit.

## builds

### 1. PRIMARY: quiet two-GPU Threadripper PRO workstation with a BMC (2x RTX PRO 4500 32 GB)

- **tier:** About $20-25k (primary pick)
- **total_usd:** About $19,400-23,600 as listed. About $17,300-21,300 with the 16-core TR PRO 9955WX (launch MSRP $1,649; no December 2026 street price found) and 2x 2 TB drives. US prices, October-December 2026 snapshots. PSU, cooler, case and backup disk are estimates. Tax, shipping and any electrician are extra.

**parts:**

- CPU: AMD Threadripper PRO 9965WX, 24 cores, 350 W TDP. $2,700-3,050 (B&H and Newegg $2,699.99, CDW $3,051.99; undated listings seen 4 Dec 2026; launch MSRP $2,899, Jul 2025).
- Board: ASUS Pro WS WRX90E-SAGE SE. EEB size, x16 slots at positions 1/3/5/7 for four dual-slot cards, ASPEED AST2600 BMC. $1,220-1,650 (Newegg sale $1,219.99 in Oct-Nov 2026; CDW $1,497.99 on 28 Oct 2026; Newegg $1,642.99 undated). Check that its BIOS supports Threadripper PRO 9000 or can be flashed without a CPU.
- GPUs: 2x NVIDIA RTX PRO 4500 Blackwell. 32 GB GDDR7 ECC, 896 GB/s, 200 W dual-slot blower, 3-year warranty. $8,200-9,800 for two: $4,100-4,600 each on December 2026 trackers; GPUPrix US low $4,900 on 22 Oct 2026. Older undated listings at $2,268-2,661 are probably stale, and the $4,199.99 Newegg.ca listing is in Canadian dollars.
- RAM: 4x 32 GB DDR5-6400 ECC RDIMM = 128 GB, 4 slots free. $4,000-5,400, about $31-42/GB (Capital & Compute: 32 GB at $1,012 on 16 Nov 2026; Computingforgeeks median $42.41/GB, undated).
- Storage: 2x 4 TB NVMe (e.g. Samsung 990 Pro 4 TB) as the ZFS mirror for host, VMs, models and Postgres. $1,560-1,600 (Newegg $779.99, B&H $799.99, Nov 2026). Cheaper: 2x 2 TB at $560-740 (Nov 2026).
- PSU: 1,600 W ATX 3.1, 120 V rated, with native 12V-2x6 cables, e.g. MSI MPG Ai1600TS. About $450-550 (estimate; price not verified).
- CPU cooler: sTR5 tower air cooler, e.g. Noctua NH-U14S TR5-SP6. About $150 (estimate).
- Case: EEB-capable full tower with 8+ expansion slots, front intake fans and dust filters. About $250-350 (estimate).
- Backup: a separate 4-8 TB disk, or an existing NAS, for Proxmox Backup Server. About $150-300 (estimate).
- UPS: CyberPower PR1500LCD, 1,500 VA / 1,500 W pure sine, USB for NUT. About $700 (several US retailers, 2026, undated). Runtime at full load is 4.7-6.5 min per CyberPower and CDW.
- Variant, about $1k cheaper net but with no BMC: Threadripper 9960X ($1,389-1,539) on a Gigabyte TRX50 AI TOP ($900-1,900; listings vary), plus a switched PDU for remote cold power cycles.


**power_and_noise:**

Estimated peak is about 0.98 kW at the wall: 2x 200 W GPUs, a 350 W CPU, about 150 W for the rest, and a 92% efficient PSU. A training night typically draws 0.5-0.65 kW. Idle is about 120-200 W (estimate; not measured for this platform).

This fits a US 15 A / 120 V circuit, which allows 1,440 W continuous under the 80% rule; a dedicated circuit is still wise. The UPS lasts about 9-12 minutes at peak (estimated from the published 4.7-6.5 min at full load), far more than the plan's 2-minute stop rule needs.

Noise comes from two 200 W blowers plus case fans. No dBA figures are published for these cards, so measure at 1 m during the soak, and put the box in an office, utility room or basement, not a bedroom. It gives off up to about 3,300 BTU/h while training.

Electricity at about 18 cents/kWh (EIA 2026 forecast, not re-checked) costs roughly $480-800 a year at a 300-500 W average. It is a large EEB full tower.


**what_it_enables:**

Two GPUs from day one. GPU0 serves the champion day and night; GPU1 trains, converts and runs the gate. Sleep costs no downtime, and llm-night becomes a fallback only.

32 GB per card covers infant 2B, child 4B and the adolescent/adult 9B with bf16 LoRA at about 4k tokens. The Unsloth-based estimate for 9B is 22-26 GB; measure it in week 1. No stage needs QLoRA.

GPU0 fits the 9B at Q8_0 plus speech (Qwen3-ASR/TTS or faster-whisper/Piper, an estimated 2-5 GB each) and vision. Qwen3.5 is a vision-language family, so vision needs only its projector, about 1-2 GB (estimate).

A 9B night is an estimated 2-4 h of GPU1 work. By day GPU1 runs practice, experiments, specialists and GRPO without touching serving. A 27B model can be served at Q6_K for experiments but not trained.

Upgrade path: add an RTX PRO 6000 Max-Q in a free slot and raise RAM to 192 GB for a ~27B learner. Peak draw then rises to about 1.3 kW, so cap GPU power or move to a 20 A circuit and a bigger UPS.


**risks:**

1) Blackwell reset defect. GB203 cards like the PRO 4500 are at risk. NVIDIA issue #1523 (opened 5 Nov 2026): an RTX PRO 4000 Blackwell stayed dead after a guest reboot until the host was power-cycled. That reporter's guest-side fix, blacklisting nvidia_drm and nvidia_modeset, made restarts reliable. There is no Linux quirk (7.4-rc5, 3 Dec 2026) and no driver fix (620.85.02, 1 Dec 2026).

2) GSP hangs. Blackwell GSP hangs under long llama.cpp load were reported on an RTX PRO 6000 on this same board class (#1111), with no NVIDIA fix.

Mitigations for both:
- BMC cold power cycle and watchdog;
- clean guest shutdown;
- a pinned, tested kernel and driver;
- the reset-torture test and 72-hour soak inside the return window;
- a fallback decided in advance: a bare-metal GPU host plus a small Proxmox box, or used A6000s.

3) Prices are uncertain. The RTX PRO 4500 spread runs from $2.3-2.7k (old listings) to a $4.9k tracker low (October 2026). CPU and board prices are mostly undated.

4) 32 GB caps the learner at 9B until a 96 GB card is added.

5) Threadripper PRO idles higher than desktop platforms (not measured). This exact board, CPU and BIOS combination was not verified under Proxmox; a Level1Techs dump shows each GPU in its own IOMMU group on WRX90.


**sources:**

- https://gpuprix.com/us/gpus/rtx-pro-4500-blackwell (US low $4,900, updated 22 Oct 2026; 12-month low $2,500)
- https://www.newegg.com/p/N82E16814985048 (RTX PRO 4500 $2,661, undated)
- https://empoweredpc.com/products/nvidia-rtx-pro-4500-blackwell-32gb-graphics-card ($4,249, Dec 2026 per the GPU research)
- https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/rtx-pro-4500/ (specs)
- https://www.bhphotovideo.com/c/product/1906627-REG/amd_100_100000724wof_ryzen_threadripper_pro_9965x.html ($2,699.99, undated)
- https://www.cdw.com/product/amd-ryzen-threadripper-pro-9965wx-24-cores/9083783 ($3,051.99, undated)
- https://www.newegg.com/asus-pro-ws-wrx90e-sage-se-eeb-motherboard-amd-wrx90-str5/p/N82E16813119667 ($1,219.99 sale Oct-Nov 2026; $1,642.99 undated)
- https://www.cdw.com/product/asus-pro-ws-wrx90e-sage-se-motherboard-ssi-eeb-socket-str5-amd-wrx9/7781237 ($1,497.99, 28 Oct 2026)
- https://capitalandcompute.net/memory-prices/server/ (32 GB RDIMM $1,012, 16 Nov 2026)
- https://computingforgeeks.com/ram-prices/ (RDIMM median $42.41/GB, undated)
- https://memradar.com/ssd/samsung-ssd-990-pro-4tb/ ($799.99, Nov 2026)
- https://hwbusters.com/psus/msi-mpg-ai1600ts-pcie5-atx-v3-1-psu-review/ (1,600 W ATX 3.1, two 12V-2x6)
- https://www.cyberpowersystems.com/product/ups/smart-app-sinewave/pr1500lcd/ (1,500 VA / 1,500 W)
- https://m.cdw.com/product/cyberpower-sinewave-1500va-1500w-smart-app-ups/7696458 (6.5 min full load, 17.9 min half load)
- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1523 (opened 5 Nov 2026)
- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1111
- https://github.com/torvalds/linux/blob/master/drivers/pci/quirks.c (no NVIDIA FLR quirk at 7.4-rc5, 3 Dec 2026)
- https://forum.level1techs.com/t/wrx90-iommu-groups-list/210955 (forum, supporting evidence)
- https://www.eia.gov/outlooks/steo/tables/pdf/7ctab.pdf (18.2 cents/kWh 2026 forecast)


### 2. Budget: AM5 two-GPU box with two used RTX A6000 48 GB (pre-Blackwell)

- **tier:** About $12-16k
- **total_usd:** About $12,000-16,300, or up to about $17,000 with a switched PDU. GPU prices are undated used asking prices. CPU, board, PSU, case and cooler are estimates. US prices.

**parts:**

- GPUs: 2x used NVIDIA RTX A6000. 48 GB GDDR6 ECC, Ampere sm_86, 768 GB/s, 300 W dual-slot blower, one 8-pin EPS-type power plug each. $7,200-9,400: US eBay asking $3,600-4,700 each (undated listings seen via search on 4 Dec 2026); sold in Germany for €3.4-3.85k in 2025. Not verified for December 2026.
- CPU: AMD Ryzen 9 9950X, 16 cores, with integrated graphics so the host keeps a console. About $500-600 (estimate; December 2026 price not verified).
- Board: ASUS ProArt X870E-Creator WiFi. Two CPU-attached x16 slots run x8/x8; leave M.2_2 empty or slot 2 drops to x4. About $450-500 (estimate).
- RAM: 128 GB DDR5, either 4x 32 GB as two 2x32 GB kits (about $1,900) or one 2x64 GB kit (about $3,145), Nov 2026. Non-ECC unless you find and validate ECC UDIMM (price unknown).
- Storage: 2x 2 TB NVMe as a ZFS mirror. $560-740 (cheapest 2 TB $279.99 on 20 Nov 2026; WD SN850X 2 TB $369.51 on 12 Nov 2026).
- PSU: 1,200-1,600 W ATX 3.x with outputs for two EPS-type GPU plugs, or the cards' adapters. About $300-550 (estimate).
- Case: full tower with 8 slots and front intake, about $150-250. CPU cooler about $100-150. Both estimates.
- Backup disk for Proxmox Backup Server: about $150-300 (estimate).
- UPS: CyberPower PR1500LCD, 1,500 VA / 1,500 W. About $700 (2026).
- Optional: a switched PDU or a UPS network card for remote cold power cycles. About $300-700 (estimate, not verified).
- Variant: two new RTX PRO 4500s instead of the A6000s, for about $0.4-1k more. Quieter (200 W each) and new with warranty, but carries the Blackwell reset risk on a board with no BMC.


**power_and_noise:**

Estimated peak is about 1.0 kW at the wall: 2x 300 W GPUs, about 230 W for the CPU and about 100 W for the rest. A training night draws about 0.5-0.6 kW. Idle is perhaps 90-150 W (estimate; AM5 idles lower than Threadripper).

This fits a 15 A circuit and the 1,500 W UPS. The two 300 W blowers are the loudest part (no dBA data), so keep it out of bedrooms. It gives off up to about 3,400 BTU/h. It is a standard ATX full tower.


**what_it_enables:**

The same two-GPU layout, with no sleep downtime, but 48 GB per card:
- 2B, 4B and 9B bf16 LoRA at longer sequences (9B at 4-8k, estimate);
- the 9B served at Q8_0 alongside speech and vision;
- a 27B served at Q8_0 for experiments; 27B training is possible only as QLoRA, which Unsloth advises against.

Ampere runs bf16, Unsloth and the repo's llama.cpp build, which already compiles sm_86.

It is slower than Blackwell: about 155 TFLOPS bf16 and 768 GB/s per card. Estimates: 1-1.7 h of training per 5M tokens at 9B, and about 50-55 tok/s single-stream decode for 9B at Q8_0 (scaled from bandwidth).


**risks:**

Used cards from 2020-2022: no warranty, unknown history, worn fans and scams. Check the chips and serial on arrival, and buy with a 30-day return.

Prices are undated and may have risen with the 2026 shortage; used 3090s roughly doubled between April and December 2026.

Ampere is not reported to have the reset defect, but it was not in CloudRift's test set, so run the same reset test.

AM5 limits:
- at most two GPUs and 256 GB RAM;
- a consumer board for 24/7 duty;
- non-ECC host RAM unless validated;
- no BMC (the iGPU gives a console; a switched PDU gives a remote cold cycle);
- Gen4 x8 per card, which is fine here because no model is split across cards.

This build is not a path to a 27B learner.


**sources:**

- https://www.ebay.com/shop/rtx-a6000 (asks $3,600-4,700, undated, seen 4 Dec 2026)
- https://capitalandcompute.net/memory-prices/ddr5/ (64 GB kit $949, 128 GB kit $3,145, Nov 2026)
- https://cheapestssd.com/ (2 TB $279.99, 20 Nov 2026)
- https://computingforgeeks.com/best-motherboard-multi-gpu-ai/ (ProArt X870E x8/x8)
- https://www.bhphotovideo.com/c/product/1855749-REG/asus_proart_x870e_creator_wifi_motherboard.html
- https://raw.githubusercontent.com/NVIDIA/dgx-spark-playbooks/main/nvidia/playbook-multi-gpu/README.md (x8/x8 Gen5 rated good for two GPUs)
- https://www.cyberpowersystems.com/product/ups/smart-app-sinewave/pr1500lcd/
- https://www.cloudrift.ai/blog/bug-bounty-nvidia-reset-bug (RTX 4090, H100 and B200 unaffected; Ampere not tested)
- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1111 (three RTX 3090s on the same host unaffected)
- https://www.pcprice.watch/gpu-buying-guide/rtx-3090-price-used-and-specs (used 3090 sold median $1,599, 90 days to Dec 2026)


### 3. 27B learner now: RTX PRO 6000 Max-Q (trains and gates) + RTX PRO 4500 (serves)

- **tier:** About $32-38k
- **total_usd:** About $32,300-38,100 (US, Nov-Dec 2026). The Max-Q is scarce and out of stock at NVIDIA.

**parts:**

- Platform as in the primary: TR PRO 9965WX ($2,700-3,050), ASUS Pro WS WRX90E-SAGE SE with BMC ($1,220-1,650), 1,600 W ATX 3.1 PSU, sTR5 cooler, EEB tower, 2x 4 TB NVMe ($1,560-1,600), PBS disk and CyberPower PR1500LCD UPS. About $7,200-8,400 together.
- RAM: 192 GB DDR5 ECC RDIMM (6x 32 GB). About $6,000-8,100 at $31-42/GB (Nov 2026). 192 GB is an estimate for loading a 27B bf16 base while serving.
- GPU1 (trainer and exam): NVIDIA RTX PRO 6000 Blackwell Max-Q Workstation Edition. 96 GB GDDR7 ECC, 1,792 GB/s, 300 W blower. $15,000-16,700 (Central Computer $14,999.99 on 14 Nov 2026; Dell $15,137.99; NVIDIA Marketplace $16,000, out of stock on 4 Dec 2026; Newegg $16,499-16,699, out of stock).
- GPU0 (serving): NVIDIA RTX PRO 4500 Blackwell 32 GB, $4,100-4,900. Option: an RTX PRO 5000 48 GB ($6,900-7,900, trackers Oct-Dec 2026) serves the 27B at Q8_0 instead of Q6_K.


**power_and_noise:**

Estimated peak is about 1.1 kW at the wall: 300 W plus 200 W of GPUs, the CPU and the rest. A training night draws about 0.6-0.8 kW. This still fits a 15 A circuit (about 75% of the continuous limit) and the 1,500 W UPS (about 73% load at peak).

One owner review calls the Max-Q blower clearly noisier at full speed than the 600 W card (no dBA). Keep it out of living space.


**what_it_enables:**

A ~27B dense same-family learner: Qwen3.8-27B (14 Aug 2026), or else Qwen3.6/3.5-27B, after tokenizer and converter checks.
- Training: bf16 LoRA is estimated at 56-63 GB at 2-4k tokens on the 96 GB card.
- Serving: the 27B champion runs at Q6_K (about 22 GB) on GPU0, so there is no downtime even at 27B.
- Night length on GPU1 (estimate): about 1.4-2.3 h of training per 5M tokens plus a 25-60 min gate.

Until the adult stage, the Max-Q trains 2B-9B in minutes and runs experiments, practice, specialists and GRPO by day. Speech and vision run on either card.


**risks:**

It has all the primary's Blackwell risks, on the GB202 chip with the most reports. An RTX PRO 6000 Max-Q FLR failure (NVIDIA forum, around late October 2026) needed a BMC cold power cycle. GSP hangs under sustained llama.cpp load (#1111, on the 600 W card) are still open.

Other risks:
- a $15-16.7k card with thin stock;
- 27B peak VRAM, night length and RAM needs are estimates until measured;
- two different GPU models, so keep the gate and the cached base, anchor and champion scores on the Max-Q only;
- MIG (2x 48 GB) is unproven inside a passthrough VM on the Workstation and Max-Q editions, and changing its mode needs a GPU reset, so treat it as an experiment only;
- the 27B step comes after the adult stage (8+ months), so the card trains small models for most of its first year.


**sources:**

- https://marketplace.nvidia.com/en-us/enterprise/laptops-workstations/nvidia-rtx-pro-6000-blackwell-max-q-workstation-edition/ ($16,000, out of stock, seen 4 Dec 2026)
- https://openclawdc.com/gear/rtx-pro-6000/ (Central Computer $14,999.99 on 14 Nov 2026)
- https://www.dell.com/en-us/shop/p/APD/AD335655/ (Max-Q $15,137.99)
- https://gpupoet.com/gpu/learn/price/november-2026/nvidia-rtx-pro-6000-blackwell-workstation (Workstation Edition from $16,083, Nov 2026)
- https://gpuprix.com/us/gpus/rtx-pro-5000-blackwell (US low $7,400, 23 Oct 2026)
- https://raw.githubusercontent.com/QwenLM/Qwen3.8/main/README.md (Qwen3.8-27B dense, 14 Aug 2026)
- https://unsloth.ai/docs/models/qwen3.5/fine-tune (27B bf16 LoRA about 56 GB minimum; read via search extract)
- https://github.com/ggml-org/llama.cpp/discussions/15013 (llama.cpp CUDA scoreboard)
- https://forums.developer.nvidia.com/t/rtx-pro-6000-blackwell-max-q-10de-2bb4-flr-fails-on-vfio-pci-release-after-kvm-guest-shutdown-gpu-inaccessible-until-cold-power-cycle/386790 (forum)
- https://github.com/NVIDIA/mig-parted (MIG mode changes need a GPU reset)


### 4. No compromise: two RTX PRO 6000 Max-Q (2x 96 GB)

- **tier:** About $46-53k (higher option)
- **total_usd:** About $45,700-53,400, plus an electrician for a dedicated 20 A circuit (not priced).

**parts:**

- Platform as in the primary (TR PRO 9965WX, WRX90E-SAGE SE with BMC, 1,600 W PSU, cooler, EEB tower, 2x 4 TB NVMe, PBS disk): about $6,500-7,700 without the UPS.
- RAM: 256 GB DDR5 ECC RDIMM (8x 32 GB, one per channel). About $8,000-10,800 at Nov 2026 per-GB prices.
- GPUs: 2x NVIDIA RTX PRO 6000 Blackwell Max-Q, 96 GB, 300 W blower. $30,000-33,400 (dated listings in the 27B build).
- UPS: 2,200 VA / 1,980 W pure sine on a NEMA 5-20 plug: APC SMT2200C ($1,189.99 at Walmart, undated) or Tripp Lite SM2200RMXL2UP ($1,532.15 at CDW, undated).
- Electrical: a dedicated 20 A / 120 V circuit with a NEMA 5-20R receptacle (quote needed).


**power_and_noise:**

Estimated peak is about 1.2 kW at the wall. That is 83% of a 15 A circuit's 1,440 W continuous limit, so a dedicated 20 A circuit (1,920 W continuous) and the 2,200 VA UPS are recommended; otherwise cap both cards near 250 W. A training night draws about 0.7-0.9 kW.

With two 300 W blowers this is the loudest of the four builds, so put it in a separate room. It gives off up to about 4,100 BTU/h.


**what_it_enables:**

A 27B adult at Q8_0 with zero downtime. GPU0 serves the 27B champion and can also hold an exam copy (2x about 29 GB fits in 96 GB); GPU1 trains.
- Either card can take over if one fails.
- Burn-in null candidates can run in parallel, and the growth-spurt shadow trains every night.
- By day the second card runs large experiments, specialists, GRPO and senses.
- The cards are identical, so gate numerics match on either.

A third or fourth card buys little under the plan's rules (no dense same-family model above 27B, no tensor parallelism) and would need 240 V.


**risks:**

The Blackwell reset and GSP risks apply to both cards. Other risks:
- over $30k in two scarce cards;
- circuit work;
- the most noise and heat of the four builds;
- 256 GB of RAM at 2026 prices.

If the server goes in a rack or basement, an EPYC 9005 board with a BMC is an alternative platform (not priced here).


**sources:**

- https://marketplace.nvidia.com/en-us/enterprise/laptops-workstations/nvidia-rtx-pro-6000-blackwell-max-q-workstation-edition/ (seen 4 Dec 2026)
- https://openclawdc.com/gear/rtx-pro-6000/ (14 Nov 2026)
- https://www.amazon.com/APC-Smart-UPS-SmartConnect-Uninterruptible-SMT2200C/dp/B077YDWR3Y (APC SMT2200C, 2,200 VA / 1,980 W, NEMA 5-20P)
- https://www.cdwg.com/product/tripp-lite-ups-2200va-1920w-smart-rackmount-sine-wave-lcd-avr-120v-usb-2u/2445722 ($1,532.15, undated)
- https://www.pugetsystems.com/blog/2025/10/28/our-approach-to-dual-geforce-rtx-5090-workstations/ (120 V limits, 28 Oct 2025)
- https://www.pugetsystems.com/solutions/ai/deploy/buy-571/ (quad Max-Q needs 200-240 V)
- https://www.slashgear.com/2205960/what-is-the-80-percent-rule-for-circuit-breakers/ (80% continuous rule)
- https://capitalandcompute.net/memory-prices/server/ (RDIMM prices, 16 Nov 2026)



## avoid

- RTX 5090 32 GB. About $6,400-6,800 after Black Friday 2026 (MSRP $1,999), roughly the price of a 48 GB RTX PRO 5000. Its bf16 training runs at half rate (209.5 TFLOPS dense with FP32 accumulate). It draws 575 W through a 12V-2x6 connector at its limit, has 3-4-slot coolers and no ECC or MIG, and has the same passthrough reset defect (CloudRift). The plan's '~$4,000' figure came from August 2026 sources and is out of date.
- RTX PRO 6000 Workstation Edition (600 W flow-through) in a multi-GPU box. It blows hot air into the card above, two of them exceed a 15 A circuit, and 600 W stresses the 12V-2x6 connector during unattended nights. Buy the 300 W Max-Q, which costs about the same.
- Passive data-center cards: L40S, A100, H100, H200, and the RTX PRO 6000/4500 Server Editions. They need loud server-chassis airflow, cost about $6.8k-36k each, and the Server Editions' vGPU route needs paid licences. They suit a rack in another room, not a home office.
- RTX PRO 5500 Blackwell (84 GB, 600 W, about $18-20k listed): it costs more than a 96 GB RTX PRO 6000.
- Modified 'RTX 4090 48 GB' blower cards and aftermarket blower RTX 5090s: no NVIDIA warranty, unofficial boards and VBIOS, and fraud reports.
- Used RTX 4090s without buyer protection. Asking prices climbed to a median of about $3,947 (3 Nov 2026), and gutted 'for parts' cards are reported.
- DGX Spark and other GB10 boxes. They are Arm machines whose GPU cannot be passed to a VM (confirmed), with about a quarter of an RTX 5090's compute and 273 GB/s. A 27B night would take an estimated 4.6-7 h of training plus a 2-4.5 h gate. Late-2026 prices of about $5-7k are unverified. DGX Station GB300 costs $85k-160k.
- Apple Mac Studio, AMD Strix Halo and AMD Radeon AI PRO R9700. They lack the CUDA and Unsloth path or a clean reset inside a VM (Unsloth names no RDNA4 card), and would mean rewriting plan sections 2, 4 and 6. Strix Halo is also too slow for nightly 9B training.
- MIG as the way to serve and train on one card. It is not shown to work on the Workstation or Max-Q editions inside a passthrough VM: NVIDIA's operator defines layouts only for the Server Edition. Turning MIG on needs a GPU reset, which is the broken path on Blackwell, and a 48 GB slice cannot hold a 27B bf16 LoRA. Buy a second card instead.
- An LXC brain (the host owns the GPU) or NVIDIA vGPU as the default. LXC weakens the governor's isolation; vGPU needs paid licences and loud passive cards. Keep both as fallbacks only.
- The vendor rule 'RAM = 2x VRAM'. It adds about $2-13k at 2026 prices. 128 GB is enough for a 9B plan; 192-256 GB for 27B.
- Desktop AM5 boards for three or more GPUs; 2,000 W or larger PSUs on 120 V circuits; and the plan's 'small UPS'.
- More than two 96 GB cards. Under the plan's rules (dense Qwen stops at 27B, no tensor parallelism) they buy little, and four need 240 V.
- Long-term pinning of the Proxmox 6.17 kernel. It has had no builds since 28 Jul 2026; pin a tested 7.0.14-x kernel instead.

## plan_changes

- Context (line 5) and the 'No purchase needed to start' bullet (line 16): replace the spare-PC wording with 'You buy a dedicated two-GPU server for SelfLearning and wait for it (section 1); the spare PC is not used.' Keep 'local models only' and 'comfortable with Linux, Docker and Python'.
- Decisions table, Hardware row (line 30). New text: 'A dedicated, always-on Proxmox server bought for SelfLearning: Threadripper PRO 9965WX on an ASUS WRX90 board with a BMC, 128 GB ECC RAM, two 32 GB RTX PRO 4500 GPUs (section 1). Three VMs: brain (both GPUs), governor and sandbox. Two GPUs from day one, so sleep has no downtime. Later growth means a 96 GB card in a free slot for a ~27B adult, not a new server.' Add a row 'Power': about 1 kW peak; a dedicated 15 A circuit for the default build, 20 A for two 96 GB cards; a 1,500 VA / 1,500 W sine-wave UPS.
- Section 1 (lines 33-51): replace it entirely with plan_section_markdown. Drop the 12/16/24 GB upgrade table, the used-3090 upgrade advice and the stale prices ($900-1,400 for a used 3090, ~$4,000 for an RTX 5090).
- Section 2, host bullet (line 55): add 'The BMC sits on its own management port or VLAN that the brain cannot reach. Its credential lives only on the host. The governor may request a cold power cycle through one narrowly scoped host job. The BMC watchdog power-cycles a hung host.' Raise zfs_arc_max from 3 GiB to about 8 GiB. UPS bullet (line 75): '1,500 VA / 1,500 W sine-wave UPS (2,200 VA on a 20 A circuit for two 96 GB cards); gpu-steward lowers GPU power limits on battery.'
- Section 2, VM sizes (lines 56-63):
  - Brain: 16-24 vCPU and 64 GB pinned (96-128 GB with a 27B learner), with both GPUs passed through. GPU0 runs llm-main and the senses; GPU1 runs the trainer, the converter, llm-eval and daytime practice and experiments.
  - Governor: 4 vCPU / 8 GB. Sandbox: 2-4 vCPU / 4-8 GB.
  - Home Assistant: 2 vCPU / 2-4 GB, and it now fits. Delete 'Needs more than 64 GB of RAM, or a 42 GB brain' here and in M8.
  - Host RAM: 128 GB by default, 192-256 GB for 27B. 'its 44 GB is reserved permanently' becomes 64 GB.
- Section 2, backups and kill switch (lines 71-77):
  - Back up the brain VM in PBS snapshot mode only, never stop mode; pre-night snapshots stay disk-only.
  - Planned brain VM stops (UPS shutdown, updates, maintenance) are clean guest shutdowns that unload the NVIDIA driver first.
  - On Blackwell, sl-kill's default hard stop and any failed GPU reset are followed by a BMC cold power cycle. If the M0 test shows wedges, the rule becomes 'a brain VM restart is a host power cycle'.
  - The degraded mode 'a governor job reboots the brain VM once' becomes 'stop the brain VM, then cold-cycle the host'.
- Section 4, Model ladder by GPU (lines 153-164): replace the 12/16/24 GB table with these tiers:
  - g32x2 (default): infant 2B and child 4B in bf16, adolescent and adult 9B in bf16 at max_seq 4096, all served at Q8_0.
  - g48x2 (budget A6000 pair): the same, with 9B at up to 8k and a 27B served at Q8_0 for experiments only.
  - g96+g32: 27B bf16 LoRA on GPU1, served at Q6_K on GPU0.
  - g96x2: 27B in bf16, served at Q8_0, with a spare card.
  Also:
  - Drop the 9B QLoRA path, the 12 GB dry-run gates and the QLoRA-vs-bf16 study (Unsloth advises against QLoRA for Qwen3.5); keep QLoRA as an experiment only.
  - Specialists loaded at once: 8 or more on 32 GB, limited by slot and mix pinning rather than VRAM.
  - Learning rate for 27B: below 5e-5, set from a dry run.
  - Rename the tiers in config/models.yaml and rename deploy/infant-12g.yaml to match.
- Section 4, Two GPUs bullet (line 163): two GPUs become the default, not M10.
  - GPU0 runs llm-main day and night. GPU1 trains, converts and runs llm-eval.
  - The gate and the cached base, anchor and champion scores always run on GPU1, so on one GPU model.
  - No tensor parallelism, NVLink or P2P.
  - 'A ~27B dense same-family model is an experiment only' becomes 'a ~27B dense same-family adult (Qwen3.8-27B, else 3.6/3.5-27B, after tokenizer and converter checks) once a 96 GB card is installed'.
  - Keep 'never MoE learners' with a new reason: a 35B-A3B LoRA fits 96 GB by Unsloth's estimate, but llama.cpp cannot convert expert LoRAs and the plan keeps one dense family.
- Section 4, training images and platform (lines 143-150):
  - Require flash-linear-attention (fla-core, Triton) and causal-conv1d (built with CUDA 12.8+, which covers sm_120). Make the smoke test fail if transformers falls back to the torch Gated-DeltaNet loop, which is about 2x slower.
  - Keep the R580 open kernel modules; test the R620 LTSB branch (supported to September 2029) after burn-in.
  - Add the guest rules: nvidia_drm and nvidia_modeset blacklisted in the headless brain VM, persistence mode on, and a clean driver-unload unit before poweroff.
  - The 'Older cards' note stays: an RTX A6000 (sm_86) runs bf16.
- Section 6, night schedule (lines 210-256). Rename 'A learning night on 12GB' to 'A learning night on two GPUs'.
  - There is no drain or GPU handover for serving: llm-main stays up on GPU0.
  - GPU1 runs consolidation (with a champion copy), REM-like ideas, practice top-up, the already-known check, training, conversion and the gate.
  - Promotion restarts llm-main on GPU0 with the new adapter during a quiet minute predicted by the learned clock, or starts a second instance and switches.
  - llm-night (CPU) and 'Wake up' remain only for the single-GPU fallback when a card fails.
  - Night lengths come from capacity.yaml (an estimated 2-4 h of GPU1 work at 9B).
  - Burn-in null candidates and growth-spurt shadow training run on GPU1 every night.
  - Short-night cuts apply to GPU1's time budget.
- Section 7, stages and growth spurts (lines 262-279):
  - The 'Base model on 12GB' column becomes 'Base model (2 x 32 GB)': infant 2B bf16; child 4B bf16 at 4k (GS1); adolescent 9B bf16 at 4k after GS2, with no QLoRA and no dry-run gate; adult 9B, or 27B after a 96 GB card and GS3.
  - '4B to 9B ... if a 12GB dry run fits, otherwise after the GPU upgrade' becomes '4B to 9B at or after adolescent entry'.
  - Add GS3 (9B to 27B), which needs the 96 GB card and your signature.
  - The 14-21-night shadow trains every night on GPU1 instead of 2 nights a week.
  - Line 270 becomes 'a 2 x 32 GB brain reaches the adult stage on 9B; a 96 GB card adds a 27B adult'.
- Section 13, M0 (lines 510-513): 'PC' becomes 'Server'.
  Cloud part:
  - inventory.sh also records BMC presence, circuit and UPS ratings, and each GPU's PCIe generation and width, BAR size, VBIOS and IOMMU group.
  - setup-vfio.sh adds disable_idle_d3=1 to the vfio-pci options, plus an optional d3cold udev rule. A nova blacklist is a harmless no-op.
  - Kernel policy pins a tested 7.0.14-x kernel, not 6.17.
  - bootstrap-brain.sh adds the guest blacklist and the clean-unload unit.
  - create-brain-vm.sh keeps --cpu host. If the MMIO window is ever overridden, use at least 262144 MB per 96 GB card.
  Done when:
  - Replace 'passthrough survives 5 VM reboots' with the reset-torture matrix (25 qm reboot, 25 shutdown/start, 5 hard stops, 5 host reboots, 2 BMC cold cycles, both GPUs loaded) plus a 72-hour soak, all inside the return window.
  - capacity.yaml adds 9B (and 27B on 96 GB) at 2k and 4k, gate time at -np 4 and -np 16, peak host RAM and wall power per phase.
  - Update docs/M0-RUNBOOK.md step 11 to match.
- Section 13, other milestones:
  - M8: drop the 64 GB / 42 GB Home Assistant note; senses run on GPU0.
  - M9: drop 'the QLoRA-vs-bf16 study first; then a 9B QLoRA dry run ... or the 24GB upgrade' and 'No 9B run happens before the QLoRA study shows non-inferiority'. 9B trains in bf16 on GPU1.
  - M10 '(optional) Two GPUs' becomes '(optional) 96 GB card and GS3 to 27B'.
- Sections 14 and 15:
  - 'On the PC' becomes 'On the server', with the new bring-up tests: reset matrix, soak, BMC cold cycle, wall power and noise at 1 m at night.
  - In Honest limits, 'One GPU means sleep is downtime' becomes 'With two GPUs, serving continues all night; if a card fails, the one-GPU sleep comes back'.
  - 'On 12GB the nightly adapter...' becomes '32 GB'.
  - Add 'Blackwell passthrough has an unresolved reset defect: a brain VM restart can need a host power cycle'.

## check_before_buying

- Re-price every part on the day, at 2-3 US retailers. Every figure here is a snapshot from August to December 2026. The fact-checkers could not verify any December price. My own searches on 4 Dec 2026 corroborated:
  - the RTX 5090 at about $6.4-6.8k;
  - the RTX PRO 6000 at about $15-16.7k;
  - the RTX PRO 5000 48 GB with a $7,400 low on 23 Oct 2026;
  - RDIMM at about $31-42/GB;
  - the PR1500LCD's 1,500 W rating.
  The RTX PRO 4500 price ($2.3-4.9k) is the largest uncertainty. Watch for Canadian-dollar Newegg.ca listings quoted as US prices. Retailer pages could not be opened from this session (techradar.com, notebookcheck.net and gpupoet.com are outside its allowed network), so open them yourself.
- Return terms for opened professional GPUs. You need at least 30 days and no restocking fee to run the reset test and soak. Buy the platform first and the GPUs last. Confirm the 3-year NVIDIA/PNY warranty and an authorized seller.
- Blackwell reset status on the day. Read NVIDIA open-gpu-kernel-modules issues #1523, #1442, #1111 and #1080, the newest R580/R620 release notes, the Proxmox forum, and whether Linux's quirks.c gained an NVIDIA FLR quirk. Ask the seller for the card's VBIOS version. MIG on the Max-Q needs 98.02.6A or later, per forum and integrator tables.
- The board, ASUS Pro WS WRX90E-SAGE SE. Check:
  - the BMC (AST2600) and that its watchdog can be set to 'power cycle';
  - a BIOS that supports Threadripper PRO 9000, or BIOS FlashBack without a CPU;
  - x16 slots at positions 1/3/5/7;
  - IOMMU group dumps from other users.
  If you choose a TRX50 board instead, accept that there is no BMC and add a switched PDU.
- Your power. Which breaker feeds the room, and what else is on it? The default build peaks near 1 kW; the 27B build near 1.1 kW; two Max-Qs near 1.2 kW, which calls for a dedicated 20 A circuit with a NEMA 5-20R receptacle (get an electrician's quote). Make sure the UPS plug matches the outlet.
- Your country. All prices and circuit limits here are US.
  - UK and EU 230 V outlets (13-16 A, about 3-3.7 kW) remove the circuit limit for these builds.
  - Australian and New Zealand 10 A outlets (about 2.3 kW) are fine for two cards.
  - Japan's 100 V outlets (about 1.5 kW, about 1.2 kW continuous) are tighter than the US.
- The PSU. It needs a native 12V-2x6 cable for each Blackwell card (no adapters, fully seated), a 120 V rating and the right cord. For A6000s, it needs outputs for their 8-pin EPS-type plugs, or use the cards' adapters.
- The case. It must fit an EEB board, four double-slot cards and the PSU's length, with front-to-back airflow and dust filters. Decide where it will sit: away from bedrooms, with room for about 3,300-4,100 BTU/h of heat.
- RAM. Buy matching RDIMMs from the board's qualified list. RAM prices are forecast to keep rising through 2027 (TrendForce; Micron says the shortage lasts through 2028), so buy it early once the platform is fixed. SSDs are easing (NAND contract prices fell 8% in November 2026), so they can come later.
- The UPS model suffix and wattage. The PR1500LCD is rated 1,500 W; some variants are 1,350 W or less. It must be pure sine and USB HID (for NUT's usbhid-ups driver). If you want remote cold power cycles without a BMC, choose a model with a network card or switchable outlets.
- Used cards (the budget build). The seller must offer at least 30 days of returns. Ask for photos of the actual card and its serial, and test on arrival: VRAM test, stress run and a look at the chips. A6000 blower fans may need replacing.
- If you buy a 96 GB card for 27B: first confirm that Qwen3.8-27B (or 3.6/3.5-27B) has tokenizer files byte-identical to Qwen3.5's, and that the pinned llama.cpp converter handles it.
- If you prefer a prebuilt (Puget, Bizon, BOXX, Exxact, HP), ask for 128 GB of RAM (not '2x VRAM'), Linux or no OS, blower cards, a PSU that works on 120 V, and a return window that covers the passthrough test. No vendor was found that supports Proxmox passthrough. OEM 'GPU upgrade' line items are price differences over a base card, not standalone card prices.

## test_after_buying

- Day 0:
  - Update the BIOS and BMC firmware.
  - BIOS settings: SVM on; IOMMU Enabled (not Auto); Above-4G decoding and Resizable BAR on; ACS on; CSM off; PCIe ASPM off for the GPU slots; Restore on AC power loss = Power On.
  - Run a full memtest86 pass on the RDIMMs.
- After installing Proxmox VE 9.3 with a 7.0.14-x kernel:
  - run inventory.sh and dump the IOMMU groups;
  - check dmesg for '1:1 IOMMU mapping', AMD-Vi and AER errors;
  - check lspci -vvv for each GPU: link speed and width, BAR sizes and VBIOS.
- Brain VM bring-up:
  - Use --cpu host so OVMF sizes the 64-bit MMIO window.
  - Pass both GPUs; check nvidia-smi in the VM and inside a container.
  - Turn persistence mode on.
  - In the guest, blacklist nvidia_drm and nvidia_modeset, and enable a unit that stops the GPU containers and unloads nvidia_uvm and nvidia before poweroff.
- Reset-torture matrix on the pinned kernel and the driver branch you will use:
  - 25 qm reboot, 25 shutdown-then-start, 5 hard qm stop, 5 host reboots and 2 BMC (or PDU) cold cycles.
  - Pass means no 'not ready after FLR', D3cold or soft-lockup lines, and a healthy nvidia-smi after every cycle.
  - If it fails, repeat with the sysfs reset_method variants and the other driver branch (R580 versus R620).
- 72-hour soak modelled on real nights:
  - zero-gap 4-slot llama-server load on GPU0;
  - a full Unsloth bf16 LoRA run on GPU1 (9B, or 27B on a 96 GB card);
  - at least 200 gpu-steward handovers;
  - a scan for Xid 79, 109, 119, 120 and 154;
  - logged temperatures and clocks, wall power (UPS readout or a plug meter), and noise at 1 m at night.
- Week-1 bench (capacity.yaml):
  - tok/s, first-token latency and peak VRAM at 2k and 4k for 2B, 4B and 9B (and 27B);
  - proof that flash-linear-attention and causal-conv1d are active (no torch fallback);
  - gate duration at -np 4 and -np 16;
  - peak host RAM;
  - wall power per night phase.
  Confirm that 9B bf16 at 4k fits 32 GB before relying on it.
- Two GPUs under load at once inside the VM: measure GPU0's serving latency while GPU1 trains, and confirm the gate runs on GPU1 only.
- Backups: take a PBS snapshot-mode backup of the running brain VM and restore it into a scratch VM. Take a disk-only qm snapshot. Run a pgBackRest point-in-time restore drill.
- Power failure: pull the UPS plug.
  - The NUT sequence should stop training after 2 minutes and then shut down cleanly, brain first and governor last, with the guest driver unloaded.
  - Restore power and check that both GPUs come back after a cold start, and that the brain starts in day mode without resuming training.
- Recovery paths:
  - Hard-kill the brain VM with sl-kill, then recover through a BMC cold cycle.
  - Hang the host on purpose (sysrq crash) and check that the BMC watchdog power-cycles it.
  - Check that the governor's narrowly scoped cold-cycle job works and is recorded in AUDIT.
- Decision rule before the window closes:
  - If planned paths (clean shutdowns, reboots) never wedge a card, keep the build.
  - If only hard stops wedge, adopt 'brain VM restart = host power cycle'.
  - If cards wedge during normal operation or under sustained load, return them, or switch to the two-box design (bare-metal GPU host plus a small Proxmox box) or to pre-Blackwell cards.

## plan_section_markdown

## 1. Hardware: a dedicated AI server

You are buying a dedicated server for SelfLearning; the spare PC is not used. Prices are US snapshots from October to early December 2026, mostly price trackers and undated retailer pages. They move fast, so re-price on the day you buy. Outside the US, prices and power limits differ.

**Default build, about $19-24k** (about $17-21k with a 16-core 9955WX and 2 TB drives):
- **CPU and board:** AMD Threadripper PRO 9965WX (24 cores) on an ASUS Pro WS WRX90E-SAGE SE. The board has a BMC: a small built-in management computer that gives you a screen and a power button over the network, even when the server hangs.
- **GPUs:** two NVIDIA RTX PRO 4500 Blackwell, 32 GB each, 200 W, blower coolers. GPU0 serves day and night; GPU1 trains and runs the exam. Sleep no longer means downtime.
- **Memory:** 128 GB ECC DDR5 RDIMM (4 x 32 GB, 4 slots free).
- **Storage:** two 4 TB NVMe SSDs as a ZFS mirror, plus a separate disk or NAS for Proxmox Backup Server.
- **Power:** a 1,600 W ATX 3.1 power supply and a 1,500 VA / 1,500 W pure-sine UPS. A "small UPS" is no longer enough.
- **Case and place:** a large EEB tower with front intake fans, in a room away from bedrooms.

**Why this shape:**
- 32 GB per card covers the whole ladder: 2B, 4B and 9B, retrained every night in bf16 at about 4k tokens (estimate), with speech and vision next to the served model.
- Two 200 W cards keep it fairly quiet and cool. The box peaks near 1 kW (estimate), inside a US 15 A circuit's 1,440 W continuous limit.
- The cards are new, with ECC memory and a 3-year warranty.
- Two free double-spaced slots can take a 96 GB card later, for a ~27B adult brain.

**The main risk.** Almost every new NVIDIA card is Blackwell, and Blackwell cards can fail to reset when their VM stops or reboots; the card then needs a full power cycle of the server. NVIDIA's tracker still had open reports in November 2026, and neither Linux (3 Dec 2026) nor NVIDIA's newest driver (620.85.02, 1 Dec 2026) fixes it. So:
- the board has a BMC, and the brain VM always shuts down cleanly;
- if the tests show wedges, a brain VM restart becomes a host power cycle;
- you buy the GPUs last, from a seller with a return window of 30 days or more, and run the M0 reset test and a 72-hour soak inside it;
- if they fail, return them, or run the GPU box on plain Ubuntu and move the governor and sandbox to a small second computer.

| Part (US) | Price | As of |
|---|---|---|
| RTX PRO 4500 32 GB | ~$4,100-4,900 each | trackers Oct-Dec 2026 (older listings $2.3-2.7k) |
| RTX PRO 6000 Max-Q 96 GB | ~$15,000-16,700 | 14 Nov-4 Dec 2026; out of stock at NVIDIA |
| RTX PRO 5000 48 GB | ~$6,900-7,900 | trackers Oct-Dec 2026 |
| Used RTX A6000 48 GB | ~$3,600-4,700 | eBay asking prices, undated |
| Used RTX 3090 / RTX 4090 | ~$1,500-1,700 / ~$2,700-4,000 | eBay, Nov-Dec 2026 |
| RTX 5090 32 GB (avoid) | ~$6,400-6,800 | after Black Friday 2026 |
| 128 GB DDR5 ECC RDIMM | ~$4,000-5,400 | trackers Aug-Nov 2026 |
| TR PRO 9965WX + WRX90E-SAGE SE | ~$3,900-4,700 | retailers 2026, mostly undated |

**Other builds:**
- **About $12-16k:** Ryzen 9 9950X (AM5) with two used RTX A6000 48 GB. These older cards have no reported reset bug, but they are used and out of warranty, and AM5 takes only two GPUs.
- **About $32-38k:** the default build with one RTX PRO 6000 Max-Q 96 GB (trains and examines a ~27B model) and one RTX PRO 4500 (serves it), and 192 GB RAM.
- **About $46-53k:** two RTX PRO 6000 Max-Q, 256 GB RAM, and a 2,200 VA UPS on a 20 A circuit: a 27B adult at full quality with no downtime and a spare card.

**Avoid:**
- The RTX 5090: about the price of a 48 GB pro card, half-speed bf16 training, 575 W, and the same reset bug.
- The 600 W RTX PRO 6000 Workstation Edition in a multi-GPU box.
- Passive data-center cards: they need loud server fans.
- Modified 48 GB RTX 4090s.
- DGX Spark, Strix Halo, Mac Studio and AMD Radeon: they break the CUDA and Proxmox design or train too slowly for nightly learning.

**First steps on the box:** the inventory script, then the reset test and soak inside the return window, then the week-1 benchmark that writes `capacity.yaml`. Model sizes and night budgets come only from those measurements.

Sources (read 4 Dec 2026): [GPUPrix RTX PRO 4500, 22 Oct 2026](https://gpuprix.com/us/gpus/rtx-pro-4500-blackwell), [GPUPrix RTX PRO 5000, 23 Oct 2026](https://gpuprix.com/us/gpus/rtx-pro-5000-blackwell), [NVIDIA Marketplace Max-Q, $16,000, out of stock](https://marketplace.nvidia.com/en-us/enterprise/laptops-workstations/nvidia-rtx-pro-6000-blackwell-max-q-workstation-edition/), [OpenClaw RTX PRO 6000 (Central Computer, 14 Nov 2026)](https://openclawdc.com/gear/rtx-pro-6000/), [Notebookcheck RTX 5090, after Black Friday 2026](https://www.notebookcheck.net/RTX-5090-prices-finally-drop-but-other-GPUs-climb-another-7-worldwide.1462929.0.html), [pcprice.watch RTX 3090, Dec 2026](https://www.pcprice.watch/gpu-buying-guide/rtx-3090-price-used-and-specs), [GPU Dojo RTX 4090, 3 Nov 2026](https://gpudojo.com/market-notes/2026-11-03-rtx-4090-asks-climb), [eBay RTX A6000](https://www.ebay.com/shop/rtx-a6000), [Capital & Compute RDIMM, 16 Nov 2026](https://capitalandcompute.net/memory-prices/server/), [B&H 9965WX](https://www.bhphotovideo.com/c/product/1906627-REG/amd_100_100000724wof_ryzen_threadripper_pro_9965x.html), [CDW WRX90E-SAGE SE, 28 Oct 2026](https://www.cdw.com/product/asus-pro-ws-wrx90e-sage-se-motherboard-ssi-eeb-socket-str5-amd-wrx9/7781237), [CyberPower PR1500LCD](https://www.cyberpowersystems.com/product/ups/smart-app-sinewave/pr1500lcd/).
Reset defect: [NVIDIA #1523, 5 Nov 2026](https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1523), [NVIDIA #1111](https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1111), [Linux PCI quirks, 3 Dec 2026](https://github.com/torvalds/linux/blob/master/drivers/pci/quirks.c), [CloudRift, Aug 2025](https://www.cloudrift.ai/blog/bug-bounty-nvidia-reset-bug). Power: [Puget on 120 V limits, 28 Oct 2025](https://www.pugetsystems.com/blog/2025/10/28/our-approach-to-dual-geforce-rtx-5090-workstations/), [NVIDIA multi-GPU PC guide](https://raw.githubusercontent.com/NVIDIA/dgx-spark-playbooks/main/nvidia/playbook-multi-gpu/README.md). Full research: `docs/research/`.

