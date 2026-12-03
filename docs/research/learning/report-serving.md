# Researcher report: Serving local LLMs whose LoRA adapters are retrained nightly (Ollama, llama.cpp, vLLM), late 2026

## topic

Serving local LLMs whose LoRA adapters are retrained nightly (Ollama, llama.cpp, vLLM), late 2026

## summary

Ollama no longer works for an adapter that changes every night. Ollama 0.30.0 (June 2026) removed its own Go engine and now runs upstream llama.cpp's llama-server as a subprocess for all GGUF models. Ollama 0.34.1 (mid-September 2026) then dropped adapter creation: a Modelfile with ADAPTER now fails with "LoRA adapters are no longer supported", and the current release (v0.40.19, 26 Nov 2026) still behaves this way. Models that already contain an adapter still load, with a warning that this will be removed. The only Ollama route left is to merge each night's adapter into the base, convert and quantize it with llama.cpp tools, and import one new 5-19 GB GGUF per version. Before the removal, ADAPTER was already limited: safetensors adapters worked only for Llama, Mistral and Gemma 1/2, only one adapter was allowed, and newer architectures (Qwen3, Qwen3.5, Gemma 3/4, gpt-oss) returned "loras are not yet implemented" until 0.30.0. llama.cpp's llama-server is the most reliable small-scale option. It applies GGUF LoRA adapters on top of any quantized base and can stack several adapters, and each request can choose its adapters and their strengths. MoE models and Qwen3.5 are supported at runtime. Its limits: it cannot load a new adapter file without restarting (router mode can reload instead), and its converter cannot handle MoE expert adapters in the PEFT target_parameters format. It also currently ignores rsLoRA scaling, so rsLoRA adapters come out too weak. vLLM is the only one of the three with true hot-swap: runtime load/unload, in-place reload, auto-loading by name from a folder, multi-adapter batching, LoRA on AWQ/GPTQ/FP8/compressed-tensors bases, and MoE expert LoRA. In exchange it reserves most of the GPU's memory up front, runs one base model per process and is heavier. It fits best on the 2x24GB tier, with one GPU dedicated to serving. Recommendation: replace Ollama for the learning reasoner. Use llama-server on 1x24GB and on the CPU-only PC. On 2x24GB, use vLLM or llama-server on GPU0 and GPU1 for training at night and helpers by day. Keep Ollama at most for static helper models.

## findings

### 1. Ollama 0.34.1 and later (mid-September 2026; PR #14969) cannot create models with LoRA adapters. The ADAPTER line is rejected by the CLI and by the API, adapter...

