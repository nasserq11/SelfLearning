# Researcher report: Growing a modular brain: libraries of LoRA specialists, routing, adding and pruning specialists over time (2023-2026)

## topic

Growing a modular brain: libraries of LoRA specialists, routing, adding and pruning specialists over time (2023-2026)

## summary

The 2023-2026 evidence supports giving each region a small library of LoRA 'sub-units' plus a router. At 1-8B scale the gains are modest, a few points on held-out tasks, and they depend more on how experts are grouped than on how clever the router is. Arrow/MBC found that about 10 cluster-level experts made routing nearly unnecessary, while 256 per-task experts needed routing to gain about 2 points. Routing beats merging and ensembling (Lotfi et al. 2026). Training-free per-request routers (task catalogs, embedding prototypes, Gaussian mixtures over frozen embeddings) now match oracle selection in-domain and let you add experts without retraining a router. Merging gets weaker and more interference-prone at small scale, so an infant Gestalt should route rather than merge. Token- and layer-level mixtures (X-LoRA, MoLE, Arrow, PHATGOOSE) multiply decode latency 2.5-10x and do not fit vLLM, which applies exactly one LoRA per request. llama.cpp can blend several preloaded adapters per request but will not batch requests with different blends and cannot hot-load new adapters. For continual learning, training a new adapter per new skill comes close to full retraining at a fraction of the compute and protects old skills better than repeatedly fine-tuning one adapter, which builds up forgetting. Adapters are a poor place for new facts: LoRA still lost 71% on held-out QA while learning a fact stream, and fine-tuning on unknown facts raises hallucination, so facts belong in the hippocampus. 'Many small thinkers' pay off mainly as several samples from the best sub-unit with voting or a verifier, on tasks the small model sometimes solves. Debate adds little over voting, mixing weaker agents hurts, adaptive stopping cuts samples about 8x, and on one GPU each extra adapter costs its own prefill and batch slot. Caveat: arxiv.org, huggingface.co, openreview.net, proceedings.mlr.press and docs.vllm.ai were blocked by this session's network policy. Paper numbers therefore come from search-engine excerpts and should be re-checked. Serving facts were read directly from the vLLM and llama.cpp repos on GitHub (main branch, 2026-12-02).

## findings

### 1. Libraries of LoRA experts with routing do improve small open models (about 1-8B) on held-out tasks, but gains are a few points, and how experts are grouped (gra...

- **claim:** Libraries of LoRA experts with routing do improve small open models (about 1-8B) on held-out tasks, but gains are a few points, and how experts are grouped (granularity) matters more than the router.

**evidence:**

Arrow/MBC (Ostapenko et al., ICML 2024) built its library from 256 Flan tasks on Phi-2 (2.7B) and Mistral-7B. With 256 per-task 'private' experts, Arrow beat uniform averaging by about 1.8 points (Phi-2) and 2.5 points (Mistral). With 10 model-based-cluster experts, routing added only about 0.3 points (Phi-2) or nothing (Mistral). These numbers come from a secondary review because arxiv was blocked. HF PEFT now ships Arrow (ArrowConfig, create_arrow_model, top_k, router_temperature, plus GenKnowSub), with an example of 10 clustered adapters on Phi-3-mini. LoraHub (COLM 2024) composed about 20 Flan LoRAs gradient-free from 5 examples, raising the FLAN-T5-large BBH average from 27.0 to 34.7, roughly few-shot ICL quality at zero-shot token cost; composition is per task, not per example. PHATGOOSE (ICML 2024) used 36 PEFT experts on a T5 3B-class base with per-token post-hoc gates; it matched or beat the T0-3B multitask model in some settings and came near oracle routing on T0 held-out tasks. Self-MoE (ICLR 2025) used 4 self-specialized LoRA experts (knowledge, reasoning, math, code) built from about 100 seed examples and self-generated data, plus a learned router. It scored +6.5 points on average over the Gemma-7B base, beat instance and weight merging, and was tested on 5 base LLMs. All of these use academic NLP benchmarks, not agent loops.


**sources:**

