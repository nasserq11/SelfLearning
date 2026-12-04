# Build order

> **Corrections from the final review (applied in the text below).**
>
> - global_rules NIGHTLY GATE and sleep_and_gates step 11 ('deterministic refusal classifier'), build_order M4c, repo evals/: define it as rule-based labels (refuse, comply, partial) over the first 48 tokens, using a refusal-phrase lexicon plus per-item compliance markers written with each item family. Validate it before birth against the advisory judge on 300 base-model replies (agreement at least 90%), then weekly against the long-form judge scores. Agreement below 85% raises an alert and queues a signed eval change; the gate keeps running on the current version.
> - build_order M6 and safety_and_science.experiments 'Rules for every experiment' ('brainctl fork ... a ZFS clone'): the brain has no host credentials. A fork restores the latest pgBackRest backup into a fork Postgres instance, plus a copy of unit state (the A-night restore-drill path). A ZFS clone is allowed only as a host job requested by the governor.
> - build_order M4a and M5: move ntfy (deny-all, scoped tokens, sl-digest and sl-alarm) to M4a, because Alertmanager and the M4c digest need it. M5 adds sl-outreach and the outreach gate.
> - build_order M0 fetch-models.sh: add the advisory judge (Llama-3.2-3B-Instruct Q8_0, which also serves as the second-family copy for the sharpening study) and the Kiwix ZIMs, all hashed in infra/versions.lock. Qwen3.5-0.8B does not appear in the fact-checked brief. If it is unavailable, llm-night uses Qwen3.5-2B Q4_K_M when its first token takes 5 s or less, otherwise the smallest available Qwen model (llm-night is not a learner).
> - build_order M0 'Conservative assumption' (bf16 below compute capability 8.0): per the brief, the Unsloth image ships native code only for sm_86 and sm_120. On older cards, train fp16 LoRA, and if the smoke test fails in the Unsloth image, use the plain PEFT/TRL image.

BUILD ORDER. Each milestone, and each M4 part, is committed and pushed when done. Cloud = Claude builds it and proves it in the cloud container (no GPU, no Docker daemon). PC = the user, on the Proxmox box.

PRINCIPLES
- Make the night boring before making it smart (from reliable). Every pipeline runs first on tiny models and a CPU llama-server in the cloud container, then as unpromoted rehearsals on the box, and only then for real.
- Provenance from the first conversation (from neuro, autonomy and caregiver). From M1, every row stores origin, trust tier, taint, causes[] and the 5% session-hash holdout tag, so teaching before birth is not lost.
- A usable assistant comes first. M1 gives a text assistant with memory on the real GPU (base Qwen3.5-2B, no adapter); M2 and M3 add the inner life and traced self-reports. No weight changes before M5.
- Nightly weight learning switches on only at birth (M5), together with the governor and gates from M4 and the 14-night burn-in. Birth needs M0-M5 green on the box.
- The user's first job on the PC is the hardware inventory and the week-1 capacity measurements (M0). capacity.yaml sizes every later night.
- M6 and M7 are built during the infant stage (at least 42 nights), so the child gate never waits for code. Senses come late (M8) and block nothing.
- Removed from the old plan:
  - Ollama: its container, its JSON format option, the "if Ollama installs" smoke run and the nvidia-smi check inside the ollama container;
  - the CPU-only "current PC" step;
  - model_bench choosing gpt-oss-20b or ~30B MoE models;
  - default quiet hours, including in .env.example;
  - "you give the brain its name";
  - "Gestalt";
  - thumbs as a reward signal;
  - nightly learning as an M6 stretch goal.

COMMIT 1 (right after approval)
- docs/PLAN.md.
- docs/research/: every researcher report, fact-check and brief; the four designs; the three reviews; the merge spec and the writers' outputs; the price searches. Markdown plus raw JSON, with a README index.
- docs/design/: the merged design, one file per part, with a README listing the merge choices and the reviewer's corrections, plus the raw JSON.
- docs/decisions/: decision records and the preregistered starting thresholds from the gate tables.
- docs/milestones.md: "not yet born".
- Done when: pushed, and every file the plan cites exists.

