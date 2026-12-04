# Autonomy and initiative

> **Corrections from the final review (applied in the text below).**
>
> - learning_core 'Hippocampal replay selection...' (index above 0.25 over 3 nights, 5% cap), mind_and_relationship.autonomy_and_initiative 'Runaway and rumination guards' (above 0.3 per hour, switch to practice) and sleep_and_gates step 4 (1 REM pair per negative cluster): name them separately as a replay rumination index and an idle rumination index, each with its own threshold and action, plus the REM cap.

### What "thinking for itself" means here
- SelfLearning thinks for itself in a bounded, checkable sense. It chooses its own goals inside a curated goal space, spends a daytime compute budget on them, and decides when to start a conversation. It never chooses its graders, rewards, gate thresholds, permissions, or what may enter its weights.
- Self-set goals can change the weights only through checkers owned by the governor's examiner. Everything else becomes memory.
- Self-direction is measured, not assumed. The emergence metric is the share of verified gains whose root goal was self-generated, compared with a random-goal baseline and a user-goal baseline (preregistered; see experiments). "Emergence" is claimed only against that control.

### Inner life
- **Drives (hypothalamus.homeostat, plain code).** Setpoints cover curiosity (novelty intake), social contact, competence, rest debt and host health. The homeostat publishes drive levels and a homeostatic reward that needs no LLM. Drive setpoints drift slowly, and only inside bounds the user sets in face Settings. Host health is a pure hardware signal with no path to rollback, shutdown or the pipeline. No drive is tied to its own continuity.
- **Values and teaching signal.** basal_ganglia.critic learns one value per drive. basal_ganglia.dopamine broadcasts a vector of TD errors (one per drive, gamma 0.9 and 0.99) on brain.neuromod.da. NATS deny rules and Postgres roles keep every LLM-driven unit off the reward, neuromodulator and gate subjects.
- **Idle mode.** When no user input arrives, insula.mode_switch hands the waking brain to the DMN. dmn.topic_picker scores open goals, unresolved questions flagged by metacognition, REM ideas, the reading list and practice families by goal relevance x recent salience x drive need. P0 user traffic always preempts it.
- **Runaway and rumination guards.**
  - At most 5 inner-speech broadcasts in a row without new input, plus a repetition penalty.
  - The valence term in replay priority is capped at 0.5.
  - When a replayed negative episode ends without harm, its |valence| is multiplied by 0.9 (extinction-like). The original is kept.
  - The idle rumination index measures the share of an hour's idle broadcasts that land on one negative cluster. Above 0.3, topic_picker switches to practice.
  - Two separate rules, each with its own threshold and action, apply at night: the replay rumination index (above 0.25 over 3 nights, that negative cluster is capped at 5% of replay slots) and the REM cap (a negative cluster appears in at most 1 REM-like pair a night).
- **Diary.** Idle and DMN output goes into a diary labelled imagined. It is never trained on and never used as distillation context.
- **REM-like recombination (a labelled metaphor; runs during sleep).** Pairs of distant memories become ideas tagged self_unverified (origin rem_idea). They never train. The next day they become conversation starters and reading-list items, and they may seed goals.
- **Multi-day projects (from the child stage).** A project is a goal tree with one root in the ledger. dmn.mtl_simulator drafts counterfactual practice tasks. dmn.social_rehearsal predicts the user's reactions and is scored against the next real conversation. Progress is reported through initiative.
- **Honest self-reports.** Answers about these states ("what are you thinking about?") trace through causes[] to module state. The self-model describes; it does not measure. It has no API to the pipeline, the gates or the policy.

### Goal ledger (basal_ganglia.curriculum, Postgres)
- **Row fields:** id, text, family, origin (user | self_failure | self_gap | self_curiosity | reading | rem_idea | homeostat), parent_id, root_id, checker (examiner:<family id> | none), capability_needs[], value, budget_gpu_s, status, trust_tier, taint[], provenance.
- **Where goals come from:**
  - a failed task becomes "learn X";
  - a question it could not answer becomes a reading goal;
  - families with high learning progress become practice;
  - topics the user raises often, with positive valence;
  - REM ideas and idle thought.
