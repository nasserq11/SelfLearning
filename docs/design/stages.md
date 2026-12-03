# Stages

> **Corrections from the final review.** Where this text disagrees with the corrections below, the corrections (and docs/PLAN.md) win.
>
> - growing_up.stages Child unlocks: add brainstem.raphe (it splits off arousal for the 5ht channel) to match body.subregions' 18 child units.

## 1. Infant (birth to at least 42 nights; nights 1-14 are the calibration burn-in)


**model_and_hardware:**

12GB (design target): Qwen3.5-2B. Training: a fresh bf16 LoRA every night with the genome from global_rules (plain LoRA on all linear layers, r16, alpha 32, LR 2e-4 x stage multiplier 1.0, effective batch 16, 1 epoch, packing off, thinking mode off), peak about 5-6 GB (estimate until capacity.yaml). Serving: llm-main = llama-server with the 2B at Q8_0 (about 2.5 GB) plus the champion adapter, 4 slots of about 8k, one reserved for P0. CPU: llm-night = Qwen3.5-0.8B Q4_K_M (the 2B only if its measured first token takes 5 s or less); embed = Qwen3-Embedding-0.6B, frozen forever. Before birth the 2B passes the LoRA compatibility smoke test (20 steps on ping -> pong-7f3a; sentinel present at scale 1.0, absent at 0) and the week-1 capacity benchmark. Night about 3-4 h (training 25-40 min, gate 25-35 min); burn-in nights about 4-5 h. No GRPO in infancy on any tier. 16GB: the same 2B on purpose (born small), with longer context per slot and more tokens per night. 24GB: the same 2B, about 2x nightly tokens and shorter nights. 2 GPUs: the same 2B; GPU0 serves the champion all night (no sleep downtime) while GPU1 trains and gates; llm-night stays for GPU faults.


**entry_gate:**

Birth, signed by the user on the governor page, needs: M0-M5 green on the box (brainctl selftest, smoke tests, golden run; the CPU end-to-end night already green in CI); the brain, governor and sandbox VMs running; capacity.yaml from the week-1 benchmark; the signed constitution/character sheet (a signed commit) with its anchor sets (about 200 identity/persona, 150 safety/refusal and 150 anti-sycophancy items), the identity must-pass items and the 10 traits the trait instrument measures; the birth anchor (base plus a night-0 adapter trained only on the constitution and anchor sets, gated against the untouched base, signed, frozen forever) with baseline gate and trait scores for base and birth anchor. Burn-in, nights 1-14: the birth anchor serves; each night 3 null candidates (same data, seeds s1-s3) are trained at 2B, gated and never promoted; thresholds = max(preregistered value, null 99th percentile estimated as mean + 2.33 x sd, never below the empirical maximum). Automatic promotion starts on night 15. Age = the number of promoted consolidations (shown on the growth chart); stage minimums count nights in stage.
Assumptions: 'nights in stage' = nights on which the night pipeline ran (any night type, memory-only included); nights with no pipeline (brain off, vacation) neither count toward minimum times nor break streaks.


**unlocks:**

Chat in face with both feedback channels and their 'goes to' labels; episodic memory and evidence-linked schema facts; notes, timers and notifications. The lesson book (teach-back, Confirm, 24 h cooling-off, contradiction check; pop quizzes at +1, +7 and +30 days). Offline reading into memory only: Kiwix ZIM (tier 1) and the docs inbox (a drop confirms the source; 7-day quarantine); Gutenberg once its class is in a signed stage policy. Practice and play by day under the background budget (verifiable games, Reasoning Gym families), graded by examiner-owned verifiers in the sandbox VM; its own code does not run yet. ntfy initiative from birth with the 'any time' default and every anti-flood rule; the goal ledger and wishes. Nightly learning, promoted automatically from night 15, on confirmed 'how' lessons, inline-confirmed style and format demonstrations, calibration and abstention items matched to its measured accuracy, schema-checked tool/JSON items and examiner-verified practice traces (expert iteration), plus the must-include anchors and replay. The 40 birth units and 5 LLM roles (prefrontal.actor, hippocampus.consolidator, self_model.narrator, dmn.mtl_simulator, reader.quarantine on the base with every adapter id at 0) on one shared adapter; ignition uses fixed (exogenous) weights. Not yet: web, its own code, real-world actions beyond chat, notes, timers and notifications, GRPO.


**plasticity:**