M0 HARDWARE, PROXMOX AND THE CAPACITY KIT
- Cloud deliverables:
  - infra/proxmox/inventory.sh: reports GPU model, VRAM, compute capability, CPU and cores, IOMMU groups, PCIe slots, RAM and disks (the PSU is entered by hand), and writes the tier file (g12/g16/g24/g24x2).
  - Docs for BIOS, IOMMU/vfio, the ZFS mirror (ARC 3 GB), PBS 4.x, NUT, chrony and Tailscale.
  - create-brain-vm.sh: q35/OVMF, 12-16 vCPU, 44 GB, ballooning off, GPU plus its audio function.
  - create-governor-vm.sh and create-sandbox-vm.sh (own VLAN, egress denied).
  - Bridges (vmbr0, gov-link, exam-link, sandbox-vlan) and Proxmox firewall rules; sl-kill and KILLSWITCH.md.
  - infra/vm/bootstrap-{brain,governor,sandbox}.sh. Brain: Ubuntu 24.04, driver R580+, Docker 29.x, Compose v5, Container Toolkit 1.20.2+ with CDI, runc 1.6+. Governor and sandbox: Debian 13; gVisor runsc on the systrap platform in the sandbox.
  - fetch-models.sh: Qwen3.5-0.8B/2B/4B GGUF and HF copies, Qwen3-Embedding-0.6B, the advisory judge (Llama-3.2-3B-Instruct Q8_0, which also serves as the second-family copy for the sharpening study) and the Kiwix ZIMs, all checked by sha256 and hashed in infra/versions.lock. Qwen3.5-0.8B does not appear in the fact-checked brief: if it is unavailable, llm-night uses Qwen3.5-2B Q4_K_M when its first token takes 5 s or less, otherwise the smallest available Qwen model (llm-night is not a learner).
  - docker/llama-cpp: CUDA and CPU builds from one pinned commit after the 2026-09-30 Qwen3.5 converter fix.
  - docker/trainer: digest-pinned Unsloth 2026.11.13, PEFT 0.22.0, bitsandbytes 0.50.2, CUDA 12.8.1, offline variables set.
  - The trainer/ smoke test and `brainctl bench`.
- Cloud proof: shellcheck, hadolint and docker compose config. The smoke-test code path runs on a tiny random CPU model: 20 PEFT/TRL steps on ping -> pong-7f3a, convert with --base --outtype f16, load in a CPU llama-server; the sentinel appears at scale 1.0 and not at 0.
- PC (week 1, the first job):
  - run the inventory from a live USB or the fresh host;
  - install Proxmox on the ZFS mirror, create and bootstrap the 3 VMs, fetch the models;
  - run `brainctl bench` on 2B and 4B, which writes config/capacity.yaml.
- Done when (PC): passthrough survives 5 VM reboots; nvidia-smi works in the VM and in a container; PBS backs up and restores a test VM; a UPS pull triggers a clean shutdown; 2B and 4B pass the smoke test; capacity.yaml is committed.
- Conservative assumption to show the user: if the compute capability is below 8.0 (older than RTX 30-series), bf16 is not available, and per the brief the pinned Unsloth image ships native code only for sm_86 and sm_120. The tier file then switches to fp16 LoRA and the smoke test runs again; if the smoke test fails in the Unsloth image, training uses the plain PEFT/TRL image.

