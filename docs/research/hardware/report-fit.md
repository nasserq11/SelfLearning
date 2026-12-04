# Researcher report: How much compute the plan needs

## lens

fit: how much compute the plan needs, by model size (training VRAM and time, serving throughput, GPU count, MIG versus a second card, adult brain size per tier, senses, electricity, and a brief look at DGX Spark, Strix Halo and Mac Studio)

## summary

The largest learner sets the compute need. 2B and 4B are trivial on any modern card with 24 GB or more: a night's data trains in about 10-30 min on an RTX 5090 or RTX PRO 6000. The 9B needs 22-26 GB for bf16 LoRA (fits a 32 GB RTX 5090 at 4k) and about 45-75 min for a 5M-token night on a 5090 (estimate). The ~27B dense model needs about 56-63 GB with Unsloth (about 63-74 GB with plain PEFT) at 2k-4k, so a 96 GB RTX PRO 6000 makes 27B bf16 LoRA possible with 20-40 GB to spare. That night takes about 65-105 min on the 600 W edition (estimate). Qwen's dense line stops at 27B: Qwen3.5/3.6/3.8 27B; no new small dense models after Qwen3.5 (March 2026); Qwen4's only open model, released 2026-12-04, is MoE. So beyond two 96 GB cards, more GPUs cannot buy a bigger learner under the plan's rules, only parallelism. Serving is limited by memory bandwidth. Scaled from the llama.cpp CUDA scoreboard: about 125-135 tok/s single-stream for 9B Q8_0 and about 39 tok/s for 27B Q8_0 on a PRO 6000. Batched serving (TensorRT-LLM measures a dense 70B at about 1,700 tok/s on one PRO 6000) far exceeds what the brain needs. Fit by tier: one 96 GB card is the minimum for a 27B adult, with about 2-3.5 h of nightly sleep. One 96 GB card can also run a 9B adult with no downtime, by serving and training on the same card. Two GPUs (96+96 GB, or 96+32 GB) give a 27B adult with zero downtime. A second card beats MIG for serving plus training, because a 48 GB MIG slice cannot hold a 27B bf16 LoRA and halves serving bandwidth. DGX Spark, Strix Halo and Mac Studio all hold 27B in memory but miss the nightly 27B window several-fold (estimate), and each breaks part of the CUDA, Proxmox and Docker-GPU design. Electricity: a learning night is about 1-2.6 kWh, about $0.18-0.47 at an assumed $0.18/kWh. The always-on baseline costs more than the training. Limits of this research: unsloth.ai, huggingface.co and the vendor benchmark sites were unreachable (the environment only allows package-registry and GitHub hosts), and the shared web-search budget ran out partway through. Unsloth's VRAM tables and vendor benchmarks therefore come from search summaries, most throughput figures are my compute-model estimates, and Dec-2026 prices for the RTX PRO 6000, DGX Spark, Strix Halo and Mac Studio are unverified.

## findings

### 1. As of 2026-12-04 the only small dense Qwen models are still Qwen3.5 (0.8B/2B/4B/9B). All newer dense releases are about 27B (Qwen3.6-27B, Qwen3.8-27B), and Qwen...

- **claim:** As of 2026-12-04 the only small dense Qwen models are still Qwen3.5 (0.8B/2B/4B/9B). All newer dense releases are about 27B (Qwen3.6-27B, Qwen3.8-27B), and Qwen4's only open model is the MoE Qwen4-35B-A3B. Within one dense family, the largest learner the plan can grow into is therefore 27B.

**evidence:**

QwenLM READMEs on GitHub (read 2026-12-04) give these dates. Qwen3.5-27B: 2026-02-24. Qwen3.5-9B/4B/2B/0.8B: 2026-03-02. Qwen3.6-35B-A3B: 2026-04-16. Qwen3.6-27B (dense): 2026-04-22. Qwen3.8-2.4T-A95B: 2026-08-12. Qwen3.8-27B: 2026-08-14; that README says Qwen3.8 is 'built on the architectural foundation of Qwen3.5'. Qwen3.8-Flash-Next (125B MoE, 6B active): 2026-08-26. The Qwen4 README news on 2026-12-04 announces Qwen4-35B-A3B; Qwen4-Max is described with no weights. The Qwen3.6 and 3.8 READMEs list no small models. transformers main (auto_mappings.py) has model types qwen3_5, qwen3_5_moe, qwen4, qwen4_moe and qwen4_exp, but none for qwen3_6 or qwen3_8. I infer from this that the 3.6 and 3.8 27B checkpoints load with the Qwen3.5 class. The dense qwen4 config keeps vocab 248,320 but adds an 'indexed_attention' layer type. A future dense Qwen4 would therefore be a new architecture for Unsloth, llama.cpp and the LoRA converter.


**sources:**

- https://raw.githubusercontent.com/QwenLM/Qwen3.6/main/README.md
- https://raw.githubusercontent.com/QwenLM/Qwen3.8/main/README.md
- https://raw.githubusercontent.com/QwenLM/Qwen4/main/README.md
- https://github.com/QwenLM
- https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/models/auto/auto_mappings.py
- https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/models/qwen4/configuration_qwen4.py
- https://www.marktechpost.com/2026/12/04/alibaba-qwen4-35b-a3b-open-weight-moe-1m-context/
- https://www.marktechpost.com/2026/04/22/alibaba-qwen-team-releases-qwen3-6-27b-a-dense-open-weight-model-outperforming-397b-moe-on-agentic-coding-benchmarks/

- **as_of:** 2026-12-04
- **confidence:** high

### 2. Qwen3.5's architecture keeps serving memory small but makes training logits large. It has a 248,320-token vocabulary, only 1 layer in 4 uses full attention (the...

- **claim:** Qwen3.5's architecture keeps serving memory small but makes training logits large. It has a 248,320-token vocabulary, only 1 layer in 4 uses full attention (the rest are Gated DeltaNet), and it has 4 KV heads of dimension 256.

**evidence:**

transformers configuration_qwen3_5.py defaults (9B-style): vocab_size 248320, hidden 4096, 32 layers, intermediate 12288, 16 heads, 4 KV heads, head_dim 256, full_attention_interval 4, tie_word_embeddings False. Derived KV cache: 8 attention layers x 4 x 256 x 2 (K and V) x 2 bytes = 32 KiB/token for 9B, so 32k context is about 1 GiB at f16. For 27B (64 layers, hidden 5120, from memory, not verified here) it is about 64 KiB/token, or about 2 GiB at 32k. Serving memory is therefore almost all weights. Training logits for one 4,096-token sequence: 2.0 GB in bf16 and 4.1 GB in fp32 (1.0/2.0 GB at 2k). The stock Hugging Face loss upcasts the logits and keeps a gradient of the same size, an estimated 5-7 GB transient at 2k and 10-14 GB at 4k. Unsloth's fused/chunked loss avoids this.


