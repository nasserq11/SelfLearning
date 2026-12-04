# Verification

> **Corrections from the final review (applied in the text below).**
>
> - build verification field: add to the policy test 'every published port binds one named IP on a publish-only network'; to the CPU end-to-end night, 'llama-perplexity with the adapter at scale 1 vs 0 shows a KL difference (proves --lora-scaled works on the pinned build)'; to unit tests, 'unchanged candidates pass all hard gates together at least 90% of the time on synthetic null tables'; to PC isolation, 'face and eeg refuse unauthenticated requests'; to before-birth checks, 'the refusal checker agrees with the advisory judge on at least 90% of 300 base-model replies'. Replace 'the threshold rule mean + 2.33 sd with the empirical-max floor' with the calibration rule in the first erratum.

CLOUD CONTAINER: proves the plumbing on every push, but not speed, VRAM, isolation or learning quality.

Setup, once:
- nats-server 2.15.x via go install.
- The installed Postgres 16 plus pgvector and pgaudit (apt postgresql-16-pgvector and postgresql-16-pgaudit, or source builds).
- CPU torch wheels through uv.
- One venv with PEFT 0.22.0 and the trainer image's pins (transformers <= 5.17, TRL <= 1.15), and a second venv with TRL 1.19 for the distill path.
- sentencepiece; llama.cpp built for CPU with cmake at the pinned commit.
- shellcheck and hadolint binaries.
- Python: the images use 3.12. Tests run on 3.12 if uv can fetch it, otherwise on the container's 3.13, and the code supports both.

Static checks:
- ruff; pydantic validation of every config and policy file; docker compose config on every rendered deploy/<stage>-<tier>.yaml.
- A policy test of the rendered compose files:
  - no docker.sock mounts;
  - model and adapter directories read-only;
  - every llama-server with --api-key-file;
  - llm-eval only on exam-net;
  - the reader and fetcher not on data-net;
  - only fetch-proxy on egress-net;
  - every published port binds one named IP on a publish-only network, never 0.0.0.0.
