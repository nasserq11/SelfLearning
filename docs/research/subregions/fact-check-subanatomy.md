# Combined brief: Internal subdivisions of brain regions, their computational roles, and which are worth building as software sub-units. Adversarial fact-check as of 2026-12-02. Software claims were checked against primary GitHub sources. Neuroscience claims were checked from memory only, because arxiv.org and docs.vllm.ai were unreachable and the shared web-search budget was already used up.

## topic

Internal subdivisions of brain regions, their computational roles, and which are worth building as software sub-units. Adversarial fact-check as of 2026-12-02. Software claims were checked against primary GitHub sources. Neuroscience claims were checked from memory only, because arxiv.org and docs.vllm.ai were unreachable and the shared web-search budget was already used up.

## verdicts

### 1. 1. Hippocampal subfields map onto memory operations that can each be built: EC input, DG pattern separation, CA3 pattern completion, CA1 match/mismatch novelty,...

- **claim:** 1. Hippocampal subfields map onto memory operations that can each be built: EC input, DG pattern separation, CA3 pattern completion, CA1 match/mismatch novelty, and subiculum output (including novelty to dopamine). The trisynaptic path learns episodes and the direct EC-CA1 path learns statistics. Current LLM-memory systems already implement several of these.
- **verdict:** corrected

**corrected_claim:**

As a modelling decomposition this is broadly right, with seven corrections. (a) EC is the cortical interface, not just 'input': MEC carries spatial and path-integration signals, LEC carries item, context and elapsed-time signals. That supports a time/context-stamp sub-unit. (b) DG separation is best shown in rodents. Human high-resolution fMRI can only resolve a combined DG/CA3 region, and CA3 itself separates when inputs change a lot. (c) CA3 recurrent completion is textbook. (d) CA1 as a match/mismatch comparator is supported but not settled. (e) Output leaves through both the subiculum and direct CA1-to-deep-EC projections. The subiculum -> NAc -> VP -> VTA loop is one novelty route. The locus coeruleus is a second dopamine source that makes memories last. (f) 'TSP learns episodes, monosynaptic EC-CA1 learns statistics' is an influential model (Schapiro 2017; Sucevic & Schapiro 2023) with only indirect empirical support. (g) LLM-memory systems cover only part of this. HippoRAG/HippoRAG 2 do indexing plus Personalized PageRank spreading, which acts like completion. EM-LLM does surprise-based event segmentation plus retrieval by temporal contiguity. No verified system builds an explicit DG-like orthogonalizing write or a CA1-like comparator. Mem0, a leading memory library, dropped write-time UPDATE/DELETE in April 2026: it now only adds memories and merges at retrieval time. HippoRAG v1 is superseded by HippoRAG 2 (ICML 2025).


**evidence:**

FETCHED (primary, GitHub, 2026-12-02):
- EM-LLM README: ICLR 2025. Events are segmented 'using a combination of Bayesian surprise and graph-theoretic boundary refinement in an online fashion'. Retrieval combines 'similarity-based and temporally contiguous retrieval'. It retrieves across 10M tokens and beats InfLLM and RAG (the README gives no numbers).
- HippoRAG README: lists NeurIPS'24 and HippoRAG 2 ('From RAG to Memory: Non-Parametric Continual Learning for Large Language Models', ICML'25). HippoRAG 2 improves 'associativity (multi-hop retrieval) and sense-making' 'without sacrificing their performance on simpler tasks'.
- Neither the main nor the legacy HippoRAG README contains the 'up to 20%' or '10-30x cheaper' figures or the brain mapping. Those are in the arXiv paper, which was unreachable. From memory, the abstract reports up to 20% gains and IRCoT-level performance at 10-30x lower cost and 6-13x faster. The mapping is LLM = neocortex, KG = hippocampal index, retrieval encoders = parahippocampal regions, PPR = pattern completion.
- Mem0 README: the April 2026 algorithm is 'Single-pass ADD-only extraction -- one LLM call, no UPDATE/DELETE' and 'Memories accumulate; nothing is overwritten'. Retrieval fuses semantic, BM25 and entity signals and adds temporal reasoning. Its scores are vendor-reported for the managed platform.

MEMORY (not re-fetched):
- Schapiro et al. 2017 Phil Trans R Soc B 372:20160049 (C-HORSE model).
- Sucevic & Schapiro 2023 eLife 12:e77185.
- Lisman & Grace 2005 Neuron 46:703.
- LC as a dopamine source for the hippocampus: Takeuchi et al. 2016 Nature 537:357; Kempadoo et al. 2016 PNAS 113:14835.
- Duncan et al. 2012 Hippocampus 22:389.
- Bakker et al. 2008 Science 319:1640: human separation signals are for combined CA3/DG.
- Leutgeb et al. 2007 Science 315:961; Neunuebel & Knierim 2014 Neuron 81:416.
- Tsao et al. 2018 Nature 561:57: LEC encodes time.
- Whittington, Warren & Behrens 2022 ICLR.

load_bearing=true. source_quality: primary for software, memory for neuroscience.


**sources:**

