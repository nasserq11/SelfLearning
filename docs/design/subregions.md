# Regions and sub-units

Base: the reliability-first design's unit rules, lesion CLI and deployment packing. Grafted on top: the neuroscience design's local competition, neuromodulator bus and differentiation mechanics, and the sub-region brief's specialist growth. Sized for 12GB first. Region names are engineering labels taken from neuroscience. They are labelled brain metaphors, not claims about the brain.

### Principle and admission rule
- Regions start broadly tuned with few sub-units and differentiate through experience and competition (the 'interactive specialization' idea, used as a metaphor).
- A sub-unit is admitted only if it owns at least one of: its own signal, learning rule, store, timescale or safety veto. Every unit ships with a soft-lesion test in the eval suite. If switching it off has no measurable effect after its trial, it is merged back into its parent. This guards against 'decoration creep': units that only mirror anatomy.
- Cooperation is wiring, not conversation. Units exchange typed Signal envelopes along fixed pathways (ec_encoder -> ca3_completer; microzones -> olive_teacher; opponent_striatum -> gpi_gate). LLM roles never talk to each other, and only prefrontal.actor writes free language to the outside world.
- Plain-language name map: insula = interoception (its container also hosts hypothalamus), tpj = attention schema.

### Identity on the bus
Each sub-unit `<region>.<unit>` is a nats.micro service named `<region>-<unit>`. Micro names cannot contain dots, hence the dash. Each one:
- answers $SRV.PING, INFO and STATS;
- has its own named NATS connection and credentials;
- sends a heartbeat on brain.hb.<region>.<unit> every 5 s;
- listens on brain.ctl.<region>.<unit>.{lesion,heal,reload,stats};
- bids on brain.ws.bid.<region>.<unit> and publishes signals on brain.sig.<region>.<unit>.<signal>.

Every message uses the Signal envelope: id, ts, source, kind, content, data, salience, confidence, causes[], ttl, cycle, source_unit, embedding_id, valence, arousal, goal_relevance, novelty, origin, trust_tier, taint[], stage, model_version, adapter_version, lesion_state. Taint is carried through causes[].

### Templates
One image, selflearning-unit, with no torch and no CUDA. It provides four templates plus a plain base:
- **OnlinePredictor:** fast and slow weights; the slow weights are consolidated at night.
- **OpponentValueLearner:** paired opposing traces, such as Go/NoGo.
- **Gate:** thresholds, hysteresis, refractory period and brakes.
- **LLMRole:** a prompt plus an adapter mix. It calls the brainstem only, over NATS request subject brain.rpc.brainstem.llm.<role>; NATS permissions bind each role to its own subject. Structured output uses llama-server's json_schema.
- **Unit:** the plain base, for stores and statistics. It includes Postgres and pgvector store adapters.

Every adaptive template learns on two timescales: fast online state by day, slow consolidation at night.

### The 40 units at birth
Failure modes: FC = fail_closed, ND = neutral_default (publish the declared prior or baseline), HL = hold_last, DP = degrade_to_parent (only for units split off later).

