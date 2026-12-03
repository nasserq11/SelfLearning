# Combined brief: Neuroscience of learning and growing up, and developmental AI: what a credible AI that grows up looks like (adversarial fact-check, as of 2026-12-02)

## topic

Neuroscience of learning and growing up, and developmental AI: what a credible AI that grows up looks like (adversarial fact-check, as of 2026-12-02)

## verdicts

### 1. 1. Complementary Learning Systems (CLS) is the right top-level template. The hippocampus learns each episode in one shot. A slow neocortex extracts structure by...

- **claim:** 1. Complementary Learning Systems (CLS) is the right top-level template. The hippocampus learns each episode in one shot. A slow neocortex extracts structure by interleaving new items with old ones. The 2016 update adds that replay can be prioritized by reward and salience, and that schema-consistent material can be learned quickly.
- **verdict:** confirmed

**corrected_claim:**

Confirmed as stated, with two refinements that matter for the design. (a) Consolidation should be selective. Go-CLS (Sun, Advani, Spruston, Saxe & Fitzgerald 2023, Nature Neuroscience 26:1438-1448) shows that consolidating unpredictable or idiosyncratic episodes into the slow learner hurts generalization. Only predictable regularities should move into weights; everything else stays in the hippocampus. (b) Under trace-transformation and multiple-trace views, detailed episodes stay hippocampus-dependent indefinitely, so the episodic archive is never emptied after consolidation. The hippocampus also has its own fast statistical-learning pathway (Schapiro et al. 2017).


**evidence:**

Source quality: memory. Publisher and DOI hosts were unreachable in this session, and the shared web-search budget was exhausted. McClelland, McNaughton & O'Reilly 1995 (Psych Rev 102(3):419-457) make exactly the interference and interleaving argument. Kumaran, Hassabis & McClelland 2016 (TICS 20(7):512-534) add reward- and salience-weighted replay, link it explicitly to DQN experience replay, and incorporate rapid schema-consistent neocortical learning. Tse et al. 2007 (Science 316:76-82): rats with a schema learned new flavour-place pairs in one trial, and hippocampal lesions made 48 h later did not impair them. McClelland 2013 (JEP:General 142(4):1190-1210) modelled schema-consistent versus inconsistent integration. No contradicting evidence found. LLMs show a consistent pattern: Gekhman et al. 2024 find that examples consistent with prior knowledge are learned fast and new-knowledge examples slowly.


**sources:**

- https://doi.org/10.1037/0033-295X.102.3.419
- https://doi.org/10.1016/j.tics.2016.05.004
- https://doi.org/10.1126/science.1135935
- https://doi.org/10.1037/a0033812
- https://doi.org/10.1038/s41593-023-01382-9
- https://doi.org/10.1098/rstb.2016.0049


### 2. 2. Replay is the best-supported defence against forgetting and works with self-generated data, including for LMs. Hebbian sleep algorithms (Tadros 2022) have on...

- **claim:** 2. Replay is the best-supported defence against forgetting and works with self-generated data, including for LMs. Hebbian sleep algorithms (Tadros 2022) have only been shown on small vision networks. For an LLM, sleep means rehearsing stored real episodes plus self-synthesized rehearsal data.
- **verdict:** confirmed

**corrected_claim:**

Confirmed, with caveats on scale and mechanism. LAMOL is GPT-2-scale work from 2019-2020. It replays self-generated pseudo-samples, 'prevents catastrophic forgetting without any sign of intransigence' on up to five tasks, and is 2-3% below multitask training. In SSR (ACL 2024), the synthetic inputs come from in-context generation seeded with a few stored real demonstrations. The latest model then refines the outputs, a subset is selected (randomly or by k-means), and that subset is rehearsed with LoRA. So self-synthesized rehearsal still depends on a small archive of real exemplars. Tadros et al.'s Sleep Replay Algorithm (SRA) ran on small datasets and on pre-extracted CIFAR-10 VGG features, using a MATLAB pipeline that converts the network to a spiking network. I found no LLM demonstration. Ibrahim et al.'s figures of about 5% replay for weak shift and 25% for strong shift are from memory.


**evidence:**

Primary (repo READMEs read): brain-inspired-replay README says it scales generative replay to Split CIFAR-100, task- and class-incremental. SleepReplayConsolidation README lists Ideal (parallel), Control (sequential), SRA, SRA+rehearsal and SRA+iCaRL. It uses DeepLearnToolbox plus a spiking_relu_conversion fork, and CIFAR10 features extracted from a VGG net. LAMOL README quotes are verbatim. SSR README confirms the pipeline: icl_gen synthesis, then label_param refinement, then random_select or kmeans_self selection, then LoRA rehearsal scripts, built on LLaMA-Factory. Ibrahim et al. (arXiv 2403.08763): memory only, because arxiv.org was blocked.


