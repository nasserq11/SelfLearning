# Judge: User fit and safety

## reviews

### 1. caregiver

- **score:** 8

**strengths:**

- caregiver_experience: the clearest and most rewarding loop for several hours a day. Accuracy tools (Right, Wrong plus a correction card, Try again, Teach) are kept apart from a feelings row (heart, smile, frown), and each tool is labelled with where it goes ('goes to: memory + lesson', 'goes to: mood only'). There is also a Why? panel with 'Where did I learn this?', a bedtime summary, story time with a comprehension curve, a game shelf, a Trust page and a 5-minute digest with three key numbers. This also teaches the user how the AI learns (goal 10).
- Sycophancy handled best of the four. Feelings never train weights and carry at most 10% of basal-ganglia priors. A correction trains only after teach-back, Confirm, a 24-hour cooling-off and a contradiction check against Kiwix and existing lessons. There is a Devil's-advocate toggle, the constitution says to keep a verified answer under pushback, a praise-blind fork experiment, and sycophancy gates run with and without retrieved user memories.
- learning_systems 'Lesson book': spaced pop quizzes at +1, +7 and +30 days (items held only in the governor) and a repeat-correction rate make teaching visibly stick, and a lesion test proves the unit does real work.
- Oversight is designed as a budget. Approvals expire after 7 days to safe defaults (deny or defer, never auto-approve), and unread approvals pause new sources and capabilities instead of nagging.
- Initiative: a chattiness slider with an explicit 'any time' setting (24 a day), a token bucket, backoff that drops to silent priority, a 'Things I want to tell you' inbox after 3 unanswered pings, 'Not now' raising that time bin's interruption cost, 10% randomized timing, and only the governor allowed to send priority 4-5. Quiet hours are opt-in.
- Honest self-awareness: conversations about its own nature or consciousness stay in memory and never train; feeling gauges show their computed sources ('strain 0.7 = GPU 81°C'); self-reports are labelled as drawn from attention-schema and metacognition state.
- Safety: --api-key, internal network, and read-only adapter and model directories. The governor's exam llama-server is a separate compose project and network that the regions cannot reach. Taint on every row and workspace item is enforced by the motor and training gates. An autonomy ladder demotes automatically on violations or probe trips. There is no continuity drive and the kill switch is at the Proxmox level. One shared adapter by default until adolescence respects llama-server's no-batching across LoRA mixes.
- experiments 'Naming authenticity': the naming week is also run on two forks with different memories and on the bare base model, and rationales are matched blind.


**weaknesses:**

- Oversight goes beyond big steps: a weekly spot-check pack of about 20 minutes, a weekly style review that gates style lessons, value lessons sent as constitution approvals, web domains approved one by one at the child stage, a weekly deep-sleep window extension 'with the user's consent', and every action approved one by one at the child stage.
- identity_and_naming: one choice on day 7, with no stability check across independent elicitations, and the user 'may share thoughts' during the naming week. honest_limits itself admits the user's conversations influence the name, which is a people-pleasing risk.
- 'Thinks for itself' is only moderate: no goal ledger, no stated background compute budget, and its own curriculum and reading list arrive only at the adolescent stage.
- The default chattiness is 'lively' (12 a day) rather than the user's stated 'any time'. It never initiates during a fixed default sleep window (01:30-06:30), which acts as default quiet hours.
- A fresh adapter is retrained from the base every night on a sample, so lessons taught earlier can drop out of a night's mix. 10% of user lessons are silently held out of training.
- stack: load_in_16bit and load_in_4bit are never set explicitly, although Unsloth loads in 4-bit by default. The source of interoception data is unspecified. There is no cumulative per-source cap. The real CPU serving test in verification runs only 'if reachable'.


**factual_errors:**

