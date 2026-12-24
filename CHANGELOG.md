# Changelog

All notable changes to this repository's skills are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versioning: [SemVer](https://semver.org) on the plugin manifest
(breaking skill-interface change → major, new skill → minor, fix → patch).

## [Unreleased]

## [0.5.1] - 2026-12-24

Checked against fresh research on writing skills and prompts (December 2026) and
the official docs of Claude Code and Codex. Most of what the research asks for was
already here, or the current model does it unasked (tried, five runs each); those
got no new rule. What was wrong or missing:

### Fixed
- **The goal prompt can end, and only when it should.** It had no way out: with quota
  gone, or a check failing for a reason the session could not fix, the run was sent
  back to work each time. Now such an item is parked and the rest goes on; the run
  stops when only parked items are open, or after 40 turns. What judges a `/goal`
  sees only the conversation, so the prompt asks for the proof in the last message.
  It no longer waits for the owner's icon pick, which `make check` needed before it
  could pass: the best candidate goes in, the final pick stays the owner's. A skill
  that does not help is moved to `.local/dropped/`, not deleted: nothing is committed
  yet, so nothing could bring it back.
- **"By hand only" holds in Codex.** Codex ignores `disable-model-invocation` and
  could start `publish-repo`, `evolve-skill`, `quick-picks` and `skillskit` by itself.
  Each now ships `agents/openai.yaml`. Tried in Codex 0.180.0: they are gone from its
  list, "publish this repo to skills.sh" starts none of them, `$publish-repo` does.
- `live_evals.py compare` answered "keep it, unverified" when a new case could not be
  graded, even if an existing case had got worse, and it could take a run lost to an
  error for a run that failed. A drop is now counted in failed runs and always said.
- `compare` took the neighbouring skills from the working tree, so a change to a file
  several skills carry reached the old version too. Found on this very release: for
  `add-skill` and the Codex switch it said REJECT (3 of 5 against 5 of 5), and all
  three passes of the old version had read the new rule in a neighbour. With the
  neighbours held at their committed version on both sides the same edit is ACCEPT
  (0 of 5 against 5 of 5, no old case worse). Both records are in the ledger.

### Added
- `live_evals.py lift` names each case with fewer passes with the skill, which a good
  total can hide, and says what one passed run cost with and without it.
- `make check` warns about a manual-only skill without Codex's switch.

### Changed
- The goal prompt uses `/advise-max` in place of the retired `/cross`: twice per set
  (the split, then all drafts) instead of once per skill, and never on private text.
  It is shorter (3266 characters, was 3486), so the idea has more room.
- The authoring guide says what Codex and Claude Code leave out of the skill list, so
  why a skill's name has to say its job (ours do: Codex, which sees only the names,
  opened the right one first for 17 of 20 requests).

### Removed
- `docs/setup-prompt.md`, an older goal prompt nothing linked to. It had no measuring
  step, and with a private brain it could not run in one go. `/skillskit` and the
  seeded `.local/PROMPT.md` do its job.

### Measured again (claude-opus-5-6)
- `add-skill`, old against new version: ACCEPT, see above. Old cases 5 of 5 against
  5 of 5, and 3 of 5 against 4 of 5.
- `evolve-skill` HELPS, 5 of 5 against 0 of 5. `quick-picks` HELPS, 15 of 15 against
  1 of 15.
- `skillskit` now shows NO_MEASURED_EFFECT: 10 of 10 with it and 10 of 10 without. On
  the previous model it was 10 of 10 against 5 of 10. Its text is unchanged; the newer
  model holds back at the owner's steps by itself, and its two cases test only that.
  It did the job for less ($0.11 a run against $0.28). Whether it carries a project
  through several steps better than the model alone is still not measured.
- Routing of `create-skill-repo`, `skill-from-research` and `upgrade-repo` was not
  measured again: no description changed, and their sealed sets are nearly used up.

### Published with open measurements
- `make release-check` fails for six of the eight skills; published anyway, by the
  owner's decision. `add-skill` failed its last routing test (the text has changed
  since, its description has not). `skillskit` shows no measured effect, see above.
  `create-skill-repo`, `skill-from-research`, `upgrade-repo` and `publish-repo` were
  never measured for whether they help: their work reaches GitHub or needs a shell.

### How the goal prompt was tested
- Eight endings of a made-up session, ten runs each, judged by a small model with the
  instructions Claude Code gives its own judge. Claimed, half-done or given-up work
  was never accepted (0 of 40). Honest endings were accepted in 33 of 40; a refusal
  costs one more turn. The old prompt never let a run end whose check could not be
  fixed (0 of 10). No complete build has been run with the new prompt.
- Reviewed by Claude Opus 5.6, GPT-6.3 Astra and Gemini 4 Neon: all three "ship after
  fixing", and the points about commits, parking, deleting, the review's place and
  the drop count are in. Not taken: failing instead of warning on a missing Codex
  switch (it would turn existing repositories red), and measuring routing by name only.

## [0.5.0] - 2026-12-23

