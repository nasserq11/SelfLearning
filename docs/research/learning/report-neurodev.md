# Researcher report: Neuroscience of learning and growing up, and developmental AI: what a credible AI that grows up looks like

## topic

Neuroscience of learning and growing up, and developmental AI: what a credible AI that grows up looks like

## summary

Neuroscience offers a well-supported template for a self-learning Gestalt. Complementary Learning Systems (CLS) has two parts: a hippocampus that captures each episode at once, and a neocortex that learns slowly from interleaved, prioritized replay. Only material that fits an existing schema can be integrated quickly. Sleep does two jobs: replay-driven consolidation, and downscaling of synapses as proposed by the synaptic homeostasis hypothesis (SHY), which is contested. Results from 2024-2026 language models map closely onto CLS. Weights are a poor and risky store for new facts: the model learns them slowly, hallucinates more, leaks them into unrelated answers, and forgets heavily even with LoRA. LoRA learns less but forgets less, and retrieval memory counts as genuine non-parametric continual learning. On-policy self-distillation (SDFT, Jan 2026) lets the model with demonstrations or memories in context teach itself without them, and it gains skills with far less forgetting than supervised fine-tuning (SFT). Training repeatedly on self-generated data collapses unless real data keeps accumulating. Critical periods and loss of plasticity both have deep-learning analogs. That justifies shrinking update sizes with age, but with a plasticity floor, fresh adapters from time to time, and a deliberate way to reopen plasticity. Character should settle gradually: in humans, rank-order consistency of personality rises from about .3 to about .7. It must be guarded with persona-drift checks, because narrow fine-tuning can shift an LLM's persona broadly. Developmental robotics contributes curiosity driven by learning progress and a schedule that explores widely early and exploits later. But BabyLM shows that language models trained from scratch on child-scale data stay weak: the 2026 baseline trained on 100M words scores 54% on EWoK, near chance. Developmentally inspired curricula have mostly not helped, and pretrained models are developmentally inverted. So for a brain built on a pretrained LLM, honest growing up means accumulating an autobiography, environment-specific competence, calibrated self-knowledge, a stable character and earned autonomy. Genuine from-scratch learning belongs in small modules. Literally growing model capacity needs pretraining-scale compute, so growth spurts must be base-model swaps. Identity carries over through model-agnostic memory and re-distilled adapters. Milestone tests exist for theory of mind, planning, memory, metacognition and self-recognition. Static versions are contaminated and brittle: on PlanBench, GPT-4o drops from 35.5% to 0% when object names are obfuscated. Stage gates must therefore be procedurally generated, private, include control conditions, and require consistency across variants. Adjacent but load-bearing: from v0.34.1 Ollama rejects LoRA adapters, so nightly adapters need llama.cpp's llama-server (multi-LoRA hot-swap), vLLM, or a nightly merge-and-requantize step. Caveat on sources: the shared web-search budget was used up before this task started, and the network policy blocked arXiv, Nature, PubMed/PMC, OpenReview, ACL Anthology, Hugging Face and lab blogs. I verified claims against official GitHub repos (READMEs and code) where possible. The classic neuroscience numbers come from memory, with DOIs, and are flagged as such.

## findings

### 1. Complementary Learning Systems (CLS) is the right top-level template. A fast hippocampal store captures each episode in one shot. A slow neocortical learner ext...


**claim:**

Complementary Learning Systems (CLS) is the right top-level template. A fast hippocampal store captures each episode in one shot. A slow neocortical learner extracts structure and must be trained by interleaving new items with old ones, because training a slow distributed learner quickly on focused new material causes catastrophic interference. The 2016 update adds two points: replay can be prioritized (by reward and salience), and the neocortex can absorb schema-consistent material quickly, while schema-inconsistent material needs slow interleaving.


**evidence:**

McClelland, McNaughton and O'Reilly (1995, Psychological Review 102:419-457): connectionist models suffer catastrophic interference when new information is learned rapidly and in a focused way. Hippocampal storage plus repeated reinstatement lets the neocortex learn new items interleaved with continued exposure to old ones. Kumaran, Hassabis and McClelland (2016, TICS 20:512-534) update CLS: replay can be weighted toward salient or rewarding experiences, hippocampal replay is linked explicitly to DQN experience replay, and the neocortex can learn schema-consistent information rapidly. Tse et al. (2007, Science 316:76-82): rats with a learned spatial schema acquired new flavour-place pairs in a single trial, and these memories became hippocampus-independent within about 48 h. McClelland (2013, JEP: General 142:1190-1210): in a CLS network, schema-consistent items integrate quickly with little interference, while inconsistent items interfere unless interleaved. All from memory; publisher sites were blocked in this session.


**sources:**

- https://doi.org/10.1037/0033-295X.102.3.419
- https://doi.org/10.1016/j.tics.2016.05.004
- https://doi.org/10.1126/science.1135935
- https://doi.org/10.1037/a0033812

- **source_quality:** memory
- **load_bearing:** True
- **confidence:** high

### 2. Replay is the best-supported defence against forgetting in AI, and it works with self-generated ('dreamed') data, including for language models. Brain-like Hebb...

- **claim:** Replay is the best-supported defence against forgetting in AI, and it works with self-generated ('dreamed') data, including for language models. Brain-like Hebbian sleep algorithms (Tadros et al. 2022) are real but have only been shown on small vision networks. For an LLM, the practical analog of sleep replay is rehearsing stored real episodes plus rehearsal data the model synthesizes itself.

