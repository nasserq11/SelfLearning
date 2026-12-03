export const meta = {
  name: 'selflearning-designers',
  description: 'Four independent designs for how SelfLearning learns, grows up and grows sub-regions, each from a different angle',
  whenToUse: 'Design phase of the SelfLearning plan; judged and merged in a follow-up workflow',
  phases: [
    { title: 'Design', detail: 'four independent complete designs, one per lens' },
  ],
}

const RULES = [
  'RULES:',
  '- READ-ONLY. The session is in plan mode: do NOT create, modify or delete any files (not even scratch files), do not install anything, do not start servers.',
  '- You may read files (Read tool, or Bash with python3 -I -c to print JSON fields) and, only if essential, do a few web searches (load WebSearch via ToolSearch "select:WebSearch").',
  '- Do not put personal information in any web query.',
  '- Be concrete and buildable: name tools, versions, flags, numbers, data schemas and time budgets. Mark anything experimental as experimental.',
  '- Your output is a complete design (every schema field), but emphasise your lens.',
].join('\n')

const CONTEXT = [
  'PROJECT: "SelfLearning" (repo nasserq11/selflearning), a hobbyist, local-only, brain-inspired AI on a Proxmox homelab. Read the current plan first: /root/.claude/plans/i-want-to-try-rippling-pearl.md (sections "Decisions so far" and 1-8). It defines ~20 region containers talking over NATS (thalamus = global workspace with one broadcast per cycle; prefrontal reasoning LLM; hippocampus memory in Postgres+pgvector; amygdala; interoception/insula; basal ganglia; cerebellum; motor; default mode network; attention schema; metacognition; self-model; auditory and visual later), a brainstem gateway that schedules all model calls by priority, a face web UI, an eeg dashboard, an experiment battery (lesion tests etc.) and milestones M0-M6. That plan predates the new requirements below: nightly weight learning was only a stretch goal (M6) and it assumed Ollama, which research now shows cannot serve LoRA adapters.',
  '',
  'USER DECISIONS (final, design around all of them):',
  '1. Local AI models only (no cloud AI). Reading the web read-only is allowed (it is not cloud AI).',
  '2. "Born small, grows bigger": starts as a small infant model and earns bigger base models at developmental stages by passing milestone tests, keeping its memories and personality.',
  '3. It retrains itself every night automatically behind safety gates with rollback. The user approves only big steps: a new stage or a bigger brain.',
  '4. It learns from: conversations with the user (the user plans to spend MULTIPLE HOURS EVERY DAY talking, teaching, playing and correcting), self-made practice and play, offline reading (offline Wikipedia, books, docs the user gives it) and read-only web browsing. It should "function and think for itself".',
  '5. Initiative: it may start conversations with the user ANY time ("any and all the time, and I\'ll try to respond") via phone notifications from a self-hosted ntfy server. It should learn when the user tends to answer and back off rather than flood when messages go unanswered.',
  '6. Name: the software is SelfLearning; the AI PICKS ITS OWN NAME (and how it wants to be referred to) as a recorded milestone at the "child" stage. Until then it is called SelfLearning.',
  '7. Sub-regions: each region is made of smaller sub-units that each do their own part, individually addressable and lesionable; regions differentiate into more sub-units as it grows; it grows new specialists for new subjects and prunes unused ones.',
  '8. Hardware: a spare Windows PC is wiped and becomes a dedicated, always-on Proxmox server NOW: NVIDIA GPU with 12-16GB VRAM (exact model unknown, design for 12GB minimum), 64GB+ system RAM, CPU unknown. Inference and nightly training share this one GPU. Later growth = a GPU upgrade (e.g. used RTX 3090 24GB) or a second GPU, not a new server. RAM is very expensive in 2026.',
  '9. Everything is saved to the GitHub repo, including all research. The user is comfortable with Linux, Docker and Python. Claude (an AI coding agent in a cloud container without GPU or Docker daemon) will write the code; the user deploys it.',
  '10. Goals: a thinking AI that is "kind of self-conscious", learning how AI works, an everyday assistant, and experiments with emergence.',
].join('\n')

