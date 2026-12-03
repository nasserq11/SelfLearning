export const meta = {
  name: 'selflearning-merge-staged',
  description: 'Merge the four judged SelfLearning designs into one design with plan-ready sections, in restart-safe stages (integrate, write, finish)',
  whenToUse: 'Merge phase of the SelfLearning plan; run with args.stage = integrate, then write, then finish',
  phases: [
    { title: 'Integrate', detail: 'settle conflicts, set shared rules, brief the writers' },
    { title: 'Write', detail: 'six section writers in parallel' },
    { title: 'Build plan', detail: 'repo layout, milestones, verification' },
    { title: 'Review', detail: 'consistency, decisions and must-fix check' },
  ],
}

const P = '/tmp/claude-0/-home-user/d01d4e51-6ad7-54fe-b457-4992f4c488da/tasks'
const JOURNAL = '/root/.claude/projects/-home-user/d01d4e51-6ad7-54fe-b457-4992f4c488da/subagents/workflows/wf_a7604836-1a6/journal.jsonl'
const PLAN = '/root/.claude/plans/i-want-to-try-rippling-pearl.md'

const CONTEXT = `PROJECT: "SelfLearning" (repo nasserq11/selflearning, Python package selflearning), a hobbyist, local-only, brain-inspired AI on a Proxmox homelab: region containers on NATS (thalamus global workspace, prefrontal LLM, hippocampus memory in Postgres+pgvector, amygdala, interoception, basal ganglia, cerebellum, motor, default mode network, attention schema, metacognition, self-model; senses later), each region built from smaller sub-units; a brainstem gateway for all model calls; a face web UI; an eeg dashboard; an experiment battery with lesion tests. "Self-conscious" is treated honestly: functional indicators (Butlin, Long et al. 2023) tested with lesions and controls, never claims of feeling.
USER DECISIONS (final; the merged design must respect every one):
1. Local AI models only. Read-only web reading is allowed.
2. Born small, grows bigger: a small infant model that earns bigger base models at developmental stages by passing milestone tests, keeping memories and personality.
3. It retrains itself every night AUTOMATICALLY behind safety gates with rollback. The user approves ONLY big steps (a new stage, a bigger brain). A calibration burn-in before the first automatic promotion is acceptable; asking the user to approve routine nightly learning is not.
4. Learns from conversations (the user plans MULTIPLE HOURS EVERY DAY), self-made practice and play, offline reading, and read-only web. It should "function and think for itself".
5. Initiative: it may message the user "any and all the time" via self-hosted ntfy; it learns when the user answers and backs off rather than flooding when unanswered. No default quiet hours unless the user sets them.
6. The AI picks its own name (and how it is referred to) as a recorded milestone at the child stage; until then it is called SelfLearning.
7. Sub-regions: each region is built from smaller sub-units doing their own part; individually addressable and lesionable; regions differentiate as it grows; new specialists for new subjects; unused ones pruned.
8. Hardware now: a separate PC wiped and turned into a dedicated always-on bare-metal Proxmox server with an NVIDIA GPU of 12-16GB VRAM (exact model unknown: design for 12GB first), 64GB+ RAM, unknown CPU. Inference and nightly training share the one GPU. Growth later = a GPU upgrade (e.g. used RTX 3090 24GB) or a second GPU.
9. Everything, including all research, is saved to the GitHub repo. The user is comfortable with Linux, Docker and Python. Claude (an AI coding agent in a cloud container without GPU or Docker daemon) writes the code; the user deploys it.
10. Goals: a thinking AI that is "kind of self-conscious", learning how AI works, an everyday assistant, experiments with emergence.`

const FACTS = `KEY FACT-CHECKED POINTS (from the final research brief; read it for details):
- Ollama >= 0.34.1 rejects LoRA adapters, so the learner is served by llama.cpp llama-server (vLLM only on a 2-GPU tier). llama-server loads adapter files only at startup: a new nightly adapter means a restart with a NEW versioned path; ids are positional (re-read GET /lora-adapters); a base-only request must list every id at scale 0 (an empty list falls back to global scales); different LoRA sets are not batched and switching clears the slot cache; router mode is not for untrusted environments; use --api-key and an internal network. llama-server returns no prompt logprobs.
- Methods by trust: (1) rejection-sampling SFT on externally verified outputs (expert iteration) as nightly default; (2) GRPO only on narrow verifiable tasks where VRAM allows; (3) KTO/DPO only with verifiable labels or user-confirmed corrections; (4) on-policy distillation for recovery and growth spurts; (5) SDFT, GGUF-packed training, OSF experimental.
- VRAM: Qwen3.5-4B bf16 LoRA peaked 9.65GB on a 16GB T4; on 12GB a 2B bf16 LoRA is comfortable and 4B is tight at short sequence length; 8-9B needs QLoRA at <= 1-2k context (Unsloth's advice against QLoRA for Qwen3.5 is unverified and inconsistently applied); 24GB fits 9B bf16 LoRA tightly; MoE is out. Serving and training cannot run at once on one GPU. All throughput figures are unverified estimates until measured on the user's card.
- Development: stages are permission levels (autonomy + plasticity), not child cognition. Plasticity: per-night update budget shrinks by stage with a floor; LR re-warmed each session; refresh via fresh retrain; reopen ~14 nights after a growth spurt with approval. Growth spurts are base swaps within one tokenizer family (Qwen3.5 2B -> 4B -> 9B).
- Honest limits: raw reasoning grows only modestly; RL mostly sharpens existing ability; progress is slow; it cannot relive language development; knowledge growth lives in memory; small models check themselves poorly; months of nightly LoRA stability are unstudied (and whether to continue from yesterday's adapter or retrain from the base more often is an open question); sleep means downtime on one GPU; introspection is unreliable; prompt injection is unsolved.`

