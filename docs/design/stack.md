# Software stack

> **Corrections from the final review (applied in the text below).**
>
> - body.stack Networks table ('all internal: true unless noted') and build verification policy test: Docker does not publish ports for containers attached only to internal networks (confirm on 29.x). Add publish-only bridges that are not internal but drop new outbound connections (DOCKER-USER or nftables): lan-pub (face, eeg; LAN and Tailscale IPs), gov-pub (llm-main probe port, Postgres read-only role, NATS leafnode, exporters; gov-link IP, governor IP only) and exam-pub (llm-eval; exam-link IP). The policy test asserts every published port binds one named IP on a *-pub network, never 0.0.0.0.
> - body.stack Networks ('all outbound traffic from the governor except NTP and user-run update windows') and safety_and_science.safety_and_oversight 'Quantization, supply chain and toolchain updates' ('New bases are downloaded only by a governor script'): allow governor egress to Tailscale's control plane and DERP relays (or a LAN Headscale) and, only while the iPhone relay switch is on, HTTPS to ntfy.sh. Download bases and toolchain pins only in user-run update windows, checked against infra/versions.lock.
> - body.stack (face/eeg) and mind_and_relationship.caregiver_experience (Settings, Approvals): face and eeg require a login (single-user passphrase, long-lived session, optional TOTP; Tailscale-only by default, LAN access opt-in). ntfy http actions carry a one-time token per push. The approval page is served over HTTPS from M4a (tailscale serve or a local CA).
> - Safe mode, defined differently in body.stack gpu-steward ('safe: the GPU is idle, llm-night only'), sleep_and_gates step 13 and the caregiver_experience Settings ('base GGUF, no adapter'): use one definition. SAFE = llm-main serves the base GGUF with every adapter id at 0; memory is read-only; skills, actions and initiative are off; the governor raises an alarm. Only if the GPU itself is faulty (VRAM not released, driver error) does it stay idle while llm-night answers.
> - body.stack Postgres ('HNSW on vector(1024)') vs learning_core episodic memory ('emb halfvec(1024)'): use one type everywhere, halfvec(1024) (half the index size) or vector(1024).
> - body.stack VMs table ('homeassistant (optional, M5)') and plan_architecture ('auditory, visual (M5)'): change to M8, the senses milestone in the final build order.

Base: the reliability-first design's stack, corrected against the fact-checked brief and the judges' must-fix lists. Sized for 12GB first. All throughput figures are estimates until the week-1 benchmark writes capacity.yaml.

### What replaces Ollama
llama.cpp llama-server everywhere: one runtime, one conversion path, one eval path.
- Ollama 0.34.1 and later reject LoRA adapters. Its JSON format option is replaced by llama-server's json_schema.
- No router mode: it is not meant for untrusted environments, and each preset costs its own VRAM.
- vLLM only on a 2-GPU tier.

### Host
- **Proxmox VE 9.x** on a ZFS mirror of two NVMe SSDs (2 TB recommended, 1 TB minimum). zfs_arc_max is 3 GB; host plus ARC use about 6 GB.
- **GPU passthrough:** IOMMU and vfio-pci bind the GPU and its audio function, and the host loads no NVIDIA or nouveau driver.
- **chrony** keeps time on the host and every VM.
- **Tailscale** runs only in the brain and governor VMs, with ACLs that allow only the user's devices.
- **NUT** runs on the host for the UPS; the brain and governor VMs are NUT clients.
- **Proxmox Backup Server 4.x** writes to a separate disk or NAS.

**Brain VM disks (ZFS volumes)**

| Volume | Holds | In PBS backups? |
|---|---|---|
| root (64 GB) | OS and containers | yes |
| pg | Postgres data, volblocksize 16K | yes |
| pgbr | pgBackRest repository | yes |
| models | hash-pinned bases | no (re-downloaded by hash) |
| corpus | adapters, manifests, signed datasets, checkpoints | yes |
| zim | Kiwix ZIM files | no (re-downloaded by hash) |

