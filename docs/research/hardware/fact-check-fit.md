# Fact-check: How much compute the plan needs

## lens

fit: compute needs by model size (training VRAM and time, serving throughput, GPU count, MIG versus a second card, adult size per tier, senses, electricity, DGX Spark / Strix Halo / Mac Studio). Fact-check of the researcher report, done 2026-12-04. Limits of this check: the shared WebSearch budget was already used up on my first query, so I ran no web searches. unsloth.ai, huggingface.co, nvidia.com and exxactcorp.com did not resolve, either through WebFetch or the shell proxy. github.com pages (through WebFetch), raw.githubusercontent.com, anonymous git and pypi.org were reachable. As a result I could not verify any December 2026 price.

## verdicts

### 1. As of 2026-12-04 the only small dense Qwen models are Qwen3.5 0.8B/2B/4B/9B. The newer dense releases are all 27B (Qwen3.6-27B on 2026-04-22, Qwen3.8-27B on 202...

- **claim:** As of 2026-12-04 the only small dense Qwen models are Qwen3.5 0.8B/2B/4B/9B. The newer dense releases are all 27B (Qwen3.6-27B on 2026-04-22, Qwen3.8-27B on 2026-08-14). Qwen4's only open model is the MoE Qwen4-35B-A3B (2026-12-04). So the largest same-family dense learner is 27B.
- **verdict:** confirmed
- **corrected_claim:** Confirmed. To be precise, 27B is the largest dense model with the Qwen3.5 tokenizer and architecture. Qwen3-32B is larger but belongs to the older Qwen3 family with a different tokenizer, so the plan's one-tokenizer rule excludes it. A Qwen3.7 series (Qwen3.7-Plus) exists, but the official READMEs show no open weights for it. The 'Qwen3.6 and 3.8 READMEs' are one file.

**evidence:**

The raw README URLs for QwenLM/Qwen3.5, Qwen3.6 and Qwen3.8 return a byte-identical file (same md5, titled 'Qwen3.8'), because the repo was renamed. Its news list matches every date in the report: 3.8-27B 2026-08-14; 3.8-2.4T-A95B 2026-08-12; 3.6-27B 2026-04-22 (citation title 'Flagship-Level Coding in a 27B Dense Model'); 3.6-35B-A3B 2026-04-16; 3.5-9B/4B/2B/0.8B 2026-03-02; 3.5-27B/35B-A3B/122B-A10B 2026-02-24. It describes Qwen3.8 as 'Built on the architectural foundation of Qwen3.5'. The Qwen4 README lists Qwen4-35B-A3B on 2026-12-04 and Qwen3.8-Flash-Next on 2026-08-26 (125B main model plus 51B n-gram embeddings, 6B active), and mentions the Qwen3.7 series. transformers main auto_mappings.py has qwen3_5, qwen3_5_moe, qwen4, qwen4_moe and qwen4_exp, and has no qwen3_6, qwen3_7 or qwen3_8 types. configuration_qwen4.py keeps vocab 248320 and uses linear_attention plus indexed_attention layers. It also adds hyper-connections (hc_count 4) and a QSA indexer, so a dense Qwen4 would indeed be a new architecture.


**sources:**

- https://raw.githubusercontent.com/QwenLM/Qwen3.5/main/README.md
- https://raw.githubusercontent.com/QwenLM/Qwen3.8/main/README.md
- https://raw.githubusercontent.com/QwenLM/Qwen4/main/README.md
- https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/models/auto/auto_mappings.py
- https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/models/qwen4/configuration_qwen4.py


### 2. Qwen3.5 has a 248,320-token vocabulary, uses full attention in only 1 layer of 4 (the rest are Gated DeltaNet) and has 4 KV heads of dimension 256. The KV cache...

- **claim:** Qwen3.5 has a 248,320-token vocabulary, uses full attention in only 1 layer of 4 (the rest are Gated DeltaNet) and has 4 KV heads of dimension 256. The KV cache is about 32 KiB/token for 9B (1 GiB at 32k). Training logits for a 4k sequence are about 2 GB in bf16 and 4 GB in fp32.
- **verdict:** confirmed
- **corrected_claim:** Confirmed for the 9B-style defaults. The 27B shape (64 layers, hidden 5120) remains unverified. With the plan's q8_0 KV cache the serving KV is about half the f16 figure.
- **evidence:** configuration_qwen3_5.py defaults: vocab_size 248320, hidden_size 4096, intermediate_size 12288, num_hidden_layers 32, 16 heads, 4 KV heads, head_dim 256, full_attention_interval 4 (every 4th layer is full_attention), tie_word_embeddings False. The arithmetic reproduces: 8 x 4 x 256 x 2 x 2 B = 32 KiB/token, and 248,320 x 4,096 x 2 B = 2.03 GB (4.07 GB in fp32). I could not open the 27B config.json because huggingface.co was unreachable.

**sources:**

- https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/models/qwen3_5/configuration_qwen3_5.py


### 3. Unsloth lists Qwen3.5 bf16 LoRA VRAM as 0.8B 3 GB, 2B 5 GB, 4B 10 GB, 9B 22 GB and 27B 56 GB, and advises against QLoRA for Qwen3.5. A 96 GB card therefore leav...

- **claim:** Unsloth lists Qwen3.5 bf16 LoRA VRAM as 0.8B 3 GB, 2B 5 GB, 4B 10 GB, 9B 22 GB and 27B 56 GB, and advises against QLoRA for Qwen3.5. A 96 GB card therefore leaves about 30-40 GB spare for 27B (the summary says 20-40 GB).
- **verdict:** unverifiable
- **corrected_claim:** Could not be checked against unsloth.ai. It is indirectly corroborated: the 35B-A3B row (74 GB) and the no-QLoRA advice appear independently in a GitHub repo, and Unsloth's own 35B-A3B notebook loads in 16-bit. The table values are minimums. Real 27B peaks at 4k should be measured before relying on 30-40 GB of headroom.

