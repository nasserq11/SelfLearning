# Researcher report: Platform, RAM, power and prebuilt vs DIY

## lens

platform

## summary

Platform research as of 4 Dec 2026. Limits: I read sources only through search-result extracts. WebFetch could not reach outside hosts (capitalandcompute.net and nemixram.com would have to be allowed in network settings). The shared limit of 200 web searches per turn ran out before I checked prices for PSUs, cases, coolers, the AM5 CPU and board, and vendor warranty terms. Those are marked as estimates or listed as open questions.

Main result: for SelfLearning, the platform matters less than three other things: the GPUs, the power circuit and the RAM bill. The plan never splits one model across GPUs (GPU0 serves, GPU1 trains), so PCIe 5.0 x8 per card is enough. The platform needs to provide:
- double-spaced x16 slots for 2-3 dual-slot cards
- ECC RDIMM with room to grow to 256 GB
- clean IOMMU groups, and ideally a BMC (a separate management chip that can power-cycle the box remotely)
- a power draw a home circuit can carry.

Best value: AMD TRX50 build.
- CPU: Threadripper 9960X (24 cores) or 9970X (32 cores).
- Board: Gigabyte TRX50 AI TOP (four double-spaced PCIe 5.0 x16 slots, about $900-1,000).
- RAM: 128 GB as 4x32 GB DDR5 RDIMM, leaving 4 slots free.
- Power, storage and backup: 1,600 W ATX 3.1 PSU, 2-4 TB NVMe ZFS mirror, sine-wave UPS.
- Housing: large tower on a dedicated circuit.
- Cost: about $8,400-10,600 before GPUs.

Other platforms:
- WRX90 (Threadripper PRO 9965WX on an ASUS WRX90E-SAGE SE with BMC), about $10,300-16,500 before GPUs, or Intel Xeon 600 on an ASUS W890E-SAGE SE, about $8,800-14,400: only worth it for four GPUs at x16 or for a BMC.
- EPYC 9005: suits a rack.
- AM5 (x8/x8), about $5,900-6,600: credible if the plan will never go past exactly two GPUs.

RAM is the second-largest cost:
- New DDR5 RDIMM costs about $29-52/GB in November 2026 (32 GB about $1,000-1,280; 64 GB about $2,060-2,600).
- TrendForce forecasts DRAM prices rising through 2027; Micron (3 Dec 2026) says the shortage lasts through 2028.
- This project needs about 96 GB; install 128 GB. 192-256 GB is only needed for 27B bf16 training plus vision, speech and extra VMs. Vendors' default of RAM = 2x total VRAM overshoots this workload.

Power:
- Two 300 W blower GPUs plus a Threadripper peak at about 1,160 W at the wall. That fits a 15 A circuit's 1,440 W continuous limit.
- Two 600 W cards or four 300 W cards reach about 1,800-1,850 W. That is beyond 120 V / 1,600 W PSUs and needs a 20 A circuit with GPU power caps, or 240 V. Puget requires 200-240 V for its dual-RTX-5090 and quad-Max-Q systems.

Prebuilts cost more, and none supports Proxmox passthrough:
- Bizon X5500 G2 from $9,076; Exxact quad-GPU tiers $15.4k-44.5k; BOXX T4 PRO from $20,888; Puget quad-Max-Q 5U from about $28.7k.
- GPUs dominate the bill in late 2026: RTX PRO 6000 96 GB about $16,000-20,000; RTX PRO 5000 48 GB from about $7,900; RTX 5090 about $6,400-9,400.
- System makers' GPU line items were below retail (HP's Max-Q option $12,945), so a prebuilt can win once big GPUs are included.

Biggest platform risk: Blackwell RTX 5090 / RTX PRO 6000 cards can fail their PCIe reset (FLR) after a VM shutdown and lock up the whole host. Late-2026 Proxmox 7.0 kernels also had a Blackwell passthrough regression and an AMD IOMMU bug. To manage it:
- keep the M0 test that passthrough survives 5 reboots, and run it within the seller's return window
- pin a known-good kernel and BIOS
- add the d3cold workarounds
- prefer a BMC or a switchable UPS/PDU so the host can be power-cycled remotely.

## findings

### 1. New DDR5 ECC RDIMM costs about $29-52 per GB in late November 2026: roughly $1,000-1,280 per 32 GB stick, $2,060-2,600 per 64 GB stick and about $3,900 per 96 G...

- **claim:** New DDR5 ECC RDIMM costs about $29-52 per GB in late November 2026: roughly $1,000-1,280 per 32 GB stick, $2,060-2,600 per 64 GB stick and about $3,900 per 96 GB stick. 128 GB (4x32 GB) therefore costs about $4,050-5,100, and 256 GB about $8,100-10,400.

**evidence:**

Capital & Compute server tracker (data as of 16 Nov 2026): 32 GB $1,012, 64 GB $2,561, 96 GB $3,900; tracked median $42.29/GB, range $29.37-43.69/GB. NEMIX list prices (30 Nov 2026): $36.46-51.56/GB, about 3.8x DDR4. VRAMglass tracker: 32 GB $1,250-1,279, 64 GB $2,475-2,600. DatacenterDisk (about mid-Sep 2026): cheapest in-stock 64 GB (Kingston DDR5-5600) $2,064 = $32.25/GB. The totals are my arithmetic. Read through search extracts; the tracker pages themselves could not be fetched from this session.


**sources:**

- https://capitalandcompute.net/memory-prices/server/
- https://nemixram.com/blogs/news/ddr5-rdimm-price-per-gb
- https://vramglass.com/ddr5
- https://datacenterdisk.com/server-ram/ddr5/64gb

- **as_of:** 2026-11-16 to 2026-11-30 (DatacenterDisk ~2026-09)
- **confidence:** medium

### 2. 16 GB RDIMMs are not a cheap way to fill 8 memory channels. They cost about $536-895 per stick (about $700 typical, about $44/GB), so 8x16 GB = 128 GB costs abo...

- **claim:** 16 GB RDIMMs are not a cheap way to fill 8 memory channels. They cost about $536-895 per stick (about $700 typical, about $44/GB), so 8x16 GB = 128 GB costs about $4,300-7,200 and leaves no free slots.
- **evidence:** Capital & Compute: 16 GB about $699 (mid-Nov 2026). NEMIX 16 GB DDR5-5600 RDIMM $709.99 at Newegg. Samsung M321R2GA3EB0-CWM $895 (down from $1,000). New generic 16 GB 5600 RDIMM $536 on eBay; used Samsung $549.

**sources:**

- https://www.dealnews.com/s504/Newegg/22410210.html
- https://www.ebay.com/itm/205341309591
- https://shop.catalystdatasolutionsinc.com/memory/server-memory/samsung-16gb-ddr5-5600-rdimm-memory/
- https://capitalandcompute.net/memory-prices/server/

- **as_of:** 2026-11
- **confidence:** medium

### 3. Used DDR5 RDIMMs sell for roughly 40-50% of the new price: 32 GB DDR5-4800 $445-518, 64 GB $1,060-1,236. That would put 128 GB at about $1,800-2,100.

- **evidence:** SellUsedRAM guide, about 115 days old at search time (around Aug 2026). The 128 GB total is my arithmetic. Used ECC server pulls carry seller and warranty risk.

**sources:**

- https://www.sellusedram.com/guides/how-much-is-used-ddr5-worth/

- **as_of:** ~2026-08
- **confidence:** low

### 4. RAM is unlikely to get cheaper before late 2027-2028, so waiting is unlikely to save money on memory.

- **evidence:** TrendForce (via Hardware Busters): rises in conventional DRAM contract prices narrow through 2027 and may stop in 2H27. Prices fall from 1Q28, or from 4Q27 in a bear case where server buyers cut orders. Server DDR5 RDIMM contract prices were expected to rise 10-15% quarter on quarter in 4Q26 (single secondary source). Micron, reported 3 Dec 2026: the DRAM shortage lasts through 2028.

**sources:**

- https://hwbusters.com/news/trendforce-sees-dram-contract-prices-peaking-in-2027-and-falling-from-early-2028-or-sooner-if-servers-stall/
- https://computingforgeeks.com/ram-prices-2027/
- https://www.techtimes.com/articles/332044/20261203/micron-says-dram-shortage-lasts-through-2028-nand-contract-prices-fall-8-november.htm

- **as_of:** 2026-12-03
- **confidence:** medium

### 5. Unbuffered desktop DDR5 (usable only on AM5) is cheaper per GB than RDIMM: 64 GB kits from about $949-963, and 128 GB (2x64 GB) DDR5-6400 kits at about $3,145.

- **evidence:** PGrid (Dec 2026): 73 64 GB kits, from $962.99. The repo's own November 2026 search (docs/research/web-searches/README.md): 64 GB DDR5-6000 about $949; lowest 128 GB DDR5-6400 kit about $3,145 (Capital & Compute DDR5 tracker).

**sources:**

- https://www.pgrid.app/us/advice/compare-64gb-ddr5-ram
- https://capitalandcompute.net/memory-prices/ddr5/
- /home/user/selflearning/docs/research/web-searches/README.md

- **as_of:** 2026-11 to 2026-12
- **confidence:** medium

### 6. SelfLearning needs about 85-130 GB of host RAM on a 2-GPU server, so install 128 GB. 192-256 GB is only needed for 27B bf16 training plus vision/speech plus ext...

- **claim:** SelfLearning needs about 85-130 GB of host RAM on a 2-GPU server, so install 128 GB. 192-256 GB is only needed for 27B bf16 training plus vision/speech plus extra VMs. Vendors' default of RAM = 2x total VRAM (192-384 GB for 96-192 GB of VRAM) overshoots this workload and would add about $4,000-12,000 at current prices.

**evidence:**

Today's plan totals about 60-62 GB: brain 44 GB (pinned by VFIO passthrough), governor 6-8, sandbox 4, host plus ZFS cache about 6. Growth drivers (my estimates):
- bf16 base weights pass through host RAM while loading for LoRA (9B about 18 GB, 27B about 54 GB)
- Postgres/pgvector growth, 40-63 Python units, several llama-server prompt caches (--cache-ram 2 GB each)
- faster-whisper and Piper; an optional Home Assistant VM (2-4 GB); a larger ZFS ARC (8-16 GB)
Estimated total: brain 64-96 GB + governor 8 + sandbox 4-8 + host/ARC 8-16 = about 84-128 GB. For comparison, Puget's AI-development guide says RAM >= 2x total VRAM; its local-LLM primer says >= 1x, preferably 1.5-2x.


