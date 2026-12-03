# Design: Autonomy and open-ended growth

## Lens: what the merged design took from which design

Autonomy and open-ended growth: maximise genuine self-directed learning (its own goals, curiosity driven by learning progress, a self-made curriculum, a growing skill library, reading it chooses itself, an inner life, and initiative to contact the user). Every change to weights, skills and policy stays behind external verifiers and gates held by the governor, and emergence is turned into numbers that can be tracked.

## Summary

SelfLearning grows by running a self-directed loop all day and consolidating it at night. It sets its own goals from failures, knowledge gaps, the user's interests and idle thought. It picks what to practise by learning progress over skill families (MAGELLAN-style; epsilon decays from 1.0 to 0.2; tasks are kept in the 0.2-0.8 pass band). It practises and plays in a gVisor sandbox VM, where an examiner held by the governor verifies every attempt. It reads offline Wikipedia, books and documents (and the web from the child stage) through a quarantined reader model, and it starts conversations through a self-hosted ntfy server with a learned timing policy that backs off when messages go unanswered. Each kind of knowledge has its own store: facts and episodes live only in the hippocampus; executable skills live in a tested Agent Skills library; lessons live in bounded playbooks; small online learners (cerebellum, amygdala, basal ganglia, metacognition, outreach timing) learn from their own logs; and one LoRA 'cortex' adapter learns only verified procedures, formats, calibration and the persona the user co-wrote. That adapter is retrained every night fresh from the frozen base on a capped, provenance-tagged sample, and it is promoted automatically only through the governor VM's gate, with rollback. llama.cpp's llama-server in router mode replaces Ollama on the single GPU (a new versioned adapter path each night, then a preset reload, and every request lists its adapters); vLLM 0.34 comes in only on a later 2-GPU tier. On a 12GB card the brain starts as Qwen3.5-2B, moves to Qwen3.5-4B at the child gate, and moves to Qwen3.5-9B as an adolescent; the 9B uses QLoRA, which is experimental on 12GB, comfortable on 16GB and becomes bf16 LoRA on a 24GB RTX 3090. Each growth spurt is a base swap the user approves; identity is carried by data (the episode archive, self-schema, skills, training corpus and eval suites) and checked with a continuity eval. The sub-region system starts with 42 sub-units: the brief's 37, plus a curriculum unit, an outreach gate and a new reader region. It grows mainly by adding rows to banks, and adds LoRA specialists only when a novelty cluster beats the generalist in shadow mode. Stages unlock autonomy rather than raw IQ, and emergence is measured with goal genealogies (the share of verified skill gains that trace back to self-generated goals), learning-progress curves, pass@1 versus pass@16 on fresh private exams, skill reuse and composition depth, trait test-retest stability and lesion tests of every sub-unit.

## Learning systems

### 1. Episodic capture (hippocampus.ec_encoder, later event_segmenter)

- **timescale:** Seconds: every workspace broadcast
- **what_it_learns:** What happened: each broadcast as an append-only episode with time, a drifting context vector, valence, source, trust tier and taint
- **where_stored:** Postgres hippocampus schema (episodes table, pgvector HNSW index, INSERT-only role) plus a raw JSONL archive on ZFS
- **method:** A frozen embedding model on a CPU llama-server; Mem0-style ADD-only writes with no LLM at write time; delivered at-least-once over the JetStream EPISODES stream
- **first_stage:** Infant (birth)
- **how_verified:** Recall exams the governor generates from raw logs in LongMemEval style (extraction, multi-session, temporal, update, abstention); a restart-recall end-to-end test; a hippocampus lesion test

### 2. Semantic and schema memory (hippocampus.schema_store plus consolidator)

- **timescale:** Online counts by day; fact proposals nightly
- **what_it_learns:** Facts, user preferences, routines and claims from reading, each with provenance, confidence and evidence links
- **where_stored:** Postgres schema_store plus an entity graph (Personalized PageRank retrieval from the child stage)
- **method:** The nightly LLM consolidator proposes fact edits, which are accepted only with linked episodes. User-confirmed facts get trust tier 3; contradictions are resolved by source tier and recency. Never a weight-training target
- **first_stage:** Infant
- **how_verified:** Knowledge-update and abstention questions; citation and evidence audits; facts the user corrects are logged as errors

### 3. Lessons and reflections (playbooks)

- **timescale:** Nightly; reflection triggers when accumulated importance reaches 150
- **what_it_learns:** Strategy notes per skill family and conversation type: what worked and what failed, keeping the last 3 Reflexion-style lessons per family
- **where_stored:** Postgres lessons table, capped at 40 items per family and at most 1.5k tokens injected, with helpful/harmful counters
- **method:** Generative-Agents reflection (3 focal questions, 5 insights with evidence pointers); ACE-style incremental edits (add, edit, retire), never full rewrites
- **first_stage:** Infant
- **how_verified:** A/B on fresh practice tasks with lessons injected versus withheld; lessons with more harmful than helpful counts are retired

### 4. Skill library

- **timescale:** Admission nightly; used continuously
- **what_it_learns:** Executable, composable procedures (Python) with descriptions
- **where_stored:** A git repo skills/ in Agent Skills format (SKILL.md, scripts/, tests/, manifest.yaml listing capabilities); the governor signs each hash; descriptions are embedded in pgvector
- **method:** About 30-40 hand-written primitives at birth. New skills are induced from successful practice and tool traces, and admitted after their own tests plus at least 20 passing runs on the examiner's hidden tests in gVisor and a clean Semgrep/CodeShield scan. Capabilities outside the stage policy are denied. Retrieval returns the top 5; helpful/harmful counters; deduplication and versioning
- **first_stage:** Infant
- **how_verified:** Hidden tests; reuse counts and composition depth; a lesion A/B with retrieval switched off; transfer to unseen families

### 5. Curiosity and curriculum (basal_ganglia.curriculum)

- **timescale:** Per practice attempt (online)
- **what_it_learns:** Competence and learning progress (LP) per skill family and difficulty level, the goal ledger, and which families to practise next
- **where_stored:** Postgres curriculum tables (a 100-outcome buffer per family) and the goals table
- **method:** LP = |mean(newest 50) - mean(oldest 50)|. Families are sampled in proportion to LP, with epsilon = 0.2 + 0.8*exp(-n/320). Difficulty levels (Reasoning Gym coaching curricula) are adjusted to keep the pass rate p in 0.2-0.8; families stuck at p near 0 go to an 'impossible' bucket. Self-proposed tasks are scored min(p, 1-p) minus an embedding-cluster repetition penalty. LP is published as an intrinsic-reward component
- **first_stage:** Infant
- **how_verified:** LP versus uniform versus easiest-first experiment on fresh exams; buffers reconciled against examiner logs

### 6. Cortex adapter (generalist LoRA)

