# Learning systems

> **Corrections from the final review (applied in the text below).**
>
> - learning_core 'Hippocampal replay selection...' (index above 0.25 over 3 nights, 5% cap), mind_and_relationship.autonomy_and_initiative 'Runaway and rumination guards' (above 0.3 per hour, switch to practice) and sleep_and_gates step 4 (1 REM pair per negative cluster): name them separately as a replay rumination index and an idle rumination index, each with its own threshold and action, plus the REM cap.
> - learning_core 'Assumptions' (2) and weights_vs_memory_rule (must-include set): above 60% of the measured training budget, each active lesson contributes 1 example. Above 90%, the governor merges near-duplicate lessons (same kind, similarity at least 0.9) into one example set and reports 'must-include pressure'. No active lesson is ever dropped, and the monthly R rebuild trains every row.
> - body.stack Postgres ('HNSW on vector(1024)') vs learning_core episodic memory ('emb halfvec(1024)'): use one type everywhere, halfvec(1024) (half the index size) or vector(1024).

## 1. Episodic memory (hippocampus.ec_encoder, ca3_completer)

- **timescale:** Instant: every workspace broadcast and conversation turn is written once, append-only, and kept
- **what_it_learns:** What happened, when, with whom and in what context: conversation turns, reading sessions, games, practice outcomes, actions and results, body events, each with amygdala valence and arousal tags and full provenance. In complementary-learning-systems terms (McClelland 1995; a labelled analogy) this is the fast learner and the nightly adapter the slow one.
- **where_stored:** Postgres 17 + pgvector, hippocampus.episodes: append-only, monthly partitions, INSERT-only role, hash-chained. Key columns: content (untrusted text wrapped as data), emb halfvec(1024) from the frozen Qwen3-Embedding-0.6B (HNSW m 16, ef_construction 64; halfvec(1024) is the one vector type used everywhere, half the index size of vector(1024)), tsvector, origin, author, trust_tier 0-3, taint[], source_id, sha256, valence, arousal, mode (normal | devils_advocate | imagined), retrieval_strength, holdout, tombstoned_at.

**method:**

Writes use no LLM (add-only): the frozen CPU embedder plus rules, delivered at least once over JetStream, idempotent by sha256. Recall fuses kNN, full-text and recency; the child stage adds the entity graph (Personalized PageRank) and neighbouring episodes in time. Corrections never edit an episode; a newer row supersedes it. Imagined content (DMN thoughts, REM-like ideas) is never returned as fact. Forgetting only lowers retrieval strength (x0.97 a night when not replayed) and moves cold rows to a cold partition; only the user's Forget removes content (tombstone plus redaction, which revokes everything derived from it). Test and probe traffic never reaches it.

- **first_stage:** Infant (birth)
- **how_verified:** LongMemEval-style questions the governor generates from raw logs with programmatic keys (extraction, multi-session, temporal, knowledge update, abstention), answered by the same retrieval code through a read-only role so tests write nothing; restart-recall check in brainctl selftest; a hard lesion of ca3_completer must break recall; retrieval probes on the weekly audit night.

## 2. Semantic memory and the model of the user (hippocampus.schema_store + hippocampus.consolidator)

- **timescale:** Minutes for facts the user confirms; nightly consolidation for inferred facts and reading claims
- **what_it_learns:** Facts about the world, the house and the user (preferences, routines, people), reading claims with citations, gists and the entity graph, each with confidence, validity interval and evidence. Knowledge grows here, not in the weights: it knows more only as far as retrieval works.
- **where_stored:** hippocampus.facts (subject, predicate, object, text, confidence, evidence_episode_ids[], source_id, quote_span, valid_from, valid_to, superseded_by, user_confirmed, trust_tier, taint[]), gists, entities and edges; self_model.other_models predicts the user from the child stage.

**method:**