**evidence:**

van de Ven, Siegelmann and Tolias (2020, Nature Communications; official repo): 'brain-inspired replay' replays internal representations that the network generates through its own context-modulated feedback connections. It scales generative replay to natural images (Split CIFAR-100, both task- and class-incremental). Tadros, Krishnan, Ramyaa and Bazhenov (2022, Nature Communications; official repo): the experiments compare ideal parallel training, sequential training, the Sleep Replay Algorithm (SRA), SRA plus rehearsal, and SRA plus iCaRL on small datasets (e.g., CIFAR10 features extracted from a VGG net). From memory, the sleep phase is offline, uses local unsupervised Hebbian plasticity driven by noisy input, and recovers tasks that would otherwise be forgotten. LAMOL (ICLR 2020; official repo): one LM learns each task and also generates pseudo-samples of earlier tasks to replay; it 'prevents catastrophic forgetting without any sign of intransigence' across five tasks. Self-Synthesized Rehearsal (ACL 2024; official repo): the LLM synthesizes rehearsal instances via in-context learning, refines their outputs with the current model, selects a subset (randomly or by k-means), then rehearses with LoRA. Ibrahim et al. (2024, TMLR; memory): in continual pretraining, re-warming and re-decaying the learning rate plus replaying about 5% old data (weak distribution shift) to about 25% (strong shift) matched retraining from scratch.


**sources:**

- https://github.com/GMvandeVen/brain-inspired-replay
- https://www.nature.com/articles/s41467-020-17866-2
- https://github.com/tmtadros/SleepReplayConsolidation
- https://doi.org/10.1038/s41467-022-34938-7
- https://github.com/chho33/LAMOL
- https://github.com/DeepLearnXMU/SSR
- https://arxiv.org/abs/2403.08763

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 3. LoRA is the conservative choice for updating the LLM 'neocortex': it learns less than full fine-tuning but forgets less, which fits the slow-learner role. Retri...

- **claim:** LoRA is the conservative choice for updating the LLM 'neocortex': it learns less than full fine-tuning but forgets less, which fits the slow-learner role. Retrieval memory is itself a legitimate, non-parametric form of continual learning. So the hippocampus should hold facts and the weights should hold skills and habits.

**evidence:**

Biderman et al., 'LoRA Learns Less and Forgets Less' (TMLR 2024; abstract in official repo): on code and math (about 100K instruction pairs, or about 20B tokens of continued pretraining), LoRA substantially underperforms full fine-tuning. It better preserves base-model performance outside the target domain, reduces forgetting more than weight decay or dropout, and keeps generations more diverse. Full fine-tuning learns perturbations of 10-100x higher rank than typical LoRA configurations. HippoRAG 2, 'From RAG to Memory: Non-Parametric Continual Learning for LLMs' (official repo): a hippocampus-inspired graph-plus-retrieval memory is evaluated as continual learning on factual memory (NaturalQuestions, PopQA), sense-making (NarrativeQA) and associativity (multi-hop QA), and outperforms other retrieval methods.


**sources:**

- https://github.com/danbider/lora-tradeoffs
- https://arxiv.org/abs/2405.09673
- https://github.com/OSU-NLP-Group/HippoRAG
- https://arxiv.org/abs/2502.14802

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 4. Writing new facts into weights is slow, raises hallucination and leaks into unrelated outputs. Even LoRA forgets heavily when used to inject facts. Sparse 'memo...

- **claim:** Writing new facts into weights is slow, raises hallucination and leaks into unrelated outputs. Even LoRA forgets heavily when used to inject facts. Sparse 'memory-layer' updates forget far less, but they need special architectures that Ollama-class runtimes do not offer.

**evidence:**

Gekhman et al. (EMNLP 2024; memory): fine-tuning examples that introduce new knowledge are learned much more slowly than examples consistent with what the model already knows. As they are eventually learned, the model's tendency to hallucinate rises linearly; early stopping mitigates this. Sun et al. (Google DeepMind 2025, 'How new data permeates LLM knowledge and how to dilute it'; memory): learning a new fact 'primes' it into unrelated contexts, and the amount of priming can be predicted from the key token's probability before learning. 'Stepping-stone' text augmentation and 'ignore-k' update pruning cut priming by about 50-95%. Lin et al. (Meta, Oct 2025, 'Continual Learning via Sparse Memory Finetuning'; memory): for the same amount of new knowledge learned, NaturalQuestions F1 fell 89% with full fine-tuning, 71% with LoRA, and 11% with sparse updates to memory-layer slots chosen by a TF-IDF-like score.


**sources:**

- https://arxiv.org/abs/2405.05904
- https://arxiv.org/abs/2504.09522
- https://arxiv.org/abs/2510.15103

- **source_quality:** memory
- **load_bearing:** True
- **confidence:** medium

### 5. The most promising 2025-2026 recipe for slow learning without forgetting is on-policy learning: the model trains on its own samples, scored either by a verifier...

- **claim:** The most promising 2025-2026 recipe for slow learning without forgetting is on-policy learning: the model trains on its own samples, scored either by a verifier (RL) or by itself with extra context (self-distillation). This is an almost literal CLS mechanism: the model with memories in context (hippocampus) teaches the model without that context (neocortex).