| Unit | Template | Failure mode | Owns | LLM |
|---|---|---|---|---|
| thalamus.relay_gates | Gate | ND: pass-through with default token buckets | input envelopes, de-duplication, holding input during sleep | no |
| thalamus.ignition | Gate | ND: fixed-weight scorer | brain.ws.broadcast, brain.ws.cycle | no |
| brainstem.scheduler | Gate | ND: P0-only FIFO | model-call queues P0-P3, slot pinning, GPU energy count, night-responder routing | gateway only |
| brainstem.arousal | Gate (state machine) | HL | wake/alert/drowsy/sleep state; brain.neuromod.{ne,ach,lr} | no |
| hypothalamus.homeostat | Unit | ND: setpoint priors | drives (curiosity, social, competence, rest, host_health), sleep pressure S, homeostatic reward, energy and temperature budget | no |
| hypothalamus.scn_clock | OnlinePredictor | HL | Process C phase, P(user inactive for the next 2 h), learned wake time | no |
| prefrontal.actor | LLMRole | ND: no bid; face falls back to direct chat | replies, plans, intended actions, tool-call repair with json_schema | yes |
| prefrontal.working_memory | Gate + store | HL | 5 slots and their write/keep/clear gates | no |
| hippocampus.ec_encoder | Unit (rules + frozen embedder) | ND: episodes buffer in JetStream EPISODES | append-only episodes with a temporal-context vector | no |
| hippocampus.ca3_completer | Unit (pgvector kNN + recency) | ND: full-text recall | recall bids | no |
| hippocampus.schema_store | Unit (store) | HL: read-only | facts with provenance and confidence; the only home of facts | no |
| hippocampus.replay_selector | Unit | ND: recency order | replay ranking for idle time, REM-like recombination and training-set selection | no |
| hippocampus.consolidator | LLMRole (sleep, P3) | ND: the night skips consolidation and training | gist summaries, schema proposals with evidence, the hippocampus.lessons table (lesson book), candidate training rows | yes |
| amygdala.bla_valence | OpponentValueLearner | ND: valence 0 | valence and arousal tags | no |
| amygdala.cea_output | Gate | ND: no urgency boost | urgency, approach/avoid bias | no |
| amygdala.fast_screen | Gate (rules) | FC: quarantine all inbound content | hazard flags (injection patterns, destructive commands, abuse) | no |
| insula.posterior_sensors | Unit | HL, marked stale after 60 s | body telemetry z-scores, read only from the read-only metrics endpoint | no |
| insula.mode_switch | Gate | ND: task mode | idle (DMN) vs task mode | no |
| basal_ganglia.opponent_striatum | OpponentValueLearner | HL: frozen values | Go/NoGo per (context, channel), including the outreach-timing channel | no |
| basal_ganglia.gpi_gate | Gate | FC: release nothing | action release, attention gains | no |
| basal_ganglia.stn_brake | Gate | FC: global hold | release threshold, fast hold | no |
| basal_ganglia.critic | OnlinePredictor (value heads) | ND: prior values | state values per drive and timescale | no |
| basal_ganglia.dopamine | Unit (TD algorithm) | ND: zero error, so learning pauses | brain.neuromod.da (vector) | no |
| basal_ganglia.habit_arbiter | Unit | ND: everything goes to prefrontal | habit cache, controller reliability | no |
| basal_ganglia.curriculum | Unit | HL: no new self-goals | goal ledger, learning progress per family, epsilon | no |
| cerebellum.microzones | OnlinePredictor bank | HL, flagged stale | prediction rows: LLM latency, tool success, reply delay, reply hazard (168 hour-of-week bins), host load | no |
| cerebellum.olive_teacher | Unit | ND: rows freeze | per-row errors, surprise export | no |
| motor.premotor_spec | Gate (json-schema, templates) | ND: text replies only | concrete tool calls; a failed validation goes back to the actor | no (planner role possible from child) |
| motor.presma_stop | Gate (signed policy) | FC: no actions, no pushes | every veto, the autonomy ladder, outreach caps, back-off and content screen | no |
| motor.m1_executor | Unit (deterministic) | FC: nothing executes | execution through the sandbox broker, results, efference copies | no |
| dmn.topic_picker | Unit | ND: no idle thought | idle topic | no |
| dmn.mtl_simulator | LLMRole (idle, P3) | ND: no practice or play | practice tasks, play, REM-like ideas tagged self_unverified | yes |
| dmn.sleep_orchestrator | Gate (pipeline rules) | ND: no onset request; memory-only night after 3 postponements | Process S, sleep-onset requests, wake handling | no |
| tpj.reorienting | Gate | ND: user messages always interrupt | interrupts | no |
| metacognition.conflict_monitor | Unit | ND: conflict 0 | disagreement among bids and samples, external error counts | no |
| metacognition.control_allocator | Gate (rules; bandit from child) | ND: one call, no escalation | compute budget per thought | no |
| metacognition.confidence | OnlinePredictor | ND: 0.5, flagged uncalibrated | calibrated confidence from features, never self-report | no |
| self_model.self_schema | Unit (versioned store) | HL: read-only | evidence-linked self-beliefs | no |
| self_model.narrator | LLMRole (night batch + on demand) | ND: answers only from self_schema | autobiography (data, never weights), developmental-event log | yes |
| reader.quarantine | LLMRole (base model, every id at 0, no tools, no memory) | FC: text stays unread | reader.claims.* (tier 0) | yes |

