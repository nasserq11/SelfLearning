# Combined, fact-checked brief

## headline

Give each Gestalt region a handful of sub-units: 37 at birth, about 54 by the child stage, and about 63 once sensory cortex is added. Admit a sub-unit only if it owns its own signal, learning rule, store, timescale or safety veto, and only if it survives a lesion test. Most sub-units are rules, statistics or tiny online learners trained on Gestalt's own logs. At most 8 call the LLM, all on one base model: prompts first, then one shared adapter, which splits into role and cluster adapters only when frozen evals show a gain. Run the sub-units as supervised asyncio tasks inside the existing ~20 region containers. Each one can still be addressed, measured and lesioned on its own over NATS.

## verified_facts

### 1. Why few, narrow sub-units


**fact:**

Multi-agent LLM systems fail mostly through system design, misalignment between agents and weak verification. MAST found 14 failure modes in 3 categories across more than 1K annotated traces (later versions: 1,600+ traces across 7 frameworks). Gains of multi-agent systems over single agents on popular benchmarks are often minimal. In Stocco et al. 2021, a 5-module Common Model of Cognition fit human fMRI effective connectivity (200 people, 7 tasks) better than six other coarse architectures. That compares coarse designs; it does not show that finer subdivisions are useless.

- **source:** [primary] https://github.com/multi-agent-systems-failure-taxonomy/MAST ; [primary, checked from verifier memory] https://www.biorxiv.org/content/10.1101/703777v4.full.pdf

### 2. Hippocampal subfields (corrected)


**fact:**

Usable as a modelling decomposition, with caveats. (1) EC is the cortical interface; lateral EC carries item, context and elapsed-time signals. (2) DG pattern separation is best shown in rodents; human fMRI can only resolve DG and CA3 together. (3) CA3 recurrent completion is textbook. (4) CA1 as a match/mismatch comparator is supported but not settled. (5) 'The trisynaptic path learns episodes, the direct EC-CA1 path learns statistics' is an influential model (Schapiro 2017; Sucevic & Schapiro 2023) with only indirect support. (6) Novelty reaches memory by two routes: subiculum-NAc-VP-VTA and the locus coeruleus.

- **source:** [primary, abstract level] https://pmc.ncbi.nlm.nih.gov/articles/PMC5124075 ; https://elifesciences.org/articles/77185 ; [verifier memory] Bakker 2008 Science 319:1640; Tsao 2018 Nature 561:57; Takeuchi 2016 Nature 537:357

### 3. LLM memory systems vs hippocampal functions (corrected)


**fact:**

EM-LLM (ICLR 2025) segments events online by Bayesian surprise plus graph-based boundary refinement, and retrieves by similarity plus temporal contiguity. HippoRAG 2 (ICML 2025) replaces v1; it combines indexing with Personalized PageRank spreading, which acts like pattern completion. No verified system implements a DG-like orthogonalizing write or a CA1-like comparator. In April 2026 Mem0 switched to single-pass ADD-only extraction with no UPDATE or DELETE ('nothing is overwritten'). It now fuses semantic, BM25 and entity retrieval with temporal reasoning; its scores are vendor-reported.

- **source:** [primary] https://github.com/em-llm/EM-LLM-model ; https://github.com/OSU-NLP-Group/HippoRAG ; https://github.com/mem0ai/mem0

### 4. Basal ganglia (corrected)


**fact:**

Among the best-developed computational models; cerebellar adaptive filters are about as mature. Well supported: D1 Go / D2 NoGo learning as opponents from dopamine bursts and dips (Frank 2004; OpAL*, Jaskir & Frank 2023, code public); GPi/SNr selection by disinhibition (Gurney 2001; still shipped in Nengo, now v4.1.0 from May 2025); PBWM gating of PFC working memory; arbitration between model-based and model-free control by uncertainty (Daw 2005). Corrections: D1 and D2 cells are both active at action start, so treat Go/NoGo as opponent value learning plus suppression of competing actions. Fast stopping also uses the hyperdirect STN path and arkypallidal GPe stop cells. Human STN recordings track conflict and decision thresholds. Habits may be value-free repetition rather than cached values.

- **source:** [primary] https://elifesciences.org/articles/85107 ; https://github.com/nengo/nengo/tags ; [verifier memory] Cui 2013 Nature 494:238; Mallet 2016 Neuron 89:308; Herz 2016 Curr Biol 26:916; Miller, Shenhav & Ludvig 2019 Psychol Rev 126:292

### 5. Dopamine teaching signal (corrected)

- **fact:** Dopamine is not one scalar reward-prediction error. Distributional and multi-timescale RPE codes, ANCCR causal contingency (Jeong 2022) and learning-rate accounts all compete. A small vector-valued critic is therefore the safer default. Log raw event timings so an ANCCR-style learner can be tested offline.
- **source:** [verifier memory, not re-fetched] Dabney 2020 Nature 577:671; Jeong 2022 Science 378:eabq6740; Masset 2025 and Sousa 2025 Nature

### 6. Cerebellum (confirmed)


**fact:**

The dominant framework is a growable bank of small supervised predictors (modules or microzones), each with its own teaching-signal stream. Refinements: (a) climbing fibres carry errors, reward expectation or omission, and salient events, so each module's channel is a general teaching signal. (b) Plasticity happens at several sites, which gives fast and slow components and explains savings. (c) Human functional boundaries do not follow the lobules, so assign prediction targets by need. (d) The idea that the cerebellum predicts cortical feedback (Boven 2023) is a speculative computational proposal.

- **source:** [primary reviews, re-checked from verifier memory] https://pmc.ncbi.nlm.nih.gov/articles/PMC6056176 ; https://pmc.ncbi.nlm.nih.gov/articles/PMC6132822 ; King 2019 Nat Neurosci 22:1371; Smith, Ghazizadeh & Shadmehr 2006 PLoS Biol 4:e179

### 7. Thalamus (corrected)


**fact:**

TRN is an inhibitory gain gate. In mice the PFC sets sensory filtering mainly through a striatum-GPe-TRN basal-ganglia route (Nakajima, Schmitt & Halassa 2019). So channel gains should come from the basal-ganglia and attention sub-units, not from the LLM. The pulvinar has causal evidence: inactivation reduces V4 responses and attention effects (Zhou, Schafer & Desimone 2016). MD amplifies task-relevant PFC connectivity (Schmitt 2017) and suppresses irrelevant context so the system can switch (Rikhye 2018). Central-lateral/intralaminar and medial nuclei regulate arousal and conscious access (Redinbaugh 2020 in macaques; Fang 2025 in only 5 human patients).

- **source:** [primary] https://napl.scholar.princeton.edu/publications/thalamic-functions-distributed-cognitive-control ; [verifier memory] Nakajima 2019 Neuron 103:445; Zhou 2016 Neuron 89:209; Schmitt 2017 Nature 545:219; Rikhye 2018 Nat Neurosci 21:1753; Redinbaugh 2020 Neuron 106:66

### 8. Workspace ignition is an engineering choice

- **fact:** The 2025 Cogitate adversarial collaboration (Nature) found that key Global Neuronal Workspace predictions partly failed: there was no ignition at stimulus offset, and prefrontal cortex coded some conscious content only weakly. IIT's predictions also partly failed. Gestalt's ignition-and-broadcast should therefore be justified as engineering, not as a validated brain mechanism.
- **source:** [verifier memory] Cogitate Consortium 2025 Nature; https://github.com/Cogitate-consortium (reachable, citation not shown there)

### 9. Prefrontal LLM modules (corrected)


**fact:**

MAP (Webb, Mondal & Momennejad; arXiv 2310.00194; Nat Commun 2025) split planning into PFC-inspired LLM roles. It improved results on narrow, checkable tasks (Tower of Hanoi, CogEval graph traversal, PlanBench Mystery Blocksworld, StrategyQA), mainly with GPT-4. It makes many LLM calls per plan step, predates reasoning models, and has not been tested with small local models or open-ended agent tasks. LLMs that judge their own reasoning without external feedback are unreliable (Huang et al. ICLR 2024; Stechly et al. 2024).

- **source:** [primary README: tasks, GPT-4] https://github.com/Shanka123/MAP ; [verifier memory] arXiv 2310.01798; arXiv 2402.08115

### 10. Control allocation and exploration


**fact:**

dACC allocates control by its expected value: expected payoff minus control cost (Shenhav, Botvinick & Cohen 2013). Frontopolar cortex tracks competing goals to decide when to switch (Mansouri 2017). TMS of right frontopolar cortex reduced directed exploration but not random exploration (Zajkowski, Kossut & Wilson 2017). The frontal hierarchy is not a single rostro-caudal gradient (Badre & Nee 2018). PFC neurons show mixed selectivity (Rigotti 2013), so PFC sub-units are functional roles, not separable cell populations.

- **source:** [primary] https://pmc.ncbi.nlm.nih.gov/articles/PMC3767969 ; https://elifesciences.org/articles/27430 ; [verifier memory] Badre & Nee 2018 TiCS 22:170; Rigotti 2013 Nature 497:585

### 11. Amygdala (corrected)


**fact:**

The amygdala is a set of parallel circuits. (1) BLA codes valence at the projection level (BLA-to-NAc positive, BLA-to-CeM negative; Namburi 2015) and the genetic level (Kim 2016). (2) CeA is a valence-aware integrator with gating microcircuits and appetitive roles, not only a fear output. (3) Extinction is new, context-dependent learning (Bouton 2004), spread across several circuits; ITC clusters inhibit each other (Hagihara 2021). Software analog: two competing traces (threat and safety) plus a context-gated arbiter that never erases the original. (4) BLA noradrenergic modulation of how strongly arousing events are consolidated (McGaugh 2004) is confirmed.

- **source:** [primary, abstract level] https://pmc.ncbi.nlm.nih.gov/articles/PMC4565157 ; https://pmc.ncbi.nlm.nih.gov/articles/PMC4418228 ; [verifier memory] Kim 2016 Nat Neurosci 19:1636; Herry 2008 Nature 454:600; Zhang, Kim & Tonegawa 2020 Neuron; Hagihara 2021 Nature 594:403

### 12. Insula and salience (corrected)


**fact:**

Two influential models, not settled anatomy: Craig's posterior-to-mid-to-anterior re-representation, and the EPIC model (agranular anterior insula and ACC predict; granular mid/posterior insula returns prediction errors). The anterior insula splits in two. The dorsal part, with dACC, handles task control, salience and network switching. The ventral part handles affect and feeling. The switching evidence partly rests on fMRI Granger causality, which is sensitive to haemodynamic lag, but a DCM study replicated it. The network has been reframed as an 'action-mode network' (Dosenbach 2025). Applying all this to hardware interoception is an engineering analogy: a telemetry forecaster, its prediction errors, and a separate mode switch.

- **source:** [primary] https://pubmed.ncbi.nlm.nih.gov/19096369/ ; https://pmc.ncbi.nlm.nih.gov/articles/PMC2899886 ; [verifier memory] Deen 2011 Cereb Cortex 21:1498; Goulden 2014 NeuroImage 99:180; Dosenbach, Raichle & Gordon 2025 Nat Rev Neurosci

### 13. TPJ and attention schema (confirmed)

- **fact:** The TPJ splits into an anterior part (ventral attention, reorienting) and a posterior part (mentalizing, linked to the DMN), with an overlapping middle zone (Mars 2012; Krall 2015). Computational support for an attention schema is one peer-reviewed toy-agent study plus preprints in small environments. In that study, disabling the schema impaired learned attention control (Wilterson & Graziano 2021 PNAS). No LLM-scale evidence was found, but 2025-26 work was not re-checked.
- **source:** [primary] https://pmc.ncbi.nlm.nih.gov/articles/PMC8379943 ; [verifier memory] Mars 2012 Cereb Cortex 22:1894; Krall 2015 Brain Struct Funct 220:587

### 14. Sensory cortex (corrected)


**fact:**

The sub-areas and streams are real, but a single pretrained network matches brain stages only partly. (a) 'Many but not all' audio models predict auditory cortex (Tuckute 2023). (b) Feedforward image models miss the recurrence needed for hard images (Kar 2019) and lack motion properties unless trained on video. (c) Training data matters more than architecture for predicting ventral cortex (Conwell 2024). The engineering conclusion still holds: one pretrained encoder per sense plus stream adapters, an explicit temporal path, and a cheap change-detection path.

- **source:** [primary] https://pmc.ncbi.nlm.nih.gov/articles/PMC10718467 ; https://github.com/neuroailab/TDANN ; [verifier memory] Kar 2019 Nat Neurosci 22:974

### 15. Neuromodulator bus (verifier addition)

- **fact:** Classic theory assigns: dopamine to reward-prediction error; norepinephrine (LC) to adaptive gain, unexpected uncertainty and network reset; acetylcholine to expected uncertainty and encode-vs-retrieve mode; serotonin to patience and temporal discounting. In Gestalt this suggests a few global scalars on the bus that every sub-unit reads: learning-rate multiplier, exploration temperature, encode/consolidate mode, and gain/reset. That is cheaper and more principled than adding agents.
- **source:** [verifier memory, not re-fetched] Doya 2002 Neural Netw 15:495; Yu & Dayan 2005 Neuron 46:681; Aston-Jones & Cohen 2005 Annu Rev Neurosci 28:403; Hasselmo 2006 Curr Opin Neurobiol 16:710

### 16. Drives as homeostasis (verifier addition)

- **fact:** Homeostatic reinforcement learning defines reward as a reduction in the distance between internal variables and their setpoints. This maps directly onto host variables (temperature, free RAM/VRAM, disk, error rate) and gives the basal ganglia a reward signal that needs no LLM.
- **source:** [verifier memory] Keramati & Gutkin 2014 eLife 3:e04811

### 17. Replay and consolidation (verifier addition)