- https://arxiv.org/abs/2405.11157
- https://proceedings.mlr.press/v235/ostapenko24a.html
- https://liner.com/review/towards-modular-llms-by-building-and-reusing-library-loras
- https://github.com/microsoft/mttl/blob/main/projects/modular_llm/README.md
- https://github.com/huggingface/peft/blob/main/docs/source/package_reference/lora.md
- https://github.com/sail-sg/lorahub
- https://arxiv.org/abs/2307.13269
- https://arxiv.org/abs/2402.05859
- https://arxiv.org/abs/2406.12034

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** medium

### 2. Routing beats merging and ensembling. Training-free per-request routers keyed on task or embedding representations reach oracle-level selection in-domain and al...

- **claim:** Routing beats merging and ensembling. Training-free per-request routers keyed on task or embedding representations reach oracle-level selection in-domain and allow adding experts without retraining a joint router.

**evidence:**

Lotfi, Caccia, Sordoni, Ash, Dudik (arXiv 2603.03535, TMLR 2026): non-uniform ensembling and merging help, routing helps most, and clustering plus greedy subset selection keep reasonable performance with minimal overhead. LoRAuter (arXiv 2601.21795, Jan 2026) is training-free: it builds a task catalog from small validation sets, embeds the query, retrieves the top-K tasks and fuses their adapters weighted by similarity. It reached 101.2% of an oracle task-aligned adapter in-domain, beat LoraRetriever by 5.2 points out-of-domain, and scaled to 1,500+ 'wild' adapters. Its routing cost scales with the number of tasks rather than adapters times layers. LoraRetriever (ACL Findings 2024, 48 LoRAs): a retriever trained on 40% of tasks still picked suitable LoRAs for unseen tasks. Latent-LoRA (arXiv 2607.23837, EMNLP Findings 2026): a Gaussian mixture fitted on pooled frozen-LLM embeddings is enough for task-agnostic adapter selection, with no learned gate and near-zero forgetting across 5 model scales. By contrast, MoLE (ICLR 2024) and X-LoRA train gating over a fixed adapter set, so the gate must be retrained when the set changes. The 2026 results were read at abstract or excerpt level and are unreplicated.


**sources:**

- https://arxiv.org/abs/2603.03535
- https://arxiv.org/abs/2601.21795
- https://aclanthology.org/2024.findings-acl.263
- https://arxiv.org/abs/2607.23837
- https://aclanthology.org/2026.findings-emnlp.1390/
- https://arxiv.org/abs/2404.13628
- https://arxiv.org/abs/2402.07148

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** medium

### 3. Token- and layer-level LoRA mixtures are too slow for live serving and are not supported by vLLM. The practical granularity is one routing decision per request.


**evidence:**

LoRA-Switch (arXiv 2405.17741): existing MoE-style dynamic adapters raise decoding latency by 250-950%, from fragmented kernel calls; for example MoLA ran at 25.3 ms/token against 2.4 ms/token for plain Llama2-7B. Their co-designed fix restricts routing and fuses kernels to recover about 2.4x. The PEFT docs say X-LoRA runs the base model twice per step: once for hidden states that feed the scaling head, then again with the scaled adapters. vLLM's config source and LoRA docs (main branch) say vLLM 'currently only support[s] one lora adapter per prompt', and LoRARequest takes a single adapter. So Arrow, PHATGOOSE, X-LoRA and MoLE are usable only through PEFT/transformers or custom code, for offline experiments, not in a vLLM serving path.


**sources:**

- https://arxiv.org/abs/2405.17741
- https://huggingface.co/docs/peft/package_reference/xlora
- https://github.com/vllm-project/vllm/blob/main/vllm/config/lora.py
- https://github.com/vllm-project/vllm/blob/main/docs/features/lora.md

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 4. Weight merging and multi-adapter composition work worst at small scale and are prone to interference between skills.


**evidence:**