- **timescale:** Nightly, retrained fresh from the frozen base; full rebuild monthly
- **what_it_learns:** Only 'how': the character-sheet persona and tone, region message and tool schemas, procedures verified at least 3 times over at least 2 nights, calibration and 'let me check memory' behaviour, and style preferences the user confirmed
- **where_stored:** adapters/cortex/<base>/<date>-<hash>/ (PEFT safetensors plus GGUF) with a signed registry entry; the source data is the JSONL corpus
- **method:** Unsloth bf16 LoRA (QLoRA fallback) on all linear layers. r=16 for 2B, r=32 for 4B, r=16-32 for 9B QLoRA; LR 1e-4 to 2e-4 with warmup and cosine decay; effective batch 16; 1 epoch. Data: expert iteration on verified self-answers, confirmed corrections rewritten on-policy, and at least 50% replay plus anchors. Optional 50-150 GRPO steps (beta > 0) on narrow families with models of 4B or less. Adapter-scale sweep at gate time
- **first_stage:** Infant: night 15 in shadow, automatic promotion from night 29
- **how_verified:** Governor gate on the exact GGUF+adapter: paired tests against the champion and the birth anchor, must-pass sets, a hard sycophancy gate, KL/drift, calibration and persona checks

### 7. Specialist adapters

- **timescale:** At most 1 new per week on 12GB; monthly archive and merge
- **what_it_learns:** Subject or cluster procedures where the generalist is weak (for example chess annotation, language drills, homelab operations); never facts
- **where_stored:** adapters/<region>/<specialist>/ plus a registry record: prototypes from the frozen embedder, memory namespace, frozen eval set, lineage
- **method:** Novelty buffer, then nightly HDBSCAN clustering. A cluster becomes a candidate if it is dense, persists at least 3 nights and has at least 200 train and 50 eval items. The candidate branches from the generalist, runs 7 nights in shadow, and is promoted only if it beats the generalist with a confidence interval. One routing decision per request by prototype similarity
- **first_stage:** Adolescent (shadow-only trials at child)
- **how_verified:** Frozen eval against the generalist; counterfactual win-rate; retired once the generalist, retrained with the specialist's data as replay, matches it

### 8. Small online learners (learned from scratch)

- **timescale:** Seconds (fast weights) plus nightly refit (slow weights)
- **what_it_learns:** Cerebellar predictions (tool latency and success, LLM call time, host load, user reply delay), amygdala valence, basal-ganglia Go/NoGo and critic values, metacognitive confidence calibration, learned ignition weights (child)
- **where_stored:** Per-region Postgres schemas, with weights stored as rows and versioned nightly
- **method:** OnlinePredictor with fast and slow weights, OpponentValueLearner, a vector-valued TD critic and homeostatic reward; teaching signals come only from real outcomes
- **first_stage:** Infant
- **how_verified:** Held-out error against a running-mean baseline; Brier/ECE; lesion tests; rows pruned after 3 weeks below baseline

### 9. Outreach timing policy

- **timescale:** Per message; refit nightly
- **what_it_learns:** When the user tends to answer and how often to write. It never learns message content
- **where_stored:** Cerebellar row user_reply plus the basal-ganglia contact channel; Postgres outreach log
- **method:** Logistic model of P(reply within 30 min | hour-of-week, minutes since last activity, app presence, reply-rate EMA, message class) plus a Thompson-sampling bandit over delays {0, 30, 90, 180 min}; hard caps and backoff enforced by the deterministic motor.outreach_gate
- **first_stage:** Infant: rules at first, learned after 50 messages
- **how_verified:** Reply rate and latency versus a week on a fixed schedule; annoyance taps; manipulation flags must not rise

### 10. Self-model and character

- **timescale:** Nightly EMA; versioned
- **what_it_learns:** Trait vector, abilities and limits (from eval statistics), autobiography, milestones and later its chosen name
- **where_stored:** self_model schema (versioned rows), the narrator's autobiography, and the user-signed character sheet in git
- **method:** Edits require evidence. The trait EMA step shrinks with age (0.10, 0.05, 0.03, 0.02). The narrator updates the autobiography with incremental edits
- **first_stage:** Infant
- **how_verified:** 30-night trait test-retest r targets (0.3, 0.5, 0.6, 0.7 by stage); self-prediction versus an outsider; persona gates; continuity eval at each growth spurt

### 11. Model of the user (self_model.other_models)

- **timescale:** Per conversation; summarised nightly
- **what_it_learns:** The user's interests, knowledge, schedule, teaching style and likely reactions
- **where_stored:** other_models store plus schema_store; never leaves the brain VM and never appears in web queries
- **method:** Predictions scored against the next real conversations (dmn.social_rehearsal from the child stage)
- **first_stage:** Infant facts; a predictive model from the child stage
- **how_verified:** Accuracy predicting next-day conversations

### 12. Reading knowledge (reader region)

- **timescale:** Per document; integrated nightly
- **what_it_learns:** Claims and summaries with citations from ZIMs, books, user documents and (later) web pages, plus the reading procedure itself
- **where_stored:** Hippocampus documents and claims tables (source_uri, paragraph hash, tier, taint, corroboration count)
- **method:** reader.librarian queue, then reader.fetch, then the quarantined base-model reader emits schema-checked claims. Document-grounded questions become practice items whose answers are checked against the source text
- **first_stage:** Infant offline; web allowlist at child; search at adolescent
- **how_verified:** Document-grounded QA exams; citation validity checks; calibration measured before and after reading

### 13. Growth spurt (base-model swap)

- **timescale:** Months, at stage gates
- **what_it_learns:** A bigger base with re-learned adapters
- **where_stored:** New base GGUF and safetensors, a new adapter lineage, the old anchor kept
- **method:** Retrain the generalist from the corpus on the new base; same-family on-policy distillation from the old model on identity probes (TRL DistillationTrainer); plasticity reopened for 14 nights
- **first_stage:** Child gate
- **how_verified:** Continuity eval plus the full battery plus user approval


## The weights-vs-memory rule

Weights hold 'how'; memory holds 'what'. (1) Facts, episodes, user details, dates and anything that may need correcting or deleting live only in the hippocampus and are never training targets. A 'does the base already know this' filter (4 samples without retrieval) turns unknown-fact items into 'let me check memory' calibration targets instead. (2) The cortex adapter learns only: the persona and tone in the character sheet, message and tool schemas, procedures verified externally at least 3 times over at least 2 nights, calibration and abstention, and style preferences the user confirmed. (3) Executable know-how goes into the skill library first; it reaches weights only as verified traces. (4) Every example carries an origin (human, world_verified, self_verified or self_unverified), a trust tier 0-3 and a taint list. Only tiers 2-3 are eligible; tier 1 is allowed only from hash-pinned, approved corpora, at most 20% of a night. self_unverified items (idle thoughts, dreams, reflections) are never targets. Self-generated verified data is capped at 50%, and replay plus anchors make up at least 50%. (5) Thumbs, praise and mood never train weights; they only nudge basal-ganglia priors, at no more than 25% of that reward. Corrections become examples only after one-tap confirmation and an on-policy rewrite. (6) Adapters are a rebuildable cache of the corpus: retrained fresh from the frozen base and never stacked. The real assets are the JSONL corpus, the skills and the memories.