**sources:**

- /home/user/selflearning/docs/PLAN.md (sections 1, 2, 4, 6)
- https://www.pugetsystems.com/solutions/ai/develop/hardware-recommendations/
- https://www.pugetsystems.com/labs/articles/tech-primer-what-hardware-do-you-need-to-run-a-local-llm/

- **as_of:** 2026-12-04 (estimate)
- **confidence:** medium

### 7. TRX50 with a Threadripper 9000 CPU gives 88 usable PCIe lanes (up to 80 at Gen5) and 4 RDIMM channels (up to 1 TB). WRX90, which takes Threadripper PRO only, gi...

- **claim:** TRX50 with a Threadripper 9000 CPU gives 88 usable PCIe lanes (up to 80 at Gen5) and 4 RDIMM channels (up to 1 TB). WRX90, which takes Threadripper PRO only, gives 144 usable lanes (up to 128 at Gen5) and 8 channels (up to 2 TB). The older Threadripper 7000 CPUs give only 48 Gen5 lanes on TRX50.
- **evidence:** AMD's platform table, quoted in search extracts: WRX90 148/144 lanes with up to 128 PCIe 5.0; TRX50 92/88 with up to 80 PCIe 5.0 on 9000-series CPUs. Puget Systems' TRX50 vs WRX90 article. One extract claimed Gigabyte's TRX50 AI TOP is 8-channel. That conflicts with AMD's 4-channel TRX50 spec; the board likely has 8 DIMM slots at 2 per channel (verify).

**sources:**

- https://www.amd.com/en/products/processors/workstations/ryzen-threadripper.html
- https://www.pugetsystems.com/labs/articles/amd-trx50-vs-wrx90/

- **as_of:** 2025-07 / 2026
- **confidence:** high

### 8. Threadripper prices in the second half of 2026:


**claim:**

Threadripper prices in the second half of 2026:
- 9960X (24 cores): about $1,389-1,539.
- 9970X (32 cores): about $1,875-2,404 (MSRP $2,499).
- Threadripper PRO launch MSRPs: 9955WX $1,649, 9965WX $2,899, 9975WX $4,099 (CDW $4,349, Newegg $3,924), 9985WX $7,999, 9995WX $11,699.
No December 2026 street price was found for the PRO parts.

- **evidence:** B&H comparison page: 9960X $1,538.95 with $150 Cyber Week savings; the page date is unclear but likely Cyber Week 2026. Pangoly: 9970X all-time low $1,874.99 at Best Buy (21 Jul 2026); $2,403.99 at B&H and Newegg (Sep 2026). Neowin and PC Guide: $2,000 at Amazon (mid-2026). TechPowerUp and Tom's Hardware launch pricing (Jul 2025). The CDW and Newegg PRO listings are undated.

**sources:**

- https://www.bhphotovideo.com/c/compare/AMD_Threadripper+9960X_vs_AMD_Threadripper+9970X/BHitems/1906631-REG_1906630-REG
- https://pangoly.com/en/price-history/amd-ryzen-threadripper-9970x
- https://www.neowin.net/deals/amds-32-core-ryzen-threadripper-sees-big-500-price-cut-with-this-deal/
- https://www.techpowerup.com/339029/amd-announces-official-ryzen-threadripper-pro-9000-wx-series-pricing
- https://www.cdw.com/product/amd-ryzen-threadripper-pro-9975wx/9042679

- **as_of:** 2025-07 (MSRPs) to 2026-11
- **confidence:** medium

### 9. For GPU work, the cheaper non-PRO chip is as good as the PRO chip. The 9970X is about 16% faster than the 9965WX in PassMark multi-thread, and GPU inference spe...

- **claim:** For GPU work, the cheaper non-PRO chip is as good as the PRO chip. The 9970X is about 16% faster than the 9965WX in PassMark multi-thread, and GPU inference speed was the same on both platforms (118 vs 119 tok/s). WRX90 pays off mainly for more than 4 GPUs, for 8-channel bandwidth when offloading to the CPU, or for very large RAM.
- **evidence:** PassMark comparison. The runaihome blog estimates a 9970X platform at about $3,300-4,500 vs about $5,500-8,000+ for a 9965WX/WRX90 platform, apparently before the 2026 RAM premium. It is a blog, so supporting evidence only.

**sources:**

- https://www.cpubenchmark.net/compare/6820vs6804/AMD-Ryzen-Threadripper-9970X-vs-AMD-Ryzen-Threadripper-PRO-9965WX
- https://runaihome.com/blog/threadripper-9970x-vs-9965wx-multi-gpu-ai-2026/

- **as_of:** 2026
- **confidence:** medium

### 10. Intel's Xeon 600 workstation line (Granite Rapids-WS, LGA4710-2 socket, W890 chipset) launched in Feb-Mar 2026. It gives WRX90-class I/O at TRX50-class CPU pric...


**claim:**

Intel's Xeon 600 workstation line (Granite Rapids-WS, LGA4710-2 socket, W890 chipset) launched in Feb-Mar 2026. It gives WRX90-class I/O at TRX50-class CPU prices.
- 18-core-and-up models: 8 DDR5-6400 channels (MRDIMM-8000) and 128 PCIe 5.0 lanes.
- Launch prices: 654 (18 cores) $1,199; 658X (24 cores) $1,699; 676X (32 cores) $2,499; 678X (48 cores) $3,749; 696X (64 cores) $5,599; 698X (86 cores) $7,699.
- The 12-core 634 ($499) has only 4 channels and 80 lanes.

- **evidence:** TechSpot, KitGuru, the StorageReview 658X review and Wccftech; The Register (2 Feb 2026). Intel's own product pages later showed $8,469 for the 698X and $4,129-4,139 for the 678X. Sources conflict on how many memory channels the 654 has.

**sources:**

- https://www.techspot.com/news/111177-intel-unveils-xeon-600-granite-rapids-workstation-cpus.html
- https://www.kitguru.net/components/cpu/matthew-wilson/intel-unveils-new-xeon-600-series-processors-with-up-to-86-p-cores/
- https://www.storagereview.com/review/intel-xeon-658x-review-24-cores-into-intels-new-workstation-platform
- https://www.theregister.com/2026/02/02/intel_xeon_workstation/

- **as_of:** 2026-02 to 2026-03
- **confidence:** medium

### 11. On Linux, Threadripper 9000 generally beats Xeon 600. In Phoronix's comparison of nearly 400 benchmarks (Ubuntu 26.04, Linux 7.0), the Threadripper 9980X led th...

- **claim:** On Linux, Threadripper 9000 generally beats Xeon 600. In Phoronix's comparison of nearly 400 benchmarks (Ubuntu 26.04, Linux 7.0), the Threadripper 9980X led the Xeon 678X on geometric mean. Intel won in OpenVINO and in the memory-bound HPCG test.
- **evidence:** Phoronix review. It also shows the Linux 7.0 kernel supports the new Intel platform.

**sources:**

- https://phoronix.com/review/intel-xeon-600-amd-threadripper-9000

- **as_of:** 2026
- **confidence:** high

### 12. Xeon 600 boards at retail are essentially ASUS only:


**claim:**

Xeon 600 boards at retail are essentially ASUS only:
- Pro WS W890E-SAGE SE: EEB, 7x PCIe 5.0 x16, 8 DIMMs, $1,258.99.
- Pro WS W890-SAGE: CEB, 4x Gen5 x16 + 1 Gen4 slot, $999.99-1,049.99.

- **evidence:** ASUS US and B&H listings. Guru3D's launch report gave about $1,470 and $999. ServeTheHome's review says the ASUS W890 boards are the only ones readily available at North American retail. One retailer describes the CEB board as quad-channel (conflict).

**sources:**

- https://www.asus.com/us/motherboards-components/motherboards/workstation/pro-ws-w890e-sage-se/
- https://www.bhphotovideo.com/c/product/1959926-REG/asus_pro_ws_w890e_sage_se.html
- https://www.bhphotovideo.com/c/product/1959927-REG/asus_pro_ws_w890_sage_workstation.html
- https://www.servethehome.com/asus-pro-ws-w890e-sage-se-motherboard-review/
- https://www.guru3d.com/story/asus-debuts-w890-workstation-boards-for-xeon-600-ai-systems/

- **as_of:** 2026
- **confidence:** medium

### 13. Xeon W-3500/W-2500 (W790 chipset, Aug 2024) are the previous generation. W-3500 offers up to 112 Gen5 lanes and W-2500 up to 64. Launch prices: w5-3535X (20 cor...

- **claim:** Xeon W-3500/W-2500 (W790 chipset, Aug 2024) are the previous generation. W-3500 offers up to 112 Gen5 lanes and W-2500 up to 64. Launch prices: w5-3535X (20 cores) $1,689, w7-3565X (32 cores) $2,689, W-2500 range $609-2,039. Xeon 600 now supersedes them, so for a new build they only make sense inside an existing product such as Supermicro's SYS-551A-T.
- **evidence:** Intel newsroom launch release (28 Aug 2024); heise.

**sources:**

- https://www.intel.com/content/www/us/en/newsroom/news/intel-xeon-w-3500-w-2500-processor-family.html
- https://heise.de/-9850520

- **as_of:** 2024-08
- **confidence:** high

### 14. Single-socket EPYC 9005 is competitive per core. The EPYC 9355P (32 cores) sells for $2,264 shipped by Newegg to $3,380 from marketplace sellers. PassMark recor...

- **claim:** Single-socket EPYC 9005 is competitive per core. The EPYC 9355P (32 cores) sells for $2,264 shipped by Newegg to $3,380 from marketplace sellers. PassMark recorded $3,495 on 2 Oct 2026, and AMD's 1,000-unit price is $2,598. The EPYC 9135 (16 cores) was listed at about $1,212 (unclear whether retail).
- **evidence:** Newegg listings, PassMark's price history, and the Viperatech listing. CDW's listings were far higher ($6,147-9,380), so prices vary widely by seller.

**sources:**

- https://www.newegg.com/amd-epyc-9355p-socket-sp5/p/N82E16819113875
- https://www.cpubenchmark.net/cpu.php?cpu=AMD+EPYC+9355P&id=6449
- https://viperatech.com/product/amd-epyc-9355p-processor

- **as_of:** 2026-10
- **confidence:** low

