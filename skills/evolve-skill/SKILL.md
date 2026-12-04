---
name: evolve-skill
description: Improves an existing skill from a reproduced failure, behind a measured accept-or-reject gate that never commits.
license: MIT
argument-hint: <skill-name> [the prompt that went wrong]
disable-model-invocation: true
---

# evolve-skill

Changes one existing skill in the current repo, and only as far as evidence
supports. The loop is fixed: **reproduce the failure → make one small edit →
measure it against the committed version → a person merges.** It never commits,
and it never edits on its own opinion of what "better" is.

The shape is deliberate. Skills rewritten with nothing to check them against got
worse in every published test (−14.6 points over 30 rounds), mostly by dropping
the expert detail the model lacked; gains measured on the cases an edit was tuned
to often do not hold on new ones; and a tool that applied its own edits made nine
nobody asked for. Read `references/evals.md` once per session — the sections on
routing, outcome and *Changing a skill that already exists* are the rules this
workflow follows.

## When NOT to use

- A skill that does not exist yet, or has no `evals/evals.json` → `add-skill`.
- "Make it better" with no prompt that went wrong → find one first (step 1), or stop.
- A bug in a bundled script → fix the code and test it like code. The gate judges
  what an agent does with the skill, not whether a program is correct.

## Setup

`LIVE` below is `scripts/live_evals.py` when the repo has it, otherwise the copy
this skill carries: `${CLAUDE_SKILL_DIR}/scripts/live_evals.py`. Run everything
from the repo root. It drives a logged-in `claude` CLI and spends quota: a
description edit costs roughly (trigger cases + holdout cases) × 3 × 2 short runs,
a body edit (gradable quality cases) × 5 × 2 full ones. Tell the user the size
before starting. There is no sandbox: agent runs use your permissions.

## Workflow

1. **Pin the failure.** From `$ARGUMENTS` or the user: the exact prompt, and what
   should have happened instead. With no prompt given, look for one — do not
   invent one: `python3 LIVE status`, then the latest `route` / `lift` output,
   list what is open. Nothing reproducible means nothing to do; say so and stop.
   Two unrelated failures are two rounds.
2. **Confirm the baseline.** `git status --short skills/<name>` must be clean — the
   committed version is what the candidate is measured against. If it is not,
   stop and ask the owner to commit or stash. Never commit for them.
3. **Seal a holdout** if the skill is model-invoked and has none:
   `python3 LIVE holdout --skill <name>`. It is written outside the repo by a
   separate session. Never open it; you only ever see its totals.
4. **Record the failure as a case — before touching the skill.** Append to
   `skills/<name>/evals/evals.json`: a `should_trigger` or `should_not_trigger`
   case with the exact prompt (a routing failure), or a `quality` case with
   `checks` on a task-specific result (an outcome failure). The gate credits a
   case only in the layer the edit can move. Add only. Never delete, reword or
   re-grade an existing case — loosening a check counts as removing it.
5. **Make one kind of edit**, small enough to review on one screen:
   - *Wrong routing* → the **description only**. Add the verb or noun users
     actually type, or a "Not for …" clause built from the false positive's
     vocabulary. Never paste the failing prompt into it.
   - *Wrong outcome* → the **body only** (or one bundled reference). Add or
     sharpen the instruction. Keep every existing number, command, constraint and
     gotcha unless the failure is that very line being wrong.
6. **Run the gate.** `python3 LIVE compare --skill <name>` — add `--allow-exec`
   only if the skill needs to run its scripts. It runs the committed version and
   your working tree side by side, interleaved, in a controlled catalog: routing
   for a description edit, forced-load outcome for a body edit.
7. **Do what the verdict says, and nothing else.**

   | Verdict | Action |
   | --- | --- |
   | `ACCEPT` | Leave the change in the working tree. Show the diff and the gate's numbers. The owner merges. |
   | `REJECT` | Undo your own edit to the skill and nothing else: `git diff skills/<name>` must show only your patch (the tree was clean in step 2) — reverse exactly those lines; if it shows anything you did not write, stop and ask. **Keep the new eval case.** Report the reason. One more attempt with a *different* edit is allowed; after a second `REJECT`, stop and hand the case to the owner. |
   | `INSUFFICIENT_EVIDENCE` | No holdout, or one used too often: create or rotate it and run the gate once more. Otherwise leave the change, labelled unverified, for the owner. |
   | `INCONCLUSIVE` | Infrastructure (quota, login, timeouts). Report it. Do not loop. |

8. **Bring the record up to date** on `ACCEPT`: offer to run
   `python3 LIVE route --skill <name>` and `python3 LIVE lift --skill <name>` so
   `status` describes the new content. Then add a `CHANGELOG.md` line: what
   failed, what changed, the gate's numbers.

## Output spec

- The diff: one kind of edit, plus the new eval case.
- The verdict and its numbers, with the model and harness they were measured on.
- A plain statement that nothing was committed, and anything still open.

## Gotchas

- **Do not rerun the gate for a better answer.** Every run is appended to
  `evals/evidence.jsonl`, and each one spends the holdout; after five it stops
  counting.
- A fix has to be clear, not lucky: the committed version must fail the new case
  and the candidate pass it beyond chance (a new trigger case runs nine times per
  version: 4/9 → 9/9 counts, 6/9 → 8/9 does not). A borderline
  case is rejected as noise — that is the gate working.
- `REJECT: no measured improvement` usually means the failure did not reproduce in
  a clean catalog. If it only happens next to the user's other skills, rerun with
  `--decoys ~/.claude/skills` so those descriptions compete.
- A verdict is about one model on one harness. Before saying a fix travels, run
  `python3 LIVE lift --skill <name> --agent acpx:<agent>` on another family.
- **A brainkit update is an edit like any other.** When the repo has a private
  brain (`.local/BRAIN.md`), brainkit's updates arrive as a plan, or on the
  branch `brainkit/skills` having passed `make check` only. Gate one the same way: on the base branch,
  `git merge --no-commit --no-ff origin/brainkit/skills`, run `compare` for each
  skill it touched, then commit the merge on `ACCEPT` or `git merge --abort`.
- Never edit description and body in one round: the gate rejects it, because the
  result could not be attributed to either.
- Never write to `evals/evidence.jsonl` yourself, and never lower a threshold to
  get a pass: `status` reads how a record was made and discounts both.

## Files

- `scripts/live_evals.py` — the harness: `status`, `holdout`, `route`, `lift`, `compare`.
- `references/evals.md` — the protocol behind each number and the acceptance rule.