**sources:**

- https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/models/qwen3_5/configuration_qwen3_5.py

- **as_of:** 2026-12-04 (transformers main)
- **confidence:** medium

### 3. A 96 GB card makes bf16 LoRA of the ~27B dense model possible, with about 30-40 GB to spare under Unsloth. Unsloth lists Qwen3.5 bf16 LoRA at 0.8B 3 GB, 2B 5 GB...

- **claim:** A 96 GB card makes bf16 LoRA of the ~27B dense model possible, with about 30-40 GB to spare under Unsloth. Unsloth lists Qwen3.5 bf16 LoRA at 0.8B 3 GB, 2B 5 GB, 4B 10 GB, 9B 22 GB and 27B 56 GB, and advises against QLoRA for Qwen3.5.

**evidence:**

Unsloth's Qwen3.5 fine-tuning guide gives these figures. I got them through a search summary and the Olares copy, because unsloth.ai itself was blocked in this session. The guide's 27B example loads in 16-bit (load_in_4bit=False). Unsloth's generic requirements table (third-party summary) gives 27B as 22 GB for QLoRA (minimum) and 64 GB for 16-bit LoRA. One Qwen3.6-27B LoRA run (r=32, alpha 64, max seq 4096) used Unsloth on a single A100 80GB (qevos.ai blog of 2026-05-03, via search; the page was blocked). The repo's own Dec-2026 research quotes Unsloth: QLoRA is not recommended for Qwen3.5, 'no matter MoE or dense'.


**sources:**

- https://unsloth.ai/docs/models/qwen3.5/fine-tune
- https://www.olares.com/docs/use-cases/unsloth
- https://unsloth.ai/docs/models/tutorials/qwen3.6
- https://www.mindstudio.ai/blog/fine-tune-qwen3-8-27b-locally
- https://qevos.ai/blog/en/2026-05-03-qwen36-verilog-lora-finetuning.html
- /home/user/selflearning/docs/research/learning/report-training.md

- **as_of:** 2026-12-04 (search); blog 2026-05-03
- **confidence:** medium

### 4. Estimated peak VRAM for bf16 LoRA (r=16 on all linear layers, batch 1, gradient checkpointing), at 2k and 4k sequence length. With Unsloth: 2B about 5-7 GB, 4B ...

- **claim:** Estimated peak VRAM for bf16 LoRA (r=16 on all linear layers, batch 1, gradient checkpointing), at 2k and 4k sequence length. With Unsloth: 2B about 5-7 GB, 4B about 10-13 GB, 9B about 22-26 GB, 27B about 56-63 GB. With plain PEFT/TRL: 2B about 11-21 GB, 4B about 15-25 GB, 9B about 25-35 GB, 27B about 63-74 GB. QLoRA with Unsloth: 9B about 9-12 GB, 27B about 22-30 GB.

**evidence:**

The estimate adds up: bf16 weights at about 2 bytes per parameter; LoRA weights and AdamW states (about 41M LoRA parameters on 9B and about 110M on 27B, 0.7-1.8 GB with fp32 states); checkpointed layer inputs (27B at 4k is about 2.7 GB, which Unsloth offloads to RAM); logits (previous finding); and 1-4 GB of workspace. Unsloth's README says its Qwen3.5-4B notebook uses 60% less memory and runs 1.5x faster than baseline. That fits logits and activations being most of the gap. What this means: 9B bf16 at 4k is comfortable on 32 GB with Unsloth but borderline with plain PEFT. 27B bf16 fits 96 GB with either stack, fits 80 GB at 4k with Unsloth, fits 72 GB only tightly, and never fits 32-48 GB.


**sources:**

- https://github.com/unslothai/unsloth
- https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/models/qwen3_5/configuration_qwen3_5.py

- **as_of:** 2026-12-04 (derived)
- **confidence:** low

### 5. Qwen3.5 training speed depends on the Gated DeltaNet kernels. Without flash-linear-attention and causal-conv1d, transformers falls back to an fp32 torch loop th...

- **claim:** Qwen3.5 training speed depends on the Gated DeltaNet kernels. Without flash-linear-attention and causal-conv1d, transformers falls back to an fp32 torch loop that roughly doubles step time or worse. The trainer images must therefore ship these kernels built for the GPU that is bought.

**evidence:**

transformers issue #48718 (2026-09-11): Qwen3.5-9B full fine-tune on 8x B200 took 1.22 s/step without flash-linear-attention and 0.70 s/step with it, with no source change. PR #48692 reached 0.49 s with fused norms and causal_conv1d. The PR baseline used flash-linear-attention 0.5.2 and causal-conv1d 1.7.0. The Blackwell sm_100 build needed the CUDA 12.8 toolkit and CAUSAL_CONV1D_FORCE_BUILD=TRUE. Databricks (via search) reported a 3.7x end-to-end speed-up after installing both packages. The RTX 50 and RTX PRO Blackwell cards are sm_120 and GB10 is sm_121, so prebuilt wheels may not cover them.


**sources:**

- https://github.com/huggingface/transformers/issues/48718
- https://github.com/huggingface/transformers/pull/48692
- https://github.com/huggingface/transformers/pull/48915
- https://www.databricks.com/blog/reducing-qwen-training-time-6x-ai-runtime
- https://swift.readthedocs.io/en/latest/BestPractices/Qwen3_5-Best-Practice.html

- **as_of:** 2026-09/10 (issue and PRs)
- **confidence:** high

### 6. Unsloth's own benchmarks show an RTX PRO 6000 running a 16-bit LoRA of the 35B-A3B MoE, and show QLoRA is slower per step than 16-bit LoRA. A 96 GB card therefo...

- **claim:** Unsloth's own benchmarks show an RTX PRO 6000 running a 16-bit LoRA of the 35B-A3B MoE, and show QLoRA is slower per step than 16-bit LoRA. A 96 GB card therefore removes the VRAM reason for QLoRA and the VRAM reason for excluding the 35B-A3B MoE.

**evidence:**

Unsloth PR #10744 (opened 2026-09-10, merged 2026-10-15) reports median steady step time before and after the change. Qwen3.6-35B-A3B on RTX PRO 6000 / A100-80GB: 16-bit LoRA 516 -> 465 ms, QLoRA 1,399 -> 827 ms. Qwen3.5-0.8B on A100: LoRA 350 -> 213 ms, QLoRA 458 -> 234 ms. The PR gives no batch size or sequence length, so these are relative numbers, not tokens/s. Compile time on the first step grows (gemma-4-E2B went from 32 s to 170 s). The repo's serving research says llama.cpp's converter cannot handle MoE expert LoRA in the PEFT target_parameters format, which is still a reason to keep MoE out of the nightly learner.