- https://github.com/em-llm/EM-LLM-model
- https://github.com/OSU-NLP-Group/HippoRAG
- https://github.com/OSU-NLP-Group/HippoRAG/tree/legacy
- https://github.com/mem0ai/mem0
- https://pmc.ncbi.nlm.nih.gov/articles/PMC5124075 (researcher's; not re-fetched)
- https://elifesciences.org/articles/77185 (not re-fetched)
- https://arxiv.org/abs/2405.14831 (unreachable in this session)
- https://arxiv.org/abs/2407.09450 (unreachable)
- https://arxiv.org/abs/2502.14802 (HippoRAG 2 paper; memory)
- memory: Takeuchi et al. 2016 Nature 537:357; Kempadoo et al. 2016 PNAS 113:14835; Bakker et al. 2008 Science 319:1640; Neunuebel & Knierim 2014 Neuron 81:416; Tsao et al. 2018 Nature 561:57


### 2. 2. Basal-ganglia sub-units have the most mature software models of any region: D1 Go / D2 NoGo opponent learning from dopamine, GPi/SNr disinhibition gate, STN ...

- **claim:** 2. Basal-ganglia sub-units have the most mature software models of any region: D1 Go / D2 NoGo opponent learning from dopamine, GPi/SNr disinhibition gate, STN brake under conflict, dopamine RPE as the teaching signal, BG gating of PFC working memory, and uncertainty-arbitrated goal-directed vs habit control.
- **verdict:** corrected

**corrected_claim:**

Basal-ganglia sub-units are among the best-developed computational models. Cerebellar adaptive-filter models are about as mature, so 'most mature of any region' is a judgment call. Well supported:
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


**evidence:**

FETCHED (primary): Nengo tags on GitHub show v4.1.0 on May 29 2025 and v4.0.0 on Nov 17 2023. The v3.0.0 docs the researcher cited date from Nov 19 2019, so they are stale, though the Gurney-based BasalGanglia network still ships (memory).

