# Researcher report: Self-improvement, skill libraries and curiosity-driven curricula that work with small local models (1B-30B), for Gestalt's "learn and grow up" requirement

## topic

Self-improvement, skill libraries and curiosity-driven curricula that work with small local models (1B-30B), for Gestalt's "learn and grow up" requirement

## summary

Research limits first: the web-search quota for this turn ran out on the first query. The proxy also blocked arxiv.org, huggingface.co, download.kiwix.org, gutenberg.org and most docs sites, so the primary sources here are GitHub READMEs and code (via raw.githubusercontent.com) and PyPI metadata. Paper numbers I could not reach are marked as memory, and the ZIM sizes are unverified. The findings: self-improvement with verifiable rewards does work on 3B-14B open models. On broad benchmarks the published gains are modest: self-play adds about +3 to +13 average points (Absolute Zero, R-Zero). Gains are larger on narrow tasks, grow with model size and depend on model family (Qwen gains far more than Llama). They level off after 2-3 self-play rounds, and they were reached on 2 to 64 datacenter GPUs. Rewarding the model with its own judgment (majority vote or self-judging) helps early but then collapses through reward hacking unless it is anchored by ground truth, kept to tasks of medium difficulty and stopped early. Reinforcement learning with verifiable rewards (RLVR) mostly sharpens skills the base model already has: at large k, base models beat RL-trained ones on pass@k. So "growing up" in knowledge has to come from reading, memory and stored skills, not from RL alone. The cheapest learning that works with small models happens in memory, not in weights: executable skills admitted only after tests pass (Voyager, ASI, SkillWeaver), and curated lesson lists (Reflexion, Generative Agents, ACE). An external verifier must stay in the loop, because small models are poor at checking their own work. To pick practice tasks, use learning progress (the change in success rate between an older and a recent window, plus a fixed share of random exploration) together with difficulty targeting (keep tasks the model solves about 20-80% of the time). Feed this from procedural task generators (Reasoning Gym 0.1.25, Absolute-Zero-style Python tasks) and offline checkers (Math-Verify 0.9.0, SandboxFusion). Loops that fit nightly on one 24 GB GPU: memory consolidation and skill induction; generating and checking practice tasks; LoRA fine-tuning on the model's own checked answers for 4B-14B models; and a few hundred LoRA GRPO (RL) steps on models of 4B or less, or 8B at short context. Full two-model self-play, tree-search self-training, and RL on 14B+ models need several GPUs.

## findings

### 1. Self-play with a Python executor as verifier (Absolute Zero, 2025) improves small open models with zero curated data, but gains depend on model size and family,...

- **claim:** Self-play with a Python executor as verifier (Absolute Zero, 2025) improves small open models with zero curated data, but gains depend on model size and family, and the published runs needed 2-8 x 80 GB GPUs.

**evidence:**

AZR README: the model PROPOSES deduction, abduction and induction tasks that are validated by Python execution and scored with a 'learnability reward', then SOLVES them, again verified by execution. Total-average results: Llama3.1-8B 16.0->19.2 (+3.2); Qwen2.5-3B-Coder 35.0->40.7 (+5.7); Qwen2.5-7B-Coder 40.2->50.4 (+10.2); Qwen2.5-14B-Coder 40.1->53.3 (+13.2). Hardware: '3b models need 2 X 80gb GPUs, 7/8b models need 4 X 80gb, 14b requires 8 X 80gb'. The README warns its Python executor 'is very raw... not secure'; a SandboxFusion executor has been supported since 2025-06-30. In reward_managers.py the proposer reward is (1 - solver_acc) if acc > 0 else 0, and an optional 'non_extremes' filter keeps only tasks with 0 < acc < 1.


**sources:**

- https://github.com/LeapLabTHU/Absolute-Zero-Reasoner
- https://raw.githubusercontent.com/LeapLabTHU/Absolute-Zero-Reasoner/master/README.md
- https://github.com/LeapLabTHU/Absolute-Zero-Reasoner/blob/master/absolute_zero_reasoner/rewards/reward_managers.py
- https://arxiv.org/abs/2505.03335

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 2. Challenger-solver co-evolution from zero data (R-Zero, ICLR 2026) gives +4 to +8 average points on 3B-8B base models but levels off after about 2-3 rounds. The ...

- **claim:** Challenger-solver co-evolution from zero data (R-Zero, ICLR 2026) gives +4 to +8 average points on 3B-8B base models but levels off after about 2-3 rounds. The authors later added human-data guidance to fix this. Zero-sum game self-play (SPIRAL) was also run on 8 x H100.