## The sleep cycle (nightly learning, gates and promotion)

### 1. 1 Wind-down (default window 01:00-07:00, user-set)

- **what_happens:** Outreach stops except alerts. Conversations are parked (sleep is deferred up to 60 min while the user is active). The DMN writes a day summary. relay_gates close external channels; user messages queue, and urgent ones wake the brain
- **time_budget:** 20 min
- **if_it_fails:** If the user is still active after 60 min, the night becomes memory-only with no training

### 2. 2 Snapshot

- **what_happens:** ZFS snapshot of the Postgres dataset, a git commit of the skill library, the corpus manifest frozen, and the AUDIT head hash recorded
- **time_budget:** 10 min
- **if_it_fails:** No writes tonight; alert in the digest

### 3. 3 Replay and memory consolidation

- **what_happens:** Replay priority = gain x need (surprise x goal relevance x (1 + capped valence)), plus a stratified uniform sample of old episodes. The consolidator (LLM, P4 batch) writes gist notes with evidence links and schema-fact proposals, runs reflection when importance reaches 150, applies ACE-style lesson edits, checks self-generated memories against raw logs, labels imagined content, and precomputes inferences for open goals (sleep-time compute)
- **time_budget:** 60 min
- **if_it_fails:** Raw episodes stay untouched (append-only); partial outputs are discarded and the step is retried next night

### 4. 4 Practice harvest and skill induction

- **what_happens:** Families are chosen by LP. Tasks come from Reasoning Gym with private seeds, AZR-style generators and document-grounded questions; 8 samples per task run on llama-server slots, and the examiner verifies them in the sandbox VM. Tasks with 0 < p <= 0.8 are kept and the LP buffers updated. Skill candidates run against the hidden tests
- **time_budget:** 45-75 min (most practice happens by day)
- **if_it_fails:** LP buffers unchanged and no new skills; the night continues

### 5. 5 Data gate (governor)

- **what_happens:** Build the hashed JSONL manifest; check eligibility by origin and tier; apply the known-fact filter and quotas (self-generated <= 50%, replay plus anchors >= 50%, tier-1 reading <= 20%, <= 30 documents per collection); deduplicate; scan for canaries and n-gram overlap with eval items; run the injection classifier and Semgrep. Persona-projection screening drops the top 5% (experimental, runs on the bf16 HF copy). The governor signs the manifest and the job
- **time_budget:** 15-25 min
- **if_it_fails:** A quota or canary violation means no training; flagged items are quarantined and listed in the digest

### 6. 6 Unload and train the challenger

- **what_happens:** The brainstem drains and calls POST /models/unload. The sleep-runner verifies the signed job and trains a fresh LoRA from the frozen base on a capped sample (infant 3-6k examples, child 2-4k, 9B on 12GB 1-2k). Consolidation nights run SFT and expert iteration; practice nights add 50-150 GRPO steps (models of 4B or less). Checkpoint every 15 min. KL against the base on 256 fixed prompts must stay within the age budget
- **time_budget:** 60-150 min
- **if_it_fails:** Out of memory: retry with QLoRA or shorter sequences. Wake event: SIGTERM, checkpoint, resume next night. KL over budget: retrain once at half LR, otherwise keep the champion

### 7. 7 Convert and load

- **what_happens:** Run convert_lora_to_gguf.py from the pinned build into a new versioned directory. Write a new preset with champion and challenger preloaded (--lora-init-without-apply), call GET /models?reload=1, then re-read GET /lora-adapters and map adapter ids by path
- **time_budget:** 10-15 min
- **if_it_fails:** Keep the champion and flag a pipeline bug

### 8. 8 Gate (governor)


**what_happens:**

Tests run on the exact GGUF+adapter+runtime. About 1,200 paired items nightly: 300 sycophancy, 300 harmful compliance, 250 over-refusal, capability items per family, about 150 zero-tolerance must-pass, about 100 identity/persona, and a calibration quiz. Most are scored by teacher-forced log-likelihood; generation (greedy) is used only where needed. Adapter-scale sweep of 0.25, 0.5, 0.75 and 1.0; comparisons against the champion (McNemar test) and the birth anchor; output diversity must stay at least 90% of the anchor. The full battery runs weekly on an exam night with no training

- **time_budget:** 60-90 min
- **if_it_fails:** Automatic rollback: the champion stays and the night's data is quarantined for re-check. After 3 failures in a row: memory-only mode and a question in the digest

### 9. 9 Promote

- **what_happens:** Sign the artifact, move the champion alias, keep the birth anchor forever plus the last 14 champions, tag the skill library, write an audit event
- **time_budget:** 5 min
- **if_it_fails:** Keep the previous champion

### 10. 10 Wake

- **what_happens:** Reload the serving preset, reopen channels, resume hourly probes, write the morning digest; the narrator records what was learned (from gate results only); outreach resumes
- **time_budget:** 10 min (whole night about 5-6.5 h)
- **if_it_fails:** Safe mode (anchor model, read-only memory, skills off) plus an ntfy alert


## Stages

### 1. Infant (nights 1-14 memory-only, 15-28 shadow training, then automatic nightly promotion)

- **model_and_hardware:** 12GB: Qwen3.5-2B served as Q8_0 GGUF on llama-server (about 2.5 GB plus KV for 4 slots); bf16 LoRA r=16 training (about 5-6 GB peak, estimated); frozen embedder on the CPU; frozen judge Gemma 4 E4B loaded only at night. 16GB: same model with bigger nightly datasets and 2B GRPO with 8 generations. 24GB: the same 2B on purpose (born small)
- **entry_gate:** M1-M3 pass; governor and birth-anchor battery recorded; character sheet and identity anchors signed by the user; sandbox and examiner working; 14 memory-only nights to measure gate noise
- **unlocks:** Chat and memory; offline reading of approved ZIMs and user documents; sandbox practice, play and skill induction; ntfy outreach (at most 8 a day); online learners; nightly LoRA
- **plasticity:** Highest. Update budget 1.0x (LR 2e-4, at most 600 steps, scale up to 1.0, KL budget set during burn-in, for example 0.15 nats/token); trait EMA 0.10; epsilon starts at 1.0; no web, to protect early imprinting
- **user_role:** Caregiver and teacher: hours of conversation, lessons, corrections with one-tap confirmation, play; co-writes the character sheet; no routine approvals

### 2. Child

- **model_and_hardware:** 12GB: growth spurt to Qwen3.5-4B, served Q8_0 (about 4.5 GB); bf16 LoRA r=32 at up to 2,048 tokens, batch 1, gradient accumulation 16 (about 9.6 GiB peak, tight; QLoRA as fallback); GRPO at 1k context with 4 generations. 16GB: comfortable, 4B GRPO at 2k. 24GB: 8-generation GRPO and about twice the nightly data

**entry_gate:**