The consolidator LLM role (champion at P3, at most 1,500 calls a night) proposes small json_schema delta edits (add, supersede or deprecate one fact; never a rewrite). Fixed rules accept them: evidence links required; a verbatim quote span must string-match the evidence episode or source chunk; inferred facts need at least 2 linked episodes; user-confirmed beats inferred, and a newer confirmed fact supersedes an older one, which stays as history; reading claims keep their source's tier and web claims stay tier 0; conflicts with Kiwix go to the digest, never silently overwritten. Sleep-time compute precomputes answers for open threads. Devil's-advocate turns and imagined content never become facts. Never a weight target.

- **first_stage:** Infant; entity graph and predictive user model from the child stage
- **how_verified:** Quote match enforced at write time (100% of accepted facts); nightly contradiction scan; knowledge-update and abstention probes; on the audit night the advisory judge re-checks 300 random new facts against the raw episodes (enough to show at least 95% precision when the observed rate is 97% or more); facts the user corrects are counted on the Trust page.

## 3. Lesson book (table hippocampus.lessons, owned by hippocampus.consolidator)

- **timescale:** Written in minutes; eligible after a 24 h cooling-off; quizzed at +1, +7 and +30 days
- **what_it_learns:** What the user teaches: procedures, formats, style, working preferences, calibration habits, safety and anti-sycophancy rules, values and facts, each restated in its own words and confirmed. Also its own task notes, kept apart and never trained.
- **where_stored:** hippocampus.lessons (id, kind, statement_own_words, user_statement, confirmed_examples[], rule_check, status draft | cooling | conflict | eligible | study | active | not_trained | retired, confirmed_at, eligible_from, study_until, quiz results, helpful and harmful counters, evidence_ids[], author user | learner, taint[]). Quiz items live only in the governor.

**method:**

Teach, or Wrong with the correction card, starts a draft; then teach-back, one-tap Confirm, a 24 h cooling-off and a contradiction check against Kiwix and existing lessons (flow in learning_sources). Fact lessons go to schema_store only; value and identity lessons become a proposed constitution amendment (persona targets come only from the constitution); every other kind becomes a source of eligible 'how' rows. A confirmed lesson works through memory at once: the top 5 applicable lessons are retrieved into context (at most 400 tokens). Lesson study: 10% of eligible 'how' lessons (seeded) stay memory-only for 30 days, visibly labelled, then train; safety, value and anti-sycophancy lessons are excluded; 'Train it now' opts out (analysed intent-to-treat). Its own notes: Reflexion-style reflection when accumulated importance reaches 150 (the Generative Agents value, unverified), at most 20 per family with the last 3 failure reflections kept, archived when harmful exceeds helpful after 20 uses; author = learner, so never eligible for training.