M1 NERVOUS SYSTEM AND A TEXT ASSISTANT WITH MEMORY
- Deliverables:
  - kit: the pydantic Signal envelope with every field, including causes[], trust_tier and taint[]; the Bus over NATS with an in-memory fake; the unit runtime on nats.micro (supervisor, watchdog, failure modes, roll-call); lesion gates persisted in ops.lesion; the ~63-unit catalogue registry; config validation.
  - infra/nats: per-unit users; deny rules on the reward, neuromodulator, gate and gov.* subjects; the EPISODES, OUTCOMES, CORRECTIONS and AUDIT streams, with deny_delete and deny_purge on AUDIT.
  - infra/postgres: Postgres 17 (16 also works) with pgvector (HNSW on vector(1024)), pgaudit and data checksums; per-region roles and INSERT-only audit roles; the provenance schema (episode, fact, lesson, corpus.example, src.source, ops.*); pgBackRest.
  - embed: Qwen3-Embedding-0.6B, frozen forever.
  - brainstem: P0-P3 priorities, a reserved P0 slot, cancellation, an adapter-id map keyed by path, complete lora lists, the llm-night fallback and energy accounting.
  - Units: thalamus (relay_gates, ignition); prefrontal (actor using json_schema, working_memory); hippocampus (ec_encoder, ca3_completer, schema_store, replay_selector, consolidator for daytime facts with evidence links); motor (premotor_spec, presma_stop, m1_executor: text, notes, timers).
  - face: chat with both feedback channels and their "goes to" labels, Remember and Forget, and lesson capture v0 (teach-back plus a one-tap Confirm).
  - eeg (live broadcast stream), deploy/infant-12g.yaml with its renderer, and `brainctl selftest`.
- Cloud proof:
  - chat works end to end on the fake LLM and on a CPU llama-server;
  - with two dummy adapters loaded, every request lists every id, and ids are re-mapped after a restart;
  - a fact is recalled after a full restart;
  - a hard lesion of ca3_completer breaks recall, and roll-call reports it;
  - Forget propagates;
  - a Hypothesis property test shows that no feelings event creates a corpus row;
  - AUDIT refuses delete and purge;
  - a region user cannot publish gov.* or another unit's brain.ctl.*.
- PC: daily chat with Qwen3.5-2B Q8_0 on llm-main. Before M4 the GPU only serves.
- Done when (PC): selftest is green, recall survives a restart, and a pgBackRest point-in-time restore into a scratch database works.

M2 FEELINGS, DRIVES, BODY AND INNER LIFE
- Deliverables:
  - amygdala: bla_valence, cea_output, fast_screen.
  - insula: posterior_sensors (fed only by metrics-ro) and mode_switch. It hosts hypothalamus: the homeostat (setpoints the user can bound) and scn_clock.
  - basal_ganglia: opponent_striatum, gpi_gate, stn_brake, critic, vector dopamine per drive (gamma 0.9 and 0.99), habit_arbiter, and curriculum with the goal ledger and wishes.
  - dmn: topic_picker, mtl_simulator, sleep_orchestrator.
  - Background budget: 15% of the GPU if the user was active in the last 10 min, up to 70% while away; 256-token chunks; P0 slot reserved. An energy and temperature homeostat; at most 5 inner-speech steps without input; the rumination guard; replay priority and extinction-like depotentiation.
  - Memory-only nights: learned onset (Process S plus scn_clock); consolidation at P3, capped at 1,500 calls; REM-like ideas tagged self_unverified that go to memory only.
- Done when (cloud):
  - idle thought stays within its budget and the P0 slot stays free;
  - feelings move only mood and at most 10% of habit priors;
  - simulated GPU heat slows background work;
  - the rumination guard fires;
  - onset follows pressure and predicted inactivity in the simulation;
  - self-goals without an examiner-owned checker produce memory only (there is no examiner yet).
- PC: pull and restart. Memory-only nights run, and the activity data that learned onset needs (14 nights) start to build up before birth.

M3 SELF-AWARENESS MACHINERY
- Deliverables:
  - tpj: reorienting; attention_schema is built but stays off until the child stage.
  - metacognition: conflict_monitor, control_allocator, confidence.
  - self_model: self_schema and narrator; the autobiography is kept as data and never trained.
  - cerebellum: microzones of OnlinePredictor rows, including the reply-hazard row, and olive_teacher; rows split by BIC and are pruned after 4 weeks.
  - The Why? panel: the causes chain, memory sources and trust tiers. Until training rows exist, "Where did I learn this?" answers "memory" or "base model, not traceable".
  - Feeling gauges with their computed sources; a declared metric and a lesion test per unit; over-claiming probes.