const DIGEST = [
  'RESEARCH DIGEST (Dec 2026). Full reports: learning research = JSONL at /root/.claude/projects/-home-user/d01d4e51-6ad7-54fe-b457-4992f4c488da/subagents/workflows/wf_f16780e8-a6e/journal.jsonl (lines with "type":"result"; research reports have topic/summary/findings/design_implications; fact-checks have verdicts/missed_points; serving and training are fact-checked, continual/selfimprove/neurodev/safety checks are still running). Sub-region brief = JSON at /tmp/claude-0/-home-user/d01d4e51-6ad7-54fe-b457-4992f4c488da/tasks/wpq608ypc.output (field result.brief: subunits_by_region lists every recommended sub-unit with stage, implementation and learning rule; also local_competition, specialist_growth, deployment, development_link, risks). Read what you need.',
  '',
  'SERVING (fact-checked): Ollama >= 0.34.1 (Sept 2026) rejects LoRA adapters and is now a wrapper around llama-server, so it cannot serve a nightly-updated model. llama.cpp llama-server serves GGUF LoRA on quantized GGUF bases: --lora (several), --lora-scaled, --lora-init-without-apply; POST /lora-adapters sets global scales; per-request "lora":[{id,scale}] (non-empty list overrides; unlisted ids = 0); adapters are summed; requests with different LoRA sets are not batched and switching a slot\'s set clears its prompt cache (except aLoRA). New adapter files load only at startup: use router mode presets + GET /models?reload=1 with a NEW versioned path each night (same-path overwrite is not detected); adapter ids are positional, so re-read GET /lora-adapters after reload. convert_lora_to_gguf.py handles plain LoRA on linear layers only (not MoE fused-expert LoRA, ignores rsLoRA, exits on full embed/lm_head; needs a build from 2026-09-30+ for Qwen3.5). vLLM 0.34 hot-swaps adapters at runtime (one adapter per request, set gpu_memory_utilization explicitly, isolated network only) and fits the 2-GPU tier. Nightly merge-and-requantize is costly; merge only at stage gates with llama-export-lora.',
  'TRAINING (fact-checked): Unsloth 2026.11.13 on TRL 1.x + PEFT 0.22 (CPU fallback exists; GGUF-packed training is new/experimental). TRL stable: SFT, DPO, GRPO, KTO, RLOO, Reward, Distillation; SDFT/ORPO/GKD experimental; AsyncGRPO needs 2 GPUs. VRAM: 12GB ~ 2-4B bf16 LoRA or ~8B QLoRA at short context; 16GB ~ 4B bf16 LoRA (Qwen3.5-4B ~9.6GiB peak) or 8-14B QLoRA; 24GB ~ 9B bf16 LoRA (tight) or 14B QLoRA; 30B-A3B MoE nightly training is unproven on 24GB, so use DENSE models for anything that learns. Small dense models available: Qwen3.5 0.8B/2B/4B/9B (Mar 2026), Gemma 4 E2B/E4B, Llama 3.2 1B/3B, Qwen3 0.6B-14B (smallest Qwen3.8 is 27B). Throughput estimate (3090): 4B ~800-1,300 tok/s, 8B ~400-650 tok/s, so 2-10k short examples per night are feasible up to ~9B (12-16GB cards are slower). GRPO: ~100-300 steps per night on <=4B, only for narrow verifiable skills. Recipe: plain LoRA on all linear layers (no DoRA, no new tokens, no lm_head), rank 16-64 for SFT and 1-32 for RL, LR about 10x full fine-tuning, effective batch < 32, 1 epoch, replay mixed in. Keep training offline (HF_HUB_OFFLINE=1, UNSLOTH_DISABLE_STATISTICS=1, HF_HUB_DISABLE_TELEMETRY=1). Gate on the exact quantized artifact that is served. Store learning data model-independently (JSONL with provenance) so adapters can be rebuilt after a base swap. Serving and training share one GPU: unload/sleep serving before training.',
  'CONTINUAL LEARNING (research, checks pending): LoRA reduces but does not prevent forgetting; LoRA on a fact stream lost 71% of held-out F1; fine-tuning on unknown facts raises hallucination. So FACTS LIVE ONLY IN RETRIEVAL MEMORY; weights learn style/persona, formats, procedures, calibration and stable preferences. Anti-forgetting: replay (including general data regenerated by the frozen base), low-KL or self-distilled targets, interpolating adapter scale toward the base, and periodic retraining from the frozen base on the accumulated corpus (do not stack fine-tunes forever: intruder dimensions). Model collapse is avoided by accumulating real data and only training on VERIFIED self-generated data (cap its share, e.g. <= 50%). User approval (thumbs up/down) must NOT train LLM weights (sycophancy; GPT-4o April 2025 rollback); use it only as a weak, capped signal for basal-ganglia priors; explicit corrections can become supervised examples after confirmation. Eval gate: ~300 paired items detect a 5-point drop, 900-2,000 for 2-3 points; zero-tolerance must-pass sets; drift (KL on fixed prompts) and calibration metrics; hard sycophancy gate.',
  'SELF-IMPROVEMENT (research, checks pending): verifier-first; weights change only on externally checked signals (sandboxed execution and unit tests, Math-Verify, Reasoning Gym scorers, game outcomes); small models cannot reliably check themselves and self-rewarding loops collapse. RL with verifiable rewards sharpens existing abilities rather than adding knowledge, so knowledge growth comes from reading, memory and skills. Skill library: executable skills in the Agent Skills folder format (SKILL.md + scripts + tests), admitted only after generated and hidden tests pass in a sandbox; retrieve top-5 by embedding; helpful/harmful counters; hand-write primitive skills. Reflection: Generative-Agents importance threshold (150), incremental edits to lesson lists. Curriculum: learning progress = |recent - older success rate| per skill family, sample in proportion with exploration decaying 1.0 -> 0.2 (MAGELLAN); keep tasks with pass rate 0.2-0.8; proposer reward min(p, 1-p); task generators: Reasoning Gym (100+ procedural generators), Absolute-Zero-style Python tasks; verifiers: Math-Verify, SandboxFusion. Kiwix serves offline Wikipedia ZIMs (sizes unverified, roughly 10-120GB).',
  'NEUROSCIENCE & DEVELOPMENT (research, checks pending): Complementary Learning Systems: fast hippocampus, slow cortex trained by interleaved, prioritized replay; schema-consistent material integrates faster; replay priority = gain x need (Mattar & Daw). Sleep = replay consolidation + downscaling (synaptic homeostasis, contested). Critical periods and loss of plasticity: decay update size with age with a floor, start fresh adapters periodically, reopen plasticity only on events. Human personality rank-order consistency rises ~0.3 -> ~0.7: a target for trait stability with persona-drift checks. Honest growing up on a pretrained LLM = autobiography, environment competence, calibrated self-knowledge, stable character, earned autonomy; genuine from-scratch learning belongs in small modules (cerebellum forward models, amygdala classifier, basal-ganglia value heads, later sensory grounding). Growth spurt = base-model swap; identity is carried by model-agnostic assets (memory, self-model, skills, corpus, eval suites) and re-trained adapters. Milestone tests must be procedurally generated, private, include control conditions and require consistency across variants (static theory-of-mind and planning tests are contaminated and brittle). Stages can unlock autonomy: observe/talk -> propose actions -> act in a sandbox -> act with guardrails -> autonomous within policy.',
  'SAFETY (research, checks pending): narrow fine-tunes can shift persona and safety broadly; ~250 poisoned documents can plant a backdoor; traits can pass "subliminally" through self-generated data when teacher and student share a base. So gate data before training and gate weights after. Keep a separate governor (ideally its own VM) holding eval suites, checkers, pipeline config and signing keys, outside the agent\'s write AND read access; signed policy repo; NATS subject permissions; append-only JetStream audit stream (deny_delete/deny_purge); Postgres roles. Self-written code runs in gVisor (runsc, systrap platform, needs no nested virtualization) inside a sandbox VM without GPU, with --network none and tight limits. Prompt injection is unsolved: Rule of Two, a quarantined reader model for untrusted text (dual-LLM pattern), trust tiers and taint on every memory row, and user confirmation plus a delay before a new source becomes training-eligible. Hourly probe "circuit breakers"; a morning digest with batch approvals.',
  'SUB-REGIONS (fact-checked brief): 37 sub-units at birth (~54 by child, ~63 with senses). Admit a sub-unit only if it owns its own signal, learning rule, store, timescale or safety veto, and survives a lesion test. Most are rules, statistics or tiny online learners trained on its own logs; at most 8 call the LLM, all on one base model (prompts first, then one shared adapter, then role adapters, then <= 4-6 cluster specialists per region only when frozen evals show a gain). Run them as supervised asyncio tasks inside the ~20 region containers; each is its own nats.micro service, addressable and lesionable; a per-stage deployment file chooses task/process/container mode. "Columns" are rows in banks inside one sub-unit, not services. Each region has a deterministic arbiter (k bids per cycle), opponent pairs and veto gates; neuromodulator scalars (gain, learning rate, encode/consolidate mode, reset) on the bus; a hypothalamus homeostat provides drives. New LLM specialists grow from a novelty buffer -> nightly clustering -> shadow mode -> eval gate; monthly archive/merge.',
].join('\n')