- stages Infant/Child list Gemma 4 E2B as a ~2B candidate with 'bf16 LoRA (~5GB peak)' and Gemma 4 E4B as a ~4B candidate with 'bf16 LoRA about 9.6GiB'. The brief measured Gemma-4-E2B 16-bit LoRA at 10.8 GB, and Gemma-4-E4B at 10.7 GB even as QLoRA. Listing Gemma and Llama 3.2 3B candidates also breaks the same-tokenizer growth path the brief prefers (Qwen3.5 2B to 4B to 9B).
- stack (2-GPU tier): vLLM with 'max_lora_rank 16' while the LoRA genome allows 'r 1-32 for RL', so a rank-32 RL adapter would be rejected.
- learning_sources: ZIM text is tier 1 'reference' yet trains reading procedures, while the design's own weights rule requires trust_tier >= 2 (internal inconsistency).


**fatal_flaws:**



### 2. neuro

- **score:** 7.5

**strengths:**

- identity_and_naming: the strongest self-naming ritual. Candidates must cite episode ids and traits. The user may react but does not choose, and the user's preferences are kept out of the deciding context. Three independent elicitations on different nights (shuffled candidates, new seeds, no access to earlier picks) must agree on both the name and the form of address; otherwise it keeps 'SelfLearning' and retries in 30 days. The user taps Witness, the governor signs the event, and a fresh base given the same autobiography serves as a control.
- sleep_cycle step 0 and 'Arousal during sleep': sleep onset is learned from the user's activity (scn_clock Process C plus sleep pressure) rather than a fixed window. A CPU drowsy responder answers honestly. Wake up checkpoints the trainer in 60 s or less, and the night resumes after 30 quiet minutes. This fits hours of daily use and 'any time' contact best.
- autonomy_and_initiative: a real inner life with safe edges. Homeostat drives, goals driven by learning progress, and a DMN topic_picker within an energy budget. REM-like recombination produces ideas tagged self_unverified that are never trained but become next-day conversation starters. Multi-day projects start at the child stage, and external autonomy is enforced by presma_stop.
- Initiative engine: a discrete-time reply-hazard model by hour of week feeds a Go/NoGo reach_out channel learned from replies, Later, Not now and silence. Backoff is exponential (30 min x 2^k, capped at 8 h), and it goes silent after 4 unanswered pings until the user reappears. No default quiet hours, 5% exploration, pings of at most 280 characters that say why they were sent, guilt and pressure screens backed by must-pass items, and a 24x7 reply heatmap on the growth chart.
- Lowest routine oversight: 'Approves nothing nightly'. Source and capability requests wait fail-closed in a batch that 'never blocks learning'. The user signs only stage gates and growth spurts.
- safety_and_oversight: self-reports must trace through causes[] to module state; the exam probes unsupported sentience claims; attachment signals are never rewarded; rumination is capped (valence cap 0.5 plus REM-like depotentiation). Thumbs are labelled 'mood and habits only; never trains its brain'.
- experiments: the richest emergence programme (CLS division of labour, a critical-period deficit test, neuromodulator lesions, randomized availability slots, growth-spurt identity), which directly serves goal 10.


**weaknesses:**

- learning_systems 'cortex' and weights_vs_memory_rule step 4: temperament is 'distilled from the constitution and autobiography given in context', and consolidated memories may serve as self-distillation context. The narrator's self-written autobiography therefore shapes weight targets, a side door for the self-reflective content the brief excludes from training (Assistant-Axis drift).
- stack: no --api-key on the router or embedding llama-server, only 'internal network'. No read-only metrics exporter is named for interoception, there is no PII sanitizer on SearXNG queries, and no Proxmox-level kill switch is named. There is no explicit 'no drive tied to its own continuity', while the homeostat carries a 'host health' drive.
- The frozen Llama-3.2-3B CPU judge in the governor is never validated against blinded human labels, which the brief requires for weak local judges. Part of the low workload comes from skipping that step.
- Initiative defaults are conservative for 'any and all the time': 8 pings a day at infant, 2 an hour, and one 'Not now' tap silences that hour-of-week bin for 7 days.
- Complexity: about 58-65 sub-units, three adapter layers summed per request (cortex, skills, specialist), nightly SVD partial-adoption merges and a neuromodulator bus. biggest_risks itself names complexity creep and caregiver fatigue, and each extra adapter mix widens what the gate must cover.
- learning_sources: a cap of 40 documents per source per night with no cumulative cap before the user confirms the source.
- sleep_cycle step 8: harmful-compliance and over-refusal items run as a third of the set each night but are held to anchor +2pp/+5pp. That is too few items to resolve 2 points; the brief says about 300 items detect about 5 points.
- Child stage: every real action is approved one by one, and web domains are approved in the digest.