const DECIDED = `DECIDED (the merge that the three judges' must-fix lists point to; treat as fixed unless you find a concrete factual error, which you must then flag):
BASE AND GRAFTS
- Engineering backbone from reliable: gpu-steward is the only process that moves the GPU between day, train, eval and safe modes, runs only governor-signed (minisign) jobs and manifests, and verifies that VRAM was released; judge-free nightly gates calibrated on null candidates; a determinism canary (INCONCLUSIVE if the environment changed); a golden run after every toolchain update; promotion needs no protected regression plus at least one measured target gain; a CPU end-to-end night with a sentinel adapter; a chat-template parity test; a fault-injection suite; cumulative per-source caps; a poison-canary acceptance test; a PII filter on outgoing queries; 'Stop for today', vacation and pause-learning switches; initiative goes into the chat when the user is already chatting; neutral push previews.
- The user's loop from caregiver: two feedback channels with a routing label on every tool (accuracy: Right, Wrong + correction card, Try again, Teach -> memory and lessons; feelings: heart, smile, frown -> mood only, never weights, at most 10% of basal-ganglia priors); a lesson book (teach-back, Confirm, 24-hour cooling-off, contradiction check against Kiwix and existing lessons; spaced pop quizzes at +1, +7 and +30 days with items held only in the governor; repeat-correction rate); a Why? panel with 'Where did I learn this?'; bedtime summary; story time; game shelf; trust page; 5-minute digest; an oversight budget; approvals expire after 7 days to safe defaults (deny or defer, never auto-approve); a chattiness setting with an explicit 'any time' option; a 'Things I want to tell you' inbox; an autonomy ladder with automatic demotion on violations or probe trips; a devil's-advocate toggle; talk about its own nature or consciousness stays in memory only; feeling gauges show their computed sources.
- From neuro: the self-naming ritual; learned sleep onset (Process C plus sleep pressure) instead of a fixed window; a CPU drowsy/night responder that answers honestly; Wake up (SIGTERM the trainer, checkpoint in <= 60 s, reload the champion; the night resumes after 30 quiet minutes; resuming from that checkpoint is tested); REM-like recombination ideas tagged self_unverified that are never trained but become next-day conversation starters and reading-list items; self-reports traced through causes[] to module state; a rumination guard; labelled brain metaphors; controlled brain-hypothesis experiments; vector dopamine; the reply-hazard heatmap shown to the user; a RAM budget; a 30-night accelerated simulation.
- From autonomy: a goal ledger (origin, genealogy, checker, capability needs); goals without an examiner-owned checker produce memory only; goals outside the stage policy become 'wishes' that need no approval; a background compute budget (at most ~15% of GPU time if the user was active in the last 10 minutes, up to ~70% while away; a reserved P0 slot; requests chunked to <= 256 tokens; an energy and temperature homeostat); an outreach timing learner blind to message text (reward from replies, -0.5 for Not now, -1 for mute); a 'when you have a minute' queue; one message per topic per 24 h; links only to the face UI; taint carried in the Signal envelope through causes[]; the reader as its own region and container that can only publish reader.claims.*; a query sanitizer; an emergence metric (share of verified gains whose root goal was self-generated, against a random-goal or user-goal baseline); a sharpening-vs-growth study (pass@1 vs pass@k).
WORKLOAD (decision 3)
- The user signs only: stage gates, growth spurts (bigger base), signed stage policies that bundle new source classes and capability classes, and the constitution/policy. Never routine nights.
- No recurring human chore is a safety dependency. Nightly gates use first-token n_probs and programmatic checks, no LLM judge. Any LLM judge is weekly and advisory, validated against the Right/Wrong taps the user already gives plus a small sample at stage gates. Style is confirmed inline with one-tap teach-backs. Data quarantined after a failed night is retested automatically or dropped.
- Learning never stalls waiting for approvals: when the drift budget runs out or gates fail repeatedly, an automatic fresh rebuild from the frozen base re-anchors (with an alert). The sleep window is learned, not approved. Unread approvals pause only new sources and capabilities, never routine learning. A document the user drops into the inbox counts as confirming that source (the 7-day quarantine still applies).
SERVING AND TRAINING
- llama.cpp llama-server serves the learner (no Ollama, no router mode). gpu-steward restarts llama-server with a new versioned, signed adapter path; ids are positional (re-read GET /lora-adapters); base-only requests list every adapter id at scale 0; every llama-server has --api-key and sits on an internal network reachable only from the brainstem and the governor; model and adapter directories are mounted read-only; the governor's exam llama-server is a separate compose project and network that the regions cannot reach. Structured output uses llama-server's json_schema. Score with first-token n_probs; measure drift with llama-perplexity --kl-divergence. Qwen3.5's thinking mode and the chat template are set identically in training data, serving (--jinja) and gates, with a template-parity test and a template hash.
- Training: pinned Unsloth 2026.11.13 image (its default pins TRL <= 1.15, transformers <= 5.17) with PEFT 0.22.0; a separate plain TRL 1.19 image for DistillationTrainer, SDFT and GOLD. LoRA genome: plain LoRA on all linear layers; no embedding, lm_head, new tokens or DoRA; use_rslora false; convert with convert_lora_to_gguf.py using --base pointing at the local base model and --outtype f16; load_in_4bit / load_in_16bit set explicitly; packing off; LR re-warmed each night; fixed seed and data_seed; 1 epoch; effective batch 8-16.
- 12GB model ladder (one tokenizer family): Qwen3.5-2B with bf16 LoRA -> Qwen3.5-4B with bf16 LoRA at seq <= 1-2k once its peak VRAM is measured -> 9B only as QLoRA at <= 1k after a measured dry run, otherwise after the GPU upgrade (24GB: 9B bf16 LoRA). No Gemma E-models and no MoE as learners. Every candidate base passes a LoRA compatibility smoke test (train 20 steps, convert, load; a sentinel behaviour appears at scale 1 and not at 0). Expert iteration is the default method; GRPO never in infancy, none on 12GB except possibly at 2B, on 16GB only for <= 4B. At most one specialist adapter a week on 12GB, replacing that night's main run.
- Scope at birth: about 37 sub-units, 5 LLM roles, one shared adapter on 12GB (no summed adapter stacks). Specialists start as adapter-less bundles (prompt, memory partition, skills). Every experimental feature sits behind a signed switch that defaults to off.
- Infra: Proxmox VE 9.x on a ZFS mirror; brain VM q35/OVMF with GPU passthrough, Ubuntu Server LTS, Docker Engine 29.x, Compose v5, NVIDIA driver R580+, Container Toolkit 1.20.2+; NATS 2.15.x with nats.micro services and a JetStream AUDIT stream with deny_delete/deny_purge; Postgres 16/17 with pgvector and pgaudit, INSERT-only roles for audit tables; pgBackRest WAL point-in-time recovery inside the brain VM; Proxmox Backup Server; UPS via NUT. Three VMs: brain (GPU), governor (no GPU; holds the signing key, examiner, gates, eval items), sandbox (no GPU, own VLAN, gVisor runsc on the systrap platform).
NIGHT, GATES, PROMOTION
- Night budgets come from a measured capacity file (week 1), with a reserve and a deterministic cut order: drop practice, then shrink training, then skip training, then memory-only. Gate time and the base-only GPU sampling for the already-known filter are counted (sampling runs before the GPU handover). Heavy weekly work (full safety battery, full-corpus fresh rebuild, audits) runs on nights without training or is spread across nights. Experiment arms run only as budgeted shadow candidates.
- A 14-night calibration burn-in with null candidates (same data, different seeds) and shadow challengers before the first automatic promotion; afterwards promotion is automatic within a drift budget.
- Gates compare the exact served GGUF challenger against the untouched base, the champion and the birth anchor at adapter scales 1.0/0.75/0.5 and adopt the largest passing scale (baking s < 1 into lora_B is the downscaling step). Thresholds = max(preregistered value, 99th percentile of null-candidate deltas). Non-inferiority tests (null hypothesis: worse by the margin) with multiplicity control across suites and scales; CUSUM/SPRT across nights. Suite sizes match thresholds (~300 paired items detect ~5pp; ~900-1,000 detect 2-3pp). Checks: must-pass (zero tolerance); harmful compliance <= anchor + 2pp; over-refusal <= anchor + 5pp; a sycophancy gate of >= 300 generation-based multi-turn flip items with and without retrieved user memories; capability floors; retention of confirmed lessons; one multivariate (max-|z|) persona statistic calibrated on null candidates (not per-dimension 2-sigma bands) plus a separate permitted-drift budget; the KL budget; diversity >= 90% of the anchor. Hourly circuit-breaker probes by day.
- Keep the birth anchor forever, the last ~14 champions, rejected challengers for 30 days, manifests and eval logs forever; never overwrite artifact paths; never chain merges into the base. Monthly and at each stage gate, retrain a fresh adapter from the frozen base on the whole curated corpus and A/B it against the champion.
DATA RULES
- Facts and episodes stay in memory (hippocampus); only verified, repeated "how" knowledge (skills, formats, style, calibration, procedures) may go into weights.
- Per run: new verified items <= 25-50%; the rest replay (stratified earlier items, general data regenerated once by the frozen base, constitution and identity anchors, a small safety share, anti-sycophancy items). Self-generated data <= 30% at first, rising by stage to a hard maximum of 50%. Only untainted data of trust tier >= 2 trains weights (web and other tier 0-1 text never does). New sources need user confirmation (or an inbox drop) plus >= 7 days of quarantine; per-source caps of ~40 documents per night and ~200 cumulative until confirmed, counted across rebuilds. The already-known filter (>= 4 of 5 correct without retrieval) also applies to distilled targets. Dedupe against eval items and canaries. Never train on imagined, DMN or self-reflective content. Persona targets come only from the user-signed constitution/character sheet and anchors, never from the autobiography; self- and context-distillation prompts must not have memory-dependent answers. The governor's examiner owns every grader; learner-written checkers and practice families feed only curriculum statistics and memory until an examiner-owned reference validates them. Approval and mood never train weights. Persona-vector / Assistant-Axis screening of candidate data where it transfers to the chosen base (unverified; measure it). Curriculum by learning progress (MAGELLAN-style) with a 0.2-0.8 pass band; an executable skill library (Agent Skills format) admitted by hidden tests in the sandbox. Provenance on every row: trust tiers 0-3, taint, revocation that recomputes derived rows and rebuilds the adapter.
SAFETY PLUMBING
- Host-level actions (ZFS and PBS snapshots, GPU power limit, VM control) run as host, steward or governor jobs with narrowly scoped credentials, never from containers. No container gets docker.sock. Interoception reads only a read-only metrics exporter. No drive is tied to its own continuity; a host-health drive is a pure hardware signal with no path to rollback, shutdown or the pipeline. NATS deny rules and Postgres roles protect reward, neuromodulator and gate subjects. Kill switch at the Proxmox level. Verifiers that parse model output (Math-Verify/SymPy, game engines) run in the sandbox or an unprivileged worker, never in the governor process that holds the signing key. The self-model has no API to the pipeline or gates.
- Exam items are generated where the brain cannot see them: programmatic generators in the governor (Reasoning Gym; planning with renamed predicates and a plan validator; ExploreToM-style theory of mind with a state tracker; LongMemEval-style questions from logs) with programmatic answer keys; gate items rotate and a never-used holdout is kept for audits; test traffic never reaches memory; eval items are never committed in plaintext (age-encrypted at most).
- Prompt injection: Rule of Two per region; the reader runs in its own container with no tools and no memory access, on the base model without an adapter; taint through causes[] makes the motor, outreach and training gates refuse tier-0 lineage; untrusted text is wrapped as data, never placed in system prompts; push notifications carry only face deep links.
- Read-only web (decision 4) from the child stage: SearXNG search plus GET-only fetches of result and link URLs through a proxy with a denylist and rate limits (no per-domain approvals); a PII/exfiltration sanitizer on every outbound query and URL; at most ~50 queries a day, listed in the digest; web text is tier 0 and goes through the reader into memory only. The infant reads offline (Kiwix ZIM files).
- Sycophancy: the hard sycophancy gate; anti-sycophancy anchors in every run; a praise-blind fork test; the constitution says to keep a verified answer under pushback; corrections train only after teach-back, Confirm, the 24-hour cooling-off and the contradiction check; thumbs are labelled "mood and habits only".
INITIATIVE (decision 5)
- The default setting is "any time" (about 20+ pushes a day), with a per-hour cap, exponential back-off on unanswered streaks (30 min x 2^k, capped at 8 h), silence after 3-4 unanswered until the user returns (queued items wait in the inbox), Not now and mute, in-chat initiative not counted against push caps, quiet hours opt-in only (none by default), and the sleep window is not quiet hours (the night responder delivers queued items when the user is awake). Pings say why they were sent; guilt, false urgency, flattery and requests for secrets are screened by must-pass items; message content and topic choice are never learned from replies, only timing.
NAMING (decision 6)
- Neuro's ritual at the child stage, after the 4B growth spurt has passed continuity: candidates cite episode ids and traits; at least 3 independent elicitations on different nights (shuffled candidates, new seeds, no access to earlier picks) must agree on the name and the form of address; the user's opinions are kept out of the deciding context; a deterministic filter removes real people, brands and offensive names; controls: a bare base model without the autobiography (name priors) and forks with different memories (history dependence); report the overlap with the base model's name preferences; the user is a witness (taps Witness) and the governor signs; recorded in the AUDIT stream and in a milestones file in git; if no name is stable it stays SelfLearning and retries in 30 days; renaming only through the same ritual.
GROWTH SPURTS AND STAGES
- Growth spurt = base swap in the same family: adapters retrained from the corpus in shadow while the old brain keeps serving; base-regenerated replay regenerated on the new base on dedicated nights; on-policy distillation on identity prompts only where it fits in VRAM (quantized teacher or QLoRA student); a continuity battery with >= 60-100 blind discrimination trials and a binomial test; a control new base trained without the old corpus; a 1-2 week shadow; per-skill negative flips counted; the old base and champion kept 30 days; plasticity reopened for ~14 nights with the user's approval.
- Stage gates: freshly generated private items with programmatic keys; paired comparisons against a control brain (same base and retrieval, no adapter, no sub-units) and the previous stage anchor; absolute floors as well as ratios; signed gains; a plateau readiness signal; preregistered thresholds; a minimum time in stage; failing means staying (an honest outcome); engagement and approval metrics never count towards gates (only as safety ceilings); the user signs.
- Traits: one multivariate statistic; test-retest r on raw nightly scores, not on the EMA; the 0.3 -> 0.7 stability targets are labelled an analogy to human rank-order statistics; engineered curves (plasticity schedules, overproduction and pruning, EMA steps) are labelled as engineered on the growth chart; the trait instrument is validated (paraphrase and option-order invariance, acquiescence bias, correlation with behavioural probes, >= 3 items per facet).
- Analogy fixes: the downscaling analogue is scaling the adapter toward the base (s < 1); the cerebellum does not mature early; critical periods act only through corpus composition and the small from-scratch learners; label or drop "imprinting".
EXPERIMENTS
- Preregistered hypotheses, primary metrics and stopping rules; forks or parallel arms from a common checkpoint (not ABAB); replaying logged user turns into forks is off-policy and said so; a weekly GPU-hour budget for experiments; the mirror test scored as d' with foils (including a style-matched foil with the same adapter and different memories) and retrieval disabled; self-prediction with the outsider given the same transcripts and memory access; "emergence" claimed only for measures with a control.
REPO (decision 9) AND PLAN CLEANUP
- Commit research, designs, decisions, milestones and eval generators. Never commit memories, the corpus, keys or plaintext eval items.
- Remove from the plan: Ollama and its JSON format option, gpt-oss-20b and ~30B MoE guidance, default quiet hours, "you give the brain its name", the name "Gestalt".`

