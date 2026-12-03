# Combined brief: Growing a modular brain: libraries of LoRA specialists, routing, adding and pruning specialists over time (2023-2026). Fact-check run 2026-12-02. Access limits: arxiv.org, aclanthology.org, openreview.net and huggingface.co were blocked by the network policy, and the shared WebSearch budget was already used up. Verification therefore relied on primary GitHub sources (raw.githubusercontent.com: vLLM, llama.cpp, SGLang, PEFT, and paper repos) and PyPI release metadata. Paper-level numbers I could not open are marked [memory] or unverifiable.

## topic

Growing a modular brain: libraries of LoRA specialists, routing, adding and pruning specialists over time (2023-2026). Fact-check run 2026-12-02. Access limits: arxiv.org, aclanthology.org, openreview.net and huggingface.co were blocked by the network policy, and the shared WebSearch budget was already used up. Verification therefore relied on primary GitHub sources (raw.githubusercontent.com: vLLM, llama.cpp, SGLang, PEFT, and paper repos) and PyPI release metadata. Paper-level numbers I could not open are marked [memory] or unverifiable.

## verdicts

### 1. 1. LoRA-expert libraries with routing improve small open models (~1-8B) on held-out tasks, but gains are a few points, and expert grouping (granularity) matters...

- **claim:** 1. LoRA-expert libraries with routing improve small open models (~1-8B) on held-out tasks, but gains are a few points, and expert grouping (granularity) matters more than the router.
- **verdict:** corrected

**corrected_claim:**