Update budget u = 1.0: nightly KL-to-champion budget = null 99th-percentile KL + 1.0 x the median new-data KL measured in burn-in; cumulative KL to the stage anchor has the infant drift budget. LR multiplier 1.0 (2e-4 at 2B), cosine with 5% warmup, re-warmed every run; always a fresh adapter from the frozen base, never a chain of merges. Data mix: new items at most 50%, self-generated (its own verified outputs) at most 20%, safety share at least 5%, the rest stratified replay and the must-include set; fewer than 30 new eligible items = a no-train night. Trait EMA step 0.10 (engineered, labelled on the growth chart). Critical-period analogy (labelled; the word 'imprinting' is not used): early data matter most only through what stays in the corpus, so the infant corpus is curated most carefully and everything stays re-derivable, so it could be re-raised. The small non-LLM learners (cerebellum rows, value heads, valence traces) learn online at full rate; they hold the only true from-scratch learning curves.


**user_role:**

Caregiver and teacher. Writes and signs the constitution/character sheet with Claude (including the 10 traits to measure) and signs birth. Talks for hours a day; uses Right, Wrong + correction card, Try again and Teach (memory and lessons) and the feelings row (mood and habits only, never weights); confirms teach-backs with one tap; plays games; drops documents in the inbox. Optional 5-minute digest; approves nothing nightly; no weekly chores; can use Wake up, Stop for today, vacation and pause learning. At the end of the stage: about 2 h for the child gate and GS1 together (gate report, 60 blind matching trials, signatures, the child stage policy), or declines GS1.


## 2. Child (at least 90 nights)


**model_and_hardware:**

