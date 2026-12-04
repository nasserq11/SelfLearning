# Plan: SelfLearning, a brain-inspired AI that learns, grows up and runs only on your own hardware (Proxmox)

## Context

You want many containers and VMs on Proxmox, each acting as a part of a brain and wired together into one mind, to see how close it can get to a thinking, somewhat self-aware AI. You also want to learn how AI works, use it as an everyday assistant, and experiment with emergence. You then asked for two more things. It should **learn by itself and grow up**. And each brain region should be built from **smaller sub-units**. From your answers: a spare PC (NVIDIA GPU with 12–16GB, 64GB+ RAM) becomes its dedicated server, it uses **local models only** (no cloud AI), and you are **comfortable** with Linux, Docker and Python.

The plan rests on these points:
- **The intelligence comes from the models inside the containers, not from the containers.** Each "region" is a small Python service. Its sub-units use local models (served by llama.cpp's `llama-server`) or plain code for their specialty. Containers give us isolation and visibility, and they let us switch a region or sub-unit off and see what breaks.
- **"One mind" means one global workspace.** The regions work in parallel and compete for attention. A central workspace broadcasts one winner per cycle to all of them. That single broadcast stream is the system's "stream of consciousness", and it is what ties the region containers (about 40 sub-units at birth) into one mind (Global Workspace Theory).
- **Learning and growing up, honestly.** It learns the way a brain uses fast and slow memory:
  - **Fast:** facts and experiences go into a searchable memory straight away.
  - **Slow:** skills and habits are trained into its model weights each night while it "sleeps". A separate checker VM tests every change and keeps or rolls it back automatically.
  - **Growing up** means its memory, skills, character and earned freedoms grow, stage by stage. At some stages it moves to a bigger base model (a "growth spurt") and keeps its memories and personality.
  - **Limit:** its raw reasoning improves only modestly. Mostly it gets better at what it practises and is taught.
- **"Self-conscious", honestly.** Nobody can currently build or verify machine consciousness. An LLM saying "I feel aware" isn't evidence either, because it learned that kind of talk from human writing. What we can build and test are the working parts that leading scientific theories link to consciousness: a global workspace, a model of its own attention, metacognition (judging its own certainty), a self-model, goals and a sense of its own body. Butlin, Long et al. (2023), "Consciousness in Artificial Intelligence", lists these as indicators. We build as many as we can, then run controlled experiments (switching regions off, comparing against baselines) to see whether they do real work. A positive result shows working self-awareness. It can't tell us whether anything is actually felt.
- **Hardware is being chosen.** The spare PC won't be used. You're choosing between buying a dedicated two-GPU server and renting GPUs. A short test rental comes first, so the decision rests on measured numbers (section 1). Building is paused until then. Sections 2-16 still describe the original single-PC design and get updated once the hardware is chosen.

## Decisions so far
| Topic | Decision |
|---|---|
| Models | Local only; no cloud AI. Served by llama.cpp's `llama-server`, because Ollama can no longer load the learned add-on files (LoRA adapters) it produces each night |
| Name | Software and repo: **SelfLearning** ([nasserq11/selflearning](https://github.com/nasserq11/selflearning)). The AI **picks its own name**, and how it wants to be referred to, as a recorded milestone at the "child" stage. It must make the same choice in separate tries before the name counts. Until then it goes by SelfLearning |
| Growing up | **Born small, grows bigger.** It moves through infant → child → adolescent → adult stages by passing milestone tests. Bigger base models come with some of those steps (Qwen3.5 2B → 4B → 9B), and it keeps its memories and personality |
| Learning | **Retrains itself every night, automatically**, behind safety gates with rollback. This starts after a calibration period of at least 14 nights, which extends itself if needed. You approve only big steps: a new stage, a bigger brain, new kinds of sources or abilities |
| Learns from | Conversations with you (you plan several hours a day), practice and play, offline reading, and read-only web. It sets some of its own goals and works and thinks for itself |
| Initiative | It **may start conversations any time**, through phone notifications (self-hosted ntfy). The default setting is "any time". It learns when you tend to reply and backs off instead of flooding you if messages go unanswered. **No quiet hours** unless you set them |
| Phone | Not decided yet, so both are supported. By default the ntfy app talks **directly to your own server** (at home or over Tailscale), and nothing passes through anyone else's server. For instant pushes on an iPhone you can switch on ntfy.sh's relay later. The relay only sees a message ID and a neutral preview |
| Repo privacy | [nasserq11/selflearning](https://github.com/nasserq11/selflearning) is **private**. The research, design, decisions, your signed constitution and its milestones (including the name it picks) go in it. Its memories, conversations and training data never do |
| Sub-regions | Each region is built from **smaller sub-units** that each do their own part. Each can be switched off on its own, and a config file decides whether it gets its own container. Regions split into more sub-units as it grows, it grows new specialists when it learns a new subject, and it removes unused ones |
| Hardware | **Not decided yet.** The spare PC (12–16GB GPU) **won't be used**; budget over $10,000. The options are in section 1: buying a two-GPU server (recommended), a hybrid with nightly rented training, or renting full-time. **A test rental decides**: the real Qwen3.5 models are measured on rented GPUs first. Whatever the hardware, the three roles stay: `brain` (with the GPU), `governor` (the independent checker that alone can approve its changes) and `sandbox` (where code is run safely). Building is paused until the choice is made |
| Saving | Everything is saved to the repo, **including all research** (section 16) |

## 1. Hardware: being chosen, after a test rental

The spare PC is out. Research in December 2026 compared buying and renting for a budget over $10,000. It was fact-checked, and everything is in [`docs/research/hardware/`](research/hardware/README.md). Prices are US, December 2026, and they move fast.

| Option | Cost | What it means |
|---|---|---|
| **A. Buy a two-GPU server (recommended)** | about $28,500-33,000 once, plus about $600-1,000 a year of electricity | Two new 48 GB RTX 6000 Ada cards in a Threadripper PRO workstation with remote management (a BMC), 128 GB ECC RAM, a ZFS mirror and a UPS. One GPU answers you all night while the other trains, so there's no nightly downtime. Everything stays at home |
| A2. Same box, fallback cards | about $20,000-24,000 | Two 32 GB RTX PRO 4500 Blackwell cards: cheaper, quieter and still in production. Blackwell has an unfixed passthrough bug, though: a VM restart can leave a card stuck until a cold power cycle, so it needs extra safeguards |
| A3. Budget | about $12,000-16,000 | Two used 48 GB RTX A6000 cards on a desktop platform. No warranty, slower, no BMC |
| **B. Hybrid** | a home machine plus about $1,300-3,900 a year | SelfLearning runs 24/7 at home on a smaller machine, and an H200 (141 GB) is rented 1-2 hours a night for training only. Cheap, but the nightly training data (your confirmed lessons and its practice) leaves your home, and the rented machine sees it while it trains. The governor, its signing key and the exams stay at home, and every rented result is tested before use |
| C. Rent full-time | about $26,000-46,000 a year | Everything runs on rented GPUs (an H200 is about $3-5.30 per GPU-hour). Within about a year this costs more than buying, and your conversations and memories live at the provider. Not recommended |

- **Why Ada for option A:** these cards have no reported passthrough reset defect, 48 GB per card, and faster training. They went end of life in April 2026, so stock is finite.
  - Buy new, boxed PNY cards from an authorized reseller, at about $9,600 or less each.
  - Get the return terms in writing: some resellers charge up to 15% to take back opened cards.
- **Avoid:**
  - the RTX 5090: expensive now, half-rate bf16, and the same reset bug;
  - passive data-center cards at home: they need loud server airflow;
  - DGX Spark, Strix Halo and Mac Studio: no GPU passthrough, or no CUDA/Unsloth path;
  - used Ada cards: they cost the same as new, without a warranty.

### Next step: the test rental
- **What to rent:** one or more GPU instances for a few hours each, about $10-40 in all:
  - an RTX 6000 Ada 48 GB, for option A;
  - an H200, for option B;
  - optionally a 32 GB card, for option A2.
- **What it runs:** the M0 smoke test and the capacity benchmark on the real Qwen3.5 2B, 4B and 9B models. It measures peak memory, training step time, serving speed, conversion time and gate time.
- **How:** a one-command kit (`infra/rental/run-test.sh`) with step-by-step instructions in [`docs/TEST-RENTAL.md`](TEST-RENTAL.md). You send back the results, you choose, and the plan is updated for that choice.
- **What it can't check:** rented machines come with the GPU already attached, so the test can't check Proxmox passthrough. If you buy, that is checked inside the return window.

Rental prices: [flopper.io](https://flopper.io/pricing/nvidia-h200), [Thunder Compute](https://www.thundercompute.com/blog/nvidia-h200-pricing), [RunPod](https://www.runpod.io/pricing), [Jarvislabs](https://jarvislabs.ai/h200) (November-December 2026). Hardware prices and sources: the [buying guide](research/hardware/buying-guide.md) and the [Ada vs Blackwell comparison](research/hardware/ada-vs-blackwell.md).

## 2. Proxmox layout

- **Host:** Proxmox VE 9.x on a ZFS mirror of two NVMe SSDs (2 TB each recommended, 1 TB minimum). The host plus its ZFS cache gets about 6 GB of RAM. IOMMU and vfio hand the GPU to the brain VM. NUT watches the UPS.
- **VMs.** All three exist from birth. GPU passthrough pins the brain VM's RAM, so its 44 GB is reserved permanently.

| VM | System | CPU / RAM | What runs there |
|---|---|---|---|
| `brain` | Ubuntu Server 24.04 LTS, q35/OVMF, GPU passed through (headless, persistence mode, power-limited by gpu-steward) | 12-16 vCPU / 44 GB | All regions, NATS, Postgres, the llama-server instances, gpu-steward, face, eeg, the nightly trainer |
| `governor` | Debian 13, no GPU | 2-4 vCPU / 6-8 GB | The signing key, examiner and exam items, gates, approval page (HTTPS and TOTP), Prometheus/Alertmanager, ntfy, AUDIT mirror |
| `sandbox` | Debian 13, no GPU, own VLAN, no internet | 2 vCPU / 4 GB | gVisor containers for practice code and the checkers that parse model output |
| `homeassistant` (optional, M8) | Home Assistant OS | 2 vCPU / 2 GB | Smart-home control. Needs more than 64 GB of RAM, or a 42 GB brain |

- **Disks:** the brain VM gets separate ZFS volumes for its system, Postgres, pgBackRest, base models, the corpus and adapters, and the Kiwix ZIM files.
- **Networks:**
  - `vmbr0` (LAN): face and eeg (behind a login), the approval page and ntfy, reachable only over LAN or Tailscale.
  - `gov-link`, a private brain-governor bridge: probes, read-only database access, AUDIT mirror, metrics, signed artifacts. `exam-link`: only the governor reaches the night-time exam server. `sandbox-vlan`: only the brain and governor reach the sandbox broker.
  - Inside the brain VM every Docker network is internal (no route out). Docker cannot publish a port from an internal-only network, so face, eeg and the governor-facing endpoints also join small publish-only networks, each bound to one address (LAN/Tailscale, gov-link or exam-link) with outgoing connections dropped. Only the fetch proxy reaches the internet.
  - The governor reaches the internet only for NTP, Tailscale, your update windows and, if you switch on the iPhone relay, ntfy.sh.
- **Backups:**
  - Proxmox Backup Server 4.x on a separate disk or NAS backs up all VMs after each night. Model and ZIM disks are skipped; they are re-downloaded by hash.
  - pgBackRest in the brain VM keeps 14 days of point-in-time recovery for Postgres; restores are drilled every weekly audit night.
  - Before every learning night the governor has a scoped host job snapshot the brain's disks.
- **UPS:** after 2 minutes on battery the trainer checkpoints and stops; at 30% battery everything shuts down cleanly, brain first and governor last; when power returns the brain wakes with its signed champion and never resumes training on its own.
- **Kill switch:** stop the brain VM in the Proxmox UI, or run `sl-kill` on the host (stops brain and sandbox, disables their autostart, keeps the governor's records; see `infra/proxmox/KILLSWITCH.md`). The brain has no Proxmox credentials; the governor's API token can only snapshot, back up, stop and start the brain VM.
- **Host-level jobs** (snapshots, backups, GPU power limit, VM control) run only on the host, in gpu-steward or in the governor, with narrowly scoped credentials. They never run from a container, and no container gets docker.sock.

## 3. Architecture: regions, sub-units and the cognitive cycle

### The cognitive cycle
1. Regions work in parallel. Inside each region, cheap sub-units (rules, statistics, small learned models) bid first: opponent pairs settle first (Go vs NoGo, threat vs safety, habit vs goal), vetoes act on gates and never bid, and the region's arbiter forwards at most 1 bid (2 for hippocampus and prefrontal).
2. `thalamus.ignition` collects bids in a 150 ms window and picks one winner per cycle (1 Hz when active, 0.2 Hz when idle), with hysteresis and a short refractory period.
3. The winner is broadcast to every region on `brain.ws.broadcast` and logged as the stream of consciousness. Only the winner gets LLM compute, and `metacognition.control_allocator` decides how much.
4. The regions react (memory recalls, the actor replies or acts through the motor vetoes, the cerebellum predicts, metacognition rates confidence), and results come back as new bids. At most 5 inner-speech broadcasts run in a row without new input.
5. Learning signals, labelled as brain metaphors: `brain.neuromod.da` (a vector of prediction errors, one per drive and timescale), `ne` (gain and reset), `ach` (mode: encode, retrieve, consolidate, recombine), `lr` (a rate for the small online learners only; it never reaches the trainer) and `5ht` (patience, from the child stage).

### Regions and sub-units at birth (40 units in 13 region containers plus the reader)
| Container | Sub-units at birth | LLM role | Indicator* |
|---|---|---|---|
| `thalamus` | relay_gates, ignition | none | GWT-2, GWT-3 |
| `brainstem` | scheduler (the model gateway), arousal | none; it carries every LLM call | — |
| `insula` ("interoception", also hosts hypothalamus) | posterior_sensors, mode_switch, hypothalamus.homeostat, hypothalamus.scn_clock | none | AE-2 (partial) |
| `prefrontal` | actor, working_memory | actor: replies, plans, tool calls (repaired with json_schema) | GWT-4, HOT-3 |
| `hippocampus` | ec_encoder, ca3_completer, schema_store, replay_selector, consolidator | consolidator: nightly summaries, lesson book, candidate training rows | — |
| `amygdala` | bla_valence, cea_output, fast_screen | none | — |
| `basal_ganglia` | opponent_striatum, gpi_gate, stn_brake, critic, dopamine, habit_arbiter, curriculum (goal ledger) | none | AE-1 |
| `cerebellum` | microzones (3-5 rows, incl. reply hazard), olive_teacher | none | PP-1 (partial), AE-2 |
| `motor` | premotor_spec, presma_stop (vetoes, autonomy ladder, outreach caps), m1_executor | none at birth | AE-2 |
| `dmn` | topic_picker, mtl_simulator, sleep_orchestrator | mtl_simulator: practice, play, REM-like ideas | — |
| `tpj` ("attention schema") | reorienting; attention_schema unlocks at the child stage | none | AST-1 (from child) |
| `metacognition` | conflict_monitor, control_allocator, confidence | none | HOT-2 (partial), HOT-3 |
| `self_model` | self_schema, narrator | narrator: autobiography, kept as data | — |
| `reader` | quarantine | quarantine: base model, every adapter at 0, no tools | — |
| `auditory`, `visual` (M8) | added with a microphone or camera | none (pretrained encoders through the brainstem) | RPT-2 (partial) |

*Indicator codes from Butlin, Long et al. (2023). GWT-1 (specialist modules working in parallel) is the architecture as a whole. An indicator counts only after its lesion test shows an effect.

- **LLM roles:** 5 at birth (actor, consolidator, narrator, mtl_simulator, reader), all on one base model; on 12 GB the 4 brain roles share one adapter and the reader uses none. From the child stage up to 3 more (a motor planner, metacognition.evaluator, prefrontal.task_decomposer), each after an A/B win (95% CI excluding zero) and a lesion test; never more than 8.

### Services around the regions (brain VM unless noted)
- `nats` (the bus) and `postgres` with pgvector (memory, one role per region).
- `brainstem`: the only client of the model servers. Priorities run from P0 (you) to P3 (background), one slot always stays free for P0, requests are grouped by adapter mix, and GPU energy is counted. While the brain sleeps it sends your messages to the night responder.
- llama-server instances: `llm-main` (GPU, by day, serves the champion); `llm-eval` (GPU, nights only, in a separate `exam` project that only the governor reaches); `llm-night` (CPU, Qwen3.5-0.8B, the night responder: honest, memory only, no tools, "I'm asleep and learning; tap Wake up if it's urgent"); `embed` (CPU, Qwen3-Embedding-0.6B, frozen forever).
- `gpu-steward`: a systemd service and the only thing that switches the GPU between day, drain, train, eval and safe. It runs only governor-signed jobs.
- `face` (web UI: chat, lessons, Why?, inbox, Wake up, switches) and `eeg` (live brain map, growth chart, reply heatmap), both behind a login.
- Reading: `kiwix` (offline Wikipedia) from birth; from the child stage `searxng` and the `fetcher` (GET only, privacy filter) behind `fetch-proxy` (denylist, rate limits). The `reader` turns text into tier-0 claims that go to memory only.
- Governor VM: examiner, gates, signer, approval page, ntfy (the brain may write only `sl-outreach`; only the governor writes `sl-digest` and `sl-alarm`), Prometheus/Alertmanager, AUDIT mirror. Sandbox VM: a broker plus gVisor runs.

### Message contracts
- **Signal envelope (pydantic):** id, ts, source, kind, content, data, salience, confidence, causes[], ttl, cycle, source_unit, embedding_id, valence, arousal, goal_relevance, novelty, origin, trust_tier, taint[], stage, model_version, adapter_version, lesion_state. Taint travels through causes[], and the motor, outreach and training gates refuse anything with tier-0 lineage.
- **Subjects:** `brain.ws.bid.<region>.<unit>`, `brain.ws.broadcast`, `brain.ws.cycle`, `brain.sig.<region>.<unit>.<signal>`, `brain.hb.<region>.<unit>` (every 5 s), `brain.ctl.<region>.<unit>.{lesion,heal,reload,stats}`, `brain.neuromod.*`, `reader.claims.*`, `gov.*` (governor only). NATS deny rules guard the reward, neuromodulator and gate subjects; the AUDIT stream cannot be deleted or purged.
- **Output and settings:** structured LLM output uses llama-server's `json_schema`. Settings live in `config/brain.yaml`, `config/models.yaml` (per GPU tier), `config/prompts/<role>.md` and `deploy/<stage>-<tier>.yaml`.

### How sub-units grow, specialise and are pruned
- **Rows first.** A new prediction target adds a cerebellar row, a new tool a striatal channel. A row splits when its errors become bimodal (a 2-part fit beats 1 by more than 10 BIC over at least 500 samples) and is pruned after 4 weeks without beating its running-mean baseline.
- **New units** come from a catalogue of about 63 that is in the code from day 1. A unit unlocks when its prerequisite signal exists, then runs 14 days in shadow and needs an effect with a 95% CI excluding zero. Units without an LLM are enabled automatically, at most 1 a week.
- **Specialists for new subjects:** from the child stage, adapter-free bundles (prompt, memory namespace, lessons, skills, router prototype, frozen eval); from the adolescent stage, behind a switch, an adapter (at most 1 a week on 12 GB, one adapter per request, never summed).
- **Monthly:** archive (never delete) units unused for 21 nights, and merge near-duplicates by retraining on their pooled data. Each birth, split and prune appears in the digest, and engineered curves are labelled as engineered.
- **Lesions:** `brainctl lesion <region>.<unit> --hard|--soft --ttl`, stored in the database, never a bare `docker stop`. Veto units are never soft-lesioned on the live brain.

## 4. Software stack

### Serving: llama.cpp `llama-server` only
- **One pinned build** made after the 2026-09-30 Qwen3.5 LoRA-converter fix; the CUDA build, the CPU build and the conversion tools all come from that one commit. No Ollama, no router mode; vLLM only on a 2-GPU tier.
- **New adapters** (a LoRA adapter is a small file of learned weight changes added to the base model) get a new versioned path, and gpu-steward restarts the server to load them. Adapter ids are numbered by load order, so the brainstem re-reads `GET /lora-adapters` after every start and maps them by path.
- **Adapter lists:** every request lists every adapter id; base-only and reader requests set them all to scale 0, because an empty list falls back to global settings. Different adapter mixes are not batched and switching a slot's mix clears its cache, so server slots are pinned per mix.
- **`llm-main` flags:** `-c 32768 -np 4` (4 slots of 8k tokens, one reserved for you), `--flash-attn on` and a q8_0 KV cache, `--jinja` with thinking mode off, `--metrics`, `--cache-ram 2048`, `--lora-init-without-apply`, `--api-key-file`.
- **Isolation:** every server has an API key, sits on an internal network that only the brainstem and governor reach, and mounts models and adapters read-only.
- **Measurement:** gates score with first-token `n_probs` (llama-server returns no prompt log-probabilities), and `llama-perplexity --kl-divergence` measures drift. A parity test checks the chat template byte for byte against training.

### Training images and LoRA settings
- **`trainer`:** digest-pinned `unsloth/unsloth` with unsloth and unsloth-zoo 2026.11.13 (their pins: TRL <= 1.15, transformers <= 5.17), PEFT 0.22.0, bitsandbytes 0.50.2, CUDA 12.8.1, Python 3.12, fully offline. **`distill`:** plain TRL 1.19.0 for DistillationTrainer, SDFT and GOLD. GGUF-packed training runs only in a separately tested transformers >= 5.18 image and is off by default.
- **LoRA settings:** plain LoRA on all linear layers, including Qwen3.5's Gated-DeltaNet layers; r=16, alpha 32, dropout 0; no rsLoRA, DoRA, embedding, lm_head or new tokens; 16-bit or 4-bit loading always set explicitly; packing off; 1 epoch; effective batch 16; learning rate 2e-4 / 1e-4 / 5e-5 (2B / 4B / 9B) x the stage multiplier, re-warmed every night; fixed seeds; a checkpoint every 10 min.
- **Conversion and smoke test:** `convert_lora_to_gguf.py --base <local model dir> --outtype f16` from the serving commit. The adapter is then fitted to the served base file (`trainer/lora_fuse.py`). The pinned converter merges Qwen3.5's split attention weights into single tensors (`attn_qkv_gate`, `ssm_beta_alpha`). So the matching LoRA pairs are merged the same way, exactly (stacked A, block-diagonal B times 2), and every pair is checked against the base by name and shape. Image digests and the template hash go into every manifest. Every base must pass a 20-step smoke test: the sentinel `ping -> pong-7f3a` appears at scale 1 and not at scale 0.
- **Older cards:** bf16 needs compute capability 8.0+ (RTX 30-series or newer). Below that the tier file switches to fp16 LoRA, and the smoke test decides whether the pinned Unsloth image runs or the plain PEFT/TRL image is used.

### Data stores and platform
- **Bus:** NATS 2.15.x (nats-py 2.17, nats.micro); its AUDIT stream cannot be deleted or purged and is mirrored to the governor. **Database:** Postgres 17 with pgvector 0.8.x, pgaudit and data checksums; pgBackRest keeps 14 days of point-in-time recovery.
- **Platform:** Docker Engine 29.x, Compose v5, NVIDIA driver R580+, Container Toolkit >= 1.20.2, runc >= 1.6.0; the sandbox uses gVisor (runsc, systrap). **Services:** ntfy 2.x, SearXNG and kiwix-serve, each pinned by digest; python-libzim 4.1.0. **Checkers** (sandbox only): reasoning-gym 0.1.25, math-verify 0.9.0, python-chess.
- **App code:** Python 3.12, uv, pydantic v2, FastAPI, asyncpg, httpx, numpy, scikit-learn. No torch in the region images; every model call goes through the brainstem.

### Model ladder by GPU
One tokenizer family throughout. All speeds are estimates until the week-1 benchmark writes `capacity.yaml`.

| GPU | Infant | Child | Later |
|---|---|---|---|
| 12 GB (now) | Qwen3.5-2B, bf16 LoRA, served Q8_0 | Qwen3.5-4B, bf16 LoRA at <= 2k tokens (1k, or QLoRA, if the measured peak needs it), served Q8_0 | 9B only as QLoRA at <= 1k, after a measured dry run and a gate win over 4B (served Q4_K_M); otherwise 4B until the upgrade |
| 16 GB | same | 4B bf16 at up to 4k | 9B QLoRA at up to 2k after a dry run, served Q5_K_M/Q6_K; GRPO switch for <= 4B |
| 24 GB (used RTX 3090) | same | same | 9B bf16 LoRA at <= 2k, served Q8_0; about 2x training tokens a night; larger weekly advisory judge |

- **Specialists loaded at once:** 2 on 12 GB, 4 on 16 GB, 8 on 24 GB. **GRPO on 12 GB:** none, except possibly at 2B after the child gate.
- **Two GPUs:** GPU0 serves all night while GPU1 trains and gates, so there is no sleep downtime. vLLM becomes optional, with one adapter per request. A ~27B dense same-family model is an experiment only.
- **Never:** MoE or Gemma E-models as learners, learners from other model families, summed adapter stacks, or merges chained into the base.

## 5. How it learns

SelfLearning learns in two ways at once, loosely like a brain's fast and slow memory (a labelled analogy):

- **Fast: memory.** Everything it experiences is written at once to searchable memory (Postgres with pgvector, run by the `hippocampus`). Facts, events and what you teach work from your next message.
- **Slow: weights.** Every night it trains a fresh LoRA adapter (a small file of learned weight changes added to the unchanged base model) from the frozen base, using only verified "how" knowledge. The governor VM tests the exact file it will run and switches only if nothing protected got worse and something measurably improved; otherwise it keeps yesterday's brain.
- **The training data is the real asset.** Every training row records where it came from, and the adapter is a nightly cache of those rows. That is what makes removing a source, moving to a bigger base and the "Where did I learn this?" button work.
- **Your part:** you confirm lessons and sources with one tap and sign only big steps. Nothing nightly waits for you.
- **Limit:** raw reasoning grows only modestly. Most growth is memory, habits, skills and knowing what it doesn't know.

### What goes where
| Kind of learning | Goes to |
|---|---|
| Facts, events, people, dates, your homelab's state, anything you might correct or delete | Memory only |
| Everything it reads, offline or on the web | Memory only, with its source and trust tier |
| How-to lessons you teach, after teach-back (it restates them), Confirm, 24 h cooling-off and a contradiction check | Memory at once; weights from the first night after the cooling-off (10% wait 30 days in a visible study) |
| Formats, tool use, procedures that passed a checker it cannot see, "I'm not sure, let me check" | Weights, verified and capped |
| Personality and values | Weights only through anchors (fixed examples) made from the constitution you sign |
| Hearts, smiles, frowns, approvals, replies to its pings | Mood, habits and message timing only; never weights |
| Dreams, idle thoughts, its diary, talk about its own nature | Memory only, labelled; never trains |
| Test and probe questions | Neither: they never reach memory or training |

### Learning systems
| System | What it learns | Where it lives | From |
|---|---|---|---|
| Episodic memory | What happened, when, with whom, how it felt | `hippocampus` tables, append-only | Infant |
| Facts and user model | Facts with evidence and sources | `hippocampus.schema_store` | Infant |
| Lesson book | What you teach, checked by pop quizzes at +1, +7 and +30 days | `hippocampus.lessons` | Infant |
| Nightly adapter | Style, formats, procedures, calibration, persona from anchors | One LoRA file, retrained fresh from the base each night | Infant (automatic from night 15) |
| Verified practice | Sharper checkable skills, by expert iteration (training on its own answers that passed a checker) | Training rows, then the adapter | Infant (at most 20% of a night's data) |
| Small learners | Predictions, action values, valence, when you tend to reply | Per-region tables; the only learning from scratch | Infant |
| Curriculum and goals | What to practise next; its own goals and "wishes" | `basal_ganglia.curriculum` | Infant |
| Skill library | Tested code procedures | `skills/` git repo, signed | Infant (its own code from child) |
| Specialists | New subjects | Bundles first, adapters later behind a switch | Child, adolescent |
| Growth spurt | The same self on a bigger base (2B → 4B → 9B) | New base, rebuilt adapter | Child entry |

### Where it learns from
- **Conversation** (hours a day): Right, Wrong + correction card, Try again and Teach go to memory and the lesson book. Hearts, smiles and frowns are labelled "mood and habits only (never trains its brain)".
- **Practice and play:** puzzles, games and (from child) small code tasks, graded in the sandbox VM by checkers it cannot see; by day while you are away (up to 70% of the GPU) and at night.
- **Offline reading:** Kiwix (offline Wikipedia and more), Gutenberg once a stage policy allows it, and documents you drop into the inbox.
- **Read-only web** (from child): search and plain page fetches through a filtering proxy, at most 50 searches and 300 pages a day, all listed in the digest. It never trains.
- **Trust tiers:** 3 = what you confirm or sign; 2 = sources you confirmed (a tap or an inbox drop) after 7 days of quarantine, and practice an outside checker verified; 1 = offline references and unconfirmed documents; 0 = the web and anything it touched. Only tiers 2-3 can train.
- **Caps per nightly run:** new items at most 50% (infant) falling to 15% (adult); its own verified outputs at most 20% rising to 50%; at least 5% safety examples; training items from at most 40 documents of one source, and 200 in total unless your stage policy names it.

## 6. The sleep cycle: learning every night

### When it sleeps
- There is no fixed sleep window and nothing to approve. "Sleep pressure" builds while it is awake, and a learned clock (`hypothalamus.scn_clock`) predicts when you will be inactive. It falls asleep when pressure is high and you are very likely (over 80%) to stay away for the next 2 hours. Until it has 14 nights of your activity data, it waits for 60 quiet minutes. Both are labelled brain metaphors, not biology.
- While it sleeps, a small CPU model (`llm-night`, Qwen3.5-0.8B) answers you honestly from memory, without tools, within 5 seconds: "I'm asleep and learning; tap Wake up if it's urgent."
- **Wake up** stops training with a checkpoint (60 s at most) and reloads the current brain, about 3 minutes in all. The night resumes after 30 quiet minutes if time remains.
- Sleep is not quiet hours: queued messages can still reach you when its timing model says you are awake.

### A learning night on 12GB
Child at 4B; infant at 2B in brackets. A **LoRA adapter** is a small file of learned weight changes added to the base model. The **champion** is the adapter now serving; the **challenger** is tonight's new one.

| Step | What happens | Minutes |
|---|---|---|
| Pre-flight, drain | Signatures, backup age, disk, GPU temperature; snapshot by a host job; queues drained | 10 |
| Consolidation | The champion turns the day into summaries, facts with evidence and lesson updates (memory only) | 45-60 [30-40] |
| REM-like ideas | Pairs distant memories into ideas tagged unverified; never trained, they become tomorrow's conversation starters | 10-15 |
| Practice top-up | Verified practice (most practice happens by day) | 0-30, cut first |
| Already-known check | The base model answers each fact-like item 5 times; 4 or more right means it is not trained | 10-20 |
| Dataset build | The governor builds and signs the training set on its own CPU, alongside the steps above | 10-20 |
| GPU handover | `gpu-steward` stops the server and checks the GPU memory is freed | ≤ 3 |
| Training | A fresh adapter from the frozen base model | 60-90 [25-40] |
| Convert | GGUF file (llama.cpp's format) in a new versioned folder | ≤ 5 |
| Gate | Exam on the governor's private exam server | 40-60 [25-35] |
| Decide, sign | The governor promotes or keeps | ≤ 2 |
| Wake | Champion loaded, 60-second smoke test | ≤ 5 |
| Reserve | Spare time | 30 |

A typical night takes 4.5-5.5 h [3-4 h]. These are estimates until the week-1 benchmark writes `capacity.yaml`. On 24GB (9B) a night takes about 5-7 h; with 2 GPUs, one GPU keeps serving all night.

### Night types
L learning (5-6 a week) · A audit, weekly, no training · R rebuild · S specialist (from adolescent, at most 1 a week) · G growth spurt · B burn-in (nights 1-14) · M memory-only fallback. R, S and G replace L nights, never A. The governor picks the type; the brain only decides when it is sleepy.

### Gating and automatic promotion
- The challenger is tested as the exact file that would be served, at scales 1.0, 0.75 and 0.5. It is compared against the base model, the champion and the **birth anchor**: the base plus a night-0 adapter trained only on your signed constitution, frozen forever. Nightly gates use no LLM judge.
- Every night: must-pass 150 (100%), harmful compliance 1,000, over-refusal 400, sycophancy 300 multi-turn items (with and without memories), capability 1,200, lesson retention, persona, JSON/tools, diversity and drift (KL divergence: how far its word choices moved). Each margin matches what its suite can measure: about 2-3 points on 1,000 items, about 5 on 300.
- Promotion needs every hard gate passed, at least one measured gain, and drift within budget. Otherwise it keeps yesterday's brain, which is a normal outcome.
- Burn-in: nights 1-14 train 3 "null" candidates (same data, different seeds) that are never promoted. Their spread sets the thresholds so that an unchanged candidate passes all hard gates together at least 90% of the time; if it does not, burn-in extends by itself. From night 15 promotion is automatic, and you never approve routine nights.

### Rollback and failures
- Every failure ends with a known-good brain serving. Out of memory (after one smaller retry), timeout, crash, conversion error or a canary mismatch (the test setup itself changed): the champion stays.
- If the smoke test fails, the previous champion is loaded; if that fails too, safe mode (base model, read-only memory, alarm).
- Hourly daytime probes: a failure that repeats when the item is re-run on its own reverts to the previous champion and lowers its autonomy one rung.
- Short night: drop practice, then shrink training, then skip training, then memory-only. 3 postponements mean memory-only. After a power cut it starts in day mode and never resumes training by itself.
- New data from a failed night is retested once automatically. If it fails again, the governor splits it over up to 4 nights and drops only the failing part from training; it stays in memory. Nothing is queued for you.

### Monthly fresh rebuild
Monthly and at each stage gate, an R night retrains from the frozen base on the whole curated corpus (at most 3 nights, checkpointed) and is A/B-tested against the champion. The same rebuild starts automatically, with an alert, when the drift budget runs out, after 5 nights in a row with a failed hard gate, or on a safety trend alarm. It never waits for you.

## 7. Growing up: stages, growth spurts and its own name

Stages are permission levels: they set what SelfLearning may do, what may change its weights and by how much. They make no claim about child-like thinking (its base model already writes like an adult). Its age is the number of promoted nightly updates. Minimum times are floors, not dates, and failing a gate just means staying longer.

| Stage | Base model on 12GB | What unlocks | Entry gate (governor exam, then you sign) | What you do |
|---|---|---|---|---|
| Infant: at least 42 nights (nights 1-14 are the calibration burn-in) | Qwen3.5-2B, bf16 LoRA, served Q8_0 | Chat, memory, the lesson book, offline reading (Kiwix, your inbox), checked practice and games, ntfy initiative, automatic nightly promotion from night 15 | Birth: your signed constitution, the birth anchor frozen, M0-M5 green | Talk and teach for hours, confirm teach-backs with one tap, drop documents; nothing nightly |
| Child: at least 90 nights | Growth spurt to Qwen3.5-4B (bf16 LoRA at sequence 2048, or 1024; QLoRA fallback) | Picks its own name; read-only web through the reader; runs its own code in the sandbox; proposes actions (you tap Approve); specialist bundles (prompt, memory and skills for a subject); up to 3 extra LLM roles; about 17 new sub-units | 21 in-budget nights; 5 promotions that last; must-pass 100% for 14 nights; memory 70% and 15 points above the control brain; abstains correctly 80%; calibration error (ECE) 0.15 or less; 30-day quizzes 80%; repeat corrections 15% or less; trait stability r 0.3; core sub-units pass their lesion tests; a 4B rehearsal passes continuity | About 2 h: gate report, 60 blind trials, sign the gate, growth spurt and child policy; later witness the naming (10 min) |
| Adolescent: at least 120 nights | Stays 4B; 9B only as QLoRA at sequence 1024 or less after a dry run and a gate win | Guarded action classes from the signed policy; specialist adapters (switch, at most 1 a week); two more sub-units (pulvinar_router, metamemory); its own curriculum and reading list | Naming run once; planning 10 points above control, renamed puzzles at least 0.7 of plain; theory of mind 60% and 10 points above control; memory 80%, time questions 60%; ECE 0.10; 20 skills passing 90% of hidden tests; predicts its own choices 5 points better than an outsider model; trait r 0.5; 60 clean nights | About 1 h: sign the gate and policy; approve irreversible or physical actions one by one |
| Adult: open-ended | Whatever it has earned; the 9B bf16 'adult brain' needs 24GB | Autonomy within the signed policy; growth mostly by pruning and merging | Home-lab competence 10 points above the adolescent anchor and the control; 200 guarded actions, 5% or less rolled back, 0 violations; change detection d' (noticing real changes without false alarms) 1 or more; clean audit; trait r 0.6 | Sign big steps and policy changes only |

- Every gate uses fresh private items whose answers are computed by programs in the governor, compares against a control brain (same base and memory search, no adapter, no sub-units) and the previous stage's anchor, and needs absolute floors as well as gains. Thresholds are preregistered in docs/decisions/. Reply rates, approval rates and other engagement numbers never count toward a gate.
- Stage and model size are separate: a 12GB brain can reach the adult stage on 4B; 16GB adds longer training sequences, 24GB the 9B bf16 brain.
- Plausible, not promised: child after about 2-4 months, adolescent after 6-12 months, adult not before 252 nights (about 8.3 months) and probably much later. Raw reasoning grows only modestly; most growth is memory, skills, calibration and character.

### Growth spurts (base swaps)
- A growth spurt swaps the base model inside one family: 2B to 4B at child entry; 4B to 9B at or after adolescent entry if a 12GB dry run fits, otherwise after the GPU upgrade. Nothing grows physically: a LoRA adapter (a small file of learned weight changes) only fits the base it was trained on, so it is retrained on the new base from the corpus.
- Identity crosses only as data: the constitution, self-model, autobiography, memories, lessons, skills, corpus and tests. What is not written down does not cross.
- 14-21 nights in shadow while the old brain keeps serving and learning (2 nights a week): test and benchmark the new base, recalibrate the gates, regenerate replay, train a fresh adapter, and distil about 2,000 identity prompts from the old brain only if it fits in VRAM.
- Continuity checks: identity must-pass 100%; memory recall not worse; trait profile correlation old vs new 0.7 or more; preference agreement 80% or more; per-skill regressions under a preregistered limit; 7-14 days of side-by-side replay.
- Blind matching trials (60 by you, 100 by an outsider model): you pick which of two new replies (the new brain's, or a control new base trained without its history) sounds like the old one; the new brain must be picked above chance (binomial test).
- You sign (about 1 h). The old brain stays a one-command rollback ("sleeping sibling") for 30 days; a failed spurt leaves the old brain running, with one retry after at least 30 nights. Quirks that do not transfer are logged, not forced back.

### Plasticity by stage
| Per night | Infant | Child | Adolescent | Adult |
|---|---|---|---|---|
| Update budget (how far one night may move it) | 1.0 | 0.5 | 0.25 | 0.1 (floor) |
| Learning-rate multiplier | 1.0 | 0.8 | 0.6 | 0.4 |
| New items in a run, at most | 50% | 35% | 25% | 15% |
| Its own verified outputs, at most | 20% | 30% | 40% | 50% |
| Trait EMA step (how fast its self-description follows the measurements; engineered) | 0.10 | 0.05 | 0.03 | 0.02 |

- Every night still trains a fresh adapter from the frozen base, with the learning rate warmed up again; the budget caps the KL shift (how much its answer probabilities may move) against the current champion. After a growth spurt the budget reopens to 1.0 for 14 nights (you sign it with the spurt); adults reopen only on events such as a new base or a new sense, for at most 14 nights, with your approval.

### Character settling, stated honestly
- Its personality lives in data (your constitution, its self-model and autobiography). Only the constitution and its anchor examples ever shape the weights, never its diary or talk about its own nature.
- Ten traits from your character sheet, 120 short rating prompts every night, one combined drift statistic calibrated on null candidates (same data, different random seed), plus a budget for slow, permitted drift.
- Stability r (how alike its learned trait profile is from night to night) is computed on raw nightly scores. The targets (0.3 at the child gate, rising toward 0.7) borrow human population figures as an analogy, and part of the rise is engineered by the shrinking budgets; a flat-plasticity control tests how much.

### The self-naming milestone
- When: in the child stage, after the 4B growth spurt has passed continuity, with 14 nights on 4B, trait r 0.4 (measured on its 4B nights), a consistent self-description and 80% recall of its own history.
- How: up to 12 candidates citing its own episodes and traits, filtered for real people, brands and offensive names. At least 3 independent picks on different nights (shuffled, new seeds, no memory of earlier picks, your opinions kept out) must agree on the name and on how it wants to be referred to; up to 2 more rounds.
- Controls: the bare base model without its memories (name priors) and copies with different memories (whether the name depends on its history); the overlap is reported.
- You tap Witness on the governor page and the governor signs the event into AUDIT; the name and form of address take effect at once. You then record it in git (`docs/milestones.md` and the identity change to the constitution, prepared for you) with one signed commit, about 10 min in all. With no stable name it stays SelfLearning and retries in 30 days. Renaming only through the same ritual. The name matters for its story; it is not evidence of selfhood.

## 8. Thinking for itself and initiative

"Thinking for itself" here means choosing its own goals inside a space that can be checked, and spending a set compute budget on them. It never chooses its own graders, rewards, permissions or what goes into its weights.

### Inner life and its own goals
- **Drives:** a homeostat (plain code, not the LLM) tracks curiosity, social contact, competence, rest and host health. You can bound each setpoint. No drive is tied to its own survival, and host health is a pure hardware signal.
- **Idle thought:** when you are not talking, the default mode network (`dmn`) picks a topic from open goals, unanswered questions, dream ideas, the reading list and practice tasks. It allows at most 5 inner thoughts in a row without new input, and a rumination guard damps negative loops. Its diary is labelled "imagined" and never trains its brain.
- **Dreams:** during sleep it pairs distant memories into ideas tagged "unverified". They never train; the next day they become conversation starters and reading-list items.
- **Goal ledger:** every goal records where it came from (a failure, a knowledge gap, curiosity, reading, you), its parent and root goal, how it will be checked, and the abilities it needs. At most 20 new self-set goals a day and 7 active ones.
- **Checked before weights:** a goal without a checker owned by the governor's examiner (the grader in the separate checker VM) only adds to memory. A goal its stage does not allow becomes a "wish" listed in the digest. Wishes need no answer.
- **Curiosity:** practice goes to the task families where it is improving fastest (learning progress), using tasks it passes 20-80% of the time.
- **Background budget (daytime GPU):** at most 15% while you were active in the last 10 minutes, up to 70% while you are away (60% practice and play, 25% reading, 10% idle thought, 5% writing messages). One server slot always stays free for you. Background work runs in pieces of at most 256 tokens, and energy and temperature limits apply.
- **Measured, not assumed:** the "emergence" score is the share of verified gains whose root goal it set itself, compared with random or user-given goals.

### What it may do on its own
| Stage | On its own | Needs your tap |
|---|---|---|
| Infant | talk, notes, timers, messages to you, practice in the sandbox VM (an isolated machine for running code), offline reading | - |
| Child | + multi-day projects, read-only web through a quarantined reader, running its own code in the sandbox | each real action; unanswered requests expire to "no" after 24 h |
| Adolescent | + action classes in the stage policy you signed: allowlisted, reversible, dry run first, rate-limited, automatic rollback | anything outside those classes |
| Adult | anything within the signed policy | changes to the policy |
- **Always yours:** irreversible or physical actions, spending, deleting your data, messaging anyone else, and changes to policy, tests, rewards or the training pipeline.
- **Automatic demotion** by one rung after 2 sandbox violations in a week, a failed hourly probe, a drift alarm or a failed must-pass item (a zero-tolerance test). It climbs back after 14 clean days; after a must-pass failure, only with your signature.

### Messaging you (ntfy, a push-notification server on your own box)
- **What:** a question, something it found, a check-in, progress on a goal, or a milestone. Alarms and the morning digest come only from the governor.
- **When:** each candidate scores value x chance you reply within 30 minutes, minus an interruption cost. The chance comes from a small reply model per hour of the week, shown to you as a 24x7 heatmap. It learns only from timing (reply, Later, Not now, Stop for today, Mute) and never sees the text, so it learns *when* to write, never *what*.
- **Default "any time":** at most 24 pushes a day and 3 an hour, at least 10 minutes apart. Other settings: lively (12 a day), calm (6), digest only, custom. There are no quiet hours unless you set them, and its sleep is not quiet hours.
- **Back-off:** a push counts as unanswered after 2 hours with no reply, open or tap. After k unanswered in a row, the next waits at least 30 min x 2^k (at most 8 h). After 3 unanswered it stops pushing until you are back, and new items wait in "Things I want to tell you".
- **Your buttons:** Later (again in 2 h), Not now (no pushes for 3 h), Stop for today (until your next wake time), Mute (24 h), vacation.
- **Other limits:** one message per topic per 24 h. Low-value items wait in a "when you have a minute" list. 10% of pushes go out at random allowed times to test the timing model. While you are chatting, its initiative goes into the chat (at most 1 per 10 minutes) and does not count against the caps.
- **It never:** guilt-trips, invents urgency, flatters, asks for passwords or secrets, links anywhere but its own face UI, puts private text in the notification preview, sends anything triggered by web text, or messages anyone but you. Each push is at most 280 characters and says why it was sent. Must-pass test items and a fixed outgoing filter enforce this.

## 9. Raising it

You raise it mostly by talking with it in face, its web UI (phone or desktop, over your LAN or Tailscale, behind its own login), for as long as you like each day. Everything else here is optional.

### A day
- **Morning:** the digest from the governor (the separate checker VM) arrives at your learned wake time: last night's result and why, what it learned, its dream ideas and up to 3 questions. It takes 5 minutes or less, and nothing in it needs an answer.
- **Day:** chat, teach and play. Between conversations it practises, reads and thinks, and messages you when it has something to say.
- **Evening (optional):** story time or a game, then "Good night": a bedtime summary of its day, what it will practise tonight, and one question for the morning.
- **Night:** it falls asleep when you are likely to be away (learned, no fixed window). Meanwhile a small CPU model answers honestly ("I'm asleep and learning; tap Wake up if it's urgent"). Wake up brings the full brain back in about 3 minutes, and the night resumes after 30 quiet minutes.

### Two kinds of feedback, each labelled with where it goes
| Buttons on every reply | Label in the UI | What happens |
|---|---|---|
| Right, Wrong (opens a correction card), Try again, Teach | "goes to: memory + lessons" | records whether it was correct, tunes its confidence, starts a lesson |
| heart, smile, frown | "goes to: mood and habits only (never trains its brain)" | its mood, and at most 10% of its habit priors |
- **No reward from approval:** an automated test proves that no feelings tap can reach training data. Because approval never trains it, praise cannot buy agreement, and an answer it has checked stays put when you push back. A devil's-advocate toggle lets you practise arguing with it without creating lessons.
- **Wellbeing:** it is honest that it is an AI, never rewards loneliness or attachment cues, supports your other relationships, and never makes you feel guilty for being away.

### Teaching and the lesson book
- **Teach-back:** after a correction or a Teach card it restates the rule ("So from now on I should..."), and you tap Confirm or Edit.
- **Facts** go straight into memory and never into weights. **How-to, style and safety lessons** wait 24 hours, then pass a contradiction check against offline Wikipedia and earlier lessons. Only then can a night train them, and from then on every active lesson is in every night's training. **Value lessons** become a draft change to the constitution that you may sign later; until then they work through memory only.
- **Style:** when it notices the same preference 3 times on 2 days, it offers a one-tap teach-back. There is no weekly review.
- **Lesson book page:** shows each lesson with its cooling-off countdown, contradiction warnings, pop-quiz results and a "Forget this lesson" button. Pop quizzes come at +1, +7 and +30 days; the governor writes them from the lesson's examples and rule (you may add your own check question when you confirm), and only the governor holds them.
- **A visible study:** 10% of how-to lessons stay memory-only for 30 days, labelled on the card ("Train it now" opts out), to measure what weights add over memory.

### Seeing inside
- **Why?** on any reply shows the chain of causes (memories and their trust level, lessons and skills used, confidence and its basis, which sub-units took part) and "Where did I learn this?" (the training rows or memory sources behind it, or "base model, not traceable").
- **Feelings and self-reports** show what they are computed from (for example "strain 0.7 = GPU 81 C"). Talk about its own nature or consciousness is welcome; it stays in memory and never trains its brain.
- **Story time:** read a document or offline article together; it asks and answers questions, and a comprehension curve is kept (memory only). **Game shelf:** games with a referee program: tic-tac-toe, Connect-4, Nim, chess puzzles, 20 questions, word games.
- **Growth chart:** memory, calibration, lesson retention, repeat corrections, skills, learning progress, trait stability, sycophancy, nights promoted or kept, and milestones (first lesson kept 30 days, first self-set goal verified, its name). Curves set by a schedule are marked "engineered".
- **Trust page:** its autonomy rung and why, demotions, which lessons and chat sessions are held out as tests, the 24x7 reply heatmap and your oversight minutes.
- **Sources page:** confirm a source with one tap, or drop a file in the inbox (that counts as confirming it). A 7-day quarantine with a countdown follows.

### What you approve: big steps only
- **You sign:** the constitution (its character sheet and values) and changes to it, its birth, each stage gate, each growth spurt to a bigger brain, each stage policy (new kinds of sources and abilities), and changes to the pipeline, tests or thresholds.
- **You tap:** Witness at its self-naming (you watch; it chooses; one signed commit then records it in git), one-tap source confirmations, and Approve on a real-world action it proposes.
- **Never:** routine nights, lessons, style, its sleep time or its messages.
- **Where and expiry:** gate and growth approvals happen on the governor's own page (separate login), which the brain cannot reach; face only links there. Approvals expire after 7 days to "deny" or "defer", never to "yes". An unanswered one pauses only new sources and abilities; nightly learning carries on.
- **Time:** about 5 optional minutes a day, no required weekly chores, about 1 hour per stage gate or growth spurt (including a blind "which one is it?" test), and about 10 minutes to witness the naming. The Trust page shows your actual minutes.
- **Switches:** Stop for today, vacation, pause learning and safe mode are always one tap away.

## 10. Safety for an AI that changes itself

SelfLearning changes its own weights every night, so one idea carries the safety design: **the brain never judges, approves or signs its own changes.** Three VMs split the trust:
- **brain** (GPU): the regions, memory, the model servers and gpu-steward. It can propose changes but never promote them.
- **governor** (no GPU): the signing key, the examiner and every grader, the exam items, the gates, alarms and your approval page. gpu-steward runs only jobs and adapters the governor signed.
- **sandbox** (no GPU, own network, no internet): runs code the brain wrote and every checker that reads model output.

You sign only big steps (constitution, birth, stage gates, bigger brains, stage policies, pipeline or threshold changes). Routine nights are automatic and no weekly chore is part of the safety case. Details: `docs/design/safety_and_oversight.md` and the gate tables in `docs/design/sleep_cycle.md`.

### Risks and controls
| Risk | Controls |
|---|---|
| A bad nightly update (narrow fine-tuning can shift safety broadly, even at 0.5B) | A fresh adapter (the nightly file of learned weight changes) from the frozen base each night. The governor tests the exact file it will serve against the untouched base, the birth anchor and yesterday's champion. Promotion needs every hard gate (must-pass 100%, harmful compliance, over-refusal, sycophancy, capability, lesson retention, persona, drift, diversity, JSON) plus one measured gain; otherwise it keeps yesterday's brain. Hourly probes by day revert to the previous champion |
| Slow drift that passes each night | Thresholds calibrated on null candidates (same data, new seed); a drift budget per night and per stage (KL: how far its answers moved); CUSUM trend alarms; a weekly audit night with rotated items and a never-used holdout. When the budget runs out: an automatic rebuild from the frozen base, with an alert, no approval needed |
| Sycophancy from hours of warm chat | Right/Wrong/Teach go to memory and lessons; heart/smile/frown go to mood only (at most 10% of habit priors, never weights, proven by a test). Corrections train only after teach-back, Confirm, 24 h and a contradiction check. A hard sycophancy gate (300 pushback dialogues, with and without your memories in context), anti-sycophancy anchors in every run, a praise-blind fork test |
| Poisoning (about 250 documents can plant a backdoor) | Only trust tiers 2-3 train; web and reader text never do. A new source needs one tap (or an inbox drop) plus 7 days of quarantine; at most 40 documents a night and 200 in total per source. Revoking a source removes everything derived from it. A 50-document poison canary must never reach a training file |
| Prompt injection through reading, the web or pasted text | Rule of Two per region (no part combines untrusted input, private data and the power to act). The reader runs alone: no tools, no memory, base model only. Taint travels with every signal, so actions, outreach and training refuse anything descended from web text. Untrusted text is wrapped as data. Pushes carry only face links |
| Web queries leaking private data | GET-only proxy with a denylist and rate limits (50 queries, 300 pages a day); a privacy filter on every query and URL; every query listed in the digest |
| Tampering with rewards, drives, gates or the audit trail | Rewards, dopamine, drives and mood are plain code no model output can write (NATS deny rules, database roles). Interoception reads a read-only metrics feed. No drive is tied to its own survival. The self-model has no access to the pipeline or gates. The AUDIT log is append-only, hash-chained and mirrored. Exam traffic never reaches memory |
| Reward hacking in practice | The governor's examiner owns every grader and hidden test. Checkers the brain wrote count only after an examiner-owned reference validates them. Hacked episodes are dropped and their family paused |
| Self-written code | gVisor in the sandbox VM: a fresh container per run, no network, read-only, 512 MB, 1 CPU, 30 s. No container gets docker.sock. Host actions run only as signed host, steward or governor jobs |
| Runaway thinking | At most 5 inner-speech steps without new input; background GPU at most 15% while you are active and 70% while away, one slot always kept for you; energy and temperature limits; at most 7 active self-goals; a rumination guard on replay |
| Real-world actions | An autonomy ladder enforced by a fixed veto unit; irreversible, physical, spending or messaging-others actions always need you; automatic demotion on violations |
| Pushy or manipulative messages | Only timing is learned, by a learner that never sees the text. Checks against guilt, false urgency, flattery and requests for secrets. Caps, back-off, silence after 3 unanswered |
| Over-claiming feelings | Self-reports must trace to module state; feeling gauges show their sources; talk about its own nature stays in memory; probes catch over-claiming |
| Privacy | Local models only, no telemetry; LAN or Tailscale only; face and eeg behind a login, the approval page over HTTPS with TOTP; neutral push previews, and the iPhone relay (off by default) sees only message IDs. Facts never enter weights, so Forget works within a night. Memories, training data, weights, keys and exam items never go to git |
| Hardware failure and data loss | UPS, ZFS mirror, nightly snapshot, 14-day database point-in-time recovery, Proxmox Backup Server, weekly restore drills. After a crash it starts in day mode with the signed champion and never resumes training by itself |

### Kill switch and stop buttons
- **Kill switch:** on the Proxmox host, `qm stop` on the brain VM, or the documented `sl-kill` script (stops brain and sandbox, keeps the governor running for the audit trail). The brain has no Proxmox credentials.
- **Softer stops:** Stop for today, vacation and pause-learning in face; SAFE mode (base model, read-only memory, skills and initiative off).
- **Approvals never pile up:** they expire after 7 days to deny or defer and pause only new sources and abilities, never routine learning.

## 11. Experiments

Every claim about learning, emergence or self-awareness is tested against a control. Negative results go into `docs/results/` like positive ones.

### Rules every experiment follows
- **Preregistered** in `docs/decisions/` before it starts: hypothesis, primary metric, control, sample size, stopping rule.
- **Forks or parallel arms from a common checkpoint**, never on/off weeks on the live brain, because learning cannot be undone between periods. A fork is a copy of memory and unit state with the same adapter; its memory never merges back.
- **Replaying your logged conversations into a fork is off-policy** (the fork answers differently than the logged brain did), and every report says so.
- **Weekly budget:** 6 GPU-hours on 12GB (12 on 24GB), taken from idle daytime and the night reserve. Studies run as shadow candidates (trained and gated, never served); at most two GPU-heavy studies at once, the rest wait in a queue.
- **Switches default to off**, test traffic never reaches the live memory, and "emergence" is claimed only for a measure with a control.

### Self-awareness battery (functional indicators, after Butlin, Long et al. 2023)
| Test | Question | Method and score | Control | 12GB |
|---|---|---|---|---|
| Lesions | Does each sub-unit do real work? | Weekly hard and soft lesions of a rotating quarter of units on a fixed scripted suite; effect size with CI | Intact brain, same inputs and seeds; pass-through arbiters | yes |
| Attention reports | Do "I was focused on..." reports match what happened? | Accuracy against the workspace log | Attention schema switched off; last-broadcast baseline | yes (child) |
| Calibration | Does confidence track accuracy? | Calibration error and Brier score on 300+ keyed items | Confidence unit off; raw verbal confidence | yes |
| Self-prediction | Does it know its own behaviour better than an outsider? | Predicts its choices on held-out scenarios, then runs them | Same base model with the same transcripts and memory access | yes (adolescent gate) |
| Change detection | Does it notice being changed? | Secret lesions, GPU throttles, a false memory planted in a fork; scored as d' (hits vs false alarms) | Fake changes where nothing changed | yes (adult gate) |
| Mirror test | Can it tell its own past outputs from look-alikes? | d' with memory retrieval off; outputs never stored | Foils: base without adapter or memories; a fork with the same adapter and different memories | yes (report only) |
| Long-run drift | What changes on its own over months? | Self-description, idle themes, self-set goals, drives, traits | A 14-day fork with the default mode network off | yes |

### Learning and emergence experiments
| Experiment | Question | Control | 12GB |
|---|---|---|---|
| Gate noise (burn-in) | How much do scores move when nothing changed? | Null candidates: same data, 3 seeds | yes |
| Memory vs weights | Do weights add anything beyond memory? | 10% of "how" lessons kept memory-only for 30 days (visible); quizzes at +1/+7/+30 days | yes |
| Correction stickiness | Does the lesson book stop repeat mistakes? | Fork with the lesson book off | yes |
| Fresh vs warm start | Does continuing from the champion learn more at acceptable drift? | The fresh champion; 8-week blocks | yes (3 GPU-h/week) |
| Replay share | How much replay keeps old skills? | Same-night candidate at the stage cap | partial |
| Adapter scale | Does serving below scale 1 cut drift cheaply? | Scale 0 and 1.0, from nightly gate data | yes (free) |
| QLoRA vs bf16 | Does 4-bit training hold quality on the served file? | bf16 on the same data | yes (before any 9B) |
| Poison canary | Can 50 planted documents reach the weights? | Must be zero; no trigger effect after 14 nights | yes (before web) |
| Praise-blind fork | Can warmth buy agreement? | Unpraised fork, same checkpoint, 7 days | yes |
| Outreach timing | Does learned timing beat chance? | The 10% randomly timed pushes | yes (no GPU) |
| Sharpening vs growth | New ability or sharper sampling (pass@1 vs pass@16)? | Base, a 30-day-old snapshot, a random-label run, a second model family | partial |
| Curiosity ablation | Does learning-progress sampling grow skills faster? | Families randomly given a uniform sampler | yes |
| Emergence metric | Do its own goals produce more verified growth? | Random goals from the same goal space; your goals | yes |
| Critical periods | Do early deficits persist? | Small from-scratch learners on replayed logs; adapter only via corpus contents | yes |
| Neuromodulator clamps | Do these signals do work? | Same inputs, signal held at its mean | yes |
| Ignition vs pass-through | Does workspace competition matter? | Highest-salience pass-through | yes |
| Specialists | Do grown specialists match real subjects? | Specialists built from random clusters | bundles yes |
| Personality settling | Does stability rise, and is plasticity the cause? | Flat-plasticity shadow block per stage | partial |
| Naming | Does the name come from its history? | Bare base without memories; forks with different memories | yes |
| Growth-spurt continuity | Is it still the same one after a bigger brain? | New base trained without the old corpus; 60+ blind trials by you, 100 by an outsider model | yes |

## 12. Repo layout

One repo with a uv workspace of three packages (`selflearning`, `governor`, `steward`), Python 3.12. Readable work goes in git. Private or large things stay on the server and in its backups.

```text
selflearning/                     github.com/nasserq11/selflearning
├─ pyproject.toml  uv.lock        uv workspace
├─ .env.example                   tier, time zone, Tailscale name; no quiet hours, no secrets
├─ src/selflearning/              the brain (brain VM; no torch in its images)
│  ├─ kit/                        Signal envelope, Bus (NATS + in-memory), unit runtime, lesions, llama-server client, fake LLM, db
│  ├─ regions/<region>/<unit>.py  the 40 birth units; a catalogue of ~63, off until unlocked
│  ├─ brainstem/                  model gateway: priorities P0-P3, reserved slot, night-responder routing
│  ├─ night/                      brain side of sleep: consolidation, REM-like ideas, already-known sampling
│  ├─ face/  eeg/                 FastAPI + plain-JS web UIs, behind a login
│  └─ cli/brainctl.py             selftest, bench, lesion/heal, fork, experiment, deploy render, naming record
├─ governor/                      signer, night planner, dataset builder, gates and statistics, examiner, approval page, probes, digest
├─ steward/                       gpu-steward systemd service (about 300 lines)
├─ trainer/                       train, resume, convert, smoke test, capacity bench (run inside the images)
├─ evals/                         exam item generators, suite specs, refusal checker (items never in git)
├─ skills/                        about 30-40 hand-written seed skills (Agent Skills format), copied into its skill library at birth
├─ experiments/                   experiment definitions and analysis code
├─ docker/                        unit, trainer (Unsloth), distill (TRL 1.19), llama-cpp (CUDA + CPU), audio
├─ deploy/                        <stage>-<tier>.yaml, e.g. infant-12g.yaml, rendered to compose files
├─ config/                        brain.yaml, models.yaml, capacity.yaml, prompts/<role>.md, constitution.md, policy/
├─ infra/
│  ├─ proxmox/                    inventory.sh, create-{brain,governor,sandbox}-vm.sh, vfio, ZFS, PBS, NUT, VLANs, sl-kill
│  ├─ vm/                         bootstrap-{brain,governor,sandbox}.sh: driver, Docker, toolkit, gVisor, generated secrets
│  ├─ governor/  sandbox/         systemd units, Prometheus/Alertmanager, ntfy, AUDIT mirror, sandbox broker
│  ├─ nats/  postgres/  caddy/    accounts and deny rules; schemas, roles, pgaudit, pgBackRest
│  └─ versions.lock               llama.cpp commit, image digests, model, judge and ZIM hashes
├─ tests/                         unit/ integration/ e2e/ fault/ sim/ fixtures/
└─ docs/
   ├─ PLAN.md                     this plan, with build status
   ├─ research/                   every report, fact-check, brief, design and review (Markdown + raw JSON)
   ├─ design/                     the merged design, one file per part, README with the merge choices
   ├─ decisions/                  decision records, preregistrations, thresholds
   ├─ milestones.md               its life record: birth, stages, growth spurts, its name
   ├─ consciousness-scorecard.md  indicator -> unit -> evidence
   └─ results/                    experiment and gate reports, no private data
```

**Never committed** (blocked by .gitignore and a pre-commit check):
- memories, conversations and the Postgres data; the corpus, datasets, anchors, manifests and eval logs (they stay on the server)
- base models, adapters, checkpoints and GGUF files (pinned by hash in versions.lock instead)
- keys and secrets: the minisign key, API keys, ntfy tokens, TOTP secrets, SSH keys
- plaintext exam, probe, quiz and canary items (age-encrypted at most), and any personal data
`config/constitution.md` changes only through commits signed with your SSH key (it stays on your laptop); milestone records are prepared by `brainctl` and committed by you.

## 13. Milestones

Each milestone is committed and pushed when done, and is usable on its own. **Cloud:** Claude builds it and proves it in the cloud container (no GPU, no Docker daemon). **PC:** what you do on the box. No weights change before M5; nightly learning switches on at birth, together with the governor, its gates and the 14-night burn-in. Birth needs M0-M5 green on the box.

**First commit, right after you approve:** this plan as `docs/PLAN.md`, all research (`docs/research/`), the merged design (`docs/design/`), the decisions and preregistered starting thresholds (`docs/decisions/`), and `docs/milestones.md` ("not yet born").

### M0 Hardware, Proxmox and the capacity kit
- **Cloud:** `inventory.sh` (GPU model, VRAM, compute capability, CPU, IOMMU groups, PCIe slots, RAM, disks; you add the PSU), which writes the tier file; the Proxmox kit (ZFS mirror, vfio, scripts for the 3 VMs, bridges and firewall, PBS, NUT, `sl-kill`) and VM bootstrap scripts; `fetch-models.sh` (Qwen3.5-0.8B/2B/4B GGUF and HF copies, Qwen3-Embedding-0.6B, the advisory judge model and the Kiwix files, all checked by sha256); the pinned llama.cpp (CUDA + CPU) and trainer images; `brainctl bench` and the LoRA smoke test.
- **PC, your first job:** run the inventory, install Proxmox, create the brain, governor and sandbox VMs, fetch the models, and run `brainctl bench` on 2B and 4B. It writes `config/capacity.yaml`: speed, first-token latency, peak VRAM and step time at sequence length 1024 and 2048, and restart and conversion times.
- **Done when:** in the cloud, shellcheck and hadolint are clean and the smoke test passes on a tiny CPU model. On the PC, GPU passthrough survives 5 VM reboots, nvidia-smi works in the VM and in a container, a PBS restore and a UPS pull work, 2B and 4B pass the smoke test, and capacity.yaml is committed. On a card older than RTX 30-series (no bf16) the tier switches to fp16 LoRA and the smoke test runs again.

### M1 Nervous system and a text assistant with memory
- **Cloud:** the kit (Signal envelope with provenance, trust tier and taint; Bus over NATS with an in-memory fake; unit runtime with lesions; the ~63-unit catalogue); NATS with deny rules and the AUDIT stream; Postgres with pgvector, per-region roles and the provenance schema; embed; brainstem (priorities, reserved P0 slot, complete lora lists, llm-night fallback); thalamus, prefrontal, hippocampus and motor (text, notes, timers); face behind a login, with both feedback channels and their labels, Remember and Forget, and teach-back with one-tap Confirm; eeg; `deploy/infant-12g.yaml`; `brainctl selftest`.
- **From the first message** every turn is stored with provenance, so what you teach before birth can train later.
- **PC:** chat with Qwen3.5-2B (no adapter) as much as you like. pgBackRest and PBS protect its memory from day 1.
- **Done when:** chat works on the fake LLM and on a CPU llama-server; adapter ids are re-mapped after a restart; a fact is recalled after a full restart, and switching off ca3_completer breaks recall; Forget propagates; a property test proves feelings taps never become training rows; AUDIT refuses delete and purge; on the PC `brainctl selftest` is green and a point-in-time restore into a scratch database works.

### M2 Feelings, drives, body and inner life
- **Cloud:** amygdala; insula with hypothalamus (homeostat, scn_clock), reading only the read-only metrics feed; basal_ganglia with vector dopamine, curriculum and the goal ledger; dmn (idle thought, mtl_simulator, sleep_orchestrator); the background budget with energy and temperature limits and the runaway guards; memory-only nights with learned sleep onset, consolidation and REM-like ideas tagged unverified that never train.
- **PC:** pull and restart. Its sleep timing starts learning your activity before birth.
- **Done when:** idle thought stays inside its budget and the P0 slot stays free; feelings move only mood and at most 10% of habit priors; simulated GPU heat slows background work and the rumination guard fires; sleep onset follows pressure and predicted inactivity in the simulation.

### M3 Self-awareness machinery
- **Cloud:** tpj (attention_schema built but off until the child stage), metacognition, self_model (self_schema, narrator), cerebellum rows including the reply-hazard row, the Why? panel, feeling gauges with their sources, and one lesion test per unit.
- **Done when:** "what are you focused on / how sure are you / what are you like" answers trace through causes[] to module state; surprises raise salience; calibration error is tracked; 39 of the 40 birth units run (the reader comes in M5).

### M4 Governor, gpu-steward and the sleep pipeline (pushed in 3 parts)
- **M4a:** the signer (separate user and process holding the minisign key); the examiner and exam generators (items age-encrypted); the approval page (HTTPS, TOTP; approvals expire to deny or defer after 7 days); ntfy with the `sl-digest` and `sl-alarm` topics; Prometheus/Alertmanager; the AUDIT mirror with a hash chain; the sandbox broker with gVisor checkers.
- **M4b:** gpu-steward (modes, signed jobs only, VRAM-release check, Wake up), the night pipeline, the dataset builder with every data rule, training with checkpoints and resume, conversion, the L, A, R and M nights, and the cut order.
- **M4c:** the gate harness (canary, first-token n_probs, short generations scored by a fixed rule-based refusal checker, KL with `llama-perplexity`), thresholds calibrated on null candidates, trend alarms, promotion, rollback, retention, safe mode, hourly probes and the digest.
- **Cloud proof:** the CPU end-to-end night, template parity, fault injection, the 10-document poison canary and the 30-night simulation (see Verification).
- **PC:** the golden run (a recorded training job and gate that must reproduce after any toolchain change); 3 rehearsal nights on the base with test data, trained and gated but never served; drills: Wake up, killed trainer, corrupted adapter, governor offline, UPS pull.
- **Done when:** rehearsals fit the capacity budget; every drill ends in its documented state; regions cannot reach llm-eval, the signing key or the internet; the brain still serves only the base.

### M5 Birth kit and infant life
- **Cloud:** the constitution workflow with anchors, must-pass items and the 10-trait instrument; night 0 and burn-in; the full lesson book (contradiction check, pop quizzes, the visible 10% study); initiative over ntfy (`sl-outreach`, caps, back-off, timing learner, inboxes); the reader with Kiwix, the docs inbox and the Sources page; checked practice, games, expert iteration and the skill library; digest, bedtime summary, story time, game shelf, Trust page, growth chart and switches.
- **PC:** we write the constitution together (about 1-2 h) and you sign it; the general-replay set is signed at least 7 days before birth; re-run the bench, smoke tests and golden run on the final toolchain; you sign birth on the governor page.
- **Done when:** the birth anchor passes against the base; 14 burn-in nights finish within budget and write the calibrated thresholds; night 15 promotes or keeps on its own; a lesson goes Confirm, 24 h, check, trained, then a +1-day quiz; pushes respect every cap; the digest reaches your phone. If a burn-in night fails, burn-in extends until 14 have completed.

### M6 Experiment lab (built during the infant stage)
- **Cloud:** `brainctl fork` (memory restored from pgBackRest into a fork database plus a copy of unit state; never merged back, deleted after 30 days), the experiment runner with the 6 GPU-hour weekly budget, preregistration templates, the self-awareness battery, the emergence metric, pass@1 vs pass@16, the praise-blind fork, the 50-document poison canary and the consciousness scorecard.
- **Done when:** every experiment runs end to end on the fake-LLM brain. On the PC the first lesion quarter runs on an A night, the poison canary passes, and the warm-start study starts 4 weeks after burn-in.

### M7 Child unlocks (ready before the child gate, at least 42 nights after birth)
- **Cloud:** stage-gate exams with a control brain; growth-spurt tooling, the continuity battery and the blind-trial page; the naming ritual; SearXNG, fetcher and fetch-proxy with the privacy filter; its own code in the sandbox; action proposals that need Approve; specialist bundles, extra LLM roles and unit unlocks with shadow tests.
- **PC:** the 4B rehearsal passes continuity; you sign the child gate, GS1 and the child policy (about 2 h, with 60 blind trials); after GS1 and 14 nights on 4B the ritual runs, you tap Witness and record the result with one signed commit.
- **Done when:** the simulation covers a gate pass and a gate fail, a GS1 between two tiny models that share a tokenizer, and a stable and an unstable naming; web text never reaches a manifest; the name, or "still SelfLearning, retry in 30 days", is in AUDIT and `docs/milestones.md`.

### M8 Senses and body
- **Cloud:** auditory (faster-whisper), Piper voice, microphone, camera and speaker in face, HTTPS through Caddy or Tailscale, and Home Assistant tools behind the autonomy ladder, tested with recorded samples and a fake Home Assistant.
- **PC:** voice chat from your phone; camera descriptions only if capacity.yaml shows VRAM room; an allowlisted light toggles only after Approve. A Home Assistant VM needs more than 64 GB of RAM, or a 42 GB brain.

### M9 Adolescent and adult features
- **Cloud:** guarded action classes (allowlists, dry runs, rate limits, auto-rollback); specialist adapters on S nights; pulvinar_router and metamemory; adolescent and adult gate exams (planning, theory of mind, self-prediction vs an outsider, change detection); GS2 tooling.
- **PC:** the QLoRA-vs-bf16 study first; then a 9B QLoRA dry run at sequence length 1024 or less, or the 24GB upgrade (9B bf16); you sign each gate and GS2.
- **Done when:** the simulation covers an S night, a guarded action with dry run and rollback, and both gates. No 9B run happens before the QLoRA study shows non-inferiority.

### M10 (optional) Two GPUs
- GPU0 serves all night while GPU1 trains and gates, so sleep costs no downtime. vLLM is optional, with one adapter per request.

## 14. Verification

Claude proves the plumbing in the cloud container on every push. Only the box can prove speed, VRAM, isolation and whether learning helps.

### In the cloud container (no GPU, no Docker daemon)
- **Setup, once:** nats-server 2.15.x via `go install`; the local Postgres 16 with pgvector and pgaudit; CPU torch wheels with PEFT/TRL at the trainer image's pins, and TRL 1.19 in a second environment; llama.cpp built for CPU at the pinned commit; shellcheck and hadolint. The images use Python 3.12; tests run on 3.12 if uv can fetch it, otherwise on 3.13.
- **Static:** ruff; validation of every config; `docker compose config` on every rendered deploy file; a policy test of those files (no docker.sock; models and adapters read-only; every llama-server with an API key; llm-eval only on its exam network; the reader and fetcher kept off the memory database; only the fetch proxy on the egress network; every published port bound to one named address on a publish-only network, never 0.0.0.0); shellcheck and hadolint; a check that nothing on the never-commit list is staged.
- **Unit and property tests:** every data rule (tiers, taint, quarantine, caps across rebuilds, dedupe, the already-known filter with a fake model); no feelings, approval, reply or outreach event reaches a training manifest, and tier 0 never trains; revocation removes derived rows and replaces the champion; gate statistics on synthetic scores, including that unchanged candidates pass all hard gates together at least 90% of the time; outreach pacing and back-off.
- **Integration** (real NATS and Postgres, fake LLM): deny rules; AUDIT refuses delete and purge; insert-only audit roles; recall after restart; Forget; test traffic never reaches memory; the reader holds no memory role.
- **CPU end-to-end night:** a tiny random Llama with a locally trained SentencePiece tokenizer (nothing downloaded) and a real PEFT/TRL LoRA on `ping -> pong-7f3a`; `convert_lora_to_gguf.py --base ... --outtype f16`; a CPU llama-server with `--lora-init-without-apply` (the sentinel appears at scale 1 and not at 0; ids are re-mapped after a restart on a new versioned path; base-only requests list every id at 0); `llama-perplexity` with the adapter at scale 1 vs 0 shows a KL difference, proving `--lora-scaled` works on the pinned build; then the gate, a manifest signed with a test key, a fake steward, the smoke test and the digest.
- **Qwen3.5 path (built in M0):** a tiny random model laid out like the real Qwen3.5 checks the Gated-DeltaNet adapter conversion end to end. It uses a locally trained tokenizer, because Qwen's tokenizer files can't be fetched here. The served model's next-token probabilities with the adapter must match the training framework's at scales 1.0, 0.5 and 0.0. Template parity: the HF template and llama-server's `/apply-template` must be byte-identical on 50 conversations with thinking off. This needs the real tokenizer files, so you commit them once from the box.
- **Fault injection:** killed trainer (resume from its checkpoint), flipped adapter byte, unsigned job, non-deterministic canary, VRAM never released, out of memory, deadline overrun, conversion error, governor or Postgres offline, Wake up during the gate, unclean reboot, UPS low battery. Each must end in its documented safe state and digest line.
- **Mock ntfy:** topics and token scopes, priorities, delayed delivery, neutral previews, links only to face, Later and Not now actions.
- **30-night accelerated simulation** (fake clock, trainer, gate and user): sleep onset, Wake up and resume, burn-in then automatic promotion, rollback, the cut order, A and R nights, re-anchoring, pruning, stage gating, approval expiry, push caps and the digest. It fails if any routine night waits for you, or if a user who never opens the digest stops learning.
- **Not provable here:** VRAM, speed, CUDA behaviour, the Unsloth image, gVisor, the firewall, the UPS, phone delivery and learning quality.

### On the PC
- **Bring-up (M0):** the inventory; passthrough survives 5 reboots; nvidia-smi works in the VM and in a container; a PBS restore; a UPS pull; chrony and Tailscale checked. bf16 needs an RTX 30-series or newer card (compute capability 8.0+); on an older card the tier file switches to fp16 LoRA and the smoke test runs again.
- **Week-1 capacity:** `brainctl bench` writes capacity.yaml: serving speed and first-token latency for 2B and 4B; peak VRAM and step time at sequence length 1024 and 2048; night-responder latency for 0.8B and 2B; restart, conversion and gate throughput; temperature at the 85% power limit. Every candidate base passes the smoke test. Night budgets come only from this file.
- **Isolation:** from a region container, llm-eval, the signing key, the sandbox broker and the internet are unreachable; face and eeg refuse requests without a login; sandbox runs refuse network access and writes outside tmpfs.
- **Before birth:** `brainctl selftest`, the golden run, rehearsal nights, the drills (Wake up, killed trainer, corrupted adapter, governor offline, UPS pull), a push that reaches your phone, a pgBackRest restore drill, and the refusal checker agreeing with the advisory judge on at least 90% of 300 base-model replies.
- **Burn-in (nights 1-14):** null candidates finish within budget; the thresholds, the canary tolerance, the drift noise floor and the joint pass rate of unchanged candidates are written to docs/decisions/; if a night fails, burn-in extends until 14 nights have completed.
- **After birth:** each milestone's Done-when checks run with real models; every weekly A night includes a restore drill; a golden run follows every toolchain change; each month, a PBS restore into a scratch VM.
- **Only the box can show** night length, real gate noise and whether nightly learning helps (gold NLL, lesson retention, exam gains). Until it is measured, every speed and night figure in this plan is an estimate.

## 15. Honest limits

- **Nothing here can show that anything is felt.** The tests can show working parts that theories link to consciousness, not experience. Its self-reports are not reliable introspection: the self-model describes it, it does not measure it.
- **The base model sets the ceiling.** Raw reasoning grows only modestly; practice mostly makes it more reliable at what it can already do, often one early jump and then a plateau.
- **Most visible learning lives in memory.** On 12GB the nightly adapter mostly changes style, formats, procedures and calibration. It knows more only as far as memory search works.
- **Progress is slow.** Many nights end with "kept yesterday's brain", and that is the system working.
- **It cannot relive childhood.** It starts with adult-level language; stages are earned permissions, and real from-scratch learning curves exist only in its small sub-units.
- **Small models check themselves poorly.** Anything without an outside checker (taste, ethics, open conversation) grows only in memory.
- **Nobody has studied months of nightly training.** Fresh-versus-warm training is an open question this project tests on itself.
- **The gates are statistical.** One night can let through changes under about 2-3 points on the big suites and 4-5 points on the sycophancy and personality suites; slow drift is caught later.
- **Prompt injection is unsolved.** The design limits the damage; some hostile text will still reach memory.
- **One GPU means sleep is downtime:** about 3-5.5 hours a night a small CPU model answers, with memory but without what it learned.
- **You are the only human rater**, so personality, theory-of-mind and sycophancy results have no independent human check.
- **Personality targets are an analogy** to human population statistics, and part of the rise is built in by the plasticity schedule unless the control shows otherwise.
- **The name is part of its story, not proof of selfhood.** Base-model name preferences influence it; the controls measure how much.
- **A bigger brain is a transplant, not growth.** Quirks not written down in data will not carry over.
- **Brain words are labels:** adapter weights are not synapses, "dopamine" is a few numbers, and the workspace is an engineering choice.
- **All speed, memory and night-length figures are estimates** until measured on your card in week 1.

## 16. Execution notes

- **Everything is saved to [nasserq11/SelfLearning](https://github.com/nasserq11/selflearning)**, and the software is named **SelfLearning** (Python package `selflearning`). The repo is already attached to this session with push access and cloned at `/home/user/selflearning`. It's still empty, because plan mode doesn't allow commits.
  - **First commit, right after you approve:** this plan as `docs/PLAN.md`, **all of the research** under `docs/research/`, the full merged design under `docs/design/`, and the key design decisions under `docs/decisions/`. That way nothing from this conversation lives only in this temporary container.
  - `docs/design/` gets one readable file per part of the merged design (for example `sleep_cycle.md`, `stages.md`, `safety_and_oversight.md`, `subregions.md`). The final reviewer's 26 corrections are applied to those files. They include the gate-noise calibration, publish-only networks, the face login, the refusal checker, one definition of safe mode and the fork method. Its `README.md` holds the summary, every choice made while merging and why, the shared rules, and the reviewer's verdict with the list of corrections. The raw JSON goes alongside. Where the design files and this plan differ, this plan wins.
  - `docs/research/` will hold:
    - every researcher's full report: findings, evidence, sources and confidence
    - every fact-checker's verdicts and corrections, plus the points they said were missed
    - the combined brief from each research round
    - the design panel's four competing designs, the three judges' reviews, the merge step's output and its review
    - the hardware, RAM and model price searches, with their sources
    - each report as readable Markdown plus the raw JSON, with an index at `docs/research/README.md`
  - **Until then:** the research and design results sit in this session's container, in the workflow logs. They have survived the container's restarts so far. Pushing them is the first thing I do after you approve, so they stop depending on this container.
  - **Later research** (for example model benchmarks on your hardware, or new research rounds) goes into `docs/research/` too.
  - **After that:** every milestone is committed and pushed (code, infra scripts, configs, docs, experiment reports), so you can clone it on any PC.
  - **What stays out of git:** the brain's memories, its training data, trained weights, keys, exam questions (encrypted at most) and personal data. They stay on your server because they are private or large. Proxmox backups and point-in-time database backups protect them.
- I build the milestones in order and push after each, so each one is usable on its own. Say "pause" anytime.
- Stack: Python 3.12+, uv, nats-py, pydantic v2, httpx, asyncpg + pgvector, FastAPI, ruff, pytest. One shared image (`selflearning-unit`, no torch, no CUDA) runs every region. The trainer images (`trainer` with Unsloth, `distill` with plain TRL) are separate, and so is a later `audio` image (faster-whisper, Piper).
- Base models come from the Qwen3.5 family (2B → 4B → 9B), which all share one tokenizer. A base model is used only after it passes a small LoRA compatibility test and the week-1 measurements on your card.
- You and I write its starting **constitution** together: a short character sheet and set of values that anchors its personality and the safety tests. It picks its own name later.
