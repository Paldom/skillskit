---
name: add-skill
description: Authors or improves an Agent Skill in the current repo via the eval-first workflow - scope one purpose, write trigger evals, draft SKILL.md, validate, benchmark. Use when the user asks to create, add, write, refine, fix, or benchmark a skill ("add a skill for X", "improve triggering of Y"). Not for scaffolding a new repo (create-skill-repo) or distilling research packs (skill-from-research).
license: MIT
argument-hint: <skill-name or idea>
---

# add-skill

Builds one production-quality skill in `skills/<name>/`, eval-first, in whatever
repository you are currently in. Read `references/skill-authoring.md` and
`references/evals.md` once per session before starting — they are the rulebook
this workflow enforces (repos scaffolded by `create-skill-repo` also carry them
as `docs/`). If invoked as `/add-skill <args>`, treat `$ARGUMENTS` as the skill
name or idea to scope in step 1.

## When NOT to use

- Creating a new skills *repository* → `create-skill-repo`.
- Turning a research pack into one or more skills → `skill-from-research` (it
  drives this workflow per skill after distilling the pack).
- Infrastructure work (hooks, CI, validators) → plain editing, PR-level scrutiny.
- A "skill" that merely restates what the model already does well → don't build
  it; a skill must fix a specific observed failure.
- Changing a skill that already exists → that is a different job with its own
  gate; see "Improving an existing skill" below.

## Workflow

