# Fact-check: Platform, RAM, power and prebuilt vs DIY

## lens

platform

## verdicts

### 1. The report's references to the plan are accurate: M10 is an optional two-GPU milestone; section 15 says 'One GPU means sleep is downtime'; the brain VM has 44 G...

- **claim:** The report's references to the plan are accurate: M10 is an optional two-GPU milestone; section 15 says 'One GPU means sleep is downtime'; the brain VM has 44 GB pinned, the governor 6-8 GB, the sandbox 4 GB and the host about 6 GB; the optional Home Assistant VM needs more than 64 GB of RAM or a 42 GB brain; zfs_arc_max is 3 GiB; psu_watts lives in the tier file; and M0 requires passthrough to survive 5 VM reboots.
- **verdict:** confirmed
- **corrected_claim:** All of these match the repository. One related plan fact matters for the power and duty-cycle estimates: daytime practice may use up to 70% of the GPU (PLAN.md line 204).
- **evidence:** Checked in the repo: PLAN.md lines 56-63 (VM sizes, 44 GB pinned, HA VM note), 561-562 (M10 optional), 600 (section 15 wording), 513 (M0 '5 VM reboots'); infra/proxmox/setup-host.sh and docs/design/stack.md (zfs_arc_max 3 GiB); infra/proxmox/lib/inventory.py and src/selflearning/cli/schemas.py (psu_watts).

**sources:**

- /home/user/selflearning/docs/PLAN.md
- /home/user/selflearning/docs/design/stack.md
- /home/user/selflearning/infra/proxmox/setup-host.sh
- /home/user/selflearning/infra/proxmox/lib/inventory.py


### 2. New DDR5 ECC RDIMM costs about $29-52/GB in late November 2026: 32 GB about $1,000-1,280, 64 GB about $2,060-2,600, 96 GB about $3,900. So 128 GB (4x32 GB) is a...

- **claim:** New DDR5 ECC RDIMM costs about $29-52/GB in late November 2026: 32 GB about $1,000-1,280, 64 GB about $2,060-2,600, 96 GB about $3,900. So 128 GB (4x32 GB) is about $4,050-5,100 and 256 GB about $8,100-10,400.
- **verdict:** unverifiable
- **corrected_claim:** Not checked against a live source. By the report's own per-stick quotes, street prices run about $32-41/GB; only NEMIX list prices reach about $52/GB. The totals follow correctly: 4x32 GB = $4,048-5,116 and 256 GB = $8,096-10,400.
- **evidence:** No web access this turn: the WebSearch budget was used up, and WebFetch could not resolve outside hosts. Arithmetic checked: $1,012/32 = $31.6/GB; $1,279/32 = $40.0; $2,060/64 = $32.2; $2,600/64 = $40.6; $3,900/96 = $40.6; 4 x 1,012 = 4,048; 4 x 1,279 = 5,116; 8 x 1,012 = 8,096; 4 x 2,600 = 10,400. The researcher read the tracker pages only through search extracts.

**sources:**

- https://capitalandcompute.net/memory-prices/server/ (cited by report; not reachable this session)
- https://nemixram.com/blogs/news/ddr5-rdimm-price-per-gb (cited; not reachable)
- https://vramglass.com/ddr5 (cited; not opened)


### 3. 16 GB RDIMMs cost about $536-895 per stick (about $700 typical, about $44/GB), so 8x16 GB = 128 GB costs about $4,300-7,200 and leaves no free slots.

- **verdict:** unverifiable
- **corrected_claim:** Not checked live. The arithmetic is right (8 x 536 = 4,288; 8 x 895 = 7,160; 700/16 = $43.75/GB). However, the $536 low end is a new generic stick on an eBay marketplace, and the $549 figure is used. Neither belongs in a new-retail range, so new retail is closer to $700-895 per stick ($5,600-7,200 for 128 GB). The conclusion stands: per GB, 16 GB sticks are no cheaper than 32 GB sticks.
- **evidence:** Arithmetic and source-type check only. The Newegg, eBay and Catalyst listings could not be opened.

**sources:**

- https://www.dealnews.com/s504/Newegg/22410210.html (cited; not opened)
- https://www.ebay.com/itm/205341309591 (cited; not opened)


### 4. Used DDR5 RDIMMs sell for about 40-50% of the new price (32 GB DDR5-4800 $445-518; 64 GB $1,060-1,236), so 128 GB used costs about $1,800-2,100.

- **verdict:** unverifiable
- **corrected_claim:** Not checked. The method is weak. The used figures come from a used-RAM buyer's guide, likely a sell-side valuation, dated about August 2026. The new prices they are compared with are from November 2026, and prices were rising. On the report's own numbers the ratio is about 35-60%, not 40-50%. The 4x32 GB total arithmetic is right ($1,780-2,072). Treat about $2,000+ as a floor for 128 GB used, and expect warranty risk.
- **evidence:** $445/1,280 = 35%; $518/1,012 = 51%; $1,060/2,600 = 41%; $1,236/2,060 = 60%. 4 x 445 = 1,780; 4 x 518 = 2,072.

**sources:**

- https://www.sellusedram.com/guides/how-much-is-used-ddr5-worth/ (cited; not opened)


### 5. RAM is unlikely to get cheaper before late 2027-2028. TrendForce sees contract price rises narrowing through 2027 and falls from 1Q28 (4Q27 in a bear case); ser...

- **claim:** RAM is unlikely to get cheaper before late 2027-2028. TrendForce sees contract price rises narrowing through 2027 and falls from 1Q28 (4Q27 in a bear case); server RDIMM contract prices +10-15% QoQ in 4Q26; Micron (3 Dec 2026) says the shortage lasts through 2028.
- **verdict:** unverifiable
- **corrected_claim:** Not checked live. It is consistent with the project's own December 2026 search record: TrendForce expected rises through 2H 2026, and Micron said demand exceeds supply in 2027 and 2028. It also matches memory makers' statements before mid-2026 that tightness would outlast 2026.
- **evidence:** Repo record: docs/research/web-searches/README.md line 18. The forecast articles themselves could not be opened.

**sources:**

- /home/user/selflearning/docs/research/web-searches/README.md
- https://hwbusters.com/news/trendforce-sees-dram-contract-prices-peaking-in-2027-and-falling-from-early-2028-or-sooner-if-servers-stall/ (cited; not opened)


### 6. Unbuffered desktop DDR5 (usable only on AM5) is cheaper per GB than RDIMM: 64 GB kits from about $949-963, and 128 GB (2x64 GB) DDR5-6400 kits at about $3,145.

- **verdict:** corrected
- **corrected_claim:** The per-GB direction is right ($14.8/GB for 64 GB kits and $24.6/GB for the 128 GB kit, versus about $32-41/GB for RDIMM). Three caveats. First, the repo record cited as evidence shows a 128 GB DDR5-6400 kit at $3,145 but does not say it is 2x64 GB. Second, these are non-ECC consumer kits. Third, two 2x32 GB kits (about $1,900) would cost about $1,250 less than one 128 GB kit, at the price of four DIMMs on AM5 (lower memory speed) and mixed kits.
- **evidence:** docs/research/web-searches/README.md lines 15-16: '$949' for 64 GB DDR5-6000 and '$3,145' for the lowest 128 GB DDR5-6400 kit, both as of Nov 2026, from search extracts. Arithmetic: 949/64 = 14.8; 3,145/128 = 24.6; 2 x 949 = 1,898.

**sources:**

- /home/user/selflearning/docs/research/web-searches/README.md
- https://www.pgrid.app/us/advice/compare-64gb-ddr5-ram (cited; not opened)


### 7. SelfLearning needs about 85-130 GB of host RAM on a 2-GPU server, so install 128 GB. Vendors' RAM = 2x VRAM default (192-384 GB for 96-192 GB of VRAM) overshoot...

- **claim:** SelfLearning needs about 85-130 GB of host RAM on a 2-GPU server, so install 128 GB. Vendors' RAM = 2x VRAM default (192-384 GB for 96-192 GB of VRAM) overshoots and would add about $4,000-12,000.
- **verdict:** corrected

**corrected_claim:**