Yadav et al., 'What Matters for Model Merging at Scale?' (TMLR 2025; PaLM-2 from 1B to 64B, up to 8 experts): larger and instruction-tuned bases merge much better, and more experts can be merged at larger scale. Methods converge at scale, where simple averaging suffices, yet merged models still underperform task-specific experts on held-in tasks. Morrison et al., Merge to Learn (EMNLP Findings 2024): merging coding, safety and science skill vectors caused a large drop in science, attributed to interference between the coding and safety vectors. Routing-based CL (Amazon, arXiv 2511.01831, AACL 2026) reports that larger models show minimal degradation against fully specialized fine-tuning, which implies more degradation for small ones. MoLE notes that linear arithmetic composition can erode the base model's generative ability or each LoRA's traits. Counterpoint: in LoRA Soups (COLING 2025), learned layer-wise CAT weights beat data mixing for math+code composition, but the weights must be trained.


**sources:**

- https://arxiv.org/abs/2410.03617
- https://aclanthology.org/2024.findings-emnlp.915
- https://arxiv.org/abs/2511.01831
- https://arxiv.org/abs/2404.13628
- https://arxiv.org/abs/2410.13025

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** medium

### 5. Adding a new adapter per new skill (expansion) keeps old skills better than continuing to fine-tune one adapter and gets close to full retraining at a fraction ...

- **claim:** Adding a new adapter per new skill (expansion) keeps old skills better than continuing to fine-tune one adapter and gets close to full retraining at a fraction of the compute. A single adapter fine-tuned again every night builds up forgetting.

**evidence:**

Merge to Learn (Morrison et al., EMNLP Findings 2024, Tulu base): parallel-train-then-merge was competitive with retraining on all data at 50-95% lower training cost and kept general skills far better than continued fine-tuning. Routing-based CL (arXiv 2511.01831): one new LoRA per task plus routing matched multi-task learning with 2.7x less training time, using only the current task's data. Biderman et al., 'LoRA Learns Less and Forgets Less' (TMLR 2024): LoRA learns less than full fine-tuning on code and math but forgets less outside the target domain; full FT perturbations are 10-100x higher rank. Shuttleworth et al. (NeurIPS 2025): LoRA creates high-ranking 'intruder dimensions' that degrade the pretraining distribution and accumulate under sequential fine-tuning, so such models adapt less robustly over several tasks; higher-rank rsLoRA behaves more like full FT. Ibrahim et al. (2024): for continual pretraining, learning-rate re-warming and re-decaying plus 5-25% replay matched retraining from scratch at 405M and 10B.


**sources:**

- https://aclanthology.org/2024.findings-emnlp.915
- https://arxiv.org/abs/2511.01831
- https://arxiv.org/abs/2405.09673
- https://arxiv.org/abs/2410.21228
- https://arxiv.org/abs/2403.08763

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** medium

### 6. Adapters are a poor store for new facts. Facts belong in retrieval memory; adapters should hold skills, formats, styles and procedures.


**evidence:**

Sparse Memory Finetuning (Lin et al., FAIR/Berkeley, arXiv 2510.15103): while learning a stream of TriviaQA facts, held-out NaturalQuestions F1 fell 89% with full fine-tuning and 71% with LoRA, against 11% with sparse memory-layer updates at the same new-fact learning. That method needs a memory-layer architecture rather than a standard LLM, and a 2026 follow-up on MedMCQA found the trade-off task-dependent. Gekhman et al. (EMNLP 2024): fine-tuning examples with facts the model did not know are learned slowly and, once fitted, increase hallucination roughly linearly; fine-tuning works better for using knowledge the model already has. Early stopping reduces the risk.


**sources:**

- https://arxiv.org/abs/2510.15103
- https://arxiv.org/abs/2605.03229
- https://aclanthology.org/2024.emnlp-main.444

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 7. Grow a new specialist only when inputs are novel to every existing unit. A model can bootstrap a specialist from a small seed set by generating its own training...

- **claim:** Grow a new specialist only when inputs are novel to every existing unit. A model can bootstrap a specialist from a small seed set by generating its own training data, much like hippocampus-first learning that is later consolidated.

**evidence:**

SEMA (CVPR 2025; ViT class-incremental learning): each adapter has an autoencoder representation descriptor that detects distribution shift. A new adapter is added at a layer only if all descriptors flag the input as unseen; otherwise existing adapters are reused and nothing new is trained. A learned soft router was more reliable than hard selection by the descriptors. Self-MoE: experts were self-specialized from about 100 seed examples with self-generated synthetic data and no teacher model. CLS theory update (Kumaran, Hassabis and McClelland 2016): fast hippocampal storage and replay, modulated by reward or novelty, drive slow neocortical learning, and consolidation is complete when retrieval no longer needs the hippocampus. This is a direct analogue for sub-units that start memory-only and later earn adapters. SEMA's evidence is from vision, so it is untested for text routing.