1. **Scope, and pick the invocation mode.** State in one sentence what the skill
   does and the concrete failure it fixes — a failure you can point at (a
   transcript, a task the agent got wrong), not one you expect. That failing
   task becomes quality case #1. If the sentence needs "and", split
   into multiple skills, one at a time. When the pieces are the steps of one
   job, each feeding the next, build the steps and then one **entry skill**
   that runs them in order ("One flow, one entry skill" in
   `references/skill-authoring.md`); alternatives get no router. Check the repo's existing skill catalog
   for overlap — near-neighbor descriptions steal each other's triggers; plan
   disjoint wording. Then decide *who invokes it*, because it changes the name,
   the description, and the eval set: **model-invoked** (default — the router
   picks it from the user's words) or **user-invoked**
   (`disable-model-invocation: true` — the user types `/name`; correct for
   side-effecting skills and for anything whose value is a memorable command).
   When one capability wants both, use the alias-over-engine split in
   `references/skill-authoring.md` rather than compromising one for the other.
2. **Gather.** Read the repo's `.local/` recursively if present. If it holds
   `BRAIN.md`, the project has a private brain (a brainkit workspace): use the
   exact commands in that note — they read as the public does, on purpose — and
   if they return nothing, ask the owner to open research; never drop the
   ceiling. Never cite a `.local/` or brain path from a skill, and never copy
   private notes into one. Research beyond it: web-search for current facts, official docs, and prior art; verify
   anything load-bearing against primary sources. Verified facts the skill
   depends on go into `skills/<name>/references/` as cleaned, committed files.
3. **Evals first.** Create `skills/<name>/evals/evals.json` per
   `references/evals.md`: ≥8 `should_trigger` (vary formality, typos, terseness),
   ≥8 `should_not_trigger` (near-misses sharing keywords), 3–5 `quality` cases
   with plain-language `expected_behavior` assertions **and deterministic
   `checks`** on a task-specific result (a file that must exist, a value that
   must appear) — never on a phrase the skill itself prints; add `files` when the
   task needs input. A case without `checks` cannot be measured. If you can't
   write these, the scope is unclear — back to step 1. For a **user-invoked** skill both
   trigger counts are waived — no router weighs its description — so write the
   `quality` cases only.
4. **Draft SKILL.md.** Frontmatter: `name` == folder name; `description` on a
   **single line**, third person. Model-invoked: `[what] + [use when …] + [not
   for …]`, 150–400 chars, trigger keywords in the first ~120. User-invoked: one
   verb-first line that reads well in a `/` menu — trigger phrasings and
   exclusions are dead weight there. Body per
   `references/skill-authoring.md`: purpose → when/when-not → numbered workflow →
   output spec → gotchas → pointers. Under 500 lines; deterministic steps as
   `scripts/` (non-zero exit on failure); long material as `references/` with a
   TOC. Reference bundled files via `${CLAUDE_SKILL_DIR}` so installed copies work.
5. **Validate.** If the repo has a validator (`make check` /
   `scripts/validate_skills.py`), it must exit 0 — fix every error, triage every
   warning. If it has none, self-check against the frontmatter rules in the
   authoring reference (single-line description, name==folder, length bounds).
   Where `scripts/run_evals.py` exists (`make evals`), it must also pass: it
   scores each trigger prompt against every sibling description and fails on
   no-overlap prompts, a sibling outranking the skill, or a near-duplicate
   description. Fix the description it points at — never the evals.
6. **Measure against a real agent** — the step that decides whether the skill
   ships. One-pass skills that were never measured scored *below* no skill at
   all, so "it validates" is not done. With `scripts/live_evals.py` in the repo
   (run from the repo root; it drives a logged-in `claude` CLI and spends quota —
   say so first):
   ```bash
   python3 scripts/live_evals.py holdout --skill <name>   # sealed routing set; never open it
   python3 scripts/live_evals.py route --skill <name>     # is it loaded when it should be?
   python3 scripts/live_evals.py lift --skill <name>      # does it beat no skill? (--allow-exec if it runs scripts)
   ```
   Skip `holdout` and `route` for a user-invoked skill. Then act on the verdicts:
   - `route FAIL` → fix the description **once** from what was missed or falsely
     triggered (never the evals, never by pasting a prompt), then re-measure.
     A second rewrite rarely helps; a third is noise.
   - `lift HURTS` → the instructions make things worse: fix the body or delete it.
   - `lift NO_MEASURED_EFFECT` → more trials, sharper checks, or the honest
     conclusion that the model did not need this skill.
   No harness in the repo → follow "No harness in the repo?" in
   `references/evals.md` and say plainly that only a hand probe ran.
7. **Record.** The harness appends to `skills/<name>/evals/evidence.jsonl`; leave
   it in the working tree with the skill. `python3 scripts/live_evals.py status`
   shows what is still open.
8. **Register.** Update the repo's README catalog, `CHANGELOG.md`, and
   `skills.sh.json` grouping when those exist (schema shape: `"groupings":
   [{"title": ..., "description": ..., "skills": [...]}]` — not `groups`/`name`;
   skills.sh silently ignores a non-conforming file). Re-check sibling
   descriptions for new overlap.

## Improving an existing skill

Do not rewrite a working skill on a hunch — unguided rewrites lose the expert
detail that was the point. Use `evolve-skill` if installed (`/evolve-skill
<name>`), or its loop by hand: add the prompt that went wrong to `evals.json`,
make **one** kind of edit (description *or* body), run
`python3 scripts/live_evals.py compare --skill <name>`, and keep the edit only on
`ACCEPT`. The rule it applies is in `references/evals.md`.

## Output spec (Definition of Done)

- `skills/<name>/` with SKILL.md + evals/evals.json (+ scripts/references as needed)
- Repo validator green (or the self-check documented when no validator exists)
- Measured: a `route` and a `lift` record in `evals/evidence.jsonl` for this exact
  content, with the model and harness named — or a plain statement of which one
  is missing and why (no harness, no gradable case, verdict not passing)
- Catalog/CHANGELOG/groupings updated where present
- A 3-line summary: purpose, trigger phrase examples, known limitations

## Gotchas

- Keep `description` on ONE physical line — multi-line values have failed to
  load in some runtimes; never work around a repo's validator.
- Don't paste failed eval prompts verbatim into the description (overfitting);
  generalize the missing verb/noun instead.
- Over-triggering fix = add targeted "Not for …" noun phrases from the actual
  false-positive overlap; don't delete positive triggers.
- Evidence expires: it stops counting when the skill or its cases change, and
  after 30 days — models and harnesses move. Re-measure rather than assume.
- A result describes one model on one harness. Before calling a skill portable,
  run `lift --agent acpx:<agent>` on another model family.

## Files

- `references/skill-authoring.md` — anatomy, frontmatter rules, description
  formula, body structure, gotchas, anti-patterns.
- `references/evals.md` — evals.json format, the three layers, what each verdict
  means, and the acceptance rule for edits.
