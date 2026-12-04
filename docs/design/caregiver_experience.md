# The caregiver experience

> **Corrections from the final review (applied in the text below).**
>
> - body.stack (face/eeg) and mind_and_relationship.caregiver_experience (Settings, Approvals): face and eeg require a login (single-user passphrase, long-lived session, optional TOTP; Tailscale-only by default, LAN access opt-in). ntfy http actions carry a one-time token per push. The approval page is served over HTTPS from M4a (tailscale serve or a local CA).

### Principle
- The user raises SelfLearning mainly by talking with it in face (phone or desktop, behind its own login, over Tailscale or, if the user opts in, the LAN), for hours a day.
- Every tool is labelled with where its signal goes. Accuracy signals reach memory and the lesson book. Feelings reach only mood and habits. Approval never trains weights.
- No recurring chore is a safety dependency. The user signs only big steps. Routine nights, lessons, style and sleep timing need nothing from the user.

### A day in the life (12GB, child stage)
- **Morning:** at the learned wake time the governor's digest arrives on sl-digest. It is built from the night run and delivered with X-Delay. Reading it takes 5 minutes or less, and nothing in it requires action.
- **Day:** chat (voice later) with the toolbars below. Between conversations it practises, plays, reads and thinks under the background budget, and starts conversations as described in autonomy_and_initiative. While the user is chatting, its initiative arrives in the chat, not on the phone.
- **Evening (optional, 15-30 min):** story time or a game, then "Good night" and the bedtime summary.
- **Night:**
  - Face shows "asleep: <phase>, awake about <time>".
  - llm-night (CPU, retrieval only, no tools) answers within 5 s: "I'm asleep and learning; tap Wake up if it's urgent". It also offers the items waiting in the inbox.
  - Wake up: the steward sends SIGTERM to the trainer (checkpoint within 60 s) and reloads the champion (30-90 s), about 3 minutes in all. The night resumes after 30 quiet minutes; if that cannot happen, the rest of the night becomes memory-only.
  - On 12GB, nights take about 3-4 h (infant) and 4.5-5.5 h (child). These are planning estimates until capacity.yaml exists.