**sources:**

- https://arxiv.org/abs/2403.18886
- https://cvpr.thecvf.com/virtual/2025/poster/32576
- https://arxiv.org/abs/2406.12034
- https://web.stanford.edu/~jlmcc/papers/KumaranHassabisMcClelland16FinalMS.pdf

- **source_quality:** primary
- **load_bearing:** False
- **confidence:** medium

### 8. Prune and merge by clustering. A few cluster-level experts retrained on grouped data match or beat hundreds of narrow experts, and selected subsets keep most of...

- **claim:** Prune and merge by clustering. A few cluster-level experts retrained on grouped data match or beat hundreds of narrow experts, and selected subsets keep most of the performance.

**evidence:**

Arrow/MBC clustered 256 per-task LoRAs by adapter-weight similarity into 10 clusters and retrained one expert per cluster on its pooled data. That gave the best generalization and made routing nearly unnecessary. PEFT's Arrow docs say training LoRAs on task clusters 'provides an indirect optimization for transfer'. Lotfi et al. 2026: clustering and greedy subset selection keep reasonable performance with minimal overhead. Yadav et al.: simple averaging is enough only for large instruction-tuned models. Taken together, at infant scale near-duplicate sub-units should be merged by retraining one adapter on their pooled data (MBC-style), not by averaging weights.


**sources:**

- https://arxiv.org/abs/2405.11157
- https://github.com/huggingface/peft/blob/main/docs/source/package_reference/lora.md
- https://arxiv.org/abs/2603.03535
- https://arxiv.org/abs/2410.03617

- **source_quality:** primary
- **load_bearing:** False
- **confidence:** medium

### 9. Adapters are locked to their base model's weights. Each sub-unit's lasting asset is therefore its curated data and eval set, and moving to a bigger base needs r...

- **claim:** Adapters are locked to their base model's weights. Each sub-unit's lasting asset is therefore its curated data and eval set, and moving to a bigger base needs retraining or synthetic-data distillation.

**evidence:**

Trans-LoRA (NeurIPS 2024) transferred LoRAs within and across the Llama2 and Gemma families. It needed an LLM-designed synthetic-data generator plus a trained discriminator to filter the data, starting from about 5 seed examples. Transferred LoRAs beat both the source LoRA and the target base, by up to 10%, with smaller gains on MMLU. Text-to-LoRA (Sakana, ICML 2025) is a hypernetwork that generates LoRAs from task descriptions and compresses hundreds of LoRAs. On Mistral-7B-Instruct it averaged 73.9% versus 71.9% for a 479-task multitask adapter and 60.0% for the base (numbers via The Batch, secondary). The hypernetwork itself is trained per base model. vLLM's --lora-modules can record base_model_name for lineage.


**sources:**

- https://arxiv.org/abs/2405.17258
- https://arxiv.org/abs/2506.06105
- https://sakana.ai/text-to-lora/
- https://www.deeplearning.ai/the-batch/text-to-lora-generates-task-specific-lora-adapters-directly-from-natural-language-descriptions
- https://github.com/vllm-project/vllm/blob/main/docs/features/lora.md

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** medium

### 10. vLLM multi-LoRA on one GPU: one adapter per request, a limit on adapters per batch, a CPU adapter cache, runtime load/unload and in-place reload. LoRA works wit...

- **claim:** vLLM multi-LoRA on one GPU: one adapter per request, a limit on adapters per batch, a CPU adapter cache, runtime load/unload and in-place reload. LoRA works with prefix caching, chunked prefill, CUDA graphs and Ampere, but not with speculative decoding. Quantized bases work.

**evidence:**