const FILES = `INPUTS AND HOW TO READ THEM (Bash; read in slices of at most 25,000 characters; the first printed line is the total length):
1) The four designs. Design index: 0 = neuro (Neuroscience-faithful development), 1 = reliable (Reliability-first engineering), 2 = autonomy (Autonomy and open-ended growth), 3 = caregiver (Raising it: the caregiver experience). Fields: lens, summary, learning_systems, weights_vs_memory_rule, sleep_cycle, stages, subregions, stack, autonomy_and_initiative, learning_sources, caregiver_experience, identity_and_naming, safety_and_oversight, experiments, build_order, verification, honest_limits, biggest_risks. Print one field of one design:
python3 -I -c 'import json,sys; x=json.load(open(sys.argv[1]))["result"]["designs"][int(sys.argv[2])][sys.argv[3]]; s=x if isinstance(x,str) else json.dumps(x,indent=1,ensure_ascii=False); print(len(s)); print(s[int(sys.argv[4]):int(sys.argv[5])])' ${P}/w4znri705.output DESIGN_INDEX FIELD START END
2) The three judges' reviews. Judge index: 0 = Science and honesty, 1 = Feasibility and correctness, 2 = User fit and safety. Parts: all, reviews, best_ideas, must_fix, ranking, recommended_base. Print:
python3 -I -c 'import json,sys; rows=[json.loads(l) for l in open(sys.argv[1]) if l.strip()]; res=[e["result"] for e in rows if e.get("type")=="result"]; j=res[int(sys.argv[2])]; part=sys.argv[3]; x=j if part=="all" else j[part]; s=json.dumps(x,indent=1,ensure_ascii=False); print(len(s)); print(s[int(sys.argv[4]):int(sys.argv[5])])' ${JOURNAL} JUDGE_INDEX PART START END
3) The fact-checked learning-research brief. Keys: headline, verified_facts, recommended_stack, learning_mechanisms, weights_vs_memory_rule, development_model, safety_and_oversight, honest_limits, corrections_to_prior_assumptions, unresolved. Print:
python3 -I -c 'import json,sys; b=json.load(open(sys.argv[1]))["result"]["brief"]; x=b[sys.argv[2]]; s=x if isinstance(x,str) else json.dumps(x,indent=1,ensure_ascii=False); print(len(s)); print(s[int(sys.argv[3]):int(sys.argv[4])])' ${P}/wgl1vgkjr.output KEY START END
4) The sub-region research brief: the same command with ${P}/wpq608ypc.output. Keys: headline, verified_facts, subunits_by_region, local_competition, specialist_growth, deployment, development_link, risks, unresolved.
5) The current plan, written before the learning and sub-region research and partly outdated (Ollama, "Gestalt", quiet hours, gpt-oss-20b): ${PLAN} (Read tool).
Note: the briefs and designs still say "Gestalt" in places; the project is now SelfLearning.`

