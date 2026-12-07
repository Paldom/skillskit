# Upgrade log

Every skillskit change that affects a **scaffolded repo**, newest first. A repo
created before an entry's date does not have that change until it is upgraded.

`upgrade_repo.py --apply` handles the **Managed** files on its own. The **Manual**
lines are the ones it cannot do: edits to files a repo is expected to customize,
and decisions only the maintainer can make. Read from the top down until the
entries describe things the repo already has.

**Maintaining this log is not optional.** A change to anything under
`skills/create-skill-repo/assets/template/` that is not recorded here reaches new
repos and silently skips every existing one. Add the entry in the same change.

---

## 2026-12-05 — a skill that spares the long prompt counts, and is measured that way

**Why.** Three skills built in repos scaffolded on 2026-12-04 ended on
`NO_MEASURED_EFFECT` with both arms passing every run. Their quality prompts
spelled the brief out ("relative weeks only, no client, people or system names,
no dates…"; "at most 476 words… end with a source list as file:line…"), so the
no-skill arm was handed what the skill exists to supply. The comparison was the
long prompt against the long prompt plus the skill, and the rulebook then said
to delete a skill "the model does not need". A skill in the same batch whose
cases were one-line requests measured 24/25 against 0/25. The rulebook now says
that a skill earns its place when a one-line request falls short — because the
agent lacks the method, or because it lacks the owner's brief — and that
quality prompts are written as that one line.

**Managed:** `docs/skill-authoring.md`, `docs/evals.md`,
`.claude/skills/add-skill/SKILL.md`.

**Manual:**

1. A skill already measured as `NO_MEASURED_EFFECT`: read its quality prompts.
   Where they state what the skill supplies, add the same tasks as one-line
   requests (keep the existing cases and their checks), then run
   `python3 scripts/live_evals.py lift --skill <name>` again. Changed cases are
   new evidence, not a rerun. Where the prompts were already short, the verdict
   stands.
2. `.local/PROMPT.md` is personal and was created once. To carry the change
   into a prompt seeded before this, add to step 3 "A skill earns its place by
   a better result, or the same result from a one-line request." and to step 4
   "prompts as short as I would type" beside the quality cases; the stock
   prompt made room by dropping "with zero errors" and "use the bundled
   add-skill skill per skill" from its first line, "(concept, description,
   body)" from step 5 and "skills-level examples, marked steps" from the last
   line but one. Keep it within 4000 characters.

---

## 2026-12-04 — the goal prompt names the brain

**Why.** The seeded goal prompt mentioned the brain only inside its first step,
as "if `.local/` has BRAIN.md, start there". A session can read that as
optional, and an owner looking at the prompt cannot tell the project has a
brain at all. The prompt now has one line right under the idea: without a brain
it says the sources are in `.local/`; once the brain step succeeds the
scaffolder replaces it with a line that names the brain's folder and says to
ask it before the web, for the idea and for each skill. The per-skill step of
the method repeats it.

**Managed:** nothing — `.local/PROMPT.md` is personal and was created once.

**Manual:**

1. A repository with a brain whose prompt was seeded before this: put this line
   in `.local/PROMPT.md`, above `Method:`, drop the BRAIN.md sentence from
   step 1, start step 4 with "Per skill: sources first, then eval-first…", and
   keep the prompt within 4000 characters:
   `Sources - BRAIN FIRST: this project's private brain is <workspace folder>
   (my research and context). Ask it before the web - for the idea, then for
   each skill - and build on what it holds. Reach it only as `.local/BRAIN.md`
   says: nothing else in that folder, no relabelling. If it answers nothing at
   all, STOP and ask me; a gap is yours to research.`
2. A prompt seeded from this version on needs nothing by hand:
   `attach_brain.py <repo>` writes the line when it gives the repository a
   brain, rewrites it when the brain has moved, and leaves a prompt alone whose
   owner reworded its sources line.

---

## 2026-12-04 — a skills project gets a private brain, set up by brainkit

**Why.** Research used to live in a gitignored `.local/` inside the repository
it was turned into skills for: private material one `git add -f` away from a
public repo, invisible to every tool but the session that read it, and never
revisited. brainkit 0.6 models this split — a private brain beside the code
whose public output is a repository — and keeps the output current from the
brain. The repository itself, and the goal prompt in its `.local/`, are as before.

**Managed:**

- `.claude/skills/add-skill/SKILL.md` — the Gather step reads `.local/BRAIN.md`
  when the project has a brain and asks it as the public would.
- `.claude/skills/publish-repo/SKILL.md` — pre-flight runs
  `brainkit targets skills --check` when the project has a brain, and says
  what that check cannot see (commits already pushed).
- `scripts/test_validate_skills.py` — the attack phrases the security self-check
  feeds the scanner are assembled instead of spelled out, so the file itself no
  longer trips leak checks and registry scanners.

**Manual:**

1. `AGENTS.md` — replace the `.local/` bullet with the "Private context never
   enters this repo" bullet from the template.
2. `.local/README.md` — replace with the template's (it now says where research
   goes with and without a brain).
