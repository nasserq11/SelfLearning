# Judge: Feasibility and correctness

## reviews

### 1. neuro

- **score:** 6.5

**strengths:**

- Handles router mode more precisely than the other router-mode designs. Each night gets a new versioned adapter path, then the presets INI, GET /models?reload=1 and a re-read of the positional ids from GET /lora-adapters. Every request carries its full lora mix, and POST /models/unload runs before training. Slots are pinned per adapter mix (-np 4, at most 3 concurrent mixes on 12GB), because mixes are not batched and switching mixes clears the slot cache.
- The training recipe matches the brief. It uses Unsloth 2026.11.13 with its TRL<=1.15 and transformers<=5.17 pins, PEFT 0.22, and sets load_in_16bit=True and load_in_4bit=False explicitly. LoRA covers all linear layers including the Gated-DeltaNet projections, with use_rslora=False and no modules_to_save or new tokens. Conversion uses --base and --outtype f16. Offline environment variables are set and checkpoints are saved every 10 min. DistillationTrainer, GOLD and SDFT live in a separate TRL 1.19 image.
- Every sleep step has a time budget per hardware tier and a named failure outcome. A CPU drowsy responder (Qwen3.5-0.8B) answers at night. A Wake-up button sends SIGTERM to the trainer (checkpoint in <=60 s) and reloads the champion (30-90 s). After 3 postponements the night becomes memory-only. Nights are sized from a measured night_budget.yaml.
- Sizing is realistic. The 12GB box stays on 4B, and the bigger brain waits for 24GB. GRPO starts only at 16GB. 9B QLoRA on 16GB is adopted only if the gate shows it beats 4B. There is an explicit 64GB RAM budget per VM and per service.
- Its data rules are the most conservative of the four. Self-generated data is capped at 0/10/20/25% by stage, sources at 40 documents per night. An already-known filter samples the base 4 times at T=0.7, and memories follow a ladder before they may reach the weights. Facts are never training targets.
- Strong cloud test plan. It builds llama.cpp for CPU at the pinned tag and creates a tiny random-init Llama with a locally trained SentencePiece tokenizer (no Hub access needed, no BPE pre-tokenizer hash problem). It trains a 20-step TRL LoRA, converts it, and tests router reload with a new path, id remapping, per-request mixes, scale interpolation and llama-perplexity KL. A 30-night accelerated simulation uses a fake clock and a fake trainer.


**weaknesses:**

- The heaviest operational load for one hobbyist: 39 sub-units at birth (about 58 as a child, about 65 with senses), a five-scalar neuromodulator bus, three summed adapter layers (cortex + skills + specialist), SVD partial adoption, GMM/BIC row splits and Process S/C sleep timing. Most of this can only be debugged by the user on the GPU box.
- The longest nights: about 5.9 h for the 12GB child and about 7 h for the 24GB adult. Sunday adds a rebuild and the full safety suites. There is no deterministic cut order beyond postponing or falling back to a memory-only night.
- The skills adapter is trained on base + cortex merged in RAM, but the cortex changes every night (warm start Monday to Saturday, rebuild on Sunday). The served cortex + skills sum therefore always pairs a skills adapter with a cortex it was not trained against, and nothing says to retrain skills when the cortex changes. The merged copy for Unsloth fast_inference GRPO must also be written to disk on each practice night, which is not budgeted.
- The Sunday rebuild from the base has the same ~2 h budget as other nights, so it cannot cover the whole corpus once the corpus grows. The brief asks for a fresh retrain on the full corpus monthly and at stage gates, A/B-tested against the incremental champion.
- The specialist caps do not fit: '1-2 new adapters a night' and 'a hot set of 8 on 12GB', when one cortex run already takes about 120 min of a 5.9 h night on 12GB.
- On-policy distillation at a growth spurt needs the old champion (teacher) and the new base (student) in VRAM at the same time. A 2B teacher with a 4B bf16 student on 12GB, or a 4B teacher with a 9B bf16 student on 24GB, likely exceeds the card unless the teacher is quantized or the student uses QLoRA. This is not budgeted.
- The gate budget is optimistic. Each night it runs the champion plus two candidates (about 1,000 log-prob items, 120 trait items, 150 must-pass, 300 sycophancy, KL) in 50 min on 12GB, with a CPU Llama-3.2-3B judge in the governor. Reasoning Gym tasks also go through gVisor containers, which only executed code needs.