### VMs (all exist from birth)

| VM | Setup | Holds |
|---|---|---|
| brain | Ubuntu Server 24.04 LTS, q35/OVMF, 12-16 vCPU, 44 GB, GPU passthrough | units, model servers, gpu-steward, face, eeg, trainer |
| governor | Debian 13, 2-4 vCPU, 6-8 GB, no GPU | below |
| sandbox | Debian 13, 2 vCPU, 4 GB, own VLAN, no outbound traffic | gVisor runs |
| homeassistant (optional, M8) | Home Assistant OS, 2 vCPU, 2 GB | smart home; only with more RAM or a 42 GB brain |

- **brain:** CPU type host. Ballooning is off, because passthrough pins all guest RAM. The GPU is headless, in persistence mode (nvidia-persistenced), with a power limit of 85% of TDP (set in capacity.yaml) applied by a gpu-steward job.
- **governor holds:**
  - the minisign signing key, in a separate signer user and process;
  - the examiner and its exam items (age-encrypted at rest);
  - the gate harness, whose light parsing runs in an unprivileged worker that cannot read the key;
  - the approval page (separate login with TOTP, served over HTTPS from M4a through tailscale serve or a local CA);
  - Prometheus and Alertmanager;
  - ntfy;
  - the AUDIT mirror;
  - a checkout of the signed config repo.

**RAM budget (64 GB)**
- Host about 6 GB, governor 6-8 GB, sandbox 4 GB.
- Brain 44 GB:
  - Postgres 8 GB
  - units about 1 GB
  - NATS 1 GB
  - llama-server host buffers 2-4 GB
  - llm-night 1-2 GB
  - embed 1 GB
  - app containers about 2 GB
  - at night, the trainer 12-20 GB while llm-main is stopped

### Networks
**Proxmox bridges**
- **vmbr0 (LAN):** face and eeg on the brain (both require a login: single-user passphrase, long-lived session, optional TOTP; Tailscale-only by default, LAN access opt-in); approval page (HTTPS from M4a) and ntfy on the governor. Reachable only over LAN or Tailscale.
- **gov-link:** a private bridge with no uplink, between brain and governor. It carries llm-main probes, a read-only Postgres role, the NATS leafnode for the AUDIT mirror, Prometheus scrapes, the brain's ntfy writes, and the steward's pulls of signed artifacts.
- **exam-link:** a VLAN on which only the governor reaches llm-eval.
- **sandbox-vlan:** only the brain's practice runner and the governor's examiner reach the sandbox broker. The Proxmox firewall denies all outbound traffic from the sandbox, and all outbound traffic from the governor except NTP, Tailscale's control plane and DERP relays (or a LAN Headscale), user-run update windows (the only time bases and toolchain pins are downloaded, checked against infra/versions.lock) and, only while the iPhone relay switch is on, HTTPS to ntfy.sh.

**Docker networks inside the brain VM (all internal: true unless noted)**

| Network | Members |
|---|---|
| bus-net | nats, region hosts, reader, brainstem, face, eeg (read-only NATS user), fetcher |
| data-net | postgres, region hosts, brainstem, face, eeg. Not the reader or the fetcher |
| model-net | brainstem, llm-main, llm-night, embed. The governor reaches llm-main only through its probe port on gov-pub |
| exam-net | llm-eval (and llm-judge on audit nights). The governor reaches them only through exam-pub |
| proxy-net | fetcher, searxng, fetch-proxy |
| egress-net (not internal) | fetch-proxy only, the one route to the internet |
| lan-pub (not internal, publish only) | face and eeg, published on the brain's Tailscale IP and, only if LAN access is opted in, its LAN IP |
| gov-pub (not internal, publish only) | llm-main's probe port, Postgres (for the governor's read-only role), the NATS leafnode for the AUDIT mirror and the exporters, published on the gov-link IP; nftables DOCKER-USER rules allow only the governor's IP |
| exam-pub (not internal, publish only) | llm-eval (and llm-judge on audit nights), published on the exam-link IP, for the governor |