### 15. The Gigabyte TRX50 AI TOP is the cheapest board found with four PCIe 5.0 x16 slots spaced to fit four dual-slot cards, at about $896-1,000.

- **evidence:** Gigabyte's spec lists 4x PCIe 5.0 x16 (PCIe UD Slot X) in a double-slot-width design. Staples $895.99 (was $1,199.99); Amazon $999.99 (via BuildCores); Micro Center $899.99 (older listing). runaihome and computingforgeeks call it the cheaper route to four 2-slot cards. One reseller lists only three x16 slots (conflict).

**sources:**

- https://www.gigabyte.com/Motherboard/TRX50-AI-TOP?lan=en
- https://www.staples.com/gigabyte-socket-str5-e-atx-amd-ryzen-threadripper-pro-motherboard-trx50-ai-top/product_24767634
- https://www.buildcores.com/products/Motherboard/izpbu1sry/GIGABYTE-TRX50-AI-TOP
- https://runaihome.com/blog/threadripper-9970x-vs-9965wx-multi-gpu-ai-2026/

- **as_of:** 2026-11
- **confidence:** medium

### 16. Other TRX50 boards fit fewer big cards:


**claim:**

Other TRX50 boards fit fewer big cards:
- ASUS Pro WS TRX50-SAGE WIFI A: 2x Gen5 x16, 1x Gen5 x16 (running at x8) and 1x Gen4 x16 per ASUS; one Newegg listing showed $1,399 (undated).
- Gigabyte TRX50 AERO D: its two main x16 slots sit next to each other, which is poor for dual-slot cards.
- ASRock TRX50 WS: 5 x16 slots (launch price $799).

- **evidence:** ASUS spec page, the computingforgeeks multi-GPU board guide, and TweakTown's launch prices.

**sources:**

- https://www.asus.com/uk/motherboards-components/motherboards/workstation/pro-ws-trx50-sage-wifi-a/techspec/
- https://computingforgeeks.com/best-motherboard-multi-gpu-ai/
- https://www.tweaktown.com/news/94565/amd-trx50-motherboard-prices-asus-for-899-asrock-799-and-gigabyte-599/index.html

- **as_of:** 2023-2026
- **confidence:** medium

### 17. The ASUS Pro WS WRX90E-SAGE SE is the standard four-GPU WRX90 board.


**claim:**

The ASUS Pro WS WRX90E-SAGE SE is the standard four-GPU WRX90 board.
- Layout: EEB, 7x PCIe 5.0 x16, with x16 slots at positions 1, 3, 5 and 7 for four 2-slot cards; ASPEED AST2600 BMC.
- Price: $1,219.99 (Newegg sale) to $1,497.99 (CDW, 28 Oct 2026); about $780 open-box, about $949 refurbished.
- Alternative: ASRock WRX90 WS EVO (7 x16 slots, one at x8), $1,462.90.

- **evidence:** Newegg, CDW, B&H ($1,365.99) and Pangoly (low $1,096.79 in Jan 2026; Newegg sellers cut prices in mid-Nov 2026). The slot positions come from pcgaminguniverse; the AST2600 BMC from a listing title. B&H lists 6 x16 slots + 1 at x8.

**sources:**

- https://www.newegg.com/asus-pro-ws-wrx90e-sage-se-eeb-motherboard-amd-wrx90-str5/p/N82E16813119667
- https://www.cdw.com/product/asus-pro-ws-wrx90e-sage-se-motherboard-ssi-eeb-socket-str5-amd-wrx9/7781237
- https://pangoly.com/en/price-history/a7a42aec-3ff1-4ba2-b9bf-08dc393566cf
- https://pcgaminguniverse.com/best-motherboards-for-ai/
- https://www.ebay.com/itm/116124069696
- https://www.newegg.com/asrock-wrx90-ws-evo-eeb-form-factor-12-0-in-x-13-0-in-30-5-cm-x-33-0cm-14-layer-pcb-2oz-copper-pcb-motherboards-amd-amd-wrx90-strx5/p/N82E16813162155

- **as_of:** 2026-10 to 2026-11
- **confidence:** medium

### 18. For EPYC, the ASRock Rack GENOAD8X-2T/BCM (EEB, 7x PCIe 5.0 x16 + 1 x8, BMC; needs a BIOS update for EPYC 9005) costs about $1,139-1,434 new or about $889 used....

- **claim:** For EPYC, the ASRock Rack GENOAD8X-2T/BCM (EEB, 7x PCIe 5.0 x16 + 1 x8, BMC; needs a BIOS update for EPYC 9005) costs about $1,139-1,434 new or about $889 used. One reseller lists it as end of life.
- **evidence:** SHI ($1,295, marked EOL), Newegg ($1,139, out of stock), US resellers (about $1,320-1,434), eBay used ($889). Most listings are undated.

**sources:**

- https://www.shi.com/product/46064609/ASRock-Rack-GENOAD8X-2TBCM
- https://www.newegg.com/AsRock-Rack-GENOAD8X-2T-BCM/p/N82E16813140127
- https://www.nexus-compute.com/products/components/genoad8x-2t-bcm-asrock-rack-eeb-server-motherboard-socket-sp5-amd-epyc
- https://www.ebay.com/itm/900010660513

- **as_of:** 2026 (listings undated)
- **confidence:** low

### 19. AM5 can host exactly two GPUs. The ASUS ProArt X870E-Creator WiFi splits CPU lanes x8/x8 across two PCIe 5.0 x16 slots, and filling M.2_2 drops slot 2 to x4. It...

- **claim:** AM5 can host exactly two GPUs. The ASUS ProArt X870E-Creator WiFi splits CPU lanes x8/x8 across two PCIe 5.0 x16 slots, and filling M.2_2 drops slot 2 to x4. It takes up to 256 GB of UDIMM, with ECC support listed by ASUS. Two-slot cards fit; three-slot cards fit better on boards whose slots are four positions apart, such as the ASRock X870E Taichi Lite.
- **evidence:** computingforgeeks guide and the B&H/ASUS listing. An older TechSpot X870 roundup said the ProArt lacks ECC (conflict).

**sources:**

- https://computingforgeeks.com/best-motherboard-multi-gpu-ai/
- https://www.bhphotovideo.com/c/product/1855749-REG/asus_proart_x870e_creator_wifi_motherboard.html
- https://www.techspot.com/review/2907-amd-x870-motherboards/

- **as_of:** 2026
- **confidence:** medium

### 20. The plan never splits one model across GPUs (GPU0 serves, GPU1 trains), so PCIe lane count is not a deciding factor. Gen5 x8 per GPU (the same bandwidth as Gen4...

- **claim:** The plan never splits one model across GPUs (GPU0 serves, GPU1 trains), so PCIe lane count is not a deciding factor. Gen5 x8 per GPU (the same bandwidth as Gen4 x16) is enough; the lane count mainly affects model load time. I found no measured benchmark of single-GPU LoRA at x8 vs x16.
- **evidence:** Guides from glukhov and aicybr: once a model is resident, lanes mainly affect loading. Puget's older 4x Titan V test found x8 vs x16 differences minor. runaihome measured the same tok/s on TRX50 and WRX90.

**sources:**

- https://www.glukhov.org/post/2025/06/llm-performance-and-pci-lanes/
- https://aicybr.com/blog/pcie-x8-vs-x16-local-ai-workstation-gpu-guide
- https://www.pugetsystems.com/?p=9636
- https://runaihome.com/blog/threadripper-9970x-vs-9965wx-multi-gpu-ai-2026/

- **as_of:** 2025-2026
- **confidence:** medium

### 21. A US 120 V circuit caps a workstation at about a 1,600 W PSU and 1,440 W continuous draw on 15 A. Puget's own builds show the limits:


**claim:**

A US 120 V circuit caps a workstation at about a 1,600 W PSU and 1,440 W continuous draw on 15 A. Puget's own builds show the limits:
- Its largest regular 120 V PSU is 1,600 W; it has also qualified a 1,700 W 120 V unit for dual RTX 5090 with a consumer CPU.
- Its dual-RTX-5090 workstations use 2,800 W PSUs that need 200-240 V.
- Its quad RTX PRO 6000 Max-Q 5U system requires a 200-240 V circuit.
- It limits desktops to three GPUs, and says three 300 W cards run fine on a standard 1,600 W 120 V PSU.

- **evidence:** Puget blog 'Our Approach to Dual GeForce RTX 5090 Workstations' (28 Oct 2025); Puget quad-GPU 5U product page; Puget DaVinci Resolve GPU-scaling article.

**sources:**

- https://www.pugetsystems.com/blog/2025/10/28/our-approach-to-dual-geforce-rtx-5090-workstations/
- https://www.pugetsystems.com/solutions/ai/deploy/buy-571/
- https://www.pugetsystems.com/labs/articles/davinci-resolve-studio-v20-gpu-scaling-analysis/

- **as_of:** 2025-10-28 to 2026
- **confidence:** high

### 22. Measured example: four RTX 3090s on a 1,600 W PSU drew 1,717 W at the wall, which is 14.3 A at 120 V. Puget recommended a 20 A circuit for it.

- **evidence:** Puget Labs test (older hardware, but a measured wall draw).

**sources:**

- https://www.pugetsystems.com/labs/articles/Quad-GeForce-RTX-3090-in-a-desktop---Does-it-work-1935/

- **as_of:** 2020-2021
- **confidence:** high

### 23. US circuit limits under the 80% continuous-load rule: 15 A x 120 V = 1,800 W, so 1,440 W continuous; 20 A x 120 V = 2,400 W, so 1,920 W continuous; 20 A x 240 V...


**claim:**

US circuit limits under the 80% continuous-load rule: 15 A x 120 V = 1,800 W, so 1,440 W continuous; 20 A x 120 V = 2,400 W, so 1,920 W continuous; 20 A x 240 V allows 3,840 W continuous.
Estimated peak wall draw for this project:
- 2x 300 W GPUs: about 1,160 W (fits 15 A)
- 3x 300 W: about 1,490 W
- 2x 600 W: about 1,815 W, or about 1,380-1,490 W with GPUs capped at 400-450 W
- 4x 300 W with a Threadripper PRO: about 1,850 W

- **evidence:** The circuit figures are the brief's figures. The draw figures are my arithmetic with a conservative CPU at its full 350 W TDP, about 120-150 W for the rest of the platform, and a 92%-efficient PSU. Real average draw is far lower: GPU0 serves in bursts and GPU1 trains about 1-3 h a night.