Cross-cutting rules:
- Host health is a pure hardware signal. No drive is tied to its own continuity, and no unit has a path to rollback, shutdown, the pipeline or the gates.
- The self-model has no API to the pipeline.
- Outreach needs no separate unit: the timing channel in opponent_striatum, the reply-hazard row and the caps in presma_stop together make it up.
- The goal ledger lives in curriculum. The lesson book belongs to the consolidator. The night responder is routing inside brainstem.scheduler.

### LLM roles
- **At birth there are 5 roles, all on one base:** actor, consolidator, narrator, mtl_simulator and reader. On 12GB the 4 brain roles share one adapter, and adapters are never summed into stacks.
- **Every request carries a complete lora list.** The reader's subject maps to base-only: every id at scale 0, because an empty list would fall back to the global scales.
- **llm-main slots are pinned per adapter mix,** because llama-server does not batch different mixes and switching a slot's mix clears its cache:
  - slot 0: P0, champion;
  - slot 1: background, champion;
  - slot 2: reader, base-only;
  - slot 3: a specialist or overflow.
  - At most 3 mixes are in use at once on 12GB. The P0 slot is reserved through id_slot, if verified on the pinned build. Otherwise the brainstem caps background work at np-1 concurrent requests.
- **From the child stage, up to 3 more roles may unlock,** if the signed stage policy lists them: motor.premotor_spec planner, metacognition.evaluator and prefrontal.task_decomposer. Each needs an A/B win with a 95% CI excluding zero, plus a lesion test.
- **dmn.social_rehearsal** (child) runs on mtl_simulator's role with its own prompt, so it adds no role.
- **Never more than 8 roles.** When several answers are paid for: n samples from the single best-routed adapter, adaptive stopping, then a vote or a programmatic checker. Never debate, and never a mix of weaker roles.

### Reliability rules for every unit
- The failure mode is declared in the deployment file (see the table).
- Each unit has its own supervisor with exponential back-off from 1 s to 60 s, never one shared TaskGroup.
- Crash loop: 5 crashes in 10 min puts the unit into an automatic lesion in its declared safe state, plus an alert.
- A watchdog thread calls os._exit after a 10 s event-loop stall, so Docker's restart policy fires.
- LLM waits run as tasks behind a semaphore, because nats-py handles messages one at a time.
- Bounded queues: pending limits of 10k messages / 32 MB, slow-consumer counters, max_reconnect_attempts=-1, OPENBLAS_NUM_THREADS=1 and OMP_NUM_THREADS=1.
- A roll-call service compares the deployment file with $SRV.PING answers every 60 s and refuses to start a duplicate unit.
- Healthchecks only on infrastructure containers, as a shell test of a heartbeat file's age.

### Lesions
`brainctl lesion <region>.<unit> --hard|--soft [--ttl 2h]`, and `brainctl heal`.
- **Hard:** the unit stops publishing and the arbiters treat it as absent.
- **Soft:** its outputs are replaced by its declared baseline.
- State lives in ops.lesion (who, why, TTL) and is logged to AUDIT. Durable lesions go in the deployment file, never a bare docker stop, which the next compose up would undo.
- Fail-closed units (presma_stop, fast_screen, stn_brake, gpi_gate, m1_executor, reader.quarantine) are never soft-lesioned on the live brain. Hard-lesioning one puts it into its fail-closed state. Veto lesion studies run only on forks with motor disabled.
- Live-brain lesions are lab actions. Experiments prefer forks.

