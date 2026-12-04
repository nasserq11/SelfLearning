# Follow-up: two RTX 6000 Ada 48 GB vs two RTX PRO 4500 Blackwell 32 GB

The first buying guide never priced new Ada cards, which have no reported passthrough reset defect. This comparison builds and prices that option, and an independent fact-checker verified it.

## Recommendation

Make two RTX 6000 Ada 48 GB cards the primary pick, on the same Threadripper PRO and WRX90E-SAGE SE platform. This holds if you can buy two new, boxed cards from an authorized US reseller for about $9,600 each or less, with PNY or NVIDIA's 3-year warranty and at least a 30-day return window. The whole server then costs about $25.5-33k, which is $6-9k more than the RTX PRO 4500 build.

Why:
- **Fewer GPU wedges.** This machine runs unattended and restarts its brain VM as a routine part of its design: update windows, recovery paths and UPS shutdowns. Ada cards have no reports of Blackwell's unfixed passthrough reset defect or of its GSP hangs under long llama.cpp runs. So you avoid the 'cold-cycle the host through the BMC' machinery as a normal operating mode.
- **More room.** 50% more memory per card gives:
  - 9B training at 8k;
  - growth-spurt distillation on one card;
  - a surviving card that can keep serving and training if the other dies;
  - a 27B served at Q8_0 for experiments.
- **Faster.** On paper it has 1.8x the bf16 compute; in practice LoRA should be an estimated 1.3-1.6x faster. Prompt processing is about 45% faster and decode about 5% faster.

The price you pay:
- about $6-9k more;
- about 200 W more at peak (about 1.2 kW, still inside a 15 A circuit);
- louder blowers (cap them at about 250 W if needed);
- a card that went end of life in April 2026, with shrinking stock and rising prices. Decide soon.

Order the cards together with the platform, so that the reset-torture test and the 72-hour soak still fit inside the cards' return window. Register both cards for warranty, and get the RMA replacement terms in writing.

The two-RTX PRO 4500 build becomes the fallback. Choose it if two new Ada cards cannot be found at that price with warranty, or if lower cost, lower noise and heat, and a current-production card matter more to you than passthrough risk. If you choose it, keep every Blackwell safeguard from the guide:
- BMC cold cycle and watchdog;
- a guest that unloads the driver cleanly, with nvidia_drm and nvidia_modeset blacklisted;
- a pinned kernel;
- the torture test inside the return window;
- a fallback decided before buying.

Do not buy used RTX 6000 Ada cards: they cost about the same as new and carry no warranty.

## Fact-check: does the recommendation hold?

Yes, with a corrected price condition and some added caveats. The reason for choosing Ada holds up.

**What holds:**
- Linux 7.4-rc5 still has no reset fix (FLR quirk) for any NVIDIA GPU, and driver 620.85.02 has no fix either.
- Blackwell GB203 cards keep showing passthrough reset failures. The RTX PRO 4000 Blackwell, which uses the same GB203 chip as the PRO 4500, also shows full-chip resets during LLM inference.
- No reset-defect reports exist for Ada, and CloudRift's tests found the RTX 4090 (same AD102 chip) unaffected.
- 48 GB per card and 1.8x the bf16 compute on paper are confirmed.

**What changes:**
1. **Price.** The $7.07-7.16k offers are government-only (CDW-G), marketplace, or from an unknown seller. Authorized prices are $8,669 (CDW), $8,949 (Thinkmate) and $9,553 (SHI). The Ada build is therefore about $28.5-33k. The RTX PRO 4500 now sells for $4.5-5.2k in stores, so the like-for-like premium is about $7-10k, not $6-9k. The "$9.6k a card or less" condition is still met at CDW and Thinkmate, and CDW-G shows 181 units, so availability looks fine.
2. **Price trend.** Prices are not rising. They peaked in October at about $9.6k (lowest marketplace average) and fell about 20% by December. Stock is still finite, but the urgency argument is weaker.
3. **Lower risk, not no risk.**
   - GSP timeouts (Xid 119) are reported on the RTX 4090.
   - Kernel 6.17 and 7.0 regressions hit both card families.
   - The usual Ada fix, NVIDIA's display-mode tool, comes with NVIDIA's warning that it can permanently disable the board and system on systems that are not vGPU-certified.
   - Compute mode may switch ECC on, leaving about 45 GB usable per card instead of 48.
4. **Driver support argument.** Drop the PNY Long-Life Program claim; it covers enrolled LLP SKUs only. NVIDIA's driver policy is the better argument: current branches still support Turing, and the R620 long-term branch runs to about Sep 2029.
5. **Platform.** "No BMC on TRX50" is wrong. The Supermicro H13SRA-F (TRX50 with an AST2600 BMC) could cut about $2k from either build.
6. **Return window.** CDW and Newegg charge up to 15% restocking on opened cards, so returning two non-defective Ada cards after the torture test could cost about $2.6-2.9k. Get the return terms in writing.

Net: for an unattended Proxmox server, paying about $7-10k to avoid the Blackwell reset and full-chip-reset risk is a defensible choice, and the evidence supports Ada as the primary pick. Make it conditional on:
- two boxed PNY retail cards from an authorized reseller at $9.6k each or less;
- written return and warranty terms;
- testing passthrough in the default display mode first, and switching to compute mode one card at a time only if needed.

The two-RTX PRO 4500 build stays the fallback.

Research limits: blog.pny.com, farnell.com and techpowerup.com could not be fetched from this session, and forum.proxmox.com and NVIDIA's forums were read only through search extracts. Linux master and the NVIDIA README were read directly.

## Head to head

