# How to update the skills repository

You are updating a public Agent Skills repository from what the brain has
learned. You edit files in a working copy; you cannot run its tools. brainkit
runs the repository's `make check` on your change afterwards and delivers
nothing if it fails.

## What an update may be

- **A correction.** The new notes show something in a skill is wrong or stale (a
  changed API, a renamed flag, a superseded practice): fix the instruction and
  put the corrected fact, with its public source URL, in that skill's
  `references/`.
- **A new skill**, only for a concrete, repeated failure the notes document —
  never because a topic is interesting.
- **"No update needed."** Research that changes no instruction changes no skill.

One skill per update, and one kind of edit to it: its description, or its body
and bundled files — never both. Small enough to review on one screen.

## Rules of the repository (`make check` enforces them)

- `skills/<name>/SKILL.md`: `name` equals the folder; `description` is one
  physical line.
- Every file the body names exists. Every file you add is named in the body, with
  when to open it.
- **Evals first.** A change to what a skill does comes with the case that shows
  it: append to `skills/<name>/evals/evals.json` a trigger case, or a quality
  case with deterministic `checks` on a task-specific result. Never delete,
  reword or re-grade an existing case.
- A new skill needs at least 8 should-trigger and 8 should-not-trigger prompts,
  quality cases with `checks`, a README catalogue row, a `CHANGELOG.md` line and
  one `skills.sh.json` grouping.
- Never touch `evals/evidence.jsonl`. It records measurements, and you have made
  none.
- No note ids, no `brain/` or `raw/` paths, no quotations from notes.

## What you cannot do, and must say

You cannot measure a skill. End your summary with the line
`Unmeasured: <the skills you changed>` — the owner runs the routing and outcome
evals and the compare gate before merging. If the brain is short of something
the update needs, ask for it in `research.txt` instead of guessing.
