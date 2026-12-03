# Combined brief: Local fine-tuning stack and VRAM/time budgets for nightly self-training (2025-2026), checked as of 2026-12-02

## topic

Local fine-tuning stack and VRAM/time budgets for nightly self-training (2025-2026), checked as of 2026-12-02

## verdicts

### 1. TRL 1.x stable trainers are SFT, DPO, GRPO, AsyncGRPO, KTO, RLOO, Reward and Distillation. ORPO, CPO, Online DPO, GKD, GOLD and SDFT live in trl.experimental. A...

- **claim:** TRL 1.x stable trainers are SFT, DPO, GRPO, AsyncGRPO, KTO, RLOO, Reward and Distillation. ORPO, CPO, Online DPO, GKD, GOLD and SDFT live in trl.experimental. AsyncGRPOTrainer needs a vLLM server on a different GPU from the trainer, so it is only usable on the 2-GPU tier.
- **verdict:** confirmed
- **corrected_claim:** TRL 1.x stable trainers are SFT, DPO, GRPO, AsyncGRPO, KTO, RLOO, Reward and Distillation. ORPO, CPO, Online DPO, GKD, GOLD and SDFT live in trl.experimental. AsyncGRPOTrainer needs a vLLM server on a different GPU from the trainer, so it is only usable on the 2-GPU tier.

**evidence:**

[primary] Versions: the latest release on PyPI is trl 1.19.0 (2026-11-25); main is 1.20.0.dev0. In _toctree.yml the Trainers section lists Asynchronous GRPO, Distillation, DPO, GRPO, KTO, Reward, RLOO and SFT. The Experimental section lists A2PO, Async Distillation, BEMA, CPO, GKD, GMPO, GOLD, IW-OPD, MergeModelCallback, Online DPO, ORPO, SDFT and SDPO. async_grpo_trainer.md says: 'Generation always runs on a separate vLLM server ... There is no colocate mode', and 'Make sure that the server is using different GPUs than the trainer, otherwise you may run into NCCL errors.' GRPOConfig defaults match the claim: num_generations=8, max_completion_length=512, learning_rate=1e-6, beta=0.0 (no reference model loaded), loss_type='dapo', vllm_mode='colocate', vllm_gpu_memory_utilization=0.3. Two nuances: use_vllm defaults to False, so rollouts use transformers generate unless you enable vLLM; and in SFTConfig, packing=False by default (packing_strategy='bfd' applies only once packing is on), with max_length=1024 and lr=2e-5. reducing_memory_usage.md confirms activation checkpointing is on by default in all trainers, that DPO padding-free is 'temporarily unavailable', and that packing needs FlashAttention-class kernels. The Dockerfile matches the claim: nvidia/cuda:13.0.3-devel-ubuntu24.04, Python 3.13, trl[kernels,peft,vlm,vllm] plus vllm>=0.31.0. Further AsyncGRPO limits not in the claim: it needs transformers>=5.2.0; it rejects models with attention sinks (gpt-oss) and models with head_dim>256 (Gemma 4); it does not support lm_head LoRA or Liger; the vLLM server needs VLLM_SERVER_DEV_MODE=1, NCCL weight transfer and --api-server-count 8 on vLLM>=0.32 (on 0.31 throughput drops 20-40%); and the attention kernel is fetched from the HF Hub through the kernels library (flash-attn3 on non-Blackwell NVIDIA GPUs, flash-attn4 on Blackwell). I did not verify that those kernels cover sm_86 or sm_120.


**sources:**

- https://raw.githubusercontent.com/huggingface/trl/main/README.md
- https://raw.githubusercontent.com/huggingface/trl/main/docs/source/_toctree.yml
- https://raw.githubusercontent.com/huggingface/trl/main/docs/source/async_grpo_trainer.md
- https://raw.githubusercontent.com/huggingface/trl/main/trl/trainer/grpo_config.py
- https://raw.githubusercontent.com/huggingface/trl/main/trl/trainer/sft_config.py
- https://raw.githubusercontent.com/huggingface/trl/main/docs/source/reducing_memory_usage.md
- https://raw.githubusercontent.com/huggingface/trl/main/docker/trl/Dockerfile
- https://raw.githubusercontent.com/huggingface/trl/main/VERSION
- https://pypi.org/pypi/trl/json


### 2. Unsloth is the best fit for single-GPU nightly training. It supports SFT, DPO, GRPO/GSPO, FP8 and full fine-tuning on NVIDIA (and Intel) GPUs, has day-0 support...

- **claim:** Unsloth is the best fit for single-GPU nightly training. It supports SFT, DPO, GRPO/GSPO, FP8 and full fine-tuning on NVIDIA (and Intel) GPUs, has day-0 support for Qwen3.5/3.6/3.8, Gemma 4, gpt-oss and Llama 3.x, and ships Docker images built for both the RTX 3090 and the RTX 5060 Ti. It does not train on CPU.
- **verdict:** corrected

**corrected_claim:**

Unsloth (unsloth and unsloth-zoo 2026.11.13, released 2026-11-30) is a strong fit for single-GPU nightly LoRA, QLoRA and GRPO, and it now supports multi-GPU as well. It trains on NVIDIA, AMD (ROCm), Intel (XPU) and Ascend (NPU) hardware, on Apple Silicon through an MLX backend, and, since unsloth-zoo 2026.11.1, on plain CPU: it falls back to CPU automatically when torch finds no accelerator, and UNSLOTH_FORCE_CPU=1 forces it. Notebooks exist for Qwen3.5 0.8B-27B, Qwen3.6-35B-A3B, Qwen3.8-27B, Gemma 4 E2B/E4B/26B-A4B/31B, gpt-oss-20b/120b and Llama 3.1/3.2; that support arrived 'day-0' is not verified. One unsloth/unsloth image (CUDA 12.8.1, Ubuntu 24.04, Python 3.12, torch 2.11.0+cu128) ships native code for both sm_86 (3090) and sm_120 (5060 Ti). It includes no flash-attn and falls back to xformers or SDPA. Licences: the core package is Apache-2.0 and Studio is AGPL-3.0. unsloth-zoo is declared LGPL-3.0-or-later on PyPI, but most of its modules, including the CPU and MLX backends, carry AGPL-3.0 headers.