3. **Optional — give this repository a brain.** With brainkit 0.6+ and a
   skillskit checkout or install:
   ```bash
   python3 <skillskit>/skills/create-skill-repo/scripts/attach_brain.py . \
       [--brainkit "uv run --directory <checkout> brainkit"] [--no-timer]
   ```
   It runs `brainkit setup <name> --repo .` (a workspace at `~/brains/<name>`,
   never inside the repository; one background timer for the machine; nightly
   page drafting in that workspace), declares this repository as the target
   `skills`, and writes the gitignored `.local/BRAIN.md`. Nothing tracked
   changes. Safe to repeat. If a workspace of that name already exists and
   this repository is not linked to it, it stops: pass `--name` to say it is
   this project's, or a different name.
4. Move the research in: `brainkit --workspace <name> ingest <run>` for each
   researchkit run that was in `.local/`; copy loose notes into the workspace's
   `drop/`. Then say which runs the skills may be built from:
   `python3 <skillskit>/skills/create-skill-repo/scripts/open_research.py --workspace <name>`.
5. Check the boundary before the next push:
   `brainkit --workspace <name> targets skills --check`. It reads the working
   copy, untracked files included — research left lying in the checkout is
   exactly what it reports.
6. `.local/PROMPT.md` is personal and was created once; add to its first step:
   "If `.local/` has BRAIN.md, start there."

**Not carried over** (new repos only): nothing — step 3 is the same brain step
`create-skill-repo` takes for a new project.

---

## 2026-11-30 — skills are measured against a real agent, and edits go through a gate

**Why.** Everything the gate checked until now was static or lexical: nothing ever
ran a skill. Published results through 2026 say that is the wrong place to stop —
skills written in one pass scored *below* having no skill, routing fails first (a
shipped skill went uninvoked in 56% of cases), wording scores barely track what a
skill does at runtime, and skills rewritten without feedback get worse. So the kit
now measures the two claims that matter and records them against the exact content
tested.

**Managed:**

- `scripts/live_evals.py` (new) — drives a headless agent on the eval cases.
  `route`: is the skill loaded when it should be, counted only from the harness's
  own load event, in a controlled and recorded catalog, judged on a sealed holdout
  kept outside the repo. `lift`: does a forced-load arm beat a no-skill arm on
  deterministic checks, with no run dropped. `compare`: committed version against
  the working tree, interleaved — the accept/reject gate for any edit. `status`:
  what evidence exists, whether it is still current, and whether it was produced
  with the default thresholds. Results append to
  `skills/<name>/evals/evidence.jsonl`. There is no sandbox: read an eval file
  before running it.
- `scripts/test_live_evals.py` (new) — self-check for every rule that turns runs
  into a verdict; no agent call.
- `scripts/validate_skills.py` — errors on a `references/…` or
  `${CLAUDE_SKILL_DIR}/…` path the body names that is not in the skill folder;
  warns on a bundled script or reference the body never names (agents do not
  prefetch, so it is never opened), on a `should_trigger` prompt quoted word for
  word in the skill, on a quality case that only checks for text the skill itself
  prints, and when no quality case has `checks` at all. Validates the new `checks`
  and `files` fields. Accepts the spec's `compatibility` field (≤ 500 chars).
- `docs/evals.md` — rewritten around three layers (static, routing, outcome), the
  evidence record, and the acceptance rule for edits.
- `docs/skill-authoring.md` — name every bundled file in the body; measure rather
  than choose between "pushy" and "precise" descriptions; the claim that headless
  runs never auto-trigger skills is gone (current Claude Code does).