**sources:**

- https://github.com/unslothai/unsloth/pull/10744
- /home/user/selflearning/docs/research/learning/report-serving.md

- **as_of:** 2026-10-15
- **confidence:** high

### 7. For bf16 LoRA, an RTX PRO 6000 has about 2.4x the paper tensor throughput of an RTX 5090, with the same 1,792 GB/s memory bandwidth. GeForce cards run FP16/BF16...

- **claim:** For bf16 LoRA, an RTX PRO 6000 has about 2.4x the paper tensor throughput of an RTX 5090, with the same 1,792 GB/s memory bandwidth. GeForce cards run FP16/BF16 tensor math with FP32 accumulation at half rate. Real gaps on small batch-1 jobs will be smaller.

**evidence:**

Paper dense BF16 TFLOPS with FP32 accumulate, from NVIDIA whitepapers and datasheets as I remember them (not re-verified, because the search budget ran out): RTX 3090 71, RTX 4090 165, RTX 5090 209.5 (419 with FP16 accumulate), RTX PRO 6000 Blackwell about 504 at full rate. The 504 figure fits the PRO 6000's 188 SMs versus 170 and its higher boost clock. Measured anchors via search: Exxact reports the RTX PRO 6000 Server Edition at 4,962 tok/s on Llama 3.1 8B LoRA (vendor blog; about 44% of 504 TFLOPS at 6 FLOPs per parameter per token). TensorRigs lists about 1,850 tok/s for 7B LoRA on a 5090 (an estimate). A Spheron vendor table that shows identical 5090 and PRO 6000 fine-tuning speed is not credible. llama.cpp decode, which is limited by bandwidth, is about the same on both cards (281 vs 300 tok/s).


**sources:**

- https://www.exxactcorp.com/blog/benchmark/lora-fine-tuning-benchmark-on-nvidia-gpus
- https://tensorrigs.com/blog/deep-learning-gpu-benchmarks/
- https://www.spheron.network/blog/rtx-5090-vs-rtx-pro-6000-blackwell-comparison/
- https://github.com/ggml-org/llama.cpp/discussions/15013

- **as_of:** 2026-12-04 (search); whitepaper figures from memory
- **confidence:** medium

### 8. Estimated training time per 1M training tokens (Unsloth bf16 LoRA, batch 1 x 16 accumulation, packing off, sequence 4k or less). 2B/4B: 2-10 min on a 5090 or PR...

- **claim:** Estimated training time per 1M training tokens (Unsloth bf16 LoRA, batch 1 x 16 accumulation, packing off, sequence 4k or less). 2B/4B: 2-10 min on a 5090 or PRO 6000. 9B: 9-15 min on a 5090, 4.5-8 min on a PRO 6000 Workstation, 6-11 min on a Max-Q, 26-42 min on a 3090, 18-28 min on DGX Spark. 27B: 13-21 min on a PRO 6000 Workstation, 17-28 min on a Max-Q, 35-55 min as QLoRA on a 5090, 55-85 min on DGX Spark.

**evidence:**

Compute model: LoRA with gradient checkpointing costs about 6 x N_compute FLOPs per token (forward pass, recompute and input-gradient backward; frozen weights get no weight gradients). N_compute excludes the input embedding: about 8B for 9B and about 25.7B for 27B. Assumed utilisation at batch 1, as a share of paper BF16 TFLOPS: 9B 25-45%, 27B 30-45%. The PRO 6000 Workstation is assumed to sustain about 400-450 TFLOPS of its 504 at 600 W; the Max-Q about 70-80% of that. Results: 9B gets 1,100-1,950 tok/s on a 5090 and 2,300-4,200 on a PRO 6000. 27B gets 875-1,300 on a PRO 6000 Workstation, 640-960 on a Max-Q and 195-290 on DGX Spark. Cross-checks: Exxact's 8B figure above, and the repo's estimate of 400-650 tok/s for 9B on a 3090. Unsloth PR #10744's title cites Qwen3.5-9B LoRA on a B200 going from 0.85 to 0.66 s/step, mostly from CPU-side per-step overhead, which caps small-model speed. Example 5M-token night (my assumption for a later-stage night): about 45-75 min for 9B on a 5090, about 65-105 min for 27B on a PRO 6000 Workstation, about 85-140 min on a Max-Q.


**sources:**

- https://github.com/unslothai/unsloth/pull/10744
- https://www.exxactcorp.com/blog/benchmark/lora-fine-tuning-benchmark-on-nvidia-gpus
- /home/user/selflearning/docs/research/learning/report-training.md
- /home/user/selflearning/docs/design/sleep_cycle.md

- **as_of:** 2026-12-04 (estimates)
- **confidence:** low

### 9. Single-stream decode in llama.cpp is limited by memory bandwidth. Scaled from the CUDA scoreboard, estimated Qwen3.5 decode speeds are: 9B Q8_0 about 125-135 to...

- **claim:** Single-stream decode in llama.cpp is limited by memory bandwidth. Scaled from the CUDA scoreboard, estimated Qwen3.5 decode speeds are: 9B Q8_0 about 125-135 tok/s on a 5090 or PRO 6000, about 73 on a 3090 and about 25 on DGX Spark. 27B Q8_0 about 39 tok/s on a PRO 6000 (it fits a 32 GB card only with almost no headroom). 27B Q6_K about 51-55 tok/s. 27B Q4_K_M about 69-73 tok/s on a 5090 or PRO 6000 and about 40 on a 3090.

**evidence:**