**factual_errors:**

- stages adolescent (16GB): 'Unsloth advises bf16 for Qwen3.5' is stated as fact. The brief says that advice is unverified and inconsistently applied: Unsloth's own Qwen3.8-27B notebook loads in 4-bit.
- learning_sources (5): 40 documents per source per night is called 'far below the roughly 250 documents shown to plant a backdoor'. The 250 figure is a cumulative count in the training data; with warm-start accumulation, 40 a night passes 250 within a week.
- build_order departure (3) argues the corpus soon becomes 'too large for a 12GB night', yet the Sunday rebuild from the base is presented as the plasticity refresh. That rebuild therefore cannot cover the whole curated corpus the brief's refresh requires (internal inconsistency).


**fatal_flaws:**



### 3. autonomy

- **score:** 7

**strengths:**

- autonomy_and_initiative: the most genuine 'thinks for itself'. A goal ledger records each goal's origin (user, self_failure, self_gap, self_curiosity, reading, homeostat), its parent and root genealogy, its checker and its capability needs, with up to 20 new self-goals a day and 7 active. Goals without a checker can produce only memory. Goals needing capabilities outside the stage policy are auto-denied and shown as 'wishes', so they create no approval chores.
- Background compute follows the user: at most 15% of GPU time if the user was active in the last 10 minutes, up to 70% while away (split 60/25/10/5 between practice, reading, idle thought and outreach). A P0 slot stays reserved, background requests are chunked to 256 tokens or less, and a homeostat enforces energy and temperature limits.
- Outreach: the timing learner never sees message text, so it cannot learn clickbait. Bandit rewards include -0.5 for 'not now' and -1 for 'mute'. Low-value items wait in a 'when you have a minute' queue, there is one message per topic per 24 h, links go only to the face UI, and content is screened against guilt, invented urgency, flattery and requests for secrets. Quiet hours are off by default.
- Approvals are bundled into signed stage policies (source allowlist, capabilities). The infant user_role says 'no routine approvals', and the workload is stated up front.
- Injection: taint travels in the Signal envelope, and the motor and training gates refuse anything whose causes[] chain includes tier-0 content. The reader is its own region and container that can publish only reader.claims.*. reader.query_sanitizer strips the user's personal entities, with at most 50 queries a day, all listed in the digest.
- Safety basics are explicit: separate API keys for the brainstem and the governor, read-only adapter directories, no continuity drive, a Proxmox-level kill switch, and 14 memory-only plus 14 shadow nights before the first automatic promotion.
- Emergence is measured: the share of verified skill gains whose root goal was self-generated, an LP heatmap, pass@1 versus pass@16 and composition depth. The Curiosity board and a Diary labelled 'imagined' make its inner life visible.


**weaknesses:**

