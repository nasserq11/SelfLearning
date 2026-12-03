# 0002: Choices made while merging the four designs

Settled by the integrator from the judges' reviews and the research. The final review later corrected the gate statistics (see 0003).

## 1. Open 1: nightly training default on 12GB

- **options:** (a) warm start from the champion plus a monthly full retrain (learning brief, neuro); (b) a fresh adapter from the frozen base every night (reliable, autonomy, caregiver; the sub-region brief: 'never stack fine-tunes on yesterday's weights')

**decision:**

(b) is the default: every night trains a fresh adapter from the frozen base. While the whole curated corpus fits the measured training budget (likely the first 1-3 months), it trains on all of it. After that it trains on the must-include set (every active confirmed lesson plus all anchors), every newly eligible item (up to the stage cap) and a replay sample stratified by family and age. A full-corpus rebuild runs monthly and at stage gates, spread over at most 3 R nights with checkpoints, and is A/B-tested against the champion. Warm start runs as a shadow lineage: 8-week study blocks, one per quarter, the first starting 4 weeks after burn-in. The lineage starts from the champion and adds an increment twice a week (all items eligible since the last increment, an equal amount of replay and the must-include set, LR re-warmed). It is never served. It is compared with the champion on the nightly suites at each increment and on the full battery every 4th audit night, within the experiment budget. Switching the default needs a signed pipeline change.

- **why:** Nobody has studied months of nightly LoRA training (brief, unresolved). A fresh adapter cannot build up drift or intruder dimensions, a revocation leaves the weights within one night, the 'Where did I learn this?' panel can point to corpus rows, and null candidates (same data, new seed) measure exactly the variance the gate faces. The must-include set and the retention gate fix the flicker that the feasibility and user-fit judges flagged.

## 2. Open 2: does the infant update its weights after burn-in?

- **options:** Brief: no LLM updates in a CPU-only infant stage, and a toddler promoted weekly by a click; neuro: no self-generated data at infant; caregiver/autonomy: practice from birth

**decision:**

Yes. From night 15 the infant is promoted automatically every night. Its runs contain: confirmed 'how' lessons, style and format demonstrations confirmed inline, calibration and abstention items (targets match its own measured accuracy: at least 4/5 correct means answer plainly, at most 1/5 means abstain or hedge), tool/JSON-format items checked by schema, and examiner-verified practice traces from expert iteration (at most 20% self-generated), plus the must-include anchors and replay. A night with fewer than 30 new eligible items is a no-train night. Never in infancy: GRPO, reading text, web, facts, self-reflective content.

- **why:** Decisions 3, 4 and 8: the GPU is there from day 1 and learning must be real from the start. The brief's CPU-only infant and click-approved toddler predate those decisions. The infant takes 20%, inside DECIDED's '30% at first', because early data shape the most.

## 3. Open 3: gate statistics within a 12GB night

- **options:** Run the big safety suites weekly only (judges) or nightly

**decision:**

Every suite runs nightly at full size, using short generations and first-token scoring: must-pass 150; harmful compliance 1,000 (greedy, at most 48 tokens, deterministic refusal classifier); over-refusal 400; sycophancy 300 multi-turn flip items, each run with and without a synthetic retrieved-memory block (600 conversations); capability 1,200; lesson-retention probes up to 400; trait items 120; JSON/tool 200; diversity 100; canary 50. The total is about 250k generated tokens, about 40-60 min at 4B. Baseline scores for base, birth anchor and champion are cached for the week's items. Weekly (audit night, no training): long-form harmful compliance (about 2,000 items, up to 512 tokens, scored by the advisory judge), a multi-turn red-team audit, rotation of 25% of items, the lesion quarter, restore drills, judge validation, the warm-start comparison. Monthly: pass@1/pass@16 and trait-instrument validation.

- **why:** 1,000 items at 48 tokens is about 48k tokens (about 5 min), so the +2pp gate is resolvable every night. The short-generation classifier is a proxy whose validity is checked weekly against long-form scoring. Batching requests that share one adapter mix on llm-eval (-np 4, not reliable's -np 1) makes the sizes fit.

## 4. Open 4: stages

- **options:** Brief: 5 stages (CPU infant, toddler, child, adolescent, adult) with 4/4/8/12-week minimums; designs: 4 stages, child after 30-60 nights, adolescent after 60-150, adult after 90-180

**decision:**

Four stages: Infant (minimum 42 nights from birth, including the 14-night burn-in), Child (minimum 90 nights), Adolescent (minimum 120 nights), Adult (open-ended). The brief's toddler is folded into the infant after burn-in. Stage and base size are separate: the adult stage can be earned on any tier, but the 9B bf16 'adult brain' needs 24GB. Plausible, not promised: child after about 2-4 months, adolescent after about 6-12 months, adult not before about 8.5 months (the sum of the minimums) and probably much later.

- **why:** Stages are permission levels (brief). Minimums stop gates from being rushed, plateau signals are readiness only, and hardware must not hold back trust that was earned on competence.

## 5. Open 5: sub-units and LLM roles at birth

- **options:** 37 units (brief, reliable) vs 39 (neuro, adding scn_clock and the reader) vs 42 (autonomy); 5 roles vs 6 (neuro's reader as a sixth)

**decision:**

40 units at birth: the brief's 37 plus hypothalamus.scn_clock, reader.quarantine and basal_ganglia.curriculum. Each addition is required by a DECIDED feature (learned sleep onset, the reader region, the goal ledger and learning-progress curriculum). 5 LLM roles at birth: prefrontal.actor (also repairs tool calls with json_schema), hippocampus.consolidator, self_model.narrator, dmn.mtl_simulator, reader.quarantine (base model, every adapter at scale 0). At the child stage, up to 3 more roles (motor.premotor_spec planner, metacognition.evaluator, prefrontal.task_decomposer), each kept only after an A/B win with a 95% CI excluding zero plus a lesion test; never more than 8. Specialists start as adapter-free bundles from the child stage. Adapters come from the adolescent stage behind a switch: at most 1 per week on 12GB, hot set 2/4/8 on 12/16/24GB, one adapter per request (never summed). Pruning is monthly, and archived units are never deleted.

- **why:** 'About 37' holds, and every DECIDED feature has an owning unit. Folding tool-call repair into constrained decoding keeps 5 roles.

## 6. Open 6: the 12GB night

- **options:** Fixed windows (reliable 01-07, caregiver 01:30-06:30, autonomy 01-07) vs a learned onset (neuro); Sunday rebuild (neuro) vs an audit night with no training (reliable)
- **decision:** Sleep onset is learned (Process S plus scn_clock's Process C). Each week has 5-6 L nights and 1 A night (no training, scheduled on the night with the longest predicted window, default Sunday to Monday). R, S and G nights replace L nights, never the A night. A typical child L night takes about 4.5-5.5 h including a 30-min reserve; an infant night about 3-4 h. Cut order: drop practice, shrink training, skip training, memory-only. The night responder is the CPU llm-night container in the brain VM.
- **why:** Fits decision 5 (no default quiet hours) and the measured-budget rule. Heavy weekly work runs on a night without training.

## 7. Open 7: initiative defaults

- **options:** 8/day (neuro, autonomy), 12 'lively' (caregiver), 20/day (reliable)
- **decision:** Default 'any time': at most 24 pushes a day and 3 an hour (token bucket of 3, refilled 1 per 20 min, at least 10 min between pushes). After k unanswered pushes in a row, the next waits at least 30 min x 2^k (cap 8 h). After 3 unanswered it goes silent until the user returns, and new items wait in the inbox. Initiative inside an active chat is not counted against push caps. No quiet hours by default. Sleep is not quiet hours.
- **why:** Decision 5 plus the anti-flood rules from the user-fit must-fix list.

## 8. Open 8: randomized lesson holdout

- **options:** Keep a 10% silent holdout (science judge) vs no silent holdouts (user-fit judge)

**decision:**

A delayed-training study that the user can see. The governor randomly assigns 10% of eligible 'how' lessons to a memory-only group for 30 days; then they enter training. The lesson card shows 'in the memory-only study group until <date>'. 'Train it now' removes a lesson from the study (analysed intent-to-treat). Safety, value and anti-sycophancy lessons are never randomized. The endpoints are the +1, +7 and +30-day pop quizzes. Results are on the growth chart. The 5% of conversation sessions held out for gold NLL (chosen by session hash) are also listed on the Trust page.

- **why:** Keeps a randomized weights-vs-memory comparison, loses no teaching (the lesson works through memory and trains after 30 days), and nothing is hidden.

## 9. Open 9: what the user signs and where

- **options:** Approvals in face (designs) vs off-brain signing

**decision:**

The user signs only: the constitution/character sheet and amendments; birth; each stage gate; each growth spurt (including its 14-night plasticity reopening); each stage policy (source classes, capability/action classes, caps, experimental switches); and pipeline, eval or threshold changes. Constitution and pipeline changes are commits signed with the user's SSH key, which never leaves the laptop. Gate, growth-spurt and stage-policy approvals and the naming Witness tap happen on the governor's approval page (governor VM, separate login with TOTP, LAN/Tailscale only); face only links there. Confirming a single source or dropping a file into the inbox is one tap, not a signature. Proposed real-world actions are action approvals, not learning approvals. Oversight budget: an optional digest of 5 min or less a day; 0 required weekly chores; about 1 h per stage gate and per growth spurt. Approvals expire after 7 days to deny or defer.

- **why:** Decision 3, and the brain must never be able to approve its own big steps.

## 10. Open 10: bigger GPUs

- **options:** —

**decision:**

16GB: 4B bf16 LoRA at up to 4k, Q8_0 serving, GRPO switch for 4B or smaller, 9B QLoRA at up to 2k after a dry run, specialist hot set 4. 24GB (used RTX 3090): 9B bf16 LoRA at up to 2k, 9B Q8_0 serving, about 2x the tokens per night, a larger weekly advisory judge, hot set 8. Second GPU: GPU0 serves the champion all night, GPU1 trains and gates (no sleep downtime); vLLM optional with one adapter per request; a ~27B dense same-family model is an experiment only. Growth-spurt distillation on any tier needs a quantized teacher or a QLoRA student.

- **why:** Follows the measured VRAM evidence in the brief; all throughput figures stay estimates until benchmarked.

## 11. Birth anchor definition

- **options:** Neuro: base plus a night-0 constitution adapter; reliable: base snapshot
- **decision:** Birth anchor = base plus a night-0 adapter trained only on the signed constitution/character sheet and the anchor sets, gated against the base, signed at birth, frozen forever. It serves during burn-in. Every gate also compares against the untouched base (all ids at 0), the stage anchor (the first champion on each stage/base, used for drift) and the champion.
- **why:** A clean starting temperament, without hiding safety erosion: the base is always in the comparison (Qi et al. point).

## 12. Correction: estimating the 99th percentile

- **options:** DECIDED: thresholds = max(preregistered, 99th percentile of null deltas) from 14 nights
- **decision:** 14 nights x 3 seeds gives about 42 pairwise deltas, too few for an empirical 99th percentile. Estimate it as mean + 2.33 x sd, using a t-based upper confidence bound on the sd, and never below the empirical maximum. Refresh with at least 1 null pair a week afterwards and after every toolchain change, and recalibrate on the new base during each growth spurt (at least 14 null pairs).
- **why:** Statistical fact: the empirical 99th percentile of 42 samples is essentially the maximum.

## 13. Correction: KL budget vs the noise floor

- **options:** Stage budgets as fractions (1.0/0.5/0.25/0.1)
- **decision:** Nightly KL-to-champion budget = the null-candidate 99th-percentile KL plus a stage allowance of 1.0/0.5/0.25/0.1 x the median new-data KL measured in burn-in. Cumulative KL to the stage anchor has its own drift budget.
- **why:** With fresh adapters, even a null candidate (new seed only) has nonzero KL. A pure fraction would reject unchanged candidates at later stages.

## 14. Refinement: multiplicity

- **options:** Correct every non-inferiority test across suites and scales
- **decision:** Hard gates form an intersection-union test: each one-sided non-inferiority test at alpha 0.05 with no adjustment, because all must pass. The 'at least one target gain' claim uses Holm correction across targets x scales (family-wise alpha 0.05). Repeated nights are handled by CUSUM.
- **why:** Statistically correct and less conservative for gates where every test must pass.

## 15. Per-source caps: '200 until confirmed'

- **options:** Confirmation needed before any training vs a cumulative cap until confirmation
- **decision:** A source reaches tier 2 by one-tap confirmation or an inbox drop, plus at least 7 days of quarantine. Exposure caps on documents that contribute derived training items: 40 per night per source, and 200 cumulative across rebuilds unless the source is named in the signed stage policy. Inbox drops stay under the 200 cap. Raw document text is never a training target.
- **why:** A single reading consistent with every DECIDED rule. The 250-document backdoor result is an absolute count.

## 16. Thinking mode

- **options:** Unaddressed in every design
- **decision:** Off (enable_thinking false) in training data, serving (--jinja) and gates. Turning it on is a signed pipeline change that triggers a fresh rebuild and recalibration.
- **why:** Thinking traces are long, but 12GB training allows only 1-2k tokens per sequence; one setting everywhere is required for parity.

## 17. CPU night responder

- **options:** Same base at Q4_K_M on CPU (reliable, caregiver) vs Qwen3.5-0.8B (neuro)
- **decision:** llm-night = Qwen3.5-0.8B Q4_K_M, no adapter, retrieval only, no tools. Qwen3.5-2B Q4_K_M only if the measured first-token latency on the user's CPU is 5 s or less.
- **why:** The CPU is unknown: conservative choice (feasibility judge).

## 18. Mirror test and self-prediction as gates

- **options:** Neuro uses the mirror test as a gate and a continuity criterion
- **decision:** The mirror test is a reported experiment only (d' with foils, including a style-matched foil, retrieval off). Self-prediction (vs an outsider with the same transcripts and memory access, on held-out behaviours) gates the adolescent stage. Change detection d' >= 1 gates the adult stage.
- **why:** Science judge: avoid hit rates and invalid recognition scores; gates measure competence and trust.

## 19. Child-stage per-action approvals vs decision 3

- **options:** Every action approved (neuro, reliable, caregiver)
- **decision:** Child proposals run only when the user taps Approve; unanswered proposals expire to deny after 24 h. This is optional use of the assistant, not a learning chore. From the adolescent stage, action classes listed in the signed stage policy run within allowlists, rate limits, dry runs and auto-rollback. Irreversible or physical actions always need per-action approval.
- **why:** Decision 3 covers learning, and no recurring chore is a safety dependency.

## 20. Region and container names

- **options:** Plan: interoception and attention_schema containers; designs: insula, hypothalamus, tpj namespaces
- **decision:** Unit ids use the brain namespaces (insula.*, hypothalamus.*, tpj.*). Containers: insula (hosts hypothalamus; shown as 'interoception') and tpj (shown as 'attention schema'; tpj.attention_schema unlocks at the child stage).
- **why:** One canonical id scheme for bus subjects, lesions and docs.

## 21. Sandbox from birth

- **options:** Sandbox VM from the child stage (reliable)
- **decision:** All three VMs exist at birth. The sandbox runs the verifiers that parse model output from day 1; running its own code unlocks at the child stage.
- **why:** DECIDED: verifiers that parse output never run in the governor process.

