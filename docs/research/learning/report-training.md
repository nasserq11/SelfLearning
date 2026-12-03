# Researcher report: Local fine-tuning stack and VRAM/time budgets for nightly self-training (2025-2026)

## topic

Local fine-tuning stack and VRAM/time budgets for nightly self-training (2025-2026)

## summary

As of 2026-12-02 the practical stack for Gestalt's nightly 'sleep' training is Unsloth (2026.11.13, fastest single-GPU LoRA/QLoRA/DPO/GRPO, Docker unsloth/unsloth) on top of TRL 1.x and PEFT 0.22. Axolotl 0.21.1 is a well-maintained alternative driven by YAML configs. LLaMA-Factory is lagging: its releases are slow and its prebuilt Docker image uses PyTorch 2.6/CUDA 12.4, which predates Blackwell support. On one 24GB RTX 3090, nightly LoRA comfortably fits dense models up to about 9B (Qwen3.5-9B needs at least 22GB for bf16 LoRA, and Unsloth advises against QLoRA for the whole Qwen3.5 family). It also fits 8-14B QLoRA for families that tolerate 4-bit, and gpt-oss-20b at about 14GB with Unsloth. Larger models do not fit reliably on 24GB: 27B+ dense, and 30B-class MoE, because transformers v5 stores experts as fused tensors that bitsandbytes cannot quantize, so MoE QLoRA workarounds peak around 24-27 GiB. A 16GB card realistically trains about 4B in bf16 LoRA, or 8-14B with QLoRA. My estimate is about 400-650 tokens/s for 8B LoRA on a 3090. At that rate, 2,000-10,000 short examples (about 300 tokens each) take roughly 0.3-1.9 h per epoch, so a 2-4 h window works for models up to about 9B with replay. GRPO is far costlier: real 24GB-class runs take about 27-59 s per step even on an RTX 4090, so expect about 100-300 steps per night on 1.5-4B models; keep it for narrow, verifiable skills. Single-GPU tiers should take turns: unload inference before training (Ollama keep_alive 0, llama-server router /models/unload, or vLLM sleep). Two-GPU setups can train on one card while serving on the other. A big 2026 change is that Ollama's current code rejects LoRA adapters. Each night must therefore merge, convert to GGUF, quantize with llama.cpp and re-import, or the brainstem must move to llama-server (GGUF LoRA with per-request scale) or vLLM (runtime LoRA loading). CPU-only training is only realistic for models of 1B or smaller, at roughly 0.5-2 h per 1k short examples using the HF Trainer with use_cpu; Unsloth does not train on CPU. The throughput figures are estimates I derived from compute math, not measurements. unsloth.ai, huggingface.co and arxiv.org were blocked in this session, so Unsloth's own VRAM figures were taken from search snippets and should be re-checked.

## findings

### 1. Current versions (2026-12-02): unsloth 2026.11.13, trl 1.19.0, peft 0.22.0, axolotl 0.21.1, llamafactory 0.9.5, transformers 5.25.1, vllm 0.34.0, torch 2.15.0, ...

- **claim:** Current versions (2026-12-02): unsloth 2026.11.13, trl 1.19.0, peft 0.22.0, axolotl 0.21.1, llamafactory 0.9.5, transformers 5.25.1, vllm 0.34.0, torch 2.15.0, bitsandbytes 0.50.2, lm-eval 0.4.13. All of them run on Python 3.12. Unsloth pins transformers<=5.17.0 and trl<=1.15.0, so an Unsloth image lags the newest TRL by about 4 minor versions.

**evidence:**

PyPI metadata: unsloth 2026.11.13 uploaded 2026-11-30, with 12 releases in Nov 2026 alone; its requires_dist has 'transformers ... <=5.17.0,>=4.52.4' (excluding 5.0.0 and 5.1.0) and 'trl ... <=1.15.0,>=0.18.2'. trl 1.0.0 was released 2026-03-30 and 1.19.0 on 2026-11-25 (roughly weekly minors), requires Python >=3.11. peft 0.22.0 2026-11-19. axolotl 0.21.1 2026-10-27, requires Python >=3.12. llamafactory 0.9.5 2026-05-30 (previous release 0.9.4 on 2025-12-31). transformers 5.0.0 2026-01-26. vllm 0.34.0 2026-11-16. lm-eval 0.4.13 2026-08-31. lighteval's last release is 0.13.0 (2025-11-24).


**sources:**

- https://pypi.org/project/unsloth/
- https://pypi.org/project/trl/
- https://pypi.org/project/peft/
- https://pypi.org/project/axolotl/
- https://pypi.org/project/llamafactory/
- https://pypi.org/project/transformers/
- https://pypi.org/project/vllm/
- https://pypi.org/project/lm-eval/
- https://pypi.org/project/lighteval/

- **source_quality:** primary
- **load_bearing:** False
- **confidence:** high

### 2. TRL 1.x stable trainers are SFT, DPO, GRPO, AsyncGRPO, KTO, RLOO, Reward and Distillation. ORPO, CPO, Online DPO, GKD, GOLD and SDFT live in trl.experimental. A...

- **claim:** TRL 1.x stable trainers are SFT, DPO, GRPO, AsyncGRPO, KTO, RLOO, Reward and Distillation. ORPO, CPO, Online DPO, GKD, GOLD and SDFT live in trl.experimental. AsyncGRPOTrainer needs a vLLM server on a different GPU from the trainer, so it is only usable on the 2-GPU tier.

**evidence:**