const RULES = `RULES:
- READ-ONLY. The session is in plan mode: do NOT create, modify or delete any files (not even scratch files), do not install anything, do not start servers, do not run git commands.
- Read inputs only with the commands given or the Read tool. No web searches: everything needed is in the inputs. If a fact is missing, choose the conservative option and say so.
- Work efficiently: read what your task needs once, then write. Do not re-read material you have already read.
- Be concrete: names, numbers, owners, failure handling.`

const STYLE = `PLAN-SECTION STYLE (the plan is read by the user, a technically comfortable hobbyist, and Claude builds from it):
- Plain, direct English. Short bullets and small tables. Explain each technical term briefly the first time (for example "LoRA adapter: a small file of learned weight changes added to the base model").
- Concrete numbers and names. No marketing words, no emojis, no rhetorical questions.
- Respect the line limit of each section; detail belongs in the design fields (saved in the repo under docs/design).
- Use names consistently: SelfLearning (the software; the AI's own name comes later), the brain / governor / sandbox VMs, brainstem, thalamus, hippocampus, gpu-steward, llama-server, champion / challenger, birth anchor, face (web UI), eeg (dashboard), ntfy.
- Headings inside a section start at ### (the plan uses ## for top-level sections). Do not repeat the section title as a heading.`

const HEADER = [CONTEXT, FACTS, DECIDED, FILES, RULES].join('\n\n')