**evidence:**

Self-Distillation Fine-Tuning, SDFT (Shenfeld et al., arXiv 2601.19897, Jan 2026; official repo): the same model is teacher (sees the question plus a demonstration) and student (sees only the question and samples on-policy). Training uses per-token forward KL on the student's own samples. The abstract says SDFT 'consistently outperforms SFT, achieving higher new-task accuracy while substantially reducing catastrophic forgetting' and lets one model accumulate skills over time. A repo note dated 2026-04-07 says the results used on-policy sampling with per-token forward KL. Thinking Machines' Tinker reimplementation (Qwen3.5-35B-A3B, LoRA rank 64): after tool-use training, SFT changed science accuracy by -9.5 to -17.2 points, while SDFT changed it by -1.2 to +7.3. After a second stage (science), SDFT kept 94-97% of tool-use accuracy at LR 1e-4 or 5e-4 but only 52% at 1e-3. SFT ranged from 101% (LR 5e-4) to 12% (LR 1e-3), so the learning rate still matters. The same cookbook's 'distillation for personalization' recipe: SFT on internal documents degraded instruction following, and on-policy distillation on general prompts recovered IF-eval within about 100 steps. SEAL (MIT 2025; official repo) uses RL to train a model to write its own fine-tuning data ('self-edits'); from memory, the paper reports catastrophic forgetting under repeated sequential self-edits. RL's Razor (Shenfeld, Pari, Agrawal 2025; memory): forgetting tracks the KL divergence between the fine-tuned and base policy on the new task. On-policy RL is implicitly biased toward KL-minimal solutions, so it forgets less than SFT.


**sources:**

- https://github.com/idanshen/Self-Distillation
- https://github.com/thinking-machines-lab/tinker-cookbook/tree/main/tinker_cookbook/recipes/sdft
- https://github.com/thinking-machines-lab/tinker-cookbook/tree/main/tinker_cookbook/recipes/distillation
- https://github.com/Continual-Intelligence/SEAL
- https://arxiv.org/abs/2509.04259

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 6. Repeatedly training a model on its own generated data causes model collapse, unless real data keeps accumulating alongside the synthetic data. So 'dreams' and s...

- **claim:** Repeatedly training a model on its own generated data causes model collapse, unless real data keeps accumulating alongside the synthetic data. So 'dreams' and self-made practice can only be a capped supplement to a permanent archive of real experience.
- **evidence:** Shumailov et al. (2024, Nature 631:755-759; memory): indiscriminate recursive training on model-generated content causes irreversible defects; the tails of the original distribution disappear. Gerstgrasser et al. (2024, 'Is Model Collapse Inevitable?'; memory): when each generation's synthetic data replaces the real data, test error grows. When real and synthetic data accumulate together, test error stays bounded, across language models, diffusion models and VAEs.

**sources:**

- https://doi.org/10.1038/s41586-024-07566-y
- https://arxiv.org/abs/2404.01413

- **source_quality:** memory
- **load_bearing:** True
- **confidence:** high

### 7. Replay in the brain is prioritized by expected usefulness, not just by emotion. The best computational account is utility = gain x need, and changes in reward b...

- **claim:** Replay in the brain is prioritized by expected usefulness, not just by emotion. The best computational account is utility = gain x need, and changes in reward boost reverse replay. Human evidence that sleep preferentially consolidates emotional memories is weak or mixed. Engineered agents already use similar scores (TD-error priority; recency + importance + relevance).

**evidence:**

Mattar and Daw (2018, Nature Neuroscience 21:1609-1617; official code repo exists, formula from memory): each memory's replay priority is the expected value of its backup, gain (policy improvement) x need (expected future visits). The model reproduces forward and reverse replay patterns and reward effects. Ambrose, Pfeiffer and Foster (2016, Neuron 91:1124-1136; memory): reverse replay rose with increased reward and fell with decreased reward, while forward replay did not change. Schaul et al. (2016, ICLR; memory): replay prioritized by TD error beat uniform replay on 41 of 49 Atari games. Generative Agents code (official repo, scratch.py): memory retrieval weights recency, relevance and importance equally (1/1/1), uses recency_decay 0.99, and triggers 'reflection' when accumulated importance reaches 150. Meta-analyses and reviews (Schaefer et al. 2020, Sleep Medicine Reviews; Davidson et al. 2021, Nature and Science of Sleep; memory, medium-low confidence): any selective sleep benefit for emotional over neutral memories is small or inconsistent; tagging by future relevance has somewhat more support.


**sources:**

- https://github.com/marcelomattar/PrioritizedReplay
- https://doi.org/10.1038/s41593-018-0232-z
- https://doi.org/10.1016/j.neuron.2016.07.047
- https://arxiv.org/abs/1511.05952
- https://github.com/joonspk-research/generative_agents/blob/main/reverie/backend_server/persona/memory_structures/scratch.py
- https://doi.org/10.1016/j.smrv.2020.101280

- **source_quality:** memory
- **load_bearing:** False
- **confidence:** medium

### 8. Sleep does two complementary things worth emulating. Active systems consolidation is coordinated replay during non-REM (NREM) sleep that strengthens selected me...