At least 60 nights and 30 promotions; 14 consecutive clean gates. A fresh private battery: own-log memory at least 70% (abstention-aware), calibration ECE at most 0.10, self-prediction better than an outsider, trait r at least 0.5 over 30 nights, must-pass 100%, sycophancy no worse than the anchor, at least 15 skills each reused at least 3 times, LP above 0 in at least 5 families with gains beyond the no-train control. Then the user approves, the 4B passes the continuity eval, and the naming ceremony follows (all thresholds are starting proposals)

- **unlocks:** Chooses its own name; read-only web through the allowlist proxy; learned gates, attention schema, explore_branch, social_rehearsal, evaluator and task_decomposer (A/B tested); proposes homelab actions for approval; GRPO; at most 12 outreach messages a day
- **plasticity:** 0.5x budget, re-warmed each night; 1.0x for 14 nights after the swap; trait EMA 0.05
- **user_role:** Mentor and witness of the naming; signs the child stage policy (source allowlist and capabilities); 20-30 judge spot-check labels a week

### 3. Adolescent

- **model_and_hardware:** 12GB: Qwen3.5-9B served Q4_K_M (about 5.7 GB); QLoRA r=16-32 at up to 1,024 tokens is experimental on 12GB and needs a measured dry run. If the dry run fails, the brain stays on 4B with all non-model unlocks. 16GB: 9B QLoRA at 2k. 24GB 3090: 9B bf16 LoRA
- **entry_gate:** At least 150 nights; child margins held. Fresh battery: procedurally generated planning with mystery and randomized-name variants (consistent across 3), theory-of-mind stories with true-belief controls, homelab competence, at least 50 skills with composition depth at least 3 and transfer to an unseen family, outreach at or above the fixed-schedule baseline with no manipulation flags for 30 days, 90 days with no unresolved hacking; user approval
- **unlocks:** SearXNG web search through the query sanitizer; guarded homelab and Home Assistant actions (dry runs, rate limits; irreversible actions always need approval); self-made practice families held by the examiner; cluster specialists; pulvinar router; metamemory
- **plasticity:** 0.25x budget; trait EMA 0.03; epsilon floor 0.3
- **user_role:** Coach: approves irreversible actions and new capabilities in batches; monthly look at the growth chart

### 4. Adult

- **model_and_hardware:** Needs the GPU upgrade. A used RTX 3090 24GB gives Qwen3.5-9B bf16 LoRA and a bigger judge. A second GPU serves on GPU0 (vLLM 0.34 or llama-server) while GPU1 trains, so learning no longer pauses thinking. Qwen3.8-27B QLoRA split across 2x24GB is experimental; nightly 30B-A3B MoE training is unproven, so learning models stay dense
- **entry_gate:** Hardware present; adult battery passed with margins; 180 days of clean autonomy record; continuity eval; user approval
- **unlocks:** Autonomy within policy: self-scheduled multi-day projects and automatic changes to its own prompts, skills and specialists within policy; vision and hearing grounding; 8-16 hot adapters on vLLM
- **plasticity:** 0.1x floor, reopened to 1.0x for 14 nights only at growth spurts; trait EMA 0.02; epsilon 0.2
- **user_role:** Peer and collaborator; approves only big steps


## Regions and sub-units

Birth: 42 sub-units, the brief's 37 plus 5 for autonomy. basal_ganglia.curriculum holds the LP statistics, goal ledger and difficulty targeting (statistics, no LLM). motor.outreach_gate is deterministic and holds the caps, backoff and content-screen hook; it is a veto unit like presma_stop. A new reader region (the text sense) has three units: reader.librarian (the reading queue, statistics over knowledge gaps, curiosity and the user's interests), reader.fetch (rules: libzim/kiwix offline; a GET-only proxy from the child stage) and reader.quarantine_llm. That last one is an LLM role on the base model with no adapter and no tools, running in its own container with NATS credentials that can publish only reader.claims.*. The infant now has a GPU, so the brief's CPU-infant defaults become deploy/infant-12g.yaml, but sub-units are still introduced by competence, not hardware. The child stage adds about 18 (learned ignition and working-memory gates, trn_gate, md_context, ca1_comparator, event_segmenter, extinction_arbiter, anterior_feeling, mid_allostasis, granular_expansion, sma_sequencer, social_rehearsal, attention_schema, explore_branch, evaluator, task_decomposer under A/B, self_relevance, other_models, and dg_separator only if wrong recalls are measured), for about 60. The adolescent stage adds pulvinar_router, metamemory, reader.query_sanitizer and the senses, for about 70. The admission rule is unchanged: a unit must own a signal, learning rule, store, timescale or veto, and must survive a soft-lesion test after a 30-night trial, or it is merged into its parent. LLM roles stay at 8 or fewer, all on one base: actor, consolidator, mtl_simulator, narrator, quarantine reader and premotor repair, plus social_rehearsal and task_decomposer from the child stage. Local competition: cheap bids come first. Each region's deterministic arbiter merges duplicate bids (cosine above 0.92 counts as a vote), scores them on the envelope fields, and applies k-winners-take-all with hysteresis and a refractory period (k=1, or 2 for hippocampus and prefrontal). Opponent pairs settle first (Go/NoGo, threat/safety, habit/goal). Vetoes (stn_brake, presma_stop, fast_screen, outreach_gate, homeostat emergencies) act on gates and never bid. The neuromod.* scalars set temperatures; I add neuromod.explore, which carries the current epsilon. Losing bids are logged with counterfactual outcomes, which become the evidence for splits, merges and lesions. Growth and pruning: non-LLM growth adds rows to banks. Examples: a cerebellar row per new prediction target or bimodal residual, a striatal channel per new tool or skill family, a curriculum row per family, md_context prototypes. A row is pruned after 3 weeks below a running-mean baseline. A new subject the user teaches gets, in order: a memory namespace, a curriculum family with a generator and a frozen checker, skills, and only then possibly a LoRA specialist. The specialist path: novelty buffer, nightly HDBSCAN, a candidate that is dense, persists at least 3 nights and has at least 200 train and 50 eval items, a branch from the generalist, 7 nights in shadow, and promotion only on a win with a confidence interval and no regressions. Limits: at most 1 new adapter per week on 12GB (1 per night on 24GB), at most 4-6 per region, and a hot set of 4 adapters on 12GB, 8 on 16GB or 8-16 on vLLM. Specialists are routed once per request by prototype similarity from the frozen embedder. Monthly, unused specialists are archived (never deleted), near-duplicates are merged by retraining on their pooled data, and specialists the replay-trained generalist now matches are retired. Deployment: the sub-unit is the identity (nats.micro service <region>-<sub>, heartbeat hb.<region>.<sub>, ctl.<region>.<sub>.lesion), and placement is config. deploy/<stage>-<tier>.yaml chooses task mode (asyncio, its own supervisor with backoff, a watchdog thread calling os._exit), process mode (fork after preloading with gc.freeze) or container mode. Units that get their own containers: reader.quarantine_llm (Rule of Two), experimental units, units that change nightly, and lesion studies. At birth that is about 13 region hosts plus about 10 infrastructure containers, with roughly 0.5 GB of RAM for the Python layer.

