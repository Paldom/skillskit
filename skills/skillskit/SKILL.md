---
name: skillskit
description: Drives a skills project end to end, from an idea to measured, published skills - reads where the project stands and runs the next step.
license: MIT
argument-hint: [idea, or path to the skills repository]
disable-model-invocation: true
---

# skillskit

The one command for the whole job. It reads where a skills project stands from
the files on disk, runs the next step with the skill that owns it, checks that
step's gate, and goes on — until a step is the owner's.

**After every step, run the status script again and do what its `NEXT` line
says.** A step's skill does not hand control back by itself, and a step that
ran is not the job done.

**Stop only where the status says `STOP`**, when a gate fails twice, and before
step 1 creates a repository (confirm the name and the idea). Those moves are
the owner's: Git setup, commit and push (an upgrade's changes included, before
anything runs them), opening research, `/evolve-skill`, `/publish-repo`. Everything else — the `OPEN` steps — you do without asking:
their changes stay in the working tree for review. Never commit, push, publish
or open research yourself.

If invoked as `/skillskit <args>`, `$ARGUMENTS` is the idea for a new project
or the path of an existing one.

## When NOT to use

One step only — scaffolding a repository, one skill, an upgrade — goes
straight to that step's skill; this one is for "take it from here".

## Workflow

Every round starts with the facts (it changes nothing):

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/project_status.py" [repo]
```

It prints one line per gate and `NEXT: …`, and stops at the first gate that is
not ok. `OPEN` is a step to run now; `STOP` is the owner's move — report it with
the exact thing to do, and end the round. Do not skip ahead because a later
step looks easy.

| Step | Skill that runs it | Leaves behind | Gate before the next |
| --- | --- | --- | --- |
| 1 Create | `create-skill-repo` | the repository, `.local/PROMPT.md`, with brainkit a brain beside it | its last line is `SCAFFOLD OK`; then the owner commits |
| 2 Bring up to date | `upgrade-repo` | current validator, harness, hooks | `tooling ok` |
| 3 Build | `skill-from-research` from research, or `add-skill` for one skill from an idea | `skills/<name>/` with evals, written first | `skills ok` |
| 4 Gate | `add-skill` (fix what is reported) | — | `check ok` |
| 5 Measure | the repository's `scripts/live_evals.py` | `evals/evidence.jsonl` per skill | `evidence ok` |
| then | the owner | a failed skill improved (`/evolve-skill <name>`); commit and push; `/publish-repo` | — |

**Running a step.** Load the skill by its name with the harness's skill loader
(Claude Code: the Skill tool), and tell it in words what it gets: the
repository path, the idea, the pack. If the loader refuses or the skill is not
installed, stop and say which skill it is — never read its file to get around
a refusal, never improvise a step. `evolve-skill` and `publish-repo` are manual
on purpose: no skill can start them, so the owner is told what to type.

**Step 3, a whole set.** For more than a skill or two, the build is a session
of its own: tell the owner to open the repository and paste `.local/PROMPT.md`
(it starts with `/goal`). Research goes in first. With `.local/BRAIN.md` the
project has a private brain: read it only with the query commands that note
gives. Opening research to the skills is the owner's decision — when the brain
returns nothing, say so and stop; never open, label or list anything in it.

**Step 5 costs quota** and runs for minutes per skill: say what will be
measured, then measure only what the status lists as unmeasured or changed. A
skill with a failing verdict is never measured again as it is.

## Output spec

After each round: the status lines as printed, what was done this round, and
either the next step being started or exactly what the owner has to do (the
command to type) before `/skillskit` can go on. "Done" only when the status
says every gate is ok and the next step is the owner's publish.

## Gotchas

- The status is the truth, not the conversation: after a break or a long
  session, run it again before doing anything.
- A fix belongs to the step that owns the problem; after it, every later gate
  runs again.
- In a repository this kit did not scaffold, or a folder that is not a Git
  repository, the status says `STOP` at once — that is the answer, not an error.
- The status runs the repository's own `make check` and evidence report, but
  only after the owner has committed the scaffold.

## Files

- `scripts/project_status.py` — the gates and the next step, from disk
  (`--self-test`).