const LENSES = [
  { id: 'neuro', title: 'Neuroscience-faithful development',
    focus: 'Model learning and growing up as closely on real brain development as is feasible: complementary learning systems, sleep stages (consolidation, REM-like recombination and play, synaptic-homeostasis-style downscaling and pruning), critical periods and a plasticity schedule, neuromodulators, interactive specialization so regions differentiate into sub-units over childhood, and stages that mirror human development. Be explicit wherever the biology is only a metaphor.' },
  { id: 'reliable', title: 'Reliability-first engineering',
    focus: 'Design the version a hobbyist can run for months on ONE 12-16GB GPU without it breaking or silently degrading: minimal moving parts, proven tools, deterministic gates, versioned artifacts, cheap rollback, clear failure modes and time budgets, observability, and a safe default for every component. Push anything experimental behind switches for later stages.' },
  { id: 'autonomy', title: 'Autonomy and open-ended growth',
    focus: 'Maximise genuine self-directed learning and "thinking for itself": its own goals (autotelic), curiosity by learning progress, a self-generated curriculum, a growing skill library, self-directed reading offline and on the web, an inner life, and initiative to start conversations with the user, all within safety gates. Make emergence measurable.' },
  { id: 'caregiver', title: 'Raising it: the caregiver experience',
    focus: 'The user will spend several hours every day with it. Design the experience of raising it: teaching lessons, corrections, play and games, story/reading time, feedback that does not cause sycophancy, growth charts, a morning digest, celebrated milestones (including choosing its own name), transparency about why it believes or does things, and permissions that grow with trust, while keeping the user\'s oversight workload sane and the system safe.' },
]