**evidence:**

unsloth.ai and huggingface.co were unreachable and WebSearch was exhausted. Corroboration: the repo's own report-training.md (taken from search snippets) has the identical table, including 35B-A3B at 74 GB, and the quote 'no matter MoE or dense'. The kreuzhofer GitHub README says 'Unsloth estimates ~74 GB total for bf16 LoRA training' of Qwen3.5-35B-A3B and 'Unsloth recommends against 4-bit for Qwen3.5'. Unsloth's nb/Qwen3_5_MoE.ipynb uses load_in_4bit=False with max_seq_length 2048. report-training.md also notes that real peaks are much higher than these minimums: Axolotl's Qwen3.5-27B QLoRA example peaks around 47 GiB. The report gives 30-40 GB spare in one place and 20-40 GB in another, so it is internally inconsistent.


**sources:**

- https://raw.githubusercontent.com/kreuzhofer/dgx-spark-unsloth-qwen3.5-training/main/README.md
- https://github.com/unslothai/notebooks
- /home/user/selflearning/docs/research/learning/report-training.md


### 4. Estimated peak bf16 LoRA VRAM (r=16 on all linear layers, batch 1, gradient checkpointing, 2k-4k sequence). With Unsloth: 9B about 22-26 GB and 27B about 56-63 ...

- **claim:** Estimated peak bf16 LoRA VRAM (r=16 on all linear layers, batch 1, gradient checkpointing, 2k-4k sequence). With Unsloth: 9B about 22-26 GB and 27B about 56-63 GB. With plain PEFT: 27B about 63-74 GB. 27B fits 96 GB, fits 80 GB at 4k with Unsloth, fits 72 GB only tightly, and never fits 32-48 GB.
- **verdict:** unverifiable
- **corrected_claim:** These are plausible derived estimates, not measurements. The arithmetic reproduces. They should be measured at 2k and 4k in the week-1 bench before deciding between one card and two.
- **evidence:** My own count of the LoRA parameters for 9B at r=16 over MLP, attention and GDN projections is about 43M, close to the report's 41M. The logit and weight arithmetic reproduce. The Unsloth README lists 'Qwen3.5 (4B) 1.5x faster, 60% less' (VRAM), which supports the stated Unsloth vs PEFT gap. No measured 27B bf16 LoRA peak was reachable, and the 56 GB anchor is a minimum (see the previous verdict).

**sources:**

- https://raw.githubusercontent.com/unslothai/unsloth/main/README.md
- https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/models/qwen3_5/configuration_qwen3_5.py


### 5. Without flash-linear-attention and causal-conv1d, transformers falls back to an fp32 torch loop that roughly doubles step time (issue #48718: 1.22 s/step to 0.7...