The 84-128 GB estimate is sound arithmetic from today's plan (60-62 GB) plus the listed growth items, but it stays an estimate until capacity.yaml. At the report's own $31.6-40.6/GB stick prices, the 2x rule adds about $2,000-2,600 (192 vs 128 GB) up to about $8,100-10,400 (384 vs 128 GB); at the $52/GB list price the top is about $13,300. So the range is about $2,000-13,000, not $4,000-12,000. Also count Unsloth's activation offload to host RAM in the week-1 peak-RAM measurement; it is small at these model sizes.

- **evidence:** PLAN.md section 2 gives 44 + 6-8 + 4 + ~6 = 60-62 GB. Growth sum: 64-96 + 8 + 4-8 + 8-16 = 84-128 GB. 64 x 31.6-40.6 = 2,022-2,598; 256 x 31.6-40.6 = 8,090-10,394; 256 x 52 = 13,312. Puget's 'at least double the total GPU memory' rule matches its long-standing ML hardware guidance (knowledge to mid-2026; page not reachable). trainer/train.py line 264 sets use_gradient_checkpointing='unsloth'.

**sources:**

- /home/user/selflearning/docs/PLAN.md
- /home/user/selflearning/trainer/train.py
- https://www.pugetsystems.com/solutions/ai/develop/hardware-recommendations/ (cited; host not reachable this session)


### 8. TRX50 with a Threadripper 9000 gives 88 usable PCIe lanes (up to 80 Gen5) and 4 RDIMM channels (up to 1 TB). WRX90 (PRO only) gives 144 usable lanes (up to 128 ...

- **claim:** TRX50 with a Threadripper 9000 gives 88 usable PCIe lanes (up to 80 Gen5) and 4 RDIMM channels (up to 1 TB). WRX90 (PRO only) gives 144 usable lanes (up to 128 Gen5) and 8 channels (up to 2 TB). Threadripper 7000 gives only 48 Gen5 lanes on TRX50.
- **verdict:** confirmed
- **corrected_claim:** As stated. This is load-bearing: the 80 Gen5 lanes are what let a TRX50 board run four GPUs at Gen5 x16.
- **evidence:** Matches AMD's July 2025 Threadripper 9000 platform specs as I know them (training data to mid-2026) and the AMD table quoted in the researcher's extract. The AMD page itself was not reachable this session. Most TRX50 boards with 8 DIMM slots run 2 DIMMs per channel.

**sources:**

- https://www.amd.com/en/products/processors/workstations/ryzen-threadripper.html (cited; not reachable this session)


### 9. Threadripper launch MSRPs: 9970X $2,499; PRO 9955WX $1,649, 9965WX $2,899, 9975WX $4,099, 9985WX $7,999, 9995WX $11,699.

- **verdict:** confirmed
- **corrected_claim:** These match the July 2025 launch pricing. The other HEDT parts were the 9960X at $1,499 and the 9980X at $4,999, and the PRO 9945WX was $1,399.
- **evidence:** Pre-cutoff knowledge of AMD's July 2025 announcements, as reported by TechPowerUp and Tom's Hardware. Not re-fetched.

**sources:**

- https://www.techpowerup.com/339029/amd-announces-official-ryzen-threadripper-pro-9000-wx-series-pricing (cited; not opened)


### 10. Threadripper street prices in 2H 2026: 9960X about $1,389-1,539 (B&H, likely Cyber Week 2026); 9970X about $1,875-2,404. No December street price for the PRO pa...

- **claim:** Threadripper street prices in 2H 2026: 9960X about $1,389-1,539 (B&H, likely Cyber Week 2026); 9970X about $1,875-2,404. No December street price for the PRO parts.
- **verdict:** unverifiable
- **corrected_claim:** Not checked live. The 9960X low end assumes the $150 Cyber Week saving comes off $1,538.95. B&H usually displays the price after instant savings, so $1,539 may already be the sale price, which is above the $1,499 MSRP. The 9970X low ($1,874.99) was a one-day July deal and the September price was $2,403.99. For a December purchase, about $2,000-2,400 is more realistic (my estimate).
- **evidence:** Source-reading check only. B&H, Pangoly and Neowin could not be opened.

**sources:**

- https://www.bhphotovideo.com/c/compare/AMD_Threadripper+9960X_vs_AMD_Threadripper+9970X/BHitems/1906631-REG_1906630-REG (cited; not opened)
- https://pangoly.com/en/price-history/amd-ryzen-threadripper-9970x (cited; not opened)


### 11. For GPU work the non-PRO chip is as good as the PRO: the 9970X is about 16% faster than the 9965WX in PassMark multi-thread, GPU inference was the same on both ...

- **claim:** For GPU work the non-PRO chip is as good as the PRO: the 9970X is about 16% faster than the 9965WX in PassMark multi-thread, GPU inference was the same on both (118 vs 119 tok/s), and WRX90 pays off mainly for >4 GPUs, 8-channel bandwidth or very large RAM.
- **verdict:** unverifiable
- **corrected_claim:** The benchmarks were not checked; PassMark was unreachable and the tok/s figures come from a blog. The comparison is 32 cores against 24 at similar MSRP ($2,499 vs $2,899), so it shows more cores per dollar on TRX50, not PRO/non-PRO parity at equal core counts (that would be 9970X vs the $4,099 9975WX). The conclusion that WRX90 adds no GPU speed for one-model-per-GPU work is reasonable. Add the BMC (board-specific) to WRX90's real advantages.
- **evidence:** MSRP comparison from knowledge to mid-2026; logic check.

**sources:**

- https://www.cpubenchmark.net/compare/6820vs6804/AMD-Ryzen-Threadripper-9970X-vs-AMD-Ryzen-Threadripper-PRO-9965WX (cited; not opened)
- https://runaihome.com/blog/threadripper-9970x-vs-9965wx-multi-gpu-ai-2026/ (blog; cited; not opened)


### 12. Intel Xeon 600 (Granite Rapids-WS, LGA4710-2, W890) launched Feb-Mar 2026. Models with 18+ cores have 8 DDR5-6400 channels (MRDIMM-8000) and 128 Gen5 lanes. Lau...

- **claim:** Intel Xeon 600 (Granite Rapids-WS, LGA4710-2, W890) launched Feb-Mar 2026. Models with 18+ cores have 8 DDR5-6400 channels (MRDIMM-8000) and 128 Gen5 lanes. Launch prices: 654 $1,199, 658X $1,699, 676X $2,499, 678X $3,749, 696X $5,599, 698X $7,699; the 12-core 634 ($499) has 4 channels and 80 lanes.
- **verdict:** unverifiable
- **corrected_claim:** Not re-checked, though it matches what I know of the February 2026 launch: up to 86 cores, W890, 8-channel DDR5-6400/MRDIMM-8000, 128 Gen5 lanes and a $7,699 flagship. The report's own evidence that Intel later listed the 698X at $8,469 and the 678X at about $4,129-4,139 implies a ~10% rise. If that applies across the line, DIY C's 658X and 676X cost about $1,870 and $2,750 (estimate), not the $1,699 and $2,499 launch MSRPs it uses.
- **evidence:** 7,699 x 1.10 = 8,469; 3,749 x 1.10 = 4,124. TechSpot, KitGuru, StorageReview and The Register could not be opened.

**sources:**

- https://www.theregister.com/2026/02/02/intel_xeon_workstation/ (cited; not opened)
- https://www.techspot.com/news/111177-intel-unveils-xeon-600-granite-rapids-workstation-cpus.html (cited; not opened)


### 13. On Linux, Threadripper 9000 generally beats Xeon 600: across nearly 400 Phoronix benchmarks (Ubuntu 26.04, Linux 7.0) the 9980X led the Xeon 678X on geometric m...

- **claim:** On Linux, Threadripper 9000 generally beats Xeon 600: across nearly 400 Phoronix benchmarks (Ubuntu 26.04, Linux 7.0) the 9980X led the Xeon 678X on geometric mean; Intel won OpenVINO and HPCG. Confidence: high.
- **verdict:** unverifiable
- **corrected_claim:** Not checked. Even if accurate, the test pits a 64-core part ($4,999 MSRP) against a 48-core part ($3,749 launch). It shows that a bigger Threadripper beats a smaller Xeon, not that Threadripper 9000 'generally beats' Xeon 600. 'High' confidence is not justified for a result read through a search extract. For this GPU-bound plan the CPU ranking barely matters.
- **evidence:** Core counts and prices from the report and from knowledge to mid-2026.