MEMORY (not re-fetched; eLife, PMC and PubMed not reachable within the session's limits):
- Frank, Seeberger & O'Reilly 2004 Science 306:1940; Jaskir & Frank 2023 eLife 12:e85107; Gurney, Prescott & Redgrave 2001 Biol Cybern 84:401/411; Eliasmith et al. 2012 Science 338:1202.
- STN: Frank 2006 Neural Netw 19:1120; Frank et al. 2007 Science 318:1309 (STN DBS made high-conflict choices impulsive); Cavanagh et al. 2011 Nat Neurosci 14:1462; Zavala et al. 2014 J Neurosci 34:7322 and Herz et al. 2016 Curr Biol 26:916 (human STN LFP tracks conflict and decision threshold).
- Cui et al. 2013 Nature 494:238 (D1 and D2 co-activation); Mallet et al. 2016 Neuron 89:308 (arkypallidal stop signal).
- O'Reilly & Frank 2006 Neural Comput 18:283; Daw, Niv & Dayan 2005 Nat Neurosci 8:1704; Lee, Shimojo & O'Doherty 2014 Neuron 81:687; Miller, Shenhav & Ludvig 2019 Psychol Rev 126:292; O'Doherty et al. 2004 Science 304:452 (ventral striatum = critic, dorsal = actor; confirmed).
- Dopamine: Jeong et al. 2022 Science 378:eabq6740 (ANCCR); Coddington, Lindo & Dudman 2023 Nature 614:294; Dabney et al. 2020 Nature 577:671; Masset et al. 2025 Nature and Sousa et al. 2025 Nature (multi-timescale and multidimensional distributional dopamine).

The eLife reviewed preprint 98666 was not opened, so the 'failed replication' sub-claim is unverified.

load_bearing=true. source_quality: primary for Nengo version, memory otherwise.


**sources:**

- https://github.com/nengo/nengo/tags
- https://elifesciences.org/articles/85107 (not re-fetched)
- https://ski.clps.brown.edu/papers/Frank06.pdf (not re-fetched)
- https://pmc.ncbi.nlm.nih.gov/articles/PMC3394226 (not re-fetched)
- https://elifesciences.org/reviewed-preprints/98666 (not opened)
- https://sites.socsci.uci.edu/~lpearl/courses/readings/DawEtAl2005.pdf (not re-fetched)
- memory: Cui et al. 2013 Nature 494:238; Mallet et al. 2016 Neuron 89:308; Zavala et al. 2014 J Neurosci 34:7322; Herz et al. 2016 Curr Biol 26:916; Frank et al. 2007 Science 318:1309; Coddington et al. 2023 Nature 614:294; Dabney et al. 2020 Nature 577:671; Masset et al. 2025 Nature; Sousa et al. 2025 Nature; Miller et al. 2019 Psychol Rev 126:292; Lee et al. 2014 Neuron 81:687


### 3. 3. The cerebellum is best modeled as thousands of parallel supervised-learning modules (microzones), each predicting or correcting one quantity from its own cli...

- **claim:** 3. The cerebellum is best modeled as thousands of parallel supervised-learning modules (microzones), each predicting or correcting one quantity from its own climbing-fibre error signal. Climbing fibres also carry reward-prediction signals, and models show the cerebellum can predict the cortex's future feedback so cortical learning goes faster.
- **verdict:** confirmed

**corrected_claim:**

Confirmed as the dominant framework: a growable bank of small supervised predictors (modules/microzones), each with its own teaching-signal stream. Four refinements:
(a) Climbing-fibre signals carry several things at once: errors, reward expectation or omission, salient events, and sometimes predictive signals. Reward signals are concentrated in some regions, such as the lateral hemispheres. So the per-module 'error' channel should be a general teaching-signal channel.
(b) Learning happens at several plasticity sites, including the deep nuclei. This gives fast and slow components that explain savings.
(c) Microzones come in 'upbound' and 'downbound' types with opposite default firing and plasticity.
(d) Cerebellar functional boundaries in humans do not follow the lobules. Which quantity each module predicts should be assigned by need, not copied from anatomy.
The idea that the cerebellum predicts the cortex's future feedback (Boven et al. 2023) is a computational proposal descended from synthetic gradients (Jaderberg et al. 2017). Synthetic gradients never became standard deep-learning practice, so treat it as speculative for LLM training.


**evidence:**

MEMORY (not re-fetched; PMC and UCL Discovery not reachable within the session's limits):
- Raymond & Medina 2018 Annu Rev Neurosci 41:233.
- Apps et al. 2018 Cerebellum 17:654: consensus that modules are the operational units, with microzones as subunits.
- Kostadinov & Hausser 2022 Neuron 110:1290.
- Heffley & Hull 2019 eLife and Kostadinov et al. 2019 Nat Neurosci 22:950: predictive and reactive reward signals in climbing fibres.
- Gao, van Beugen & De Zeeuw 2012 Nat Rev Neurosci 13:619: distributed synergistic plasticity.
- De Zeeuw 2021 Nat Rev Neurosci 22:92: upbound and downbound microzones.
- King et al. 2019 Nat Neurosci 22:1371: functional boundaries differ from lobular ones.
- Boven et al. 2023 Nat Commun 14:51, preceded by Pemberton et al. 2021 NeurIPS (cortico-cerebellar networks as decoupled neural interfaces).
- Smith, Ghazizadeh & Shadmehr 2006 PLoS Biol 4:e179: two-timescale adaptation.

No evidence found against the per-module supervised framing. The exact 'several thousand microzones' figure was not re-verified.

load_bearing=true (it justifies a bank of per-target predictors). source_quality: memory.


**sources:**

- https://pmc.ncbi.nlm.nih.gov/articles/PMC6056176 (researcher's; not re-fetched)
- https://pmc.ncbi.nlm.nih.gov/articles/PMC6132822 (not re-fetched)
- https://discovery.ucl.ac.uk/10150153/1/KostadinovHausser_Perspective_deposit.pdf (not re-fetched)
- https://pmc.ncbi.nlm.nih.gov/articles/PMC9813152 (not re-fetched)
- memory: Kostadinov et al. 2019 Nat Neurosci 22:950; Heffley & Hull 2019 eLife; Gao et al. 2012 Nat Rev Neurosci 13:619; De Zeeuw 2021 Nat Rev Neurosci 22:92; King et al. 2019 Nat Neurosci 22:1371; Jaderberg et al. 2017 ICML (synthetic gradients)


### 4. 4. Thalamic subdivisions give the global workspace a principled inner structure: first-order relays, TRN as a PFC-biased inhibitory gain gate, pulvinar synchron...

- **claim:** 4. Thalamic subdivisions give the global workspace a principled inner structure: first-order relays, TRN as a PFC-biased inhibitory gain gate, pulvinar synchronizing cortical areas, MD holding relevant PFC context, and intralaminar/medial nuclei gating conscious access. GWT puts the workspace itself in frontoparietal cortex.
- **verdict:** corrected

**corrected_claim:**

A useful functional decomposition, with corrections:
- First-order relays carry driver input: LGN and MGN, plus VA/VL for basal-ganglia and cerebellar output.
- TRN is an inhibitory gain gate, but in mice the PFC biases it mainly indirectly, through a striatum -> GPe -> TRN (basal-ganglia) route (Nakajima, Schmitt & Halassa 2019). The gate's per-channel gain should therefore be set by the attention and basal-ganglia sub-units, not by the PFC directly.
- Halassa et al. 2014 is about state-dependent TRN subnetworks (sensory vs limbic; sleep spindles vs arousal), not about PFC control.
- The pulvinar has causal evidence, not only correlational. Inactivation reduces V4 responses, attention effects and cortical synchrony (Zhou, Schafer & Desimone 2016), and pulvinar gates V1 (Purushothaman et al. 2012).
- MD amplifies task-relevant PFC connectivity (Schmitt et al. 2017) and suppresses irrelevant context so the system can switch (Rikhye et al. 2018).
- Central-lateral/intralaminar and medial nuclei regulate arousal and conscious access: Redinbaugh et al. 2020 in macaques, and Fang et al. 2025 in a small human sample (Science vol 388, issue 6742; '6742' is the issue number).
- 'Workspace in frontoparietal cortex' is Dehaene's Global Neuronal Workspace specifically. Its key 'ignition' predictions partly failed in the 2025 Cogitate adversarial test. Ignition and broadcast in Gestalt are therefore an engineering choice, not a validated brain mechanism.


**evidence:**

MEMORY (not re-fetched; nature.com, PMC and Princeton pages not reachable within the session's limits):
- Halassa & Kastner 2017 Nat Neurosci 20:1669.
- Wimmer et al. 2015 Nature 526:705.
- Halassa et al. 2014 Cell 158:808 ('State-dependent architecture of thalamic reticular subnetworks').
- Nakajima, Schmitt & Halassa 2019 Neuron 103:445 ('Prefrontal cortex regulates sensory filtering through a basal ganglia-to-thalamus pathway').
- Saalmann et al. 2012 Science 337:753: Granger-causal analysis only, no inactivation.
- Zhou, Schafer & Desimone 2016 Neuron 89:209; Purushothaman et al. 2012 Nat Neurosci 15:905.
- Schmitt et al. 2017 Nature 545:219; Rikhye, Gilra & Halassa 2018 Nat Neurosci 21:1753.
- Redinbaugh et al. 2020 Neuron 106:66.
- Shine et al. 2023 Nat Rev Neurosci (core vs matrix).
- Cogitate Consortium 2025 Nature, 'Adversarial testing of global neuronal workspace and integrated information theories of consciousness': no ignition at stimulus offset, and limited prefrontal representation of some conscious content. IIT's sustained posterior synchrony was also not found.

The Cogitate GitHub org was reachable but its READMEs did not show the citation. The 2024 core/matrix review the researcher saw only in a search summary remains unverified.

load_bearing=true. source_quality: memory.


**sources:**

- https://napl.scholar.princeton.edu/publications/thalamic-functions-distributed-cognitive-control (not re-fetched)
- https://people.bu.edu/zikopoul/pdfs/Thalamic%20Reticular%20Subnetworks-Cell%202014.pdf (not re-fetched)
- https://pmc.ncbi.nlm.nih.gov/articles/PMC7225728 (not re-fetched)
- https://www.eurekalert.org/news-releases/1078785 (secondary; not re-fetched)
- https://github.com/Cogitate-consortium (reachable; citation not shown there)
- memory: Nakajima, Schmitt & Halassa 2019 Neuron 103:445; Zhou, Schafer & Desimone 2016 Neuron 89:209; Purushothaman et al. 2012 Nat Neurosci 15:905; Schmitt et al. 2017 Nature 545:219; Redinbaugh et al. 2020 Neuron 106:66; Cogitate Consortium 2025 Nature


### 5. 5. Prefrontal, ACC and frontopolar subdivisions map onto distinct control computations that already work as LLM modules (MAP: Actor=dlPFC, Monitor=ACC, Predicto...

- **claim:** 5. Prefrontal, ACC and frontopolar subdivisions map onto distinct control computations that already work as LLM modules (MAP: Actor=dlPFC, Monitor=ACC, Predictor/Evaluator=OFC, TaskDecomposer/Orchestrator=aPFC; gains even with Llama3-70B), plus EVC (dACC) and frontopolar goal-switching and directed exploration.
- **verdict:** corrected

**corrected_claim:**

MAP (Webb, Mondal & Momennejad; arXiv 2310.00194, journal version in Nature Communications 2025) splits planning into PFC-inspired LLM roles and improved results on narrow planning tasks whose answers can be checked: Tower of Hanoi, CogEval graph traversal, PlanBench Mystery Blocksworld and StrategyQA. The evidence is mainly with GPT-4. MAP makes many LLM calls per plan step and predates reasoning models. It has not been shown with small local models or open-ended agent tasks. 'Already work as LLM modules' should read 'have helped on narrow planning benchmarks with large models'.

Monitor and Evaluator roles are only trustworthy when grounded in external checks. LLMs judging their own reasoning without feedback are unreliable.

The neuroscience sub-units are well cited:
- dACC allocates control by expected value of control (EVC = expected payoff minus control cost).
- Frontopolar cortex tracks competing goals for switching (Mansouri 2017).
- Right frontopolar cortex has a causal role in directed but not random exploration (Zajkowski 2017).
- The frontal hierarchy is not one rostro-caudal gradient; its apex is mid-lateral PFC (Badre & Nee 2018).
- PFC neurons show mixed selectivity, so these are functional roles, not anatomically separable populations.


**evidence:**

FETCHED (primary): the MAP GitHub README ('Improving Planning With Large Language Models: A Modular Agentic Architecture', arXiv 2310.00194) confirms the tasks: Tower of Hanoi (3-disk, 66.7%-83.3% over 5 runs, as reported), CogEval (Valuepath, Steppath, Reward Revaluation, Detour), PlanBench Mystery Blocksworld and StrategyQA. It names GPT-4 via Azure OpenAI. It does not mention the module names, the brain mapping, Llama3-70B or cost.

MEMORY:
- The arXiv paper's mapping is TaskDecomposer/Orchestrator = aPFC, Actor = dlPFC, Monitor = ACC, Predictor/Evaluator = OFC.
- The Llama3-70B result and the error analysis are reportedly in the journal version. Not verified: arXiv and microsoft.com were not fetched.
- Huang et al. ICLR 2024, 'Large Language Models Cannot Self-Correct Reasoning Yet' (arXiv 2310.01798).
- Stechly, Valmeekam & Kambhampati 2024 (arXiv 2402.08115) on self-verification limits.
- Shenhav, Botvinick & Cohen 2013 Neuron 79:217; Mansouri et al. 2017 Nat Rev Neurosci 18:645; Zajkowski, Kossut & Wilson 2017 eLife 6:e27430; Badre & Nee 2018 TiCS 22:170; Rigotti et al. 2013 Nature 497:585.

load_bearing=true. source_quality: primary for MAP tasks and models (README), memory for the rest.


**sources:**

- https://github.com/Shanka123/MAP
- https://arxiv.org/abs/2310.00194v3 (unreachable)
- https://www.microsoft.com/en-us/research/wp-content/uploads/2025/10/s41467-025-63804-5.pdf (not fetched)
- https://elifesciences.org/articles/27430 (not re-fetched)
- https://pmc.ncbi.nlm.nih.gov/articles/PMC3767969 (not re-fetched)
- https://arxiv.org/abs/2310.01798 (memory)
- https://arxiv.org/abs/2402.08115 (memory)
- memory: Badre & Nee 2018 TiCS 22:170; Rigotti et al. 2013 Nature 497:585


### 6. 6. The amygdala is a set of separately buildable parallel circuits: LA/BLA associative learning with positive and negative valence populations; CeA output to ar...

- **claim:** 6. The amygdala is a set of separately buildable parallel circuits: LA/BLA associative learning with positive and negative valence populations; CeA output to arousal/autonomic systems; ITC inhibitory gating that implements extinction as new context-dependent learning; BLA modulation of hippocampal consolidation of arousing events.
- **verdict:** corrected

**corrected_claim:**

Parallel circuits, yes, with four refinements:
1. BLA valence coding is real at both the projection level (BLA->NAc positive vs BLA->CeM negative; Namburi 2015) and the genetic level (Rspo2+ negative vs Ppp1r1b+ positive neurons; Kim et al. 2016).
2. CeA is not just an output relay. CeL contains gating microcircuits (PKC-delta+/SOM+), and CeA also drives appetitive behaviour. Treat it as a valence-aware integrator/output stage, not only 'fear arousal'.
3. Extinction is new, context-dependent learning (Bouton 2004), but it is spread across several circuits, not one ITC gate:
   - infralimbic -> ITC/BLA;
   - BLA 'extinction neurons' gated by hippocampal context (Herry 2008);
   - extinction memories stored in BLA reward (Ppp1r1b+) neurons (Zhang, Kim & Tonegawa 2020);
   - ITC clusters that mutually inhibit, with dorsal clusters pushing toward fear and ventral clusters toward extinction (Hagihara et al. 2021).
   A good software analog is two competing value traces (fear and safety) with a context-gated arbiter, keeping the original trace intact. That gives renewal and an audit trail for free.
4. BLA noradrenergic modulation of consolidation of arousing events (McGaugh 2004) is confirmed.


**evidence:**

MEMORY (not re-fetched; PMC unreachable within the session's limits):
- Janak & Tye 2015 Nature 517:284; Namburi et al. 2015 Nature 520:675; Duvarci & Pare 2014 Neuron 82:966.
- Bouton 2004 Learn Mem 11:485; McGaugh 2004 Annu Rev Neurosci 27:1.
- Kim, Pignatelli, Xu, Itohara & Tonegawa 2016 Nat Neurosci 19:1636.
- CeA microcircuits: Haubensak et al. 2010 Nature 468:270; Ciocchi et al. 2010 Nature 468:277.
- CeA appetitive roles: Douglass et al. 2017 Nat Neurosci 20:1384; Kim et al. 2017 Neuron 93:1464.
- Herry et al. 2008 Nature 454:600; Zhang, Kim & Tonegawa 2020 Neuron ('Amygdala reward neurons form and store fear extinction memory'); Hagihara et al. 2021 Nature 594:403 ('Intercalated amygdala clusters orchestrate a switch in fear state').

The Moren & Balkenius 2000 model reproducing acquisition and extinction is consistent with memory. Its reproduction of 'blocking' was not verified.

load_bearing=true. source_quality: memory.


**sources:**

- https://pmc.ncbi.nlm.nih.gov/articles/PMC4565157 (researcher's; not re-fetched)
- https://pmc.ncbi.nlm.nih.gov/articles/PMC4418228 (not re-fetched)
- https://pmc.ncbi.nlm.nih.gov/articles/PMC4103014 (not re-fetched)
- https://pubmed.ncbi.nlm.nih.gov/15217324/ (not re-fetched)
- https://lup.lub.lu.se/search/publication/20444 (not re-fetched)
- memory: Hagihara et al. 2021 Nature 594:403; Zhang, Kim & Tonegawa 2020 Neuron; Herry et al. 2008 Nature 454:600; Kim et al. 2016 Nat Neurosci 19:1636; Haubensak et al. 2010 Nature 468:270; Douglass et al. 2017 Nat Neurosci 20:1384


### 7. 7. The insula is a posterior-to-anterior pipeline (raw interoception -> integration and prediction error -> subjective feeling and salience). Anterior insula pl...

- **claim:** 7. The insula is a posterior-to-anterior pipeline (raw interoception -> integration and prediction error -> subjective feeling and salience). Anterior insula plus dACC switch between the default-mode and executive networks. This maps directly onto sensing Gestalt's own host hardware.
- **verdict:** corrected

**corrected_claim:**

Craig's posterior -> mid -> anterior re-representation and Barrett & Simmons' EPIC model (agranular AI/ACC send predictions; granular mid/posterior insula return prediction errors) are influential models, not settled anatomy. The insula also splits dorsal vs ventral in the anterior part:
- dorsal anterior insula, with dACC: task control, salience and network switching (cingulo-opercular network);
- ventral anterior insula: affect and feeling.

The switching role rests partly on fMRI Granger causality, which is sensitive to regional haemodynamic lag. A DCM study replicated it. The same AI/dACC network has been reframed as an 'action-mode network'.

The salience network's homeostatic role supports a hardware-interoception analogy. But 'maps directly' is an engineering analogy: a forecaster of host telemetry plus prediction error, with a separate mode-switch sub-unit.


**evidence:**

MEMORY (not re-fetched; PubMed and PMC unreachable within the session's limits):
- Craig 2009 Nat Rev Neurosci 10:59; Barrett & Simmons 2015 Nat Rev Neurosci 16:419.
- Menon & Uddin 2010 Brain Struct Funct 214:655; Sridharan, Levitin & Menon 2008 PNAS 105:12569 (Granger causality).
- Smith et al. 2011 NeuroImage 54:875: lag-based methods perform poorly on fMRI.
- Goulden et al. 2014 NeuroImage 99:180: DCM replication of salience-network switching.
- Deen, Pitskel & Pelphrey 2011 Cereb Cortex 21:1498: dorsal anterior, ventral anterior and posterior insula systems.
- Kurth et al. 2010 Brain Struct Funct 214:519: insula functional meta-analysis.
- Seeley 2019 J Neurosci 39:9878: salience network and homeostatic demands.
- Dosenbach, Raichle & Gordon 2025 Nat Rev Neurosci, 'The brain's action-mode network'.

load_bearing=true for the prediction-error and mode-switch sub-units. source_quality: memory.


**sources:**

- https://pubmed.ncbi.nlm.nih.gov/19096369/ (researcher's; not re-fetched)
- https://www.affective-science.org/pubs/2015/barrett-simmons-nature-neuroscience-2015.pdf (not re-fetched)
- https://pmc.ncbi.nlm.nih.gov/articles/PMC2899886 (not re-fetched)
- memory: Deen et al. 2011 Cereb Cortex 21:1498; Kurth et al. 2010 Brain Struct Funct 214:519; Smith et al. 2011 NeuroImage 54:875; Goulden et al. 2014 NeuroImage 99:180; Seeley 2019 J Neurosci 39:9878; Dosenbach et al. 2025 Nat Rev Neurosci


### 8. 8. TPJ splits into anterior (ventral attention/reorienting) and posterior (mentalizing/DMN) parts. An attention schema has small-scale computational evidence of...

- **claim:** 8. TPJ splits into anterior (ventral attention/reorienting) and posterior (mentalizing/DMN) parts. An attention schema has small-scale computational evidence of real function (learned control of attention; judging and coordinating others' attention in toy agents), but no LLM-scale evidence.
- **verdict:** confirmed

**corrected_claim:**

Confirmed, with caveats. The anterior vs posterior TPJ split comes from connectivity parcellation (Mars et al. 2012: TPJa linked to ventral prefrontal/attention networks, TPJp to posterior cingulate and temporal/DMN regions) and meta-analysis (Krall et al. 2015), with an overlapping middle zone. Computational support for an attention schema is one peer-reviewed toy-agent study (Wilterson & Graziano 2021 PNAS) plus preprints in small environments. 'No LLM-scale evidence yet' could not be re-checked against 2025-26 literature because search was unavailable, so it is unconfirmed rather than verified. The design inference holds: a small learned controller that predicts and steers the attention gate is better grounded than a prose self-report layer.


**evidence:**

MEMORY (not re-fetched; arXiv, PMC and the Princeton lab site unreachable within the session's limits):
- Igelstrom & Graziano 2017 Neuropsychologia 105:70.
- Mars et al. 2012 Cereb Cortex 22:1894.
- Krall et al. 2015 Brain Struct Funct 220:587.
- Wilterson & Graziano 2021 PNAS 118:e2102421118.
- Butlin et al. 2023 (arXiv 2308.08708) lists the attention schema (AST-1) as an indicator property.

The details of Piefke et al. 2024, Farrell/Ziman/Graziano 2024-25 and Liu et al. 2023, and the TPJa/p/d/v/c ICA labels, were not verified.

load_bearing=true for 'learned controller vs prose layer'. source_quality: memory.


**sources:**

- https://grazianolab.princeton.edu/sites/default/files/graziano/files/igelstrom_2017.pdf (not re-fetched)
- https://pmc.ncbi.nlm.nih.gov/articles/PMC8379943 (not re-fetched)
- https://arxiv.org/pdf/2402.01056 (unreachable)
- https://arxiv.org/abs/2411.00983v3 (unreachable)
- https://arxiv.org/pdf/2305.17375 (unreachable)
- memory: Mars et al. 2012 Cereb Cortex 22:1894; Krall et al. 2015 Brain Struct Funct 220:587


### 9. 9. Sensory sub-areas are real (V1-V2-V4-IT, MT/dorsal stream; auditory core/belt/parabelt with what/where streams), but one pretrained network already reproduce...

- **claim:** 9. Sensory sub-areas are real (V1-V2-V4-IT, MT/dorsal stream; auditory core/belt/parabelt with what/where streams), but one pretrained network already reproduces that hierarchy inside itself, so only stream-level sub-units (recognition, localization for action, fast change detection) add function.
- **verdict:** corrected

**corrected_claim:**

The sub-areas and streams are real. But a single pretrained network shows only partial stage-to-region correspondence; it does not reproduce the hierarchy:
- Audio: 'many but not all' models match auditory cortex, and training data and tasks matter (Tuckute 2023).
- Feedforward image models miss the recurrent processing needed for hard images (Kar et al. 2019).
- They lack dorsal-stream/MT motion properties unless trained on video or motion.
- How well a model predicts high-level ventral cortex depends more on training data than on architecture or objective (Conwell 2024). That makes brain-likeness a weak reason to pick one architecture over another.

The design conclusion still holds on engineering grounds: one pretrained encoder per sense plus stream-level adapters is enough. It needs an explicit temporal/motion path and a cheap change-detection path, which is trivial in software (frame or level differencing).


**evidence:**

FETCHED (primary): the TDANN GitHub README confirms Margalit, Lee, Finzi, DiCarlo, Grill-Spector & Yamins, Neuron 2024. The README does not state the mechanism. From memory, it combines a self-supervised task with a spatial-correlation (wiring-like) loss.

MEMORY:
- Rauschecker & Scott 2009 Nat Neurosci 12:718.
- Tuckute et al. 2023 PLoS Biol 21:e3002366.
- Yamins & DiCarlo 2016 Nat Neurosci 19:356.
- Conwell et al. 2024 Nat Commun 15:9383 (the exact model count of 224 was not re-verified).
- Bakhtiari et al. 2021 NeurIPS.
- Kar et al. 2019 Nat Neurosci 22:974.

load_bearing=false: the design outcome is unchanged. source_quality: primary for TDANN, memory otherwise.


**sources:**

- https://github.com/neuroailab/TDANN
- https://pmc.ncbi.nlm.nih.gov/articles/PMC2846110 (not re-fetched)
- https://pmc.ncbi.nlm.nih.gov/articles/PMC10718467 (not re-fetched)
- https://pmc.ncbi.nlm.nih.gov/articles/PMC11526138 (not re-fetched)
- https://papers.neurips.cc/paper_files/paper/2021/file/d384dec9f5f7a64a36b5c8f03b8a6d92-Paper.pdf (not re-fetched)
- memory: Kar et al. 2019 Nat Neurosci 22:974


### 10. 10. Brain regions differentiate into sub-units through experience and constraints, but LLM mixture-of-experts specialization is mostly syntactic and not organiz...

- **claim:** 10. Brain regions differentiate into sub-units through experience and constraints, but LLM mixture-of-experts specialization is mostly syntactic and not organized by meaningful domains, so a growing AI needs explicit, labeled splits. Sparse upcycling is the engineering analog.
- **verdict:** corrected

**corrected_claim:**

The developmental and modelling evidence for specialization emerging from experience plus constraints holds (Johnson 2011; Dobs 2022; Achterberg 2023; Goyal 2021/2022).

The MoE evidence is mixed, not 'mostly syntactic'. Mixtral, probably upcycled from a dense model, showed little topic specialization. MoEs trained from scratch with many small experts (OLMoE, DeepSeekMoE) show clearer domain specialization. Upcycling from a dense model, the analog the researcher proposes, tends to give less specialized experts.

For interpretable, labelled sub-units that can be grown, the better precedents are:
- branch from a shared anchor, train on domain data, then merge (Branch-Train-MiX 2024; FlexOlmo 2025, whose experts can be deactivated at any time);
- a routed library of LoRA adapters (Ostapenko et al. 2024).

Relying on a learned router to discover meaningful domains is the weaker option. So explicit labelled splits are advisable, but for interpretability and control, not because emergent specialization is impossible.


**evidence:**

FETCHED (primary):
- FlexOlmo README: 'the other experts are branched from the public-mix expert and trained on 50B tokens of their respective data' (news, math, code, academic, creative writing, Reddit). Contributors can 'deactivate it at any time'.
- OLMoE README: confirms arXiv 2409.02060 and routing-analysis figures comparing OLMoE with Mixtral, but states no findings.

MEMORY:
- The OLMoE paper reports much stronger domain specialization (e.g., arXiv, GitHub) than Mixtral and suggests upcycling may limit specialization.
- Mixtral paper (arXiv 2401.04088), section 5: similar expert distributions for ArXiv, PubMed and PhilPapers, with 'structured syntactic behavior'.
- DeepSeekMoE (arXiv 2401.06066); Branch-Train-MiX (arXiv 2403.07816, COLM 2024).
- Komatsuzaki et al. ICLR 2023: upcycled models beat dense ones using about 50% of the original dense pretraining cost.
- Johnson 2011 Dev Cogn Neurosci 1:7; Dobs et al. 2022 Sci Adv 8:eabl8913; Achterberg et al. 2023 Nat Mach Intell 5:1369; RIMs ICLR 2021; Goyal et al. ICLR 2022.

arXiv 2601.03425 ('standing committee') is UNVERIFIABLE here: arXiv was unreachable and search was unavailable.

load_bearing=true. source_quality: primary for FlexOlmo and OLMoE READMEs, memory for the rest.


**sources:**

- https://github.com/allenai/FlexOlmo
- https://github.com/allenai/OLMoE
- https://arxiv.org/abs/2409.02060 (OLMoE; memory)
- https://arxiv.org/abs/2403.07816 (BTX; memory)
- https://arxiv.org/pdf/2401.04088 (unreachable)
- https://arxiv.org/pdf/2601.03425 (unreachable; unverified)
- https://arxiv.org/pdf/2212.05055.pdf (unreachable)
- https://pmc.ncbi.nlm.nih.gov/articles/PMC6987575 (not re-fetched)


### 11. 11. LLM sub-units do not need their own models: vLLM batches multi-LoRA requests and loads/unloads adapters at runtime. The llama.cpp server loads several adapt...

- **claim:** 11. LLM sub-units do not need their own models: vLLM batches multi-LoRA requests and loads/unloads adapters at runtime. The llama.cpp server loads several adapters with per-request scaling (fits the CPU-only infant). Adapters are tied to their base model, so every growth step needs retraining or transfer.
- **verdict:** confirmed

**corrected_claim:**

Confirmed against current primary docs, with updates.

vLLM (latest release v0.34.0, 16 Nov; the researcher's v0.26.0 link is old):
- Flags: --enable-lora, --lora-modules, --max-loras, --max-lora-rank, --max-cpu-loras.
- Adapter requests run alongside base requests and other adapters if max_loras is high enough.
- Runtime load/unload needs VLLM_ALLOW_RUNTIME_LORA_UPDATING=True and uses /v1/load_lora_adapter and /v1/unload_lora_adapter. 'load_inplace' now replaces an adapter of the same name.
- LoRAResolver plugins exist (filesystem and HF-hub).
- The docs warn runtime updating 'should not be used in production unless it is an isolated, fully trusted environment', so keep the endpoint internal to the homelab.
- vLLM's CPU install doc does not mention LoRA.

llama.cpp server:
- Multiple adapters via --lora (now documented as comma-separated) or --lora-scaled, plus --lora-init-without-apply and POST /lora-adapters.
- Per-request 'lora' takes a list of {id, scale} (PR #10994, merged 2 Jan 2025). Adapters left out of the list default to scale 0.0, so every request must state its full adapter mix.
- 'requests with different LoRA configurations will not be batched together'.
- No documented endpoint loads a new adapter file at runtime.
- New: a router mode (--models-dir, --models-max default 4, --models-autoload, LRU unloading) loads and unloads whole models on demand.

Transfer to a new base exists but is lightly validated: Trans-LoRA (synthetic-data distillation) and Cross-LoRA (training-free subspace alignment, modest gains). The most robust growth path is retraining adapters on the new base from Gestalt's own stored data.


**evidence:**

FETCHED (primary):
- vLLM docs source on GitHub (docs/features/lora.md), quoting the runtime-update procedure and both security warnings. vLLM releases page: v0.34.0 'Latest' (16 Nov), v0.33.0, v0.32.0. vLLM CPU install doc: no LoRA mention.
- llama.cpp tools/server/README.md: --lora 'use comma-separated values to load multiple adapters'; '--lora-init-without-apply ... (apply later via POST /lora-adapters)'; per-request 'lora' with id/scale and default 0.0; the batching caveat; router-mode flags.
- llama.cpp PR #10994 'server : allow using LoRA adapters per-request', merged Jan 2 2025.

MEMORY:
- Ostapenko et al. 2024 ICML (Arrow routing).
- Trans-LoRA (NeurIPS 2024, arXiv 2405.17258).
- Cross-LoRA (arXiv 2508.05232).

docs.vllm.ai itself was unreachable; the same docs were read from the GitHub source.

load_bearing=true. source_quality: primary for serving, memory for transfer papers.


**sources:**

- https://github.com/vllm-project/vllm/blob/main/docs/features/lora.md
- https://github.com/vllm-project/vllm/releases
- https://github.com/vllm-project/vllm/blob/main/docs/getting_started/installation/cpu.md
- https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md
- https://github.com/ggml-org/llama.cpp/pull/10994
- https://docs.vllm.ai/en/stable/features/lora/ (unreachable here)
- https://arxiv.org/abs/2405.11157 (memory)
- https://arxiv.org/pdf/2405.17258 (memory)
- https://arxiv.org/pdf/2508.05232.pdf (memory)


### 12. 12. More sub-agents is not automatically better: multi-agent LLM systems fail mostly through system design and inter-agent misalignment (MAST), and a few coarse...

- **claim:** 12. More sub-agents is not automatically better: multi-agent LLM systems fail mostly through system design and inter-agent misalignment (MAST), and a few coarse modules fit human brain connectivity well (Stocco 2021). So sub-units should mostly be cheap typed-signal components, with only a few calling the LLM.
- **verdict:** confirmed

**corrected_claim:**

Confirmed, with nuance. MAST (Cemri et al., arXiv 2503.13657) reports:
- 14 failure modes in 3 categories: specification/system design, inter-agent misalignment, and task verification/termination;
- a dataset of more than 1K annotated traces (the repo says 'over 1K'; later paper versions say 1,600+ across 7 frameworks);
- that multi-agent gains over single agents on popular benchmarks are often minimal.

Stocco et al. 2021 found the 5-module Common Model of Cognition fit HCP fMRI effective connectivity (200 participants, 7 tasks) better than six alternative architectures. That is a comparison among coarse architectures. It does not show that finer subdivisions are useless.

The design inference is sound: add a sub-unit only where it contributes a distinct signal or learning rule, and keep LLM calls few. Late-2025 scaling studies also report that multi-agent coordination helps parallelizable tasks and hurts sequential ones.


**evidence:**

FETCHED (primary): the MAST GitHub README gives the title and arXiv id, 'over 1K annotated MAS traces', the Hugging Face dataset mcemri/MAD, and an LLM-judge notebook. It does not state mode counts, frameworks, kappa or venue.

MEMORY:
- The v1 abstract: 14 modes, 3 categories, 'performance gains across popular benchmarks remain minimal'.
- Later versions: MAST-Data with 1,600+ traces across 7 frameworks; NeurIPS 2025 acceptance (venue not verified).
- Stocco et al. 2021 NeuroImage 235:118035.
- 'Towards a Science of Scaling Agent Systems' (Google, Dec 2025 arXiv): centralized coordination helped parallelizable tasks, while every multi-agent variant degraded sequential planning, with diminishing or negative returns once the single-agent baseline is strong. Not re-verified.

load_bearing=true. source_quality: primary for MAST repo facts, memory otherwise.


**sources:**

- https://github.com/multi-agent-systems-failure-taxonomy/MAST
- https://arxiv.org/abs/2503.13657v2 (unreachable)
- https://www.biorxiv.org/content/10.1101/703777v4.full.pdf (not re-fetched)
- https://doaj.org/article/964b3bbdaded47ae969d97d8445ce8e1 (not re-fetched)
- memory: Kim et al. (Google) Dec 2025, Towards a Science of Scaling Agent Systems



## missed_points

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