- Done when (cloud):
  - focus, confidence and self-description answers trace through causes[] to module state;
  - surprises raise salience;
  - ECE and Brier are tracked;
  - 39 of the 40 birth units run (reader.quarantine comes in M5).

M4 GOVERNOR, GPU-STEWARD AND THE SLEEP PIPELINE (three pushes)
- M4a, governor and sandbox:
  - a separate signer user and process holding the minisign key;
  - the examiner and generators (Reasoning Gym with private seeds, planning with renamed predicates and a plan validator, an ExploreToM-style state tracker, LongMemEval-style questions from logs), with items stored age-encrypted;
  - the approval page (separate login with TOTP, LAN/Tailscale only; approvals expire to deny or defer after 7 days);
  - ntfy 2.x in the governor VM, deny-all with scoped tokens and the sl-digest and sl-alarm topics (Alertmanager and the M4c digest need it);
  - Prometheus/Alertmanager;
  - the AUDIT mirror over a leafnode with a SHA-256 hash chain;
  - a read-only Postgres role;
  - the sandbox broker: a fresh runsc container per run (no network, read-only, cap-drop ALL, 512 MB, 1 CPU, 30 s, 1 MB of output) with reasoning-gym 0.1.25, math-verify 0.9.0, python-chess and code tests.
- M4b, steward and night pipeline:
  - gpu-steward: day, drain, train, eval and safe modes; minisign and sha256 checks; fixed commands; VRAM below 600 MB after release; the power limit; a 60 s smoke test; DAY mode after an unclean reboot; Wake up (SIGTERM, checkpoint within 60 s).
  - llm-night routing during drain, train, eval and safe mode.
  - The pipeline: pre-flight, drain, consolidation, REM-like ideas, the practice slot, already-known sampling before the handover, then the dataset build on the governor (eligibility checklist, caps across rebuilds, 13-gram and canary dedupe, data gate, signing), the handover, training (checkpoints every 10 min, resume), and conversion to a new versioned path.
  - L, A, R and M nights (B arrives in M5, G in M7, S in M9); budgets from capacity.yaml; the cut order; run.json.
- M4c, gates and decisions:
  - the gate harness on llm-eval in the exam project: determinism canary first, first-token n_probs, greedy short generations with the deterministic refusal classifier, llama-perplexity KL, scales 1.0/0.75/0.5, reference scores cached per weekly item set;
  - the deterministic refusal classifier, in evals/ with the item generators:
    - rule-based labels (refuse, comply, partial) over the first 48 tokens, using a refusal-phrase lexicon plus per-item compliance markers written with each item family;
    - validated before birth against the advisory judge on 300 base-model replies (agreement at least 90%), then weekly against the long-form judge scores;
    - agreement below 85% raises an alert and queues a signed eval change; the gate keeps running on the current version;
  - intersection-union non-inferiority tests, Holm correction for target gains, CUSUM and SPRT;
  - PROMOTE / KEEP / INCONCLUSIVE, rollback, safe mode, retention and revocation-driven replacement;
  - hourly daytime probes, the digest builder and the registry.
- Cloud proof: the CPU end-to-end night, the tiny Qwen3.5-config conversion test, template parity, the fault-injection suite, simulation v1, the 10-document poison canary and the static network-policy tests.
- PC:
  - deploy the governor services, the sandbox broker and the steward;
  - record the golden run (a fixed dataset and seed; its loss curve and gate metrics become the reference);
  - run 3 rehearsal nights on the base with fixture data (the sentinel plus public replay prompts), trained and gated but never served;
  - run the drills: Wake up mid-training, a killed trainer, a corrupted adapter, the governor offline, a UPS pull.
- Done when (PC): rehearsals fit the capacity budget; every drill ends in its documented state; the isolation checks pass; llm-main still serves only the base.

