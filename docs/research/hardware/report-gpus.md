# Researcher report: GPUs and prices

## lens

gpus

## summary

December 2026 is an expensive time to buy NVIDIA GPUs. A GDDR7 memory shortage roughly doubled the price of professional cards during 2026. The RTX PRO 6000 Blackwell (96 GB) is listed at $16,000 on NVIDIA's US Marketplace and is out of stock there. The listing went from $13,250 in June to $16,000 in August. The card launched at about $8,565 in 2025. US street prices on 1-3 Dec 2026 ran about $16.3k-19k.

Current prices for the other cards:
- **RTX 5090 32 GB:** about $6.5-7.3k new (MSRP $1,999), which is poor value.
- **RTX PRO 5000 48 GB:** about $7.2-7.9k.
- **RTX PRO 5000 72 GB:** about $8.6-12k, with patchy stock.
- **RTX PRO 4500 32 GB:** about $4.1-4.6k.
- **Used RTX 4090:** about $2.7k (eBay sold median).
- **Used RTX 3090:** about $1.6-1.7k (eBay sold median). The plan's $900-1,400 figure is out of date.
- **L40S:** about $6.8-10k new.
- **Used A100 80 GB PCIe:** eBay asking prices of about $9.4-17k.
- **H100 PCIe:** about $29.5-36k new.
- **H200 NVL:** about $28-34k.

Newer products:
- No RTX 50 Super cards have shipped. They were delayed, with CES 2027 the earliest rumoured date, and one report says they were cancelled.
- No Rubin-based RTX PRO card has been announced.
- The only new 2026 workstation card is the RTX PRO 5500 Blackwell (84 GB, 600 W, aimed at rack workstations). It is listed at $17,999-20,238, which is more than a PRO 6000.

The biggest technical risk for this plan is the Blackwell passthrough reset bug. After a VM shuts down, the host's function-level reset (FLR) of an RTX 5090 or RTX PRO 6000 can fail. The card then stays unusable until the host is fully power-cycled. Similar reports exist for the RTX PRO 2000 and 5000. A Linux patch to avoid FLR on these cards (April 2026) was still unmerged as far as I could find. An RTX PRO 6000 Max-Q report from about late October 2026 had no NVIDIA fix. Cards before Blackwell (4090, H100) are reported unaffected.

Other key facts:
- The Workstation and Max-Q editions do not support vGPU. Only the Server Editions do, and they are passive cards that need loud server airflow.
- MIG on the RTX PRO 6000 allows 4x24 GB, 2x48 GB or 1x96 GB instances. On the Workstation and Max-Q editions it needs VBIOS 98.02.55 or later and a switch to compute mode, which turns off display output.
- PRO cards most likely run bf16 at full rate. That gives about 504 TFLOPS dense (about 439 on the Max-Q) against 209.5 on the 5090, but spec sources disagree.
- NVIDIA designs the Max-Q (300 W blower) for up to four cards in one workstation. The 600 W flow-through Workstation Edition is meant for a single card.

Best picks by total budget (whole server, platform included):
- **$10-15k:** two used RTX 3090s or 4090s (no reset bug, no warranty), or two new RTX PRO 4500s at the top of the tier.
- **$15-25k:** two RTX PRO 5000 48 GB cards, or one RTX PRO 6000 Max-Q as the training card plus a cheaper serving card.
- **$25k+:** two RTX PRO 6000 Max-Q cards, expandable to four, on a dedicated 20 A circuit.

Caveats on the evidence:
- Direct page fetches were blocked by the session's network policy. tomshardware.com, thundercompute.com and images.nvidia.com were refused. Every page is cited through search-engine extraction.
- The web-search budget ran out before I could check warranty terms for used data-center cards, the cost of a vGPU licence, and a few December retail prices.
- All prices are in US dollars because the user's country is unknown.

## findings

### 1. The RTX PRO 6000 Blackwell (96 GB) is now listed at $16,000 on NVIDIA's US Marketplace and is out of stock there. That is nearly double its 2025 launch street p...

- **claim:** The RTX PRO 6000 Blackwell (96 GB) is now listed at $16,000 on NVIDIA's US Marketplace and is out of stock there. That is nearly double its 2025 launch street price.
- **evidence:** NVIDIA Marketplace lists the Workstation Edition (MPN 900-5G144-2500-000) at $16,000.00 and the Max-Q at $16,000.00, both out of stock. The PNY Workstation Edition is listed at $14,079.99, also out of stock. VideoCardz and Tom's Hardware report that the Marketplace listing rose from $13,250 in June to $16,000, reported in August 2026. Igor'sLAB notes there was no press release. Launch retail was $8,565 in 2025. Coverage blames GDDR7 memory costs, but NVIDIA has given no official reason.

**sources:**

- https://marketplace.nvidia.com/en-us/enterprise/laptops-workstations/nvidia-rtx-pro-6000-blackwell-workstation-edition/
- https://marketplace.nvidia.com/en-us/enterprise/laptops-workstations/pny-rtx-pro-6000-blackwell-workstation-edition/
- https://marketplace.nvidia.com/en-us/enterprise/laptops-workstations/nvidia-rtx-pro-6000-blackwell-max-q-workstation-edition/
- https://videocardz.com/newz/nvidia-raises-rtx-pro-6000-blackwell-price-to-16000-now-87-above-original-msrp
- https://www.tomshardware.com/pc-components/gpus/nvidia-doubles-rtx-pro-6000-blackwells-msrp-to-a-staggering-usd16-000-96gb-card-started-pre-orders-below-usd8-000-last-year
- https://www.igorslab.de/en/nvidia-rtx-pro-6000-blackwell-16000-dollar-96-gb-workstation-gpu-price-increase/
- https://www.tomshardware.com/pc-components/gpus/nvidia-rtx-pro-6000-blackwell-gpu-is-listed-for-usd8-565-at-us-retailer-26-percent-more-expensive-than-the-last-gen-rtx-6000-ada

- **as_of:** Marketplace listing seen via search 2026-12-04; price change reported Aug 2026
- **confidence:** high

### 2. US street prices for the RTX PRO 6000 Workstation Edition in early December 2026 were about $16.3k-19k new.

- **evidence:** One aggregator gives a lowest US price of $16,290, in stock at 35 retailers, on 2 Dec 2026. Another gives a median asking price of $19,000 (range $16,000-24,999) on 1 Dec. Amazon was at $18,299.95 on 3 Dec. Micro Center showed $16,999.99. B&H was at $15,499 in August 2026. eBay asking prices ran $16.1k-19.8k. These are tracker and aggregator pages, not manufacturer data.

**sources:**

- https://gpuprix.com/us/gpus/rtx-pro-6000-blackwell
- https://vramglass.com/gpu/rtx-pro-6000-blackwell
- https://pricehistory.app/p/nvd-rtx-pro-6000-blackwell-professional-workstation-RtvqVow8
- https://www.microcenter.com/product/694549/pny-nvidia-rtx-pro-6000-blackwell-workstation-edition-dual-fan-ai-workstation-graphics-card
- https://www.ebay.com/shop/nvidia-rtx-pro-6000-blackwell-96gb?_nkw=nvidia+rtx+pro+6000+blackwell+96gb

- **as_of:** 2026-12-01 to 2026-12-03
- **confidence:** medium

### 3. The RTX PRO 6000 Max-Q (300 W) costs about the same as the 600 W card, about $15.1k-16.7k, and in-stock listings are scarce.

- **evidence:** Dell lists it at $15,137.99 (PNY part VCNRTXPRO6000BQ-PB). NVIDIA Marketplace shows $16,000, out of stock (it was $8,900 earlier). A Newegg listing shows about $16,499-16,699, out of stock and undated. I found no in-stock US listing dated December 2026.

**sources:**

- https://www.dell.com/en-us/shop/p/APD/AD335655/
- https://marketplace.nvidia.com/en-us/enterprise/laptops-workstations/nvidia-rtx-pro-6000-blackwell-max-q-workstation-edition/
- https://www.newegg.com/p/pl?d=rtx+6000+pro

- **as_of:** search 2026-12-04 (listing dates mostly unstated)
- **confidence:** medium

### 4. RTX PRO 6000 Workstation and Max-Q specs: 96 GB of GDDR7 with ECC at 1,792 GB/s; 600 W double flow-through versus 300 W blower, both dual-slot; MIG up to 4 inst...

- **claim:** RTX PRO 6000 Workstation and Max-Q specs: 96 GB of GDDR7 with ECC at 1,792 GB/s; 600 W double flow-through versus 300 W blower, both dual-slot; MIG up to 4 instances; no NVLink. bf16 dense is about 504 TFLOPS on the Workstation Edition and about 439 on the Max-Q, likely at full rate with FP32 accumulate, but that is not settled.

**evidence:**