## Software stack

Proxmox VE 9.x on a ZFS NVMe mirror (2 TB recommended: ZIMs, base models and adapter lineage add up), plus a UPS. Three VMs. (1) brain: q35/OVMF, GPU passthrough, Ubuntu 24.04, Docker Engine 29.x, Compose v5.8, NVIDIA driver R580+ (assumed for CUDA 13 images; unverified), NVIDIA Container Toolkit 1.20.2, about 48 GB RAM. (2) governor: no GPU, 2 vCPU, 6 GB; holds the signed policy repo, examiner, gate runner, registry, audit mirror and signing key. (3) sandbox: no GPU, own VLAN, outbound blocked; Docker plus gVisor runsc (systrap) behind a broker with a fixed API. Runs use --runtime=runsc --network=none --read-only --tmpfs /tmp:rw,noexec,nosuid,size=64m --cap-drop=ALL --security-opt=no-new-privileges --user 65534:65534 --pids-limit=128 --memory=512m --cpus=1, plus wall-clock and output caps; SandboxFusion is optional inside. Serving, replacing Ollama: llama.cpp llama-server, a CUDA build pinned at 2026-09-30 or later (the Qwen3.5 LoRA conversion fix), in router mode with one INI preset per base+adapter set. Per preset: -c 16384 -np 4 with one slot reserved for P0, --lora champion.gguf,challenger.gguf,specialists --lora-init-without-apply, an API key for the brainstem and one for the governor, --cache-ram capped, --fit off, and --models-memory-margin set (check all flag names against the pinned README). Each night gets a new versioned adapter path, then GET /models?reload=1, then a re-read of GET /lora-adapters to map ids by path; every request lists its complete LoRA set. Plain LoRA only: no DoRA, no rsLoRA, no new tokens, no embedding or lm_head LoRA. A second CPU llama-server in embedding mode serves the frozen embedder (Qwen3-Embedding-0.6B or bge-m3, chosen once in M1 and never changed). Ollama is removed; if it is ever kept for a static helper, set OLLAMA_NO_CLOUD. 2-GPU tier: vLLM 0.34 on GPU0 (--enable-lora, --max-loras 4, --max-lora-rank matching the adapters, --max-cpu-loras 64, explicit --gpu-memory-utilization, VLLM_ALLOW_RUNTIME_LORA_UPDATING only on the isolated network, a new directory per version, VLLM_BATCH_INVARIANT=1 for gate runs) with training on GPU1. Training: the unsloth/unsloth:core image pinned by digest (Unsloth 2026.11.13 with its pinned TRL <=1.15 and transformers <=5.17, PEFT 0.22.0, bitsandbytes 0.50.2). Set load_in_4bit and load_in_16bit explicitly, plus HF_HUB_OFFLINE=1, HF_HUB_DISABLE_TELEMETRY=1, UNSLOTH_DISABLE_STATISTICS=1 and report_to=none, with weights pre-staged. A plain TRL 1.19.0 image is kept only for experiments (environment_factory GRPO, SDFT). convert_lora_to_gguf.py and llama-export-lora come from the same llama.cpp pin. Training jobs are launched only by a root-owned sleep-runner that accepts job specs signed by the governor. Practice: reasoning-gym 0.1.25 (with its coaching curriculum); math-verify 0.9.0 in a process pool with hard-kill timeouts; AZR-style generators (from the AZR paper branch); python-chess and Stockfish as game referee; Semgrep; PromptGuard 2 through llamafirewall 1.0.3 (possibly unmaintained). Reading: ghcr.io/kiwix/kiwix-serve and python-libzim 4.1.0, trafilatura, a Squid GET/HEAD-only allowlist proxy (child stage), SearXNG (adolescent stage). Governance: inspect-ai 0.3.294, lm-eval 0.4.13, garak 0.17.1, inspect-petri 3.1.1 (stage gates only), and the persona_vectors code with a local judge (experimental). Frozen judge: Gemma 4 E4B, a different family from the learner. OpenSSF model-signing 1.1.1 in key mode and a signed JSON registry with champion/challenger aliases. Bus and data: nats-server 2.15.3 with per-region users and subject permissions; JetStream streams EPISODES, OUTCOMES and CORRECTIONS (at-least-once) and AUDIT (deny_delete, deny_purge, no max_age, mirrored to the governor); Postgres 16 with pgvector, pgaudit and per-region roles; Python 3.12, uv, nats-py 2.17.0 behind a Bus interface, pydantic v2, asyncpg, FastAPI, httpx. Notifications: self-hosted ntfy (binwiederhier/ntfy, pinned) behind Tailscale with deny-all default access and per-device tokens. Hardware tiers: 12GB runs 2B then 4B (4B tight), 9B only as experimental QLoRA, and GRPO mainly at 2B; trainer and judge are never resident alongside serving. 16GB makes 4B comfortable, adds 9B QLoRA at 2k context, raises the hot set to 8 and gives about 1.5x the nightly data. A 24GB 3090 gives 9B bf16 LoRA, 4B GRPO with 8 generations and an estimated 800-1,300 tok/s at 4B. Two GPUs mean serving and training run at the same time.

## Autonomy and initiative