In the TRL docs table of contents, the Trainers section lists Async GRPO, Distillation, DPO, GRPO, KTO, Reward, RLOO and SFT; the Experimental section lists A2PO, CPO, GKD, GMPO, GOLD, Online DPO, ORPO, SDFT, SDPO and others. The README says AsyncGRPOTrainer graduated to stable and shows 'CUDA_VISIBLE_DEVICES=0 ... vllm serve' with the trainer on CUDA_VISIBLE_DEVICES=1. GRPOConfig defaults: num_generations=8, max_completion_length=512, learning_rate=1e-6, beta=0.0 (no reference model loaded), loss_type='dapo', vllm_gpu_memory_utilization=0.3 in colocate mode. Activation checkpointing is on by default in all trainers; SFT packing defaults to BFD; DPO padding_free is temporarily unavailable. The TRL Dockerfile uses nvidia/cuda:13.0.3 on Ubuntu 24.04 with Python 3.13 and installs trl[kernels,peft,vlm,vllm] plus vllm>=0.31.0.


**sources:**

- https://raw.githubusercontent.com/huggingface/trl/main/README.md
- https://raw.githubusercontent.com/huggingface/trl/main/docs/source/_toctree.yml
- https://raw.githubusercontent.com/huggingface/trl/main/trl/trainer/grpo_config.py
- https://raw.githubusercontent.com/huggingface/trl/main/docs/source/reducing_memory_usage.md
- https://raw.githubusercontent.com/huggingface/trl/main/docker/trl/Dockerfile

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 3. Unsloth is the best fit for single-GPU nightly training. It supports SFT, DPO, GRPO/GSPO, FP8 and full fine-tuning on NVIDIA (and Intel) GPUs, has day-0 support...

- **claim:** Unsloth is the best fit for single-GPU nightly training. It supports SFT, DPO, GRPO/GSPO, FP8 and full fine-tuning on NVIDIA (and Intel) GPUs, has day-0 support for Qwen3.5/3.6/3.8, Gemma 4, gpt-oss and Llama 3.x, and ships Docker images built for both the RTX 3090 and the RTX 5060 Ti. It does not train on CPU.

**evidence:**

README: Docker image unsloth/unsloth (Studio on ports 8000/8888); unsloth/unsloth:core for notebooks only; unsloth/unsloth-rocm for AMD. Notebooks exist for Qwen3.5-4B, Gemma 4 E2B, gpt-oss-20b (SFT and GRPO), Qwen3-4B GRPO, Llama 3.1 8B and Llama 3.2 1B/3B. docker/Dockerfile uses CUDA 12.8.1, Ubuntu 24.04, Python 3.12, TORCH_CUDA_ARCH_LIST '7.5;8.0;8.6;8.9;9.0;10.0;12.0+PTX' (sm_86 is the 3090, sm_120 the 5060 Ti). Licences: core Apache-2.0, Studio UI AGPL-3.0, unsloth-zoo LGPL-3.0-or-later per PyPI. The requirements page (seen via search snippet) lists training on NVIDIA RTX 30/40/50 and Intel GPUs; without a GPU only chat and data recipes work. The loader forces float32 on fp16-only GPUs for gemma4, qwen3_5 ('GDN layers produce NaN grad norms in float16'), gpt_oss and qwen3_moe. Unsloth downloads a stats README from the HF Hub unless UNSLOTH_DISABLE_STATISTICS is set.


**sources:**

- https://raw.githubusercontent.com/unslothai/unsloth/main/README.md
- https://raw.githubusercontent.com/unslothai/unsloth/main/docker/Dockerfile
- https://raw.githubusercontent.com/unslothai/unsloth/main/unsloth/models/loader.py
- https://raw.githubusercontent.com/unslothai/unsloth/main/unsloth/models/_utils.py
- https://pypi.org/project/unsloth-zoo/
- https://www.unsloth.ai/docs/get-started/fine-tuning-for-beginners/unsloth-requirements

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 4. Axolotl is mature and actively maintained (monthly releases, Docker axolotlai/axolotl:main-latest, GGUF export since Sep 2026, MoE expert quantization). LLaMA-F...

- **claim:** Axolotl is mature and actively maintained (monthly releases, Docker axolotlai/axolotl:main-latest, GGUF export since Sep 2026, MoE expert quantization). LLaMA-Factory supports the newest models in its templates, but its packaging is stale: the prebuilt Docker image is PyTorch 2.6.0 + CUDA 12.4 + Python 3.11, which predates Blackwell (sm_120) support.

**evidence:**

Axolotl README: requires an Ampere+ NVIDIA or AMD GPU, Python >=3.12 and PyTorch >=2.13 (install example uses torch 2.14.0 with cu130). Methods: LoRA, QLoRA, QAT, DPO/IPO/KTO/ORPO/SimPO, GRPO/GDPO. Recent changes: Gemma 4 and Qwen3.5 support (Mar-Apr 2026), Qwen3.6 and Qwen3.8-Flash-Next (Sep 2026), 'axolotl export' to GGUF (Sep 2026), and an expert-LoRA resume fix (Oct 2026). Telemetry is opt-out and on by default (AXOLOTL_DO_NOT_TRACK=1 disables it). LLaMA-Factory README: model table covers Qwen3.5 (0.8B-397B), Qwen3.6, Qwen3.8, Gemma 3/3n, GPT-OSS and Llama 3-3.3; methods include PPO/DPO/KTO/ORPO. Its changelog stops at 25/10/26 and its 'recommended' versions are stale (transformers 4.50.0, trl 0.9.6). docker/docker-cuda/Dockerfile.base is FROM pytorch/pytorch:2.6.0-cuda12.4-cudnn9-devel.