From NVIDIA's pages and datasheet: 96 GB GDDR7 ECC, 1,792 GB/s, 600 W maximum, 4,000 AI TOPS (FP4 with sparsity), 125-126 TFLOPS FP32. The Max-Q is rated 3,511 AI TOPS, a 300 W blower ('active') design. NVIDIA's MIG table lists up to 4x24 GB, 2x48 GB or 1x96 GB. Third-party pages citing NVIDIA's RTX PRO Blackwell whitepaper give 503.8 TFLOPS dense FP16/BF16 (1,007.6 sparse) and 438.9 for the Max-Q. One spec site puts 503.8 on the FP16-accumulate row instead, so whether FP32 accumulate runs at full rate is disputed. A search summary also reported a measured 8192x8192 bf16 matmul of about 534 TFLOP/s versus about 235 on the RTX 5090, but I could not identify its source. Dense FP8 of about 1,000 TFLOPS is derived from the FP4 figure, not quoted.


**sources:**

- https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/rtx-pro-6000/
- https://www.nvidia.com/content/dam/en-zz/Solutions/design-visualization/quadro-product-literature/workstation-datasheet-blackwell-rtx-pro6000-x-nvidia-us-3519208-web.pdf
- https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/rtx-pro-6000-max-q/
- https://eurokommerz.at/blog/rtx-pro-6000-vs-rtx-5090/
- https://hmc-tech.com/gpus/nvidia-rtx-pro-6000-blackwell
- https://gpupoet.com/gpu/learn/card/nvidia-rtx-pro-6000-blackwell-workstation
- https://www.spheron.network/blog/rtx-5090-vs-rtx-pro-6000-blackwell-comparison/

- **as_of:** datasheets 2025; search 2026-12-04
- **confidence:** medium

### 5. For 2-4 cards in one case, the Max-Q is the right RTX PRO 6000. NVIDIA positions it for dense configurations of up to four GPUs, and the 600 W flow-through Work...

- **claim:** For 2-4 cards in one case, the Max-Q is the right RTX PRO 6000. NVIDIA positions it for dense configurations of up to four GPUs, and the 600 W flow-through Workstation Edition for single-GPU systems.

**evidence:**

NVIDIA says the Max-Q is optimized for dense workstation configurations of up to four GPUs, and the Workstation Edition for maximum performance in single-GPU workstations. Puget Systems notes that the flow-through cooler pushes hot air into the intake of the card above it. VRLA Tech, a vendor with an interest in the answer, tested four 600 W cards: the best sustained result was 89-90 C on the top card with no thermal margin, while Max-Q builds passed in a tower and in 5U. A Level1Techs user reports throttling with four stacked cards at full load (forum anecdote).


**sources:**

- https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/rtx-pro-6000-family/
- https://www.pugetsystems.com/labs/articles/nvidia-rtx-pro-6000-blackwell-max-q-vs-workstation-for-content-creation/
- https://vrlatech.com/4x-rtx-pro-6000-max-q-vs-workstation-edition-thermal-test/
- https://forum.level1techs.com/t/fourth-rtx-6000-max-q/250573/2

- **as_of:** 2025-2026 articles; search 2026-12-04
- **confidence:** high

### 6. The Max-Q gives up about 5-23% performance for half the power. Compute-bound training probably loses more than token generation does, but I found no measured tr...

- **claim:** The Max-Q gives up about 5-23% performance for half the power. Compute-bound training probably loses more than token generation does, but I found no measured training figure.
- **evidence:** Puget found the Max-Q 5-14% slower in most content-creation tests, 13% slower in Topaz Video AI, and 17-23% slower on Topaz Starlight models. One hardware blog reports that going from 600 W to 300 W cut Mistral-Small-24B decode speed by about 10-15%. The datasheet gap is 3,511 versus 4,000 AI TOPS (about 12% less).

**sources:**

- https://www.pugetsystems.com/labs/articles/nvidia-rtx-pro-6000-blackwell-max-q-vs-workstation-for-content-creation/
- https://www.pugetsystems.com/labs/articles/topaz-video-1-6-1-professional-gpu-performance-analysis/
- https://www.pugetsystems.com/labs/articles/best-professional-gpus-for-topazs-starlight-models/
- https://skorppio.com/blog/max-q-gpus-smarter-power-for-ai-and-rendering
- https://openclawdc.com/blog/rtx-pro-6000-max-q-vs-workstation/

- **as_of:** 2025-2026; search 2026-12-04
- **confidence:** medium

### 7. Noise: a single 600 W Workstation Edition is about as quiet as an RTX 5090 Founders Edition. No dBA figure is published for the Max-Q blower. Passive cards need...

- **claim:** Noise: a single 600 W Workstation Edition is about as quiet as an RTX 5090 Founders Edition. No dBA figure is published for the Max-Q blower. Passive cards need loud server airflow.
- **evidence:** A recap of Gamers Nexus's review says the Workstation Edition was about 1 dBA louder than the 5090 FE (about 32.5 dBA in their setup), with the core at about 82 C and memory at about 88 C. One owner review calls the Max-Q clearly noisier, without numbers. Puget says its dual RTX 5090 / RTX PRO 6000 rackmount is loud and needs 240 V.

**sources:**

- https://gamersnexus.net/gpus/nvidia-rtx-pro-6000-blackwell-benchmarks-tear-down-thermals-gaming-llm-acoustic-tests
- https://recapio.com/digest/nvidia-rtx-pro-6000-blackwell-benchmarks-tear-down-thermals-gaming-llm-acoustic-tests-by-gamers-nexu
- https://x.com/Hikari_07_jp/article/2090258513473966169
- https://www.pugetsystems.com/?p=36315

- **as_of:** 2025-2026
- **confidence:** low

### 8. The RTX PRO 6000 Server Edition is a passive card at about $18.9k-21k. It is the only RTX PRO 6000 that supports vGPU.


**evidence:**

From PNY's product brief and NVIDIA's page: passive cooling; up to 600 W, configurable by cable strapping (600 W or 450 W modes, 300 W minimum); 1,597 GB/s; MIG up to four instances; vGPU 19.0 or later. Gatewell lists $19,500-20,500 per unit at 20+ units (dated 8 Oct 2026). The Server Store lists $18,899.99 (undated). GPUPoet shows eBay listings from $20,999 in November 2026. NVIDIA's vGPU docs say only the RTX PRO 6000 and RTX PRO 4500 Server Editions support Universal MIG with vGPU; the Workstation and Max-Q editions do not support vGPU.


**sources:**

- https://www.nvidia.com/en-us/data-center/rtx-pro-6000-blackwell-server-edition/
- https://www.pny.com/en-eu/File%20Library/Professional/RTX-PRO-6000-Server-Product-Brief.pdf
- https://docs.nvidia.com/vgpu/sizing/virtual-workstation/latest/gpus-vws.html
- https://docs.nvidia.com/datacenter/tesla/mig-user-guide/latest/supported-mig-profiles.html
- https://gatewellusa.com/ai-compute/p/nvidia-rtx-pro-6000-blackwell-se
- https://www.theserverstore.com/nvidia-rtx-pro-6000-blackwell-server-edition-96gb
- https://gpupoet.com/gpu/learn/price/november-2026/nvidia-rtx-pro-6000-blackwell-server

- **as_of:** Oct-Nov 2026
- **confidence:** medium

### 9. RTX PRO 5000 Blackwell: 48 GB at about $7.2-7.9k, or 72 GB at about $8.6-12k. Both are 300 W blower cards at 1,344 GB/s. MIG splits the 48 GB card into 2x24 GB;...

- **claim:** RTX PRO 5000 Blackwell: 48 GB at about $7.2-7.9k, or 72 GB at about $8.6-12k. Both are 300 W blower cards at 1,344 GB/s. MIG splits the 48 GB card into 2x24 GB; the 72 GB card's MIG support is disputed.

**evidence:**

From NVIDIA's datasheet and page: 48 GB GDDR7 ECC, 384-bit, 1,344 GB/s, 300 W, active cooling, MIG up to 2x24 GB or 1x48 GB. PNY's 72 GB datasheet lists 2x36 GB, but an NVIDIA forum thread reports that MIG 'cannot be enabled / Not Supported' on the 72 GB card while the 48 GB card works in the same system. 48 GB prices: Newegg $7,199.99 (tracker shows a price change on 27 Nov 2026), a low of $7,875 across 16 US retailers, and eBay $6,999-10,379. 72 GB prices: Empowered PC $8,599, a tracker's lowest store price of $8,869, B&H $11,999 (out of stock), and a 12-month median of $12,500.


**sources:**

- https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/rtx-pro-5000/
- https://www.nvidia.com/content/dam/en-zz/Solutions/design-visualization/quadro-product-literature/workstation-datasheet-blackwell-rtx-pro-5000-gtc25-spring-nvidia-3658700.pdf
- https://www.pny.com/en-eu/nvidia-rtx-pro-5000-72gb-blackwell
- https://forums.developer.nvidia.com/t/rtx-pro-5000-blackwell-72gb-mig-cannot-be-enabled-not-supported-but-48gb-works-fine-on-the-same-system/368392
- https://pricehistory.app/p/nvidia-rtx-pro-5000-blackwell-graphics-card-C0K0omQ2
- https://gpuprix.com/us/gpus/rtx-pro-5000-blackwell
- https://empoweredpc.com/products/nvidia-rtx-pro-5000-blackwell-72gb-graphics-card
- https://rtx.live/gpus/rtx-pro-5000-blackwell-72gb
- https://www.bhphotovideo.com/c/product/1980031-REG/pny_vcnrtxpro5000b72_pb_nvidia_rtx_pro_5000.html