**evidence:**

[primary] The README on main says 'We support Multi GPU setups, NVIDIA, AMD, Intel GPUs, CPUs and the Vulkan backend' and that Unsloth 'Supports ... LoRA, QLoRA, full fine tuning, pretraining, RL, GRPO, DPO, and FP8'. It lists the unsloth/unsloth image (ports 8000/8888), the :core tag for notebooks and unsloth/unsloth-rocm for AMD. CPU training is in the released code, not just on main: in the 2026.11.13 wheels, device_type.py in both unsloth and unsloth_zoo says 'CPU training is the fallback unless disabled' (UNSLOTH_DISABLE_CPU_FALLBACK=1 disables it; UNSLOTH_FORCE_CPU=1 forces it). The unsloth_zoo/cpu/ package (trainer, loader, bitsandbytes CPU QLoRA) is absent in 2026.9.9 and present in 2026.11.1. unsloth_zoo/mlx/ includes trainer, grpo, preference and distill modules. docker/Dockerfile: CUDA 12.8.1, Ubuntu 24.04, Python 3.12, torch==2.11.0 cu128 wheels with native SASS for 'sm_70 sm_75 sm_80 sm_86 sm_90 sm_100 sm_120', TORCH_CUDA_ARCH_LIST '7.5;8.0;8.6;8.9;9.0;10.0;12.0+PTX', the note 'No flash-attn ... Unsloth falls back to xformers/SDPA', and vLLM installed from the nightly index for GRPO. loader.py: the FORCE_FLOAT32 list holds embedding_gemma2, gemma4, glm4_moe, gpt_oss, qwen3_5 and qwen3_moe; this matters only on fp16-only GPUs, not on a 3090 or 5060 Ti. VLLM_UNSUPPORTED_MODEL_TYPES=('gpt_oss',) means gpt-oss gets no shared-weight vLLM fast path. _utils.py: get_statistics() downloads a README from the HF Hub unless UNSLOTH_DISABLE_STATISTICS, HF_HUB_OFFLINE or TRANSFORMERS_OFFLINE is set, and has_internet() probes 8.8.8.8:53. Licences: PyPI declares unsloth-zoo LGPL-3.0-or-later, but the 2026.11.13 wheel ships both LICENSE (LGPL-3.0) and COPYING (AGPL-3.0), and 175 .py files carry AGPL-3.0 headers against 73 with LGPL. 'Best fit' and 'day-0' are judgments or marketing; the unsloth.ai docs were unreachable from this session.


**sources:**

- https://raw.githubusercontent.com/unslothai/unsloth/main/README.md
- https://raw.githubusercontent.com/unslothai/unsloth/main/docker/Dockerfile
- https://raw.githubusercontent.com/unslothai/unsloth/main/unsloth/device_type.py
- https://raw.githubusercontent.com/unslothai/unsloth-zoo/main/unsloth_zoo/device_type.py
- https://raw.githubusercontent.com/unslothai/unsloth/main/unsloth/models/loader.py
- https://raw.githubusercontent.com/unslothai/unsloth/main/unsloth/models/_utils.py
- https://pypi.org/project/unsloth-zoo/2026.11.13/
- https://pypi.org/project/unsloth/2026.11.13/
- https://raw.githubusercontent.com/unslothai/notebooks/main/README.md


### 3. Dense-model SFT VRAM: a 16GB card fits about 4B with bf16 LoRA, or 8-14B with QLoRA. A 24GB card fits about 9B with bf16 LoRA (tight), 14B QLoRA comfortably, an...

- **claim:** Dense-model SFT VRAM: a 16GB card fits about 4B with bf16 LoRA, or 8-14B with QLoRA. A 24GB card fits about 9B with bf16 LoRA (tight), 14B QLoRA comfortably, and gpt-oss-20b QLoRA with Unsloth. 27B+ dense is not practical on 24GB. For the Qwen3.5 family Unsloth recommends bf16 LoRA and advises against QLoRA.
- **verdict:** corrected

**corrected_claim:**

A 16GB card fits about 4B with bf16 LoRA (Qwen3.5-4B measured about 9.6 GiB peak) and 8-14B with QLoRA at modest context. A 24GB card fits about 9B with bf16 LoRA (tight), 14B QLoRA comfortably, and gpt-oss-20b QLoRA (about 13 GiB at 1k context, measured under the older transformers-4.x layout). 27-31B dense QLoRA is borderline rather than impractical. Gemma-4-31B QLoRA measured 21.4 GiB peak, which fits with about 2 GiB to spare. Qwen3.5/3.6/3.8-27B measured about 23.7 GiB reserved at 1k context, and Unsloth requires 28 GB or more in total, so it is not reliable on one 24GB card. It does work across 2x3090 by splitting layers, or with Unsloth's block-swap offload at a speed cost. Unsloth's Qwen3.5 notebooks use bf16 LoRA, but its own Qwen3.8-27B notebook (also qwen3_5 architecture) loads in 4-bit, so the advice to avoid QLoRA for the Qwen3.5 family is not applied consistently.


**evidence:**

