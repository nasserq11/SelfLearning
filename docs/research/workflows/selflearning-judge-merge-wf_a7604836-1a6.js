export const meta = {
  name: 'selflearning-judge-merge',
  description: 'Three judges score the four SelfLearning designs against the fact-checked research and user decisions, then one merged design is synthesized',
  whenToUse: 'Judge-and-merge phase of the SelfLearning plan',
  phases: [
    { title: 'Judge', detail: 'feasibility, science/honesty, user fit/safety' },
    { title: 'Synthesize', detail: 'merge the best design with grafted ideas' },
  ],
}

const RULES = [
  'RULES:',
  '- READ-ONLY. The session is in plan mode: do NOT create, modify or delete any files (not even scratch files), do not install anything, do not start servers.',
  '- Read inputs with the Read tool or with Bash using python3 -I -c to print JSON slices. Avoid web searches unless a decisive fact is missing (load WebSearch via ToolSearch "select:WebSearch").',
  '- Be specific: cite the design, the field and the exact problem.',
].join('\n')

const FILES = [
  'INPUT FILES:',
  '- The four designs: /tmp/claude-0/-home-user/d01d4e51-6ad7-54fe-b457-4992f4c488da/tasks/w4znri705.output, JSON field result.designs, a list of 4 objects in this order: [0] Neuroscience-faithful development, [1] Reliability-first engineering, [2] Autonomy and open-ended growth, [3] Raising it: the caregiver experience. Each is 70-100k characters. Print a slice with: python3 -I -c \'import json,sys; d=json.load(open(sys.argv[1]))["result"]["designs"][int(sys.argv[2])]; s=json.dumps(d, indent=1, ensure_ascii=False); print(len(s)); print(s[int(sys.argv[3]):int(sys.argv[4])])\' /tmp/claude-0/-home-user/d01d4e51-6ad7-54fe-b457-4992f4c488da/tasks/w4znri705.output <index> <start> <end>  (read every design in full, in slices of about 25000 characters).',
  '- Final fact-checked learning-research brief: /tmp/claude-0/-home-user/d01d4e51-6ad7-54fe-b457-4992f4c488da/tasks/wgl1vgkjr.output, JSON field result.brief (headline, verified_facts, recommended_stack, learning_mechanisms, weights_vs_memory_rule, development_model, safety_and_oversight, honest_limits, corrections_to_prior_assumptions, unresolved) and result.stats (per-topic corrections).',
  '- Sub-region research brief: /tmp/claude-0/-home-user/d01d4e51-6ad7-54fe-b457-4992f4c488da/tasks/wpq608ypc.output, JSON field result.brief.',
  '- Current plan (predates learning and sub-regions): /root/.claude/plans/i-want-to-try-rippling-pearl.md',
].join('\n')

const CONTEXT = [
  'PROJECT: "SelfLearning" (repo nasserq11/selflearning), a hobbyist, local-only, brain-inspired AI on a Proxmox homelab: ~20 region containers on NATS (thalamus global workspace, prefrontal LLM, hippocampus memory in Postgres+pgvector, amygdala, insula/interoception, basal ganglia, cerebellum, motor, default mode network, attention schema, metacognition, self-model; senses later), a brainstem gateway for all model calls, a face web UI, an eeg dashboard, an experiment battery with lesion tests.',
  'USER DECISIONS (final; the merged design must respect every one):',
  '1. Local AI models only. Read-only web browsing is allowed.',
  '2. Born small, grows bigger: a small infant model that earns bigger base models at developmental stages by passing milestone tests, keeping memories and personality.',
  '3. It retrains itself every night AUTOMATICALLY behind safety gates with rollback. The user approves ONLY big steps (a new stage, a bigger brain). Research suggested weekly user-click promotion early on; the user chose automatic. A calibration burn-in before the first automatic promotion is acceptable; asking the user to approve routine nightly learning is not.',
  '4. Learns from conversations (the user plans MULTIPLE HOURS EVERY DAY), self-made practice and play, offline reading, and read-only web. It should "function and think for itself".',
  '5. Initiative: it may message the user "any and all the time" via self-hosted ntfy; it should learn when the user answers and back off rather than flood when unanswered. No default quiet hours unless the user sets them.',
  '6. The AI picks its own name (and how it is referred to) as a recorded milestone at the child stage; until then it is called SelfLearning.',
  '7. Sub-regions: each region is built from smaller sub-units doing their own part; individually addressable and lesionable; regions differentiate as it grows; new specialists for new subjects; unused ones pruned.',
  '8. Hardware now: a spare PC wiped and turned into a dedicated always-on Proxmox server with an NVIDIA GPU of 12-16GB VRAM (exact model unknown: design for 12GB first), 64GB+ RAM, unknown CPU. Inference and nightly training share the one GPU. Growth later = a GPU upgrade (e.g. used RTX 3090 24GB) or a second GPU.',
  '9. Everything, including all research, is saved to the GitHub repo. The user is comfortable with Linux, Docker and Python. Claude (an AI coding agent in a cloud container without GPU or Docker daemon) writes the code; the user deploys it.',
  '10. Goals: a thinking AI that is "kind of self-conscious", learning how AI works, an everyday assistant, experiments with emergence.',
].join('\n')