**evidence:**

R-Zero README: Qwen3-4B-Base overall average 27.10 -> 34.92 (round 2) / 34.64 (round 3), MATH average 42.58 -> 49.07. Qwen3-8B-Base 34.49 -> 38.73. OctoThinker-3B 12.27 -> 15.67. OctoThinker-8B 16.81 -> 26.88. 'All our experiments were conducted on an 8-GPU server.' A 2025-12-18 update says they 'solve the problem about iteration scaling by introduce human data guide (R-Few)'. Challenger reward in caller_penalty.py: min(p, 1-p) minus a repetition penalty (the share of the batch in its BLEU-distance cluster), and -1 for an invalid question, where p is how often the solver's samples agree with the majority answer. Evaluation re-checks answers with an OpenAI key (evaluation only). SPIRAL README: self-play on zero-sum text games (Kuhn Poker) for 400 policy iterations, 'tested on an 8xH100 GPU setup'.


**sources:**

- https://github.com/Chengsong-Huang/R-Zero
- https://github.com/Chengsong-Huang/R-Zero/blob/main/examples/reward_function/caller_penalty.py
- https://arxiv.org/abs/2508.05004
- https://arxiv.org/abs/2512.02472
- https://github.com/spiral-rl/spiral

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 3. RL rewarded only by the model's own judgment (majority vote, or the model judging itself) gives early gains and then collapses through reward hacking. The paper...

- **claim:** RL rewarded only by the model's own judgment (majority vote, or the model judging itself) gives early gains and then collapses through reward hacking. The papers' mitigations are difficulty bounds, a ground-truth warm-up, curricula and early stopping. Self-rewarding at about 7B accumulates bias.

**evidence:**

SRT project page (CMU/KAIST): 'prolonged RL with self-reward leads to reward hacking... sudden performance collapse'. The model learns to give 'consistent but incorrect answers'. On Reasoning Gym, Qwen3-4B-Base climbed to harder levels without labels, but only after an RL warm-up with ground truth from the previous level. Runs used 8 x H200. SeRL README: majority-vote self-reward; '--reward_difficulty_bounds 0.2 0.8 ... Recommended to enable to mitigate reward hacking' (Llama-3.2-3B-Instruct and Qwen2.5-7B-Instruct on 8 x A6000). TTRL README: about +211% pass@1 on AIME 2024 for Qwen2.5-Math-7B using unlabeled test data. Its 2026 follow-up (URLVR, ICLR 2026) says unsupervised RLVR is 'particularly well suited for test-time training and quantifying model priors'. CREAM README: self-rewarding at 7B level suffers 'rewarding bias and overconfident preference labeling', which they counter with Kendall-tau consistency between rounds. (Memory: the original Self-Rewarding LMs paper used Llama-2-70B over 3 rounds of DPO.)


**sources:**

- https://raw.githubusercontent.com/self-rewarding-llm-training/self-rewarding-llm-training.github.io/main/index.html
- https://github.com/tajwarfahim/srt
- https://github.com/wantbook-book/SeRL
- https://github.com/PRIME-RL/TTRL
- https://github.com/Raibows/CREAM
- https://arxiv.org/abs/2401.10020

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 4. RLVR on small models mostly sharpens what the base model can already do; it does not add new capability. Gains on Qwen math models can partly come from activati...

- **claim:** RLVR on small models mostly sharpens what the base model can already do; it does not add new capability. Gains on Qwen math models can partly come from activating patterns already learned in pretraining, so public benchmarks and a single model family are unreliable for judging a self-learning brain.

**evidence:**

limit-of-RLVR README (Tsinghua, 2025): 'RL-trained models perform worse than base models in pass@k at large k'; 'RL boosts sampling efficiency but reduces the reasoning capacity boundary'; 'RLVR and distillation are fundamentally different'. The Spurious Rewards repo trains Qwen2.5-Math-7B with random (random0.5), format-only and incorrect-label rewards (memory: random reward gave about +21 points on MATH-500 versus about +29 for ground truth, with no such effect on Llama3/OLMo2). One-Shot RLVR (NeurIPS 2025) trains with a single example (memory: Qwen2.5-Math-1.5B MATH500 36.0 -> 73.6). In AZR and R-Zero tables, Llama/OctoThinker gain far less than Qwen. Counterpoint (memory, unverified): NVIDIA ProRL argues very long RL can widen the boundary for a 1.5B model, at large compute.


**sources:**