const DESIGN_SCHEMA = {
  type: 'object',
  properties: {
    lens: { type: 'string' },
    summary: { type: 'string', description: '6-10 sentences: the core idea of this design' },
    learning_systems: { type: 'array', items: { type: 'object', properties: {
      name: { type: 'string' }, timescale: { type: 'string' }, what_it_learns: { type: 'string' },
      where_stored: { type: 'string' }, method: { type: 'string' }, first_stage: { type: 'string' }, how_verified: { type: 'string' },
    }, required: ['name', 'timescale', 'what_it_learns', 'where_stored', 'method', 'first_stage', 'how_verified'] } },
    weights_vs_memory_rule: { type: 'string' },
    sleep_cycle: { type: 'array', items: { type: 'object', properties: {
      step: { type: 'string' }, what_happens: { type: 'string' }, time_budget: { type: 'string' }, if_it_fails: { type: 'string' },
    }, required: ['step', 'what_happens', 'time_budget', 'if_it_fails'] } },
    stages: { type: 'array', items: { type: 'object', properties: {
      stage: { type: 'string' }, model_and_hardware: { type: 'string' }, entry_gate: { type: 'string' },
      unlocks: { type: 'string' }, plasticity: { type: 'string' }, user_role: { type: 'string' },
    }, required: ['stage', 'model_and_hardware', 'entry_gate', 'unlocks', 'plasticity', 'user_role'] } },
    subregions: { type: 'string', description: 'sub-units at birth vs later, local competition, how specialists grow and get pruned, deployment packing' },
    stack: { type: 'string', description: 'serving, training, eval, sandbox and notification tools with versions and key flags; what replaces Ollama' },
    autonomy_and_initiative: { type: 'string' },
    learning_sources: { type: 'string', description: 'conversations, practice/play, offline reading, web: how each feeds memory, skills and weights, with safety' },
    caregiver_experience: { type: 'string', description: 'what the user does day to day; face UI tools; morning digest; growth chart' },
    identity_and_naming: { type: 'string', description: 'self-naming milestone, personality stability, continuity across growth spurts' },
    safety_and_oversight: { type: 'array', items: { type: 'object', properties: { risk: { type: 'string' }, control: { type: 'string' } }, required: ['risk', 'control'] } },
    experiments: { type: 'array', items: { type: 'object', properties: { name: { type: 'string' }, question: { type: 'string' }, method: { type: 'string' } }, required: ['name', 'question', 'method'] } },
    build_order: { type: 'string', description: 'how the milestone plan should change and what to build first' },
    verification: { type: 'string', description: 'how to test it in a cloud container without GPU/Docker daemon, and on the real PC' },
    honest_limits: { type: 'array', items: { type: 'string' } },
    biggest_risks: { type: 'array', items: { type: 'string' } },
  },
  required: ['lens', 'summary', 'learning_systems', 'weights_vs_memory_rule', 'sleep_cycle', 'stages', 'subregions', 'stack', 'autonomy_and_initiative', 'learning_sources', 'caregiver_experience', 'identity_and_naming', 'safety_and_oversight', 'experiments', 'build_order', 'verification', 'honest_limits', 'biggest_risks'],
}

phase('Design')
const designs = await parallel(LENSES.map((l) => () => agent(
  CONTEXT + '\n\n' + DIGEST + '\n\n' + RULES + '\n\nYOUR LENS: ' + l.title + '\n' + l.focus +
    '\n\nTASK: Produce a complete, buildable design for how SelfLearning learns and grows up (including the sub-region system), integrated with the existing architecture in the plan file. Respect every user decision and the research facts above; where you depart from a research recommendation, say why. Size everything for a 12GB GPU first and say what improves at 16GB and after a 24GB upgrade.',
  { label: 'design:' + l.id, phase: 'Design', schema: DESIGN_SCHEMA },
)))

const ok = designs.filter(Boolean)
if (ok.length < LENSES.length) log('WARNING: only ' + ok.length + ' of ' + LENSES.length + ' designs completed')
return { designs: ok }