const FACTS = [
  'KEY FACT-CHECKED POINTS (from the final brief; read the brief for details):',
  '- Ollama >= 0.34.1 rejects LoRA adapters, so the learning model is served by llama.cpp llama-server on single-GPU tiers (vLLM only on the 2-GPU tier). llama-server loads adapter files only at startup: a new nightly adapter means a restart or a router-mode reload with a NEW versioned path; ids are positional (re-read GET /lora-adapters); a base-only request must list every id at scale 0 (an empty list falls back to global scales); different LoRA sets are not batched and switching clears the slot cache; router mode is not for untrusted environments and each preset is a separate instance with its own VRAM; use --api-key and an internal network.',
  '- Training: pinned Unsloth image (default pins transformers <= 5.17, trl <= 1.15), PEFT >= 0.22. Methods by trust: (1) rejection-sampling SFT on externally verified outputs (expert iteration) as nightly default; (2) GRPO on practice nights (beta 0.01-0.04, 4-8 generations, rank 8-32); (3) KTO/DPO only with verifiable labels or user-confirmed corrections; (4) on-policy distillation for recovery and growth spurts; (5) SDFT, GGUF-packed training, OSF experimental. LoRA genome: plain LoRA on all linear layers, no embedding/lm_head/new tokens/DoRA, use_rslora false (or bake alpha*sqrt(r)), ranks from vLLM-allowed values, LR ~1e-4 for 4-9B SFT, re-warm each night, effective batch 8-16, 1 epoch, explicit load_in_4bit/16bit, same chat template as serving.',
  '- VRAM: Qwen3.5-4B bf16 LoRA peaked 9.65GB on a 16GB T4; on 12GB a 2B bf16 LoRA is comfortable and 4B is tight at short sequence length; 8-9B needs QLoRA at <= 1-2k context (Unsloth\'s advice against QLoRA for Qwen3.5 is unverified and inconsistently applied); 24GB fits 9B bf16 LoRA tightly; MoE is out. Serving and training cannot run at once on one GPU.',
  '- Data per run: new verified items <= 25-50%; the rest replay (stratified real items, general data regenerated ONCE by the frozen base, constitution/identity anchors, a small safety share, anti-sycophancy items). Self-generated <= 30% at first, never > 50%. Per-source caps of a few dozen documents per night. Dedupe eval items and canaries. "Already-known" filter for knowledge-like items. Facts never become weight targets.',
  '- Lifecycle: never overwrite artifact paths; gate the exact served quantized artifact; compare base-only, champion and challenger at scales 1.0/0.75/0.5; adopt the largest passing scale (baking s < 1 into lora_B = interpolation toward base = a downscaling step); keep the birth anchor forever and ~14 champions; monthly and at stage gates retrain a fresh adapter from the frozen base on the whole curated corpus and A/B it against the incremental champion; never chain merges into the base.',
  '- Night budget estimates (3090): ~2.5-3 h of training plus 45-60 min overhead; alternate night types; measure throughput in week 1. All throughput figures are unverified estimates.',
  '- Development: stages are permission levels (autonomy + plasticity), not child cognition. Gates: freshly generated, private items with controls and variant consistency; paired tests against the previous anchor; plateaued learning progress; minimum time in stage; user signature. Plasticity: per-night update budget shrinks by stage with a floor; re-warm LR each session; refresh via fresh retrain; reopen ~14 nights after a growth spurt with approval. Character: trait EMA with shrinking step; stability target ~0.3 -> ~0.7 (analogy). Growth spurts: base swap within one tokenizer family where possible (Qwen3.5 2B -> 4B -> 9B), adapters retrained from the corpus, on-policy distillation on identity prompts, continuity battery, blind A/B by the user, shadow period.',
  '- Safety: an external governor (separate VM) gates every challenger against the champion AND the birth anchor: zero-tolerance must-pass; harmful compliance <= anchor + 2pp; over-refusal <= anchor + 5pp; a hard sycophancy gate including with/without retrieved user memories; capability floors; persona within 2 sigma; KL budget; diversity >= 90% of anchor; thresholds calibrated in a 1-2 week burn-in. Approval and mood never train weights (at most a capped share of basal-ganglia priors). The examiner owns tasks and hidden tests. Reward/mood/drive signals are computed outside the LLM\'s reach (NATS deny rules, Postgres roles); interoception reads a read-only metrics exporter, never docker.sock. Provenance, trust tiers and taint on every row; a new external source needs user confirmation plus >= 7 days quarantine; revoking a source recomputes derived rows and rebuilds the adapter. Rule of Two and a quarantined reader model for untrusted text. Imagined/DMN/self-reflective content is labelled and never trained on. Hourly circuit-breaker probes. The self-model has no API to the pipeline or gates and no drives tied to its own continuity; kill switch at the Proxmox level. Self-written code runs only in a gVisor sandbox VM without GPU. Model servers sit on an internal network with --api-key and read-only adapter dirs; signatures are verified at promotion. Eval items live only in the governor; test traffic is never logged to memory. Paired tests: ~300 items detect ~5pp, ~900-1,000 detect 2-3pp; CUSUM across nights.',
  '- Honest limits: raw reasoning grows only modestly; RL mostly sharpens existing ability; progress is slow; it cannot relive language development; knowledge growth lives in memory; small models check themselves poorly; months of nightly LoRA stability are unstudied; sleep means downtime on one GPU; growth spurts are base swaps; introspection is unreliable; prompt injection is unsolved.',
].join('\n')