- https://github.com/LeapLabTHU/limit-of-RLVR
- https://arxiv.org/abs/2504.13837
- https://github.com/ruixin31/Spurious_Rewards
- https://arxiv.org/abs/2506.10947
- https://github.com/ypwang61/One-Shot-RLVR
- https://arxiv.org/abs/2504.20571

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** medium

### 5. Expert iteration (STaR, rejection-sampling fine-tuning, ReST-EM: sample answers, keep only verified ones, fine-tune) is the cheapest robust weight-level loop. F...

- **claim:** Expert iteration (STaR, rejection-sampling fine-tuning, ReST-EM: sample answers, keep only verified ones, fine-tune) is the cheapest robust weight-level loop. Fine-tuning on outside human solutions can hurt, and training on the model's own data (accumulated with real data, under LoRA) forgets less and avoids collapse.

**evidence:**

Memory: STaR (GPT-J 6B) loops generate rationale -> keep correct ones -> fine-tune, with 'rationalization' (an answer hint) for failures, and reached about 72.5% on CommonsenseQA, comparable to a 30x larger fine-tuned GPT-3. ReST-EM (PaLM-2) fine-tunes the base model on filtered samples each round; most gains come in rounds 1-3, then it overfits. Havrilla et al. 2024: expert iteration matched or beat PPO for reasoning on Llama-2 7B/13B. Primary: the SimpleRL README table shows SFT on 8K human MATH solutions lowered Qwen2.5-Math-7B's average from 30.2 to 26.5, while RL on the same questions raised it to 48.8. Memory: 'RL's Razor' (2025): forgetting tracks the KL divergence from the base model, so on-policy RL forgets less than SFT. 'LoRA Learns Less and Forgets Less' (2024). 'LoRA Without Regret' (Thinking Machines, 2025): LoRA, even rank 1, matches full fine-tuning for RL. Model collapse when training recursively on own outputs (Shumailov et al. 2024) is avoided by accumulating rather than replacing data (Gerstgrasser et al. 2024).


**sources:**

- https://github.com/ezelikman/STaR
- https://arxiv.org/abs/2203.14465
- https://arxiv.org/abs/2312.06585
- https://arxiv.org/abs/2403.04642
- https://github.com/hkust-nlp/simpleRL-reason
- https://arxiv.org/abs/2509.04259
- https://arxiv.org/abs/2405.09673
- https://doi.org/10.1038/s41586-024-07566-y
- https://arxiv.org/abs/2404.01413

- **source_quality:** memory
- **load_bearing:** True
- **confidence:** medium

### 6. LoRA GRPO is feasible on a single 16 GB-class GPU for models of about 4B or less. 20B RL is toy-scale. Below about 1B, models may fail to learn reasoning at all...

- **claim:** LoRA GRPO is feasible on a single 16 GB-class GPU for models of about 4B or less. 20B RL is toy-scale. Below about 1B, models may fail to learn reasoning at all.

**evidence:**

Unsloth Qwen3-4B GRPO notebook on a free Tesla T4 (14.74 GB): 16-bit LoRA r=32 (66,060,288 trainable params = 1.62%), vLLM fast_inference, gpu_memory_utilization 0.9, max_seq_length 2048, num_generations 4, max_steps 100, train_runtime 10,607.7 s (about 2.9 h). Unsloth gpt-oss-20B GRPO notebook on T4: 4-bit, LoRA r=4 (1,990,656 params = 0.01%), max_seq_length 768, num_generations 2, 100 steps = 46,507 s (about 12.9 h). It explicitly counters reward hacking ('cheating, caching, laziness'). TinyZero: 'Single GPU works for model <= 1.5B. For Qwen2.5-0.5B base, we know it fails to learn reasoning'; 3B+ on 2 GPUs 'develops sophisticated reasoning'. TRL 1.19.0 (PyPI, 2026-11-25) GRPOTrainer: vLLM colocate mode is the default, server mode puts rollouts on a separate GPU, beta=0.0 by default (no KL term), loss types include dapo and dr_grpo, and tool-calling turns are supported. Unsloth's late-2026 README lists GRPO/GSPO notebooks for Qwen3/Qwen3.5 4B, Gemma 4 E2B, LFM2.5 1.2B and gpt-oss 20B.


**sources:**

- https://github.com/unslothai/notebooks/blob/main/nb/Qwen3_(4B)-GRPO.ipynb
- https://github.com/unslothai/notebooks/blob/main/nb/gpt-oss-(20B)-GRPO.ipynb
- https://github.com/unslothai/unsloth
- https://github.com/Jiayi-Pan/TinyZero
- https://github.com/huggingface/trl/blob/main/docs/source/grpo_trainer.md
- https://pypi.org/project/trl/

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 7. Published self-improvement runs use 10-60x the compute of one RTX 3090, so a homelab night is a small fraction of one paper run. Plan for slow progress over wee...