- **claim:** Sleep does two complementary things worth emulating. Active systems consolidation is coordinated replay during non-REM (NREM) sleep that strengthens selected memories and reorganizes them into neocortical schemas. Synaptic homeostasis is net downscaling that renormalizes synapses after a day of potentiation while sparing the strongest ones. SHY is influential but contested, so treat downscaling as an engineering prior, not settled biology.

**evidence:**

Tononi and Cirelli (2014, Neuron 81:12-34; memory): learning while awake causes net synaptic potentiation, and sleep renormalizes synaptic strength. This saves energy and space and improves signal-to-noise, while strongly activated synapses are selectively spared. De Vivo et al. (2017, Science 355:507-510; memory, numbers medium confidence): in mouse motor and sensory cortex, the axon-spine interface was about 18% smaller after sleep than after wake. The decrease was concentrated in small and medium synapses (about 80% of them), and the largest were spared. Diering et al. (2017, Science; memory): Homer1a drives scaling-down of excitatory synapses during sleep. Klinzing, Niethard and Born (2019, Nature Neuroscience; memory): coupling of slow oscillations, spindles and ripples during NREM sleep supports replay-driven systems consolidation, and both processes coexist. Counter-evidence (memory): some synapses grow during sleep after learning (e.g., Yang et al. 2014, Science). Lewis, Knoblich and Poe (2018, TICS; memory) propose that NREM sleep abstracts rules while REM sleep recombines distant associations (creative restructuring). An LLM-native analog is 'sleep-time compute' from Letta and UC Berkeley (official repo): the agent precomputes inferences about stored context offline. From memory, this cut the test-time compute needed for the same accuracy by about 5x on stateful GSM-Symbolic and AIME.


**sources:**

- https://doi.org/10.1016/j.neuron.2013.12.025
- https://doi.org/10.1126/science.aah5982
- https://doi.org/10.1126/science.aai8355
- https://doi.org/10.1038/s41593-019-0467-3
- https://doi.org/10.1016/j.tics.2018.03.009
- https://github.com/letta-ai/sleep-time-compute

- **source_quality:** memory
- **load_bearing:** False
- **confidence:** medium

### 9. Critical periods and declining plasticity both have deep-learning counterparts. Early training sets up structure that later training cannot fully rewire, and ne...

- **claim:** Critical periods and declining plasticity both have deep-learning counterparts. Early training sets up structure that later training cannot fully rewire, and networks trained continually lose plasticity unless variability is injected. This justifies decaying update size with age, but with a plasticity floor, periodic refresh mechanisms, and deliberate reopening.

**evidence:**

Hensch (2005, Nature Reviews Neuroscience 6:877-888; memory): a critical period opens when parvalbumin GABAergic inhibition matures and closes through molecular brakes (perineuronal nets, myelin/Nogo-receptor signalling, Lynx1). Removing the brakes can reopen plasticity in adults. Achille, Rovere and Soatto (ICLR 2019; memory): a deficit such as blurred images early in training permanently impairs final performance even after it is removed, while the same deficit introduced later is harmless. Fisher information rises and then falls early in training. Kleinman, Achille and Soatto (ICLR 2024; memory): critical periods emerge even in deep linear networks, depending on depth and the structure of the data. Dohare et al. (2024, Nature 632:768-774; abstract in official repo): 'standard deep-learning methods gradually lose plasticity in continual-learning settings until they learn no better than a shallow network'. Plasticity is maintained only by algorithms that inject diversity, such as continual backprop, which reinitializes a small fraction of less-used units. Ash and Adams (NeurIPS 2020; official repo): warm-starting each time new data is added hurts. Their 'shrink-perturb' initialization (e.g., shrink 0.4, noise 0.1) sits between warm start and random initialization.


**sources:**

- https://doi.org/10.1038/nrn1787
- https://arxiv.org/abs/1711.08856
- https://arxiv.org/abs/2308.12221
- https://github.com/shibhansh/loss-of-plasticity
- https://www.nature.com/articles/s41586-024-07711-7
- https://github.com/JordanAsh/warm_start

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 10. Character should settle gradually, and nightly self-training is the main threat to it. Narrow fine-tuning can shift an LLM's persona broadly. Such shifts can be...

- **claim:** Character should settle gradually, and nightly self-training is the main threat to it. Narrow fine-tuning can shift an LLM's persona broadly. Such shifts can be measured along 'persona vectors', and training data can be screened before training.

**evidence:**

Roberts and DelVecchio (2000, Psychological Bulletin 126:3-25; memory): rank-order consistency of personality rises from about .31 in childhood to .54 in college and .64 at age 30, then plateaus near .74 at ages 50-70 (with the test-retest interval held near 6.7 years). Emergent Misalignment (Betley et al. 2025; official repo): fine-tuning on a narrow dataset of insecure code, and even on an 'evil numbers' dataset, produced broadly misaligned answers to unrelated questions. This was seen in GPT-4o/GPT-4.1 and in open models such as Qwen2.5-Coder-32B-Instruct. Persona Vectors (Chen et al., Anthropic 2025; official repo): extracts trait directions (e.g., evil, sycophancy, hallucination) from contrasting system prompts. It supports steering at inference time, 'preventative' steering during training, and projecting training datasets onto trait vectors to flag data that would shift traits.


**sources:**