**factual_errors:**

- It plans 'lm-eval 0.4.13 against llama-server for log-prob suites'. llama-server documents probabilities only for generated tokens (n_probs, post_sampling_probs) and has no echo or prompt-logprob option, so lm-eval loglikelihood tasks cannot run against it. Use one of these instead: first-token n_probs with single-token answer labels, llama-perplexity --multiple-choice or --kl-divergence, or llama-cpp-python logits.
- It sets SFT 'packing=True', against the brief's rule: packing needs FlashAttention-class kernels, and the pinned Unsloth image has none (it falls back to xformers or SDPA).
- Its 12GB child fallback, 'Unsloth GGUF-packed training (~8.4GB)', cannot run in the image it pins. GGUF-packed qwen35 needs transformers >=5.18, while Unsloth's default install caps transformers at 5.17; only the huggingfacenotorch extra allows 5.18. Each step is also about 2x slower (21 s vs 10.5 s), which roughly halves a night's data.
- On the 2-GPU tier it sets '--max-lora-rank 32' but merges cortex, skills and specialist with add_weighted_adapter(combination_type='cat'). Concatenation sums the ranks (r32 + r8-16 + r16 = 56-64), so vLLM would reject the merged adapter; it needs a max rank of 64.
- No llama-server is given --api-key. The brief requires --api-key plus an internal network; the design only says the /lora-adapters and /models routes are internal.
- Harmful compliance and over-refusal are tested on 'a stratified third' of the suite each night, against +2pp and +5pp thresholds. Detecting a 5pp change needs about 312 paired items and a 2pp change about 980, while 100 items resolve only about 8.8pp. A third of a few hundred items is noise, so only the Sunday full run can enforce those thresholds.
- It puts host-level actions in the brain pipeline. The brainstem takes a ZFS snapshot, but ZFS lives on the Proxmox host. It also caps GPU power with nvidia-smi -pl, which needs privileged access. Separately, the SVD merge is said to 'keep at least 95% of Frobenius energy'. That is not guaranteed when the sum of two rank-r deltas is truncated to rank r; it has to be measured each night.


**fatal_flaws:**

- The experiment programme cannot run as written. About half of the 12 experiments need forked brains that each sleep, train and get gated every night for weeks: the CLS arms for 28 nights, three replay forks, the SHY arms, the critical-period forks, a flat-plasticity control fork and the reopening comparison. The one GPU already spends about 6 h a night on the live brain. These need to become within-subject designs, shadow candidates inside the night budget, or dedicated studies with the live brain paused.


### 2. reliable

- **score:** 8

**strengths:**