| Aspect | 2x RTX 6000 Ada 48 GB | 2x RTX PRO 4500 32 GB | Winner |
|---|---|---|---|
| Passthrough and stability risk (Proxmox VE 9, unattended) | Low. No reports were found of the FLR/WPR2 reset defect or GSP hangs on Ada pro cards. CloudRift found the RTX 4090 (same AD102 chip) unaffected.  The known quirks have known fixes: compute display mode for Linux guests, MMIO window sizing, and a nova_core blacklist.  A few anecdotes remain: - a 4090 wedged after a Linux desktop guest shut down on PVE 9.0.3 (unresolved); - one Xid 79 on a new RTX 6000 Ada (2025).  It works with the open or the proprietary driver; NVIDIA's README lets the proprietary one run with GSP off (check on R580). Normal VM restarts are fine, and the BMC is only a safety net. | Medium. GB203 belongs to the GB20x family with the unfixed reset defect: no Linux quirk at 7.4-rc5 and no fix in driver 620.85.02. Reports on PVE 9: - passthrough failures on GB203 cards (RTX PRO 4000 #1523, RTX 5070 Ti, RTX 5080); - GSP hangs under long llama.cpp load on GB202 (#1111).  It runs only on the open modules, where GSP is mandatory. It needs BMC cold cycles, a watchdog, and possibly the rule 'brain VM restart = host power cycle'. | Ada |
| VRAM headroom | 48 GB per card allows: - 9B bf16 LoRA at 4k with 20+ GB spare, and at 8k; - batch sizes above 1; - the plain-TRL distill image and GS2 distillation on one card; - one card serving and training the 9B if the other fails; - 27B at Q8_0 for serving, and 27B QLoRA experiments.  It cannot do 27B bf16 LoRA, which needs 56 GB or more. | 32 GB per card: - 9B bf16 LoRA at 4k fits (Unsloth says 22 GB; 22-26 GB estimated); - at 8k it is borderline; - plain PEFT 9B (25-35 GB, estimate) and GS2 distillation are tight or do not fit; - no single-card failover at 9B; - 27B only at Q6_K for serving. | Ada |
| Training speed (bf16 LoRA on GPU1) | 364 TFLOPS dense bf16 with FP32 accumulate (1,457 FP8-sparse AI TOPS divided by 4). Estimated 1.3-1.6x the PRO 4500 in practice: about 30-60 min of training for a 5M-token 9B night (estimate). | About 202 TFLOPS (1,617 FP4-sparse AI TOPS divided by 8). Exxact measured 2,777 tok/s on Llama-3.1-8B LoRA (512-token sequences, batch 2; June 2026). About 45-80 min for a 5M-token 9B night (estimate). | Ada. It matters less than it looks, because GPU1 has all night either way. |
| Serving speed (GPU0, llama.cpp) | 960 GB/s. Scoreboard, Llama 2 7B Q4_0 with flash attention: 179.5 t/s decode, 10,577 t/s prompt. Estimated 9B Q8_0: about 70-80 tok/s single-stream. | 896 GB/s. Same test: 168.9 t/s decode, 7,252 t/s prompt. Estimated 9B Q8_0: about 65-78 tok/s. | Ada: about 5% faster decode and about 45% faster prompt processing. |
| Power, heat and the US 15 A circuit | 2x 300 W. Worst case about 1.2 kW at the wall, 83% of the 1,440 W continuous limit. Training night about 0.6-0.8 kW. Up to about 4,100 BTU/h. About 17 W idle per card. | 2x 200 W. Worst case about 0.98 kW (68%). Training night about 0.5-0.65 kW. About 3,300 BTU/h. | PRO 4500 |
| Noise | Two 300 W blowers; no dBA figure published. ServeTheHome says it runs warm and leans on case airflow, and there are throttling reports near 90 C in tight cases. It can be capped at about 250 W. | Two 200 W blowers; no dBA figure published. They move a third less heat. | PRO 4500 (likely; measure it) |
| Warranty | 3 years from receipt (PNY or NVIDIA), but only if bought new from an authorized reseller; used and marketplace units are not covered. Because the card is out of production, an RMA may come back as a 'similar or superior' substitute, possibly Blackwell. | 3 years. It is a current product, so a like-for-like replacement is likely. PNY's upgrade programme extends eligible models (PRO 4500 and up) to 5 years in some regions (unverified). | PRO 4500 |
| Availability | End of life: PNY's last order date was 15 Apr 2026, B&H lists it as discontinued, and NVIDIA's store is out of stock. Leftover stock appears at CDW, Newegg, Thinkmate and SHI in undated listings. | In production. US trackers showed stock in Oct-Dec 2026. | PRO 4500 |
| Price (US, new, December 2026 snapshots) | $7,160-9,610 a card (undated listings seen 4 Dec 2026). Two cards about $14.3-19.2k; whole build about $25.5-33.0k. | $4,100-4,900 a card (Dec 2026 trackers; GPUPrix low $4,900 on 22 Oct 2026). Two cards $8.2-9.8k; whole build $19.4-23.6k. | PRO 4500 (about $6-9k cheaper) |
| Future path to a 27B adult | Now: one 48 GB card can serve a 27B at Q8_0 and run QLoRA experiments.  Later: add a 96 GB RTX PRO 6000 Max-Q as the trainer, and an Ada card serves the 27B at Q8_0. Three cards peak near 1.5 kW (estimate), so cap power or use a 20 A circuit, or retire one Ada card. | Now: a 27B only at Q6_K for serving experiments.  Later: the same Max-Q add-on, with a PRO 4500 serving the 27B at Q6_K. Three cards peak near 1.3 kW (estimate). | Ada, slightly. Both bring Blackwell back at the 27B step. |
| Driver longevity | Listed in NVIDIA's 620.85.02 driver (Dec 2026), on both the open and proprietary flavours. The R620 long-term branch runs to about Sep 2029, and PNY says Ada is supported until 2030. NVIDIA dropped Maxwell to Volta roughly 8-11 years after launch, so Ada likely lasts into the early 2030s (inference). | The newest architecture, so it will be supported longest. Open modules only. | PRO 4500 |
| Fit with the repo's software stack | sm_89 is already in the llama.cpp build list (75;86;89;120) and in torch cu130. Prebuilt causal-conv1d and flash-linear-attention builds commonly cover sm_89. It has FP8; it lacks FP4, which the plan does not use. | sm_120 is supported, but causal-conv1d needs a CUDA 12.8+ build. It has FP4, which the plan does not use. | Ada (small) |
| Overall for unattended nightly learning on Proxmox | More reliable in a VM, with more room and more speed. It costs more, draws more power, is louder, and must be bought soon from leftover stock. | Cheaper, cooler, quieter and in production, but it carries an unfixed passthrough defect that the design has to work around. | Ada, if two new cards with warranty can be had for about $9.6k each or less |

## The Ada build

**Total:** About $25.5-33.0k in total:
- platform $11.2-13.8k, from the guide's Oct-Dec 2026 prices;
- two new RTX 6000 Ada at $7,160-9,610 each (undated listings seen 4 Dec 2026).

With the 9955WX and 2x 2 TB drives: about $23.4-30.7k.

That is about $6.1-9.4k more than the guide's RTX PRO 4500 build ($19.4-23.6k).

Notes:
- PSU, cooler, case and backup disk are estimates.
- All GPU listings are undated; re-quote on the day.
- Tax, shipping and any electrician are extra.

### Parts

- GPUs: 2x NVIDIA RTX 6000 Ada Generation 48 GB. Buy the PNY VCNRTX6000ADA-PB retail box or the NVIDIA-branded 900-5G133-2250-000. Specs: AD102, 18,176 CUDA cores, 48 GB GDDR6 ECC on a 384-bit bus, 960 GB/s, 300 W, one 16-pin CEM5 plug, dual-slot blower, PCIe 4.0 x16.
  
  It is END OF LIFE:
  - PNY's last order date was 15 Apr 2026.
  - B&H lists it as discontinued.
  - NVIDIA's store lists it at $6,800 but out of stock (seen via search, 4 Dec 2026).
  
  NEW, US listings (all undated, seen via search on 4 Dec 2026):
  - Newegg $7,159.99
  - CDW $8,662.99 (another snapshot $9,605.99)
  - CDW-G $7,072.27 with 181 in stock. This is CDW's government site, so the price may not be open to a home buyer.
  - Thinkmate $8,949
  - SHI $9,553
  
  Trackers:
  - GPU Poet's December 2026 page: marketplace deals from $7,283; eBay-based lowest average $7,666 (typical $8,769).
  - GPUPrix: US low $7,499, page last updated 17 Aug 2026.
  
  Budget $7,160-9,610 a card, or $14.3-19.2k for two.
  
  USED costs about the same and has no PNY warranty: eBay lowest averages were $8,528 in Sep and $9,580 in Oct 2026 (GPU Poet), and one refurbished unit is listed at $5,599.99 (undated). So buy new from an authorized reseller.
- OEM-branded versions of the same card cost more (all undated):
  - Dell 490-BJMS: $9,368.39 at Staples; SHI lists an MSRP of $11,249.99.
  - HP 79C23AA: CDW lists 'HP NVIDIA RTX 6000 48 GB' at $10,917.99, but the listing does not say Ada.
  - Lenovo 4X61L84590: SHI MSRP $15,598.99; out of stock in the UK.
  
  The Dell Precision 7960 tower was sold out (earlier research). OEM warranty terms may assume the card sits in the OEM's own system. Not recommended.
- CPU: AMD Threadripper PRO 9965WX, 24 cores, as in the guide. $2,700-3,050 (B&H and Newegg $2,699.99, CDW $3,051.99; undated listings seen 4 Dec 2026).
  
  Option: the 16-core 9955WX (launch MSRP $1,649; no December 2026 street price found) saves about $1,050-1,400.
- Board: ASUS Pro WS WRX90E-SAGE SE, as in the guide. $1,220-1,650 (Newegg sale $1,219.99 in Oct-Nov 2026; CDW $1,497.99 on 28 Oct 2026).
  
  Why it stays: the cards run at PCIe 4.0, so the board's Gen5 lanes give them nothing. What matters is:
  - the AST2600 BMC with its own VGA output, which gives a host console once both cards are in compute (display-off) mode, plus a watchdog and remote power;
  - four double-spaced x16 slots (1, 3, 5 and 7).
  
  Put the cards in slots 1 and 5, so each blower has a free double slot in front of its intake. Slots 3 and 7 stay free for a later 96 GB card.