- **as_of:** late Nov - early Dec 2026
- **confidence:** medium

### 10. RTX PRO 4500 Blackwell: 32 GB, 896 GB/s, 200 W blower, about $4.1k-4.6k new. Exxact measured about 2,777 tokens/s per card for 8B LoRA training, scaling almost ...

- **claim:** RTX PRO 4500 Blackwell: 32 GB, 896 GB/s, 200 W blower, about $4.1k-4.6k new. Exxact measured about 2,777 tokens/s per card for 8B LoRA training, scaling almost linearly to four cards.

**evidence:**

From NVIDIA's datasheet: 32 GB GDDR7 ECC, 256-bit, 896 GB/s, 200 W, active cooling; PNY specifies a blower. It is rated 1,617 AI TOPS (FP4 with sparsity), so bf16 dense is about 200 TFLOPS (my derivation). The MIG guide lists the RTX PRO 4500 Blackwell for Universal MIG; the Server Edition is 2x16 GB. Prices: US low of $4,100 in stock, Micro Center $4,500, Empowered PC $4,249; the 12-month low was $2,500. In Exxact's benchmark (June 2026; Llama-3.1-8B, LoRA rank 16, bf16, HF Transformers with DDP), one GPU did 2,777 tokens/s and four GPUs did 10,717 tokens/s (3.86x).


**sources:**

- https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/rtx-pro-4500/
- https://www.nvidia.com/content/dam/en-zz/Solutions/data-center/rtx-pro-4500-blackwell/workstation-datasheet-blackwell-rtx-pro-4500-we-nvidia-us-5108623-web.pdf
- https://www.nvidia.com/en-us/data-center/rtx-pro-4500-blackwell-server-edition/
- https://gpuprix.com/us/gpus/rtx-pro-4500-blackwell
- https://vga.live/gpus/rtx-pro-4500-blackwell
- https://empoweredpc.com/products/nvidia-rtx-pro-4500-blackwell-32gb-graphics-card
- https://www.exxactcorp.com/blog/benchmark/lora-fine-tuning-benchmark-on-nvidia-gpus

- **as_of:** Dec 2026 (prices); Jun 2026 (benchmark)
- **confidence:** medium

### 11. RTX PRO 4000 Blackwell is a 24 GB, 672 GB/s, 140-145 W single-slot card. Its last seen price was about $1.5k-2k, but undated.

- **evidence:** NVIDIA's pages list 24 GB GDDR7 ECC, 672 GB/s and a single-slot form factor; power is 140 W on some regional pages and 145 W on others. CDW lists $1,999 advertised and $1,502.99 on sale (undated). I did not verify a December 2026 price.

**sources:**

- https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/rtx-pro-4000/
- https://www.cdw.com/product/pnv-nvidia-rtx-pro4000-blackwell-gpu/8388913

- **as_of:** undated listing; search 2026-12-04
- **confidence:** low

### 12. The only new workstation card of 2026 is the RTX PRO 5500 Blackwell. It has 84 GB, draws 600 W, is aimed at rack workstations, and costs more than an RTX PRO 60...

- **claim:** The only new workstation card of 2026 is the RTX PRO 5500 Blackwell. It has 84 GB, draws 600 W, is aimed at rack workstations, and costs more than an RTX PRO 6000.
- **evidence:** From NVIDIA's page: 84 GB GDDR7 ECC, 1,398 GB/s, 21,760 CUDA cores, 600 W, dual-slot, MIG 1x84 GB or 2x42 GB, aimed at rack-mounted workstations. SHI Government lists an MSRP of $17,999 ($17,408.63 discounted); SHI commercial lists $20,238 on backorder. It launched through a Japanese distributor around 18 Nov 2026 while NVIDIA's page still said 'coming soon'. A TweakTown headline reports very large Chinese orders for this card, which I did not verify.

**sources:**

- https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/rtx-pro-5500/
- https://videocardz.com/newz/nvidia-rtx-pro-5500-blackwell-appears-at-17999-msrp-higher-than-rtx-pro-6000
- https://videocardz.com/newz/nvidia-rtx-pro-5500-blackwell-84gb-launches-in-japan
- https://www.techpowerup.com/gpu-specs/rtx-pro-5500-blackwell-workstation.c4449
- https://www.notebookcheck.net/Nvidia-launches-new-Blackwell-workstation-GPU-with-84-GB-VRAM.1398858.0.html
- https://www.tweaktown.com/news/114183/bytedance-alibaba-and-tencent-order-nvidia-rtx-pro-5500-chips-worth-over-dollars35-billion

- **as_of:** Sep-Nov 2026
- **confidence:** medium

### 13. The RTX 5090 (32 GB) sells for about $6.5k-7.3k new in the US, against an unchanged $1,999 MSRP. Supply is constrained but NVIDIA says it is not discontinued.


**evidence:**

Tom's Hardware's tracker shows the cheapest US price at $6,499 (Newegg). Amazon was at $7,299.99 on 3 Dec 2026. US listings range from $6,499 to $11,849, and the Founders Edition is out of stock at NVIDIA. Used cards run about $6,000-7,200. NVIDIA's Jeff Fisher said in October 2026 that production is constrained but denied it was discontinued (reported second-hand). Silicon Motion reportedly expects the memory shortage to last until 2028. Specs: 32 GB, 1,792 GB/s, 575 W, bf16 209.5 TFLOPS dense with FP32 accumulate (419 with FP16 accumulate). Blower 5090s are aftermarket rebuilds; one AFOX listing was $5,999.


**sources:**

- https://www.tomshardware.com/pc-components/gpus/lowest-gpu-prices-tracking
- https://videocardprices.com/card/nvidia-rtx-5090/
- https://www.thundercompute.com/blog/nvidia-rtx-5090-pricing
- https://vramglass.com/gpu/rtx-5090
- https://siliconanalysts.com/analysis/nvidia-rtx-5090-gpu-shipment-pricing-surge-2026
- https://eurokommerz.at/blog/rtx-pro-6000-vs-rtx-5090/
- https://www.tomshardware.com/pc-components/gpus/rtx-5090-blower-gpu-sells-for-usd5-999-at-u-s-retailer-dual-slot-design-converts-blackwell-gaming-flagship-into-an-ai-workhorse

- **as_of:** 2026-12-03
- **confidence:** medium

### 14. GeForce cards run FP16/bf16 with FP32 accumulate at half rate, and NVIDIA does not support P2P on them. Community hacks exist but are not appropriate for this p...

- **claim:** GeForce cards run FP16/bf16 with FP32 accumulate at half rate, and NVIDIA does not support P2P on them. Community hacks exist but are not appropriate for this project's main machine.
- **evidence:** NVIDIA forum staff say P2P is not supported on GeForce RTX 50; patched open kernel modules from tinygrad and aikitoria enable BAR1 P2P. Community 'gpu-unlock' modules, reported in November 2026, double the FP32-accumulate tensor rate on RTX 30/40 cards (4090 bf16: 165.5 to 330.6 TFLOPS). Reports say this is not possible on RTX 50 because of Blackwell's security design.

**sources:**

- https://forums.developer.nvidia.com/t/p2p-issue-using-two-rtx-5090-gpus/326776
- https://discuss.vllm.ai/t/dual-rtx-5090-tp-2-shm-vs-patched-bar1-p2p-cumem-single-pass-2-7-mean-point-estimate/2870
- https://hwbusters.com/news/rtx-4090-tensor-unlock-doubles-fp16-throughput-on-linux-and-ampere-cards-gain-up-to-80/
- https://pbxscience.com/gpu-unlock-doubles-tensor-core-speed-on-rtx-30-and-40-series-while-blackwell-relies-on-a-different-security-design/

- **as_of:** Nov 2026
- **confidence:** medium

### 15. A used RTX 4090 (24 GB) sells for about $2.7k on eBay (median of sold listings).

- **evidence:** pcprice.watch: $2,706 median from 98 completed sales over 90 days, typically $2,439-3,289. dealhunter: median asking price $3,341 (November 2026). GPU Dojo: lowest eBay used offer $3,141 on 1 Dec 2026. Specs: 24 GB, 1,008 GB/s, 450 W, bf16 165.2 TFLOPS dense with FP32 accumulate, FP8 660.6 dense (spec mirror). An older NVIDIA forum test measured much lower FP8 cuBLASLt throughput. CloudRift reports the 4090 is not affected by the Blackwell reset bug.

**sources:**

- https://www.pcprice.watch/gpu-buying-guide/rtx-4090-price-used-and-specs
- https://dealhunter.io/prices/rtx-4090
- https://gpudojo.com/rtx-4090
- https://vast.ai/pricing/gpu/RTX-4090
- https://forums.developer.nvidia.com/t/ada-geforce-rtx-4090-fp8-cublaslt-performance/250737.md
- https://www.cloudrift.ai/blog/bug-bounty-nvidia-reset-bug