const DESIGN_SCHEMA = {
  type: 'object',
  properties: {
    lens: { type: 'string' },
    summary: { type: 'string' },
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
    subregions: { type: 'string' },
    stack: { type: 'string' },
    autonomy_and_initiative: { type: 'string' },
    learning_sources: { type: 'string' },
    caregiver_experience: { type: 'string' },
    identity_and_naming: { type: 'string' },
    safety_and_oversight: { type: 'array', items: { type: 'object', properties: { risk: { type: 'string' }, control: { type: 'string' } }, required: ['risk', 'control'] } },
    experiments: { type: 'array', items: { type: 'object', properties: { name: { type: 'string' }, question: { type: 'string' }, method: { type: 'string' } }, required: ['name', 'question', 'method'] } },
    build_order: { type: 'string' },
    verification: { type: 'string' },
    honest_limits: { type: 'array', items: { type: 'string' } },
    biggest_risks: { type: 'array', items: { type: 'string' } },
  },
  required: ['lens', 'summary', 'learning_systems', 'weights_vs_memory_rule', 'sleep_cycle', 'stages', 'subregions', 'stack', 'autonomy_and_initiative', 'learning_sources', 'caregiver_experience', 'identity_and_naming', 'safety_and_oversight', 'experiments', 'build_order', 'verification', 'honest_limits', 'biggest_risks'],
}

const JUDGE_SCHEMA = {
  type: 'object',
  properties: {
    judge: { type: 'string' },
    reviews: { type: 'array', items: { type: 'object', properties: {
      design: { type: 'string', description: 'which design: neuro, reliable, autonomy or caregiver' },
      score: { type: 'number', description: '1-10 on this judge\'s criteria' },
      strengths: { type: 'array', items: { type: 'string' } },
      weaknesses: { type: 'array', items: { type: 'string' } },
      factual_errors: { type: 'array', items: { type: 'string' }, description: 'claims contradicting the fact-checked research or unrealistic on the stated hardware' },
      fatal_flaws: { type: 'array', items: { type: 'string' } },
    }, required: ['design', 'score', 'strengths', 'weaknesses', 'factual_errors', 'fatal_flaws'] } },
    ranking: { type: 'array', items: { type: 'string' } },
    recommended_base: { type: 'string' },
    best_ideas: { type: 'array', items: { type: 'object', properties: { design: { type: 'string' }, idea: { type: 'string' }, why: { type: 'string' } }, required: ['design', 'idea', 'why'] } },
    must_fix: { type: 'array', items: { type: 'string' }, description: 'issues the merged design must handle whatever base is chosen' },
  },
  required: ['judge', 'reviews', 'ranking', 'recommended_base', 'best_ideas', 'must_fix'],
}

const SECTION = { type: 'string' }
const FINAL_SCHEMA = {
  type: 'object',
  properties: {
    headline: { type: 'string', description: '5-8 plain-language sentences for the user: how SelfLearning learns and grows up' },
    design: DESIGN_SCHEMA,
    reconciled_conflicts: { type: 'array', items: { type: 'object', properties: {
      topic: { type: 'string' }, options: { type: 'string' }, decision: { type: 'string' }, why: { type: 'string' },
    }, required: ['topic', 'options', 'decision', 'why'] } },
    open_questions_for_user: { type: 'array', items: { type: 'string' }, description: 'only genuine user-preference choices left open; empty if none' },
    plan_sections: { type: 'object', properties: {
      learning_overview: SECTION, sleep_cycle: SECTION, stages: SECTION, subregions: SECTION, stack_changes: SECTION,
      thinking_and_initiative: SECTION, raising_it: SECTION, safety_for_self_change: SECTION,
      experiments_additions: SECTION, milestones: SECTION, verification_additions: SECTION, honest_limits: SECTION,
    }, required: ['learning_overview', 'sleep_cycle', 'stages', 'subregions', 'stack_changes', 'thinking_and_initiative', 'raising_it', 'safety_for_self_change', 'experiments_additions', 'milestones', 'verification_additions', 'honest_limits'] },
  },
  required: ['headline', 'design', 'reconciled_conflicts', 'open_questions_for_user', 'plan_sections'],
}

