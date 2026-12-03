# Researcher report: Internal subdivisions of brain regions, their computational roles, and which are worth building as software sub-units

## topic

Internal subdivisions of brain regions, their computational roles, and which are worth building as software sub-units

## summary

Every Gestalt region has well-described subdivisions. Only some are worth building as software sub-units: the ones with their own learning rule, memory store, timescale, control signal or safety role. The rest would be decoration. The most mature models that can be built directly are: hippocampus (EC encoding, DG pattern separation, CA3 pattern completion, CA1 novelty comparator, plus a separate EC-to-CA1 pathway that learns statistics); basal ganglia (opponent Go/NoGo learning, GPi gate, STN brake, dopamine reward-prediction error, habit-versus-goal arbitration); cerebellum (many small forward-model 'microzones', each trained by its own error signal); amygdala (two-channel valence learning, central-nucleus arousal output, context-dependent extinction through intercalated cells, tagging memories by emotion); and insula (posterior sensing, then mid-insula prediction error, then anterior feeling and salience switching). Prefrontal, ACC and frontopolar subdivisions already work as LLM modules. The brain-inspired Modular Agentic Planner (Nature Communications 2025) improves planning by splitting it into actor (dlPFC), monitor (ACC), predictor/evaluator (OFC) and decomposer/orchestrator (aPFC); it still beat baselines when every module used Llama3-70B. Theories of compute allocation (expected value of control), frontopolar goal switching and directed exploration add further sub-units. Thalamic subdivisions give Gestalt's global workspace a principled inner structure: relay gates, TRN gain control, intralaminar ignition and arousal, pulvinar routing and MD context switching. Visual and auditory sub-areas should not be separate units, because one pretrained encoder already reproduces that hierarchy inside itself; only stream-level splits add function (what vs where/how, fast change detection). Thousand Brains offers useful engineering ideas (a common message protocol, many small voting modules), but its evidence covers only 3D object perception and its premise that every column computes the same thing is contested. Interactive specialization and neural-network studies support letting sub-units differentiate during Gestalt's childhood. But experts in LLM mixture-of-experts models specialize by syntax, not by meaningful topics, so splits should be explicit, labeled and tested by removing them ('lesion tests'). Recommendation: about 48 sub-units now, about 10 later and 6 sensory ones later. Build them as in-process modules inside the existing ~20 containers, each with its own NATS subject, from four reusable templates; at most about 8 should call the LLM, through prompts or LoRA adapters on one shared base model. Caveat: www.nature.com and pmc.ncbi.nlm.nih.gov were blocked in this session, so most claims were checked only against abstracts and search summaries.

## findings

### 1. Hippocampal subfields map onto memory operations that can each be built in software: entorhinal cortex (EC) encodes the input; dentate gyrus (DG) separates simi...


**claim:**

Hippocampal subfields map onto memory operations that can each be built in software: entorhinal cortex (EC) encodes the input; dentate gyrus (DG) separates similar patterns; CA3 completes a pattern from a partial cue; CA1 compares match vs mismatch and produces a novelty signal; subiculum sends the output, including novelty to dopamine. There are also two pathways: the trisynaptic EC-DG-CA3-CA1 route learns individual episodes, and the direct EC-CA1 route learns statistics. Current LLM-memory systems already implement several of these.


**evidence:**

Schapiro, Turk-Browne, Botvinick & Norman 2017 (Phil Trans R Soc B), simulations: the direct EC-CA1 pathway supported statistical learning; the trisynaptic pathway learned individual episodes. Sucevic & Schapiro 2023 (eLife) extend this to category learning. Lisman & Grace 2005 (Neuron 46:703): the hippocampus flags input its store lacks; a novelty signal travels subiculum -> accumbens -> ventral pallidum -> VTA and drives dopamine, which enhances hippocampal LTP. Later work adds the locus coeruleus as a dopamine source. CA1 as comparator (Duncan, Ketz, Inati & Davachi 2012, Hippocampus): CA1 responses tracked the number of changes in a probe, but later studies report both match and mismatch enhancement. Flag: the comparator role is plausible, not settled. DG separation and CA3 completion are textbook (Yassa & Stark 2011; Knierim & Neunuebel 2016; from memory, not re-verified). AI analogs: HippoRAG (NeurIPS 2024) follows Teyler-Rudy indexing theory, with the LLM as neocortex and a knowledge graph plus Personalized PageRank as the hippocampal index; it reports up to 20% better multi-hop QA and 10-30x cheaper retrieval than iterative methods. EM-LLM (ICLR 2025) cuts streams into events by Bayesian surprise and retrieves by similarity plus temporal contiguity. Whittington, Warren & Behrens 2022 (ICLR): transformers with recurrent position encodings are closely related to the TEM hippocampal model. Checked at abstract level. If false: Gestalt's hippocampus would be a single pgvector store, with no event segmenter, no separate-or-merge step, no novelty comparator and no separate schema store.


**sources:**

- https://pmc.ncbi.nlm.nih.gov/articles/PMC5124075
- https://elifesciences.org/articles/77185
- https://itb.biologie.hu-berlin.de/~kempter/Hippocampus_Journal_Club/Articles/lisman05.pdf
- https://experts.colorado.edu/display/pubid_53637
- https://arxiv.org/abs/2405.14831
- https://arxiv.org/abs/2407.09450
- https://arxiv.org/abs/2112.04035

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 2. Basal ganglia sub-units have the most mature software models of any region: D1 'Go' and D2 'NoGo' striatal pathways that learn as opponents from dopamine; a GPi...

- **claim:** Basal ganglia sub-units have the most mature software models of any region: D1 'Go' and D2 'NoGo' striatal pathways that learn as opponents from dopamine; a GPi/SNr gate that releases actions by disinhibition; an STN 'hold your horses' brake that raises the decision threshold under conflict; dopamine reward-prediction error as the teaching signal; basal-ganglia gating of prefrontal working memory; and goal-directed vs habit control arbitrated by uncertainty.

**evidence:**