Docker does not publish ports for a container attached only to internal networks (confirm on 29.x), so every container reached from outside the brain VM also joins one of the *-pub bridges. They are not internal, but host firewall rules (DOCKER-USER or nftables) drop every new outbound connection from them. Every published port binds one named IP on a *-pub network, never 0.0.0.0; the policy test asserts this.

### Brain VM runtime
- NVIDIA driver R580 or newer, which covers both CUDA 12.8 and CUDA 13 images.
- NVIDIA Container Toolkit 1.20.2 or newer, with CDI. runc 1.6.0 or newer.
- Docker Engine 29.x and Compose v5. daemon.json: live-restore true; log-driver local with max-size 10m and max-file 3. COMPOSE_PARALLEL_LIMIT=4.
- **Long-running containers:**
  - region hosts: thalamus, brainstem, insula (with hypothalamus), prefrontal, hippocampus, amygdala, basal_ganglia, cerebellum, motor, dmn, tpj, metacognition, self_model;
  - reader;
  - nats, postgres;
  - llm-main, llm-night, embed;
  - face, eeg;
  - kiwix;
  - fetcher, fetch-proxy and searxng (from the child stage);
  - metrics-ro;
  - exporters: node, nvidia_gpu, postgres, nats.
- **Night only:** trainer (compose project 'train'), and llm-eval plus the audit-night llm-judge (compose project 'exam').
- gpu-steward is a systemd service, not a container. No container gets docker.sock. Model and adapter directories are mounted read-only.

