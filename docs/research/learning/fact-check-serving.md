# Combined brief: Serving local LLMs whose LoRA adapters are retrained nightly (Ollama, llama.cpp, vLLM), late 2026

## topic

Serving local LLMs whose LoRA adapters are retrained nightly (Ollama, llama.cpp, vLLM), late 2026

## verdicts

### 1. Ollama 0.34.1 and later (mid-September 2026; PR #14969) cannot create models with LoRA adapters. The ADAPTER line is rejected by the CLI and by the API, adapter...

- **claim:** Ollama 0.34.1 and later (mid-September 2026; PR #14969) cannot create models with LoRA adapters. The ADAPTER line is rejected by the CLI and by the API, adapter GGUFs are rejected, and ADAPTER was removed from the Modelfile docs. This is still the case on main and in v0.40.19 (latest, 26 Nov 2026). Models built earlier with an adapter still load, with a deprecation warning.
- **verdict:** confirmed
- **corrected_claim:** Ollama 0.34.1 and later (mid-September 2026; PR #14969) cannot create models with LoRA adapters. The ADAPTER line is rejected by the CLI and by the API, adapter GGUFs are rejected, and ADAPTER was removed from the Modelfile docs. This is still the case on main and in v0.40.19 (latest, 26 Nov 2026). Models built earlier with an adapter still load, with a deprecation warning.

**evidence:**

Primary, all re-read today. (1) server/create.go on main: errAdaptersUnsupported = "LoRA adapters are no longer supported"; HTTP 400 when len(r.Adapters) > 0; a GGUF whose metadata.Kind()=="adapter" fails with "... is a LoRA adapter". (2) Tag diff: v0.34.0 create.go still calls convert.ConvertAdapter. v0.34.1, v0.34.2, v0.35.0, v0.40.19 and the v0.40.20-rc1 pre-release (28 Nov) all have errAdaptersUnsupported. So v0.34.1 is the first release with the removal. (3) PR #14969 ("create: add server-side MLX imports and drop GGUF conversion", opened 2026-03-19, merged 2026-09-15) does not mention LoRA in its description. In review, pdevine wrote: "We should just deprecate this for now since LoRAs aren't supported." The release page shows v0.34.1 as "14 Sep 22:14" (a display time-zone quirk); the tag contents prove the PR is included. (4) cmd/cmd.go lines 363-364 reject any Modelfile with an adapter command. api/types.go: "Deprecated: LoRA adapters are no longer supported." (5) llm/llama_server.go (main, v0.40.19, v0.40.20-rc1) still passes --lora for existing adapter layers with slog.Warn "LoRA adapters are deprecated and will be removed in a future release". server/model.go: "the adapter layer is carried over but new adapters cannot be created", so FROM an old adapter model keeps the layer. (6) docs/modelfile.mdx instruction table: FROM, PARAMETER, TEMPLATE, SYSTEM, LICENSE, MESSAGE, REQUIRES, CAPABILITY. (7) Releases page: v0.40.19 is marked Latest (26 Nov); v0.40.20 is a pre-release (28 Nov); no LoRA items. The only open LoRA work, PR #17377 (safetensors bases, float lora_alpha; opened 2026-07-24), has no reviews, so nothing signals a return. mellea #1651 (opened 2026-09-18, closed 2026-10-20, folded into #1633) matches all of this.


**sources:**

- https://raw.githubusercontent.com/ollama/ollama/main/server/create.go
- https://raw.githubusercontent.com/ollama/ollama/v0.34.0/server/create.go
- https://raw.githubusercontent.com/ollama/ollama/v0.34.1/server/create.go
- https://raw.githubusercontent.com/ollama/ollama/v0.40.19/server/create.go
- https://raw.githubusercontent.com/ollama/ollama/v0.40.20-rc1/llm/llama_server.go
- https://raw.githubusercontent.com/ollama/ollama/main/cmd/cmd.go
- https://raw.githubusercontent.com/ollama/ollama/main/api/types.go
- https://raw.githubusercontent.com/ollama/ollama/main/llm/llama_server.go
- https://raw.githubusercontent.com/ollama/ollama/main/server/model.go
- https://raw.githubusercontent.com/ollama/ollama/main/docs/modelfile.mdx
- https://github.com/ollama/ollama/pull/14969
- https://github.com/ollama/ollama/releases/tag/v0.34.1
- https://github.com/ollama/ollama/releases
- https://github.com/ollama/ollama/pull/17377
- https://github.com/generative-computing/mellea/issues/1651


### 2. Ollama 0.30.0 (June 2026; PR #16031) removed its Go/CGO engine and vendored GGML, so upstream llama-server is now the only engine for GGUF models. Safetensors m...

- **claim:** Ollama 0.30.0 (June 2026; PR #16031) removed its Go/CGO engine and vendored GGML, so upstream llama-server is now the only engine for GGUF models. Safetensors models run on an MLX engine. Since 0.34.1, ollama create no longer converts safetensors to GGUF and no longer quantizes GGUF; that must be done beforehand with llama.cpp tools. Ollama is now essentially a model manager around llama-server.
- **verdict:** confirmed
- **corrected_claim:** Ollama 0.30.0 (June 2026; PR #16031) removed its Go/CGO engine and vendored GGML, so upstream llama-server is now the only engine for GGUF models. Safetensors models run on an MLX engine. Since 0.34.1, ollama create no longer converts safetensors to GGUF and no longer quantizes GGUF; that must be done beforehand with llama.cpp tools. Ollama is now essentially a model manager around llama-server.

**evidence:**

Primary. PR #16031 "runner: Remove CGO engines, use llama-server exclusively for GGML models" by dhiltgen (opened 2026-05-07, merged about 2026-05-29). It removes the CGO runner, the vendored GGML/llama.cpp backend and the GGML-based Go model implementations. llama-server becomes the only GGUF engine; safetensors stay on the MLX engine. Windows ROCm now needs v7 drivers. A temporary compatibility layer covers Ollama-specific GGUFs. dhiltgen commented on 2026-06-02: "0.30.0 is now released." llm/llama_server.go header: "wraps the llama-server binary as a subprocess". v0.34.1 notes: "GGUF model creation now requires using llama.cpp tooling for safetensor conversion and quantization" and "MLX safetensors `ollama create` no longer experimental". create.go: create-time quantization is safetensors-only, with int4, int8, nvfp4, mxfp4 and mxfp8. docs/import.mdx: "Ollama does not quantize GGUF models during import." The researcher's unverified CUDA-13 point is now confirmed from a primary source: the Dockerfile's Linux MLX stage installs cuda-toolkit 13.0 and cuDNN 9 for CUDA 13. llama-server itself is built in CUDA v12 and v13 variants. Nuance on the last sentence: for GGUF, Ollama is a manager around a pinned llama-server build (release notes say "bump llama-server"). It also ships its own MLX runner for safetensors, which on Linux is a separate *-mlx release asset.


**sources:**

- https://github.com/ollama/ollama/pull/16031
- https://raw.githubusercontent.com/ollama/ollama/main/llm/llama_server.go
- https://raw.githubusercontent.com/ollama/ollama/main/server/create.go
- https://raw.githubusercontent.com/ollama/ollama/main/docs/import.mdx
- https://github.com/ollama/ollama/releases/tag/v0.34.1
- https://github.com/ollama/ollama/releases
- https://raw.githubusercontent.com/ollama/ollama/main/Dockerfile


### 3. llama-server runtime LoRA works on any quantized GGUF base. Flags: --lora (comma-separated, several adapters), --lora-scaled FNAME:SCALE and --lora-init-without...

- **claim:** llama-server runtime LoRA works on any quantized GGUF base. Flags: --lora (comma-separated, several adapters), --lora-scaled FNAME:SCALE and --lora-init-without-apply. GET/POST /lora-adapters reads and sets global scales by adapter id. A per-request "lora" field [{id, scale}] overrides the global setting, and adapters not listed get scale 0. Several adapters can be summed with different weights.
- **verdict:** corrected

**corrected_claim:**

llama-server applies LoRA at runtime on top of quantized GGUF bases. Each adapter is computed as a separate low-rank path, B(A·x)·scale, added to the base matmul, so the base quant type does not matter. There are two small exceptions: Hadamard-folded ('prism.hadamard') models refuse LoRA on token_embd and a tied output, and LoRA norm-vector tensors are ignored. Flags: --lora (comma-separated), --lora-scaled FNAME:SCALE, --lora-init-without-apply. GET/POST /lora-adapters reads and sets global scales by adapter id (ids follow startup order; a POST that omits an id sets it to 0). A NON-EMPTY per-request "lora" list overrides the global scales, and adapters it omits get 0. An EMPTY list falls back to the global scales, so to turn every adapter off for one request you must list each id with scale 0. Several adapters are summed with independent weights. Requests with different LoRA sets are not batched together, and changing a slot's LoRA set clears its prompt cache (except for aLoRA).


**evidence:**

Primary. tools/server/README.md documents the three flags and the GET/POST /lora-adapters semantics. It also says: "requests with different LoRA configurations will not be batched together". server-schema.cpp: the 'lora' field says "Adapters not listed default to scale 0.0". server-context.cpp: get_task_lora() returns `task.params.lora.empty() ? params_base.lora_adapters : construct_lora_list(...)`. construct_lora_list sets unlisted ids to 0.0 and is also used by SET_LORA. launch_slot_with_task clears the slot cache when lora_should_clear_cache() is true, keeps it for aLoRA, and errors on two aLoRAs in one request. llama-graph.cpp build_lora_mm loops over every active adapter and adds ggml_scale(B·(A·x)) with scale = adapter_scale*alpha/rank, so multiple adapters are summed. llama-adapter.cpp puts LoRA tensors in the base tensor's buffer type, falling back to a plain CPU buffer when the base uses a repacked 'extra' CPU buffer. It validates shapes ("maybe wrong base model?") and throws for a "prism.hadamard latent lookup table". It skips '_norm.weight' tensors ("TODO: add support for norm vector").


**sources:**

- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/README.md
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/server-schema.cpp
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/server-context.cpp
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/src/llama-graph.cpp
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/src/llama-adapter.cpp


### 4. llama-server cannot load a new adapter file while running. POST /lora-adapters only changes the strength of adapters loaded at startup. A new nightly adapter th...

- **claim:** llama-server cannot load a new adapter file while running. POST /lora-adapters only changes the strength of adapters loaded at startup. A new nightly adapter therefore means restarting the process. Router mode does the restart for you: a presets INI with lora keys plus GET /models?reload=1 unloads a running model whose preset changed, and it autoloads on the next request.
- **verdict:** confirmed
- **corrected_claim:** llama-server cannot load a new adapter file while running. POST /lora-adapters only changes the strength of adapters loaded at startup. A new nightly adapter therefore means restarting the process. Router mode does the restart for you: a presets INI with lora keys plus GET /models?reload=1 unloads a running model whose preset changed, and it autoloads on the next request.

**evidence:**

Primary. server.cpp registers only GET and POST /lora-adapters (comment: "LoRA adapters hotswap"), and in router mode both go through models_routes proxy_get/proxy_post. In SET_LORA, construct_lora_list() copies params_base.lora_adapters and changes only the scales. README: "You can add adapters using `--lora` when starting the server." No upstream load endpoint exists. The CambrianTech fork PR #26 (merged into the fork 2026-09-27) adds POST /lora-adapters/load and /unload and cites no upstream PR. Router: presets map CLI args to INI keys. GET /models?reload=1 means "If a model is running but updated or removed from the source, it will be unloaded". server-models.cpp unloads running models whose preset_options_for_compare() differs, logging "(reload) unloading model ... (source updated or removed)". Defaults: --models-autoload on, --models-max 4, --models-memory-margin does LRU unloading, and the preset 'stop-timeout' waits 10 s before forcing termination. Nuances the researcher did not state: (a) change detection compares preset option strings, not file contents. Overwriting the adapter at the same path will NOT trigger an unload, so each night's adapter needs a new versioned path. (b) The limit is in the HTTP server only: libllama exposes llama_adapter_lora_init, llama_adapter_lora_free and llama_set_adapters_lora, so a custom host process can hot-load adapters into a running model. (c) Waking from --sleep-idle-seconds re-runs common_init_from_params and re-reads adapter paths, but that is a full model reload as well.


**sources:**

- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/server.cpp
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/server-context.cpp
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/server-models.cpp
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/README.md
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/include/llama.h
- https://github.com/CambrianTech/llama.cpp/pull/26


### 5. MoE in llama.cpp is supported at runtime but only partly in the adapter converter. The runtime applies LoRA to expert tensors and to Qwen3.5 hybrid (linear-atte...

- **claim:** MoE in llama.cpp is supported at runtime but only partly in the adapter converter. The runtime applies LoRA to expert tensors and to Qwen3.5 hybrid (linear-attention) layers. The converter handles older per-expert Linear LoRA but not PEFT target_parameters (fused 3D expert) LoRA, which is what transformers v5 and Unsloth produce for MoE experts. Other converter caveats: the Qwen3.5 fix landed only on 2026-09-30, and rsLoRA scaling is currently ignored.
- **verdict:** confirmed
- **corrected_claim:** MoE in llama.cpp is supported at runtime but only partly in the adapter converter. The runtime applies LoRA to expert tensors and to Qwen3.5 hybrid (linear-attention) layers. The converter handles older per-expert Linear LoRA but not PEFT target_parameters (fused 3D expert) LoRA, which is what transformers v5 and Unsloth produce for MoE experts. Other converter caveats: the Qwen3.5 fix landed only on 2026-09-30, and rsLoRA scaling is currently ignored.

**evidence:**

Primary. llama-graph.cpp build_lora_mm_id applies LoRA to gate_up/up/gate/down _exps through ggml_mul_mat_id. src/models/qwen35moe.cpp calls build_lora_mm on wqkv, wqkv_gate, ssm_beta, ssm_alpha, ssm_out, wo and the shared-expert gate. convert_lora_to_gguf.py: LoraTorchTensor supports torch.stack and torch.cat (per-expert stacking). It reads only lparams["lora_alpha"], with no use_rslora or alpha_pattern handling. --outtype is f32/f16/bf16/q8_0/auto (default f32). Base config comes from --base or --base-model-id, or else from the HF Hub, so pass --base when offline. Embedding nuance: the converter exits on FULL embed_tokens/lm_head weights (resized vocab or modules_to_save). It accepts lora_embedding_A/B, and raises ValueError if lm_head LoRA targets a tied-embedding base. Unsloth PR #19325 (merged 2026-11-25): "the converter maps Linear LoRA only, and PEFT trains MoE experts through target_parameters", which fails with "Can not map tensor 'model.layers.0.mlp.experts.base_layer.weight'"; it advises exporting a merged GGUF or keeping safetensors, and says "llama.cpp already loads per-expert LoRA tensors". llama.cpp PR #28324 (merged 2026-09-30 by CISC) fixed #21125, a crash in _reorder_v_heads. Issue #31879 (opened 2026-11-08) is still open, as is fix PR #31882. Workaround: lora_alpha = alpha·√r with use_rslora=false, which the reporter measured at max logit diff 0. Axolotl docs: "Transformers v5 changed MoE expert layers from nn.Linear to fused nn.Parameter (3D+ tensors)"; expert LoRA goes through lora_target_parameters, and lora_dropout must be 0.


**sources:**

- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/src/llama-graph.cpp
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/src/models/qwen35moe.cpp
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/convert_lora_to_gguf.py
- https://github.com/unslothai/unsloth/pull/19325
- https://github.com/ggml-org/llama.cpp/pull/28324
- https://github.com/ggml-org/llama.cpp/issues/31879
- https://raw.githubusercontent.com/axolotl-ai-cloud/axolotl/main/docs/expert_quantization.qmd
- https://raw.githubusercontent.com/axolotl-ai-cloud/axolotl/main/examples/qwen3.5/README.md


### 6. vLLM supports real runtime hot-swap. With VLLM_ALLOW_RUNTIME_LORA_UPDATING=True it exposes /v1/load_lora_adapter (with load_inplace) and /v1/unload_lora_adapter...

- **claim:** vLLM supports real runtime hot-swap. With VLLM_ALLOW_RUNTIME_LORA_UPDATING=True it exposes /v1/load_lora_adapter (with load_inplace) and /v1/unload_lora_adapter, and a LoRAResolver plugin can auto-load an adapter by name from a local folder. Requests pick an adapter by model name, and different adapters are batched together up to max_loras. Caveats: in-place reload from the same path does not invalidate the prefix cache; LoRA does not work with speculative decoding; one adapter per request.
- **verdict:** confirmed
- **corrected_claim:** vLLM supports real runtime hot-swap. With VLLM_ALLOW_RUNTIME_LORA_UPDATING=True it exposes /v1/load_lora_adapter (with load_inplace) and /v1/unload_lora_adapter, and a LoRAResolver plugin can auto-load an adapter by name from a local folder. Requests pick an adapter by model name, and different adapters are batched together up to max_loras. Caveats: in-place reload from the same path does not invalidate the prefix cache; LoRA does not work with speculative decoding; one adapter per request.

**evidence:**

Primary. docs/features/lora.md documents both endpoints and load_inplace ("commonly occurs in asynchronous reinforcement learning setups"). The filesystem resolver needs VLLM_PLUGINS=lora_filesystem_resolver plus VLLM_LORA_RESOLVER_CACHE_DIR. There is also an HF-Hub resolver, which downloads remotely, so avoid it for local-only use. Resolvers fire only for names not yet loaded, so nightly swaps need versioned names or an explicit load_inplace. Security warning: "should not be used in production unless it is an isolated, fully trusted environment." serving.py keeps the old lora_int_id on reload and warns that "Prefix-cache blocks computed with its previous weights are not invalidated; load changed weights from a new path". config/lora.py: max_lora_rank defaults to 16 (allowed 1, 8, 16, 32, 64, 128, 256, 320, 512); max_loras defaults to 1; max_cpu_loras defaults to max_loras; max_expert_lora_rank exists. The default_mm_loras docstring says "we currently only support one lora adapter per prompt", which confirms one adapter per request from a primary source. Feature matrix: LoRA x speculative decoding is ❌; LoRA x CUDA graph and LoRA x APC are ✅; LoRA is ✅ on Ampere and x86 CPU. I found no explicit code guard in the current runner, so read the ❌ as 'unsupported per docs'. The supported-models table matches the claim (including GLM-4.7-Flash ✅). Gemma 3n has no LoRA, and neither does Gemma 4 Unified (gemma-4-12B-it). PyPI: vLLM 0.34.0 uploaded 2026-11-16T23:50. Releases come about every 2 weeks, so 0.35 is likely imminent.


**sources:**

- https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/lora.md
- https://raw.githubusercontent.com/vllm-project/vllm/main/vllm/entrypoints/openai/models/serving.py
- https://raw.githubusercontent.com/vllm-project/vllm/main/vllm/config/lora.py
- https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/README.md
- https://raw.githubusercontent.com/vllm-project/vllm/main/docs/models/supported_models.md
- https://pypi.org/pypi/vllm/json


### 7. vLLM LoRA on quantized bases: dense LoRA on AWQ and GPTQ-Int4 is tested in CI, including tensor parallelism 2. For MoE LoRA, MXFP4, FP8, GPTQ, AWQ and compresse...

- **claim:** vLLM LoRA on quantized bases: dense LoRA on AWQ and GPTQ-Int4 is tested in CI, including tensor parallelism 2. For MoE LoRA, MXFP4, FP8, GPTQ, AWQ and compressed-tensors are listed as working; bitsandbytes and GGUF are not. On an RTX 3090 (Ampere), FP8 runs as weight-only through Marlin kernels. MoE adapters come in a per-expert 2D or a fused 3D (PEFT) layout; using 3D adapters on a 2D-wrapper model such as Qwen3-MoE needs --enable-mixed-moe-lora-format plus is_3d_lora_weight.
- **verdict:** confirmed
- **corrected_claim:** vLLM LoRA on quantized bases: dense LoRA on AWQ and GPTQ-Int4 is tested in CI, including tensor parallelism 2. For MoE LoRA, MXFP4, FP8, GPTQ, AWQ and compressed-tensors are listed as working; bitsandbytes and GGUF are not. On an RTX 3090 (Ampere), FP8 runs as weight-only through Marlin kernels. MoE adapters come in a per-expert 2D or a fused 3D (PEFT) layout; using 3D adapters on a 2D-wrapper model such as Qwen3-MoE needs --enable-mixed-moe-lora-format plus is_3d_lora_weight.

**evidence:**

Primary. tests/lora/test_quant_model.py tests vllm/Qwen3-0.6B-GPTQ-Int4 and vllm/Qwen3-0.6B-AWQ. Its test_quant_model_tp_equality runs tensor_parallel_size=2 and skips if fewer than 2 GPUs are present. Issue #29424 (opened 2025-11-25; closed as not planned/stale 2026-05-20) has the MoE table: MXFP4 gpt-oss-20b, FP8, GPTQ, AWQ and compressed_tensors w4a16 are ✅; bnb offline, bnb online and GGUF are ❌. Linked PRs #30442 and #32590 have unknown status, and the table is a Nov-2025 snapshot. Separate corroboration: Unsloth's vision.py refuses bnb sparse-MoE with fast_inference because "vLLM's MoE LoRA layer rejects the bnb MoE method ... (vLLM 0.31 lora/layers/fused_moe.py)" and "vLLM does not serve LoRA on bitsandbytes MoE experts". Quantization README: llm-compressor FP8 W8A8 is ❌ on Ampere and Marlin (GPTQ/AWQ/FP8/FP4) is ✅. When activation-quant kernels are missing, vLLM falls back by default to weight-only kernels (W8A8 runs as W8A16; MarlinExperts for MoE). This is logged as a warning, and VLLM_STRICT_QUANT_SCHEME=1 forbids it. lora.md: 2D keys look like ...experts.{idx}.gate_proj.lora_A, 3D keys like ...experts.gate_up_proj.lora_A. A 2D-wrapper model such as Qwen3-MoE needs enable_mixed_moe_lora_format=True and is_3d_lora_weight=True, otherwise loading raises ValueError.


**sources:**

- https://raw.githubusercontent.com/vllm-project/vllm/main/tests/lora/test_quant_model.py
- https://github.com/vllm-project/vllm/issues/29424
- https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/quantization/README.md
- https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/lora.md
- https://raw.githubusercontent.com/unslothai/unsloth/main/unsloth/models/vision.py


### 8. Merge-and-requantize works in all three runtimes but costs a lot each night. Path A (PyTorch): PEFT merge_and_unload on the BF16 base, then convert_hf_to_gguf.p...

- **claim:** Merge-and-requantize works in all three runtimes but costs a lot each night. Path A (PyTorch): PEFT merge_and_unload on the BF16 base, then convert_hf_to_gguf.py, then llama-quantize. Path B (GGUF-only, low RAM): keep a BF16 GGUF master copy, then convert_lora_to_gguf.py, then llama-export-lora (works one tensor at a time), then llama-quantize. A PyTorch merge needs about 2 bytes per parameter of RAM: about 16GB for 8B, but about 61GB for 30B, which is impractical on a 64GB host.
- **verdict:** corrected

**corrected_claim:**

Merge-and-requantize works for all three runtimes, and for Ollama >=0.34.1 it is the only nightly path. Path A: PEFT merge on the BF16 base, then convert_hf_to_gguf.py (lazy by default), then llama-quantize. Path B: BF16 GGUF master, then convert_lora_to_gguf.py, then llama-export-lora (CPU, one tensor at a time), then a single llama-quantize from 16-bit. In export-lora, a BF16 base keeps BF16 output. With a quantized base, merged tensors are dequantized and written as F16 while untouched tensors are copied unchanged, so a 16-bit master is needed to avoid --allow-requantize. Only a NAIVE in-memory PEFT merge needs about 2 bytes/param of RAM (~16 GB for 8B, ~61 GB for 30B). Streaming merges avoid this: llama-export-lora, and Unsloth's streaming merged save (unsloth-zoo PR #2655, MERGED 2026-11-22; its CPU backend holds one merged tensor at a time). Nightly wall-clock times are unmeasured and must be benchmarked locally.


**evidence:**

Primary. export-lora.cpp: throws "split model is not yet supported" and "quantized LoRA adapters is not supported, please retry with f16 or f32". get_out_tensor_type keeps F32/BF16 and otherwise F16. Non-F32 base tensors are dequantized to F32 before merging. copy_tensor writes non-LoRA tensors byte-for-byte. All adapters must share one tensor list. Merging runs on the ggml CPU backend. convert_hf_to_gguf.py: --no-lazy "use more RAM by computing all outputs before writing"; --use-temp-file; --outtype default auto. tools/quantize/README.md still says "memory and disk requirements are the same" (8B: 32.1 GB F32, 4.9 GB Q4_K_M). It now also has --max-buffer-size (default 8192 MiB) to "cap the amount of tensor rows kept in memory while quantizing one tensor", so the README statement is stale. --allow-requantize "can severely reduce quality". Ollama import.mdx: GGUF must be pre-quantized. CORRECTION: unsloth-zoo PR #2655 ("CPU merged save / GGUF staging: stream from the live model instead of deep-copying it") was merged on 2026-11-22, not left open. Before it, the copy "needed about twice the model in RAM". Measured on Qwen3-0.6B, peak RAM went from about +2.7 GiB to +295 MiB (fp32) and from +2.4 to +1.18 GiB (bf16). modules_to_save, IA3, DoRA, 4-bit models and some transformers-5 conversions still use the copying path. The 5-10 min (8B) and 15-45 min (30B) timings are the researcher's memory and remain unverifiable.


**sources:**

- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/export-lora/README.md
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/export-lora/export-lora.cpp
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/quantize/README.md
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/convert_hf_to_gguf.py
- https://raw.githubusercontent.com/ollama/ollama/main/docs/import.mdx
- https://github.com/unslothai/unsloth-zoo/pull/2655


### 9. Training memory rules out a 30B-A3B MoE as the nightly-learning reasoner on a 24GB card in late 2026. Unsloth puts 16-bit LoRA on Qwen3-30B-A3B at about 63GB of...

- **claim:** Training memory rules out a 30B-A3B MoE as the nightly-learning reasoner on a 24GB card in late 2026. Unsloth puts 16-bit LoRA on Qwen3-30B-A3B at about 63GB of VRAM and says 4-bit QLoRA on MoE models is not recommended because bitsandbytes does not support it. A dense 8-14B model is the realistic nightly LoRA target on 1-2x 24GB.
- **verdict:** corrected

**corrected_claim:**

On a single 24 GB card, nightly LoRA on a ~30B-A3B MoE is marginal at best, and expert-LoRA does not fit. Measurements: Axolotl puts GLM-4.7-Flash (30B-A3B) QLoRA at ~24 GiB without expert LoRA and ~34 GiB with expert LoRA (seq 2048, measured on a 48 GB card). Its FSDP2 2-GPU run is ~29 GiB per GPU, so 2x24 GB does not rescue it. Qwen3-30B-A3B NVFP4 MoE-LoRA is ~31 GiB at 2k. Unsloth's own Qwen3.5-35B-A3B notebook uses 16-bit LoRA on an A100-80GB. The reason is no longer 'bitsandbytes cannot quantize MoE'. Axolotl's quantize_moe_experts (bnb NF4/int8 at load) and Unsloth's opt-in UNSLOTH_MOE_EXPERTS_QUANTIZE=nf4|mxfp4|nvfp4 now quantize transformers-v5 fused expert stacks. The binding limit is memory. A dense 8-14B model is the comfortable nightly target on 1x24 GB. A dense ~27B QLoRA is borderline on one 24 GB card (Unsloth Qwen3.8-27B: peak ~22.5 GB at 1k context, r=8; Unsloth recommends a 40 GB card) and workable on 2x24 GB.


**evidence:**

Primary (GitHub sources). Axolotl docs/expert_quantization.qmd: v5 fused experts stop bitsandbytes from quantizing them at load, and quantize_moe_experts fixes this ("GLM-4.7-Flash QLoRA drops from ~127GiB to ~23GiB reserved memory"). examples/glm47-flash/README.md: "QLoRA no target experts (1x48GB @ ~24GiB/GPU); target experts (~34GiB/GPU); QLoRA FSDP2 (2x48GB @ ~29GiB/GPU)"; LoRA ~35 GiB, or OOM with experts. examples/qwen3/README.md: "NVFP4 MoE-LoRA (~31 GiB at sequence_len 2048, ~58 GiB at 16k tokens/step)". Axolotl's Qwen3.5-27B dense QLoRA example lists ~47 GiB peak at seq 2048. Unsloth main packed_expert_loader.py: quantize_moe_experts_if_requested reads "UNSLOTH_MOE_EXPERTS_QUANTIZE=nvfp4|mxfp4|nf4: round-to-nearest the 16-bit routed-expert stacks after load" (it quantizes after load, so the peak at load may still be high). Unsloth notebooks: Qwen3_5_MoE.ipynb uses load_in_4bit=False on an A100-SXM4-80GB with transformers==5.2.0. Qwen3.8_(27B)-Conversational.ipynb says "Peaks near 22.5 GB in 4-bit: one 40 GB card (A100), or two 16 GB cards" at max_seq_length=1024. The 63 GB figure and the 'not recommended' wording could not be checked: unsloth.ai and docs.axolotl.ai were unreachable from this session (network allowlist), and the WebSearch budget ran out partway through. The older Unsloth figure of 17.5 GB for Qwen3-30B-A3B QLoRA is from memory and predates the transformers-v5 fused-expert layout.


**sources:**

- https://raw.githubusercontent.com/axolotl-ai-cloud/axolotl/main/docs/expert_quantization.qmd
- https://raw.githubusercontent.com/axolotl-ai-cloud/axolotl/main/examples/glm47-flash/README.md
- https://raw.githubusercontent.com/axolotl-ai-cloud/axolotl/main/examples/qwen3/README.md
- https://raw.githubusercontent.com/axolotl-ai-cloud/axolotl/main/examples/qwen3.5/README.md
- https://raw.githubusercontent.com/unslothai/unsloth/main/unsloth/models/packed_expert_loader.py
- https://raw.githubusercontent.com/unslothai/notebooks/main/nb/Qwen3_5_MoE.ipynb
- https://raw.githubusercontent.com/unslothai/notebooks/main/nb/Qwen3.8_(27B)-Conversational.ipynb
- https://unsloth.ai/docs/basics/faster-moe



## missed_points

- Hot-swapping in llama.cpp is limited by the HTTP server, not the library. include/llama.h exposes llama_adapter_lora_init, llama_adapter_lora_free and llama_set_adapters_lora, which can be called at any time on a loaded model. llama-cpp-python 0.3.38 (PyPI, 2026-11-23) ships these low-level bindings; its high-level Llama() takes only one lora_path at init and disables mmap when it is set. A small custom host process (for example inside the brainstem) could therefore load each night's adapter into a running model without reloading the base. Sources: raw.githubusercontent.com/ggml-org/llama.cpp/master/include/llama.h and raw.githubusercontent.com/abetlen/llama-cpp-python/main/llama_cpp/llama.py (primary).
- Router-mode gotchas for nightly swaps. (a) Reload detection compares preset option strings (server-models.cpp preset_options_for_compare), so write each adapter to a new versioned path; overwriting the same file is not detected. (b) Per-request adapter ids are positional (the order of --lora at startup), so after each reload clients must re-read GET /lora-adapters and map by path. (c) In-flight requests get the preset 'stop-timeout' (default 10 s) before forced termination. Source: llama.cpp tools/server README and server-models.cpp (primary).
- Serving and nightly training share the GPU on every hardware tier, so the server must release VRAM without a restart. vLLM Sleep Mode does this: level 1 offloads weights to CPU RAM and drops the KV cache, level 2 discards the weights, controlled through the sleep/wake_up endpoints on CUDA. llama-server's router can do the same with POST /models/unload or --sleep-idle-seconds. Note that level-1 sleep needs host RAM equal to the weights, which competes with the 64 GB budget. Source: raw.githubusercontent.com/vllm-project/vllm/main/docs/features/sleep_mode.md (primary).
- To stay portable across both runtimes, train plain LoRA. vLLM's peft_helper rejects DoRA, lora_bias, modules_to_save (except classifier/score), aLoRA, PiSSA/OLoRA/CorDA/LoftQ inits, layer_replication, BD-LoRA and QALoRA. vLLM also skips embedding/lm_head LoRA unless enable_lora_embedding_modules is set. vLLM handles rsLoRA, rank_pattern and alpha_pattern correctly, but the llama.cpp converter reads only lora_alpha (rsLoRA and alpha_pattern are ignored) and exits on full embed_tokens/lm_head tensors. In practice: never add new special tokens, and bake rsLoRA into alpha before GGUF conversion. Source: raw.githubusercontent.com/vllm-project/vllm/main/vllm/lora/peft_helper.py and convert_lora_to_gguf.py (primary).
- Adapters are tied to one exact base checkpoint. llama-adapter.cpp validates tensor names and shapes ("maybe wrong base model?"), and vLLM requires the adapter to match its base. So a 'growth spurt' to a larger base cannot carry over adapters: identity and skills must be re-learned from the stored replay data, which therefore has to be kept as the real long-term asset. Related advice (memory, unverified): QLoRA adapters trained against an NF4 base and served on a GGUF Q4_K_M or AWQ base see a different quantization of the same weights, so nightly evaluation gates should run on the exact quant that is served.
- The researcher's notes treat MoE adapters as all-or-nothing, but there is a workable split. Attention-only LoRA on an MoE converts to GGUF and runs in llama-server; for Qwen3.5 this includes the Gated-DeltaNet in_proj_qkv, in_proj_z and out_proj projections, since the Sept-30 converter fix. Axolotl's Qwen3.5-35B-A3B QLoRA example leaves expert targeting commented out. Routed-expert LoRA (PEFT target_parameters, 3D) can currently be served only by vLLM (3D layout) or by merging. Sources: Axolotl examples/qwen3.5/README.md, llama.cpp PR #28324, Unsloth PR #19325 (primary).
- The runtimes differ on combining adapters. llama-server sums any number of adapters per request with arbitrary scales, for example a stable 'identity' adapter plus a nightly 'skills' adapter, or yesterday's adapter blended with today's. It also supports aLoRA, which keeps the KV cache when an adapter is activated. vLLM allows exactly one adapter per request and rejects aLoRA. In llama-server, requests with different LoRA sets are not batched and a set change clears the slot cache, so separate slots (-np) should be used per adapter set. Sources: llama.cpp server-context.cpp and README; vLLM config/lora.py and peft_helper.py (primary).
- llama.cpp cannot do the nightly training. Its own llama-finetune is still described as WIP ("technically functional (for FP32 models and limited hardware setups)", Llama-3.2-1B in 24 GB), so training stays in PyTorch. Current versions on PyPI: transformers 5.25.1 (2026-12-02), PEFT 0.22.0 (2026-11-19), Unsloth 2026.11.13 (2026-11-30), Axolotl 0.21.1 (2026-10-27), bitsandbytes 0.50.2 (2026-08-27). transformers v5's fused-expert layout is now the default for MoE. Sources: llama.cpp examples/training/README.md and pypi.org JSON API (primary).
- vLLM defaults must be changed for this use. max_loras=1 means yesterday's and today's adapters cannot be A/B-tested side by side, so set it to at least 2. max_lora_rank=16 caps rank (allowed values 1, 8, 16, 32, 64, 128, 256, 320, 512), and MoE has max_expert_lora_rank. Runtime updating carries a 'fully trusted environment only' warning, and the HF-Hub resolver downloads remotely, so disable it for a local-only system. vLLM preallocates most of the VRAM, which matters for co-hosting embedding, ASR or vision models on one GPU (memory, standard behaviour). Sources: vLLM config/lora.py and docs/features/lora.md (primary).
- If Ollama stays in the stack, every nightly adapter becomes a full merge, quantize and `ollama create` cycle. Each version stores a complete new GGUF blob, and Ollama serves through its own pinned llama-server build (release notes say "bump llama-server"), so it lags upstream llama.cpp. On Linux the safetensors/MLX path is a separate *-mlx asset built against CUDA 13. Using llama-server in router mode, or vLLM, directly as the brainstem's backend removes that cycle. Upstream llama.cpp now also ships a unified `llama` CLI (`llama serve`) through the llama.app installer. Sources: Ollama Dockerfile, releases page, docs/import.mdx, and the llama.cpp README (primary).