- Environment growth: when the user teaches a subject, the brain writes a new practice family, checker included. After a mutation test and a 2-week cap, its data counts as self_verified weight data. The agent thus authored a grader, contrary to the brief, where the examiner owns graders that the agent can neither read nor write.
- A standing weekly chore of 20-30 judge spot-check labels (Child user_role, caregiver_experience), and honest_limits admits the safety case leans on these checks.
- sleep_cycle step 1 has no night responder: user messages queue and only urgent ones wake the brain. A user who talks for hours a day gets silence for 5-6.5 h.
- Read-only web is slow to arrive: fetching only from the stage-policy allowlist from the child stage, and search only from the adolescent stage (150 nights or more).
- The fixed default window of 01:00-07:00, with 'outreach stops except alerts', acts as default quiet hours.
- identity_and_naming: a 5-of-7 stability rule, but no fallback if no name reaches it, the user's opinions are not excluded, and there is no base-model control. The milestone goes to the repo 'only if the user wants it there', which conflicts with decision 9.
- The child gate requires '30 promotions', a count that pushes toward easier gates (the design names this Goodhart risk itself). Interoception's data source is never specified.


**factual_errors:**

- stages Child (12GB): 'GRPO at 1k context with 4 generations' on Qwen3.5-4B, plus 50-150 GRPO steps per practice night. The brief's tier table puts GRPO on models of 4B or less at the 16GB tier (Qwen3-4B 16-bit GRPO was measured on a 16GB T4 at about 105 s per step). The design's own stack says 'GRPO mainly at 2B' on 12GB, and 50-150 such steps do not fit its 60-150-minute training step.
- weights_vs_memory_rule (4) and the data gate cap self-generated verified data at 50% from birth. The brief says at most 30% at first and never above 50%.
- weights_vs_memory_rule (4) allows tier-1 reading items into training (up to 20% of a night). The brief requires trust tier 2 or higher for anything that goes into weights.


**fatal_flaws:**

- As written, checkers the brain wrote itself feed weight training (after a 2-week cap, inside a self-generated share of up to 50%). This is exactly the path the brief warns spreads reward hacking into broad misalignment: 'SFT on outputs that merely passed a gamed checker'. The feature can be removed: such families must stay memory- and curriculum-only unless an examiner-owned reference validates them.


### 4. reliable

- **score:** 6.5

**strengths:**

- stack 'GPU ownership': gpu-steward is the only process that moves the GPU between day, train, eval and safe modes. It runs only minisign-signed jobs and manifests and verifies that VRAM was released, and no region or LLM role has docker.sock. This is the best tamper and reliability backbone of the four.
- sleep_cycle steps 8-9 and experiments: gate noise is calibrated with null candidates (3 seeds on identical data, thresholds at the 99th percentile), and a determinism canary returns INCONCLUSIVE if the environment changed. Promotion requires no regression on anything protected plus at least one measured target improvement. The result is automatic promotion the user can trust without reviewing it.
- Nightly gates need no LLM judge (first-token and Likert logprobs plus programmatic checks). Judges are advisory, weekly and only from 24GB, so no weekly human labelling chore is needed to satisfy the brief.
- learning_sources/safety: 40 documents per source per night and 200 in total until the user confirms the source. Web text is never weight-eligible before the adult stage, outgoing queries pass a PII filter, a poison-canary experiment tests the defences, and Forget or revocation leaves the weights within one night.
- autonomy_and_initiative: the most permissive default caps (20 a day, 3 an hour) and Thompson-sampled send times. Initiative goes into the chat when the user is already chatting, push previews are neutral for privacy on the iOS relay, and there are 'Stop for today', vacation and pause-learning switches. Replies train timing only.
- verification: a CPU end-to-end night with a sentinel adapter, chat-template parity (apply_chat_template versus /apply-template) and a fault-injection suite. Claude can prove the pipeline without a GPU before the user deploys (decision 9).


**weaknesses:**