- RAM: 128 GB DDR5-6400 ECC RDIMM (4x 32 GB). $4,000-5,400 (Capital & Compute: 32 GB for $1,012 on 16 Nov 2026).
- Storage: 2x 4 TB NVMe as a ZFS mirror (Samsung 990 Pro 4 TB at $779.99-799.99, Nov 2026). $1,560-1,600.
- PSU: 1,600 W ATX 3.1 with two native 12V-2x6 cables, e.g. MSI MPG Ai1600TS. About $450-550 (estimate). Each card draws 300 W through one 16-pin plug, half that connector's 600 W rating.
- Other parts (cooler, case, PBS disk are estimates):
  - sTR5 tower cooler: about $150.
  - EEB tower with strong front intake and dust filters: about $250-350.
  - PBS backup disk: about $150-300.
  - UPS: CyberPower PR1500LCD, 1,500 VA / 1,500 W pure sine. About $700 (2026, undated).
- Tool: NVIDIA Display Mode Selector. Free, but NVIDIA must approve the download.
  - Run it once per card on bare metal, before Proxmox binds the cards to vfio-pci, to set compute (display-off) mode.
  - On a two-card server, run it before either card is passed through.
  - Use a current version: early versions did not recognise the RTX 6000 Ada.
- Cheaper BMC platforms were checked; none fits better:
  - Supermicro H13SAE-MF (AM5, BMC, $474.70-582.99, undated): micro-ATX, at most 192 GB ECC UDIMM per Supermicro, an unverified slot layout for two dual-slot cards, and no third-card path.
  - EPYC SP5 server boards (e.g. ASRock Rack GENOAD8X-2T/BCM, end of life at one reseller): built for loud server airflow.
  - TRX50 boards: no BMC, and Threadripper has no iGPU for a host console.
  
  The only clean saving is the 9955WX on the same board.

### Power and noise

PEAK at the wall: about 1.2 kW (estimate: 2x 300 W GPUs + 350 W CPU + about 150 W for the rest, at 92% PSU efficiency).
- That is 83% of a 15 A / 120 V circuit's 1,440 W continuous limit, so it fits. Give it a circuit with nothing else heavy on it.
- The PRO 4500 build peaks at about 0.98 kW (68%).

TYPICAL training night: about 0.6-0.8 kW (PRO 4500 build: 0.5-0.65 kW). GPU1 trains at about 300 W, GPU0 serves lightly, and the CPU is partly busy.

IDLE: ServeTheHome measured about 17 W per card idle and about 305 W under load. The whole box idles at about 130-220 W (estimate).

UPS: the PR1500LCD runs at about 80% load at the absolute peak, about 7-10 min of runtime (estimated from CyberPower's 4.7-6.5 min at full load and 17.9 min at half load). That is far more than the plan's 2-minute stop rule needs.

HEAT: up to about 4,100 BTU/h (PRO 4500 build about 3,300).

RUNNING COST vs the PRO 4500 build: about 0.3-1.0 kWh more a night, roughly $20-65 a year at 18.2 c/kWh.

NOISE: no dBA figure is published for either card. Two 300 W blowers move 50% more heat than two 200 W blowers, so expect a louder box under load.
- ServeTheHome says the card runs warm and leans on case airflow.
- One owner reported 85 C at about 70% fan.
- NVIDIA forum users report thermal throttling near 90 C in tight cases.

Mitigations:
- slots 1 and 5;
- strong front intake;
- a power cap with nvidia-smi -pl, e.g. 250 W. Check the card's allowed range; the cost is an estimated 5-10% of speed.

Keep the box out of bedrooms, and measure noise at 1 m at night during the soak.


### What it enables

LAYOUT: the same as the guide. GPU0 serves the champion all night; GPU1 trains, converts and runs the gate. No sleep downtime.

MORE ROOM PER CARD (48 GB vs 32 GB). Unsloth lists bf16 LoRA needs as 2B 5 GB, 4B 10 GB, 9B 22 GB, 27B 56 GB. All the following are estimates:
- 9B at 4k (about 22-26 GB) leaves 20+ GB spare, enough for a per-device batch above 1.
- 9B at 8k (about 26-32 GB) fits easily; on 32 GB it is borderline.
- The plan's plain-TRL distill image and the plain PEFT fallback (about 25-35 GB for 9B at 2-4k) fit.
- Growth-spurt GS2 on-policy distillation (a 4B bf16 teacher plus a 9B LoRA student, about 31-40 GB) fits on one card without the quantized teacher or QLoRA student that the design requires on smaller cards.

FAILOVER: if one card dies, the survivor can serve the 9B (about 10-12 GB) and train it (about 22-26 GB) at the same time, about 34-38 GB in all. Learning nights continue with no downtime. This needs a gpu-steward change (MPS or time-slicing with memory caps). A 32 GB card cannot do this, so that build falls back to the one-GPU sleep.

SPEED. Training:
- On paper the bf16 tensor rate is 364 vs about 202 TFLOPS dense, 1.8x.
- In practice LoRA should be an estimated 1.3-1.6x faster, so a 5M-token 9B night trains in about 30-60 min instead of 45-80 min (estimates).

Serving:
- Decode is about 5% faster (llama.cpp tg128 179.5 vs 168.9 t/s).
- Prompt processing is about 45% faster (pp512 10,577 vs 7,252 t/s).
- 9B at Q8_0 decodes at about 70-80 tok/s single-stream (estimate).
- The gate is prefill-heavy, so it should run about 1.2-1.4x faster (estimate).

27B BEFORE ANY 96 GB CARD:
- One 48 GB card can serve a 27B at Q8_0 (about 29 GB plus KV cache; about 24 tok/s decode, estimate).
- GPU1 can run 27B QLoRA experiments (about 22-30 GB, estimate). Unsloth steers Qwen3.5 to bf16 LoRA and the plan trains in bf16, so these are experiments only.

27B LEARNER LATER: it still needs a 96 GB RTX PRO 6000 Max-Q (Blackwell, about $15-16.7k) as GPU1, with an Ada card serving the 27B at Q8_0.

SOFTWARE:
- sm_89 is already in the repo's llama.cpp build list (75;86;89;120) and in torch cu130.
- Ada runs bf16 and FP8.
- Both the open and the proprietary driver flavours work.
- The guide's 'g48x2' tier applies.


### Risks

1) AVAILABILITY AND PRICE. The card is end of life: PNY's last order date was 15 Apr 2026, B&H lists it as discontinued, and NVIDIA's store is out of stock.
- Only leftover channel stock remains, at $7.16-9.61k a card in undated listings.
- eBay-based averages jumped from about $5.3-5.8k (Jan-Aug 2026) to $8.5-9.6k (Sep-Oct 2026).
- Two matching new units may be hard to find, and prices are rising.

2) WARRANTY.
- PNY's 3 years runs from the sales receipt, for the original purchaser, and only for units sold by authorized resellers. Marketplace and used units are not covered.
- For a card that is out of production, PNY's EMEA terms allow replacement by a refurbished or new product of 'similar or superior specifications'. For a failed RTX 6000 Ada, that could be a Blackwell card with the reset defect. Get the reseller's and PNY's US RMA terms in writing.

3) PASSTHROUGH IS LOWER RISK, NOT ZERO RISK.
- Linux guests failed with 'RmInitAdapter failed' until the card was switched to compute mode with displaymodeselector (NVIDIA forum, 2023). Misusing the tool can damage the GPU.
- QEMU does not support resizable BAR (Proxmox staff), so size the VM's 64-bit MMIO window for both cards.
- The Linux 7.x nova_core driver binds every NVIDIA VGA or 3D device and knows AD102, so keep it blacklisted.
- On PVE 9.0.3, one user's RTX 4090 (the same AD102 chip) was unusable after a Linux desktop guest shut down, until the host restarted. A Windows guest was fine; the thread is unresolved.
- Another user's 4090 failed on kernel 6.17 but worked on 6.8.