**sources:**

- https://phoronix.com/review/intel-xeon-600-amd-threadripper-9000 (cited; not opened)


### 14. Xeon 600 boards at retail are essentially ASUS only: Pro WS W890E-SAGE SE (EEB, 7x Gen5 x16, 8 DIMMs, $1,258.99) and Pro WS W890-SAGE (CEB, 4x Gen5 x16 + 1 Gen4...

- **claim:** Xeon 600 boards at retail are essentially ASUS only: Pro WS W890E-SAGE SE (EEB, 7x Gen5 x16, 8 DIMMs, $1,258.99) and Pro WS W890-SAGE (CEB, 4x Gen5 x16 + 1 Gen4, $999.99-1,049.99).
- **verdict:** unverifiable
- **corrected_claim:** Not checked. Whether the W890E-SAGE SE has a BMC, which matters for the console and remote-recovery point, is also unknown. Xeon 600 has no iGPU.
- **evidence:** ASUS, B&H and ServeTheHome pages could not be opened.

**sources:**

- https://www.asus.com/us/motherboards-components/motherboards/workstation/pro-ws-w890e-sage-se/ (cited; not opened)
- https://www.servethehome.com/asus-pro-ws-w890e-sage-se-motherboard-review/ (cited; not opened)


### 15. Xeon W-3500/W-2500 (W790, Aug 2024): W-3500 up to 112 Gen5 lanes, W-2500 up to 64. Launch prices: w5-3535X $1,689, w7-3565X $2,689, W-2500 range $609-2,039. The...

- **claim:** Xeon W-3500/W-2500 (W790, Aug 2024): W-3500 up to 112 Gen5 lanes, W-2500 up to 64. Launch prices: w5-3535X $1,689, w7-3565X $2,689, W-2500 range $609-2,039. They are superseded by Xeon 600.
- **verdict:** unverifiable
- **corrected_claim:** The lane counts (112 and 64) match what I know of the August 2024 launch. The individual prices were not re-checked. This does not affect the recommendation.
- **evidence:** Knowledge to mid-2026; Intel newsroom not opened.

**sources:**

- https://www.intel.com/content/www/us/en/newsroom/news/intel-xeon-w-3500-w-2500-processor-family.html (cited; not opened)


### 16. EPYC 9355P (32 cores) sells for $2,264 (Newegg) to $3,380 (marketplace); PassMark recorded $3,495 on 2 Oct 2026; AMD's 1,000-unit price is $2,598. The EPYC 9135...

- **claim:** EPYC 9355P (32 cores) sells for $2,264 (Newegg) to $3,380 (marketplace); PassMark recorded $3,495 on 2 Oct 2026; AMD's 1,000-unit price is $2,598. The EPYC 9135 was listed at about $1,212.
- **verdict:** unverifiable
- **corrected_claim:** Not checked. As I recall, the 9135 figure (about $1,212) is essentially AMD's October 2024 1,000-unit launch price for that part (about $1,214), so it is probably a list price, not a retail offer. The 12-channel, 128-lane SP5 platform description is correct.
- **evidence:** Knowledge to mid-2026 (moderate confidence on the exact 1KU figure). Newegg and PassMark could not be opened.

**sources:**

- https://www.newegg.com/amd-epyc-9355p-socket-sp5/p/N82E16819113875 (cited; not opened)
- https://www.cpubenchmark.net/cpu.php?cpu=AMD+EPYC+9355P&id=6449 (cited; not opened)


### 17. The Gigabyte TRX50 AI TOP is the cheapest board found with four PCIe 5.0 x16 slots spaced for four dual-slot cards, at about $896-1,000.

- **verdict:** unverifiable

**corrected_claim:**

Unverified; gigabyte.com was unreachable from this session. Check four things before relying on it. (1) All four slots run electrically at x16 Gen5 with a Threadripper 9000; the board launched in 2024 for Threadripper 7000, which had only 48 Gen5 lanes. (2) The ASRock TRX50 WS (5 x16 slots, $799 at its 2023 launch) was not assessed for a four-card layout or for a BMC. (3) The board has 8 DIMM slots, which is what 'four slots free' rests on. (4) It has no BMC and Threadripper has no iGPU, so once the cards are bound to vfio the host has no local console.

- **evidence:** A WebFetch of the Gigabyte spec page failed (host outside allowed network). The other points come from the report's own text and knowledge to mid-2026.

**sources:**

- https://www.gigabyte.com/Motherboard/TRX50-AI-TOP?lan=en (cited; fetch failed this session)
- https://www.staples.com/gigabyte-socket-str5-e-atx-amd-ryzen-threadripper-pro-motherboard-trx50-ai-top/product_24767634 (cited; not opened)


### 18. Other TRX50 boards fit fewer big cards: ASUS Pro WS TRX50-SAGE WIFI A (2x Gen5 x16, 1 at x8, 1 Gen4; one Newegg listing $1,399); Gigabyte TRX50 AERO D (adjacent...

- **claim:** Other TRX50 boards fit fewer big cards: ASUS Pro WS TRX50-SAGE WIFI A (2x Gen5 x16, 1 at x8, 1 Gen4; one Newegg listing $1,399); Gigabyte TRX50 AERO D (adjacent main slots); ASRock TRX50 WS (5 x16 slots, $799 launch).
- **verdict:** unverifiable
- **corrected_claim:** Not checked. The $799 and other TweakTown figures are 2023 launch prices for the original TRX50 boards, not 2026 street prices. The ASRock TRX50 WS layout should be checked, not assumed to fit fewer big cards.
- **evidence:** TweakTown's article dates from the 2023 TRX50 launch (from its URL and knowledge).

**sources:**

- https://www.tweaktown.com/news/94565/amd-trx50-motherboard-prices-asus-for-899-asrock-799-and-gigabyte-599/index.html (cited; not opened)
- https://computingforgeeks.com/best-motherboard-multi-gpu-ai/ (cited; not opened)


### 19. The ASUS Pro WS WRX90E-SAGE SE is the standard four-GPU WRX90 board: EEB, 7x PCIe 5.0 x16 (x16 at slots 1/3/5/7), AST2600 BMC; $1,219.99-1,497.99 new (Oct-Nov 2...

- **claim:** The ASUS Pro WS WRX90E-SAGE SE is the standard four-GPU WRX90 board: EEB, 7x PCIe 5.0 x16 (x16 at slots 1/3/5/7), AST2600 BMC; $1,219.99-1,497.99 new (Oct-Nov 2026), about $780 open-box, about $949 refurbished; the ASRock WRX90 WS EVO is $1,462.90.
- **verdict:** unverifiable
- **corrected_claim:** Prices are unverified. The onboard AST2600 BMC matches what I know of the board. A BMC with its own VGA and remote KVM is what gives a console and a remote power-cycle when a Blackwell reset failure (FLR) hangs the host. Sources conflict on the slots' electrical widths (all seven at x16, or six at x16 plus one at x8); either way, slots 1/3/5/7 take four dual-slot cards.
- **evidence:** Knowledge to mid-2026 for the BMC. Newegg, CDW and B&H could not be opened.

**sources:**

- https://www.newegg.com/asus-pro-ws-wrx90e-sage-se-eeb-motherboard-amd-wrx90-str5/p/N82E16813119667 (cited; not opened)
- https://www.cdw.com/product/asus-pro-ws-wrx90e-sage-se-motherboard-ssi-eeb-socket-str5-amd-wrx9/7781237 (cited; not opened)


### 20. ASRock Rack GENOAD8X-2T/BCM (EEB, 7x PCIe 5.0 x16 + 1 x8, BMC; needs a BIOS update for EPYC 9005) costs about $1,139-1,434 new or $889 used; SHI lists it as end...