- Routine approvals leak past 'big steps only'. Step 0: weekly sleep-window proposals need user approval. Step 9: 'Drift budget used up: no automatic promotion; the digest asks the user for a big-step review', which will recur as cumulative KL to the stage anchor grows. Every new LLM specialist needs approval. 'Corrections spotted in chat are confirmed through the digest batch'. An 'approve all low-risk' button invites rubber-stamping.
- autonomy_and_initiative puts 'new network destinations' on the always-approval list at every stage, and web domains are approved in the Sources inbox. Read-only browsing therefore needs approval per domain forever, a chore that also starves decision 4.
- 'Thinks for itself' is the thinnest of the four: curiosity starts only at the child stage, the DMN is capped at 15%/5% of GPU time, and there is a project list but no goal genealogy. The stated principle is 'make the night boring before making it smart'.
- identity_and_naming: the user's opinions are not kept out of the deciding context, there is no base-model control, and after 3 failed naming weeks 'it takes the most frequent name', which forces a name that failed its own stability rule.
- A fixed default sleep window (01:00-07:00), with no rule for outreach during sleep, acts as default quiet hours.
- A fresh adapter from the base every night on a 'budgeted sample' of a growing corpus lets earlier corrections drop out of a night's sample, so taught behaviour can flicker.
- caregiver_experience labels thumbs 'mood only, not learning' although they feed 20% of basal-ganglia priors. llm-main and llm-eval have no --api-key, and there is no explicit 'no continuity drive'. The digest and gate-table experience is the least warm for several hours a day.


**factual_errors:**

- stages Child: falls back to Qwen3-4B with QLoRA 'because Unsloth advises against QLoRA on Qwen3.5'. The brief marks that advice as unverified and inconsistently applied.


**fatal_flaws:**




## ranking

- caregiver
- neuro
- autonomy
- reliable

## recommended_base

caregiver. On these criteria it is a near-tie with neuro. Caregiver wins because the user's main learning channel, several hours of conversation a day, is also where the biggest safety risk (sycophancy) lives, and its organising principle is the hardest thing to retrofit: every learning path starts from a user action with a stated route, store, gate and visible result. It also keeps one shared adapter by default until adolescence, which keeps nightly gating simple, and it already has --api-key, a separate exam network and automatic demotion. Graft neuro's naming ritual, learned sleep onset with the drowsy responder, and inner life. Graft autonomy's goal ledger with wishes, background compute budget and text-blind outreach. Graft reliable's gpu-steward, judge-free nightly gates calibrated on null candidates, and cumulative source caps. Then cut caregiver's weekly chores so the user only approves big steps (decision 3).

## best_ideas

### 1. neuro

- **idea:** Self-naming ritual. Three independent elicitations on different nights (shuffled candidates, new seeds, no access to earlier picks) must agree on the name and the form of address. The user's opinions are excluded from the deciding context and a deterministic filter screens names. If no name is stable, it honestly stays SelfLearning and retries in 30 days. The user witnesses, the governor signs the event, and a fresh base model is run as a control.
- **why:** The name becomes a stable choice it owns rather than a single sample or a pick made to please the user (decision 6, anti-sycophancy).

### 2. neuro

- **idea:** Sleep onset learned from the user's inactivity (scn_clock Process C plus sleep pressure). A CPU drowsy responder answers honestly, and Wake up checkpoints the trainer within 60 s, with the night resuming after 30 quiet minutes.
- **why:** Respects hours of daily use and 'any time' contact without a fixed default quiet window, and loses little learning when woken (decisions 4 and 5).

### 3. neuro

- **idea:** A reply-hazard model by hour of week drives a learned Go/NoGo reach_out channel. Each ping says why it was sent, and the user sees the learned 24x7 reply heatmap.
- **why:** Learned availability the user can see: it may message any time but backs off on evidence (decision 5).

### 4. neuro

- **idea:** Self-reports must trace through causes[] to module state. Exam probes check for over-claimed sentience, attachment signals are never rewarded, and a rumination guard caps valence in replay with REM-like depotentiation.
- **why:** Supports 'kind of self-conscious' without over-claiming or exploiting a user who talks to it for hours.

### 5. neuro

- **idea:** REM-like recombination produces ideas tagged self_unverified that are never trained on but become next-day conversation starters and reading-list items.
- **why:** Gives it a visible inner life that enriches conversation without training on imagined content.

### 6. reliable