**sources:**

- https://github.com/GMvandeVen/brain-inspired-replay
- https://github.com/tmtadros/SleepReplayConsolidation
- https://github.com/chho33/LAMOL
- https://github.com/DeepLearnXMU/SSR
- https://arxiv.org/abs/2403.08763
- https://doi.org/10.1038/s41467-022-34938-7


### 3. 3. LoRA is the conservative choice for the neocortex because it learns less and forgets less. Retrieval memory is a legitimate non-parametric form of continual ...

- **claim:** 3. LoRA is the conservative choice for the neocortex because it learns less and forgets less. Retrieval memory is a legitimate non-parametric form of continual learning. Therefore the hippocampus holds facts and the weights hold skills and habits.
- **verdict:** corrected

**corrected_claim:**

The Biderman et al. summary is accurate, but 'LoRA = conservative slow learner' only holds in the regime they tested: about 100K instruction pairs or about 20B continued-pretraining tokens, on Llama-2-7B at standard low ranks. Nightly homelab updates are small-data SFT or RL. In that regime, LoRA applied to all layers (including the MLP, with about 10x the full-fine-tuning learning rate) matches full fine-tuning (Thinking Machines, 'LoRA Without Regret', Sep 2025). So LoRA can move the model as far as full fine-tuning does. Shuttleworth et al. ('LoRA vs Full Fine-tuning: An Illusion of Equivalence', arXiv 2410.21228) also report that LoRA's forgetting is concentrated in new 'intruder dimensions', which accumulate under sequential fine-tuning. Conservatism must come from explicit budgets: learning rate and step caps, KL to the base model or on-policy objectives, replay, and periodically retraining a fresh adapter from the replay corpus instead of stacking nightly deltas. The split of facts into retrieval and skills into weights stands.


**evidence:**

Primary: the lora-tradeoffs README abstract says LoRA 'substantially underperforms' in the standard low-rank settings, 'better maintains the base model's performance on tasks outside the target domain', mitigates forgetting more than weight decay or dropout, and that full fine-tuning learns perturbations of '10-100x' higher rank. The HippoRAG README presents HippoRAG 2 (ICML '25) as 'From RAG to Memory: Non-Parametric Continual Learning', evaluated on NQ/PopQA, NarrativeQA and multi-hop QA. Its local-deployment example uses Llama-3.3-70B-Instruct (vLLM, TP=2) plus NV-Embed-v2 for indexing, which is heavy for a single 16-24 GB GPU. The two counterpoints are memory only, because thinkingmachines.ai and arxiv.org were unreachable.


**sources:**

- https://github.com/danbider/lora-tradeoffs
- https://arxiv.org/abs/2405.09673
- https://github.com/OSU-NLP-Group/HippoRAG
- https://arxiv.org/abs/2502.14802
- https://thinkingmachines.ai/blog/lora/
- https://arxiv.org/abs/2410.21228


### 4. 4. Writing new facts into weights is slow, raises hallucination, and leaks into unrelated outputs (priming). Even LoRA forgets heavily when injecting facts. Spa...

- **claim:** 4. Writing new facts into weights is slow, raises hallucination, and leaks into unrelated outputs (priming). Even LoRA forgets heavily when injecting facts. Sparse memory-layer updates forget far less but need special architectures that Ollama-class runtimes lack.
- **verdict:** confirmed
- **corrected_claim:** Confirmed. Precision on the last point: memory layers are a pretraining-time architecture. Meta's reference implementation is a Meta Lingua pretraining codebase, so sparse memory finetuning is not available for off-the-shelf GGUF, Ollama or llama.cpp models at all, not just unsupported by the runtime.

**evidence:**

Source quality: memory for the numbers, because arxiv.org was blocked. Gekhman et al. (EMNLP 2024): new-knowledge examples are learned significantly slower, the hallucination tendency rises linearly as they are learned, and early stopping mitigates it. Sun et al. (arXiv 2504.09522): priming is predictable from the keyword's pre-learning probability, and stepping-stone augmentation plus ignore-k pruning reduce priming by 50-95% while preserving learning. Lin et al. (arXiv 2510.15103): NaturalQuestions F1 fell 89% (full fine-tuning), 71% (LoRA) and 11% (sparse memory finetuning) at matched new-knowledge acquisition, with TF-IDF-style slot selection. Primary: the facebookresearch/memory README shows the reference code is a pretraining setup on fineweb_edu/DCLM.