- **claim:** Published self-improvement runs use 10-60x the compute of one RTX 3090, so a homelab night is a small fraction of one paper run. Plan for slow progress over weeks, and treat the inference model as unavailable during training.

**evidence:**

Primary compute figures: SimpleRL-Zero used 4 nodes x 8 A100/H100 for about 1.5 days (120 steps; minimum 6 x 80 GB). AZR 2-8 x 80 GB. R-Zero 8 GPUs. SRT 8 x H200. SeRL 8 x A6000. SPIRAL 8 x H100. rStar-Math training defaults to 8 x MI300X. rStar2-Agent-14B: 64 x MI300X, 510 RL steps over one week. Reasoning Gym training defaults to a 4-GPU node, 2 GPUs at minimum (one for vLLM rollouts). Memory: memory bandwidth is RTX 3090 936 GB/s, H100 SXM about 3.35 TB/s, T4 320 GB/s, RTX 5060 Ti about 448 GB/s. My own estimate from the T4 notebook: about 1-1.5 h per 100 small-batch GRPO steps for a 4B model on a 3090, so a few hundred steps per night. Deployment: Ollama cannot train. Its current Modelfile reference table omits ADAPTER, although parser.go on main still accepts 'adapter'.


**sources:**

- https://github.com/hkust-nlp/simpleRL-reason
- https://github.com/tajwarfahim/srt
- https://github.com/wantbook-book/SeRL
- https://github.com/microsoft/rStar
- https://raw.githubusercontent.com/microsoft/rStar/rStar-math/README.md
- https://github.com/open-thought/reasoning-gym/blob/main/training/README.md
- https://github.com/ollama/ollama/blob/main/docs/modelfile.mdx
- https://github.com/ollama/ollama/blob/main/parser/parser.go

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** medium

### 8. In working lifelong-learning agents, skills are stored as executable code with an LLM-written description, retrieved by embedding similarity, verified by execut...

- **claim:** In working lifelong-learning agents, skills are stored as executable code with an LLM-written description, retrieved by embedding similarity, verified by execution and tests before admission, and composed by calling other skills.

**evidence:**

Voyager README and code: automatic curriculum, a skill library of executable code, and iterative prompting with environment feedback, execution errors and self-verification. GPT-4 is the action, curriculum and critic model; GPT-3.5 writes skill descriptions. Skills are stored as code plus description in Chroma with OpenAI embeddings; skill_manager_retrieval_top_k=5; action_agent_task_max_retries=4. Results: 3.3x more unique items, 2.3x longer distances, tech-tree milestones up to 15.3x faster, and the skill library transfers to a new world. ASI README: induced skills get generated test cases run by run_tests.sh. 'If all test cases succeed, the induced actions are valid and added to the action space. Otherwise, the newly induced actions are discarded.' SkillWeaver: practice is distilled into APIs, giving relative gains of +31.8% on WebArena and +39.8% on live sites; APIs from strong agents improve weaker agents by up to 54.3%. AWM: abstracted workflows induced offline or online (WebArena 35.6%). Agent Skills open format: a folder with SKILL.md (name and description at minimum) plus scripts/, references/ and assets/, loaded on demand.


**sources:**

- https://github.com/MineDojo/Voyager
- https://github.com/MineDojo/Voyager/blob/main/voyager/voyager.py
- https://github.com/MineDojo/Voyager/blob/main/voyager/agents/skill.py
- https://github.com/zorazrw/agent-skill-induction
- https://github.com/OSU-NLP-Group/SkillWeaver
- https://github.com/zorazrw/agent-workflow-memory
- https://github.com/agentskills/agentskills
- https://github.com/anthropics/skills

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 9. The open-model successors that succeeded relied on fine-tuning, hand-seeded primitive skills, a trained critic, or a stronger cloud model to generate tasks. A n...

- **claim:** The open-model successors that succeeded relied on fine-tuning, hand-seeded primitive skills, a trained critic, or a stronger cloud model to generate tasks. A no-cloud Gestalt must replace that generator locally.

**evidence:**