llama.cpp CUDA scoreboard (discussion #15013, started 2025-08-01), Llama 2 7B Q4_0 (3.56 GiB). tg128: PRO 6000 281, 5090 300, 4090 189, 3090 162, DGX Spark 57, H100 281. pp512 with flash attention: 16,619, 14,970, 14,771, 5,560, 3,661 and 11,263. That implies about 1.07-1.15 TB/s effective on the two 1,792 GB/s cards. I took bytes per token as the GGUF size minus the input-embedding table (about 1.1 GB for 9B Q8_0 and 1.35 GB for 27B Q8_0). Prefill scaled by compute is about 12-14k tok/s for 9B and about 4-4.3k tok/s for 27B on a 5090 or PRO 6000. With llama-server -np 4, aggregate decode is roughly 2.5-3.5x single-stream. llama.cpp's Gated DeltaNet kernels may be less tuned than its Llama kernels, so these are upper-side estimates to be measured.


**sources:**

- https://github.com/ggml-org/llama.cpp/discussions/15013

- **as_of:** scoreboard 2025-08 to 2026-09; read 2026-12-04
- **confidence:** medium

### 10. With batched serving (vLLM or TensorRT-LLM), one RTX PRO 6000 has far more aggregate throughput than the brain needs. NVIDIA measures a dense 70B at about 1,700...

- **claim:** With batched serving (vLLM or TensorRT-LLM), one RTX PRO 6000 has far more aggregate throughput than the brain needs. NVIDIA measures a dense 70B at about 1,700 output tok/s on one card. A dense 27B should reach roughly 1,000-4,000 tok/s depending on precision (estimate).

**evidence:**

TensorRT-LLM performance overview (main branch, read 2026-12-04), RTX 6000 Pro Blackwell Server Edition, 1 GPU: Llama 3.3 70B gives 1,724 output tok/s at 1000/1000 ISL/OSL and 296 at 8192/1024. Qwen3-30B-A3B at FP4 gives 9,938 tok/s at 1000/1000. Scaling from 70B to 27B gives about 4,000+ tok/s at FP4, roughly half that at FP8 and a quarter at BF16. vLLM's Qwen3.5 recipe covers the hybrid-cache flags and MTP speculative decoding (which lowers throughput under high concurrency). It says prefix caching in 'align' mode is experimental and does not mention LoRA. The plan's llama-server with 4 slots uses only a small part of this capacity.


**sources:**

- https://raw.githubusercontent.com/NVIDIA/TensorRT-LLM/main/docs/source/developer-guide/perf-overview.md
- https://raw.githubusercontent.com/vllm-project/recipes/main/Qwen/Qwen3.5.md
- https://www.cloudrift.ai/blog/benchmarking-rtx-gpus-for-llm-inference

- **as_of:** 2026-12-04
- **confidence:** medium

### 11. The nightly gate (about 4,000 items: roughly 250k generated tokens plus a few million prompt tokens for the challenger) is estimated to take 10-20 min for 9B on...

- **claim:** The nightly gate (about 4,000 items: roughly 250k generated tokens plus a few million prompt tokens for the challenger) is estimated to take 10-20 min for 9B on a 5090 or PRO 6000, and 25-60 min for 27B on a PRO 6000, depending on how many llm-eval slots run. On DGX Spark a 27B gate would take about 2-4.5 h.

**evidence:**

Gate contents from sleep_cycle.md step 11: capability 1,200 x 3 scales, persona 120 x 3, must-pass 150, harmful 1,000 at 48 tokens or fewer, over-refusal 400, sycophancy 300 x 2, lesson retention up to 400, JSON 200, diversity 100; 'about 250k generated tokens'; base, anchor and champion scores cached. I assumed 3-6M prompt tokens with prefix reuse. Aggregate decode is about 3x single-stream at -np 4 (9B about 380 tok/s, 27B about 117 tok/s) and about 8x at -np 16. Prefill comes from the scaled scoreboard: on a PRO 6000 about 13k tok/s for 9B and about 4.3k tok/s for 27B; on Spark about 1k tok/s for 27B.


**sources:**

- /home/user/selflearning/docs/design/sleep_cycle.md
- https://github.com/ggml-org/llama.cpp/discussions/15013

- **as_of:** 2026-12-04 (estimates)
- **confidence:** low

### 12. MIG on the RTX PRO 6000 can split the card into 4 x 24 GB, 2 x 48 GB or one 96 GB instance. It can serve and train a 9B at the same time, but it cannot train a ...

- **claim:** MIG on the RTX PRO 6000 can split the card into 4 x 24 GB, 2 x 48 GB or one 96 GB instance. It can serve and train a 9B at the same time, but it cannot train a 27B bf16 LoRA, because 56 GB or more does not fit a 48 GB slice. A second card is better than MIG for serving plus training at 27B.

**evidence:**

NVIDIA GPU Operator mig-manager config (main, read 2026-12-04), 'RTX-PRO-6000-96GB' group: 1g.24gb (x4), 2g.48gb (x2), 4g.96gb (x1), each with +gfx and media-engine variants. The 'all-balanced' layout for device 0x2BB5 is 2 x 1g.24gb plus 1 x 2g.48gb. NVIDIA's DGX Station MIG playbook says MIG can be enabled only when no GPU processes are running, and a 'Pending' state may need a reboot. From memory (not re-verified): a MIG slice gets a proportional share of SMs and memory bandwidth, so a serving slice of 2g.48gb runs at about half decode speed all day; and giving separate slices to separate VMs needs NVIDIA vGPU software and licensing. Without MIG, a single 96 GB card can host 9B serving (about 12 GB) and 9B training (about 22-26 GB) together through time-slicing or CUDA MPS, keeping full bandwidth for serving by day.


**sources:**

- https://raw.githubusercontent.com/NVIDIA/gpu-operator/main/assets/state-mig-manager/0400_configmap.yaml
- https://raw.githubusercontent.com/NVIDIA/dgx-spark-playbooks/main/nvidia/playbook-mig/README.md

- **as_of:** 2026-12-04
- **confidence:** medium

### 13. Two GPUs are enough to serve, train and gate at the same time with no nightly downtime. A third GPU buys exam hardware owned by the governor, or parallel experi...

- **claim:** Two GPUs are enough to serve, train and gate at the same time with no nightly downtime. A third GPU buys exam hardware owned by the governor, or parallel experiments. A fourth buys little, because no bigger dense Qwen learner exists.

**evidence:**

Analysis from the VRAM and time figures above. With 1 GPU the plan sleeps: serving stops for handover, training, conversion, gate and wake, an estimated 1.2-2 h for 9B on a 5090 and 2-3.5 h for 27B on a PRO 6000. The exception is 9B co-located on a 96 GB card. With 2 GPUs, GPU0 serves all night and GPU1 trains. llm-eval then runs on GPU1, or on GPU0 beside llm-main: a 27B Q8_0 served copy (about 31 GB) plus an exam copy (about 31 GB) fits in 96 GB. What the 2nd GPU buys: full-strength answers all night. Burn-in's 3 null candidates can be pipelined, training candidate n+1 while gating candidate n; at 27B that is an estimated 4.5-8 h serially on one card versus 3.5-5.5 h on two. The 14-21-night growth-spurt shadow can train every night instead of 2 nights a week. By day GPU1 can run senses, specialists, experiments and GRPO rollouts. With 3 GPUs, the exam GPU can be passed to the governor VM so the brain VM never touches the exam path. It should be the same GPU model as the serving card so the determinism canary stays meaningful. With 4 or more, Qwen's dense line still tops out at 27B. Extra cards could only host large frozen helpers (for example a big advisory judge from another family) or experiments.


**sources:**

- /home/user/selflearning/docs/design/sleep_cycle.md
- /home/user/selflearning/docs/PLAN.md
- https://raw.githubusercontent.com/QwenLM/Qwen3.8/main/README.md

- **as_of:** 2026-12-04 (analysis)
- **confidence:** medium

### 14. Adult brain size by hardware tier (bf16 LoRA learner). 24 GB: 9B at 2k or less, tight. 32 GB (RTX 5090): 9B at 4k, with about 1-2 h of sleep. 48 GB: 9B with no ...

- **claim:** Adult brain size by hardware tier (bf16 LoRA learner). 24 GB: 9B at 2k or less, tight. 32 GB (RTX 5090): 9B at 4k, with about 1-2 h of sleep. 48 GB: 9B with no downtime (co-located); 27B only as the discouraged QLoRA. 72-80 GB: 27B, tight, with sleep. 96 GB (RTX PRO 6000): 27B with about 2-3.5 h of sleep, or 9B with no downtime. Two 96 GB cards, or 96 + 32 GB: 27B with no downtime. DGX Spark: 9B with long nights. Strix Halo: 2B-4B. Mac Studio: outside the CUDA plan.
- **evidence:** Combines the VRAM, training-time, gate-time and GPU-count findings above. On a 32 GB serving card the 27B copy must be Q6_K (about 22 GB) or smaller; Q8_0 (about 28.7 GB plus KV cache and CUDA context) leaves almost no headroom. Both cards are sm_120 Blackwell, so a 5090 serving and a PRO 6000 gating should produce closely matching numerics; the canary would confirm it.

**sources:**

- https://unsloth.ai/docs/models/qwen3.5/fine-tune
- https://github.com/ggml-org/llama.cpp/discussions/15013

- **as_of:** 2026-12-04 (analysis)
- **confidence:** medium

### 15. The later senses are small. Vision needs no new model, because Qwen3.5 is a vision-language family. Speech can use Qwen3-ASR (0.6B/1.7B) and Qwen3-TTS (0.6B/1.7...

- **claim:** The later senses are small. Vision needs no new model, because Qwen3.5 is a vision-language family. Speech can use Qwen3-ASR (0.6B/1.7B) and Qwen3-TTS (0.6B/1.7B), an estimated 2-5 GB of VRAM each in bf16.

**evidence:**

The Qwen3.5 README calls the series a 'Unified Vision-Language Foundation', and llama.cpp and MLX support it for text and vision. Qwen3-ASR README: 0.6B and 1.7B models plus a 0.6B ForcedAligner, released 2026-01-29. They cover 52 languages and dialects; streaming works only with the vLLM backend; native transformers support arrived 2026-06-26; the 0.6B is claimed to reach '2000 times throughput at a concurrency of 128'. vLLM has a Qwen3-ASR recipe. Qwen3-TTS README: 0.6B and 1.7B models (Base, CustomVoice, VoiceDesign) released 2026-01-22, 10 languages, latency 'as low as 97ms', 3-second voice cloning. Neither README states VRAM. My estimate is about 1.2-3.4 GB of weights plus runtime, and about 1-2 GB for the vision encoder. Qwen3-Omni and Qwen4-35B-A3B are MoE models, so under the plan they could be served but not trained.


**sources:**

- https://raw.githubusercontent.com/QwenLM/Qwen3.5/main/README.md
- https://raw.githubusercontent.com/QwenLM/Qwen3-ASR/main/README.md
- https://raw.githubusercontent.com/QwenLM/Qwen3-TTS/main/README.md
- https://raw.githubusercontent.com/vllm-project/recipes/main/Qwen/Qwen3-ASR.md

- **as_of:** 2026-12-04
- **confidence:** medium

### 16. Two 575-600 W cards do not fit the continuous rating of a US 15 A circuit; two 300 W Max-Q cards do.


**evidence:**

NVIDIA's 'Build a Multi-GPU AI PC' playbook: an RTX 5090 draws up to 575 W; two RTX 5090s plus a Ryzen 9 9950X need a 1,600 W PSU minimum and 1,800 W recommended; avoid running a PSU near 95% load. US 120 V circuits: 15 A is 1,800 W, or 1,440 W continuous under the 80% rule; 20 A is 2,400 W, or 1,920 W continuous. Estimated wall draw at full load: 1 x PRO 6000 Workstation plus a 350 W-class CPU is about 1.0-1.15 kW (fine on 15 A). 2 x 600 W cards is about 1.65-1.8 kW (needs 20 A, or GPU power limits of about 450 W each). 2 x Max-Q is about 0.95-1.1 kW (fine on 15 A). 4 x Max-Q is about 1.6-1.8 kW (needs 20 A). The UPS must match these loads, so the plan's 'small UPS' is not enough. On 230 V circuits (10-16 A) the circuit limit does not bind.


**sources:**

- https://raw.githubusercontent.com/NVIDIA/dgx-spark-playbooks/main/nvidia/playbook-multi-gpu/README.md

- **as_of:** 2026-12-04
- **confidence:** medium

### 17. Training alone uses about 0.56-1.4 kWh a night; a whole learning night uses about 1-2.6 kWh at the wall, roughly $0.18-0.47 at an assumed $0.18/kWh, or about $5...

- **claim:** Training alone uses about 0.56-1.4 kWh a night; a whole learning night uses about 1-2.6 kWh at the wall, roughly $0.18-0.47 at an assumed $0.18/kWh, or about $5-12 a month for about 26 learning nights. The always-on baseline costs more: an estimated 120-200 W idle, about 3-5 kWh a day, about $16-26 a month.

**evidence:**

Derived from the phase times above and assumed wall power. 9B on an RTX 5090: training 45-75 min at about 0.75 kW, gate 10-20 min at about 0.5 kW and consolidation 45-60 min at about 0.45 kW, about 1.0-1.55 kWh in total. 27B on an RTX PRO 6000 Workstation: training 65-105 min at about 0.8 kW, gate 25-60 min at about 0.55 kW and consolidation 60-90 min at about 0.45 kW, about 1.55-2.6 kWh. A 300 W Max-Q runs about 30% longer at about 0.5 kW, so its energy per night is similar or lower. The price is an assumption: US residential average about $0.17-0.19/kWh (EIA, from memory; not re-fetched). US states range roughly $0.12-0.40, so scale accordingly. The design's default background-work budget (2 kWh a day) is a bigger cost lever than the night.


**sources:**

- /home/user/selflearning/docs/design/autonomy_and_initiative.md
- /home/user/selflearning/docs/design/sleep_cycle.md

- **as_of:** 2026-12-04 (estimates)
- **confidence:** low

### 18. DGX Spark, Strix Halo and Mac Studio all hold a 27B model in memory but are roughly 3-15x short on compute or bandwidth for nightly 27B training plus a gate, an...

- **claim:** DGX Spark, Strix Halo and Mac Studio all hold a 27B model in memory but are roughly 3-15x short on compute or bandwidth for nightly 27B training plus a gate, and each breaks part of the CUDA plus Proxmox design.

**evidence:**

llama.cpp scoreboards, Llama 2 7B Q4_0, pp512/tg128 in t/s. RTX PRO 6000: 16,619/281. RTX 5090: 14,970/300. DGX Spark (CUDA): 3,661/57. Strix Halo (Ryzen AI Max+ 395): 1,704/54 on Vulkan, and 1,144/49 on ROCm 7.14 (comment of 2026-08-11). Apple M5 Ultra (80-core GPU, 1,228 GB/s): 4,945/179; M5 Max: 3,220/120 (build c1d0e7a, Aug 2026). Taking prefill as a proxy for training compute, Spark has about 1/4, the M5 Ultra about 1/3 and Strix Halo about 1/9-1/13 of a 5090. Estimated 27B bf16 LoRA: Spark about 200-300 tok/s (a 5M-token night takes 4.6-7 h) plus a 2-4.5 h gate; M5 Ultra with MLX about 120-220 tok/s; Strix Halo impractical. 9B on Spark: about 520-940 tok/s, workable but slow. Spark is CUDA (sm_121, ARM64) with an Unsloth playbook (updated 2026-07-31). A Qwen3.5-35B-A3B bf16 LoRA fit in its 128 GB (kreuzhofer repo, which reports no speed). It is an appliance, not a Proxmox host. Strix Halo: ROCm or Vulkan only; Unsloth has an unsloth-rocm image, but the Gated DeltaNet kernels on gfx1151 are unverified. Mac: MLX training instead of Unsloth/PEFT on CUDA, no GPU in Docker, no Proxmox, and a different adapter-to-GGUF path.


**sources:**

- https://github.com/ggml-org/llama.cpp/discussions/15013
- https://github.com/ggml-org/llama.cpp/discussions/10879
- https://github.com/ggml-org/llama.cpp/discussions/15021
- https://github.com/ggml-org/llama.cpp/discussions/4167
- https://raw.githubusercontent.com/NVIDIA/dgx-spark-playbooks/main/nvidia/playbook-unsloth/README.md
- https://github.com/kreuzhofer/dgx-spark-unsloth-qwen3.5-training
- https://github.com/unslothai/unsloth

- **as_of:** scoreboards through 2026-09; read 2026-12-04
- **confidence:** medium

### 19. The only prices with sources in this session are for consumer parts. RTX 5090: about $3,900-4,400 street (Aug 2026), about $4,300 cited for 2026, MSRP $1,999. U...

- **claim:** The only prices with sources in this session are for consumer parts. RTX 5090: about $3,900-4,400 street (Aug 2026), about $4,300 cited for 2026, MSRP $1,999. Used RTX 3090: $699-999 (Apr 2026) rising to about $1,200-1,400 (Aug 2026). DDR5: about $949 for a 64 GB kit and about $3,145 for 128 GB (Nov 2026). Prices for the RTX PRO 6000, RTX PRO 5000, DGX Spark, Strix Halo systems and Mac Studio could not be verified.

**evidence:**

From the repo's web-search log of searches run in December 2026 for the plan (sources compute-market.com, binmage.com, llamabuilds.ai, the Tom's Hardware RAM index and capitalandcompute.net), and PLAN.md section 1 (RTX 5090 about $4,000, 'poor value'). Launch prices I remember from 2025 are not current and must be re-checked: DGX Spark $3,999 (Oct 2025), Framework Desktop 128 GB $1,999, Mac Studio M3 Ultra from $3,999. The 2026 memory shortage pushed many prices up. The search budget ran out, and vendor sites were unreachable.