**sources:**

- https://arxiv.org/abs/2405.05904
- https://arxiv.org/abs/2504.09522
- https://arxiv.org/abs/2510.15103
- https://github.com/facebookresearch/memory


### 5. 5. On-policy learning (RL with verifiers, or self-distillation with extra context) is the most promising 2025-26 recipe for slow learning without forgetting, an...

- **claim:** 5. On-policy learning (RL with verifiers, or self-distillation with extra context) is the most promising 2025-26 recipe for slow learning without forgetting, and it is almost literally CLS. Supported by SDFT numbers from the paper and the Tinker reimplementation, SEAL, and RL's Razor.
- **verdict:** corrected

**corrected_claim:**

Promising, but the evidence is thinner and more mixed than stated. Mechanism: the official SDFT repo note dated 04/07/26 confirms per-token forward KL on on-policy samples, and the official runs used a single H200 with Qwen2.5-7B full fine-tuning. Tinker reimplementation (Qwen3.5-35B-A3B, LoRA rank 64, a static teacher instead of the paper's EMA teacher, top-K=20). Stage 1: SFT changed science by -9.47, -17.16 and -9.27 pp, i.e. -9.3 to -17.2 (not -9.5 to -17.2). SDFT changed it by -1.18, +0.20 and +7.30. Stage 2 tool-use retention: SDFT 97% / 94% / 52% at LR 1e-4 / 5e-4 / 1e-3. SFT kept 101% at 5e-4 and 12% at 1e-3, and its 1e-4 run was anomalous. Two caveats. First, Tinker's own ablation on the official codebase (Qwen2.5-7B, full fine-tuning, LR 2e-5) gave science 36.88% for SFT versus 33.33-36.69% for SDFT variants, so there was no retention advantage in that run. Second, the recipe warns SDFT 'is likely to work poorly out of the box with Qwen3.5/3.6 long-thinking models unless the SFT demonstrations are regenerated'. The CLS analogy has prior art in context or prompt distillation; SDFT's addition is on-policy sampling. On-policy methods add generation inside the training loop, so they cost much more per example than SFT on one consumer GPU. SEAL (RL-trained self-edits) needs 2 A100/H100 GPUs and an OpenAI API key in its pipeline; its sequential-forgetting result is from memory. RL's Razor is as described (memory).


**evidence:**

Primary: the idanshen/Self-Distillation README (abstract verbatim, the 04/07/26 and 03/12/26 notes, 'All experiments can be run with a single H200 GPU'). The tinker-cookbook sdft README (all tables, ablation, model-compatibility note, and a mention of SDPO, arXiv 2601.20802, for learning from environment feedback). The tinker-cookbook distillation README: personalization recipe is SFT on internal documents plus resampled Tulu3, then on-policy distillation on Tulu3 prompts with Qwen3.5-9B as teacher; 'IF-eval recover[ed] within approximately 100 steps'. The tinker-cookbook prompt_distillation README defines context distillation. SEAL README (2 A100/H100, OPENAI_API_KEY). RL's Razor and SEAL forgetting are memory only (arxiv blocked).


**sources:**

- https://github.com/idanshen/Self-Distillation
- https://github.com/thinking-machines-lab/tinker-cookbook/tree/main/tinker_cookbook/recipes/sdft
- https://github.com/thinking-machines-lab/tinker-cookbook/tree/main/tinker_cookbook/recipes/distillation
- https://github.com/thinking-machines-lab/tinker-cookbook/tree/main/tinker_cookbook/recipes/prompt_distillation
- https://github.com/Continual-Intelligence/SEAL
- https://arxiv.org/abs/2509.04259
- https://arxiv.org/abs/2601.20802


### 6. 6. Repeated training on self-generated data causes model collapse unless real data keeps accumulating alongside it. So dreams and self-made practice can only be...

- **claim:** 6. Repeated training on self-generated data causes model collapse unless real data keeps accumulating alongside it. So dreams and self-made practice can only be a capped supplement to a permanent archive of real experience.
- **verdict:** corrected

**corrected_claim:**

Collapse occurs when synthetic data replaces real data across generations (Shumailov et al. 2024, Nature 631:755-759; the tails vanish first). Gerstgrasser et al. 2024 show that test error stays bounded when the original real data is retained and successive synthetic generations accumulate alongside it. The condition is that real data is never discarded or replaced, not that it keeps growing, although fresh real data helps. Data checked by an external verifier (code run by an executor, math checked) is a different regime: the verifier injects new information, so it does not collapse the same way. But RL on self-verified data is reported to narrow diversity: pass@k at large k can fall below the base model (Yue et al. 2025, memory). Design: unverified 'dreams' should be a capped share next to a permanent real archive. Verified practice is allowed, with diversity monitoring and selection-bias control.

- **evidence:** Source quality: memory for all items; the Nature and arXiv hosts were blocked. Shumailov et al. report irreversible defects under indiscriminate recursive training. Gerstgrasser et al. (arXiv 2404.01413) compare 'replace' and 'accumulate' across LMs, diffusion models and VAEs, and find bounded error under accumulation. I found no evidence refuting the core claim; the correction concerns the precise condition and the verifier regime.

**sources:**

- https://doi.org/10.1038/s41586-024-07566-y
- https://arxiv.org/abs/2404.01413
- https://arxiv.org/abs/2504.13837


### 7. 7. Critical periods and declining plasticity have deep-learning counterparts: early training sets structure, and continual training loses plasticity unless vari...

- **claim:** 7. Critical periods and declining plasticity have deep-learning counterparts: early training sets structure, and continual training loses plasticity unless variability is injected. This justifies decaying update size with age, with a plasticity floor, periodic refresh and deliberate reopening.
- **verdict:** corrected

**corrected_claim:**

The substance is right; one citation detail and one design detail need fixing. Hensch 2005 covers critical-period opening when PV inhibition matures and brakes such as perineuronal nets and myelin/Nogo-receptor signalling. Lynx1 was identified as a brake later (Morishita et al. 2010, Science 330:1238-1240). The deep-learning analogs are accurate. Dohare et al. 2024 (Nature 632:768-774) is quoted verbatim, and continual backprop reinitializes 'a small fraction of less-used units'. Ash & Adams shrink-perturb: the README example uses shrink 0.4 and perturb 0.1; shrink 1/perturb 0 is a warm start and shrink 0/perturb 1 is a random init. Caveat: the plasticity-loss evidence comes from networks trained from scratch on long task sequences (ImageNet-derived tasks, RL). Whether it transfers to LoRA on a frozen pretrained LLM is unverified. Continual-pretraining work (Ibrahim et al. 2024) shows each new learning phase needs learning-rate re-warming. So 'decay with age' should be a shrinking per-night step or KL budget with re-warm inside each session, not a monotonically decaying learning rate. Training a fresh adapter (shrink 0) periodically is the natural refresh.


**evidence:**

Primary: the loss-of-plasticity README abstract (verbatim, including 'until they learn no better than a shallow network' and 'Plasticity is maintained indefinitely only by algorithms that continually inject diversity'). The warm_start README gives the --shrink/--perturb semantics and the 0.4/0.1 example. Memory: Achille et al. ICLR 2019 (blur deficit; Fisher information rises then falls), Kleinman et al. ICLR 2024 (critical periods in deep linear networks, depending on depth and data structure), Hensch 2005, Morishita 2010.


**sources:**

- https://github.com/shibhansh/loss-of-plasticity
- https://github.com/JordanAsh/warm_start
- https://doi.org/10.1038/nrn1787
- https://doi.org/10.1126/science.1195320
- https://arxiv.org/abs/1711.08856
- https://arxiv.org/abs/2308.12221


### 8. 8. Character should settle gradually, and nightly self-training is the main threat to it. Narrow fine-tuning can shift persona broadly (emergent misalignment); ...

- **claim:** 8. Character should settle gradually, and nightly self-training is the main threat to it. Narrow fine-tuning can shift persona broadly (emergent misalignment); shifts can be measured along persona vectors and training data screened in advance.
- **verdict:** confirmed

**corrected_claim:**

Confirmed, with practical caveats for a local-only build. The persona-vector code uses an OpenAI judge (gpt-4.1-mini) and trait artifacts generated with Claude-3.7-Sonnet by default, so a local judge must be substituted. It needs hidden-state access through HF transformers, not an inference API. The reference setup is Qwen2.5-7B-Instruct, LoRA rank 32, alpha 64, LR 1e-5, with preventative steering at coefficient 5.0 on layer 20, plus a cal_projection tool for dataset screening. Nightly training is a major threat but not the only one: in-context persona drift also occurs (see missed points, Assistant Axis).


**evidence:**

Primary: the emergent-misalignment README (insecure, evil_numbers and backdoor datasets; GPT-4o replication with GPT-4.1 recommended 'as the effect is stronger there'; open-models code, including the Qwen2.5-Coder-32B-Instruct chat-template note). The persona_vectors README (positive/negative system-prompt extraction, response_avg_diff vectors of shape [layers x hidden_dim], inference-time steering, training-time 'steer' or 'ablate' (CAFT), projection of CSV/JSONL datasets). Memory: Roberts & DelVecchio 2000 rank-order consistency of .31 in childhood, .54 in the college years, .64 at 30, and a plateau around .74 at 50-70, with the interval held at 6.7 years.


**sources:**

- https://doi.org/10.1037/0033-2909.126.1.3
- https://github.com/emergent-misalignment/emergent-misalignment
- https://github.com/safety-research/persona_vectors
- https://arxiv.org/abs/2507.21509


### 9. 9. Learning language from scratch on child-scale data produces weak models, and developmental curricula have mostly not helped. Pretrained multimodal LLMs are d...

- **claim:** 9. Learning language from scratch on child-scale data produces weak models, and developmental curricula have mostly not helped. Pretrained multimodal LLMs are developmentally inverted, so Gestalt's growing up should be about autobiography, competence, self-knowledge, character and earned autonomy, with from-scratch learning only in small modules.
- **verdict:** confirmed
- **corrected_claim:** Confirmed as of the official BabyLM site and evaluation repo. Note that BabyLM 4 already took place (Oct 24-29, 2026, Budapest). Its 2026 findings are not yet listed on the site's papers page, which shows only the call for papers for edition 4. So the conclusion that curricula mostly did not help rests on 2023-2025 findings and should be re-checked once the 2026 findings appear.

**evidence:**

Primary: the babylm.github.io source (index.html): detoxified 100M-word Strict and 10M-word Strict-Small datasets, a new MultiLingual track (English, Dutch, Chinese), Multimodal and Interaction folded into Strict with image-text and teacher feedback allowed, a 10-epoch cap, and the Chinchilla comparison of more than 10,000 words per word a 13-year-old has heard. The babylm-eval README baselines: GPT-2 Strict BLiMP 74.73, EWoK 54.37, Entity Tracking 16.91, GlobalPIQA 36.62; Strict-Interaction BLiMP 72.89, EWoK 54.23. The papers page lists both cited 2025 titles, plus 'CurLL: A Developmental Framework to Evaluate Continual Learning in Language Models' (2025). The CoreCognition README abstract (ICML 2025; 12 concepts, 230 models, 11 prompts; reduced or absent scaling on low-level abilities; Concept Hacking shows shortcut reliance). The multimodal-baby README confirms Vong et al. 2024 Science; the 61 hours figure is from memory. DevBench repo confirmed.


**sources:**

- https://raw.githubusercontent.com/babylm/babylm.github.io/main/index.html
- https://raw.githubusercontent.com/babylm/babylm.github.io/main/papers.html
- https://github.com/babylm-org/babylm-eval
- https://github.com/williamium3000/core-knowledge
- https://github.com/wkvong/multimodal-baby
- https://github.com/alvinwmtan/dev-bench


### 10. 10. Literally growing capacity (Net2Net, progressive nets, HyperCloning, stacking) is a pretraining-scale technique, and LoRA adapters are tied to their base. S...

- **claim:** 10. Literally growing capacity (Net2Net, progressive nets, HyperCloning, stacking) is a pretraining-scale technique, and LoRA adapters are tied to their base. So a growth spurt means a base-model swap, with identity carried by model-agnostic assets and re-distilled adapters; some quirks will not transfer.
- **verdict:** confirmed

**corrected_claim:**

Confirmed, with minor precision. HyperCloning is function-preserving in principle; its README attributes possible output misalignment to numerical precision, and it requires integer multipliers. Knowledge Inheritance is RoBERTa/fairseq-era, using about 3.4B tokens per domain. G_stack was shown up to 7B parameters and 750B tokens, reaching the 300B-token loss with 194B tokens (54.6% FLOPs speedup). Adapters can only cross bases by re-training or distillation (e.g., Trans-LoRA, NeurIPS 2024, synthetic-data distillation; memory), which matches the 're-distilled adapters' plan. Weak-to-strong students generalize beyond the weak teacher but still partly imitate its errors, so quirk transfer is partial rather than absent.

- **evidence:** Primary: the prts README abstract (numbers verbatim). The ml-hypercloning README (OPT, Pythia, OLMo, Gemma and Llama support; limitations). The Knowledge-Inheritance README ('around 3400M tokens for each domain'). The weak-to-strong README (re-implementation status note). Net2Net and Progressive Networks: memory, consistent with the claim.

**sources:**

- https://github.com/tongxuluo/prts
- https://github.com/apple/ml-hypercloning
- https://github.com/thunlp/Knowledge-Inheritance
- https://github.com/openai/weak-to-strong
- https://arxiv.org/abs/1511.05641
- https://arxiv.org/abs/1606.04671


### 11. 11. Milestone tests exist for each target capacity, but static versions are contaminated and brittle. Usable stage gates must be procedurally generated, private...

- **claim:** 11. Milestone tests exist for each target capacity, but static versions are contaminated and brittle. Usable stage gates must be procedurally generated, private, controlled, and consistency-checked across variants.
- **verdict:** confirmed

**corrected_claim:**

Confirmed. The numbers are quoted correctly but are stale: the leaderboards stop at 2024 to early-2025 models. PlanBench tops out at DeepSeek R1 and o1-preview; FANToM at GPT-4o-2024-05-13. Gates must be re-run on the actual local model. ExploreToM's authors ran A* generation with Llama-3.1-70B on 8 GPUs (vLLM TP=8), so procedural generation has to be re-engineered for small local models. SAD includes STAGES-OVERSIGHT, a task on telling evaluation from deployment, which is relevant because a metacognitive Gestalt may recognize its own tests.


**evidence:**

Primary: FANToM README: human All 87.5 versus GPT-4o 2.0 (All* 0.8). On the control task GPT-4o scores All 45.5, and the authors write 'Please ensure that the performance on the control task remains stable'. ExploreToM README: '...you should run this code and NOT simply evaluate on the data sample'. PlanBench leaderboard: GPT-4o 35.5%/0%; o1-preview 97.8/52.8/37.3; DeepSeek R1 99.1/43.3/25.8. SAD README: 16 tasks listed, zip-encrypted files plus a canary GUID, and a rule that question text must never appear in plaintext anywhere scrapable. LongMemEval: 500 questions, five abilities, ICLR 2025. LongMemEval-V2 (arXiv 2605.12493): 451 questions, five abilities as stated, up to 115M-token haystacks. AbstentionBench: 20 datasets, 'model scale having almost no effect', and 'reasoning fine-tuning hurts abstention'. The Binder et al. repo confirms 'Looking Inward'. Memory only: Kosinski (40 tasks, 8 scenarios each, GPT-4 June 2023 at 75%), Ullman 2023, Strachan 2024, and the Anthropic introspection rate of about 20% (transformer-circuits.pub blocked).


**sources:**

- https://github.com/skywalker023/fantom
- https://github.com/facebookresearch/ExploreToM
- https://github.com/karthikv792/LLMs-Planning
- https://github.com/LRudL/sad
- https://github.com/xiaowu0162/LongMemEval
- https://github.com/xiaowu0162/LongMemEval-V2
- https://github.com/facebookresearch/AbstentionBench
- https://github.com/felixbinder/introspection_self_prediction
- https://doi.org/10.1073/pnas.2405460121


### 12. 12. Current Ollama no longer accepts LoRA adapters: from v0.34.1, 'ollama create' rejects them ('LoRA adapters are no longer supported'), while v0.34.0 still ac...

- **claim:** 12. Current Ollama no longer accepts LoRA adapters: from v0.34.1, 'ollama create' rejects them ('LoRA adapters are no longer supported'), while v0.34.0 still accepted one. llama.cpp's llama-server supports multiple LoRA adapters with per-request scaling and runtime hot-swapping.
- **verdict:** corrected

**corrected_claim:**

The Ollama part is confirmed for v0.34.1, v0.35.0, v0.40.0 and main (v0.40.x patch tags exist up to at least v0.40.12). Create requests with adapters get HTTP 400, GGUF files of kind 'adapter' are refused, ADAPTER is gone from the Modelfile docs, and api.CreateRequest.Adapters is marked deprecated. One clarification: v0.34.0 did not merge weights. It stored a single adapter as a separate layer (media type application/vnd.ollama.image.adapter) that the runner applied at load time. Main still passes adapter layers from existing manifests to the runner, but there is no supported way to create new ones. The v0.34.1 notes also say creating GGUF models now requires llama.cpp tooling to convert and quantize safetensors, and the import docs say Ollama does not quantize GGUF on import. The llama-server part needs one correction. Adapters are loaded at startup with --lora (comma-separated) or --lora-scaled FNAME:SCALE, optionally with --lora-init-without-apply. GET and POST /lora-adapters set global scales, and the per-request 'lora' field [{id, scale}] overrides them; requests with different LoRA configurations are not batched together. 'Hot-swapping' only rescales or enables adapters that were preloaded. There is no endpoint to load a newly trained adapter file. A nightly adapter needs an instance restart, or router mode (presets accept any CLI argument as a key, refreshed with GET /models?reload=1 and POST /models/load or /models/unload). vLLM, by contrast, supports true runtime /v1/load_lora_adapter, including load_inplace.


**evidence:**

Primary (raw source fetched): ollama server/create.go at main, v0.34.1, v0.35.0 and v0.40.0 has errAdaptersUnsupported, the 400 abort, and the metadata.Kind()=='adapter' refusal. At v0.34.0 it has errOnlyOneAdapterSupported, adapter layers appended to the base layers, and mediaType 'application/vnd.ollama.image.adapter'. On main, server/images.go still has AdapterPaths and sched.go passes them to the runner. parser.go still accepts 'adapter'; api/types.go has 'Deprecated: LoRA adapters are no longer supported.' The v0.34.1 release page (shows '14 Sep', year not displayed) covers the MLX/safetensors change and llama.cpp tooling for GGUF. docs/import.mdx: 'Ollama does not quantize GGUF models during import'. The llama.cpp tools/server README covers the LoRA flags, endpoints, the no-batching note, and router mode with presets, reload and load/unload. llama.cpp convert_lora_to_gguf.py exists. The vLLM docs/features/lora.md covers dynamic LoRA (VLLM_ALLOW_RUNTIME_LORA_UPDATING, load_inplace) and warns it is only for trusted, isolated environments.


**sources:**

- https://github.com/ollama/ollama/blob/main/server/create.go
- https://raw.githubusercontent.com/ollama/ollama/v0.34.0/server/create.go
- https://raw.githubusercontent.com/ollama/ollama/v0.34.1/server/create.go
- https://github.com/ollama/ollama/releases/tag/v0.34.1
- https://github.com/ollama/ollama/blob/main/docs/modelfile.mdx
- https://github.com/ollama/ollama/blob/main/docs/import.mdx
- https://github.com/ollama/ollama/blob/main/server/images.go
- https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md
- https://github.com/ggml-org/llama.cpp/blob/master/convert_lora_to_gguf.py
- https://github.com/vllm-project/vllm/blob/main/docs/features/lora.md



## missed_points

- Serving stack. On Ollama, a nightly LoRA means merging into the base, converting with llama.cpp, running llama-quantize, then 'ollama create' a full multi-GB model copy every night. Since v0.34.1 Ollama no longer converts safetensors to GGUF itself, and it never quantizes GGUF on import (docs/import.mdx; v0.34.1 release notes). If adapters are central, the brainstem should front llama-server or vLLM instead. llama-server takes GGUF LoRA adapters from convert_lora_to_gguf.py, with per-request scales; new adapter files need a restart or router-mode reload. vLLM has runtime /v1/load_lora_adapter with load_inplace. Primary: ollama docs/import.mdx, llama.cpp tools/server/README.md, vllm docs/features/lora.md.
- Requests with different LoRA configurations are not batched together in llama-server (README). Per-region or per-stage adapters on one GPU therefore cost throughput, which affects whether 20 regions can each have their own adapter.
- Character monitoring and steering need activation access, which Ollama's API does not provide. Persona vectors, Assistant-Axis capping and concept-injection introspection tests all need hidden states (HF transformers). llama.cpp does offer control vectors (--control-vector / --control-vector-scaled at server start; cvector-generator with a 'mean' method, analogous to persona vectors). Plan a transformers-based 'inspection' path next to inference. Primary: llama.cpp README and tools/cvector-generator/README.md; safety-research/persona_vectors.
- In-context persona drift is a second threat besides nightly training. The Assistant Axis (Anthropic Fellows, arXiv 2601.10387, Jan 2026; repo safety-research/assistant-axis) shows the default persona drifting within conversations, 'particularly in emotionally charged or meta-reflective contexts', and mitigates it by capping activations along the axis. Pre-computed axes exist for Gemma 2 27B, Qwen 3 32B and Llama 3.3 70B. Gestalt's default mode network, self-model and metacognition regions will produce exactly this kind of meta-reflective content. If it is replayed nightly, the drift gets written into the weights. Screen replay data by persona projection, and exclude idle-thought transcripts from training by default.
- Exam quarantine. Everything Gestalt experiences flows into the hippocampus and then into nightly replay, so milestone tests would become training data. Stage-gate items must never enter episodic memory or the replay corpus, must be regenerated for every administration (ExploreToM: 'run this code and NOT simply evaluate on the data sample'), and must be stored encrypted (SAD's zip-plus-canary policy). Models can learn to tell tests from deployment (SAD task STAGES-OVERSIGHT), so gates should look like ordinary episodes.
- Consolidation must be gated, not wholesale. Go-CLS (Sun et al. 2023, Nature Neuroscience 26:1438-1448; memory) shows that consolidating unpredictable episodes into the slow learner harms generalization. Combined with Gekhman et al. (training on new facts raises hallucination) and Sun et al. 2025 (priming; stepping-stone and ignore-k cut it by 50-95%), nightly self-distillation should target predictable skills and behaviours rather than episode-specific facts. Facts that must enter the weights need anti-priming augmentation.
- LoRA is not automatically conservative in the nightly small-data regime. 'LoRA Without Regret' (Thinking Machines, Sep 2025; memory) finds LoRA matches full fine-tuning for small/medium SFT and for RL, when applied to all layers including the MLP with about 10x the learning rate. LoRA 'intruder dimensions' are reported to cause forgetting and accumulate under sequential fine-tuning (arXiv 2410.21228; memory). Prefer periodically retraining a fresh adapter from the replay corpus, keep every adapter version for rollback, and set explicit step, learning-rate and KL budgets.
- Compute reality for on-policy and self-play learning. SDFT official runs: one H200 (Qwen2.5-7B, full fine-tuning). SEAL: 2 A100/H100. Absolute Zero self-play: '3b models need 2 X 80gb GPUs, 7/8b models need 4 X 80gb, 14b requires 8 X 80gb' (repo README). On one 16-24 GB card, on-policy learning means LoRA or QLoRA GRPO or distillation on small models (Unsloth advertises 70-80% less VRAM, with GRPO notebooks for 4B models), plus generation time inside every step. The slow learner may have to be a smaller model than the reasoning LLM, or nightly jobs must stay tiny.
- The SDFT Tinker recipe warns it 'is likely to work poorly out of the box with Qwen3.5/3.6 long-thinking models unless the SFT demonstrations are regenerated'. Tinker's ablation on the official code found no retention advantage over SFT on science (36.88% for SFT versus 33.3-36.7% for SDFT). Treat SDFT as a candidate to A/B test on the chosen base model, not a settled recipe. A sibling method, SDPO (arXiv 2601.20802, cited in the Tinker README), self-distills from environment feedback, which fits 'practice with verifiable checks'.
- Developmental stages can emerge rather than be hand-gated. In developmental robotics, curricula driven by learning progress produce stage-like progressions (Oudeyer's IAC 'Playground' experiments; memory). MAGELLAN (ICML 2025; repo flowersteam/MAGELLAN) has an LLM agent predict its own competence and learning progress to pick goals in large goal spaces. Use learning progress to choose practice, and keep milestone tests only as gates for autonomy. GRPO-style practice gets no gradient from tasks that are always or never solved, so generators should target intermediate pass rates. RL on verified self-data can also narrow pass@k diversity (Yue et al. 2025; memory).
- Sleep can be non-parametric too. Sleep-time Compute (Letta/UC Berkeley, arXiv 2504.13171; repo letta-ai/sleep-time-compute) reorganizes stored context offline and pre-computes inferences. It reports about 5x less test-time compute at equal accuracy (number from memory). This gives the default mode network a cheap nightly job (schemas, summaries, skill notes) that also works on the CPU-only 'infant' without touching weights.
- Base-model swaps cause 'negative flips': regressions on items the old model handled. Apple's MUSCLE (2024, compatibility adapters; memory) targets exactly this. Keep a per-skill regression suite and an identity fingerprint, such as persona-vector or Assistant-Axis projections re-extracted for each base model, to compare before and after a growth spurt. Adapters can only move across bases by distillation (e.g., Trans-LoRA; memory).
- Emergent misalignment appears to be detectable and reversible. OpenAI's 'Persona Features Control Emergent Misalignment' (June 2025; memory) found a misaligned-persona latent that predicts it, and a few hundred benign samples restored alignment. Nightly training should end with a small fixed 'character anchor' set, then a trait check with automatic rollback.
- Sleep also downscales synapses (synaptic homeostasis hypothesis; Tononi & Cirelli 2014, Neuron; memory), not just replay. A nightly downscale step maps onto this: shrinking adapter norms or merging toward the base, which is analogous to shrink-perturb.
- Verification limits of this check. arxiv.org, nature.com, thinkingmachines.ai, transformer-circuits.pub, PNAS, PubMed and the direct babylm.github.io host were unreachable in this session, and the shared web-search budget ran out. Every GitHub-hosted item was read from primary source; everything marked 'memory' (most paper-only numbers) should be re-checked once those hosts are allowed.