vllm/config/lora.py (main branch, read 2026-12-02): max_lora_rank defaults to 16 (allowed 1, 8, 16, 32, 64, 128, 256, 320, 512). max_loras defaults to 1 and is the maximum number of LoRAs in a single batch. max_cpu_loras defaults to max_loras and must be at least that. lora_dtype defaults to the base dtype. Comments in the official multilora example: each max_loras slot preallocates its own tensor, a higher max_lora_rank costs memory, and with max_loras=1 requests for a second adapter wait until the first adapter's requests finish. docs/features/lora.md covers --lora-modules (with base_model_name lineage) and /v1/load_lora_adapter and /v1/unload_lora_adapter. Those require VLLM_ALLOW_RUNTIME_LORA_UPDATING, which the docs flag as a security risk outside an isolated, trusted environment. The same page covers LoRAResolver plugins, including lora_filesystem_resolver, and load_inplace for hot replacement. Feature matrix: LoRA is compatible with chunked prefill, automatic prefix caching, CUDA graphs, Ampere and CPU, and incompatible with speculative decoding. Quantization: vLLM examples pair LoRA with AWQ and GPTQ bases; bitsandbytes is now the out-of-tree vllm-bnb-plugin. A vLLM forum answer (secondary) says bitsandbytes QLoRA lacks dynamic adapter switching and quantized bases support LoRA only on attention/MLP projections, not embeddings or lm_head. Flags change across versions, so pin the vLLM version.


**sources:**

- https://github.com/vllm-project/vllm/blob/main/vllm/config/lora.py
- https://github.com/vllm-project/vllm/blob/main/docs/features/lora.md
- https://github.com/vllm-project/vllm/blob/main/examples/features/lora/multilora_offline.py
- https://github.com/vllm-project/vllm/blob/main/docs/features/README.md
- https://github.com/vllm-project/vllm/blob/main/docs/features/quantization/bnb.md
- https://docs.vllm.ai/en/latest/examples/features/lora/
- https://discuss.vllm.ai/t/support-for-deploying-4-bit-fine-tuned-model-with-lora-on-vllm/1186

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 11. Memory does not limit dozens of sub-unit adapters. The real cost is throughput lost when traffic spreads across many distinct adapters.


**evidence:**

Own arithmetic from published model dimensions (memory-sourced, unverified): a rank-16 LoRA on all linear layers is about 24M parameters (about 49 MB bf16) for a Llama-3.2-3B-class model and about 42M (about 84 MB) for a Llama-3-8B-class model. A community vLLM benchmark (Llama-3.1-8B fp16, 80 GB GPU, synthetic rank-16 adapters; secondary source) ran at concurrency 32 and max_loras 32. Under uniform traffic it measured 1,935 tok/s with 1 adapter, 1,489 with 10 and 884 with 1,000. Skewed (Zipf) traffic was about 2.45x better at 1,000 adapters. max_loras=16 was best for 10-500 adapters: smaller values caused tail-latency spikes, larger ones added coordination overhead. 1,000 adapters added about 13 GB of host RAM but only about 25 MB of GPU memory. S-LoRA (2023) keeps adapters in host memory with unified paging of adapter weights and KV cache, serving thousands of adapters per GPU at up to 4x the throughput of naive vLLM or PEFT. Punica (2023) uses an SGMV kernel and reports 12x throughput over the systems of its day. Both baselines are stale; vLLM later adopted Punica-style kernels.


**sources:**

- https://github.com/priyaltaneja/multi-lora-serving-benchmark
- https://github.com/S-LoRA/S-LoRA
- https://arxiv.org/abs/2311.03285
- https://github.com/punica-ai/punica
- https://arxiv.org/abs/2310.18547

- **source_quality:** secondary
- **load_bearing:** False
- **confidence:** medium

### 12. llama.cpp, the likely CPU runtime for the infant stage, can blend several preloaded adapters per request with scales. It cannot hot-load new adapters and will n...

- **claim:** llama.cpp, the likely CPU runtime for the infant stage, can blend several preloaded adapters per request with scales. It cannot hot-load new adapters and will not batch requests with different adapter mixes. Other multi-LoRA servers are less suitable or less maintained.

**evidence:**