**sources:**

- https://www.pugetsystems.com/labs/articles/Quad-GeForce-RTX-3090-in-a-desktop---Does-it-work-1935/
- https://www.pugetsystems.com/blog/2025/10/28/our-approach-to-dual-geforce-rtx-5090-workstations/

- **as_of:** 2026-12-04 (estimate)
- **confidence:** medium

### 24. Suitable 120 V PSUs top out at 1,600 W; ATX units of 2,000 W and up need 200-240 V for their full rating.

- **evidence:** MSI MPG Ai1600TS PCIE5: 1,600 W, ATX 3.1, two native 12V-2x6 connectors (600 W each), Cybenetics Titanium 91.07% at 115 V (Hardware Busters review). Seasonic PRIME TX-1600: reports conflict on whether the original revision has native 12V-2x6. Seasonic PRIME PX-2200: 200-240 VAC input only. Super Flower Leadex 2000W: not usable at full rating on 120 V (forum, supporting evidence only). PSU prices were not captured because the search budget ran out.

**sources:**

- https://hwbusters.com/psus/msi-mpg-ai1600ts-pcie5-atx-v3-1-psu-review/
- https://www.overclockers.com/forums/threads/seasonic-launches-the-new-prime-px-2200-power-supply.805691/
- https://pcpartpicker.com/forums/topic/277433-super-flower-leadex-2000w-80-platinum-certified-fully-modular-atx-power-supply-retailer-located

- **as_of:** 2026
- **confidence:** medium

### 25. Blower (Max-Q style) cards are the safe choice for stacking GPUs in a tower, but they are louder. Open-air / flow-through 600 W cards overheat when packed toget...

- **claim:** Blower (Max-Q style) cards are the safe choice for stacking GPUs in a tower, but they are louder. Open-air / flow-through 600 W cards overheat when packed together.
- **evidence:** VRLA Tech: the hottest of four RTX PRO 6000 Workstation Edition cards reached 89-90 C with side panels on, and VRLA chose not to ship that configuration. Aurora Infra: Max-Q cards stayed under 70 C in 4- and 8-card systems while a 600 W card hit 92 C. The Workstation Edition measured about 32.5 dBA as a single card (GamersNexus, as cited). I found no dBA measurement for the Max-Q; a user review calls it clearly noisier at full fan speed. These are vendor tests in different chassis.

**sources:**

- https://vrlatech.com/4x-rtx-pro-6000-max-q-vs-workstation-edition-thermal-test/
- https://aurorainfra.ai/blog/rtx-pro-6000-blackwell-max-q-vs-600w-benchmarks
- https://www.androidhire.com/nvidia-rtx-pro-6000-blackwell-max-q-workstation-edition
- https://x.com/Hikari_07_jp/article/2090258513473966169

- **as_of:** 2025-11 to 2026
- **confidence:** low

### 26. UPS sizing: a 1,500 VA / 1,500 W sine-wave unit on a standard 15 A plug covers a box with two 300 W GPUs. Anything bigger needs a 20 A (NEMA 5-20) or 30 A (L5-3...

- **claim:** UPS sizing: a 1,500 VA / 1,500 W sine-wave unit on a standard 15 A plug covers a box with two 300 W GPUs. Anything bigger needs a 20 A (NEMA 5-20) or 30 A (L5-30) receptacle.

**evidence:**

- CyberPower PR1500LCD: 1,500 VA/1,500 W, NEMA 5-15P, about $700.95 at several US retailers. Runtime 4.7 min at full load and 15.1 min at half load (CyberPower); some sellers list 1,050 W real output.
- APC SMT2200C: 2,200 VA/1,980 W, NEMA 5-20P, $1,189.99 (Walmart, date unclear).
- Eaton Tripp Lite SM2200RMXL2UP: 1,920 W, NEMA 5-20P, $1,532.15 at CDW.
- CyberPower PR2200LCD (1,980 W, $1,759.95 at Newegg) and APC SMX2200RMLV2U use NEMA L5-30P.
My interpolation: the PR1500LCD runs about 7 min at about 1,160 W, and about 30 min at about 500 W once training stops.


**sources:**

- https://www.cyberpowersystems.com/product/ups/smart-app-sinewave/pr1500lcd/
- https://www.avadirect.com/Smart-App-Sinewave-PR1500LCD-LCD-1500-VA-1500-W-Sine-Wave-Tower-UPS/Product/6891947
- https://www.amazon.com/APC-Smart-UPS-SmartConnect-Uninterruptible-SMT2200C/dp/B077YDWR3Y
- https://www.walmart.com/c/kp/pure-sine-wave-ups
- https://www.cdwg.com/product/tripp-lite-ups-2200va-1920w-smart-rackmount-sine-wave-lcd-avr-120v-usb-2u/2445722
- https://www.newegg.com/p/pl?d=pure+sine+wave+ups

- **as_of:** 2026 (most listing dates unclear)
- **confidence:** medium

### 27. Consumer NVMe prices in November 2026: 2 TB drives from about $280-370; Samsung 990 Pro 4 TB about $780-800 (it peaked at $1,099.99 in Oct 2026). NAND prices st...

- **claim:** Consumer NVMe prices in November 2026: 2 TB drives from about $280-370; Samsung 990 Pro 4 TB about $780-800 (it peaked at $1,099.99 in Oct 2026). NAND prices started falling in November, but retail prices lag and enterprise SSDs were still rising.

**evidence:**

- Cheapest 2 TB: $279.99 (20 Nov 2026). Average 2 TB PCIe 4.0 drive: $362 (19 Nov 2026). WD SN850X 2 TB: $369.51 at Newegg (12 Nov 2026).
- 990 Pro 4 TB: Newegg about $779.99, B&H $799.99, MemRadar current $799.99 with a high of $1,099.99 in Oct 2026.
- NAND spot prices fell about 20% in two weeks (TrendForce figures). Micron: NAND contract prices fell 8% in November, the first drop in 23 months.


**sources:**

- https://cheapestssd.com/
- https://computingforgeeks.com/ssd-prices/
- https://shopsavvy.com/pc-parts/ssds.md
- https://memradar.com/ssd/samsung-ssd-990-pro-4tb/
- https://www.newegg.com/insider/nand-prices-falling-buy-ssd-cyber-monday-or-wait
- https://www.techtimes.com/articles/332044/20261203/micron-says-dram-shortage-lasts-through-2028-nand-contract-prices-fall-8-november.htm

- **as_of:** 2026-11-12 to 2026-12-03
- **confidence:** medium

### 28. Enterprise NVMe drives with power-loss protection (PLP) cost 3-5x as much as consumer drives in late 2026.


**evidence:**

- Samsung PM9A3 1.92 TB U.2: about $1,495 (Newegg) to $1,726 new, $860 used (DatacenterDisk, 24-25 Nov 2026).
- Micron 7450 PRO 3.84 TB M.2 22110: $2,407.50 (CompSource, 8 Sep 2026) up to $4,789; SHI marks it end of life.
- Kingston DC2000B 960 GB M.2 2280 with PLP: $662.99-735.99 at CDW.
- Sabrent Rocket Enterprise U.2 1.92 TB with PLP: $454.99 (undated).


**sources:**

- https://datacenterdisk.com/black-friday/nvme-ssd-deals
- https://www.newegg.com/p/pl?d=1.92tb+nvme
- https://www.compsource.com/buy/MTFDKBG3T8TFR1BC1ZABYYR/Micron-4165
- https://www.shi.com/product/50064153/MICRON-7450-PRO-3.84TB-NVME-PCIE-4.0-M.2-22110-INTERNAL-SSD
- https://www.cdw.com/product/kingston-960gb-dc2000b-pcie-4.0-m.2-2280-enterprise-ssd/8012699
- https://sabrent.com/products/sb-p4u2-1920

- **as_of:** 2026-09 to 2026-11-25
- **confidence:** medium

### 29. Proxmox community view (forum, supporting evidence only): ZFS with sync-heavy VM and database writes wears out consumer SSDs faster, so PLP enterprise drives ar...

- **claim:** Proxmox community view (forum, supporting evidence only): ZFS with sync-heavy VM and database writes wears out consumer SSDs faster, so PLP enterprise drives are preferred. Many home labs nevertheless run consumer mirrors fine while watching wear.
- **evidence:** Several Proxmox forum threads. I did not confirm an official wiki requirement.

**sources:**

- https://forum.proxmox.com/threads/proxmox-and-ssds.153914/
- https://forum.proxmox.com/threads/nvm-ssd-extreme-high-wearout.143823/
- https://forum.proxmox.com/threads/nvme-wearout-slowly-going-up.139350/

- **as_of:** 2024-2026
- **confidence:** low

### 30. The largest platform risk is GPU passthrough on Blackwell. RTX 5090 and RTX PRO 6000 cards can fail the PCIe function-level reset (FLR) after a VM shutdown ('no...


**claim:**

The largest platform risk is GPU passthrough on Blackwell. RTX 5090 and RTX PRO 6000 cards can fail the PCIe function-level reset (FLR) after a VM shutdown ('not ready 65535ms after FLR; giving up'). That soft-locks the whole Proxmox host until it is rebooted.
- NVIDIA acknowledged the problem in 2025.
- Workarounds (vfio-pci disable_idle_d3=1, a udev rule setting d3cold_allowed=0, specific kernels) helped some cards, reportedly the 600 W versions, but not all 300 W Max-Q users.
- A linux-pci patch, 'PCI: Avoid FLR for NVIDIA 5090 GPU', was posted in April 2026; whether it was merged is unconfirmed.

- **evidence:** TechPowerUp and Tom's Hardware coverage, and the CloudRift bounty page, which now says 'resolved' without details. Proxmox forum thread 168424 and an NVIDIA developer-forum thread (forum evidence). The linux-pci posting from April 2026.

**sources:**

- https://www.techpowerup.com/340754/nvidia-geforce-rtx-5090-and-rtx-6000-pro-plagued-by-the-virtualization-reset-bug
- https://www.cloudrift.ai/blog/bug-bounty-nvidia-reset-bug
- https://forum.proxmox.com/threads/passthrough-rtx-6000-5090-cpu-soft-bug-lockup-d3cold-to-d0-after-guest-shutdown.168424/page-3
- https://forums.developer.nvidia.com/t/proxmox-gpu-passthrough-crashes-host-rtx-pro-6000-and-rtx-5090/339038
- https://ratatoskr.run/linux-pci/2026/04/3515801/t