- `.claude/skills/add-skill/SKILL.md` — quality cases carry `checks`; a Measure
  step runs the harness; a section on improving an existing skill through
  `compare`.
- `.claude/skills/publish-repo/SKILL.md` — pre-flight asks for `make release-check`.

**Manual:**

1. `Makefile` — add `live` and `release-check` to `.PHONY`, add
   `python3 scripts/test_live_evals.py` to `test`, and add:
   ```make
   live:
   	@python3 scripts/live_evals.py route; r=$$?; \
   	python3 scripts/live_evals.py lift; l=$$?; \
   	exit $$(( r > l ? r : l ))

   release-check: check
   	python3 scripts/live_evals.py status --require
   ```
2. `.github/workflows/ci.yml` — add `python3 scripts/test_live_evals.py` to the
   self-check step. Do **not** add `make live` to CI: it needs a logged-in agent.
3. `.gitignore` — add `.live-evals/` (raw agent transcripts; the committed record is
   `evals/evidence.jsonl`).
4. `AGENTS.md` — add the `make live` / `status` / `make release-check` commands and
   the "Measured, not assumed" convention from the template.
5. **Expect new findings on the first `make check`.** Each is a real defect class,
   measured on 27 generated repos (152 skills) before shipping: 1 dangling script
   path, 1 reference nothing links, 5 eval prompts pasted into their own skill,
   and no new error anywhere. Fix them at the source: link or delete the orphan, reword the eval
   prompt (never the description), correct the path.
6. **Add `checks` to your quality cases** — until a skill has one gradable case its
   outcome is `UNMEASURED` and `make check` says so. Check a task-specific result,
   never a phrase the skill prints; `files` and graded paths must be plain task
   files (no dot-directories, no `CLAUDE.md`).