**sources:**

- /home/user/selflearning/docs/research/web-searches/README.md
- https://www.compute-market.com/blog/used-rtx-3090-vs-rtx-5060-ti-local-ai-2026
- https://www.binmage.com/best-value-gpu-for-llm-inference/
- https://www.llamabuilds.ai/best/gpus-for-local-llms
- https://www.tomshardware.com/pc-components/ram/ram-price-index-2026-lowest-price-on-ddr5-and-ddr4-memory-of-all-capacities
- https://capitalandcompute.net/memory-prices/ddr5/

- **as_of:** Aug-Nov 2026 price points, searched Dec 2026
- **confidence:** medium


## options

### 1. 1x RTX PRO 6000 Blackwell Max-Q (96 GB, 300 W)

- **what_it_is:** Workstation card: GB202, 96 GB GDDR7 ECC, 1,792 GB/s, blower cooler, 300 W. Same memory as the 600 W edition, lower sustained clocks. MIG: 4x24, 2x48 or 1x96 GB.
- **price_usd:** Not verified this session. Estimate about $8,000-10,000 new (2025 launch-era street prices from memory; the 2026 memory shortage may have raised them). New only.
- **pros:** 27B bf16 LoRA fits (estimated 56-63 GB at 2-4k). Can serve and train a 9B at once (co-location or MIG). At 300 W, a 2-card build stays on a 15 A circuit. The blower exhausts out of the case, which suits stacking a second card.
- **cons:** 27B still needs a nightly sleep (estimated 2.3-3.5 h). An estimated 20-30% slower sustained than the 600 W edition. Blower noise under load is unmeasured.
- **fit_for_project:** Best single-card base for a 27B adult, with room to add a second identical card later for zero downtime.