Keep the guide's rules: a headless guest with nvidia_drm and nvidia_modeset blacklisted, a clean driver unload before poweroff, a pinned kernel, and the reset-torture test plus 72-hour soak inside the return window.

4) ISOLATED FAULTS AND HEAT.
- One 'fallen off the bus' (Xid 79) report on a new RTX 6000 Ada (Ubuntu 24.04, March 2025).
- Throttling reports near 90 C in tight cases.

5) POWER. About 1.2 kW worst case, and louder than the PRO 4500 build. A third card (96 GB) later pushes the peak to about 1.5 kW, which needs power caps or a 20 A circuit. Alternatively, retire one Ada card.

6) OLDER ARCHITECTURE. PCIe 4.0, GDDR6, no FP4, and NVIDIA will drop Ada before Blackwell. Support evidence:
- the NVIDIA 620.85.02 open-module README lists the card (10DE:26B1);
- the R620 long-term branch runs to about Sep 2029 (third-party lifecycle site);
- PNY's Long-Life Program says Ada is supported until 2030.

7) ECC. On GDDR6, enabling ECC may cost some usable memory; check nvidia-smi.

8) PRICES. Every new-card price is an undated snapshot. Re-quote on the day.

### Sources

- https://blog.pny.com/pnypro-news-2025-vol-9 (RTX 6000/5000/4500/4000 Ada in EOL; last order date 15 Apr 2026; read via search extract 4 Dec 2026)
- https://www.farnell.com/datasheets/4593007.pdf (EOL notice: RTX 6000 Ada replaced by RTX PRO 6000 Blackwell Max-Q; announced 30 Jul 2025; via search extract)
- https://www.techpowerup.com/gpu-specs/rtx-6000-ada-generation.c3933 (marked end of life; launch price $6,799)
- https://store.nvidia.com/en-us/nvidia-rtx/products/nvidia-rtx-6000-ada-generation/ ($6,800, out of stock, seen via search 4 Dec 2026)
- https://marketplace.nvidia.com/en-us/enterprise/laptops-workstations/nvidia-rtx-6000-ada-generation/ ($6,800 list)
- https://www.bhphotovideo.com/c/product/1753962-REG/pny_vcnrtx6000ada_pb_rtx_6000_ada_generation.html (Discontinued; non-retail NVIDIA version also discontinued at $7,499, undated)
- https://www.newegg.com/pny-vcnrtx6000ada-pb/p/N82E16814133886 ($7,159.99, undated)
- https://www.cdw.com/product/pny-nvidia-rtx-6000-ada-48gb-gpu/7275196 ($8,662.99; another snapshot $9,605.99; undated)
- https://www.cdwg.com/product/pny-nvidia-rtx-6000-ada-graphic-card-48-gb-gddr6/7275196 (CDW-G government: $7,072.27, 181 in stock, undated)
- https://thinkmate.com/product/pny/vcnrtx6000ada-pb ($8,949, undated)
- https://www.shi.com/product/45481237/NVIDIA-RTX-6000-Ada-Graphics-card ($9,553, undated)
- https://www.staples.com/dell-rtx-6000-ada-generation-nvidia-quadro-pci-express-4-0-48gb-gddr6-graphics-card-black-490-bjms/product_IM1Z38225 (Dell 490-BJMS $9,368.39, undated)
- https://www.shi.com/product/49408147/NVIDIA-RTX-6000-Ada-Generation (Dell 490-BJMS MSRP $11,249.99)
- https://www.cdw.com/product/hp-nvidia-rtx-6000-graphic-card-48-gb/7561524 (HP-branded RTX 6000 48 GB $10,917.99, undated; Ada not stated)
- https://www.connection.com/product/lenovo-nvidia-rtx-6000-ada-graphics-card-48gb-gddr6/4x61l84590/41650908 (Lenovo 4X61L84590)
- https://gpupoet.com/gpu/learn/price/december-2026/nvidia-rtx-6000-ada-generation (deals from $7,283; eBay lowest average $7,666, typical $8,769)
- https://gpupoet.com/gpu/learn/price/october-2026/nvidia-rtx-6000-ada-generation (lowest average $9,580)
- https://gpupoet.com/gpu/learn/price/september-2026/nvidia-rtx-6000-ada-generation (lowest average $8,528)
- https://gpupoet.com/gpu/learn/price/july-2026/nvidia-rtx-6000-ada-generation (lowest average about $5,350)
- https://gpuprix.com/us/gpus/rtx-6000-ada-generation (US low $7,499, no retailer stock; last updated 17 Aug 2026)
- https://www.nvidia.com/en-us/support/warranty/rtx-pro-workstation-graphics-cards/ (3 years from purchase)
- https://www.pny.com/en-eu/legal/warranty-emea (professional cards 3 years; replacement by refurbished or new product of similar or superior specifications)
- https://www.pny.com/professional/resource-center/long-life-program (Ada supported until 2030)
- https://www.pny.com/nvidia-rtx-6000-ada (300 W, 1x 16-pin CEM5, blower, dual slot)
- https://www.nvidia.com/en-us/products/workstations/rtx-6000/ (1,457 AI TOPS, FP8 with sparsity)
- https://hmc-tech.com/gpu/nvidia-rtx-6000-ada (364.25 TFLOPS dense BF16 / FP16 with FP32 accumulate)
- https://lenovopress.lenovo.com/lp2443-thinksystem-nvidia-rtx-pro-4500-blackwell-workstation-edition-pcie-gpu (RTX PRO 4500: 1,617 TOPS FP4 with sparsity)
- https://www.servethehome.com/nvidia-rtx-6000-ada-graphics-card-review-pny/ (about 17 W idle, about 305 W load, runs warm)
- https://knightli.com/en/2026/04/23/llama-cpp-gpu-benchmark-cuda-rocm-vulkan-scoreboard/ (RTX 6000 Ada scoreboard row: pp512 10,577, tg128 179.5 with FA)
- https://openclawdc.com/blog/is-the-rtx-pro-4500-worth-it-local-llm/ (RTX PRO 4500 scoreboard: pp512 7,252, tg128 168.9 with FA)
- https://github.com/ggml-org/llama.cpp/discussions/15013 (the scoreboard itself; not opened, github.com HTML blocked)
- https://llamaperf.com/gpu/rtx-pro-4500-blackwell-32gb (Qwen3.6-27B IQ4_XS: 45.19 t/s decode on RTX PRO 4500)
- https://www.exxactcorp.com/blog/benchmark/lora-fine-tuning-benchmark-on-nvidia-gpus (RTX PRO 4500: 2,777 tok/s Llama-3.1-8B LoRA, June 2026)
- https://unsloth.ai/docs/models/qwen3.5/fine-tune (bf16 LoRA VRAM: 2B 5 GB, 4B 10 GB, 9B 22 GB, 27B 56 GB; via translated copies)
- https://forums.developer.nvidia.com/t/passthrough-rtx-6000-ada-to-proxmox-vm-linux-driver-crash-follow-up-better-solution/258997 (RmInitAdapter crash fixed by compute mode)
- https://forum.proxmox.com/threads/pci-passthrough-not-working-with-proxmox8-and-rtx6000-ada.138848/ (two-card displaymodeselector caveat)
- https://forum.proxmox.com/threads/unable-to-passthrough-rtx-6000-ada.148373/ (QEMU lacks resizable-BAR support)
- https://developer.download.nvidia.com/display-mode-selector-tool/NVIDIA-Display-Mode-Selector-Tool-User-Guide_v08_Feb24.pdf (RTX 6000 Ada and RTX 5000 Ada supported; default display enabled, 256 MB BAR1)
- https://developer.nvidia.com/display-mode-selector-tool (approval required; misuse can damage the GPU)
- https://forum.proxmox.com/threads/passthrough-4090-lockup-linux-only.175456 (RTX 4090 wedged after Linux guest shutdown, PVE 9.0.3)
- https://forum.proxmox.com/threads/pcie-passthrough-crashes-host.184188/ (kernel 7.0 passthrough host crash, RTX 5090)
- https://www.tomshardware.com/pc-components/gpus/rtx-5090-pro-6000-bug-forces-host-reboot (RTX 4090 not affected by the Blackwell reset bug)
- https://raw.githubusercontent.com/torvalds/linux/master/drivers/gpu/nova-core/driver.rs (read 4 Dec 2026, Linux 7.4-rc5: binds all NVIDIA VGA/3D devices)
- https://raw.githubusercontent.com/torvalds/linux/master/drivers/gpu/nova-core/gpu.rs (AD102 and GB20x in the chipset list)
- https://raw.githubusercontent.com/torvalds/linux/master/drivers/pci/quirks.c (no NVIDIA FLR quirk for Ada or Blackwell at 7.4-rc5)
- https://raw.githubusercontent.com/NVIDIA/open-gpu-kernel-modules/main/README.md (version 620.85.02 lists RTX 6000 Ada 26B1 and RTX PRO 4500 2C31)
- https://endoflife.ai/nvidia/r620-linux (R620 long-term branch to Sep 2029; third party)
- https://download.nvidia.com/XFree86/Linux-x86_64/575.64/README/gsp.html (GSP can be disabled with NVreg_EnableGpuFirmware=0 on the proprietary flavour)
- https://forums.developer.nvidia.com/t/crash-on-rtx-6000-ada-on-ubuntu-24-04-gpu-has-fallen-off-the-bus/326446 (Xid 79 anecdote, March 2025)
- https://forums.developer.nvidia.com/t/rtx-6000-ada-lovelace-fan-speed-management-for-linux/308048 (runs hotter than 4090s; fan control)
- https://www.supermicro.com/en/products/motherboard/H13SAE-MF (AM5 board, 192 GB ECC UDIMM)
- https://www.newegg.com/asus-pro-ws-wrx90e-sage-se-eeb-motherboard-amd-wrx90-str5/p/N82E16813119667 (platform prices as in the guide)
- https://capitalandcompute.net/memory-prices/server/ (32 GB RDIMM $1,012, 16 Nov 2026)
- https://m.cdw.com/product/cyberpower-sinewave-1500va-1500w-smart-app-ups/7696458 (PR1500LCD runtime 6.5 min full, 17.9 min half load)