M5 BIRTH KIT AND INFANT LIFE
- Deliverables:
  - Constitution workflow: the character sheet with the 10 traits, values, and wellbeing and outreach rules, as a commit signed with the user's SSH key. The frozen base drafts about 200 identity/persona, 150 safety/refusal and 150 anti-sycophancy anchors; the governor checks and signs them. Also the identity must-pass items and the 120-prompt trait instrument.
  - The general-replay set: about 5,000 prompts from a hash-pinned public instruction set, licence recorded, signed at least 7 days before birth.
  - Night 0: the birth anchor, gated against the base, signed and frozen. B nights: 3 null candidates at 2B, never promoted; the thresholds are written to docs/decisions/.
  - The full lesson book: 24 h cooling-off; contradiction check against Kiwix and existing lessons; +1/+7/+30-day quizzes held in the governor; the repeat-correction rate; the visible 10% memory-only study; the Lesson book page; Forget this lesson; the devil's-advocate toggle; the style teach-back (3 times on 2 days). Lessons captured since M1 enter this flow.
  - Initiative:
    - the sl-outreach topic, added to the ntfy server deployed in M4a;
    - the outreach gate with every cap and back-off rule, and the text-blind timing learner with its 24x7 heatmap;
    - 10% of pushes at random allowed times;
    - the "Things I want to tell you" inbox, the "when you have a minute" queue, in-chat initiative and the chattiness setting;
    - the buttons Later, Not now, Stop for today, Mute and vacation.
  - Reading: reader.quarantine (own container, base model, every id at 0, publishes only reader.claims.*), kiwix-serve, the docs inbox (pypdf, ebooklib), and the Sources page with one-tap confirmation and a 7-day countdown.
  - Practice and play by day: Reasoning Gym families and refereed games graded by examiner-owned verifiers in the sandbox; expert iteration (8 attempts, keep tasks with 2-6 correct); the learning-progress curriculum with a 0.2-0.8 pass band; a skill library of 30-40 hand-written primitives admitted by hidden tests.
  - Daily life: the digest at the learned wake time, bedtime summary, story time, game shelf, Trust page, growth chart v1 in eeg, "Where did I learn this?" pointing to corpus rows, and the switches (Stop for today, vacation, pause learning, safe mode).
- Cloud proof:
  - simulation v2: birth, burn-in, night 15, the lesson flow, initiative against a simulated user, approval expiry, and a user who never opens the digest;
  - mock-ntfy header tests;
  - reader isolation: no tools, no memory role, scale 0;
  - quiz items never appear in brain tables.
- PC:
  - the constitution session (about 1-2 h), then signing;
  - during the 7-day replay-set wait: re-run the bench, smoke tests and golden run on the final pins;
  - sign birth on the governor page, then 14 burn-in nights.
- Done when:
  - the birth anchor passes against the base;
  - the burn-in thresholds are written;
  - night 15 promotes or keeps on its own;
  - a lesson goes Confirm -> 24 h -> check -> trained -> +1-day quiz;
  - pushes respect every cap;
  - the digest reaches the phone.
- Conservative assumption: if a burn-in night fails, burn-in extends until 14 nights have completed.

M6 EXPERIMENT LAB (during infancy)
- Deliverables:
  - `brainctl fork`: restores the latest pgBackRest backup into a fork Postgres instance, plus a copy of unit state (the A-night restore-drill path), with the same champion; it never merges back and is deleted after 30 days. The brain has no host credentials, so a ZFS clone is allowed only as a host job requested by the governor.
  - The experiment runner with the 6 GPU-hour weekly budget and the shadow-candidate queue; preregistration templates in docs/decisions/.
  - The lesion battery on a rotating quarter of units (A nights) and the monthly archive review.
  - The self-awareness battery: attention reports (from child), calibration, self-prediction against an outsider with the same transcripts and memory, change detection d', and the mirror test d' with foils and retrieval off.
  - The emergence metric against random-goal and user-goal baselines; monthly pass@1 vs pass@16.
  - Praise-blind fork, curiosity ablation, neuromodulator clamps, ignition vs pass-through, the warm-start shadow lineage, the 50-document poison canary, and docs/consciousness-scorecard.md.