### 2. 1x RTX PRO 6000 Blackwell Workstation Edition (96 GB, 600 W)

- **what_it_is:** The same GB202 chip and 96 GB at 600 W with a flow-through cooler. Paper BF16 is about 504 dense TFLOPS (from memory).
- **price_usd:** Not verified this session. Estimate about $8,000-10,000 new (from memory, 2025).
- **pros:** Fastest single card on paper for bf16 LoRA (about 2.4x an RTX 5090). Estimated 27B night of 65-105 min for 5M tokens, and a 27B gate of 25-60 min.
- **cons:** 600 W. Two of them exceed a 15 A circuit's continuous rating unless power-limited. The flow-through cooler heats the inside of the case when stacked.
- **fit_for_project:** Good if the build stays at one card. For two cards, prefer Max-Q or power limits.

### 3. 2x RTX PRO 6000 Max-Q (192 GB, about 600 W of GPU)

- **what_it_is:** GPU0 serves all day and night (plus the exam after training); GPU1 trains at night and runs senses, specialists and experiments by day.
- **price_usd:** About 2x the single-card price. Not verified; estimate $16,000-20,000 for the cards.
- **pros:** 27B adult with zero downtime. Burn-in and growth-spurt work pipelined across two cards. The growth-spurt shadow can train every night. Failover if one card dies. Fits a 15 A circuit (estimated 0.95-1.1 kW at the wall).
- **cons:** Highest cost. Needs a platform with two full x16 slots (Threadripper, EPYC or Xeon W) and more host RAM.
- **fit_for_project:** The no-compromise fit for the plan's two-GPU tier at the 27B adult size.