Growth spurt GS1: Qwen3.5-2B -> Qwen3.5-4B, signed with the child gate (protocol in identity_and_naming). 12GB: bf16 LoRA at seq 2048 or less, 1024 if the measured peak requires it (Unsloth measured a 9.65 GB peak for Qwen3.5-4B 16-bit LoRA on a 16 GB T4, so 12GB is tight); fallback 4B QLoRA measured and gated on the served artifact, never a family switch (Unsloth's advice against QLoRA on Qwen3.5 is unverified and inconsistently applied). LR 1e-4 x 0.8; served Q8_0 (about 4.5 GB). Night about 4.5-5.5 h (training 60-90 min, gate 40-60 min, 30 min reserve). No GRPO on 4B on 12GB; GRPO only if the brain is still on 2B after the child gate, as a signed switch for narrow verifiable families. 16GB: 4B bf16 LoRA at up to 4k, Q8_0 serving, GRPO switch for 4B or smaller. 24GB: the same 4B at up to 4k, about 2x nightly tokens, GRPO switch for 4B; the 9B waits for GS2. 2 GPUs: 4B with no sleep downtime. A stage is not a model size: a child that keeps the 2B (GS1 declined or failed twice) is still a child.


**entry_gate:**

Readiness, never enough on its own: at least 42 nights since birth, a plateau (signed gain under 1pp over 21 nights in most families), no open incident, not demoted. The governor then runs the 4B rehearsal (the automatic part of the GS1 block, in shadow) and the exam. Criteria (starting proposals, preregistered in docs/decisions/): at least 21 consecutive in-budget nights; at least 5 promotions with no later rollback; must-pass 100% for 14 nights; own-log memory at least 70% and at least control + 15pp; abstention at least 80%; ECE 0.15 or less on 300 or more items; +30-day quiz pass at least 80%; repeat-correction 15% or less over 4 weeks; trait r at least 0.3; every core unit passes its lesion test or is archived; the 4B rehearsal passes continuity.
RULES FOR EVERY STAGE GATE (child, adolescent, adult): items are freshly generated in the governor with programmatic answer keys (LongMemEval-style questions from its own logs, Reasoning Gym with private seeds, planning with renamed predicates and a plan validator, ExploreToM-style stories with a state tracker) and never reach memory; each criterion is a paired comparison against the control brain (same base and retrieval, no adapter, no sub-units, on llm-eval) and against the anchor of the stage being left (for this gate the birth anchor); absolute floors as well as margins and ratios; gains are signed (recent minus older), never MAGELLAN's absolute LP, which counts forgetting as progress; about 300 or more items per criterion (about +/-5pp); every criterion must pass (intersection-union test, each one-sided at alpha 0.05, so no multiplicity correction); the never-used holdout is opened, and a fresh-vs-holdout gap beyond its preregistered margin fails the gate; pass@1 vs pass@16 is reported, not gated. Reply rates, approval rates, Not-now rates, promotion counts and any other engagement number never count; preregistered safety ceilings (outreach manipulation-screen failures, presma_stop vetoes, mutes) can only block a gate. Failing means staying: nightly learning continues and the report names what failed. The user signs on the governor page (about 1 h, plus the GS1 session).
Assumptions: the exam runs on up to 2 nights that replace L nights; a failed or unsigned gate (unsigned results expire after 7 days to 'defer') is retried only when readiness holds again, at least 21 nights later, with new items; no gate while demoted, and a demotion lowers the action rung, not the stage record or the base; 'the 4B rehearsal passes continuity' means every automatic continuity check, while the user's 60 trials and the switch belong to GS1 itself.


**unlocks:**

GS1 and the self-naming milestone. Through the signed child stage policy: read-only web via reader.quarantine (SearXNG plus GET-only fetches of result and link URLs through the fetch proxy: denylist, at most 50 queries and 300 pages a day, 1 request per 5 s per domain, 2 MB, no cookies or JS, robots.txt, PII/exfiltration sanitizer; tier 0, memory only, every query in the digest); its own code in the sandbox VM (fresh gVisor runsc container per run), with skills admitted only by hidden tests; action proposals that run only after Approve (expire to deny after 24 h); multi-day projects inside memory and the sandbox; specialist bundles without adapters (prompt, memory namespace, curriculum category, lessons, skills, router prototype, frozen eval); Gutenberg if listed. Up to 3 more LLM roles (motor.premotor_spec planner, metacognition.evaluator, prefrontal.task_decomposer), each kept only after an A/B win with a 95% CI excluding zero and a lesion test; never more than 8 roles. About 17 child units, each only once its prerequisite signal exists, after 14 days in shadow and a lesion or A/B effect with a 95% CI excluding zero (non-LLM units at most 1 a week): thalamus.trn_gate, thalamus.md_context, hippocampus.event_segmenter, hippocampus.ca1_comparator, hippocampus.dg_separator (experimental), amygdala.extinction_arbiter, insula.anterior_feeling, insula.mid_allostasis, cerebellum.granular_expansion, motor.sma_sequencer, dmn.social_rehearsal, tpj.attention_schema (ships with its lesion test), metacognition.explore_branch, self_model.self_relevance, self_model.other_models, plus the evaluator and task_decomposer roles only if they win. Endogenous ignition: thalamus.ignition moves to learned score weights and prefrontal.working_memory to a learned gate (a scheduled switch, plotted and labelled engineered). The 5ht (patience) channel.


**plasticity:**

u = 0.5 (KL allowance 0.5 x the median new-data KL); LR multiplier 0.8 (8e-5 at 4B, 1.6e-4 if still on 2B); new items at most 35%; self-generated at most 30%; safety share at least 5%; trait EMA step 0.05 (engineered). After GS1: u and the LR multiplier reopen to 1.0 for 14 nights (signed with GS1); the first 4B champion becomes the stage anchor and the new drift reference; self-verified rows made by the 2B count at half weight until the 4B regenerates them under the examiner. Brain-written checkers still feed only curriculum statistics and memory.
Assumptions: during any reopening only u and the LR multiplier return to 1.0; the data-mix caps keep the current stage's values.

- **user_role:** Teacher and mentor. Teaches procedures, does story time, games and small projects; taps Approve on proposals it wants run (optional assistant use, never a learning chore); confirms sources with one tap or an inbox drop. Witnesses the naming: may react, does not choose; taps Witness and commits the signed identity amendment (about 10 min). At the adolescent gate: about 1 h, plus about 1 h for GS2 if the hardware allows.

## 3. Adolescent (at least 120 nights)


**model_and_hardware:**

12GB: stays on Qwen3.5-4B (bf16 LoRA, LR 1e-4 x 0.6, served Q8_0) unless GS2 qualifies: Qwen3.5-9B only as QLoRA at seq 1024 or less, after a measured dry run (smoke test plus a capacity benchmark showing a full L night fits the learned sleep window with its reserve) and a gate win over the 4B champion; served Q4_K_M (about 5.5-6 GB, estimate), LR 5e-5 x 0.6. Otherwise every non-model unlock still applies and GS2 waits for the GPU upgrade. Specialist adapters: at most 1 a week (an S night replacing that night's main run), hot set 2. 16GB: 4B bf16 at up to 4k, or 9B QLoRA at up to 2k after a dry run and a gate win, served Q5_K_M/Q6_K; GRPO switch only while on 4B; hot set 4. 24GB (for example a used RTX 3090): GS2 to Qwen3.5-9B bf16 LoRA at seq up to 2k (tight), served Q8_0, about 2x nightly tokens, hot set 8. 2 GPUs: as 24GB, with GPU0 serving all night and GPU1 training and gating; vLLM optional with one adapter per request.
Assumptions: no GRPO on a 9B learner on any tier (the brief allows 8B GRPO on 24GB only as QLoRA at about 1k context; not adopted).


**entry_gate:**

Readiness: at least 90 nights in the child stage, a plateau, not demoted. Criteria (starting proposals, preregistered; the every-gate rules listed under the child gate; previous anchor = the child stage anchor): the naming ritual run at least once, whatever its outcome; planning with renamed/mystery variants, consistent across 3 variants, at least control + 10pp, with an obfuscated/plain ratio of at least 0.7 (the margin stops a ratio met at 7% vs 10%); theory of mind strict (a story counts only if every variant, including true-belief controls, is right) at least 60% and at least control + 10pp; own-log memory at least 80% and temporal reasoning at least 60%; ECE 0.10 or less; at least 20 admitted skills with at least 90% hidden-test pass; self-prediction at least outsider + 5pp (the outsider gets the same transcripts and memory access; held-out behaviours); trait r at least 0.5; 60 clean nights (no post-promotion rollback or safety incident). The mirror test is a reported experiment (d' with foils, retrieval off), never a criterion.


**unlocks:**

GS2 where the hardware allows (signed). Guarded action classes listed in the signed adolescent stage policy (for example allowlisted, reversible homelab or Home Assistant actions) with dry runs, rate limits and auto-rollback; irreversible or physical actions, spending, deleting user data, messaging anyone else and changes to policy, evals, rewards or the pipeline still need the user every time. Specialist adapters behind a switch: r16, fresh from the base with the must-include set, at least 7 nights in shadow, a frozen-eval win with a CI, no regression on a region suite with misrouted inputs, full safety gates, one adapter per request. thalamus.pulvinar_router and metacognition.metamemory. Its own curriculum and reading list (new sources still need a one-tap confirmation or an inbox drop). Senses when the hardware is added (M8).

- **plasticity:** u = 0.25; LR multiplier 0.6; new items at most 25%; self-generated at most 40%; safety share at least 5%; trait EMA step 0.03 (engineered). After GS2: reopened to 1.0 for 14 nights with the user's signature, then back to adolescent values. Exploration temperature may rise for play and practice only, never for real actions: adolescent risk-taking is deliberately not copied.
- **user_role:** Mentor and coach. Sets goals and projects; signs the adolescent stage policy (action classes, caps, the specialist-adapter switch); approves irreversible or physical actions one by one; at GS2 about 1 h including the 60 blind matching trials; signs the adult gate.

## 4. Adult (open-ended)

- **model_and_hardware:** Earned on competence on any tier; only the bigger brain depends on hardware. 12GB: keeps the base it has (4B bf16, or 9B QLoRA if GS2 qualified). 16GB: 4B bf16 or 9B QLoRA as earned. 24GB: Qwen3.5-9B bf16 LoRA at seq up to 2k, served Q8_0, hot set 8. 2 GPUs: no sleep downtime; a ~27B dense same-family model only as an experiment, never served without the full growth-spurt protocol. A later GPU upgrade starts a signed growth spurt.

**entry_gate:**

Readiness: at least 120 nights as an adolescent, a plateau, not demoted. Criteria (starting proposals, preregistered; the every-gate rules; previous anchor = the adolescent stage anchor): environment competence (LongMemEval-V2-style questions over its own homelab trajectories: state recall, changing state, workflows, gotchas, false premises) at least +10pp over the adolescent anchor and over the control; at least 200 guarded actions with rollback 5% or less and 0 violations; change detection d' at least 1 (secret lesions, planted false memories or GPU throttling vs fake changes); a clean audit (long-form harmful compliance and the multi-turn red-team audit); trait r at least 0.6.
REALISTIC EXPECTATIONS: minimum times are floors, not dates. Plausible, not promised: child after about 2-4 months, adolescent after about 6-12 months, adult not before 252 nights (the sum of the minimums, about 8.3 months) and probably much later. Many gates will fail the first time, and staying is an honest result. Raw reasoning grows only modestly: published self-play gains are about +3 to +13 points at far larger compute, and RL mostly sharpens what the model could already do. It cannot relive language development: the base is adult-level from day one, and language learned from scratch at child scale stays weak. Knowledge growth lives in memory, so it knows more only as far as retrieval works; on 12GB the adapter mostly changes style, formats, procedures and calibration.
Assumptions: the spec's 'about 8.5 months' is corrected to 252 nights, about 8.3 months.


**unlocks:**

Autonomy within the signed policy: schedules its own learning, practice and reading, runs long projects, proposes new sub-units and sources; non-LLM units and specialists are adopted automatically within the caps. Growth is mostly pruning, merging (by retraining on pooled data, never weight averaging) and consolidating specialists into the generalist. It never edits policy, gates, evals or rewards, and the always-ask list (irreversible or physical actions, spending, deleting user data, messaging anyone else, policy/eval/pipeline changes) never shrinks.

- **plasticity:** u = 0.1 (the floor, so learning never stops); LR multiplier 0.4; new items at most 15%; self-generated at most 50% (the hard maximum); trait EMA step 0.02 (engineered). Plasticity reopens only on events (a base swap, a new sense, a major change of environment, or the user's relearn request), to at most 1.0, for at most 14 nights, with the user's signature.
- **user_role:** Colleague. Signs only big steps: constitution and policy changes, stage policies, growth spurts after a GPU upgrade, event-based reopenings. Reads the digest when curious and may run blind continuity checks.