## Other cards checked

- RTX 5000 Ada Generation 32 GB. Specs: AD102, 12,800 CUDA cores, GDDR6 ECC, 576 GB/s, 250 W blower, 1,044.4 TFLOPS tensor (about 261 TFLOPS dense bf16).
  
  New US prices (all undated):
  - Dell $4,479.99 (out of stock)
  - Newegg $4,580-4,980
  - Thinkmate $4,799
  - CDW $4,912.99
  - PCNation $4,927.15 (in stock)
  - SHI $5,712
  - a Newegg refurbished listing at $3,506.99
  
  It is on PNY's end-of-life list (last order date 15 Apr 2026). Against the RTX PRO 4500 it has the same 32 GB, a similar price and more bf16 compute (about 261 vs 202 TFLOPS on paper). But it has 36% less memory bandwidth, so a 9B at Q8_0 would decode at only about 45-50 tok/s (estimate). It is a low-risk 32 GB fallback, not the primary pick.
- RTX 4500 Ada Generation 24 GB. Specs: AD104, 7,680 CUDA cores, 432 GB/s, 210 W, 634 TFLOPS tensor (about 158 TFLOPS dense bf16).
  
  New prices (undated): CDW $2,538.99 (CDW-G $2,350.10), SHI $2,754. Also end of life.
  
  Rejected: 24 GB does not reliably hold a 9B bf16 LoRA at 4k (22-26 GB estimated), and a 9B would decode at only about 35 tok/s (estimate).
- OEM RTX 6000 Ada versions (the same card). All undated, all dearer than PNY retail, and their warranty may assume the OEM's own system:
  - Dell 490-BJMS: $9,368.39 at Staples; SHI MSRP $11,249.99.
  - HP 79C23AA: CDW lists an HP RTX 6000 48 GB at $10,917.99, but does not say Ada.
  - Lenovo 4X61L84590: SHI MSRP $15,598.99; out of stock in the UK.
  - Lenovo's ThinkSystem server version 4X67A89324 has been withdrawn.
- Used or refurbished RTX 6000 Ada. eBay-based averages were $8.5-9.6k in Sep-Oct 2026 (GPU Poet), and one refurbished unit is listed at $5,599.99 (undated). Used cards cost about as much as new and have no PNY warranty. Not recommended.
- RTX PRO 5000 Blackwell 48 GB (from the earlier research): $7.2-7.9k, 1,344 GB/s, 300 W, GB202, in production.
  
  Against the RTX 6000 Ada it has the same memory at about the same price and about 40% faster decode, but less bf16 compute (about 258 TFLOPS on paper, derived from 2,064 AI TOPS).
  
  It is a GB20x card with the reset defect (a Proxmox report of 'WPR2 already up' after a forced stop), so it does not remove the risk that the Ada removes.