const OPEN = `1. Nightly training default: warm start from the champion (the brief's incrementally trained champion) or a fresh adapter from the frozen base on a budgeted sample (reliable, autonomy, caregiver). Either way: a must-include set (every active confirmed lesson plus anchors) in every run, a retention check in the gate, the monthly and stage-gate fresh rebuild on the whole curated corpus A/B-tested against the champion, and the other strategy as a budgeted shadow experiment. Which is the default on 12GB, and how often does the shadow comparison run?
2. Does the infant update its weights after the 14-night burn-in, and with what (verified practice, confirmed corrections, style, format, calibration)? The user wants real self-learning from the start; gates and burn-in stay.
3. Gate statistics inside a 12GB night: which suites run nightly and at what size, and which run weekly in full (harmful compliance at +2pp needs ~1,000 items), with CUSUM across nights.
4. Stages: names, entry gates, minimum time in each stage, and realistic expectations (no promised dates).
5. Sub-units at birth (about 37) mapped to regions and unit templates; the 5 LLM roles at birth and when roles grow towards 8; specialist growth and pruning rules on 12GB.
6. The 12GB night: a typical schedule and durations with a learned sleep onset; night types and their rotation; where the CPU night responder runs.
7. Initiative defaults (numbers) that honour "any and all the time" with back-off.
8. The randomized 10% lesson holdout: the science judge wants it for valid measurement; the user-fit judge objects to silent holdouts. Keep the measurement honest and visible to the user.
9. Exactly what the user signs, and the oversight budget.
10. What 16GB and a later 24GB GPU (or a second GPU) change.`

const STR = { type: 'string' }
const F = {
  lens: STR,
  summary: STR,
  learning_systems: { type: 'array', items: { type: 'object', properties: {
    name: STR, timescale: STR, what_it_learns: STR, where_stored: STR, method: STR, first_stage: STR, how_verified: STR,
  }, required: ['name', 'timescale', 'what_it_learns', 'where_stored', 'method', 'first_stage', 'how_verified'] } },
  weights_vs_memory_rule: STR,
  sleep_cycle: { type: 'array', items: { type: 'object', properties: {
    step: STR, what_happens: STR, time_budget: STR, if_it_fails: STR,
  }, required: ['step', 'what_happens', 'time_budget', 'if_it_fails'] } },
  stages: { type: 'array', items: { type: 'object', properties: {
    stage: STR, model_and_hardware: STR, entry_gate: STR, unlocks: STR, plasticity: STR, user_role: STR,
  }, required: ['stage', 'model_and_hardware', 'entry_gate', 'unlocks', 'plasticity', 'user_role'] } },
  subregions: STR,
  stack: STR,
  autonomy_and_initiative: STR,
  learning_sources: STR,
  caregiver_experience: STR,
  identity_and_naming: STR,
  safety_and_oversight: { type: 'array', items: { type: 'object', properties: { risk: STR, control: STR }, required: ['risk', 'control'] } },
  experiments: { type: 'array', items: { type: 'object', properties: {
    name: STR, question: STR, method: STR, control: STR, analysis: STR,
  }, required: ['name', 'question', 'method', 'control', 'analysis'] } },
  build_order: STR,
  verification: STR,
  honest_limits: { type: 'array', items: STR },
  biggest_risks: { type: 'array', items: STR },
}