Frank, Seeberger & O'Reilly 2004 (Science): dopamine bursts strengthen Go learning and dips strengthen NoGo learning (Parkinson's patients on vs off medication); one later eLife study failed to replicate the RL effect. Jaskir & Frank 2023 (eLife 12:e85107), OpAL*: opponent pathways plus dynamic dopamine give robust advantages in environments with sparse reward and large action spaces; code is public. The Gurney, Prescott & Redgrave 2001 selection model is implemented as the BasalGanglia/Thalamus networks in Nengo (v3.0.0 docs, older) and was used in Spaun (Eliasmith 2012, Science). Frank 2006 STN model and Cavanagh et al. 2011 (Nat Neurosci): medial frontal theta tracked decision-threshold increases under conflict, and STN deep-brain stimulation reversed that link. The evidence that the STN itself raises the threshold is indirect. O'Reilly & Frank 2006 (PBWM): a basal-ganglia actor-critic learns when to gate updates to prefrontal working memory. Daw, Niv & Dayan 2005 (Nat Neurosci): a prefrontal model-based controller and a dorsolateral-striatal model-free controller, arbitrated by their relative uncertainty. Flag: dopamine-as-RPE is the dominant view but is challenged by Jeong et al. 2022 (Science 378, the ANCCR causal-contingency account). The mapping of ventral striatum to critic and dorsal striatum to actor is from memory (O'Doherty et al. 2004). If false: action selection would be one LLM call plus a softmax, with no learned Go/NoGo values, no brake and no LLM-free habit path.


**sources:**

- https://elifesciences.org/articles/85107
- https://ccnlab.org/papers/FrankSeebergerOReilly04sup.pdf
- https://ski.clps.brown.edu/papers/Frank06.pdf
- https://pmc.ncbi.nlm.nih.gov/articles/PMC3394226
- https://pubmed.ncbi.nlm.nih.gov/16378516/
- https://sites.socsci.uci.edu/~lpearl/courses/readings/DawEtAl2005.pdf
- https://www.nengo.ai/nengo/v3.0.0/_modules/nengo/networks/actionselection.html
- https://compneuro.uwaterloo.ca/files/publications/eliasmith.2012.pdf
- https://elifesciences.org/reviewed-preprints/98666

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 3. The cerebellum is best modeled as thousands of parallel supervised-learning modules (microzones). Each one predicts or corrects one quantity and learns from its...

- **claim:** The cerebellum is best modeled as thousands of parallel supervised-learning modules (microzones). Each one predicts or corrects one quantity and learns from its own climbing-fibre error signal. Climbing fibres also carry reward-prediction signals, and models show the cerebellum can predict the cortex's future feedback so that cortical learning goes faster.

**evidence:**

Raymond & Medina 2018 (Annu Rev Neurosci 41:233): the cerebellum has the three core elements of supervised learning. The granule layer does 'feature engineering' on mossy-fibre input, Purkinje cells are the learners, and the inferior olive computes instructive signals that climbing fibres carry. Apps et al. 2018 consensus paper (The Cerebellum 17:654): the module (a longitudinal Purkinje zone sharing climbing-fibre input) is the generally accepted operational unit. Microzones subdivide the modules and may make up several thousand processing units; a microzone's Purkinje population may act as one 'super PC'. Kostadinov & Hausser 2022 (Neuron 110:1290): reward signals appear in granule cells, climbing fibres and Purkinje cells. Boven et al. 2023 (Nat Commun 14:51): in a cerebro-cerebellar model the cerebellum supplies predictions of the cortex's feedback ('feedback decoupling'), which gives faster learning and less dysmetria-like behaviour. That model is computational and not yet independently replicated. If false: Gestalt's cerebellum would be one monolithic predictor, not a growable bank of small per-target predictors each with its own error stream.


**sources:**

- https://pmc.ncbi.nlm.nih.gov/articles/PMC6056176
- https://pmc.ncbi.nlm.nih.gov/articles/PMC6132822
- https://discovery.ucl.ac.uk/10150153/1/KostadinovHausser_Perspective_deposit.pdf
- https://pmc.ncbi.nlm.nih.gov/articles/PMC9813152

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 4. Thalamic subdivisions give Gestalt's global workspace a principled inner structure. First-order relays (LGN, MGN) pass sensory driver input. The reticular nucle...


**claim:**

Thalamic subdivisions give Gestalt's global workspace a principled inner structure. First-order relays (LGN, MGN) pass sensory driver input. The reticular nucleus (TRN) is an inhibitory gain gate whose settings the PFC biases. Higher-order nuclei route traffic: the pulvinar synchronizes communication between cortical areas, and the mediodorsal nucleus (MD) keeps relevant PFC context active and suppresses irrelevant context. Intralaminar and medial nuclei gate conscious access. Note: Global Workspace Theory puts the workspace itself in frontoparietal cortex, with the thalamus as its gate.


**evidence:**