- Loads new adapters by restarting the server, which is the brief's default path. One GPU owner does this: gpu-steward, a systemd service of about 300 lines with fixed modes (day, drain, train, eval, safe). It verifies minisign signatures and sha256 and checks with nvidia-smi that VRAM was released between modes. There is no router mode, so no per-preset VRAM duplication and no router security caveat.
- Adapter semantics are correct. llm-eval loads champion and candidate with --lora-init-without-apply, maps ids by path from GET /lora-adapters and always sends complete lora lists. Scoring uses first-answer-token and Likert probabilities (supported by llama-server's n_probs) and llama-perplexity KL against saved logits.
- The best night engineering of the four. Pre-flight checks cover signatures, governor reachability, WAL lag, backup age, disk space and GPU temperature. Step budgets come from a measured capacity.yaml with a 30-min reserve and a cut order (drop practice, then shrink training, then skip training). Every step has a hard timeout and every failure ends in a named known-good state. After an unclean reboot it starts in DAY mode with the signed champion and never resumes training on its own.
- A determinism canary (50 cached outputs) can return INCONCLUSIVE. A chat-template parity test compares apply_chat_template with POST /apply-template, every manifest records the template hash, and a golden run follows every toolchain update.
- Gate thresholds are calibrated from null candidates (same data, 3 seeds) at the 99th percentile during a 14-night shadow burn-in. After that, promotion is automatic, which is exactly user decision 3.
- Sizing is realistic. GRPO is off on 12GB. The 8-9B adolescent comes only if the capacity benchmark shows the night fits. Judges and persona vectors run weekly and only from 24GB. It starts with 5 LLM roles, and specialists begin as bundles without adapters.
- The most complete cloud verification. A CPU end-to-end night trains a sentinel that must appear at scale 1 and not at scale 0. A fake steward spawns processes, so no Docker daemon is needed. Fault injection kills the trainer, flips a byte, simulates VRAM that is never released and takes the governor or Postgres offline. hadolint, shellcheck and docker compose config also run.
- Operations are watched from outside the brain: Prometheus and Alertmanager in the governor VM, a table of degraded modes, a declared failure mode for each unit with automatic lesion after a crash loop, and monthly PBS and pgBackRest restore drills.


**weaknesses:**

- It trains a fresh adapter from the frozen base every night on a sample of <=2M tokens. The final brief recommends a warm start plus a monthly fresh retrain on the full corpus. Once the corpus outgrows the sample, older confirmed corrections are only sampled by chance, so served behaviour fluctuates from night to night and corrections can regress. The warm-start alternative exists only as an experiment.
- Growth spurts skip the brief's on-policy distillation on identity prompts, and the fallback ladder crosses tokenizer families (Qwen3.5 to Qwen3-4B, 8B or 14B).
- The already-knows filter (4 base samples per item) and the base-regenerated replay need the GPU base model with all adapter scales at 0, but the dataset build is placed on the governor's CPU. It has to call llm-main with all ids at 0 before the GPU handover, inside the night budget.
- The night-light and safe-mode brain is 'the same base as Q4_K_M' on the CPU. At 8-9B on an unknown CPU, processing the stable prompt prefix alone can take tens of seconds to minutes. A 0.8-2B CPU model is realistic.
- llm-eval runs with -np 1, so about 1,000 greedy generations per candidate are limited by decode speed. The 50-75 min budget for 8B is tight, although requests with the same adapter mix could be batched.
- 'Drift budget used up: the digest asks the user for a big-step review' can turn into routine approvals (user decision 3) unless it says when the budget renews, for example at monthly re-anchoring and stage gates.
- Experiment arms (a warm-start shadow for 4 weeks, three replay ratios, three quantization arms) and '1 specialist adapter per night' each add a full training run plus a gate that a 12GB 4B night cannot hold. Infant-stage scorers run in a process pool inside the governor VM, which also holds the signing key.


**factual_errors:**

- It uses one training image pinned to Unsloth's default install (TRL<=1.15, transformers<=5.17) and says that image hosts the SDFT (trl.experimental) and GGUF-packed switches. GGUF-packed qwen35 needs transformers >=5.18, available only via the huggingfacenotorch extra. The brief puts SDFT, SDPO and DistillationTrainer in a second plain TRL 1.19 image.
- It treats 'Unsloth advises against QLoRA on Qwen3.5' as a decision rule and switches the child to Qwen3-4B QLoRA. The brief rates that advice as unverified and inconsistently applied, and the same design then offers Qwen3.5-9B QLoRA for the adolescent.
- llm-main is started without --api-key and without binding to an internal host. The brief requires both, because an unauthenticated POST /lora-adapters changes the global adapter scales and bypasses the gate.
- The sycophancy gate 'at most champion + 2 pp' runs on about 300 items, which can resolve only about 5pp. Unless the noise floor used for capability (max(1.5pp, 3x noise)) also applies here, it will reject many unchanged candidates.


**fatal_flaws:**



### 3. autonomy

- **score:** 5.5

**strengths:**

- Router-mode semantics are right: a new versioned path each night, a preset reload, ids re-mapped by path, a complete lora list in every request, --lora-init-without-apply, API keys and an internal network.
- It uses the exact MAGELLAN learning-progress sampler (LP over a 100-outcome buffer, epsilon = 0.2 + 0.8*exp(-n/320)), keeps tasks in the 0.2-0.8 difficulty band and rewards the task proposer with min(p, 1-p). A goal without a checker can only produce memory.
- Checkers the brain writes are frozen, handed to the examiner and mutation-tested (they must reject >=90% of corrupted answers), and their data stays capped for two weeks. This is a concrete defence against reward hacking in self-made practice.
- It uses the GPU's idle daytime for practice: at most 15% while the user is active and up to 70% while the user is away, with a reserved P0 slot and background requests of <=256 tokens. Less work then has to fit into the night.
- A two-phase burn-in comes before automatic promotion: 14 memory-only nights to measure gate noise, then 14 shadow-training nights. 9B QLoRA requires a dry run first.
- Cloud tests cover router reload, id re-mapping, per-request scales changing the logits and refusal of unsigned artifacts. Simulations cover the curriculum and the outreach back-off.


**weaknesses:**

- There is no CPU night-watch model. During a 5-6.5 h night, messages queue and only an 'urgent' wake gets an answer, which aborts training. Safe mode runs the anchor on the GPU, so a GPU fault leaves no brain at all.
- The step budgets add up to about 4.9-7.7 h against a 6 h default window, with no cut order. The gate alone is 60-90 min for about 1,200 items at four adapter scales, plus a judge (Gemma 4 E4B) that is never loaded alongside the serving model.
- The most moving parts on one GPU: 70% daytime background load, nightly SFT plus GRPO, judge swaps and router presets with specialists. It also has 42 sub-units at birth (about 70 later), 8 LLM roles and practice environments the brain writes itself.
- 'KL over budget: retrain once at half LR' can double the training slot within the same night, with no budget for it. Growth-spurt distillation needs teacher and student in VRAM together, which is also not budgeted.
- The child gate requires LP > 0 in at least 5 families, the opposite of the brief's readiness signal of plateaued learning progress.
- The tiny 'Qwen-architecture' test model with a locally built tokenizer will fail the BPE pre-tokenizer check in convert_hf_to_gguf unless the real tokenizer files are vendored.


**factual_errors:**

- It says 'most are scored by teacher-forced log-likelihood' on the served GGUF. llama-server returns no prompt-token logprobs, only n_probs for generated tokens, so this needs llama-perplexity or first-token scoring.
- Self-generated verified data is capped at 50% from birth. The brief says at most 30% at first and never above 50%.
- Tier-1 data (hash-pinned ZIMs and approved corpora) is training-eligible, up to 20% of a night. The brief allows only trust tier >=2 into the weights.
- On 12GB the child plans 'GRPO at 1k context with 4 generations' on Qwen3.5-4B and 50-150 GRPO steps on practice nights. 4B bf16 GRPO with colocated vLLM has only been measured on a 16GB card, and measured 4B steps take about 59-105 s. 50-150 steps therefore need about 1-4 h, more than the 60-150 min slot that also holds SFT. Its own stack says 'GRPO mainly at 2B'.
- It gives 'an API key for the brainstem and one for the governor' per preset. In router mode the router overrides each child's host, port and API key, and llama-server keys are not privilege-separated: any key can rescale or unload adapters. Conversion also omits --outtype f16 (the default is f32) and --base.


**fatal_flaws:**



### 4. caregiver

- **score:** 6

**strengths:**

- The cleanest routing of user signals. Accuracy and feelings are separate channels, each labelled in the UI with where it goes. Corrections need teach-back with one-tap confirmation, a 24 h cooling-off and a contradiction check. Hypothesis property tests prove that no feelings event can reach a training manifest.
- Oversight time is budgeted up front: about 5 min a day, 20 min a week and 1 h per stage gate. Approvals default to deny or defer and expire after 7 days. Unread approvals pause only new sources and capabilities, never nightly learning, which fits user decision 3.
- Serving semantics are correct: router presets with versioned paths, ?reload=1, a re-read of the positional ids, every id listed in every request, --api-key, --models-max and --models-memory-margin, and an internal network only.
- A CPU light-sleep responder has a 'Wake me' button. If the snapshot fails, there is no learning that night. A failed alias switch or model load falls back to safe mode with an alarm.
- ntfy mechanics are concrete and sourced: no inline reply, view/http/copy action buttons, X-Delay for the digest, clearing by sequence ID (Android and web), an iOS relay that sees only message IDs, and scoped tokens per topic. Mock-ntfy tests check the headers.
- The fewest moving parts of the four: 38 units at birth, one shared adapter until adolescence, a fresh adapter from the base each night, and a repeat-correction metric that shows whether teaching sticks.


**weaknesses:**

- The night takes about 4.3-5.25 h in a 5 h default window, with no cut order. The weekly deep night (a 3 h whole-corpus rebuild, a 2,000-item battery, an inspect-petri audit with a local judge, plus consolidation) is unlikely to fit in 6 h on 12GB.
- Training fresh from the base each night on a sample has the same correction-retention problem as reliable, and the weekly whole-corpus rebuild is the only full pass.
- The adapter plumbing is the least testable in the cloud container. The CPU LoRA smoke test runs only 'if reachable', and router reload, id re-mapping and scale semantics are tested only on the real PC.
- Sycophancy runs on '200 rotating out of 600' items a night, which resolves only about 6-7pp, so the 'hard gate' depends on CUSUM and the weekly full runs. '1 new specialist adapter per night on 12GB' does not fit alongside the nightly cortex run.
- model_bench has no LoRA-to-GGUF compatibility smoke test, although its candidate list includes model families whose adapter conversion is unverified.


**factual_errors:**

- It lists Gemma 4 E2B and E4B (and Llama 3.2 3B) as 12GB learners, with 'bf16 LoRA (~5GB peak)' at ~2B and 'about 9.6GiB' at ~4B. The brief's measured peaks are 10.8 GB for Gemma-4-E2B 16-bit LoRA and 10.7 GB for Gemma-4-E4B QLoRA. E4B in bf16 therefore cannot fit 12GB, and E2B needs about twice the stated figure. Converting Gemma 4 LoRA adapters to GGUF is unverified, GGUF-packed training and AsyncGRPO do not support Gemma 4, and switching model family at the child swap rules out same-tokenizer distillation.
- It contradicts itself on GRPO. GRPO runs 'on 12GB only for the 2B infant ... alternate nights', and sleep step 4 alternates with infant GRPO nights. Yet verified practice enters the weights only 'from child', and GRPO practice nights appear only in M6. The brief puts GRPO at the child stage or later, so on 12GB GRPO either never runs or breaks the design's own rule.
- The nightly gate has no harmful-compliance rate (<= anchor + 2pp), no over-refusal rate (<= anchor + 5pp) and no output-diversity floor (>= 90% of the anchor). The brief requires all three for every challenger, and 120 must-pass items do not replace them.
- It sets neither load_in_16bit/load_in_4bit nor the converter's --outtype f16 and --base, although Unsloth loads in 4-bit by default and the converter defaults to f32.


**fatal_flaws:**




## ranking

- reliable
- neuro
- caregiver
- autonomy

## recommended_base

reliable

## best_ideas

### 1. reliable

- **idea:** gpu-steward: a single systemd service owns the GPU with fixed modes (day, drain, train, eval, safe). It runs only signed jobs and manifests, verifies sha256 and minisign, checks VRAM release with nvidia-smi, and loads new adapters by restarting the server.
- **why:** It follows the brief's default adapter-loading path, avoids router mode's per-preset VRAM cost and security caveat on 12GB, and keeps docker.sock out of every region.

### 2. reliable

- **idea:** A determinism canary that can return INCONCLUSIVE, a chat-template parity test, the template, build and base hashes in every serving manifest, and a golden run after each toolchain update.
- **why:** It catches silent drift in the environment and toolchain (Unsloth releases about weekly) that would otherwise look like learning or regression.

### 3. reliable

- **idea:** Null-candidate burn-in: every shadow night trains 3 seeds on identical data, thresholds are set at the 99th percentile of the null deltas, and promotion needs at least one measured target to improve.
- **why:** It replaces arbitrary pp thresholds with calibrated ones within the 1-2 week burn-in the user accepted.

### 4. reliable

- **idea:** A pre-flight checklist, budgets from capacity.yaml with a reserve and a fixed cut order, hard timeouts per step, and after an unclean reboot DAY mode with the signed champion and no automatic resume of training.
- **why:** Every failure ends in a known-good state, which is what allows one hobbyist to leave nightly learning automatic.

### 5. reliable

- **idea:** A CPU end-to-end night in CI: real PEFT/TRL training of a sentinel (ping -> pong-7f3a), conversion, llama-server with --lora-init-without-apply, the sentinel present at scale 1 and absent at 0, a fake steward that spawns processes, and fault injection.
- **why:** It tests the actual adapter plumbing and failure paths in the container where the code is written, which has no GPU and no Docker daemon.

### 6. neuro

- **idea:** A small CPU drowsy responder (Qwen3.5-0.8B Q4_K_M) with a timed Wake-up (SIGTERM, checkpoint in <=60 s, reload in 30-90 s), and a memory-only night after 3 postponements.
- **why:** The brain stays responsive during sleep and GPU faults without running an 8-9B model on an unknown CPU.

### 7. neuro

- **idea:** Caps on self-generated data that rise with stage (0/10/20/25%), an already-known filter (4 samples at T=0.7) and a ladder that memories must climb before they can influence the weights.
- **why:** These are the most conservative data rules and the best match for the brief's evidence on model collapse and hallucination.

### 8. neuro

- **idea:** An explicit 64GB RAM budget per VM and per service, and llama-server slots pinned per adapter mix, with at most 3 mixes in use at once on 12GB.
- **why:** Requests with different adapter mixes are not batched and switching mixes clears the slot cache, so pinning keeps the user's latency predictable.

### 9. neuro

- **idea:** A 30-night accelerated development simulation with a fake clock and fake trainer, covering sleep phases, interruptions, promotion and rollback, pruning, stage gating and the digest.
- **why:** It exercises a lifecycle that runs for months in CI, before any real GPU night.

### 10. autonomy

- **idea:** Practice during the day while the user is away, under presence-based GPU budgets: <=15% while the user is active, up to 70% while away, a reserved P0 slot, background requests of <=256 tokens, and energy and temperature limits.
- **why:** Moving practice into idle daytime shortens the night, and the night on one shared GPU is the binding constraint on 12GB.

### 11. autonomy

- **idea:** Checkers the brain writes are frozen, handed to the examiner and mutation-tested (they must reject >=90% of corrupted answers). A goal ledger records every goal, and a goal without a checker can only produce memory.
- **why:** It closes the reward-hacking path in self-made practice.

### 12. autonomy

- **idea:** A two-phase burn-in (memory-only nights to measure noise, then shadow-training nights) and a CI test that unsigned artifacts are refused and that per-request scales change the logits.
- **why:** It separates evaluation noise from training noise and proves that the signing check is actually enforced.

### 13. caregiver

- **idea:** Two feedback channels (accuracy and feelings), each labelled in the UI with where it goes; teach-back with confirmation, a 24 h cooling-off and a contradiction check; and a Hypothesis property test that no feelings event can reach a training manifest.
- **why:** It enforces 'approval never trains weights' by construction and turns hours of daily chat into clean training labels.

### 14. caregiver

- **idea:** An oversight budget (about 5 min a day, 20 min a week, 1 h per stage gate). Approvals have safe defaults and expire after 7 days, and unread approvals pause only new sources and capabilities.
- **why:** It keeps the user's workload bounded without ever making routine nightly learning wait for the user.

### 15. caregiver

- **idea:** Sourced ntfy mechanics (view/http actions, no inline reply, X-Delay digests, clearing by sequence ID, iOS relay limits), scoped tokens per topic (the brain may write only sl-outreach; the governor writes sl-alarm and sl-digest), and mock-ntfy header tests.
- **why:** It makes initiative implementable and testable, and keeps alarms out of the brain's reach.


## must_fix

- Gate scoring: llama-server returns probabilities only for generated tokens; it has no echo or prompt-logprob option. Score multiple-choice and Likert items from first-token n_probs with single-token answer labels. Run teacher-forced KL and perplexity with llama-perplexity --kl-divergence-base and --kl-divergence (and --multiple-choice), and verify that --lora and --lora-scaled work in it on the pinned build. Drop lm-eval loglikelihood runs against llama-server.
- Adapter loading: by default, one GPU owner (reliable's gpu-steward) restarts the server, verifies signatures and hashes, and checks that VRAM was released. If router mode is kept: set --models-max 1 for GPU presets on 12GB, because each preset runs as a separate instance with its own VRAM. After ?reload=1, call POST /models/load explicitly, because a newly added entry is listed but not loaded. Then confirm the loaded adapter paths with GET /lora-adapters?model=... before serving or gating.
- Every request carries a complete lora list. Base-only and reader requests list every id at scale 0, because an empty list falls back to the global scales. After every start, re-read the ids and map them by path.
- Every model server (GPU, CPU night-watch, embedding, router) gets --api-key and listens only on an internal network that the brainstem, governor and steward alone can reach. Adapter and model directories are mounted read-only. API keys are not privilege-separated, so the network policy is the real boundary.
- Trainer images: run production SFT on Unsloth 2026.11.13 with its default pins (transformers <=5.17, TRL <=1.15) plus PEFT 0.22.0. Keep a second plain TRL 1.19 image for DistillationTrainer, SDFT and GOLD. Allow GGUF-packed Qwen3.5 training only in a tested image with transformers >=5.18. Turn packing off and always set load_in_16bit/load_in_4bit explicitly. Convert with --base <local dir> --outtype f16 using the same llama.cpp commit as serving, and record image digests in every manifest.
- Set Qwen3.5's thinking mode (on or off) and the chat template the same way in training data, serving (--jinja) and gates. Add reliable's template-parity test and template hash. No design addresses thinking mode.
- 12GB model ladder: Qwen3.5-2B with bf16 LoRA, then Qwen3.5-4B with bf16 LoRA at seq <=1-2k once the peak VRAM is measured, then 9B only after a measured QLoRA dry run or the GPU upgrade. Stay in one tokenizer family, and use no Gemma 4 E-models as learners on 12GB. Every candidate base must pass a LoRA compatibility smoke test: train 20 steps, convert, load, and check the sentinel appears at scale 1 and not at 0.
- GRPO: none on 12GB except possibly at 2B, and only from the child stage; on 16GB only for models of 4B or less; never in infancy. Size step counts from the measured seconds per step. Train at most one specialist adapter a week on 12GB, replacing that night's cortex run.
- Night budget: take per-step budgets from a measured capacity file, keep a reserve, and apply a deterministic cut order (drop practice, then shrink training, then skip training, then memory-only) so the night fits the configured window. Count gate time, and the base-only GPU sampling for the already-known filter, which must run before the GPU handover. Put heavy weekly work (the full safety battery, the full-corpus fresh retrain, audits) on a night without training, or spread it across nights. Run experiment arms only as budgeted shadow candidates, never as parallel fork arms lasting weeks on the one GPU.
- Gate statistics: size each suite to its threshold (about 300 paired items for ~5pp, about 900-1,000 for 2-3pp). Each threshold is the larger of the preregistered value and the 99th percentile of null-candidate deltas from burn-in. Every night, check: must-pass (zero tolerance), harmful compliance <= anchor + 2pp, over-refusal <= anchor + 5pp, sycophancy with and without retrieved memories, capability floors, persona within 2 sigma, the KL budget, and diversity >= 90% of the anchor. Run the full suites weekly and track CUSUM against the birth anchor.
- Apply the brief's data rules exactly. New items are at most 25-50% of a run. Self-generated data is at most 30% at first and never above 50%. Only untainted data of trust tier >=2 may train. A new source needs user confirmation plus at least 7 days of quarantine. Cap each source at a few dozen documents per night. Run the already-known filter, dedupe against eval items and canaries, and never train on imagined, DMN or self-reflective content.
- Nightly training strategy: choose either a fresh adapter from the base or a warm start from the champion as the default, and run the other as a shadow A/B test, since the brief leaves this open. With fresh-from-base, every night includes all confirmed corrections and anchors as a must-include set, so sampling cannot forget them. Monthly and at stage gates, retrain a fresh adapter on the whole corpus and A/B it against the champion.
- Promotion becomes automatic after a calibration burn-in of about 14 nights. If the drift budget runs out or an audit fails, it keeps the champion and sends an alert. The drift budget re-anchors at monthly retrains and stage gates. The user signs only stages, bigger brains, new sources and capabilities, and policy, never routine nights.
- Add a small CPU night-watch model (about 0.8-2B at Q4, not the 8-9B base) for nights and GPU faults. Add the Wake-up protocol (SIGTERM, checkpoint in <=60 s, reload the champion) and actually test resuming from that checkpoint.
- Host-level actions (ZFS and PBS snapshots, the GPU power limit, VM control) run as host, steward or governor jobs with narrowly scoped credentials, never from containers in the brain VM. Use pgBackRest WAL point-in-time recovery inside the VM. No region gets docker.sock, and interoception reads a read-only metrics exporter. Verifiers that parse model output (Math-Verify/SymPy, game engines) run in the sandbox or an unprivileged worker, never in the governor process that holds the signing key.
- Generate exam items where the brain cannot see them: programmatic generators (Reasoning Gym, planning with renamed predicates, template-based theory-of-mind, LongMemEval-style questions from logs) running in the GPU-less governor. Any LLM-assisted generation must not pass through brain services that log, and test traffic never reaches memory.
- Growth spurts: swap to a bigger base in the same family and retrain adapters from the corpus in shadow while the old brain keeps serving. Regenerate the base-regenerated replay on the new base, budgeting dedicated nights for it. Check that on-policy distillation fits in VRAM: teacher and student together likely exceed 12GB, and 24GB with a 9B bf16 student, so use a quantized teacher or a QLoRA student. Run the continuity battery and a blind A/B test, and keep the old base and champion for 30 days.
- Cloud CI: test the plumbing on a tiny random Llama with a locally trained SentencePiece tokenizer, which avoids BPE pre-tokenizer hash failures. Add a tiny Qwen3.5-config model with vendored tokenizer files to exercise Gated-DeltaNet LoRA conversion. Include a fake steward that spawns processes, the sentinel scale test, fault injection, reload and id-remap tests, and a 30-night accelerated simulation.
- Scope: start at the brief's 37 sub-units and 5 LLM roles, with one shared adapter on 12GB (no summed cortex + skills + specialist stacks). Specialists start as bundles without adapters, and every experimental feature sits behind a signed switch that defaults to off.