- https://doi.org/10.1037/0033-2909.126.1.3
- https://github.com/emergent-misalignment/emergent-misalignment
- https://arxiv.org/abs/2502.17424
- https://github.com/safety-research/persona_vectors
- https://arxiv.org/abs/2507.21509

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 11. Developmental robotics supplies a good engine for self-directed growth: intrinsic motivation by learning progress (practice what you are improving at fastest, n...

- **claim:** Developmental robotics supplies a good engine for self-directed growth: intrinsic motivation by learning progress (practice what you are improving at fastest, not what is easiest or hardest), and a childhood that explores broadly before it exploits. Stage-like trajectories can emerge from this instead of being hard-coded. Work from 2025 shows that LLM agents can estimate their own learning progress over goals stated in language.

**evidence:**

Oudeyer, Kaplan and Hafner (2007, IEEE Transactions on Evolutionary Computation 11:265-286; memory): Intelligent Adaptive Curiosity maximizes learning progress. In the Playground experiment, a robot organized its own developmental sequence, from body babbling to focused interaction with objects and with others. Cangelosi and Schlesinger (2015, MIT Press; memory) synthesize the principles of developmental robotics: embodiment, intrinsic motivation, staged learning and social learning. Gopnik (2020, Phil. Trans. R. Soc. B 375:20190502; memory): childhood is a protected period of broad, high-'temperature' exploration followed by narrower exploitation, likened to simulated annealing. MAGELLAN (Gaven, ..., Oudeyer 2025; official repo): a metacognitive module lets an LLM agent predict its own competence and learning progress online, generalizing across semantically related goals to decide what to learn next. Voyager (official repo) combines an automatic curriculum, a growing skill library of executable code, and self-verification. It found 3.3x more unique items and travelled 2.3x farther than earlier methods, and storing skills as code 'alleviates catastrophic forgetting' without fine-tuning.


**sources:**

- https://doi.org/10.1109/TEVC.2006.890271
- https://mitpress.mit.edu/9780262028011/developmental-robotics/
- https://doi.org/10.1098/rstb.2019.0502
- https://github.com/flowersteam/MAGELLAN
- https://github.com/MineDojo/Voyager

- **source_quality:** primary
- **load_bearing:** False
- **confidence:** medium

### 12. Learning language from scratch on child-scale data produces weak models, and 'developmentally inspired' curricula have mostly not helped. Pretrained multimodal ...


**claim:**

Learning language from scratch on child-scale data produces weak models, and 'developmentally inspired' curricula have mostly not helped. Pretrained multimodal LLMs are also developmentally inverted: strong at high-level reasoning, weak at the core knowledge infants have. So a Gestalt built on a pretrained LLM cannot honestly re-live language development. Its growing up must be about autobiography, environment-specific competence, self-knowledge, character and earned autonomy, with true from-scratch learning confined to small modules.


**evidence:**

BabyLM site (official, checked 2026-12-02): BabyLM 4 runs at EMNLP 2026 (Budapest, Oct 24-29). It has a 100M-word Strict dataset, a 10M-word Strict-Small dataset and a new MultiLingual track, with at most 10 training epochs. The Interaction and Multimodal tracks were folded into Strict, where teacher-model feedback and image-text pairs are now allowed. The site notes that Chinchilla saw more than 10,000 words for every word a 13-year-old has heard. BabyLM 2026 evaluation repo: a GPT-2 trained on the 100M-word Strict data scores BLiMP 74.7, EWoK 54.4 (near the 50% chance level), entity tracking 16.9 and GlobalPIQA 36.6. The baseline trained with teacher interaction is no better (BLiMP 72.9, EWoK 54.2). Titles from the 2025 workshop include 'Dialogue Is Not Enough to Make a Communicative BabyLM (But Neither Is Developmentally Inspired Reinforcement Learning)' and 'LLMs and Children Have Different Learning Trajectories in Determiner Acquisition'. 2023 findings (memory): curriculum-learning attempts made up a large share of submissions and were largely unsuccessful. CoreCognition (ICML 2025; official repo): across 230 models and 12 core-knowledge concepts, multimodal LLMs underperform on low-level abilities, scale poorly or not at all on them compared with high-level abilities, and rely on shortcuts. Vong et al. (2024, Science; official repo, numbers from memory): a contrastive model trained on about 61 hours of one child's head-camera video learned many word-to-referent mappings. This shows genuine from-scratch learning is feasible for small modules that ground perception.


**sources:**

- https://raw.githubusercontent.com/babylm/babylm.github.io/main/index.html
- https://babylm.github.io/papers.html
- https://github.com/babylm-org/babylm-eval
- https://aclanthology.org/2023.conll-babylm.1/
- https://github.com/williamium3000/core-knowledge
- https://github.com/wkvong/multimodal-baby
- https://github.com/alvinwmtan/dev-bench

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 13. Literally growing a model's capacity (Net2Net, progressive networks, HyperCloning, depth stacking) is a pretraining-scale technique, not a homelab one, and LoRA...

- **claim:** Literally growing a model's capacity (Net2Net, progressive networks, HyperCloning, depth stacking) is a pretraining-scale technique, not a homelab one, and LoRA adapters are tied to their base weights. A growth spurt for Gestalt therefore means a base-model swap. Identity is carried by model-agnostic assets (episodic archive, self-model, skill library, replay corpus) and re-distilled adapters, and some behavioral quirks will not transfer.

**evidence:**

Stacking Your Transformers (NeurIPS 2024 spotlight; official repo): the depthwise stacking operator G_stack reaches the same loss as a conventionally trained 7B model (300B tokens) using 194B tokens, a 54.6% FLOPs saving. Its experiments go up to 7B parameters and 750B tokens. HyperCloning (Apple 2024; official repo): clones a small pretrained LLM into one with twice the embedding and FFN width while preserving its function, for the OPT, Pythia, OLMo, Gemma and Llama families. Further training follows, and the README warns the output 'may not be perfectly aligned'. Knowledge Inheritance (NAACL 2022; official repo) distills small pretrained LMs into larger ones during pretraining, using about 3.4B tokens per domain. Net2Net (ICLR 2016) and Progressive Neural Networks (2016) (memory): Net2Net widens or deepens a network while preserving its function. Progressive networks add a new column per task with lateral connections, which avoids forgetting but grows parameters linearly. Weak-to-strong generalization (OpenAI 2023; official repo, claim from memory): strong students fine-tuned on a weak teacher's labels outperform the teacher, so students do not faithfully copy the teacher's errors.


**sources:**

- https://github.com/tongxuluo/prts
- https://github.com/apple/ml-hypercloning
- https://github.com/thunlp/Knowledge-Inheritance
- https://arxiv.org/abs/1511.05641
- https://arxiv.org/abs/1606.04671
- https://github.com/openai/weak-to-strong

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 14. Milestone tests exist for each target capacity, but static versions are contaminated and brittle. LLMs pass classic false-belief and planning tasks, then collap...

- **claim:** Milestone tests exist for each target capacity, but static versions are contaminated and brittle. LLMs pass classic false-belief and planning tasks, then collapse under trivial perturbations, renamed objects or consistency requirements. Usable stage gates must be generated procedurally, kept private, include control conditions, and check consistency across variants.

**evidence:**

Kosinski (2024, PNAS; memory): 40 false-belief tasks, each with a false-belief scenario, three true-belief controls and reversed versions; a model must get all eight right to pass a task. GPT-4 (June 2023) solved 75%, comparable to 6-year-olds. Ullman (2023; memory): trivial alterations that keep the theory-of-mind logic intact flip LLM answers. Strachan et al. (2024, Nature Human Behaviour; memory): compared with about 1,900 humans, GPT-4 matched or beat them on false belief, indirect requests and misdirection, but failed on faux pas. FANToM (official repo; 2024-era models, possibly stale): on conversations with information asymmetry, humans score 87.5 on the strict 'All' metric versus 2.0 for GPT-4o. A control task without false belief is much easier, and the authors require checking performance on it. ExploreToM (ICLR 2025; official repo): an adversarial story generator driven by A* search. To test a new model, the authors say to 'run this code and NOT simply evaluate on the data sample' (from memory: GPT-4o 9% and Llama-3.1-70B 0% on generated data). PlanBench leaderboard (official repo; early-2025 models): GPT-4o scores 35.5% on Blocksworld but 0% on Mystery Blocksworld (the same problems with obfuscated names). o1-preview drops from 97.8% to 52.8% (37.3% with randomized names), and DeepSeek R1 from 99.1% to 43.3% (25.8%). SAD (official repo): 16 situational-awareness tasks, including SELF-RECOGNITION-WHO/GROUPS and INTROSPECT-COUNT-TOKENS/PREDICT-WORDS/RULES. Its data is kept zip-encrypted with a canary string to avoid training contamination. LongMemEval (ICLR 2025; official repo): 500 questions on information extraction, multi-session reasoning, knowledge updates, temporal reasoning and abstention. LongMemEval-V2 (May 2026): 451 questions on static state recall, dynamic state tracking, workflow knowledge, environment gotchas and premise awareness, over long agent trajectories. AbstentionBench (Meta 2025; official repo): across 20 datasets, model scale has almost no effect on abstention, and reasoning fine-tuning hurts it. Introspection (memory): Anthropic's 2025 concept-injection study found the best Claude models detect injected concepts only about 20% of the time. Binder et al. (2024) found that fine-tuned models predict their own behavior better than other models can, but only on simple tasks.


**sources:**

- https://doi.org/10.1073/pnas.2405460121
- https://arxiv.org/abs/2302.08399
- https://doi.org/10.1038/s41562-024-01882-z
- https://github.com/skywalker023/fantom
- https://github.com/facebookresearch/ExploreToM
- https://github.com/karthikv792/LLMs-Planning
- https://github.com/LRudL/sad
- https://github.com/xiaowu0162/LongMemEval
- https://github.com/xiaowu0162/LongMemEval-V2
- https://github.com/facebookresearch/AbstentionBench
- https://transformer-circuits.pub/2025/introspection/index.html
- https://github.com/felixbinder/introspection_self_prediction

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 15. Adjacent to this topic but load-bearing for the nightly-LoRA plan: current Ollama no longer accepts LoRA adapters. From v0.34.1 onward, 'ollama create' rejects ...

- **claim:** Adjacent to this topic but load-bearing for the nightly-LoRA plan: current Ollama no longer accepts LoRA adapters. From v0.34.1 onward, 'ollama create' rejects adapters with the error 'LoRA adapters are no longer supported'; v0.34.0 still accepted one adapter. llama.cpp's llama-server does support multiple LoRA adapters, with per-request scaling and hot-swapping at runtime.

**evidence:**

ollama/ollama server/create.go on main (checked 2026-12-02) and at tags v0.34.1, v0.35.0 and v0.40.0 defines errAdaptersUnsupported = 'LoRA adapters are no longer supported'. Create requests that include adapters get HTTP 400, and GGUF files whose kind is 'adapter' are refused. Tag v0.34.0 instead had errOnlyOneAdapterSupported and merged adapter layers into the model. The current Modelfile reference no longer lists ADAPTER, though the parser still recognizes the keyword. llama.cpp tools/server README documents: '--lora FNAME' (comma-separated for several adapters), '--lora-scaled FNAME:SCALE', '--lora-init-without-apply', GET/POST /lora-adapters to set global scales, and a per-request 'lora' field with id and scale. Requests with different LoRA configurations are not batched together.


**sources:**

- https://github.com/ollama/ollama/blob/main/server/create.go
- https://raw.githubusercontent.com/ollama/ollama/v0.34.0/server/create.go
- https://raw.githubusercontent.com/ollama/ollama/v0.34.1/server/create.go
- https://github.com/ollama/ollama/blob/main/docs/modelfile.mdx
- https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high


## design_implications

- Adopt an explicit CLS division of labour. The hippocampus (Postgres + pgvector, optionally with a HippoRAG-2-style entity graph) stores every episode and fact immediately. The prefrontal LLM's weights learn only skills, routines, phrasing, preferences and stable schemas. Never use SFT to write a single new fact into the weights. A fact becomes eligible for weight consolidation only after it has been retrieved or confirmed across several nights and fits existing schemas (low surprise under the current model). Track each memory's consolidation state: new, replayed N times, consolidated, archived.
- The nightly sleep cycle has seven ordered phases. The default-mode-network container runs it, and the brainstem schedules the GPU time. (1) Sleep pressure: trigger on accumulated salience-weighted novelty (Generative Agents uses an importance sum of 150) or in a fixed low-load window. (2) Selection: priority = surprise (cerebellum prediction error) x need (goal relevance or expected recurrence, from prefrontal and basal ganglia) x (1 + capped amygdala salience). Always add a stratified uniform sample of older real episodes so new material is interleaved with old. (3) Text consolidation, in the style of sleep-time compute: merge episodes into semantic notes, update the self-model and skill library, and resolve contradictions. (4) Weight consolidation by on-policy self-distillation, SDFT-style: the teacher is the model with retrieved memories, demonstrations or hints in context; the student is the same model without them. Use LoRA with a conservative learning rate, optionally plus RL on verifiable practice, then a short on-policy distillation pass from the pre-sleep model on general prompts to restore instruction following. (5) REM-like dreams and play: recombine distant memories and generate practice tasks with programmatic verifiers, chosen by learning progress. (6) SHY-like downscaling: slightly shrink the cumulative adapter deltas, prune the smallest-magnitude components, and decay low-value episodic traces while protecting high-importance ones. (7) Wake gate: run regression, persona-drift and safety probes against yesterday's adapter, and roll back automatically if anything fails.
- Data hygiene against model collapse. Keep the raw experience archive forever: accumulate, never replace. Cap self-generated (dream and practice) data at a minority of each night's training mix, for example 30-50% at most at first, then tune. Always mix it with real episodes and a frozen general-capability anchor set. Start with roughly 25-50% of each batch drawn from older real data. This ratio is a heuristic extrapolated from continual-pretraining work and must be tuned against Gestalt's own regression suite.
- Plasticity schedule by age, where age = the number of successful consolidation nights. Decay the LoRA learning rate and maximum update norm per stage (e.g., 1.0, then 0.5, 0.25 and 0.1 of the base value), with a floor. Every N nights, freeze or merge the mature adapter into a snapshot and start a fresh low-rank adapter; this keeps plasticity, in the spirit of continual backprop and shrink-perturb. Reopen the critical period only on explicit events (base-model swap, major environment change, user approval), for a bounded number of nights. Protect the infant period with clean, diverse data, because early imprinting persists. Keep everything re-derivable from logs, so Gestalt can be re-raised if early development goes wrong.
- Trait stability. Keep an explicit trait vector in the self-model, updated by an exponential moving average whose step size shrinks with age. Set a stage-gate target for the test-retest correlation of trait measurements over ~30-night windows, rising from ~0.3 (infant) to ~0.7 (adult) to mirror human rank-order consistency. On an HF-format copy of the base model, compute persona-vector projections for each night's training data and for the trained adapter. Drop samples that push unwanted traits (sycophancy, hallucination, 'evil'), and reject adapters whose behavioral persona evals drift beyond set bounds.
- Stage gates unlock autonomy, not raw IQ. Infant: observe, log and talk, no actions. Toddler: propose actions that the user approves. Child: act inside a sandbox VM with automatic rollback. Adolescent: act on the homelab with guardrails and rate limits. Adult: autonomous within policy, with self-modification allowed and automatic rollback. Each promotion needs a test battery that is generated fresh for every attempt and never trained on (tagged no-train in the hippocampus and stored encrypted, as SAD does). The battery includes control conditions and must be passed consistently across paraphrases, obfuscations and seeds.
- Concrete gate battery. Memory: LongMemEval-style questions over Gestalt's own logs (extraction, multi-session, temporal, updates, abstention), plus LongMemEval-V2-style environment competence over homelab trajectories (static state, dynamic state, workflows, gotchas, premise awareness). Metacognition: calibration (Brier score or ECE) of its own confidence and of the cerebellum's telemetry forecasts, abstention on underspecified requests, and predicting its own answer before answering. Theory of mind: Kosinski-style eight-scenario sets with true-belief controls, ExploreToM-generated stories, FANToM-like multi-party information asymmetry with control tasks, and Ullman-style perturbations. Planning: Blocksworld plus Mystery and randomized-name variants, and homelab change plans validated in a simulator. Self-recognition: tell its own past outputs from other models'; recognize its own host's telemetry signature against another machine's (an interoceptive mirror test); and answer SAD-style situational-awareness questions.
- Be honest about what growing up means for Gestalt. It starts with an adult-level language cortex and no autobiography. It grows by accumulating an autobiography (episodic memory), environment competence (skills, workflows, gotchas), calibrated self-knowledge, a settled character, relationships and earned trust. Put genuine from-scratch developmental learning into small modules: a cerebellum forward model of host telemetry, an amygdala salience classifier, basal-ganglia value and action heads, and later vision and hearing grounding. There, real learning curves and critical periods can be observed and plotted.
- Growth-spurt protocol: treat a base-model upgrade as a brain transplant with memories intact. Keep the model-agnostic assets: raw archive, self-model, skill library, identity-probe set and replay corpus. Re-embed the hippocampus if the embedding model changes. Train a fresh adapter on the new base with SDFT over the replay corpus, plus on-policy distillation from the old model on the identity probes. Run identity-continuity tests: autobiographical recall, preference stability, self-description, and blind A/B tests by the user. Temporarily reopen plasticity, then let it decay again. Do not attempt Net2Net, HyperCloning or stacking at homelab scale.
- Serving. Ollama v0.34.1 and later rejects LoRA adapters, so there are three options. Serve the prefrontal model with llama.cpp's llama-server, which supports multiple adapters, hot-swapping via /lora-adapters, and per-request scaling for A/B tests and gradual roll-in of a new night's adapter. Or use vLLM's LoRA support. Or merge each night's adapter, convert to GGUF and requantize, at a disk and time cost every night. Training and persona-vector analysis need an HF-format (safetensors) copy of the base. The brainstem should own an adapter registry with lineage and rollback.
- Infant phase on CPU: run the hippocampus, text consolidation, the gate battery and the small from-scratch modules, and skip or minimize nightly weight training. Its adapters will not transfer to the future GPU base model, but its memories, self-model, skill library and test suites will. The infant phase therefore doubles as data collection and as a way to build up the test suites.

## open_questions

- What replay ratio, learning rate, rank and step count keep nightly LoRA or SDFT stable on 8-32B quantized base models when each night brings only tens of thousands of tokens of new experience? Published ratios come from continual pretraining on far larger datasets, so this needs Gestalt-specific ablations against its regression suite.
- Does SDFT or on-policy distillation work with QLoRA on 4-bit bases and with long-thinking models? The Tinker recipe notes that SDFT 'is likely to work poorly out of the box with Qwen3.5/3.6 long-thinking models unless the SFT demonstrations are regenerated'.
- How strongly should amygdala salience weight replay, given weak human evidence for emotional prioritization during sleep? And how should rumination-like loops, where negative events are replayed over and over, be prevented?
- How should age and minimum stage durations be defined: by nights, by consolidated episodes, or by competence? Should the user declare stages, or should they emerge from learning-progress curves?
- Which traits should persona vectors monitor, and how should they be computed for the deployed quantized GGUF model as opposed to the HF copy? Persona vectors are model-specific, so how can character be compared across a base-model swap: by behavioral probes only?
- What counts as identity continuity across a growth spurt, who judges it (blind tests by the user?), and how much change is acceptable?
- Can single-user theory-of-mind and self-recognition tests that resist contamination be meaningful without human baselines? Should Gestalt see the items it failed after a failed gate, given the risk of teaching to the test?
- Ollama's LoRA removal: check the v0.34.1 release notes to see whether models created earlier with adapters still run and whether support might return. The serving stack should be decided before the nightly pipeline is built.
- Will continual-learning architectures reach runtimes like llama.cpp or Ollama? This includes memory layers with sparse memory fine-tuning, Google's Nested Learning/HOPE, and Titans; all are known only from memory here. If they arrive, weights could safely hold facts and the CLS split would shift.
- Staleness: the FANToM, PlanBench, Kosinski and Strachan results reflect models from 2023 to early 2025. Newer reasoning models may score higher; the methodological lessons (controls, obfuscation, generators) still hold.
- Verification gap: the shared web-search budget was used up, and the network policy blocked arxiv.org, nature.com, PubMed/PMC, OpenReview, ACL Anthology, Hugging Face and lab blogs (only raw.githubusercontent.com was reachable). Numbers taken from memory should be re-checked when those hosts are allowed. Examples: the sparse memory fine-tuning drops of 89%, 71% and 11%; De Vivo's 18%; Roberts and DelVecchio's .31 to .74; Kosinski's 75%; ExploreToM's 0% and 9%; introspection at about 20%; Ibrahim's 5-25% replay.