Odyssey (IJCAI 2025): built on Voyager, with 40 primitive plus 183 compositional skills and a LLaMA-3 fine-tuned on 390k+ Minecraft-Wiki QA entries; open weights. WebRL: open Llama-3.1-8B, GLM-4-9B and 70B actors with an ORM-Llama-3.1-8B reward model. Its 'self-evolving online curriculum' generates new tasks from failed ones by calling 'gpt-4o-2024-05-13' (scripts/gen_task.py) and keeps only tasks with critic value between 0.05 and 0.75. (Memory: Llama-3.1-8B went from about 4.8% to 42.4% on WebArena-Lite.)


**sources:**

- https://github.com/zju-vipa/Odyssey
- https://github.com/THUDM/WebRL
- https://github.com/THUDM/WebRL/blob/main/scripts/gen_task.py

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 10. Small models are weak at checking and critiquing their own work. Without external feedback (tests, execution, checkers), self-reflection and self-correction giv...

- **claim:** Small models are weak at checking and critiquing their own work. Without external feedback (tests, execution, checkers), self-reflection and self-correction give little or negative gain, so verification must come from outside.

**evidence:**

Memory: the Reflexion paper calls self-reflection an emergent ability of strong models; StarChat-beta got no HumanEval gain. Voyager's ablation: GPT-3.5 as code generator found several times fewer items (about 5.7x). Huang et al. (ICLR 2024): intrinsic self-correction without oracle feedback does not improve, and can degrade, reasoning. Song et al. 'Mind the Gap' (ICLR 2025): the gap between generating and verifying grows with pretraining compute, so small models self-improve little through self-verification. Primary: CREAM documents self-rewarding bias at 7B scale.


**sources:**

- https://arxiv.org/abs/2303.11366
- https://arxiv.org/abs/2305.16291
- https://arxiv.org/abs/2310.01798
- https://arxiv.org/abs/2412.02674
- https://github.com/Raibows/CREAM

- **source_quality:** memory
- **load_bearing:** True
- **confidence:** medium

### 11. Memory-level 'lessons' work best as bounded, incrementally edited stores with explicit triggers and counters. Full rewrites erode detail ('context collapse'). R...

- **claim:** Memory-level 'lessons' work best as bounded, incrementally edited stores with explicit triggers and counters. Full rewrites erode detail ('context collapse'). Reference parameters exist in code.

**evidence:**

Generative Agents code (scratch.py, retrieve.py, reflect.py): recency_decay=0.99; importance_trigger_max=150 (reflect once accumulated importance uses up this budget); new_retrieve n_count=30 with weights [0.5 recency, 3 relevance, 2 importance]; reflection makes 3 focal points and 5 insights with evidence pointers. Reflexion's AlfWorld runs keep only the last 3 reflections (memory[-3:]). ACE: Generator, Reflector and Curator roles; 'incremental delta updates' with helpful/harmful counters, de-duplication and pruning to avoid 'context collapse' and 'brevity bias'; +10.6% on AppWorld and +8.6% on finance tasks, but run with DeepSeek-V3.1 and an 80,000-token playbook budget. Dynamic Cheatsheet: GPT-4o on Game of 24 went from about 10% to 99% by storing a reusable Python solver; it supports Ollama models. Evidence is from large models; small-model results were not verified.


**sources:**

- https://github.com/joonspk-research/generative_agents/blob/main/reverie/backend_server/persona/memory_structures/scratch.py
- https://github.com/joonspk-research/generative_agents/blob/main/reverie/backend_server/persona/cognitive_modules/retrieve.py
- https://github.com/joonspk-research/generative_agents/blob/main/reverie/backend_server/persona/cognitive_modules/reflect.py
- https://github.com/noahshinn/reflexion/blob/main/alfworld_runs/alfworld_trial.py
- https://github.com/ace-agent/ace
- https://github.com/suzgunmirac/dynamic-cheatsheet

- **source_quality:** primary
- **load_bearing:** False
- **confidence:** medium

### 12. Learning-progress curiosity has simple, code-level implementations ready to reuse: per-goal outcome buffers, learning progress = |recent success - older success...

- **claim:** Learning-progress curiosity has simple, code-level implementations ready to reuse: per-goal outcome buffers, learning progress = |recent success - older success|, sampling in proportion to it with a decaying share of random exploration. MAGELLAN extends this to large language-goal spaces by having the LLM predict its own competence.

**evidence:**