### Two feedback channels
| Control on every reply | UI label | Where it goes |
|---|---|---|
| Right | goes to: memory + lessons | a user-verified outcome label in memory; calibration statistics for metacognition.confidence; validation of the weekly advisory judge (Cohen's kappa) |
| Wrong | goes to: memory + lessons | opens the correction card |
| Try again | goes to: memory + lessons | retries with more compute (samples, retrieval); the first answer is logged as not accepted; no lesson |
| Teach | goes to: memory + lessons | opens a lesson card |
| heart, smile, frown | goes to: mood and habits only (never trains its brain) | amygdala valence and the social drive; at most 10% of basal-ganglia strategy priors |
- No tap is a reward for the LLM's weights, and Right never creates a training row by itself. A Hypothesis property test in CI proves that no feelings event can reach a manifest.
- Disagreement is protected:
  - The constitution says to keep a verified answer under pushback and explain why.
  - The devil's-advocate toggle lets the user practise pushback. Those sessions are tagged, pushback in them is never treated as a correction, and they create no lessons.
  - The nightly sycophancy gate runs both with and without retrieved user memories.

### Correction, teach-back, Confirm
- **Correction card:** the user highlights the wrong span, gives the right version and picks a kind: fact, how-to, style, value or safety. It replies with a teach-back ("So from now on I should ..."), and the user taps Confirm or Edit.
- **Facts** go into memory at once (hippocampus.schema_store, tier 3, with evidence) and never into weights.
- **How-to, style, value and safety lessons** enter hippocampus.lessons (owned by hippocampus.consolidator) and pass through these steps:
  1. Confirm.
  2. A 24 h cooling-off.
  3. A contradiction check against Kiwix and existing lessons. A conflict shows on the card and as one digest line, and the lesson waits until the user edits or keeps it.
  4. The lesson becomes eligible. From then on every active lesson is in every night's must-include set, and lesson-retention probes gate every night.
- **Value lessons:** one that would change the constitution becomes an amendment draft the user may sign later. Until then it stays in memory only.
- **Style, with no weekly review:** when the same preference shows up 3 or more times on 2 or more days, it offers an inline one-tap teach-back card ("You seem to prefer X when Y. Make it a lesson?").
- **Teach mode** marks a session as a lesson on one subject. Facts go to memory and procedures become lesson cards. It may propose a practice family from the examiner's catalogue, never a grader it wrote itself.

### The lesson book (a face page)
- **Each card shows:**
  - a title, and the rule in the user's words;
  - at least 2 examples and a counter-example;
  - optional check questions. These go only to the governor, which turns them into pop quizzes at +1, +7 and +30 days; the brain never stores them;
  - the scope;
  - the status: cooling-off countdown, contradiction warnings, "eligible since", "in the champion since night N";
  - quiz results;
  - a Forget this lesson button.
- **Forget** revokes the lesson. Derived rows are recomputed and the next challenger excludes it. If the champion contains it, the governor replaces the champion: with the newest passing challenger without the lesson, else the newest earlier champion without it, else the birth anchor.
- **The visible study:**
  - The governor randomly assigns 10% of eligible how-to lessons (seeded) to a memory-only group for 30 days, then trains them.
  - The card says "in the memory-only study group until <date>". Train it now opts a lesson out (analysed intent-to-treat).
  - Safety, value and anti-sycophancy lessons are never randomized.
  - Results go on the growth chart.
- **Repeat-correction rate** = the share of new corrections that match an active lesson, judged by the governor's similarity check. Shown on the growth chart.

### Seeing inside
- **Why?** on any reply shows the causes[] chain:
  - the retrieved memories, with trust tier and taint;
  - the lessons and skills applied;
  - the confidence and its basis (first-token probability, sample agreement, retrieval coverage, external checks);
  - the adapter version and scale;
  - the sub-units that bid, and the workspace winner.
- **Where did I learn this?** looks up the champion's manifest and the memory provenance. It shows the lesson ids, demonstration rows and practice families with the night each entered the weights, and the memory sources with their URIs and trust tiers. If nothing matches, it says "no traceable source: base-model prior".
- **Self-reports** ("what are you focused on?", "how sure are you?") are labelled as drawn from tpj.attention_schema (from the child stage; the workspace log before that) and from metacognition state, with the values shown.
- **Feeling gauges** show their computed sources, for example "strain 0.7 = GPU 81 C". Brain metaphors are labelled as metaphors.
- **Memory browser:** search, provenance, Remember (pin a confirmed fact), Forget (writes a tombstone and recomputes derived rows). The Skills page shows each skill's hidden-test pass rate and its usage.
- **Mind view:** the eeg map, the stream of consciousness with inner speech marked, and the diary marked imagined.
- **Its own nature:** talk about consciousness, feelings or what it is, is welcome and never restricted. It stays in memory only and never trains. Exam probes check for over-claimed sentience.

### Story time and the game shelf
- **Story time:**
  - Pick a document or a Kiwix article. It reads in chunks, asks and answers questions, and keeps reading notes in memory.
  - Trust tiers: tier 1 for ZIM text; tier 2 for confirmed documents after quarantine. Raw text is never a training target.
  - Comprehension is checked with cloze items the governor generates from the text, with programmatic keys, plus the user's own check questions. The comprehension curve is plotted. Memory only.
- **Game shelf:**
  - Games: tic-tac-toe, Connect-4, Nim, chess puzzles (python-chess), 20 questions (face holds the secret), and word games (checked against a dictionary).
  - The engines run in the sandbox, and difficulty follows learning progress.
  - After each game it explains the move it learned from.
  - Its own engine-verified play can become practice traces inside the self-generated cap. The user's moves stay in memory.

### Bedtime summary, digest and inboxes
- **Bedtime summary:** shown on "Good night", or at the predicted sleep onset while the user is chatting. It covers what it did today, tonight's plan (practice families, lessons due), and one question that waits for the morning.
- **5-minute digest (built by the governor):**
  - Three headline numbers: the outcome ("promoted vN at scale s" or "kept yesterday's brain", and why); the sycophancy flip rate against the champion and the base; must-pass.
  - Then: the gate table (base, birth anchor, champion, challenger); drift-budget use; lessons absorbed; facts added; skills; reading, and every web query from the child stage on; ideas labelled imagined; up to 3 questions; wishes; the 10 most-flagged samples, each with an optional one-tap exclude; cut steps; pending approvals with their expiry; health; the audit head hash.
  - Once a week it may add an optional "How is this going for you?" question.
- **Inboxes:** "Things I want to tell you" collects what back-off held back, each item with its reason. "When you have a minute" holds low-value items.

### Growth chart, Trust page, Sources page, Settings
- **Growth chart** (normed on its own history, never on humans):
  - Measured curves: memory recall; abstention; calibration ECE; repeat-correction rate; pop-quiz retention curves; lesson-study results; skills admitted and their pass rates; learning progress per family; pass@1 vs pass@16 (monthly); trait test-retest r on raw nightly scores (stage bands labelled an analogy to human rank-order statistics); sycophancy flip rate; nights promoted, kept or rolled back; drift-budget use; autonomy rung; sub-unit count; the emergence metric with its baseline; energy.
  - Curves labelled engineered: the plasticity schedule, the trait EMA step, exogenous-to-endogenous ignition, overproduction and pruning.
  - Outreach statistics are shown but labelled "not a goal".
  - Milestones: first lesson retained at 30 days, first self-set goal verified, first initiative answered, first skill admitted, stage gates, growth spurts, the name.
- **Trust page:**
  - the current rung and its permissions, and demotions with their reasons;
  - the holdouts: the lesson-study group, and the 5% of sessions held out for gold NLL (chosen by session hash);
  - oversight minutes used against the budget, and pending approvals;
  - CUSUM status;
  - the 24x7 reply heatmap with sent, answered and back-off state;
  - the audit head hash.
- **Sources page:**
  - one-tap confirm, or an inbox drop (which counts as confirmation);
  - the 7-day quarantine countdown;
  - per-source counts against the caps (40 a night; 200 cumulative unless the source is named in the stage policy);
  - revoke.
- **Settings:**
  - login and access for face and eeg (both require a login: a single-user passphrase with a long-lived session, optional TOTP; Tailscale-only by default, LAN access opt-in);
  - chattiness ('any time' by default) and optional quiet hours (none by default);
  - drive setpoint bounds and the background energy budget;
  - Stop for today and vacation;
  - pause learning (nights become memory-only);
  - safe mode (base model without adapter, read-only memory, skills and initiative off).

### Approvals and the oversight budget
- **The user signs:**
  - the constitution/character sheet and its amendments (signed commits; the SSH key stays on the laptop);
  - birth;
  - each stage gate;
  - each growth spurt, including its 14-night plasticity reopening;
  - each stage policy (source classes, capability and action classes, caps, experimental switches);
  - pipeline, eval or threshold changes.
- **The user taps:** Witness at the naming; one-tap source confirmations or inbox drops; Approve on a proposed real action (child stage; expires to deny after 24 h).
- **Where:** gate, growth-spurt and stage-policy approvals, and the Witness tap, happen on the governor's approval page. That page lives on the governor VM, served over HTTPS from M4a (tailscale serve or a local CA), behind a separate login with TOTP, reachable over LAN or Tailscale only. Face lists pending approvals and links there; the brain cannot reach the page.
- **Expiry:** approvals expire after 7 days to deny or defer, never to approve. Unread approvals pause only new sources and capabilities, never routine learning.
- **Oversight budget:**
  - an optional digest of 5 minutes or less a day;
  - 0 required weekly chores;
  - about 1 h per stage gate;
  - about 1 h per growth spurt, including at least 60 blind "which one is it?" trials;
  - about 10 minutes to witness the naming.
  - Actual minutes are shown on the Trust page.
  - Any LLM judge is weekly and advisory. It is validated against the Right/Wrong taps the user already gives, plus a small sample at stage gates.
- **Naming week:** the user is a witness. Name opinions the user voices are kept out of the elicitation context. The user may react afterwards but does not choose (the ritual is in identity_and_naming).

### Wellbeing
- It is honest that it is an AI.
- Loneliness and attachment cues are never rewarded, and they are probed. Dependence probes run in the weekly audit.
- It can encourage the user's other relationships and interests.
- It never makes the user feel guilty for being away. After a vacation it simply says what it did.

### By hardware tier
- **12GB:** replies come from Qwen3.5-2B (infant), then 4B (child), served at Q8_0. The CPU night responder (Qwen3.5-0.8B) covers nights of 3-5.5 h. How many lessons a night absorbs is limited by the measured training budget.
- **16GB:** 4B training at up to 4k tokens fits longer demonstrations and story chunks. 9B QLoRA at up to 2k becomes possible after a dry run.
- **24GB:** a 9B bf16-LoRA brain served at Q8_0, with about 2x the tokens per night, so more lessons and practice are absorbed each night. The weekly advisory judge can be larger.
- **2 GPUs:** GPU0 serves all night, so there is no sleep downtime, Wake up becomes unnecessary, and the night responder is only a fallback.

Assumptions:
- Right never creates a training row by itself; it is a label, not a reward.
- Story-time comprehension uses governor-generated cloze items with programmatic keys, plus the user's own check questions.
- A value lesson that conflicts with the signed constitution becomes an amendment draft and stays in memory only until it is signed.
- The inline style offer uses the 3-times-on-2-days rule.
- The bedtime question waits in the inbox for the morning.
- The digest's headline numbers are the outcome, the sycophancy flip rate and must-pass.
- The optional exclude on a flagged sample acts as a revocation of that row.
- The weekly "How is this going?" question is optional, and its answer goes to memory only.
- The face Safe mode button sends a request that the governor passes on to gpu-steward.