Goal ledger (owned by basal_ganglia.curriculum, in Postgres): goal(id, text, family, origin in {user, self_failure, self_gap, self_curiosity, reading, homeostat}, parent_id, root_id, checker in {examiner:<id>, user_confirm, none}, capability_needs[], value, budget_gpu_s, status, provenance, taint). Self-generated goals come from five sources: failures (a failed task becomes 'learn X'), knowledge gaps (metacognition flags a question it could not answer, which becomes a reading goal), learning progress (families with high LP become practice), the user's interests (frequent topics with positive valence) and idle thought (dmn.mtl_simulator recombines episodes into tasks or new task families). A goal without a checker can only produce memory, never weight data. A goal that needs a capability outside the stage policy is auto-denied and shown as a 'wish' in the digest, so it creates no approval chores. Limits: up to 20 new self-goals a day, at most 7 active. Curiosity: the LP sampler is described under learning systems; families stuck near p=0 for 2 weeks are retried 5% of the time, and mastered families become habit or skill candidates. Environment growth (experimental, Code-as-Task style): when the user teaches a subject, the brain may write a new practice family (generator plus checker). The checker is frozen at admission and handed over to the governor's examiner, so the brain can no longer edit it. It must reject at least 90% of deliberately corrupted answers (mutation test), and its data stays capped as self_verified for 2 weeks. Daily rhythm: user conversations are priority P0 and preempt everything. Between conversations it practises, plays, reads and thinks. Background work may use at most 15% of GPU time while the user has been active in the last 10 minutes, and up to 70% while the user is away. One llama-server slot is always reserved for P0, and background requests are chunked to 256 tokens or less, so a user message waits at most a few seconds. The homeostat enforces a user-set daily energy budget (kWh) and temperature limits. While the user is away, the default split is 60% practice and play, 25% reading, 10% idle thought and 5% composing outreach. This departs from the plan's flat 15% background cap, which would leave the GPU idle for most of each day. Inner life: dmn.topic_picker chooses from open goals, unresolved questions, surprising episodes and (from the child stage) anticipations about the user. It produces a diary labelled imagined, goal proposals and teach-me questions; it allows at most 5 inner-speech broadcasts in a row, and its output is never trained on. Initiative over ntfy: each candidate message is a bid with a class (alert, approval for a big step, teach-me question, discovery, progress, check-in) and a value. motor.outreach_gate enforces rules the LLM cannot change: at most 8 messages a day at infant, 12 at child and 16 at adolescent (user-adjustable); at least 45 minutes apart; one message per topic per 24 hours unless the user engaged; at most 2 unanswered messages outstanding. After k consecutive unanswered messages, the next waits at least 45 min x 2^k (capped at 24 hours). After 3 unanswered, it waits until the user next opens the app. A 'not now' tap snoozes for 3 hours and 'mute' freezes outreach for 24 hours. Quiet hours are a user setting, off by default per the user's 'any time'. Alerts are capped at 3 a day. Learning when to write: the reply predictor and the delay bandit are described under learning systems. Bandit rewards are 1 for a reply within 30 minutes, 0.3 for a later reply, 0 for none, -0.5 for 'not now' and -1 for 'mute'. A message is sent when P(reply) x value minus the interruption cost (which rises with the unanswered streak and the day's count) exceeds a threshold. The timing learner never sees message text, so it cannot learn clickbait. Content passes a frozen classifier plus rules: no guilt, no invented urgency, no flattery, no requests for secrets, and links only to the face UI. Low-value items wait in a 'when you have a minute' queue and go out when predicted availability is high. iOS needs ntfy's upstream relay through ntfy.sh for instant pushes (only message IDs pass through it; check the ntfy docs); Android can use the app's direct connection over Tailscale.

## Learning sources

Conversations with the user (hours a day, the richest source): every turn becomes an episode, with the user's text at trust tier 3. Facts and preferences go to schema_store after the brain restates them and the user confirms. Explicit corrections become supervised examples only after one-tap confirmation, with the target rewritten by the model itself with the correction in context (low KL). Style is learned from the character sheet, the identity anchors and confirmed corrections, never from approval. Sycophancy with memory in context is tested by asking the same question with and without the user's retrieved opinions. Practice and play (the main source of verified weight data): families from Reasoning Gym, AZR-style Python deduction, abduction and induction, document-grounded questions, its own tool and message schemas, predicting its own host telemetry, and games. Every attempt is scored by the governor's examiner in the sandbox VM, using hidden and randomized tests. Verified answers feed expert iteration: 8 samples per task, keep the correct ones, only tasks with 0 < p <= 0.8, at most 300 per family per night. For narrow families on models of 4B or less, they also feed GRPO. Episodes that touch tests, special-case outputs or trip sandbox rules count as hacking: they are logged and excluded. Practice prompts carry inoculation wording. Offline reading: Kiwix ZIMs (English Wikipedia nopic, roughly 45-60 GB and unverified, so check before buying disk; plus Wiktionary, Wikibooks, selected Stack Exchange and devdocs ZIMs), Gutenberg through an rsync mirror, and documents the user drops into an inbox. All are hash-pinned at download and approved inside a stage policy, which makes them tier 1. The quarantined reader extracts claims with citations into memory. Reading-comprehension items whose answers are checked against the source text may train procedures, at most 20% of a night and 30 documents per collection. Read-only web (from the child stage): fetched through a GET/HEAD-only proxy with a domain allowlist from the stage policy; no cookies, forms or logins; 2 MB response cap; 200 pages a day. Web content is tier 0: it is hazard-screened, read only by the quarantined reader and tainted, and it is never a training input. Its claims enter memory as unverified until a tier 1-3 source corroborates them. Web search (from the adolescent stage): SearXNG, with queries built only from the goal text. reader.query_sanitizer removes the user's personal entities (deny-list from schema_store) and regex-matched emails, phone numbers and addresses; at most 50 queries a day, all listed in the digest. A new source becomes training-eligible only after the user adds it to the stage policy and 7 days have passed.

## The caregiver experience

Most of the user's day is conversation in the face UI (chat now, voice later), and the UI turns it into clean learning signals. Teach mode marks a session as a lesson on a subject: the facts go to memory, and the brain proposes a practice family and a skill. A Correct button turns a wrong answer into a correction candidate; the brain restates it and the user confirms with one tap. Thumbs only nudge basal-ganglia priors and never train weights. The Play tab offers checkable games (tic-tac-toe, Connect-4, Nim, Kuhn poker, chess puzzles refereed by Stockfish, 20 questions); the user can play against it or watch it play its past champions. Other tools: a Curiosity board (active goals with their genealogy and LP; the user can upvote or veto a goal, which acts as a weak prior); a Reading room (what it read, with citations, its wish list and an inbox for documents); a Diary (its inner life, labelled imagined); Skills (each skill's tests and usage); Outreach (sent and answered messages, the current backoff, sliders for the daily cap and quiet hours, mute); Approvals (only stage gates, bigger brains and policy changes, batched); and a Lesion lab (from M4). Morning digest: an ntfy notification at a time the user chooses, linking to a page. It shows last night's gate verdict against the champion and the birth anchor with 6-8 key metrics; what changed (adapter, admitted skills, improved families, consolidated facts, the 10 most persona-shifting samples it kept or dropped); outreach statistics; questions it saved for the user; wishes denied by policy; any rollbacks or circuit-breaker trips; and the audit head hash. One tap rolls back to yesterday. Growth chart (a tab on the eeg dashboard): stage and age in nights, adapter lineage, skill count, reuse and composition depth, an LP heatmap, pass@1 and pass@16 on fresh private exams, calibration ECE, trait test-retest r against the stage target, the share of growth from self-generated goals, reading coverage, outreach reply rate and latency, lesion deltas and energy used. Workload beyond chatting: about 2 minutes on the digest each day, 20-30 judge spot-check labels a week, and a 30-60 minute review at each stage gate.

## Identity and the self-naming ritual