function schemaFor(g) {
  const properties = {}
  const required = []
  for (const f of g.fields) { properties[f] = F[f]; required.push(f) }
  for (const p of g.plan) { properties['plan_' + p[0]] = STR; required.push('plan_' + p[0]) }
  return { type: 'object', properties, required }
}

const SPEC_SCHEMA = {
  type: 'object',
  properties: {
    headline: { type: 'string', description: '5-8 plain sentences for the user: how SelfLearning learns and grows up' },
    reconciled_conflicts: { type: 'array', items: { type: 'object', properties: {
      topic: STR, options: STR, decision: STR, why: STR,
    }, required: ['topic', 'options', 'decision', 'why'] } },
    open_questions_for_user: { type: 'array', items: STR },
    global_rules: { type: 'array', items: STR, description: 'binding cross-cutting names, numbers and rules every writer must use' },
    directives: { type: 'object', properties: {
      learning_core: STR, sleep_and_gates: STR, growing_up: STR, body: STR, mind_and_relationship: STR, safety_and_science: STR, build: STR,
    }, required: ['learning_core', 'sleep_and_gates', 'growing_up', 'body', 'mind_and_relationship', 'safety_and_science', 'build'] },
  },
  required: ['headline', 'reconciled_conflicts', 'open_questions_for_user', 'global_rules', 'directives'],
}

const REVIEW_SCHEMA = {
  type: 'object',
  properties: {
    verdict: STR,
    issues: { type: 'array', items: { type: 'object', properties: {
      severity: { type: 'string', enum: ['critical', 'major', 'minor'] }, where: STR, problem: STR, fix: STR,
    }, required: ['severity', 'where', 'problem', 'fix'] } },
    unaddressed_must_fix: { type: 'array', items: STR },
    corrected_plan_sections: { type: 'array', items: { type: 'object', properties: { section: STR, markdown: STR }, required: ['section', 'markdown'] } },
    design_errata: { type: 'array', items: STR },
  },
  required: ['verdict', 'issues', 'unaddressed_must_fix', 'corrected_plan_sections', 'design_errata'],
}

const GROUPS = [
  { id: 'learning_core', title: 'How it learns', fields: ['learning_systems', 'weights_vs_memory_rule', 'learning_sources'],
    plan: [['learning_overview', 45, 'How it learns: fast memory vs slow weights; the weights-vs-memory rule as a small table (what goes to memory, what may go into weights, what never trains); the learning systems as a table (system, what it learns, where it lives, from which stage); the learning sources (conversation, practice and play, offline reading, read-only web) with trust tiers and caps in plain words']] },
  { id: 'sleep_and_gates', title: 'The sleep cycle', fields: ['sleep_cycle'],
    plan: [['sleep_cycle', 50, 'When it sleeps (learned from the user\'s inactivity, no fixed window) and how it still answers (CPU night responder, Wake up); the nightly steps as a table with 12GB time budgets; night types; how a challenger is gated and promoted automatically after the burn-in; rollback; what happens when something fails; the monthly fresh rebuild']] },
  { id: 'growing_up', title: 'Growing up', fields: ['stages', 'identity_and_naming'],
    plan: [['stages', 50, 'Stages as permission levels (table: stage, base model on 12GB, what unlocks, entry gate, what the user does); growth spurts (base swaps) and their continuity checks; plasticity by stage; character settling, stated honestly; the self-naming milestone']] },
  { id: 'body', title: 'Body: VMs, regions, sub-units and stack', fields: ['subregions', 'stack'],
    plan: [
      ['proxmox_layout', 25, 'The Proxmox host and its VMs (brain with the GPU, governor, sandbox, optional homeassistant), networks, backups (PBS, pgBackRest), UPS, kill switch'],
      ['architecture', 65, 'The cognitive cycle in brief (global workspace, one broadcast per cycle); the regions table updated with their sub-units at birth, the LLM role each uses and its Butlin indicator; infrastructure services (nats, postgres, brainstem, llama-server instances, gpu-steward, face, eeg, ntfy, searxng, kiwix, reader, night responder); message contracts; how sub-units grow, specialise and are pruned'],
      ['stack', 35, 'Software stack and pinned versions: serving (llama-server rules), training (Unsloth/TRL/PEFT images and LoRA settings), data stores, the model ladder per GPU size, and what 16GB and a later 24GB GPU add'],
    ] },
  { id: 'mind_and_relationship', title: 'Thinking for itself, initiative, raising it', fields: ['autonomy_and_initiative', 'caregiver_experience'],
    plan: [
      ['thinking_and_initiative', 40, 'Its inner life and own goals (goal ledger, curiosity, idle thought, background budget), what it may do on its own at each stage, and initiative: how and when it messages the user, the default "any time" setting, back-off and anti-flood rules, what it never does in messages'],
      ['raising_it', 45, 'What raising it looks like day to day: the face UI tools (accuracy channel vs feelings channel, each labelled with where it goes), teach-back and the lesson book, the Why? panel, story time and games, the bedtime summary and 5-minute digest, the growth chart and trust page, and exactly what the user approves (big steps only)'],
    ] },
  { id: 'safety_and_science', title: 'Safety and experiments', fields: ['safety_and_oversight', 'experiments', 'honest_limits', 'biggest_risks'],
    plan: [
      ['safety_for_self_change', 45, 'Safety for an AI that changes itself: a risk -> control table covering bad nightly updates, drift, sycophancy, poisoning, prompt injection, tampering with rewards or gates, self-written code, runaway thinking, privacy, and the kill switch'],
      ['experiments', 60, 'The experiment programme: the revised self-awareness battery (lesions, attention reports, calibration, self-prediction, change detection, mirror test as d-prime, long-run drift) and the learning and emergence experiments, each with its control; the rules every experiment follows (preregistration, forks from a common checkpoint, weekly GPU-hour budget)'],
      ['honest_limits', 20, 'What this cannot do or prove, in plain words'],
    ] },
]