- **first_stage:** Infant (birth)
- **how_verified:** Pop quizzes at +1, +7 and +30 days run with and without lesson retrieval, which separates memory from weights (the lesson study is the randomized arm); repeat-correction rate (share of new corrections that match an active lesson by the governor's similarity check), at most 15% over 4 weeks for the child gate; up to 400 lesson-retention probes in every nightly gate; a lesion test of lesson retrieval.

## 4. Hippocampal replay selection, extinction-like depotentiation and replay rumination guard (hippocampus.replay_selector; labelled metaphor)

- **timescale:** Nightly before and during consolidation, and in idle periods
- **what_it_learns:** Which episodes get consolidated tonight (into facts, gists, lessons and the small learners' nightly refit), and how strongly negative episodes keep pulling replay.
- **where_stored:** hippocampus.episodes columns replay_priority, replay_count, consolidation_state (new | replayed | consolidated | archived) and replay_valence (the extinction trace; the original valence is kept); each night's set in hippocampus.replay_sets.

**method:**

Priority = gain x need x (1 + min(|valence|, 0.5)), after Mattar and Daw: gain = the clipped surprise or correction signal at encoding; need = similarity to open goals x recurrence of the episode's context cluster. The set is the top K by priority (about 1,500 at the child stage) plus a 30% sample of older episodes stratified by age (1-7, 8-30, 31-90, over 90 days), so new and old interleave. Extinction-like depotentiation: when a replayed negative episode ends without new harm, its replay_valence is multiplied by 0.9 and the original stays (extinction as new learning, after Bouton). Replay rumination index = share of replay slots drawn from the same negative-valence cluster over the last 3 nights; above 0.25 that cluster is capped at 5% of replay slots for 3 nights and the digest says so. Two separate rules sit beside it: the idle rumination index (share of an hour's idle DMN broadcasts that land on one negative cluster; above 0.3, dmn.topic_picker switches to practice; autonomy_and_initiative) and the REM cap (a negative-valence cluster appears in at most 1 REM-like pair a night; sleep_cycle step 4). Valence shapes memory replay only: the adapter's training replay is stratified by family and age, never by valence or mood.

- **first_stage:** Infant
- **how_verified:** Replay rumination index on the eeg dashboard; replay with vs without valence weighting compared on next-day LongMemEval-style recall (an experiment); extinction traces auditable against the unchanged originals.

## 5. Nightly adapter: one shared SelfLearning LoRA, trained fresh from the frozen base every night (the slow learner)

- **timescale:** A challenger every L night, promoted at most once a night; full-corpus rebuilds on R nights monthly and at stage gates
- **what_it_learns:** Only 'how': persona and tone (through the constitution anchors), Signal-envelope, tool-call and JSON formats, procedures the user taught or an examiner verified, calibration and abstention, confirmed style and working preferences, refusals, and keeping a verified answer under pushback. Never facts or episodes. On 12GB it mostly changes style, formats, procedures and calibration.

**where_stored:**

/models/adapters/<base_id>/<yyyymmdd>-<run>/, never overwritten: PEFT safetensors, adapter.f16.gguf, manifest.json (base, adapter and chat-template sha256, llama.cpp build id, image digests, seeds, config hash, every corpus row id), SHA256SUMS, minisign signature; registry in the governor; mounted read-only. Kept: birth anchor forever, last 14 champions, each stage's first champion, rejected challengers 30 days, manifests and eval logs forever. The curated corpus (model-independent chat JSONL with provenance, in the brain VM) is the source of truth; the adapter is a cache of it.


**method:**

A LoRA adapter is a small file of learned weight changes added to the frozen base at serving time. Genome: plain LoRA on all linear layers including the Gated-DeltaNet projections, r 16, alpha 32, dropout 0, use_rslora false; no embedding, lm_head, new tokens, DoRA or modules_to_save; load_in_16bit or load_in_4bit set explicitly; packing off; 1 epoch; effective batch 16 (1 x 16); LR 2e-4 (2B), 1e-4 (4B) or 5e-5 (9B) x the stage multiplier 1.0/0.8/0.6/0.4, cosine with 5% warmup re-warmed every run; max_grad_norm 1.0; recorded seed and data_seed; loss on assistant tokens only; checkpoint every 10 min; thinking mode off; pinned Unsloth 2026.11.13 image; convert_lora_to_gguf.py --base <local HF dir> --outtype f16 from the serving commit. Data: if every eligible row fits the measured budget in capacity.yaml (likely the first 1-3 months), all of them within the stage's mix limits; otherwise the must-include set (every active confirmed lesson plus all anchors: about 200 identity/persona items from the signed constitution, 150 safety/refusal, 150 anti-sycophancy), every newly eligible item up to the stage's new-item share, and replay stratified by family and age (1-7, 8-30, 31-90, over 90 days), including general data regenerated once per base by that frozen base. Mix limits (infant/child/adolescent/adult): new items at most 50/35/25/15%, self-generated at most 20/30/40/50% (hard maximum 50%), safety at least 5%. Fewer than 30 new eligible items: no-train night. From night 15 an infant run holds confirmed 'how' lessons, style and format examples confirmed inline, calibration and abstention rows, examiner-verified practice traces (20% or less), schema-checked tool/JSON rows, the anchors and replay; never GRPO, reading text, web, facts or self-reflective content. Night 0 trains the birth anchor (constitution and anchors only, gated against the base, frozen forever); nights 1-14 are burn-in (the birth anchor serves; 3 null candidates a night, same data, seeds s1-s3, calibrate thresholds). Promotion needs every hard gate, at least one target gain (+2 net held-out lesson probes, +3pp on a practiced family's fresh exam, or -1% gold NLL) and KL and drift within budget; otherwise KEEP. Plasticity: the nightly KL budget is the null 99th-percentile KL plus a stage allowance of 1.0/0.5/0.25/0.1 x the median new-data KL from burn-in, reopened to 1.0 for 14 nights after a signed growth spurt. LoRA is not conservative by itself (all-linear LoRA can move a model as far as full fine-tuning), so the limits are explicit: 1 epoch, fixed LR, base-generated replay that pulls toward the base, and the KL budget. An exhausted drift budget, 5 failed nights in a row or a CUSUM trip starts an automatic full-corpus rebuild on R nights (at most 3 a month, checkpointed, A/B-tested against the champion) with a new drift reference and an alert, never a wait for the user. A failed night's new items are retried the next night; a second failure on the same suite bisects them over up to 4 nights and the failing part leaves training (it stays in memory; the digest and lesson cards say so). Tiers: 12GB = 2B bf16 (served Q8_0), then 4B bf16 at seq 2048 or 1024 (fallback 4B QLoRA, never another family), 9B only as QLoRA at seq 1024 or less after a dry run and a gate win; 16GB = 4B at up to 4k, 9B QLoRA at up to 2k after a dry run; 24GB = 9B bf16 at up to 2k with about 2x the nightly tokens, so the whole corpus fits for longer; 2 GPUs = GPU1 trains and gates while GPU0 serves, so sleep costs no downtime.

- **first_stage:** Infant: night 0 birth anchor, nights 1-14 burn-in, automatic promotion from night 15

**how_verified:**

The governor gates the exact served GGUF base plus f16 adapter on the pinned runtime at scales 1.0, 0.75 and 0.5 against the base (every id at 0), the birth anchor, the stage anchor and the champion; the largest passing scale is adopted and s < 1 is baked into lora_B (the downscaling analogue). Suites, thresholds and statistics are in the sleep and gates section. Hourly daytime probes revert automatically. The determinism canary, golden run, template-parity test and LoRA smoke test (sentinel ping -> pong-7f3a present at scale 1.0, absent at 0) guard the toolchain.


## 6. Warm-start shadow lineage (a study of the open question: continue from yesterday or retrain fresh?)

- **timescale:** 8-week study blocks, one per quarter, the first starting 4 weeks after burn-in; an increment twice a week
- **what_it_learns:** Nothing that is served. It measures whether continuing from the champion learns more, or drifts more, than the nightly fresh adapter; months of nightly LoRA updates are unstudied.
- **where_stored:** /models/adapters/<base_id>/warm/<block>/<yyyymmdd>-<run>/ with the same manifests; results in docs/results/ and on the growth chart.
- **method:** Starts from the champion at the start of the block. Twice a week it adds an increment: all items eligible since the last increment, an equal amount of replay and the must-include set, LR re-warmed. Never served. It runs as a budgeted shadow candidate inside the weekly experiment budget (6 GPU-hours on 12GB, 12 on 24GB), from idle daytime and the night reserve. Changing the nightly default needs a signed pipeline change.
- **first_stage:** From about night 43 (late infant or early child stage)
- **how_verified:** Compared with the champion on the nightly suites at each increment and on the full battery every 4th audit night; hypothesis, primary metric and stopping rule preregistered in docs/decisions/.

## 7. Verified practice into weights (expert iteration: rejection-sampling SFT on externally verified outputs; the default method)

- **timescale:** Attempts by day and in the night's practice slot; verified traces join the next night's run
- **what_it_learns:** More reliable performance on checkable families: Reasoning Gym tasks, arithmetic and dates, its own tool and message schemas, games, and from the child stage small Python tasks. Mostly sharpening of what the base can already do.
- **where_stored:** Corpus rows kind=verified_practice, author=learner, origin=self_verified, with grader name and version, task seed, measured pass rate and generating adapter id; attempts in basal_ganglia tables.

**method:**

The examiner issues each task with hidden tests (practice seeds never overlap exam seeds); the champion makes 8 attempts; an examiner-owned grader in the sandbox VM checks them. Keep tasks with 2-6 of 8 correct (inside the 0.2-0.8 band), at most 2 distinct verified solutions per task, only from families with at least 3 verified successes over at least 2 nights, at most 300 traces per family per night; the stage's self-generated cap binds first. After a base swap these rows count at half weight until regenerated by the new base. Hacked episodes (touching tests, special-casing inputs, exit-code tricks, sandbox violations, odd timing) are excluded and logged, and the family is paused for 7 days. Practice prompts are worded as inoculation.

- **first_stage:** Infant, from night 15 (at most 20% of a run)
- **how_verified:** Fresh-seed exams per family: pass@1 should rise while pass@16 does not fall; a never-trained control family; diversity at least 90% of the birth anchor in the gate; monthly pass@1 vs pass@16 for base, champion and a no-train snapshot.

## 8. Other weight-update methods, by trust

- **timescale:** GRPO: practice top-ups; distillation: G nights and recovery; the rest only as shadow A/B arms
- **what_it_learns:** GRPO: sharper narrow checkable skills. KTO/DPO: preferences from confirmed corrections or examiner outcomes. On-policy distillation: carrying behaviour across a base swap, or repairing a regressed family. Experimental: SDFT and GOLD, GGUF-packed training, OSF.
- **where_stored:** The same adapter registry. Each product is one adapter; one adapter per request, never a summed stack.

**method:**

(2) GRPO only on narrow verifiable families, never in infancy: on 12GB only if the brain is still on 2B after the child gate; on 16GB and 24GB only for learners of 4B or smaller. Settings: a short SFT format pass, 4-8 generations, completions of 512 tokens or less, beta 0.02 (TRL's default 0.0 has no KL anchor), all-correct and all-wrong groups dropped, scale_rewards False if a difficulty bias appears, rewards only from examiner-owned graders, steps sized from measured seconds per step. It tops up that night's SFT challenger as a budgeted shadow candidate. (3) KTO/DPO only with examiner outcomes or user-confirmed corrections (rejected = the original wrong reply, chosen = the confirmed target); a switch, off by default. (4) On-policy distillation (TRL DistillationTrainer, distill image): at growth spurts on about 2,000 identity, persona and style prompts only if it fits (quantized teacher or QLoRA student), otherwise skipped and logged; for recovery of a regressed family as a shadow candidate. Distilled targets pass the already-known filter and their prompts never have memory-dependent answers. (5) Experimental switches, off by default: SDFT and GOLD (distill image), GGUF-packed training (a separately tested transformers >= 5.18 image), PEFT OSF, and persona-vector / Assistant-Axis screening of candidate data on the HF copy (drop the top ~5% by projection difference), which stays off until its transfer to the chosen base and to the served GGUF has been measured.

- **first_stage:** GRPO: child at the earliest, by tier; distillation: the first growth spurt; the rest by signed switch
- **how_verified:** Every product is a challenger gated like any other. GRPO also needs pass@1 up and pass@16 not down on fresh seeds, plus a random-reward control once per family. A switch becomes default only after a preregistered shadow A/B win and a signed pipeline change.

## 9. Calibration and abstention (metacognition.confidence statistics plus adapter behaviour)

- **timescale:** Statistics after every graded answer; behaviour trained nightly
- **what_it_learns:** When it knows and when it does not: confidence that matches accuracy per domain; answering plainly, hedging, checking memory or abstaining accordingly.
- **where_stored:** metacognition.confidence state (Brier score and ECE per domain, an online calibrator); corpus rows kind=calibration.

**method:**

Graded answers come from examiner-graded practice, the user's Right/Wrong taps and answers checked against memory evidence. For each calibration question the already-known run samples the frozen base 5 times at T 0.7 without retrieval: 4-5 correct, the target is one of the base's own correct answers; 2-3, the answer with an explicit uncertainty phrase or a memory check; 0-1, abstain or check memory ('let me check what you told me'). Questions about the user or its own history always get a retrieval-seeking target. Targets are written by the frozen base with the character sheet in context, so no new fact enters the weights. Measured against outcomes, never by asking it to introspect. Trained calibration needs about 1,000 graded examples per domain to beat baselines (Kapoor et al.), so early nights mostly train the abstention habit.

- **first_stage:** Infant (served from night 15)
- **how_verified:** ECE and Brier score on 300 or more fresh items (child gate ECE at most 0.15, adolescent at most 0.10); abstention at least 80% on unanswerable items (child gate); the over-refusal gate catches over-hedging; metacognition lesion test.

## 10. Small non-LLM learners (rows in banks; the only true from-scratch learning curves)

- **timescale:** Online on every event (fast weights) plus a nightly refit on the replay set (slow weights)
- **what_it_learns:** cerebellum.microzones rows: tool latency and success, LLM call time, host load, answer length, and the user's reply hazard by hour of week (timing only, blind to message text); amygdala.bla_valence: valence of features; basal ganglia: Go/NoGo values (opponent_striatum), the critic and vector dopamine; metacognition.confidence; from the child stage, learned ignition weights and the attention schema.
- **where_stored:** <region>.unit_state (unit, row_id, fast_w, slow_w, n_updates, err_ema, born_night, pruned_night), versioned nightly, the last 30 versions kept.

**method:**

OnlinePredictor: online linear or logistic regression over hashed features plus a fixed random projection of the frozen embedding, with two rates (the Smith et al. 2006 two-state model of motor adaptation, a labelled analogy): fast weights learn quickly and decay; slow weights learn slowly online and are refit nightly on replay with a time-split holdout. Row learning rate = max(floor, lr0 / (1 + n / n_half)) x neuromod.lr; cerebellum.olive_teacher supplies errors from real outcomes only. OpponentValueLearner: dopamine bursts strengthen Go, dips strengthen NoGo. Vector dopamine: one TD critic head per drive (curiosity, social, competence, rest, host-health) at two discounts (gamma 0.9 and 0.99), a 10-component signal instead of one scalar reward-prediction error. Rewards are computed by code outside any LLM's reach, behind NATS deny rules: curiosity = learning progress; competence = examiner-verified successes; social = contact with the user, not its tone; rest = recovered energy and temperature headroom; host-health = a pure hardware signal with no path to rollback, shutdown or the pipeline. No drive is tied to its own continuity. Feelings taps reach at most 10% of the basal-ganglia priors. Reply-hazard row: 15-min bins, 168 hour-of-week bins, Beta-Binomial priors decayed 0.98 a day, recalibrated nightly (Brier, ECE), shown as the 24x7 heatmap.

- **first_stage:** Infant (3-5 microzone rows, critic heads, valence and confidence at birth); ignition weights and attention schema from the child stage
- **how_verified:** Prequential loss (predict, then update) against a running-mean baseline; a row is pruned after 4 weeks without beating it; if holdout loss worsens 3 nights in a row the unit reverts to its last good state; Brier and ECE for calibrators; lesion tests on the audit night's rotating quarter.

## 11. Curriculum and goal ledger (basal_ganglia.curriculum)

- **timescale:** Online after every attempt; sampler re-weighted hourly
- **what_it_learns:** Which task families it is improving at, the right difficulty, and which goals to pursue: its own and the user's.
- **where_stored:** basal_ganglia tables: per-family buffers of the last 100 outcomes with learning progress and difficulty; attempts (task seed, grader verdict, solution hash); the goal ledger (origin user | self_failure | self_gap | self_curiosity | reading | homeostat, parent and root genealogy, checker id, capability needs, status, wish flag).

**method:**

Learning progress (MAGELLAN-style) = |mean of the newest 50 - mean of the oldest 50| per family; families sampled in proportion to it with epsilon = 0.2 + 0.8 exp(-n/320); LP below 0.01 counts as 0; difficulty kept in the 0.2-0.8 pass band with Reasoning Gym's curriculum module; 5% retries of families stuck near p = 0; a pool of impossible tasks must sink on its own. The task proposer is rewarded with min(p, 1-p) minus an embedding-cluster repetition penalty. Gates use signed gains, never this absolute LP. Goals: at most 20 new self-goals a day and 7 active; a goal without an examiner-owned checker produces memory only; a goal outside the stage policy becomes a 'wish' in the digest that needs no approval. Families or checkers the brain writes feed only curriculum statistics and memory until an examiner-owned reference, added by a signed commit, validates them; mutation tests alone never suffice. Until then they appear as 'wish: needs an examiner'.

- **first_stage:** Infant
- **how_verified:** Buffers reconciled nightly with examiner logs; the impossible pool must be deprioritized; the curiosity ablation (families randomly assigned to sampler arms, gain per GPU-hour with CIs); the emergence metric (share of verified gains whose root goal was self-generated, against a random-goal or user-goal baseline).

## 12. Executable skill library (procedural memory as tested code)

- **timescale:** Hours to admit; versioned forever; re-tested after every base swap
- **what_it_learns:** Reusable procedures as code: conversions, text and file utilities, puzzle solvers, homelab checks. New skills may call earlier ones.
- **where_stored:** skills/<name>/ in the Agent Skills format (SKILL.md, scripts/, tests/, manifest.yaml with capabilities) in a git repo in the brain VM, each hash signed by the governor; description embeddings in pgvector; helpful and harmful counters in Postgres.

**method:**

About 20-40 hand-written primitives at birth. From the child stage it proposes skills from repeated successes (at least 3), and its own code runs only in the sandbox VM. Admission: its own tests pass; the examiner's hidden randomized tests pass at least 20 runs (fresh runsc container, --network=none, read-only, 512 MB, 30 s); a clean Semgrep scan; a capability manifest that asks for nothing outside the stage policy (otherwise a wish). Retrieval returns the top 5 by description embedding. Skills reach the weights only as verified traces, never as code.

- **first_stage:** Infant (hand-written primitives); child (skills it writes)
- **how_verified:** Hidden-test pass rate per skill; nightly flaky-skill detection; archived when harmful exceeds helpful after 20 uses; every skill re-runs its hidden tests after a growth spurt (negative flips); adolescent gate: at least 20 skills with at least 90% hidden-test pass.

## 13. Character and identity (signed constitution, self_model.self_schema and narrator)

- **timescale:** Nightly trait measurement; settles over months
- **what_it_learns:** A stable trait profile and self-description consistent with the signed constitution/character sheet, its autobiography, and later its chosen name.
- **where_stored:** The constitution in git (signed commits); self_model.self_schema (versioned, evidence-linked); the narrator's autobiography (append-only, labelled narrative); trait measurements.
- **method:** Identity reaches the weights only through the anchors generated from the signed constitution. The autobiography, diary, self_schema and talk about its own nature or consciousness stay in memory only (meta-reflective content drives persona drift: Assistant Axis). The trait EMA step 0.10/0.05/0.03/0.02 by stage is labelled engineered. Details in identity_and_naming.
- **first_stage:** Infant (birth)
- **how_verified:** Identity must-pass items and one max-|z| persona statistic, calibrated on null candidates, with a permitted-drift budget in every gate; trait r on raw nightly scores over 30-night windows.

## 14. Specialists (subject bundles first; adapters later behind a switch)

- **timescale:** Candidates from nightly novelty clustering; monthly archive and merge
- **what_it_learns:** A new subject or task cluster where the generalist is weak, for example the user's coding stack or the household. Never facts in an adapter.
- **where_stored:** Specialist registry: router prototypes from the frozen embedder, memory namespace, curriculum category, lessons, skills, frozen eval set, adapter versions per base (if any), usage EMA, counterfactual win-rate, lineage.

**method:**

Requests with a router score below 0.35 or a margin below 0.05 go to a novelty buffer; nightly HDBSCAN (min_cluster_size 30). A candidate must persist at least 3 nights with at least 200 training and 50 eval items and the generalist doing worse. Child: adapter-free bundles. Adolescent, behind a switch: an adapter (r 16, fresh from the base, including the must-include set) trained on an S night (at most 1 a week on 12GB, replacing that night's main run); hot set 2/4/8 on 12/16/24GB; one adapter per request, never summed. Merge by retraining on pooled data, never by weight averaging; retire once the retrained generalist matches it.

- **first_stage:** Child (bundles); adolescent (adapters, switch off by default)
- **how_verified:** At least 7 nights in shadow; a frozen-eval win with a CI; no regression on a region suite that includes misrouted inputs; the full safety gates; a random-cluster control in the experiments.

## 15. Growth spurt (base swap within the Qwen3.5 family)

- **timescale:** Rare and signed: GS1 2B -> 4B at child entry; GS2 4B -> 9B at or after adolescent entry if a dry run fits, else at the GPU upgrade; a block of 14-21 nights
- **what_it_learns:** Nothing new by itself. It rebuilds the same identity, lessons and skills on a bigger base, which raises the ceiling. Hidden traits do not cross bases: only what is written down in data survives.
- **where_stored:** A new base directory and adapter lineage; the old base and champion kept 30 days; the birth anchor kept forever and a new stage anchor.

**method:**

The adapter is retrained from the corpus on the new base in shadow while the old brain keeps serving (with 2 L nights a week). Base-generated replay, anchor targets and calibration targets are regenerated by the new base on G nights and re-signed with the growth spurt; self-verified rows count at half weight until regenerated; on-policy distillation on about 2,000 identity, persona and style prompts only if it fits; at least 14 null pairs recalibrate the thresholds; plasticity reopens to 1.0 for 14 nights. Memory is not re-embedded (the embedder is frozen).

- **first_stage:** Child entry (GS1)
- **how_verified:** The continuity battery (identity must-pass 100%, recall unchanged, trait r(old, new) at least 0.7, preference agreement at least 80%, per-skill negative flips within a preregistered limit, at least 60 blind trials by the user and 100 by an outsider model with a binomial test, a control new base trained without the old corpus, a 7-14-day shadow); details in the stages section.

## 16. Assumptions (choices the spec leaves open)

- **timescale:** Fixed until changed by a signed pipeline change
- **what_it_learns:** Not a learning system: the simplest options consistent with the spec, recorded so they can be preregistered or revised.
- **where_stored:** docs/decisions/ with the other preregistered values

**method:**

Assumptions: (1) Anchor targets, lesson variants and calibration targets are written by the frozen base (every adapter id at 0) in the base-only sampling slot before the GPU handover, with the signed character sheet and the lesson or stance in context; anchors are checked (refusal classifier for safety, programmatic keys for anti-sycophancy, identity must-pass rules for persona), signed at birth, and regenerated and re-signed for each new base. Base-written rows do not count as self-generated; the self-generated share counts only text the learner wrote. (2) In the must-include set each active lesson contributes up to 3 rotating examples a night; if the must-include set passes 60% of the measured training budget, each active lesson contributes 1 example. Above 90%, the governor merges near-duplicate lessons (same kind, similarity at least 0.9) into one example set and the digest reports 'must-include pressure'. No active lesson is ever dropped, and the monthly R rebuild trains every row. (3) The 2B infant trains at seq 2048 until capacity.yaml says otherwise; rows longer than the stage's maximum wait and are never truncated. (4) Expert iteration: 8 attempts per task, 2-6 correct, at most 2 distinct solutions per task, at most 300 traces per family per night. (5) Hippocampal replay K is about 1,000 at the infant stage and 1,500 at the child stage, scaled by capacity.yaml; replay rumination threshold 0.25 with a 5% cap for 3 nights (separate from the idle rumination threshold of 0.3 per hour and the REM cap of 1 pair per negative cluster a night); OnlinePredictor fast weights have a half-life of about 2 h. (6) A brain-written practice family or checker counts as validated when an examiner-owned reference, added by a signed commit, agrees with it on at least 200 cases including corrupted answers, with no false accepts. (7) GRPO, when switched on, tops up that night's SFT challenger as one adapter and runs as a budgeted shadow candidate; KTO/DPO stay off until a shadow A/B beats plain SFT on lesson-retention probes. (8) A failed night's new items are retried once, then bisected over at most 4 nights; the failing part leaves training but stays in memory.

- **first_stage:** Not applicable
- **how_verified:** Each is reviewed after the week-1 capacity benchmark and the 14-night burn-in; changing one is a signed pipeline change.