### Local competition
Cheap bids come first, and only winners get LLM compute.
- **Opponent pairs resolve first, by their own rule:** Go vs NoGo in gpi_gate, threat vs the safety trace (extinction_arbiter, from child), habit vs goal-directed control in habit_arbiter.
- **Vetoes and modulators never bid:** stn_brake, presma_stop, fast_screen and homeostat emergencies act directly on the gates. The insula and the neuromodulators change gains.
- **Each region has one deterministic arbiter (a Gate).** In each cycle it:
  - collects bids within the 150 ms window;
  - merges duplicates (the same content reference, or cosine > 0.92); agreement raises confidence, so it works as a cheap vote;
  - scores bids on salience x goal_relevance x novelty x urgency x confidence x channel gain;
  - applies k-winners-take-all (k=1; 2 for hippocampus and prefrontal), with a hysteresis bonus for the current winner (starting value 0.1) and a refractory period (starting value 3 cycles, unless urgency > 0.8);
  - uses softmax temperature T0/(1 + ne.gain);
  - forwards at most k bids.
- **thalamus.ignition** broadcasts one winner per cycle: 1 Hz when active, 0.2 Hz when idle. At most 5 inner-speech broadcasts in a row without new input.
- **From the child stage,** thalamus.trn_gate multiplies each channel by the attention gains set through gpi_gate, and conflict_monitor raises stn_brake when regional bids disagree.
- **Credit:** the dopamine vector updates the arbiter weights and the winning unit. Losing bids are logged with their counterfactual outcome; these win rates are the evidence for splits, merges and lesion baselines.
- **Ignition schedule:** infant ignition uses fixed salience and novelty weights (exogenous). From the child stage a learned scorer weights goal relevance (endogenous). The ratio is plotted on the growth chart, labelled engineered, because the stage schedules the switch.
- **Ignition itself is an engineering hypothesis** (Cogitate 2025 partly failed GWT's predictions). A pass-through-arbiter lesion experiment tests it.

### Neuromodulator bus (labelled metaphors)
- **brain.neuromod.da** (published by basal_ganglia.dopamine): a vector of TD errors per drive (curiosity, social, competence, rest, host_health) and per timescale (gamma 0.9 and 0.99), plus the homeostatic reward. The CA1 novelty bonus joins once ca1_comparator unlocks. Raw event timings are logged so the ANCCR account can be compared offline. Feelings taps reach at most 10% of basal-ganglia priors and never the weights.
- **brain.neuromod.ne** (brainstem.arousal): gain = sigmoid(z-scored surprise), plus a reset pulse when a one-sided CUSUM of unexpected surprise exceeds h. It also boosts local learning rates during volatility.
- **brain.neuromod.ach:** the mode, one of encode, retrieve, consolidate or recombine (low in the NREM-like phase, high in the REM-like phase).
- **brain.neuromod.5ht:** patience (discount and initiative threshold). It exists from the child stage, when brainstem.raphe splits off arousal (degrade_to_parent).
- **brain.neuromod.lr:** the stage plasticity multiplier x the local ne boost. It scales only the small online learners and never reaches the trainer, whose learning rate comes only from the governor-signed job.
- **Protection:** NATS deny rules let only the owning unit publish each subject. Brain users cannot publish on gov.* or reward and gate subjects.

### Differentiation
- **Rows, not services:** a 'column' is a row in a bank:
  - a cerebellar row per new prediction target;
  - a striatal channel per new tool or skill family;
  - md_context prototypes per task cluster;
  - bla_valence feature channels.
  A row splits when its residuals become bimodal by context: a 2-component GMM beats a 1-component one by more than 10 BIC over at least 500 samples. A row is pruned after 4 weeks without beating its running-mean baseline.
- **Unit splits:**
  1. the child copies the parent's state;
  2. it runs in shadow for at least 7 nights;
  3. it must beat the parent on frozen evals with a 95% CI and survive a lesion test;
  4. its failure mode is degrade_to_parent.
- **Catalogue:** about 63 units are in the code from day 1, disabled until their prerequisite signal exists.
  - Child (about 18): thalamus.trn_gate, thalamus.md_context, prefrontal.task_decomposer, metacognition.evaluator, hippocampus.event_segmenter (needs cerebellar predictions), hippocampus.ca1_comparator (needs memory coverage), hippocampus.dg_separator (experimental; only if look-alike wrong recalls are measured), amygdala.extinction_arbiter, insula.anterior_feeling, insula.mid_allostasis, cerebellum.granular_expansion (once there are more than 10 rows), motor.sma_sequencer, dmn.social_rehearsal, tpj.attention_schema (with a lesion test), metacognition.explore_branch, self_model.self_relevance, self_model.other_models, brainstem.raphe.
  - Adolescent: thalamus.pulvinar_router, metacognition.metamemory.
  - Senses as hardware arrives: auditory core_frontend, what_stream and how_stream; visual ventral_recognizer, motion_change and dorsal_locator.
- **Unlocking:** a unit runs 14 days in shadow (outputs logged, not used) and needs a lesion or A/B effect with a 95% CI excluding zero. Non-LLM units are then enabled automatically, at most 1 a week. LLM roles additionally need the signed stage policy.
- **Monthly:** archive (never delete) units with a usage EMA below 1% a day and no win for 21 nights. Merge near-duplicates by retraining on pooled data, never by weight averaging.
- **Overproduction-and-pruning** is an engineered, labelled switch, off by default. When on, it allows up to 2x the candidate rows and units in shadow at a stage opening, and archives them after 30 nights without a counterfactual gain.
- **Visibility:** the narrator logs every birth, split and prune as a developmental event. The digest shows it with a one-line reason and its lesion evidence. The face Mind page lists each unit with its role, stage of birth, a learning sparkline and its lesion state.

### Specialists for new subjects
- **Novelty buffer:** a request goes to the generalist and into the novelty buffer when its router score is below 0.35 or its margin below 0.05. The router uses prototype similarity from the frozen embedder, once per request, inside the region's process.
- **Candidates:** HDBSCAN (min_cluster_size 30) clusters the buffer each night. A cluster becomes a candidate when it persists at least 3 nights, has at least 200 training and 50 eval items, and the generalist does worse on it.
- **From the child stage:** adapter-free bundles with a prompt, memory namespace, curriculum category, lessons, skills, router prototype and frozen eval.
- **From the adolescent stage, behind a switch:** an adapter.
  - r16, trained fresh from the base on the specialist's data plus the must-include set, so it carries the identity and safety anchors.
  - On 12GB at most 1 a week, on an S night that replaces that night's main run.
  - Hot set (specialist adapters loaded beside the champion): 2 on 12GB, 4 on 16GB, 8 on 24GB. At most 4-6 per region.
  - At least 7 nights in shadow, then a frozen-eval win with a CI, no regression on a region suite that includes misrouted inputs, and the full safety gates.
  - One adapter per request: the champion goes to 0 when a specialist is used.
- **Retirement:** a specialist retires once the generalist, retrained with its data in replay, matches it.
- **Facts never go into adapters.**

### Growth spurts (base swaps)
- Non-LLM units carry over untouched, because they read the frozen embedder.
- Every adapter (generalist first, then specialists by usage) is retrained from its genome on the new base: curated data, frozen evals, prototypes and lineage.

### Deployment packing
deploy/<stage>-<tier>.yaml (for example infant-12g.yaml, child-12g.yaml, adult-24g.yaml) lists, for each unit: mode, failure mode, limits, switches and NATS credentials. `brainctl deploy render` generates compose.yaml, and CI runs docker compose config. Services refuse to start on an invalid or unsigned config.
- **Task mode (default):** about 6-10 kB per extra unit inside its region host. The whole Python layer is about 0.5 GB.
- **Process mode:** fork after preloading, with gc.freeze, about 5 MB PSS. For trusted CPU-heavy units: cerebellum refits, HDBSCAN.
- **Own container:** only for side effects or untrusted input (reader, fetcher), experimental or nightly-changing units, and lesion studies.
- **At birth:** 13 region containers (thalamus, brainstem, insula with hypothalamus, prefrontal, hippocampus, amygdala, basal_ganglia, cerebellum, motor, dmn, tpj, metacognition, self_model) plus the reader container. About 1 GB of RAM in total.

Assumptions: the hysteresis bonus 0.1 and refractory period of 3 cycles are starting values in config/brain.yaml. dmn.social_rehearsal shares mtl_simulator's LLM role. The hot set counts specialists only, not the champion. Unit failure modes beyond the four the spec names were chosen as the most conservative defaults.