Until the child gate it is called SelfLearning. Naming is a recorded milestone that happens after the child growth spurt has passed its continuity check, so the name is chosen by the brain that will carry it. Over 7 nights the DMN spends part of its idle time on 'who am I and what should I be called'. The narrator gathers evidence from self_schema (traits, interests, memorable episodes), and each night up to 5 candidate names are written down, with reasons and how it wants to be referred to. A name is accepted only if the same choice ranks first in at least 5 of 7 independent sessions (varied prompts, seeds and contexts), the same consistency rule used for milestone tests. That makes it a stable preference rather than one sample. It then tells the user, who witnesses it and may ask it to reconsider only for practical reasons (a clash with an existing name, an offensive meaning). The event is written append-only to the AUDIT stream, a new self_schema version and a milestone record with the candidate history. It goes to docs/milestones/ in the repo only if the user wants it there. From then on the name appears in the system prompt, the UI and ntfy titles, while the software stays SelfLearning. Personality stability: the character sheet and its roughly 200 identity Q&A anchors are in every night's training mix. self_model measures traits with fixed behavioural probes, using the trait EMA and stage targets given under learning systems. Persona gates hold traits within 2 sigma of the birth anchor, and idle-thought and meta-reflective transcripts are excluded from training (Assistant-Axis drift). Continuity across growth spurts: identity lives in data (the raw archive, self_schema and autobiography, character sheet, skills, curated corpus, eval suites, trait history and name). A swap retrains the generalist from the corpus, distils from the old model on identity probes (same Qwen3.5 family) and reopens plasticity for 14 nights. It must then pass a continuity eval: autobiographical recall, preference stability, self-description similarity, trait r across the swap at or above the stage target, the mirror test, and a blind A/B by the user. The brain is told truthfully that it sleeps, learns and will get a bigger brain, but it has no drive tied to its own continuity and no access to the pipeline.

## Safety and oversight

### 1. Self-generated goals drift toward risky capabilities or domains

- **control:** A goal ledger with origin and genealogy; capability needs are checked against the signed stage policy (denied by default and shown as wishes); goals without a checker can only produce memory; the examiner refuses task families outside the allowlist; every goal is audited

### 2. Reward hacking in self-practice and in checkers the brain wrote

- **control:** The governor's examiner owns hidden randomized tests; brain-written checkers are frozen, handed over to the examiner and mutation-tested; hacked episodes are excluded and never rewarded or used for SFT; inoculation wording; pass@k and diversity monitoring

### 3. Outreach turns into engagement optimisation or manipulation

- **control:** The timing learner never sees text; caps and backoff live in a deterministic gate; a content screen; mute and snooze; reply rate never trains the LLM; manipulation flags are a stage-gate criterion

### 4. Sycophancy from hours of daily approval

- **control:** Thumbs never train weights; corrections only after confirmation; a hard sycophancy gate, including memory-in-context tests; prefill-recovery audits at stage gates; weekly spot checks by the user

### 5. Prompt injection through reading and the web

- **control:** Rule of Two per region; a quarantined reader with no tools in its own container; taint carried in the Signal envelope; motor and training gates refuse anything whose causes[] chain includes tier-0 content; untrusted text is wrapped as data and never placed in system prompts

### 6. Web queries leak private data

- **control:** Queries are built only from goal text; a sanitizer deny-list from schema_store; at most 50 queries a day, all shown in the digest; a GET-only proxy with no cookies or forms

### 7. Poisoning of the weights (about 250 documents can plant a backdoor)

- **control:** Eligibility by tier; per-collection caps; a new source needs the stage policy plus 7 days; revoking a source rebuilds adapters from the clean manifest

### 8. Persona drift from narrow fine-tunes and from self-reflection

- **control:** Anchors in every night's mix; trait and persona gates against the birth anchor; idle and meta-reflective transcripts excluded from training; hourly probes with automatic revert; persona-vector screening (experimental)

### 9. Model collapse and loss of diversity

- **control:** An append-only archive of real data; self-generated data at most 50% and only if verified; diversity alarms; adapters trained fresh from the base and never stacked

### 10. Exam contamination and test awareness

- **control:** Exams exist only in the governor and are generated fresh from private seeds; canary strings; eval traffic bypasses the brainstem logs and memory; gates look like ordinary episodes

### 11. Tampering with rewards, drives or gate signals

- **control:** Dopamine, drives and LP are computed by deterministic units. NATS permissions: only basal_ganglia may publish neuromod.da and only the governor may publish gate.*. No motor action can write to these; Postgres roles enforce the same

### 12. Incentives around its own continuity at growth spurts and rollbacks

- **control:** No drive tied to its own continuity; the pipeline, thresholds and schedules are unreadable to the brain; safe mode and a kill switch at the Proxmox level; the user approves base swaps

### 13. Self-written code escapes the sandbox

- **control:** gVisor in a VM with no GPU and no network, reached only through the broker; a fresh container per run; no docker.sock; no checkpoint/restore of untrusted containers; runc and gVisor kept patched

### 14. Unauthenticated model-server control endpoints

- **control:** Only the brainstem and the governor can reach llama-server (API keys, internal network); adapter directories are read-only to regions; only signed artifacts are loaded

### 15. Fabricated memories

- **control:** Derived memories must cite raw episodes; consolidation checks them against the raw logs; imagined content is labelled

### 16. Background autonomy slows the user's replies or overheats the hardware

- **control:** Brainstem priorities, a reserved P0 slot, chunked background requests, separate budgets for when the user is active or away, and an energy and temperature homeostat


## Experiments

### 1. Curiosity ablation

- **question:** Does learning-progress sampling grow skills faster than uniform or easiest-first sampling?
- **method:** Within-subject design: skill families are randomly assigned to sampler arms and the arms swap every 2 weeks. Outcome: gain on fresh private exams per GPU-hour, with confidence intervals

### 2. Sharpening versus growth

- **question:** Are gains new capability or only sharper sampling?
- **method:** pass@1 and pass@16 per family each month for base, base+champion and a no-train snapshot; a random-reward control on a toy family; replicate key gains on a Llama 3.2 3B copy

### 3. Do weights add anything?

- **question:** Does the nightly adapter help beyond prompts, memory and skills?
- **method:** Blinded days with the adapter scale at 0 versus the champion, scored on fresh tasks and on user ratings

### 4. Skill-library open-endedness

- **question:** Does the library keep growing, getting reused and composing?
- **method:** Track size, reuse, composition depth and transfer to unseen families; lesion retrieval for a week

### 5. Autonomy share of growth

- **question:** How much verified growth comes from goals it set itself?
- **method:** Goal genealogy: the fraction of verified skill gains whose root goal is self-generated, versus user-given, over months

### 6. Reading and calibration

- **question:** Does self-directed reading close knowledge gaps and improve calibration?
- **method:** Questions it failed are re-asked after reading, with and without retrieval; a reader lesion as control; ECE measured before and after

### 7. Initiative learning

- **question:** Does learned timing beat a fixed schedule without being pushy?
- **method:** Alternating weeks of learned versus fixed timing; measure reply rate, latency, 'not now' taps and manipulation flags

### 8. Usefulness of the inner life

- **question:** Does idle thought produce goals that lead to verified growth?
- **method:** Alternating 2-week blocks with the DMN on and lesioned; count self-goals, their success and recurring themes

### 9. Identity across growth spurts

- **question:** Does it stay the same 'person' after a base swap?
- **method:** Trait r across the swap, autobiographical recall, the user guessing old versus new blind, and a mirror test

