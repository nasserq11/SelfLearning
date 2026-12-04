# Fact-check: GPUs and prices

## lens

gpus

## verdicts

### 1. RTX PRO 6000 Blackwell (96 GB) is listed at $16,000 on NVIDIA's US Marketplace (Workstation and Max-Q), out of stock. The listing rose from $13,250 (June 2026) ...

- **claim:** RTX PRO 6000 Blackwell (96 GB) is listed at $16,000 on NVIDIA's US Marketplace (Workstation and Max-Q), out of stock. The listing rose from $13,250 (June 2026) to $16,000 (reported August 2026). The 2025 launch street price was about $8,565.
- **verdict:** unverifiable
- **corrected_claim:** Reported, not independently verified: NVIDIA Marketplace lists both editions at $16,000, out of stock (seen via search on 2026-12-04). Press reports from August 2026 say this was up from $13,250 in June. The $8,565 figure was a US retailer listing in spring 2025, not an NVIDIA MSRP. Re-check marketplace.nvidia.com on the day of purchase.

**evidence:**

I could not open any source. The shared WebSearch budget was already used up at my first query, and marketplace.nvidia.com and videocardz.com do not resolve from this session. Indirect support only: (1) 16,000 / 8,565 = 1.87, which matches the cited '87% above original MSRP' headline. (2) The $8,565 listing matches my recollection of Tom's Hardware's spring-2025 report. (3) A separate search run in the planning conversation on 2-3 Dec 2026 (saved in the repo) returned a guide titled 'Best GPUs for Local LLMs in 2026: Picks From $620 to $16,000', which fits a $16,000 top card. The $13,250 June step and the stock status are unverified.


**sources:**

- https://marketplace.nvidia.com/en-us/enterprise/laptops-workstations/nvidia-rtx-pro-6000-blackwell-workstation-edition/ (DNS blocked in this session)
- https://videocardz.com/newz/nvidia-raises-rtx-pro-6000-blackwell-price-to-16000-now-87-above-original-msrp (DNS blocked)
- https://www.tomshardware.com/pc-components/gpus/nvidia-rtx-pro-6000-blackwell-gpu-is-listed-for-usd8-565-at-us-retailer-26-percent-more-expensive-than-the-last-gen-rtx-6000-ada (not opened; checker recollection)
- /home/user/selflearning/docs/research/web-searches/README.md (llamabuilds result title, search of 2-3 Dec 2026)


### 2. Summary: 'A GDDR7 memory shortage roughly doubled the price of professional cards during 2026.'