[primary: executed outputs in Unsloth's notebooks] On a 16GB T4: Qwen3.5-4B 16-bit LoRA peaked at 9.65 GB reserved; Gemma-4-E4B QLoRA at 10.7 GB; Gemma-4-E2B 16-bit LoRA at 10.8 GB. Gemma-4-31B QLoRA (A100-40GB, Unsloth 2026.4.4, max_seq_length 8192, batch 1 x grad-accum 4): 18.57 GB after load, 21.43 GB peak. Qwen3.8-27B QLoRA (qwen3_5 architecture, r=8, max_seq 1024): '18.80 GiB of weights resident ... 23.71 GiB peak reserved'; the notebook asserts 28 GB or more in total and says 'One T4 cannot hold this in 4-bit; Kaggle gives you two.' Qwen3.5-27B bf16 LoRA on an A100-80GB: 51.2 GB reserved after load. gpt-oss-20b QLoRA on a T4 (Unsloth 2025.8.5, transformers 4.56): 12.98 GB peak at max_seq 1024. The Qwen3.5 notebooks set load_in_4bit=False ('Switching to 16bit LoRA'), and loader.py notes that 'Unsloth loads 4bit by default'. Axolotl examples: Qwen3.5-27B QLoRA about 47 GiB; gpt-oss-20b LoRA on 1x48GB about 44 GiB. LLaMA-Factory's estimates: 4-bit QLoRA 7B 6GB, 14B 12GB, 30B 24GB; 16-bit LoRA 7B 16GB, 14B 32GB, 30B 64GB. Release dates from the Qwen README: Qwen3.5-0.8B/2B/4B/9B 2026-03-02; Qwen3.5-27B/35B-A3B/122B-A10B 2026-02-24; Qwen3.6-35B-A3B 2026-04-16; Qwen3.6-27B 2026-04-22; Qwen3.8-27B 2026-08-14 (the smallest Qwen3.8). Not re-checked because the docs host was unreachable: Unsloth's minimum-VRAM table and the Qwen3.5 guide's 'QLoRA not recommended' quote.


**sources:**

- https://raw.githubusercontent.com/unslothai/notebooks/main/nb/Qwen3.8_(27B)-Conversational.ipynb
- https://raw.githubusercontent.com/unslothai/notebooks/main/nb/Gemma4_(31B)-Text.ipynb
- https://raw.githubusercontent.com/unslothai/notebooks/main/nb/Qwen3_5_(4B)_Vision.ipynb
- https://raw.githubusercontent.com/unslothai/notebooks/main/nb/Qwen_3_5_27B_A100(80GB).ipynb
- https://raw.githubusercontent.com/unslothai/notebooks/main/nb/gpt-oss-(20B)-Fine-tuning.ipynb
- https://raw.githubusercontent.com/unslothai/notebooks/main/nb/Gemma4_(E4B)-Text.ipynb
- https://raw.githubusercontent.com/axolotl-ai-cloud/axolotl/main/examples/qwen3.5/README.md
- https://raw.githubusercontent.com/axolotl-ai-cloud/axolotl/main/examples/gpt-oss/README.md
- https://raw.githubusercontent.com/hiyouga/LLaMA-Factory/main/README.md
- https://raw.githubusercontent.com/QwenLM/Qwen3.5/main/README.md


### 4. 30B-class MoE models (Qwen3-30B-A3B, Qwen3.5/3.6-35B-A3B, GLM-4.7-Flash) cannot be nightly-trained reliably on a 24GB GPU in Dec 2026, and not at all on 16GB. I...

- **claim:** 30B-class MoE models (Qwen3-30B-A3B, Qwen3.5/3.6-35B-A3B, GLM-4.7-Flash) cannot be nightly-trained reliably on a 24GB GPU in Dec 2026, and not at all on 16GB. In transformers v5 the experts are fused 3D parameters that stock bitsandbytes 4-bit loading leaves in bf16. Workarounds peak around 24-27 GiB. The old Unsloth figure of 17.5GB for Qwen3-30B-A3B applies only to the legacy transformers<5 layout.
- **verdict:** corrected

**corrected_claim:**

Stock transformers v5 with bitsandbytes leaves the fused 3D MoE experts in bf16, so 30B-class MoE QLoRA needs special loaders. Axolotl's quantize_moe_experts gets GLM-4.7-Flash down to about 23-24 GiB (no expert LoRA), just above what a 24GB card has free. Unsloth's official 30B-class MoE notebooks still use bf16 LoRA on 80GB GPUs, without vLLM rollouts. Unsloth's 4-bit MoE support is no longer limited to transformers<5, though: since unsloth-zoo 2026.7.1 it quantizes v5 expert parameters to NF4, and 2026.11.x adds fused NF4 grouped GEMMs, block-swap offload of layers to host RAM, and GGUF-packed training for qwen3moe/qwen35moe. Treat nightly training of a 30B-A3B model on one 24GB card as unproven and experimental, not impossible. On 16GB it is infeasible without host-RAM offload. Plan MoE training for the 2-GPU tier, or skip it.


**evidence:**

[primary] The mechanism is confirmed. In transformers main modeling_qwen3_moe.py, Qwen3MoeExperts defines gate_up_proj and down_proj as nn.Parameter tensors of shape (num_experts, ...), and integrations/bitsandbytes.py replace_with_bnb_linear swaps only Conv1D or nn.Linear modules. bitsandbytes main exports no expert class from nn/__init__.py; its latest release is 0.50.2 (2026-08-27). Axolotl's expert_quantization.qmd states: 'Transformers v5 changed MoE expert layers ... bitsandbytes can no longer quantize them'. quantize_moe_experts cuts GLM-4.7-Flash QLoRA from about 127 GiB to about 23 GiB; the GLM-4.7-Flash example measures about 24 GiB without expert LoRA and about 34 GiB with it, on 1x48GB. Unsloth's notebooks for Qwen3-30B-A3B-Instruct-2507, Qwen3.5-35B-A3B and Qwen3.6-35B-A3B all use load_in_4bit=False on an A100-80GB with fast_inference=False ('Not supported for MoE (yet!)'). Gemma-4-26B-A4B QLoRA (Unsloth 2026.4.4, transformers 5.5.0) reserved 46.4 GB after load and peaked at 49.0 GB. Under the legacy transformers 4.56 layout, ERNIE-4.5-21B-A3B QLoRA peaked at 16.8 GB on an L4. The stale part: the unsloth-zoo wheels contain moe_utils_bnb4bit.py ('bitsandbytes 4-bit support for transformers v5 MoE expert parameters') from 2026.7.1 on (it is absent in 2026.6.1); moe_nf4_grouped.py ('no dense expert stack is ever allocated') by 2026.11.1; block_swap.py from 2026.10.1; and GGUF-packed qwen3moe/qwen35moe training in 2026.11.13. moe_grouped_modulelist.py is indeed labelled 'for transformers < 5', but it is not the only 4-bit MoE path. No primary measurement shows a 30B-A3B model fitting 24GB on these new paths. The 26.88 GB community figure and Unsloth's faster-MoE page could not be checked because github.com and unsloth.ai were unreachable.


**sources:**

- https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/models/qwen3_moe/modeling_qwen3_moe.py
- https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/integrations/bitsandbytes.py
- https://raw.githubusercontent.com/bitsandbytes-foundation/bitsandbytes/main/bitsandbytes/nn/__init__.py
- https://raw.githubusercontent.com/axolotl-ai-cloud/axolotl/main/docs/expert_quantization.qmd
- https://raw.githubusercontent.com/axolotl-ai-cloud/axolotl/main/examples/glm47-flash/README.md
- https://raw.githubusercontent.com/unslothai/notebooks/main/nb/Qwen3_MoE.ipynb
- https://raw.githubusercontent.com/unslothai/notebooks/main/nb/Qwen3_6_MoE.ipynb
- https://raw.githubusercontent.com/unslothai/notebooks/main/nb/Gemma4_(26B_A4B)-Text.ipynb
- https://raw.githubusercontent.com/unslothai/notebooks/main/nb/ERNIE_4_5_21B_A3B_PT-Conversational.ipynb
- https://pypi.org/project/unsloth-zoo/#history


### 5. Estimated QLoRA/LoRA SFT throughput on an RTX 3090 with Unsloth-class kernels, packing and gradient checkpointing: about 400-650 tok/s at 8-9B, 800-1,300 at 4B,...

- **claim:** Estimated QLoRA/LoRA SFT throughput on an RTX 3090 with Unsloth-class kernels, packing and gradient checkpointing: about 400-650 tok/s at 8-9B, 800-1,300 at 4B, 250-350 at 14B, 1,500-4,000 at 1-2B; 2,000-10,000 short examples (~300 tokens) fit a 2-4 h window up to ~9B, 14B borderline; RTX 5060 Ti has ~half the bandwidth (448 vs 936 GB/s) and ~0.6-0.7x the compute. Derived estimates, not measurements.
- **verdict:** unverifiable
- **corrected_claim:** Estimated QLoRA/LoRA SFT throughput on an RTX 3090 with Unsloth-class kernels, packing and gradient checkpointing: about 400-650 tok/s at 8-9B, 800-1,300 at 4B, 250-350 at 14B, 1,500-4,000 at 1-2B; 2,000-10,000 short examples (~300 tokens) fit a 2-4 h window up to ~9B, 14B borderline; RTX 5060 Ti has ~half the bandwidth (448 vs 936 GB/s) and ~0.6-0.7x the compute. Derived estimates, not measurements.

**evidence:**

I found no primary RTX 3090 or 5060 Ti fine-tuning throughput benchmark. The NVIDIA spec pages and the GA102 whitepaper could not be reached from this session. From memory, not re-checked: the RTX 3090 does 71 dense TFLOPS BF16/FP16 tensor with FP32 accumulate and has 936 GB/s of bandwidth; the 5060 Ti has 448 GB/s, and its roughly 47 dense TFLOPS (derived from 759 sparse FP4 AI TOPS) is about 0.67x a 3090. The 6N FLOPs-per-token reasoning is correct: forward, input-gradient backward and checkpoint recompute, with no gradients for frozen weights. The window arithmetic also checks out (3.0M tokens at 450 tok/s is 1.85 h). Two primary caveats. First, Unsloth's GGUF-packed notebook shows 4-bit packed weights taking about 21 s per step against about 10.5 s for 16-bit on a T4, so QLoRA can run well below bf16 LoRA throughput at the same model size. Second, TRL packing needs FlashAttention-class kernels: the Unsloth image ships none, while kernels-community/flash-attn2 builds for compute capabilities 8.0, 9.0, 10.0 and 12.0. Treat these numbers as planning ranges and measure them on the real card before fixing a schedule.


**sources:**

- https://raw.githubusercontent.com/unslothai/notebooks/main/nb/Qwen3.5_(4B)-GGUF_Conversational.ipynb
- https://raw.githubusercontent.com/huggingface/trl/main/docs/source/reducing_memory_usage.md
- https://raw.githubusercontent.com/huggingface/kernels-community/main/flash-attn2/build.toml
- https://raw.githubusercontent.com/unslothai/unsloth/main/docker/Dockerfile
- https://images.nvidia.com/aem-dam/en-zz/Solutions/geforce/ampere/pdf/NVIDIA-ampere-GA102-GPU-Architecture-Whitepaper-V1.pdf (unreachable; memory)


### 6. GRPO on one 24GB card works for 1.5-4B models but costs tens of seconds per step because rollouts dominate; a 2-4 h night yields only ~100-300 steps (~200-600 p...

- **claim:** GRPO on one 24GB card works for 1.5-4B models but costs tens of seconds per step because rollouts dominate; a 2-4 h night yields only ~100-300 steps (~200-600 prompts at 8 samples) on a 3090, so GRPO suits narrow, verifiable practice tasks rather than broad learning.
- **verdict:** confirmed
- **corrected_claim:** GRPO on one 24GB card works for 1.5-4B models but costs tens of seconds per step because rollouts dominate; a 2-4 h night yields only ~100-300 steps (~200-600 prompts at 8 samples) on a 3090, so GRPO suits narrow, verifiable practice tasks rather than broad learning.

**evidence:**

[primary: measured outputs in Unsloth's notebooks, 16GB T4] Qwen3-4B GRPO with vLLM fast_inference, LoRA r=32 16-bit, 4 generations, max_seq 2048: 100 steps in 2:54:46, about 105 s per step. Qwen3.5-4B vision GRPO with 2 generations: 60 steps in 1:20:25, about 80 s per step. gpt-oss-20b QLoRA GRPO with 2 generations, max_seq 768: 100 steps in 12:44:02, about 7.6 min per step; gpt-oss cannot use Unsloth's shared-weight vLLM path. If a 3090 is about 2.5-3x a T4 (my estimate from the bandwidth ratio), a 4B model with long completions takes about 30-40 s per step, or about 180-480 steps in 2-4 h. That is consistent with the claim. [secondary: single-author repos] llm-rlvr-grpo trained Qwen2.5-1.5B with TRL 0.19.1, LoRA r=32 and HF generate (2 prompts x 8 completions, 512 tokens): 1,500 steps in 11 h 08 m on a 4090 (about 27 s per step), +4.04 +/- 0.61 on GSM8K, with the sampled gain flat after about 600 steps. ForgeLoopGRPO trained Qwen3.5-4B with 8 x 2,048-token generations: about 16.5 h per 1,000 steps on a 4090, using about 12 GB for vLLM and 9 GB for training, swapped. Step time scales with completion length and with the generation engine. Short verifiable answers (256 tokens or fewer) with vLLM rollouts should allow several times more steps per night, and AsyncGRPO overlaps generation with training on the 2-GPU tier. Not verified: verl PR #8405 and Unsloth's '1 GB per 1B parameters' rule (hosts unreachable).


**sources:**

- https://raw.githubusercontent.com/unslothai/notebooks/main/nb/Qwen3_(4B)-GRPO.ipynb
- https://raw.githubusercontent.com/unslothai/notebooks/main/nb/Qwen3_5_(4B)_Vision_GRPO.ipynb
- https://raw.githubusercontent.com/unslothai/notebooks/main/nb/gpt-oss-(20B)-GRPO.ipynb
- https://raw.githubusercontent.com/d4wnchen-jpg/llm-rlvr-grpo/main/README.md
- https://raw.githubusercontent.com/RealRaven/ForgeLoopGRPO/main/README.md
- https://raw.githubusercontent.com/unslothai/unsloth/main/unsloth/models/loader.py
- https://raw.githubusercontent.com/huggingface/trl/main/trl/trainer/grpo_config.py


### 7. Training and inference can share one GPU only with explicit memory controls. vLLM by default claims essentially all free VRAM, so single-GPU tiers should unload...

- **claim:** Training and inference can share one GPU only with explicit memory controls. vLLM by default claims essentially all free VRAM, so single-GPU tiers should unload or put inference to sleep before training. Unload controls exist in Ollama (keep_alive 0 or ollama stop), llama-server router mode (/models/unload) and vLLM sleep mode. Two-GPU setups can split work with CUDA_VISIBLE_DEVICES.
- **verdict:** confirmed
- **corrected_claim:** Training and inference can share one GPU only with explicit memory controls. vLLM by default claims essentially all free VRAM, so single-GPU tiers should unload or put inference to sleep before training. Unload controls exist in Ollama (keep_alive 0 or ollama stop), llama-server router mode (/models/unload) and vLLM sleep mode. Two-GPU setups can split work with CUDA_VISIBLE_DEVICES.

**evidence:**

[primary] vLLM config/cache.py, on main and at tag v0.34.0 (released 2026-11-16): gpu_memory_utilization defaults to None. That resolves to 1.0 when enable_extensible_kv_cache is on (the default on CUDA and ROCm, with the cache sized from memory actually free after CUDA-graph capture), and to 0.92 otherwise. The docstring says to set it when 'other processes sharing the GPU (including ones that allocate after vLLM has started)'. Tag v0.33.0 used a fixed 0.92 default. sleep_mode.md: level 1 offloads weights to CPU RAM and discards the KV cache (it warns to have enough CPU memory); level 2 discards the weights; 'releasing up to 90%+'. The HTTP endpoints /sleep, /wake_up and /is_sleeping are 'only available when passing VLLM_SERVER_DEV_MODE=1' together with --enable-sleep-mode. Ollama faq.mdx: models stay loaded for 5 minutes by default; 'ollama stop' or keep_alive 0 unloads; OLLAMA_MAX_LOADED_MODELS defaults to '3 * the number of GPUs or 3 for CPU inference'. llama-server README, router mode: POST /models/load and /models/unload; --models-max defaults to 4; --models-memory-margin N (default 0, disabled) unloads least-recently-used models to keep N MiB free; --sleep-idle-seconds (default -1, disabled) unloads the model and KV cache after idle time. TRL: colocate is the default vllm_mode, but only once use_vllm=True; vllm_gpu_memory_utilization defaults to 0.3; vllm_enable_sleep_mode is available. The AsyncGRPO README serves on GPU 0 and trains on GPU 1. unsloth-zoo 2026.11.13 implements UNSLOTH_VLLM_STANDBY, which requires expandable_segments to be off; the 0.95 figure comes from Unsloth's docs and was not re-checked.


**sources:**

- https://raw.githubusercontent.com/vllm-project/vllm/main/vllm/config/cache.py
- https://raw.githubusercontent.com/vllm-project/vllm/v0.34.0/vllm/config/cache.py
- https://raw.githubusercontent.com/vllm-project/vllm/v0.33.0/vllm/config/cache.py
- https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/sleep_mode.md
- https://raw.githubusercontent.com/ollama/ollama/main/docs/faq.mdx
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/README.md
- https://raw.githubusercontent.com/huggingface/trl/main/docs/source/vllm_integration.md
- https://raw.githubusercontent.com/huggingface/trl/main/trl/trainer/grpo_config.py


### 8. Ollama's current code rejects LoRA adapters and does not quantize on import. Nightly adapters must therefore be merged, converted to GGUF and quantized with lla...

- **claim:** Ollama's current code rejects LoRA adapters and does not quantize on import. Nightly adapters must therefore be merged, converted to GGUF and quantized with llama.cpp before 'ollama create', unless serving moves to llama-server or vLLM. llama-server serves GGUF LoRA adapters with a per-request scale (loaded only at startup). vLLM can load and unload PEFT adapters at runtime.
- **verdict:** corrected

**corrected_claim:**

Ollama main, and every tag from v0.34.1 on (v0.34.0 still had adapters), rejects LoRA adapters with HTTP 400 'LoRA adapters are no longer supported'. That includes GGUF files of kind 'adapter', and ADAPTER is gone from the Modelfile docs. Ollama does not quantize GGUF imports, so quantize first with llama-quantize. Safetensors imports, however, go through its MLX runtime and accept create-time quantization to int4, int8, nvfp4, mxfp4 or mxfp8, if the architecture is supported. So nightly adapters must be merged and then either converted to GGUF and quantized with llama.cpp, or imported as merged safetensors with --quantize. The alternative is to serve from llama-server or vLLM. llama-server loads GGUF LoRA adapters only at startup (--lora, --lora-scaled, --lora-init-without-apply). At runtime it can change only their scales, through POST /lora-adapters or a per-request lora [{id, scale}] field, and requests with different LoRA configurations are not batched together. vLLM loads and unloads PEFT adapters at runtime (/v1/load_lora_adapter and /v1/unload_lora_adapter, with load_inplace=True for hot swaps) when VLLM_ALLOW_RUNTIME_LORA_UPDATING=True is set, or through a LoRAResolver plugin. max_lora_rank defaults to 16 and must be one of 1, 8, 16, 32, 64, 128, 256, 320 or 512; max_loras defaults to 1.


**evidence:**

[primary] Ollama server/create.go on main: errAdaptersUnsupported ('LoRA adapters are no longer supported') is returned as HTTP 400 for adapter requests and in the GGUF adapter path. The string is absent at tag v0.34.0, where the adapter code is still present, and present at v0.34.1, v0.35.0 and v0.40.0. validateCreateOptions says 'create-time quantization is only supported for safetensors imports; quantize GGUF models with llama.cpp tools before importing'. Safetensors creation goes through mlxrunner, which has a CUDA load path, and accepts 'int4, int8, nvfp4, mxfp4, mxfp8'. import.mdx: 'Ollama does not quantize GGUF models during import'. modelfile.mdx has no ADAPTER instruction. llama.cpp: convert_lora_to_gguf.py exists. The server README says adapters are added 'using --lora when starting the server'; POST /lora-adapters sets scales only; and 'requests with different LoRA configurations will not be batched together'. vLLM lora.md covers the runtime load/unload endpoints, the runtime-updating flag (flagged as a security risk outside isolated environments), load_inplace and lora_filesystem_resolver. vllm/config/lora.py: MaxLoRARanks = Literal[1, 8, 16, 32, 64, 128, 256, 320, 512] with a default of 16, and max_loras=1. Axolotl export.qmd: export refuses adapter-only directories (run merge-lora first), pre-quantized checkpoints need --dequant, and vLLM's GGUF loader is 'experimental and slower'.


**sources:**

- https://raw.githubusercontent.com/ollama/ollama/main/server/create.go
- https://raw.githubusercontent.com/ollama/ollama/v0.34.0/server/create.go
- https://raw.githubusercontent.com/ollama/ollama/v0.34.1/server/create.go
- https://raw.githubusercontent.com/ollama/ollama/main/docs/import.mdx
- https://raw.githubusercontent.com/ollama/ollama/main/docs/modelfile.mdx
- https://raw.githubusercontent.com/ollama/ollama/main/mlxrunner/runner.go
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/convert_lora_to_gguf.py
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/README.md
- https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/lora.md
- https://raw.githubusercontent.com/vllm-project/vllm/main/vllm/config/lora.py
- https://raw.githubusercontent.com/axolotl-ai-cloud/axolotl/main/docs/export.qmd


### 9. CPU-only training for the infant phase is feasible only for ~0.5-1B models (~20-60 min per 1k short examples at 0.5B, 1-3 h at 1.5B on an 8-16-core desktop). Us...

- **claim:** CPU-only training for the infant phase is feasible only for ~0.5-1B models (~20-60 min per 1k short examples at 0.5B, 1-3 h at 1.5B on an 8-16-core desktop). Use the HF Trainer with use_cpu because Unsloth does not train on CPU and llama.cpp's finetune is still WIP. GRPO on CPU is toy-only. Timings are rough extrapolations from a single 2-core run.
- **verdict:** corrected

**corrected_claim:**

CPU-only training in the infant phase is realistic only for models of about 0.5-1.5B. The per-1k-example timings are unmeasured extrapolations from one 2-core data point. Unsloth now trains on CPU (an automatic fallback since unsloth-zoo 2026.11.1, built on stock transformers, PEFT and TRL with a CPU dtype policy, fused AdamW and bitsandbytes CPU QLoRA), so the infant phase can use the same Unsloth code path as the GPU tiers, or a plain HF Trainer with use_cpu=True. Use bf16 only if the CPU has AMX, AVX512-BF16 or Arm BF16; otherwise bf16 is emulated and several times slower than fp32. llama.cpp's finetune is still WIP (FP32 only, about 24 GB for Llama 3.2 1B). Qwen3.5's Gated DeltaNet layers fall back to a pure-torch path on CPU, so a standard-attention small model will likely train faster. GRPO on CPU is toy-only.


**evidence:**

[primary] transformers cpu.md: set bf16=True and use_cpu=True; bf16 applies to 'CPUs with bf16 support, such as recent Intel and AMD processors'; also covers OMP_NUM_THREADS and preloading tcmalloc and libiomp5. unsloth_zoo/cpu/__init__.py in the 2026.11.13 wheel: 'CPU training backend, used only when torch sees no accelerator or UNSLOTH_FORCE_CPU=1: stock transformers/PEFT/TRL with CPU dtype policy, bitsandbytes CPU QLoRA and chunked CE'. cpu/trainer.py replaces 8-bit and paged optimizers with adamw_torch_fused and switches bf16 off when the CPU lacks support ('emulated and several times slower'). llama.cpp examples/training/README.md: 'technically functional (for FP32 models and limited hardware setups) but ... very much WIP'; Llama 3.2 1B 'seems to work with 24 GB of memory'; flash attention is disabled during training. [secondary: one run] evanward1/tool-use-lora: Qwen2.5-0.5B-Instruct in bf16, LoRA r=16 on all attention and MLP projections, 240 episodes, 1 epoch (30 optimizer steps), 19.7 min on 2 CPU cores with 2 GB RAM, using a hand-written loop that computes logits only at supervised positions. In transformers' qwen3_5 model, torch_chunk_gated_delta_rule carries use_kernel_func_from_hub_with_fallback('chunk_gated_delta_rule','fla'), so without FLA kernels it runs the pure-torch path. My own FLOP estimate (6N per token at about 0.5-1 effective TFLOPS on a 16-core desktop) gives about 15-30 min per 300k tokens at 0.5B and about 0.75-1.5 h at 1.5B, consistent with the claimed ranges.


**sources:**

- https://raw.githubusercontent.com/huggingface/transformers/main/docs/source/en/cpu.md
- https://pypi.org/project/unsloth-zoo/2026.11.13/
- https://raw.githubusercontent.com/unslothai/unsloth-zoo/main/unsloth_zoo/device_type.py
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/examples/training/README.md
- https://raw.githubusercontent.com/evanward1/tool-use-lora/main/README.md
- https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/models/qwen3_5/modeling_qwen3_5.py



## missed_points

- (load-bearing; primary) Unsloth now trains on CPU and on Apple Silicon. The released unsloth-zoo 2026.11.13 wheel contains unsloth_zoo/cpu/ (trainer, loader, QLoRA through bitsandbytes on CPU), which first appears in 2026.11.1, and unsloth_zoo/mlx/ (trainer, grpo, preference, distill). The infant phase on the user's current PC can therefore use the same Unsloth code path as the GPU tiers. Sources: https://pypi.org/project/unsloth-zoo/2026.11.13/ and https://raw.githubusercontent.com/unslothai/unsloth/main/unsloth/device_type.py
- (load-bearing; primary; very new) Unsloth can train LoRA directly on a GGUF file (gguf_packed=True). The kernels are present in unsloth-zoo 2026.11.13 but absent in 2026.11.9. Training then targets the same Q4_K_M weights llama.cpp serves: Qwen3.5-4B holds about 3.3-3.5 GB of weights and peaks around 8.4 GB on a T4, but steps take about 21 s against 10.5 s for 16-bit. Supported: qwen35, qwen35moe and lfm2 (with transformers>=5.18), plus llama, mistral, qwen2, qwen3, qwen2moe, qwen3moe, gemma2 and gemma3. Gemma 4 is not supported. This removes the train/serve quantization mismatch, but treat it as experimental. Sources: https://raw.githubusercontent.com/unslothai/notebooks/main/nb/Qwen3.5_(4B)-GGUF_Conversational.ipynb and https://pypi.org/project/unsloth/2026.11.13/ (unsloth/models/gguf_packed_archs.py)
- (load-bearing; primary) Two Unsloth features loosen the VRAM ceilings in claims 3 and 4. Block swap (unsloth-zoo 2026.10.1+, offload_layers / block_swap_layers) keeps frozen decoder layers in pinned host RAM, with a disk tier behind it, so models larger than VRAM can train at a speed cost; this competes for the 64 GB system RAM. Multi-GPU device_map planning splits Qwen3.8-27B QLoRA across two cards (28 GB total needed), so the 2x3090 tier can grow to 27B-class models. Sources: https://pypi.org/project/unsloth-zoo/2026.11.13/ (block_swap.py, device_map_planner.py) and https://raw.githubusercontent.com/unslothai/notebooks/main/nb/Qwen3.8_(27B)-Conversational.ipynb
- (load-bearing; primary) Model choice for growth spurts. The smallest Qwen3.8 is 27B (released 2026-08-14), so the newest small Qwen models are still Qwen3.5 0.8B to 9B (2026-03-02). Gemma 4 E2B, E4B and 31B are alternatives: Gemma-4-31B QLoRA measured 21.4 GiB peak. But AsyncGRPO rejects Gemma 4 (head dim over 256) and gpt-oss (attention sinks). Unsloth cannot share vLLM weights for gpt-oss either; its gpt-oss-20b GRPO notebook took 12 h 44 m for 100 steps on a T4. Sources: https://raw.githubusercontent.com/QwenLM/Qwen3.5/main/README.md and https://raw.githubusercontent.com/huggingface/trl/main/docs/source/async_grpo_trainer.md
- (load-bearing; primary) Offline and privacy for a local-only brain. TRL sends a usage-stats ping every time a trainer is created (TRL version, trainer, architecture, GPU model); opt out with HF_HUB_DISABLE_TELEMETRY=1 or HF_HUB_OFFLINE=1. Unsloth downloads a stats README from the HF Hub and probes 8.8.8.8:53; disable with UNSLOTH_DISABLE_STATISTICS or HF_HUB_OFFLINE=1. AsyncGRPO and padding-free attention fetch kernels from the HF Hub at runtime through the kernels library. Pre-cache models and kernels, and run the training containers with the offline variables set. Sources: https://raw.githubusercontent.com/huggingface/trl/main/docs/source/usage_stats.md and https://raw.githubusercontent.com/unslothai/unsloth/main/unsloth/models/_utils.py
- (load-bearing; primary) vLLM 0.34.0 (2026-11-16) changed its memory default: with gpu_memory_utilization unset it now resolves to 1.0 under the default extensible KV cache, where 0.33.0 used 0.92. Any vLLM instance managed by the brainstem must set gpu_memory_utilization or kv_cache_memory_bytes explicitly, or it will starve the other GPU users. Source: https://raw.githubusercontent.com/vllm-project/vllm/v0.34.0/vllm/config/cache.py
- (load-bearing; primary doc summarizing Thinking Machines' 'LoRA Without Regret') Adapter sizing. Apply LoRA to all linear layers. RL needs only rank 1-32 (rank 1 matched full fine-tuning for GRPO). SFT at post-training scale needs about rank 256. LoRA learning rate is about 10x the full-fine-tuning rate, and effective batch size should stay under 32. So nightly RL adapters can be tiny and cheap to hot-swap, while consolidation adapters need a high rank, which in turn requires vLLM --max-lora-rank 256 (default 16) and more serving memory. Source: https://raw.githubusercontent.com/huggingface/trl/main/docs/source/lora_without_regret.md
- (load-bearing; primary) Forgetting and identity. TRL's experimental SDFTTrainer implements Self-Distillation Fine-Tuning (arXiv 2601.19897, 2026): on-policy self-distillation from demonstrations that 'substantially reduces catastrophic forgetting' compared with SFT and accumulates skills across sequential runs. It works with PEFT: the 'base' teacher is the model with the adapter disabled, and an EMA teacher can live in a separate adapter. It suits sleep-time consolidation better than plain SFT replay, but it costs rollout time. Separately, GRPO defaults to beta=0.0 (no KL anchor). With PEFT, beta>0 needs no extra reference-model memory, and when training continues from an existing adapter, TRL (with peft>=0.20) keeps a frozen 'ref' copy of it, which gives a KL anchor to yesterday's weights. Sources: https://raw.githubusercontent.com/huggingface/trl/main/docs/source/sdft_trainer.md and https://raw.githubusercontent.com/huggingface/trl/main/trl/trainer/grpo_trainer.py
- (primary) MoE plus PEFT bug. A TRL warning says that with transformers v5 and peft>=0.19.0,<0.22.0, LoRA target_modules skip the dense and shared-expert layers of MoE models, so only the routed experts train. Pin peft>=0.22.0 (released 2026-11-19) before any MoE training. Source: https://raw.githubusercontent.com/huggingface/trl/main/trl/trainer/grpo_trainer.py
- (load-bearing; primary) RAM budget for merges. Merging a LoRA into a 16-bit model needs the dequantized model in CPU RAM; Unsloth notes a merged Qwen3.8-27B is about 52 GB on disk and that the merge needs RAM to hold it. On a 64 GB host shared with about 20 containers and Postgres, a nightly merge plus GGUF conversion of a 27B model is infeasible; 9B and smaller (about 18 GB in bf16) is fine. vLLM sleep level 1 also parks weights in host RAM. This favours serving adapters unmerged (vLLM runtime LoRA, or llama-server --lora) or keeping small base models. Source: https://raw.githubusercontent.com/unslothai/notebooks/main/nb/Qwen3.8_(27B)-Conversational.ipynb
- (primary) Licensing. Despite PyPI's LGPL metadata, most of unsloth-zoo 2026.11.13 is AGPL-3.0: 175 files have AGPL headers against 73 LGPL, including the CPU and MLX backends and block swap. Studio is also AGPL. This does not matter for private homelab use, but it does if the brain is ever distributed or offered to others as a network service. Source: https://pypi.org/project/unsloth-zoo/2026.11.13/
- (primary + memory) Toolchain and driver alignment under Proxmox. The TRL image is built on CUDA 13.0.3; my recollection, not verified here, is that CUDA 13 needs an NVIDIA R580+ driver. The Unsloth image uses CUDA 12.8.1 with torch 2.11 cu128 and vLLM from the nightly index. Ollama needs driver 550+. Pick one host or VM driver new enough for every container. TRL needs Python>=3.11 and transformers 5.x supports 3.11+, so the project's Python 3.12 is fine. Sources: https://raw.githubusercontent.com/huggingface/trl/main/docker/trl/Dockerfile, https://raw.githubusercontent.com/unslothai/unsloth/main/docker/Dockerfile and https://raw.githubusercontent.com/ollama/ollama/main/docs/gpu.mdx
- (primary) Unsloth's from_pretrained loads in 4-bit by default ('Unsloth loads 4bit by default'), except for -bf16 repos, which load in 16-bit. Nightly scripts must set load_in_4bit and load_in_16bit explicitly so the precision does not change silently between runs. Source: https://raw.githubusercontent.com/unslothai/unsloth/main/unsloth/models/loader.py
- Verification gaps, not a stack fact: unsloth.ai docs, nvidia.com, huggingface.co and github.com web pages (issues and PRs) were unreachable from this session, and the shared web-search budget was used up. So the following could not be re-checked: Unsloth's minimum-VRAM table, the Qwen3.5 'QLoRA not recommended' quote, the faster-MoE page, the Standby 0.95 setting, the '1 GB per 1B parameters' GRPO rule, verl PR #8405, the experts4bit-qlora 26.88 GB figure, and the RTX 3090 and 5060 Ti spec numbers.