Routing over a LoRA library does help small models on held-out academic benchmarks, but how much depends on the baseline. Against uniform merging or one good multi-task adapter, the extra gain is small (about 0-3 points). Against the raw base model it can be large (+8 to +15 points on ARC and WinoGrande in PEFT's Phi-3-mini Arrow demo). It can also be negative on some tasks (BoolQ -1.2, HellaSwag -1.7 in the same demo) until the library is cleaned with GenKnowSub. How the library is built (granularity, clustering, removing shared general knowledge) matters at least as much as the router. The exact Arrow/MBC, LoraHub, PHATGOOSE and Self-MoE numbers could not be re-checked from the papers.


**evidence:**

[primary] PEFT main and v0.22.0 (2026-11-19) ship ArrowConfig (top_k default 3, router_temperature 1.0, use_gks for GenKnowSub, which cites ACL 2025 short 54) and create_arrow_model. The example arrow_phi3_mini.py uses 10 Model-Based-Clustering (MBC) FLAN cluster adapters on a 4-bit Phi-3-mini-4k-instruct. Results, base / Arrow / Arrow+GKS: ARC-C 45.2/54.2/55.9; ARC-E 68.9/84.0/84.7; WinoGrande 57.7/65.5/67.2; BoolQ 81.5/80.3/82.5; OBQA 43.0/44.8/47.2; HellaSwag 73.2/71.5/73.8. The file calls these a sanity check, not a benchmark. [primary] Text-to-LoRA README re-run on Mistral-7B-Instruct: base 55.96, one 479-task multi-task LoRA 66.7, T2L 67.05. So most of the gain over base comes from any multi-task adapter, and specialization adds tenths of a point. [primary] LoraHub README confirms COLM 2024 and per-task (not per-example) composition, and says it 'approaches' ICL, i.e. stays below it. reproduce_bbh.py samples 20 random Flan LoRAs and runs 40 nevergrad steps with 5 examples on FLAN-T5-large. The 27.0 to 34.7 BBH numbers are unverified; my memory is that ICL averaged higher (about 37), so 'roughly ICL quality' is generous. [primary] PHATGOOSE README: T5-XL LoRA experts, and each expert needs 'an additional, inexpensive training step of a gate'. [memory] Self-MoE: +6.5 points average over base, beats instance and weight merging, and specialization trades off non-target tasks. The Arrow numbers (1.8/2.5 private, 0.3/0 MBC) are unverifiable: the source was a secondary review and arxiv was blocked.


**sources:**

- https://raw.githubusercontent.com/huggingface/peft/main/src/peft/tuners/lora/config.py
- https://raw.githubusercontent.com/huggingface/peft/main/src/peft/tuners/lora/arrow.py
- https://raw.githubusercontent.com/huggingface/peft/main/examples/arrow_multitask/arrow_phi3_mini.py
- https://raw.githubusercontent.com/microsoft/mttl/main/projects/modular_llm/README.md
- https://raw.githubusercontent.com/SakanaAI/text-to-lora/main/README.md
- https://raw.githubusercontent.com/sail-sg/lorahub/main/README.md
- https://raw.githubusercontent.com/sail-sg/lorahub/main/reproduce_bbh.py
- https://raw.githubusercontent.com/r-three/phatgoose/main/README.md
- https://pypi.org/pypi/peft/json


### 2. 2. Routing beats merging and ensembling; training-free per-request routers keyed on task/embedding representations reach oracle-level selection in-domain and al...

- **claim:** 2. Routing beats merging and ensembling; training-free per-request routers keyed on task/embedding representations reach oracle-level selection in-domain and allow adding experts without retraining a joint router.
- **verdict:** corrected

**corrected_claim:**

Routers that are training-free or trained per expert do let you add or remove experts without retraining a joint gate, unlike X-LoRA and MoLE. Examples are Arrow SVD prototypes, task-catalog or embedding retrieval, and PHATGOOSE's independently trained per-expert gates. But 'routing beats merging' does not hold in general. With coarse, well-clustered experts, uniform merging gets almost all of the benefit; the researcher's own MBC evidence shows Arrow adding +0.3 or 0 points. Learned merges such as LoRA Soups CAT can win for multi-skill inputs. The 'oracle-level / 101.2%' and the 2026 TMLR and EMNLP results come from single, unreplicated papers I could not open.


**evidence:**

[primary] PEFT ArrowLoraLinearLayer.on_adapter_change detects added or removed adapters and lazily rebuilds prototypes, so experts can be added with no router training. The same code requires all adapters to share rank, weight shapes and target modules (check_loaded_lora_compatibility_arrow). It also computes every expert's A/B product densely for every token and then applies top-k weights, so cost grows with library size. [primary] PEFT X-LoRA doc: frozen adapters plus a trained scalings head, which is fixed to the adapter set. [primary] PHATGOOSE README: each expert needs its own cheap gate-training step, so it is not training-free but needs no joint retraining. [primary] LoraRetriever README confirms ACL Findings 2024 with released Llama-2 7B and 13B LoRAs. The '48 LoRAs' and 'retriever trained on 40% of tasks' details are unverified. Unverifiable (no access): arXiv 2603.03535, 2601.21795 (LoRAuter), 2607.23837 and aclanthology 2026.findings-emnlp.1390 (Latent-LoRA). Caution: in-domain 'oracle' comparisons assume a task catalog that matches the query distribution, which an open-ended agent workspace does not have.


**sources:**

- https://raw.githubusercontent.com/huggingface/peft/main/src/peft/tuners/lora/arrow.py
- https://raw.githubusercontent.com/huggingface/peft/main/docs/source/package_reference/xlora.md
- https://raw.githubusercontent.com/r-three/phatgoose/main/README.md
- https://raw.githubusercontent.com/StyxXuan/LoraRetriever/main/README.md
- https://raw.githubusercontent.com/aksh555/LoRA-Soups/main/README.md


### 3. 3. Token-/layer-level LoRA mixtures are too slow for live serving and unsupported by vLLM; the practical granularity is one routing decision per request.

- **verdict:** corrected

**corrected_claim:**

vLLM, and SGLang as well, apply exactly one adapter per request, so on that path the unit of routing is the request. 'Too slow for live serving' is overstated. X-LoRA costs about two forward passes per step, and mistral.rs serves X-LoRA mixing and per-request LoRA selection natively. llama.cpp blends several preloaded adapters per request with fixed scales. LoRAX merges adapters per request (linear, TIES, DARE) but looks unmaintained. Practical rule: make one routing decision per request. On vLLM that decision is a single adapter or a pre-merged one; on llama.cpp it can be a weighted blend. Keep token-level mixtures for offline experiments, or for mistral.rs if about 2x compute is acceptable.


**evidence:**

[primary] vLLM config/lora.py on main: 'we currently only support one lora adapter per prompt'. LoRARequest has a single lora_path. [primary] PEFT xlora.md: 'For each step, X-LoRA requires the base model to be run twice'. [primary] mistral.rs README: 'LoRA & X-LoRA with per-request LoRA selection and X-LoRA adapter mixing'. [primary] llama.cpp server README: a per-request 'lora': [{id, scale}] blends preloaded adapters. [primary] LoRAX merging guide: per-request merges. LoRA-Switch numbers are unverified because arxiv was blocked. Also, the quoted 2.4 ms/token for fp16 Llama2-7B would need about 5.6 TB/s of memory bandwidth at batch 1 (13.5 GB / 2.4 ms). That is above an A100's ~2 TB/s, so trust only the relative slowdown. Implication for vLLM: a per-request blend must be merged offline. An exact merge of k rank-r adapters needs rank up to k*r, which must fit under max_lora_rank (allowed values 1, 8, 16, 32, 64, 128, 256, 320, 512).


**sources:**

- https://raw.githubusercontent.com/vllm-project/vllm/main/vllm/config/lora.py
- https://raw.githubusercontent.com/vllm-project/vllm/main/vllm/lora/request.py
- https://raw.githubusercontent.com/huggingface/peft/main/docs/source/package_reference/xlora.md
- https://raw.githubusercontent.com/EricLBuehler/mistral.rs/master/README.md
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/README.md
- https://raw.githubusercontent.com/predibase/lorax/main/docs/guides/merging_adapters.md


### 4. 4. Weight merging and multi-adapter composition work worst at small scale and are prone to interference between skills.

- **verdict:** confirmed
- **corrected_claim:** Confirmed in direction, with one addition. Interference also shows up in routed per-token mixtures, not just static merges: in PEFT's Phi-3-mini Arrow demo, routing over 10 clustered adapters lowered BoolQ and HellaSwag below the base until general-knowledge subtraction (GenKnowSub) was applied. Learned layer-wise merge weights (LoRA Soups CAT) can beat data mixing for 2-skill composition but have to be trained.

**evidence:**

[memory] Yadav et al. (arXiv 2410.03617): instruction-tuned and larger bases merge more easily; more experts can be merged at scale; merging methods converge at scale. I could not verify the venue (TMLR 2025). [memory] MoLE abstract: linear arithmetic composition can erode the base model's generative ability or each LoRA's traits. [unverified] Merge to Learn's science drop from coding+safety interference. [primary] LoRA-Soups README: CAT is implemented on PEFT 0.6.0 and the MoE baseline used mergoo. [primary] PEFT Arrow demo numbers: BoolQ 81.5 to 80.3 and HellaSwag 73.2 to 71.5 with Arrow; Arrow+GKS 82.5 and 73.8. [unverified] the routing-based CL (2511.01831) 'small models degrade more' inference.


**sources:**

- https://raw.githubusercontent.com/aksh555/LoRA-Soups/main/README.md
- https://raw.githubusercontent.com/huggingface/peft/main/examples/arrow_multitask/arrow_phi3_mini.py
- https://arxiv.org/abs/2410.03617
- https://aclanthology.org/2024.findings-emnlp.915
- https://arxiv.org/abs/2404.13628


### 5. 5. Adding a new adapter per new skill keeps old skills better than continuing to fine-tune one adapter and approaches full retraining at a fraction of compute; ...

- **claim:** 5. Adding a new adapter per new skill keeps old skills better than continuing to fine-tune one adapter and approaches full retraining at a fraction of compute; a single adapter re-fine-tuned nightly builds up forgetting.
- **verdict:** corrected

**corrected_claim:**

Expansion (a new adapter per skill, then routing or merging) preserves old skills better than re-fine-tuning one adapter without replay, at far less cost than retraining. The claim leaves out replay, which this project already plans. In continual full-parameter pretraining, LR re-warming and re-decaying plus 5-25% replay matched retraining from scratch: at 405M for both weak and strong shifts, and at 10B only for the weak English-to-English shift. That was never shown for nightly LoRA updates. So 'one adapter plus replay' is a baseline to measure against, not something to rule out. LoRA learns less and forgets less than full fine-tuning. Its intruder dimensions build up over sequential tasks, and PEFT now ships a mitigation (reduce_intruder_dimension) that trades some task skill for less forgetting.


**evidence:**

[primary] lora-tradeoffs README (Biderman et al., TMLR 2024): LoRA substantially underperforms full fine-tuning in code and math but better keeps out-of-domain performance; full fine-tuning perturbations have 10-100x higher rank than typical LoRA. [primary] PEFT lora.md cites Shuttleworth et al. (2410.21228): intruder dimensions 'lead to forgetting'. It implements peft.tuners.lora.intruders.reduce_intruder_dimension and warns it is 'always a trade-off' that needs a benchmark. [memory] Ibrahim et al. (TMLR 2024): the 10B runs covered only the weak shift. [memory] Merge to Learn reports 50-95% cost savings. [unverified] 2511.01831 '2.7x less training time' and its venue: it is listed as AACL 2026, but given its Nov-2025 arXiv date it may be AACL-IJCNLP 2025. [unverified] Shuttleworth et al. at NeurIPS 2025.


**sources:**

- https://raw.githubusercontent.com/danbider/lora-tradeoffs/main/README.md
- https://raw.githubusercontent.com/huggingface/peft/main/docs/source/package_reference/lora.md
- https://raw.githubusercontent.com/reeceshuttle/intruder-dimensions/main/README.md
- https://arxiv.org/abs/2403.08763
- https://aclanthology.org/2024.findings-emnlp.915
- https://arxiv.org/abs/2511.01831


### 6. 6. Adapters are a poor store for new facts; facts belong in retrieval memory, adapters should hold skills, formats, styles and procedures.

- **verdict:** confirmed
- **corrected_claim:** Confirmed for plain supervised fine-tuning of new facts into LoRA or full weights. Nuance: heavier recipes can inject knowledge into parameters, such as synthetic augmentation, self-study, context distillation, or PEFT's new Cartridges (a trained KV-cache prefix for a fixed corpus). They could later consolidate stable, often-used knowledge during 'sleep', but they cost more compute, and retrieval should stay primary.

**evidence:**

[memory] Sparse Memory Finetuning abstract (2510.15103): NaturalQuestions F1 drops 89% with full fine-tuning and 71% with LoRA, against 11% with sparse memory updates, at equal new-knowledge acquisition. It needs a memory-layer model; facebookresearch/memory exists. [memory] Gekhman et al. EMNLP 2024: unknown facts are learned slowly and, once learned, raise hallucination roughly linearly; early stopping helps. That study used full fine-tuning on closed-book QA. [primary] PEFT ships Cartridges: 'stores a compressed long-context representation as a parameterized KV-cache prefix' trained via self-study. [unverified] the 2605.03229 MedMCQA follow-up.


**sources:**

- https://arxiv.org/abs/2510.15103
- https://aclanthology.org/2024.emnlp-main.444
- https://raw.githubusercontent.com/huggingface/peft/main/docs/source/package_reference/cartridges.md
- https://raw.githubusercontent.com/facebookresearch/memory/main/README.md
- https://arxiv.org/abs/2605.03229


### 7. 7. Adapters are locked to their base model's weights; each sub-unit's lasting asset is its curated data and eval set; moving to a bigger base needs retraining o...

- **claim:** 7. Adapters are locked to their base model's weights; each sub-unit's lasting asset is its curated data and eval set; moving to a bigger base needs retraining or synthetic-data distillation (Trans-LoRA, Text-to-LoRA numbers).
- **verdict:** corrected

**corrected_claim:**

Yes, adapters are tied to the exact base weights. They are also tied to each runtime's format: vLLM loads PEFT directories, while llama.cpp needs a GGUF adapter made with convert_lora_to_gguf.py against the base config. So data, eval sets and lineage metadata are the durable assets. But Text-to-LoRA's advantage is overstated. In the authors' own re-run (repo README), T2L beats a 479-task multi-task LoRA by only about 0.3 points on Mistral-7B-Instruct (67.05 vs 66.7; base 55.96) and about 0.5 on Llama-3.1-8B (77.2 vs 76.7; base 73.0). That is not the roughly 2-point margin reported via The Batch (73.9 vs 71.9). The README also warns that SFT-trained T2L 'still generates reasonable LoRAs' from random descriptions. T2L checkpoints are per base model (Mistral-7B, Llama-8B, Gemma-2-2B). Trans-LoRA specifics were not re-checked.


**evidence:**

[primary] T2L README tables, retrained after a package-version mismatch. Mistral: base 55.96, ICL 61.04, MT LoRA 66.67/66.73, Hyperdecoders 66.89/66.80, T2L 67.02/67.05. Llama-8B: base 73.03, MT 76.60/76.67, T2L 77.19/77.09. Gemma-2-2B: base+ICL 63.45, T2L+ICL 66.1. The README also says 'vLLM is inherently non-deterministic when applying LoRA', which matters for eval gates. [primary] llama.cpp convert_lora_to_gguf.py converts PEFT adapters, including aLoRA invocation tokens, against the base model. [primary] vLLM --lora-modules accepts base_model_name for lineage. [memory] Training-free cross-model transfer (e.g. LoRA-X, ICLR 2025) only works between closely related bases and does not change the 'keep data and evals' conclusion. [unverified] Trans-LoRA's 'up to 10%' and discriminator details.


**sources:**

- https://raw.githubusercontent.com/SakanaAI/text-to-lora/main/README.md
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/convert_lora_to_gguf.py
- https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/lora.md
- https://arxiv.org/abs/2405.17258
- https://arxiv.org/abs/2506.06105


### 8. 8. vLLM multi-LoRA on one GPU: one adapter per request, max_loras per batch, CPU cache, runtime load/unload, in-place reload; works with prefix caching, chunked...

- **claim:** 8. vLLM multi-LoRA on one GPU: one adapter per request, max_loras per batch, CPU cache, runtime load/unload, in-place reload; works with prefix caching, chunked prefill, CUDA graphs, Ampere; NOT with speculative decoding; quantized bases work.
- **verdict:** corrected

**corrected_claim:**

Config facts are confirmed on main and on v0.34.0 (2026-11-16): max_lora_rank defaults to 16, chosen from {1, 8, 16, 32, 64, 128, 256, 320, 512}; max_loras defaults to 1 per batch; max_cpu_loras defaults to max_loras and must be at least that; lora_dtype is auto (the base dtype). Runtime /v1/load_lora_adapter and /v1/unload_lora_adapter need VLLM_ALLOW_RUNTIME_LORA_UPDATING, with a security warning. Resolver plugins exist for the local filesystem and HF Hub. load_inplace and base_model_name lineage exist. Corrections: (1) LoRA now runs with speculative decoding. The compatibility table still marks LoRA x SD incompatible, but the code rejects LoRA only with SD 'adaptive verification', and drafters run without the adapter. (2) The official example serves QLoRA (bitsandbytes via the out-of-tree vllm-bnb-plugin), AWQ and GPTQ bases with max_loras=4. (3) Embedding and lm_head LoRA are now off by default for all bases (opt in with --enable-lora-embedding-modules), and enabling lm_head LoRA disables prompt_logprobs deployment-wide. (4) Prefix-cache keys use (adapter name, path), so reloading in place from the same path reuses stale KV.


**evidence:**

[primary] vllm/config/vllm.py _validate_adaptive_verification: 'Adaptive verification is not currently compatible with LoRA' is the only LoRA/SD rejection, present in v0.34.0 and main. LoRAConfig.verify_with_model_config: 'Speculative decoding drafters don't run LoRA adapters.' v1/worker/gpu/lora_utils.py: 'One lm_head id per logits row: 1 + num_drafts rows per request under spec decode.' The suffix-decoding doc says its corpus is shared 'whatever their cache_salt or LoRA adapter'. docs/features/README.md (main and v0.34.0) still marks LoRA x SD incompatible, so the table is stale; test on the pinned version. [primary] lora_with_quantization_offline.py runs qlora_inference_example (bitsandbytes), AWQ and GPTQ with LoRA. bnb.md says support is provided by vllm-bnb-plugin. [primary] lora.md: 'By default, LoRA skips embedding modules (input embeddings and lm_head)' and 'Enabling lm_head LoRA ... disables prompt scoring for the deployment', including base-model requests. [secondary, contradicted] The forum statement that bnb QLoRA lacks adapter switching looks at least partly outdated. [primary] multilora_offline.py comments match the claim. Release cadence from PyPI: 0.22.1 (2026-06-05) to 0.34.0 (2026-11-16).


**sources:**

- https://raw.githubusercontent.com/vllm-project/vllm/main/vllm/config/lora.py
- https://raw.githubusercontent.com/vllm-project/vllm/v0.34.0/vllm/config/lora.py
- https://raw.githubusercontent.com/vllm-project/vllm/main/vllm/config/vllm.py
- https://raw.githubusercontent.com/vllm-project/vllm/main/vllm/v1/worker/gpu/lora_utils.py
- https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/speculative_decoding/suffix.md
- https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/README.md
- https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/lora.md
- https://raw.githubusercontent.com/vllm-project/vllm/main/examples/features/lora/lora_with_quantization_offline.py
- https://raw.githubusercontent.com/vllm-project/vllm/main/examples/features/lora/multilora_offline.py
- https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/quantization/bnb.md
- https://pypi.org/pypi/vllm/json


### 9. 9. llama.cpp can blend several preloaded adapters per request with scales, cannot hot-load new adapters, and will not batch requests with different adapter mixe...

- **claim:** 9. llama.cpp can blend several preloaded adapters per request with scales, cannot hot-load new adapters, and will not batch requests with different adapter mixes; other multi-LoRA servers are less suitable or less maintained.
- **verdict:** corrected

**corrected_claim:**

The llama.cpp facts are confirmed: --lora, --lora-scaled, --lora-init-without-apply, GET/POST /lora-adapters, per-request 'lora' [{id, scale}] with unlisted adapters at 0, the no-batching warning, no endpoint to load adapter files, and router mode that loads and unloads whole models. Additions and corrections: (a) llama.cpp supports Activated LoRA (aLoRA). The server keeps the slot's KV cache when switching from base to an aLoRA, allows only one aLoRA per request, and clears the cache on any change involving a standard LoRA. (b) You can effectively hot-add adapters by unloading and reloading a router-mode instance whose preset (INI keys map to CLI args) lists new --lora files. This reloads the model, which is cheap for a small GGUF. (c) SGLang is not 'less suitable'. It released 1.0.0 on 2026-12-01 and has runtime /load_lora_adapter and /unload_lora_adapter, pinned adapters, a CPU adapter cache with LRU or FIFO eviction, max_loras_per_batch=8 by default, the csgmv backend, and a radix cache isolated per LoRA. On GPU it is about as suitable as vLLM. (d) LoRAX looks stale: its last PyPI client release was 2024-09-18. TGI is in maintenance mode.


**evidence:**

[primary] llama.cpp tools/server/README.md (master): flag table; per-request lora field: 'requests with different LoRA configurations will not be batched together'; documented endpoints include /models/load and /models/unload but no LoRA-file loader; --models-preset INI. [primary] server-context.cpp: 'keeping cache for alora' and 'Cannot run multiple aLoRAs in a single request'. server-common.cpp lora_should_clear_cache keeps the cache only when moving from none or aLoRA to aLoRA. include/llama.h exposes llama_adapter_get_alora_invocation_tokens. [primary] SGLang arg_groups/fields/lora.py on main, v0.5.23 and v1.0.0 (max_loras_per_batch = 8, lora_backend = 'csgmv', max_loaded_loras, lora_eviction_policy lru/fifo); http_server.py has /load_lora_adapter, /load_lora_adapter_from_tensors and /unload_lora_adapter; radix_cache.py isolates KV per LoRA. PyPI: sglang 1.0.0 on 2026-12-01; lorax-client 0.6.3 on 2024-09-18 was the last release. [primary] TGI README: 'now in maintenance mode', recommends vLLM, SGLang and llama.cpp/MLX. [primary] mistral.rs README: per-request LoRA selection and X-LoRA.


**sources:**

- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/README.md
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/server-context.cpp
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/server-common.cpp
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/include/llama.h
- https://raw.githubusercontent.com/sgl-project/sglang/main/python/sglang/srt/arg_groups/fields/lora.py
- https://raw.githubusercontent.com/sgl-project/sglang/main/python/sglang/srt/entrypoints/http_server.py
- https://raw.githubusercontent.com/sgl-project/sglang/main/python/sglang/srt/mem_cache/radix_cache.py
- https://pypi.org/pypi/sglang/json
- https://raw.githubusercontent.com/predibase/lorax/main/README.md
- https://pypi.org/pypi/lorax-client/json
- https://raw.githubusercontent.com/huggingface/text-generation-inference/main/README.md
- https://raw.githubusercontent.com/EricLBuehler/mistral.rs/master/README.md


### 10. 10. Several small calls beat one bigger call when the small model already sometimes solves the problem and answers can be checked or voted; for hard problems or...

- **claim:** 10. Several small calls beat one bigger call when the small model already sometimes solves the problem and answers can be checked or voted; for hard problems or open-ended output without a verifier, a bigger model wins.
- **verdict:** confirmed
- **corrected_claim:** Confirmed, with one caveat that matters on 16-24 GB. The headline small-beats-large results with search relied on large verifiers: Liu et al.'s released setup pairs 0.5-32B policy models with up to a 72B PRM on 3x A100-80GB. On this hardware the verifier budget is the binding constraint. Use programmatic checks (tests, tool results, constraint or format checks) or plain self-consistency, and do not expect PRM-guided search wins to transfer.

**evidence:**

[memory] Snell et al.: more than 4x more efficient than best-of-N; FLOPs-matched, beats a 14x larger model where the small model has a non-trivial success rate; hard prompts favor pretraining compute. [memory] Wu et al.: Llemma-7B with REBASE beats Llemma-34B across budgets on MATH; the ~2x FLOPs and 128-sample details are unverified. [primary] The inference_scaling README confirms Llemma-7B/34B and a reward model. [memory] Liu et al. abstract: on MATH-500 and AIME24 a 3B model surpasses a 405B; the best strategy depends on policy, PRM and difficulty. [primary] The compute-optimal-tts README hardware table: '0.5B-32B policy model + 72B PRM' on 3x A100 80GB. [primary] More Agents README: TMLR 2024. [memory] Its Figure 1: Llama2-13B with about 15 agents matches Llama2-70B on GSM8K. [memory] Large Language Monkeys: SWE-bench Lite 15.9% to 56% with 250 samples; voting and reward models plateau beyond several hundred samples.


**sources:**

- https://arxiv.org/abs/2408.03314
- https://raw.githubusercontent.com/thu-wyz/inference_scaling/main/README.md
- https://raw.githubusercontent.com/RyanLiu112/compute-optimal-tts/main/README.md
- https://raw.githubusercontent.com/MoreAgentsIsAllYouNeed/More-Agents-Is-All-You-Need/master/README.md
- https://raw.githubusercontent.com/ScalingIntelligence/large_language_monkeys/main/README.md


### 11. 11. The multi-call patterns that pay off are sampling one strong configuration and voting/aggregating with adaptive stopping; multi-agent debate adds little ove...

- **claim:** 11. The multi-call patterns that pay off are sampling one strong configuration and voting/aggregating with adaptive stopping; multi-agent debate adds little over voting; mixing weaker agents lowers quality.
- **verdict:** confirmed

**corrected_claim:**

Confirmed. Small precision fixes: Self-MoA also names conditions where mixing models helps, and offers a sequential version that aggregates many outputs over rounds. For Adaptive-Consistency, '17 datasets, 3 LLMs, up to 7.9x' is the published version as I recall it; the repo README, from an earlier version, says 13 datasets, 2 LLMs, up to 6.0x, with under 0.1% accuracy drop in both. Note that Self-MoA aggregation is itself a long-context LLM call over all the samples, so its cost grows with sample count.


**evidence:**

[primary] Self-MoA README abstract: +6.6% over MoA on AlpacaEval 2.0 and +3.8% on average across MMLU, CRUX and MATH; 'mixing different LLMs often lowers the average quality'; identifies scenarios where mixing helps; sequential Self-MoA. The 0.17-0.35% figure is unverified. [primary] debate-or-vote README: NeurIPS 2025 Spotlight (Choi, Zhu, Li). [memory] Seven benchmarks; debate is a martingale over beliefs. [primary] AdaptiveConsistency README: EMNLP 2023; 13 datasets, 2 LLMs, up to 6.0x, under 0.1% drop. [memory] The EMNLP camera-ready says 17 datasets and 7.9x. [memory] Chen et al. NeurIPS 2024: accuracy is non-monotonic in the number of calls because query difficulty varies; the optimal call count can be estimated from a small sample.


**sources:**

- https://raw.githubusercontent.com/wenzhe-li/Self-MoA/main/README.md
- https://raw.githubusercontent.com/deeplearning-wisc/debate-or-vote/main/README.md
- https://raw.githubusercontent.com/Pranjal2041/AdaptiveConsistency/main/README.md
- https://aclanthology.org/2023.emnlp-main.761
- https://arxiv.org/abs/2403.02419


### 12. 12. On one GPU, extra samples from the same adapter are cheap, but every different adapter costs its own prefill and batch slot; in vLLM LoRA rules out speculat...

- **claim:** 12. On one GPU, extra samples from the same adapter are cheap, but every different adapter costs its own prefill and batch slot; in vLLM LoRA rules out speculative decoding; aLoRA exists only as a vLLM research fork.
- **verdict:** corrected

**corrected_claim:**

Mostly right for standard LoRA. Samples from one adapter share the prompt's prefix-cache blocks (vLLM n>1; llama.cpp n_cmpl). Different adapters do not share prefix KV in vLLM, because the cache key includes the LoRA name and path and only full blocks are cached. Decode for different adapters still co-batches cheaply (Punica SGMV) as long as max_loras >= k, so the per-adapter cost is mostly re-prefill plus slot memory. Corrections: (1) LoRA with speculative decoding now works in vLLM, except adaptive verification (see claim 8). (2) aLoRA is supported in mainline PEFT and in the llama.cpp server with KV reuse. vLLM mainline explicitly rejects aLoRA adapters. So on the CPU/llama.cpp stage, sub-units trained as aLoRAs CAN reuse the base model's prefill of the shared workspace context. (3) SGLang's 'up to 6.4x' throughput is for the whole system across workloads, not RadixAttention alone.


**evidence:**

[primary] Punica README: base-model batch latency is 'almost the same as when there's only one input'; SGMV preserves batching. [primary] vLLM design/prefix_caching.md: extra hashes include 'LoRA IDs'; 'We only cache full blocks'. kv_cache_utils.py (main and v0.34.0) keys on (lora_name, lora_path); v0.20.0 keyed on name only and v0.11.0 on int id. [primary] vllm/lora/peft_helper.py (main and v0.34.0): 'vLLM does not support Activated LoRA (aLoRA).' [primary] PEFT lora.md aLoRA section: KV is interchangeable with the base model before the invocation sequence; 'sped up by an order of magnitude or more'; r=32 suggested; cannot be merged; tokenization pitfalls, so use special tokens. [primary] The IBM activated-lora README is DEPRECATED in favor of PEFT. [primary] llama.cpp server: aLoRA cache retention, one aLoRA per request, and the cache is cleared when switching between standard LoRAs; README: n_cmpl. [unverified] the 2512.17910 research fork. [memory] SGLang paper: 'up to 6.4x' for SGLang overall.


**sources:**

- https://raw.githubusercontent.com/punica-ai/punica/master/README.md
- https://raw.githubusercontent.com/vllm-project/vllm/main/docs/design/prefix_caching.md
- https://raw.githubusercontent.com/vllm-project/vllm/main/vllm/v1/core/kv_cache_utils.py
- https://raw.githubusercontent.com/vllm-project/vllm/main/vllm/lora/peft_helper.py
- https://raw.githubusercontent.com/huggingface/peft/main/docs/source/package_reference/lora.md
- https://raw.githubusercontent.com/IBM/activated-lora/main/README.md
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/server-context.cpp
- https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/README.md
- https://arxiv.org/abs/2312.07104



## missed_points

- (load-bearing) Nightly hot-swaps in vLLM can reuse stale KV. On v0.34.0 and main, the prefix-cache key for a LoRA is (name, path). Reloading changed weights in place from the same path is 'not invalidated', and vLLM only logs a warning. On v0.20.0 the key was the name alone, so even a new path under the same name would reuse old KV; on v0.11.0 it was the integer id. Design rule: write each nightly adapter to a new versioned directory (keep the old one for rollback), pin the vLLM version, or call reset_prefix_cache after every swap. [primary] https://raw.githubusercontent.com/vllm-project/vllm/main/vllm/entrypoints/openai/models/serving.py , https://raw.githubusercontent.com/vllm-project/vllm/main/vllm/v1/core/kv_cache_utils.py
- (load-bearing) Activated LoRA (aLoRA) is the only mainstream way for several sub-units to share one prefill of the global-workspace context. It is supported in PEFT (training) and the llama.cpp server (the CPU infant stage); vLLM explicitly rejects it. Limits: it must be trained with invocation tokens; llama.cpp allows one aLoRA per request; it cannot be merged; PEFT suggests r around 32; use special tokens for invocation to avoid tokenization mismatches. This favors 'base model writes, sub-unit aLoRAs check, critique or classify' designs on the infant runtime. [primary] https://raw.githubusercontent.com/huggingface/peft/main/docs/source/package_reference/lora.md , https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/server-context.cpp
- (load-bearing) vLLM's compatibility table is stale on LoRA x speculative decoding. Recent code supports it, except adaptive verification. Drafters run without the adapter, so acceptance may drop on outputs with an adapter-specific style. Benchmark on the pinned version before planning around speculative decoding. [primary] https://raw.githubusercontent.com/vllm-project/vllm/main/vllm/config/vllm.py
- PEFT's Arrow needs every routed adapter to have the same rank, shapes and target modules. It computes all experts densely for every token before top-k weighting, so cost grows linearly with library size. It rebuilds prototypes automatically when adapters are added or removed. If you want Arrow-style mixing, standardize sub-unit adapter rank and targets, and prune the library to keep it fast. [primary] https://raw.githubusercontent.com/huggingface/peft/main/src/peft/tuners/lora/arrow.py
- Library hygiene steps exist and can sit behind eval gates. GenKnowSub (subtracting general-knowledge adapters, ACL 2025 short) turned Arrow's BoolQ and HellaSwag regressions into gains in PEFT's demo. PEFT's reduce_intruder_dimension trades some task skill for less forgetting. Both are candidate nightly 'consolidation' steps. [primary] https://raw.githubusercontent.com/huggingface/peft/main/examples/arrow_multitask/arrow_phi3_mini.py
- A single good general (multi-task) adapter is a strong baseline. In T2L's re-run it came within 0.3-0.5 points of generated specialists, and T2L produced reasonable LoRAs even from random descriptions. Pruning rule: keep a new sub-unit only if it beats the general adapter on its own held-out eval and does not regress shared evals. [primary] https://raw.githubusercontent.com/SakanaAI/text-to-lora/main/README.md
- Eval-gate determinism. vLLM's LoRA shrink uses atomic split-K by default, and the T2L authors saw run-to-run variance with LoRA in vLLM. For gate evals, use VLLM_BATCH_INVARIANT=1 (beta; needs compute capability 8.0 or higher, so an RTX 3090 qualifies) or split_k_reduction='kernel', or run repeated evals with confidence intervals. [primary] https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/batch_invariance.md , https://raw.githubusercontent.com/vllm-project/vllm/main/vllm/config/lora.py
- In vLLM, embedding and lm_head LoRA are off by default. Enabling lm_head LoRA disables prompt_logprobs for every request, base model included. Avoid giving sub-units new special tokens or lm_head changes if gates, scorers or the amygdala-style salience scoring rely on prompt logprobs. [primary] https://raw.githubusercontent.com/vllm-project/vllm/main/docs/features/lora.md
- Pre-merging a weighted blend for vLLM's one-adapter-per-request path: an exact merge of k adapters needs rank up to the sum of their ranks, which must fit the allowed max_lora_rank values, and every max_loras slot preallocates memory at max rank. Keep sub-unit ranks small and uniform, and validate any SVD-truncated merges with evals. [primary config; rank arithmetic is derived]
- Runtime options: SGLang 1.0.0 (2026-12-01) is a maintained GPU alternative to vLLM, with runtime LoRA load and unload, pinning and LRU eviction. vLLM's CPU backend also supports LoRA (avx512f recommended, avx2 'limited features'). With an AVX-512 CPU, one runtime could span the CPU-infant and GPU stages and avoid GGUF conversion and llama.cpp's lack of hot-loading; but then aLoRA is lost. [primary] https://raw.githubusercontent.com/vllm-project/vllm/main/docs/getting_started/installation/cpu.x86.inc.md
- Version churn is high. vLLM went from 0.22.1 to 0.34.0 between 2026-06-05 and 2026-11-16, roughly every two weeks. LoRA semantics changed between releases (prefix-cache keys, embedding LoRA now opt-in, the extra-vocab option removed). Pin versions and re-run safety gates on every runtime upgrade, not only on adapter changes. [primary] https://pypi.org/pypi/vllm/json
- Growing to a bigger base breaks routing features tied to the old base: Arrow prototypes come from adapter weights, and latent or GMM routers use base hidden states. A router that uses a separate frozen embedding model plus a task or skill catalog survives base upgrades. Arrow prototypes must be recomputed after adapters are retrained on the new base. [derived reasoning, not sourced]
- Verifier budget. Published small-model test-time-scaling wins used large PRMs (up to 72B). On 16-24 GB, build sub-units around cheap programmatic verifiers, and budget the verifier as its own GPU or CPU consumer in the brainstem scheduler. [primary] https://raw.githubusercontent.com/RyanLiu112/compute-optimal-tts/main/README.md
- Verification gap. arxiv.org, aclanthology.org, openreview.net and huggingface.co were blocked, and the web-search budget was exhausted. These were not re-checked against the papers: the Arrow/MBC numbers, LoraHub BBH averages, PHATGOOSE and Self-MoE results, LoRAuter, Lotfi et al. 2026, Latent-LoRA, LoRA-Switch latencies, Merge-to-Learn details, Sparse Memory Finetuning, the 2605.03229 MedMCQA follow-up, Trans-LoRA, and the 2512.17910 aLoRA vLLM fork. To fix that, allow arxiv.org and aclanthology.org in the environment's network settings, or ask in a follow-up turn to run more searches, before treating those numbers as settled.