- **as_of:** 2025-08 to 2026-04
- **confidence:** medium

### 31. Late-2026 Proxmox VE 9 kernels (7.0.x) brought two passthrough regressions reported on the Proxmox forum:


**claim:**

Late-2026 Proxmox VE 9 kernels (7.0.x) brought two passthrough regressions reported on the Proxmox forum:
- Blackwell passthrough hangs on 7.0.6-2-pve (RTX 5070 Ti), with 6.17.13-13-pve named as the workaround.
- An AMD IOMMU bug on 7.0.14-30-pve, seen after a BIOS update: IVMD exclusion ranges become direct mappings, so VFIO refuses the device ('Firmware has requested this device have a 1:1 IOMMU mapping'). An AMD patch series dated 17 Nov was still in review.

- **evidence:** Proxmox forum posts (supporting evidence only) and a Red Hat bug showing the same AMD behaviour on a laptop.

**sources:**

- https://forum.proxmox.com/posts/856950/
- https://forum.proxmox.com/threads/kernel-bug-amd-ivmd-exclusion-ranges-incorrectly-mapped-as-iommu_resv_direct-breaking-vfio-passthrough-7-0-14-30-pve.187719/
- https://bugzilla.redhat.com/show_bug.cgi?id=2559096

- **as_of:** 2026-11
- **confidence:** low

### 32. Puget Systems sells Threadripper PRO towers and a convertible 5U with up to four RTX PRO 6000 Max-Q cards. Its published prices are hard to match to configurati...

- **claim:** Puget Systems sells Threadripper PRO towers and a convertible 5U with up to four RTX PRO 6000 Max-Q cards. Its published prices are hard to match to configurations and look stale against current GPU prices.

**evidence:**

- Generative-AI page: 5U multi-GPU with TR PRO 9965WX and up to 4x RTX PRO 6000 Max-Q, price as configured $31,592.98, starting at $28,701.72.
- AI deployment page: a TR PRO 9975WX tower with 2x Max-Q and a 4-GPU variant at $48,952.61 and $59,894.08 (which price goes with which configuration is unclear).
- Four Max-Qs alone cost about $64,000 at December 2026 retail, so these prices cannot all include four current-price cards.
- The quad 5U needs 200-240 V. Page ages ranged from about 13 to 169 days.


**sources:**

- https://www.pugetsystems.com/solutions/photo-editing-workstations/generative-ai/
- https://www.pugetsystems.com/solutions/ai/deploy/
- https://www.pugetsystems.com/solutions/ai/deploy/buy-571/

- **as_of:** 2026-06 to 2026-11
- **confidence:** low

### 33. Bizon lists Threadripper / Threadripper PRO AI workstations from:


**claim:**

Bizon lists Threadripper / Threadripper PRO AI workstations from:
- $9,076: X5500 G2, air-cooled, up to 4x RTX PRO 6000
- $16,817: ZX4000, water-cooled, 2 GPUs
- $20,748: ZX5500, water-cooled, 4-7 GPUs; the page showed a ship date of 5-9 Dec 2026

- **evidence:** Bizon product pages via search extracts. An aggregator shows slightly lower figures ($15,860 and $19,938). These are base configurations.

**sources:**

- https://bizon-tech.com/bizon-x5500.html
- https://bizon-tech.com/bizon-zx4000.html
- https://bizon-tech.com/bizon-zx5500.html

- **as_of:** 2026-12 (ZX5500 ship-date text)
- **confidence:** medium

### 34. Exxact's quad-GPU Valence workstation (Threadripper PRO 9000/7000, model VWS-135223847) configurator shows tiers of $15,362.60 (Essential), $24,657.60 (Professi...

- **claim:** Exxact's quad-GPU Valence workstation (Threadripper PRO 9000/7000, model VWS-135223847) configurator shows tiers of $15,362.60 (Essential), $24,657.60 (Professional) and $44,544.50 (Premium). The RTX PRO 6000 Max-Q is a +$14,080 line item; it is unclear whether that is per card.
- **evidence:** Exxact configurator via search extract. A reseller (Exeton) shows conflicting figures.

**sources:**

- https://configurator.exxactcorp.com/configure/VWS-135223847

- **as_of:** 2026 (undated)
- **confidence:** low

### 35. BOXX prices:


**claim:**

BOXX prices:
- APEXX T4 PRO (Threadripper PRO 9000, up to 4 GPUs): from $20,888.
- APEXX T4 PRO-X: from $26,357 with a 24-core CPU and an RTX PRO 2000; takes 2x RTX PRO 6000 Workstation Edition or 4x Max-Q.
- APEXX W4 (Xeon 600, up to 4 GPUs): from $25,887.
- CDW lists a T4 Pro with a 9965WX, 128 GB and 1 TB at $60,031.99.

- **evidence:** BOXX product pages and the CDW listing, via search extracts.

**sources:**

- https://boxx.com/systems/workstations/t-pro-class/apexx-t4p
- https://boxx.com/systems/workstations/t-pro-class/apexx-t4pro-x
- https://boxx.com/systems/workstations/w-class/apexx-w4
- https://www.cdw.com/product/boxx-apexx-t4-pro-tower-ryzen-threadripper-pro-9965wx-4.2-ghz-128-gb/9150650

- **as_of:** 2026
- **confidence:** medium

### 36. The HP Z8 Fury G6i (one Xeon 600 CPU; up to four RTX PRO 6000 Max-Q cards or one 600 W card) launched in 2026.


**claim:**

The HP Z8 Fury G6i (one Xeon 600 CPU; up to four RTX PRO 6000 Max-Q cards or one 600 W card) launched in 2026.
- Starting price: $4,500 (HP Imagine 2026 report) or $7,900 base; $74,878 as reviewed (StorageReview).
- HP's store prices an RTX PRO 6000 Max-Q option at $12,945, below NVIDIA's $16,000 card price.
- CDW lists a 658X configuration at $13,539.

- **evidence:** StorageReview review, TechFinitive, VideoCardz, the HP store and CDW. Sources conflict on the base price.

**sources:**

- https://www.storagereview.com/review/hp-z8-fury-g6i-review-one-xeon-up-to-four-blackwell-gpus
- https://www.techfinitive.com/hp-z8-fury-g6i-takes-centre-stage-at-hp-imagine-2026/
- https://videocardz.com/newz/hp-unveils-z8-fury-g6i-workstation-with-quad-rtx-pro-6000-blackwell-gpus-offering-384gb-vram
- https://www.hp.com/us-en/shop/pdp/hp-z8-fury-g6i-workstation-desktop-pc-customizable-b52wlav-mb
- https://www.cdw.com/product/hp-z8-fury-g6i-workstation-1-x-intel-xeon-658x-vpro-technology-32-gb/9162463

- **as_of:** 2026
- **confidence:** medium

### 37. Dell's multi-GPU tower line is in transition:


**claim:**

Dell's multi-GPU tower line is in transition:
- The Precision 7960 (Xeon W, 4 GPUs) showed as sold out.
- The new Dell Pro Precision 9 towers (e.g. T6 model PW9T6260 on W890, announced 25 Mar 2026) had no confirmed GPU count.
- The single-GPU Dell Pro Max Tower T2 (Intel Core Ultra) with an RTX PRO 6000 Workstation Edition was configurable for less than the card's retail price: a $15,550 GPU option, $16,780 after a coupon (TechRadar), and $13,395.42 for one buyer's 29 Oct 2026 order after a 10% promotion and tax.

- **evidence:** Dell product pages and newsroom, Wccftech and TechRadar.

**sources:**

- https://www.dell.com/en-us/shop/desktop-computers/spd/dellpromaxtowert2fct2250
- https://wccftech.com/dell-pro-max-tower-t2-rtx-pro-6000-configuration-price/
- https://www.techradar.com/pro/bizarre-dell-pro-max-tower-t2-workstation-pricing-quirk-makes-it-cheaper-than-the-nvidia-blackwell-gpu-inside-it
- https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2026~03~dell-reimagines-commercial-pcs-with-new-sleek-and-powerful-designs.htm
- https://www.dell.com/en-us/shop/workstations/7960-tower/spd/precision-t7960-workstation/xctopt7960us_vp

- **as_of:** 2026-10-29 to 2026-11
- **confidence:** medium

### 38. Lenovo ThinkStation P8 (Threadripper PRO 9000) configurations with one RTX PRO 6000 list at high reseller MSRPs: $18,848.93 (9945WX, 32 GB), $39,462.66 (9955WX,...

- **claim:** Lenovo ThinkStation P8 (Threadripper PRO 9000) configurations with one RTX PRO 6000 list at high reseller MSRPs: $18,848.93 (9945WX, 32 GB), $39,462.66 (9955WX, 256 GB), $45,251+ (9995WX). I found no multi-GPU or ThinkStation PX prices.
- **evidence:** monitors.com reseller listings (undated); real selling prices are shown only after adding to cart.

**sources:**

- https://www.monitors.com/products/lenovo-p8-9945wx-32gb-nvidia-rtx-pro-6000-blackwell
- https://www.monitors.com/products/lenovo-p8-9955wx-256gb-nvidia-rtx-pro-6000-blackwell

- **as_of:** 2026 (undated)
- **confidence:** low

### 39. Supermicro options:


**claim:**

Supermicro options:
- SYS-551A-T SuperWorkstation (W790 Xeon W, full tower, up to four double-width GPUs, six PCIe 5.0 x16 slots): from $4,705.75-7,063.68 on Supermicro's store.
- SYS-751GE-TNRT, liquid-cooled 'ultra-quiet' tower/5U (dual Xeon Scalable, 4 GPUs): from $28,558.33.

- **evidence:** Supermicro store and reseller listings (undated).

**sources:**

- https://store.supermicro.com/us_en/supermicro-superworkstation-full-tower-sys-551a-t.html
- https://superworkstations.com/products/supermicro-superworkstation-sys-551a-t/
- https://store.supermicro.com/us_en/liquid-cooled-tower-5u-rackmount-ai-gpu-workstation-sys-751ge-tnrt.html

- **as_of:** 2026 (undated)
- **confidence:** low

### 40. Lambda's Vector workstation line was reported discontinued, but only by an eBay resale listing; I could not confirm it.

- **evidence:** Single eBay reseller listing. No Lambda statement was found.

**sources:**