- **claim:** ASRock Rack GENOAD8X-2T/BCM (EEB, 7x PCIe 5.0 x16 + 1 x8, BMC; needs a BIOS update for EPYC 9005) costs about $1,139-1,434 new or $889 used; SHI lists it as end of life.
- **verdict:** unverifiable
- **corrected_claim:** Not checked; most listings are undated. Using only 8 of the CPU's 12 memory channels on this board is a real limit, as the report notes.
- **evidence:** No access to SHI, Newegg or eBay this session.

**sources:**

- https://www.shi.com/product/46064609/ASRock-Rack-GENOAD8X-2TBCM (cited; not opened)


### 21. AM5 hosts exactly two GPUs: the ASUS ProArt X870E-Creator WiFi splits CPU lanes x8/x8, filling M.2_2 drops slot 2 to x4, it takes up to 256 GB of UDIMM, and ASU...

- **claim:** AM5 hosts exactly two GPUs: the ASUS ProArt X870E-Creator WiFi splits CPU lanes x8/x8, filling M.2_2 drops slot 2 to x4, it takes up to 256 GB of UDIMM, and ASUS lists ECC support.
- **verdict:** unverifiable
- **corrected_claim:** Not re-checked. The x8/x8 split and the 256 GB ceiling match AM5 as of mid-2026 (24 usable CPU lanes; 4x64 GB UDIMM), but 256 GB means four DIMMs at reduced speed. The report misses one AM5 advantage: Ryzen 9000 has an iGPU, so the host keeps a console while both NVIDIA cards are passed through.
- **evidence:** Knowledge to mid-2026. The ASUS, B&H and TechSpot pages could not be opened.

**sources:**

- https://www.bhphotovideo.com/c/product/1855749-REG/asus_proart_x870e_creator_wifi_motherboard.html (cited; not opened)


### 22. The plan never splits one model across GPUs (GPU0 serves, GPU1 trains), so lane count is not a deciding factor: Gen5 x8 per GPU (the same bandwidth as Gen4 x16)...

- **claim:** The plan never splits one model across GPUs (GPU0 serves, GPU1 trains), so lane count is not a deciding factor: Gen5 x8 per GPU (the same bandwidth as Gen4 x16) is enough, and lanes mainly affect model load time.
- **verdict:** corrected

**corrected_claim:**

Gen5 x8 equals Gen4 x16 (about 32 GB/s each way) only for PCIe 5.0 cards (RTX 50-series, RTX PRO Blackwell). A PCIe 4.0 card (used RTX 3090/4090, RTX 6000 Ada, A6000) in a Gen5 x8 slot runs at Gen4 x8, about 16 GB/s. The no-split premise holds only while each model fits on one card. A ~27B bf16 LoRA (about 54 GB of weights) needs a 96 GB card or QLoRA; otherwise it must be split across GPUs over PCIe, because these cards have no NVLink. During training the trainer GPU's link also carries Unsloth's activation offload, not just model loading, though the effect is likely small.

- **evidence:** PCIe 5.0 runs at 32 GT/s per lane against 16 GT/s for 4.0, and a link trains to the lower generation of card and slot. PLAN.md line 163 (two-GPU split; 27B dense is an experiment only); trainer/train.py line 264. No measured LoRA x8-vs-x16 benchmark was found by the researcher or here.

**sources:**

- /home/user/selflearning/docs/PLAN.md
- /home/user/selflearning/trainer/train.py


### 23. A US 120 V circuit caps a workstation at about a 1,600 W PSU and 1,440 W continuous on 15 A. Puget: its largest regular 120 V PSU is 1,600 W, and it has also qu...

- **claim:** A US 120 V circuit caps a workstation at about a 1,600 W PSU and 1,440 W continuous on 15 A. Puget: its largest regular 120 V PSU is 1,600 W, and it has also qualified a 1,700 W 120 V unit; its dual-5090 builds use 2,800 W PSUs that need 200-240 V; its quad Max-Q 5U needs 200-240 V; it limits desktops to three GPUs; three 300 W cards run fine on a 1,600 W 120 V PSU.
- **verdict:** corrected
- **corrected_claim:** On 15 A the binding limit is about 1,440 W of continuous wall draw, not the PSU label. A 1,600 W PSU at full load draws about 1,740 W at 92% efficiency (about 14.5 A), above the 12 A continuous limit. The 120 V PSU ceiling is about 1,600-1,700 W; the claim itself cites Puget's 1,700 W 120 V unit. 'Limits desktops to three GPUs' conflicts with the report's own Puget '4-GPU variant' TR PRO tower unless that variant is the 5U. Puget's specific statements are unverified here.
- **evidence:** 1,600/0.92 = 1,739 W; 1,739/120 = 14.5 A; 0.8 x 15 = 12 A. pugetsystems.com could not be resolved from this session (fetch failed).

**sources:**

- https://www.pugetsystems.com/blog/2025/10/28/our-approach-to-dual-geforce-rtx-5090-workstations/ (cited; fetch failed this session)
- https://www.pugetsystems.com/solutions/ai/deploy/buy-571/ (cited; not opened)


### 24. Measured: four RTX 3090s on a 1,600 W PSU drew 1,717 W at the wall (14.3 A at 120 V), and Puget recommended a 20 A circuit.

- **verdict:** unverifiable
- **corrected_claim:** The page could not be opened. The arithmetic is right (1,717/120 = 14.3 A), and the figure is plausible for that 2020-21 test.
- **evidence:** Arithmetic only.

**sources:**

- https://www.pugetsystems.com/labs/articles/Quad-GeForce-RTX-3090-in-a-desktop---Does-it-work-1935/ (cited; host unreachable this session)


### 25. US limits under the 80% rule: 15 A x 120 V gives 1,440 W continuous, 20 A x 120 V gives 1,920 W and 20 A x 240 V gives 3,840 W. Estimated peak wall draw: 2x300 ...

- **claim:** US limits under the 80% rule: 15 A x 120 V gives 1,440 W continuous, 20 A x 120 V gives 1,920 W and 20 A x 240 V gives 3,840 W. Estimated peak wall draw: 2x300 W GPUs about 1,160 W; 3x300 W about 1,490 W; 2x600 W about 1,815 W (1,380-1,490 W capped at 400-450 W); 4x300 W with a TR PRO about 1,850 W. Real average draw is far lower; GPU1 trains about 1-3 h a night.
- **verdict:** confirmed
- **corrected_claim:** The arithmetic and the 80% continuous-load rule check out; 2x300 W is about 1,160-1,200 W depending on 120-150 W of platform load. One nuance: the plan keeps GPUs busier than '1-3 h a night' suggests. Nights run 4.5-5.5 h (5-7 h at 9B), with consolidation, training and the gate all on GPU, and daytime practice may use up to 70% of a GPU. Average draw, heat and noise may therefore sit toward the upper part of the report's 300-700 W band.
- **evidence:** 15 x 120 x 0.8 = 1,440; 20 x 120 x 0.8 = 1,920; 20 x 240 x 0.8 = 3,840. (600 + 350 + 120..150)/0.92 = 1,163-1,196; (900 + 350 + 120)/0.92 = 1,489; (1,200 + 350 + 120)/0.92 = 1,815; (800..900 + 470)/0.92 = 1,380-1,489; (1,200 + 350 + 150)/0.92 = 1,848. NEC 210.19(A)(1)/210.20(A) and 210.23(A)(1) give the 125%/80% rules (knowledge). Threadripper 9000 TDP is 350 W. PLAN.md lines 204 and 237.

**sources:**

- /home/user/selflearning/docs/PLAN.md


### 26. Suitable 120 V PSUs top out at 1,600 W, and ATX units of 2,000 W and up need 200-240 V for their full rating. Examples: MSI MPG Ai1600TS (1,600 W, ATX 3.1, two ...

- **claim:** Suitable 120 V PSUs top out at 1,600 W, and ATX units of 2,000 W and up need 200-240 V for their full rating. Examples: MSI MPG Ai1600TS (1,600 W, ATX 3.1, two 12V-2x6, Cybenetics Titanium 91.07% at 115 V); Seasonic PRIME PX-2200 (200-240 V only); Super Flower Leadex 2000 W (not full rating on 120 V).
- **verdict:** corrected
- **corrected_claim:** At 115-120 V the practical ceiling is about 1,600-1,700 W; the report's own Puget evidence names a 1,700 W 120 V unit. Units of 2,000 W and up generally need 200-240 V for full output. The model-specific input ranges were not verified. The MSI figure fits Cybenetics' Titanium band at 115 V, but the review page was not opened.
- **evidence:** Internal inconsistency with the report's Puget finding.