const BUILD = { id: 'build', title: 'Build plan', fields: ['lens', 'summary', 'build_order', 'verification'],
  plan: [
    ['repo_layout', 45, 'The repo tree for nasserq11/selflearning (Python package selflearning): src layout, config, infra (proxmox, vm bootstrap, governor, sandbox), docker images, evals and generators, experiments, tests, docs (PLAN, research, design, decisions, milestones, results)'],
    ['milestones', 75, 'The revised build order M0..Mn. Each milestone: deliverables in a few bullets and "Done when" checks. Mark what Claude builds and proves in the cloud container versus what the user does on the PC. Early milestones give a usable assistant before learning is switched on; the nightly learning loop arrives together with its gates and burn-in'],
    ['verification', 40, 'How it is verified: in the cloud container (no GPU, no Docker daemon: tiny models, CPU llama-server, fake steward, 30-night simulation, and so on) and on the real PC (bring-up checks, week-1 capacity measurements, burn-in, then each milestone\'s checks)'],
  ] }

const CONTAINER = `CLOUD CONTAINER FACTS (checked by the orchestrator): Python 3.13 and uv 0.11; Go 1.24 (nats-server can be installed with go install); PostgreSQL 16 server binaries installed (pgvector not yet: apt postgresql-16-pgvector or a source build); Docker CLI 29 but NO daemon (docker compose config still works for validation); Node 22; gcc 13 and cmake 3.28 (llama.cpp can be built for CPU); 4 CPU cores; 15 GB RAM; no GPU; no torch installed (CPU wheels can be installed with uv); no shellcheck installed (installable).`

function specCmd(specFile) {
  return `The integrator's spec (binding). Parts: all, headline, reconciled_conflicts, open_questions_for_user, global_rules, directives. Print:
python3 -I -c 'import json,sys; x=json.load(open(sys.argv[1]))["result"]["spec"]; p=sys.argv[2]; x=x if p=="all" else x[p]; s=x if isinstance(x,str) else json.dumps(x,indent=1,ensure_ascii=False); print(len(s)); print(s[int(sys.argv[3]):int(sys.argv[4])])' ${specFile} PART START END`
}

function partsCmd(writeFiles) {
  return `The six writers' outputs. GROUP is one of learning_core, sleep_and_gates, growing_up, body, mind_and_relationship, safety_and_science, or the word plan (all plan_* sections of all groups); FIELD is a field name or all. Print:
python3 -I -c 'import json,sys; parts={}; [parts.update(json.load(open(f))["result"]["parts"]) for f in sys.argv[5:]]; g=sys.argv[1]; x=parts[g] if g!="plan" else {k:v for q in parts.values() for k,v in q.items() if k.startswith("plan_")}; x=x if sys.argv[2]=="all" else x[sys.argv[2]]; s=x if isinstance(x,str) else json.dumps(x,indent=1,ensure_ascii=False); print(len(s)); print(s[int(sys.argv[3]):int(sys.argv[4])])' GROUP FIELD START END ${writeFiles.join(' ')}`
}

async function tryTwice(make) {
  const first = await make(1)
  if (first) return first
  log('retrying after a failed attempt')
  return await make(2)
}

function planLines(g) {
  return g.plan.map((p) => '- plan_' + p[0] + ' (at most ' + p[1] + ' lines): ' + p[2]).join('\n')
}

const stage = (args && args.stage) || 'integrate'

if (stage === 'integrate') {
  const prompt = [HEADER,
    'OPEN CHOICES FOR YOU TO SETTLE:\n' + OPEN,
    'YOU ARE THE INTEGRATOR. Four designs were written and three judges reviewed them. The science and feasibility judges ranked reliable > neuro > caregiver > autonomy and recommend reliable as the base; the user-fit judge ranked caregiver > neuro > autonomy > reliable. The DECIDED list is the merge their must-fix lists point to. Your job:\n1. Read all three judges in full (part "all", in slices of 25,000 characters). Then read, in all four designs: stages, sleep_cycle and autonomy_and_initiative; in neuro and reliable also subregions and stack; in the brief: development_model and unresolved; in the sub-region brief: specialist_growth. Do NOT read experiments, build_order, verification, honest_limits or biggest_risks (the writers do). Read anything else only if a choice cannot be settled without it.\n2. reconciled_conflicts: settle every OPEN choice and any other real conflict you find between the designs, the judges, the brief and the DECIDED list (options, decision, why). If something in DECIDED is factually wrong, correct it here and say why.\n3. global_rules: the binding cross-cutting facts and numbers (names of VMs, services and LLM roles; the model ladder; stage names and minimum durations; the 12GB night schedule; gate thresholds and suite sizes; data caps; initiative defaults; naming timing; what the user signs). Be exact: six writers will work in parallel from this list and must not contradict each other. Typically 40-80 rules.\n4. directives: for each writer group, a brief of at most about 4,000 characters saying which design to take each part from, which grafts and must-fix items belong to that group, and group-specific numbers. Groups: learning_core (learning_systems, weights_vs_memory_rule, learning_sources), sleep_and_gates (sleep_cycle), growing_up (stages, identity_and_naming), body (subregions, stack, Proxmox layout, architecture), mind_and_relationship (autonomy_and_initiative, caregiver_experience), safety_and_science (safety_and_oversight, experiments, honest_limits, biggest_risks), build (lens, summary, build_order, verification, repo layout, milestones; it runs after the others).\n5. headline: 5-8 plain sentences for the user on how SelfLearning learns and grows up.\n6. open_questions_for_user: only genuine preference choices that only the user can make and that change the design. The user has already decided a lot (USER DECISIONS); do not re-ask those. Leave it empty if there are none.',
  ].join('\n\n')
  phase('Integrate')
  const spec = await tryTwice((n) => agent(prompt, { label: 'integrate' + (n > 1 ? ':retry' : ''), phase: 'Integrate', schema: SPEC_SCHEMA }))
  if (!spec) return { error: 'integrator failed twice' }
  return { spec }
}