- **as_of:** late Nov - 2026-12-01
- **confidence:** medium

### 16. A used RTX 3090 (24 GB) now sells for about $1.6k-1.7k on eBay, above the plan's $900-1,400 estimate.


**evidence:**

Sold-price medians: $1,599 (706 sales over 90 days, typically $1,485-1,714); $1,629 (249 US sales over 14 days); a 30-day median of $1,706 in December 2026, flat versus November. InsiderLLM's October 2026 data gives a $1,275 median for ordinary used cards from a small sample. Specs: 24 GB, 936 GB/s, 350 W, 71 TFLOPS FP16 with FP32 accumulate, no FP8, 2-way NVLink bridge. Blower (Turbo) versions exist. Puget measured a peak wall draw of 1,717 W for four blower 3090s; a 300 W per-card limit cost only a few percent.


**sources:**

- https://www.pcprice.watch/gpu-buying-guide/rtx-3090-price-used-and-specs
- https://www.pcprice.watch/gpu-prices
- https://gpusold.com/gpu/rtx-3090-24
- https://insiderllm.com/guides/used-rtx-3090-buying-guide/
- https://wccftech.com/review/nvidia-geforce-rtx-4090-24-gb-ada-founders-edition-review-bfgpu-perfected/2/
- https://www.tomshardware.com/news/puget-systems-tests-quad-rtx-3090-blower-cards-in-professional-applications

- **as_of:** Nov - Dec 2026
- **confidence:** high

### 17. Modified 48 GB RTX 4090 blower cards cost about $3.75k-4.6k and carry no NVIDIA warranty.

- **evidence:** MillionMiner lists them at $3,750-4,100, and a separate listing shows $4,633; an eBay listing ended in June 2026 at $4,500. They are 450 W cards with no NVIDIA warranty. The roughly 2% failure rate is the vendor's own figure, and there are documented cases of gutted boards being returned.

**sources:**

- https://millionminer.com/product/ai-hardware/nvidia-rtx-4090-48gb-blower
- https://www.tomshardware.com/pc-components/gpus/blower-style-rtx-4090-48gb-teardown-reveals-dual-sided-memory-configuration-pcb-design-echoes-the-rtx-3090

- **as_of:** 2026
- **confidence:** low

### 18. L40S (48 GB): a passive 350 W data-center card with no MIG and no NVLink. It costs about $6.8k-10.7k new and $6.5k-8.8k used.

- **evidence:** NVIDIA's spec sheet: 48 GB GDDR6 ECC, 864 GB/s, bf16 362.05 TFLOPS dense, FP8 733 dense, 350 W, passive; MIG: No; NVLink: No. Prices: Amazon $6,799 (late November 2026, per GPU Dojo); resellers $7,569-10,710 (October 2026); used $6,495-8,799.

**sources:**

- https://www.nvidia.com/en-us/data-center/l40s/
- https://gpudojo.com/l40s
- https://gpurentalprices.com/l40s/buy
- https://clustermelt.com/gpus/l40s/price

- **as_of:** Oct - Nov 2026
- **confidence:** medium

### 19. A100 80 GB PCIe: a passive 300 W card with MIG (7 instances) and a 2-GPU NVLink bridge, but no FP8. Used PCIe asking prices are high (about $9.4k-17k) and actua...

- **claim:** A100 80 GB PCIe: a passive 300 W card with MIG (7 instances) and a 2-GPU NVLink bridge, but no FP8. Used PCIe asking prices are high (about $9.4k-17k) and actual sale prices are unclear.
- **evidence:** NVIDIA: bf16 312 TFLOPS dense, 1,935 GB/s, 300 W, MIG 7, NVLink bridge 600 GB/s for 2 GPUs. eBay asking prices run $9,399-16,999 (one card had an ECC error history). Trackers list from $11,333-12,500. Used SXM4 modules actually sold for about $4,700-5,400 (amcompute, data through August 2026), but SXM modules need an HGX baseboard and do not fit a PCIe workstation.

**sources:**

- https://www.nvidia.com/en-us/data-center/a100/
- https://www.nvidia.com/content/dam/en-zz/Solutions/Data-Center/a100/pdf/PB-10577-001_v02.pdf
- https://www.ebay.com/itm/960210260306
- https://gpudojo.com/a100-80gb
- https://gpupoet.com/gpu/learn/price/december-2026/nvidia-a100-pcie
- https://www.amcompute.com/appraisals/a100-sxm4-80gb

- **as_of:** Aug - Dec 2026 (listing dates mostly unstated)
- **confidence:** low

### 20. H100 PCIe (80 GB) costs about $29.5k-36k new and H100 NVL (94 GB) about $31k-40k. Both are passive cards, and new production has largely wound down.

- **evidence:** H100 PCIe: 2,000 GB/s and NVLink bridge per NVIDIA. Newegg listed $29,500-35,989 in a 17 Nov 2026 snapshot; eBay asking prices were $28,000-32,399 in September 2026; one source estimates $16-20k used for Q3 2026. H100 NVL: 94 GB, 3,938 GB/s, 350-400 W, NVLink 600 GB/s, Newegg from $30,948.99, used asking prices $29,500-39,999. Usual datasheet figures (unconfirmed by search): bf16 about 756 dense on PCIe and about 835 on NVL, with MIG 7. The H100 PCIe TDP (300 or 350 W) was not confirmed.

**sources:**

- https://www.nvidia.com/en-us/data-center/h100/
- https://www.nvidia.com/content/dam/en-zz/Solutions/Data-Center/h100/PB-11773-001_v01.pdf
- https://gpudojo.com/h100-pcie
- https://secondwatt.com/equipment/gpus/nvidia-h100-pcie-80gb
- https://aliteq.com/h100-price

- **as_of:** Sep - Nov 2026
- **confidence:** low

### 21. H200 NVL (141 GB HBM3e) costs about $28k-34k. It is a passive card of up to 600 W with MIG (7 instances) and 2- or 4-way NVLink.

- **evidence:** NVIDIA: 141 GB, 4.8 TB/s, up to 600 W (configurable), dual-slot passive, up to 7 MIG instances at 16.5 GB, 2- or 4-way NVLink bridge at 900 GB/s per GPU, 1,671 TFLOPS bf16 and 3,341 FP8 (datasheet figures; dense is presumably half). CDW listed the PNY card at $33,731.99 on 17 Nov 2026 with a 4-6 week lead time; the market range is $28k-34k.

**sources:**

- https://www.nvidia.com/en-us/data-center/h200/
- https://developer.nvidia.com/blog/deploying-nvidia-h200-nvl-at-scale-with-new-enterprise-reference-architecture/
- https://aliteq.com/h200-price
- https://enzu.com/nvidia-h200.php

- **as_of:** Nov 2026
- **confidence:** medium

### 22. No RTX 50 Super card has shipped, and no Rubin-based workstation card had been announced as of mid-2026.

- **evidence:** Reports from early 2026 say NVIDIA delayed the RTX 50 Super indefinitely because of memory costs. A 29 Sep 2026 article puts CES 2027 as the earliest possible announcement; one site claims Gamescom 2026 confirmed cancellation (single source). Rumoured specs were 24 GB for the 5080 Super and 5070 Ti Super and 18 GB for the 5070 Super. RTX 60 (Rubin) was also pushed back. VRLA Tech (vendor) says no Rubin RTX PRO had been announced as of mid-2026.

**sources:**

- https://www.techpowerup.com/346010/no-nvidia-geforce-rtx-50-super-gpus-this-year-rtx-60-series-also-pushed-back
- https://www.tweaktown.com/news/109694/geforce-rtx-50-super-series-delayed-indefinitely-as-nvidia-informs-its-partners/index.html
- https://wccftech.com/nvidia-reportedly-wont-launch-the-rtx-50-super-series-this-year/
- https://en.gamegpu.com/news/zhelezo/gamescom-2026-okonchatelno-podtverdila-otmenu-geforce-rtx-50-super
- https://vrlatech.com/nvidia-gpu-roadmap-2026-2030/

- **as_of:** Sep 2026 latest
- **confidence:** high

### 23. DGX Station GB300 desktops are on sale but cost $85k-188k, and they use an Arm CPU, which Proxmox VE does not support.

- **evidence:** MSI XpertStation WS300 is listed at $85,000; Exxact from $94,930; Dell's store lists the Dell Pro Max with GB300 at $160,182; partner prices run up to about $188.5k (October 2026 update). A Windows version of DGX Station was announced in June 2026.

**sources:**

- https://www.betterclaw.io/blog/dgx-station-alternative
- https://www.dell.com/en-us/shop/desktop-computers/dell-pro-max-with-gb300/spd/dell-pro-max-fct6263-desktop
- https://tech.yahoo.com/computing/articles/nvidia-gb300-powered-dgx-station-130000742.html
- https://tech-insider.org/nvidia-dgx-station-windows-748gb-2026/

- **as_of:** Oct - Nov 2026
- **confidence:** medium

### 24. Blackwell desktop and workstation cards have a serious reset problem under KVM/VFIO passthrough. After a VM shuts down, the card can fail its reset and stay dea...