**sources:**

- https://hwbusters.com/psus/msi-mpg-ai1600ts-pcie5-atx-v3-1-psu-review/ (cited; not opened)


### 27. Blower (Max-Q) cards are the safe choice for stacking but louder, and open-air or flow-through 600 W cards overheat when packed together. Evidence: VRLA saw 89-...

- **claim:** Blower (Max-Q) cards are the safe choice for stacking but louder, and open-air or flow-through 600 W cards overheat when packed together. Evidence: VRLA saw 89-90 C on four Workstation Editions; Aurora saw Max-Q under 70 C; the Workstation Edition measured about 32.5 dBA as a single card.
- **verdict:** unverifiable
- **corrected_claim:** The vendor tests were not checked. The direction matches NVIDIA positioning the 300 W Max-Q blower edition for multi-GPU workstations. No noise figure exists for stacked blowers at full load, which matters for a box that trains at night in a home.
- **evidence:** Knowledge to mid-2026 of NVIDIA's RTX PRO 6000 Blackwell editions. The vendor pages could not be opened.

**sources:**

- https://vrlatech.com/4x-rtx-pro-6000-max-q-vs-workstation-edition-thermal-test/ (cited; not opened)
- https://aurorainfra.ai/blog/rtx-pro-6000-blackwell-max-q-vs-600w-benchmarks (cited; not opened)


### 28. A 1,500 VA / 1,500 W sine-wave UPS on a 15 A plug (CyberPower PR1500LCD, about $701) covers a box with two 300 W GPUs, giving about 7 min at about 1,160 W and a...

- **claim:** A 1,500 VA / 1,500 W sine-wave UPS on a 15 A plug (CyberPower PR1500LCD, about $701) covers a box with two 300 W GPUs, giving about 7 min at about 1,160 W and about 30 min at about 500 W. Bigger builds need 5-20P units (APC SMT2200C $1,189.99; Tripp Lite SM2200RMXL2UP $1,532.15) or L5-30P units.
- **verdict:** unverifiable
- **corrected_claim:** Unverified, and the recommendation hinges on a conflict the report found itself: is the PR1500LCD rated 1,500 W or 1,050 W? At an estimated 1,160-1,200 W peak, a 1,050 W unit would be overloaded. Even at 1,500 W, only about 20-25% headroom is left for GPU power transients. Confirm the watt rating on CyberPower's spec sheet; otherwise use a ~2,000 W unit on a 20 A outlet, or cap GPU power. The runtime interpolation is arithmetically sound.
- **evidence:** A power-law fit through 4.7 min at 1,500 W and 15.1 min at 750 W gives an exponent of 1.68, so about 7.3 min at 1,160 W and about 30 min at 500 W, as the report says.

**sources:**

- https://www.cyberpowersystems.com/product/ups/smart-app-sinewave/pr1500lcd/ (cited; not opened)


### 29. Consumer NVMe in Nov 2026: 2 TB drives from about $280-370; Samsung 990 Pro 4 TB about $780-800 (peak $1,099.99 in Oct 2026); NAND contract prices started falli...

- **claim:** Consumer NVMe in Nov 2026: 2 TB drives from about $280-370; Samsung 990 Pro 4 TB about $780-800 (peak $1,099.99 in Oct 2026); NAND contract prices started falling in November.
- **verdict:** unverifiable
- **corrected_claim:** Not checked live. Per-TB, these are about $140-185 (2 TB) and $195-200 (990 Pro 4 TB), the baseline for the PLP comparison below.
- **evidence:** Arithmetic only.

**sources:**

- https://memradar.com/ssd/samsung-ssd-990-pro-4tb/ (cited; not opened)
- https://cheapestssd.com/ (cited; not opened)


### 30. Enterprise NVMe with power-loss protection costs 3-5x as much as consumer drives in late 2026.

- **verdict:** corrected
- **corrected_claim:** About 3-6x per TB on the report's own figures. The Sabrent $454.99 listing is undated and likely predates the shortage, so leave it out of the range.
- **evidence:** PM9A3 1.92 TB at $1,495-1,726 = $779-899/TB, which is 4.2-6.4x a $140-185/TB consumer drive. Kingston DC2000B 960 GB at $663-736 = $690-767/TB (3.7-5.5x). Micron 7450 PRO 3.84 TB at $2,407.50 = $627/TB (3.4-4.5x).

**sources:**

- https://datacenterdisk.com/black-friday/nvme-ssd-deals (cited; not opened)
- https://www.cdw.com/product/kingston-960gb-dc2000b-pcie-4.0-m.2-2280-enterprise-ssd/8012699 (cited; not opened)


### 31. Proxmox community view (forum only): ZFS with sync-heavy VM and database writes wears consumer SSDs faster, so PLP drives are preferred, though many home labs r...

- **claim:** Proxmox community view (forum only): ZFS with sync-heavy VM and database writes wears consumer SSDs faster, so PLP drives are preferred, though many home labs run consumer mirrors fine with wear monitoring.
- **verdict:** unverifiable
- **corrected_claim:** This is common Proxmox guidance, but it was not checked this session. The report correctly labels it as forum evidence.
- **evidence:** Knowledge to mid-2026; the forum threads were not opened.

**sources:**

- https://forum.proxmox.com/threads/proxmox-and-ssds.153914/ (cited; not opened)


### 32. In 2025, RTX 5090 and RTX PRO 6000 Blackwell cards were reported to fail their PCIe function-level reset (FLR) after a VM shutdown or reset ('not ready 65535ms ...