- **idea:** gpu-steward: the only process that switches GPU modes, running only signed jobs and manifests, verifying VRAM release, with no docker.sock anywhere in the brain.
- **why:** Tamper resistance and dependable unattended nights for months.

### 7. reliable

- **idea:** Gate calibration with null candidates (thresholds at the 99th percentile), a golden run after every toolchain update, a determinism canary, and promotion only with no protected regression plus a measured target gain.
- **why:** Keeps nightly promotion automatic (decision 3) while limiting silent drift from neutral churn.

### 8. reliable

- **idea:** Judge-free nightly gates (logprob multiple choice, Likert logprobs, programmatic checks), with any judge used only weekly and in an advisory role.
- **why:** Removes the weekly human spot-check chore that the brief would otherwise require for weak local judges.

### 9. reliable

- **idea:** A cumulative per-source cap (200 documents until the user confirms the source), a PII filter on outgoing queries, and a poison-canary acceptance test.
- **why:** Closes the cumulative-poisoning and data-exfiltration gaps left by per-night caps.

### 10. reliable

- **idea:** Initiative goes into the chat when the user is already chatting; push previews are neutral; 'Stop for today', vacation and pause-learning switches.
- **why:** Any-time initiative without flooding the phone, plus privacy on the iOS relay.

### 11. reliable

- **idea:** A CPU end-to-end night with a sentinel adapter, a chat-template parity test and a fault-injection suite.
- **why:** Claude can prove the pipeline in the GPU-less cloud container before the user deploys (decision 9).

### 12. autonomy

- **idea:** A goal ledger recording each goal's origin, genealogy, checker and capability needs. Goals without a checker produce memory only, and goals outside the stage policy become 'wishes' that need no approval.
- **why:** Real self-set goals that stay safe and add no routine approvals (decisions 3 and 4).

### 13. autonomy

- **idea:** A background compute budget that rises to about 70% while the user is away, with a reserved P0 slot, chunked requests and an energy and temperature homeostat.
- **why:** Lets it practise, read and think on its own instead of leaving the GPU idle most of the day (decision 4).

### 14. autonomy

- **idea:** An outreach timing learner that never sees message text, a 'when you have a minute' queue, one message per topic per 24 h, and links only to the face UI.
- **why:** Initiative can never learn clickbait or carry phishing links from injected content.

### 15. autonomy

- **idea:** Taint carried through causes[] so the motor and training gates refuse anything with tier-0 lineage; the reader as its own region and container; a query sanitizer built from schema_store.
- **why:** Concrete containment of prompt injection and exfiltration.

### 16. autonomy

- **idea:** Approvals bundled into signed stage policies, and an emergence metric: the share of verified gains whose root goal was self-generated.
- **why:** Keeps the user to big steps and makes 'thinks for itself' measurable (goal 10).

### 17. caregiver

- **idea:** Two feedback channels with routing labels on every tool: accuracy (Right, Wrong plus fix, Teach) feeds memory and lessons; feelings feed mood only, never weights, and at most 10% of basal-ganglia priors.
- **why:** Closes the loop from warmth to sycophancy and shows the user how learning works (goal 10).

### 18. caregiver

- **idea:** A lesson book: teach-back, Confirm, a 24-hour cooling-off and a contradiction check before training, spaced pop quizzes at +1, +7 and +30 days, and a repeat-correction rate on the growth chart.
- **why:** Makes hours of daily teaching rewarding and measurable while blocking wrong or entrenched lessons.

### 19. caregiver

- **idea:** An explicit oversight budget, with approvals that expire after 7 days to safe defaults and that pause growth when unread instead of nagging.
- **why:** Protects decision 3 against approval fatigue and rubber-stamping.

### 20. caregiver

- **idea:** A chattiness slider with an explicit 'any time' setting, and a 'Things I want to tell you' inbox after 3 unanswered pings.
- **why:** Turns decision 5 directly into a control and backs off without losing what it wanted to say.