- **verdict:** corrected
- **corrected_claim:** Prices of professional Blackwell cards rose roughly 60-90% from 2025 street prices to December 2026 listings (RTX PRO 6000 about 1.87x; RTX PRO 4500 about 1.6-1.8x, using the report's own numbers). Press coverage blames memory costs. NVIDIA has given no reason, so state the cause as reported, not as fact.
- **evidence:** The report's own finding says NVIDIA gave no official reason and that coverage 'blames' GDDR7 costs, so the summary overstates the cause. Ratios from the report's figures: $8,565 to $16,000 is 1.87x; the PRO 4500's 12-month low of $2,500 to $4,100-4,600 is 1.64-1.84x. The repo's earlier search documents a broad 2026 DRAM shortage (64 GB DDR5 kits about $900-950 in November 2026). That makes the explanation plausible but does not prove it for GDDR7.

**sources:**

- https://www.igorslab.de/en/nvidia-rtx-pro-6000-blackwell-16000-dollar-96-gb-workstation-gpu-price-increase/ (not opened)
- /home/user/selflearning/docs/research/web-searches/README.md


### 3. US street prices on 1-3 Dec 2026 were about $16.3k-19k new for the RTX PRO 6000 Workstation Edition, and about $15.1k-16.7k for the Max-Q (Dell $15,137.99; Newe...

- **claim:** US street prices on 1-3 Dec 2026 were about $16.3k-19k new for the RTX PRO 6000 Workstation Edition, and about $15.1k-16.7k for the Max-Q (Dell $15,137.99; Newegg $16,499-16,699, out of stock), with no in-stock Max-Q listing dated December.
- **verdict:** unverifiable
- **corrected_claim:** Unverified asking prices, mostly from trackers and aggregators of unknown method, suggest about $15k-19k. The report's own evidence also shows lower listings: PNY Workstation Edition on NVIDIA Marketplace at $14,079.99 (out of stock), and B&H at $15,499 in August 2026. Treat these as asking prices, not transaction prices. No in-stock December price for the Max-Q is confirmed.
- **evidence:** None of the cited pages could be opened. There is an internal tension: one aggregator says the card is 'in stock at 35 retailers', while the report elsewhere calls it scarce and out of stock at NVIDIA, so aggregator stock flags look unreliable. The report itself says most Max-Q listing dates are not stated.

**sources:**

- https://gpuprix.com/us/gpus/rtx-pro-6000-blackwell (not opened)
- https://vramglass.com/gpu/rtx-pro-6000-blackwell (not opened)
- https://www.dell.com/en-us/shop/p/APD/AD335655/ (not opened)
- https://www.newegg.com/p/pl?d=rtx+6000+pro (not opened)


### 4. RTX PRO 6000 Workstation and Max-Q specs: 96 GB GDDR7 with ECC, 1,792 GB/s; 600 W double flow-through versus 300 W blower, both dual-slot; MIG up to 4 (4x24, 2x...

- **claim:** RTX PRO 6000 Workstation and Max-Q specs: 96 GB GDDR7 with ECC, 1,792 GB/s; 600 W double flow-through versus 300 W blower, both dual-slot; MIG up to 4 (4x24, 2x48 or 1x96 GB); no NVLink; 4,000 versus 3,511 AI TOPS; about 125 TFLOPS FP32.
- **verdict:** confirmed
- **corrected_claim:** Correct as stated.
- **evidence:** These match NVIDIA's 2025 product pages and datasheet as I know them. GB202 with 24,064 CUDA cores. 96 GB GDDR7 with ECC on a 512-bit bus at 28 Gbps, which gives 1,792 GB/s, on both editions. Workstation Edition 600 W double flow-through; Max-Q 300 W blower; both dual-slot PCIe 5.0 x16. MIG up to four instances. No RTX PRO Blackwell card has NVLink. AI TOPS are FP4 with sparsity. I could not re-open the pages because www.nvidia.com does not resolve here.

**sources:**

- https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/rtx-pro-6000/ (checker knowledge; not re-opened)
- https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/rtx-pro-6000-max-q/ (checker knowledge; not re-opened)


### 5. PRO cards most likely run bf16 at full rate: about 504 TFLOPS dense (Workstation Edition) and 439 (Max-Q), against 209.5 on the RTX 5090. A measured 8192x8192 b...

- **claim:** PRO cards most likely run bf16 at full rate: about 504 TFLOPS dense (Workstation Edition) and 439 (Max-Q), against 209.5 on the RTX 5090. A measured 8192x8192 bf16 matmul gave about 534 versus 235 TFLOP/s.
- **verdict:** unverifiable
- **corrected_claim:** The 504 / 439 TFLOPS dense bf16 figures hold only if RTX PRO Blackwell runs FP32 accumulate at full rate. That is likely but I could not confirm it from an NVIDIA document. Drop the unsourced 534 versus 235 TFLOP/s matmul figure.
- **evidence:** The arithmetic is consistent: dense bf16 equals the AI TOPS figure divided by 8 (3,511 / 8 = 438.9; 503.8 x 8 = 4,030, which NVIDIA rounds to 4,000). Precedent points to full rate on pro cards: the AD102-based L40S lists 362 TFLOPS dense bf16, against 165.2 for the GeForce RTX 4090. I could not open the RTX PRO Blackwell whitepaper, and the report itself says spec sites disagree. Training-speed estimates that rely on a 2.4x bf16 lead over the 5090 should wait for the week-1 benchmark.

**sources:**

- https://eurokommerz.at/blog/rtx-pro-6000-vs-rtx-5090/ (not opened)
- https://hmc-tech.com/gpus/nvidia-rtx-pro-6000-blackwell (not opened)
- https://www.nvidia.com/en-us/data-center/l40s/ (checker knowledge; not re-opened)


### 6. For 2-4 cards in one case, the Max-Q is the right RTX PRO 6000. NVIDIA positions it for up to four GPUs per workstation, and the 600 W flow-through Workstation ...

- **claim:** For 2-4 cards in one case, the Max-Q is the right RTX PRO 6000. NVIDIA positions it for up to four GPUs per workstation, and the 600 W flow-through Workstation Edition for single-GPU systems. A vendor test found four 600 W cards at about 89-90 C with no margin.
- **verdict:** confirmed
- **corrected_claim:** NVIDIA positions the 300 W Max-Q for multi-GPU workstations of up to four cards, and the flow-through 600 W card exhausts part of its heat into the case. I did not re-check the 'single-GPU' wording for the Workstation Edition, the VRLA Tech thermal test (from a vendor) or the Level1Techs anecdote.
- **evidence:** The up-to-four-GPU positioning of the Max-Q matches my knowledge of NVIDIA's 2025 RTX PRO 6000 family page. The airflow difference between a blower and a flow-through cooler follows from the cooler designs. The VRLA and Level1Techs pages were not opened.

**sources:**

- https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/rtx-pro-6000-family/ (DNS blocked; checker knowledge)
- https://vrlatech.com/4x-rtx-pro-6000-max-q-vs-workstation-edition-thermal-test/ (not opened)


### 7. The Max-Q gives up about 5-23% performance for half the power. The datasheet gap is about 12%. One blog reports about 10-15% slower decode at 300 W.

- **verdict:** unverifiable
- **corrected_claim:** The datasheet compute gap is 12% (3,511 versus 4,000 AI TOPS). Puget's 5-23% covers content-creation apps, not LLM training. Both editions have the same 1,792 GB/s, so memory-bound LLM decode should lose less than compute-bound training. The 10-15% decode figure comes from one blog and is unverified. There is no measured LoRA comparison.
- **evidence:** Arithmetic confirmed: 1 - 3,511/4,000 = 12.2%. The Puget, Skorppio and OpenClawDC pages were not opened.

**sources:**

- https://www.pugetsystems.com/labs/articles/nvidia-rtx-pro-6000-blackwell-max-q-vs-workstation-for-content-creation/ (not opened)
- https://skorppio.com/blog/max-q-gpus-smarter-power-for-ai-and-rendering (not opened)


### 8. Noise: a single 600 W Workstation Edition is about as quiet as an RTX 5090 Founders Edition (about 1 dBA louder, about 32.5 dBA in Gamers Nexus's setup). No dBA...

- **claim:** Noise: a single 600 W Workstation Edition is about as quiet as an RTX 5090 Founders Edition (about 1 dBA louder, about 32.5 dBA in Gamers Nexus's setup). No dBA figure is published for the Max-Q blower.
- **verdict:** unverifiable
- **corrected_claim:** Unverified; it comes from a third-party recap of a Gamers Nexus video. The report has no measured noise figure for any of the blower cards it recommends (Max-Q, PRO 5000, PRO 4500), so the noise of 2-4 blowers running all night is still unknown.
- **evidence:** Neither the Gamers Nexus page nor the recap was opened. The report itself rates this finding low confidence.

**sources:**

- https://gamersnexus.net/gpus/nvidia-rtx-pro-6000-blackwell-benchmarks-tear-down-thermals-gaming-llm-acoustic-tests (not opened)
- https://recapio.com/digest/nvidia-rtx-pro-6000-blackwell-benchmarks-tear-down-thermals-gaming-llm-acoustic-tests-by-gamers-nexu (not opened)


### 9. RTX PRO 6000 Server Edition: passive cooling, up to 600 W (configurable), 1,597 GB/s, MIG up to four instances.

- **verdict:** confirmed
- **corrected_claim:** Correct as stated. I did not re-check PNY's cable-strapping power modes (600 W or 450 W, 300 W minimum).
- **evidence:** Matches my knowledge of NVIDIA's 2025 Server Edition page: a passive dual-slot card, maximum power up to 600 W (configurable), 1,597 GB/s (a lower memory clock than the Workstation Edition), MIG up to 4. Not re-opened.

**sources:**

- https://www.nvidia.com/en-us/data-center/rtx-pro-6000-blackwell-server-edition/ (checker knowledge; not re-opened)
- https://www.pny.com/en-eu/File%20Library/Professional/RTX-PRO-6000-Server-Product-Brief.pdf (not opened)


### 10. Only the Server Editions support vGPU; the Workstation and Max-Q editions do not.

- **verdict:** unverifiable
- **corrected_claim:** This comes from NVIDIA's vGPU documentation but I could not re-check it. On the RTX PRO 6000, vGPU is supported on the Server Edition (vGPU 19.0 or later). Check NVIDIA's current list of vGPU-supported GPUs before relying on this either way, because earlier workstation cards (RTX 6000 Ada, RTX A6000) did support vGPU in display-off mode.
- **evidence:** docs.nvidia.com was not opened: the search budget was used up, and I stopped fetching after four hosts failed to resolve. I recall vGPU 19.0 adding the RTX PRO 6000 Blackwell Server Edition, but I cannot confirm that the workstation editions are excluded.

**sources:**

- https://docs.nvidia.com/vgpu/sizing/virtual-workstation/latest/gpus-vws.html (not opened)


### 11. The RTX PRO 6000 Server Edition costs about $18.9k-21k: Gatewell $19,500-20,500 at 20+ units (8 Oct 2026), The Server Store $18,899.99 (undated), eBay from $20,...

- **claim:** The RTX PRO 6000 Server Edition costs about $18.9k-21k: Gatewell $19,500-20,500 at 20+ units (8 Oct 2026), The Server Store $18,899.99 (undated), eBay from $20,999 (Nov 2026).
- **verdict:** unverifiable
- **corrected_claim:** Unverified. One source is a quote for 20+ units and another is undated, so neither is a single-unit December 2026 price.
- **evidence:** None of the pages could be opened.

**sources:**

- https://gatewellusa.com/ai-compute/p/nvidia-rtx-pro-6000-blackwell-se (not opened)
- https://www.theserverstore.com/nvidia-rtx-pro-6000-blackwell-server-edition-96gb (not opened)


### 12. RTX PRO 5000 Blackwell 48 GB: GDDR7 with ECC, 384-bit, 1,344 GB/s, 300 W blower, MIG 2x24 GB. A 72 GB version has the same bandwidth and power; whether its MIG ...

- **claim:** RTX PRO 5000 Blackwell 48 GB: GDDR7 with ECC, 384-bit, 1,344 GB/s, 300 W blower, MIG 2x24 GB. A 72 GB version has the same bandwidth and power; whether its MIG works is disputed.
- **verdict:** confirmed
- **corrected_claim:** The 48 GB specs are correct as stated. The 72 GB version exists (announced around late 2025) with the same 1,344 GB/s and 300 W. Whether MIG works on the 72 GB card is unverified: PNY says 2x36 GB, while one forum report says 'Not Supported'.
- **evidence:** From my knowledge of NVIDIA's 2025 datasheet: 384-bit at 28 Gbps gives 1,344 GB/s; 48 GB is 24 x 2 GB GDDR7 in clamshell and 72 GB is 24 x 3 GB; 300 W blower; MIG up to 2. The forum thread and the PNY page were not opened.

**sources:**

- https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/rtx-pro-5000/ (checker knowledge; not re-opened)
- https://forums.developer.nvidia.com/t/rtx-pro-5000-blackwell-72gb-mig-cannot-be-enabled-not-supported-but-48gb-works-fine-on-the-same-system/368392 (not opened)


### 13. RTX PRO 5000 prices: 48 GB about $7.2-7.9k (Newegg $7,199.99, price change on 27 Nov 2026); 72 GB about $8.6-12k (Empowered PC $8,599; B&H $11,999, out of stock...

- **claim:** RTX PRO 5000 prices: 48 GB about $7.2-7.9k (Newegg $7,199.99, price change on 27 Nov 2026); 72 GB about $8.6-12k (Empowered PC $8,599; B&H $11,999, out of stock).
- **verdict:** unverifiable
- **corrected_claim:** Unverified December 2026 listings. For scale, I recall the 48 GB card selling for about $4.5k in 2025, so $7.2-7.9k would be about 1.6-1.75x. The 72 GB spread ($8.6k to $12k) is wide enough that tier totals built on the low end may not be achievable.
- **evidence:** No page could be opened. Empowered PC is a small system integrator, and the B&H listing shows out of stock.

**sources:**

- https://pricehistory.app/p/nvidia-rtx-pro-5000-blackwell-graphics-card-C0K0omQ2 (not opened)
- https://empoweredpc.com/products/nvidia-rtx-pro-5000-blackwell-72gb-graphics-card (not opened)
- https://www.bhphotovideo.com/c/product/1980031-REG/pny_vcnrtxpro5000b72_pb_nvidia_rtx_pro_5000.html (not opened)


### 14. RTX PRO 4500 Blackwell: 32 GB GDDR7 with ECC, 256-bit, 896 GB/s, 200 W blower; rated 1,617 AI TOPS, so about 200 TFLOPS bf16 dense (derived).

- **verdict:** confirmed
- **corrected_claim:** Memory, bandwidth, power and blower cooling are correct. The AI TOPS figure may be about 1,687 rather than 1,617 (my recollection, low confidence). Either way, dense bf16 is about 200-210 TFLOPS if FP32 accumulate runs at full rate.
- **evidence:** 256-bit at 28 Gbps gives 896 GB/s, and 32 GB is 16 x 2 GB in clamshell. 200 W dual-slot blower, per NVIDIA's 2025 pages as I know them. Not re-opened.

**sources:**

- https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/rtx-pro-4500/ (checker knowledge; not re-opened)


### 15. The RTX PRO 4500 costs about $4.1k-4.6k new (12-month low $2,500). Exxact measured 2,777 tokens/s per card for Llama-3.1-8B LoRA, and 10,717 tokens/s on four ca...

- **claim:** The RTX PRO 4500 costs about $4.1k-4.6k new (12-month low $2,500). Exxact measured 2,777 tokens/s per card for Llama-3.1-8B LoRA, and 10,717 tokens/s on four cards (3.86x).
- **verdict:** unverifiable
- **corrected_claim:** Both the price and the benchmark are unverified. The Exxact numbers are HF Transformers with DDP on Llama-3.1-8B, not Unsloth on Qwen3.5 at 2k-8k tokens. Multi-GPU scaling does not matter for the plan's layout, where one GPU serves and the other trains.
- **evidence:** The trackers and the Exxact page were not opened.

**sources:**

- https://www.exxactcorp.com/blog/benchmark/lora-fine-tuning-benchmark-on-nvidia-gpus (not opened)
- https://gpuprix.com/us/gpus/rtx-pro-4500-blackwell (not opened)


### 16. RTX PRO 4000 Blackwell: 24 GB, 672 GB/s, 140-145 W, single-slot. Last seen at about $1.5k-2k (undated).

- **verdict:** confirmed
- **corrected_claim:** The specs are correct: 24 GB GDDR7 with ECC, 192-bit, 672 GB/s, about 140 W, single slot. The $1.5-2k price is a 2025-era level and should not appear in December 2026 tables without a dated listing.
- **evidence:** 192-bit at 28 Gbps gives 672 GB/s. 140 W single-slot per NVIDIA's 2025 page as I know it. The CDW listing was not opened.

**sources:**

- https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/rtx-pro-4000/ (checker knowledge; not re-opened)
- https://www.cdw.com/product/pnv-nvidia-rtx-pro4000-blackwell-gpu/8388913 (not opened)


### 17. The only new workstation card of 2026 is the RTX PRO 5500 Blackwell: 84 GB GDDR7 with ECC, 1,398 GB/s, 21,760 CUDA cores, 600 W, MIG 2x42 GB. Listed at $17,999 ...

- **claim:** The only new workstation card of 2026 is the RTX PRO 5500 Blackwell: 84 GB GDDR7 with ECC, 1,398 GB/s, 21,760 CUDA cores, 600 W, MIG 2x42 GB. Listed at $17,999 MSRP (SHI) to $20,238; launched in Japan around 18 Nov 2026.
- **verdict:** unverifiable
- **corrected_claim:** Reported but unverified: an 84 GB, 600 W RTX PRO 5500 Blackwell listed at about $18k-20k. 'The only new 2026 workstation card' is a strong negative claim that was not checked.
- **evidence:** This is after my knowledge cutoff, and no page could be opened. The specs are internally plausible: 84 GB is 28 x 3 GB in clamshell on a 448-bit bus; 448-bit at about 25 Gbps gives about 1,400 GB/s; 21,760 cores is the RTX 5090's GB202 configuration. The 'only new card' framing depends on dates, since I recall the RTX PRO 5000 72 GB reaching general availability around the turn of 2025/2026.

**sources:**

- https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/rtx-pro-5500/ (DNS blocked)
- https://videocardz.com/newz/nvidia-rtx-pro-5500-blackwell-appears-at-17999-msrp-higher-than-rtx-pro-6000 (DNS blocked)
- https://www.techpowerup.com/gpu-specs/rtx-pro-5500-blackwell-workstation.c4449 (not opened)


### 18. The RTX 5090 (32 GB) sells for about $6.5k-7.3k new in the US (cheapest $6,499 at Newegg; Amazon $7,299.99 on 3 Dec 2026) and $6.0k-7.2k used. MSRP $1,999. NVID...

- **claim:** The RTX 5090 (32 GB) sells for about $6.5k-7.3k new in the US (cheapest $6,499 at Newegg; Amazon $7,299.99 on 3 Dec 2026) and $6.0k-7.2k used. MSRP $1,999. NVIDIA says supply is constrained but the card is not discontinued.
- **verdict:** unverifiable
- **corrected_claim:** The $1,999 MSRP is correct. The $6.5k-7.3k street price is unverified and conflicts with the project's own earlier search, which found about $3.9k-4.4k street (August 2026) and about $4,300, and called an $8,800 Amazon listing an outlier. Open retailer pages directly before changing the '~$4,000' in PLAN.md.
- **evidence:** tomshardware.com, thundercompute.com and the trackers could not be opened, and the researcher could not open Tom's Hardware either. The repo's 2-3 Dec 2026 search results (docs/research/web-searches/README.md) point lower, though those figures were undated or from August. A 50-70% rise from August to December is possible but not shown. The Jeff Fisher statement is second-hand.

**sources:**

- https://www.tomshardware.com/pc-components/gpus/lowest-gpu-prices-tracking (not opened)
- https://videocardprices.com/card/nvidia-rtx-5090/ (not opened)
- /home/user/selflearning/docs/research/web-searches/README.md
- /home/user/selflearning/docs/PLAN.md (section 1 price table)


### 19. RTX 5090 specs: 32 GB, 1,792 GB/s, 575 W; bf16 209.5 TFLOPS dense with FP32 accumulate (419 with FP16 accumulate).

- **verdict:** corrected
- **corrected_claim:** 32 GB GDDR7, 1,792 GB/s, 575 W. BF16 (and FP16 with FP32 accumulate) is 209.5 TFLOPS dense. The 419 TFLOPS figure is for FP16 with FP16 accumulate. BF16 has no FP16-accumulate mode, and training uses FP32 accumulate.
- **evidence:** NVIDIA's 2025 RTX Blackwell architecture whitepaper, as I know it, lists the RTX 5090 at 419 dense for FP16 Tensor with FP16 accumulate and 209.5 dense for FP16/BF16 with FP32 accumulate.

**sources:**

- NVIDIA RTX Blackwell GPU Architecture whitepaper, 2025 (checker knowledge; not re-opened)


### 20. GeForce cards run FP16/bf16 with FP32 accumulate at half rate, and NVIDIA does not support P2P on them. Patched open kernel modules (tinygrad, aikitoria) enable...

- **claim:** GeForce cards run FP16/bf16 with FP32 accumulate at half rate, and NVIDIA does not support P2P on them. Patched open kernel modules (tinygrad, aikitoria) enable BAR1 P2P.
- **verdict:** confirmed
- **corrected_claim:** Correct as stated.
- **evidence:** The half-rate FP32 accumulate on GeForce is in NVIDIA's Ada and Blackwell whitepapers (RTX 4090: 165.2 versus 330.3 TFLOPS; RTX 5090: 209.5 versus 419). P2P is disabled on GeForce RTX 40 and 50 cards; tinygrad's patched open-gpu-kernel-modules (2024) re-enabled it on the 4090 through BAR1. This is from my knowledge; the forum pages were not re-opened.

**sources:**

- https://forums.developer.nvidia.com/t/p2p-issue-using-two-rtx-5090-gpus/326776 (not opened)
- NVIDIA Ada and RTX Blackwell architecture whitepapers (checker knowledge)


### 21. Community 'gpu-unlock' modules, reported in November 2026, double the FP32-accumulate tensor rate on RTX 30/40 cards (4090 bf16: 165.5 to 330.6 TFLOPS). This is...

- **claim:** Community 'gpu-unlock' modules, reported in November 2026, double the FP32-accumulate tensor rate on RTX 30/40 cards (4090 bf16: 165.5 to 330.6 TFLOPS). This is not possible on RTX 50.
- **verdict:** unverifiable
- **corrected_claim:** An unverified community report. It should not appear in the buying guide as a fact or as a reason to prefer RTX 30/40 cards.
- **evidence:** This is after my cutoff, and neither cited page was opened. Doubling tensor throughput through a driver change is an extraordinary claim that needs reproducible benchmarks. The report already says such hacks do not suit this machine.

**sources:**

- https://hwbusters.com/news/rtx-4090-tensor-unlock-doubles-fp16-throughput-on-linux-and-ampere-cards-gain-up-to-80/ (not opened)
- https://pbxscience.com/gpu-unlock-doubles-tensor-core-speed-on-rtx-30-and-40-series-while-blackwell-relies-on-a-different-security-design/ (not opened)


### 22. A used RTX 4090 sells for about $2.7k on eBay (90-day sold median $2,706); the asking-price median was $3,341 in November 2026.

- **verdict:** unverifiable
- **corrected_claim:** Unverified data from a sold-price aggregator. Asking prices are higher, about $3.1k-3.3k.
- **evidence:** pcprice.watch, dealhunter and GPU Dojo were not opened.

**sources:**

- https://www.pcprice.watch/gpu-buying-guide/rtx-4090-price-used-and-specs (not opened)
- https://dealhunter.io/prices/rtx-4090 (not opened)


### 23. RTX 4090 specs: 24 GB, 1,008 GB/s, 450 W, bf16 165.2 TFLOPS dense with FP32 accumulate, FP8 660.6 dense.

- **verdict:** corrected
- **corrected_claim:** 24 GB GDDR6X, 1,008 GB/s, 450 W, BF16 165.2 TFLOPS dense (FP32 accumulate). FP8 is 660.6 TFLOPS dense with FP16 accumulate and 330.3 with FP32 accumulate.
- **evidence:** From my knowledge of the NVIDIA Ada Lovelace whitepaper appendix: the 4090 lists FP8 at 660.6/1,321.2 TFLOPS with FP16 accumulate and 330.3/660.6 with FP32 accumulate (dense/sparse).

**sources:**

- NVIDIA Ada Lovelace GPU Architecture whitepaper (checker knowledge; not re-opened)


### 24. A used RTX 3090 now sells for about $1.6k-1.7k on eBay (sold medians), above the plan's $900-1,400. Specs: 24 GB, 936 GB/s, 350 W, 71 TFLOPS FP16 with FP32 accu...

- **claim:** A used RTX 3090 now sells for about $1.6k-1.7k on eBay (sold medians), above the plan's $900-1,400. Specs: 24 GB, 936 GB/s, 350 W, 71 TFLOPS FP16 with FP32 accumulate, no FP8, 2-way NVLink.
- **verdict:** unverifiable
- **corrected_claim:** The specs are correct. The $1.6k-1.7k price is unverified but fits the rising trend in the project's earlier search: about $699-999 in April 2026, about $1,200-1,400 in August 2026, and an Amazon third-party listing near $2,170 in November 2026. The plan's $900-1,400 is very likely out of date.
- **evidence:** pcprice.watch and gpusold were not opened. The specs match NVIDIA's Ampere whitepaper as I know it (71 TFLOPS dense with FP32 accumulate, 142 with FP16 accumulate).

**sources:**

- https://www.pcprice.watch/gpu-buying-guide/rtx-3090-price-used-and-specs (not opened)
- https://gpusold.com/gpu/rtx-3090-24 (not opened)
- /home/user/selflearning/docs/research/web-searches/README.md


### 25. Modified 48 GB RTX 4090 blower cards cost about $3.75k-4.6k and carry no NVIDIA warranty.

- **verdict:** unverifiable
- **corrected_claim:** Prices unverified. A reworked board inherently has no NVIDIA warranty. Excluding these cards from this machine is still right.
- **evidence:** The MillionMiner and Tom's Hardware pages were not opened.

**sources:**

- https://millionminer.com/product/ai-hardware/nvidia-rtx-4090-48gb-blower (not opened)


### 26. L40S (48 GB): passive 350 W, 864 GB/s, bf16 362.05 TFLOPS dense, FP8 733 dense, no MIG, no NVLink, supports vGPU. About $6.8k-10.7k new and $6.5k-8.8k used.

- **verdict:** unverifiable
- **corrected_claim:** The specs are correct as stated (from my knowledge of NVIDIA's L40S datasheet). The prices are unverified.
- **evidence:** The datasheet lists 48 GB GDDR6 with ECC, 864 GB/s, 350 W, passive cooling, BF16 362.05 TFLOPS (733 with sparsity), FP8 733 (1,466 with sparsity), no MIG, no NVLink, vGPU supported. The price pages were not opened.

**sources:**

- https://www.nvidia.com/en-us/data-center/l40s/ (checker knowledge; not re-opened)
- https://gpudojo.com/l40s (not opened)


### 27. A100 80 GB PCIe: passive 300 W, 1,935 GB/s, bf16 312 dense, MIG 7, a 2-GPU NVLink bridge, no FP8. Used asking prices are $9.4k-17k. SXM4 modules need an HGX bas...

- **claim:** A100 80 GB PCIe: passive 300 W, 1,935 GB/s, bf16 312 dense, MIG 7, a 2-GPU NVLink bridge, no FP8. Used asking prices are $9.4k-17k. SXM4 modules need an HGX baseboard and do not fit a PCIe workstation.
- **verdict:** unverifiable
- **corrected_claim:** The specs are correct; the prices are unverified. A minor nuance: third-party SXM4-to-PCIe adapter boards exist, but they are unsupported and not suitable here, so the conclusion stands.
- **evidence:** A100 80 GB PCIe datasheet values as I know them: 1,935 GB/s, 300 W, BF16 312 dense (624 sparse), MIG up to 7, NVLink bridge at 600 GB/s for two GPUs, no FP8 (Ampere). The eBay and tracker pages were not opened.

**sources:**

- https://www.nvidia.com/en-us/data-center/a100/ (checker knowledge; not re-opened)
- https://www.ebay.com/itm/960210260306 (not opened)


### 28. H100 PCIe (80 GB) costs about $29.5k-36k new and H100 NVL (94 GB) about $31k-40k. bf16 is about 756 dense (PCIe) and 835 (NVL). The H100 PCIe TDP (300 or 350 W)...

- **claim:** H100 PCIe (80 GB) costs about $29.5k-36k new and H100 NVL (94 GB) about $31k-40k. bf16 is about 756 dense (PCIe) and 835 (NVL). The H100 PCIe TDP (300 or 350 W) was not confirmed.
- **verdict:** corrected
- **corrected_claim:** Prices unverified. Datasheet values: H100 PCIe has 80 GB, 2 TB/s, a configurable TDP of 300-350 W, and BF16 of 1,513 TFLOPS with sparsity (about 756 dense). H100 NVL has 94 GB, 3.9 TB/s, a configurable 350-400 W, BF16 of 1,671 with sparsity (about 835 dense), MIG up to 7 and a 600 GB/s NVLink bridge.
- **evidence:** NVIDIA's H100 datasheet, as I know it, gives 'Max TDP 300-350W (configurable)' for the H100 PCIe, which settles the report's open point. Its TFLOPS figures are footnoted 'with sparsity', so dense is half. The price pages were not opened.

**sources:**

- https://www.nvidia.com/en-us/data-center/h100/ (checker knowledge; not re-opened)
- https://gpudojo.com/h100-pcie (not opened)


### 29. H200 NVL (141 GB HBM3e): up to 600 W, passive, 4.8 TB/s, MIG 7 x 16.5 GB, 2- or 4-way NVLink at 900 GB/s, 1,671 TFLOPS bf16 and 3,341 FP8 (dense presumably half...

- **claim:** H200 NVL (141 GB HBM3e): up to 600 W, passive, 4.8 TB/s, MIG 7 x 16.5 GB, 2- or 4-way NVLink at 900 GB/s, 1,671 TFLOPS bf16 and 3,341 FP8 (dense presumably half). Costs about $28k-34k (CDW $33,731.99 on 17 Nov 2026).
- **verdict:** corrected
- **corrected_claim:** The specs are correct. The 1,671 and 3,341 TFLOPS datasheet figures are with sparsity, so dense is about 835 TFLOPS BF16 and about 1,671 FP8, the same compute as the H100 NVL. The prices are unverified.
- **evidence:** NVIDIA's H200 datasheet footnotes these figures 'with sparsity' (my knowledge). The CDW and aliteq pages were not opened.

**sources:**

- https://www.nvidia.com/en-us/data-center/h200/ (checker knowledge; not re-opened)
- https://aliteq.com/h200-price (not opened)


### 30. No RTX 50 Super card has shipped (delayed, CES 2027 at the earliest, and one source claims cancellation), and no Rubin-based RTX PRO card had been announced as ...

- **claim:** No RTX 50 Super card has shipped (delayed, CES 2027 at the earliest, and one source claims cancellation), and no Rubin-based RTX PRO card had been announced as of mid-2026.
- **verdict:** unverifiable
- **corrected_claim:** This fits my knowledge up to mid-2026: no RTX 50 Super at CES 2026; early-2026 reports of an indefinite delay because of memory supply; Rubin announced only as data-center products, such as Vera Rubin NVL144 and the GDDR7-based Rubin CPX. The December 2026 status and the cancellation claim are unverified.
- **evidence:** The TechPowerUp, TweakTown, Wccftech and gamegpu.com pages were not opened. As the report says, the cancellation claim has a single source.

**sources:**

- https://www.techpowerup.com/346010/no-nvidia-geforce-rtx-50-super-gpus-this-year-rtx-60-series-also-pushed-back (not opened)
- https://en.gamegpu.com/news/zhelezo/gamescom-2026-okonchatelno-podtverdila-otmenu-geforce-rtx-50-super (not opened)


### 31. DGX Station GB300 desktops cost $85k-188k and use an Arm CPU, which Proxmox VE does not support.

- **verdict:** confirmed
- **corrected_claim:** It pairs a Grace (Arm) CPU with Blackwell Ultra and about 748-784 GB of coherent memory. Proxmox VE officially supports only x86-64, so the three-VM design cannot run on it. The $85k-188k prices were not verified.
- **evidence:** From my knowledge: the DGX Station GB300 was announced at GTC 2025 with a 72-core Grace CPU, and Proxmox VE ships only for amd64 (arm64 ports are unofficial community projects). The price pages were not opened.

**sources:**

- https://www.dell.com/en-us/shop/desktop-computers/dell-pro-max-with-gb300/spd/dell-pro-max-fct6263-desktop (not opened)
- https://www.betterclaw.io/blog/dgx-station-alternative (not opened)


### 32. CloudRift found the RTX 5090 and RTX PRO 6000 unresponsive after the function-level reset (FLR) on VM shutdown or reassignment, needing a host power cycle, and ...

- **claim:** CloudRift found the RTX 5090 and RTX PRO 6000 unresponsive after the function-level reset (FLR) on VM shutdown or reassignment, needing a host power cycle, and offered a $1,000 bounty. The H100, B200 and RTX 4090 were not affected.
- **verdict:** confirmed
- **corrected_claim:** Correct in substance. I recall the CloudRift post and TechPowerUp's coverage from around August 2025 rather than September; the exact month does not matter.
- **evidence:** Matches what I know of the 2025 CloudRift bug-bounty post and TechPowerUp's article on the 'virtualization reset bug'. Neither page could be re-opened (www.cloudrift.ai does not resolve here).

**sources:**

- https://www.cloudrift.ai/blog/bug-bounty-nvidia-reset-bug (DNS blocked; checker knowledge)
- https://www.techpowerup.com/340754/nvidia-geforce-rtx-5090-and-rtx-6000-pro-plagued-by-the-virtualization-reset-bug (not opened)


### 33. Summary: 'A Linux patch to avoid FLR on these cards (April 2026) was still unmerged', where 'these cards' means the RTX 5090 and the RTX PRO 6000.

- **verdict:** corrected
- **corrected_claim:** By the report's own description, the April 2026 patch 'PCI: Avoid FLR for NVIDIA 5090 GPU' lists only GeForce RTX 5090-family device IDs (0x2b85, 0x2b87, 0x2b8c). It would not cover any RTX PRO 6000 variant (Workstation 0x2bb1, Max-Q 0x2bb4, Server 0x2bb5) or any other RTX PRO card. Whether it was merged is unverified, and it would also have to reach the Proxmox VE 9 kernel.
- **evidence:** The summary and the finding contradict each other. The RTX PRO 6000 device IDs are from my recollection of the PCI ID database; 0x2bb4 is from the report. patchew.org and lkml.iu.edu were not opened.

**sources:**

- https://patchew.org/linux/20260416070707.3242381-1-yuan.gao@ucloud.cn/ (not opened)
- https://lkml.iu.edu/2604.2/01326.html (not opened)


### 34. As of late 2026 there is no NVIDIA fix. An RTX PRO 6000 Max-Q FLR failure (around late October 2026) needed a BMC cold power cycle. Proxmox threads report FLR t...

- **claim:** As of late 2026 there is no NVIDIA fix. An RTX PRO 6000 Max-Q FLR failure (around late October 2026) needed a BMC cold power cycle. Proxmox threads report FLR timeouts on an RTX PRO 2000, 'WPR2 already up' on an RTX PRO 5000, and an RTX PRO 6000 dropping off the bus on PVE 9.1.7.
- **verdict:** unverifiable
- **corrected_claim:** Unverified forum reports from after my cutoff. If they are accurate, the reset problem spans the GB20x RTX PRO line, not just the 5090 and PRO 6000, so the RTX PRO 4500 (GB203) should also be treated as at risk until tested.
- **evidence:** None of the NVIDIA or Proxmox forum threads could be opened. Forum posts are anecdotal evidence.

**sources:**

- https://forums.developer.nvidia.com/t/rtx-pro-6000-blackwell-max-q-10de-2bb4-flr-fails-on-vfio-pci-release-after-kvm-guest-shutdown-gpu-inaccessible-until-cold-power-cycle/386790 (not opened)
- https://forum.proxmox.com/threads/rtx-pro-2000-blackwell-gb20x-passthrough-%E2%80%94-device-fails-flr-not-ready-65535ms-after-flr-giving-up.185205/ (not opened)
- https://forum.proxmox.com/threads/proxmox-9-1-7-rtx-6000-pro-drops-off-pci-bus.183213/ (not opened)


### 35. Cards before Blackwell (4090, H100) are reported unaffected. Fallback (c) lists the RTX 4090/3090, L40S and A100 as 'reported unaffected', and the $10-15k tier ...

- **claim:** Cards before Blackwell (4090, H100) are reported unaffected. Fallback (c) lists the RTX 4090/3090, L40S and A100 as 'reported unaffected', and the $10-15k tier says used 3090s and 4090s have 'no reset bug'.
- **verdict:** corrected
- **corrected_claim:** Only the GPUs CloudRift tested are reported unaffected: the RTX 4090, the H100 and the data-center Blackwell B200. For the RTX 3090, L40S and A100 this is a reasonable but untested inference, so write 'not reported affected' and keep them in the M0 reset test. Because the B200 is reportedly fine, the problem looks specific to the GB20x RTX Blackwell chips, not to Blackwell as a whole.
- **evidence:** Follows from the report's own summary of CloudRift (H100, B200 and RTX 4090 unaffected) and from my recollection of the CloudRift post.

**sources:**

- https://www.cloudrift.ai/blog/bug-bounty-nvidia-reset-bug (DNS blocked; checker knowledge)


### 36. Blackwell needs NVIDIA's open kernel modules, both on bare metal and inside VMs. Newer driver branches (595, 610, 615, 620) exist beyond the plan's R580 floor.

- **verdict:** confirmed
- **corrected_claim:** Confirmed: Blackwell requires the open kernel modules. I did not verify the specific later branches (610, 615, 620). The repo already installs the 580-server-open modules for Turing and newer.
- **evidence:** NVIDIA stated in 2024 that Grace Hopper and Blackwell are supported only by the open GPU kernel modules, and its driver README has said the same since R560 (my knowledge). infra/proxmox/README.md already selects 580-server-open for Turing and newer, calling it 'the only option for RTX 50'. The release notes for 610-620 were not opened.

**sources:**

- https://download.nvidia.com/XFree86/Linux-x86_64/595.84/README/kernel_open.html (not opened; checker knowledge of the README)
- /home/user/selflearning/infra/proxmox/README.md


### 37. MIG on the RTX PRO 6000 Workstation and Max-Q needs VBIOS 98.02.55.00.00 or later and a switch to compute mode (no display output) with NVIDIA's Display Mode Se...

- **claim:** MIG on the RTX PRO 6000 Workstation and Max-Q needs VBIOS 98.02.55.00.00 or later and a switch to compute mode (no display output) with NVIDIA's Display Mode Selector tool.
- **verdict:** unverifiable
- **corrected_claim:** A plausible detail taken from forum posts, but unverified. NVIDIA's Display Mode Selector tool exists, and earlier display-capable cards such as the A40, L40 and RTX 6000 Ada already needed it to switch to a display-less mode for vGPU. I did not check the exact VBIOS requirement.
- **evidence:** The NVIDIA forum threads and the tool page were not opened. What I know is the tool itself, not the VBIOS requirement.

**sources:**

- https://developer.nvidia.com/display-mode-selector-tool (not opened)
- https://forums.developer.nvidia.com/t/rtx-6000-pro-ws-bios-update-to-98-02-55-00-00-how/342946 (not opened)


### 38. Peer-to-peer transfers between RTX PRO 6000 cards are unreliable and probably unavailable inside VMs. The plan does not need them.

- **verdict:** corrected
- **corrected_claim:** Correct that the plan does not need P2P. The cited NCCL hang with P2P on a WRX90 board (fixed by NCCL_P2P_DISABLE=1) is a known platform symptom: with IOMMU or PCIe ACS enabled, P2P traffic goes through the root complex and can hang. It does not by itself show that the cards' P2P is unreliable. P2P inside passthrough VMs was not tested here.
- **evidence:** NVIDIA's NCCL troubleshooting guide warns that IO virtualization (VT-d/IOMMU) and ACS can redirect PCI peer-to-peer traffic to the CPU root complex, causing poor performance or hangs (my knowledge). The Level1Techs and NVIDIA forum threads were not opened.

**sources:**

- https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/troubleshooting.html (checker knowledge; not re-opened)
- https://forum.level1techs.com/t/dual-rtx-pro-6000-blackwell-max-q-how-to-make-p2p-nccl-work/242403 (not opened)


### 39. Unsloth officially supports Blackwell (RTX 50 series, RTX PRO 6000, B200).

- **verdict:** confirmed
- **corrected_claim:** Correct. The project's own trainer image already targets sm_120: torch 2.14.1 built for CUDA 13.0 with sm_120 kernels, and Unsloth 2026.11.13.
- **evidence:** Unsloth added Blackwell and RTX 50 support in early 2025, with a dedicated docs page (my knowledge). On 2026-12-04 the repo checked torch 2.14.1 cu130's architecture list, sm_75 to sm_120 (docker/README.md, infra/versions.lock).

**sources:**

- https://unsloth.ai/docs/basics/training-llms-with-blackwell-rtx-50-series-and-unsloth (not opened; checker knowledge)
- /home/user/selflearning/docker/README.md
- /home/user/selflearning/infra/versions.lock


### 40. LoRA training numbers: one RTX PRO 6000 Server Edition did 4,962 tokens/s on Llama-3.1-8B (two cards 9,541); The Kaitchup found it as fast as an H100 at 30-40% ...

- **claim:** LoRA training numbers: one RTX PRO 6000 Server Edition did 4,962 tokens/s on Llama-3.1-8B (two cards 9,541); The Kaitchup found it as fast as an H100 at 30-40% lower cost; Fixstars measured Unsloth on a Max-Q up to 3x faster. From these, training speed stops being the bottleneck: 2.8k-5k tokens/s puts a 9B training step at minutes to tens of minutes.
- **verdict:** unverifiable
- **corrected_claim:** Unverified second-hand figures, measured on Llama-3.1-8B with HF Transformers at 512-token sequences (Exxact) or from vendor-style comparisons. The plan trains Qwen3.5 (with Gated DeltaNet layers) at 2k-8k tokens with Unsloth, so the 'minutes' estimate is an optimistic order of magnitude. Night budgets must come from the week-1 benchmark on the card actually bought, as the plan already requires.
- **evidence:** The Exxact, Eurokommerz, Kaitchup (paywalled) and Zenn pages were not opened. Arithmetic check: 2-5 million tokens a night at 2.8k tokens/s takes 12-30 minutes.

**sources:**

- https://www.exxactcorp.com/blog/benchmark/lora-fine-tuning-benchmark-on-nvidia-gpus (not opened)
- https://kaitchup.substack.com/p/faster-and-cheaper-than-the-h100 (not opened)
- https://zenn.dev/fixstars/articles/6000-max-q-llm-finetuning (not opened)


### 41. US circuits: 15 A at 120 V gives 1,800 W (1,440 W continuous); 20 A gives 2,400 W (1,920 W continuous); 240 V at 20 A gives 3,840 W continuous. Loads of 3 hours...

- **claim:** US circuits: 15 A at 120 V gives 1,800 W (1,440 W continuous); 20 A gives 2,400 W (1,920 W continuous); 240 V at 20 A gives 3,840 W continuous. Loads of 3 hours or more count as continuous. Two 300 W cards fit a dedicated 15 A circuit; two 600 W cards or four 300 W cards need a dedicated 20 A circuit or 240 V.
- **verdict:** confirmed
- **corrected_claim:** Correct. The NEC defines a continuous load as one expected to run 3 hours or more, and sizes the circuit protection at 125% of it, which is the same as the 80% rule.
- **evidence:** Arithmetic checked: 15 x 120 = 1,800 (x 0.8 = 1,440); 20 x 120 = 2,400 (1,920); 20 x 240 = 4,800 (3,840). NEC Article 100 definition and 210.20(A), from my knowledge. Sanity check: two 600 W GPUs plus a platform of about 400 W is about 1.6 kW DC, or about 1.75 kW at the wall. That is above 1,440 W and within 1,920 W. The Puget pages were not opened.

**sources:**

- https://www.slashgear.com/2205960/what-is-the-80-percent-rule-for-circuit-breakers/ (not opened)
- NFPA 70 (NEC) Article 100 and 210.20(A) (checker knowledge)


### 42. Warranties: RTX PRO cards carry 3 years; the RTX 5090 Founders Edition carries 3 years (per Best Buy); used or modified cards typically carry none; PNY offers 5...

- **claim:** Warranties: RTX PRO cards carry 3 years; the RTX 5090 Founders Edition carries 3 years (per Best Buy); used or modified cards typically carry none; PNY offers 5 years on some models in some regions.
- **verdict:** confirmed
- **corrected_claim:** Confirmed for RTX PRO: a 3-year limited warranty. The 5090 FE term and PNY's 5-year programme were not verified. Some board partners tie GPU warranties to the card's serial number, so a 4090 bought new in late 2024 may still be covered into 2027; check each listing. Used 3090s are out of warranty.
- **evidence:** NVIDIA's warranty for professional graphics cards is 3 years (my knowledge). The Best Buy and PNY pages were not opened. The serial-number point is my general knowledge and varies by brand and region.

**sources:**

- https://www.nvidia.com/en-us/support/warranty/rtx-pro-workstation-graphics-cards/ (not opened; checker knowledge)
- https://www.bestbuy.com/site/6614151.p (not opened)


### 43. Price per GB of VRAM at December 2026 prices: used 3090 about $67-71/GB, used 4090 $113, PRO 5000 72 GB $119-123, PRO 4500 $128-144, L40S $142, PRO 5000 48 GB $...

- **claim:** Price per GB of VRAM at December 2026 prices: used 3090 about $67-71/GB, used 4090 $113, PRO 5000 72 GB $119-123, PRO 4500 $128-144, L40S $142, PRO 5000 48 GB $150-164, PRO 6000 $158-200, RTX 5090 $203-228, H200 NVL $199-239, H100 PCIe $369-450.
- **verdict:** confirmed
- **corrected_claim:** The arithmetic is correct for the report's input prices, but every input is unverified. The ranking also leaves out the modified 48 GB 4090 (about $78-97/GB, the second cheapest, though excluded for risk) and the A100 80 GB (about $117-212/GB).
- **evidence:** Recomputed: 1,599-1,706/24 = 66.6-71.1; 2,706/24 = 112.8; 8,599-8,869/72 = 119.4-123.2; 4,100-4,600/32 = 128.1-143.8; 6,799/48 = 141.6; 7,200-7,875/48 = 150.0-164.1; 15,138-19,000/96 = 157.7-197.9; 6,499-7,300/32 = 203.1-228.1; 28,000-33,732/141 = 198.6-239.2; 29,500-35,989/80 = 368.8-449.9.

**sources:**

- Arithmetic on the report's own prices


### 44. Best picks by total budget (whole server, platform included): $10-15k, two PRO 4500s or used 3090s/4090s; $15-25k, two PRO 5000s (48 or 72 GB), or one PRO 6000 ...

- **claim:** Best picks by total budget (whole server, platform included): $10-15k, two PRO 4500s or used 3090s/4090s; $15-25k, two PRO 5000s (48 or 72 GB), or one PRO 6000 Max-Q plus a used 3090 or a PRO 4500; $25k+, two Max-Q cards.
- **verdict:** corrected

**corrected_claim:**

With the report's own platform estimate of $5-9k, several picks exceed their tier. Two PRO 4500s total about $13.2k-18.2k, so they fit under $15k only if the platform costs under about $6k. Two PRO 5000 72 GB cards total about $22.2k-26.7k at the low listings (about $29k-33k at B&H prices). A PRO 6000 Max-Q plus a used 3090 totals about $21.7k-26.7k. A PRO 6000 Max-Q plus a PRO 4500 totals about $24.2k-29.6k, which belongs in the $25k+ tier. Only two PRO 5000 48 GB cards ($19.4k-24.8k) sit clearly inside $15-25k.

- **evidence:** The GPU subtotals are the report's own: 8.2-9.2k; 17.2-17.7k (24.0k at B&H); 16.7-17.7k; 19.2-20.6k; 14.4-15.8k, each plus a $5-9k platform. The summary says the tiers are 'whole server, platform included', while the option entries say 'platform extra'.

**sources:**

- Arithmetic on the report's own prices and platform estimate


### 45. Two 300 W cards plus the platform draw about 0.9-1.1 kW. The $15-25k tier's 'total draw of about 600-900 W' fits a dedicated 15 A circuit.

- **verdict:** corrected
- **corrected_claim:** 600-900 W is roughly the GPUs alone (2 x 300 W = 600 W; Max-Q plus 3090 = 650 W). The whole system for the $15-25k picks draws about 0.9-1.3 kW at the wall. That still fits a dedicated 15 A circuit (1,440 W continuous), but with less headroom than the report states.
- **evidence:** The report's own power section gives 0.9-1.1 kW for two 300 W cards plus the platform, which contradicts the tier text.

**sources:**

- The report's own figures


### 46. Implication: add an M0 test of at least 10 brain-VM stop/start cycles 'alongside the existing 5 host reboots check'. gpu-steward swaps models by restarting llam...

- **claim:** Implication: add an M0 test of at least 10 brain-VM stop/start cycles 'alongside the existing 5 host reboots check'. gpu-steward swaps models by restarting llama-server, never the VM, 'which the plan already does'.
- **verdict:** corrected

**corrected_claim:**

The existing M0 check is 5 VM reboots, not host reboots: 'qm reboot 101' in docs/M0-RUNBOOK.md step 11, and 'GPU passthrough survives 5 VM reboots' in the PLAN.md M0 criteria. So the device-reset path is already exercised, but too few times to catch an intermittent fault. Extend it within the return window, for example 30-50 cycles mixing qm reboot, qm shutdown followed by qm start, and reboots started inside the guest. Also, the plan does reboot the brain VM in two places: in update windows (full-upgrade, then reboot) and in the degraded mode 'VRAM not released: a governor job reboots the brain VM once' (docs/design/stack.md; docs/design/sleep_cycle.md step 8).

- **evidence:** Repo files read directly in this session.

**sources:**

- /home/user/selflearning/docs/M0-RUNBOOK.md
- /home/user/selflearning/docs/PLAN.md
- /home/user/selflearning/docs/design/stack.md
- /home/user/selflearning/docs/design/sleep_cycle.md


### 47. Implication: pin the open driver modules (for example nvidia-driver-580-server-open). CUDA 12.8.1 in the trainer image is the minimum for Blackwell (sm_120), an...

- **claim:** Implication: pin the open driver modules (for example nvidia-driver-580-server-open). CUDA 12.8.1 in the trainer image is the minimum for Blackwell (sm_120), and the llama.cpp CUDA build must include architecture 120.
- **verdict:** corrected

**corrected_claim:**

The repo already does all of this. 580-server-open is chosen for Turing and newer (infra/proxmox/README.md). The llama.cpp build compiles 75;86;89;120 (infra/versions.lock). The trainer uses torch 2.14.1 from the CUDA 13.0 index (sm_75 to sm_120), whose real requirement is driver R580 or newer, which the plan already requires. CUDA 12.8 is indeed the first toolkit with sm_120. If a data-center card were chosen (A100 is sm_80; H100 and H200 are sm_90), add 80 and 90 to the llama.cpp build; otherwise it falls back to JIT-compiling the sm_75 PTX.

- **evidence:** Repo files read directly: infra/proxmox/README.md (driver choice); infra/versions.lock and docker/README.md (torch cu130, CUDA architectures); docker/llama-cpp/Dockerfile (the note that an A100 runs from the sm_75 PTX).

**sources:**

- /home/user/selflearning/infra/proxmox/README.md
- /home/user/selflearning/infra/versions.lock
- /home/user/selflearning/docker/README.md
- /home/user/selflearning/docker/llama-cpp/Dockerfile


### 48. Model-ladder estimates: a ~27B dense bf16 LoRA peaks at about 62-64 GB at 2k tokens, about 70 GB at 4k and 80+ GB at 8k. 9B needs about 24 GB at 2k and 32 GB at...

- **claim:** Model-ladder estimates: a ~27B dense bf16 LoRA peaks at about 62-64 GB at 2k tokens, about 70 GB at 4k and 80+ GB at 8k. 9B needs about 24 GB at 2k and 32 GB at 8k. Serving 27B at Q8_0 takes about 29 GB plus KV cache.
- **verdict:** unverifiable
- **corrected_claim:** Plausible order-of-magnitude estimates that must be replaced by measurements. The 27B bf16 weights alone are 54 GB. LoRA r=16 weights, gradients and Adam states add roughly 2-3 GB, plus activations and logits. Q8_0 is about 8.5 bits per weight, so 27B is about 28.7 GB. Whether Qwen3.5 has a ~27B dense model is an assumption of the plan.
- **evidence:** My arithmetic: 27e9 x 2 bytes = 54 GB; 27e9 x 8.5/8 = 28.7 GB. Activation and logits memory depends on Unsloth's chunked loss and on checkpointing, and was not measured.

**sources:**

- Arithmetic
- /home/user/selflearning/docs/PLAN.md (section 4, model ladder)



## missed_points

- Pre-Blackwell professional blower cards were not evaluated: the RTX 6000 Ada (48 GB GDDR6 with ECC, 960 GB/s, 300 W blower), the RTX 5000 Ada (32 GB, 250 W) and the RTX A6000 (48 GB, 300 W blower, 2-way NVLink). They address the report's own biggest risk, because they are not reported to have the GB20x reset bug. They are built for multi-GPU towers, have ECC, and the Ada parts accumulate in FP32 at full rate. As I recall, the RTX 6000 Ada and A6000 support vGPU in display-off mode; check NVIDIA's current list. They need December 2026 new and used prices before they are ruled in or out. Today the report's 'low passthrough risk' slots hold only used GeForce cards and passive data-center cards.
- The brief asked for a better alternative if one exists, but the report never says why non-CUDA or non-x86 options are rejected. It should name and price them: AMD Radeon AI PRO R9700 (32 GB, 300 W blower, about $1,299 at its 2025 launch as I recall), AMD Instinct, Intel Arc Pro B60 and its dual-GPU 48 GB version, Apple Mac Studio, AMD Strix Halo, and NVIDIA DGX Spark (GB10, 128 GB unified memory, Arm, about 273 GB/s, $3,999 at its October 2025 launch). The likely verdict is that each breaks the Unsloth and llama.cpp CUDA path, Proxmox x86 VMs, or nightly training speed, but the report should state this.
- The plan itself triggers the GPU reset path, and the report misses this. The brain VM reboots in update windows (docs/M0-RUNBOOK.md step 10: full-upgrade, then reboot). The degraded mode 'VRAM not released' has a governor job reboot the brain VM (docs/design/stack.md; docs/design/sleep_cycle.md step 8). sl-kill stops the VM. The governor's Proxmox token can stop and start the VM but cannot cold power-cycle the host. So an RTX Blackwell build needs an out-of-band power-cycle path (BMC/IPMI or a switched PDU, with its own narrowly scoped credential and an alert), or these recovery paths must change.
- Large BAR and the 64-bit MMIO window. Cards with 72-96 GB can expose a BAR1 of 128 GB or more. The host firmware needs Above-4G decoding and Resizable BAR, and the brain VM's OVMF 64-bit MMIO window must be large enough (CPU phys-bits, or OVMF X-PciMmio64Mb). Otherwise the guest driver can fail to map the GPU. This is a common passthrough problem with A100 and H100 cards. M0's inventory already reads BAR1 sizes and should check for it (my knowledge).
- Enabling MIG mode, and switching the display mode, needs a GPU reset. Inside a passthrough VM on RTX Blackwell, that reset may trigger the same FLR failure. Test MIG enable and disable cycles before any plan relies on MIG, and check whether MIG can be configured from the guest at all.
- The vGPU fallback is missing practical details. As I recall, Proxmox VE has been an NVIDIA-supported vGPU hypervisor since about vGPU 18 (late 2024), which makes the Server Edition plus vGPU route officially supported. It needs NVIDIA's host driver on Proxmox and a paid licence (a vWS or AI Enterprise subscription; cost not researched). It also needs a licence server: NVIDIA's cloud licence service needs internet access, while the delegated licence service runs as a local appliance. That matters for a local-only design.
- 12V-2x6 power connector risk. Cards drawing 575-600 W (RTX 5090, PRO 6000 Workstation Edition, PRO 5500) run near the connector's rating, and melted connectors on the RTX 5090 were widely reported in 2025. For an unattended nightly load, prefer 200-300 W cards or a power cap, and check that the connector is fully seated. This is another argument for the Max-Q, PRO 5000 or PRO 4500.
- UPS and power supply sizing. A continuous load of 1-1.8 kW makes the plan's 'small UPS' inadequate. On 120 V, UPS units above about 1,440 W need NEMA 5-20 or L5-30 plugs. A single ATX power supply tops out at about 1,600 W on 120 V, so builds with two 600 W cards or four 300 W cards need two power supplies or 240 V. The power-supply point overlaps with the platform research.
- Buying later: the user plans to buy the hardware later, so every price is a December 2026 snapshot, and the line-up may change (CES in January 2027, GTC in March 2027). Re-price at purchase and re-check the reset-bug status, including whether NVIDIA has shipped a firmware fix and whether the GB203 RTX PRO 4500 is affected.
- Limits of this check: I could not verify a single December 2026 price. The shared WebSearch budget was used up before my first query, and marketplace.nvidia.com, videocardz.com, www.nvidia.com and www.cloudrift.ai do not resolve from this session (the researcher also found tomshardware.com, thundercompute.com and images.nvidia.com blocked). These hosts must be allowed in the session's network settings, and the user can send a follow-up message to continue searching or raise CLAUDE_CODE_MAX_WEB_SEARCHES_PER_SESSION, before any price is copied into PLAN.md.

## overall

I checked 48 claims: 14 confirmed, 12 corrected, 22 unverifiable and none refuted. I could not open any source in this session. The shared WebSearch budget was already used up, and marketplace.nvidia.com, videocardz.com, www.nvidia.com and www.cloudrift.ai do not resolve here and need to be allowed in the session's network settings. So my verdicts rest on my own knowledge of NVIDIA datasheets up to mid-2026, the repo's own files and the project's earlier saved searches, and arithmetic checks.

The spec and arithmetic claims that I could check are almost all right: RTX PRO 6000, 5000, 4500 and 4000, L40S, A100, H100, H200, US circuit limits, and the price-per-GB and tier subtotals. The corrections are small labelling fixes:
- On the RTX 5090, 419 TFLOPS is FP16 with FP16 accumulate, not bf16.
- On the RTX 4090, the 660.6 FP8 figure is with FP16 accumulate.
- The H100 and H200 TFLOPS figures are with sparsity.
- The H100 PCIe TDP is 300-350 W, configurable.

None of the December 2026 prices could be verified. They should carry an 'unverified' label in the buying guide. The RTX 5090's $6.5k-7.3k conflicts with the project's own earlier search (about $3.9k-4.4k street in August 2026), so check it before changing PLAN.md.

The most important corrections:
- **Linux patch:** the April 2026 'avoid FLR' patch covers only RTX 5090 device IDs, not any RTX PRO card.
- **Existing M0 test:** it is 5 VM reboots, not 5 host reboots, and the plan itself reboots the brain VM in its update windows and when VRAM is not released. The governor cannot power-cycle the host.
- **Tier totals:** with the report's own $5-9k platform estimate, several tier picks go over their tier ceilings.
- **'Reported unaffected':** this holds only for the cards actually tested (RTX 4090, H100, B200). The B200 being unaffected suggests the bug is specific to the GB20x RTX chips, not to Blackwell as a whole.

Main gaps:
- Pre-Blackwell professional blower cards (RTX 6000 Ada, RTX A6000) were not evaluated, although they directly reduce the reset-bug risk.
- No explicit reasons are given for rejecting AMD, Intel, Apple or DGX Spark.
- Missing passthrough details: large BAR and the VM's MMIO window, MIG mode changes needing a reset, and vGPU licensing and its licence server.
- Missing practical risks: the 12V-2x6 connector at 600 W, and UPS and power supply sizing.

The direction of the report holds up: prefer 300 W blower cards, make the two-GPU layout the default, test passthrough resets heavily inside the return window, and drop the RTX 5090. But do not copy its prices or tier totals into the plan until the retailer pages have been opened directly.