- https://www.ebay.com/itm/206691103606

- **as_of:** 2026
- **confidence:** low

### 41. NVIDIA's own desktops are not a better fit for this plan:


**claim:**

NVIDIA's own desktops are not a better fit for this plan:
- DGX Spark (GB10, ARM, 128 GB unified memory): $3,999, then $4,699 from 23 Feb 2026, then about $6,000-6,950 in Oct 2026. It is ARM with no Proxmox and no GPU passthrough, and its memory bandwidth is low.
- DGX Station GB300: about $85,000-99,999 from partners and $160,195 at Dell (8 Nov 2026).

- **evidence:** NVIDIA developer-forum price notice, Tom's Hardware, heise, a Medium review, and DGX Station price roundups.

**sources:**

- https://forums.developer.nvidia.com/t/2-23-2026-price-change-announcement/361713
- https://www.tomshardware.com/desktops/mini-pcs/nvidia-dgx-spark-gets-18-percent-price-increase-as-memory-shortages-bite-founders-edition-now-usd4-699-up-from-usd3-999
- https://www.heise.de/en/news/Nvidia-s-DGX-Spark-becomes-more-expensive-despite-halved-RAM-11475128.html
- https://medium.com/@ayeshha2398/nvidia-dgx-spark-review-2026-3-999-became-6-950-is-it-still-worth-it-b7d2c0f3ba43
- https://www.betterclaw.io/blog/dgx-station-alternative
- https://voltgridnews.com/story/nvidia-dgx-station-review-748-gb-1-6-kw-and-a-160-195-dell-list-price

- **as_of:** 2026-02 to 2026-11
- **confidence:** medium

### 42. GPUs dominate any budget in late 2026, which argues for buying the platform for 2-3 GPUs and adding cards over time.


**claim:**

GPUs dominate any budget in late 2026, which argues for buying the platform for 2-3 GPUs and adding cards over time.
- RTX PRO 6000 Blackwell 96 GB: $16,000 on NVIDIA's US marketplace since Aug 2026 (up from $13,250 in June); $16,399-19,999 at retail in Dec 2026.
- RTX PRO 5000 48 GB (300 W, 2-slot): from $7,875.
- RTX PRO 4500 32 GB (200 W, 2-slot): about $4,199.
- RTX 5090 32 GB: about $6,400-9,400 street.
- System makers' GPU line items were lower: HP $12,945 Max-Q option, Exxact +$14,080, Dell $15,550.

- **evidence:** gHacks (14 Aug 2026), TechSpot, Thunder Compute's December 2026 pricing page, the gpuprix tracker (3-month median $8,268), Newegg listings, GPU Poet, Notebookcheck. The GPU lens covers these in depth.

**sources:**

- https://www.ghacks.net/2026/08/14/nvidia-raises-rtx-pro-6000-blackwell-price-to-16000-more-than-double-its-launch-price/
- https://www.techspot.com/news/113460-nvidia-raises-rtx-pro-6000-blackwell-price-staggering.html
- https://www.thundercompute.com/blog/nvidia-rtx-pro-6000-pricing
- https://gpuprix.com/us/gpus/rtx-pro-5000-blackwell
- https://www.newegg.com/p/pl?d=rtx+pro+blackwell
- https://gpupoet.com/gpu/learn/price/december-2026/nvidia-geforce-rtx-5090
- https://www.notebookcheck.net/RTX-5090-prices-finally-drop-but-other-GPUs-climb-another-7-worldwide.1462929.0.html

- **as_of:** 2026-08 to 2026-12
- **confidence:** medium

### 43. Running cost and heat are manageable for a 2-GPU box. At EIA's forecast 2026 US average of 18.2 cents/kWh, an average draw of 300 / 500 / 700 W costs about $480...

- **claim:** Running cost and heat are manageable for a 2-GPU box. At EIA's forecast 2026 US average of 18.2 cents/kWh, an average draw of 300 / 500 / 700 W costs about $480 / $800 / $1,120 a year. A peak of about 1,160 W gives off about 4,000 BTU/h, like a small space heater, mostly during the nightly training window.
- **evidence:** EIA Short-Term Energy Outlook table (2025 17.2, 2026 18.2, 2027 18.7 cents/kWh; edition not identified). 1 W = 3.412 BTU/h; my arithmetic. I found no measured idle-power figure for Threadripper 9000 platforms.

**sources:**

- https://www.eia.gov/outlooks/steo/tables/pdf/7ctab.pdf

- **as_of:** 2026
- **confidence:** medium


## options

### 1. DIY A (recommended value): Threadripper 9960X/9970X on TRX50, two-GPU quiet tower


**what_it_is:**

- CPU: Threadripper 9960X (24 cores) or 9970X (32 cores).
- Board: Gigabyte TRX50 AI TOP (4 double-spaced PCIe 5.0 x16 slots).
- RAM: 4x32 GB DDR5 RDIMM = 128 GB, with 4 slots free.
- PSU: 1,600 W ATX 3.1 with two native 12V-2x6 connectors (e.g. MSI MPG Ai1600TS).
- Cooling and case: sTR5 tower air cooler (e.g. Noctua NH-U14S TR5-SP6); E-ATX full tower with 8+ expansion slots and front intake fans.
- Storage: 2x 2 TB NVMe ZFS mirror (or 2x 4 TB).
- UPS: 1,500 VA or 2,200 VA sine-wave.
- GPUs bought separately: two dual-slot 200-300 W blower cards stay within a 15 A circuit.


**price_usd:**

About $8,400-10,600 before GPUs, all new:
- 9960X $1,389-1,539 (B&H, Cyber Week 2026) or 9970X $1,875-2,404 (Jul-Sep 2026)
- board $896-1,000 (Nov 2026); RAM $4,048-5,116 (Nov 2026); NVMe mirror $560-740 (Nov 2026); UPS $701-1,190 (2026, undated)
- unverified estimates: PSU about $450-550, cooler about $150, case about $200-300
Used RDIMM could cut RAM to about $1,800-2,100.
Example totals with GPUs: 2x RTX PRO 4500 32 GB (about $8,400) gives about $16.8-19k; 2x RTX PRO 5000 48 GB (about $15,750) about $24-26.5k; 1x RTX PRO 6000 96 GB (about $16,400) about $24.8-27k.


**pros:**

- Cheapest platform found that physically takes four dual-slot cards at Gen5 x16.
- ECC RDIMM up to 1 TB; 80 Gen5 lanes with a Threadripper 9000 CPU.
- The CPU is as fast as or faster than PRO parts at the same price, and GPU inference speed matches WRX90.
- Two 300 W GPUs stay within a 15 A circuit.
- A tower with large slow fans is quieter than any rack server.


**cons:**

- I found no BMC on this board (verify).
- Only 4 memory channels, which does not matter for GPU work.
- IOMMU grouping under Proxmox is not verified.
- Four GPUs would exceed 120 V power limits anyway.
- RAM is about 45% of the platform cost.

- **fit_for_project:** Best fit. It matches the plan's two-GPU end state (GPU0 serves, GPU1 trains, so no sleep downtime) and leaves a slot for a third small GPU for speech or vision. 128 GB covers the brain VM's growth, and the money saved against WRX90 buys GPU memory instead.

### 2. DIY B: Threadripper PRO 9965WX/9975WX on WRX90 (ASUS Pro WS WRX90E-SAGE SE), four-GPU-ready with BMC


**what_it_is:**

- CPU: TR PRO 9965WX (24 cores) or 9975WX (32 cores).
- Board: ASUS Pro WS WRX90E-SAGE SE (EEB, 7x Gen5 x16 with x16 at slots 1/3/5/7, AST2600 BMC).
- RAM: 4x32 GB RDIMM (half the channels, room to grow) or 8x16 GB.
- PSU: 1,600 W for two GPUs; a 2,000-2,200 W unit on a 240 V circuit for four.
- Case: EEB full tower or 5U chassis.


**price_usd:**

About $10,300-16,500 before GPUs, new:
- CPU $2,899 (9965WX launch MSRP; current street price not found) or $3,924-4,349 (9975WX, Newegg/CDW)
- board $1,220-1,498 (Oct-Nov 2026; about $780 open-box, about $949 refurbished)
- RAM $4,048-7,160
- the rest as DIY A, plus unverified estimates for a 240 V PSU (about $600-700) and an EEB case (about $250-350)


**pros:**

- Four GPUs at full x16, with 128 Gen5 lanes.
- 8 RDIMM channels, up to 2 TB.
- BMC for headless management and remote power-cycling of a hung host.
- Most common AI-workstation board, so the most community passthrough experience.


**cons:**

- $2,000-6,000 more than DIY A for no GPU speed gain in this workload.
- EEB needs a big case.
- Four GPUs need 240 V (or 20 A with power caps) and a matching UPS.
- Heavier and hotter.

- **fit_for_project:** Choose it if you are sure you will run 3-4 big GPUs, want a BMC, or want 256 GB+ of RAM headroom for 27B bf16 work and extra VMs.

### 3. DIY C: Intel Xeon 600 (658X/676X) on ASUS Pro WS W890E-SAGE SE or W890-SAGE


**what_it_is:**

- CPU: Xeon 658X (24 cores, 8 channels, 128 Gen5 lanes) or 676X (32 cores).
- Board: ASUS Pro WS W890E-SAGE SE (EEB, 7x Gen5 x16, 8 DIMMs) or W890-SAGE (CEB, 4x Gen5 x16).
- RDIMM as in DIY B; a 1,600 W PSU for two GPUs.


**price_usd:**

About $8,800-14,400 before GPUs:
- CPU $1,699 (658X) or $2,499 (676X), launch MSRPs from Feb-Mar 2026; Intel's pages later showed higher prices for some models
- board $999.99-1,049.99 (W890-SAGE) or $1,258.99 (W890E-SAGE SE) at ASUS US/B&H, 2026
- RAM $4,048-7,160 (Nov 2026)
- PSU, cooler and case about $800-1,200 (estimate; LGA4710 coolers not checked)


**pros:**

- WRX90-class I/O at prices close to TRX50 CPUs.
- 8 memory channels on 18-core-and-up parts.
- AMX instructions help Intel-optimised CPU inference.


**cons:**

- New 2026 platform with essentially one retail board maker.
- No Proxmox passthrough reports found either way.
- Threadripper is faster overall on Linux (Phoronix).
- Top models draw up to about 420 W at maximum turbo.
- BMC on the W890E-SAGE SE not verified.