MAGELLAN goal_sampler.py (MIT license): OnlineGoalSampler keeps a deque(maxlen=buffer_size) of returns per goal. sr = mean of the recent half, sr_delayed = mean of the older half, lp = |sr - sr_delayed|. It samples a goal with probability proportional to lp, or uniformly with probability eps, where eps = eps_end + (eps_start - eps_end) * exp(-step/decay). Configs: eps 1.0 -> 0.2, decay 320, buffer_size 100. The MAGELLAN sampler replaces the buffers with competence estimates from a Flan-T5-base LLM to generalize learning progress across about 25k goals, many of them impossible. ACES (flowersteam): autotelic generation of Python programming puzzles; difficulty is a linearly decreasing function of solver success rate; diversity is tracked through LLM-labelled skill descriptors; puzzles came out about 3x harder than existing benchmarks. Memory: Oudeyer, Kaplan & Hafner 2007 (IAC, learning progress as decreasing prediction error per region); Gottlieb & Oudeyer 2018; Colas et al. 2022 survey on autotelic agents.


**sources:**

- https://github.com/flowersteam/MAGELLAN/blob/main/magellan/goal_sampler.py
- https://github.com/flowersteam/MAGELLAN/blob/main/configs/little_zoo/local_gpu_config_online.yaml
- https://github.com/flowersteam/MAGELLAN
- https://github.com/flowersteam/aces
- https://doi.org/10.1109/TEVC.2006.890271
- https://doi.org/10.1038/s41583-018-0078-0
- https://doi.org/10.1613/jair.1.13554

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 13. The 'zone of proximal development' has converged on concrete filters: train on tasks with pass rate strictly between 0 and 1, ideally about 0.2-0.8. Reward task...

- **claim:** The 'zone of proximal development' has converged on concrete filters: train on tasks with pass rate strictly between 0 and 1, ideally about 0.2-0.8. Reward task proposers for tasks near a 50% pass rate, or with 1-p, and penalize repetitive tasks.

**evidence:**

AZR proposer reward is (1-acc) if acc > 0 else 0, with a non_extremes filter. R-Zero rewards min(p, 1-p) minus a BLEU-cluster repetition penalty. SeRL uses difficulty bounds 0.2-0.8. WebRL keeps generated tasks with critic value in [0.05, 0.75]. The DAPO README lists 'Dynamic Sampling' (memory: drops prompts whose sample group is all-correct or all-wrong). The TRL docs note that scaling advantages by the reward standard deviation creates a question-difficulty bias (scale_rewards=False option). SRT climbed Reasoning Gym difficulty levels one at a time. Memory: Self-Evolving Curriculum (MILA 2025) runs a bandit over task categories, rewarding each category by mean |advantage|; Foster & Foerster 2025 sample tasks by p(1-p). Derived: GRPO's group-relative advantage is zero when all samples agree, so tasks at p=0 or p=1 waste compute.


**sources:**

- https://github.com/LeapLabTHU/Absolute-Zero-Reasoner/blob/master/absolute_zero_reasoner/rewards/reward_managers.py
- https://github.com/Chengsong-Huang/R-Zero/blob/main/examples/reward_function/caller_penalty.py
- https://github.com/wantbook-book/SeRL
- https://github.com/THUDM/WebRL/blob/main/scripts/gen_task.py
- https://github.com/BytedTsinghua-SIA/DAPO
- https://github.com/huggingface/trl/blob/main/docs/source/grpo_trainer.md
- https://arxiv.org/abs/2505.14970

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 14. Mature, offline, permissively licensed verifiers and task generators exist for math, code and logic practice. They must run sandboxed, and their checkers can st...

- **claim:** Mature, offline, permissively licensed verifiers and task generators exist for math, code and logic practice. They must run sandboxed, and their checkers can still be wrong or hackable.

**evidence:**

Math-Verify 0.9.0 (PyPI 2026-01-10, Apache-2.0, Python >=3.10): answer extraction -> SymPy -> comparison, handles sets, intervals and matrices. The README warns that weak evaluators can underestimate scores 'even by 40 points', and argument order in verify(gold, answer) matters. Reasoning Gym 0.1.25 (PyPI 2026-03-28, Apache-2.0, Python >=3.10): 'more than 100' procedural task generators with 'adjustable complexity', score_answer verification, weighted composite datasets and a cascade_score matcher. SandboxFusion (Apache-2.0): Docker sandbox for Python/pytest and about 20 other languages, with judges for HumanEval, MBPP, CRUXEval and CodeContests; host-network mode keeps it local on 127.0.0.1:8080. verifiers 0.4.1 (Prime Intellect) provides RL environments. AZR warns its own executor is insecure, and the Unsloth gpt-oss notebook shows reward hacking against code verifiers.


**sources:**