- **claim:** Blackwell desktop and workstation cards have a serious reset problem under KVM/VFIO passthrough. After a VM shuts down, the card can fail its reset and stay dead until the host is cold power-cycled. As of late 2026 I found no NVIDIA fix.

**evidence:**

CloudRift (September 2025) found the RTX 5090 and RTX PRO 6000 unresponsive after the function-level reset (FLR) on guest shutdown or reassignment, and offered a $1,000 bounty. The H100, B200 and RTX 4090 were not affected. A patch, 'PCI: Avoid FLR for NVIDIA 5090 GPU', was posted on 16 Apr 2026 (device IDs 0x2b85, 0x2b87, 0x2b8c). The PCI maintainer asked for an NVIDIA erratum and a reviewer cited a known firmware defect. I found no sign it was merged, and it does not cover the Max-Q ID 0x2bb4. An NVIDIA forum thread from about late October 2026 reports an intermittent FLR failure on an RTX PRO 6000 Max-Q (10de:2bb4) that only a BMC cold power cycle recovered, with no NVIDIA reply. Proxmox forum threads report the same FLR timeout on an RTX PRO 2000, an RTX PRO 5000 stuck with 'WPR2 already up' after virsh destroy, and an RTX PRO 6000 dropping off the bus on PVE 9.1.7. One user says unloading the guest driver before shutdown, plus a firmware update, fixed it.


**sources:**

- https://www.cloudrift.ai/blog/bug-bounty-nvidia-reset-bug
- https://www.techpowerup.com/340754/nvidia-geforce-rtx-5090-and-rtx-6000-pro-plagued-by-the-virtualization-reset-bug
- https://patchew.org/linux/20260416070707.3242381-1-yuan.gao@ucloud.cn/
- https://lkml.iu.edu/2604.2/01326.html
- https://forums.developer.nvidia.com/t/rtx-pro-6000-blackwell-max-q-10de-2bb4-flr-fails-on-vfio-pci-release-after-kvm-guest-shutdown-gpu-inaccessible-until-cold-power-cycle/386790
- https://forum.proxmox.com/threads/rtx-pro-2000-blackwell-gb20x-passthrough-%E2%80%94-device-fails-flr-not-ready-65535ms-after-flr-giving-up.185205/
- https://forum.proxmox.com/threads/proxmox-9-1-7-rtx-6000-pro-drops-off-pci-bus.183213/
- https://forum.proxmox.com/threads/passthrough-rtx-6000-5090-cpu-soft-bug-lockup-d3cold-to-d0-after-guest-shutdown.168424/
- https://github.com/anoane/01-proxmox-dual-gpu-passthrough

- **as_of:** Sep 2025 - about Oct 2026
- **confidence:** high

### 25. Blackwell needs NVIDIA's open kernel modules, both on bare metal and inside VMs. Newer driver branches (595, 610, 615, 620) exist beyond the plan's R580 floor.

- **evidence:** NVIDIA's README: the proprietary driver flavour supports Turing through Hopper; Blackwell and later are supported only by the open kernel modules. Proxmox guides say guests running R580 or R595 must use the open modules. NVIDIA's data-center release notes for 595, 610, 615 and 620 exist; the 620 notes list the RTX 6000 PRO. Forum reports include an Xid 119 GSP timeout on 575.64.3 and a silent system freeze on 595.71.05 (anecdotes).

**sources:**

- https://download.nvidia.com/XFree86/Linux-x86_64/595.84/README/kernel_open.html
- https://docs.nvidia.com/datacenter/tesla/pdf/NVIDIA_Data_Center_GPU_Driver_Release_Notes_620_v1.0.pdf
- https://forum.proxmox.com/threads/rtx-pro-6000-passthrough.169856/
- https://forums.developer.nvidia.com/t/xid-119-gsp-timeout-on-rtx-6000-pro-blackwell-575-64-3-under-load-reproducible-crash/337871
- https://forums.developer.nvidia.com/t/rtx-pro-6000-blackwell-silent-total-system-freeze-under-bursty-gpu-load-no-xid-zero-pcie-replays-aer-cold-boot-recovery-595-71-05-ubuntu-24-04/373176

- **as_of:** 2026
- **confidence:** high

### 26. MIG on the RTX PRO 6000 Workstation and Max-Q works, but needs VBIOS 98.02.55.00.00 or later and a switch to compute mode (no display output) with NVIDIA's Disp...

- **claim:** MIG on the RTX PRO 6000 Workstation and Max-Q works, but needs VBIOS 98.02.55.00.00 or later and a switch to compute mode (no display output) with NVIDIA's Display Mode Selector tool.
- **evidence:** NVIDIA forum threads report that some early 600 W cards shipped with an older VBIOS without MIG, and that MIG reports 'Not Supported' until the card is in compute mode. Tool versions 1.72-1.76 had quirks; one user fixed an error by enabling Resizable BAR. A secondary wiki says NVIDIA does not publish VBIOS downloads. NVIDIA's MIG guide lists 1g.24gb (x4), 2g.48gb (x2) and 4g.96gb, plus +gfx variants.

**sources:**

- https://forums.developer.nvidia.com/t/mig-support-on-rtx-pro-6000-blackwell/334906?page=3
- https://forums.developer.nvidia.com/t/rtx-6000-pro-ws-bios-update-to-98-02-55-00-00-how/342946
- https://developer.nvidia.com/display-mode-selector-tool
- https://docs.nvidia.com/datacenter/tesla/mig-user-guide/latest/supported-mig-profiles.html
- https://wiki.pulsedmedia.com/wiki/NVIDIA_RTX_Pro_6000_(Blackwell)

- **as_of:** 2025-2026
- **confidence:** medium

### 27. Peer-to-peer transfers between RTX PRO 6000 cards are unreliable, and probably unavailable inside VMs. The plan does not need them.

- **evidence:** I found no official NVIDIA statement. A Level1Techs user with two Max-Q cards on a WRX90 board reports that PyTorch says P2P is available, but NCCL hangs with P2P on and works with NCCL_P2P_DISABLE=1. Under ESXi passthrough the card does not advertise PCIe ATS, which blocks P2P. NVIDIA's vGPU docs say P2P over PCIe is not supported for vGPU guests. None of the RTX PRO Blackwell cards has NVLink.

**sources:**

- https://forum.level1techs.com/t/dual-rtx-pro-6000-blackwell-max-q-how-to-make-p2p-nccl-work/242403
- https://forums.developer.nvidia.com/t/rtx-pro-6000-blackwell-does-not-advertise-pcie-ats-blocking-esxis-p2p-path/362222
- https://docs.nvidia.com/ai-enterprise/release-9/latest/infra-software/vgpu/features/p2p.html

- **as_of:** 2025-2026
- **confidence:** medium

### 28. Published LoRA training measurements put the RTX PRO 6000 near H100 speed at lower cost, and Unsloth officially supports Blackwell.


**evidence:**

Exxact (June 2026, reported second-hand): one Server Edition card did 4,962 tokens/s on Llama-3.1-8B LoRA rank 16 bf16 at 404.6 W average; two cards did 9,541 tokens/s (96.1% scaling) at 512-token sequences. The Kaitchup (16 Jun 2025, paywalled) found the RTX 6000 Pro as fast as an H100 for LoRA at 30-40% lower cost. Fixstars measured Unsloth on a Max-Q at up to 3x faster with about 80% less memory than standard LoRA (Qwen3-8B/32B, GPT-OSS-120B). Unsloth's docs list support for the RTX 50 series, RTX PRO 6000 and B200.


**sources:**

- https://www.exxactcorp.com/blog/benchmark/lora-fine-tuning-benchmark-on-nvidia-gpus
- https://eurokommerz.at/blog/nvidia-rtx-pro-6000-real-benchmarks/
- https://kaitchup.substack.com/p/faster-and-cheaper-than-the-h100
- https://zenn.dev/fixstars/articles/6000-max-q-llm-finetuning
- https://unsloth.ai/docs/basics/training-llms-with-blackwell-rtx-50-series-and-unsloth

- **as_of:** Jun 2025 - Jun 2026
- **confidence:** medium

### 29. US household circuits limit how many cards can run on one outlet. Two 300 W cards fit a dedicated 15 A circuit; two 600 W cards or four 300 W cards need a dedic...

- **claim:** US household circuits limit how many cards can run on one outlet. Two 300 W cards fit a dedicated 15 A circuit; two 600 W cards or four 300 W cards need a dedicated 20 A circuit or 240 V.
- **evidence:** At 120 V a 15 A circuit gives 1,800 W, or 1,440 W continuous under the 80% rule; 20 A gives 2,400 W, or 1,920 W continuous; 240 V at 20 A gives 3,840 W continuous. Loads running 3 hours or more count as continuous, which covers a training night. Puget says a dual-RTX 5090 consumer build exceeds its largest 1,600 W 120 V power supply and a 15 A circuit; its dual 5090 / PRO 6000 rackmount needs 240 V; its 120 V quad-GPU 5U needs one 20 A or two 15 A circuits.

**sources:**