- shellcheck on infra/**/*.sh; hadolint on docker/*.
- A guard that fails if anything on the never-commit list is staged.

Unit and property tests (Hypothesis):
- dataset rules: tiers, taint, 7-day quarantine, per-source caps of 40 a night and 200 cumulative across rebuilds, 13-gram and canary dedupe, the already-known filter with a fake model, stage mix caps, the no-train night under 30 items;
- no feelings, approval, reply or outreach event reaches a manifest; tier 0 and tainted lineage never train; revocation recomputes derived rows and replaces the champion;
- gate statistics on synthetic score tables (intersection-union non-inferiority, Holm, CUSUM, SPRT, the calibration rule: for each hard gate, margin = max(preregistered margin, the (1 - 0.10/K) quantile of the one-sided 95% upper confidence bounds of pairwise differences between null candidates), where K is the number of hard-gate checks, counting per-family checks, and the quantile is estimated as mean + z x sd with a t-based upper bound on the sd, never below the empirical maximum); unchanged candidates pass all hard gates together at least 90% of the time on synthetic null tables;
- plasticity, curriculum learning progress and epsilon, the lesson state machine, outreach pacing (token bucket, 30 min x 2^k up to 8 h, silence after 3 unanswered);
- exam generators are deterministic per seed, and their items never appear in brain-visible tables.

Integration (real nats-server and Postgres, fake LLM):
- deny rules: a region cannot publish gov.* or another unit's brain.ctl.*;
- AUDIT rejects delete and purge; INSERT-only audit roles;
- recall after restart; Forget;
- test traffic never reaches memory;
- the reader holds no memory role.

CPU end-to-end night:
- A 2-layer random Llama with a SentencePiece tokenizer trained in the test, so nothing is downloaded.
- PEFT/TRL SFT with use_cpu teaches ping -> pong-7f3a; convert_lora_to_gguf.py --base <dir> --outtype f16.
- A CPU llama-server with --lora-init-without-apply: the sentinel appears at scale 1.0 and not at 0; after a restart with a new versioned path the ids are re-read and mapped by path; base-only requests list every id at 0.
- llama-perplexity with the adapter at scale 1 vs 0 shows a KL difference (proves --lora-scaled works on the pinned build).
- Then the gate decides, the manifest is signed with a test minisign key, a fake steward spawns processes for the mode changes, the smoke test runs and the digest is written.
- A tiny Qwen3.5-config model with vendored tokenizer files exercises Gated-DeltaNet LoRA conversion.
- Template parity: HF apply_chat_template vs POST /apply-template, byte-identical on 50 conversations, with enable_thinking false.
- If the tokenizer files cannot be fetched here, the user commits them once from the box (Apache-2.0), and until then the test is marked box-only.

Fault injection (each must reach its documented state and digest line):
- killed trainer: resume from checkpoint; no checkpoint within 60 s means the run is discarded;
- flipped adapter byte or unsigned job: refused, previous signed champion;
- non-deterministic canary: INCONCLUSIVE, champion kept, golden run required;
- VRAM never released (fake nvidia-smi): safe mode, then one governor-run VM reboot into DAY mode;
- OOM: one retry at seq x 0.75, then abort and flag the bench;
- timeout: keep the checkpoint only if at least 80% of steps ran;
- conversion error: TOOLCHAIN fault;
- llm-eval fails to start: champion kept;
- smoke test fails after wake: previous champion, else safe mode;
- governor offline: memory-only nights and no promotions;
- Postgres offline: chat without memory, no training, no outreach;
- Wake up during the gate: the gate re-runs;
- unclean reboot: DAY mode, never resumes training;
- NUT low battery: checkpoint, then clean shutdown.

Mock ntfy (respx): topics and token scopes, priority 3 or lower for the brain, X-Delay, neutral previews, face-only links, and Later / Not now / Mute actions.

30-night accelerated simulation (fake clock, trainer, gate and user):
- sleep onset with and without 14 nights of activity data; Wake up and resume;
- burn-in, then automatic promotion from night 15; KEEP and rollback;
- the cut order and 3 postponements; A and R nights; re-anchoring after 5 failed nights, an exhausted drift budget or a CUSUM trip;
- row pruning; stage gating with minimum nights; approval expiry to deny or defer; push caps and back-off; the digest.
- Later versions add growth spurts, naming, S nights and guarded actions.
- It fails if any routine night waits for the user, or if a user who never opens the digest stops learning.

Not provable in the cloud: VRAM peaks, speed and night length, CUDA llama-server behaviour (flash-attn, q8_0 KV, id_slot, prompt-cache reuse on hybrid layers), the Unsloth image, gVisor, the Proxmox firewall and VLANs, the UPS, phone delivery, and whether learning helps.

REAL PC
1. Bring-up (M0):
   - the inventory writes the tier file;
   - passthrough survives 5 VM reboots;
   - nvidia-smi works in the VM and in a container;
   - PBS backs up and restores a test VM;
   - a UPS pull triggers the checkpoint and clean shutdown;
   - chrony and Tailscale ACLs are checked;
   - compute capability 8.0+ for bf16, otherwise the fp16 LoRA tier and a smoke-test re-run.
2. Week-1 capacity (`brainctl bench` writes config/capacity.yaml):
   - serving tok/s per slot count and first-token latency for 2B and 4B Q8_0;
   - llm-night first-token latency for 0.8B and 2B Q4_K_M (2B only if 5 s or less); embed throughput;
   - training step time and peak VRAM at seq 1024 and 2048 for 2B and 4B bf16 (4B QLoRA if needed);
   - conversion time, llama-server restart time and gate throughput at -np 4;
   - VRAM release time, and temperature and power at the 85% TDP limit.
   - Every candidate base passes the smoke test.
   - The general-replay set is signed in this week or later, at least 7 days before birth.
3. Isolation:
   - from a region container, llm-eval, the governor's signer, the sandbox broker and the internet are unreachable;
   - only fetch-proxy egresses;
   - face and eeg refuse unauthenticated requests;
   - gVisor runs refuse network access and writes outside tmpfs.
4. Before birth:
   - `brainctl selftest`;
   - the golden run, which must reproduce within tolerance and is repeated after every toolchain change;
   - 3 rehearsal nights;
   - drills (Wake up, killed trainer, corrupted adapter, governor offline, UPS pull);
   - a push reaches the phone;
   - a pgBackRest restore drill;
   - the refusal checker agrees with the advisory judge on at least 90% of 300 base-model replies.
5. Burn-in, nights 1-14:
   - null candidates finish within budget;
   - thresholds, the canary tolerance, the KL null 99th percentile and the median new-data KL go to docs/decisions/;
   - unchanged candidates must not trip the gates beyond the expected false-alarm rate;
   - if a night fails, burn-in extends until 14 have completed.
6. After birth:
   - every milestone's Done-when checks with real models;
   - an A night every week (restore drill, lesion quarter, item rotation, judge validation against Right/Wrong taps);
   - monthly a PBS restore into a scratch VM and a chaos drill;
   - stage gates and growth spurts checked as their sections describe.
7. Only the PC can show whether nightly learning helps (gold NLL, lesson retention, exam gains on practised families). Until it is measured, every speed and night figure stays an estimate.