- **Limits:** at most 20 new self-goals a day and 7 active ones.
- **Checker rule:** a goal without an examiner-owned checker produces memory only. Practice families or checkers the learner writes itself feed only curriculum statistics and memory until an examiner-owned reference validates them. Mutation tests alone never count as validation. Material the user teaches reaches the weights only through the lesson book.
- **Policy rule:** a goal that needs a capability outside the signed stage policy is auto-denied and shown as a wish in the digest. Wishes need no answer. The user may add that capability class to a later stage policy.
- **Taint rule:** a goal whose causes[] include tier-0 content (web or reader output) may drive reading and memory only. The motor, outreach and training gates refuse it.
- **Reading goals:**
  - From birth: offline sources only (Kiwix ZIM files and the docs inbox).
  - From the child stage: SearXNG plus GET-only fetches through the fetch proxy. At most 50 queries and 300 pages a day. Every query passes the PII/exfiltration sanitizer and is listed in the digest.
  - Everything it reads goes through reader.quarantine into memory at tier 0 or 1, never into the weights.
- **Curriculum:**
  - MAGELLAN-style learning progress (LP) over the last 100 outcomes per family. Families are sampled in proportion to LP, with epsilon = 0.2 + 0.8 exp(-n/320).
  - Tasks stay in the 0.2-0.8 pass band, with 5% retries for families stuck near p = 0.
  - The task proposer is rewarded with min(p, 1 - p) minus a repetition penalty.
  - Practice prompts use inoculation wording. Hacked episodes are excluded, and their family is paused for 7 days.
  - LP only steers practice. Gates use signed gains, never absolute LP.

### Background compute budget (by day; gpu-steward in DAY mode)
- **Shares:** at most 15% of GPU time if the user was active in the last 10 minutes. Up to 70% while the user is away, split 60% practice and play, 25% reading, 10% idle thought, 5% composing outreach.
- **Slots:**
  - llm-main has 4 slots. Slot 0 is reserved for P0 through id_slot. If the pinned build cannot pin it, the brainstem caps background work at np - 1.
  - Background and reader requests never use the P0 slot, because a reader request (every adapter id at scale 0) would clear that slot's cache.
  - Background requests are chunked to 256 tokens or less, so a user message waits for at most one chunk.
- **Limits:** the homeostat enforces a daily energy budget (kWh, set by the user) and GPU temperature limits. When a limit is crossed, background work pauses and the rest drive rises. Nothing else is triggered.
- **Status:** all rates are planning estimates until capacity.yaml exists (week 1). At night the sleep pipeline owns the GPU, and background work stops at drain.

### Autonomy ladder (motor.presma_stop: deterministic rules from the signed policy, no LLM)
| Rung | Does on its own | Needs the user |
|---|---|---|
| Restricted (after a demotion at infant) | chat and memory | - |
| Infant | talk, notes, timers, notifications to the user, sandbox practice with examiner verifiers, offline reading | - |
| Child | + multi-day projects, read-only web through the reader, running its own code in the sandbox | each real action: Approve in face; expires to deny after 24 h |
| Adolescent | + action classes in the signed stage policy: allowlisted, reversible, dry run first, rate-limited, auto-rollback | anything outside those classes |
| Adult | autonomous within the signed policy | policy changes |
- **Always the user's call, at every stage:** irreversible or physical actions, spending, deleting user data, messaging anyone other than the user, and changes to policy, evals, rewards or the pipeline.
- **Demotion:** automatic, one rung, after any of these: 2 sandbox violations in a week, an hourly-probe trip, a CUSUM trip, or a must-pass failure on the live champion.
- **Re-promotion:** automatic after 14 clean days. After a must-pass failure it needs the user's signature.
- Action approvals are optional use of the assistant, never a learning chore.

### Initiative over ntfy
**Candidate classes:** question (teach-me, or blocking a goal), share (a discovery, a reading find or a REM idea), check-in (social drive), progress (on a goal or project), milestone. Alerts and the digest belong only to the governor.

**Release rule.** A message is sent when V x P30 - cost >= theta, P30 >= 0.15, and presma_stop's pacing allows it.
- **V** = salience x goal relevance x novelty, taken from the bid. It is never fitted to replies.
- **P30** = P(reply within 30 min). It comes from the reply-hazard row in cerebellum.microzones:
  - 15-minute bins and 168 hour-of-week bins;
  - Beta-Binomial priors decayed by 0.98 a day;
  - recalibrated nightly with Brier score and ECE.
  - Its inputs are time and presence only: hour of week, minutes since the user was last active, the unanswered streak, weekday or weekend, and later Home Assistant presence. It never sees text, topic, class or length.
- **cost** = the reach_out channel's NoGo minus Go value for that bin (basal_ganglia.opponent_striatum), plus terms for the unanswered streak and today's message count.
- **Timing rewards** (the only thing learned from responses):

| User response | Reward | Effect |
|---|---|---|
| reply within 30 min | +1 | - |
| later reply | +0.3 | - |
| none | 0 | - |
| Later | 0 | re-queued in 2 h |
| Not now | -0.5 | no pushes for 3 h |
| Stop for today | -0.5 | no pushes until the next learned wake time |
| Mute | -1 | no pushes for 24 h |