- **fact:** Interleaving old experiences with new ones avoids catastrophic interference (McClelland, McNaughton & O'Reilly 1995). Hippocampal replay, modulated by reward and novelty, trains slow neocortical learning; consolidation is complete when retrieval no longer needs the hippocampus (Kumaran, Hassabis & McClelland 2016). Replay can be prioritized by expected utility (Mattar & Daw 2018).
- **source:** [primary] https://web.stanford.edu/~jlmcc/papers/KumaranHassabisMcClelland16FinalMS.pdf ; [verifier memory] McClelland 1995 Psychol Rev 102:419; Mattar & Daw 2018 Nat Neurosci 21:1609

### 18. Two learning timescales (verifier addition)

- **fact:** Adaptive modules work better with a fast learner plus a slow learner; this explains savings and spontaneous recovery. In Gestalt it maps onto fast online state by day and slow nightly consolidation for each sub-unit.
- **source:** [verifier memory] Smith, Ghazizadeh & Shadmehr 2006 PLoS Biol 4:e179

### 19. Hippocampal development order (verifier addition)

- **fact:** Infants show hippocampal statistical learning early, while the DG and trisynaptic circuit mature slowly. This supports starting with an episode log plus a statistics/schema learner, and adding separation and completion machinery later.
- **source:** [verifier memory] Ellis 2021 Curr Biol 31:3358; Lavenex & Banta Lavenex 2013 Behav Brain Res 254:8

### 20. Specialization and splitting (corrected)


**fact:**

Interactive specialization (Johnson 2011), networks that split faces from objects (Dobs 2022) and modularity that emerges under a wiring cost (Achterberg 2023) all support sub-units emerging with experience. Evidence from mixture-of-experts (MoE) models is mixed. Mixtral (probably upcycled from a dense model) showed little topic specialization. MoEs trained from scratch with many small experts (OLMoE, DeepSeekMoE) specialize more clearly by domain. Upcycling tends to give less specialized experts. For labelled units that can grow, better precedents are branching from an anchor and then training (Branch-Train-MiX 2024; FlexOlmo 2025, whose experts are branched from a public-mix expert, trained on 50B tokens each, and can be switched off at any time), and routed LoRA libraries.

- **source:** [primary] https://github.com/allenai/FlexOlmo ; https://github.com/allenai/OLMoE ; https://pmc.ncbi.nlm.nih.gov/articles/PMC6987575 ; [verifier memory] arXiv 2409.02060; arXiv 2403.07816

### 21. Common message protocol precedent

- **fact:** The Thousand Brains Project's Monty is MIT-licensed and in 'early beta'. A Cortical Messaging Protocol ties its sensors, learning modules and actuators together, and each module's internals can vary as long as it meets the interface. Its evidence is limited to sensorimotor 3D object learning. The cortical column as a universal functional unit is contested (Horton & Adams 2005).
- **source:** [primary via verifier] Monty GitHub README and docs (URL not recorded in the report); [primary, researcher] https://arxiv.org/pdf/2412.18354 ; https://pmc.ncbi.nlm.nih.gov/articles/PMC1569491

### 22. LoRA libraries at small scale (corrected)


**fact:**

Routing over a LoRA library helps small models on held-out academic benchmarks. Against one good multi-task adapter, though, the extra gain is small (about 0-3 points). PEFT's Phi-3-mini Arrow demo (10 clustered FLAN adapters, 4-bit) reports base / Arrow / Arrow+GenKnowSub: ARC-C 45.2/54.2/55.9; WinoGrande 57.7/65.5/67.2; BoolQ 81.5/80.3/82.5; HellaSwag 73.2/71.5/73.8. Routing hurt BoolQ and HellaSwag until general knowledge was subtracted. Text-to-LoRA's own re-run on Mistral-7B-Instruct: base 55.96, one 479-task multi-task LoRA 66.7, generated specialists 67.05. On Llama-3.1-8B: 73.0, 76.7, 77.2.

- **source:** [primary] https://github.com/huggingface/peft/blob/main/examples/arrow_multitask/arrow_phi3_mini.py ; https://github.com/SakanaAI/text-to-lora

### 23. Routers and merging (corrected)


**fact:**

Routers that need no training, or only a gate per expert, let you add experts without retraining a joint gate. Examples: Arrow's SVD prototypes, which rebuild automatically when adapters are added or removed; retrieval from a task catalog or by embedding; PHATGOOSE's per-expert gates. X-LoRA and MoLE are fixed to their adapter set. PEFT Arrow needs every adapter to have the same rank, shapes and target modules, and it computes every expert densely for each token. 'Routing beats merging' is not general: with coarse, clustered experts, uniform merging captures nearly all the benefit. Merging degrades more at small scale and is prone to interference between skills.

- **source:** [primary] https://github.com/huggingface/peft/blob/main/src/peft/tuners/lora/arrow.py ; https://github.com/huggingface/peft/blob/main/docs/source/package_reference/xlora.md ; [verifier memory] arXiv 2410.03617

### 24. Routing granularity in servers (corrected)

- **fact:** vLLM and SGLang apply exactly one adapter per request. X-LoRA needs about two forward passes per step. llama.cpp blends several preloaded adapters per request with fixed scales. mistral.rs serves X-LoRA mixing. LoRAX merges adapters per request but looks unmaintained. Practical rule: make one routing decision per request, and keep token-level mixtures for offline experiments.
- **source:** [primary] https://github.com/vllm-project/vllm/blob/main/vllm/config/lora.py ; https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md ; https://github.com/EricLBuehler/mistral.rs

### 25. Expansion vs re-fine-tuning (corrected)


**fact:**

Adding a new adapter per skill keeps old skills better than re-fine-tuning one adapter without replay. With replay it is less clear. In continual full-parameter pretraining, re-warming and re-decaying the learning rate plus 5-25% replay matched retraining from scratch: at 405M parameters for both weak and strong data shifts, at 10B only for the weak shift. This was never shown for nightly LoRA, so 'one adapter plus replay' is a baseline to beat, not something to rule out. LoRA learns less and forgets less than full fine-tuning (Biderman 2024). Intruder dimensions build up over sequential LoRA tasks; PEFT ships reduce_intruder_dimension, which trades some skill for less forgetting.

- **source:** [primary] https://github.com/danbider/lora-tradeoffs ; https://github.com/huggingface/peft/blob/main/docs/source/package_reference/lora.md ; [verifier memory] arXiv 2403.08763

### 26. Facts belong in memory, not adapters (confirmed)

- **fact:** Plain supervised fine-tuning stores new facts poorly. While a model learned a stream of facts, held-out NaturalQuestions F1 fell 89% with full fine-tuning and 71% with LoRA, against 11% with sparse memory-layer updates. Unknown facts are learned slowly and, once fitted, raise hallucination roughly linearly. Heavier recipes such as self-study, context distillation and PEFT Cartridges can consolidate stable knowledge at higher cost. Retrieval stays primary.
- **source:** [verifier memory] arXiv 2510.15103; https://aclanthology.org/2024.emnlp-main.444 ; [primary] https://github.com/huggingface/peft/blob/main/docs/source/package_reference/cartridges.md

### 27. Adapters are tied to base and runtime (corrected)

- **fact:** An adapter only works with the exact base weights it was trained on, and in each runtime's format: vLLM loads PEFT directories, while llama.cpp needs GGUF adapters made with convert_lora_to_gguf.py against the base. Text-to-LoRA checkpoints exist per base model, and its README notes that vLLM is non-deterministic when applying LoRA. What lasts is each sub-unit's data, eval sets and lineage metadata (vLLM --lora-modules accepts base_model_name).
- **source:** [primary] https://github.com/SakanaAI/text-to-lora ; https://github.com/ggml-org/llama.cpp/blob/master/convert_lora_to_gguf.py ; https://github.com/vllm-project/vllm/blob/main/docs/features/lora.md

### 28. vLLM multi-LoRA, v0.34.0 (corrected)


**fact:**

Settings: max_lora_rank defaults to 16 (allowed values 1, 8, 16, 32, 64, 128, 256, 320, 512). max_loras defaults to 1 per batch, and each slot is preallocated at the maximum rank. max_cpu_loras must be at least max_loras. Runtime /v1/load_lora_adapter and /v1/unload_lora_adapter need VLLM_ALLOW_RUNTIME_LORA_UPDATING and are flagged unsafe outside an isolated, trusted network; resolver plugins and load_inplace also exist. Behaviour: LoRA now works with speculative decoding except adaptive verification; the feature table is stale, and drafters run without the adapter. QLoRA (via vllm-bnb-plugin), AWQ and GPTQ bases work. Embedding and lm_head LoRA are off by default; turning on lm_head LoRA disables prompt_logprobs for the whole deployment. Prefix-cache keys are (adapter name, path), so reloading an adapter in place from the same path reuses stale KV. vLLM rejects aLoRA. Releases come about every two weeks (0.22.1 on 2026-06-05, 0.34.0 on 2026-11-16).

- **source:** [primary] https://github.com/vllm-project/vllm/blob/main/vllm/config/lora.py ; https://github.com/vllm-project/vllm/blob/main/vllm/config/vllm.py ; https://github.com/vllm-project/vllm/blob/main/docs/features/lora.md ; https://github.com/vllm-project/vllm/blob/main/vllm/v1/core/kv_cache_utils.py ; https://github.com/vllm-project/vllm/blob/main/vllm/lora/peft_helper.py ; https://pypi.org/pypi/vllm/json

### 29. llama.cpp server LoRA and aLoRA (corrected)


**fact:**

Loading: --lora, --lora-scaled and --lora-init-without-apply preload adapters, and GET/POST /lora-adapters set global scales. Per request, 'lora': [{id, scale}] sets the mix; unlisted adapters default to 0, so every request must state its full mix. Requests with different LoRA settings are not batched together. No endpoint loads new adapter files; router mode reloads whole models from an INI preset, which can be used to add adapters. Activated LoRA (aLoRA) is supported: the slot's KV cache is kept when switching from base to an aLoRA, only one aLoRA is allowed per request, and the cache is cleared on any change involving a standard LoRA.

- **source:** [primary] https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md ; https://github.com/ggml-org/llama.cpp/blob/master/tools/server/server-context.cpp ; https://github.com/ggml-org/llama.cpp/blob/master/tools/server/server-common.cpp

### 30. Other serving runtimes (corrected)

- **fact:** SGLang 1.0.0 (released 2026-12-01) loads and unloads LoRA adapters at runtime, pins adapters, keeps a CPU adapter cache with LRU or FIFO eviction, defaults to max_loras_per_batch 8, uses the csgmv backend, and gives each LoRA its own radix cache. On GPU it is about as suitable as vLLM. LoRAX looks stale (last client release 2024-09-18). TGI is in maintenance mode.
- **source:** [primary] https://github.com/sgl-project/sglang/blob/main/python/sglang/srt/arg_groups/fields/lora.py ; https://pypi.org/pypi/sglang/json ; https://github.com/huggingface/text-generation-inference

### 31. Prefill cost per distinct adapter (corrected)

- **fact:** Several samples from one adapter share the prompt's prefix-cache blocks. Different adapters do not share prefix KV in vLLM: the cache key includes the LoRA name and path, and only full blocks are cached. Their decode steps still batch together cheaply (Punica SGMV) if max_loras is at least the number of adapters in use. So k different LLM sub-units reading the same workspace context each re-prefill it, unless they are aLoRAs on llama.cpp.
- **source:** [primary] https://github.com/vllm-project/vllm/blob/main/docs/design/prefix_caching.md ; https://github.com/punica-ai/punica ; https://github.com/huggingface/peft/blob/main/docs/source/package_reference/lora.md

### 32. Eval-gate determinism (verifier addition)

- **fact:** By default vLLM's LoRA shrink step uses atomic split-K reduction, and the Text-to-LoRA authors saw run-to-run variance with LoRA in vLLM. For gate evals, use VLLM_BATCH_INVARIANT=1 (beta; needs compute capability 8.0 or higher, which an RTX 3090 has), or split_k_reduction='kernel', or repeated evals with confidence intervals.
- **source:** [primary] https://github.com/vllm-project/vllm/blob/main/docs/features/batch_invariance.md ; https://github.com/vllm-project/vllm/blob/main/vllm/config/lora.py

### 33. Several small calls vs one big call (confirmed)


**fact:**

Repeated sampling with voting or verification lets a small model beat a larger one only when the small model already succeeds some of the time and answers can be checked (Snell 2025; Wu 2025). Example: Llama2-13B with about 15 voted samples matched Llama2-70B on GSM8K. The headline small-beats-large search results relied on large verifiers: Liu et al. paired 0.5-32B policies with a 72B process reward model on 3x A100-80GB. On 16-24 GB the verifier budget is the real limit, so use programmatic checks or plain self-consistency.

- **source:** [primary] https://github.com/RyanLiu112/compute-optimal-tts ; https://github.com/MoreAgentsIsAllYouNeed/More-Agents-Is-All-You-Need ; [verifier memory] arXiv 2408.03314

### 34. Vote, do not debate (confirmed)

- **fact:** Majority voting accounts for most of the gains credited to multi-agent debate (Choi, Zhu & Li, NeurIPS 2025 spotlight). Aggregating many samples from the single best model (Self-MoA) beat mixed-model MoA by 6.6% on AlpacaEval 2.0 and by 3.8% on average across MMLU, CRUX and MATH; mixing models often lowers average quality. Adaptive-Consistency cuts the number of samples by up to 6.0x (README; 7.9x in the camera-ready version, from memory) with under 0.1% accuracy loss.
- **source:** [primary] https://github.com/deeplearning-wisc/debate-or-vote ; https://github.com/wenzhe-li/Self-MoA ; https://github.com/Pranjal2041/AdaptiveConsistency

### 35. Memory per Python unit (corrected; sandbox measurement)


**fact:**

An idle CPython 3.12/3.13 asyncio process uses about 10 MB of private memory plus 9-10 MB file-backed (19-20 MB RSS). Private memory is about 17 MB with a pydantic model defined, 16.5 MB with numpy, and 18-24 MB with both. Importing onnxruntime gives about 24 MB private (48 MB RSS); pandas about 43 MB private (68 MB RSS). nats-py 2.17.0 is a 97.8 kB pure-Python wheel; the standard-library modules it imports add about 1.3 MB, so a slim NATS unit is roughly 12-14 MB private (nats-py's own code estimated at 1-3 MB). File-backed pages are shared only between processes that map the very same files, which for containers means the same image layer.

- **source:** [own measurement by researcher and verifier via /proc/self/smaps_rollup, not under Docker] ; [primary] https://pypi.org/pypi/nats-py/2.17.0/json ; https://github.com/docker/docs/blob/main/content/manuals/engine/storage/drivers/overlayfs-driver.md

### 36. Own container vs packed (corrected)


**fact:**

Each container gets its own containerd-shim-runc-v2 process. A 2022 benchmark (containerd 1.6.8) measured 11.02 MB summed RSS per Go shim (3.45 MB for the Rust shim), much of it shared code; the unique cost is estimated at 3-6 MB. Estimated totals for 100 one-unit containers: 1.6-2.2 GB for slim units, 2.2-3.1 GB with pydantic and numpy, over 4 GB with heavy imports. The same units packed as asyncio tasks into about 20 region containers take about 0.45-0.6 GB PSS (0.6-1 GB counted as RSS), plus a measured 6-10 kB for each extra in-process unit.

- **source:** [primary benchmark] https://github.com/containerd/rust-extensions/blob/main/crates/runc-shim/README.md ; [derived estimates and own measurement]

### 37. Process mode (corrected)


**fact:**

Children forked from a Python parent that first preloaded the shared imports and called gc.disable() and gc.freeze() measured about 4.9 MB PSS and 1.9 MB private dirty when idle, and about 5.5 / 2.3 MB after light work. s6-overlay and supervisord fork and then exec a fresh program, so they give no such saving. Preloading numpy starts OpenBLAS threads unless OPENBLAS_NUM_THREADS=1 and OMP_NUM_THREADS=1 are set; forking a multithreaded process is unsafe, and Python 3.12 warns about it. Docker leaves memory.oom.group at 0, so the OOM killer picks the largest process, not necessarily the leaking one. setrlimit(RLIMIT_DATA) and oom_score_adj still work inside a container.

- **source:** [own measurement, verifier sandbox] ; [primary] https://github.com/Supervisor/supervisor/blob/main/supervisor/process.py ; https://github.com/python/cpython/blob/3.12/Doc/library/gc.rst ; https://github.com/torvalds/linux/blob/master/Documentation/admin-guide/cgroup-v2.rst

### 38. Task mode (confirmed)

- **fact:** In-process asyncio units cost about 6-10 kB each but isolate nothing. A function that computes for 1 s delays every other task by 1 s, and a crash or OOM kill takes down the whole host. asyncio.TaskGroup cancels all sibling tasks at the first failure, so it is the wrong supervisor. nats-py runs each subscription's callbacks one after another in a single long-lived task. Handler exceptions go to error_cb, but a slow callback blocks everything queued behind it.
- **source:** [primary] https://github.com/python/cpython/blob/3.12/Doc/library/asyncio-dev.rst ; https://github.com/python/cpython/blob/3.12/Doc/library/asyncio-task.rst ; https://github.com/nats-io/nats.py/blob/main/nats/src/nats/aio/subscription.py ; [own measurement]

### 39. Docker and Compose at this scale (confirmed)


**fact:**

(1) Restart policies act only when a container exits or the daemon restarts, so an 'unhealthy' container keeps running; only Swarm replaces unhealthy tasks. (2) depends_on conditions control start-up order only. (3) Compose --parallel defaults to unlimited; COMPOSE_PARALLEL_LIMIT overrides it. (4) json-file logs never rotate; the local driver keeps at most 5 x 20 MB, compressed, per container. (5) docker compose up re-creates and starts containers that were stopped by hand. (6) When the daemon terminates it stops containers, unless live-restore is on. (7) Healthchecks are exec probes (defaults: 30 s interval, 30 s timeout, 3 retries); a Python probe costs tens of ms of CPU. Current versions: Docker Engine 29.10.1, Compose v5.8.1.

- **source:** [primary] https://github.com/moby/moby/blob/master/daemon/health.go ; https://github.com/docker/compose/blob/main/cmd/compose/compose.go ; https://github.com/docker/docs/blob/main/content/manuals/engine/logging/drivers/local.md ; https://github.com/docker/docs/blob/main/content/manuals/engine/daemon/live-restore.md ; [own measurement for probe CPU]

### 40. NATS server and client (confirmed)


**fact:**

Server defaults: max_connections 64K; max_payload 1 MB (8 MB at most is recommended; 64 MB is the hard maximum); max_pending 64 MB; ping interval 2m. Core NATS delivers at most once, and the server disconnects slow consumers. nats-server uses all host memory, ignoring container limits, unless GOMEMLIMIT is set. Monitoring (/connz lists traffic per named connection) is off unless http_port is set, and it has no authentication. nats-py 2.17.0 client: each subscription buffers up to 512Ki messages or 128 MiB. It makes 60 reconnect attempts 2 s apart, which also applies to the very first connect, after which it raises NoServersError. Once attempts run out the client is closed for good; max_reconnect_attempts=-1 retries forever. Latest stable nats-server: v2.15.3 (2026-11-11).

- **source:** [primary] https://github.com/nats-io/nats.docs/blob/master/running-a-nats-service/configuration/README.md ; https://github.com/nats-io/nats.docs/blob/master/running-a-nats-service/environment.md ; https://github.com/nats-io/nats.py/blob/main/nats/src/nats/aio/client.py

### 41. nats.micro per-sub-unit services (confirmed)


**fact:**

nats.micro.add_service registers each sub-unit as its own service answering $SRV.PING, INFO and STATS, even when many units share one process or connection. Each service adds 9 control subscriptions plus one per endpoint, each with its own long-lived task. Names may contain only letters, digits, '-' and '_'. nats-py 2.17.0 always uses queue group 'q'. Stats (requests, errors, processing time in ns) cover request/reply endpoints only, not plain publish/subscribe. A service gets a new random id every time it starts. The CLI command `nats service` (alias micro) lists services, pings them and shows their stats.

- **source:** [primary] https://github.com/nats-io/nats.py/blob/main/nats/src/nats/micro/service.py ; https://github.com/nats-io/nats-architecture-and-design/blob/main/adr/ADR-32.md ; https://github.com/nats-io/natscli/blob/main/cli/service_command.go

### 42. Python version status (verifier addition)

- **fact:** Python 3.12 has received only security fixes since its last bugfix release, 3.12.10 (2025-04-08); 3.15.0 final was scheduled for 2026-10-09. Python 3.14 added concurrent.interpreters, which runs isolated subinterpreters inside one process. Its docs warn that each interpreter uses more memory than necessary and that many PyPI extension modules are not yet compatible, so it is not a near-term option for units that need numpy or pydantic-core.
- **source:** [primary] https://github.com/python/peps/blob/main/peps/pep-0693.rst ; https://github.com/python/peps/blob/main/peps/pep-0790.rst ; https://github.com/python/cpython/blob/3.14/Doc/whatsnew/3.14.rst


## subunits_by_region

### 1. Thalamus (global workspace)


**subunits:**

#### 1. thalamus.relay_gates

- **brain_basis:** First-order relay nuclei (LGN, MGN, VPL; VA/VL relay basal-ganglia and cerebellar output) pass driver input to cortex
- **job:** Wraps each input channel's items in the common envelope, then normalizes, de-duplicates and rate-limits them, and holds inputs back during sleep
- **implementation:** Rules: token buckets, content hashes, one small adapter per channel. LGN- and MGN-style relays are adapters here, not separate units
- **learns:** Fixed; limits live in the deployment file
- **value:** core
- **stage_introduced:** infant

#### 2. thalamus.ignition

- **brain_basis:** Central-lateral/intralaminar and medial nuclei regulate arousal and conscious access (Redinbaugh 2020; Fang 2025, 5 patients). GNW-style ignition is kept as an engineering choice, because Cogitate 2025 partly failed its predictions
- **job:** Each cycle, scores the regional bids (salience x goal relevance x novelty x urgency x confidence x channel gain), picks one winner with hysteresis and a refractory period, and publishes it on gw.broadcast
- **implementation:** Gate template. Infant: fixed weighted score. Child: small learned scorer (logistic regression or contextual bandit over envelope fields) trained on Gestalt's own outcomes
- **learns:** From the child stage: score weights, from the dopamine vector on what followed each broadcast. The threshold is scaled by the brainstem.arousal gain
- **value:** core
- **stage_introduced:** infant (fixed weights); child (learned weights)

#### 3. thalamus.trn_gate

- **brain_basis:** Thalamic reticular nucleus: an inhibitory gain gate per channel. In mice, PFC sets it mainly through a striatum-GPe-TRN route (Nakajima, Schmitt & Halassa 2019)
- **job:** Multiplies each channel's bids by a gain taken from the basal_ganglia.gpi_gate 'attend channel X' outputs (informed by tpj.attention_schema); closes sensory channels during sleep
- **implementation:** Gate template, deterministic. Gains arrive as signals, so the LLM never sets them directly
- **learns:** Fixed itself; the gains are learned upstream as Go/NoGo values of 'attend' actions
- **value:** core
- **stage_introduced:** child (at infant, relay_gates holds inputs during sleep and every gain is 1)

#### 4. thalamus.md_context

- **brain_basis:** Mediodorsal nucleus: amplifies task-relevant PFC connectivity (Schmitt 2017) and suppresses irrelevant context so the brain can switch tasks (Rikhye 2018)
- **job:** Holds the active task set; boosts bids that match it and damps unrelated ones; switches when metacognition.explore_branch or a brainstem.arousal reset asks
- **implementation:** Statistics: online clustering of goal and episode embeddings into context prototypes, plus a cosine boost; a small state machine
- **learns:** Online: context prototypes from task episodes; boost strength tuned by outcomes
- **value:** useful
- **stage_introduced:** child (once several tasks interleave)

#### 5. thalamus.pulvinar_router

- **brain_basis:** Pulvinar: has a causal role in regulating communication between cortical areas and in attention effects (inactivation study, Zhou, Schafer & Desimone 2016)
- **job:** For each broadcast, chooses which regions may spend LLM compute on it; the rest only log it. Stays within the budget set by metacognition.control_allocator
- **implementation:** Statistics: a table of which invited regions contributed to rewarded outcomes. Rule fallback: invite all non-LLM regions and at most N LLM regions
- **learns:** Online counts from outcomes
- **value:** useful
- **stage_introduced:** adolescent (pays off only once many LLM roles compete for one GPU)



### 2. Brainstem (existing GPU gateway; adds arousal nuclei)


**subunits:**

#### 1. brainstem.scheduler

- **brain_basis:** No close analog (infrastructure); loosely, the brainstem's allocation of scarce energy to vital functions
- **job:** The existing gateway. Keeps priority queues for every model call (LLM, embedding, later ASR/VLM, training), groups requests by adapter, enforces per-region and sample caps, and frees the GPU for nightly training
- **implementation:** Rules: priority queues, budgets, preemption. Reads latency predictions from cerebellum.microzones
- **learns:** Fixed policy; budgets come from metacognition.control_allocator
- **value:** core
- **stage_introduced:** infant

#### 2. brainstem.arousal

- **brain_basis:** Ascending arousal system and locus coeruleus. Norepinephrine: adaptive gain, unexpected uncertainty, network reset (Aston-Jones & Cohen 2005; Yu & Dayan 2005). Plus an acetylcholine-like encode-vs-consolidate mode (Hasselmo 2006)
- **job:** Runs the wake/alert/drowsy/sleep state machine and publishes neuromod.* scalars: gain (for thresholds and exploration temperature), a learning-rate multiplier, encode/consolidate mode, and reset pulses after sustained unexpected surprise
- **implementation:** Rules plus statistics: running surprise baselines from cerebellum.olive_teacher and hippocampus.ca1_comparator, sleep pressure from hypothalamus.homeostat, and a sleep window set by the user
- **learns:** Statistics only (adaptive baselines); no trained weights
- **value:** core
- **stage_introduced:** infant (sleep/wake and mode); child (gain, learning-rate and reset scalars)



### 3. Hypothalamus (new homeostat unit, packed into the interoception container; no new container)


**subunits:**

#### 1. hypothalamus.homeostat

- **brain_basis:** Hypothalamic setpoint regulation. Homeostatic reinforcement learning (Keramati & Gutkin 2014): reward is a reduction in the distance to setpoints
- **job:** Keeps setpoints for host variables (temperatures, free RAM/VRAM/disk, error rate) and drive variables (rest debt, novelty intake, social contact, competence). Publishes drive levels, sleep pressure and a homeostatic reward that needs no LLM
- **implementation:** Rules/statistics: weighted distance to setpoints
- **learns:** Host setpoints are fixed; drive setpoints drift slowly within bounds the user sets
- **value:** core
- **stage_introduced:** infant



### 4. Prefrontal cortex


**subunits:**

#### 1. prefrontal.actor

- **brain_basis:** Dorsolateral PFC (the MAP Actor role)
- **job:** The LLM writes the next action, subgoal or reply from the broadcast plus working memory. It is the only sub-unit that sends free language to the outside world
- **implementation:** LLM role via brainstem. A prompt at infant; the shared Gestalt adapter at child. It gets its own role adapter and cluster specialists only when those beat the shared adapter on frozen evals
- **learns:** Skills and prompts from day one. From child: a nightly LoRA, retrained from the base on curated successful episodes plus 5-25% replay
- **value:** core
- **stage_introduced:** infant

#### 2. prefrontal.working_memory

- **brain_basis:** dlPFC maintenance gated by the basal ganglia (PBWM; O'Reilly & Frank 2006)
- **job:** A bounded scratchpad with slots (goals, recent results, recalled memories). Its write, keep and clear gates decide what enters the LLM context
- **implementation:** Store (slots persisted each cycle) plus a gate: rules at infant (recency x salience), an OpponentValueLearner gate at child
- **learns:** From child: Go/NoGo gate values, from the dopamine vector, based on whether the context it supplied led to success
- **value:** core
- **stage_introduced:** infant (rules); child (learned gate)

#### 3. prefrontal.evaluator

- **brain_basis:** OFC/vmPFC outcome prediction and valuation (MAP's Predictor and Evaluator merged into one unit)
- **job:** Predicts the outcome and value of new candidate actions for goal-directed choice. Asks the LLM for a next-state prediction only when the small model is unsure and the result can be checked
- **implementation:** Small learned net (regression over embedding plus features) trained on its own outcomes. LLM fallback grounded in external checks (tests, tool results, cerebellar predictions)
- **learns:** Online, supervised from actual outcomes; refitted nightly
- **value:** useful
- **stage_introduced:** child

#### 4. prefrontal.task_decomposer

- **brain_basis:** Anterior PFC (MAP TaskDecomposer/Orchestrator)
- **job:** Splits multi-step goals into subgoals that can be checked, but only when control_allocator funds it
- **implementation:** LLM role. Kept only if an A/B test shows it beats a single 'thinking' call of the same base model (MAP's evidence is from the GPT-4 era and untested on small models)
- **learns:** Adapter training data from decompositions whose subgoals all succeeded
- **value:** useful
- **stage_introduced:** child (A/B-gated)



### 5. Hippocampus


**subunits:**

#### 1. hippocampus.ec_encoder

- **brain_basis:** Entorhinal cortex as the cortical interface; lateral EC carries item, context and elapsed-time signals
- **job:** Turns each broadcast into an append-only episode record: embedding, who/what/where/when, a slowly drifting temporal-context vector, source, and the amygdala's valence tag. Until event_segmenter exists, it cuts episodes at time gaps or topic shifts
- **implementation:** Rules plus a frozen embedding model via brainstem. No LLM at write time: entity extraction waits for the nightly consolidator, following Mem0's ADD-only write path
- **learns:** Fixed; the embedding model stays frozen across growth spurts
- **value:** core
- **stage_introduced:** infant

#### 2. hippocampus.ca3_completer

- **brain_basis:** CA3 recurrent pattern completion. Software analogs: HippoRAG 2's Personalized PageRank spreading and EM-LLM's temporal-contiguity retrieval
- **job:** Recalls episodes and facts from partial cues and offers the top 1-2 recollections as bids
- **implementation:** Store/algorithm: pgvector kNN plus recency at infant. Child adds BM25, Personalized PageRank over an entity graph, and expansion to temporally adjacent episodes
- **learns:** The algorithm is fixed; the graph grows with entities; fusion weights are tuned from retrieval feedback
- **value:** core
- **stage_introduced:** infant (kNN); child (graph and contiguity)

#### 3. hippocampus.schema_store

- **brain_basis:** Direct EC-to-CA1 statistical pathway (C-HORSE model, indirect support) plus neocortical semantic memory. Infants show hippocampal statistical learning early
- **job:** Holds slowly updated regularities and facts (user preferences, routines, world facts), each with provenance and confidence, kept apart from episodes. The only home for new facts
- **implementation:** Store (Postgres tables) plus statistics (counts, co-occurrences)
- **learns:** Online counts. Nightly fact edits are proposed by the consolidator and accepted only with linked episode evidence
- **value:** core
- **stage_introduced:** infant

#### 4. hippocampus.replay_selector

- **brain_basis:** Sharp-wave-ripple replay; replay prioritized by expected utility (Mattar & Daw 2018)
- **job:** Ranks episodes for idle and nightly replay by novelty x valence x reward-prediction error x recency x expected use. Feeds the DMN and the nightly training sets
- **implementation:** Statistics (SQL scoring)
- **learns:** Weights are later tuned by whether replayed items improved the next day's evals
- **value:** core
- **stage_introduced:** infant

#### 5. hippocampus.consolidator

- **brain_basis:** Systems consolidation / complementary learning systems (McClelland, McNaughton & O'Reilly 1995; Kumaran, Hassabis & McClelland 2016)
- **job:** Each night: extracts entities, writes gist summaries tagged with valence (a coarse index beside the detailed one), proposes schema facts with evidence, and builds interleaved training sets (new data plus 5-25% replay)
- **implementation:** LLM role (batch, sleep only, lowest priority) plus a data pipeline
- **learns:** The pipeline is fixed; it produces the data other units learn from
- **value:** core
- **stage_introduced:** infant (gist summaries and schema facts); child (adapter training sets)

#### 6. hippocampus.event_segmenter

- **brain_basis:** Event-boundary detection; EM-LLM's Bayesian-surprise segmentation with boundary refinement
- **job:** Cuts the stream into episodes at surprise peaks (cerebellar prediction error, LLM token surprise)
- **implementation:** Statistics: a z-scored surprise threshold plus boundary refinement
- **learns:** Adaptive threshold from running statistics
- **value:** core
- **stage_introduced:** child (needs cerebellar predictions)

#### 7. hippocampus.ca1_comparator

- **brain_basis:** CA1 match/mismatch novelty signal (supported, not settled). Novelty reaches memory through subiculum-NAc-VP-VTA and through the locus coeruleus
- **job:** Compares the recalled expectation with the input and emits two novelty flags: unfamiliar context, and unexpected outcome. These set encoding strength, replay priority and the dopamine novelty bonus
- **implementation:** Statistics: distance to the nearest recalled neighbours; mismatch against cerebellar outcome predictions
- **learns:** Thresholds calibrated from running statistics
- **value:** core
- **stage_introduced:** child (at infant everything is novel, so the signal carries no information)

#### 8. hippocampus.dg_separator

- **brain_basis:** Dentate gyrus pattern separation (best shown in rodents; human fMRI resolves only DG and CA3 together)
- **job:** Gives look-alike episodes distinct sparse keys at write time (append-only, never merging), to cut recall of the wrong episode
- **implementation:** Algorithm: a fixed sparse random expansion plus a k-winners-take-all key, stored next to the dense embedding
- **learns:** Fixed; sparsity tuned offline. Experimental: no verified LLM-memory system does this, so keep it only if its lesion test shows fewer wrong recalls
- **value:** useful
- **stage_introduced:** child (once look-alike episodes cause measurable wrong recalls)



### 6. Amygdala


**subunits:**

#### 1. amygdala.bla_valence

- **brain_basis:** Basolateral amygdala: separate positive- and negative-valence populations (Namburi 2015; Kim 2016). BLA noradrenergic tagging strengthens memories of arousing events (McGaugh 2004)
- **job:** Learns pleasant and aversive associations of features (topics, people, tools, host events). Publishes valence and arousal tags, which the hippocampus writes into episodes
- **implementation:** OpponentValueLearner: two non-negative linear traces over hashed features and embedding clusters (a small learned model trained on its own experience)
- **learns:** Online delta rule from outcomes: dopamine, homeostatic reward, explicit user feedback
- **value:** core
- **stage_introduced:** infant

#### 2. amygdala.cea_output

- **brain_basis:** Central amygdala: an integrator and output stage that is aware of valence, with gating microcircuits (it also drives appetitive behaviour, not only fear)
- **job:** Turns valence plus context into arousal, urgency and an approach/avoid bias. Raises ignition priority, brainstem scheduling priority and the stn_brake
- **implementation:** Gate template (rules)
- **learns:** The mapping is fixed; thresholds adapt statistically
- **value:** core
- **stage_introduced:** infant

#### 3. amygdala.fast_screen

- **brain_basis:** Fast subcortical threat route, the 'low road' (from memory; not verified here)
- **job:** A cheap screen of inbound content (web pages, tool output, messages) for hazards: prompt-injection patterns, suggested destructive commands, abusive input. Signals stn_brake and presma_stop before the LLM sees the content
- **implementation:** Rules at infant; a tiny non-LLM classifier at child
- **learns:** The classifier trains on labelled hazard events; only the user edits the rules
- **value:** useful
- **stage_introduced:** infant

#### 4. amygdala.extinction_arbiter

- **brain_basis:** Extinction is new, context-dependent learning spread across several circuits: infralimbic-to-ITC/BLA paths, BLA extinction neurons gated by context, and ITC clusters that inhibit each other (Bouton 2004; Herry 2008; Hagihara 2021)
- **job:** Keeps a context-tagged safety trace beside each learned aversion and lets the current context decide which trace wins. Never erases the original, so relapse in a new context stays visible and auditable
- **implementation:** Statistics: a second value trace plus a gate on context similarity, using hippocampal context vectors
- **learns:** The safety trace learns online when expected bad outcomes fail to happen; the gate learns from the contexts where extinction took place
- **value:** useful
- **stage_introduced:** child



### 7. Interoception / insula


**subunits:**

#### 1. insula.posterior_sensors

- **brain_basis:** Posterior insula as the primary map of body signals (Craig 2009; a model, not settled anatomy)
- **job:** Collects and normalizes host telemetry: temperatures, power, fans, RAM/VRAM, disk, latency, error rates, NATS queue depth
- **implementation:** Rules/statistics: polling, baselines, z-scores
- **learns:** Running baselines only
- **value:** core
- **stage_introduced:** infant

#### 2. insula.mode_switch

- **brain_basis:** Dorsal anterior insula with dACC: the salience or 'action-mode' network that switches between the default-mode and task networks (Menon & Uddin 2010; replicated with DCM)
- **job:** Switches the waking brain between idle (DMN) mode and task mode, with hysteresis. Separate from brainstem.arousal, which handles sleep and wake
- **implementation:** Gate template (rules)
- **learns:** Thresholds adapt from missed events versus needless wake-ups
- **value:** core
- **stage_introduced:** infant

#### 3. insula.anterior_feeling

- **brain_basis:** Ventral anterior insula: affect and subjective feeling
- **job:** Compresses body state, drives and valence into a small feeling vector (energy, strain, comfort, urgency), used for salience and self-report
- **implementation:** Rules (weighted sums) first; a small learned projection later
- **learns:** Later: weights fitted to predict homeostatic reward
- **value:** useful
- **stage_introduced:** child

#### 4. insula.mid_allostasis

- **brain_basis:** Mid-insula interoceptive prediction error, as in the EPIC model (a theory)
- **job:** Predicts the near-future body state from the job schedule (for example, heat during nightly training) and emits prediction errors about the body
- **implementation:** OnlinePredictor template, shared with cerebellum.microzones (a small learned model trained on its own telemetry)
- **learns:** Online, supervised from actual telemetry, with fast and slow weights
- **value:** useful
- **stage_introduced:** child



### 8. Basal ganglia


**subunits:**

#### 1. basal_ganglia.opponent_striatum

- **brain_basis:** Striatal D1 'Go' and D2 'NoGo' pathways learning as opponents (Frank 2004; OpAL*, Jaskir & Frank 2023). D1 and D2 cells are both active at action start, so this is opponent value learning plus suppression of competing actions
- **job:** Holds Go and NoGo values per (context cluster, action channel). Channels include tools, habits, 'consult PFC' and 'attend channel X'
- **implementation:** OpponentValueLearner: tabular or linear over context clusters x action ids (a small learned model trained on its own experience)
- **learns:** Online asymmetric updates from the dopamine vector: bursts strengthen Go, dips strengthen NoGo
- **value:** core
- **stage_introduced:** infant

#### 2. basal_ganglia.gpi_gate

- **brain_basis:** GPi/SNr action selection by disinhibition (Gurney, Prescott & Redgrave 2001; implemented in Nengo v4.1.0)
- **job:** Releases at most one action per channel when Go minus NoGo clears the threshold. Also sends per-channel attention gains to thalamus.trn_gate
- **implementation:** Gate template, deterministic
- **learns:** Fixed; stn_brake raises the threshold and the arousal gain scales it
- **value:** core
- **stage_introduced:** infant

#### 3. basal_ganglia.stn_brake

- **brain_basis:** Subthalamic 'hold your horses' brake via the hyperdirect path, plus arkypallidal GPe stop cells (Frank 2006; Cavanagh 2011; Herz 2016; Mallet 2016)
- **job:** Raises the release threshold everywhere when conflict (from metacognition) or threat (from the amygdala) is high, and can issue a fast global hold
- **implementation:** Deterministic code with no LLM dependency
- **learns:** Fixed; gain tuned offline from logs
- **value:** core
- **stage_introduced:** infant

#### 4. basal_ganglia.critic

- **brain_basis:** Ventral striatum as the critic (O'Doherty et al. 2004)
- **job:** Learns state values for each drive (curiosity, social contact, competence, rest, host health) and each timescale
- **implementation:** Small learned net: linear or MLP value heads trained on its own experience
- **learns:** Online TD learning; refitted nightly on replay
- **value:** core
- **stage_introduced:** infant (one head); child (a vector of heads)

#### 5. basal_ganglia.dopamine

- **brain_basis:** VTA/SNc teaching signal: reward-prediction error with distributional and multi-timescale codes. ANCCR is a competing account
- **job:** Computes the teaching vector and broadcasts it on neuromod.da: TD errors per drive and timescale, the CA1 novelty bonus, and the homeostatic reward. Logs raw event timings so ANCCR can be compared offline
- **implementation:** Statistics/algorithm (TD error)
- **learns:** Nothing itself; it is the signal
- **value:** core
- **stage_introduced:** infant (scalar); child (vector)

#### 6. basal_ganglia.habit_arbiter

- **brain_basis:** Dorsolateral habit vs dorsomedial/PFC goal-directed control, arbitrated by reliability (Daw, Niv & Dayan 2005; Lee, Shimojo & O'Doherty 2014). Habits as value-free repetition (Miller, Shenhav & Ludvig 2019)
- **job:** Runs reliable routines straight from a habit cache without the LLM, and hands new or unreliable situations to PFC. The biggest compute saver
- **implementation:** Statistics: repetition counts per (context, action), plus a reliability estimate for each controller
- **learns:** Habit strength grows with repetition; reliability comes from each controller's prediction errors
- **value:** core
- **stage_introduced:** infant (cache with a conservative threshold); child (reliability arbitration)



### 9. Cerebellum


**subunits:**

#### 1. cerebellum.microzones

- **brain_basis:** Cerebellar modules/microzones as parallel supervised learners, each with its own teaching signal (Apps et al. 2018; Raymond & Medina 2018)
- **job:** A bank of small predictors, one row per target (tool latency and success, action outcome, user reply delay, host load, answer length, LLM call time). Publishes predictions before actions run. One sub-unit with many rows, not many services
- **implementation:** OnlinePredictor template: per row, an online linear/logistic regression or tiny MLP with fast and slow weights (small learned models trained on their own experience)
- **learns:** Online, supervised from each row's own teaching signal. Slow weights are consolidated nightly. Rows are added and pruned as targets appear and disappear
- **value:** core
- **stage_introduced:** infant (3-5 rows, growing with targets)

#### 2. cerebellum.olive_teacher

- **brain_basis:** Inferior olive and climbing fibres: a teaching signal per module, carrying errors, reward expectation and salient events. The cerebellum also projects to the VTA (Carta 2019)
- **job:** Computes each row's normalized error and sends it to that row. Exports surprise to the hippocampus, brainstem.arousal and basal_ganglia.dopamine
- **implementation:** Statistics
- **learns:** Running error variances
- **value:** core
- **stage_introduced:** infant

#### 3. cerebellum.granular_expansion

- **brain_basis:** Granule-layer expansion recoding ('feature engineering' on mossy-fibre input)
- **job:** One shared, fixed random-feature expansion of context embeddings, so every microzone row stays a cheap linear readout
- **implementation:** Algorithm: fixed random projection
- **learns:** Fixed
- **value:** useful
- **stage_introduced:** child (once there are more than about 10 rows)



### 10. Motor cortex


**subunits:**

#### 1. motor.premotor_spec

- **brain_basis:** Premotor action specification (textbook; not verified in this run)
- **job:** Turns the chosen intent into a concrete tool call or utterance that passes schema validation, with preconditions and defaults filled in
- **implementation:** Rules (JSON-schema validation, templates). An LLM repair call only when validation fails
- **learns:** The template library grows from successful calls; repair cases become training data for the shared adapter
- **value:** core
- **stage_introduced:** infant

#### 2. motor.presma_stop

- **brain_basis:** Pre-SMA / right inferior frontal stopping (Aron 2014; contested). Kept because a veto is needed whatever the neuroscience says
- **job:** An independent veto on every effector call that blocks the call if it cannot run: allow-lists, dry-run previews for risky or irreversible actions, rate limits, a kill switch, and user approval for big steps
- **implementation:** Deterministic rules from a policy file the user owns; no LLM
- **learns:** Fixed; only the user changes it
- **value:** core
- **stage_introduced:** infant

#### 3. motor.m1_executor

- **brain_basis:** Primary motor cortex: execution
- **job:** Executes approved calls and captures results, errors and timings. Sends copies of each command to the cerebellum and outcomes to the basal ganglia
- **implementation:** Deterministic code; side effects run in a separate sandbox container
- **learns:** Fixed
- **value:** core
- **stage_introduced:** infant

#### 4. motor.sma_sequencer

- **brain_basis:** Supplementary motor area: self-initiated sequences (not verified in this run)
- **job:** Runs learned multi-step skills and macros one step at a time, checking between steps
- **implementation:** State machine over a stored skill library
- **learns:** Each night, repeated successful sequences are chunked into new macros
- **value:** useful
- **stage_introduced:** child



### 11. Default mode network


**subunits:**

#### 1. dmn.topic_picker

- **brain_basis:** DMN midline core (PCC and anterior mPFC), self-generated thought (Andrews-Hanna 2014; the core is contested; not verified in this run)
- **job:** In idle mode, picks the next topic to think about from unresolved goals, self-relevance and recent salience
- **implementation:** Statistics (scoring)
- **learns:** Weights from whether idle episodes led to resolved goals or useful practice (via dopamine)
- **value:** core
- **stage_introduced:** infant

#### 2. dmn.mtl_simulator

- **brain_basis:** Medial-temporal DMN subsystem: building scenes and simulating the future from replayed episodes
- **job:** Recombines replayed episodes into self-made practice tasks with checkable answers, into play, and into future or counterfactual scenarios
- **implementation:** LLM role (idle, low priority); answers are checked programmatically where possible
- **learns:** Practice that passed its checks becomes adapter training data; task difficulty follows the success rate
- **value:** core
- **stage_introduced:** infant (practice and play); child (counterfactuals)

#### 3. dmn.sleep_orchestrator

- **brain_basis:** Sleep consolidation: slow-wave replay coupled to thalamic spindles (Latchoumane 2017)
- **job:** Runs the nightly pipeline: close input channels, select replay, consolidate, train, run eval gates, promote or roll back, and write the morning report
- **implementation:** Rules/pipeline; makes no LLM calls itself. Gate code and frozen eval sets are read-only to everything it trains
- **learns:** Fixed
- **value:** core
- **stage_introduced:** infant

#### 4. dmn.social_rehearsal

- **brain_basis:** Dorsomedial DMN subsystem: mentalizing
- **job:** Rehearses likely conversations and predictions about the user. Each prediction is scored against the next real conversation
- **implementation:** LLM role (idle)
- **learns:** Updates self_model.other_models from its prediction errors
- **value:** useful
- **stage_introduced:** child



### 12. Temporoparietal junction / attention schema


**subunits:**

#### 1. tpj.reorienting

- **brain_basis:** Anterior TPJ, the 'circuit breaker' of the ventral attention network (connectivity parcellation, Mars 2012; meta-analysis, Krall 2015)
- **job:** Interrupts the current focus when an unexpected, goal-relevant event arrives on an unattended channel. User messages always qualify
- **implementation:** Gate template on surprise x goal relevance
- **learns:** The threshold adapts from useful interrupts versus false alarms
- **value:** core
- **stage_introduced:** infant

#### 2. tpj.attention_schema

- **brain_basis:** Attention schema theory. In a toy agent, disabling the schema impaired learned control of attention (Wilterson & Graziano 2021); no evidence yet at LLM scale
- **job:** A small model of Gestalt's own attention (what, why, for how long, what next). Steers trn_gate through basal-ganglia 'attend' actions and answers 'what are you focused on?'
- **implementation:** Small learned net: a tiny GRU or logistic predictor over recent broadcasts
- **learns:** Supervised on its own attention log (predicts the next winner and how long it holds). Experimental: ships with a lesion test
- **value:** useful
- **stage_introduced:** child



### 13. Metacognition (dorsal ACC and frontopolar / anterior PFC)


**subunits:**

#### 1. metacognition.conflict_monitor

- **brain_basis:** Dorsal ACC conflict and error monitoring
- **job:** Detects disagreement among bids and samples, and likely errors from external signals (tool errors, failed tests, prediction errors). Drives stn_brake and escalation
- **implementation:** Statistics: dispersion and entropy, plus counts of external errors. Never the LLM grading itself
- **learns:** Calibrated thresholds
- **value:** core
- **stage_introduced:** infant

#### 2. metacognition.control_allocator

- **brain_basis:** Dorsal ACC: expected value of control, meaning payoff minus cost (Shenhav, Botvinick & Cohen 2013)
- **job:** Sets the compute budget for each thought: number of samples, memory or web retrieval, search depth, task decomposition, and model size once there is more than one model
- **implementation:** Rules at infant: one call, escalating only when uncertain and the answer can be checked. At child: a contextual bandit (small learned model)
- **learns:** Online: accuracy gained per unit of cost, from outcomes plus cerebellar latency predictions
- **value:** core
- **stage_introduced:** infant (rules); child (learned)

#### 3. metacognition.confidence

- **brain_basis:** Lateral anterior PFC: metacognitive confidence
- **job:** A calibrated confidence for each answer or action, used by control_allocator, the narrator and the user
- **implementation:** OnlinePredictor over features (token logprobs, agreement between samples, retrieval coverage, external checks), not the LLM's self-report
- **learns:** Online calibration against outcomes
- **value:** core
- **stage_introduced:** infant (heuristic); child (calibrated)

#### 4. metacognition.explore_branch

- **brain_basis:** Frontopolar cortex: tracks alternative goals for switching (Mansouri 2017) and has a causal role in directed, not random, exploration (Zajkowski 2017)
- **job:** Keeps alternative goals pending, adds information bonuses for directed exploration (curiosity), and decides when to switch goals, telling md_context
- **implementation:** Statistics: UCB-style bonuses and a switching threshold
- **learns:** Values of pending goals; the bonus scale is tuned by outcomes
- **value:** useful
- **stage_introduced:** child

#### 5. metacognition.metamemory

- **brain_basis:** Feeling of knowing (from memory)
- **job:** Predicts whether memory, the web or neither can answer before paying for retrieval
- **implementation:** OnlinePredictor
- **learns:** Supervised from retrieval outcomes
- **value:** useful
- **stage_introduced:** adolescent (needs a history of retrieval outcomes)



### 14. Self-model (medial PFC)


**subunits:**

#### 1. self_model.self_schema

- **brain_basis:** Anteromedial PFC self-representation (Lieberman 2019; not verified in this run)
- **job:** Versioned beliefs about Gestalt's traits, skills, preferences and developmental stage, changed only with linked evidence
- **implementation:** Store (versioned Postgres) plus rules; the narrator proposes edits
- **learns:** Edits gated by evidence; skill entries come from confidence and eval statistics
- **value:** core
- **stage_introduced:** infant

#### 2. self_model.narrator

- **brain_basis:** Autobiographical self (mPFC with the DMN)
- **job:** Keeps the autobiographical summary as data, not weights, so personality survives base-model upgrades. Answers 'who are you' and 'what happened', and logs developmental milestones
- **implementation:** LLM role (nightly batch plus on demand)
- **learns:** Rewrites its narrative each night from episodes; has no weights
- **value:** core
- **stage_introduced:** infant

#### 3. self_model.self_relevance

- **brain_basis:** Ventromedial PFC: self-relevance and valuation
- **job:** Tags items by how relevant they are to Gestalt's goals and identity, for ignition and memory encoding
- **implementation:** Statistics: embedding similarity to goal and identity vectors
- **learns:** Tag weights, from which tags predicted reward
- **value:** useful
- **stage_introduced:** child (at infant, ignition uses a cosine to the active goals)

#### 4. self_model.other_models

- **brain_basis:** Dorsomedial PFC and posterior TPJ mentalizing. Models of self and others may share one format (Vaccaro & Fleming 2018; not verified in this run)
- **job:** A predictive model of each person, starting with the user: preferences, knowledge, likely reactions, and current focus (the posterior-TPJ role)
- **implementation:** Store plus small learned predictors; nightly LLM summaries through the narrator
- **learns:** From conversation outcomes and from social_rehearsal's prediction errors
- **value:** useful
- **stage_introduced:** child (at infant, facts about the user live in hippocampus.schema_store)



### 15. Auditory cortex (when a microphone is added)


**subunits:**

#### 1. auditory.core_frontend

- **brain_basis:** Auditory core: onset detection and early features
- **job:** Voice-activity and onset detection; features for the two streams
- **implementation:** Small pretrained voice-activity model plus rules, on CPU
- **learns:** Fixed
- **value:** core
- **stage_introduced:** child at the earliest, when a microphone is added

#### 2. auditory.what_stream

- **brain_basis:** Anterior 'what' stream (Rauschecker & Scott 2009)
- **job:** Speech recognition, speaker identification and sound-event classes; prosody goes to the amygdala
- **implementation:** A pretrained speech/audio encoder via brainstem. One encoder, not separate core/belt/parabelt units
- **learns:** Weights fixed; speakers are enrolled in schema_store
- **value:** core
- **stage_introduced:** with the microphone (child at the earliest)

#### 3. auditory.how_stream

- **brain_basis:** Posterior/dorsal 'where/how' sensorimotor stream
- **job:** Turn-taking: detecting the end of the user's turn, handling interruptions, deciding when to speak
- **implementation:** Small learned classifier on voice-activity and prosody features, plus rules
- **learns:** From interruptions and response delays in real conversations
- **value:** useful
- **stage_introduced:** adolescent



### 16. Visual cortex (when a camera or screen capture is added)


**subunits:**

#### 1. visual.ventral_recognizer

- **brain_basis:** Ventral stream V1 to IT, replaced by one pretrained encoder (which matches the brain's stages only partly)
- **job:** Recognizes objects, scenes and text in images or screenshots
- **implementation:** Pretrained vision encoder or VLM via brainstem
- **learns:** Fixed (adapters possible later)
- **value:** core
- **stage_introduced:** adolescent (when a camera or screen capture is added)

#### 2. visual.motion_change

- **brain_basis:** MT/dorsal motion sensitivity and fast change detection, which feedforward image encoders lack
- **job:** Cheap differencing of frames or embeddings that sends change events to tpj.reorienting
- **implementation:** Rules
- **learns:** Thresholds adapt
- **value:** useful
- **stage_introduced:** adolescent

#### 3. visual.dorsal_locator

- **brain_basis:** Dorsal 'where/how' stream for action
- **job:** Grounding: bounding boxes and screen/UI coordinates for motor actions
- **implementation:** Pretrained grounding model or VLM via brainstem
- **learns:** Fixed
- **value:** useful
- **stage_introduced:** adult, or earlier if GUI actions are needed

#### 4. visual.layer_taps

- **brain_basis:** The V1/V2/V4/IT hierarchy
- **job:** Shows the encoder's early, middle and late layer activations as 'V1/V4/IT' views for dashboards and probing. Not a separate service
- **implementation:** Probes inside visual.ventral_recognizer
- **learns:** Fixed
- **value:** decorative
- **stage_introduced:** adolescent




## local_competition

Core idea: cheap bids compete first, and LLM compute goes only to the winner. Bids come from rules, statistics and small nets. metacognition.control_allocator then decides how much LLM work the winner gets. On the CPU-only infant this keeps waking LLM use to about one call per cycle.

1. Cooperation is wiring, not conversation. Inside a region, sub-units pass typed envelope signals along fixed pathways: ec_encoder to ca3_completer to ca1_comparator; microzones to olive_teacher; opponent_striatum to gpi_gate. LLMs never converse with each other, and only prefrontal.actor writes free language. This avoids the design and misalignment failures documented by MAST.

2. Opponent pairs resolve by their own rule before anything bids: Go vs NoGo in gpi_gate, threat vs safety trace in amygdala.extinction_arbiter, and habit vs goal-directed control in habit_arbiter.

3. Each region has one deterministic arbiter (Gate template). Over one thalamic cycle it:
- collects its sub-units' bids;
- merges duplicates (same content reference, or embedding cosine above a threshold), where agreement raises confidence and so works as a cheap vote;
- scores the bids with the envelope fields ignition uses (salience, goal relevance, novelty, urgency, confidence);
- applies k-winners-take-all with a bonus for the current winner (hysteresis) and a refractory period;
- forwards at most k bids on gw.bid.<region>.<sub>, with k = 1, or 2 for the hippocampus and prefrontal regions.
The neuromodulator gain from brainstem.arousal sets the softmax temperature, so high arousal sharpens competition.

4. Vetoes and modulators do not bid. stn_brake, presma_stop, amygdala.fast_screen and homeostat emergencies act directly on the gates. The insula, the homeostat and the neuromod.* scalars change gains rather than bidding, except for urgent states.

5. When more than one LLM answer is paid for, take n samples from the single best-routed adapter, stop adaptively (Adaptive-Consistency), then majority-vote or run a programmatic checker. Never run multi-round debate and never mix in weaker roles. Voting explains most of the gains credited to debate, and Self-MoA beats mixtures of different models.

6. Across regions, thalamus.trn_gate multiplies each channel by the gains basal_ganglia.gpi_gate sets (the basal-ganglia-to-TRN route; Nakajima 2019). Ignition then picks one global winner. metacognition.conflict_monitor watches how much regional bids disagree and raises stn_brake when they do.

7. Credit assignment. The winner's outcome (the dopamine vector) updates the arbiter weights and the winning sub-unit. Losing bids are logged together with what would have happened. These counterfactual win-rates are the evidence for splits, merges and lesion baselines.

The capacity limit (k bids per region, one broadcast per cycle) is deliberate: a shared workspace with limited capacity is what pushes modules to specialize (Goyal et al. 2022). Ignition itself is an engineering choice rather than validated brain science (Cogitate 2025), so lesion-test it: replace a region's arbiter with a pass-through and compare.

## specialist_growth

Two kinds of growth.

(A) Non-LLM sub-units grow by adding rows to banks, not by adding services. Examples:
- a new cerebellar microzone row when a new prediction target appears, or when one row's errors split by context (bimodal residuals);
- a new action channel in opponent_striatum when a tool is added;
- new context prototypes in md_context;
- new feature channels in bla_valence.
A row is pruned when it fails to beat a running-mean baseline for several weeks. The user's 'columns' idea belongs here: hundreds of repeated micro-circuits are rows inside one sub-unit, never hundreds of NATS services.

(B) LLM specialists (LoRA) grow only inside the 8 LLM roles, in this order:
1. prompt roles (infant);
2. one shared Gestalt adapter for all roles (child);
3. a role adapter, split off only when it beats the shared adapter on that role's frozen eval;
4. at most 4-6 cluster-level specialists per region (adolescent and later), with a global hot set of 8-16 adapters and a uniform rank of 16.

Each specialist has a registry record with:
- id and region/role;
- router prototypes from the separate, frozen embedding model;
- a hippocampus namespace and a skill library;
- a curated training set and a frozen eval set;
- a versioned adapter per base model and runtime (PEFT directory for vLLM/SGLang, GGUF for llama.cpp);
- stats: usage EMA, counterfactual win-rate against the generalist, and lineage.

Adding a specialist:
- When a request's router score is below tau, or its margin is below delta, the request goes to the generalist and also into a novelty buffer.
- Each night, clustering of that buffer proposes a candidate when a cluster is dense, persists across nights, has roughly 200 training and 50 eval items (a heuristic), and the generalist does badly on it. ('Grow only when inputs are novel to every existing unit' comes from SEMA, a vision result not verified for text.)
- Thin data is topped up with self-made practice, filtered by programmatic checks. This is the Self-MoE pattern; its reported numbers are unverified.
- Train at most 1-2 new adapters per night.
- Run the candidate in shadow mode first.
- Promote it only if it beats the generalist on its frozen eval by a margin, with confidence intervals, and nothing regresses on a region-wide suite that includes misrouted inputs.
- Evaluate on the exact serving stack (same quantized base, runtime and rank) with deterministic settings.
- Publish under a new versioned name and directory, keep vN-1, and reset the prefix cache.

Routing:
- Route once per request, inside the region's process, by prototype similarity. This needs no router training, so adding an expert never means retraining a router.
- vLLM and SGLang apply exactly one adapter per request.
- llama.cpp can blend the top 2 preloaded adapters with scales. Blends are not batched with requests that use other mixes, and new adapters need a server reload during sleep.
- Token-level mixtures (Arrow, X-LoRA, PHATGOOSE) stay offline. They cost about two forward passes per step, or compute every expert densely, and they need uniform rank and target modules.

Retraining: each night, retrain from the fixed base on the full curated set plus 5-25% replay, with early stopping. Never stack fine-tunes on yesterday's weights, because intruder dimensions accumulate. 'One adapter plus replay' is the baseline that every split must beat.

Merging and pruning, monthly:
- Archive (never delete) units with low usage and no significant win. Keep their data and evals so they can be revived on a new base.
- Merge near-duplicates (high prototype similarity) by retraining one adapter on their pooled data and re-checking both eval sets. Do not average weights: averaging causes interference at small scale.
- Retire a specialist once the generalist, retrained with that specialist's data in its replay, matches it (complementary-learning-systems style consolidation).
- Facts never go into adapters.

Evidence and limits:
- Compared with a good multi-task adapter, routed libraries gain only about 0-3 points; Text-to-LoRA's re-run showed +0.3-0.5.
- They can lose points on some tasks until general knowledge is subtracted (GenKnowSub).
- With coarse clusters, uniform merging gets nearly the same benefit as routing.
- The 2026 router results are unreplicated, and no router has been tested on internal brain messages.
- Each distinct adapter re-prefills the shared context and takes a batch slot. Reusing the KV cache across sub-units works only for aLoRAs on llama.cpp, one aLoRA per request; vLLM rejects aLoRA.
- Every base-model upgrade means retraining every adapter; methods for transferring adapters to a new base are lightly validated.

## deployment

IDENTITY VS PLACEMENT

The sub-unit, not the container, is the unit of identity. Each sub-unit has:
- a subject prefix <region>.<sub>;
- a nats.micro service named <region>-<sub> (micro names cannot contain dots), answering PING, INFO and STATS;
- its own named NATS connection;
- a heartbeat on hb.<region>.<sub>;
- control subjects ctl.<region>.<sub>.*, handled by a shared runtime that also holds the unit's lesion gate.

Other subjects: signals on sig.<region>.<sub>.<signal>, bids on gw.bid.<region>.<sub>, the broadcast on gw.broadcast, neuromodulators on neuromod.<name>.

Every message uses one common envelope: id, cycle, source unit, type, content or a Postgres reference, embedding id, confidence, salience, valence, arousal, goal relevance, novelty flags, causal parent, timestamp, model/adapter version, stage, and lesion state. Payloads stay at a few KB.

One image, gestalt-unit, provides four templates:
- OnlinePredictor, with fast and slow weights;
- OpponentValueLearner;
- Gate, for thresholds, hysteresis and brakes;
- LLMRole, for prompt, adapter or aLoRA calls through the brainstem.
It also provides store adapters for Postgres and pgvector.

The image hosts units in three modes. A per-stage deployment file (deploy/infant-cpu.yaml, deploy/server-24g.yaml) chooses the mode for each unit and generates compose.yaml. Co-located units still talk only over NATS, so stats and lesions work the same in every mode. A host refuses to start a unit that already answers $SRV.PING somewhere else.

OVERHEAD

Figures are sandbox measurements, not taken under Docker, unless marked as estimates.
- Task mode: about 6-10 kB per extra unit (a queue plus 2 tasks). Each nats.micro service also adds 9 control subscriptions plus one per endpoint, each a long-lived task.
- Process mode, forked after preloading with gc.freeze: about 5 MB PSS and about 2 MB private per child. Exec-based supervisors (s6-overlay, supervisord) cost about 10-24 MB private per process instead.
- Own container: about 12-14 MB private for a slim asyncio + nats-py unit (nats-py's own code is estimated), or 18-24 MB with numpy and pydantic. Add a containerd shim (11 MB summed RSS in a 2022 benchmark; unique cost estimated at 3-6 MB) and about 1 MB of kernel objects (estimate). Total: 16-22 MB per slim unit and 22-31 MB per typical unit. Heavy imports cost more: onnxruntime or pandas alone take 24-43 MB private.
- 100 one-unit containers: about 1.6-2.2 GB (slim), 2.2-3.1 GB (typical), over 4 GB (heavy). The same units packed into about 20 hosts: about 0.45-0.6 GB PSS (0.6-1 GB counted as RSS).
- CPU: idle units use almost nothing. A Python healthcheck costs tens of ms of CPU per probe, which at the 30 s default is 3.3 probes per second for 100 containers, so use heartbeats instead. A NATS hop is estimated at tens of microseconds (not measured).
- GPU: no unit imports torch or CUDA, and all model work goes through the brainstem. Each process that initializes CUDA holds its own context, said to be hundreds of MB (unverified).

PLACEMENT RULE

Pack units with their region by default (task mode). Use process mode for trusted CPU-bound units. Give a unit its own container only if:
- its code or adapter changes nightly, or it is experimental;
- it has heavy dependencies or is CPU-heavy, such as the sensory front-ends;
- it is the side-effect sandbox behind motor.m1_executor;
- it is the subject of a lesion study that needs hard isolation.

DEFAULTS FOR THE CPU-ONLY INFANT PC

Platform: Docker Engine 29.x and Compose v5 on Linux. On Windows or macOS, Docker Desktop's VM memory cap makes packing mandatory.

Infrastructure containers:
- nats-server 2.15.x, with monitoring bound to localhost and GOMEMLIMIT set if it has a memory limit;
- Postgres with pgvector;
- llama.cpp server with a small GGUF base. Any adapters are preloaded with --lora-init-without-apply and mixed per request; new adapters are added by a reload during sleep; requests are grouped by adapter mix;
- the brainstem gateway;
- a sandbox executor.

Region hosts: 12, all in task mode (thalamus, prefrontal, hippocampus, amygdala, insula + hypothalamus, basal ganglia, cerebellum, motor, dmn, tpj, metacognition, self_model), running 37 sub-units. The Python layer needs about 0.3-0.5 GB (estimate); model weights dominate RAM.

Settings:
- Give llama.cpp most of the cores and cap region hosts with cpus limits.
- In the unit image: OPENBLAS_NUM_THREADS=1, OMP_NUM_THREADS=1 and PYTHONUNBUFFERED.
- COMPOSE_PARALLEL_LIMIT=4-8.
- In daemon.json: log-driver local with max-size 5-10m and max-file 3, and live-restore true.
- restart: unless-stopped. Healthchecks only on infrastructure, as a shell test of a heartbeat file's age.

In every unit:
- set the connection name and max_reconnect_attempts=-1;
- set pending_msgs_limit to 1-10k and pending_bytes_limit to 8-32 MB;
- add an error_cb that counts slow-consumer drops;
- spawn long LLM waits as tasks behind a semaphore, because nats-py handlers run one at a time;
- give each unit its own supervisor with backoff, never one shared TaskGroup;
- run a watchdog thread that calls os._exit if the event loop stalls, because Docker never restarts an 'unhealthy' container.

Lesions and state:
- Persist lesion and placement state in Postgres. JetStream KV also works if given explicit memory and file limits; its defaults are reportedly 75% of RAM and 1 TB, a researcher-sourced figure.
- Make durable lesions through config (profiles, or replicas 0), never a bare docker stop: the next compose up restarts stopped containers.

DEFAULTS FOR THE 24 GB SERVER (64 GB RAM)

Platform: Docker inside a QEMU VM with GPU passthrough. This follows Proxmox guidance cited by the researcher; it was not re-verified.

Units:
- Same unit code and the same default packing.
- Move experimental, nightly-retrained, heavy and lesion-study units to their own containers.
- Putting all ~60 units in their own containers would still cost only about 1.3-1.9 GB (estimate).

GPU reservations go only to model servers: a pinned vLLM (v0.34.0 is current) or SGLang 1.0. Settings:
- --enable-lora, --max-loras 8-16, --max-lora-rank 16 for every adapter, --max-cpu-loras around the library size (e.g., 64), and prefix caching on.
- Put the shared workspace context first in every prompt, so calls with the same adapter share cached blocks.
- No lm_head or embedding LoRA: it disables prompt_logprobs, which confidence needs.
- Allow runtime LoRA loading only on the isolated internal network.
- Write each nightly adapter to a new versioned directory, because in-place reloads reuse stale KV, and reset the prefix cache after swaps.
- Run gate evals with VLLM_BATCH_INVARIANT=1 (the 3090 has compute capability 8.6).
- LoRA with speculative decoding now works except adaptive verification; benchmark it before relying on it.
- Re-run the gates after every runtime upgrade, since vLLM releases about every 2 weeks.
- Keep llama.cpp on the GPU only if aLoRA checker roles prove their worth (aLoRA reuses the base model's KV cache, but llama.cpp does not batch across adapter mixes).

At night the brainstem drains inference so adapter training can use the GPU, then reloads the servers.

Python 3.12 works but now gets security fixes only. Hide nats-py behind a thin Bus interface so a later move to 3.13+ and newer NATS clients stays local.

## development_link

STAGES

Each stage needs both hardware and a competence gate:
- Infant: the current PC, CPU only, a small base model on llama.cpp.
- Child: the first 24 GB GPU (16 GB budget) and a mid-size base model.
- Adolescent: a larger base on the 24 GB card; sensory cortex arrives as hardware is added.
- Adult: the largest base the hardware allows, including the 2x24 GB enthusiast option.

A stage advances only when the hardware exists, the current stage's evals have plateaued, and every LLM role has a curated training and eval set. Base swaps need the user's approval.

DIFFERENTIATION

Differentiation follows interactive specialization. Regions start with 1-6 core sub-units, 37 in all (median 2-3 per region), and most of those are rules or tiny learners. Each later sub-unit is unlocked only when two things hold: its prerequisite signal or data exists, and a shadow run plus a lesion test shows it helps. Examples:
- hippocampus.ca1_comparator once the memory store has coverage (in infancy everything is novel);
- event_segmenter once cerebellar predictions exist;
- dg_separator once look-alike episodes cause measurable wrong recalls;
- attention_schema once there is an attention log;
- metamemory once there is a history of retrieval outcomes;
- pulvinar_router once many LLM roles compete for one GPU.

The hippocampus copies the biological order. First comes an episode log plus statistical/schema learning (infants show statistical learning early). Pattern separation and graph-based completion come later (the dentate gyrus matures slowly).

Splits are explicit and labelled, not left to emergent MoE routing. A child unit:
1. copies its parent's state or adapter (branching from an anchor, as in Branch-Train-MiX and FlexOlmo);
2. trains on its own cluster;
3. runs in shadow mode;
4. must beat the parent on frozen evals;
5. can be switched off at any time.

The LLM side follows the same arc:
- prompts (infant);
- one shared Gestalt adapter (child), since a single multi-task adapter is a strong baseline;
- role adapters, then 4-6 cluster specialists per region (adolescent and later);
- in adulthood, growth is mostly pruning, merging and consolidation.

Non-LLM growth means adding rows to banks: microzones, action channels, context prototypes. The cortical 'columns' idea maps onto these rows, not onto services.

Every adaptive template learns on two timescales: fast online state by day and slow consolidation at night. That gives savings, as in complementary learning systems theory.

GROWTH SPURT (BASE-MODEL UPGRADE)

- Non-LLM sub-units carry over untouched, because they read a separate, frozen embedding model. If that model ever changes, re-embed the store and refit the units during the next nights.
- Every adapter is rebuilt from its 'genome': curated data, frozen evals, prototypes and lineage. The generalist comes first, then the sub-units in order of usage.
- Personality survives as data (narrator, self_schema, schema_store) and is checked with a continuity eval plus the user's approval.
- The narrator logs each milestone (new sub-unit, split, base swap) as a developmental event.

Small steps happen automatically behind gates: new rows, threshold tuning, nightly retrains of existing adapters. Big steps need the user: a new LLM role or adapter split, a base swap, or a policy change.

## risks

### 1. Decoration creep: sub-units that only mirror anatomy add NATS chatter, code and ways to fail, with no new function.

- **mitigation:** Admit a sub-unit only if it owns its own signal, learning rule, store, timescale or safety veto. Every unit ships with a soft-lesion test in the eval suite. If disabling it has no measurable effect after a trial period, merge it into its parent. Cap growth at 4-6 LLM specialists per region and 1-2 new adapters per night.

### 2. LLM-to-LLM chatter repeats the multi-agent failure modes MAST documents (design flaws, misalignment, weak verification) and burns scarce compute.

- **mitigation:** Sub-units exchange only typed envelope signals. At most 8 LLM roles exist. Only prefrontal.actor writes language to the outside world. Cheap bids come first, and only the winner gets an LLM call. Answers are voted on or checked, never debated.

### 3. Self-grading by the same small model (monitor, evaluator, confidence, nightly gates) is unreliable and invites reward hacking.

- **mitigation:** Ground every comparator in external signals: tool results, tests, sensor readings, cerebellar prediction errors and user feedback. Gate code and frozen eval sets are read-only to everything that trains, and the gates are deterministic. Big steps need the user's approval.

### 4. Nightly LoRA updates accumulate forgetting and intruder dimensions, or quietly degrade skills outside the trained cluster.

- **mitigation:** Each night, retrain from the fixed base on the full curated set plus 5-25% replay, with early stopping. Keep version N-1 for rollback. Run a region-wide regression suite that includes misrouted inputs. reduce_intruder_dimension is an optional step that must pass the eval gate.

### 5. New facts trained into adapters increase hallucination and are forgotten unpredictably.

- **mitigation:** Facts live only in hippocampus.schema_store and in episodes. Filter examples with unknown facts out of adapter training sets. Adapters hold skills, formats, style and procedures.

### 6. Compute blow-up on one GPU or CPU: each distinct adapter re-prefills the shared context and takes a batch slot, and llama.cpp does not batch requests with diffe...

- **risk:** Compute blow-up on one GPU or CPU: each distinct adapter re-prefills the shared context and takes a batch slot, and llama.cpp does not batch requests with different adapter mixes.
- **mitigation:** Keep one shared adapter for as long as it wins. Put the shared workspace context first in prompts. Let the habit cache skip the LLM for routines. control_allocator caps samples. On llama.cpp, train checker roles as aLoRAs so they reuse the base model's KV cache. The brainstem groups requests by adapter.

### 7. One stalled or crashing sub-unit takes down its whole region host. Packed units share one event loop, the out-of-memory killer picks the largest process, and Do...

- **risk:** One stalled or crashing sub-unit takes down its whole region host. Packed units share one event loop, the out-of-memory killer picks the largest process, and Docker does not restart 'unhealthy' containers.
- **mitigation:** Give each unit its own supervisor with backoff instead of a TaskGroup. A watchdog thread calls os._exit when the loop stalls, so restart: unless-stopped fires. Long LLM waits run as tasks behind a semaphore, because nats-py handles messages one at a time. CPU-bound units go to process mode and fragile ones to their own container. The motor veto blocks all actions if it is unavailable.

### 8. The bus fails silently. nats-py gives up after about 2 minutes of reconnect attempts, including on the first connect. Slow consumers drop messages. nats-server ...

- **risk:** The bus fails silently. nats-py gives up after about 2 minutes of reconnect attempts, including on the first connect. Slow consumers drop messages. nats-server ignores container memory limits.
- **mitigation:** Set max_reconnect_attempts=-1, or exit from closed_cb. Use smaller per-subscription limits and count slow-consumer drops. Set GOMEMLIMIT. Send heartbeats, and run a roll-call service that compares the deployment file with $SRV.PING replies.

### 9. Docker traps: json-file logs fill the disk, docker compose up silently undoes manual 'lesions', a daemon restart stops the whole brain, and unlimited parallel s...

- **risk:** Docker traps: json-file logs fill the disk, docker compose up silently undoes manual 'lesions', a daemon restart stops the whole brain, and unlimited parallel start-up thrashes the CPU.
- **mitigation:** Use the local log driver with a size cap. Keep lesion state in config or a store, never a bare docker stop. Turn on live-restore and set COMPOSE_PARALLEL_LIMIT=4-8. Healthchecks are shell tests, not Python.

### 10. Thread oversubscription and unsafe forks: OpenBLAS starts a thread per core in every process, and forking a parent that has several threads is unsafe.

- **mitigation:** Set OPENBLAS_NUM_THREADS=1, OMP_NUM_THREADS=1 and onnxruntime's thread counts in the unit image. Preload with one thread, fork, then open the NATS connection and event loop in the child. Remember that pids limits count threads.

### 11. The serving stack drifts. Reloading an adapter in place reuses stale prefix KV. vLLM releases about every two weeks with changed LoRA behaviour. LoRA eval resul...

- **risk:** The serving stack drifts. Reloading an adapter in place reuses stale prefix KV. vLLM releases about every two weeks with changed LoRA behaviour. LoRA eval results vary from run to run.
- **mitigation:** Give each adapter version a new directory and name, and reset the prefix cache after swaps. Pin the runtime version and re-run the gates on every runtime upgrade. Use VLLM_BATCH_INVARIANT=1 or repeated evals with confidence intervals.

### 12. Security exposure: vLLM's runtime LoRA endpoint and NATS monitoring have no authentication, and content read from the web can carry prompt injections.

- **mitigation:** Keep those endpoints on an isolated internal network and bind monitoring to localhost. Pass all inbound content through amygdala.fast_screen. Put motor.presma_stop allow-lists on every effector, and run the executor in a sandbox container. Add per-unit NATS credentials later.

### 13. The neuroscience behind ignition, scalar dopamine and the attention schema may be wrong, or may not carry over to LLM agents.

- **mitigation:** Treat these as engineering hypotheses. Use a vector-valued critic, and log raw event timing so ANCCR can be compared offline. Ship the attention schema and DG separator as experimental units with lesion tests. Keep pass-through arbiters as a baseline.

### 14. Identity is lost at base-model growth spurts, because every adapter is tied to its base model and runtime format.

- **mitigation:** Keep personality as data (narrator, self_schema, schema_store). Keep each sub-unit's 'genome' (data, frozen evals, prototypes, lineage), and route with a separate frozen embedding model so router keys survive the swap. Retrain the generalist first, then other adapters by usage. Run a continuity eval, and swap only with the user's approval.

### 15. Specialization becomes unreadable or runs away: emergent routing does not produce labelled units, and growth can keep multiplying sub-units.

- **mitigation:** Allow only explicit, labelled splits: branch from the parent, run in shadow mode, require a win over the parent, keep an off switch. Each month, archive (never delete) idle units, merge near-duplicates by retraining on their pooled data, and retire specialists that the generalist now matches.

### 16. VRAM is eaten by stray CUDA contexts, or lm_head LoRA quietly removes logprobs the system depends on.

- **mitigation:** Keep torch and CUDA out of the unit image, so all GPU work goes through the brainstem. Never train lm_head or embedding LoRA: in vLLM it disables prompt_logprobs for the whole deployment, and confidence scoring needs them.


## unresolved

- MAP-style prefrontal splits (evaluator, task_decomposer) are untested with small local models and with 'thinking' models. MAP's Llama3-70B result, its LLM calls per decision and its cost were not verified. Decide by A/B test.
- An attention schema has evidence only from toy agents (one PNAS paper plus preprints); nothing at LLM-agent scale. 2025-26 literature was not re-checked.
- The numbers behind the specialist design could not be verified: Arrow/MBC (+1.8/+2.5 for per-task experts vs +0.3/0 for clustered ones), LoRAuter (101.2% of oracle; 1,500+ adapters), Latent-LoRA, Lotfi et al. (TMLR 2026), Self-MoE (+6.5), SEMA's novelty-triggered growth (vision only), and the details of Merge-to-Learn and of routing-based continual learning.
- It is unknown whether prototype or embedding routers calibrated on NLP benchmarks work on Gestalt's internal messages, and which tau/delta thresholds to use.
- CPU-only infant: can a shared LoRA be trained overnight on CPU, and do adapters beat prompt + retrieval + skills at 1-3B on Gestalt's own traffic? No source; this needs a timing test and an A/B harness.
- Per-process CUDA context size ('hundreds of MB') was not verified. It is the reason for keeping CUDA out of unit processes.
- Overhead on the real host was not measured: unique memory per containerd 2.x shim (estimated 3-6 MB), the untested annotation for sharing one shim across containers, the cost of Docker's exec healthcheck probes, and nats-py's memory per connection and latency per hop.
- Infant PC specs are unknown: RAM, core count and OS. On Windows or macOS, Docker Desktop caps its VM's memory.
- Still undefined: thalamic cycle rate, per-unit message rates and latency budget. Also which flows (for example hippocampal encoding) need at-least-once delivery instead of core NATS.
- Statistics and thresholds for splits and merges are open: the 200-train / 50-eval heuristic, bimodality tests, and per-region caps.
- Teaching signal: a vector of TD reward-prediction errors vs ANCCR causal contingency. To be tested offline on logged events.
- There is no metric yet for personality continuity across base upgrades. Trans-LoRA, Cross-LoRA and Text-to-LoRA transfer are only lightly validated.
- Adapters trained with QLoRA (NF4) but served on AWQ/GPTQ bases may behave differently. How well LoRA works with speculative decoding on the pinned vLLM version is also untested.
- No verified LLM-memory system implements a DG-like separating write or a CA1-like comparator, so their benefit is unknown until lesion-tested.
- Brain bases not verified in this run (none is load-bearing): DMN subsystems, the mPFC self/other split, ripples driving the DMN, motor sub-areas (the pre-SMA/rIFC brake is contested), Thousand Brains voting gains, the eLife non-replication of Frank 2004, and Fang 2025 (only 5 patients).
- Open choice: specialists kept local to a region, or shared across regions (for example one math specialist used by prefrontal and cerebellum).
- Researcher-sourced but not re-verified: the NATS lesion tools (no-responders, per-user subject permissions with config reload), JetStream KV defaults and behaviour, and the Proxmox and systemd guidance.
- Verification gaps: arxiv.org, aclanthology.org, openreview.net, huggingface.co, nature.com, PMC and docs.vllm.ai were blocked, and the web-search budgets ran out. Allow those hosts and re-check the paper-level numbers before relying on them.


## Fact-check statistics

### 1. Internal subdivisions of brain regions, their computational roles, and which are worth building as software sub-units

- **confirmed:** 4
- **corrected:** 8
- **refuted:** 0
- **unverifiable:** 0

**changes:**

- CORRECTED: As a modelling decomposition this is broadly right, with seven corrections. (a) EC is the cortical interface, not just 'input': MEC carries spatial and path-integration signals, LEC carries item, context and elapsed-time signals. That supports a time/context-stamp sub-unit. (b) DG separation is best shown in rodents. Human high-resolution fMRI can only resolve a combined DG/CA3 region, and CA3 itself separates when inputs change a lot. (c) CA3 recurrent completion is textbook. (d) CA1 as a match/mismatch comparator is supported but not settled. (e) Output leaves through both the subiculum and direct CA1-to-deep-EC projections. The subiculum -> NAc -> VP -> VTA loop is one novelty route. The locus coeruleus is a second dopamine source that makes memories last. (f) 'TSP learns episodes, monosynaptic EC-CA1 learns statistics' is an influential model (Schapiro 2017; Sucevic & Schapiro 2023) with only indirect empirical support. (g) LLM-memory systems cover only part of this. HippoRAG/HippoRAG 2 do indexing plus Personalized PageRank spreading, which acts like completion. EM-LLM does surprise-based event segmentation plus retrieval by temporal contiguity. No verified system builds an explicit DG-like orthogonalizing write or a CA1-like comparator. Mem0, a leading memory library, dropped write-time UPDATE/DELETE in April 2026: it now only adds memories and merges at retrieval time. HippoRAG v1 is superseded by HippoRAG 2 (ICML 2025).
- CORRECTED: Basal-ganglia sub-units are among the best-developed computational models. Cerebellar adaptive-filter models are about as mature, so 'most mature of any region' is a judgment call. Well supported:
  - opponent D1/D2 learning from dopamine bursts and dips (Frank 2004; OpAL*, Jaskir & Frank 2023);
  - GPi/SNr selection by disinhibition (Gurney et al. 2001; in Nengo, now v4.1.0, May 2025);
  - BG gating of PFC working memory (PBWM);
  - uncertainty-based arbitration between model-based and model-free control (Daw et al. 2005).
  
  Five updates:
  1. D1 and D2 neurons are both active when an action starts. Treat Go/NoGo as opponent value learning plus suppression of competing actions, not as start vs stop.
  2. Fast stopping also uses the hyperdirect STN path and arkypallidal GPe 'stop' cells.
  3. STN evidence now includes direct human STN recordings that track conflict and model-estimated decision thresholds, plus DBS perturbation. That is stronger than 'indirect', but still not circuit-level causal proof.
  4. Dopamine is not one scalar RPE. Distributional and multi-timescale RPE codes, ANCCR and dopamine-sets-learning-rate accounts compete. A small vector-valued critic is a safer default.
  5. Habits may be value-free repetition rather than cached values, and arbitration models differ (e.g., reliability-based arbitration).
- CORRECTED: A useful functional decomposition, with corrections:
  - First-order relays carry driver input: LGN and MGN, plus VA/VL for basal-ganglia and cerebellar output.
  - TRN is an inhibitory gain gate, but in mice the PFC biases it mainly indirectly, through a striatum -> GPe -> TRN (basal-ganglia) route (Nakajima, Schmitt & Halassa 2019). The gate's per-channel gain should therefore be set by the attention and basal-ganglia sub-units, not by the PFC directly.
  - Halassa et al. 2014 is about state-dependent TRN subnetworks (sensory vs limbic; sleep spindles vs arousal), not about PFC control.
  - The pulvinar has causal evidence, not only correlational. Inactivation reduces V4 responses, attention effects and cortical synchrony (Zhou, Schafer & Desimone 2016), and pulvinar gates V1 (Purushothaman et al. 2012).
  - MD amplifies task-relevant PFC connectivity (Schmitt et al. 2017) and suppresses irrelevant context so the system can switch (Rikhye et al. 2018).
  - Central-lateral/intralaminar and medial nuclei regulate arousal and conscious access: Redinbaugh et al. 2020 in macaques, and Fang et al. 2025 in a small human sample (Science vol 388, issue 6742; '6742' is the issue number).
  - 'Workspace in frontoparietal cortex' is Dehaene's Global Neuronal Workspace specifically. Its key 'ignition' predictions partly failed in the 2025 Cogitate adversarial test. Ignition and broadcast in Gestalt are therefore an engineering choice, not a validated brain mechanism.
- CORRECTED: MAP (Webb, Mondal & Momennejad; arXiv 2310.00194, journal version in Nature Communications 2025) splits planning into PFC-inspired LLM roles and improved results on narrow planning tasks whose answers can be checked: Tower of Hanoi, CogEval graph traversal, PlanBench Mystery Blocksworld and StrategyQA. The evidence is mainly with GPT-4. MAP makes many LLM calls per plan step and predates reasoning models. It has not been shown with small local models or open-ended agent tasks. 'Already work as LLM modules' should read 'have helped on narrow planning benchmarks with large models'.
  
  Monitor and Evaluator roles are only trustworthy when grounded in external checks. LLMs judging their own reasoning without feedback are unreliable.
  
  The neuroscience sub-units are well cited:
  - dACC allocates control by expected value of control (EVC = expected payoff minus control cost).
  - Frontopolar cortex tracks competing goals for switching (Mansouri 2017).
  - Right frontopolar cortex has a causal role in directed but not random exploration (Zajkowski 2017).
  - The frontal hierarchy is not one rostro-caudal gradient; its apex is mid-lateral PFC (Badre & Nee 2018).
  - PFC neurons show mixed selectivity, so these are functional roles, not anatomically separable populations.
- CORRECTED: Parallel circuits, yes, with four refinements:
  1. BLA valence coding is real at both the projection level (BLA->NAc positive vs BLA->CeM negative; Namburi 2015) and the genetic level (Rspo2+ negative vs Ppp1r1b+ positive neurons; Kim et al. 2016).
  2. CeA is not just an output relay. CeL contains gating microcircuits (PKC-delta+/SOM+), and CeA also drives appetitive behaviour. Treat it as a valence-aware integrator/output stage, not only 'fear arousal'.
  3. Extinction is new, context-dependent learning (Bouton 2004), but it is spread across several circuits, not one ITC gate:
     - infralimbic -> ITC/BLA;
     - BLA 'extinction neurons' gated by hippocampal context (Herry 2008);
     - extinction memories stored in BLA reward (Ppp1r1b+) neurons (Zhang, Kim & Tonegawa 2020);
     - ITC clusters that mutually inhibit, with dorsal clusters pushing toward fear and ventral clusters toward extinction (Hagihara et al. 2021).
     A good software analog is two competing value traces (fear and safety) with a context-gated arbiter, keeping the original trace intact. That gives renewal and an audit trail for free.
  4. BLA noradrenergic modulation of consolidation of arousing events (McGaugh 2004) is confirmed.
- CORRECTED: Craig's posterior -> mid -> anterior re-representation and Barrett & Simmons' EPIC model (agranular AI/ACC send predictions; granular mid/posterior insula return prediction errors) are influential models, not settled anatomy. The insula also splits dorsal vs ventral in the anterior part:
  - dorsal anterior insula, with dACC: task control, salience and network switching (cingulo-opercular network);
  - ventral anterior insula: affect and feeling.
  
  The switching role rests partly on fMRI Granger causality, which is sensitive to regional haemodynamic lag. A DCM study replicated it. The same AI/dACC network has been reframed as an 'action-mode network'.
  
  The salience network's homeostatic role supports a hardware-interoception analogy. But 'maps directly' is an engineering analogy: a forecaster of host telemetry plus prediction error, with a separate mode-switch sub-unit.
- CORRECTED: The sub-areas and streams are real. But a single pretrained network shows only partial stage-to-region correspondence; it does not reproduce the hierarchy:
  - Audio: 'many but not all' models match auditory cortex, and training data and tasks matter (Tuckute 2023).
  - Feedforward image models miss the recurrent processing needed for hard images (Kar et al. 2019).
  - They lack dorsal-stream/MT motion properties unless trained on video or motion.
  - How well a model predicts high-level ventral cortex depends more on training data than on architecture or objective (Conwell 2024). That makes brain-likeness a weak reason to pick one architecture over another.
  
  The design conclusion still holds on engineering grounds: one pretrained encoder per sense plus stream-level adapters is enough. It needs an explicit temporal/motion path and a cheap change-detection path, which is trivial in software (frame or level differencing).
- CORRECTED: The developmental and modelling evidence for specialization emerging from experience plus constraints holds (Johnson 2011; Dobs 2022; Achterberg 2023; Goyal 2021/2022).
  
  The MoE evidence is mixed, not 'mostly syntactic'. Mixtral, probably upcycled from a dense model, showed little topic specialization. MoEs trained from scratch with many small experts (OLMoE, DeepSeekMoE) show clearer domain specialization. Upcycling from a dense model, the analog the researcher proposes, tends to give less specialized experts.
  
  For interpretable, labelled sub-units that can be grown, the better precedents are:
  - branch from a shared anchor, train on domain data, then merge (Branch-Train-MiX 2024; FlexOlmo 2025, whose experts can be deactivated at any time);
  - a routed library of LoRA adapters (Ostapenko et al. 2024).
  
  Relying on a learned router to discover meaningful domains is the weaker option. So explicit labelled splits are advisable, but for interpretability and control, not because emergent specialization is impossible.


**missed:**

- VERIFICATION LIMITS. arxiv.org and docs.vllm.ai were not reachable from this session; they must be allowed in the session's network settings to re-check claims there. The shared web-search budget for this turn was already used up at the first query, so no web search was possible. Software claims were checked against primary GitHub sources. All neuroscience corrections below are from memory (source_quality=memory). Send a follow-up message to resume searching, or raise CLAUDE_CODE_MAX_WEB_SEARCHES_PER_SESSION.
- [load_bearing=true; memory] Missing neuromodulator 'bus'. Classic theory maps dopamine to reward-prediction error, norepinephrine/LC to gain, unexpected uncertainty and network reset, acetylcholine to expected uncertainty and encode-vs-retrieve mode, and serotonin to patience/discounting. Sources: Doya 2002 Neural Netw 15:495; Yu & Dayan 2005 Neuron 46:681; Aston-Jones & Cohen 2005 Annu Rev Neurosci 28:403; Hasselmo 2006 Curr Opin Neurobiol 16:710. Design change: a few global scalar signals on NATS (learning rate, exploration temperature, encode/retrieve mode, gain/reset). Amygdala, insula and basal ganglia set them, and every region's sub-units read them. This is cheaper and more principled than adding agents.
- [load_bearing=true; memory] Drives belong to a hypothalamus-like homeostatic unit, not the basal ganglia. Homeostatic reinforcement learning (Keramati & Gutkin 2014 eLife 3:e04811) defines reward as reduction of the distance between internal variables and their setpoints. That maps directly onto host-hardware variables (temperature, free RAM/VRAM, disk, error rates). It gives the basal ganglia a reward signal that needs no LLM.
- [load_bearing=true; memory] Sleep and replay sub-units are what the nightly LoRA pipeline needs:
  - interleaving old and new experiences to avoid catastrophic interference (McClelland, McNaughton & O'Reilly 1995 Psychol Rev 102:419; Kumaran, Hassabis & McClelland 2016 TiCS 20:512);
  - prioritized replay by expected utility, novelty or RPE (Mattar & Daw 2018 Nat Neurosci 21:1609);
  - generative replay (van de Ven, Siegelmann & Tolias 2020 Nat Commun 11:4069; Spens & Burgess 2024 Nat Hum Behav);
  - coupling of TRN spindles with hippocampal ripples during consolidation (Latchoumane et al. 2017 Neuron 95:424).
  Concrete sub-units: a replay selector, an interleaver and a schema distiller, gated by a thalamic 'sleep mode'.
- [load_bearing=true; primary, GitHub README] Mem0, a leading open-source LLM-memory library, switched in April 2026 to 'Single-pass ADD-only extraction -- one LLM call, no UPDATE/DELETE' ('Memories accumulate; nothing is overwritten'). It now fuses semantic, BM25 and entity retrieval with temporal reasoning. Its scores are vendor-reported. Design implication: keep the hippocampal write path cheap and separating (append distinct episodes with unique keys and time/context stamps). Do completion and merging at retrieval time and in nightly consolidation, not with an LLM merge at every write.
- [load_bearing=true; memory] LLM self-verification is unreliable without external feedback (Huang et al. ICLR 2024, arXiv 2310.01798; Stechly, Valmeekam & Kambhampati 2024, arXiv 2402.08115). Comparator and monitor sub-units (CA1 mismatch, ACC monitor, OFC evaluator, metacognition) should be grounded in external signals: test or environment outcomes, sensor readings, cerebellar prediction errors. The same small LLM should not judge itself, especially at the infant stage.
- [load_bearing=true; memory] The reasoning-model era (o1-style models from late 2024, DeepSeek-R1 in Jan 2025, hybrid-thinking open models in 2025) moves decomposition, planning and self-monitoring inside one model's chain of thought. MAP's evidence predates this. Whether external PFC sub-unit calls add value on top of a local thinking model is untested, so A/B-test before splitting PFC into several LLM calls.
- [load_bearing=true; memory] The Cogitate adversarial collaboration (Nature 2025) found that key Global Neuronal Workspace predictions partly failed: no ignition at stimulus offset, and limited prefrontal coding of some conscious content. IIT's predictions also partly failed. The thalamus 'workspace with ignition' should be justified as engineering, not as validated neuroscience.
- [load_bearing=true; memory] The thalamic gate's controller is the basal ganglia. The PFC sets TRN sensory filtering via a basal-ganglia-to-thalamus pathway (Nakajima, Schmitt & Halassa 2019 Neuron 103:445). Wire the basal-ganglia gating output, informed by the attention schema, to the thalamus's per-channel gain, instead of letting the LLM set gains directly.
- [load_bearing=true; primary + memory] Growth precedent for labelled expert sub-units. FlexOlmo (GitHub README): experts are 'branched from the public-mix expert and trained on 50B tokens of their respective data' and can be deactivated 'at any time'. Branch-Train-MiX (arXiv 2403.07816) is similar. This matches 'born small, grow' plus safety gates (switch an expert off if a gate fails) better than sparse upcycling. From memory, OLMoE (arXiv 2409.02060) suggests upcycling yields less specialized experts.
- [load_bearing=false; primary + memory] For the user's 'columns' idea, the Thousand Brains Project's Monty is a working software precedent. Per its GitHub README and docs it is MIT-licensed and 'an early beta version that is under active development'. Its 'sensors, learning modules, and actuators' are 'tied together by a common messaging protocol, which we call the cortical messaging protocol (CMP)'. Module internals can vary if they meet the interface. This parallels typed NATS messages between many repeated column-like sub-units. Caveats: it is sensorimotor object learning, not language. The cortical column as a universal functional unit is contested (Horton & Adams 2005 Phil Trans R Soc B 360:837, 'a structure without a function'; memory).
- [load_bearing=false; memory] Developmental ordering inside the hippocampus suits 'born small'. Infants show hippocampal statistical learning early (Ellis et al. 2021 Curr Biol 31:3358), while DG/trisynaptic maturation is protracted (Lavenex & Banta Lavenex 2013 Behav Brain Res 254:8). Option: start with an episode log plus a statistics/schema learner, and add stronger separation and completion machinery at later stages.
- [load_bearing=false; memory] The hippocampal long axis is multi-scale. The dorsal end is fine-grained and spatial/cognitive. The ventral end is coarse-grained, emotional/motivational and linked to amygdala, hypothalamus and NAc (Strange et al. 2014 Nat Rev Neurosci 15:655; Kjelstrup et al. 2008 Science 321:140). This suggests detail and gist indices, with emotional tagging on the coarse index, rather than one granularity.
- [load_bearing=false; memory] There are two dopaminergic novelty routes into hippocampal memory, VTA and locus coeruleus, possibly for different kinds of novelty (Duszkiewicz et al. 2019 TINS 42:102; Takeuchi et al. 2016 Nature 537:357). Gestalt could emit separate novelty flags (unfamiliar-context vs unexpected-outcome) that decide what to consolidate tonight.
- [load_bearing=false; memory] Cross-region loops matter more than finer subdivisions. The cerebellum projects to VTA (Carta et al. 2019 Science 363:eaav0581), and cerebellum and basal ganglia form an integrated network through thalamus and pons (Bostan & Strick 2018 Nat Rev Neurosci 19:338). Route cerebellar prediction errors to the basal ganglia, dopamine and the novelty system, not only to motor.
- [load_bearing=false; memory] Each adaptive module benefits from two timescales: a fast learner plus a slow learner, which explains savings and spontaneous recovery (Smith, Ghazizadeh & Shadmehr 2006 PLoS Biol 4:e179). This maps naturally onto fast online state plus slow nightly LoRA consolidation per sub-unit.
- [load_bearing=false; memory] PFC neurons show mixed selectivity (Rigotti et al. 2013 Nature 497:585), and anterior insula splits dorsal (task control) vs ventral (affect) (Deen et al. 2011 Cereb Cortex 21:1498). Sub-unit boundaries should be justified by a measured benefit or a distinct signal, not by anatomy alone.
- [staleness; primary] Stale sources to update:
  - Nengo docs cited are v3.0.0 (Nov 2019); current is v4.1.0 (May 29 2025).
  - The vLLM docs link is v0.26.0; the latest release is v0.34.0 (16 Nov). Newer features include load_inplace and LoRAResolver plugins.
  - HippoRAG v1 is superseded by HippoRAG 2 (ICML 2025); its README also advertises an MCP server.
  - llama.cpp server gained a router mode for loading and unloading whole models on demand.
  - Mem0 changed its write algorithm in April 2026.


### 2. Growing a modular brain: libraries of LoRA specialists, routing, adding and pruning specialists over time (2023-2026)

- **confirmed:** 4
- **corrected:** 8
- **refuted:** 0
- **unverifiable:** 0

**changes:**

- CORRECTED: Routing over a LoRA library does help small models on held-out academic benchmarks, but how much depends on the baseline. Against uniform merging or one good multi-task adapter, the extra gain is small (about 0-3 points). Against the raw base model it can be large (+8 to +15 points on ARC and WinoGrande in PEFT's Phi-3-mini Arrow demo). It can also be negative on some tasks (BoolQ -1.2, HellaSwag -1.7 in the same demo) until the library is cleaned with GenKnowSub. How the library is built (granularity, clustering, removing shared general knowledge) matters at least as much as the router. The exact Arrow/MBC, LoraHub, PHATGOOSE and Self-MoE numbers could not be re-checked from the papers.
- CORRECTED: Routers that are training-free or trained per expert do let you add or remove experts without retraining a joint gate, unlike X-LoRA and MoLE. Examples are Arrow SVD prototypes, task-catalog or embedding retrieval, and PHATGOOSE's independently trained per-expert gates. But 'routing beats merging' does not hold in general. With coarse, well-clustered experts, uniform merging gets almost all of the benefit; the researcher's own MBC evidence shows Arrow adding +0.3 or 0 points. Learned merges such as LoRA Soups CAT can win for multi-skill inputs. The 'oracle-level / 101.2%' and the 2026 TMLR and EMNLP results come from single, unreplicated papers I could not open.
- CORRECTED: vLLM, and SGLang as well, apply exactly one adapter per request, so on that path the unit of routing is the request. 'Too slow for live serving' is overstated. X-LoRA costs about two forward passes per step, and mistral.rs serves X-LoRA mixing and per-request LoRA selection natively. llama.cpp blends several preloaded adapters per request with fixed scales. LoRAX merges adapters per request (linear, TIES, DARE) but looks unmaintained. Practical rule: make one routing decision per request. On vLLM that decision is a single adapter or a pre-merged one; on llama.cpp it can be a weighted blend. Keep token-level mixtures for offline experiments, or for mistral.rs if about 2x compute is acceptable.
- CORRECTED: Expansion (a new adapter per skill, then routing or merging) preserves old skills better than re-fine-tuning one adapter without replay, at far less cost than retraining. The claim leaves out replay, which this project already plans. In continual full-parameter pretraining, LR re-warming and re-decaying plus 5-25% replay matched retraining from scratch: at 405M for both weak and strong shifts, and at 10B only for the weak English-to-English shift. That was never shown for nightly LoRA updates. So 'one adapter plus replay' is a baseline to measure against, not something to rule out. LoRA learns less and forgets less than full fine-tuning. Its intruder dimensions build up over sequential tasks, and PEFT now ships a mitigation (reduce_intruder_dimension) that trades some task skill for less forgetting.
- CORRECTED: Yes, adapters are tied to the exact base weights. They are also tied to each runtime's format: vLLM loads PEFT directories, while llama.cpp needs a GGUF adapter made with convert_lora_to_gguf.py against the base config. So data, eval sets and lineage metadata are the durable assets. But Text-to-LoRA's advantage is overstated. In the authors' own re-run (repo README), T2L beats a 479-task multi-task LoRA by only about 0.3 points on Mistral-7B-Instruct (67.05 vs 66.7; base 55.96) and about 0.5 on Llama-3.1-8B (77.2 vs 76.7; base 73.0). That is not the roughly 2-point margin reported via The Batch (73.9 vs 71.9). The README also warns that SFT-trained T2L 'still generates reasonable LoRAs' from random descriptions. T2L checkpoints are per base model (Mistral-7B, Llama-8B, Gemma-2-2B). Trans-LoRA specifics were not re-checked.
- CORRECTED: Config facts are confirmed on main and on v0.34.0 (2026-11-16): max_lora_rank defaults to 16, chosen from {1, 8, 16, 32, 64, 128, 256, 320, 512}; max_loras defaults to 1 per batch; max_cpu_loras defaults to max_loras and must be at least that; lora_dtype is auto (the base dtype). Runtime /v1/load_lora_adapter and /v1/unload_lora_adapter need VLLM_ALLOW_RUNTIME_LORA_UPDATING, with a security warning. Resolver plugins exist for the local filesystem and HF Hub. load_inplace and base_model_name lineage exist. Corrections: (1) LoRA now runs with speculative decoding. The compatibility table still marks LoRA x SD incompatible, but the code rejects LoRA only with SD 'adaptive verification', and drafters run without the adapter. (2) The official example serves QLoRA (bitsandbytes via the out-of-tree vllm-bnb-plugin), AWQ and GPTQ bases with max_loras=4. (3) Embedding and lm_head LoRA are now off by default for all bases (opt in with --enable-lora-embedding-modules), and enabling lm_head LoRA disables prompt_logprobs deployment-wide. (4) Prefix-cache keys use (adapter name, path), so reloading in place from the same path reuses stale KV.
- CORRECTED: The llama.cpp facts are confirmed: --lora, --lora-scaled, --lora-init-without-apply, GET/POST /lora-adapters, per-request 'lora' [{id, scale}] with unlisted adapters at 0, the no-batching warning, no endpoint to load adapter files, and router mode that loads and unloads whole models. Additions and corrections: (a) llama.cpp supports Activated LoRA (aLoRA). The server keeps the slot's KV cache when switching from base to an aLoRA, allows only one aLoRA per request, and clears the cache on any change involving a standard LoRA. (b) You can effectively hot-add adapters by unloading and reloading a router-mode instance whose preset (INI keys map to CLI args) lists new --lora files. This reloads the model, which is cheap for a small GGUF. (c) SGLang is not 'less suitable'. It released 1.0.0 on 2026-12-01 and has runtime /load_lora_adapter and /unload_lora_adapter, pinned adapters, a CPU adapter cache with LRU or FIFO eviction, max_loras_per_batch=8 by default, the csgmv backend, and a radix cache isolated per LoRA. On GPU it is about as suitable as vLLM. (d) LoRAX looks stale: its last PyPI client release was 2024-09-18. TGI is in maintenance mode.
- CORRECTED: Mostly right for standard LoRA. Samples from one adapter share the prompt's prefix-cache blocks (vLLM n>1; llama.cpp n_cmpl). Different adapters do not share prefix KV in vLLM, because the cache key includes the LoRA name and path and only full blocks are cached. Decode for different adapters still co-batches cheaply (Punica SGMV) as long as max_loras >= k, so the per-adapter cost is mostly re-prefill plus slot memory. Corrections: (1) LoRA with speculative decoding now works in vLLM, except adaptive verification (see claim 8). (2) aLoRA is supported in mainline PEFT and in the llama.cpp server with KV reuse. vLLM mainline explicitly rejects aLoRA adapters. So on the CPU/llama.cpp stage, sub-units trained as aLoRAs CAN reuse the base model's prefill of the shared workspace context. (3) SGLang's 'up to 6.4x' throughput is for the whole system across workloads, not RadixAttention alone.


**missed:**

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


### 3. Running 50-100 small cooperating services on one homelab VM: containers vs processes vs in-process actors (Gestalt sub-units)

- **confirmed:** 4
- **corrected:** 3
- **refuted:** 0
- **unverifiable:** 0

**changes:**

- CORRECTED: I re-measured this, outside Docker. An idle asyncio process has about 10 MB of anonymous (private) memory plus about 9-10 MB of file-backed memory, so 19-20 MB RSS. Typical libraries raise the private part to: about 12 MB with pydantic imported only; about 17 MB once a pydantic model is defined; about 16.5 MB with numpy; about 18-24 MB with both. The 40-70 MB for heavy libraries is RSS, not private memory. Importing onnxruntime costs about 24 MB private (48 MB RSS) and pandas about 43 MB private (68 MB RSS). Loading actual models adds much more. The file-backed part is not a fixed 9 MB: it grows to 16-26 MB with numpy, onnxruntime or pandas. It is shared only between processes that map the very same files. For containers that means the same image layer, such as a common base image that already contains the shared libraries. Identical content installed in separately built layers is not shared. nats-py 2.17.0 is a 97.8 kB pure-Python wheel with no required dependencies. The standard-library modules it imports add about 1.3 MB private on top of asyncio (measured). Its own code is an unmeasured estimate of 1-3 MB, so a slim NATS unit is roughly 12-14 MB private. All figures are idle; long-running services grow.
- CORRECTED: One containerd-shim-runc-v2 process per Docker container is correct. The 11.02 MB figure, however, is summed RSS from a 2022-era benchmark (containerd 1.6.8, runc 1.1.4, a busybox container in a CRI pod). Much of it is the shim's shared program code; the current containerd v2.4.2 shim binary alone is 8.5 MB. The unique cost per container is therefore probably about 3-6 MB, an estimate: I found no containerd 2.x measurement. Totals for 100 one-unit containers depend mainly on what each unit imports:
  - about 1.6-2.2 GB for slim asyncio + nats-py units;
  - about 2.2-3 GB for units with pydantic models and/or numpy;
  - over 4 GB only with heavier imports.
  These are PSS-style estimates, not measured under Docker. Packing into about 20 region containers with the same libraries costs about 0.5-0.8 GB, plus about 10-40 kB per extra in-process sub-unit. The gap between the designs (about 1-2.5 GB) is affordable on the 64 GB target but significant on a small current PC. Heavy ML imports and model weights outweigh it either way.
- CORRECTED: Mostly correct, with four corrections.
  (a) The memory saving from fork plus gc.freeze is real; I reproduced it. It only applies when a Python parent forks the workers itself: a custom supervisor, a gunicorn-style preload, or multiprocessing fork or forkserver with preload. s6-overlay and supervisord fork and then exec a fresh program, so their children get only file-backed sharing and still cost about 10-24 MB private each.
  (b) Preloading numpy starts OpenBLAS threads, so the parent forks while multithreaded. POSIX calls this unsafe, and Python 3.12 emits a DeprecationWarning. Set OPENBLAS_NUM_THREADS=1 (and OMP_NUM_THREADS=1) before preloading. Open NATS connections and event loops only after the fork.
  (c) Docker leaves memory.oom.group at 0. The kernel's OOM killer picks the process with the highest badness (roughly RSS plus swap), so the largest process dies, not necessarily the one that is leaking.
  (d) Per-process caps are only partly unavailable. Nested cgroups are out, because Docker mounts /sys/fs/cgroup read-only in normal containers and has no flag for memory.oom.group or memory.high (Podman has --cgroup-conf). But inside the container you can still use setrlimit(RLIMIT_DATA), which counts mmap since Linux 4.7 and acts as a crude per-process cap. You can also raise workers' oom_score_adj, which needs no privilege, so the supervisor is killed last.


**missed:**

- [load_bearing=true; source_quality=primary] Tool versions have moved on.
  - Docker Engine is 29.x (29.10.1, 2026-11-24). Since 29.0 the containerd image store is the default on fresh installs, and cgroup v1 is deprecated, so plan for cgroup v2 semantics.
  - The Compose CLI is v5 (module github.com/docker/compose/v5, v5.8.1, 2026-11-27); the v2 line ended at v2.40.3 (2025-10-30).
  - containerd 2.x (v2.4.2 in this sandbox) runs the shims.
  Sources: https://raw.githubusercontent.com/docker/docs/main/content/manuals/engine/release-notes/29.md ; https://proxy.golang.org/github.com/docker/compose/v5/@latest
- [load_bearing=true; source_quality=primary] Swarm mode is the exception for unhealthy containers. moby's Swarm executor shuts down a container whose health status becomes unhealthy and fails the task, so the orchestrator replaces it; plain Docker and Compose never do this. Options for 'restart on unhealthy':
  - give each unit an internal watchdog that exits non-zero, so the restart policy fires;
  - run a small watcher on health_status events;
  - run single-node Swarm.
  Source: https://raw.githubusercontent.com/moby/moby/master/daemon/cluster/executor/container/controller.go
- [load_bearing=true; source_quality=primary] A plain `docker stop` is not a lasting lesion. `docker compose up` '(re)creates, starts' services, so a container stopped by hand comes back on the next up. Durable lesions belong in configuration (profiles, scale/replicas 0) or in a lesion flag that the unit itself honours.
  Source: https://raw.githubusercontent.com/docker/compose/main/docs/reference/compose_up.md
- [load_bearing=false; source_quality=primary + inference] Healthchecks are exec probes: each one starts a new process inside the container. Defaults are interval 30 s, timeout 30 s, retries 3, start_interval 5 s, and the last 5 results are kept. With about 100 containers, a `python -c` probe means roughly 3 interpreter launches per second (about 20 MB and tens of ms of CPU each; this cost is my inference). Prefer a cheap probe, such as `test` on a heartbeat file's age, or rely on the in-process watchdog.
  Sources: https://raw.githubusercontent.com/moby/moby/master/daemon/health.go ; https://raw.githubusercontent.com/moby/buildkit/master/frontend/dockerfile/docs/reference.md
- [load_bearing=true; source_quality=own measurement + primary] numpy's OpenBLAS starts about one thread per CPU in every process at import: 4 threads on 4 vCPUs, and 1 with OPENBLAS_NUM_THREADS=1 (measured). With many unit processes on a 16-32-thread host this:
  - produces thousands of threads and CPU oversubscription;
  - uses up pids limits, which count threads (docker stats PIDS column, pids_limit, deploy.resources.limits.pids);
  - turns fork-after-preload into an unsafe fork of a multithreaded process.
  Set OPENBLAS_NUM_THREADS=1, OMP_NUM_THREADS=1 and onnxruntime's intra/inter-op thread counts per unit.
  Sources: https://raw.githubusercontent.com/docker/cli/master/docs/reference/commandline/container_stats.md ; https://raw.githubusercontent.com/python/cpython/3.12/Doc/library/os.rst
- [load_bearing=true; source_quality=primary] nats-py handles each subscription's messages one after another, and every micro endpoint is a subscription. One slow handler, for example one waiting seconds for an LLM answer from the brainstem, therefore holds up all later requests to that endpoint instance, and the backlog can end in SlowConsumerError. Long work must be spawned as tasks behind a semaphore, or the unit needs several service instances.
  Sources: https://raw.githubusercontent.com/nats-io/nats.py/main/nats/src/nats/aio/subscription.py ; https://raw.githubusercontent.com/nats-io/nats.py/main/nats/src/nats/micro/service.py
- [load_bearing=true; source_quality=primary] nats-py connection lifecycle in 2.17.0:
  - The first connect retries by default: about 61 attempts, 2 s apart, calling error_cb each time, then NoServersError. Units therefore tolerate NATS starting a little later, but crash after about 2 minutes.
  - Once reconnect attempts are exhausted the client is closed for good and never recovers. Use max_reconnect_attempts=-1, or exit the process from closed_cb so Docker restarts it.
  - While disconnected, publishes are buffered up to pending_size (2 MB), after which OutboundBufferLimitError is raised. Core NATS messages sent during an outage are otherwise lost.
  - Quirk: in nats-py's server selection, 0 does NOT mean 'no retries'. A server is only discarded when the limit is greater than 0.
  Source: https://raw.githubusercontent.com/nats-io/nats.py/main/nats/src/nats/aio/client.py
- [load_bearing=false; source_quality=primary] NATS operations:
  - The monitoring endpoints (/connz, /varz, /subsz) are off unless http_port is set, have no authentication, and bind to 0.0.0.0 by default. Bind them to localhost.
  - By default the server briefly stalls a fast publisher (2-5 ms per message, at most 10 ms per read loop) once a subscriber's outbound buffer passes 75% of max_pending; the no_fast_producer_stall option turns this off. A single stuck region could add small delays to the thalamus broadcast.
  Sources: https://raw.githubusercontent.com/nats-io/nats.docs/master/running-a-nats-service/nats_admin/monitoring/README.md ; https://raw.githubusercontent.com/nats-io/nats-server/main/server/client.go ; https://raw.githubusercontent.com/nats-io/nats.docs/master/running-a-nats-service/configuration/README.md
- [load_bearing=true; source_quality=primary + own measurement] Choosing s6-overlay or supervisord gives up the memory saving. Both fork and then exec a fresh interpreter, so each sub-unit process still costs about 10-24 MB private. Only a Python parent that preloads and then forks gets PSS of about 5 MB per child (reproduced). That parent must be single-threaded when it forks, and children must create their event loop and NATS connection after the fork. Python 3.14+ changes the multiprocessing default to forkserver, so set the start method explicitly.
  Sources: https://raw.githubusercontent.com/Supervisor/supervisor/main/supervisor/process.py ; https://raw.githubusercontent.com/python/cpython/3.14/Doc/whatsnew/3.14.rst
- [load_bearing=false; source_quality=primary] Memory isolation inside one Docker container:
  - /sys/fs/cgroup is mounted read-only, so you cannot create nested per-process cgroups.
  - Docker has no knob for memory.high (throttle instead of OOM) or memory.oom.group; Podman does, via --cgroup-conf (Podman v6.2.1 / v5.8.11, 2026-11-24).
  - In-container tools that do work: setrlimit(RLIMIT_DATA), and raising workers' oom_score_adj so the supervisor survives.
  Sources: https://raw.githubusercontent.com/moby/moby/master/daemon/pkg/oci/defaults.go ; https://raw.githubusercontent.com/containers/podman/main/docs/source/markdown/options/cgroup-conf.md ; https://raw.githubusercontent.com/torvalds/linux/master/Documentation/admin-guide/cgroup-v2.rst
- [load_bearing=false; source_quality=primary + inference] Page-cache sharing works per file and layer. Build every region image FROM one base image that already contains Python and the shared libraries (numpy, pydantic, nats-py). Per-image `pip install` layers do not share pages. cgroup v2 also charges a shared page to whichever cgroup touched it first, so per-container memory figures from docker stats are skewed, and file-backed pages are not split between containers.
  Sources: https://raw.githubusercontent.com/docker/docs/main/content/manuals/engine/storage/drivers/overlayfs-driver.md ; https://raw.githubusercontent.com/torvalds/linux/master/Documentation/admin-guide/cgroup-v2.rst (Memory Ownership)
- [load_bearing=false; source_quality=primary] 'By default, when the Docker daemon terminates, it shuts down running containers.' Every Docker upgrade or daemon crash therefore stops the whole brain unless `live-restore` is enabled in daemon.json.
  Source: https://raw.githubusercontent.com/docker/docs/main/content/manuals/engine/daemon/live-restore.md
- [load_bearing=false; source_quality=primary] Python versions.
  - 3.12 has been security-only (source releases only) since its final bugfix release, 3.12.10, on 2025-04-08. 3.15.0 final was scheduled for 2026-10-09.
  - 3.14 adds concurrent.interpreters (subinterpreters: process-like isolation inside one process), a possible middle option between tasks and processes. Its docs warn that each interpreter 'uses more memory than necessary' and that 'many third-party extension modules on PyPI are not yet compatible'. It is not a near-term option for units that need numpy, pydantic-core or onnxruntime.
  Sources: https://raw.githubusercontent.com/python/peps/main/peps/pep-0693.rst ; https://raw.githubusercontent.com/python/peps/main/peps/pep-0790.rst ; https://raw.githubusercontent.com/python/cpython/3.14/Doc/whatsnew/3.14.rst
- [load_bearing=false; source_quality=primary code, behaviour UNVERIFIED with Docker] containerd's runc shim puts containers that carry the same OCI annotation `io.containerd.runc.v2.group` into one shared shim process. Docker passes `--annotation` and Compose `annotations` (Compose v2.18+) into the OCI spec, so grouping might remove most of the per-container shim cost. This is not tested end to end, and it would make a single shim a shared point of failure.
  Sources: https://raw.githubusercontent.com/containerd/containerd/main/cmd/containerd-shim-runc-v2/manager/manager_linux.go ; https://raw.githubusercontent.com/moby/moby/master/daemon/oci_linux.go ; https://raw.githubusercontent.com/docker/cli/master/docs/reference/commandline/container_run.md
- [load_bearing=true; source_quality=memory, UNVERIFIED because the web-search budget ran out] Every process that initializes CUDA gets its own CUDA context, which takes hundreds of MB of VRAM depending on CUDA version and lazy loading. Splitting regions into many processes is only safe for the 16-24 GB GPU budget if sub-unit processes never touch CUDA and all GPU work goes through the brainstem gateway. Check this against NVIDIA's documentation before relying on it.
- [load_bearing=false; source_quality=primary] The Compose spec now defines a top-level `jobs` element with schedule triggers, which could later host the nightly sleep and retraining runs. It is marked 'Compose NEXT', meaning no released Compose supports it yet, so do not design around it.
  Source: https://raw.githubusercontent.com/compose-spec/compose-spec/main/spec.md
- [process note] Two checks could not be completed:
  - My web-search budget ran out partway through. I could not look for a containerd 2.x shim memory measurement or verify CUDA context sizes. Everything else was checked against primary sources fetched by URL.
  - The session's permission policy blocked importing the nats-py wheel to measure its memory, so its own code cost is an estimate.