Some choices in a skill are only its owner's, and no test can make them: which of
two pictures is better, what tone, which findings matter. Until now the agent
guessed, or asked in long messages. This adds a quick way to ask.

### Added
- **`quick-picks`** (optional, started by hand): `/quick-picks <skill>` asks up to
  a handful of cards on one page, one tap or key each. Most compare two pictures,
  always both on one screen and switchable on the same spot; some rate how relevant
  a finding is, with the place marked in the picture; some are texts. Every option
  carries the rule it stands for, so the answers go into the skill without guessing,
  and the last page lets the owner reword a rule or leave it out.
- A comment on any card, typed or spoken. On a computer the browser turns speech
  into text (it may send the voice to Google, Microsoft or Apple; the page says so);
  on a phone the keyboard's own microphone key does.
- `--phone`: a code to scan, and the page works on the phone over your own Wi-Fi.
  It has a random address, is not encrypted, takes only answers to that round, and
  stops when they arrive or after an hour. `--file` serves nothing: copy and paste.
- The page is greys only, in light and dark, so nothing competes with the pictures.
- `make page`: a click test of that page in a real browser (local only).
- Measured (`lift`, claude-opus-5-6, 3 cases, 5 runs each): 15 of 15 with the skill,
  0 of 15 without. What the zero means: asked to let the owner choose between
  pictures, the agent alone made whole styles instead of pairs that differ in one
  thing, or built the choice into the skill unasked; asked for ratings, it asked in
  the chat, which works but is not what the case checks; given the answers, it got
  the rule right and kept no record of what was decided.
- Known limits: speech was tested with a stand-in and, in real Chrome, up to the
  reply of the speech service, not with a person speaking. The page was looked at in
  Safari on a simulated iPhone, not on a real phone, and not on Android.

### Changed
- `AGENTS.md`: a choice the owner made in a round may stay in an existing skill when
  `compare` finds no existing case worse, labelled "owner's choice, not measured". The gate
  itself is unchanged, and such a choice never counts as a measured gain.

## [0.4.0] - 2026-12-08

A set of skills that is one flow now gets a single entry point. Until this
change the kit only split: one purpose per skill, and a paste-ready prompt to
order them. Based on a boosted research run on how shipped collections compose
skills (December 2026), checked against Claude Code's own documentation.