- https://www.slashgear.com/2205960/what-is-the-80-percent-rule-for-circuit-breakers/
- https://viox.com/uk/how-do-i-know-if-i-need-a-15-or-20-amp-breaker
- https://www.pugetsystems.com/blog/2025/10/28/our-approach-to-dual-geforce-rtx-5090-workstations/
- https://www.pugetsystems.com/?p=36315
- https://www.pugetsystems.com/?p=17416

- **as_of:** 2025-2026
- **confidence:** high

### 30. Warranties: RTX PRO cards carry 3 years, the RTX 5090 Founders Edition 3 years (per a US retailer), and used or modified cards typically none.

- **evidence:** NVIDIA's RTX PRO warranty page and PNY listings show a 3-year limited warranty. PNY's upgrade programme extends eligible models (RTX PRO 4500 and up) to 5 years in some regions. Best Buy lists 3 years of parts coverage on the 5090 FE. I could not check warranty terms for used data-center cards because the search budget ran out.

**sources:**

- https://www.nvidia.com/en-us/support/warranty/rtx-pro-workstation-graphics-cards/
- https://www.pny.com/en-eu/professional/resource-center/pny-upgrade-program
- https://www.bestbuy.com/site/6614151.p
- https://www.nvidia.com/en-us/support/warranty/graphics-cards/

- **as_of:** 2026
- **confidence:** medium

### 31. Price per GB of VRAM at December 2026 prices (my arithmetic): the cheapest memory is used 3090s, then used 4090s and the PRO 5000 72 GB. The RTX 5090 and data-c...

- **claim:** Price per GB of VRAM at December 2026 prices (my arithmetic): the cheapest memory is used 3090s, then used 4090s and the PRO 5000 72 GB. The RTX 5090 and data-center cards are the worst value for this workload.

**evidence:**

Derived from the prices above:
- Used 3090: about $67-71/GB
- Used 4090: about $113/GB
- PRO 5000 72 GB at its low listings: about $119-123/GB
- PRO 4500: about $128-144/GB
- L40S new: about $142/GB
- PRO 5000 48 GB: about $150-164/GB
- PRO 6000: about $158-200/GB
- RTX 5090: about $203-228/GB
- H200 NVL: about $199-239/GB
- H100 PCIe: about $369-450/GB


**sources:**

- https://www.pcprice.watch/gpu-buying-guide/rtx-3090-price-used-and-specs
- https://www.pcprice.watch/gpu-buying-guide/rtx-4090-price-used-and-specs
- https://gpuprix.com/us/gpus/rtx-pro-6000-blackwell
- https://www.tomshardware.com/pc-components/gpus/lowest-gpu-prices-tracking
- https://aliteq.com/h200-price

- **as_of:** 2026-12-04 (derived)
- **confidence:** medium


## options

### 1. RTX PRO 6000 Blackwell Max-Q 96 GB (new)

- **what_it_is:** GB202, 96 GB GDDR7 ECC, 1,792 GB/s, 300 W, dual-slot blower; bf16 about 439 TFLOPS dense; MIG up to 4 (needs VBIOS 98.02.55 or later and compute mode); no vGPU; no NVLink.
- **price_usd:** New about $15,138 (Dell) to $16,000 (NVIDIA Marketplace, out of stock); Newegg about $16,499-16,699, out of stock. Seen 2026-12-04; no in-stock December retail listing found. Used: none found.
- **pros:** Most VRAM per card at workstation power. Designed for up to 4 per workstation. Same price as the 600 W card. ECC, 3-year warranty. Can train a ~27B dense model with bf16 LoRA on one card (estimate). MIG 2x48 GB could let one card serve and train at once.
- **cons:** About $16k each. Scarce. 5-23% slower than the 600 W card. Blower noise not measured. Exposed to the Blackwell passthrough reset bug (the specific Max-Q device ID was reported in late 2026). MIG needs compute mode.
- **fit_for_project:** Best training card (GPU1) at $15-25k, and both cards at $25k+. Only option that gets the planned ~27B dense step to bf16 LoRA on one card without sharding.

### 2. RTX PRO 6000 Blackwell Workstation Edition 96 GB (new)