- **fit_for_project:** A good alternative if Intel is preferred or AMD prices or stock move. Check IOMMU behaviour under Proxmox VE 9 and BMC presence before buying.

### 4. DIY D: EPYC 9005 single socket (9355P) on ASRock Rack GENOAD8X-2T/BCM


**what_it_is:**

- Board: server board with BMC, 7x Gen5 x16 plus one x8, EEB.
- CPU: EPYC 9355P (32 cores) or a 16-24-core part.
- RAM: RDIMM.
- Housing: tower with an SP5 air cooler, or a 4U rack chassis.


**price_usd:**

About $9,500-15,600 before GPUs:
- CPU $2,264-3,495 (Newegg/PassMark, to Oct 2026)
- board $1,139-1,434 new or about $889 used (undated; end of life at SHI)
- RAM $4,048-7,160
- PSU, cooler and case about $800-1,200 (estimate)


**pros:**

- Cheapest per core.
- 12-channel, 128-lane CPU.
- Real server BMC/IPMI and server-grade validation.


**cons:**

- The board is end of life at one reseller.
- Server boards expect server airflow, so expect more noise.
- EEB size; fewer guides for home builders; only 8 DIMM slots on this board.

- **fit_for_project:** Suits a rack or a basement, less so a quiet room. Not needed for two GPUs.

### 5. DIY E (budget, exactly two GPUs): Ryzen 9 9950X on ASUS ProArt X870E-Creator


**what_it_is:**

- CPU: 16-core AM5 processor.
- Board: ASUS ProArt X870E-Creator, x8/x8 Gen5 for two GPUs (leave M.2_2 empty).
- RAM: 128 GB (2x64 GB) DDR5 UDIMM, ECC UDIMM if available and validated.
- PSU: 1,200-1,600 W.
- Case: mid or full tower.


**price_usd:**

About $5,900-6,600 before GPUs:
- RAM about $3,145 (128 GB kit, Nov 2026); NVMe $560-740 (Nov 2026); UPS about $701
- not verified in this research: CPU (about $500-600), board (about $450-500), PSU, cooler and case


**pros:**

- Lowest cost and probably the lowest idle power.
- Smallest box.
- x8 Gen5 per GPU is enough for this plan.
- Cheaper unbuffered RAM.


**cons:**

- Hard ceiling of two GPUs and 256 GB.
- Consumer board for 24/7 duty.
- ECC support depends on board and BIOS (sources conflict).
- No BMC; fewer CPU lanes for NVMe.
- 16 cores is enough but tight for 3 VMs plus experiments.

- **fit_for_project:** Credible if the plan will never go beyond two GPUs. Otherwise DIY A is the better long-term base for a few thousand dollars more.

### 6. Prebuilt: Bizon X5500 G2 (air) / ZX4000 (water, 2 GPUs) / ZX5500 (water, 4-7 GPUs)

- **what_it_is:** Threadripper / Threadripper PRO AI workstations, ready for Linux. The water-cooled models aim at lower noise under sustained load.
- **price_usd:** From $9,076 (X5500 G2), $16,817 (ZX4000) and $20,748 (ZX5500), from vendor pages around Dec 2026 (the ZX5500 page showed ship dates of 5-9 Dec 2026). These are base configurations; GPUs and RAM cost extra.

**pros:**

- Closest prebuilt to DIY cost.
- Integrated and burned in.
- Water cooling for quieter multi-GPU running.
- Quick shipping.


**cons:**

- Custom water loops add maintenance and leak risk for 24/7 use.
- Base prices exclude the expensive parts.
- Proxmox passthrough is not a supported configuration.
- Warranty terms not verified.

- **fit_for_project:** Good if you want someone else to integrate and test. Specify 128 GB (not a 2x-VRAM default), blower cards or a 2-GPU water loop, and a PSU within 120 V limits.

### 7. Prebuilt: Puget Systems Threadripper PRO tower or convertible 5U with four RTX PRO 6000 Max-Q

- **what_it_is:** Puget-built TR PRO 9965WX/9975WX systems with 1-4 GPUs. The quad-GPU 5U needs a 200-240 V circuit.
- **price_usd:** Published prices: 5U quad Max-Q from $28,701.72 ($31,592.98 as configured); TR PRO 9975WX 2-GPU and 4-GPU deployment configurations at $48,952.61 and $59,894.08. Page ages run about Jun-Nov 2026; which price goes with which configuration is unclear, and they look stale against $16k GPUs. Get a quote.

**pros:**

- Strong engineering and published testing on power and thermals.
- Candid about 120 V limits.
- Good support reputation (not verified here).


**cons:**

- Expensive.
- Four GPUs need 240 V.
- Default RAM sizing follows 2x VRAM.
- Proxmox passthrough not supported.

- **fit_for_project:** Good for a 2-GPU tower if you prefer a vendor build. Ask for 128 GB and Linux.

### 8. Prebuilt: BOXX APEXX T4 PRO / T4 PRO-X (Threadripper PRO 9000) or APEXX W4 (Xeon 600)

- **what_it_is:** Multi-GPU workstations (up to 4 GPUs) from a long-standing US workstation builder.
- **price_usd:** From $20,888 (T4 PRO), $26,357 (T4 PRO-X with a 24-core CPU and RTX PRO 2000) and $25,887 (W4). CDW lists a T4 Pro with 9965WX, 128 GB and 1 TB at $60,031.99 (2026, undated).

**pros:**

- Fully integrated with US support.
- The T4 PRO-X is validated for 4x Max-Q or 2x 600 W cards.


**cons:**

- Base prices are about $10,000+ above a DIY platform before any large GPU.
- Quote needed for real configurations.

- **fit_for_project:** Only if vendor support is worth roughly $10k+ to you.

### 9. Prebuilt: Exxact Valence quad-GPU (VWS-135223847)

- **what_it_is:** Threadripper PRO 9000/7000 workstation configurable with up to 4x RTX PRO 6000 Max-Q.
- **price_usd:** Configurator tiers: $15,362.60, $24,657.60 and $44,544.50; RTX PRO 6000 Max-Q +$14,080 (unclear whether per card). 2026, undated.

**pros:**

- Its GPU line item ($14,080) is below the late-2026 retail price of $16,000-20,000.
- Linux-focused integrator.


**cons:**

- Pricing on the configurator is ambiguous.
- A quote is needed.

- **fit_for_project:** Worth a quote if buying 1-2 RTX PRO 6000s, because of the bundled GPU price.

### 10. Prebuilt: HP Z8 Fury G6i (Xeon 600, up to 4x RTX PRO 6000 Max-Q)

- **what_it_is:** HP's 2026 flagship tower workstation on Xeon 600.
- **price_usd:** From $4,500-7,900 base; $74,878 as reviewed (StorageReview). HP store RTX PRO 6000 Max-Q option $12,945; CDW 658X configuration $13,539 (2026).

**pros:**

- OEM GPU price well below retail.
- Multi-year OEM warranty is typical (not verified).
- Engineered for four blower cards.


**cons:**

- OEM BIOS may limit IOMMU/ACS tuning.
- Proprietary parts.
- Windows-first support.
- Proxmox not supported.

- **fit_for_project:** Possibly the cheapest route to several RTX PRO 6000s if HP's per-card pricing holds. Check Linux/Proxmox passthrough during the return window.

### 11. Prebuilt: Lenovo ThinkStation P8 (Threadripper PRO 9000)

- **what_it_is:** Lenovo Threadripper PRO tower.
- **price_usd:** Reseller MSRPs: $18,848.93 (9945WX, 32 GB, 1x RTX PRO 6000) and $39,462.66 (9955WX, 256 GB); sale prices are hidden until added to cart (2026, undated).
- **pros:** OEM support and warranty.
- **cons:** Very high list prices for its RAM; no multi-GPU or ThinkStation PX data found.
- **fit_for_project:** Weak value unless your workplace has Lenovo pricing.

### 12. Prebuilt/barebone: Supermicro SYS-551A-T (W790) or SYS-751GE-TNRT (liquid-cooled)


**what_it_is:**

- SYS-551A-T: full tower, single Xeon W, up to four double-width GPUs, six PCIe 5.0 x16 slots.
- SYS-751GE-TNRT: dual Xeon Scalable, liquid-cooled 'ultra-quiet' tower/5U with 4 GPUs.

- **price_usd:** SYS-551A-T from $4,705.75-7,063.68; SYS-751GE-TNRT from $28,558.33 (Supermicro store, undated 2026).

**pros:**

- Server-grade validation and a BMC.
- The 551A-T is cheap for a four-GPU chassis.


**cons:**

- 551A-T uses the previous-generation W790 Xeon W.
- The 751GE is expensive, older-generation and dual-socket.

- **fit_for_project:** The 551A-T is a reasonable DIY-adjacent base if you like Supermicro. Check its PSU's 120 V rating.

### 13. Single-GPU prebuilt: Dell Pro Max Tower T2 with RTX PRO 6000 Workstation Edition

- **what_it_is:** Intel Core Ultra tower with one 600 W 96 GB card.
- **price_usd:** RTX PRO 6000 option $15,550 on Dell's page; whole system $16,780 after a coupon (TechRadar) or $13,395.42 after a 10% promotion and tax (order of 29 Oct 2026).
- **pros:** The whole system cost less than the card at retail; 96 GB runs every model size in the plan.

**cons:**

- One GPU only, so sleep downtime remains.
- Consumer-class platform.
- Dell will not support Proxmox.
- Coupon-dependent pricing.

- **fit_for_project:** A tactic, not the server: the cheapest way to obtain an RTX PRO 6000 (OEM card) for a DIY build, or a one-GPU stopgap.

### 14. Alternative platforms: NVIDIA DGX Spark (GB10, ARM) or DGX Station GB300

- **what_it_is:** NVIDIA's CUDA desktops: Spark has 128 GB of unified memory; Station has about 748-784 GB of coherent memory.
- **price_usd:** Spark $3,999, then $4,699 (23 Feb 2026), then about $6,000-6,950 (Oct 2026). Station about $85,000-99,999 from partners, $160,195 at Dell (8 Nov 2026).

**pros:**

- CUDA and Unsloth work.
- Spark is small, quiet and low power, with large capacity for 27B bf16 LoRA.


**cons:**

Spark:
- ARM; no Proxmox, no GPU passthrough.
- The governor and sandbox would need a separate x86 box.
- Low memory bandwidth means slow serving.
- No path to two independent GPUs.
Station: far over budget.