7. **Measure.** `python3 scripts/live_evals.py holdout`, then `make live`. Needs the
   `claude` CLI logged in and spends quota (a routing run is a few seconds; an
   outcome run as long as the task). Commit `evals/evidence.jsonl` with the skill.
   For a second model family: `lift --agent acpx:<agent>` with
   [acpx](https://github.com/openclaw/acpx) installed.
8. `CONTRIBUTING.md` — step 6 asked for a hand probe in a fresh session; replace it
   with the `route` / `lift` commands and mention `checks` in step 3.
9. Optional: `npx skills add Paldom/skillskit --skill evolve-skill` for the guided
   improve loop (`/evolve-skill <name>`); the bundled `add-skill` carries the same
   rule in short form.

**Not carried over** (new repos only): the seeded `.local/PROMPT.md` now includes
the measure step — it is personal and created once, so an existing repo's copy is
untouched.

---

## 2026-08-31 — ruff defaults tuned to the domain; missing config files now created

**Why.** Running the new lint gate across 21 generated repos produced ~790 findings,
of which ~420 were `S101`, `S603` and `S607` — asserts in `--self-test` blocks and
`subprocess` calls with an argv list. Those are the two idioms every skill script is
built from, and not one of the 420 was a real defect. A rule set that flags the
domain's normal shape is noise, and noise is how a security gate gets ignored.

**Managed:**

- `scripts/upgrade_repo.py` — a *customizable* file the repo does not have yet is now
  created rather than skipped. Without this no existing repo could ever adopt a config
  file introduced after it was scaffolded (`ruff.toml`, `.pre-commit-config.yaml`); a
  file that exists and differs is still never overwritten.

**Manual:**

1. `ruff.toml` — add `S101`, `S603`, `S607` to `ignore`, each with its reason. What
   they are meant to catch is caught properly elsewhere: `validate_skills.py` errors
   on `shell=True`, on downloads piped into a shell, and on environments piped into a
   network command. The rest of the `S` rules stay on and do find real things —
   `S310` (unvalidated URL open), `S314` (unsafe XML parsing) and `S608` (SQL built by
   string) all appear in real repos.
2. Re-run `make lint`; remove any `# noqa: S603` that has become an unused directive
   (`RUF100` will point at each), keeping the comment that explains why the call is safe.

---

## 2026-08-31 — optional "Built with skillskit" footer

**Why.** Repos generated by the kit had nothing pointing back at it, and a reader who
liked one had no way to find the tooling behind it.

**Managed:** nothing — this is a courtesy, not infrastructure.

**Manual (entirely optional):** add to the end of your README, below the licence:

```markdown
---

[![Built with skillskit](https://img.shields.io/badge/built%20with-skillskit-F5A623)](https://github.com/Paldom/skillskit)

Scaffolded with [skillskit](https://github.com/Paldom/skillskit) — eval-first Agent
Skills tooling. This line is yours to delete; nothing checks for it.
```

It is a provenance statement, not a quality claim: your CI badge already carries the
live gate signal. New scaffolds get it by default (`--no-attribution` opts out) and
`make check` neither requires nor mentions it — in your repo, that is your call.

---

## 2026-08-31 — the README is part of the product, and part of the gate

**Why.** A skills repo's README is a landing page: the reader arrives from skills.sh
and decides whether to install in about fifteen seconds. Nothing checked it, so
READMEs drifted — a catalogue missing a skill that shipped, examples showing a
script that lives *inside* a skill (implementation detail a user should never type),
flat numbered lists implying every step is mandatory, and no proof of anything.

**Managed** — applied automatically:

- `docs/readme-standard.md` *(new)* — the contract: section order, the icon rule,
  skills-level examples only, demo-as-code, step markers, the deslop scope, and a
  table of exactly which rules the gate enforces.
- `scripts/validate_skills.py` — `check_readme()` enforces the mechanical half:
  icon first and every referenced local image resolving; `npx skills add
  <owner>/<repo>` present; no skill-internal script path (`skills/x/scripts/…`,
  `${CLAUDE_SKILL_DIR}`) inside any code fence; catalogue parity in both directions
  against `skills/`; step markers limited to `Required` / `Optional` / `Afterward`;
  warnings for mixed marked/unmarked steps, missing demo media, and `<details>` or
  GitHub alert syntax (skills.sh strips both). HTML comments are ignored, so
  commented-out guidance is not a broken reference.
- `scripts/test_validate_skills.py` — a conforming README stays silent and each rule
  is asserted to fire.

**Manual:**

1. `README.md` — restructure to the order in `docs/readme-standard.md`. Expect real
   findings the first time; they are the point. Warnings on a fresh repo (no icon,
   no demo) are the TODO list, not a failure.
2. **Icon.** Generate one with the
   [icon-designer-skills](https://github.com/Paldom/icon-designer-skills) pipeline:
   `/icon-brief` → `/icon-draw` → `/icon-critique`, then **you** pick — the critique
   step hands candidates to a human by design. Master SVG to `assets/icon.svg`.
3. **Demo.** Commit the source and the render: `/tape-demo`
   ([terminaltor](https://github.com/Paldom/terminaltor)) for terminal work,
   `/walkthrough-storyboard` + `/walkthrough-record`
   ([screenshooter](https://github.com/Paldom/screenshooter)) for a browser. Neither
   is a dependency of your repo — they are authoring-time skills; the artifact ships.
4. `.local/PROMPT.md` — if you drive sessions with a goal prompt, add the README step
   and the `/deslop` scoping from the template's copy. Deslop runs **last**, on prose
   only, and never on code, commands, flags, paths, numbers, headings, table cells or
   step markers; re-run `make check` after it.

---

## 2026-08-30 — lint, commit hooks, and a security scan on skill content

**Why.** Skills ship to other people's machines via `npx skills add`, and registry
audits keep finding the same handful of patterns in the wild: payloads piped from
the network into a shell, environments posted to a collector, instructions that
tell the agent to act without telling the user. Nothing in the gate looked for any
of it. The Python the kit ships was also unlinted, so a `shell=True` or an unused
import could reach a scaffolded repo unnoticed.

**Managed** — applied automatically:

- `scripts/validate_skills.py` — now scans each `SKILL.md` **and every script the
  skill bundles** (`.py .sh .bash .zsh .js .mjs .ts`) for: download-piped-to-shell,
  environment-piped-to-network, base64-decoded-to-shell and `shell=True` (errors);
  credential-path references and prompt-injection/user-concealment phrasing
  (warnings). Executable badness errors; judgement calls warn.
- `scripts/test_validate_skills.py` *(new)* — asserts both halves of that: the
  malicious patterns still fire, and the safe lookalikes this kit actually uses
  (`env -u DISABLE_TELEMETRY …`, `curl … -o file`, `… | tee`) still do not. A
  security regex that quietly stops matching is worse than no check.
- `.claude/hooks/lint_python_file.py` *(new)* — PostToolUse hook: ruff check +
  format on every `.py` an agent writes, feeding failures straight back to it.
  Skips silently when ruff is unavailable; CI remains the real gate.

**Manual** — the toolchain config is yours to tune, so none of it is overwritten:

1. `ruff.toml` — copy it from the template. Rules are `E W F I UP B C4 SIM S RUF`;
   `S` (flake8-bandit) is the point of the exercise. `required-version` pins ruff so
   a stale one on someone's PATH refuses to run rather than disagreeing with CI.
2. `requirements-dev.txt` — add `ruff==0.15.10` and `pre-commit==4.3.0`. These are
   dev-only: everything the repo *ships* stays stdlib-only.
3. `.pre-commit-config.yaml` — copy it from the template, then
   `make hooks` (`pre-commit install --install-hooks`). Note `--exit-non-zero-on-fix`
   on the ruff hook: without it ruff fixes the file, the hook passes, and the commit
   ships the *unfixed* content.
4. `Makefile` — add the `lint` and `hooks` targets and put `lint` in `check`.
5. `.github/workflows/ci.yml` — add a ruff step and run `test_validate_skills.py`.
   Everything in the commit hook must also run in CI; `--no-verify` bypasses hooks
   silently.
6. `.claude/settings.json` — add `lint_python_file.py` as a second `PostToolUse`
   command alongside `validate_skill_file.py`.
7. Run `make lint` and expect real findings on code that has never been linted. Fix
   them; where a rule is wrong for a specific line, suppress **at that line with a
   reason** (`# noqa: S603` plus why), never by dropping the rule from `select`.
8. Run `gh skill publish --dry-run` and clear what it reports — secret scanning and
   push protection are repo settings worth enabling regardless.

---

## 2026-08-29 — trigger evals are executed, and invocation mode is first-class

**Why.** The eval-first rule was only ever shape-checked: a skill could ship eight
positive prompts that all routed to a sibling and the gate stayed green. And the
router rules were applied to every skill, including user-invoked ones that no
router ever weighs — in skillskit's own repo that mis-graded `publish-repo` and
demanded 16 trigger cases nothing would route.

**Managed** — applied automatically:

- `scripts/run_evals.py` *(new)* — scores every trigger prompt against every
  description in the repo: vocabulary overlap, top-K rank against siblings,
  near-duplicate descriptions, a negative that outscores every positive, and a
  `--min-rank1` ratchet. Stdlib only, no model call, no network.
- `scripts/test_run_evals.py` *(new)* — self-check for the scoring logic.
- `scripts/validate_skills.py` — applies the description rules (length floor,
  trigger clause, negative trigger) only to model-invoked skills, and waives the
  trigger-case minimums for `disable-model-invocation: true` skills.
- `docs/skill-authoring.md` — the model-invoked vs user-invoked table, the
  alias-over-engine pattern, and a 25–150 line body target (500 stays the ceiling).
- `docs/evals.md` — what `make evals` checks and, explicitly, what a lexical
  scorer cannot prove.
- `.claude/skills/add-skill/SKILL.md` — picks the invocation mode in step 1,
  before the description is drafted.

**Manual** — the runner does nothing until it is wired in:

1. `Makefile` — add the targets and put them in `check`:
   ```make
   .PHONY: check validate evals test
   check: validate evals test

   evals:
   	python3 scripts/run_evals.py

   test:
   	python3 scripts/test_run_evals.py
   ```
2. `.github/workflows/ci.yml` — after the validator step in the `validate` job:
   ```yaml
   - name: Score trigger evals (routing, collisions)
     run: python3 scripts/run_evals.py
   - name: Self-check the scorer
     run: python3 scripts/test_run_evals.py
   ```
3. `AGENTS.md` — the description convention is now mode-dependent; the body target
   is 25–150 lines. Copy the wording from the template's `AGENTS.md`.
4. Run `make check` and fix what it finds. Expect real failures on a repo that has
   never been scored: a `should_trigger` prompt sharing no vocabulary with its
   description, or two descriptions that have drifted together. **Fix the
   description, not the eval** — the eval is the specification.
5. Once it passes, freeze the number: add `--min-rank1 <a few points under your
   current score>` to the `evals` target. Raise it deliberately as the score
   improves; never lower it to get green.
6. Any skill of yours that is `disable-model-invocation: true` may now drop its
   `should_trigger` / `should_not_trigger` cases and keep only `quality` ones.