- **what_it_is:** Same chip and memory as the Max-Q; 600 W, dual-slot double flow-through; bf16 about 504 TFLOPS dense; MIG 4; no vGPU.
- **price_usd:** New: NVIDIA $16,000 (out of stock); US low about $16,290 (2 Dec 2026); Amazon $18,299.95 (3 Dec 2026); median asking price $19,000 (1 Dec 2026). Used or open-box on eBay about $16.1k-19.8k.
- **pros:** Fastest single workstation card. Fairly quiet alone (about 1 dBA above a 5090 FE in Gamers Nexus's test). Can be power-limited.
- **cons:** Meant for single-GPU systems. Four in one case hit about 90 C with no thermal margin (vendor test). 600 W strains 120 V circuits. Same reset-bug exposure.
- **fit_for_project:** Only as a single trainer next to a low-power serving card, with good airflow. For two or more cards choose the Max-Q at the same price.

### 3. RTX PRO 6000 Blackwell Server Edition 96 GB (new)

- **what_it_is:** Passive card, 300-600 W by cable strapping, 1,597 GB/s, MIG 4, supports vGPU 19.0 or later.
- **price_usd:** New about $18,900 (The Server Store, undated) to $19,500-20,500 (Gatewell, 8 Oct 2026, quantity 20+); eBay from $20,999 (November 2026).
- **pros:** Only RTX PRO 6000 with vGPU. Under vGPU the Proxmox host owns the GPU, so a guest shutdown may avoid the reset problem (not verified).
- **cons:** Needs a server chassis with high-pressure fans, which is loud at home. Costs more than the Workstation and Max-Q. vGPU needs a paid NVIDIA licence (cost not researched).
- **fit_for_project:** Only if the server sits in a rack or a separate room and the vGPU route is chosen. Not a home-office pick.

### 4. RTX PRO 5500 Blackwell 84 GB (new, 2026)

- **what_it_is:** New 2026 card: 84 GB GDDR7 ECC, 1,398 GB/s, 600 W, dual-slot, aimed at rack workstations, MIG 2x42 GB.
- **price_usd:** SHI Government MSRP $17,999 ($17,408.63 discounted); SHI commercial $20,238, backorder. Japanese launch around 18 Nov 2026.
- **pros:** Large memory; newest SKU.
- **cons:** Costs more than an RTX PRO 6000 but has less memory. 600 W. Barely available in the US.
- **fit_for_project:** Not recommended.

### 5. RTX PRO 5000 Blackwell 72 GB (new)

- **what_it_is:** GB202, 72 GB GDDR7 ECC, 1,344 GB/s, 300 W blower, dual-slot. MIG 2x36 GB per PNY, but one forum report says MIG is 'Not Supported' on this card.
- **price_usd:** New about $8,599 (Empowered PC) and $8,869 (lowest store, tracker) up to $11,999 (B&H, out of stock); 12-month median $12,500. December 2026 trackers.
- **pros:** Best price per GB among new pro cards at the low listings. 300 W blower suits a multi-GPU home build. 72 GB could serve 27B at Q8 or train 27B with QLoRA comfortably; 27B bf16 LoRA only maybe, at 2k tokens or fewer (estimate, must be measured).
- **cons:** Patchy availability and wide price spread. MIG uncertain. Same Blackwell reset-bug exposure.
- **fit_for_project:** Strong pick at $15-25k: two cards are about $17.2-17.8k at the low listings. Also a good serving card (GPU0) next to a PRO 6000.

### 6. RTX PRO 5000 Blackwell 48 GB (new)

- **what_it_is:** GB202, 48 GB GDDR7 ECC, 1,344 GB/s, 300 W blower, MIG 2x24 GB.
- **price_usd:** New about $7,199.99 (Newegg; tracker shows a price change on 27 Nov 2026) to $7,875 (lowest across 16 US retailers); eBay $6,999-10,379.
- **pros:** 300 W blower, ECC, 3-year warranty. MIG 2x24 GB lets one card serve in one slice and train a 4B model in the other. Enough for a 9B bf16 LoRA at long sequences, 27B QLoRA, and 27B served at Q8.
- **cons:** Cannot train 27B with bf16 LoRA. More expensive per GB than the 72 GB card. Reset-bug exposure.
- **fit_for_project:** Good pair at $15-25k (about $14.4-15.8k for two), or as the serving GPU next to a PRO 6000 at $25k+.

### 7. RTX PRO 4500 Blackwell 32 GB (new)

- **what_it_is:** GB203, 32 GB GDDR7 ECC, 896 GB/s, 200 W blower; about 200 TFLOPS bf16 dense (derived); Universal MIG listed (Server Edition 2x16 GB).
- **price_usd:** New about $4,100 (US low, in stock) to $4,500 (Micro Center); Empowered PC $4,249; 12-month low $2,500. December 2026 trackers.
- **pros:** Cheapest new card with warranty, ECC and a blower that suits 2-4 cards. Low power (four cards draw 800 W). Measured 2,777 tokens/s for 8B LoRA, scaling almost linearly to four cards. Possibly a 5-year PNY warranty in some regions.
- **cons:** 32 GB caps training at a 9B bf16 LoRA (about 4k tokens, estimate) or 27B QLoRA at short sequences. Lower bandwidth. Reset bug not reported for this chip in what I found, but treat it as at risk until tested.
- **fit_for_project:** Best new-card pick at $10-15k (two cards about $8.2-9.2k). Also a cheap serving card next to a PRO 6000.

### 8. RTX PRO 4000 Blackwell 24 GB (new)

- **what_it_is:** 24 GB GDDR7 ECC, 672 GB/s, 140-145 W, single-slot.
- **price_usd:** CDW $1,999 advertised, $1,502.99 sale (undated; December 2026 price not verified).
- **pros:** Single slot, very low power. Enough to serve the champion model up to 9B at Q8 with speech.
- **cons:** Slow bandwidth for serving. Too small to train 9B bf16 at long sequences. Price unverified.
- **fit_for_project:** Possible low-cost serving GPU (GPU0) next to a big training card.

### 9. GeForce RTX 5090 32 GB (new or used)

- **what_it_is:** GB202 consumer card, 32 GB GDDR7, 1,792 GB/s, 575 W, bf16 209.5 TFLOPS dense with FP32 accumulate; no ECC, MIG, NVLink or official P2P.
- **price_usd:** New about $6,499 (Newegg, cheapest, early December 2026) to $7,299.99 (Amazon, 3 Dec 2026); MSRP $1,999. Used about $6,000-7,200. Aftermarket blower about $5,999.
- **pros:** High bandwidth, wide software support.
- **cons:** Costs more than a PRO 4500 and almost as much as a PRO 5000 48 GB, with less memory, half-rate bf16 training, no ECC or MIG, and 575 W. Has the passthrough reset bug. 3-4 slot coolers on most partner cards.
- **fit_for_project:** Not recommended at December 2026 prices.

### 10. GeForce RTX 4090 24 GB (used)

- **what_it_is:** Ada AD102, 24 GB GDDR6X, 1,008 GB/s, 450 W, bf16 165 TFLOPS with FP32 accumulate, FP8 supported; usually a 3-3.5-slot open-air cooler.
- **price_usd:** Used: eBay sold median about $2,706 (90 days, December 2026); asking median $3,341 (November 2026). New: effectively unavailable.
- **pros:** Mature passthrough; CloudRift reports it is not affected by the reset bug. Fast for its price. FP8 for serving.
- **cons:** No warranty. 450 W and thick coolers make two cards hard to fit and cool in a tower. Only 24 GB. No ECC or MIG.
- **fit_for_project:** $10-15k tier: two cards (about $5.4k) serve and train up to 9B bf16 at 2k tokens or fewer, with lower passthrough risk than Blackwell.

### 11. GeForce RTX 3090 24 GB (used)

- **what_it_is:** Ampere GA102, 24 GB GDDR6X, 936 GB/s, 350 W, 71 TFLOPS FP16/bf16 with FP32 accumulate, no FP8, 2-way NVLink; blower Turbo versions exist.
- **price_usd:** Used: eBay sold medians about $1,599-1,706 (November-December 2026); ordinary used about $1,275 (October 2026, small sample). NVLink bridge about $60-120.
- **pros:** Cheapest 24 GB; mature passthrough. Four cards give 96 GB for about $6.5k. The plan's 24 GB tier (9B bf16 LoRA at 2k tokens or fewer) is already defined.
- **cons:** About 4-6 years old, no warranty, slowest training here, high power per GB. The plan's $900-1,400 price is out of date.
- **fit_for_project:** Budget build at $10-15k (two cards, or four power-limited to 250-300 W), or a cheap serving GPU next to a PRO 6000.

### 12. Modified RTX 4090 48 GB blower (grey market)

- **what_it_is:** Chinese-reworked 4090 with 48 GB, blower cooler, 450 W.
- **price_usd:** About $3,750-4,633 (2026 listings).
- **pros:** 48 GB per card at a lower price than pro cards.
- **cons:** No NVIDIA warranty. Failure and fraud risk. Unofficial board and VBIOS.
- **fit_for_project:** Not recommended for a machine meant to run unattended every night for years.

### 13. NVIDIA L40S 48 GB (new or used)

- **what_it_is:** Ada data-center card: 48 GB GDDR6 ECC, 864 GB/s, bf16 362 / FP8 733 TFLOPS dense, 350 W passive; no MIG or NVLink; supports vGPU.
- **price_usd:** New about $6,799 (Amazon, late November 2026) to $7,569-10,710 (resellers, October 2026); used about $6,495-8,799.
- **pros:** Not affected by the Blackwell reset bug. ECC. Faster bf16 than a 5090.
- **cons:** Passive, so it needs server airflow (loud) or improvised fan shrouds. Costs about the same as a PRO 5000 48 GB but is slower and has no MIG.
- **fit_for_project:** Only for a rack in a separate room, where proven passthrough matters most.

### 14. NVIDIA A100 80 GB PCIe (used)

- **what_it_is:** Ampere: 80 GB HBM2e, 1,935 GB/s, bf16 312 dense, 300 W passive, MIG 7, 2-GPU NVLink bridge, no FP8.
- **price_usd:** Used eBay asking prices about $9,399-16,999; trackers from $11,333-12,500 (listings mostly undated). New listings far higher (one at $34,998).
- **pros:** 80 GB, MIG, mature passthrough.
- **cons:** Passive, about 5 years old, no warranty, no FP8. Costs as much as or more than a new PRO 5000 72 GB.
- **fit_for_project:** Poor value at these prices.

### 15. NVIDIA H100 PCIe 80 GB / H100 NVL 94 GB

- **what_it_is:** Hopper data-center cards, passive; H100 PCIe 2.0 TB/s; NVL 3.9 TB/s at 350-400 W; MIG 7; NVLink bridge.
- **price_usd:** H100 PCIe new $29,500-35,989 (Newegg, 17 Nov 2026); used asking prices $28,000-32,399 (September 2026). H100 NVL from $30,948.99 new; used asking prices $29,500-39,999.
- **pros:** Strong FP8 and bf16, HBM bandwidth, mature MIG and passthrough.
- **cons:** About $30k+ per card. Passive and loud in a server chassis. Overkill for single-node LoRA on a 2-27B model.
- **fit_for_project:** Not recommended for a home server.

### 16. NVIDIA H200 NVL 141 GB

- **what_it_is:** Hopper: 141 GB HBM3e, 4.8 TB/s, up to 600 W passive, MIG 7x16.5 GB, 2- or 4-way NVLink at 900 GB/s.
- **price_usd:** New about $28k-34k; CDW PNY $33,731.99 (17 Nov 2026, 4-6 week lead).
- **pros:** Most memory on one PCIe card.
- **cons:** Price, passive cooling, 600 W.
- **fit_for_project:** Not recommended. Only relevant if a single 141 GB card became a hard requirement.

### 17. DGX Station GB300 (complete system)

- **what_it_is:** Grace (Arm) plus Blackwell Ultra desktop with about 748-784 GB of coherent memory.
- **price_usd:** $85,000 (MSI) to about $160,182 (Dell store) to about $188,500 (partners); October-November 2026.
- **pros:** Huge memory, MIG, NVIDIA software stack.
- **cons:** Arm CPU, so no Proxmox VE and the three-VM design would have to be rebuilt. Far above the budget tiers.
- **fit_for_project:** Out of scope unless the budget is around $100k and the Proxmox design is dropped.

### 18. Build tier $10-15k total: 2x RTX PRO 4500 32 GB (new) or 2x used RTX 3090/4090

- **what_it_is:** Two-GPU layout: GPU0 serves the champion and speech, GPU1 trains and gates each night.
- **price_usd:** GPUs: 2x PRO 4500 about $8.2-9.2k; 2x used 3090 about $3.2-3.4k; 2x used 4090 about $5.4k (December 2026). The rest of the budget goes to the platform, assumed about $5-9k at 2026 RAM prices (see docs/research/web-searches/README.md; to be confirmed by the platform research).
- **pros:** No sleep downtime. 24-32 GB per card covers the plan through 9B bf16 LoRA. The PRO 4500 option is new with warranty and 200 W blowers; the used options avoid the Blackwell reset bug.
- **cons:** No path to 27B bf16 LoRA. Used cards have no warranty. Two PRO 4500s plus the platform reaches the top of the tier.
- **fit_for_project:** Recommended entry. Pick the PRO 4500s for warranty and low power, or used 4090/3090 cards for lowest passthrough risk and cost.

### 19. Build tier $15-25k total: 2x RTX PRO 5000 (48 or 72 GB), or 1x RTX PRO 6000 Max-Q plus a cheaper serving card

- **what_it_is:** Either two 300 W blower PRO 5000s, or a 96 GB training card plus a used 3090 or a PRO 4500 for serving.
- **price_usd:** 2x PRO 5000 48 GB about $14.4-15.8k; 2x PRO 5000 72 GB about $17.2-17.8k at the low listings (up to $24k at B&H prices); 1x PRO 6000 Max-Q about $15.1-16k plus a used 3090 about $1.6-1.7k (total about $16.8-17.7k) or plus a PRO 4500 about $4.1-4.6k (total about $19.2-20.6k). Platform extra.
- **pros:** The 72 GB or 96 GB option opens the ~27B step (bf16 LoRA on 96 GB; maybe on 72 GB, must be measured). Total draw of about 600-900 W fits a dedicated 15 A circuit.
- **cons:** PRO 6000 combinations push the total to the top of the tier. Blackwell reset-bug exposure. Supply is thin.
- **fit_for_project:** Recommended middle tier. Two PRO 5000 72 GB cards give the most VRAM per dollar if stock appears; PRO 6000 Max-Q plus a used 3090 is the cheapest way to a 96 GB trainer.

### 20. Build tier $25k+ total: 2x RTX PRO 6000 Max-Q (expandable to 4), or Max-Q plus PRO 5000 48 GB

- **what_it_is:** Two (later four) 96 GB 300 W blower cards in a workstation that supports up to four.
- **price_usd:** 2x Max-Q about $30.3-32k; Max-Q plus PRO 5000 48 GB about $22.3-23.9k; 4x Max-Q about $60.5-64k (December 2026 listings, platform extra).
- **pros:** Each card can train ~27B bf16 LoRA (estimate) while the other serves 27B at Q8 with speech and vision. Room for experiments. NVIDIA designs the Max-Q for up to four per workstation.
- **cons:** $30k+ for GPUs. Four cards need about 1.6 kW, so a dedicated 20 A circuit or 240 V. Blower noise. Blackwell reset-bug exposure.
- **fit_for_project:** Recommended top tier. Data-center cards (H100/H200) are worse value and loud at home.


## implications_for_plan

- Update the price table in PLAN.md section 1. A used RTX 3090 now sells for about $1.6-1.7k (not $900-1,400). An RTX 5090 is about $6.5-7.3k new (not about $4,000). An RTX PRO 6000 is about $15-19k. Mark the figures 'US prices, early December 2026' and re-check them at purchase, because prices rose through 2026 and the GDDR7 shortage is forecast to last into 2027-2028.
- With a budget over $10k, make the two-GPU layout (M10) the default design. GPU0 serves the champion all night; GPU1 trains, converts and runs the gate exam. Sleep then has no downtime. Keep the single-GPU sleep path as the fallback for when one card fails.
- Extend the 'Model ladder by GPU' table with 32, 48, 72 and 96 GB rows. These are my rough estimates of peak bf16 LoRA memory (weights + LoRA optimizer + checkpointed activations + logits), to be replaced by measurements. 9B: about 24 GB at 2k tokens and about 32 GB at 8k. ~27B dense: about 62-64 GB at 2k, about 70 GB at 4k, about 80+ GB at 8k. So 27B bf16 LoRA needs a 96 GB card, 72 GB is borderline at 2k or less, and 32-48 GB means 27B only with QLoRA. Serving 27B at Q8_0 takes about 29 GB plus KV cache, so a 48 GB serving card is comfortable; 32 GB would need Q6_K or smaller.
- Blackwell passthrough risk. Add an M0 acceptance test of at least 10 brain-VM stop/start cycles without a host reboot, run inside the retailer's return window, alongside the existing '5 host reboots' check. Write a runbook: if the GPU reset fails, cold power-cycle the host. That argues for a board with a BMC/IPMI or a switched PDU (platform research should weigh this). gpu-steward must swap models by restarting llama-server inside the VM, never the VM itself, which the plan already does. sl-kill and the UPS shutdown remain acceptable because they are rare events or full power-offs.
- Fallbacks if the reset test fails: (a) run the brain as a Proxmox LXC container using the host's NVIDIA driver, with no passthrough. This is weaker isolation and changes the safety model, so it needs a design decision. (b) Use RTX PRO 6000 or 4500 Server Edition cards with vGPU, which need a server chassis and a paid licence. (c) Use pre-Blackwell cards (RTX 4090/3090, L40S, A100), which are reported unaffected.
- Driver pins: require the 'open' NVIDIA kernel module packages (for example nvidia-driver-580-server-open or newer) in the brain VM, because Blackwell does not work with the proprietary modules. CUDA 12.8.1 in the trainer image is the minimum for Blackwell (sm_120). The pinned llama.cpp CUDA build must include architecture 120. Hold the driver packages as the plan already does (F3).
- Treat MIG as an experiment, not the baseline. One RTX PRO 6000 split 2x48 GB (or a PRO 5000 split 2x24 GB) could serve and train at the same time on a single card. It needs VBIOS 98.02.55 or later, compute mode (no display), and an idle GPU to re-partition, which would rule out a full-96 GB 27B training run. Whether MIG can be enabled inside a passthrough VM still needs verifying.
- Do not pay for NVLink or P2P. The plan never splits one model across GPUs: one GPU serves, the other trains, and vLLM runs one adapter per instance. P2P is unreliable on RTX PRO Blackwell and unlikely to work inside VMs.
- Power and noise. Two 300 W cards plus the platform draw about 0.9-1.1 kW, which fits a dedicated 15 A circuit. Two 600 W cards or four 300 W cards need a dedicated 20 A circuit, 240 V, or power limits. Training nights count as continuous loads (80% rule). Size the UPS for the night-time training load. gpu-steward's 85% power limit is still useful: on the PRO 6000, 300-450 W keeps most serving speed. Prefer active blower cards (Max-Q, PRO 5000, PRO 4500) and avoid passive data-center cards unless the server sits in a rack in a separate room.
- Drop the RTX 5090 from the upgrade list. At December 2026 prices it costs more per GB than a PRO 4500 or PRO 5000 and trains bf16 at half rate. It has no ECC or MIG and has the reset bug. PRO cards add ECC, which helps a machine that trains every night.
- With a 96 GB card, LoRA on ~30B-class mixture-of-experts models becomes feasible in principle (Fixstars ran GPT-OSS-120B with Unsloth on a Max-Q). The 'never MoE learners' rule would then be a policy choice rather than a hardware limit. Keep the rule unless it is re-decided explicitly.
- Training speed stops being the bottleneck. At about 2.8k tokens/s (PRO 4500) to 5k tokens/s (PRO 6000) for 8B LoRA, the training step at 9B shrinks to minutes or tens of minutes. A 27B step is roughly 3x slower per token, which only matters on 96 GB cards. Night budgets in capacity.yaml should come from the week-1 benchmark on the actual cards.
- Buying: order from a seller that confirms the VBIOS version (needed for MIG), offers a return window long enough for the passthrough stress test, and provides the 3-year warranty (or PNY's 5-year upgrade where offered). Do not buy modified 48 GB 4090s or aftermarket blower 5090s for this machine. If the user lives outside the US, prices, availability and 230 V circuits (which make 2-4 GPUs easier) all change.

## open_questions

- Has NVIDIA shipped a VBIOS or firmware fix for the Blackwell reset failure by the purchase date? Does it also affect the RTX PRO 4500 (GB203) and the current Max-Q revision? Has the 'avoid FLR' quirk been merged into the Proxmox VE 9 kernel?
- Can MIG be enabled and used from inside a Proxmox passthrough VM on the RTX PRO 6000 Workstation or Max-Q, including switching to compute mode from the guest?
- What are the measured peak VRAM and step times for Unsloth bf16 LoRA on Qwen3.5-9B and the planned ~27B dense model at 2k, 4k and 8k tokens? This decides whether 72 GB is enough for 27B or 96 GB is required.
- Do RTX PRO cards really run bf16 with FP32 accumulate at full rate (about 504 TFLOPS dense)? Spec sites disagree, and the matmul figure of about 534 versus 235 TFLOP/s against the 5090 had no identifiable source.
- December 2026 in-stock prices for the RTX PRO 6000 Max-Q, the RTX PRO 4000, and the RTX PRO 5000 72 GB. The listings I found were out of stock, undated, or far apart.
- What does the NVIDIA vGPU / AI Enterprise licence cost, if the Server Edition plus vGPU route is chosen to avoid passthrough resets? Not researched because the search budget ran out.
- Warranty terms and actual sold prices for used A100 80 GB PCIe and H100 cards. Not researched because the search budget ran out.
- Will the RTX 50 Super (rumoured 24 GB 5080 Super) or any Rubin card appear at CES 2027 before the purchase, and would that lower RTX PRO prices?
- Where will the server sit (closet, basement, office)? Which circuits are available (15 A or 20 A at 120 V, or 240 V)? What is the user's country? These decide Max-Q versus passive cards and the GPU count.
- Is a host cold power cycle after a rare brain-VM restart acceptable to the user? If not, the design should move to pre-Blackwell cards or an LXC brain.
- The RTX PRO 6000 forum reports of full-chip resets during sustained inference and silent freezes under bursty load: are they isolated cases or a pattern on current drivers (595/610/620)?
- Note on method: direct page fetches were blocked by the session's network policy (tomshardware.com, thundercompute.com, images.nvidia.com), so primary pages were read only through search-engine extraction. Retailer pages should be opened directly before buying.