- **fit_for_project:** Not better. It would replace the three-VM Proxmox design with bare metal plus a second box and still serve slowly.

### 15. UPS: CyberPower PR1500LCD (15 A plug) or APC SMT2200C / Tripp Lite SM2200RMXL2UP (20 A plug)

- **what_it_is:** Line-interactive pure-sine UPSes with USB for NUT.

**price_usd:**

- PR1500LCD about $700.95 (several US retailers, 2026, undated).
- SMT2200C $1,189.99 (Walmart, undated).
- SM2200RMXL2UP $1,532.15 (CDW, undated).
- L5-30 units such as the CyberPower PR2200LCD: $1,759.95 (Newegg).


**pros:**

- The PR1500LCD plugs into any outlet and covers a box with two 300 W GPUs under the plan's 2-minute stop rule.
- 2,200 VA units cover 3 GPUs, or two 600 W cards capped at about 450 W.


**cons:**

- The PR1500LCD has no margin for 600 W cards or 3-4 GPUs, and some sellers list 1,050 W real output.
- 5-20P units need a 20 A receptacle; L5-30 units need a 30 A circuit.
- Lead-acid batteries need replacing every few years (general knowledge).

- **fit_for_project:** Pick by build. DIY A with two 300 W cards: 1,500 VA. Anything above about 1,300 W peak: 2,200 VA on a 20 A circuit.

### 16. Storage: consumer NVMe ZFS mirror vs enterprise mirror with power-loss protection (PLP)

- **what_it_is:** Proxmox host and VM disks on a two-drive ZFS mirror.

**price_usd:**

Consumer: 2x 2 TB $560-740 (Nov 2026) or 2x Samsung 990 Pro 4 TB about $1,560-1,600 (Nov 2026).
PLP:
- 2x Kingston DC2000B 960 GB about $1,326-1,472 (CDW).
- 2x Samsung PM9A3 1.92 TB U.2 about $2,990-3,450 new or about $1,720 used (Nov 2026); U.2 needs an MCIO, SlimSAS or adapter connection.

- **pros:** Consumer: 3-5x cheaper per TB and fast. PLP: safer sync writes for Postgres and ZFS, and higher endurance.
- **cons:** Consumer: lower endurance and no PLP (the UPS mitigates this). PLP: very expensive in 2026, and M.2 22110 / U.2 drives need slot or adapter support.
- **fit_for_project:** A reasonable split: a consumer 4 TB mirror for the host, VMs and models, with wear monitoring and the UPS. Add a PLP pair only for Postgres and pgBackRest if the budget allows. PBS stays on a separate disk or NAS.


## implications_for_plan

- Rewrite /home/user/selflearning/docs/PLAN.md section 1 and the Decisions-table 'Hardware' row from 'spare PC' to 'dedicated AI server'. Default build: DIY A (TRX50, 24-32 cores, 128 GB ECC RDIMM, 1,600 W ATX 3.1 PSU, 2-4 TB NVMe ZFS mirror, sine-wave UPS), bought for two GPUs from day one. If the budget covers two cards, M10 (two GPUs) stops being optional. That removes sleep downtime from section 6 and the 'one GPU means sleep is downtime' limit in section 15.
- Section 2 VM sizing for the new box (estimates until capacity.yaml):
  - brain: 64-96 GB pinned (up from 44 GB) and 16-24 vCPU
  - governor: 8 GB, 4 vCPU
  - sandbox: 4-8 GB
  - host plus ZFS cache: 8-16 GB; raise zfs_arc_max from 3 GiB
  The optional Home Assistant VM no longer forces a 42 GB brain. Do not follow vendors' '2x VRAM' RAM default.
- Treat power as a design input. Record circuit rating and voltage in the tier file next to psu_watts.
  - Two 300 W blower cards plus a Threadripper fit a dedicated 15-20 A 120 V circuit.
  - Two 600 W cards, or 3-4 GPUs, need a 20 A circuit with nvidia-smi power caps, or a 240 V circuit and a PSU above 1,600 W.
  - gpu-steward should also lower GPU power limits when NUT reports the UPS is on battery.
- UPS: the plan's rule (stop training after 2 minutes on battery, shut down at 30%) works with a 1,500 VA / 1,500 W sine-wave unit for a box with two 300 W GPUs. My interpolation gives about 7 min at peak and about 30 min after training stops. Larger builds need a 2,200 VA unit on a NEMA 5-20 (20 A) outlet, or an L5-30 / 240 V unit. Prefer USB HID models (NUT usbhid-ups) with switchable outlets or a network card for remote power-cycling.
- Passthrough risk in M0 and infra:
  - Keep 'passthrough survives 5 VM reboots' as a hard gate, and run it within the seller's return window.
  - For Blackwell cards, ship vfio-pci 'disable_idle_d3=1' and a d3cold_allowed=0 udev rule in the Proxmox kit.
  - Pin a known-good kernel (proxmox-boot-tool kernel pin) and BIOS, and re-run the reboot test after every kernel or BIOS update.
  - Keep gpu-steward restarting llama-server inside the VM rather than restarting the brain VM, so reset (FLR) events stay rare.
- Remote recovery: a host lockup also takes down the governor VM. Prefer a board with a BMC (WRX90E-SAGE SE, ASRock Rack) or a UPS/PDU with switchable outlets. Optionally move governor, PBS and the NUT server to a small separate low-power box, so a GPU hang cannot silence the independent checker.
- inventory.sh and the tier file should record more:
  - per GPU: PCIe generation and link width, IOMMU group, BAR size, power limit and slot
  - per platform: BMC presence, ECC on/off, circuit and UPS ratings
  Large-BAR 96 GB cards may need a bigger OVMF 64-bit MMIO window in the brain VM (general knowledge, not verified; test at M0).
- Storage: a 2x 4 TB NVMe ZFS mirror is the comfortable size. It has to hold bf16 Hugging Face copies (9B about 18 GB, 27B about 54 GB), GGUFs, Kiwix ZIMs, Docker/Unsloth images, Postgres plus 14 days of pgBackRest, and KL logit files. Alternative: a 2x 2 TB mirror plus an unmirrored 4 TB for re-downloadable models and ZIMs. Put Postgres and pgBackRest on PLP drives if the budget allows. PBS stays on a separate disk or NAS.
- Section 4 model ladder needs rows for the new GPU tiers (e.g. 32 / 48 / 96 GB cards, and a 2-GPU split); the GPU lens owns the details. Platform-wise, a 2-GPU tier means both cards in the brain VM, with gpu-steward pinning GPU0 to serving and GPU1 to training and gating. A board with four double-spaced slots leaves room for a third small GPU for faster-whisper and vision (M8).
- Buying order and timing: RAM is forecast to rise through 2027; SSD prices are starting to ease; GPU prices were raised three times since launch.
  - If the plan is fixed, buy RAM early (32 GB sticks, leaving slots free) or consider used ECC RDIMM.
  - Buy SSDs later.
  - Buy GPUs last and test passthrough immediately.
- GPU purchase channel: system makers' GPU prices were below NVIDIA's $16,000 and retail $16,399-19,999 in late 2026: HP's $12,945 Max-Q option, Exxact's +$14,080, Dell's $15,550 option and a $13,395 whole Dell T2. When big GPUs are included, compare a bundled prebuilt against DIY plus retail cards.
- Prebuilt vs DIY: prebuilts cost several thousand dollars more for the same parts, and no vendor supports Proxmox passthrough. If buying prebuilt, order Linux or no OS, 128 GB, blower or properly spaced GPUs, and a PSU within 120 V limits (or confirm 240 V). Test passthrough during the return window.
- Non-US note: on 230 V mains, a 2,000-2,200 W PSU and a 3-4 GPU build run from an ordinary outlet. The circuit limits above are US-specific, and all prices are US dollars.
- Noise and heat: put the box in a ventilated room away from bedrooms, because training runs at night at full GPU power. Budget about $480-1,120 a year for electricity at the 2026 US average rate. Use blower cards if GPUs are stacked next to each other.

## open_questions

- Which GPUs: how many, how much VRAM, and 300 W blower or 600 W open-air? This decides PSU, circuit, case and chassis. The GPU lens should settle it.
- The user's country and mains voltage. Can a dedicated 20 A (or 240 V) circuit be added where the server will sit, and where will it sit, given noise and heat?
- Is the Blackwell reset (FLR) problem fixed (NVIDIA vBIOS, driver or upstream kernel quirk) for the exact cards at purchase time? Is the Proxmox 7.0-kernel Blackwell regression resolved? Re-check the Proxmox forum thread and linux-pci before buying.
- IOMMU group layout, ACS and BMC presence on the Gigabyte TRX50 AI TOP and the ASUS W890E-SAGE SE under Proxmox VE 9 were not verified.
- Prices I could not verify, because the search budget ran out and WebFetch was blocked:
  - 1,600 W ATX 3.1 PSUs and 2,000-2,200 W 240 V PSUs
  - sTR5, SP5 and LGA4710 coolers; EEB / E-ATX tower cases
  - Ryzen 9 9950X and ProArt X870E
  - current street prices for 9965WX and 9975WX; EPYC 9135 and 9255 retail
  - Lenovo ThinkStation PX
- Warranty and support terms for Puget, Bizon, BOXX, Exxact, Supermicro, Dell, HP and Lenovo were not researched. OEM workstations usually carry multi-year on-site warranties, but that is general knowledge, not verified.
- Measured idle power of TRX50, WRX90, W890 and AM5 systems with two idle GPUs. This matters for a 24/7 box, and I found none.
- Is 128 GB enough for loading a 27B bf16 model for LoRA while serving and running vision? Add peak host RAM to capacity.yaml in the week-1 benchmark.
- Should the governor stay on the same host, or move to a separate small box so a host lockup cannot take it down?
- Large-BAR GPUs in OVMF guests: does Proxmox VE 9 need a custom 64-bit MMIO window for one or two 96 GB cards? Verify at M0.
- Are used or refurbished parts (RDIMM, an open-box WRX90E-SAGE SE, a used EPYC) acceptable to the user for a 24/7 system?
- Lambda Vector's discontinuation and Puget's exact quad-GPU pricing need direct confirmation or quotes.
- capitalandcompute.net and nemixram.com must be allowed in the session's network settings before their RAM trackers can be read directly rather than through search extracts.