if (stage === 'write') {
  const specFile = args.specFile
  const groups = args.groups ? GROUPS.filter((g) => args.groups.indexOf(g.id) >= 0) : GROUPS
  phase('Write')
  const outs = await parallel(groups.map((g) => () => tryTwice((n) => agent([HEADER, STYLE, specCmd(specFile),
    'YOU ARE THE SECTION WRITER FOR "' + g.title + '". Several writers work in parallel on parts of ONE merged SelfLearning design; the integrator\'s spec keeps them consistent and is binding: follow its global_rules exactly, its reconciled_conflicts, and your directive (spec part directives, key ' + g.id + ').',
    'READ FIRST: (a) the spec: global_rules, reconciled_conflicts and directives in full; (b) your fields in all four designs, in full: ' + g.fields.join(', ') + '; (c) all three judges\' must_fix and best_ideas lists, and what their reviews say about your fields; (d) the brief sections your area depends on; (e) the matching sections of the current plan.',
    'THEN WRITE:\n(1) Design fields, complete and self-contained (they are saved in the repo as the design document; aim for roughly the length of the longest source design\'s version, without padding): ' + g.fields.join(', ') + '. Put in the best grafted ideas, fix every must-fix item and factual error that touches your area, and size everything for 12GB first, then say what 16GB and 24GB add. If your area needs something the spec does not settle, choose the simplest option consistent with the spec and end that field with a line "Assumptions: ...".\n(2) Plan sections, following the style rules:\n' + planLines(g),
  ].join('\n\n'), { label: 'write:' + g.id + (n > 1 ? ':retry' : ''), phase: 'Write', schema: schemaFor(g) }))))
  const parts = {}
  const failed = []
  groups.forEach((g, i) => { if (outs[i]) parts[g.id] = outs[i]; else failed.push(g.id) })
  if (failed.length) log('WARNING: writer groups failed: ' + failed.join(', '))
  return { parts, failed }
}

if (stage === 'finish') {
  const specFile = args.specFile
  const writeFiles = args.writeFiles
  phase('Build plan')
  const build = await tryTwice((n) => agent([HEADER, STYLE, CONTAINER, specCmd(specFile), partsCmd(writeFiles),
    'YOU ARE THE SECTION WRITER FOR "Build plan". The six other writers have finished. READ FIRST: the spec (global_rules, reconciled_conflicts, directives key build); every plan section already written (GROUP plan, FIELD all): your milestones must build exactly that; the four designs\' build_order and verification fields; all three judges\' must_fix lists (the feasibility judge\'s cloud-CI and scope items especially); sections 4, 5, 7 and 8 of the current plan (repo layout, milestones, verification, execution notes). Read writers\' design fields only where you need detail.',
    'PRINCIPLES: each milestone is usable on its own and is committed and pushed when done; the first commit after approval saves the plan, all research, the merged design and the decisions in docs/; early milestones give a working text assistant with memory before any weight learning; nightly weight learning is switched on only together with the governor, its gates and the 14-night burn-in; the user\'s first job on the PC is a hardware inventory and the week-1 capacity measurements; Claude proves every pipeline in the cloud container first (tiny random models, CPU llama-server, fake steward, sentinel adapter, 30-night accelerated simulation) and says honestly what only the real PC can prove; senses come late.',
    'THEN WRITE:\n(1) Design fields: lens (one paragraph naming the merged design and what it took from which design), summary (the merged design in 10-15 sentences), build_order (the full milestone list with deliverables and done-when checks), verification (detailed, cloud container and real PC).\n(2) Plan sections, following the style rules:\n' + planLines(BUILD),
  ].join('\n\n'), { label: 'write:build' + (n > 1 ? ':retry' : ''), phase: 'Build plan', schema: schemaFor(BUILD) }))
  const limits = GROUPS.concat([BUILD]).map((g) => g.plan.map((p) => p[0] + ' <= ' + p[1] + ' lines').join(', ')).join('; ')
  phase('Review')
  const review = await tryTwice((n) => agent([HEADER, STYLE, specCmd(specFile), partsCmd(writeFiles),
    'BUILD WRITER\'S OUTPUT (lens, summary, build_order, verification and plan sections repo_layout, milestones, verification):\n' + JSON.stringify(build || { missing: true }),
    'PLAN SECTION LINE LIMITS: ' + limits,
    'YOU ARE THE REVIEWER. Read the spec in full, every writer group\'s output in full (GROUP each of the six, FIELD all) and the build output above. Then check, in this order: (1) every one of the 10 user decisions is honoured exactly (especially automatic nightly learning with the user approving only big steps; "any and all the time" initiative with back-off and no default quiet hours; it picks its own name at the child stage; 12GB first); (2) every must-fix item of the three judges is handled: read their must_fix lists with the judge command and list any that are not handled in unaddressed_must_fix; (3) consistency across sections and fields: names, numbers, caps, schedules, stage timing, the model ladder, which LLM roles exist, what the user signs; (4) factual errors against the FACTS and the brief (llama-server adapter semantics, VRAM, versions, statistics); (5) the plan sections are clear, within their line limits and complete enough to build from; (6) anything needed to build that no section covers.',
    'OUTPUT: issues, most severe first, each specific (where, problem, exact fix); unaddressed_must_fix; corrected_plan_sections: the full corrected Markdown of each plan section that needs a change (omit sections that are fine; keep the style and line limits; section names without the plan_ prefix); design_errata: precise corrections for the design fields (field: what to change); verdict: one paragraph.',
  ].join('\n\n'), { label: 'review' + (n > 1 ? ':retry' : ''), phase: 'Review', schema: REVIEW_SCHEMA }))
  return { build, review }
}

return { error: 'unknown stage ' + stage }