- RTX A6000 48 GB, used (the guide's budget build): asking prices of $3.6-4.7k (undated). Cheaper, but slower (about 155 TFLOPS bf16, 768 GB/s), and with no warranty.

## Fact-check verdicts

- **confirmed:** The RTX 6000 Ada is end of life. PNY's newsletter 'pnypro news 2025 vol 9' lists the RTX 6000, 5000, 4500 and 4000 Ada boards with a last order date of 15 Apr 2026. A Farnell notice (announced 30 Jul 2025) names the RTX PRO 6000 Blackwell Max-Q as the replacement. B&H lists the PNY VCNRTX6000ADA-PB as discontinued.
  - Confirmed. PNY gives a last order date (last time buy) of 15 Apr 2026 for the RTX 6000, 5000, 4500 and 4000 Ada boards and names the RTX PRO 6000 Blackwell Max-Q as the 6000 Ada's recommended replacement. A separate zMicro product change notice (January 2026) gives the same 15 Apr 2026 last time buy. B&H shows the PNY card as Discontinued. Only the Farnell date (30 Jul 2025) is unchecked, because farnell.com could not be opened.
- **corrected:** New RTX 6000 Ada US listings (undated, seen 4 Dec 2026): Newegg $7,159.99; CDW $8,662.99 (another snapshot $9,605.99); CDW-G $7,072.27 with 181 in stock; Thinkmate $8,949; SHI $9,553; NVIDIA store $6,800, out of stock. Budget $7,160-9,610 a card from authorized resellers.
  - The listings exist, but all are undated cached snapshots, and the low end is not a confirmed authorized-reseller price.
    - Newegg item N82E16814133886 shows $7,159.99 in one snapshot. Another cached snapshot of the same item shows it sold by a third party (Alliance Group USA) at $10,499, so the seller of the $7,159.99 offer is unknown.
    - A $7,161.99 price that appears under CDW is a CDW-marketplace (Volition) listing.
    - CDW-G's $7,072.27 (181 in stock) is government pricing.
    - CDW.com's own price is $8,668.99 in the snapshots found (not $8,662.99); other snapshots show $9,596.99 and $9,605.99.
    - Thinkmate $8,949 and SHI $9,553 are confirmed.
    - NVIDIA's store shows $6,800, out of stock.
    
    For a new card with a PNY warranty from an authorized reseller, budget about $8,670-9,610 a card, or $17.3-19.2k for two. The 181 units shown at CDW-G suggest CDW still holds stock, so two matching cards look obtainable.
- **confirmed:** Price trackers: GPUPrix shows a US low of $7,499 (page last updated 17 Aug 2026). GPU Poet's December 2026 page shows marketplace deals from $7,283 and an eBay-based lowest average of $7,666 (typical $8,769).
  - Confirmed, except the 'deals from $7,283' figure, which I did not find. GPU Poet's shop page snapshot (undated) showed 3 listings from $8,339. GPUPrix's $7,499 is stale (17 Aug 2026), and its 12-month low and median are both $7,499, so the card is thinly tracked there.
- **corrected:** GPU Poet's eBay-based lowest averages were about $5.3-5.8k from January to August 2026, $8,528 in September and $9,580 in October. Used costs about the same as new, and prices are rising.
  - GPU Poet's monthly lowest averages:
    - January $5,678, February $5,473, April $5,666, May $5,520, June $5,528.
    - The jump began in August ($7,844), not September. Then September $8,528 and October $9,580 (best day $7,300, worst $10,820).
    - In December the current lowest average is about $7,666 (typical $8,769), roughly 20% below October.
    
    So prices peaked in October and have fallen since; they are not rising now.
    
    These averages are the three cheapest marketplace listings each day (eBay and Amazon), mixing new and used asking prices. They show that marketplace asks are about equal to retail. They are not a measure of used prices as such.
- **confirmed:** Warranty: PNY's professional-card warranty is 3 years from the sales receipt, for the original purchaser, and only for units sold by authorized resellers; used units are not covered. PNY's EMEA terms allow replacement by a refurbished or new product of similar or superior specifications. NVIDIA's RTX PRO warranty is 3 years from purchase.
  - Confirmed, with two additions.
    - NVIDIA: 3 years from the date of purchase, only for original purchasers who bought from NVIDIA or an NVIDIA-authorized third party.
    - PNY: three years from the purchase date on the sales receipt, original purchaser only, only for items sold by authorized retailers, system builders and distributors, and nothing bought second-hand. This text comes from PNY's consumer RTX warranty document; the professional statement itself was not retrieved.
    - PNY's EMEA terms (India-region copy) say PNY may, at its option, replace the product with a refurbished or new one of similar or superior specifications, or refund it. A refund is therefore also possible for an out-of-production card.
    - No US substitution clause was retrieved.
- **confirmed:** RTX 6000 Ada specs: AD102, 18,176 CUDA cores, 48 GB GDDR6 ECC on a 384-bit bus, 960 GB/s, 300 W, one 16-pin CEM5 plug, dual-slot blower, PCIe 4.0 x16. Its 1,457 AI TOPS (FP8 with sparsity) gives 364 TFLOPS dense bf16 with full-rate FP32 accumulate.
  - Confirmed:
    - 18,176 CUDA cores and 568 Tensor Cores;
    - 48 GB GDDR6 ECC on a 384-bit bus, 960 GB/s;
    - 300 W total board power (one Puget listing says 320 W);
    - a CEM5 16-pin plug (PNY ships a 16-pin to 2x 8-pin adapter).
    
    1,457 is FP8 TOPS with sparsity, so dense FP8 is 728.5 and dense bf16 is 364.2 TFLOPS: 568 Tensor Cores x 2.505 GHz x 256 FLOP per clock = 364.2 TFLOPS. The full-rate FP32 accumulate rests on third-party tables and the pro-card design; NVIDIA's whitepaper appendix was not opened.
- **confirmed:** RTX PRO 4500 Blackwell: 32 GB GDDR7 ECC, 896 GB/s, 200 W, 1,617 AI TOPS (FP4 with sparsity), so about 202 TFLOPS dense bf16. Exxact measured 2,777 tok/s for Llama-3.1-8B LoRA (512-token sequences, batch 2, June 2026).
  - Confirmed:
    - GB203, 10,496 CUDA cores, 32 GB GDDR7 ECC, 896 GB/s, 200 W (Workstation Edition; the Server Edition is 165 W);
    - about 1.6 PFLOPS FP4 with sparsity, so about 202 TFLOPS dense bf16;
    - Exxact's June 2026 run: 2,777 tok/s with about 25 GB peak VRAM.
    
    In the same Exxact series, an RTX PRO 6000 Server Edition did 4,962 tok/s. That is only 1.79x the PRO 4500, against about 2.5x on paper.
- **confirmed:** llama.cpp CUDA scoreboard (#15013), Llama 2 7B Q4_0 with flash attention: RTX 6000 Ada pp512 10,577 / tg128 179.5; RTX PRO 4500 pp512 7,252 / tg128 168.9. So Ada decodes about 5% faster and processes prompts about 45% faster, and a 9B at Q8_0 decodes at about 70-80 tok/s.
  - Confirmed through third-party copies of the scoreboard:
    - RTX 6000 Ada: about 10,577 / 179 with flash attention (9,229 / 176 without, commit b8e09f0).
    - PRO 4500: 7,252 / 168.9.
    
    Phoronix found the same decode gap independently: the PRO 4500 reached 94% of the RTX 6000 Ada's token-generation speed (llama.cpp b8933, an 8B model at Q8_0).
    
    The 9B Q8_0 figure is an estimate; 65-75 tok/s is more likely. The 7B Q4_0 result implies about 690 GB/s effective, and a 9B Q8_0 file is about 9.5-10 GB.
- **confirmed:** Unsloth's Qwen3.5 guide lists bf16 LoRA needs of 2B 5 GB, 4B 10 GB, 9B 22 GB and 27B 56 GB. The 48 GB card fits: - 9B at 8k (26-32 GB); - the plain TRL/PEFT paths (25-35 GB); - GS2 distillation (31-40 GB); - serve-plus-train failover (34-38 GB). A 32 GB card does not reliably fit these.
  - The Unsloth table is confirmed (0.8B 3 GB, 2B 5 GB, 4B 10 GB, 9B 22 GB, 27B 56 GB), through German, French and Chinese copies of Unsloth's page. The other figures are estimates and plausible. GS2 on-policy distillation 'only if it fits' matches the repo design.
    
    Two cautions:
    - With ECC on, usable memory is about 45 GB, not 48 (see the ECC verdict). The listed fits still hold.
    - The plain-PEFT figure may be low. Exxact's plain Hugging Face PEFT run of an 8B LoRA at only 512 tokens x batch 2 already peaked at about 25 GB. Measure the 9B plain-PEFT path, which strengthens the case for 48 GB.
- **confirmed:** ECC: on GDDR6, enabling ECC may cost some usable memory; check nvidia-smi.
  - Confirmed by analogy and quantified. On the 48 GB GDDR6 RTX A6000, nvidia-smi shows 49,140 MiB with ECC off and 46,068 MiB with ECC on, which is 3 GiB (6.25%) less. Expect the RTX 6000 Ada to behave the same; this was not measured on the Ada card itself.
    
    The default ECC state differed between a PNY-branded and an NVIDIA-branded A6000. One Blackwell report says nvidia-smi shows ECC enabled in compute mode, so switching the Ada cards to compute mode may turn ECC on. Size VRAM budgets at about 45 GB per card.
- **corrected:** Ada passthrough fixes: - RmInitAdapter failures in Linux guests were fixed by switching to compute mode with NVIDIA's Display Mode Selector (NVIDIA forum thread 258997). - The tool's guide lists the RTX 6000 and 5000 Ada, which default to display enabled with a 256 MB BAR1. - Proxmox staff say QEMU does not support resizable BAR. - The tool is free but needs approval, and misuse can damage the GPU.
  - Mostly confirmed.
    - Proxmox and NVIDIA forum users fixed RTX 6000 Ada RmInitAdapter crashes by setting compute mode. In a two-card case, a second L40 passed through only after its display was disabled.
    - NVIDIA's tool page lists the RTX 6000 and 5000 Ada, and NVIDIA's vGPU guide lists both as display-enabled by default. The 256 MB BAR1 default for the Ada rows was not confirmed.
    - The QEMU resizable-BAR remark is a forum reply (not confirmed to be Proxmox staff). In that thread, disabling ReBAR did not fix the problem; a larger 64-bit MMIO window (X-PciMmio64Mb) was the other suggestion.
    
    The risk is understated. NVIDIA's user guide says that using the tool on a system that has not passed vGPU certification can leave the GPU board and system permanently unusable, and the tool page says any non-default mode needs a specifically qualified system. A home-built WRX90 is not certified.
- **confirmed:** In Linux master (7.4-rc5, 4 Dec 2026), nova-core's PCI table binds every NVIDIA VGA or 3D-class device, its chipset list includes AD102 and GB20x, and quirks.c has no NVIDIA FLR quirk for Ada or Blackwell.
  - Confirmed by reading the files directly.
    - The Makefile says 7.4.0-rc5.
    - nova-core's driver.rs matches Class::DISPLAY_VGA and Class::DISPLAY_3D with Vendor::NVIDIA.
    - gpu.rs lists AD102-AD107 and GB202-GB207.
    - quirks.c has no NVIDIA entry in its no-FLR list. Its only NVIDIA reset quirk is a no-bus-reset rule for device IDs 0x2340-0x237F (Grace Hopper class) plus two GB10 root ports.
- **corrected:** No FLR/WPR2 reset-defect or GSP-hang reports were found for Ada pro cards. CloudRift reported the RTX 4090 unaffected. One PVE 9.0.3 user's RTX 4090 was unusable after a Linux guest shutdown until the host restarted (thread 175456), and another user's 4090 failed on kernel 6.17 but worked on 6.8.
  - The reset defect is Blackwell-specific as far as reports go.
    - No FLR/WPR2 reports were found for Ada.
    - Coverage of CloudRift's bounty lists the H100, B200 and RTX 4090 as unaffected.
    
    GSP timeouts are not Blackwell-only.
    - NVIDIA forum users report Xid 119 'Timeout waiting for RPC from GSP' on the RTX 4090, which uses the same AD102 chip; one saw it even after trying to disable GSP. There are similar reports on Ada laptops.
    - These are scattered reports, not the reproducible long-load pattern seen on GB202 and GB203.
    
    The kernel 6.17 report (4090 failed on 6.17, worked on 6.8.12) is confirmed in Proxmox thread 169151. Thread 175456 could not be found by search, and forum.proxmox.com cannot be opened here.
    
    So Ada is lower risk, not free of GSP risk.
- **confirmed:** Driver longevity: NVIDIA's open-gpu-kernel-modules README at 620.85.02 lists the RTX 6000 Ada (10DE:26B1) and RTX PRO 4500 (10DE:2C31). R620 is a long-term branch to about Sep 2029. NVIDIA dropped Maxwell to Volta 8-11 years after launch.
  - Confirmed.
    - The README at 620.85.02 lists 26B1 (RTX 6000 Ada), 26B2 (RTX 5000 Ada), 27B1 (RTX 4500 Ada) and 2C31 (RTX PRO 4500 Blackwell).
    - endoflife.ai gives the R620 long-term branch from 4 Nov 2026 to Sep 2029 (third party; NVIDIA's own table was not opened). NVIDIA's branch history shows R620 U2 (621.24) on 18 Nov 2026.
    - R580 is the last branch for Maxwell (2014), Pascal (2016) and Volta (2017).
    
    Ada (2022) is newer than Turing, which current branches still support. That is a stronger argument for driver longevity than the PNY claim below.
- **corrected:** PNY's Long-Life Program says Ada is supported until 2030 (cited as evidence of support for the RTX 6000 Ada).
  - The Long-Life Program covers only enrolled LLP SKUs, such as the RTX 2000E Ada (VCNRTX2000ADAS-LLP). Its brochure says LLP products are available through December 2029, with critical driver security updates for the product's life, and customers must qualify through a PNY account manager.
    
    It is not evidence of support for the retail RTX 6000 Ada (VCNRTX6000ADA-PB), which went end of life in April 2026. Drop this argument; rely on NVIDIA's driver branch policy instead.
- **confirmed:** ServeTheHome measured the RTX 6000 Ada at about 17 W idle and about 305 W under load.
  - Confirmed: about 17 W idle and about 305 W under a GPU-only AIDA64 stress test of about 15 minutes, read with HWiNFO (a software sensor, not a wall meter). For scale, StorageReview measured a whole RTX 6000 Ada workstation at 255 W idle and 552 W under load.
- **corrected:** Estimated peak at the wall: about 1.2 kW for the Ada build (83% of a 15 A circuit's 1,440 W continuous limit), versus about 0.98 kW for the PRO 4500 build. The PR1500LCD UPS gives about 7-10 min of runtime at that peak.
  - The power arithmetic is right: (2 x 300 + 350 + 150) / 0.92 = 1,196 W, which is 83% of 1,440 W; the PRO 4500 build works out to 978 W. These remain estimates.
    
    The UPS runtime is slightly optimistic. CyberPower's current page lists 4.7 min at full load and 15.1 min at half load (12 V / 17 Ah battery); CDW lists 6.5 and 17.9 min. Scaling those curves gives about 6.5-9 min at 1.2 kW, not 7-10 min. That is still far more than the plan's 2-minute stop rule.
    
    A third 300 W card (about 1.52 kW) would exceed both the 15 A continuous limit and the UPS's 1,500 W rating.
- **corrected:** Estimated build totals: about $25.5-33.0k for two RTX 6000 Ada, against $19.4-23.6k for two RTX PRO 4500 on the same platform, so about $6.1-9.4k more.
  - The arithmetic follows from its inputs, but the inputs move.
    - Ada cards at authorized-reseller prices ($8,669-9,553) cost $17.3-19.1k for two, so the Ada build is about $28.5-33k.
    - The RTX PRO 4500 now sells at $4,500-5,200 from stores: Micro Center $4,500, Newegg $4,999.99, B&H $5,099.99 (NVIDIA) and $5,199 (PNY), all in stock. One tracker shows a $4,100 low. That build is about $20.2-24.2k.
    - Like for like, the Ada premium is about $7-10k, or about $6k only if the unverified $7.16k Ada offers are used.
- **refuted:** Cheaper BMC platforms were checked and none fits better. TRX50 boards have no BMC, and Threadripper has no iGPU for a host console, so the only clean saving is the 9955WX on the same board.
  - TRX50 boards with a BMC exist.
    - Supermicro H13SRA-F and H13SRA-TF: TRX50, sTR5, ATX, AST2600 BMC with VGA. They have 2x PCIe 5.0 x16 slots for dual- or triple-width GPUs plus 2x PCIe 5.0 x8, take Threadripper 9000/7000 and PRO 9000/7000 WX chips, and list at about $630-810 (undated).
    - The ASUS Pro WS TRX50-SAGE WIFI has a header for an ASUS IPMI expansion card.
    
    An H13SRA-F with a 24-core Threadripper 9960X ($1,389-1,539, per the guide) would save roughly $1.9-2.4k on either build. The trade-offs are 4 memory channels and a later third card in an x8 slot.
- **corrected:** Software fit: sm_89 is already in the repo's llama.cpp build list (75;86;89;120) and in torch cu130.
  - The llama.cpp part is right: infra/versions.lock and docker/llama-cpp/Dockerfile build 75;86;89;120.
    
    The torch part is not. The repo's own runbook shows torch 2.14.1+cu130 shipping kernels for sm_75, sm_80, sm_86, sm_90, sm_100 and sm_120, with no sm_89. Ada runs the sm_86 kernels, which are binary-compatible within compute capability 8.x, so it works, but not through native sm_89 code.
- **confirmed:** The WRX90E-SAGE SE has an AST2600 BMC with its own VGA output and four double-spaced x16 slots (1, 3, 5 and 7). Put the cards in slots 1 and 5.
  - Confirmed. ASUS lists 6x PCIe 5.0 x16 plus 1x PCIe 5.0 x16 running at x8, and Puget and an ASUS forum user identify slot 6 as the x8 slot, so slots 1, 3, 5 and 7 are full x16. The AST2600 BMC has a dedicated LAN port and VGA.
    
    One caution about slot 1 is under missed points: on the older WRX80E, UEFI probes slot 1 during POST.
- **corrected:** The Blackwell side (GB203, PRO 4500) carries an unfixed reset defect. Reports on PVE 9: GB203 passthrough failures (RTX PRO 4000 #1523, RTX 5070 Ti, RTX 5080), and GSP hangs under long llama.cpp load on GB202 (#1111).
  - Confirmed in substance:
    - RTX 5070 Ti: D3/FLR reset loop.
    - RTX PRO 5000: 'WPR2 already up', needs a host reboot.
    - RTX PRO 6000 Max-Q: FLR fails after guest shutdown (issue #1442).
    - There is no Linux quirk and no fix in 620.85.02.
    
    Two corrections:
    - The RTX 5080 PVE 9.1 failure is an iommufd bind error (ENODEV, Proxmox bug 7374), a Proxmox/kernel integration issue, not the reset defect.
    - Issue #1523 could not be retrieved.
    
    The GB203 evidence is broader than passthrough: RTX PRO 4000 Blackwell (GB203) owners report hard locks and full-chip resets during LLM inference, and the card falling off the bus. This strengthens the case for Ada.
- **corrected:** PNY's upgrade programme extends eligible models (PRO 4500 and up) to 5 years in some regions (unverified).
  - It is a PNY EU promotion: eligible RTX PRO Blackwell cards bought during the promotion period get a free extension from 3 to 5 years. PNY EU also sells a paid 5-year extension, which must be bought within 90 days of purchase. No US equivalent was found, so do not count on it for a US purchase.
- **confirmed:** Other cards: the RTX 5000 Ada (AD102, 12,800 CUDA cores, 32 GB, 576 GB/s, 250 W, 1,044.4 TFLOPS tensor) costs about $4.5-5.0k new. The RTX 4500 Ada (AD104, 7,680 CUDA cores, 24 GB, 432 GB/s, 210 W, 634 TFLOPS tensor) costs about $2.35-2.75k. Both are on PNY's end-of-life list.
  - Specs confirmed. The 1,044 and 634 figures are AI TOPS (FP8 with sparsity), so dense bf16 is about 261 and 158 TFLOPS. The 210 W figure was not seen in the extracts.
    
    RTX 5000 Ada prices (undated):
    - CDW $4,269.99 advertised (lower than the claimed $4,912.99);
    - Newegg $4,580-4,980;
    - Dell $4,479.99, out of stock;
    - Zones $5,463.99; SHI $5,712;
    - B&H: discontinued.
    The $3,506.99 Newegg unit is an open-box or refurbished final-sale listing.
- **confirmed:** Heat and fault anecdotes: one Xid 79 ('fallen off the bus') report on a new RTX 6000 Ada (Ubuntu 24.04, March 2025); throttling reports near 90 C in tight cases; the card runs warm and leans on case airflow.
  - Confirmed.
    - Thread 326446: a new PNY RTX 6000 Ada on Ubuntu 24.04.2 (kernel 6.8.0-55) with Xid 79. The thread had 14 replies, was last active 22 Aug 2025, and no resolution was seen.
    - A 24/7 user reports throttling starting at 90 C.
    - An owner who moved from 4090s says the blowers do not ramp to 100% above 80 C and Linux offers no easy fan curve.
    - Another thread reports 'HW Power Brake Slowdown' on a pair of RTX 6000 Ada cards.
- **unverifiable:** Training speed: 1.8x the bf16 compute on paper, an estimated 1.3-1.6x faster LoRA in practice, so about 30-60 min instead of 45-80 min for a 5M-token 9B night.
  - No measured Ada-vs-PRO 4500 LoRA result exists; Exxact did not test the 6000 Ada. The 1.8x paper ratio is right.
    
    The only same-benchmark evidence between two pro cards shows a realised speed-up of about 72% of the paper ratio (PRO 6000 SE vs PRO 4500: 1.79x measured against 2.5x on paper). Applied here, that suggests about 1.3x, the bottom of the claimed range.
    
    Exxact's 2,777 tok/s implies about 30 min per 5M tokens for an 8B model at 512 tokens on the PRO 4500, so the minutes saved are small either way. Measure it in the week-1 benchmark.
- **confirmed:** Supermicro H13SAE-MF (AM5, BMC): micro-ATX, at most 192 GB ECC UDIMM, unverified slot layout for two dual-slot cards, no third-card path.
  - Confirmed:
    - Micro-ATX, 9.6 x 9.6 in;
    - up to 192 GB ECC or non-ECC UDIMM in 4 slots;
    - AST2600 BMC;
    - 2x PCIe 5.0 x16 (x16 + empty, or x8/x8) plus 1x PCIe 4.0 x4.
    Newegg lists it as out of stock.

## Points the fact-checker added

- Seller and warranty path:
  - The cheapest 'new' offers have no confirmed authorized seller: Newegg $7,159.99 (same item also seen from a third party at $10,499), CDW's marketplace (Volition) at $7,161.99, and Amazon at $7,339.99 per Pangoly.
  - PNY only warrants cards sold by authorized retailers, system builders and distributors.
  - Buy the boxed PNY VCNRTX6000ADA-PB from an authorized reseller.
  - The NVIDIA-branded 900-5G133-2250-000(-01) is sold as bulk OEM stock (for example IT Creations $7,450, PCNation 'BULK'), so confirm its warranty path before buying it.
- Restocking fees weaken the return-window safeguard:
  - CDW may charge up to 15% on returns and applies the manufacturer's return policy.
  - Newegg charges 15% on opened graphics cards.
  - Returning two non-defective Ada cards after the torture test could cost about $2.6-2.9k (about $1.5k for two PRO 4500s).
  - Get the return terms in writing before ordering, and decide what counts as a failed test.
- NVIDIA Display Mode Selector risk:
  - NVIDIA's guide says using it on a system that has not passed vGPU certification can leave the GPU board and system permanently unusable. A home-built WRX90 is not certified.
  - Test passthrough in the default display mode first, with a large 64-bit MMIO window.
  - Switch one card at a time, only if needed, inside the return window.
  - Expect compute mode to possibly turn ECC on, leaving about 45 GB usable.
- Cheaper BMC platform:
  - The Supermicro H13SRA-F (TRX50, AST2600 BMC with VGA, two PCIe 5.0 x16 slots for dual-width GPUs plus two Gen5 x8, about $630-810, undated listings) with a Threadripper 9960X could save about $1.9-2.4k on either build.
  - Trade-offs: 4 memory channels, and a later third card goes in an x8 slot.
- Slot 1 caution:
  - On the ASUS WRX80E-SAGE (the previous generation), UEFI probes slot 1 during POST and sizes its BAR1 to 32 GB, even with the BMC as primary VGA.
  - With GSP disabled, the slot-1 GPU then failed with Xid 62; with GSP enabled it worked.
  - This matters because disabling GSP is the Ada-only escape hatch. Test both slot positions, and keep GSP on unless a GSP hang is actually seen.
  - This is one report, on Ampere cards and a different board.
- Kernel regressions affect both builds:
  - An RTX 4090 failed on kernel 6.17 but worked on 6.8.
  - An RTX 5090 broke on 7.0.6-2-pve.
  - An RTX 5080 failed on 6.17 with an iommufd bind error (Proxmox bug 7374).
  - Pin a tested PVE kernel, and trial updates on a second boot entry before switching.
- GB203 instability goes beyond VM restarts: RTX PRO 4000 Blackwell owners report hard locks or full-chip resets during LLM inference, and the card falling off the PCIe bus. Avoiding VM restarts does not mitigate this, which strengthens the Ada case more than the comparison states.
- Linux fan control and power:
  - RTX 6000 Ada owners report the blower does not ramp to 100% above 80 C, and Linux has no easy fan curve.
  - gpu-steward should set fans through NVML or rely on power caps.
  - One report shows 'HW Power Brake Slowdown' on a pair of RTX 6000 Ada cards. Use native 12V-2x6 cables and check nvidia-smi throttle reasons during the soak.
- Plain-PEFT memory may be underestimated:
  - Exxact's plain Hugging Face PEFT 8B LoRA at only 512 tokens x batch 2 peaked at about 25 GB.
  - The plan's plain PEFT/TRL fallback for 9B at 2-4k may not fit 32 GB at all, which favours the 48 GB card. Measure it in week 1.
- Realised vs paper speed: between two pro cards (RTX PRO 6000 Server Edition vs PRO 4500), Exxact measured 1.79x against 2.5x on paper. Expect the Ada training speed-up to sit near 1.3x, not 1.6x.
- A later third card (about 1.52 kW) exceeds the PR1500LCD's 1,500 W rating as well as the 15 A continuous limit, so the 27B step also needs a bigger UPS.