- **claim:** Ollama 0.34.1 and later (mid-September 2026; PR #14969) cannot create models with LoRA adapters. The ADAPTER line is rejected by the CLI and by the API, adapter GGUFs are rejected, and ADAPTER was removed from the Modelfile docs. This is still the case on main and in v0.40.19 (latest, 26 Nov 2026). Models built earlier with an adapter still load, with a deprecation warning.

**evidence:**

server/create.go on main: errAdaptersUnsupported = "LoRA adapters are no longer supported"; HTTP 400 when r.Adapters is set; GGUFs with metadata.Kind()=="adapter" are rejected. cmd/cmd.go returns the same error for any Modelfile containing "adapter". api/types.go: "Deprecated: LoRA adapters are no longer supported." llm/llama_server.go still passes --lora for existing adapter layers but logs "LoRA adapters are deprecated and will be removed in a future release". The current docs/modelfile.mdx lists FROM, PARAMETER, TEMPLATE, SYSTEM, LICENSE, MESSAGE, REQUIRES and CAPABILITY, with no ADAPTER. The official v0.34.1 notes do not mention LoRA; the mellea issue attributes the removal to PR #14969 (merged 2026-09-15).


**sources:**

- https://raw.githubusercontent.com/ollama/ollama/main/server/create.go
- https://raw.githubusercontent.com/ollama/ollama/main/cmd/cmd.go
- https://raw.githubusercontent.com/ollama/ollama/main/api/types.go
- https://raw.githubusercontent.com/ollama/ollama/main/llm/llama_server.go
- https://raw.githubusercontent.com/ollama/ollama/main/docs/modelfile.mdx
- https://github.com/ollama/ollama/releases/tag/v0.34.1
- https://github.com/ollama/ollama/releases
- https://github.com/generative-computing/mellea/issues/1651

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 2. Even before the removal, Ollama's ADAPTER support was narrow. Safetensors adapters were supported only for Llama 2/3/3.1/3.2, Mistral 1/2/Mixtral and Gemma 1/2,...


**claim:**

Even before the removal, Ollama's ADAPTER support was narrow. Safetensors adapters were supported only for Llama 2/3/3.1/3.2, Mistral 1/2/Mixtral and Gemma 1/2, and only one adapter per model. Architectures that ran on Ollama's own Go engine (qwen3, qwen3moe, qwen35, qwen35moe, gemma3, gemma4, gpt-oss, mistral3, llama4, ...) failed with "loras are not yet implemented". Each new tag reused the base blob, but it was loaded as a separate model, so adapters could not be swapped without reloading the base.


**evidence:**

v0.34.0 docs: "Currently supported Safetensor adapters: Llama ... Mistral ... Gemma (including Gemma 1 and Gemma 2)", plus "it's best to use non-quantized (i.e. non-QLoRA) adapters". v0.34.0 create.go has errOnlyOneAdapterSupported and appends the adapter layers to the base layers taken from the FROM model (base blob reused by digest). v0.13.0 and v0.20.0 runner code: "// TODO(jessegross): LoRA loading ... return errors.New(\"loras are not yet implemented\")". v0.20.0 OllamaEngineRequired() lists gemma3, gemma3n, gemma4, gptoss, llama4, mistral3, qwen3, qwen3moe, qwen35, qwen35moe, qwen3next and others. Each model's runner was launched with its own --lora flags.


**sources:**

- https://raw.githubusercontent.com/ollama/ollama/v0.34.0/docs/modelfile.mdx
- https://raw.githubusercontent.com/ollama/ollama/v0.34.0/docs/import.mdx
- https://raw.githubusercontent.com/ollama/ollama/v0.34.0/server/create.go
- https://raw.githubusercontent.com/ollama/ollama/v0.20.0/llm/server.go
- https://raw.githubusercontent.com/ollama/ollama/v0.20.0/fs/ggml/ggml.go
- https://raw.githubusercontent.com/ollama/ollama/v0.13.0/runner/ollamarunner/runner.go

- **source_quality:** primary
- **load_bearing:** False
- **confidence:** high

### 3. Ollama 0.30.0 (June 2026; PR #16031) removed its Go/CGO engine and vendored GGML, so upstream llama-server is now the only engine for GGUF models. Safetensors m...

- **claim:** Ollama 0.30.0 (June 2026; PR #16031) removed its Go/CGO engine and vendored GGML, so upstream llama-server is now the only engine for GGUF models. Safetensors models run on an MLX engine. Since 0.34.1, ollama create no longer converts safetensors to GGUF and no longer quantizes GGUF; that must be done beforehand with llama.cpp tools. Ollama is now essentially a model manager around llama-server.

**evidence:**

PR #16031 "runner: Remove CGO engines, use llama-server exclusively for GGML models": merged 2026-05-29, shipped in 0.30.0 (comment 2026-06-02). Header of llm/llama_server.go: "wraps the llama-server binary as a subprocess". v0.34.1 notes: GGUF creation "now requires using llama.cpp tooling for safetensor conversion and quantization". create.go: "create-time quantization is only supported for safetensors imports; quantize GGUF models with llama.cpp tools before importing"; supported MLX quant types are int4, int8, nvfp4, mxfp4 and mxfp8. Release assets include ollama-linux-amd64-mlx (a third party says the Linux MLX build uses CUDA 13; unverified).


**sources:**

- https://github.com/ollama/ollama/pull/16031
- https://raw.githubusercontent.com/ollama/ollama/main/llm/llama_server.go
- https://raw.githubusercontent.com/ollama/ollama/main/server/create.go
- https://raw.githubusercontent.com/ollama/ollama/main/docs/import.mdx
- https://github.com/ollama/ollama/releases/tag/v0.34.1
- https://jacar.es/en/import-hugging-face-model-into-ollama/

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 4. llama-server runtime LoRA works on any quantized GGUF base. Flags: --lora (comma-separated, several adapters), --lora-scaled FNAME:SCALE and --lora-init-without...

- **claim:** llama-server runtime LoRA works on any quantized GGUF base. Flags: --lora (comma-separated, several adapters), --lora-scaled FNAME:SCALE and --lora-init-without-apply. GET/POST /lora-adapters reads and sets global scales by adapter id. A per-request "lora" field [{id, scale}] overrides the global setting, and adapters not listed get scale 0. Several adapters can be summed with different weights.

**evidence:**

Server README: `lora` = "A list of LoRA adapters to be applied to this specific request... If a LoRA adapter is not specified in the list, its scale will default to 0.0. Please note that requests with different LoRA configurations will not be batched together". server-schema.cpp parses "lora" in the shared llama.cpp completion schema. server-context.cpp clears a slot's KV/prompt cache when its LoRA set changes (lora_should_clear_cache); the exception is aLoRA (activated LoRA), which keeps the cache. llama-adapter.cpp places LoRA tensors in the same buffer as the base tensor and validates shapes ("maybe wrong base model?").


**sources:**

- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/README.md
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/server-schema.cpp
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/server-context.cpp
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/src/llama-adapter.cpp

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 5. llama-server cannot load a new adapter file while running. POST /lora-adapters only changes the strength of adapters loaded at startup. A new nightly adapter th...

- **claim:** llama-server cannot load a new adapter file while running. POST /lora-adapters only changes the strength of adapters loaded at startup. A new nightly adapter therefore means restarting the process. Router mode does the restart for you: a presets INI with lora keys plus GET /models?reload=1 unloads a running model whose preset changed, and it autoloads on the next request.

**evidence:**

server-context.cpp: construct_lora_list() copies params_base.lora_adapters and only overrides scales; SET_LORA assigns the new scales. README: "/lora-adapters ... sets the global scale". Router mode: presets map CLI flags (e.g. lora = /path) per model; "Adding ?reload=1 ... If a model is running but updated or removed from the source, it will be unloaded"; /models/load and /models/unload; --models-memory-margin unloads least-recently-used models. Each model runs in its own child llama-server. The router also proxies /lora-adapters. A runtime-load endpoint exists only in a fork PR (CambrianTech #26), not upstream. Third-party docs say adapters "must be preloaded at server startup".


**sources:**

- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/server-context.cpp
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/server.cpp
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/README.md
- https://github.com/CambrianTech/llama.cpp/pull/26
- https://docs.rs/blazen-llm-llamacpp-server/latest/blazen_llm_llamacpp_server/

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 6. MoE in llama.cpp is supported at runtime but only partly in the adapter converter. The runtime applies LoRA to expert tensors and to Qwen3.5 hybrid (linear-atte...

- **claim:** MoE in llama.cpp is supported at runtime but only partly in the adapter converter. The runtime applies LoRA to expert tensors and to Qwen3.5 hybrid (linear-attention) layers. The converter handles older per-expert Linear LoRA but not PEFT target_parameters (fused 3D expert) LoRA, which is what transformers v5 and Unsloth produce for MoE experts. Other converter caveats: the Qwen3.5 fix landed only on 2026-09-30, and rsLoRA scaling is currently ignored.

**evidence:**

llama-graph.cpp has build_lora_mm_id for gate_up/up/gate/down _exps tensors. src/models/qwen35moe.cpp calls build_lora_mm on its linear-attention (ssm) projections as well as attention. convert_lora_to_gguf.py supports torch.stack (stacking per-expert LoRA) and needs only the base config (--base or --base-model-id). It exits if the adapter contains embeddings or lm_head; outtype is f32/f16/bf16/q8_0/auto. Unsloth PR #19325 (merged 2026-11-25): "the converter maps Linear LoRA only" -> "Can not map tensor 'model.layers.0.mlp.experts.base_layer.weight'"; it recommends exporting a merged GGUF or keeping safetensors. Issue #21125 (Qwen3.5 LoRA conversion crash) was fixed by PR #28324 on 2026-09-30. Issue #31879 (opened 2026-11-08, still open): use_rslora is ignored, so updates are sqrt(r) times too weak; workaround is lora_alpha = alpha*sqrt(r) with use_rslora=false. Axolotl/VeOmni docs: transformers v5 fused MoE experts into 3D nn.Parameter tensors, so expert LoRA now goes through target_parameters.


**sources:**

- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/src/llama-graph.cpp
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/src/models/qwen35moe.cpp
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/convert_lora_to_gguf.py
- https://github.com/unslothai/unsloth/pull/19325
- https://github.com/ggml-org/llama.cpp/issues/21125
- https://github.com/ggml-org/llama.cpp/issues/31879
- https://docs.axolotl.ai/docs/expert_quantization.html
- https://veomni.readthedocs.io/en/stable/transformers_v5/transformers_v5_moe_weight_loading.html

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 7. vLLM supports real runtime hot-swap. With VLLM_ALLOW_RUNTIME_LORA_UPDATING=True it exposes /v1/load_lora_adapter (with load_inplace) and /v1/unload_lora_adapter...

- **claim:** vLLM supports real runtime hot-swap. With VLLM_ALLOW_RUNTIME_LORA_UPDATING=True it exposes /v1/load_lora_adapter (with load_inplace) and /v1/unload_lora_adapter, and a LoRAResolver plugin can auto-load an adapter by name from a local folder. Requests pick an adapter by model name, and different adapters are batched together up to max_loras. Caveats: in-place reload from the same path does not invalidate the prefix cache; LoRA does not work with speculative decoding; one adapter per request.

**evidence:**

docs/features/lora.md documents the load/unload endpoints, `load_inplace: true` ("commonly occurs in asynchronous reinforcement learning setups"), and the lora_filesystem_resolver with VLLM_LORA_RESOLVER_CACHE_DIR. It warns: "should not be used in production unless it is an isolated, fully trusted environment." serving.py keeps the same lora_int_id on in-place reload and warns: "Prefix-cache blocks computed with its previous weights are not invalidated; load changed weights from a new path". config/lora.py: max_lora_rank defaults to 16 (allowed 1, 8, 16, 32, 64, 128, 256, 320, 512), max_loras defaults to 1, max_cpu_loras defaults to max_loras, and max_expert_lora_rank exists. The compatibility matrix marks LoRA x speculative decoding as unsupported and LoRA x CUDA graphs as supported. The supported-models table marks LoRA for Llama, Mistral, Qwen2, Qwen3, Qwen3-MoE, Qwen3-Next, Qwen3.5 dense/MoE, Gemma 2/3/4 and GPT-OSS, but not Gemma 3n. Latest vLLM on PyPI is 0.34.0 (2026-11-16). 'One adapter per request' is from memory and the LoRARequest API.


**sources:**

- https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/lora.md
- https://raw.githubusercontent.com/vllm-project/vllm/main/vllm/entrypoints/openai/models/serving.py
- https://raw.githubusercontent.com/vllm-project/vllm/main/vllm/config/lora.py
- https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/README.md
- https://raw.githubusercontent.com/vllm-project/vllm/main/docs/models/supported_models.md
- https://pypi.org/pypi/vllm/json

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 8. vLLM LoRA on quantized bases: dense LoRA on AWQ and GPTQ-Int4 is tested in CI, including tensor parallelism 2. For MoE LoRA, MXFP4, FP8, GPTQ, AWQ and compresse...

- **claim:** vLLM LoRA on quantized bases: dense LoRA on AWQ and GPTQ-Int4 is tested in CI, including tensor parallelism 2. For MoE LoRA, MXFP4, FP8, GPTQ, AWQ and compressed-tensors are listed as working; bitsandbytes and GGUF are not. On an RTX 3090 (Ampere), FP8 runs as weight-only through Marlin kernels. MoE adapters come in a per-expert 2D or a fused 3D (PEFT) layout; using 3D adapters on a 2D-wrapper model such as Qwen3-MoE needs --enable-mixed-moe-lora-format plus is_3d_lora_weight.

**evidence:**

tests/lora/test_quant_model.py runs LoRA on vllm/Qwen3-0.6B-AWQ and Qwen3-0.6B-GPTQ-Int4, including a TP=2 equality test. Issue #29424 table: MXFP4 gpt-oss-20b, FP8, GPTQ, AWQ and compressed_tensors Qwen3-30B-A3B supported; Bitsandbytes (offline and online) and GGUF not supported. The issue was closed 'not planned' (stale) on 2026-05-20, and a bnb PR #32590 has unknown status. Quantization README: llm-compressor FP8 W8A8 is not supported on Ampere, while Marlin (GPTQ/AWQ/FP8/FP4) is. lora.md describes the 2D and 3D MoE adapter layouts and --max-expert-lora-rank. Dense bitsandbytes plus LoRA: sources conflict.


**sources:**

- https://raw.githubusercontent.com/vllm-project/vllm/main/tests/lora/test_quant_model.py
- https://github.com/vllm-project/vllm/issues/29424
- https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/quantization/README.md
- https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/lora.md

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** medium

### 9. Estimated vLLM memory on one 24GB GPU (vLLM reserves gpu_memory_utilization, default 0.9, at start). An 8B dense model in BF16 takes about 16.4GB, leaving about...


**claim:**

Estimated vLLM memory on one 24GB GPU (vLLM reserves gpu_memory_utilization, default 0.9, at start). An 8B dense model in BF16 takes about 16.4GB, leaving about 3-5GB of KV cache (roughly 25-35k tokens at about 144KB/token for a Qwen3-8B-like model). FP8 or AWQ weights free about 8-11GB more. A 30B-A3B model in AWQ/GPTQ int4 takes about 16-17GB, leaving about 3-4GB of KV (roughly 35-40k tokens at about 96KB/token). MoE expert LoRA slots are large: about 1.7GB per slot at rank 16, versus about 27MB for attention-only LoRA.


**evidence:**

Computed from config shapes recalled from memory (huggingface.co was unreachable, so not checked): Qwen3-8B has 36 layers, 8 KV heads, head_dim 128; Qwen3-30B-A3B has 48 layers, 4 KV heads, 128 experts, hidden 2048, moe_intermediate 768. vLLM fused_moe.py allocates per-expert LoRA buffers (max_loras, num_experts, rank, dim), giving about 8448 x r parameters per expert, x128 experts x48 layers, which is about 52M parameters per unit of rank (r=16 is about 1.66GB in BF16). An all-linear rank-64 adapter on an 8B dense model is about 175M parameters (about 350MB). Secondary report (search snippet only): Qwen3-Coder-30B-A3B AWQ on one RTX 3090 with vLLM 0.32.0, utilization 0.94 and max-model-len 147456, used an int4 KV cache.


**sources:**

- https://raw.githubusercontent.com/vllm-project/vllm/main/vllm/lora/layers/fused_moe.py
- https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/lora.md
- https://www.localmaxxing.com/pl/inference-benchmarks/cmvu3qaf90gw1s601dfhy01uj

- **source_quality:** memory
- **load_bearing:** False
- **confidence:** medium

### 10. Merge-and-requantize works in all three runtimes but costs a lot each night. Path A (PyTorch): PEFT merge_and_unload on the BF16 base, then convert_hf_to_gguf.p...

- **claim:** Merge-and-requantize works in all three runtimes but costs a lot each night. Path A (PyTorch): PEFT merge_and_unload on the BF16 base, then convert_hf_to_gguf.py, then llama-quantize. Path B (GGUF-only, low RAM): keep a BF16 GGUF master copy, then convert_lora_to_gguf.py, then llama-export-lora (works one tensor at a time), then llama-quantize. A PyTorch merge needs about 2 bytes per parameter of RAM: about 16GB for 8B, but about 61GB for 30B, which is impractical on a 64GB host.

**evidence:**

llama-export-lora reads, merges and writes one tensor at a time. A quantized base is dequantized to F32 and merged tensors are written as F16, or BF16/F32 when the input is BF16/F32. Split models are not supported, and quantized LoRA tensors are rejected. convert_hf_to_gguf.py is lazy by default (--no-lazy uses more RAM; --use-temp-file is available). llama-quantize supports --imatrix and --allow-requantize ("can severely reduce quality"). Its README size table: 8B is 32.1GB in F32 and 4.9GB at Q4_K_M, and it states "memory and disk requirements are the same" (likely stale, because tensors are processed one by one). Ollama 0.34.1+ needs the GGUF quantized before `ollama create`. Unsloth's merged-save memory improvements are still open PRs (Nov 2026). Time estimates are from memory: about 5-10 minutes for 8B and about 15-45 minutes for 30B on NVMe and 8-16 cores; measure locally.


**sources:**

- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/export-lora/README.md
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/export-lora/export-lora.cpp
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/quantize/README.md
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/convert_hf_to_gguf.py
- https://raw.githubusercontent.com/ollama/ollama/main/docs/import.mdx
- https://github.com/unslothai/unsloth-zoo/pull/2655

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** medium

### 11. An unmerged (runtime) LoRA adds per-token latency compared with a merged model. Reported figures elsewhere are about +24% to +35% decode time; no llama.cpp-spec...

- **claim:** An unmerged (runtime) LoRA adds per-token latency compared with a merged model. Reported figures elsewhere are about +24% to +35% decode time; no llama.cpp-specific benchmark was found.
- **evidence:** FLoRA paper: LoRA added about 35% time-per-output-token on an H100. Scale-QLoRA: about +24% decode-latency penalty unmerged in vLLM, while the merged model was within noise of the base. No llama.cpp measurement was found, so this needs measuring locally.

**sources:**

- https://arxiv.org/pdf/2511.00050
- https://arxiv.org/pdf/2609.04526
- https://dev.to/natnael_alemseged/why-merged-lora-barely-changes-inference-time-2mhj

- **source_quality:** secondary
- **load_bearing:** False
- **confidence:** medium

### 12. Both runtimes can free GPU memory for nightly training without tearing down containers. vLLM sleep mode level 1 moves weights to CPU RAM and drops the KV cache;...

- **claim:** Both runtimes can free GPU memory for nightly training without tearing down containers. vLLM sleep mode level 1 moves weights to CPU RAM and drops the KV cache; level 2 discards the weights. llama-server can sleep on idle (unloading the model and KV cache), and router mode can unload models. llama-server's default --fit takes the largest context that fits when it loads, so pin -c when several models share a GPU.

**evidence:**

vLLM sleep_mode.md: --enable-sleep-mode; POST /sleep?level=1|2, /wake_up?tags=weights|kv_cache and /is_sleeping, available only with VLLM_SERVER_DEV_MODE=1; supported on CUDA, ROCm and XPU; level 1 needs enough CPU RAM to hold the weights. llama.cpp README: --sleep-idle-seconds ("the model and its associated memory (including the KV cache) are unloaded from RAM"); `--fit` defaults to on; "Pin the context with -c in the preset of a model if you want it to leave room for other models"; --cache-ram defaults to 8192 MiB.


**sources:**

- https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/sleep_mode.md
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/README.md

- **source_quality:** primary
- **load_bearing:** False
- **confidence:** high

### 13. Training memory rules out a 30B-A3B MoE as the nightly-learning reasoner on a 24GB card in late 2026. Unsloth puts 16-bit LoRA on Qwen3-30B-A3B at about 63GB of...

- **claim:** Training memory rules out a 30B-A3B MoE as the nightly-learning reasoner on a 24GB card in late 2026. Unsloth puts 16-bit LoRA on Qwen3-30B-A3B at about 63GB of VRAM and says 4-bit QLoRA on MoE models is not recommended because bitsandbytes does not support it. A dense 8-14B model is the realistic nightly LoRA target on 1-2x 24GB.
- **evidence:** Search snippets of Unsloth's 'faster MoE' page: Qwen3-30B-A3B (16-bit LoRA) uses 63GB, and 4-bit QLoRA on MoE models is not recommended for now because BitsandBytes does not support it. Unsloth's older Qwen3 guide claimed 17.5GB via QLoRA. unsloth.ai could not be fetched from this session, so this was not read directly.

**sources:**

- https://unsloth.ai/docs/basics/faster-moe
- https://docs.unsloth.ai/basics/qwen3-how-to-run-and-finetune

- **source_quality:** secondary
- **load_bearing:** True
- **confidence:** medium

### 14. Size per nightly version: a runtime adapter is tens to hundreds of MB, while a merged quantized model is 5-19GB with nothing shared between versions.

- **evidence:** Estimated from shapes recalled from memory: an all-linear rank-16 adapter on Qwen3-8B is about 2.73M x 16 = 43.6M parameters, about 87MB in F16. A merged 8B Q4_K_M is about 4.9GB (llama.cpp quantize README); a 30B-A3B Q4_K_M is about 18-19GB (estimate). In the llama.cpp and vLLM runtimes the base file stays unchanged, so only the adapter is new each night.

**sources:**

- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/quantize/README.md
- https://raw.githubusercontent.com/ollama/ollama/v0.34.0/server/create.go

- **source_quality:** memory
- **load_bearing:** False
- **confidence:** medium


## design_implications

- Remove Ollama from the learning-reasoner path. On 1x24GB and on the CPU-only PC, serve the reasoner with llama.cpp's llama-server: a pinned base GGUF plus a LoRA GGUF loaded with --lora. The brainstem should talk to it through an OpenAI-compatible API, so vLLM can be swapped in on the 2x24GB tier without changing the regions.
- Nightly sleep pipeline on 1x24GB: (1) the brainstem stops or unloads the reasoner to free VRAM; (2) train the adapter; (3) run convert_lora_to_gguf.py with a pinned llama.cpp build from October 2026 or later (for the Qwen3.5 fix); (4) restart llama-server with `--lora last_good.gguf,candidate.gguf --lora-init-without-apply`; (5) run milestone tests by choosing the adapter per request (base only, old, new); (6) promote or roll back with POST /lora-adapters. A/B testing and rollback happen inside one process, so the base is never loaded twice.
- Store every adapter in a new versioned directory (e.g. adapters/pfc/<date>-<hash>/). Keep the PEFT safetensors and the converted .gguf, and never overwrite in place. vLLM's in-place reload from the same path reuses stale prefix-cache blocks, and versioned paths also make rollback trivial. Set a retention policy: adapters are cheap (~50-350MB each), merged models are not (5-19GB).
- Fix a LoRA 'genome' per developmental stage, verified against both runtimes: rank at or below vLLM's max_lora_rank (discrete values: 8, 16, 32, 64...); targets limited to linear modules (q, k, v, o, gate, up, down); no embedding/lm_head training and no new tokens (the llama.cpp converter fails on them); use_rslora=false until llama.cpp issue #31879 is fixed. Any other PEFT variant must be checked against both runtimes before use.
- For the nightly-learning reasoner, prefer a dense 8-14B model. If an MoE model is used, apply LoRA to attention and shared layers only: this converts for llama.cpp and keeps vLLM slot memory small. Expert LoRA is only practical with vLLM's 3D format plus --max-expert-lora-rank, and nightly training of 30B-A3B does not fit on 24GB.
- Serve the reasoner at Q6_K or Q8_0 rather than Q4 when VRAM allows (8B Q8_0 is about 8.5GB). This reduces the mismatch between the training base (BF16/NF4) and the serving base, which Ollama's own docs warned about. Always run milestone tests against the quantization actually being served.
- Pin -c and -np for every llama-server instance or preset. Set --fit off or pin the context, and set --models-memory-margin so the reasoner and helpers coexist under the brainstem's priority scheduling. Cap --cache-ram, because system RAM is scarce.
- 2x24GB tier: GPU0 serves the reasoner (vLLM with VLLM_ALLOW_RUNTIME_LORA_UPDATING, loading each new versioned path or using the filesystem LoRAResolver, with AWQ/GPTQ, FP8-Marlin or BF16 for 8B; or llama-server). GPU1 runs helpers by day and LoRA training at night, so adapters can be swapped without downtime. Do not spread one model across both GPUs (tensor parallelism), or no GPU is left for nightly learning.
- Add periodic 'consolidation' at stage gates rather than every night: merge the accumulated adapter into a BF16 GGUF master with llama-export-lora (low RAM, one tensor at a time), quantize with llama-quantize and an imatrix, publish a new base version, and start a fresh adapter on it. Avoid merging 30B models in PyTorch on the 64GB host. Keep the replay/episodic data as the source of truth, because adapters do not carry over to a new base during a 'growth spurt'.
- Keep all LoRA control endpoints on the internal Docker network only: vLLM runtime LoRA updating, its dev-mode /sleep endpoints, and llama-server's /lora-adapters and /models routes.
- CPU-only 'infant': use a CPU build of llama-server with a 1.5-4B dense GGUF (Q4_K_M/Q8_0) plus an optional small LoRA. Do not run vLLM there. Mostly memory-based learning is expected until a GPU arrives. If Ollama is kept for convenience, use it only for static helper models (embeddings, small classifiers), knowing it is now a wrapper around llama-server and cannot take adapters.

## open_questions

- How much does llama.cpp runtime LoRA actually slow down a 3090 / 5060 Ti for an 8-14B Q6_K/Q8_0 base at rank 16-64? Measure prompt processing and decode with and without --lora, and against a merged GGUF, before deciding between runtime LoRA and merging.
- Will upstream llama.cpp add conversion for PEFT target_parameters (fused 3D expert) LoRA? Does llama-export-lora merge 3D expert LoRA tensors correctly? Not verified.
- How long do vLLM 0.34 cold start (torch.compile and CUDA graph capture) and sleep/wake take on a consumer GPU through Proxmox passthrough? Are loaded LoRA slots kept across sleep levels 1 and 2?
- Which 2026 base model should the reasoner use (e.g. Qwen3.5-9B dense vs Gemma 4 vs a 30B-A3B MoE)? LoRA conversion for Gemma 4 in llama.cpp was not verified, and Qwen3.5 conversion only works on builds after 2026-09-30.
- How much quality does an adapter lose when trained on an NF4/BF16 base and served on a Q4_K_M vs Q6_K vs Q8_0 GGUF base? This needs a small eval inside the milestone test suite.
- Does an importance matrix computed on the original base still produce good quants after repeated consolidations, or should it be recomputed at each stage gate?
- Is Ollama's MLX safetensors runner on Linux/CUDA (amd64) usable for merged models? It has no adapter support and its maturity is unknown.
- Can a 30B-A3B MoE be trained at night on 24GB with any 2026 stack (e.g. Axolotl's MoE expert quantization)? This is a training question for another researcher, but it decides whether MoE can be the learning reasoner.
- Network limits of this session: huggingface.co, unsloth.ai and localmaxxing.com were blocked, so model config shapes, Unsloth's VRAM figures and the 3090 benchmark come from memory or search snippets. Allow those hosts to verify them.