- **claim:** In 2025, RTX 5090 and RTX PRO 6000 Blackwell cards were reported to fail their PCIe function-level reset (FLR) after a VM shutdown or reset ('not ready 65535ms after FLR; giving up'), soft-locking the whole Proxmox host until reboot.
- **verdict:** confirmed
- **corrected_claim:** As stated for 2025. Matches the August 2025 reports (CloudRift's bug bounty, TechPowerUp coverage). It is the right top platform risk for this plan, because the kill switch, kernel updates and host reboots all stop the brain VM.
- **evidence:** Knowledge to mid-2026; the pages were not re-opened. The plan keeps FLR events rare by restarting llama-server inside the VM (PLAN.md section 4), but VM stops still happen.

**sources:**

- https://www.techpowerup.com/340754/nvidia-geforce-rtx-5090-and-rtx-6000-pro-plagued-by-the-virtualization-reset-bug (cited; not opened)
- /home/user/selflearning/docs/PLAN.md


### 33. NVIDIA acknowledged the FLR problem in 2025; the d3cold workarounds (disable_idle_d3=1, d3cold_allowed=0) helped some cards (reportedly 600 W versions) but not ...

- **claim:** NVIDIA acknowledged the FLR problem in 2025; the d3cold workarounds (disable_idle_d3=1, d3cold_allowed=0) helped some cards (reportedly 600 W versions) but not all Max-Q; a linux-pci patch 'PCI: Avoid FLR for NVIDIA 5090 GPU' was posted in April 2026 (merge unconfirmed); CloudRift now says 'resolved'.
- **verdict:** unverifiable
- **corrected_claim:** The current status could not be checked. Before buying, re-check whether the exact cards still need workarounds on the Proxmox kernel in use. Neither workaround is in the repo's Proxmox kit yet.
- **evidence:** A repo search finds no disable_idle_d3 or d3cold handling under infra/ or docs/.

**sources:**

- https://ratatoskr.run/linux-pci/2026/04/3515801/t (cited; not opened)
- https://www.cloudrift.ai/blog/bug-bounty-nvidia-reset-bug (cited; not opened)
- /home/user/selflearning/infra/proxmox


### 34. Late-2026 Proxmox VE 9 kernels (7.0.x) have two passthrough regressions: Blackwell hangs on 7.0.6-2-pve (workaround 6.17.13-13-pve), and an AMD IOMMU IVMD bug o...

- **claim:** Late-2026 Proxmox VE 9 kernels (7.0.x) have two passthrough regressions: Blackwell hangs on 7.0.6-2-pve (workaround 6.17.13-13-pve), and an AMD IOMMU IVMD bug on 7.0.14-30-pve after a BIOS update.
- **verdict:** unverifiable
- **corrected_claim:** These are forum-only reports from after mid-2026 and could not be checked. Kernel pinning and re-running the 5-reboot test after updates are sensible whatever the outcome.
- **evidence:** No access to the Proxmox forum or Red Hat Bugzilla.

**sources:**

- https://forum.proxmox.com/posts/856950/ (cited; not opened)
- https://bugzilla.redhat.com/show_bug.cgi?id=2559096 (cited; not opened)


### 35. Puget sells Threadripper PRO towers and a convertible 5U with up to four Max-Q cards (5U from $28,701.72; $31,592.98 as configured; deployment configurations at...

- **claim:** Puget sells Threadripper PRO towers and a convertible 5U with up to four Max-Q cards (5U from $28,701.72; $31,592.98 as configured; deployment configurations at $48,952.61 and $59,894.08); four Max-Qs alone cost about $64,000 at retail.
- **verdict:** unverifiable
- **corrected_claim:** Prices unverified. The arithmetic is right (4 x $16,000 = $64,000; $65,600-80,000 at the $16,399-19,999 retail range). The '4-GPU variant' tower conflicts with the report's other Puget claim that desktops are limited to three GPUs, unless it is the 5U.
- **evidence:** Arithmetic and an internal-consistency check. pugetsystems.com was unreachable.

**sources:**

- https://www.pugetsystems.com/solutions/ai/deploy/ (cited; host unreachable this session)


### 36. Bizon lists Threadripper AI workstations from $9,076 (X5500 G2, air), $16,817 (ZX4000, water, 2 GPUs) and $20,748 (ZX5500, water, 4-7 GPUs).

- **verdict:** unverifiable
- **corrected_claim:** Not checked. These are base configurations; their RAM and GPU contents were not established, so they are not directly comparable with DIY totals.
- **evidence:** No access.

**sources:**

- https://bizon-tech.com/bizon-x5500.html (cited; not opened)


### 37. Exxact's quad-GPU Valence (VWS-135223847) tiers are $15,362.60, $24,657.60 and $44,544.50, and the RTX PRO 6000 Max-Q is a +$14,080 line item.

- **verdict:** unverifiable
- **corrected_claim:** Not checked. A '+$14,080' configurator item is a delta over the base configuration's GPU, so the comparable card price is that delta plus the value of the GPU it replaces, not the delta alone.
- **evidence:** How OEM configurators price upgrades (general knowledge).

**sources:**

- https://configurator.exxactcorp.com/configure/VWS-135223847 (cited; not opened)


### 38. BOXX APEXX T4 PRO from $20,888, T4 PRO-X from $26,357, W4 from $25,887; CDW lists a T4 Pro (9965WX, 128 GB) at $60,031.99. In the options section: base prices a...

- **claim:** BOXX APEXX T4 PRO from $20,888, T4 PRO-X from $26,357, W4 from $25,887; CDW lists a T4 Pro (9965WX, 128 GB) at $60,031.99. In the options section: base prices are about $10,000+ above a DIY platform.
- **verdict:** unverifiable
- **corrected_claim:** Prices are unverified, and the '$10,000+ above DIY' comparison is not like-for-like. It sets a Threadripper PRO prebuilt against the TRX50 DIY A. Against DIY B (TR PRO), the base-price gap is about $4,400-10,600, before accounting for what the base configurations include.
- **evidence:** $20,888 - $16,500 = $4,388; $20,888 - $10,300 = $10,588 (report's own DIY B range).

**sources:**

- https://boxx.com/systems/workstations/t-pro-class/apexx-t4p (cited; not opened)


### 39. HP Z8 Fury G6i (Xeon 600, up to four Max-Q cards): $4,500 or $7,900 base, $74,878 as reviewed; HP's store prices a Max-Q option at $12,945, below NVIDIA's $16,0...

- **claim:** HP Z8 Fury G6i (Xeon 600, up to four Max-Q cards): $4,500 or $7,900 base, $74,878 as reviewed; HP's store prices a Max-Q option at $12,945, below NVIDIA's $16,000.
- **verdict:** unverifiable
- **corrected_claim:** Not checked. The sources conflict on the base price. $12,945 is a configurator option price, probably a delta over the base GPU, so 'below NVIDIA's card price' needs the base-GPU credit added back before comparing.
- **evidence:** Methodology check.

**sources:**

- https://www.hp.com/us-en/shop/pdp/hp-z8-fury-g6i-workstation-desktop-pc-customizable-b52wlav-mb (cited; not opened)
- https://www.storagereview.com/review/hp-z8-fury-g6i-review-one-xeon-up-to-four-blackwell-gpus (cited; not opened)


### 40. Dell: the Precision 7960 is sold out; the new Pro Precision 9 GPU count is unconfirmed; the Pro Max Tower T2 with an RTX PRO 6000 configured for less than the c...

- **claim:** Dell: the Precision 7960 is sold out; the new Pro Precision 9 GPU count is unconfirmed; the Pro Max Tower T2 with an RTX PRO 6000 configured for less than the card's retail price ($15,550 option; $16,780 after coupon; $13,395.42 for one buyer's 29 Oct 2026 order). In the options section: buying a T2 is the cheapest way to obtain an RTX PRO 6000 for a DIY build.
- **verdict:** unverifiable
- **corrected_claim:** Not checked. The $13,395.42 order is a single anecdote. If the T2 is bought to harvest the card, the warranty and support cover the Dell system, not a loose card moved to another machine. Weigh that, plus reselling the rest of the T2, before calling it the cheapest route.
- **evidence:** Methodology and warranty-scope check (general knowledge).

**sources:**

- https://www.techradar.com/pro/bizarre-dell-pro-max-tower-t2-workstation-pricing-quirk-makes-it-cheaper-than-the-nvidia-blackwell-gpu-inside-it (cited; not opened)


### 41. Lenovo ThinkStation P8 with one RTX PRO 6000 lists at $18,848.93 (9945WX, 32 GB), $39,462.66 (9955WX, 256 GB) and $45,251+ (9995WX).

- **verdict:** unverifiable
- **corrected_claim:** Not checked. These are undated reseller list prices.
- **evidence:** No access.

**sources:**

- https://www.monitors.com/products/lenovo-p8-9945wx-32gb-nvidia-rtx-pro-6000-blackwell (cited; not opened)


### 42. Supermicro SYS-551A-T (W790, up to four double-width GPUs) from $4,705.75-7,063.68; SYS-751GE-TNRT from $28,558.33.

- **verdict:** unverifiable
- **corrected_claim:** Not checked. That the 551A-T uses the previous-generation W790 platform matches my knowledge.
- **evidence:** No access.

**sources:**

- https://store.supermicro.com/us_en/supermicro-superworkstation-full-tower-sys-551a-t.html (cited; not opened)


### 43. Lambda's Vector workstation line was reportedly discontinued (single eBay listing).

- **verdict:** unverifiable
- **corrected_claim:** Unconfirmed, as the report says. Do not rely on it.
- **evidence:** No access.

**sources:**

- https://www.ebay.com/itm/206691103606 (cited; not opened)


### 44. NVIDIA DGX Spark (GB10, ARM, 128 GB unified memory) is not a better fit: no Proxmox, no GPU passthrough, low memory bandwidth, and the governor and sandbox woul...

- **claim:** NVIDIA DGX Spark (GB10, ARM, 128 GB unified memory) is not a better fit: no Proxmox, no GPU passthrough, low memory bandwidth, and the governor and sandbox would need a separate x86 box.
- **verdict:** confirmed
- **corrected_claim:** As stated. GB10 is a 20-core Arm chip with 128 GB of LPDDR5x at about 273 GB/s, and Proxmox VE is x86-64 only. DGX Station memory is up to 784 GB (288 GB HBM3e + 496 GB LPDDR5X); about 748 GB is the figure for 252 GB-HBM configurations.
- **evidence:** Knowledge to mid-2026 of NVIDIA's DGX Spark and DGX Station specs; not re-fetched.

**sources:**

- https://forums.developer.nvidia.com/t/2-23-2026-price-change-announcement/361713 (cited; not opened)


### 45. DGX Spark price: $3,999, then $4,699 from 23 Feb 2026, then about $6,000-6,950 in Oct 2026. DGX Station GB300 about $85,000-99,999 from partners and $160,195 at...

- **claim:** DGX Spark price: $3,999, then $4,699 from 23 Feb 2026, then about $6,000-6,950 in Oct 2026. DGX Station GB300 about $85,000-99,999 from partners and $160,195 at Dell (8 Nov 2026).
- **verdict:** unverifiable
- **corrected_claim:** The $3,999 launch price (Oct 2025) matches my knowledge, and $4,699 is +17.5%, consistent with the cited '18%' headline. The October 2026 range rests on a Medium post, and the Station prices were not checked.
- **evidence:** 3,999 x 1.175 = 4,699.

**sources:**

- https://www.tomshardware.com/desktops/mini-pcs/nvidia-dgx-spark-gets-18-percent-price-increase-as-memory-shortages-bite-founders-edition-now-usd4-699-up-from-usd3-999 (cited; not opened)


### 46. GPU specs used throughout: RTX PRO 6000 Blackwell 96 GB (Workstation Edition 600 W open-air, Max-Q 300 W blower), RTX PRO 5000 48 GB 300 W 2-slot, RTX PRO 4500 ...

- **claim:** GPU specs used throughout: RTX PRO 6000 Blackwell 96 GB (Workstation Edition 600 W open-air, Max-Q 300 W blower), RTX PRO 5000 48 GB 300 W 2-slot, RTX PRO 4500 32 GB 200 W 2-slot, and the RTX 5090 32 GB as a '600 W' card.
- **verdict:** corrected
- **corrected_claim:** These match NVIDIA's published specs as of mid-2026, with one small fix: the RTX 5090 is rated 575 W total graphics power, not 600 W. The RTX PRO 6000 Workstation Edition is the 600 W card.
- **evidence:** Knowledge to mid-2026; NVIDIA pages not re-opened.

**sources:**

- https://www.nvidia.com (product pages; not reachable this session)


### 47. GPU prices: RTX PRO 6000 $16,000 on NVIDIA's US marketplace since Aug 2026 (from $13,250 in June) and $16,399-19,999 at retail in Dec 2026; RTX PRO 5000 from $7...

- **claim:** GPU prices: RTX PRO 6000 $16,000 on NVIDIA's US marketplace since Aug 2026 (from $13,250 in June) and $16,399-19,999 at retail in Dec 2026; RTX PRO 5000 from $7,875; RTX PRO 4500 about $4,199; RTX 5090 about $6,400-9,400 street; system makers' GPU line items lower (HP $12,945, Exxact +$14,080, Dell $15,550).
- **verdict:** unverifiable
- **corrected_claim:** Not checked live. The RTX 5090 range conflicts with the project's own December 2026 record. PLAN.md section 1 lists the 5090 at about $4,000, and docs/research/web-searches/README.md cites about $3,900-4,400 street (Aug 2026), calling an about $8,800 listing an outlier. The GPU lens must reconcile this. OEM 'line items' are configurator deltas, not standalone card prices.
- **evidence:** PLAN.md lines 43-49; web-searches README line 56.

**sources:**

- /home/user/selflearning/docs/PLAN.md
- /home/user/selflearning/docs/research/web-searches/README.md
- https://www.ghacks.net/2026/08/14/nvidia-raises-rtx-pro-6000-blackwell-price-to-16000-more-than-double-its-launch-price/ (cited; not opened)


### 48. Running cost: at EIA's 2026 US average of 18.2 c/kWh, an average draw of 300/500/700 W costs about $480/$800/$1,120 a year, and a 1,160 W peak gives off about 4...

- **claim:** Running cost: at EIA's 2026 US average of 18.2 c/kWh, an average draw of 300/500/700 W costs about $480/$800/$1,120 a year, and a 1,160 W peak gives off about 4,000 BTU/h.
- **verdict:** confirmed
- **corrected_claim:** The arithmetic is right. The 18.2 c/kWh rate itself was not re-checked.
- **evidence:** 0.3 x 8,760 x 0.182 = $478; 0.5 x 8,760 x 0.182 = $797; 0.7 x 8,760 x 0.182 = $1,116; 1,160 x 3.412 = 3,958 BTU/h.

**sources:**

- https://www.eia.gov/outlooks/steo/tables/pdf/7ctab.pdf (cited; not opened)


### 49. DIY A (9960X/9970X, TRX50 AI TOP, 4x32 GB RDIMM, 1,600 W PSU, 2x2 TB NVMe mirror, UPS, cooler, case) costs about $8,400-10,600 before GPUs. With GPUs: 2x RTX PR...

- **claim:** DIY A (9960X/9970X, TRX50 AI TOP, 4x32 GB RDIMM, 1,600 W PSU, 2x2 TB NVMe mirror, UPS, cooler, case) costs about $8,400-10,600 before GPUs. With GPUs: 2x RTX PRO 4500 about $16.8-19k, 2x RTX PRO 5000 about $24-26.5k, 1x RTX PRO 6000 about $24.8-27k. RAM is about 45% of the platform, and 4 slots stay free.
- **verdict:** corrected
- **corrected_claim:** With the report's own line items, the build is $8,400-10,600 only with the 9960X. With the 9970X it is about $8,900-11,450, and about $12,300 at the top with the 2x4 TB mirror the summary also suggests. The top GPU-inclusive totals become about $19.9k, $27.2k and $27.9k. Not priced: an electrician for the dedicated circuit, the PBS backup disk or NAS the plan requires, and any host-console GPU. RAM is about 45-48% of the platform. 'Four slots free' assumes 8 DIMM slots, which is unverified.
- **evidence:** Low: 1,389 + 896 + 4,048 + 560 + 701 + 450 + 150 + 200 = 8,394. 9970X low: 1,875 + 896 + 4,048 + 560 + 701 + 450 + 150 + 200 = 8,880. 9970X high: 2,404 + 1,000 + 5,116 + 740 + 1,190 + 550 + 150 + 300 = 11,450. 9960X high ($1,539): 10,585. The 4 TB mirror adds about $860. GPUs: 8,398 + 11,450 = 19,848; 15,750 + 11,450 = 27,200; 16,400 + 11,450 = 27,850.

**sources:**

- Report arithmetic (no external source)


### 50. Summary: WRX90 (about $10,300-16,500) or Xeon 600 (about $8,800-14,400) is only worth it for four GPUs at x16 or for a BMC.

- **verdict:** corrected
- **corrected_claim:** By the report's own findings, TRX50 with a Threadripper 9000 and the AI TOP already runs four GPUs at Gen5 x16, using 64 of its 80 Gen5 lanes. WRX90's real extras are a BMC (board-specific), 8 channels with up to 2 TB, more than four GPUs, and spare Gen5 lanes for NVMe or NICs once four GPUs are installed (TRX50 has about 16 left). The DIY B range itself is close: about $10,280-16,140 from its line items.
- **evidence:** This conflicts with the DIY A pros and with the 9970X/9965WX finding ('WRX90 pays off mainly for more than 4 GPUs'). DIY B: 2,899 + 1,220 + 4,048 + 560 + 701 + 450 + 150 + 250 = 10,278; 4,349 + 1,498 + 7,160 + 740 + 1,190 + 700 + 150 + 350 = 16,137.

**sources:**

- Report internal consistency (no external source)


### 51. Summary: prebuilts cost more, and none supports Proxmox passthrough.

- **verdict:** corrected
- **corrected_claim:** No vendor was found that supports Proxmox passthrough, but support and warranty terms were not researched; the report's own open questions say so. Assume it is unsupported and test passthrough within the return window. 'Cost more' is only established where base configurations are known.
- **evidence:** Internal: the report's open question on warranty and support terms.

**sources:**

- Report internal consistency (no external source)


### 52. DIY E (Ryzen 9 9950X, ProArt X870E-Creator, 128 GB (2x64 GB) UDIMM, ECC UDIMM if available) costs about $5,900-6,600 before GPUs.

- **verdict:** corrected
- **corrected_claim:** The total only works if the PSU, cooler and case cost about $550-900, which is unstated. It also prices a non-ECC consumer kit while recommending ECC UDIMM, whose price was not found. The 2x64 GB composition of the $3,145 kit is not shown in the cited repo record, and two 2x32 GB kits (about $1,900, four DIMMs, slower) would cost less. AM5 also has a host-console advantage the report misses: Ryzen 9000's iGPU.
- **evidence:** 3,145 + 560 + 701 + 500 + 450 = 5,356, so reaching $5,900 needs about $544 more; 3,145 + 740 + 701 + 600 + 500 = 5,686, so reaching $6,600 needs about $914 more. Repo record: web-searches README lines 15-16.

**sources:**

- /home/user/selflearning/docs/research/web-searches/README.md


### 53. Non-US note: on 230 V mains, a 2,000-2,200 W PSU and a 3-4 GPU build run from an ordinary outlet.

- **verdict:** corrected
- **corrected_claim:** True for the UK (13 A plugs, about 3 kW) and most of continental Europe (16 A Schuko, about 3.7 kW). Not true for Australia and New Zealand, where standard outlets are 10 A (about 2.3 kW) and a 2,200 W PSU at full load draws about 2.4 kW. Japan is 100 V (about 1.5 kW from a 15 A outlet), which is tighter than the US. Since the user's country is unknown, state this.
- **evidence:** 2,200/0.92 = 2,391 W. National plug ratings from general knowledge.

**sources:**

- General electrical-standards knowledge (no page opened)


### 54. Large-BAR 96 GB cards may need a bigger OVMF 64-bit MMIO window in the brain VM (general knowledge, not verified; test at M0).

- **verdict:** confirmed
- **corrected_claim:** This is plausible and a known Proxmox practice. Large-BAR GPUs in OVMF guests have needed a larger 64-bit MMIO window, set for example with args: -fw_cfg name=opt/ovmf/X-PciMmio64Mb,string=<MB>; newer OVMF builds size the window from the guest's physical address bits. With two 96 GB cards the window must hold both BARs. Keep it as an M0 test. The repo's kit already requires Above 4G decoding and Resizable BAR, and inventory reads the BAR size.
- **evidence:** Knowledge to mid-2026; infra/proxmox/README.md lines 76-77; infra/proxmox/lib/inventory.py (parse_rebar_max_gb).

**sources:**

- /home/user/selflearning/infra/proxmox/README.md
- /home/user/selflearning/infra/proxmox/lib/inventory.py



## missed_points

- MIG is not discussed, though the brief asked for it and the repo never mentions it. NVIDIA lists Multi-Instance GPU for the RTX PRO 6000 Blackwell (up to 4 x 24 GB) and, as I recall, the RTX PRO 5000 Blackwell (up to 2 instances); the GeForce RTX 5090 has no MIG. With the whole card passed through to the brain VM, MIG could split one 96 GB card into 2 x 48 GB, one slice serving and one training. That would give the plan's two-GPU tier (no sleep downtime) with one card, at roughly half the compute per slice. Verify at M0 before relying on it: MIG mode inside a VFIO guest needs a GPU reset, which interacts with the Blackwell FLR bug; the workstation editions may need a display-mode change first; and llama.cpp and Unsloth must run on MIG devices.
- Threadripper, TR PRO, EPYC and Xeon 600 have no iGPU, and the recommended Gigabyte TRX50 AI TOP has no BMC. Once vfio claims the NVIDIA cards, the host has no local console. The repo kit already warns about this (infra/proxmox/README.md lines 78-84; setup-vfio.sh boot_vga warning). It matters most during the FLR host hang the report calls the top risk. A BMC board (WRX90E-SAGE SE, ASRock Rack) or AM5's iGPU avoids it; on TRX50 a small extra host GPU costs a slot. The report should weigh this when it picks the board.
- Used previous-generation platforms with DDR4 RDIMM were not considered: SP3 EPYC 7002/7003 on BMC boards such as the ASRock Rack ROMED8-2T, or WRX80. By the report's own NEMIX figure (DDR5 is about 3.8x DDR4 per GB), 128 GB of DDR4 RDIMM would cost roughly $1,100-1,350 instead of $4,050-5,100 (estimate). Gen4 x16 per GPU equals Gen5 x8 for Gen5 cards. The catches: used parts without warranty, PCIe 4.0, older CPUs and idle power.
- 12V-2x6 connector heating and melting with 600 W-class cards (widely reported for the RTX 5090 in 2025) is not mentioned. It matters for unattended nightly training at full power. 300 W cards, power caps of about 400-450 W, careful seating and no adapters all reduce the risk.
- Costs left out of the budget: an electrician for a dedicated 20 A or 240 V circuit; the PBS backup disk or NAS the plan requires; and the network management card or switched PDU needed to power-cycle a hung host remotely. A USB-only UPS managed by the hung host itself cannot do it. The repo already sets 'Restore on AC power loss = power on', which remote power-cycling needs.
- UPS sizing ignores GPU power transients, which can trip a UPS on overload while it runs on battery. It also rests on the unresolved PR1500LCD rating (1,500 W vs 1,050 W).
- Plan duty cycle: daytime practice may use up to 70% of the GPU (PLAN.md line 204), and nights run 4.5-7 h of GPU work. Heat, noise and electricity should assume more than 'bursty serving'.
- OEM configurator GPU prices (HP $12,945, Exxact +$14,080, Dell $15,550) are upgrade deltas over a base GPU, not standalone card prices. They need the base-GPU credit added back before comparing with retail.
- Threadripper 9000 on TRX50 boards first built for Threadripper 7000 needs a compatible BIOS. Check that the board ships with one or supports BIOS flashback without a CPU.
- Filling all 8 DIMM slots on a 4-channel TRX50 board means 2 DIMMs per channel, which lowers memory speed. This is minor for GPU work, but the '256 GB growth path' carries it.
- The RTX 5090 price in this report ($6,400-9,400) conflicts with the repo's own record (about $4,000 in PLAN.md; $3,900-4,400 street in the web-searches README) and must be reconciled before the plan is rewritten.
- Japan (100 V) and Australia/New Zealand (10 A outlets) are not covered by the non-US note. Both matter while the user's country is unknown.

## overall

I could not check any price or listing against a live source in this session. The shared per-turn WebSearch budget (200) was already used up, and WebFetch failed DNS for pugetsystems.com and gigabyte.com because those hosts are outside the session's allowed network. Live verification needs a new turn, or those hosts allowed. I checked arithmetic, internal consistency, the repo's own research and plan files, and what I know up to mid-2026.

Verdict on the report: it is careful about dates and labels, and most of its arithmetic holds. Confirmed: the TRX50/WRX90 lane and channel figures, the Threadripper launch MSRPs, the US circuit math under the 80% rule, the peak-draw estimates, the running-cost figures, the 2025 Blackwell FLR passthrough bug, the DGX Spark platform-fit conclusion, and the plan cross-references.

Corrections:
- DIY A's top price is about $11,450 with the 9970X (about $12,300 with a 4 TB mirror), not $10,600.
- Following vendors' 2x-VRAM RAM rule would add about $2,000-13,000, not $4,000-12,000.
- 'Gen5 x8 = Gen4 x16' holds only for Gen5 cards.
- The 120 V PSU ceiling is about 1,600-1,700 W, and the report contradicts itself on this.
- The summary's 'WRX90 only for four GPUs at x16' contradicts its own TRX50 finding; WRX90's real extras are the BMC, 8 channels and more lanes.
- 'No prebuilt supports Proxmox' was not actually researched.
- DIY E prices a non-ECC kit while recommending ECC.
- The 230 V note fails for Australia and Japan.
- The RTX 5090 is 575 W.

Every November-December 2026 price stays unverified. The RTX 5090 range conflicts with the repo's own record.

The biggest gaps are MIG (one RTX PRO 6000 could serve and train at once), the lack of a host console on Threadripper with the no-BMC AI TOP board, used DDR4-generation platforms as a large RAM saving, the 12V-2x6 connector risk with 600 W cards, and unbudgeted electrical, backup and remote power-cycling items.