**sources:**

- https://raw.githubusercontent.com/axolotl-ai-cloud/axolotl/main/README.md
- https://raw.githubusercontent.com/hiyouga/LLaMA-Factory/main/README.md
- https://raw.githubusercontent.com/hiyouga/LLaMA-Factory/main/docker/docker-cuda/Dockerfile.base
- https://raw.githubusercontent.com/hiyouga/LLaMA-Factory/main/docker/docker-cuda/Dockerfile

- **source_quality:** primary
- **load_bearing:** False
- **confidence:** high

### 5. Dense-model SFT VRAM. A 16GB card fits about 4B with bf16 LoRA, or 8-14B with QLoRA. A 24GB card fits about 9B with bf16 LoRA (tight), 14B QLoRA comfortably, an...

- **claim:** Dense-model SFT VRAM. A 16GB card fits about 4B with bf16 LoRA, or 8-14B with QLoRA. A 24GB card fits about 9B with bf16 LoRA (tight), 14B QLoRA comfortably, and gpt-oss-20b QLoRA with Unsloth. 27B+ dense is not practical on 24GB. For the Qwen3.5 family Unsloth recommends bf16 LoRA and advises against QLoRA.

**evidence:**

Unsloth minimum-VRAM table (via search snippets and third-party copies, so these are minimums): QLoRA 3B 3.5GB, 7B 5GB, 8B 6GB, 14B 8.5GB, 70B 41GB; 16-bit LoRA 3B 8GB, 7B 19GB, 8B 22GB, 14B 33GB. Unsloth Qwen3.5 guide (bf16 LoRA): 0.8B 3GB, 2B 5GB, 4B 10GB, 9B 22GB, 27B 56GB, 35B-A3B 74GB; it says QLoRA is not recommended for Qwen3.5 'no matter MoE or dense, due to higher than normal quantization differences'. gpt-oss-20b: QLoRA 14GB (Unsloth recommends at least 16GB), BF16 LoRA 44GB. Gemma 4: E2B LoRA about 8-10GB, E4B about 10-17GB (translated pages disagree), 31B QLoRA 22GB, 26B-A4B LoRA over 40GB. Realistic peaks at default sequence and batch settings are much higher: Axolotl's Qwen3.5-27B QLoRA example peaks around 47 GiB and gpt-oss LoRA around 44 GiB. LLaMA-Factory's own estimate: 4-bit QLoRA 7B 6GB, 14B 12GB, 30B 24GB; 16-bit LoRA 7B 16GB, 14B 32GB, 30B 64GB. Model lineup from the Qwen README: Qwen3.5-0.8B/2B/4B/9B released 2026-03-02; 27B/35B-A3B/122B-A10B on 2026-02-24; Qwen3.6-35B-A3B on 2026-04-16 and 27B on 2026-04-22; Qwen3.8-27B on 2026-08-14 (the smallest Qwen3.8).


**sources:**

- https://unsloth.ai/docs/models/qwen3.5/fine-tune
- https://www.unsloth.ai/docs/get-started/fine-tuning-for-beginners/unsloth-requirements
- https://docs.vast.ai/examples/ai-ml-frameworks/unsloth-studio
- https://unsloth.ai/docs/models/gpt-oss-how-to-run-and-fine-tune/tutorial-how-to-fine-tune-gpt-oss
- https://unsloth.ai/docs/models/gemma-4/train
- https://raw.githubusercontent.com/axolotl-ai-cloud/axolotl/main/examples/qwen3.5/README.md
- https://raw.githubusercontent.com/axolotl-ai-cloud/axolotl/main/examples/gpt-oss/README.md
- https://raw.githubusercontent.com/hiyouga/LLaMA-Factory/main/README.md
- https://raw.githubusercontent.com/QwenLM/Qwen3.5/main/README.md

- **source_quality:** secondary
- **load_bearing:** True
- **confidence:** medium

### 6. 30B-class MoE models (Qwen3-30B-A3B, Qwen3.5/3.6-35B-A3B, GLM-4.7-Flash) cannot be nightly-trained reliably on a 24GB GPU in Dec 2026, and not at all on 16GB. I...

- **claim:** 30B-class MoE models (Qwen3-30B-A3B, Qwen3.5/3.6-35B-A3B, GLM-4.7-Flash) cannot be nightly-trained reliably on a 24GB GPU in Dec 2026, and not at all on 16GB. In transformers v5 the experts are fused 3D parameters that stock bitsandbytes 4-bit loading leaves in bf16. Workarounds peak around 24-27 GiB. The old Unsloth figure of 17.5GB for Qwen3-30B-A3B applies only to the legacy transformers<5 layout.

**evidence:**