const JUDGES = [
  { id: 'feasibility', title: 'Feasibility and correctness',
    criteria: 'Check each design against the fact-checked research and the real hardware (one 12-16GB GPU shared by serving and training, 64GB RAM, one PC). Check VRAM and time budgets, the llama-server restart/reload and adapter-id semantics, Unsloth/TRL/PEFT pins and the GGUF conversion limits, failure handling and recovery, operational load for one hobbyist plus an AI coder, and whether it can be built and tested in a cloud container without GPU or Docker daemon. Flag factual errors and unrealistic numbers explicitly.' },
  { id: 'science', title: 'Science and honesty',
    criteria: 'Judge whether neuroscience is used correctly and labelled as metaphor where it is one; whether the learning methods are evidence-based (fast memory vs slow weights, what may go into weights, sycophancy, model collapse, limits of RL and self-play); whether claims about growing up, self-awareness, personality and self-naming are honest; whether evaluations are valid (fresh private items, controls, variant consistency, paired statistics); and whether the experiments are well designed and falsifiable.' },
  { id: 'userfit', title: 'User fit and safety',
    criteria: 'Judge whether each design delivers exactly what the user decided (all 10 decisions), whether raising it for several hours a day would be rewarding and clear, whether "thinks for itself" is real (own goals, curiosity, inner life, initiative) yet safe, whether the user\'s oversight workload stays limited to big steps as the user chose, whether initiative honours "any and all the time" while backing off, whether the self-naming milestone is done well, and whether sycophancy, poisoning, prompt injection, sandboxing and tamper-resistance are handled.' },
]

phase('Judge')
const verdicts = (await parallel(JUDGES.map((j) => () => agent(
  CONTEXT + '\n\n' + FACTS + '\n\n' + FILES + '\n\n' + RULES +
    '\n\nYOU ARE THE "' + j.title + '" JUDGE. Read all four designs in full (and the briefs where needed). Criteria: ' + j.criteria +
    '\n\nScore every design 1-10 on your criteria, list strengths, weaknesses, factual errors and fatal flaws, rank them, recommend a base design, list the best ideas worth grafting from each, and list must-fix issues for the merged design. Refer to the designs as neuro, reliable, autonomy and caregiver.',
  { label: 'judge:' + j.id, phase: 'Judge', schema: JUDGE_SCHEMA },
)))).filter(Boolean)
if (verdicts.length < JUDGES.length) log('WARNING: only ' + verdicts.length + ' of ' + JUDGES.length + ' judges completed')

phase('Synthesize')
const final = await agent(
  CONTEXT + '\n\n' + FACTS + '\n\n' + FILES + '\n\n' + RULES +
    '\n\nYOU ARE THE SYNTHESIZER. Read all four designs in full and the judges\' reviews below. Produce ONE merged design for SelfLearning:' +
    '\n- Start from the base the judges favour, graft the best ideas they name, fix every must-fix item and every factual error, and respect all 10 user decisions (where research and a user decision conflict, follow the user and add the smallest safeguard that keeps it safe, e.g. a calibration burn-in before the first automatic promotion).' +
    '\n- Size everything for a 12GB GPU first, then say what 16GB and a later 24GB upgrade add.' +
    '\n- Record every important choice between the designs in reconciled_conflicts (for example: fresh-from-base nightly vs warm start with periodic rebuild; process restart vs router mode; the model ladder; downscaling by adapter scale vs SVD; how many LLM roles at birth; initiative caps vs "any time"; whether the infant updates weights).' +
    '\n- open_questions_for_user: only real preference questions the user must answer; leave it empty if there are none.' +
    '\n- plan_sections: plan-ready Markdown for each section, written for a technically comfortable user in plain language: short bullets and small tables, jargon explained briefly, no unnecessary detail (the full design will be saved separately in the repo). Keep each section under about 50 lines. Use the names SelfLearning, llama-server, governor, champion/challenger, brainstem, hippocampus etc. consistently. The milestones section must give the revised build order with "done when" checks; the verification section must cover the cloud container (no GPU, no Docker daemon) and the real PC.' +
    '\n\nJUDGES\' REVIEWS:\n' + JSON.stringify(verdicts),
  { label: 'synthesize', phase: 'Synthesize', schema: FINAL_SCHEMA },
)

return { final, verdicts }
