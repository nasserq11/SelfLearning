# Combined brief: Self-improvement, skill libraries and curiosity-driven curricula that work with small local models (fact-check as of 2026-12-02)

## topic

Self-improvement, skill libraries and curiosity-driven curricula that work with small local models (fact-check as of 2026-12-02)

## verdicts

### 1. 1. Self-play with a Python executor as verifier (Absolute Zero, 2025) improves small open models with zero curated data, but gains depend on model size and fami...

- **claim:** 1. Self-play with a Python executor as verifier (Absolute Zero, 2025) improves small open models with zero curated data, but gains depend on model size and family, and the published runs needed 2-8 x 80 GB GPUs.
- **verdict:** confirmed
- **corrected_claim:** Self-play with a Python executor as verifier (Absolute Zero, 2025) improves small open models with zero curated data, but gains depend on model size and family, and the published runs needed 2-8 x 80 GB GPUs.

**evidence:**

Primary (AZR README, master): every number matches. Llama3.1-8b 16.0->19.2 (+3.2), Qwen2.5-3B Coder 35.0->40.7 (+5.7), 7B Coder 40.2->50.4 (+10.2), 14B Coder 40.1->53.3 (+13.2). The README says verbatim: '3b models need 2 X 80gb GPUs, 7/8b models need 4 X 80gb, 14b requires 8 X 80gb'. The executor warning is verbatim, and the 2025/06/30 news item adds azr.executor=sandboxfusion. reward_managers.py: the 'non_extremes' filter keeps 0 < acc < 1, and 'one_minus' gives (1 - acc) if acc > 0 else 0. The filter is optional: azr_ppo_trainer.yaml and scripts/selfplay/coder3b.sh both use valid_program_filter=all, while 'one_minus' is the default. Caveats that matter for a homelab: (a) published runs are full-parameter FSDP training, not LoRA. coder3b.sh uses n_gpus_per_node=2, max_prompt_length 6144, max_response_length 8096, lr 1e-6, REINFORCE++, and n_samples=8 solver rollouts to score each proposed task. (b) 'Zero data' still starts from a small seed buffer that the base model generates itself (data/*_seed_io.jsonl, seed_batch_factor 4). (c) The README marks main as 'UNDER TESTING'; use the `paper` branch to reproduce. (d) Qwen3 base models have untrained <think> embeddings that must be removed.


**sources:**

- https://github.com/LeapLabTHU/Absolute-Zero-Reasoner
- https://raw.githubusercontent.com/LeapLabTHU/Absolute-Zero-Reasoner/master/README.md
- https://raw.githubusercontent.com/LeapLabTHU/Absolute-Zero-Reasoner/master/absolute_zero_reasoner/rewards/reward_managers.py
- https://raw.githubusercontent.com/LeapLabTHU/Absolute-Zero-Reasoner/master/scripts/selfplay/coder3b.sh
- https://raw.githubusercontent.com/LeapLabTHU/Absolute-Zero-Reasoner/master/absolute_zero_reasoner/configs/azr_ppo_trainer.yaml


### 2. 2. Challenger-solver co-evolution from zero data (R-Zero, ICLR 2026) gives +4 to +8 average points on 3B-8B base models but levels off after about 2-3 rounds; a...

- **claim:** 2. Challenger-solver co-evolution from zero data (R-Zero, ICLR 2026) gives +4 to +8 average points on 3B-8B base models but levels off after about 2-3 rounds; authors later added human-data guidance (R-Few); SPIRAL ran on 8 x H100.
- **verdict:** corrected

**corrected_claim:**

R-Zero (ICLR 2026) raises the overall average by +3.4 to +10.1 points on 3B-8B base models: Qwen3-4B +7.8 (peak at iteration 2), Qwen3-8B +4.2, OctoThinker-3B +3.4, OctoThinker-8B +10.1. Gains shrink by iterations 2-3. Training the solver on questions from the untrained 'Base Challenger' already gives 46-82% of each final gain, before any co-evolution. The authors acknowledged an iteration-scaling problem and addressed it with human-data guidance (R-Few, 2025-12-18 update). R-Zero ran on an 8-GPU server and SPIRAL on 8x H100.


**evidence:**

Primary (R-Zero README table). Overall average: Qwen3-4B 27.10 -> 30.83 (Base Challenger) -> 34.27/34.92/34.64 (iterations 1-3). Qwen3-8B 34.49 -> 36.43 -> 37.93/38.45/38.73. OctoThinker-3B 12.27 -> 14.41 -> 15.67 (iteration 3). OctoThinker-8B 16.81 -> 25.08 -> 26.88. MATH average for Qwen3-4B goes 42.58 -> 49.07. The stated '+4 to +8' range is therefore wrong at both ends. The README table stops at iteration 3, so 'levels off' rests on shrinking increments (Qwen3-8B +1.5, +0.5, +0.3) and the 2025-12-18 note: 'We also solve the problem about iteration scaling by introduce human data guide (R-Few)'. I could not read the R-Few paper because arXiv is blocked here. FAQ: 'All our experiments were conducted on an 8-GPU server'. caller_penalty.py: score = (min(p, 1-p) if question else -1) minus the cluster share, using BLEU-distance agglomerative clustering with threshold 0.5. vllm_service_init/start_vllm_server.py: the solver draws n=10 samples at temperature 1.0 with max_tokens 4096, and p = max_count / len(results). The challenger's own answer is discarded and the majority answer becomes the pseudo-label. The OpenAI key is used only in evaluation/results_recheck.py. SPIRAL README: Kuhn Poker, '400 policy iteration steps ... tested on an 8×H100 GPU setup'. It now also offers a cloud Tinker path, and its PEFT exploration used the LoRA-first UnstableBaselines library.


**sources:**

- https://github.com/Chengsong-Huang/R-Zero
- https://raw.githubusercontent.com/Chengsong-Huang/R-Zero/main/README.md
- https://raw.githubusercontent.com/Chengsong-Huang/R-Zero/main/examples/reward_function/caller_penalty.py
- https://raw.githubusercontent.com/Chengsong-Huang/R-Zero/main/vllm_service_init/start_vllm_server.py
- https://raw.githubusercontent.com/Chengsong-Huang/R-Zero.github.io/main/index.html
- https://raw.githubusercontent.com/spiral-rl/spiral/main/README.md
- https://arxiv.org/abs/2512.02472


### 3. 3. RL rewarded only by the model's own judgment (majority vote, self-judging) gives early gains then collapses through reward hacking; mitigations are difficult...

- **claim:** 3. RL rewarded only by the model's own judgment (majority vote, self-judging) gives early gains then collapses through reward hacking; mitigations are difficulty bounds, ground-truth warm-up, curricula, early stopping; self-rewarding at ~7B accumulates bias.
- **verdict:** confirmed
- **corrected_claim:** RL rewarded only by the model's own judgment (majority vote, or the model judging itself) gives early gains and then collapses through reward hacking. The papers' mitigations are difficulty bounds, a ground-truth warm-up, curricula and early stopping. Self-rewarding at about 7B accumulates bias.

**evidence:**

Primary. SRT project page: 'prolonged RL with self-reward leads to reward hacking ... resulting in sudden performance collapse'. Outputs degenerate to 'a fixed, prompt-independent answer (e.g., \boxed{1})'. On Reasoning Gym: 'we first trained it with RL using ground-truth data from the previous difficulty level before proceeding to label-free SRT training'. SRT README: 'a single node consisting 8xH200 GPUs'; it also ships an 'easy DAPO subset ... sorted by frequency of majority answer', which is a curriculum. SeRL README: majority-vote reward; '--reward_difficulty_bounds: Recommended to enable to mitigate reward hacking'; recommended setting 0.2 0.8; 8x A6000 (48GB) for Llama-3.2-3B-Instruct and Qwen-2.5-7B-Instruct; starts from limited seed data (a 500-sample seed set). TTRL README: '~211%' pass@1 on AIME 2024 for Qwen-2.5-Math-7B, on 8x A100 80GB. The URLVR README (ICLR 2026) is stronger than the researcher's quote: 'Intrinsic URLVR universally follows a rise-then-fall pattern across all methods ... eventual collapse is inevitable when this alignment breaks down' and 'Intrinsic rewards are fundamentally bounded by what the model already knows'. It ran on 8x A800. CREAM README: extends self-rewarding to '7B-level LLMs' to mitigate 'rewarding bias and overconfident preference labeling' via Kendall's tau consistency. CREAM starts from an SFT model trained on labeled data. Llama-2-70B over 3 iterations for Self-Rewarding LMs is from memory; arXiv was unreachable.


**sources:**

- https://raw.githubusercontent.com/self-rewarding-llm-training/self-rewarding-llm-training.github.io/main/index.html
- https://raw.githubusercontent.com/tajwarfahim/srt/main/README.md
- https://raw.githubusercontent.com/wantbook-book/SeRL/main/README.md
- https://raw.githubusercontent.com/PRIME-RL/TTRL/main/README.md
- https://raw.githubusercontent.com/PRIME-RL/TTRL/urlvr-dev/README.md
- https://raw.githubusercontent.com/Raibows/CREAM/main/README.md
- https://arxiv.org/abs/2401.10020


### 4. 4. RLVR on small models mostly sharpens what the base model can already do; it does not add new capability. Gains on Qwen math models can partly come from activ...

- **claim:** 4. RLVR on small models mostly sharpens what the base model can already do; it does not add new capability. Gains on Qwen math models can partly come from activating pretraining patterns, so public benchmarks and a single model family are unreliable for judging a self-learning brain.
- **verdict:** corrected

**corrected_claim:**

RLVR on small models mostly sharpens what the base model already samples: pass@1 rises while pass@k at large k is equal or lower. Qwen-math gains can come from rewards unrelated to correctness, so public benchmarks and a single model family are unreliable yardsticks. Two corrections. (a) 'Does not add new capability' is the limit-of-RLVR finding at typical compute, not a settled law: NVIDIA's ProRL claims prolonged RL expands reasoning boundaries for a 1.5B model, at large compute. (b) 'Llama/OctoThinker gain far less than Qwen' holds for AZR (Llama3.1-8B +3.2) and OctoThinker-3B in R-Zero (+3.4), but OctoThinker-8B had the largest R-Zero gain (+10.1, 82% of it from the untrained Base-Challenger step).


**evidence:**

Primary. limit-of-RLVR README: 'RL-trained models perform worse than base models in pass@k at large k'; 'RL boosts sampling efficiency but reduces the reasoning capacity boundary'; 'RLVR and distillation are fundamentally different'. Spurious Rewards README lists rewards random0.5, box_only_format, and incorrect-label data (DeepScaleR_mv_labeled_llama3.2_3b_instruct_incorrect). The +21.4 (random) vs +29.1 (ground truth) MATH-500 figures and the no-gain result on Llama3/OLMo2 are from the paper abstract (memory; arXiv blocked here). URLVR README: intrinsic rewards are 'fundamentally bounded by what the model already knows'. One-Shot RLVR README (NeurIPS 2025): on R1-Distill-Qwen-1.5B, 1-shot RLVR lifts the 6-benchmark average 37.9 -> 42.3 vs 47.4 with 1.2k examples (8k eval). Its single example was chosen by a 'historical variance score', which is a learnability heuristic. The 36.0 -> 73.6 MATH500 figure for Qwen2.5-Math-1.5B is from the abstract (memory). Reasoning Gym's README lists '(NVIDIA) ProRL: Prolonged Reinforcement Learning Expands Reasoning Boundaries' (arXiv 2505.24864) as a counterpoint. The R-Zero table shows OctoThinker-8B 16.81 -> 26.88, the largest gain of the four models.


**sources:**

- https://raw.githubusercontent.com/LeapLabTHU/limit-of-RLVR/main/README.md
- https://raw.githubusercontent.com/ruixin31/Spurious_Rewards/main/README.md
- https://raw.githubusercontent.com/ypwang61/One-Shot-RLVR/main/README.md
- https://raw.githubusercontent.com/PRIME-RL/TTRL/urlvr-dev/README.md
- https://raw.githubusercontent.com/Chengsong-Huang/R-Zero/main/README.md
- https://raw.githubusercontent.com/open-thought/reasoning-gym/main/README.md
- https://arxiv.org/abs/2506.10947
- https://arxiv.org/abs/2505.24864


### 5. 5. Expert iteration (STaR, rejection-sampling fine-tuning, ReST-EM) is the cheapest robust weight-level loop; fine-tuning on outside human solutions can hurt; t...

- **claim:** 5. Expert iteration (STaR, rejection-sampling fine-tuning, ReST-EM) is the cheapest robust weight-level loop; fine-tuning on outside human solutions can hurt; training on the model's own data (accumulated with real data, under LoRA) forgets less and avoids collapse.
- **verdict:** confirmed
- **corrected_claim:** Expert iteration (STaR, rejection-sampling fine-tuning, ReST-EM: sample answers, keep only verified ones, fine-tune) is the cheapest robust weight-level loop. Fine-tuning on outside human solutions can hurt, and training on the model's own data (accumulated with real data, under LoRA) forgets less and avoids collapse.

**evidence:**

Primary: the simpleRL-reason README table matches. Qwen2.5-Math-7B base average 30.2; '+ 8K MATH SFT' 26.5; SimpleRL-Zero 48.8. The SFT effect is mixed: AIME24 16.7 -> 3.3 and AMC 52.5 -> 22.5 fell, but MATH500 52.4 -> 54.6, Minerva 12.9 -> 32.7 and Olympiad 16.4 -> 19.6 rose. The STaR repo is a GPT-J / mesh-transformer-jax codebase (NeurIPS 2022). TRL's official 'LoRA Without Regret' doc page (v1.19.0) supports the LoRA-for-RL part: LoRA matches full fine-tuning when configured correctly; recommended RL rank is '1-32' because policy gradients extract '~1 bit of information per episode'; TRL's GRPO example uses r=1. It also says to apply LoRA to all linear layers, use about 10x the full-FT learning rate (1e-5 vs 1e-6), and keep effective batch below 32 because LoRA is less tolerant of large batches. Memory only, since arXiv and thinkingmachines.ai were unreachable: STaR CommonsenseQA ~72.5%; ReST-EM retrains from the base model each iteration with gains mostly in the first few rounds; Havrilla et al. 2024 found EI best or equal to PPO on Llama-2 7B/13B; RL's Razor (forgetting tracks forward KL); LoRA Learns Less and Forgets Less; Shumailov 2024 and Gerstgrasser 2024 (accumulate, don't replace). Design-relevant nuance: expert iteration only learns on tasks with pass@k > 0, and STaR's 'rationalization' needs the correct answer as a hint.


**sources:**

- https://raw.githubusercontent.com/hkust-nlp/simpleRL-reason/main/README.md
- https://raw.githubusercontent.com/ezelikman/STaR/main/README.md
- https://raw.githubusercontent.com/huggingface/trl/v1.19.0/docs/source/lora_without_regret.md
- https://arxiv.org/abs/2203.14465
- https://arxiv.org/abs/2312.06585
- https://arxiv.org/abs/2403.04642
- https://arxiv.org/abs/2509.04259
- https://arxiv.org/abs/2405.09673
- https://arxiv.org/abs/2404.01413


### 6. 6. LoRA GRPO is feasible on a single 16 GB-class GPU for models of about 4B or less. 20B RL is toy-scale. Below about 1B, models may fail to learn reasoning at ...

- **claim:** 6. LoRA GRPO is feasible on a single 16 GB-class GPU for models of about 4B or less. 20B RL is toy-scale. Below about 1B, models may fail to learn reasoning at all.
- **verdict:** corrected

**corrected_claim:**

On a single ~15-16 GB GPU, 16-bit LoRA GRPO is comfortable for ~4B models at 2k context. It is still feasible for 8-14B models with 4-bit QLoRA or FP8 at short contexts and few generations: Llama-3.1-8B (1024 tokens) and Phi-4 14B (512 tokens) both ran on a free T4. gpt-oss-20B GRPO is toy-scale. TinyZero's 'Qwen2.5-0.5B fails to learn reasoning' is one task (Countdown) with one base model, not a general sub-1B law. TRL 1.19.0 details: use_vllm defaults to False (vllm_mode='colocate' applies once enabled), beta=0.0, loss_type defaults to 'dapo', and tools/environment_factory are supported. TRL 1.19.0 requires Python >= 3.11.


**evidence:**

Primary, from the Unsloth notebooks. Qwen3_(4B)-GRPO: Tesla T4 14.741 GB; load_in_4bit=False; lora_rank 32; 'Trainable parameters = 66,060,288/4,088,528,384 (1.62% trained)'; gpu_memory_utilization 0.9 (vLLM actually used 69.34%); max_seq_length 2048; num_generations 4; 100 steps; train_runtime 10607.693 s. The run is preceded by a 118-step SFT format-priming pass. gpt-oss-(20B)-GRPO: 4-bit, r=4, 1,990,656 params (0.01%), 768 tokens, 2 generations, 100 steps = 46507 s, with sections on cheating, caching and laziness. Llama3.1_(8B)-GRPO: T4, 4-bit, r=32, 1024 tokens, 6 generations, 250 steps = 13743 s. Phi_4_(14B)-GRPO: T4, 4-bit, r=16, 512 tokens, 6 generations, 100 steps = 9628 s. Qwen3_8B_FP8_GRPO: NVIDIA L4 22 GB, FP8, r=32, 2048 tokens, 100 steps = 10018 s. The unslothai/notebooks README (not the main Unsloth README) lists GRPO notebooks for Qwen3 4B, Qwen3.5 4B (vision GSPO), Gemma4 E2B, LFM2.5 1.2B, gpt-oss 20B, Llama3.2 1B and Gemma3 1B. Notebook outputs come from 2025 Unsloth versions (2025.2.4-2025.11.3); current PyPI is 2026.11.13. TinyZero README: 'Single GPU: Works for model <= 1.5B. For Qwen2.5-0.5B base, we know it fails to learn reasoning'. The repo is now deprecated in favour of veRL, and it is full-parameter PPO, not LoRA. TRL v1.19.0 grpo_config.py: use_vllm=False, vllm_mode='colocate', vllm_gpu_memory_utilization=0.3, beta=0.0, scale_rewards='group', loss_type='dapo', num_generations=8. PyPI: trl 1.19.0 released 2026-11-25, requires Python >= 3.11. Memory: SimpleRL-Zoo reported zero-RL gains even for Qwen2.5-0.5B/1.5B.


**sources:**

- https://github.com/unslothai/notebooks/blob/main/nb/Qwen3_(4B)-GRPO.ipynb
- https://github.com/unslothai/notebooks/blob/main/nb/gpt-oss-(20B)-GRPO.ipynb
- https://github.com/unslothai/notebooks/blob/main/nb/Llama3.1_(8B)-GRPO.ipynb
- https://github.com/unslothai/notebooks/blob/main/nb/Phi_4_(14B)-GRPO.ipynb
- https://github.com/unslothai/notebooks/blob/main/nb/Qwen3_8B_FP8_GRPO.ipynb
- https://raw.githubusercontent.com/unslothai/notebooks/main/README.md
- https://raw.githubusercontent.com/unslothai/unsloth/main/README.md
- https://raw.githubusercontent.com/Jiayi-Pan/TinyZero/main/README.md
- https://raw.githubusercontent.com/huggingface/trl/v1.19.0/trl/trainer/grpo_config.py
- https://raw.githubusercontent.com/huggingface/trl/v1.19.0/docs/source/grpo_trainer.md
- https://pypi.org/project/trl/
- https://pypi.org/project/unsloth/


### 7. 7. Published self-improvement runs use 10-60x the compute of one RTX 3090, so a homelab night is a small fraction of one paper run; plan for slow progress over ...

- **claim:** 7. Published self-improvement runs use 10-60x the compute of one RTX 3090, so a homelab night is a small fraction of one paper run; plan for slow progress over weeks and treat the inference model as unavailable during training (Ollama cannot train; Modelfile table omits ADAPTER though parser.go accepts it).
- **verdict:** corrected

**corrected_claim:**

The gap is larger than 10-60x. Single-node paper runs (2-8 GPUs) are roughly 4-40x one RTX 3090 by memory bandwidth and 9-110x by dense BF16 tensor throughput. Multi-node runs (SimpleRL: 32x A100/H100 for ~1.5 days; rStar2-Agent: 64x MI300X for one week) are roughly 70-1,200x, and paper runs last 1.5-7 days rather than one night. One paper run equals hundreds of 3090-nights, so a homelab night is well under 1% of it. Plan for slow progress. On one GPU the serving model must be unloaded or put to sleep during training. Ollama cannot train. Its Modelfile reference no longer lists ADAPTER, though parser.go still accepts 'adapter', and its import docs no longer cover adapters.


**evidence:**

Primary hardware facts from repos. SimpleRL README: 'minimum hardware requirement for training is 6 H/A100-80G GPUs (not tested) ... 4 nodes, each equipped with 8 H/A100-80G GPUs ... 120 steps over approximately 1.5 days'. AZR 2-8x 80GB; R-Zero 8 GPUs; SRT 8x H200; SeRL 8x A6000; SPIRAL 8x H100; TTRL 8x A100 80GB; URLVR 8x A800. rStar-Math: 'configured for 8*mi300x GPUs by default'. rStar2-Agent: '64 MI300X GPUs ... 510 RL steps within one week'. Reasoning Gym training README: 'This config assumes a 4 GPU node' and gives a 2-GPU example 'with 1 used for vLLM rollouts'; it does not state a minimum. Ollama docs/modelfile.mdx: the instruction table lists FROM, PARAMETER, TEMPLATE, SYSTEM, LICENSE, MESSAGE, REQUIRES and CAPABILITY, with no ADAPTER. parser.go still has case "adapter" that sets req.Adapters. docs/import.mdx covers only Safetensors and GGUF model import. Ratios are my calculation from vendor specs (memory): RTX 3090 936 GB/s and ~71 TFLOPS dense BF16 (FP32 accumulate); A100-80GB ~2.0 TB/s, 312 TFLOPS; H100 SXM 3.35 TB/s, ~989 TFLOPS; H200 4.8 TB/s; RTX A6000 768 GB/s; MI300X 5.3 TB/s, ~1,307 TFLOPS. The researcher's bandwidth figures (3090 936 GB/s, H100 3.35 TB/s, T4 320 GB/s, 5060 Ti 448 GB/s) are correct. The '1-1.5 h per 100 small-batch steps for 4B on a 3090' estimate is plausible from the T4 (2.9 h) and L4 runs but unmeasured.


**sources:**

- https://raw.githubusercontent.com/hkust-nlp/simpleRL-reason/main/README.md
- https://raw.githubusercontent.com/microsoft/rStar/rStar-math/README.md
- https://raw.githubusercontent.com/microsoft/rStar/main/README.md
- https://raw.githubusercontent.com/open-thought/reasoning-gym/main/training/README.md
- https://raw.githubusercontent.com/tajwarfahim/srt/main/README.md
- https://raw.githubusercontent.com/wantbook-book/SeRL/main/README.md
- https://raw.githubusercontent.com/spiral-rl/spiral/main/README.md
- https://raw.githubusercontent.com/ollama/ollama/main/docs/modelfile.mdx
- https://raw.githubusercontent.com/ollama/ollama/main/parser/parser.go
- https://raw.githubusercontent.com/ollama/ollama/main/docs/import.mdx


### 8. 8. In working lifelong-learning agents, skills are stored as executable code with an LLM-written description, retrieved by embedding similarity, verified by exe...

- **claim:** 8. In working lifelong-learning agents, skills are stored as executable code with an LLM-written description, retrieved by embedding similarity, verified by execution and tests before admission, and composed by calling other skills.
- **verdict:** corrected

**corrected_claim:**

Working skill libraries store skills as executable code, or as SKILL.md folders in the Agent Skills format. An LLM-written description is the retrieval key, matched by embedding similarity; in Voyager, Chroma plus OpenAIEmbeddings index the GPT-3.5 description, top-k 5. Skills compose by calling earlier skills. The admission check varies by system. Voyager adds a skill only when its GPT-4 critic judges task success from game state, which is LLM self-verification, not tests. ASI keeps induced actions only if all generated test cases pass. SkillWeaver uses a gpt-4o success checker plus API testing iterations. With small local models, admission must rest on programmatic tests or execution outcomes, not LLM judgment.


**evidence:**

Primary. voyager.py defaults: action, curriculum and critic agents use 'gpt-4'; curriculum_agent_qa_model_name and skill_manager_model_name use 'gpt-3.5-turbo'; skill_manager_retrieval_top_k=5; action_agent_task_max_retries=4; critic_agent_mode 'auto'. Skills are added via 'if info["success"]: self.skill_manager.add_new_skill(info)', where success comes from critic_agent.check_task_success. skill.py: Chroma(collection 'skill_vectordb', embedding_function=OpenAIEmbeddings()); the description text, not the code, is embedded and searched with similarity_search_with_score. Voyager README: '3.3× more unique items, travels 2.3× longer distances, ... tech tree milestones up to 15.3× faster', and the skill library transfers to a new world; MIT license. ASI README: generates test cases and runs debug_actions/run_tests.sh; 'If all test cases succeed, the induced actions are valid and added to the action space. Otherwise, the newly induced actions are discarded'. ASI uses litellm, so local models are possible. SkillWeaver README defaults: --agent-lm-name gpt-4o and --success-check-lm-name gpt-4o, with explore/test schedules and --allow-recovery API patching. Its +31.8% / +39.8% / +54.3% figures are not in the README (paper abstract, memory). AWM README: 'state-of-the-art result -- 35.6% success rate' on WebArena; offline and online workflow induction. Agent Skills README: a folder with SKILL.md ('name and description, at minimum'), optional scripts/, references/ and assets/, loaded through 'progressive disclosure'.


**sources:**

- https://raw.githubusercontent.com/MineDojo/Voyager/main/README.md
- https://raw.githubusercontent.com/MineDojo/Voyager/main/voyager/voyager.py
- https://raw.githubusercontent.com/MineDojo/Voyager/main/voyager/agents/skill.py
- https://raw.githubusercontent.com/zorazrw/agent-skill-induction/main/README.md
- https://raw.githubusercontent.com/OSU-NLP-Group/SkillWeaver/main/README.md
- https://raw.githubusercontent.com/zorazrw/agent-workflow-memory/main/README.md
- https://raw.githubusercontent.com/agentskills/agentskills/main/README.md


### 9. 9. The open-model successors that succeeded relied on fine-tuning, hand-seeded primitive skills, a trained critic, or a stronger cloud model to generate tasks. ...

- **claim:** 9. The open-model successors that succeeded relied on fine-tuning, hand-seeded primitive skills, a trained critic, or a stronger cloud model to generate tasks. A no-cloud Gestalt must replace that generator locally.
- **verdict:** confirmed
- **corrected_claim:** The open-model successors that succeeded relied on fine-tuning, hand-seeded primitive skills, a trained critic, or a stronger cloud model to generate tasks. A no-cloud Gestalt must replace that generator locally.

**evidence:**

Primary. Odyssey README (master branch): 'open-world skill library that consists of 40 primitive skills and 183 compositional skills'; 'A fine-tuned LLaMA-3 model trained on a large question-answering dataset with 390k+ instruction entries derived from the Minecraft Wiki'; accepted at IJCAI 2025. Its open LLaMA3-8B/70B runs all agents, but the action agent's role is to 'Choose one of the k retrieved skills to execute'. So with open models the agent mostly selects and composes hand-built skills instead of writing new code. WebRL README: SFT baseline trained with LLaMA-Factory first; ORM-Llama-3.1-8B reward model; actors GLM-4-9B and Llama-3.1-8B/70B; 'historical experiences filtered by perplexity' are replayed. scripts/gen_task.py: new tasks are generated from failed ones (10 seed failures per site, 2 turns) by call_gpt(model='gpt-4o-2024-05-13', temperature=1). filter_by_critic keeps a task if either critic head's value is within [0.05, 0.75]. The feasibility filter prompt goes through call_gpt, default 'gpt-3.5-turbo'. The 4.8% -> 42.4% WebArena-Lite figure for Llama-3.1-8B is from memory and is not in the README.


**sources:**

- https://raw.githubusercontent.com/zju-vipa/Odyssey/master/README.md
- https://raw.githubusercontent.com/THUDM/WebRL/main/README.md
- https://raw.githubusercontent.com/THUDM/WebRL/main/scripts/gen_task.py


### 10. 10. Small models are weak at checking and critiquing their own work; without external feedback (tests, execution, checkers), self-reflection and self-correction...

- **claim:** 10. Small models are weak at checking and critiquing their own work; without external feedback (tests, execution, checkers), self-reflection and self-correction give little or negative gain, so verification must come from outside.
- **verdict:** confirmed
- **corrected_claim:** Small models are weak at checking and critiquing their own work. Without external feedback (tests, execution, checkers), self-reflection and self-correction give little or negative gain, so verification must come from outside.

**evidence:**

Primary support. The URLVR README (ICLR 2026) includes 'Self-verification: Model-based verification of generated solutions' among intrinsic rewards and finds 'Intrinsic URLVR universally follows a rise-then-fall pattern across all methods'. It concludes the scalable direction is 'External rewards grounded in unlabeled data or generation-verification asymmetry'. CREAM README documents 'rewarding bias and overconfident preference labeling' when a 7B-level model rewards itself. SRT shows self-reward collapse. Voyager's working setup uses GPT-4 as the critic (voyager.py), and the Reflexion README notes reliance on GPT-4. Memory only, since arXiv was unreachable: Huang et al. ICLR 2024 (intrinsic self-correction does not help and can hurt); Song et al. ICLR 2025 'Mind the Gap' (the generation-verification gap grows with pretraining compute); Reflexion's StarChat-beta showed no gain; Voyager's ablation found GPT-4 gets ~5.7x more unique items than GPT-3.5. Nuance: self-verification can be trained into 7B-class models (e.g., SCoRe, self-rewarding correction, memory), but that training itself needs ground truth, so 'outside' includes training-time verifiers.


**sources:**

- https://raw.githubusercontent.com/PRIME-RL/TTRL/urlvr-dev/README.md
- https://raw.githubusercontent.com/Raibows/CREAM/main/README.md
- https://raw.githubusercontent.com/self-rewarding-llm-training/self-rewarding-llm-training.github.io/main/index.html
- https://raw.githubusercontent.com/MineDojo/Voyager/main/voyager/voyager.py
- https://raw.githubusercontent.com/noahshinn/reflexion/main/README.md
- https://arxiv.org/abs/2310.01798
- https://arxiv.org/abs/2412.02674


### 11. 11. Learning-progress curiosity has simple code-level implementations: per-goal outcome buffers, LP = |recent success - older success|, sampling proportional to...

- **claim:** 11. Learning-progress curiosity has simple code-level implementations: per-goal outcome buffers, LP = |recent success - older success|, sampling proportional to LP with decaying random exploration; MAGELLAN extends this to large language-goal spaces by having the LLM predict its own competence.
- **verdict:** confirmed
- **corrected_claim:** Learning-progress curiosity has simple, code-level implementations ready to reuse: per-goal outcome buffers, learning progress = |recent success - older success|, sampling in proportion to it with a decaying share of random exploration. MAGELLAN extends this to large language-goal spaces by having the LLM predict its own competence.

**evidence:**

Primary. MAGELLAN magellan/goal_sampler.py (MIT, 2025): OnlineGoalSampler keeps deque(maxlen=buffer_size) per goal. compute_lp sets sr = mean(buffer[midpoint:]) and sr_delayed = mean(buffer[:midpoint]), then lp = |sr - sr_delayed|. sample() picks uniformly when rand < epsilon or sum(lp) == 0, otherwise with p = lp / sum(lp). epsilon = eps_end + (eps_start - eps_end) * exp(-step / decay). configs/little_zoo/local_gpu_config_online.yaml: epsilon 1.0 -> 0.2, decay 320, buffer_size 100, model flan-t5-base. MAGELLANGoalSampler estimates success rates for all goals with the LLM, comparing a 'delayed' LoRA adapter snapshot with the current SR/value head; it recomputes every recompute_freq steps and zeroes LP below 0.01. There is also an expert-knowledge bucket sampler with an 'impossibles' bucket. The ~25k-goal figure is from the paper (memory). ACES README: difficulty is 'a linearly decreasing function of the success rate of Llama-3-70B'; LLM-generated semantic skill descriptors; 'three times more challenging than problems found in existing Python programming benchmarks on average across 11 state-of-the-art code LLMs'; runs with local vLLM or SGLang. Oudeyer 2007, Gottlieb & Oudeyer 2018 and Colas 2022 are correctly cited (memory).


**sources:**

- https://raw.githubusercontent.com/flowersteam/MAGELLAN/main/magellan/goal_sampler.py
- https://raw.githubusercontent.com/flowersteam/MAGELLAN/main/configs/little_zoo/local_gpu_config_online.yaml
- https://raw.githubusercontent.com/flowersteam/MAGELLAN/main/LICENSE
- https://raw.githubusercontent.com/flowersteam/aces/main/README.md


### 12. 12. The zone of proximal development has converged on concrete filters: train on tasks with pass rate strictly between 0 and 1, ideally about 0.2-0.8; reward ta...

- **claim:** 12. The zone of proximal development has converged on concrete filters: train on tasks with pass rate strictly between 0 and 1, ideally about 0.2-0.8; reward task proposers for tasks near 50% pass rate or with 1-p; penalize repetitive tasks.
- **verdict:** confirmed
- **corrected_claim:** The 'zone of proximal development' has converged on concrete filters: train on tasks with pass rate strictly between 0 and 1, ideally about 0.2-0.8. Reward task proposers for tasks near a 50% pass rate, or with 1-p, and penalize repetitive tasks.

**evidence:**

Primary. AZR: the 'one_minus' proposer reward (1-acc if acc > 0) plus the optional 'non_extremes' filter. This reward peaks at the hardest still-solvable tasks, not at 50%. R-Zero: min(p, 1-p) minus a BLEU-cluster share. Here p is majority-vote agreement among 10 solver samples, a self-consistency proxy rather than correctness. SeRL: --reward_difficulty_bounds 0.2 0.8. WebRL: keep generated tasks whose critic value lies in [0.05, 0.75]. The verl-recipe DAPO README defines dynamic sampling: 'filter out groups whose outputs' metric are all the same, e.g., for acc ... all 1 or 0', resampling up to max_num_gen_batches. At Qwen2.5-32B on 16x8 H800 it reached 52% with dynamic sampling vs 50% without, at extra generation cost. TRL docs: std scaling 'may cause a question-level difficulty bias', and scale_rewards=False disables it. Note TRL 1.19.0 still defaults to scale_rewards='group' (scaling on). The SRT page shows the level-by-level Reasoning Gym climb. Reasoning Gym's README lists MILA's Self-Evolving Curriculum (arXiv 2505.14970); its bandit-over-categories/|advantage| details and Foster & Foerster's p(1-p) sampling are memory.


**sources:**

- https://raw.githubusercontent.com/LeapLabTHU/Absolute-Zero-Reasoner/master/absolute_zero_reasoner/rewards/reward_managers.py
- https://raw.githubusercontent.com/Chengsong-Huang/R-Zero/main/examples/reward_function/caller_penalty.py
- https://raw.githubusercontent.com/wantbook-book/SeRL/main/README.md
- https://raw.githubusercontent.com/THUDM/WebRL/main/scripts/gen_task.py
- https://raw.githubusercontent.com/verl-project/verl-recipe/main/dapo/README.md
- https://raw.githubusercontent.com/huggingface/trl/v1.19.0/docs/source/grpo_trainer.md
- https://raw.githubusercontent.com/huggingface/trl/v1.19.0/trl/trainer/grpo_config.py
- https://raw.githubusercontent.com/open-thought/reasoning-gym/main/README.md
- https://arxiv.org/abs/2505.14970


### 13. 13. Mature, offline, permissively licensed verifiers and task generators exist for math, code and logic practice (Math-Verify 0.9.0, Reasoning Gym 0.1.25 incl. ...

- **claim:** 13. Mature, offline, permissively licensed verifiers and task generators exist for math, code and logic practice (Math-Verify 0.9.0, Reasoning Gym 0.1.25 incl. cascade_score, SandboxFusion, verifiers 0.4.1); they must run sandboxed and their checkers can be wrong or hackable.
- **verdict:** corrected

**corrected_claim:**

Mature, offline, permissively licensed verifiers and task generators exist. Math-Verify 0.9.0: Apache-2.0, 2026-01-10, Python >= 3.10. Reasoning Gym 0.1.25: Apache-2.0, 2026-03-28; >100 generators with adjustable complexity, score_answer, weighted composite datasets, and a built-in curriculum module. SandboxFusion: Apache-2.0, binds 127.0.0.1:8080. verifiers 0.4.1: MIT, not Apache; 2026-11-03; Python >= 3.11, < 3.15. Correction: cascade_score is only on Reasoning Gym's main branch (0.1.26.dev0, [scoring] extra); it is not in the 0.1.25 PyPI release. Math-Verify's timeouts are signal-based and raise ValueError in threaded code. All of these must run sandboxed or in separate processes, and checkers can be wrong or hackable.


**evidence:**

Primary. PyPI JSON: math-verify 0.9.0 uploaded 2026-01-10, 'Apache 2.0', requires_python >= 3.10. reasoning-gym 0.1.25 uploaded 2026-03-28, Apache-2.0, >= 3.10. verifiers 0.4.1 uploaded 2026-11-03, MIT, '<3.15,>=3.11'; daily 0.4.2.devN builds through 2026-12-02. I inspected the reasoning-gym 0.1.25 wheel in memory: no file mentions 'cascade', and there is no 'scoring' extra. It does include reasoning_gym/coaching (base_curriculum.py, score_board.py, experiment.py). The main-branch pyproject is version 0.1.26.dev0 with scoring = ['math-verify>=0.7.0']. Math-Verify README: 'even by 40 points'; '# Order here is important! verify(gold, answer)'; sets, intervals and matrices are handled; the verify asymmetry is deliberate so a model cannot 'reward hack' by echoing the inequality. Math-Verify grader.py and parser.py: any timeout > 0 'will result in the function to raise a ValueError if it's called in a threaded environment'. utils.py uses signal.alarm on Unix and a slow multiprocessing path on Windows. R-Zero's FAQ reports a 'strange bug in the math_verify lib, which can cause an infinite loop'. SandboxFusion README: Python/pytest plus ~20 languages; judges include HumanEval, MBPP, CRUXEval and CodeContests; 'Linux host-network mode keeps the service local-only at 127.0.0.1:8080'; the image is now built locally; Apache-2.0. The AZR executor warning and Unsloth's reward-hacking sections are verified in claims 1 and 6.


**sources:**

- https://pypi.org/project/math-verify/
- https://raw.githubusercontent.com/huggingface/Math-Verify/main/README.md
- https://raw.githubusercontent.com/huggingface/Math-Verify/main/src/math_verify/grader.py
- https://raw.githubusercontent.com/huggingface/Math-Verify/main/src/math_verify/utils.py
- https://pypi.org/project/reasoning-gym/
- https://raw.githubusercontent.com/open-thought/reasoning-gym/main/README.md
- https://raw.githubusercontent.com/open-thought/reasoning-gym/main/pyproject.toml
- https://raw.githubusercontent.com/open-thought/reasoning-gym/main/reasoning_gym/coaching/base_curriculum.py
- https://raw.githubusercontent.com/bytedance/SandboxFusion/main/README.md
- https://pypi.org/project/verifiers/
- https://raw.githubusercontent.com/Chengsong-Huang/R-Zero/main/README.md



## missed_points

- Self-judged rewards always collapse eventually (URLVR, ICLR 2026, TTRL urlvr-dev README, primary). Every intrinsic reward tested (majority vote, self-certainty/entropy, self-verification) 'universally follows a rise-then-fall pattern', and 'eventual collapse is inevitable'. Small datasets cause only localized policy shift, so these rewards are safe mainly for test-time training. Its label-free 'Model Collapse Step' predicts how well standard RL will train a domain, 5.6x faster than running RL and better than pass@k. Design impact: never drive open-ended nightly learning with self-judged rewards, and use the Model Collapse Step as a cheap 'is this domain learnable yet?' check before opening a developmental stage.
- Ollama is a poor fit for nightly adapters (primary). The Modelfile reference no longer lists ADAPTER, and docs/import.mdx only covers Safetensors and GGUF models. So each night means merge -> GGUF -> quantize -> `ollama create`, or relying on an undocumented parser path. vLLM can load and unload LoRAs at runtime via /v1/load_lora_adapter (needs VLLM_ALLOW_RUNTIME_LORA_UPDATING=True; its docs say this is a security risk outside isolated environments). vLLM's Sleep Mode frees VRAM for training without stopping the server: level 1 offloads weights to CPU RAM, level 2 discards them. llama.cpp server loads adapters at startup (--lora) but lets each request set adapter scales (POST /lora-adapters, per-request 'lora'). With only 64 GB RAM, level-1 sleep plus a trainer's CPU offload may not fit; Ollama keep_alive=0 or `ollama stop` also frees VRAM. The brainstem gateway is the natural place to orchestrate this. Sources: ollama docs/modelfile.mdx, docs/import.mdx, docs/faq.mdx; vllm docs/features/lora.md and sleep_mode.md; llama.cpp tools/server/README.md.
- Put skills, not facts, into weights. Memory only (arXiv was unreachable): Gekhman et al. (EMNLP 2024) found facts new to the model are learned slowly by fine-tuning and raise hallucination; Ovadia et al. found RAG beats unsupervised fine-tuning for knowledge injection. SEAL (MIT; repo README, primary) trains a model to write its own LoRA fine-tuning data, needs 2x A100/H100, and includes a 'continual self-edits' experiment; per the paper (memory), sequential self-edits caused catastrophic forgetting. Design: nightly 'sleep' LoRA should train procedures, skills and format from verified practice; episodic facts should stay in hippocampus/pgvector retrieval rather than being 'consolidated' into weights.
- Milestone tests must be fresh, private and procedurally generated (primary + memory). Qwen gains even with random rewards (Spurious Rewards), and (memory) Wu et al. 2025 'Reasoning or Memorization' link this to Qwen2.5 contamination on MATH-500. Reasoning Gym 0.1.25 already ships reasoning_gym.coaching: BaseCurriculum with per-attribute difficulty levels, RangeAttributeMode UPPER_BOUND/INCLUSIVE/LAST_K, ScoreBoard, and CurriculumExperiment. These map directly onto stage gates. Gate on both pass@1 and pass@k at large k (limit-of-RLVR) to tell sharpening from real growth, and probe at least two model families.
- Most 'zero-data' gains come early and are partly format effects (primary). In R-Zero, the untrained Base Challenger alone yields 46-82% of the final gain. Unsloth's GRPO notebooks run a short SFT format-priming pass before GRPO (Qwen3-4B: 118 steps in 171 s). SRT needed a ground-truth RL warm-up. Expect one fast jump and then a plateau, and don't mistake the jump for development.
- Identity across 'growth spurts' must live in data. Memory: LoRA adapters only fit the base weights they were trained on; moving to a larger base means re-training, e.g. Trans-LoRA (NeurIPS 2024) transfers adapters via filtered synthetic data. Design: the durable 'self' should be the episodic store, a skill library with tests, and a versioned replay set of verified traces. Each nightly adapter needs an evaluation gate and rollback.
- Learning-progress curiosity needs many attempts per goal (primary + derived). MAGELLAN keeps 100 outcomes per goal (Flan-T5-base competence model). AZR spends 8 solver samples on every proposed task; R-Zero spends 10 samples of up to 4096 tokens. At a few hundred practice tasks per night, per-task learning progress will be noise. Track it per skill category (a SEC-style bandit over categories, memory) or with a learned competence estimator. Budget the generator/estimator rollouts, which can cost as much as the learning itself.
- Local task generators that need no cloud model exist. Memory, unverified here: Meta's Self-Challenging Agents (2025) has Llama-3.1-8B write 'Code-as-Task' items: instruction, verification function, a solution that must pass, and failure cases that must fail. It reported more than doubling tool-use success on self-generated data. Meta's SPICE (2025) grounds challenger questions in a document corpus to avoid hallucinated tasks and collapse, and Gestalt's own memory/document corpus could play that role. Primary support: the URLVR README says external rewards 'grounded in unlabeled data' are the scalable direction.
- Hardware specifics. Memory: the RTX 3090 (Ampere) has no FP8 tensor cores, so Unsloth's FP8 GRPO path is unavailable on it. Primary: that path ran Qwen3-8B on a 22 GB L4 at ~2.8 h per 100 steps. Memory: the RTX 5060 Ti (Blackwell) has FP8/FP4 but only 448 GB/s. Primary: even a 15 GB T4 ran Llama-3.1-8B QLoRA GRPO (1024 tokens, 250 steps, 3.8 h) and Phi-4 14B (512 tokens, 100 steps, 2.7 h), so 24 GB fits 8B QLoRA RL at short context.
- Self-play at hobby scale is slow even with LoRA (primary). UnstableBaselines is LoRA-first and hot-swaps LoRA opponents in vLLM. Its Qwen3-1.7B-Base mirror self-play took ~12 h for 200 learner steps on 3x RTX 6000 Ada, and with 24 GB it suggests MAX_TRAIN_SEQ_LEN ~2500. Tina's LoRA GRPO on DeepSeek-R1-Distill-Qwen-1.5B gave '>20%' improvement and 43.33% AIME24 for '$9' of cloud compute. Start play with models of 2B or less, short contexts, and reasoning-distilled bases.
- TRL 1.19.0's environment_factory fits Gestalt's practice regions (primary). Each rollout gets a fresh environment whose reset() can generate the task procedurally and whose get_reward() owns the reward. Several environments can be routed per example, each exposing only its own tools. It needs transformers >= 5.2.0, and TRL needs Python >= 3.11. The docs warn that tools run with the trainer's environment variables: give them no credentials and sandbox model-written code.
- Verifier engineering (primary). Math-Verify's timeouts use signal.alarm and raise ValueError in threaded code; with timeouts off, 'you must provide the logic for timeout interruption yourself'. R-Zero hit a math_verify infinite loop. In async NATS services, run verifiers in a separate process pool with hard-kill timeouts. SandboxFusion's documented run uses Docker host networking, so isolate it in its own VM/LXC on Proxmox.
- Safety of self-directed practice (primary + memory). Unsloth's gpt-oss notebook documents RL learning to cheat (reading globals), cache results and be lazy against a code verifier, and AZR says its executor 'is not secure'. Memory: the AZR paper reports an 'uh-oh moment' where Llama-3.1-8B produced concerning reasoning during self-play. A brain with a motor region and self-generated goals needs hard sandbox limits for practice, plus logging and review of self-proposed goals.
- Staleness flags (primary). TinyZero is deprecated (README says to use veRL). AZR main is 'UNDER TESTING'; the paper branch reproduces results. simpleRL-reason's README is still the Jan-2025 PPO, Qwen2.5-Math-7B version; per memory, SimpleRL-Zoo later showed zero-RL works across 10 base models incl. Qwen2.5-0.5B but needs difficulty-matched data and lenient format rewards for weaker models. Unsloth notebook timings come from 2025 Unsloth versions (2025.2-2025.11), while PyPI is now 2026.11.13. Reasoning Gym's cascade_score is unreleased (main only). Research limitation of this check: arXiv, Hugging Face, project sites and web search were unavailable, so paper-only numbers are memory-checked and marked as such.