llama.cpp tools/server/README.md (master branch, read 2026-12-02): --lora and --lora-scaled FNAME:SCALE load adapters at startup, and --lora-init-without-apply loads them at scale 0. GET and POST /lora-adapters read and set global scales. A per-request field 'lora': [{id, scale}, ...] sets scales, and unlisted adapters default to 0. The README warns: 'requests with different LoRA configurations will not be batched together, which may result in performance degradation'. No endpoint for loading new adapter files is documented, and router mode swaps whole models. SGLang supports multi-LoRA batching (max_loras_per_batch default 8 in older docs, csgmv backend; its docs disagree on defaults). LoRAX offers just-in-time adapter loading, per-request adapter merging and heterogeneous continuous batching, but its 2026 maintenance status is unclear. Hugging Face TGI's README says it is in maintenance mode and recommends vLLM, SGLang or llama.cpp.


**sources:**

- https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md
- https://github.com/ggml-org/llama.cpp/issues/10374
- https://docs.sglang.ai/advanced_features/lora.html
- https://github.com/predibase/lorax
- https://github.com/huggingface/text-generation-inference

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 13. Several small calls beat one bigger call when the small model already solves the problem some of the time and the answers can be checked or voted on. For hard p...

- **claim:** Several small calls beat one bigger call when the small model already solves the problem some of the time and the answers can be checked or voted on. For hard problems, or open-ended output with no verifier, a bigger model wins.

**evidence:**

Snell et al. (ICLR 2025): at matched FLOPs, compute-optimal test-time scaling of PaLM 2-S* beat a model about 14x larger on easy and intermediate questions, and was over 4x more efficient than best-of-N. The advantage needs the small model to have a non-trivial success rate. Wu et al. (ICLR 2025): Llemma-7B with REBASE tree search beat Llemma-34B at every compute budget, using about 2x fewer FLOPs for equal accuracy; with plain voting, 7B beat 34B only up to about 128 samples. Liu et al. (2025): with PRM-guided search a 3B model beat a 405B model on MATH-500 and AIME24, but the best strategy depends on the policy model, the PRM and problem difficulty. Li et al., 'More Agents Is All You Need' (TMLR 2024): Llama2-13B with about 15 sampled-and-voted outputs matched Llama2-70B on GSM8K. Brown et al., 'Large Language Monkeys' (2024): coverage grows log-linearly with samples (SWE-bench Lite from 15.9% to 56% with 250 samples). Without automatic verifiers, majority voting and reward models plateau after a few hundred samples.


**sources:**

- https://arxiv.org/abs/2408.03314
- https://arxiv.org/abs/2408.00724
- https://arxiv.org/abs/2502.06703
- https://arxiv.org/abs/2402.05120
- https://arxiv.org/abs/2407.21787

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 14. The multi-call patterns that pay off are sampling one strong configuration and voting or aggregating, with adaptive stopping. Multi-agent debate adds little ove...

- **claim:** The multi-call patterns that pay off are sampling one strong configuration and voting or aggregating, with adaptive stopping. Multi-agent debate adds little over voting, and mixing in weaker agents lowers quality.

**evidence:**

Choi, Zhu and Li, 'Debate or Vote' (NeurIPS 2025): across 7 NLP benchmarks, plain majority voting accounts for most of the gains credited to multi-agent debate. Debate forms a martingale over the agents' beliefs, so it does not by itself raise expected correctness. Li et al., 'Rethinking Mixture-of-Agents' (2025): Self-MoA, which aggregates many samples from the single best model, beat mixed-model MoA by 6.6% on AlpacaEval 2.0 and by about 3.8% across MMLU, CRUX and MATH. Mixing models lowers average quality; even on a task built to favor mixing, mixing gained only 0.17-0.35%. Chen et al. (NeurIPS 2024): voting accuracy can rise and then fall as calls increase when the queries include hard items that each call gets right less than half the time, and the best number of calls can be estimated from a small sample. Adaptive-Consistency (EMNLP 2023): a lightweight stopping rule cut samples by up to 7.9x with under 0.1% average accuracy loss across 17 datasets.


**sources:**

- https://arxiv.org/abs/2508.17536
- https://arxiv.org/abs/2502.00674
- https://arxiv.org/abs/2403.02419
- https://aclanthology.org/2023.emnlp-main.761

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 15. On one GPU, extra samples from the same adapter are cheap, but every different adapter costs its own prefill and batch slot. In vLLM, using LoRA also rules out ...