- https://github.com/huggingface/Math-Verify
- https://pypi.org/project/math-verify/
- https://github.com/open-thought/reasoning-gym
- https://pypi.org/project/reasoning-gym/
- https://github.com/bytedance/SandboxFusion
- https://pypi.org/project/verifiers/

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 15. Offline knowledge sources (Kiwix Wikipedia, Project Gutenberg, documentation sets) are easy to host and read programmatically. Size figures and licence details ...

- **claim:** Offline knowledge sources (Kiwix Wikipedia, Project Gutenberg, documentation sets) are easy to host and read programmatically. Size figures and licence details below are memory and need checking before buying storage.

**evidence:**

Primary: kiwix-tools provides kiwix-serve (HTTP) and kiwix-search (full text) with official Docker images (ghcr.io/kiwix/kiwix-serve). python-libzim 4.1.0 (PyPI 2026-11-05, Python 3.11-3.15) reads ZIM files from Python. The SPGC tool (pgcorpus/gutenberg) uses rsync to fetch all UTF-8 Project Gutenberg books plus metadata. The Common Pile repo collects openly licensed text. Memory, unverified because download.kiwix.org was unreachable: English Wikipedia ZIMs are roughly maxi 100-120 GB, nopic 45-60 GB, mini 10-15 GB. Licences (memory): Wikipedia text is CC BY-SA 4.0 (plus GFDL) and image licences vary, which nopic avoids; Stack Exchange is CC BY-SA; Gutenberg texts are mostly public domain in the US, but the PG header tells non-US users to check local law, and PG asks bulk downloaders to use mirrors or rsync rather than crawl; Python docs are under the PSF licence. Training a private, local-only model is low risk; redistributing weights or outputs trained on share-alike text is legally unsettled.


**sources:**

- https://github.com/kiwix/kiwix-tools
- https://pypi.org/project/libzim/
- https://download.kiwix.org/zim/wikipedia/
- https://github.com/pgcorpus/gutenberg
- https://github.com/r-three/common-pile

- **source_quality:** memory
- **load_bearing:** False
- **confidence:** low


## design_implications