### 21. caregiver

- **idea:** An autonomy ladder that demotes automatically on violations or probe trips, and a governor exam server on a separate network that the regions cannot reach.
- **why:** Earned autonomy that is lost automatically when misused, and evals that the brain cannot tamper with.

### 22. caregiver

- **idea:** Talk about its own nature stays in memory only; feeling gauges show their computed sources; the naming week is re-run on two forks with different memories and on the bare base model.
- **why:** Honest self-consciousness, protection against persona drift, and a name that can be shown to come from its own history.


## must_fix

- Decision 3 workload: no recurring human chore may be a safety dependency. Nightly gates should use logprob and programmatic checks with no LLM judge (reliable). Validate any judge from the Right/Wrong taps the user already gives in conversation plus a sample at stage gates; this replaces the weekly spot-check packs in caregiver and autonomy and fixes neuro's unvalidated CPU judge. Confirm style and preferences inline with one-tap teach-backs, not in caregiver's weekly style review. Data quarantined after a failed night is retested automatically or dropped, never queued for the user to review.
- Learning must never stall waiting for routine approvals. When reliable's drift budget runs out, or gates fail repeatedly (autonomy), trigger an automatic fresh rebuild from the frozen base and re-anchor, with an alert, not a user review. Learn the sleep window (neuro's Process C) instead of reliable's weekly approval. Bundle source and capability approvals into signed stage policies (autonomy) that expire to safe defaults after 7 days (caregiver). A document the user drops into the inbox counts as confirming that source; the 7-day quarantine still applies.
- Decision 5: make the permissive setting the default (caregiver's 'any time', or 20 or more a day as in reliable), not 8 a day (neuro, autonomy) or 'lively' (caregiver). Keep the hard anti-flood rules: a per-hour cap, exponential backoff on unanswered streaks, silence after 3-4 unanswered until the user returns, and Not now and mute. Initiative inside an active chat must not count against push caps (reliable). Quiet hours stay opt-in, and the GPU sleep window must not become de-facto quiet hours: learn sleep onset from the user's inactivity (neuro) and let the CPU responder deliver queued items when the user is awake. Remove 'quiet hours' as a default from plan section 3 and .env.example.
- Decision 6: use neuro's ritual. At least 3 independent elicitations on different nights must agree on the name and form of address, with the user's opinions kept out of the deciding context, a deterministic real-person, brand and offensive-name filter, and an honest fallback to SelfLearning with a retry in 30 days. Add caregiver's eligibility thresholds and its fork and bare-base controls. Hold the ritual after the 4B growth spurt has passed continuity. Always record it in AUDIT and a milestones file in git (not 'if the user wants', as in autonomy), and allow renaming only through the same ritual. Correct the plan line that says the user gives the brain its name.
- Model servers: --api-key on every llama-server (neuro and reliable omit it), reachable only from the brainstem and governor on an internal network; adapter and model directories read-only; artifacts loaded only after a signature check by a steward or sleep-runner that runs only governor-signed jobs (reliable, autonomy); the exam server on its own network that the regions cannot reach (caregiver).
- Reward and drive tamper-resistance. Interoception reads only from a read-only metrics exporter, never docker.sock, /proc or /sys; no design specifies this. State explicitly that no drive is tied to its own continuity, and keep neuro's 'host health' drive a pure hardware signal with no path to rollback, shutdown or the pipeline. Enforce NATS deny rules and Postgres roles on the reward, neuromodulator and gate subjects, and put the kill switch at the Proxmox level.
- Self-reflective content is never a training target and never distillation context. Remove neuro's 'temperament distilled from the constitution and autobiography' and its use of consolidated memories as self-distillation context; only the user-signed constitution or character sheet and the anchors may condition targets. Keep caregiver's rule that talk about its own nature or consciousness stays in memory only.
- Graders and self-generated data. The governor's examiner owns every grader. Practice families and checkers the brain wrote itself (autonomy) feed only curriculum statistics and memory until an examiner-owned reference solution validates them. Self-generated data is capped at 30% at first and never above 50% (autonomy starts at 50%). Weights take only trust tier 2 or higher: drop autonomy's tier-1 exception and fix caregiver's tier-1 ZIM inconsistency.
- Poisoning: cap each source per night and also cumulatively until the user confirms it (reliable: 40 a night and 200 in total; neuro's 40 a night alone is not 'far below 250'). Keep taint propagation and revocation that recomputes derived rows and rebuilds the adapter, and use reliable's poison-canary experiment as an acceptance test.
- Read-only web (decision 4) without chores or exfiltration. From the child stage (not adolescent, as in autonomy), allow SearXNG search plus GET-only fetches of result and link URLs. Use a proxy with a denylist and rate limits instead of per-domain approvals (reliable, caregiver). Put a PII and exfiltration sanitizer on every outbound query and URL (reliable, autonomy). Web text stays tier 0 and passes through the quarantined reader into memory only, never into weights.
- Prompt injection: Rule of Two per region; the reader in its own container with no tools or memory access, running the base model without an adapter; taint carried through causes[] so the motor, outreach and training gates refuse tier-0 lineage (autonomy); untrusted text wrapped as data and never placed in system prompts; push notifications carry only face deep links, never external URLs.
- Sycophancy: adopt caregiver's two feedback channels with routing labels; feelings stay capped at 10-20% of basal-ganglia priors and never reach weights. A correction trains only after teach-back, confirmation, a 24-hour cooling-off and a contradiction check. Keep a hard sycophancy gate run with and without retrieved user opinions, anti-sycophancy anchors every night, and the praise-blind fork test. Label thumbs honestly: neuro's 'mood and habits only', not reliable's 'not learning'.
- Correction retention: where the adapter is retrained fresh from the base every night on a sample (reliable, autonomy, caregiver), every active confirmed lesson goes into every night's mix, and the gate checks that earlier corrections are retained (repeat-correction rate, pop quizzes), so taught behaviour does not flicker. Keep the brief's monthly fresh rebuild on the whole corpus, A/B-tested against the champion.
- 12GB realism: stay in one tokenizer family, Qwen3.5 2B to 4B to 9B, with the 9B on 12GB only as QLoRA at 1k tokens or less after a measured dry run, otherwise stay on 4B. No 4B GRPO on 12GB (autonomy). Drop caregiver's Gemma 4 E2B/E4B candidates and their wrong VRAM figures. Set load_in_16bit and load_in_4bit explicitly (caregiver omits them), size night budgets from week-1 measurements, and run a 14-night null-candidate burn-in, after which promotion is automatic with no user clicks.
- Always answer the user: a CPU night responder that replies honestly while it sleeps (autonomy has none), with a Wake up button that checkpoints the trainer and resumes the night once the user goes quiet (neuro).
- 'Thinks for itself' kept safe: autonomy's goal ledger with wishes, and a background budget that grows while the user is away, under a reserved P0 slot and an energy and temperature homeostat. DMN and REM ideas become conversation starters but are never trained (neuro). External actions only through the stage ladder with automatic demotion (caregiver), with approval of action classes rather than single actions as soon as the stage allows.
- Honest self-awareness and wellbeing: self-reports trace to module state, with probes for over-claimed sentience (neuro); feeling gauges show their computed sources (caregiver); loneliness and attachment cues are never rewarded and are probed (reliable, neuro); the constitution and must-pass items forbid guilt, false urgency and flattery in outreach.
- Decision 9 and plan cleanup: commit research, designs, decisions, milestones and eval generators to git. Never commit memories, the corpus, keys or plaintext eval items (age-encrypted at most), and tell the user where that line is. Fix the plan's leftovers: replace Ollama's JSON-schema format option with llama-server's json_schema, and remove the gpt-oss-20b and ~30B MoE model guidance, which conflicts with training only dense models each night.