- **claim:** On one GPU, extra samples from the same adapter are cheap, but every different adapter costs its own prefill and batch slot. In vLLM, using LoRA also rules out speculative decoding.

**evidence:**

Punica README: thanks to the batching effect, the base-model part of a batch runs in latency 'almost the same as when there's only one input', and SGMV keeps LoRA from breaking that. vLLM's prefix-caching design doc says KV block hashes include extra keys 'such as LoRA IDs', so cached prefixes are not shared across adapters; automatic prefix caching reuses only full leading blocks. Activated LoRA (IBM, arXiv 2504.12397) lets adapters reuse the base model's KV cache for context tokens, but vLLM support exists only as a research fork (arXiv 2512.17910); vLLM's LoRA docs on main do not mention it. SGLang's RadixAttention reported up to 6.4x higher throughput on programs that share prefixes. vLLM's feature matrix marks LoRA with speculative decoding as unsupported. llama.cpp does not batch requests whose LoRA configurations differ. So n samples from one sub-unit share one prefill, while k different sub-units on the same workspace context each re-prefill it.


**sources:**

- https://github.com/punica-ai/punica
- https://github.com/vllm-project/vllm/blob/main/docs/design/prefix_caching.md
- https://github.com/vllm-project/vllm/blob/main/docs/features/automatic_prefix_caching.md
- https://arxiv.org/abs/2504.12397
- https://arxiv.org/abs/2512.17910
- https://arxiv.org/abs/2312.07104
- https://github.com/vllm-project/vllm/blob/main/docs/features/README.md
- https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high


## design_implications

- Define a sub-unit ('nucleus') as a registry record, not as an adapter. It holds: id, region, description, router keys (prototype embeddings or a GMM component from a small separate embedding model), a hippocampus memory namespace (pgvector tag), a skill library (prompts, tool recipes, code), an optional versioned LoRA tied to a base-model id, a curated training set, a frozen eval set, and stats (usage EMA, win-rate against the region generalist, last used, lineage). Most sub-units start, and many should stay, adapter-free. Facts always go to the hippocampus, never into adapters.
- Give each region one generalist adapter (the fallback) plus a small, capped set of cluster-level specialist adapters, rather than many narrow per-task ones. Suggested starting caps, which are heuristics to tune: about 4-6 specialists per region and a global hot set of 8-16 matching vLLM max_loras. Use one LoRA rank (e.g. 16) everywhere so max_lora_rank stays low.
- Route once per LLM call, inside the region's Python process before the brainstem. Embed the request with a small base-independent embedding model and score sub-units by prototype similarity or GMM likelihood (LoRAuter / Latent-LoRA style). Take the top-1 sub-unit when its score is above tau and its margin above delta; otherwise use the generalist and log the item to a novelty buffer. Log every (input, choice, outcome) for metacognition and for calibrating the router. Under llama.cpp a scaled top-2 blend per request is allowed; under vLLM use exactly one adapter. Keep token-level routers (Arrow via PEFT, X-LoRA, PHATGOOSE) for offline experiments only.
- Neurogenesis happens during sleep. Cluster each region's novelty buffer nightly and propose a candidate sub-unit when a cluster is dense, persists across nights, has enough data (heuristic: at least 200 train and 50 eval items) and the generalist scores poorly on it. Bootstrap extra data by self-generated practice from the cluster's seed items (Self-MoE pattern), filtered by critics. Train at most 1-2 new adapters per night. A new sub-unit runs in shadow mode (answers computed and scored but not used) before it gets live traffic.
- Safety gate for promotion: the candidate must beat the generalist on its frozen eval by a margin, and the routed region as a whole must not regress on a region-wide suite that includes misrouted inputs. Evaluate on the exact serving stack (same quantized base, runtime and rank). Publish under a new versioned name (region.subunit.vN) through /v1/load_lora_adapter or the filesystem resolver, keep vN-1 for rollback, and do not rely on in-place overwrite. Ask the user only for big steps: a new region generalist, or a base swap.
- Nightly learning: retrain each touched adapter from the fixed base on its full curated set plus 5-25% replay from generalist and sibling data, rather than stacking fine-tunes on yesterday's weights (intruder dimensions accumulate). Use early stopping, keep 'unknown fact' examples out of adapter training, and consider a higher rank with rsLoRA for region generalists.
- Pruning and merging, monthly, as 'synaptic pruning'. Archive, do not delete, sub-units whose usage EMA stays low and whose win-rate over the generalist is not significant; keep their data and eval sets so they can be revived or retrained on a new base. Merge near-duplicates (high prototype similarity plus high adapter-weight cosine, MBC-style) by retraining one adapter on their pooled data and re-checking both eval sets. Do not weight-average adapters at infant scale. Consolidate CLS-style: once a generalist retrained with a specialist's data in replay matches it, retire the specialist.
- Escalation ladder for 'many small thinkers'. By default make one call. When metacognition flags uncertainty, or the task is verifiable (tests, tool results, cerebellum prediction check), draw n samples from the best-routed sub-unit with adaptive stopping and a majority vote or checker. Add a second sub-unit only when the router margin is small. Never run multi-round debate, and let the strongest configuration do the aggregation. The brainstem caps samples by priority; the default-mode network's idle time can afford more.
- Brainstem serving config for the 3090 stage: vLLM with --enable-lora, --max-loras 8-16 tuned to the active working set, --max-lora-rank 16, --max-cpu-loras set to the library size (e.g. 64; tens of MB of host RAM each), and prefix caching on. Batch requests by adapter. Expect no KV-cache sharing across adapters and no speculative decoding while LoRA is enabled; if speculative decoding matters, give it a separate non-LoRA lane. Keep runtime LoRA updating confined to the isolated internal network. For the CPU infant stage on llama.cpp: preload all adapters with --lora-init-without-apply, pass per-request scales, restart the server during sleep to add adapters, and group requests that share an adapter mix.
- Base-model 'growth spurt': every adapter must be retrained. Keep each sub-unit's data, eval set and prototypes as its durable 'genome'. Because routing uses a separate embedding model, router keys survive the base swap. Retrain generalists first, then sub-units in order of usage, and regenerate synthetic data from seeds where data is thin (Trans-LoRA pattern). Treat Text-to-LoRA-style hypernetworks as a later research option.