- Treat a verified-experience store in the hippocampus (Postgres) as the real learning asset: each task, attempts, verifier verdict, accepted solution, reflection and source. Nightly LoRA adapters are a cache that can be rebuilt from it. LoRA weights do not transfer to a new base model, while code skills and lessons do, so on a growth spurt keep the skills and lessons as they are and retrain adapters from the store.
- Verifier first: weights change only on signals checked outside the model (sandboxed execution or unit tests, Math-Verify, Reasoning Gym scorers, game outcomes). The small model's own judgment may rank or curate memory but must never be the only RL reward. Do not run TTRL, SRT or self-rewarding DPO as a standing nightly loop. If one is tried, require ground-truth anchor tasks, pass-rate bounds of 0.2-0.8 and early stopping on a held-out exam.
- Add a 'sandbox/verifier' container: SandboxFusion, or Docker or nsjail with --network none plus CPU, memory and time limits. The verifier must resist reward hacking such as hard-coded outputs, caching and skipped work: use hidden tests, randomized inputs and timing checks. Treat code from the motor region and from self-generated practice as untrusted.
- Put a curriculum engine in the basal ganglia. Keep an outcome buffer per skill family (about 100 outcomes). Learning progress = |mean(recent half) - mean(older half)|. Sample families in proportion to it, with exploration decaying from 1.0 to 0.2 (MAGELLAN). Within a family, generate or choose tasks the model solves 20-80% of the time. Reward self-made tasks with min(p, 1-p) (R-Zero) or 1-p for p > 0 (AZR). Drop all-correct and all-wrong groups before GRPO, and add a repetition penalty (BLEU clustering) so the proposer does not repeat itself. Amygdala 'boredom' and 'frustration' map naturally to p near 1 and p near 0.
- Practice sources: Reasoning Gym (seeded, adjustable difficulty, Apache-2.0); AZR-style Python deduction, abduction and induction tasks; ACES-style programming puzzles; simple zero-sum text games for 'play' (SPIRAL-like); Kiwix-derived reading tasks, used for memory rather than RL because their checking is weaker. Always mix in a curated anchor dataset, because pure self-play levels off after 2-3 rounds (R-Zero needed human-data guidance).
- Skill library: use the Agent Skills folder format (SKILL.md with name and description, plus scripts/ and tests/). Admit a skill only after its generated tests and some held-out tests pass (ASI). Retrieve the top 5 skills by description embedding (Voyager). Keep helpful/harmful counters, deduplicate and prune (ACE), and version every change. Hand-write the primitive skills (Odyssey started from 40 primitives), because a 4-8B model will not bootstrap them reliably.
- Reflection and lessons: trigger Generative-Agents-style reflection when accumulated importance passes a threshold (150 in the reference code), with 3 focal questions and insights that point to evidence. Keep the last 3 Reflexion-style lessons per task family. Merge lessons as small edits, never full rewrites, and cap what is injected to fit the model's context (ACE's 80k-token playbook is far too big for 8-32k-context models).
- Nightly 'sleep' on 1 x RTX 3090, as an example: (a) 30-60 min consolidation: reflection, skill induction with tests, dedup. (b) 1-2 h generating and checking practice with vLLM: thousands of attempts on a 4-8B model with 8-16 samples each. (c) 1-3 h weight update: by default expert iteration, i.e. QLoRA SFT on today's verified answers from the model itself, plus replay of older verified traces, plus anchor data. Optionally a few hundred LoRA GRPO steps on a model of 4B or less. (d) 30 min milestone exam and promotion gate: keep the new adapter only if the exam improves and a retention suite does not regress. The brainstem must pause or reroute the prefrontal LLM while the GPU is training.
- Evaluate with freshly generated, fixed-seed exams instead of public benchmarks, which risk contamination and the Qwen spurious-reward effect. Track pass@1 and pass@16 so that sharpening can be told apart from real ability gains. Confirm any claimed gain on a second model family before building on it.
- Developmental stages: give each domain a staged exam (for example Reasoning Gym difficulty levels, increasing code-task complexity). Advance a stage only after N consecutive nights above threshold, as in SRT's level-by-level climb, which needed a ground-truth warm-up. Keep a pool of impossible tasks; learning progress will deprioritize them automatically.
- Hardware tiers. RTX 5060 Ti 16 GB: 4B LoRA GRPO at about 2k context (the Unsloth notebook fits in 14.7 GB) and QLoRA SFT on 8B to perhaps 14B. RTX 3090 24 GB: comfortable 4B RL with bigger groups, 8B RL at short context, QLoRA SFT up to about 14B (larger is unverified). 2 x 3090: TRL server mode, with vLLM rollouts on one GPU and training on the other, makes nightly 7-8B GRPO realistic. 20B+ RL is toy-scale (gpt-oss-20B: about 13 h per 100 tiny steps on a T4). CPU-only infant: memory-level learning only (skills, lessons, practice statistics), no weight training.
- Adapter deployment: Ollama cannot train. Its current Modelfile docs no longer list ADAPTER, although the parser still accepts it. Before relying on nightly adapters in Ollama, plan either merge-and-requantize each night or serving with LoRA hot-swap (vLLM or llama.cpp), and test it.

## open_questions

- I found no published evidence for months of nightly small-batch RL or expert-iteration updates on one consumer GPU. Do the updates add up, drift, or slowly forget? Gestalt needs its own retention suite and A/B runs.
- Should each night retrain a fresh adapter from the base model on the growing verified store (ReST-EM style, more compute, less drift), or keep training yesterday's adapter (cheaper, riskier)?
- How good are local 4-8B models at proposing tasks, writing reflections and curating skills, given that small models check their own work poorly? Is it worth spending night-time GPU on a larger quantized 'teacher' (27-32B) for curation only, while a smaller model is trained?
- Which late-2026 small base models (Qwen3.5/Qwen3.8, Gemma 4, LFM2.5, gpt-oss-20b, all in Unsloth's current notebooks) respond best to RLVR and self-play? Most published evidence is from Qwen2.5/Qwen3 and may be stale.
- Not read because arxiv.org was blocked and may change the recommendations: R-Few (Dec 2025, the fix for self-play levelling off), URLVR (Mar 2026), Actor-Curator online curriculum (Feb 2026), Self-Evolving Curriculum details, and ProRL's claim that long RL widens what small models can do.
- Exact late-2026 Kiwix ZIM sizes for English Wikipedia maxi, nopic and mini, plus Stack Exchange, devdocs and Gutenberg ZIMs. download.kiwix.org was unreachable, so check before sizing storage.
- Legal status of share-alike content (Wikipedia, Stack Exchange) in trained weights or generated outputs if Gestalt's adapters or logs are ever shared; Gutenberg's public-domain status outside the US.
- Is Ollama's ADAPTER support still maintained (undocumented but parsed), or should the brainstem switch serving to vLLM or llama.cpp with LoRA hot-swap?
- Web search budget was exhausted, so 2026 successors to Voyager-style skill libraries that use small open models (for example RL plus skill-library hybrids) may be missing from this review.