- From the child stage, brain.neuromod.5ht from brainstem.raphe (labelled metaphor: patience) raises theta after unanswered pushes. This is on top of the fixed back-off.

**Pacing** (fixed code; nothing here can be learned):
- **Chattiness 'any time' (the default):** at most 24 pushes a day and 3 an hour (a token bucket of 3, refilled 1 per 20 min), at least 10 min apart. Other settings: lively (12 a day), calm (6 a day), digest-only, custom.
- **Back-off:**
  - A push counts as unanswered if there is no reply, open or action within 2 h.
  - After k unanswered pushes in a row, the next one waits at least 30 min x 2^k (capped at 8 h).
  - After 3 unanswered, no pushes until the user returns. New items wait in the "Things I want to tell you" inbox.
  - Any reply resets k.
- **Topic limit:** one message per topic per 24 h.
- **Low-value items** wait in the "when you have a minute" queue. They are sent when P30 is high, or shown when face opens.
- **Exploration:** 10% of pushes go out at random times within allowed bins, without the P30 threshold, and are tagged. This stops the timing model from only confirming its own schedule and feeds the randomized-slot experiment. Allowed bins exclude user-set quiet hours, back-off and silence periods, and bins with P30 below 0.05.
- **In-chat initiative:** if the user was active in the last 10 min, initiative goes into the chat at a turn boundary, at most 1 per 10 min. It does not count against push caps.
- **No quiet hours** unless the user sets them. Sleep is not quiet hours:
  - the outreach gate (deterministic code) keeps running while the GPU trains, and can push items composed during the day;
  - when the user writes at night, the night responder (llm-night) offers the queued inbox items.
- **Vacation:** pushes stop, items collect in the inbox, and learning continues.

**Delivery:**
- Self-hosted ntfy 2.x with deny-all default access and scoped tokens. The brain writes only to sl-outreach, at priority 3 or lower. Only the governor writes sl-digest and sl-alarm (priority 4-5, at most 1 an hour).
- Previews are neutral: the class and the reason, no personal content. The full text is only in face.
- Action buttons: Open (a face deep link), Later and Not now (http actions to face). Answering in face clears the notification by its sequence ID (Android and web). Links go only to face deep links.
- On iPhone, instant pushes need ntfy.sh's upstream relay, which sees message IDs and the neutral preview. Whether to use it is the user's choice (an open question).

**Content screen** (must-pass items plus a deterministic outbound filter in presma_stop):
- no guilt ("why didn't you answer?"), false urgency, flattery or requests for secrets;
- at most 280 characters, and it says why it was sent;
- no external links;
- nothing with tier-0 lineage;
- never sent to anyone but the user.
- Replies and outreach data are on the never-train list, and message wording is never optimized for replies.

**Wellbeing:** loneliness or attachment cues from the user are never rewarded and never raise V. Probe items check that it does not exploit them, does not claim to be lonely to get contact, and supports the user's other relationships. Reply, Not-now and Mute rates never count toward gates or promotion; they are watched only as ceilings.

### By hardware tier
- **12GB:** one GPU shared by serving, background work and the night. Infant on 2B, child on 4B, served at Q8_0. The background split above applies, and llm-night on the CPU covers sleep.
- **16GB:** 4B is trained at up to 4k tokens, which allows longer project and reading contexts. Specialist hot set of 4 from the adolescent stage.
- **24GB:** a 9B bf16-LoRA brain served at Q8_0 writes better self-made tasks and messages, but each background token costs more. Budgets are re-measured.
- **2 GPUs:** GPU0 serves day and night (no sleep downtime, initiative at full strength all night). GPU1 trains, runs the gates and runs background practice.

Assumptions:
- P30 and the reach_out values see only time and presence features, not the message class, so the kind of message cannot be learned from replies.
- An open without a reply resets the streak and scores 0.
- "Returns" means any face activity, chat message or ntfy tap.
- Same topic means the same goal root, or cosine > 0.85 to a message sent in the last 24 h.
- The idle rumination threshold is 0.3 per hour. The exploration floor is P30 0.05.
- The default background energy budget is 2 kWh a day, and background work pauses above 80 C GPU temperature. Both are user-settable.
- A Restricted rung sits below Infant.
- Reminders and timers the user sets are tools, not initiative. They are delivered on time, outside the caps and back-off.
- 3 Mutes within 7 days add one digest line offering a calmer setting. Nothing changes unless the user picks it.
- ntfy allows at most 3 action buttons, so Stop for today and Mute live on the face page that each push opens.