Halassa & Kastner 2017 (Nat Neurosci 20:1669): beyond relaying, thalamic circuits shift and sustain functional interactions within and across cortical areas. Wimmer et al. 2015 (Nature) and Halassa et al. 2014 (Cell): PFC biases TRN subnetworks to set thalamic sensory gain for the attended modality (Crick's 'searchlight'). Saalmann et al. 2012 (Science): attention increases alpha coherence between pulvinar, V4 and TEO (correlational). Rikhye, Gilra & Halassa 2018 (Nat Neurosci): MD sustains context-relevant PFC representations and suppresses irrelevant ones, which reduces interference and preserves unused traces. Fang et al. 2025 (Science 388:6742), intracranial recordings in 5 patients: intralaminar and medial nuclei showed earlier and stronger consciousness-related activity than ventral nuclei and PFC, and drove thalamofrontal synchrony. The sample is small. Shine et al. 2023 (Nat Rev Neurosci): 'core' cells receive driver input from senses or the cerebellum. A 2024 review (seen only via a search summary) says 'matrix' cells support wakefulness and perceptual thresholds while core cells hold content. Full texts were not retrieved because nature.com and PMC were blocked. If false: the workspace would be a flat priority queue, with no separate gain gate, ignition threshold, arousal state or context holder.


**sources:**

- https://napl.scholar.princeton.edu/publications/thalamic-functions-distributed-cognitive-control
- https://www.nih.gov/news-events/news-releases/study-mice-shows-how-brain-ignores-distractions
- https://people.bu.edu/zikopoul/pdfs/Thalamic%20Reticular%20Subnetworks-Cell%202014.pdf
- https://napl.scholar.princeton.edu/publications/pulvinar-regulates-information-transmission-between-cortical-areas-based-attention
- https://pmc.ncbi.nlm.nih.gov/articles/PMC7225728
- https://www.eurekalert.org/news-releases/1078785
- https://pmc.ncbi.nlm.nih.gov/articles/PMC12446876
- https://pmc.ncbi.nlm.nih.gov/articles/PMC10970713/

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** medium

### 5. Prefrontal, ACC and frontopolar subdivisions map onto distinct control computations that already work as LLM modules. MAP (Webb, Mondal & Momennejad, Nature Com...


**claim:**

Prefrontal, ACC and frontopolar subdivisions map onto distinct control computations that already work as LLM modules. MAP (Webb, Mondal & Momennejad, Nature Communications 2025) splits planning into Actor (dlPFC), Monitor (ACC), Predictor and Evaluator (OFC), and TaskDecomposer and Orchestrator (anterior PFC). It reports significant planning gains, including when every module used Llama3-70B. The theory of the expected value of control (dACC) and frontopolar roles in goal switching and directed exploration add further sub-units.


**evidence:**

MAP was tested on graph traversal, Tower of Hanoi, PlanBench and StrategyQA. It reported significant gains over standard prompting and agentic baselines, plus better transfer across tasks. A version using Llama3-70B for every module still beat the baselines but trailed the GPT-4 version. Error analysis attributes most failures to the Decomposer, Actor and Evaluator; the Monitor, Predictor and Orchestrator did well. The module-to-region mapping comes from secondary summaries; the full text, call counts and cost were not verified. Supporting neuroscience: Shenhav, Botvinick & Cohen 2013 (Neuron 79:217): dACC allocates control by its expected value, meaning expected payoff minus cost. Mansouri et al. 2017 (Nat Rev Neurosci 18:645): frontopolar cortex tracks the importance of current vs alternative goals to decide when to switch. Zajkowski, Kossut & Wilson 2017 (eLife): TMS inhibition of right frontopolar cortex reduced directed (information-seeking) exploration but not random exploration. Badre & Nee 2018 (TiCS): frontal hierarchy is not one rostro-caudal gradient. OFC as a 'cognitive map' of task state and dlPFC working memory are from memory. If false: PFC would remain a single LLM prompt, and metacognition would have no compute-allocation or exploration sub-units.


**sources:**

- https://www.microsoft.com/en-us/research/wp-content/uploads/2025/10/s41467-025-63804-5.pdf
- https://arxiv.org/abs/2310.00194v3
- https://github.com/Shanka123/MAP
- https://pmc.ncbi.nlm.nih.gov/articles/PMC3767969
- https://www.nature.com/articles/nrn.2017.111
- https://elifesciences.org/articles/27430
- https://pmc.ncbi.nlm.nih.gov/articles/PMC5841250

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** medium

### 6. The amygdala is a set of parallel circuits with separate jobs that can each be built: lateral/basolateral (BLA) associative learning with distinct positive- and...

- **claim:** The amygdala is a set of parallel circuits with separate jobs that can each be built: lateral/basolateral (BLA) associative learning with distinct positive- and negative-valence populations; central-nucleus (CeA) output to arousal and autonomic systems; intercalated-cell (ITC) inhibitory gating that implements extinction as new, context-dependent learning rather than erasure; and BLA modulation of how strongly the hippocampus consolidates arousing events.

**evidence:**

Janak & Tye 2015 (Nature 517:284): the amygdala is best seen as a composite of parallel circuits, focused on BLA and CeA, with sensory thalamus and cortex feeding the lateral amygdala. Namburi et al. 2015 (Nature 520:675): BLA neurons projecting to nucleus accumbens vs to centromedial amygdala change in opposite directions after reward vs fear conditioning, and causally drive positive vs negative reinforcement. Duvarci & Pare 2014 (Neuron 82:966) and related studies: lateral ITCs provide feed-forward inhibition to BLA; medial ITCs form an inhibitory interface between BLA and CeA; during extinction, infralimbic-dependent strengthening of BLA-to-ITC inputs increases inhibition of the CeM output. Bouton 2004 (Learn Mem 11:485): extinction leaves the original learning intact and adds a new context-dependent memory, so the response returns when context changes ('renewal'). McGaugh 2004 (Annu Rev Neurosci 27:1): noradrenergic activity in BLA modulates consolidation of emotionally arousing memories. Software precedent: the Moren & Balkenius 2000 amygdala-OFC model reproduces acquisition, extinction and blocking. Checked at abstract level. If false: the amygdala would be one sentiment classifier, with no audit trail of extinction and no tagging of memories by emotion.


**sources:**

- https://pmc.ncbi.nlm.nih.gov/articles/PMC4565157
- https://pmc.ncbi.nlm.nih.gov/articles/PMC4418228
- https://pmc.ncbi.nlm.nih.gov/articles/PMC4103014
- https://typeset.io/pdf/context-and-behavioral-processes-in-extinction-1xm3d3evmg.pdf
- https://pubmed.ncbi.nlm.nih.gov/15217324/
- https://lup.lub.lu.se/search/publication/20444

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 7. The insula forms a posterior-to-anterior pipeline: raw interoception in the posterior insula, integration and prediction error in the mid-insula, and subjective...

- **claim:** The insula forms a posterior-to-anterior pipeline: raw interoception in the posterior insula, integration and prediction error in the mid-insula, and subjective feeling plus salience in the anterior insula. The anterior insula and dACC together switch the brain between the default-mode and executive networks. This maps directly onto a design for sensing Gestalt's own host hardware.

**evidence:**

Craig 2009 (Nat Rev Neurosci 10:59): primary interoceptive signals in the posterior insula are re-represented first in the mid-insula, then in the anterior insula, where activity tracks subjective feeling rather than the physical stimulus. Barrett & Simmons 2015 (Nat Rev Neurosci 16:419), EPIC model: agranular visceromotor cortex (including anterior insula and ACC) issues allostatic predictions, and granular mid/posterior insula returns prediction errors. This is a theory, partly grounded in tracer studies. Menon & Uddin 2010 (Brain Struct Funct 214:655): anterior insula and ACC form a salience network that picks out relevant stimuli and starts switching between the central-executive and default-mode networks. Sridharan et al. 2008 found the highest net causal outflow in the right anterior insula; that result depends on the analysis method. If false: interoception would be a flat metrics dump, with no prediction errors and no idle/task mode switch.


**sources:**

- https://pubmed.ncbi.nlm.nih.gov/19096369/
- https://www.affective-science.org/pubs/2015/barrett-simmons-nature-neuroscience-2015.pdf
- https://pmc.ncbi.nlm.nih.gov/articles/PMC2899886

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** medium

### 8. The default mode network (DMN) and medial PFC are not single units. The DMN has a midline core (PCC and anterior mPFC; self-reference), a medial-temporal subsys...

- **claim:** The default mode network (DMN) and medial PFC are not single units. The DMN has a midline core (PCC and anterior mPFC; self-reference), a medial-temporal subsystem (episodic memory, scene construction, imagining the future) and a dorsomedial/frontotemporal subsystem (mentalizing, social and semantic thought). Within mPFC, social processing maps to dmPFC, self to anteromedial PFC, and affect to anteromedial and ventromedial PFC. Hippocampal sharp-wave ripples selectively drive DMN activity.

**evidence:**

Andrews-Hanna, Smallwood & Spreng 2014 (Ann NY Acad Sci 1316): self-generated thought has components supported by different DMN subsystems. Whether a separate 'core' exists is contested, because the subsystems interleave in core regions. Menon 2023 (Neuron 111:2469) warns against treating the DMN as one static network with one function (quote seen secondhand). Kaplan et al. 2016 (Curr Biol 26:686), in monkeys: the DMN fMRI signal rose after hippocampal ripples, but not after other hippocampal events, and not in a control network. Lieberman et al. 2019 (Neurosci Biobehav Rev 99:311), using causal, multivariate and reverse-inference evidence: social processing links to dmPFC (and somewhat to vmPFC), self to amPFC, affect to amPFC and vmPFC, plus a non-selective 'situational' vmPFC region. Vaccaro & Fleming 2018 meta-analysis of 47 studies: metacognition and mentalizing share vmPFC and anterior dmPFC, which suggests models of self and of others can share one representation format.


**sources:**

- https://pmc.ncbi.nlm.nih.gov/articles/PMC4039623
- https://pmc.ncbi.nlm.nih.gov/articles/PMC10524518/
- https://pmc.ncbi.nlm.nih.gov/articles/PMC4791429
- https://meghan-meyer-6y3a.squarespace.com/s/Lieberman_2019.pdf
- https://pmc.ncbi.nlm.nih.gov/articles/PMC6238228

- **source_quality:** primary
- **load_bearing:** False
- **confidence:** medium

### 9. The temporoparietal junction (TPJ) splits into an anterior part (ventral attention, reorienting) and a posterior part (social cognition and mentalizing, linked ...

- **claim:** The temporoparietal junction (TPJ) splits into an anterior part (ventral attention, reorienting) and a posterior part (social cognition and mentalizing, linked to the DMN). An attention schema has small-scale computational evidence of real function: it improves learned control of attention and the judging and coordination of others' attention in toy agents. There is no evidence yet at the scale of LLM agents.

**evidence:**

Igelstrom & Graziano 2017 (Neuropsychologia 105:70) review the network nodes of the TPJ and inferior parietal lobule: TPJa, TPJp, TPJd, TPJv and TPJc from local ICA, plus diffusion-based parcellations including Mars et al. 2012. Wilterson & Graziano 2021 (PNAS 118:e2102421118): a deep Q-learning agent given an attention schema learned to control an attention spotlight; disabling the schema after learning greatly reduced performance, and removing it before learning impaired learning. Piefke et al. 2024 (arXiv 2402.01056): the schema need not be hard-wired. Farrell, Ziman & Graziano (arXiv 2411.00983, 2024-25): with transformer-style attention, agents with a schema categorized other agents' attention more accurately, and were themselves easier for others to read. Liu, Bolotta, Zhu, Bengio & Dumas 2023 (arXiv 2305.17375): exploratory multi-agent RL in which agents built on the attention schema theory performed better. Most of this is preprints in small environments. If false: the attention schema would be only a reporting or prose layer, not a small learned controller that steers the thalamus gate.


**sources:**

- https://grazianolab.princeton.edu/sites/default/files/graziano/files/igelstrom_2017.pdf
- https://pmc.ncbi.nlm.nih.gov/articles/PMC8379943
- https://arxiv.org/pdf/2402.01056
- https://arxiv.org/abs/2411.00983v3
- https://arxiv.org/pdf/2305.17375

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** medium

### 10. Motor cortex has functionally distinct sub-areas: M1 executes; premotor cortex (PMd/PMv) specifies actions; SMA runs self-initiated sequences; pre-SMA and right...

- **claim:** Motor cortex has functionally distinct sub-areas: M1 executes; premotor cortex (PMd/PMv) specifies actions; SMA runs self-initiated sequences; pre-SMA and right inferior frontal cortex (rIFC) stop actions. A newly described somato-cognitive action network (SCAN) links action planning to the cingulo-opercular control network. Of these, action specification, sequencing, stopping and execution are useful software sub-units.

**evidence:**

Gordon et al. 2023 (Nature 617:351): precision fMRI shows 'inter-effector' regions interrupting the classic motor homunculus. They co-activate during action planning and axial movements, connect functionally to the cingulo-opercular (goal-directed control) network, and replicated across large datasets. Aron, Robbins & Poldrack 2014 (TiCS 18:177): rIFC acts as a 'brake', triggered by stop signals or unexpected events, working through fronto-basal-ganglia networks. This is contested: Swick & Chatham 2014 critique it, and a lesion study failed to replicate the rIFG result. The roles of PMd/PMv/SMA/pre-SMA are textbook (e.g., Nachev et al. 2008; from memory). A software stop/veto is worth having for safety whatever the neuroscience says.


**sources:**

- https://pmc.ncbi.nlm.nih.gov/articles/PMC10172144/
- https://pmc.ncbi.nlm.nih.gov/articles/PMC4227507
- https://pmc.ncbi.nlm.nih.gov/articles/PMC4033166

- **source_quality:** primary
- **load_bearing:** False
- **confidence:** medium

### 11. Sensory-cortex sub-areas are real: visual V1-V2-V4-IT plus MT and the dorsal stream; auditory core, belt and parabelt with an anterior 'what' stream and a poste...

- **claim:** Sensory-cortex sub-areas are real: visual V1-V2-V4-IT plus MT and the dorsal stream; auditory core, belt and parabelt with an anterior 'what' stream and a posterior 'where/how' stream. But in software one pretrained network already reproduces that hierarchy inside itself. So only stream-level sub-units add function: recognition, localization for action, and fast change detection.

**evidence:**

Rauschecker & Scott 2009 (Nat Neurosci 12:718): primate auditory cortex is a core/belt/parabelt hierarchy, with a caudal spatial/sensorimotor stream to parietal cortex and an anterior pattern ('what') stream. Tuckute et al. 2023 (PLoS Biol 21:e3002366): most audio neural networks predict auditory cortex better than a baseline; middle model stages best predict primary cortex and deeper stages non-primary cortex. Training on noisy speech and on multiple tasks helps, and some models do poorly. Yamins & DiCarlo 2016 (Nat Neurosci 19:356): the layers of a single goal-driven hierarchical CNN map onto V4 and IT. Conwell et al. 2024 (Nat Commun 15:9383): across 224 models, architecture and training objective matter little for how well a model predicts the brain; training data matters most. Bakhtiari et al. 2021 (NeurIPS): two parallel pathways trained with a self-supervised predictive loss develop ventral-like and dorsal-like specialization (mouse data). Margalit et al. 2024 (Neuron, TDANN): cortical maps emerge from the task plus a wiring constraint. If false: Gestalt would need separate V1/V4/IT or core/belt units; instead, one encoder per sense plus stream adapters is enough.


**sources:**

- https://pmc.ncbi.nlm.nih.gov/articles/PMC2846110
- https://pmc.ncbi.nlm.nih.gov/articles/PMC10718467
- https://www.doi.org/10.1038/NN.4244
- https://pmc.ncbi.nlm.nih.gov/articles/PMC11526138
- https://papers.neurips.cc/paper_files/paper/2021/file/d384dec9f5f7a64a36b5c8f03b8a6d92-Paper.pdf
- https://github.com/neuroailab/TDANN

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 12. Thousand Brains theory: each column-like learning module builds complete object models in its own reference frame, and modules reach consensus by voting over a ...

- **claim:** Thousand Brains theory: each column-like learning module builds complete object models in its own reference frame, and modules reach consensus by voting over a common Cortical Messaging Protocol. This is useful engineering for Gestalt: a shared message format and many small voting modules. But the evidence covers only 3D object perception, and the premise that the column is a universal computational unit is contested.

**evidence:**

Hawkins et al. 2019 (Front Neural Circuits) propose grid-cell-like location signals in every cortical column (about 1 mm2), with each column learning complete models. Clay et al. 2024 (arXiv 2412.18354; the Thousand Brains Project's Monty system): learning modules and sensor modules exchange 'features at poses' through the Cortical Messaging Protocol, and voting between learning modules improves robustness and speed. Thousand-Brains Systems 2025 (arXiv 2507.04494; Neural Computation) reports rapid inference from motor policies plus multi-module voting; the authors call the work early, with evaluations limited to 3D object perception. Horton & Adams 2005 (Phil Trans R Soc B): the column has failed as a unifying principle of cortical function. Haueis 2020 argues that no type of column computes a common intrinsic function. No Thousand Brains Project results on language or reasoning were found.


**sources:**

- https://frontiersin.org/articles/10.3389/fncir.2018.00121/full
- https://arxiv.org/pdf/2412.18354
- https://arxiv.org/pdf/2507.04494
- https://doi.org/10.1162/NECO.a.1508
- https://pmc.ncbi.nlm.nih.gov/articles/PMC1569491
- https://philsci-archive.pitt.edu/18192/1/Haueis_2020_The%20Death%20of%20the%20Column_Preprint.pdf

- **source_quality:** primary
- **load_bearing:** False
- **confidence:** medium

### 13. Interactive specialization and neural-network evidence support brain regions differentiating into sub-units through experience and constraints, rather than bein...

- **claim:** Interactive specialization and neural-network evidence support brain regions differentiating into sub-units through experience and constraints, rather than being specified in advance. But the specialization that emerges in LLM mixture-of-experts models is mostly syntactic, token-level and hard to interpret, not organized by meaningful domains. A growing AI therefore needs explicit, labeled splits.

**evidence:**

Johnson 2011 (Dev Cogn Neurosci 1:7): cortical regions specialize through interactions with other regions and with experience, rather than maturing on a fixed schedule. Face-processing studies show tuning to faces increasing with age while responses to non-faces shrink, though the evidence is mixed. Dobs et al. 2022 (Sci Adv 8:eabl8913): networks trained on both faces and objects spontaneously split into separate face and object systems. Achterberg et al. 2023 (Nat Mach Intell): recurrent networks that pay a wiring cost develop modular, small-world structure. Goyal et al. 2022 (ICLR): a shared workspace with limited capacity forces specialist modules to compete, which encourages specialization. Recurrent Independent Mechanisms (ICLR 2021): competing modules specialize and generalize better when conditions shift. Counterpoint: the Mixtral paper (arXiv 2401.04088) found expert assignment very similar across arXiv, PubMed and PhilPapers text, with routing following syntax more than topic. A 2026 preprint (arXiv 2601.03425) reports a domain-invariant 'standing committee' of experts; only its title was seen, so it is unverified. An engineering analog for splitting: sparse upcycling (Komatsuzaki et al., ICLR 2023) starts mixture-of-experts experts from a dense checkpoint and beats continued dense training at about 50% extra compute. If false: sub-units would be fixed at 'birth', not grown during development.


**sources:**

- https://pmc.ncbi.nlm.nih.gov/articles/PMC6987575
- https://dspace.mit.edu/handle/1721.1/148825
- https://www.cam.ac.uk/research/news/ai-system-self-organises-to-develop-features-of-brains-of-complex-organisms
- https://arxiv.org/abs/2103.01197v2
- https://iclr.cc/virtual/2021/poster/3224
- https://arxiv.org/pdf/2401.04088
- https://arxiv.org/pdf/2601.03425
- https://arxiv.org/pdf/2212.05055.pdf

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** medium

### 14. Sub-units that need an LLM do not need their own models: one base model can serve many sub-unit adapters. vLLM batches requests across several LoRA adapters and...

- **claim:** Sub-units that need an LLM do not need their own models: one base model can serve many sub-unit adapters. vLLM batches requests across several LoRA adapters and can load and unload them at runtime. The llama.cpp server can load several adapters with per-request scaling, which fits the CPU-only infant stage. However, adapters are tied to their base model, so every growth step needs the adapters retrained or transferred.

**evidence:**

vLLM docs: --enable-lora, --lora-modules, max_loras, max_lora_rank and max_cpu_loras. Requests for different adapters are batched together if max_loras is high enough. With VLLM_ALLOW_RUNTIME_LORA_UPDATING set, adapters can be added and removed at runtime through /v1/load_lora_adapter and /v1/unload_lora_adapter; LoRAResolver plugins also exist. Docs differ between versions, so check the release you deploy. llama.cpp: --lora can be repeated for several adapters; /lora-adapters sets global scales; a per-request 'lora' array of id/scale pairs overrides them (PR #10994). Requests with different LoRA settings are not batched together, and no way to load an adapter by path at runtime was found. These llama.cpp details come from secondary sources. Ostapenko et al. 2024 (ICML): a library of LoRAs with zero-shot Arrow routing generalizes to new tasks. Transfer to a new base model: Trans-LoRA (arXiv 2405.17258) uses synthetic data and reports near-lossless transfer across base models; Cross-LoRA (arXiv 2508.05232) transfers across different LLMs without training. Both are recent with limited validation. If false: each LLM sub-unit would need its own model, which does not fit a 16-24GB VRAM budget.


**sources:**

- https://docs.vllm.ai/en/stable/features/lora/
- https://docs.vllm.ai/en/v0.26.0/features/lora/
- https://www.simplified.guide/llama-cpp/server-set-lora-adapter
- https://arxiv.org/abs/2405.11157
- https://arxiv.org/pdf/2405.17258
- https://arxiv.org/pdf/2508.05232.pdf

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 15. More sub-agents is not automatically better. Multi-agent LLM systems fail often because of system design and misalignment between agents, while a small set of c...

- **claim:** More sub-agents is not automatically better. Multi-agent LLM systems fail often because of system design and misalignment between agents, while a small set of coarse modules fits human brain connectivity well. This supports a design where sub-units are mostly cheap components exchanging typed signals and only a few call the LLM.

**evidence:**

Cemri et al. 2025 (MAST, arXiv 2503.13657; NeurIPS 2025): 14 failure modes in 3 categories (system design, misalignment between agents, task verification), from 1,600+ traces across 7 frameworks. Gains on popular benchmarks are often minimal, and failures often stem from the architecture rather than the model. Stocco et al. 2021 (NeuroImage 235:118035): dynamic causal modeling of fMRI from 200 participants across 7 tasks. The Common Model of Cognition, a handful of modules (perception, motor, working memory, declarative memory, procedural/basal ganglia), outperformed six alternative brain architectures. MAP (the prefrontal finding) shows modules help when each has a narrow job whose output can be checked. Inference: broad function does not require fine-grained biological subdivision, so add a sub-unit where it contributes a signal or a learning rule. If false: wrapping every biological subdivision as its own LLM agent would be a reasonable default.


**sources:**

- https://arxiv.org/abs/2503.13657v2
- https://www.biorxiv.org/content/10.1101/703777v4.full.pdf
- https://doaj.org/article/964b3bbdaded47ae969d97d8445ce8e1

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** medium


## design_implications

- Test for admitting a sub-unit: keep it only if it has (a) its own learning rule or teaching signal, (b) its own store with different properties, (c) its own timescale or trigger, (d) a control signal another region reads and humans can inspect, or (e) a safety role that must be vetoable independently of the LLM. A sub-unit that is just another prompt to the same LLM, with no distinct data, learning or signal, is decoration: merge it.
- THALAMUS (global workspace). Build now: relay_gates (first-order nuclei: normalize, rate-limit and de-duplicate candidate items per input channel); trn_gate (TRN: apply top-down gains from PFC and the attention schema, suppress distractor channels, close sensory channels in sleep mode); ignition (intralaminar gate: score candidates by salience x goal relevance x novelty x urgency, pick one winner per cycle with hysteresis, broadcast it); arousal_state (wake/alert/drowsy/sleep state machine shared with the brainstem that sets thresholds). Grow later: pulvinar_router (decides which regions talk to which, given the current focus); md_context (holds the active task set and suppresses irrelevant ones). Skip: LGN/MGN/VPL as separate units; they are adapters inside relay_gates.
- PREFRONTAL. Build now: actor (dlPFC: the LLM proposes the next action or subgoal); working_memory (dlPFC with a basal-ganglia-style gate: a bounded, structured scratchpad whose learned write/read gates decide what enters the LLM context); evaluator (OFC/vmPFC: predicts the value or outcome of options; a small learned model first, LLM critique only when uncertain); task_decomposer (aPFC, as in MAP: breaks goals into subgoals, only for multi-step tasks). Grow later: predictor (OFC state-transition model for shallow lookahead); selector_inhibitor (vlPFC: chooses among retrieved items and suppresses prepotent wrong answers). Skip: separate rostro-caudal 'abstraction level' units.
- HIPPOCAMPUS. Build now: ec_encoder (turns workspace events into episode records: embedding, who/what/where/when, and a temporal-context vector); event_segmenter (cuts the stream into episodes at surprise peaks, as in EM-LLM, using cerebellum or logprob prediction error); dg_separator (decides new episode vs update, and gives look-alike episodes distinct sparse keys so similar days do not blur together); ca3_completer (recall from partial cues: pgvector kNN plus spreading over an entity graph, Personalized-PageRank style as in HippoRAG); ca1_comparator (compares the recalled expectation with the input; emits a novelty score that sets encoding strength and feeds dopamine); schema_store (the direct EC-to-CA1 pathway: slowly updated regularities and semantic facts, kept apart from episodes); replay_selector (sharp-wave-ripple analog: ranks episodes for idle and nightly replay by novelty x valence x RPE x recency). Skip: subiculum and CA2 as separate units.
- AMYGDALA. Build now: bla_valence (two-channel appetitive/aversive learner that maps features of topics, people, actions and host events to outcomes, updated online); cea_output (turns valence into arousal and urgency; raises ignition priority and brainstem scheduling priority); itc_extinction (stores context-tagged 'now safe' exceptions that suppress learned associations instead of deleting them, so renewal stays visible and auditable); memory_tagger (writes emotional weight into hippocampal episodes to raise their encoding and replay priority). Grow later: fast_screen (the 'low road': cheap rules or a classifier for urgent hazards such as thermal emergencies, before cortex is consulted). Skip: medial and cortical amygdala.
- INSULA. Build now: posterior_sensors (collect and normalize temperatures, power, fans, VRAM/RAM, disk, latency, error rates and queue depth); mid_allostasis (predicts the near-future body state from the job schedule and emits interoceptive prediction errors); anterior_feeling (compresses everything into a small feeling vector of energy, strain, comfort and urgency; together with ACC it raises salience and switches between idle DMN mode and task mode). mid_allostasis can reuse the cerebellum's forward-model code.
- BASAL GANGLIA. Build now: opponent_striatum (D1 Go and D2 NoGo values per context and action, OpAL*-style asymmetric learning from dopamine); gpi_gate (releases at most one action per channel when Go minus NoGo clears a threshold); stn_brake (raises that threshold globally when ACC conflict or amygdala threat is high); dopamine (VTA/SNc: TD reward-prediction error plus the CA1 novelty bonus, broadcast as the teaching signal); critic (ventral striatum: values of drive states such as curiosity, social contact, competence and rest); habit_arbiter (chooses between the dorsolateral habit cache and dorsomedial/PFC goal-directed planning by relative uncertainty, so reliable routines skip the LLM and save GPU). Grow later: wm_gate (PBWM gating of working memory, if PFC does not own it). Skip: GPe, striosome/matrix compartments, somatotopic channels.
- CEREBELLUM. Build now: forward_models (a bank of small online predictors, one 'microzone' per target: tool latency and success, action outcome, user reply delay, host load, answer length); olive_error (computes each target's prediction error, routes it to that microzone, and exports surprise to hippocampus.event_segmenter); nuclei_out (publishes predictions and corrections to motor and PFC before an action runs). Grow later: feedback_predictor (as in Boven 2023: predicts the eventual reward of a PFC decision as a provisional learning signal); granular_expansion (a shared random-feature expansion for all microzones). Skip: anatomical lobules as units; the number of microzones should grow with the number of prediction targets.
- MOTOR. Build now: premotor_spec (turns the chosen intent into a concrete, parameterized tool call or utterance with preconditions); sma_sequencer (runs learned multi-step skills and macros, and sends copies of each issued command to the cerebellum); presma_stop (an independent, non-LLM veto: dry-run previews for risky or irreversible actions, rate limits, kill switch); m1_executor (performs the call and captures results and errors). Skip: somatotopic maps and a SCAN analog.
- DEFAULT MODE NETWORK (idle mode). Build now: topic_picker (midline core: chooses idle-thought topics from unresolved goals, self-relevance and recent salience; scoring, not LLM); mtl_simulator (medial-temporal subsystem: recombines episodes from hippocampus.replay_selector into future or counterfactual scenarios and self-made practice tasks); social_rehearsal (dorsomedial subsystem: rehearses conversations and predictions about the user, using the shared other-model). The nightly pipeline (replay, then training, then safety gates) can be orchestrated here or by the brainstem.
- TEMPOROPARIETAL JUNCTION / ATTENTION SCHEMA. Build now: reorienting (TPJa, the ventral attention 'circuit breaker': detects unexpected, goal-relevant events and interrupts the current focus, with a learned threshold); attention_schema (a small learned model of Gestalt's own attention: what, why, for how long, and what is likely next; it steers thalamus.trn_gate and ignition and answers 'what are you focused on?'). Grow later: other_attention (TPJp: a model of the user's attention and beliefs, shared with self_model.other_models). Ship it with a lesion test, because evidence at LLM scale is missing.
- METACOGNITION (ACC and frontopolar). Build now: conflict_monitor (dACC: detects disagreement among candidates or regions and likely errors; drives basal_ganglia.stn_brake); control_allocator (dACC, expected value of control: sets the compute budget for each thought, meaning model size, number of samples, search depth and whether to retrieve, from expected payoff minus cost; the key sub-unit on a single GPU); confidence (lateral aPFC: a calibrated confidence for each answer, recalibrated against outcomes); explore_branch (frontopolar: keeps alternative goals pending, adds information bonuses for directed exploration, decides when to switch goals). Grow later: metamemory (feeling of knowing: predicts whether memory or the web can answer before retrieving).
- SELF-MODEL (medial PFC). Build now: self_schema (anteromedial PFC: versioned beliefs about Gestalt's traits, skills, preferences and developmental stage, changed only with evidence); self_relevance (vmPFC: tags incoming items by relevance to its own goals and identity, for ignition and memory encoding); other_models (dmPFC: models of each person, such as the user, shared with TPJ and DMN); narrator (an autobiographical summary kept as data, not in weights, so personality survives base-model upgrades).
- AUDITORY (later): core_frontend (voice-activity and onset detection, features); what_stream (speech recognition, speaker ID, sound-event classification, prosody sent to the amygdala); how_stream (turn-taking: when to listen and when to speak). Skip: core/belt/parabelt as separate units, and sound localization unless there is a microphone array. VISUAL (later): ventral_recognizer (one pretrained vision encoder or VLM for objects, scenes and text, replacing V1-IT); motion_change (MT-like: cheap frame differencing that triggers attention); dorsal_locator (grounding: bounding boxes and screen/UI coordinates for actions). Skip: V1/V2/V4 units.
- Packaging: build sub-units as in-process asyncio modules inside the existing region containers. Give each one its own NATS subject, e.g. brain.<region>.<subunit>.<signal>. NATS '*' and '>' wildcards let a region or debugger subscribe to all of its sub-units (https://docs.nats.io/nats-concepts/subjects). That gives about 48 build-now sub-units, about 10 later and 6 sensory later, while the container count stays at about 20.
- Build four reusable templates. OnlinePredictor (the cerebellar microzone), reused by insula.mid_allostasis, attention_schema, metacognition.confidence and event_segmenter. OpponentValueLearner (Go/NoGo), reused by amygdala.bla_valence's two channels. Gate (threshold, brake and hysteresis), used by thalamus.ignition, gpi_gate, stn_brake and motor.presma_stop. LLMRole (a prompt or LoRA role on the shared base model).
- Use one common message envelope for all sub-units, borrowing the idea of the Thousand Brains Project's Cortical Messaging Protocol. Fields: source sub-unit, type, content or reference, embedding id, confidence, salience, valence, causal parent id, timestamp, and model/adapter version. With a shared envelope, sub-units can be swapped, split, removed for testing, or made to vote. Use voting only where it is cheap, for example ensembles of small predictors. Use LLM self-consistency only when control_allocator judges it worth the cost.
- Compute: about 8 sub-units at most should call the LLM: actor, evaluator (fallback only), task_decomposer, ec_encoder extraction, mtl_simulator, social_rehearsal, narrator and premotor_spec. In the CPU infant stage they are just different prompts to the same small model. Later they become LoRA adapters on one shared base model, served by the brainstem: vLLM multi-LoRA on the GPU, or llama.cpp per-request LoRA on CPU. Everything else is a small model (online regression, MLPs), an algorithm, or SQL/pgvector.
- Lesion tests: every sub-unit ships with a test that disables it and measures the effect in the evaluation suite, like the attention-schema lesion experiments. If disabling it has no measurable effect after a set trial period, merge it into its parent. This makes 'decoration vs function' measurable.
- Differentiation during development (interactive specialization): each region is 'born' with only its 1-2 most essential sub-units. Log the workload; propose a split when there is evidence such as a bimodal error profile, distinct input clusters, or conflicting updates. A split copies the parent's state or adapter into two labeled children (sparse-upcycling style), keeps them only if lesion tests show a benefit, and goes through the nightly safety gates. Large splits need the user's approval and are logged as developmental milestones. Do not rely on emergent MoE-style routing to create interpretable sub-units.
- Limit bandwidth and chatter: each region may submit at most k items to the workspace per cycle, so its sub-units compete locally (as in Goyal et al. 2022). Sub-units exchange typed signals rather than LLM-to-LLM conversation; only the PFC actor composes language. This avoids the agent-misalignment failures documented by MAST.
- Teaching signals and safety: use TD reward-prediction error as the default dopamine signal, but log the raw timing of events so an ANCCR-style causal-contingency learner can be tested later. Make motor.presma_stop and basal_ganglia.stn_brake deterministic code with no LLM dependency. itc_extinction never deletes associations, which keeps the history of what was unlearned auditable.
- Growth upgrades: sub-unit LoRAs belong to one base model. At each base-model upgrade, retrain them from hippocampal replay data or distill them with synthetic data (Trans-LoRA style). Keep each sub-unit's training set versioned in Postgres so its adapter can be rebuilt.

## open_questions

- Does an attention schema improve LLM-centered agents? Evidence so far comes only from small reinforcement-learning and transformer-attention agents. A lesion test on Gestalt would be the first real test.
- Do MAP-style prefrontal modules help with small local models (1-8B) in the infant stage? Only GPT-4 and Llama3-70B were tested. The number of LLM calls and the latency per decision were not verified (full text not retrieved).
- How fine should the cerebellar microzones be: one per prediction target, or one per domain? How many online predictors can run on CPU without drift, and how should drift be detected?
- Which statistics should trigger a developmental split or merge of sub-units, and what caps should stop sub-units from multiplying?
- Naming and organization: should Gestalt's 'thalamus' stay the global workspace, or be split into a 'workspace' for selection and broadcast (frontoparietal in Global Workspace Theory) and a 'thalamus' for the TRN gate, relays and arousal? The fidelity of the choice matters less than keeping the sub-unit functions explicit.
- Dopamine teaching signal: reward-prediction error (dominant view) vs ANCCR causal contingency (Jeong et al. 2022). Which works better for Gestalt's drives and curiosity? This could be tested offline on logged events.
- How should personality continuity be measured across base-model upgrades, when every LLM sub-unit adapter has to be retrained or transferred?
- Verification gap: www.nature.com and pmc.ncbi.nlm.nih.gov could not be reached from this session; they must be allowed in the session's network settings to check full texts. Details still unverified include MAP's ablations and costs, Shine 2023's core vs matrix discussion, Duvarci & Pare's intercalated-cell circuit details, and Fang 2025's methods.