- **claim:** Without flash-linear-attention and causal-conv1d, transformers falls back to an fp32 torch loop that roughly doubles step time (issue #48718: 1.22 s/step to 0.70 s; PR #48692 reached 0.49 s). The trainer images must ship these kernels built for the GPU that is bought (sm_120, or sm_121 for GB10), because prebuilt wheels may not cover them.
- **verdict:** corrected

**corrected_claim:**

The kernels must be installed and the smoke test must fail on fallback; that part stands. Missing them costs about 1.7-2x. However: (1) the numbers come from full fine-tuning with FSDP2 on 8x B200, not LoRA. (2) flash-linear-attention / fla-core is pure Python plus Triton (py3-none-any wheels, triton>=3.3), so it compiles for the GPU at run time and needs no per-GPU build. (3) causal-conv1d ships on PyPI only as an sdist. Built with CUDA 12.8 or newer it automatically compiles sm_100 and sm_120; CUDA 13.0 or newer also adds sm_121. The plan's CUDA 12.8.1 image therefore covers the RTX 50 and RTX PRO Blackwell cards. (4) Both fused-kernel transformers PRs were closed without merging, so stock transformers gains only from installing the two packages (about 2x).


**evidence:**

Issue #48718 (opened 2026-09-11, closed 2026-10-29) is about a Qwen3.5-9B full fine-tune with FSDP2 on 8x B200. It took 1.22 s/step without flash-linear-attention and 0.70 s with it; GDN ran 'on the fp32 torch chunk loop' for about half the step. PR #48692 (opened 2026-09-10) was closed unmerged on 2026-09-18 and went from 0.6045 to 0.4755 s. Its baseline already had flash-linear-attention 0.5.2 and causal-conv1d 1.7.0, and the two installs alone took the step from 1.2155 to 0.617 s. causal-conv1d was built from source with CUDA 12.8 nvcc, CAUSAL_CONV1D_FORCE_BUILD=TRUE and TORCH_CUDA_ARCH_LIST=10.0. Follow-up PR #48915 (0.605 to 0.486 s) was also closed unmerged, on 2026-10-20. PyPI: fla-core 0.6.1 (2026-12-03) is py3-none-any and requires triton>=3.3; causal-conv1d 1.7.0 (2026-08-20) is sdist-only. causal-conv1d's setup.py adds compute_120/sm_120 for CUDA 12.8+ and sm_121 for CUDA 13.0+. I could not verify the Databricks 3.7x figure.


**sources:**

- https://github.com/huggingface/transformers/issues/48718
- https://github.com/huggingface/transformers/pull/48692
- https://github.com/huggingface/transformers/pull/48915
- https://pypi.org/pypi/fla-core/json
- https://pypi.org/pypi/causal-conv1d/json
- https://raw.githubusercontent.com/Dao-AILab/causal-conv1d/main/setup.py


### 6. Unsloth's own benchmarks (PR #10744) show an RTX PRO 6000 running a 16-bit LoRA of the 35B-A3B MoE, and show that QLoRA is slower per step than 16-bit LoRA. So ...

- **claim:** Unsloth's own benchmarks (PR #10744) show an RTX PRO 6000 running a 16-bit LoRA of the 35B-A3B MoE, and show that QLoRA is slower per step than 16-bit LoRA. So 96 GB removes the VRAM reason for QLoRA and the VRAM reason for excluding the 35B-A3B MoE.
- **verdict:** corrected
- **corrected_claim:** PR #10744 is a contributor's PR (TarzanZhao), merged by Unsloth on 2026-10-15. Its Qwen3.6-35B-A3B row lists 'RTX PRO 6000 / A100-80GB' while the setup text says 'one rented GPU', so it does not show which GPU ran the 16-bit LoRA. QLoRA was slower than LoRA for the Qwen rows only: for gemma-4-E2B and gemma-4-12b it was faster. The fit of a 16-bit 35B-A3B LoRA in 96 GB rests on Unsloth's estimate of about 74 GB, not on a PRO 6000 measurement.

**evidence:**

Every number the report quotes from the PR is correct. Qwen3.6-35B-A3B: LoRA 516 to 465 ms, QLoRA 1,399 to 827 ms. Qwen3.5-0.8B on A100: LoRA 350 to 213 ms, QLoRA 458 to 234 ms. The first-step compile on gemma-4-E2B went from 32 s to 170 s. No batch size or sequence length is given. After the change, however, gemma-4-E2B ran LoRA at 425 ms and QLoRA at 390 ms, and gemma-4-12b ran LoRA at 1,081 ms and QLoRA at 921 ms. The current title is 'Compile each transformer block as one region for every FastModel model (LoRA and QLoRA)'.


**sources:**

- https://github.com/unslothai/unsloth/pull/10744
- https://raw.githubusercontent.com/kreuzhofer/dgx-spark-unsloth-qwen3.5-training/main/README.md


### 7. For bf16 LoRA the RTX PRO 6000 has about 2.4x the paper tensor throughput of an RTX 5090 (about 504 vs 209.5 dense TFLOPS with FP32 accumulate; GeForce runs at ...

- **claim:** For bf16 LoRA the RTX PRO 6000 has about 2.4x the paper tensor throughput of an RTX 5090 (about 504 vs 209.5 dense TFLOPS with FP32 accumulate; GeForce runs at half rate) with the same 1,792 GB/s. llama.cpp decode is about equal (281 vs 300 tok/s). Exxact measured 4,962 tok/s for Llama 3.1 8B LoRA on the Server Edition.
- **verdict:** unverifiable
- **corrected_claim:** The decode part is confirmed: tg128 is 281 (PRO 6000) vs 300 (5090), which is consistent with equal bandwidth. The 2.4x paper BF16 ratio and the Exxact, TensorRigs and Spheron figures could not be checked in this session. They match my recollection of NVIDIA's RTX Blackwell specs but should be re-read from NVIDIA's datasheets.
- **evidence:** llama.cpp discussion #15013 (Llama 2 7B Q4_0, FA on) gives a PRO 6000 at 16,618.98/281.11 and an RTX 5090 at 14,970.15/300.40. nvidia.com and exxactcorp.com were unreachable, and the other vendor blogs could not be searched. In llama.cpp, the PRO 6000's prefill lead is only about 1.11x, but that runs quantized MMQ kernels and says nothing about BF16 LoRA throughput.

**sources:**

- https://github.com/ggml-org/llama.cpp/discussions/15013


### 8. Training time per 1M tokens (Unsloth bf16 LoRA, batch 1 x 16, no packing): 9B takes 9-15 min on a 5090 and 4.5-8 min on a PRO 6000 Workstation; 27B takes 13-21 ...

- **claim:** Training time per 1M tokens (Unsloth bf16 LoRA, batch 1 x 16, no packing): 9B takes 9-15 min on a 5090 and 4.5-8 min on a PRO 6000 Workstation; 27B takes 13-21 min on a PRO 6000 Workstation and 17-28 min on a Max-Q. A 5M-token night is about 45-75 min (9B on a 5090) or 65-105 min (27B on a PRO 6000). The title of Unsloth PR #10744 cites Qwen3.5-9B LoRA on a B200 at 0.85 to 0.66 s/step, mostly from CPU overhead.
- **verdict:** unverifiable
- **corrected_claim:** These are estimates with no measurement behind them. The arithmetic reproduces from the stated assumptions (6 x N FLOPs per token, 25-45% utilisation). The '0.85 to 0.66 s' wording was the PR's title on 2026-09-11; it is not the current title. The assumed utilisation may be optimistic for short, unpacked examples, because per-step CPU overhead is large.

**evidence:**

Recomputed: 9B is 6 x 8e9 FLOPs/token, and at 25-45% of 209.5 TFLOPS that gives about 1,090-1,960 tok/s, or about 8.5-15 min per 1M tokens. 27B at 30-45% of 400-450 TFLOPS gives about 780-1,310 tok/s, or about 63-107 min for 5M tokens. The PR's revision history shows the earlier titles '[perf] Qwen3.5-9B LoRA SFT with unsloth-cli.py on a B200: 0.85 s to 0.66 s at 1 GPU, mostly from CPU-side per-step overhead'. A commit message cites about 13 ms of CPU per micro-step on the PEFT-wrapped Qwen3.5-9B, and the PR says 'the GPU spent much of every step waiting on the CPU'. The report is also internally inconsistent: its options table says a 3090 runs at 1/3-1/6 of a PRO 6000, but its own 9B figures (400-650 vs 2,300-4,200 tok/s) imply about 1/3.5-1/10.


**sources:**

- https://github.com/unslothai/unsloth/pull/10744
- /home/user/selflearning/docs/research/learning/report-training.md


### 9. llama.cpp CUDA scoreboard (discussion #15013, started 2025-08-01), Llama 2 7B Q4_0, tg128: PRO 6000 281, 5090 300, 4090 189, 3090 162, DGX Spark 57, H100 281. p...

- **claim:** llama.cpp CUDA scoreboard (discussion #15013, started 2025-08-01), Llama 2 7B Q4_0, tg128: PRO 6000 281, 5090 300, 4090 189, 3090 162, DGX Spark 57, H100 281. pp512 with flash attention: 16,619, 14,970, 14,771, 5,560, 3,661 and 11,263. The scaled Qwen3.5 decode estimates are about 125-135 tok/s for 9B Q8_0 and about 39 tok/s for 27B Q8_0 on a PRO 6000.
- **verdict:** confirmed
- **corrected_claim:** Confirmed. Every scoreboard value matches. The Qwen3.5 speeds are bandwidth extrapolations (GDN kernels untested) and are correctly labelled as upper-side estimates.

**evidence:**

The discussion is titled 'Performance of llama.cpp on Nvidia CUDA' and was started on 2025-08-01. The FA-on rows are: PRO 6000 16,618.98/281.11; 5090 14,970.15/300.40; 4090 14,770.63/188.96; 3090 5,560.06/161.89; H100 11,263.29/280.74; DGX Spark 3,661.37/56.74. Derived effective bandwidth is 281 x 3.82 GB = 1.07 TB/s and 300 x 3.82 GB = 1.15 TB/s. 27B Q8_0 is about 28.7 GB, or 27.35 GB without the embedding, which gives about 39 tok/s. Spark is about 217 GB/s effective, which gives about 25 tok/s for 9B and about 8 tok/s for 27B Q8_0. The board has no Max-Q row.


**sources:**

- https://github.com/ggml-org/llama.cpp/discussions/15013


### 10. With batched serving, NVIDIA's TensorRT-LLM measures a dense 70B at about 1,700 output tok/s on one RTX PRO 6000, and Qwen3-30B-A3B FP4 at 9,938 tok/s. The vLLM...

- **claim:** With batched serving, NVIDIA's TensorRT-LLM measures a dense 70B at about 1,700 output tok/s on one RTX PRO 6000, and Qwen3-30B-A3B FP4 at 9,938 tok/s. The vLLM Qwen3.5 recipe notes that MTP lowers throughput under high concurrency, calls prefix caching in align mode experimental, and does not mention LoRA.
- **verdict:** corrected
- **corrected_claim:** The 1,724 tok/s (1000/1000) and 296 tok/s (8192/1024) figures for Llama 3.3 70B are FP4 (NVFP4) weights on the passively cooled RTX 6000 Pro Blackwell Server Edition. A 70B in BF16 would not fit one 96 GB card at all. The vLLM recipe points are confirmed.
- **evidence:** In the TensorRT-LLM perf-overview, the Llama 3.3 70B table column is '1 GPU TP1,PP1 (FP4)' with values 1,724, 1,708 and 296. Its hardware list says 'RTX 6000 Pro Blackwell Server Edition'. Qwen3-30B-A3B, 1 GPU (FP4), 1000/1000: 9,938. The vLLM Qwen3.5 recipe says 'Prefix caching for Mamba cache align mode is currently experimental' and 'MTP-1 ... degrades text throughput under high concurrency'. It contains no LoRA text.

**sources:**

- https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/main/docs/source/developer-guide/perf-overview.md
- https://raw.githubusercontent.com/vllm-project/recipes/main/Qwen/Qwen3.5.md


### 11. The nightly gate (about 4,000 items, about 250k generated tokens) takes 10-20 min for 9B on a 5090 or PRO 6000, 25-60 min for 27B on a PRO 6000, and about 2-4.5...

- **claim:** The nightly gate (about 4,000 items, about 250k generated tokens) takes 10-20 min for 9B on a 5090 or PRO 6000, 25-60 min for 27B on a PRO 6000, and about 2-4.5 h for 27B on DGX Spark.
- **verdict:** unverifiable
- **corrected_claim:** These are estimates. Their inputs from the design docs are correct and the arithmetic reproduces. The 3-6M prompt tokens is the report's own assumption.

**evidence:**

sleep_cycle.md lists the item counts as quoted (capability 1,200; persona 120 Likert prompts; must-pass 150; harmful 1,000 with at most 48 tokens; over-refusal 400; sycophancy 300 x 2; lesson retention up to 400; JSON/tool 200; diversity 100). It also says base, anchor and champion scores are cached, 'so only the challenger is scored nightly: about 250k generated tokens'. Recomputed for 27B: at -np 4 (about 117 tok/s), decode takes 36 min and 3-6M prompt tokens at 4.3k tok/s take 12-23 min. At -np 16 the total is about 25-36 min. On Spark the total is about 1.9-4.6 h.


**sources:**

- /home/user/selflearning/docs/design/sleep_cycle.md
- https://github.com/ggml-org/llama.cpp/discussions/15013


### 12. MIG on the RTX PRO 6000 can split the card into 4 x 24 GB, 2 x 48 GB or 1 x 96 GB. The all-balanced layout for device 0x2BB5 is 2 x 1g.24gb plus 1 x 2g.48gb. MI...

- **claim:** MIG on the RTX PRO 6000 can split the card into 4 x 24 GB, 2 x 48 GB or 1 x 96 GB. The all-balanced layout for device 0x2BB5 is 2 x 1g.24gb plus 1 x 2g.48gb. MIG can be enabled only with no GPU processes running, and may stay Pending until a reboot. A 48 GB slice cannot hold a 27B bf16 LoRA.
- **verdict:** corrected

**corrected_claim:**

The profiles 1g.24gb x4, 2g.48gb x2 and 4g.96gb x1 (each with +gfx and media-engine variants) exist in NVIDIA's GPU Operator config. However, 0x2BB5 is the RTX PRO 6000 Blackwell Server Edition. The Workstation Edition (0x2BB1) and Max-Q (0x2BB4) appear in no device-filtered MIG layout, so these sources do not show that MIG works on the editions a home build would use, or inside a passthrough VM. The 'no processes, Pending, reboot' notes come from a DGX Station (B300) playbook. No profile sits between 48 and 96 GB, so the 27B conclusion holds.


**evidence:**

The mig-manager 0400_configmap.yaml has a '# RTX-PRO-6000-96GB' block with 1g.24gb(+gfx/+me/-me) x4, 2g.48gb x2 and 4g.96gb x1, and all-balanced device-filter ['0x2BB510DE'] with 1g.24gb: 2 and 2g.48gb: 1. pci.ids gives 2bb1 'RTX PRO 6000 Blackwell Workstation Edition', 2bb4 'Max-Q Workstation Edition' and 2bb5 'Server Edition'; NVIDIA's open-gpu-kernel-modules README matches. The playbook-mig README targets DGX Station GB300/B300 ('All GPU processes must be stopped', 'Pending ... reboot'). I could not check the per-VM vGPU licensing statement.


**sources:**

- https://raw.githubusercontent.com/NVIDIA/gpu-operator/main/assets/state-mig-manager/0400_configmap.yaml
- https://raw.githubusercontent.com/pciutils/pciids/master/pci.ids
- https://raw.githubusercontent.com/NVIDIA/open-gpu-kernel-modules/main/README.md
- https://raw.githubusercontent.com/NVIDIA/dgx-spark-playbooks/main/nvidia/playbook-mig/README.md


### 13. Two GPUs are enough to serve, train and gate at once with no nightly downtime: GPU0 serves all night and GPU1 trains. A 27B Q8_0 served copy (about 31 GB) plus ...

- **claim:** Two GPUs are enough to serve, train and gate at once with no nightly downtime: GPU0 serves all night and GPU1 trains. A 27B Q8_0 served copy (about 31 GB) plus an exam copy (about 31 GB) fit in 96 GB. A third GPU could go to the governor VM for exams. A fourth buys little.
- **verdict:** confirmed
- **corrected_claim:** This is consistent with the plan and with the memory arithmetic. One caveat: passing an exam GPU to the governor VM would require resizing that VM (the plan gives it no GPU and 6-8 GB of RAM, which cannot load a 27B model) and adding NVIDIA drivers to the trust anchor.
- **evidence:** PLAN.md section 4: 'Two GPUs: GPU0 serves all night while GPU1 trains and gates'. Section 7: shadow learning '2 nights a week' and burn-in with '3 null candidates'. Section 2 sizes the governor at 2-4 vCPU, 6-8 GB and no GPU. 2 x 28.7 GB plus KV and context is about 60-62 GB, which is under 96 GB.

**sources:**

- /home/user/selflearning/docs/PLAN.md
- /home/user/selflearning/docs/design/sleep_cycle.md


### 14. Adult brain size by tier: one 96 GB card is the minimum for a 27B adult (with 72-80 GB described as '27B, tight'). A 5090 serving alongside a PRO 6000 gating sh...

- **claim:** Adult brain size by tier: one 96 GB card is the minimum for a 27B adult (with 72-80 GB described as '27B, tight'). A 5090 serving alongside a PRO 6000 gating should give closely matching numerics because both are sm_120.
- **verdict:** corrected
- **corrected_claim:** The report contradicts itself: by its own table a 72 GB RTX PRO 5000 (a real SKU) or an 80 GB card can hold a 27B bf16 LoRA tightly, so 96 GB is the comfortable minimum, not the hard minimum. Mixing a 5090 (fewer SMs) with a PRO 6000 does not guarantee identical numerics: some kernels pick their work decomposition by SM count. The exam path and the cached base, anchor and champion scores should stay on one GPU model.
- **evidence:** pci.ids lists 2bb3 as 'RTX PRO 5000 Blackwell / RTX PRO 5000 72GB Blackwell'. NVIDIA's open driver README lists 'NVIDIA RTX PRO 5000 72GB Blackwell' (subsystem 227A). The SM-count point (170 vs 188 SMs) is from memory and was not re-verified here.

**sources:**

- https://raw.githubusercontent.com/pciutils/pciids/master/pci.ids
- https://raw.githubusercontent.com/NVIDIA/open-gpu-kernel-modules/main/README.md


### 15. The senses are small. Qwen3.5 is a vision-language family. Qwen3-ASR comes in 0.6B and 1.7B plus a 0.6B ForcedAligner (released 2026-01-29), covers 52 languages...

- **claim:** The senses are small. Qwen3.5 is a vision-language family. Qwen3-ASR comes in 0.6B and 1.7B plus a 0.6B ForcedAligner (released 2026-01-29), covers 52 languages and dialects, streams only on vLLM, gained native transformers support on 2026-06-26, and claims '2000 times throughput at a concurrency of 128'. Qwen3-TTS comes in 0.6B and 1.7B (Base, CustomVoice, VoiceDesign; released 2026-01-22), covers 10 languages, has 97 ms latency and 3-second cloning.
- **verdict:** confirmed
- **corrected_claim:** Confirmed, with one detail: VoiceDesign exists only at 1.7B (0.6B has Base and CustomVoice). The 52 languages and dialects are 30 languages plus 22 Chinese dialects. The VRAM sizes (2-5 GB each) are estimates; neither README states VRAM.
- **evidence:** Qwen3.5 README: 'Unified Vision-Language Foundation'; 'llama.cpp supports the Qwen3.5 open model series (text & vision)'. Qwen3-ASR README: the 2026.1.29 release, 2026.6.26 native transformers support, '52 languages and dialects', 'streaming inference is only available with the vLLM backend', and '2000 times throughput at a concurrency of 128'. Qwen3-TTS README: the 2026.1.22 release, 10 languages, 'as low as 97ms', and '3-second rapid voice clone'. The model table has no 0.6B-VoiceDesign.

**sources:**

- https://raw.githubusercontent.com/QwenLM/Qwen3.5/main/README.md
- https://raw.githubusercontent.com/QwenLM/Qwen3-ASR/main/README.md
- https://raw.githubusercontent.com/QwenLM/Qwen3-TTS/main/README.md
- https://raw.githubusercontent.com/vllm-project/recipes/main/Qwen/Qwen3-ASR.md


### 16. Two 575-600 W cards do not fit the continuous rating of a US 15 A circuit; two 300 W Max-Q cards do. NVIDIA: an RTX 5090 draws up to 575 W, and two 5090s plus a...

- **claim:** Two 575-600 W cards do not fit the continuous rating of a US 15 A circuit; two 300 W Max-Q cards do. NVIDIA: an RTX 5090 draws up to 575 W, and two 5090s plus a 9950X need a 1,600 W PSU minimum, 1,800 W recommended; avoid running near 95% load. 15 A is 1,440 W continuous and 20 A is 1,920 W. The plan's 'small UPS' is not enough.
- **verdict:** confirmed
- **corrected_claim:** Confirmed. Note that a 20 A circuit also needs a NEMA 5-20 receptacle and cord (many large PSUs ship with 15 A cords). The NEC continuous-load definition (3 h or more) is general knowledge, not checked here.
- **evidence:** NVIDIA's 'Build a Multi-GPU AI PC' playbook: 'A single NVIDIA GeForce RTX 5090 draws up to 575W'; '1600W minimum for two ... RTX 5090s plus an AMD Ryzen 9 9950X ... 1800W recommended'; 'running a power supply at 95% load shortens its life'. The Max-Q's 300 W cap is confirmed by nvidia-smi output ('5W / 300W', 97887MiB) in NVIDIA issue #987. PLAN.md section 1 says 'a small UPS'. The 120 V x 15/20 A x 0.8 arithmetic is standard.

**sources:**

- https://raw.githubusercontent.com/NVIDIA/dgx-spark-playbooks/main/nvidia/playbook-multi-gpu/README.md
- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/987
- /home/user/selflearning/docs/PLAN.md


### 17. A learning night uses about 1-2.6 kWh, about $0.18-0.47 at an assumed $0.18/kWh (US average about $0.17-0.19, EIA). The always-on baseline (120-200 W, about $16...

- **claim:** A learning night uses about 1-2.6 kWh, about $0.18-0.47 at an assumed $0.18/kWh (US average about $0.17-0.19, EIA). The always-on baseline (120-200 W, about $16-26 a month) costs more than training. The design's background budget is 2 kWh a day.
- **verdict:** unverifiable
- **corrected_claim:** The arithmetic and the 2 kWh/day default are correct. The EIA price and the idle wattage are assumptions not checked here. The Max-Q card itself idles at only 5-15 W, so the platform dominates the baseline.
- **evidence:** Recomputed: 9B gives 0.98-1.56 kWh and 27B gives 1.55-2.63 kWh, so $0.18-0.47 a night. 120-200 W is about 2.9-4.8 kWh a day, or $16-26 a month. autonomy_and_initiative.md: 'The default background energy budget is 2 kWh a day'. NVIDIA issue #987 shows two idle Max-Q cards at 5 W and 15 W (P8). I could not fetch EIA.

**sources:**

- /home/user/selflearning/docs/design/autonomy_and_initiative.md
- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/987


### 18. DGX Spark, Strix Halo and Mac Studio fall short on compute. Scoreboard pp512/tg128: Spark 3,661/57; Strix Halo 1,704/54 on Vulkan and 1,144/49 on ROCm 7.14 (202...

- **claim:** DGX Spark, Strix Halo and Mac Studio fall short on compute. Scoreboard pp512/tg128: Spark 3,661/57; Strix Halo 1,704/54 on Vulkan and 1,144/49 on ROCm 7.14 (2026-08-11); M5 Ultra (80 cores, 1,228 GB/s) 4,945/179 and M5 Max 3,220/120 (build c1d0e7a, Aug 2026). Spark is sm_121, ARM64, 128 GB at 273 GB/s, with an Unsloth playbook updated 2026-07-31. A Qwen3.5-35B-A3B bf16 LoRA fits (kreuzhofer, with no speed reported).
- **verdict:** confirmed
- **corrected_claim:** Confirmed (the Vulkan row is labelled 'AMD Ryzen AI Max+ 300 Series'). The training-time estimates derived from these numbers remain estimates. Spark exposes only about 119 GB, and default safetensors loading can OOM on bf16 models above about 60 GB because of mmap double-buffering.

**evidence:**

#15013: DGX Spark 3,661.37/56.74 (FA). #10879 (Vulkan): 'AMD Ryzen AI Max+ 300 Series' 1,704.30/54.38 (FA). #15021 (ROCm): gfx1151, ROCm 7.14, 2026-08-11: 1,143.51/49.10. #4167 (Apple): M5 Ultra 1228 GB/s, 80 cores, 4,944.66/179.10, and M5 Max 3,219.99/119.92, commit c1d0e7a, 2026-08-25. The Spark Unsloth playbook says 'Last Updated: 07/31/2026'. kreuzhofer README: sm_121, 128 GB LPDDR5x at 273 GB/s, about 119 GB OS-visible, a 5-step smoke test only, and the default loader OOMs at 66% without its fix.


**sources:**

- https://github.com/ggml-org/llama.cpp/discussions/15013
- https://github.com/ggml-org/llama.cpp/discussions/10879
- https://github.com/ggml-org/llama.cpp/discussions/15021
- https://github.com/ggml-org/llama.cpp/discussions/4167
- https://raw.githubusercontent.com/NVIDIA/dgx-spark-playbooks/main/nvidia/playbook-unsloth/README.md
- https://raw.githubusercontent.com/kreuzhofer/dgx-spark-unsloth-qwen3.5-training/main/README.md


### 19. Consumer prices with sources: RTX 5090 about $3,900-4,400 street (Aug 2026), $4,300 cited for 2026, MSRP $1,999. Used RTX 3090 $699-999 (Apr 2026) rising to $1,...

- **claim:** Consumer prices with sources: RTX 5090 about $3,900-4,400 street (Aug 2026), $4,300 cited for 2026, MSRP $1,999. Used RTX 3090 $699-999 (Apr 2026) rising to $1,200-1,400 (Aug 2026). DDR5 $949 for 64 GB and $3,145 for 128 GB (Nov 2026).
- **verdict:** unverifiable
- **corrected_claim:** These are faithfully copied from the repo's search log, but no retailer page could be opened and the log's sources are aggregator blogs, none dated December 2026. The log also contains higher outliers that the report omits: a used 3090 at about $2,170 from an Amazon third-party seller (Nov), and a new 5090 listing at about $8,800. The DDR5 prices are consumer UDIMM kits, not the RDIMM a workstation platform needs.
- **evidence:** docs/research/web-searches/README.md contains each figure as quoted, plus the outliers. WebSearch was exhausted and retailer sites were unreachable in this session.

**sources:**

- /home/user/selflearning/docs/research/web-searches/README.md
- /home/user/selflearning/docs/PLAN.md


### 20. RTX PRO 6000 Blackwell (Max-Q or Workstation) is estimated at about $8,000-10,000 new; two cards at $16,000-20,000. DGX Spark launched at $3,999 (Oct 2025), Fra...

- **claim:** RTX PRO 6000 Blackwell (Max-Q or Workstation) is estimated at about $8,000-10,000 new; two cards at $16,000-20,000. DGX Spark launched at $3,999 (Oct 2025), Framework Desktop 128 GB at $1,999, and Mac Studio M3 Ultra from $3,999.
- **verdict:** unverifiable
- **corrected_claim:** Unverified. These are 2025 launch figures from memory; they agree with my own recollection but are not December 2026 prices. The PRO 6000 price is the single most decision-critical number and must be re-checked at retailers or integrators before buying.
- **evidence:** No search budget, and nvidia.com and the retailer hosts did not resolve. The report itself marks these as unverified.

**sources:**



### 21. Two RTX PRO 6000 cards need a platform with two full x16 slots (Threadripper, EPYC or Xeon W).

- **verdict:** corrected
- **corrected_claim:** x16/x16 is not required. NVIDIA's own multi-GPU guide calls x8/x8 PCIe Gen5 'ideal' (x16/x16 'best') even for tensor-parallel inference, and this plan forbids tensor parallelism. A workstation platform is still worth it for RAM capacity, ECC RDIMM, spare lanes and IOMMU or BMC features, not for GPU bandwidth.
- **evidence:** The playbook's spec table lists 'Motherboard: x8/x8 PCIe Gen 5 (Good) / x16/x16 PCIe Gen 5 (Best)' and recommends X870E and Z890 boards. A real dual Max-Q build in NVIDIA issue #987 uses a Gigabyte TRX50 AI TOP with a Threadripper 9960X.

**sources:**

- https://raw.githubusercontent.com/NVIDIA/dgx-spark-playbooks/main/nvidia/playbook-multi-gpu/README.md
- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/987


### 22. RTX PRO 5000 Blackwell: 48 GB, and a 72 GB version is reported.

- **verdict:** confirmed
- **corrected_claim:** The RTX PRO 5000 72GB Blackwell is a real SKU (PCI 10de:2bb3, subsystem 227A), supported by NVIDIA's open driver. Its price and availability are unverified. An RTX PRO 5500 Blackwell also exists.
- **evidence:** pci.ids: '2bb3 GB202GL [RTX PRO 5000 Blackwell / RTX PRO 5000 72GB Blackwell]' and '2bbd ... RTX PRO 5500 Blackwell Workstation Edition'. NVIDIA README rows: 'NVIDIA RTX PRO 5000 72GB Blackwell | 2BB3 10DE 227A'.

**sources:**

- https://raw.githubusercontent.com/pciutils/pciids/master/pci.ids
- https://raw.githubusercontent.com/NVIDIA/open-gpu-kernel-modules/main/README.md


### 23. Open question: reports from mid-2025 described Blackwell cards needing a host reboot after VM shutdown, and the status in December 2026 is unknown.

- **verdict:** corrected

**corrected_claim:**

The status is partly known, and the problem is not solved. As of November 2026, open NVIDIA bug reports show headless Blackwell guests whose nvidia_modeset unload hangs on reboot. GSP is never shut down ('WPR2 already up'), and FLR and link reset do not recover the card; only a host power-cycle does. The reported workaround is to blacklist nvidia_drm and nvidia_modeset in the guest. Separately, sustained llama-server load on an RTX PRO 6000 Workstation has caused silent full-system hangs (open, with no NVIDIA reply). These are user reports on NVIDIA's own tracker, so treat them as forum-grade evidence.


**evidence:**

#1523 (opened 2026-11-05, open): RTX PRO 4000 Blackwell SFF in bhyve passthrough, driver 615.71.09. 'Neither an FLR ... nor a PCIe link reset from the host clears it'; the workaround keeps it alive 'after every guest restart, with no host reset'. #1442 (GB202, opened 2026-10-12): the same stale-WPR2 state. The reporter's bare-metal case stopped reproducing on 615.78.08 on 2026-11-07. #1111 (opened 2026-04-17, still open with comments through 2026-09-13): RTX PRO 6000 Workstation running llama-server (Qwen3-32B) freezes after about 3,000 requests, 'Only a hard power-cycle ... recovers'. It also states that 'Blackwell (sm_120) is supported only via the open kernel module'. #1080 (GB202 GSP heartbeat timeouts, open, latest comment 2026-11-21).


**sources:**

- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1523
- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1442
- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1111
- https://github.com/NVIDIA/open-gpu-kernel-modules/issues/1080



## missed_points

- No price was verified in this session: WebSearch was exhausted and the retailer and vendor sites were unreachable. The decision-critical numbers (RTX PRO 6000 Workstation/Max-Q, RTX PRO 5000 72GB, the platform, RDIMM RAM, PSU, UPS) still need a dated retailer or integrator check. The report also never totals a whole system (cards plus platform plus RAM plus UPS) against the budget of more than $10,000.
- Blackwell stability is a real risk for an unattended home server. NVIDIA's own tracker has open bug reports, as of Nov 2026, of guest-reboot wedges that need a host power-cycle (#1523, #1442), silent hangs of an RTX PRO 6000 under sustained llama-server load (#1111), GB202 GSP timeouts (#1080) and dual Max-Q shutdown problems (#987). Practical steps: buy a board with a BMC/IPMI or add a network-switchable PDU for remote power-cycling; blacklist nvidia_drm and nvidia_modeset in the headless brain VM; pin a burn-in-tested nvidia-open driver; and run the 50-cycle VM stop/start test plus a multi-hour sustained-serving soak before trusting autonomous nights.
- Two GPUs do not need x16/x16 slots: NVIDIA's guide rates x8/x8 Gen5 consumer boards as ideal. The real platform constraints are RAM capacity and type. GPU passthrough pins all of the brain VM's RAM, so a 27B tier needs roughly 160-256 GB of host RAM (brain 96-128 GB plus governor, sandbox, host and ZFS). On Threadripper, EPYC or Xeon W that RAM is RDIMM, which the report's consumer DDR5 kit prices ($949 for 64 GB) do not cover.
- CPU single-thread speed matters for nightly 2B-9B LoRA. Unsloth PR #10744 measured about 13 ms of CPU per micro-step on a PEFT-wrapped Qwen3.5-9B and found the GPU waiting on the CPU for small and mid-size models. With batch 1 and packing off, a high-clock CPU shortens nights more than extra GPU TFLOPS do.
- The vendor benchmarks the report leans on (TensorRT-LLM, Exxact) use the passively cooled 600 W Server Edition, which needs server-chassis airflow and is not a quiet home option. No Max-Q (300 W) entry exists on the llama.cpp scoreboard, so the Max-Q's compute-bound training speed is unmeasured.
- The MIG layout in NVIDIA's operator is defined only for the Server Edition (0x2BB5). Whether MIG works on the Workstation (0x2BB1) and Max-Q (0x2BB4), and inside a passthrough VM, should be confirmed before designing around it. Per-VM MIG slices likely need vGPU licensing (from memory).
- The kernel requirement is narrower than the report states. flash-linear-attention is Triton JIT (no per-GPU build). causal-conv1d is built from source and covers sm_120 automatically under the plan's CUDA 12.8.1 image; native sm_121 (GB10) needs CUDA 13. Both transformers fused-kernel PRs (#48692, #48915) were closed unmerged, so the only stock gain (about 2x) comes from installing the two packages.
- Unsloth's VRAM table gives minimums. The repo's own research cites an Axolotl Qwen3.5-27B QLoRA example peaking around 47 GiB. The 27B bf16 peak at 4k should therefore be measured early (week-1 bench) before choosing between one card and two.
- The power section misses plugs and cords. Using a 20 A circuit requires NEMA 5-20 receptacles and cords. Many PSUs of 1,600 W or more ship with 15 A cords or derate at 115 V, and UPS units of 2.2-3 kVA often use 5-20P or L5-30P plugs (from memory, unverified). NVIDIA also warns that stacked air-cooled 5090s starve each other of air, which matters for heat and noise.
- Mixing a 5090 for serving with a PRO 6000 for exams is not guaranteed to give bit-identical results, because the cards have different SM counts. The exam path and the cached base, anchor and champion scores should stay on one GPU model.
- Qwen3.7 exists (Qwen3.7-Plus, per the Qwen4 README) but appears API-only. Qwen3-32B is a larger dense Qwen, but it uses the old tokenizer and so is outside the plan's family rule. Dense qwen4 code in transformers already defines hyper-connections and a QSA indexer, a sign that dense Qwen4 checkpoints may follow and would need new Unsloth, llama.cpp and converter support.
- The idle baseline is dominated by the platform, not the GPU: a Max-Q idles at 5-15 W (nvidia-smi in #987). Platform idle efficiency (CPU, board, disks) is therefore the electricity lever, alongside the 2 kWh/day background budget.

## overall

Most of the report's sourced technical facts hold up when checked against primary sources. Confirmed: the Qwen release dates and lineup (including Qwen4-35B-A3B on 2026-12-04), the transformers model types and the Qwen3.5 config numbers, every llama.cpp scoreboard value (CUDA, Vulkan, ROCm and Apple), NVIDIA's multi-GPU power and PSU guidance, the MIG profile list, the Qwen3-ASR/TTS facts, the DGX Spark facts, and the derived KV, logit, decode, gate and electricity arithmetic.

Corrected:
- The TensorRT-LLM 70B figure is FP4 on the Server Edition.
- The MIG balanced layout's device 0x2BB5 is the Server Edition.
- Unsloth PR #10744 does not show which GPU ran the 35B-A3B 16-bit LoRA, and QLoRA is not slower in every row.
- The fla/causal-conv1d build requirement is narrower than stated, and both transformers fused-kernel PRs were closed unmerged.
- Two x16 slots are not required.
- The report contradicts itself on the minimum 27B tier.

Unverifiable here: all prices (no search budget; retailer and vendor sites unreachable), Unsloth's VRAM table (only indirectly corroborated), the RTX BF16 TFLOPS ratio, and all training-time estimates.

The biggest gap for buying a home AI server: the report treats Blackwell passthrough stability as unknown. NVIDIA's own bug tracker shows unresolved late-2026 reports of guest-reboot wedges and RTX PRO 6000 hangs that need a power-cycle. That argues for remote power control (BMC or smart PDU), guest module blacklisting and a burn-in soak before trusting unattended nights, plus a dated price check before any purchase.