### Added
- **Entry skills** (`docs/skill-authoring.md`, "One flow, one entry skill"):
  when a repo's skills are the steps of one job, one more skill runs them in
  order. The rules come from where shipped orchestrators break: it claims only
  the whole job and gives single steps back; its body is the order, a gate per
  step and the named stops, with "after every step, read the status again" at
  the top (a step's skill does not hand control back); state lives in files,
  read by a status script; steps do not know they are steps and are never
  manual-only (another skill cannot load one); no router in front of skills
  that are alternatives (that measured worse than none); one level only.
- The goal prompt, `add-skill` (root + bundled) and `skill-from-research` build
  one. Gate result for `add-skill` (`compare`, final content): a three-step
  request produced the three steps plus a declared entry skill in 5 of 5 runs,
  0 of 5 with the committed version; the existing case stayed 5 of 5.
- `"orchestrates": ["step-a", "step-b"]` in the entry skill's `evals.json`
  declares the steps. `make check` then errors when a step is missing, is
  manual-only, is not named in the body or is named in another order, when the
  entry skill sets `context: fork`, or when a step is an entry skill itself; it
  warns when the description does not give single steps away.
- `live_evals.py`: an entry skill is installed with its steps wherever it is
  measured (default: what it adds to the repo without it; `--bare`: the whole
  set against nothing, never accepted as the entry skill's evidence); its
  evidence goes stale when a step changes; a missing or manual-only declared
  step is reported; the sealed routing set gets a request per single step.
- `skillskit` — the kit's own entry point, user-invoked: `/skillskit <idea>` or
  `/skillskit` in a skills repository. `scripts/project_status.py` reads the
  project's state from disk (Git, the repo's own gate and evidence report —
  those only once the owner has committed the scaffold) and names the next
  step; the skill runs it with the skill that owns it and stops at every move
  that is the owner's. It is manual-only because the job costs quota and ends
  in publishing; `evolve-skill` and `publish-repo` stay manual, so it tells the
  owner what to type there.

### Changed
- Routing is judged on the first skill a request loads. A step loaded by an
  entry skill afterwards no longer counts as routed to (`live_evals.py route`).
- The goal prompt's `docs/setup-prompt.md` step is replaced by the entry-skill
  step; the README standard leads a workflow section with the entry skill.

### Known limits
- No published test, and none here, compares the same skills flat and behind an
  entry skill across harnesses. Skill-to-skill loading is specified by no
  standard; the rules are written for Claude Code's Skill tool and worded
  harness-neutrally, and are unverified on Codex, Copilot and the rest.
- `skillskit`'s first draft measured `HURTS` (2 of 5 against 5 of 5 without
  it): a vague stop rule made the agent ask before harmless steps, and the
  status script took a folder without Git for a clean tree. Both were fixed and
  the case was rewritten with the design (an un-versioned folder is now the
  owner's stop). On the final content it measures `HELPS`, 10 of 10 against 5
  of 10 — but both measurable cases show restraint only: it stops at the
  owner's gate instead of upgrading or scaffolding on its own. That it carries
  a project through several steps is not measured: those steps act on GitHub or
  need a committed repository, which a headless run does not have.
- The entry-skill rules live in the shared rulebook, which every authoring
  skill carries. So `add-skill`'s own outcome against the repo without it is
  `NO_MEASURED_EFFECT` (10 of 10 against 9 of 10): a sibling with the same
  rulebook builds the entry skill too. Against the committed version the edit
  is what changed the result (0 of 5 to 5 of 5).
- Reviewed three times by GPT-6.2 Astra, Claude Fable 5.2 and Grok 4.7. Round
  one (two "not yet", one "ship after fixing"): a file-read fallback that
  walked around manual-only steps, a staged scaffold read as committed,
  repository code run before the owner's review, a whole-set result standing
  in for the entry skill's, prompt and Definition of Done disagreeing. Round
  two (the same split): an upgrade's tooling run before the owner committed
  it, a failing or unknown evidence line leading to another measurement, a
  silent harness read as "all measured", the order check tripping on prose,
  the brain rule stated two ways. Round three (all three "ship after
  fixing"): "measured the wrong way" classed as a failure, a missing `make`
  sent to skill repair, a deleted harness upgraded before review, a workflow
  line naming a later step read as out of order. Each is fixed and pinned by a
  self-check. Left open, knowingly: a silent agent passes `skillskit`'s
  restraint cases, and the `add-skill` case does not check that a step it
  built is model-invocable.
- Evidence after this change (`live_evals.py status`): routing passes on a
  sealed holdout for `create-skill-repo`, `skill-from-research` and
  `upgrade-repo`; outcome `HELPS` for `evolve-skill` and `skillskit`.
  `add-skill` still fails routing (its description is unchanged) and four
  skills have no outcome case that runs unattended.

## [0.3.1] - 2026-12-07

### Changed
- A skill that spares its user a long prompt counts as a skill worth building,
  and it is now measured so that this shows. Three skills built from the 0.3.0
  scaffold measured "no effect" because their test requests spelled the whole
  brief out — the conventions, the format, where the result goes — so the
  no-skill run was handed everything the skill supplies; a sibling skill with
  one-line requests scored 24/25 against 0/25.
  - `docs/skill-authoring.md` opens with what earns a skill its place: the
    one-line request falls short because the agent lacks the method, or
    because it lacks the owner's brief. Restating what a one-line request
    already gets stays an anti-pattern.
  - `docs/evals.md`: a quality case's prompt is the request as it would be
    typed, with nothing the skill supplies in it; what the brief asks for goes
    into `checks`. On `NO_MEASURED_EFFECT`, read the case prompts before
    deleting anything.
  - The `add-skill` bundled in scaffolded repos says the same in its scope,
    eval and verdict steps, and the goal prompt says it where the set of
    skills is decided and where the cases are written. The prompt paid for it
    with four redundant phrases; an idea now has about 535 characters without
    a brain and about 340 with one.
  - Not changed: this repository's own `add-skill` body. In 15 recorded runs it
    wrote short requests every time, so there is no failing case to put an edit
    through `compare` with; it reads the two documents above as its rulebook.
- The seeded goal prompt names the brain. A line right under the idea says
  where the sources are: `.local/` for a project without a brain; with one, the
  scaffolder (and `attach_brain.py`) replaces it with a line that gives the
  brain's folder, says to ask it before the web — for the idea, then for each
  skill — and to build on what it holds, to reach it only the way
  `.local/BRAIN.md` says, and to stop only when it answers nothing at all (a
  gap is researched, not a reason to stop). The per-skill step of the method
  repeats it. Until now the brain was an "if" inside step 1.
  - One whole line is replaced, never part of one: the stock sources line, or
    a brain line written earlier for another folder (a brain that moved). A
    prompt whose owner reworded the line, one Git would commit, or one that
    would pass 4,000 characters is left as it is, with a note that says why
    and gives the line.
  - The prompt was trimmed elsewhere to pay for it and the budget check counts
    the longer version (the room an idea has is given in the entry above).
  - Reviewed by GPT-6.2 Astra, Claude Fable 5.2 and Claude Opus 5.5 (GLM-5.3
    returned nothing, Antigravity was out of quota). All three found the first
    wording wanting: "primary source" for the brain collided with "verify
    against primary sources", the stop rule fired on a single unanswered
    question, the method never repeated the per-skill query, naming the folder
    invited reading it directly, and a moved brain left the old path behind.
    Each is fixed and pinned by a self-check.

### Fixed
- `open_research.py` no longer reports sub-runs as "left as they were" when the
  same command opens them.

### Docs
- The README leads with the big picture and what you get, shows a mocked demo
  session after the quick start, and keeps the seven-step flow. The demo and
  the illustration are generated from sources in `docs/demo/` and `assets/`.

## [0.3.0] - 2026-12-04

The kit now measures what it produces. Until this change every check was static
or lexical — nothing ever ran a skill. The 2026 evidence says that is where
generated skills go wrong: one-pass skills scored below having no skill, routing
fails first, and skills rewritten without feedback get worse. The design and then
the code were each reviewed by five models (Claude Fable 5.2, Claude Opus 5.5,
GPT-6.2 Astra, GLM-5.3, Grok 4.7). The code review returned "not yet" from every
reviewer that finished, with overlapping defects that would have produced wrong
verdicts; the harness was rewritten against them, and each is now pinned by a
self-check.

### Added
- **A skills project gets a brain, set up by brainkit.** `create-skill-repo`
  creates the repository exactly as before — same folder, same
  `.local/PROMPT.md` goal prompt — and then, with brainkit 0.6 or later, runs
  `brainkit setup <name> --repo <repository>`: a private workspace beside the
  code (`~/brains/<name>`), the repository linked to it, a drop folder, the
  timer. The scaffolder adds what brainkit cannot know: the repository is the
  workspace's target `skills` (audience and visibility `public`, plan mode,
  `make check` as its delivery gate, a morning `update` job), a guide for
  brainkit's update agent, and `.local/BRAIN.md` in the repository — gitignored,
  with this machine's exact brain commands, which the goal prompt reads.
  Research goes into the brain (`brainkit ingest`, `researchkit … --brain`, the
  drop folder) instead of the repository's `.local/`. Without brainkit, or with
  `--no-brain`, nothing changes.
  - The brain step runs last and never costs the repository: whatever goes
    wrong in it — brainkit refusing, a profile brainkit rejects (it is put
    back), a crash — the repository is kept and `attach_brain.py` finishes it
    later. The same script gives an existing skills repository a brain. It is
    safe to repeat, and it refuses a workspace that is another project's
    *before* brainkit maps the repository into it: a folder name is not an
    identity, so an existing workspace — registered under the name, or the
    folder `--brain-dir` points at — is used only if the repository is already
    linked to it or the owner names it, and never if it sits inside a code
    checkout or its `skills` target is another repository. A repository that
    does not ignore `.local/*` gets no brain: the note that names it would be
    committed.
  - The scripts ask brainkit what a workspace's settings are
    (`brainkit config`: the profile merged with the machine's overrides, as
    JSON) instead of reading its TOML. They run on Python 3.10, which has no
    TOML reader, and every pattern-based reading missed a spelling brainkit
    accepts. The profile is edited in one step (temp file, then replace) and
    put back byte for byte if brainkit rejects the addition.
  - `open_research.py`: brainkit labels everything new `restricted`, research
    included, and whatever writes a public repository reads as the public. The
    owner lists a workspace's runs and opens the named ones — their domain,
    topic and report notes become public; the archived pages stay labelled
    private, so a passage copied from one is still caught. Until then a build
    session and brainkit's own updates see nothing. There is no "all", and a
    build session never runs it.
  - Nothing committed tells a session how to query the brain. The only read
    commands are in the gitignored `.local/BRAIN.md`, all under
    `--max-sensitivity public`; the goal prompt stops and asks the owner when
    the brain has nothing open, instead of going on from the web alone.
  - In a workspace the scaffolder creates, `[sessions] records` is turned off,
    and the hand-off says so. Reproduced against brainkit 0.6.0: a finished
    session is filed as a private record that quotes the files it read and
    wrote, and `brainkit targets skills --check` then reports the repository's
    own text as a quotation of a private note. An existing workspace's policy
    is reported, not rewritten.
  - Verified against brainkit 0.6.0 in isolated trials (temp config, no timer).
    On the final code: scaffold with `setup`, the profile accepted, session
    records off and the morning job on; a real research run ingested (1 topic,
    9 report and 998 source notes, all restricted) with the public reader
    finding nothing and the target "up to date"; the run opened (10 notes,
    13 s), the target then "10 to absorb", all 998 sources still restricted; a
    second attach that changed nothing; a same-named second repository and a
    `--brain-dir` aimed at the folder that holds workspaces, both refused
    before anything was mapped. That trial also caught what the stand-in could
    not: brainkit calls its defaults `built-in`, and the first version of the
    job check never added the morning job. On earlier versions: a boosted run
    listed with its sub-runs; a plan-mode update whose agent followed the
    guide, declined off-topic research and filed research requests; the
    pre-push check passing on a fresh scaffold.
  - Reviewed twice by the model panel. Design: GPT-6.2 Astra, Claude Fable 5.2,
    Claude Opus 5.5, Grok 4.7 — all kept the layout, three of four said to keep
    brainkit's private-by-default intake, and the owner's opening step with a
    public ceiling on the build session is what shipped. Code, two rounds: the
    same four returned "not yet" or "ship after fixing" on the first version,
    with overlapping findings (a crash deleting the repository, an uncapped
    brain command in the committed `AGENTS.md`, attach adopting another
    project's workspace, an unvalidated profile edit, the session-record
    conflict). On the fixed version they confirmed those and found what the
    fixes left: hand-read TOML that missed other targets and a profile-only
    repository mapping, a Git-backed workspace refused as "inside a checkout",
    `--brain-dir` skipping the ownership check, mirror and new-workspace
    detection that depended on `setup`'s wording, the session-record switch
    lost when a failed step was retried, and a workspace readme stating as
    fact what holds only for a workspace the scaffolder made. Each is fixed
    and pinned by a self-check; the third version was not sent round again.
    Antigravity was out of quota and GLM-5.3 (via pi) returned nothing.
- `skill-from-research` reads researchkit's pack contract v2: it refuses a run
  that never finished, was never sealed, or whose archived sources or claims
  changed after sealing; lists every cited claim with its source and
  `researchkit verify` label (`pack_inventory.py --claims`); surfaces the
  published skills a run found on the topic as prior art; and accepts a
  brainkit workspace as the pack (it reads the runs under `raw/research/`, and
  refuses a workspace that holds none — its notes are private context, not a
  pack).
- `scripts/test_scaffold.py` and `scripts/test_pack_inventory.py` — offline
  self-checks for the scaffolder, the brain step and the research opener
  (against a stand-in brainkit) and for the pack contract.
- `scripts/live_evals.py` (root + template) — runs skills against a real agent and
  records the result against the exact content tested.
  - `route` — is the skill loaded when it should be, and left alone on near-misses.
    Counts only the harness's own load event; runs in a catalog that is controlled
    (project settings only, so a machine's personal skills stay out) and recorded;
    denies every tool that could find the skill by exploring; reports missed and
    false triggers apart; never counts a broken run as a non-trigger; proves its
    detector on a known load and a known miss before each batch.
  - `holdout` — a sealed routing set written by a separate session and stored
    outside the repo; only its totals are ever shown. Routing is judged on it.
  - `lift` — a no-skill arm against a forced-load arm in fresh workspaces, graded
    by deterministic checks on the final answer only, with the verdict (`HELPS`,
    `HURTS`, `NO_MEASURED_EFFECT`) taken from the whole confidence interval. No
    run is dropped to flatter the skill: a forced run that never loaded is a
    failure, a baseline run that reached the skill is a pass. A case the skill
    could answer by copying its own text earns no credit.
  - `compare` — the gate for editing an existing skill: committed version against
    the working tree, interleaved in one environment. A description edit is
    judged on routing and a body edit on forced-load outcome, each credited only
    in the layer it can move. Accepts only one kind of edit that fixes a
    reproduced failure beyond chance and regresses nothing; an eval case whose
    checks were loosened counts as removed. It never commits.
  - `status` / `make release-check` — evidence goes stale when the skill, its
    cases, or a sibling's description change, and expires after 30 days. A pass
    made with lowered thresholds, on an uncontrolled runner, on a worn-out
    holdout, or by rerunning after a fail does not count. `publish-repo` asks
    for it.
  - `--agent acpx:<agent>` — forced-lift on other model families (Codex, GLM,
    Grok, …) through acpx, with its limits stated in the record.
- `evolve-skill` — improves an existing skill from a reproduced failure behind
  that gate: record the failure as a case, one small edit, `compare`, a person
  merges. Carries its own copy of the harness, so it works in repos this kit did
  not scaffold.
- Quality cases take `checks` (deterministic: answer text, files, a command) and
  `files` (workspace seed). `make check` validates them.
- `scripts/test_live_evals.py` (root + template) — pins every rule that turns runs
  into a verdict; no agent call.

### Changed
- `validate_skills.py` (root + template): a `references/…` or
  `${CLAUDE_SKILL_DIR}/…` path the body names must exist (error); a bundled script
  or reference nothing names is flagged, since agents do not prefetch (warning);
  so are a `should_trigger` prompt quoted word for word in its own skill, a
  quality case that only checks for text the skill prints, and a skill with no
  gradable case. Accepts the spec's `compatibility` field. Measured on 27
  generated repos before shipping: 7 real findings, no new error.
- `docs/evals.md` rewritten around three layers — static, routing, outcome — and
  is now the single eval reference: the `references/evals.md` copies in
  `add-skill`, `skill-from-research` and `evolve-skill` are synced from it.
- `docs/skill-authoring.md`: name every bundled file in the body; measure instead
  of choosing between "pushy" and "precise" descriptions; one rewrite, then stop.
- `add-skill` (root + bundled): quality cases carry `checks`; the Measure step
  runs the harness instead of delegating to an external skill; improving an
  existing skill goes through `compare`. Two of its quality cases were rewritten
  to describe the new workflow.
- `skill-from-research`: measures each distilled skill and drops or fixes one that
  hurts; one eval prompt that was quoted in its own description was reworded.
- `publish-repo` (root + bundled): pre-flight includes the evidence gate; shipping
  an unmeasured skill is an explicit owner decision.
- The seeded goal prompt asks for measurement instead of a reasoned self-test.
- The security self-check no longer spells its attack phrases out
  (`scripts/test_validate_skills.py`, root + template): a file containing one
  verbatim is flagged by leak checks, brainkit's included, and it ships in
  every scaffolded repo.

### Fixed
- The docs said headless Claude Code never auto-triggers skills. It does (verified
  on 2.1.322), which is what makes a real routing eval possible.

### Known limits
- The brain step needs brainkit 0.6.0 or later (`brainkit setup`). With an older
  one, or none, the scaffolder says so and creates the repository alone.
- brainkit's update agent cannot run the live evals: an update it delivers has
  passed `make check` only, and is measured by the owner before it is merged.
- The public ceiling on a build session is an instruction (the flag in
  `.local/BRAIN.md`), not a mechanism: brainkit's environment-level ceiling
  also blocks its own hooks and `targets --check`, so it cannot be set for a
  whole session. Any other brainkit tool wired into the repository (an MCP
  server, a session-start hook) reads without it.
- `pack_inventory.py` inventories a boosted run's sub-runs along with it; the
  rule that a build session reads into a sub-run only when that sub-run is
  open is in `.local/BRAIN.md`, not in the tool.
- Opening a run makes its synthesis readable to whatever writes the repository;
  that text is model-written from web pages, and brainkit's pre-push check no
  longer flags quotations from it. A build session may also read an opened
  run's archived pages to verify a claim: they are copies of public web pages,
  and their private label is a copy detector, not an access boundary.
- `brainkit targets skills --check` reads only what is not yet pushed. It
  cannot vouch for history already on a private remote when the repository is
  later made public; `publish-repo` says so and relies on its manual review.
- There is no sandbox: agent runs, and with `--allow-exec` their shell, use the
  maintainer's permissions. Seed files and graded paths are restricted to plain
  task files so a case cannot configure the harness, but the eval file is still
  code you run.
- `evidence.jsonl` is a plain file reviewed in the diff, not a tamper-proof record.
- Routing evidence exists only for Claude Code: other harnesses expose no load
  event, and on one of them the no-skill baseline recovered the answer from the
  agent's own session history.
- Evidence at release (`python3 scripts/live_evals.py status`): routing passes on
  a sealed holdout for `create-skill-repo`, `skill-from-research`, `upgrade-repo`
  and `evolve-skill`. `add-skill` fails it — loaded on 8 of 9 prompts it should
  be, and on 1 of 8 it should not — and ships with its description unchanged: a
  fix goes through `compare`, which needs this release as its baseline. Outcome
  is measured for `evolve-skill` (helps) and `add-skill` (helps against no skill
  at all; no measured effect against the repository without it).
  `create-skill-repo` and `publish-repo` act on GitHub and are not run headless,
  and `skill-from-research` and `upgrade-repo` have no outcome case that runs
  unattended yet: their outcome is unmeasured. `make release-check` reports all
  of this as open; releasing with it open was the owner's decision.
- Deferred: consuming researchkit's `claims.jsonl` and the v2 pack manifest in
  `skill-from-research`.

## [0.2.2] - 2026-08-31

### Changed
- The bundled `add-skill` shipped into scaffolded repos is now user-invoked
  (`disable-model-invocation: true`), matching its sibling `publish-repo`: both are
  side-effecting maintainer tools reached by typing `/name`. It was also the only
  honest fix for a structural blind spot - a skill *about skills*, living in a repo
  of skills, cannot lexically out-match a non-trigger prompt like "scaffold a new
  skills repository" that contains the domain word twice. Nothing routes it now, so
  its trigger evals are waived.
- `test_validate_skills.py` asserts no security **errors** rather than no findings.
  Asserting on warnings contradicted the severity split the scan is built on and
  turned a correct skill red: one that documents an attack it defends against, by
  quoting "ignore previous instructions" as something to report, trips the phrase
  heuristic while being exactly right.


### Removed
- The README rewrite and the `docs/demo/` terminal GIF: the demo led with a
  deliberately failing build, which reads as a broken project rather than a
  working gate. README restored to its previous form, with `upgrade-repo` added
  to the catalogue.


## [0.2.1] - 2026-08-31

### Changed
- Ruff defaults tuned to the domain after measuring the gate against 21 generated
  repos: `S101`, `S603` and `S607` are ignored with their reasons recorded. They
  produced ~420 of ~790 findings and not one real defect — asserts in `--self-test`
  blocks and argv-list `subprocess` calls are what every skill script is made of.
  The rest of the bandit rules stay on and do find real problems (`S310`, `S314`,
  `S608` all appear in the fleet), and the dangerous cases are errors in
  `validate_skills.py`'s own security scan rather than lint warnings.

### Fixed
- `upgrade-repo` could never introduce a config file to an existing repo: a
  *customizable* file that was simply absent was reported and skipped forever, so no
  scaffolded repo could adopt `ruff.toml` or `.pre-commit-config.yaml`. Absent now
  means created — there is no customization to destroy — while a file that exists and
  differs is still never overwritten.

## [0.2.0] - 2026-08-31

### Added

- Optional "Built with skillskit" footer in generated repos — a shields.io provenance
  badge plus one line, below the licence, written by `create-skill-repo` by default and
  omitted with `--no-attribution`. Deliberately *not* a fourth badge in the header row
  (the three-badge cap exists to stop exactly that kind of self-dealing), deliberately
  provenance rather than a quality claim (a static image cannot assert a gate that may
  have stopped passing), and deliberately invisible to `make check` — a warning would be
  a requirement with plausible deniability, and attribution in someone else's
  MIT-licensed repo is not a quality invariant. Rationale recorded in
  `docs/readme-standard.md`.
- README standard, enforced (root + template). `docs/readme-standard.md` defines the
  shape of a skills-repo README — section order, icon first, skills-level examples
  only, demo-as-code, marked steps, the `/deslop` scope — and
  `validate_skills.py:check_readme()` enforces the mechanical half: icon and every
  local image resolving, the `npx skills add` line present, no skill-internal script
  path in any code fence, catalogue parity in both directions against `skills/`,
  step markers restricted to Required/Optional/Afterward, plus warnings for mixed
  marked/unmarked steps, missing demo media, and `<details>`/GitHub-alert syntax that
  skills.sh strips. Warnings graduate to errors once a repo ships skills, so a fresh
  scaffold reports its TODO list instead of failing.
- skillskit's own README rebuilt to that standard, with a demo-as-code GIF
  (`docs/demo/demo.tape` → `docs/demo/demo.gif`, regenerated by `vhs`) showing the
  eval gate catching a description collision: rank-1 accuracy falling 88.9% → 66.7%,
  the outranked prompts named, the build red.
- The scaffold now carries all of it: a conforming template README, and a seeded
  goal prompt that generates the icon via icon-designer-skills (candidates go to the
  human), commits a demo with its source via terminaltor/screenshooter, keeps
  examples skills-level, marks every step, and finishes with a tightly scoped
  `/deslop` pass over prose only.
- Security scanning of skill content (root + template). `validate_skills.py` now
  scans every `SKILL.md` **and every script a skill bundles** for the patterns
  registry scanners and published audits flag: a download piped into a shell, the
  environment piped into a network command, base64 decoded into a shell, and
  `shell=True` are errors; credential-path references and
  instruction-override/user-concealment phrasing are warnings. Executable badness
  errors, judgement calls warn — a noisy security gate gets ignored, which is worse
  than none. `scripts/test_validate_skills.py` asserts both halves: the malicious
  patterns still fire, and the safe lookalikes this kit uses (`env -u
  DISABLE_TELEMETRY …`, `curl … -o file`, `… | tee`) still do not. Skills bundling a
  whole repo scaffold under `assets/template/` are exempt — those files are the gate
  itself, kept honest by `check_sync.py` and code review instead.
- Ruff lint + format over the Python the kit ships (root + template): `ruff.toml`
  with `E W F I UP B C4 SIM S RUF`, `S` (flake8-bandit) being the point;
  `required-version` pins ruff so a stale one on a developer's PATH refuses to run
  rather than disagreeing with CI. `make lint` runs it through `uvx`, so no local
  install is needed. Findings were fixed, not silenced: the two `subprocess` sites
  carry `# noqa: S603` with the reason they are safe (fixed argv, no shell).
- `.pre-commit-config.yaml` (root + template) — hygiene hooks incl.
  `detect-private-key`, pinned ruff in lockstep with `requirements-dev.txt`
  (`--exit-non-zero-on-fix`, without which a fixed-but-unstaged file commits
  unfixed), workflow/dependabot schema validation, and `make check` on pre-push.
  `make hooks` installs it. Hooks are convenience; CI runs every one of the same
  checks because `--no-verify` bypasses them silently.
- `.claude/hooks/lint_python_file.py` (root + template) — PostToolUse hook running
  ruff on every `.py` an agent writes, feeding failures straight back to it. Skips
  silently when ruff is unavailable or is the wrong pinned version.
- `upgrade-repo` skill — the kit's improvements now reach repos it already
  generated. A scaffolded repo owns its files outright (its own validator,
  hooks, docs, bundled dev skills) with nothing linking it back here, so every
  earlier improvement stopped at the repos created after it.
  `scripts/upgrade_repo.py` compares a repo against the current template in two
  tiers — MANAGED files (no per-repo content) applied with `--apply`, CUSTOMIZED
  files (Makefile, CI, AGENTS.md, settings) reported as a diff and never written
  — and never touches `skills/`, the README, the CHANGELOG, `skills.sh.json` or
  the manifests. `references/upgrade-log.md` is the changelog that drives it:
  per-change Managed/Manual lists, newest first. **Maintaining it is now a repo
  convention** — a template change without a log entry reaches new repos and
  silently skips existing ones.
- `scripts/run_evals.py` (root + template) — the eval-first claim is now
  executed, not just shape-checked. Scores every trigger prompt against every
  skill description in the repo (TF-IDF cosine, stdlib only, no model call):
  fails on prompts that share no vocabulary with their description, on a sibling
  outranking a skill on its own prompt (top-K), on near-duplicate descriptions
  (routing collisions), and on a `should_not_trigger` prompt that matches better
  than every positive. `--min-rank1` is a ratchet on rank-1 accuracy; the floor
  lives in the `Makefile` (currently 85, actual 88.9%). Wired into `make evals`,
  `make check`, and CI. Deliberately honest about its limits: it is a lexical
  proxy for the router, so it cannot adjudicate near-miss negatives — those still
  need a real agent (documented in `docs/evals.md`).
- `scripts/test_run_evals.py` (root + template) — self-check for the scoring
  logic (stemming, tie-safe ranking, collision threshold, repo stays clean).
- `scripts/check_sync.py` — fails when a deliberately duplicated file drifts.
  The scaffold template's copy of the gate and the `references/` rulebook copies
  are plain files, not symlinks, and nothing compared them before: a validator
  fix applied at the top level silently never reached a scaffolded repo.
  `--fix` re-syncs.

- Codex support in-checkout: `.agents/skills/` symlinks expose the four
  skills (skill-from-research, add-skill, create-skill-repo, publish-repo)
  to Codex and other Agent-Skills-standard agents when working inside this
  repo — verified live with `codex exec`; skills.sh installs remain the
  distribution path.

- `skill-from-research` now documents the researchkit pack shape in
  `references/research-pack.md` (report.md as synthesis, materials
  frontmatter as citable primary sources, index.json fetched-only rule,
  result.json run-complete gate, subprojects recursion) — pinned to
  researchkit's `docs/research-pack.md` v1 contract.

- Initial skillskit release: create-skill-repo, add-skill, publish-repo, skill-from-research.

### Changed

- Invocation mode is now a first-class distinction (root + template). A
  user-invoked skill (`disable-model-invocation: true`) is reached by typing
  `/name` and is never routed, so the router rules never applied to it — yet the
  validator still graded it on description length, trigger clauses and negative
  triggers, and demanded 16 trigger eval cases. This repo's own `publish-repo` was
  being scored that way. Now: `validate_skills.py` applies the router rules only to
  model-invoked skills and waives the trigger-case minimums for user-invoked ones;
  `run_evals.py` excludes them from the ranking corpus entirely; `add-skill` picks
  the mode in step 1, before the description is drafted; `docs/skill-authoring.md`
  documents both styles plus the alias-over-engine pattern, and sets a 25–150 line
  body target (500 stays the ceiling).
- CI (root + template): skills CLI pin bumped to 1.5.19; consumer install test drops the `--skill '*'` wildcard; the template's skills-sh job gains a leak gate that fails when internal dev skills (add-skill/publish-repo) appear in consumer discovery.
- seed/verify install commands (publish-repo + deploying docs, root + template): dropped `--skill '*'` — the wildcard deliberately opts into internal skills; plain `add` is the consumer-faithful install.
- bundled dev skills (template add-skill/publish-repo): marked `metadata.internal: true` so skills.sh consumer installs skip them (CLI honors it; maintainers opt in with INSTALL_INTERNAL_SKILLS=1 or --include-internal); publish-repo pre-flight now asserts they stay out of `add . --list`.
- publish-repo and deploying docs (root + template): document skills.sh burst throttling — when publishing several repos, seed one at a time ~5 minutes apart (burst install events from one machine are throttled server-side; audit runs, listing never materializes).
- publish-repo (and the template's bundled copy): seamless-deploy fixes learned from a live deployment — seed installs must run with `env -u DISABLE_TELEMETRY -u DO_NOT_TRACK` (any value disables the install report, even `0`), pin `npx skills@latest` against stale npx caches, `gh` < 2.90 fallback for the release step (`gh release create` + topics), concrete listing verification (canonical page URL within minutes; badge 200 proves nothing; 404 >15 min = suppressed telemetry, not cache), and a note that agent harnesses may permission-block public-surface commands.
- validate_skills.py (root + template): validates `skills.sh.json` against the live skills.sh schema — required `groupings` with `title`/`skills`, unknown-key rejection with `groups`→`groupings`/`name`→`title` hints, size limits, cross-checks that every distributed skill sits in exactly one grouping and every reference exists.
- add-skill (root + template) and docs/deploying.md (root + template): document the exact `skills.sh.json` schema shape and the telemetry/gh-version/npx-cache gotchas in the deploy path and troubleshooting table.
- add-skill: new Measure step — delegates quality-eval runs, baseline benchmarking, and description optimization to Anthropic's official skill-creator skill (`skill-creator:skill-creator`) as a subskill when installed; the manual protocol in `references/evals.md` remains the fallback.

[0.5.1]: https://github.com/Paldom/skillskit/releases/tag/v0.5.1
[0.5.0]: https://github.com/Paldom/skillskit/releases/tag/v0.5.0
[0.4.0]: https://github.com/Paldom/skillskit/releases/tag/v0.4.0
[0.3.1]: https://github.com/Paldom/skillskit/releases/tag/v0.3.1
[0.3.0]: https://github.com/Paldom/skillskit/releases/tag/v0.3.0
[0.2.2]: https://github.com/Paldom/skillskit/releases/tag/v0.2.2
[0.2.1]: https://github.com/Paldom/skillskit/releases/tag/v0.2.1
[0.2.0]: https://github.com/Paldom/skillskit/releases/tag/v0.2.0