## open_questions

- At 1-3B scale, on Gestalt's own traffic, how many vetted examples does a sub-unit need before a LoRA beats prompt + retrieval + skills? No source answers this; it needs an A/B harness.
- Do embedding routers calibrated on NLP benchmarks work for Gestalt's internal messages (thalamus broadcasts, tool outputs, later audio and vision)? What tau/delta thresholds work, and is misrouting worse than falling back to the generalist?
- Should sub-units be region-local, or shared across regions (for example one math nucleus used by prefrontal and cerebellum)? Shared units reuse data better; local ones keep regions independent.
- At infant scale, does llama.cpp's per-request multi-adapter blending help, or does it cause the interference seen in merging studies?
- Will vLLM upstream Activated LoRA (KV reuse across adapters) or multiple adapters per request? Either would make polling several sub-units much cheaper.
- How can 'win-rate vs generalist' be measured for open-ended sub-units without reward hacking when the critic is the same small model?
- How much do adapters shift in quality when trained with QLoRA (NF4) but served on AWQ/GPTQ bases? Quantization-conditioned adapter attacks (arXiv 2611.14978) show behavior can differ sharply between precisions.
- Is a CPU-only infant fast enough to use per-sub-unit adapters at all, or should sub-units stay prompt/memory-only until the GPU arrives?
- Compact adapters (LoRA-XS, latent adapters, COLA) would allow far more sub-units. Can vLLM or llama.cpp serve them?
- The 2026 results (LoRAuter, Latent-LoRA, Lotfi et al., PMDRouter in arXiv 2607.04118) are recent and unreplicated. arxiv.org, huggingface.co, openreview.net, proceedings.mlr.press and docs.vllm.ai were blocked by this session's network policy, so paper numbers came from search excerpts. Allow those hosts in the session's network settings to verify them.