### 4. RTX PRO 6000 (training and exam) + RTX 5090 (serving)

- **what_it_is:** An asymmetric pair: the 96 GB card trains and gates the 27B; the 32 GB card serves 27B Q6_K (about 22 GB) or 9B.
- **price_usd:** RTX 5090 about $3,900-4,400 street (Aug 2026, sourced) plus the PRO 6000 (not verified; estimated $8,000-10,000).
- **pros:** Zero downtime for 27B at lower cost than two PRO 6000s. Both cards are sm_120, so numerics should match closely.
- **cons:** The 5090 can serve 27B only at Q6_K or below with comfortable headroom. A 575 W plus 300-600 W pair is tight or over a 15 A circuit. If the PRO 6000 fails, the 5090 cannot train the 27B.
- **fit_for_project:** A good-value path to a zero-downtime 27B adult.

### 5. 1x or 2x RTX 5090 (32 GB each)

- **what_it_is:** GeForce Blackwell, 1,792 GB/s, 575 W, paper BF16 with FP32 accumulate 209.5 TFLOPS (from memory).
- **price_usd:** About $3,900-4,400 each street (Aug 2026, sourced in the repo's December 2026 search log); MSRP $1,999.
- **pros:** Fast 9B: an estimated 1,100-1,950 tok/s training and about 135 tok/s decode at 9B Q8_0. Two cards give a 9B adult with zero downtime.
- **cons:** No 27B bf16 learner (QLoRA only, which Unsloth discourages for Qwen3.5). Two cards need a 1,600-1,800 W PSU (NVIDIA) and a 20 A circuit.
- **fit_for_project:** Fits only if the adult stays 9B. Well under the budget.

### 6. Co-location (MPS or time-slicing) or MIG on one RTX PRO 6000

- **what_it_is:** Run llm-main and the trainer on the same 96 GB card: by memory split (MPS or time-slicing) or hard partition (MIG 2 x 2g.48gb).
- **price_usd:** $0 extra (configuration).
- **pros:** Zero downtime for a 9B adult on one card. MIG adds fault and memory isolation.
- **cons:** Cannot do 27B at full quality: a 48 GB MIG slice is too small for a 27B bf16 LoRA; co-located, 27B serving plus training needs Q4 serving. MIG halves serving bandwidth and needs an idle GPU to reconfigure. Per-VM slices need vGPU licensing (from memory).
- **fit_for_project:** A useful single-card mode for 9B; not a substitute for a second card at 27B.

### 7. RTX PRO 5000 Blackwell (48 GB; a 72 GB version is reported)

- **what_it_is:** A smaller professional Blackwell card (300 W class).
- **price_usd:** Not verified this session.
- **pros:** 48 GB serves 27B Q8_0 plus senses comfortably, or runs a 9B with no downtime. A 72 GB version, if available, could fit 27B bf16 LoRA tightly (estimate).
- **cons:** 48 GB cannot train 27B in bf16. Availability and price of the 72 GB version are unverified.
- **fit_for_project:** Candidate second (serving) card next to a PRO 6000.

### 8. NVIDIA DGX Spark (GB10, 128 GB unified, 273 GB/s)

- **what_it_is:** An ARM64 CUDA mini-system running DGX OS.
- **price_usd:** Launched at $3,999 (Oct 2025, from memory); Dec 2026 price not verified.
- **pros:** CUDA plus an Unsloth playbook. 128 GB holds a 27B bf16 LoRA. Quiet and low power.
- **cons:** About 1/4 of a 5090's prefill compute and 273 GB/s. A 27B night is estimated at 4.6-7 h of training plus a 2-4.5 h gate. 27B Q8_0 decodes at about 8 tok/s. Not a Proxmox host. sm_121 kernel builds are needed.
- **fit_for_project:** Poor fit as the brain; at most a separate lab box.

### 9. AMD Strix Halo mini PC (Ryzen AI Max+ 395, 128 GB, 256 GB/s)

- **what_it_is:** An x86 APU with a Radeon 8060S iGPU and unified LPDDR5X.
- **price_usd:** About $1,999 for 128 GB at launch (Framework Desktop, 2025, from memory); current price not verified.
- **pros:** Cheap, quiet, 128 GB of memory.
- **cons:** About 1/9-1/13 of a 5090's prefill (llama.cpp Vulkan and ROCm). ROCm only, with Qwen3.5 Gated DeltaNet kernel support on gfx1151 unverified. Estimated 7-14 h for a 5M-token 9B night. iGPU passthrough in Proxmox is awkward.
- **fit_for_project:** Does not fit nightly 9B or 27B learning; infant stage at most.

### 10. Apple Mac Studio (M3 Ultra up to 512 GB; M5 Ultra 1,228 GB/s)

- **what_it_is:** macOS workstation with unified memory; training via MLX.
- **price_usd:** Not verified this session (the M3 Ultra launched from $3,999 in Mar 2025, from memory).
- **pros:** Large unified memory, good decode (M5 Ultra 179 tok/s on the 7B scoreboard model), quiet.
- **cons:** No CUDA, Unsloth or bitsandbytes. MLX LoRA instead of PEFT. No Proxmox, and Docker has no GPU access. About 1/3 of a 5090's prefill compute. A nightly 27B is infeasible (estimated 6-11 h).
- **fit_for_project:** Not a fit for this plan; it would mean redesigning the trainer, serving and isolation.

### 11. Used RTX 3090 (24 GB), reference only

- **what_it_is:** The plan's old upgrade card: Ampere, 936 GB/s.
- **price_usd:** $699-999 (Apr 2026) to about $1,200-1,400 used (Aug 2026), sourced in the repo search log.
- **pros:** Cheap 24 GB.
- **cons:** 9B bf16 only at 2k or less, and tight. About 1/3-1/6 of a PRO 6000's training speed. Used, no warranty.
- **fit_for_project:** Not needed with a budget over $10,000. At most a spare helper card, though mixing GPU generations complicates the tier files.


## implications_for_plan

- Decide the adult size first. A 27B adult needs at least one 96 GB card (RTX PRO 6000 class). If the adult stays 9B, a 32 GB RTX 5090 is enough, and the rest of the budget can buy a second card for zero downtime.
- Replace the g12/g16/g24/g24x2 tiers in config/models.yaml with tiers for the hardware actually bought (for example g32, g96, g96x2, g96+g32). The infant (2B) and child (4B) rows stay as they are. On 32 GB or more, train every stage in bf16 at max_seq 4096.
- On 96 GB, drop QLoRA, the 9B QLoRA path and the QLoRA-vs-bf16 study. Unsloth advises against QLoRA for Qwen3.5, and QLoRA is slower per step.
- Add a 27B stage row. Base: the newest dense same-family 27B that passes the checks (Qwen3.8-27B of 2026-08-14, otherwise Qwen3.6-27B or Qwen3.5-27B). Set its learning rate below the 9B's 5e-5 from a dry run. Serve it as Q8_0 on 96 GB, or Q6_K on a 32 GB serving card. Before adopting it, check that its tokenizer files are byte-identical to Qwen3.5's and that convert_lora_to_gguf handles it at the pinned commit.
- Treat a future dense Qwen4 as a new architecture, not a routine growth spurt. transformers' dense qwen4 type keeps the 248,320 vocabulary but uses 'indexed_attention' layers, so Unsloth, llama.cpp and LoRA conversion must be re-proven.
- Trainer and distill images must include flash-linear-attention and causal-conv1d built for sm_120 (RTX 50 and PRO Blackwell), or sm_121 for GB10. Make the smoke test fail if transformers logs the torch fallback; it costs a 1.7-3.7x slowdown.
- Add an option, adopted only after a measured A/B test, for per-device batch above 1 with padding-free collation on big cards (keeping effective batch 16). Batch 1 with packing off leaves most of a PRO 6000 idle on 2B-9B.
- Gate: on a 96 GB card, raise llm-eval to 8-16 slots and keep the determinism canary on a single slot. This should cut a 27B gate from about 1 h to about 25-35 min (estimate).
- Two-GPU layout: GPU0 runs llm-main all day and night (plus llm-eval after training when memory allows); GPU1 runs the trainer and the gate at night, and senses, specialists, experiments and GRPO rollouts by day. Keep the rule against tensor parallelism across the two cards. On this tier the 27B consolidation step runs on GPU0, off the critical path.
- One 96 GB card: for 9B, add a 'light sleep' mode in which serving and training share the card (MPS or time-slicing with memory caps) instead of stopping llm-main. For 27B, keep the full sleep (estimated 2-3.5 h), or serve a separately gated Q4 copy at night.
- For serving plus training, prefer a second physical card over MIG. A 48 GB slice cannot hold a 27B bf16 LoRA; MIG halves serving bandwidth and needs an idle GPU to reconfigure; and per-VM slices need vGPU licensing.
- If a third GPU is ever bought, make it the same model as the serving GPU. Consider passing it to the governor VM so the exam path never touches the brain VM; weigh that against adding NVIDIA drivers to the governor.
- Keep the 'no MoE learners' rule but update its reason. On 96 GB the 35B-A3B fits a 16-bit LoRA (Unsloth measured it on an RTX PRO 6000). The remaining blockers are expert-LoRA GGUF conversion and the plan's one-dense-family rule. Note that Qwen4's only open model so far is MoE.
- Power: with two 575-600 W cards, plan a 20 A circuit or have gpu-steward power-limit them. Two Max-Q cards fit a 15 A circuit. Size the UPS for about 1-1.8 kW instead of 'small'.
- Host RAM for a 27B tier: give the brain VM 96-128 GB or more, for loading the bf16 base and its page cache, vLLM sleep parking and Unsloth activation offload (estimate). RAM is expensive in 2026: about $949 per 64 GB DDR5 kit (Nov 2026).
- Senses: vision needs no new model; add the Qwen3.5 mmproj (estimated 1-2 GB). Speech: Qwen3-ASR 0.6B/1.7B plus Qwen3-TTS 0.6B/1.7B (estimated 2-5 GB each), served on GPU1 by day or beside llm-main on a 96 GB card. Streaming ASR needs vLLM.
- The specialist hot set is no longer limited by VRAM on 96 GB: a 27B r=16 adapter is about 0.2 GB and a 9B one about 0.08 GB in f16. The limit becomes llama-server's slot and mix pinning.
- Add to the week-1 bench (capacity.yaml): tok/s and peak VRAM per base at 2k and 4k (9B and 27B); the fallback-kernel check; gate duration at -np 4 and at -np 16; wall power per night phase (for the homeostat's kWh budget); and 50 VM stop/start cycles to test GPU reset under passthrough.
- Do not choose DGX Spark, Strix Halo or a Mac Studio as the brain. Each misses the nightly 27B window several-fold (estimate) and breaks the CUDA, Proxmox and Docker-GPU design.
- Electricity should not decide the choice. A learning night is about $0.18-0.47 at about $0.18/kWh (estimate); idle power and the daytime background budget dominate the bill.

## open_questions

- What is the measured Qwen3.5 LoRA throughput (tok/s) on an RTX PRO 6000 Workstation and Max-Q versus an RTX 5090 at 2k and 4k? Is the roughly 2.4x paper gap (half-rate FP32 accumulate on GeForce) real for 9B and 27B at batch 1?
- Do the RTX 5090 and RTX PRO 6000 reset cleanly after VM stop/start under Proxmox VE 9 passthrough? Reports from mid-2025 (from memory, not re-verified) described Blackwell cards needing a host reboot after VM shutdown; the status in Dec 2026 is unknown.
- Large-BAR passthrough: does a 96 GB card with Resizable BAR need a larger OVMF 64-bit MMIO window in Proxmox, as 80 GB data-centre cards do?
- Can MIG be enabled inside a passthrough VM on the Workstation and Max-Q editions? Does it need a display-mode switch first? Device 0x2BB5 in NVIDIA's MIG config may be only the Server Edition.
- Are the tokenizer files of Qwen3.6-27B and Qwen3.8-27B byte-identical to Qwen3.5's? Do Unsloth 2026.11.13, the pinned llama.cpp build and convert_lora_to_gguf handle them?
- Will a dense Qwen4 be released (transformers already has a dense 'qwen4' type with indexed attention), in which sizes, and with llama.cpp LoRA support?
- What are the December 2026 prices and availability of the RTX PRO 6000 (Max-Q and Workstation), RTX PRO 5000 (48 and 72 GB), DGX Spark, Strix Halo systems and an M5 Ultra Mac Studio? None could be verified in this session.
- Which country is the user in, what is their electricity price (US average assumed at about $0.17-0.19/kWh, unverified), and is the server's location on a 15 A or a 20 A circuit?
- How many training tokens will a typical adult night really have as the corpus grows? The time and energy figures here assume about 5M tokens.
- How loud are the PRO 6000 Max-Q blower and the Workstation flow-through cooler under sustained training load? No measured dBA figures were found.
- Session limits: unsloth.ai, huggingface.co, exxactcorp.com, blog.us.fixstars.com, www.spheron.network and qevos.ai were unreachable; the environment allows only package-registry and GitHub hosts. The shared web-search budget (200 per turn) also ran out partway through. Unsloth's VRAM tables and the vendor training benchmarks came from search summaries and should be re-read directly before buying.