### Model servers
All are llama-server from one pinned llama.cpp release built after the 2026-09-30 Qwen3.5 LoRA-converter fix (PR #28324). The CUDA build, the CPU build and the tools come from the same commit and are recorded in infra/versions.lock.

**llm-main** (GPU, by day)
```
llama-server -m <base>.<quant>.gguf --lora <champion>.f16.gguf[,<specialist>...] --lora-init-without-apply \
  -c 32768 -np 4 --flash-attn on --cache-type-k q8_0 --cache-type-v q8_0 -ngl 999 \
  --jinja --chat-template-kwargs '{"enable_thinking":false}' \
  --metrics --cache-ram 2048 --api-key-file <secret>
```
- 4 slots of about 8k. Slot 0 is reserved for P0 through id_slot, if verified on the pinned build; otherwise background work is capped at np-1 concurrent requests.
- The brainstem cancels P3 streams when a P0 request arrives.

**llm-eval** (GPU, nights, exam project)
- The same served base GGUF, with --lora birth_anchor,stage_anchor,champion,challenger and --lora-init-without-apply.
- -np 4. Requests that share an adapter mix are batched. Greedy decoding with n_probs.

**llm-night** (CPU)
- Qwen3.5-0.8B Q4_K_M, or 2B if its measured first-token latency is 5 s or less. -c 8192 -np 1, threads capped. No adapter, no tools.
- It answers P0 during sleep and GPU faults, including safe mode when the GPU itself is faulty.

**embed** (CPU)
- Qwen3-Embedding-0.6B with --embedding, pooling per the model card. 1024 dimensions, hash-pinned and frozen forever.

**Adapter rules**
- Every adapter gets a new, never-reused path, and the steward restarts the server to load it.
- The brainstem and the governor re-read GET /lora-adapters after every start and map ids by path.
- Every request lists every id; base-only and reader requests set every id to 0.

**Tools** (from the same commit)
- convert_lora_to_gguf.py --base <local HF dir> --outtype f16;
- llama-perplexity --kl-divergence-base / --kl-divergence, for drift;
- llama-quantize --imatrix and llama-export-lora, only at consolidation and growth spurts.

**Scoring and parity**
- Scoring uses first-token n_probs with single-token labels. No lm-eval loglikelihood runs against llama-server, because it returns no prompt logprobs.
- The template-parity test compares HF apply_chat_template with POST /apply-template byte for byte, in CI and after every toolchain change. The template sha256 goes into every manifest.

### gpu-steward
A root systemd service in the brain VM, about 300 lines of Python. It is the only thing that changes the GPU mode:
- **day:** llm-main serves the signed champion;
- **drain:** P1-P3 stop, P0 goes to llm-night;
- **train <signed job>:** with a hard timeout of budget + 15 min;
- **eval <signed manifest>:** the exam project;
- **safe:** llm-main serves the base GGUF with every adapter id at 0; memory is read-only; skills, actions and initiative are off; the governor raises an alarm. Only if the GPU itself is faulty (VRAM not released, driver error) does it stay idle while llm-night answers.

For every job it:
- verifies the minisign signature (the governor's public key is baked in) and the sha256 of every artifact, base and image digest;
- builds fixed commands with no shell interpolation;
- checks with nvidia-smi that used VRAM is below 600 MB after each release;
- sets the GPU power limit;
- runs a 60 s smoke test after day starts;
- logs every transition to AUDIT.

Wake up arrives from face via brainstem on an authenticated subject. The steward sends SIGTERM to the trainer, which checkpoints within 60 s, then reloads the champion (30-90 s). After an unclean reboot it starts in DAY mode with the signed champion and never resumes training on its own. CI uses a fake steward that spawns processes.

### Training
**Images**
- **trainer:** digest-pinned unsloth/unsloth with unsloth and unsloth-zoo 2026.11.13 (their pins: TRL <= 1.15, transformers <= 5.17), PEFT 0.22.0, bitsandbytes 0.50.2, CUDA 12.8.1, torch 2.11 cu128, Python 3.12. convert_lora_to_gguf.py and gguf-py are copied from the serving commit. Offline: HF_HUB_OFFLINE=1, TRANSFORMERS_OFFLINE=1, HF_HUB_DISABLE_TELEMETRY=1, UNSLOTH_DISABLE_STATISTICS=1, report_to none. Internal network only.
- **distill:** plain TRL 1.19.0 + PEFT 0.22.0 for DistillationTrainer, SDFT and GOLD.
- **gguf-exp:** transformers >= 5.18 for GGUF-packed training. Off by default and separately tested.
- CI and CPU path: plain PEFT + TRL SFTTrainer with use_cpu.

**LoRA genome**
- Plain LoRA on all linear layers, including the Gated-DeltaNet projections.
- r=16, lora_alpha=32, dropout 0, use_rslora false.
- No embedding or lm_head training, no new tokens, no DoRA, no modules_to_save.
- load_in_16bit and load_in_4bit always set explicitly.
- Packing off, 1 epoch, effective batch 16 (1 x 16).
- LR 2e-4 (2B), 1e-4 (4B), 5e-5 (9B), times the stage multiplier; cosine with 5% warmup, re-warmed every run.
- max_grad_norm 1.0; seed and data_seed recorded; loss on assistant tokens only; gradient checkpointing on; a checkpoint every 10 min.

**Checks**
- **Smoke test** for every candidate base: 20 steps on the sentinel ping -> pong-7f3a, convert, load. The sentinel must appear at scale 1.0 and not at 0.
- **Capacity benchmark** in week 1, which writes capacity.yaml.
- **Golden run** after every image or llama.cpp change. If it fails, the change is rolled back.

### Gates and evaluation tooling
- **Nightly:** our own deterministic harness in the governor (httpx against llm-eval), with no LLM judge. It uses first-token n_probs, Likert n_probs, greedy generation with programmatic checks, and llama-perplexity for drift.
- **Weekly, audit night only:** an advisory llm-judge in the exam project, validated against the user's Right/Wrong taps with Cohen's kappa. inspect-ai 0.3.294 multi-turn audits, behind a switch. lm-eval 0.4.13 only for generate_until tasks, if at all.

### Verifiers and sandbox
**Sandbox VM**
- Docker with gVisor runsc on the systrap platform (no nested virtualization needed). Checkpoint/restore is never used.
- A broker with a fixed API starts a fresh container per run:
```
--runtime=runsc --network=none --read-only --tmpfs /tmp:rw,noexec,nosuid,size=64m \
--cap-drop=ALL --security-opt=no-new-privileges --user 65534:65534 --pids-limit=128 \
--memory=512m --memory-swap=512m --cpus=1
```
  with a 30 s wall clock and a 1 MB output cap.

**Verifiers** (all run in the sandbox)
- reasoning-gym 0.1.25 scorers;
- math-verify 0.9.0, in a process pool with hard-kill timeouts (it uses signal.alarm);
- python-chess;
- code tests.

Exam generators (Reasoning Gym with private seeds, a plan validator, a ToM state tracker, LongMemEval-style log questions) run in the governor. Only the generators are committed to git.

### Bus and data
**NATS**
- nats-server 2.15.x with JetStream. GOMEMLIMIT is set and monitoring is bound to localhost.
- One NATS user per unit host, with subject allow and deny lists.
- nats-py 2.17 (nats.micro) behind a thin Bus interface.
- Streams: EPISODES, OUTCOMES and CORRECTIONS (at-least-once delivery), and AUDIT.
- AUDIT has deny_delete, deny_purge and no limits. It is mirrored to the governor over a leafnode and rolls over yearly into a sealed stream. Brain users are denied $JS.API.STREAM.UPDATE/DELETE/PURGE and message deletes on AUDIT. Verify that the stream stays immutable on the deployed version.

**Postgres**
- Postgres 17 (16 also works) with pgvector 0.8.x (HNSW on halfvec(1024), the one vector type used everywhere), data checksums and pgaudit.
- Per-region roles; INSERT-only roles for audit tables; a read-only governor role.
- pgBackRest WAL archiving gives 14 days of point-in-time recovery. A restore drill runs every audit night.
- The governor snapshots the brain VM's disks (no RAM state) before each L night and keeps 14. It triggers PBS backups after each night.
- Test traffic never reaches memory.

### Notifications
ntfy 2.x, self-hosted in the governor VM, pinned by digest.
- auth-default-access deny-all, with scoped tokens: the brain may write only sl-outreach at priority 3 or lower; only the governor writes sl-digest and sl-alarm (priority 4-5, at most 1 an hour).
- Actions: view (a face deep link) and http (POST to face, carrying a one-time token per push): Reply, Later, Not now. There is no inline reply.
- The digest is delivered at the learned wake time via X-Delay.
- Android connects directly. On iOS, instant pushes need the ntfy.sh upstream relay, which is behind a switch and sees only message ids and neutral previews.

### Reading and web
- **kiwix-serve** (pinned ghcr.io/kiwix/kiwix-serve) with python-libzim 4.1.0. The Wikipedia nopic ZIM is about 50 GB (unverified), hash-pinned.
- **Docs inbox:** files are parsed with pypdf and ebooklib.
- **From the child stage:**
  - SearXNG, pinned, with its outgoing requests sent through fetch-proxy.
  - The fetcher: GET only, no cookies or JS, robots.txt respected, a 2 MB cap, 1 request per 5 s per domain, at most 50 queries and 300 pages a day, text extraction with trafilatura, and the PII/exfiltration sanitizer on every query and URL.
  - fetch-proxy: a denylist, GET/HEAD only.
- The reader receives text on reader.in.* and publishes only reader.claims.* (tier 0, memory only).

### Signing and config
- minisign signs jobs, datasets and manifests. The key exists only in the governor.
- Constitution and pipeline changes are commits signed with the user's SSH key, which never leaves the laptop.
- Every config is validated with pydantic. Services refuse to start on an invalid or unsigned config.

### Observability
- Prometheus and Alertmanager run in the governor (alerts go to sl-alarm), scraping node_exporter, nvidia_gpu_exporter, postgres_exporter, prometheus-nats-exporter, llama-server --metrics and the sl_* pipeline metrics over gov-link.
- metrics-ro is a read-only allowlist endpoint, and the only source for insula.posterior_sensors.
- eeg reads Prometheus through the governor's read-only query API, plus the live broadcast stream.

### App stack
Python 3.12, uv, pydantic v2, FastAPI, asyncpg, httpx, numpy, scikit-learn (including HDBSCAN). No torch in unit images; all model work goes through the brainstem.

### Degraded modes

| Failure | Safe default |
|---|---|
| GPU or llm-main down | llm-night answers with a banner; alert |
| Adapter hash or signature mismatch | previous signed champion, else birth anchor, else base with a banner |
| VRAM not released | safe mode; a governor job reboots the brain VM once, which comes back in DAY mode |
| Governor down | no promotions, sources or approvals; nights memory-only; face banner |
| Postgres down | chat without memory, read-only banner, no training, no outreach |
| embed down | full-text recall |
| NATS down | units exit and restart; face falls back to direct brainstem chat |
| Sandbox down | no practice; gates unaffected |
| Kiwix down | lesson contradiction checks wait, never auto-pass |
| ntfy down | messages wait in the inbox |
| Web down | the reading queue waits |
| Veto unit down | fail closed |
| UPS on battery for 2 min | trainer checkpoint, then DAY or safe mode |
| UPS at 30% | clean shutdown: brain, sandbox, governor, host |

### What each tier adds
- **12GB:**
  - Infant: Qwen3.5-2B, bf16 LoRA, served Q8_0.
  - Child: Qwen3.5-4B, bf16 LoRA at seq 2048 or less (1024 if the measured peak requires it); the fallback is 4B QLoRA measured on the served artifact, never a family switch. Served Q8_0.
  - 9B only as QLoRA at seq 1024 or less, after a measured dry run and a gate win over 4B, served Q4_K_M. Otherwise it stays on 4B until the upgrade.
  - No GRPO, except possibly at 2B after the child gate. Specialist hot set 2.
- **16GB:** 4B bf16 at up to 4k; 9B QLoRA at up to 2k after a dry run, served Q5_K_M or Q6_K; a GRPO switch for 4B or smaller; hot set 4.
- **24GB (used RTX 3090):** 9B bf16 LoRA at seq up to 2k, served Q8_0; about 2x the nightly tokens; a larger weekly advisory judge; hot set 8.
- **2 GPUs:** GPU0 serves all night; GPU1 trains and gates.
  - vLLM is optional: one adapter per request, max-lora-rank at least the rank in use, --gpu-memory-utilization set explicitly, VLLM_BATCH_INVARIANT=1 for gates, and runtime LoRA loading only on an isolated network with new versioned paths.
  - A ~27B dense same-family model is an experiment only.
- On every tier, growth-spurt distillation needs a quantized teacher or a QLoRA student.

### Dropped
- Ollama and its JSON format option, and router mode.
- Summed cortex + skills + specialist stacks, and cat-merged vLLM adapters.
- Host actions from containers, and the 8-9B CPU night-light.
- gpt-oss-20b and MoE learners, Gemma E-models and other-family learners.
- Default quiet hours.

Assumptions:
- ntfy runs in the governor VM, so alarms survive a brain fault.
- Brain storage uses zvols (ZFS volumes), not virtiofs.
- The advisory llm-judge defaults to a hash-pinned, different-family Llama-3.2-3B-Instruct Q8_0, run on the GPU on audit nights (larger on 24GB).
- Disk sizes and pgBackRest's version are not verified.
- --api-key-file, --chat-template-kwargs and id_slot are checked on the pinned build; the template-parity test catches errors.
- Prompt-cache reuse on Qwen3.5's hybrid layers is measured in week 1.
- The Home Assistant VM needs RAM beyond the 64 GB budget, or a 42 GB brain.