transformers main: Qwen3MoeExperts defines gate_up_proj and down_proj as nn.Parameter(num_experts, ...), while replace_with_bnb_linear only swaps nn.Linear/Conv1D for Linear4bit. bitsandbytes main exports no Experts4bit class (PR #1965 is open). Axolotl docs: 'Transformers v5 changed MoE expert layers ... bitsandbytes can no longer quantize them'. Axolotl's quantize_moe_experts option cuts GLM-4.7-Flash QLoRA from about 127 GiB to about 23 GiB; its example measures about 24 GiB without expert LoRA and about 34 GiB with expert targets (on 48GB cards). A community benchmark measured a 26.88 GB peak for Qwen3-30B-A3B. Unsloth's faster-MoE page (Feb 2026) says MoE QLoRA is not recommended and gives Qwen3-30B-A3B 16-bit LoRA as 63GB. unsloth-zoo's grouped bnb-4bit MoE path is documented as 'for transformers < 5 (the nn.ModuleList expert layout)'.


**sources:**

- https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/models/qwen3_moe/modeling_qwen3_moe.py
- https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/integrations/bitsandbytes.py
- https://raw.githubusercontent.com/bitsandbytes-foundation/bitsandbytes/main/bitsandbytes/nn/__init__.py
- https://github.com/bitsandbytes-foundation/bitsandbytes/pull/1965
- https://raw.githubusercontent.com/axolotl-ai-cloud/axolotl/main/docs/expert_quantization.qmd
- https://raw.githubusercontent.com/axolotl-ai-cloud/axolotl/main/examples/glm47-flash/README.md
- https://raw.githubusercontent.com/unslothai/unsloth-zoo/main/unsloth_zoo/temporary_patches/moe_grouped_modulelist.py
- https://unsloth.ai/docs/basics/faster-moe
- https://github.com/pjordanandrsn/experts4bit-qlora/pull/896

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** medium

### 7. Estimated QLoRA/LoRA SFT throughput on an RTX 3090 with Unsloth-class kernels, packing and gradient checkpointing: about 400-650 tokens/s at 8-9B, 800-1,300 at ...

- **claim:** Estimated QLoRA/LoRA SFT throughput on an RTX 3090 with Unsloth-class kernels, packing and gradient checkpointing: about 400-650 tokens/s at 8-9B, 800-1,300 at 4B, 250-350 at 14B, and 1,500-4,000 at 1-2B. At these rates 2,000-10,000 short examples (about 300 tokens each) fit a 2-4 h window for models up to about 9B; 14B is borderline. These are derived estimates, not measurements.

**evidence:**

RTX 3090 peak dense BF16 tensor throughput (FP32 accumulate) is 71 TFLOPS (GA102 whitepaper; wccftech table). LoRA with gradient checkpointing costs about 6xN FLOPs per token: forward, input-gradient backward and recompute; frozen weights get no weight gradients. At 30-40% utilization that gives 8B about 450-600 tok/s. Secondary anchors: about 300-400 tok/s for 14B QLoRA on a 3090, about 6,500 tok/s for 8B QLoRA at 4k context on an H100, and 4,970 tok/s for Qwen2.5-1.5B LoRA on an L40S (about 12% utilization; small models are overhead-bound). No primary 3090 training benchmark was found. Window math: 0.6-3.0M tokens per epoch is about 0.3-1.9 h at 8B, 10-60 min at 4B, and 0.5-3.3 h at 14B. DPO/KTO cost about 2-3x SFT per example (two sequences plus reference log-probs). The RTX 5060 Ti has about half the memory bandwidth (448 vs 936 GB/s) and, by my estimate, about 0.6-0.7x the compute.


**sources:**

- https://images.nvidia.com/aem-dam/en-zz/Solutions/geforce/ampere/pdf/NVIDIA-ampere-GA102-GPU-Architecture-Whitepaper-V1.pdf
- https://wccftech.com/review/nvidia-geforce-rtx-3090-24-gb-ampere-founders-edition-review-a-true-bfgpu/2/
- https://insiderllm.com/guides/fine-tuning-local-lora-qlora/
- https://yobitel.com/knowledge-base/unsloth
- https://dev.to/runcrate/full-fine-tune-vs-lora-vs-qlora-on-one-l40s-qwen25-15b-memory-speed-and-held-out-loss-measured-1ibj

- **source_quality:** memory
- **load_bearing:** True
- **confidence:** medium

### 8. GRPO on one 24GB card works for 1.5-4B models but costs tens of seconds per step, because rollouts dominate. A 2-4 h night yields only about 100-300 steps (abou...

- **claim:** GRPO on one 24GB card works for 1.5-4B models but costs tens of seconds per step, because rollouts dominate. A 2-4 h night yields only about 100-300 steps (about 200-600 prompts at 8 samples each) on a 3090, so GRPO suits narrow, verifiable practice tasks rather than broad learning.

**evidence:**

Measured on an RTX 4090: Qwen2.5-1.5B-Instruct GRPO on GSM8K (TRL 0.19.1 GRPOTrainer, LoRA r=32, HF generate rather than vLLM, 2 prompts x 8 completions per step, 512 max tokens) ran 1,500 steps in 11 h 08 m (about 27 s/step). It gained +4.04 +/- 0.61 points, and sampled accuracy stopped improving after about 600 steps. ForgeLoopGRPO: Qwen3.5-4B with 8 x 2,048-token generations per step took about 59 s/step, 1,000 steps in about 16.5 h on a 4090, using about 12 GB VRAM for vLLM generation and about 9 GB for training (models swapped). A verl single-24GB LoRA GRPO recipe for 1.5B peaked at about 20 GB. Unsloth rule of thumb: QLoRA GRPO needs about 1 GB of VRAM per billion parameters, plus context. Unsloth's gpt-oss-20b GRPO fits in about 15 GB, but rollouts ran at about 21-30 tok/s in its 2025 docs (may be stale). My estimate is that a 3090 is about 1.3-1.8x slower per step than a 4090.


**sources:**

- https://raw.githubusercontent.com/d4wnchen-jpg/llm-rlvr-grpo/main/README.md
- https://raw.githubusercontent.com/RealRaven/ForgeLoopGRPO/main/README.md
- https://github.com/verl-project/verl/pull/8405
- https://unsloth.ai/docs/get-started/reinforcement-learning-rl-guide
- https://unsloth.ai/docs/models/gpt-oss-how-to-run-and-fine-tune/gpt-oss-reinforcement-learning
- https://raw.githubusercontent.com/huggingface/trl/main/trl/trainer/grpo_config.py

- **source_quality:** secondary
- **load_bearing:** True
- **confidence:** medium

### 9. Training and inference can share one GPU only with explicit memory controls. vLLM by default claims essentially all free VRAM, so single-GPU tiers should unload...

- **claim:** Training and inference can share one GPU only with explicit memory controls. vLLM by default claims essentially all free VRAM, so single-GPU tiers should unload or put inference to sleep before training. Unload controls exist in Ollama (keep_alive 0 or ollama stop), llama-server router mode (/models/unload) and vLLM sleep mode. Two-GPU setups can split work with CUDA_VISIBLE_DEVICES.

**evidence:**

vLLM cache.py: if gpu_memory_utilization is unset it resolves to 1.0 with the extensible KV cache (the default on CUDA), otherwise 0.92. The docs say to set it explicitly when other processes share the GPU. Sleep mode: level 1 moves weights to CPU RAM and drops the KV cache; level 2 discards weights. The HTTP /sleep, /wake_up and /is_sleeping endpoints exist only with VLLM_SERVER_DEV_MODE=1 and --enable-sleep-mode. Ollama FAQ: 'ollama stop' or keep_alive 0 unloads immediately; the default keep-alive is 5 minutes; OLLAMA_MAX_LOADED_MODELS defaults to 3 x number of GPUs. llama-server router mode: POST /models/load and /models/unload, --models-max (default 4), --models-memory-margin (unloads least-recently-used models to keep N MiB free), --sleep-idle-seconds. For RL inside one process: TRL colocate mode (default, vLLM at 0.3 of memory) plus vllm_enable_sleep_mode=True, or Unsloth Standby (UNSLOTH_VLLM_STANDBY=1, gpu_memory_utilization 0.95, shares weights between vLLM and the trainer). Two GPUs: the TRL README serves vLLM on GPU 0 and trains on GPU 1.


**sources:**

- https://raw.githubusercontent.com/vllm-project/vllm/main/vllm/config/cache.py
- https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/sleep_mode.md
- https://raw.githubusercontent.com/ollama/ollama/main/docs/faq.mdx
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/README.md
- https://raw.githubusercontent.com/huggingface/trl/main/docs/source/vllm_integration.md
- https://raw.githubusercontent.com/huggingface/trl/main/docs/source/reducing_memory_usage.md
- https://unsloth.ai/docs/get-started/reinforcement-learning-rl-guide/memory-efficient-rl
- https://raw.githubusercontent.com/huggingface/trl/main/README.md

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 10. Ollama's current code rejects LoRA adapters and does not quantize on import. Nightly adapters must therefore be merged, converted to GGUF and quantized with lla...

- **claim:** Ollama's current code rejects LoRA adapters and does not quantize on import. Nightly adapters must therefore be merged, converted to GGUF and quantized with llama.cpp before 'ollama create', unless serving moves to llama-server or vLLM. llama-server serves GGUF LoRA adapters with a per-request scale (loaded only at startup). vLLM can load and unload PEFT adapters at runtime.

**evidence:**

Ollama server/create.go defines errAdaptersUnsupported = 'LoRA adapters are no longer supported' and returns HTTP 400 for adapters or for a GGUF whose kind is 'adapter'. ADAPTER no longer appears in docs/modelfile.mdx. docs/import.mdx: 'Ollama does not quantize GGUF models during import', so use llama-quantize first. Safetensors creation now goes through an MLX runtime path. Third-party issue reports date the removal to about v0.34.1 (Sep 2026); others cite 0.40.x. llama.cpp: convert_lora_to_gguf.py converts PEFT adapters. llama-server offers --lora, --lora-scaled, --lora-init-without-apply, GET/POST /lora-adapters and a per-request 'lora' [{id, scale}] field; requests with different LoRA configurations are not batched together. vLLM: /v1/load_lora_adapter and /v1/unload_lora_adapter with VLLM_ALLOW_RUNTIME_LORA_UPDATING=True, or a filesystem LoRAResolver plugin; max_lora_rank defaults to 16 (allowed 1-512) and max_loras to 1. Axolotl export refuses adapter-only directories (merge-lora first), rejects pre-quantized checkpoints (use --dequant), and calls vLLM's GGUF loader experimental and slower.


**sources:**

- https://raw.githubusercontent.com/ollama/ollama/main/server/create.go
- https://raw.githubusercontent.com/ollama/ollama/main/docs/import.mdx
- https://raw.githubusercontent.com/ollama/ollama/main/docs/modelfile.mdx
- https://github.com/generative-computing/mellea/issues/1651
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/convert_lora_to_gguf.py
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/README.md
- https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/lora.md
- https://raw.githubusercontent.com/vllm-project/vllm/main/vllm/config/lora.py
- https://raw.githubusercontent.com/axolotl-ai-cloud/axolotl/main/docs/export.qmd

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 11. Chat templates and loss masks are the most common silent failure in nightly fine-tunes. Assistant-only loss needs special template markers, reasoning-model temp...

- **claim:** Chat templates and loss masks are the most common silent failure in nightly fine-tunes. Assistant-only loss needs special template markers, reasoning-model templates can strip the reasoning out of training targets, and the template used at inference must match the one used in training.

**evidence:**

TRL docs: SFT with assistant_only_loss=True needs {% generation %}/{% endgeneration %} markers, which most shipped templates lack. TRL automatically swaps in patched training templates for recognised families, including Qwen3/3.5/3.6/3.8, Gemma/Gemma3/Gemma4, GPT-OSS and Llama 3/3.1/3.2. Templates that split on '</think>' silently drop the reasoning from training targets unless patched. GRPO with tools needs templates that render earlier turns identically when new ones are added. llama-server uses the GGUF-embedded Jinja template by default (--jinja enabled). Axolotl's export preflight flags tokenizer/config vocab mismatches (common after adding tokens) and missing chat templates.


**sources:**

- https://raw.githubusercontent.com/huggingface/trl/main/docs/source/chat_templates.md
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/README.md
- https://raw.githubusercontent.com/axolotl-ai-cloud/axolotl/main/docs/export.qmd

- **source_quality:** primary
- **load_bearing:** False
- **confidence:** high

### 12. Reproducibility and resume need explicit configuration, and full determinism is slow. vLLM rollouts are only reproducible in batch-invariant mode. Several 2026 ...

- **claim:** Reproducibility and resume need explicit configuration, and full determinism is slow. vLLM rollouts are only reproducible in batch-invariant mode. Several 2026 releases fixed resume bugs, so resume must be tested, not assumed. Telemetry must be switched off for a local-only system.

**evidence:**

transformers TrainingArguments: seed, data_seed and full_determinism. full_determinism calls enable_full_determinism, which sets CUDA_LAUNCH_BLOCKING=1 and CUBLAS_WORKSPACE_CONFIG=:16:8 and is slow. save_total_limit caps stored checkpoints; save_only_model's help text says it 'Prevents resuming training from checkpoint'. vLLM is not reproducible by default; online serving is only reproducible with batch invariance (VLLM_BATCH_INVARIANT=1, beta, compute capability 8.0 or higher, which covers both the 3090 and the 5060 Ti), and only on the same hardware and vLLM version. Recent resume fixes: Axolotl's expert-LoRA resume (Oct 2026) and Unsloth Studio checkpoint resume (about Apr 2026, per search snippet). Telemetry: TRL pings once per trainer instantiation unless HF_HUB_DISABLE_TELEMETRY=1 or HF_HUB_OFFLINE=1; Unsloth stats are disabled with UNSLOTH_DISABLE_STATISTICS; Axolotl uses AXOLOTL_DO_NOT_TRACK=1.


**sources:**

- https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/training_args.py
- https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/trainer_utils.py
- https://raw.githubusercontent.com/vllm-project/vllm/main/docs/usage/reproducibility.md
- https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/batch_invariance.md
- https://raw.githubusercontent.com/huggingface/trl/main/docs/source/usage_stats.md
- https://raw.githubusercontent.com/unslothai/unsloth/main/unsloth/models/_utils.py
- https://raw.githubusercontent.com/axolotl-ai-cloud/axolotl/main/README.md

- **source_quality:** primary
- **load_bearing:** False
- **confidence:** high

### 13. lm-evaluation-harness 0.4.13 can evaluate exactly what will be deployed: a GGUF served by llama-server, an HF model with a PEFT adapter, or a vLLM model. Inspec...

- **claim:** lm-evaluation-harness 0.4.13 can evaluate exactly what will be deployed: a GGUF served by llama-server, an HF model with a PEFT adapter, or a vLLM model. Inspect AI is the actively maintained option for agentic and tool-use milestone tests; lighteval looks stale.

**evidence:**

The lm-eval README lists backends hf (with PEFT adapters), vllm, sglang, local-completions and local-chat-completions. A 'gguf' model type evaluates a running llama-server through /v1/completions; it needs a llama.cpp build from Dec 2024 or later and scores multiple-choice answers by forcing each continuation with logit_bias. think_end_token strips chain-of-thought from reasoning models. Since 2025/12 the base install no longer bundles torch/transformers (install lm_eval[hf] or lm_eval[vllm]). PyPI: inspect-ai 0.3.294 (2026-12-01), opencompass 0.5.5 (2026-11-06), lighteval 0.13.0 (2025-11-24, no release since).


**sources:**

- https://raw.githubusercontent.com/EleutherAI/lm-evaluation-harness/main/README.md
- https://pypi.org/project/lm-eval/
- https://pypi.org/project/inspect-ai/
- https://pypi.org/project/opencompass/
- https://pypi.org/project/lighteval/

- **source_quality:** primary
- **load_bearing:** False
- **confidence:** high

### 14. CPU-only training for the infant phase is feasible only for models of about 0.5-1B, at roughly 20-60 min per 1k short examples for 0.5B and 1-3 h for 1.5B on an...

- **claim:** CPU-only training for the infant phase is feasible only for models of about 0.5-1B, at roughly 20-60 min per 1k short examples for 0.5B and 1-3 h for 1.5B on an 8-16-core desktop. Use the HF Trainer with use_cpu, because Unsloth does not train on CPU and llama.cpp's finetune tool is still work in progress. GRPO on CPU is only realistic for toy tasks. The timing figures are rough extrapolations from a single 2-core run.

**evidence:**

transformers CPU docs: TrainingArguments(use_cpu=True, bf16=True), with bf16 preferred on CPUs that support it natively, plus OMP_NUM_THREADS, tcmalloc and iomp tuning. llama.cpp examples/training: finetuning is 'technically functional (for FP32 models and limited hardware setups) but ... very much WIP'; Llama 3.2 1B works within 24 GB of memory. One empirical run: Qwen2.5-0.5B-Instruct, LoRA r=16 on all linear layers, 240 tool-use episodes, 1 epoch (30 optimizer steps) took 19.7 min on 2 CPU cores with 2 GB RAM (loss computed only at supervised positions). The Unsloth requirements page (via search snippet) offers no CPU training. Qwen3.5 small models use Gated DeltaNet layers; transformers falls back to a pure-torch torch_chunk_gated_delta_rule when the fla/Triton kernels are unavailable, as on CPU, which is likely slow.


**sources:**

- https://raw.githubusercontent.com/huggingface/transformers/main/docs/source/en/cpu.md
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/examples/training/README.md
- https://raw.githubusercontent.com/evanward1/tool-use-lora/main/README.md
- https://www.unsloth.ai/docs/get-started/fine-tuning-for-beginners/unsloth-requirements
- https://raw.githubusercontent.com/huggingface/transformers/main/src/transformers/models/qwen3_5/modeling_qwen3_5.py

- **source_quality:** secondary
- **load_bearing:** True
- **confidence:** low

### 15. Tools aimed at continual learning and 'growing up' now ship in standard libraries: TRL SDFT (self-distillation to reduce forgetting), PEFT OSF (orthogonal-subsp...

- **claim:** Tools aimed at continual learning and 'growing up' now ship in standard libraries: TRL SDFT (self-distillation to reduce forgetting), PEFT OSF (orthogonal-subspace continual fine-tuning), TRL DistillationTrainer (stable) and GOLD (cross-tokenizer, experimental). The 'LoRA Without Regret' guidance sets sensible nightly LoRA hyperparameters.

**evidence:**

TRL experimental SDFT (paper 2601.19897, Jan 2026): the student generates from the plain prompt; the same model, shown a demonstration as 'privileged_context', acts as teacher and its distribution is distilled back. The paper reports better new-task accuracy and much less forgetting than SFT, plus sequential skill accumulation. Under PEFT the 'base' teacher is the model with the adapter disabled, and an 'ema' teacher is kept as a second adapter, so no extra model copy is needed. SDFT is present in trl.experimental since v1.0.0. PEFT OSF constrains updates to be orthogonal to important directions learned earlier, using SVD. TRL DistillationTrainer does on-policy GKD with a chunked JSD loss. GOLD aligns different tokenizers so a model can learn from a teacher of another family. LoRA Without Regret: apply LoRA to all linear layers (attention-only underperforms even at higher rank); RL needs only rank 1-32; SFT at post-training scale needs about 256; LoRA LR about 10x full fine-tuning; effective batch under 32.


**sources:**

- https://raw.githubusercontent.com/huggingface/trl/main/docs/source/sdft_trainer.md
- https://raw.githubusercontent.com/huggingface/peft/main/docs/source/package_reference/osf.md
- https://raw.githubusercontent.com/huggingface/trl/main/docs/source/distillation_trainer.md
- https://raw.githubusercontent.com/huggingface/trl/main/docs/source/gold_trainer.md
- https://raw.githubusercontent.com/huggingface/trl/main/docs/source/lora_without_regret.md

- **source_quality:** primary
- **load_bearing:** False
- **confidence:** medium


## design_implications

- Size the nightly-trained ('plastic') model to one GPU, not to the served model. 16GB tier: Qwen3.5-2B or 4B (bf16 LoRA about 5 or 10 GB) or Gemma 4 E2B/E4B. 24GB tier: Qwen3.5-9B bf16 LoRA (at least 22 GB; keep sequences to 2048 or less, batch 1 with gradient accumulation), a QLoRA-tolerant 8-14B model (Qwen3-8B/14B, Llama 3.1 8B), or gpt-oss-20b via Unsloth (about 14 GB). 2x3090: serve on GPU0, train on GPU1. Do not plan nightly training of 27B+ dense or 30B-class MoE on 24GB cards. If prefrontal needs a 27B or 35B-A3B model, treat it as frozen and put the learning into a smaller model plus hippocampal memory.
- Build one pinned 'sleep/trainer' image based on unsloth/unsloth:core (CUDA 12.8.1, Python 3.12, covers sm_86 and sm_120), with exact versions recorded. Unsloth 2026.11.13 pins TRL to 1.15 or older and transformers to 5.17 or older. Keep a separate plain TRL/PEFT image for features Unsloth lags on, such as AsyncGRPO and the newest experimental trainers. Avoid LLaMA-Factory's prebuilt image on the 5060 Ti (PyTorch 2.6/cu124). Use Axolotl only if YAML-driven runs or MoE expert quantization are needed.
- Give the brainstem a sleep-cycle state machine: (1) drain the request queue; (2) unload inference (Ollama keep_alive:0, llama-server POST /models/unload, or vLLM POST /sleep?level=1); (3) run the trainer with checkpoints every 10-15 min and save_total_limit; (4) on SIGTERM, save a checkpoint; (5) merge the adapter; (6) convert to GGUF and run llama-quantize; (7) load the candidate; (8) run the evaluation gate; (9) promote or roll back. If an urgent wake event arrives, stop the trainer and resume the next night with resume_from_checkpoint.
- Budget the window as about 2.5-3 h of training plus 45-60 min overhead (loading, merging, GGUF conversion and quantization, evaluation). On a 3090 with a model of 9B or smaller, one night allows roughly: 2-10k short SFT examples including replay, or 2-4k DPO/KTO pairs, or 100-300 GRPO steps. Alternate night types (consolidation/replay SFT vs practice/RL) instead of doing everything every night. Measure tokens/s on the real GPU in week 1 and let the scheduler size each night's dataset from measured throughput.
- Because Ollama no longer accepts LoRA adapters, choose one of two serving paths. (a) Keep Ollama and rebuild a merged, quantized GGUF each night (about 10-20 min for 8B; my estimate). (b) Switch the brainstem backend to llama-server router mode or vLLM. llama-server supports GGUF LoRA with a per-request scale, so different brain regions can use different adapters on one shared base, and old and new adapters can be A/B-tested by scale. vLLM supports runtime /v1/load_lora_adapter; set max_lora_rank and gpu_memory_utilization explicitly. Path (b) also saves VRAM by sharing one base model across regions.
- Gate promotion on the artifact that will actually be deployed: the quantized GGUF plus its exact chat template, not the training checkpoint. Use lm-eval (--model gguf against llama-server) for regression benchmarks plus custom milestone tasks (lm-eval YAML tasks, or Inspect AI for agentic and tool tests). Keep all milestone and evaluation sets out of the hippocampal replay buffer, and always keep the last-known-good model for rollback.
- Default nightly LoRA recipe: LoRA on all linear layers; rank 16-64 for SFT increments and 1-32 for RL; effective batch under 32; 1 epoch; replay of older experiences mixed in; prefer bf16 LoRA over QLoRA wherever it fits. Before adopting TRL's experimental SDFT or PEFT's OSF, compare them against plain SFT plus replay on a forgetting benchmark.
- Map brain signals to trainers. Single-episode good/bad outcomes from amygdala or basal ganglia go to KTO (unpaired feedback, stable in TRL). Sampled answer pairs judged by metacognition go to DPO. Verifiable practice and play go to GRPO with deterministic reward functions. Use ORPO only through Axolotl or trl.experimental.
- Store all learning data independently of any model (chat-format JSONL with provenance, rewards and timestamps) so adapters can be rebuilt after a growth spurt. Plan growth within one model family that shares a tokenizer (e.g., Qwen3.5-4B to 9B) so TRL's DistillationTrainer can transfer behaviour from old to new model. Growth across families needs GOLD (experimental) or plain SFT on the old model's outputs.
- Infant CPU phase: use a standard-attention tiny model (Qwen3-0.6B/1.7B, Llama 3.2 1B, Gemma 3 1B) rather than Qwen3.5's DeltaNet hybrids, with the HF Trainer and use_cpu=True. Budget about 0.5-2 h per 1k short examples. Spend CPU nights mainly on memory consolidation and small non-LLM heads (salience and value classifiers); skip GRPO beyond toy tasks. Run the whole sleep pipeline end to end (data, train, merge, GGUF, evaluate, promote) so it moves unchanged to the GPU later.
- Local-only hygiene: set HF_HUB_OFFLINE=1, HF_HUB_DISABLE_TELEMETRY=1, UNSLOTH_DISABLE_STATISTICS=1, AXOLOTL_DO_NOT_TRACK=1 and report_to='none'. Pre-stage model weights and pre-quantized checkpoints in a local Docker volume.
- Write a manifest for every night's run: image digest, package versions, base-model hash, dataset snapshot hash, seeds and config. Use full_determinism only when debugging. Set VLLM_BATCH_INVARIANT=1 when deterministic RL rollouts matter.
- On the 2-GPU tier, pin each container to a GPU with --gpus device=N (nvidia-container-toolkit) on the same Docker host. CUDA 13 based images, such as the TRL Dockerfile, need a recent NVIDIA driver on the Proxmox host or VM (580 or newer, from memory, not verified). Host RAM (about 64GB) caps how large a model can be merged or exported each night, and vLLM sleep level 1 also parks weights in host RAM.

## open_questions

- What are the real training tokens/s and GRPO step times on the purchased GPU (RTX 3090 vs RTX 5060 Ti) for the chosen base model and typical episode length? A 30-minute calibration run is needed; no primary 3090 benchmark was found.
- Will bitsandbytes PR #1965 (Experts4bit), or equivalent transformers support for 4-bit fused MoE experts, land? That would put 30B-A3B QLoRA within reach of a 24GB card.
- How large is the Qwen3.5 QLoRA quality penalty Unsloth warns about? Is bf16 LoRA of Qwen3.5-9B on 24GB stable at the sequence lengths Gestalt's episodes need?
- Which inference backend should the brainstem standardise on now that Ollama rejects adapters? The exact Ollama version that removed them is unconfirmed (about v0.34.1 vs 0.40.x per third-party reports).
- Over hundreds of nightly updates, do SDFT, OSF or replay mixing actually limit drift and forgetting? What forgetting metric and threshold should block promotion?
- Should nightly adapters be merged into the base every night (compounding merge and quantization drift), or stacked and consolidated weekly or by stage?
- What CPU does the user's current PC have (cores, AVX-512/AMX, RAM)? CPU-phase timings here are extrapolated from a single 2-core run.
- Should some regions stay awake on CPU-only tiny models while the GPU trains, or should the whole brain 'sleep'?
- unsloth.ai, huggingface.co, github.com HTML pages and arxiv.org were blocked in this session, so Unsloth's VRAM tables and model-card details came from search snippets. They should be re-verified directly before buying hardware.