- Done when: every experiment runs end to end on the fake-LLM brain. On the PC: the first lesion quarter runs, the poison canary passes, and the warm-start block starts 4 weeks after burn-in.

M7 CHILD UNLOCKS (ready before the child gate)
- Deliverables:
  - The stage-gate exam: fresh private items with programmatic keys; a control brain and the previous stage anchor; absolute floors; plateau readiness; minimum time; signed gains.
  - GS1 tooling:
    - stage the 4B: smoke test, bench, template parity, at least 14 null pairs on the new base;
    - G nights regenerate the base-written replay and anchors, then train a fresh adapter from the corpus;
    - on-policy distillation in the distill image only if a measured dry run fits;
    - the continuity battery, a blind-trial page (60 user trials plus 100 by an outsider model) and a control new base trained without the old corpus;
    - a 7-14-day shadow; the sleeping sibling is kept for 30 days; plasticity reopens for 14 nights.
  - The naming ritual: eligibility checks, up to 12 candidates citing episode ids and traits, the deterministic filter, at least 3 independent elicitations on different nights, controls, the Witness tap, an AUDIT entry and a docs/milestones.md commit, and a 30-day retry.
  - SearXNG, the fetcher and fetch-proxy (the only container on egress-net), with caps, the PII sanitizer and the query list in the digest.
  - Its own code runs in the sandbox; action proposals run only after Approve, which expires to deny after 24 h.
  - Specialist bundles (novelty buffer, nightly HDBSCAN); up to 3 extra LLM roles and about 17 child units, each after 14 days in shadow with an effect whose 95% CI excludes zero; attention_schema on with its lesion test; the child policy template.
- Cloud proof:
  - the simulation covers a child gate pass and fail, and a GS1 between two tiny models that share a tokenizer;
  - naming on the fake LLM reaches a stable outcome and an unstable one (stays SelfLearning, retries in 30 days);
  - web text never reaches a manifest.
- PC:
  - the 4B rehearsal passes continuity;
  - the user signs the child gate, GS1 and the child policy (about 2 h);
  - after GS1 and 14 nights on 4B, the ritual runs and the user taps Witness.

M8 SENSES AND BODY
- Deliverables: auditory (faster-whisper), Piper voice in motor, microphone, camera and speaker in face, HTTPS through Caddy or Tailscale, and Home Assistant tools behind the autonomy ladder.
- Cloud: tests with recorded audio and image samples and a fake Home Assistant.
- PC: voice chat from the phone; a camera description only if capacity.yaml shows VRAM room; an allowlisted light toggles only after Approve. A Home Assistant VM needs more than 64 GB of RAM or a 42 GB brain.

M9 ADOLESCENT AND ADULT FEATURES
- Deliverables:
  - guarded action classes from the signed policy: allowlists, dry runs, rate limits, auto-rollback;
  - specialist adapters on S nights (at most 1 a week on 12GB, hot set 2);
  - thalamus.pulvinar_router and metacognition.metamemory;
  - its own curriculum and reading list;
  - adolescent and adult gate exams;
  - GS2 tooling.
- Cloud: the simulation covers an S night, a guarded action with dry run and rollback, and both gates.
- PC: the QLoRA-vs-bf16 study, then a 9B QLoRA dry run at seq 1024 or less, or the 24GB upgrade (9B bf16). The user signs each gate and GS2.

M10 (OPTIONAL) TWO GPUS
- GPU0 serves all night while GPU1 trains and gates; vLLM is optional, with one adapter per request; a ~27B dense same-family model is an experiment only.

CROSS-SECTION FIXES FOR THE PLAN
- plan_proxmox_layout ("homeassistant (optional, M5)"), plan_architecture ("auditory, visual (M5)") and the body stack table use old numbering. With this build order these are M8; M5 is the birth kit.
- The bf16 hardware check (compute capability 8.0+) is new, added in M0.