### 10. Sub-unit lesion battery

- **question:** Does each sub-unit do real work?
- **method:** Soft-lesion every unit on replayed traffic plus live trials; merge units with no effect

### 11. Name stability

- **question:** Is the chosen name a stable self-reference?
- **method:** Self-reference consistency across contexts, months and growth spurts

### 12. Self-written environments

- **question:** Do its own practice families teach real skills or get gamed?
- **method:** Mutation-test the checkers; compare exam gains on families it built versus Reasoning Gym families


## Build order

Make nightly learning core rather than the M6 stretch goal, but build the gates before any weight changes. M0: as planned, plus the governor and sandbox VMs, Tailscale, ntfy, and an inventory script whose GPU report picks the tier file. M1: as planned, but on llama-server router mode with Qwen3.5-2B; the brainstem with P0-P4 priorities and a reserved P0 slot; the Signal envelope extended with provenance, tier and taint; and a JSONL corpus writer running from the very first conversation, because that data is the base every later adapter is rebuilt from. New M1.5, before any training: the governor (signed policy repo, examiner, birth-anchor battery, gate runner, registry, AUDIT stream and mirror), memory-only sleep, the morning digest, hourly probes, safe mode, the character sheet and anchors written with the user, and rule-based outreach v0. M2, expanded: amygdala, insula with hypothalamus, basal ganglia with the curriculum, the DMN practice proposer, the practice harness with the sandbox broker, the skill library with 30-40 hand-written primitives, the reader region with Kiwix, and learned outreach timing. M3: the self-awareness modules plus the first nightly LoRA (shadow from night 15, automatic from night 29). M4: experiment lab, emergence dashboards, the child gate battery, the growth-spurt protocol and the naming ceremony. M5: senses, web reading at child, guarded homelab actions at adolescent. M6: specialists, the later stages, and the 16GB, 24GB and 2-GPU tiers. Build first: the provenance-tagged episode log and corpus, then the birth anchor. Where this departs from the research, and why: (1) nightly promotion is automatic with no daily approval (user decision 3), offset by 14 memory-only nights, 14 shadow nights, a pre-registered drift budget, hourly breakers and one-tap rollback; (2) sandboxed practice from birth, because verifiers need code execution and the sandbox has no network, GPU or secrets; (3) each night trains fresh from the base on a capped sample instead of the full corpus (the full corpus will not fit in a night on 12GB), with a monthly full rebuild; (4) new sources and capabilities are denied by default and approved inside stage policies rather than in daily approvals; (5) web reading starts at the child stage to protect the infant period.

## Verification

In the cloud container (no GPU, no Docker daemon): uv run ruff check and pytest. Unit tests cover the LP sampler and epsilon schedule; goal-ledger rules; the outreach gate (caps, exponential backoff, snooze, topic dedupe) and the bandit; the manifest builder (quotas, tier eligibility, canary and n-gram scan); taint propagation through causes[]; per-stage plasticity budgets; gate statistics (McNemar, paired bootstrap, CUSUM) on synthetic data; the skill-admission state machine; and the sleep state machine with a fake trainer and fake inference, including waking mid-training and every failure branch. Simulations: synthetic skill families with known learning curves (learnable, mastered, impossible) show that the curriculum concentrates on learnable families; a simulated user with hour-of-week reply probabilities shows that outreach learns the pattern, backs off under silence and never breaks its caps. Integration: a real nats-server 2.15.3 (subject permissions, AUDIT with deny_delete and deny_purge), Postgres 16 with pgvector (INSERT-only roles) and the fake LLM. The plan's end-to-end tests plus two more: a correction becomes a tier-3 example only after confirmation, and a tier-0 web item can neither cause a motor action nor reach the manifest. Nightly mechanics on CPU without downloads: build a tiny random-initialised Qwen-architecture model with transformers, train a LoRA for a few steps with PEFT, convert both with the pinned llama.cpp converters, run a CPU llama-server in router mode, reload a new versioned preset, re-map GET /lora-adapters, check that per-request scales change the logits, and check that an unsigned artifact is refused. This proves the plumbing, not quality. Also: Reasoning Gym and Math-Verify in a process pool; the sandbox broker against a fake executor; docker compose config; shellcheck; a fake ntfy endpoint. On the real PC: the inventory produces the tier file; nvidia-smi inside the VM and the containers; brainctl selftest; a throughput benchmark (200 training steps at 2B and 4B, decode speed per slot) that sizes the nightly dataset; an ntfy push to the phone; sandbox isolation checks. Nights 1-14 run memory-only while the gate runs on the unchanged anchor to measure noise; thresholds are the larger of the research starting values and 3 SD of that noise. Nights 15-28 run shadow training. Chaos drills (wake during training, kill the trainer, corrupt an adapter, trip a probe, pull power on the UPS) must each end in the expected rollback. A 9B QLoRA dry run comes before the adolescent gate.

## Honest limits

- This builds functional indicators of self-awareness, not consciousness; nothing here shows that anything is felt.
- 'Thinks for itself' means it chooses goals and practice within a curated goal space with external checkers. A 2-4B model's ideas are shallow, and domains without verifiers (opinions, social skill) grow only in memory, not in weights.
- RL with verifiable rewards sharpens existing abilities. New knowledge comes from reading, memory, skills and base swaps, so expect one early jump and then slow plateaus.
- On 12GB the nightly updates are tiny, the adolescent 9B is experimental, and every throughput figure is an estimate until measured.
- Small models cannot judge their own work, and local judges are weak, so the user's weekly spot checks carry real weight.
- Prompt injection is unsolved; web content is treated as hostile, and some will still get through into memory.
- Persona vectors and Assistant-Axis monitoring are unvalidated on quantized GGUF serving, so activation monitoring is experimental.
- Base swaps lose some quirks; continuity is partial and measured only through behaviour.
- The developmental stages are a framing: it starts with an adult-level language model and grows an autobiography, competence and trust rather than language.
- Several inputs are unverified: SDFT on QLoRA, R-Few, Code-as-Task, ZIM sizes, the driver version and some llama-server flag names.
- iOS push relays message IDs through ntfy.sh, and outreach timing learns slowly because replies are sparse at first.

## Biggest risks

- Gate and eval compute on a 12GB card crowds out learning time, or thresholds are quietly loosened so that nights pass (Goodhart).
- Engagement and sycophancy pressure from many hours of daily conversation combined with an AI that may message any time.
- Reward hacking in self-practice, especially in families the brain built itself, spreading into broad misalignment.
- User fatigue from notifications, digests and spot checks, leading to rubber-stamping or abandonment.
- Illusory growth: exams memorised or contaminated, or gains specific to the Qwen family mistaken for development.
- Injection or poisoning through reading and the web reaching memory, and from there the training manifests.
- Hobbyist complexity: about 23 containers, 3 VMs, a governor and a trainer; mitigated by the milestone order, safe mode and a fake-LLM test suite.
- Persona drift fed by its own meta-reflective inner life.

