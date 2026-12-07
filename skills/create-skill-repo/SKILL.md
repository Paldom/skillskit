---
name: create-skill-repo
description: Scaffolds a new standalone Agent Skills repository - created on GitHub via gh repo create (private, MIT), the template overlaid and validated, .local/PROMPT.md seeded, a brainkit brain set up beside it; the overlay stays uncommitted. Use when the user wants to create or scaffold a skill repo or collection ("create python-skills"). Not for adding skills to an existing repo.
license: MIT
argument-hint: <repo-name> [one-line idea]
---

# create-skill-repo

Stamps out a new skills project in two steps, both done by one script.

**The repository**, as always: `gh repo create` provisions it (**private** by
default, MIT, technology `.gitignore`) and clones it into the current directory;
the bundled template (`assets/template/`) is overlaid — OSS hygiene files, CI
with a skills.sh consumer job, the validator and the live-eval harness, hooks,
in-repo `add-skill`/`publish-repo` dev skills, manifests, and a gitignored
`.local/PROMPT.md`: the `/goal` an agent session follows to build the skills and
measure them. Left **uncommitted** for the owner.

**Its brain**, when brainkit 0.6 or later is available: `brainkit setup` makes a
private workspace *beside* the code (`~/brains/<name>/`, never inside the
repository), links the repository to it and creates its `drop/` folder. The
script then declares the repository as the workspace's target `skills`, leaves
a note in the repository's `.local/`, and makes the goal prompt name the brain
as the source to ask first. Research goes into the brain, not into the
repository; without brainkit it goes in `.local/`, as before.

If invoked as `/create-skill-repo <args>`, `$ARGUMENTS` is `<repo-name> [idea]`.

## When NOT to use

- Writing or fixing a skill inside an existing repo → `add-skill` or `evolve-skill`.
- Turning a research pack into skills → `skill-from-research` (it calls this
  skill when a new project is actually needed).
- Improving the scaffold itself → edit `assets/` in a skillskit checkout.

## Workflow

1. **Derive the four inputs** from the user's request; ask only if genuinely absent:
   - `name`: kebab-case. Single skill → the skill's name (`icon-designer`);
     collection → a plural theme (`python-skills`). It names the folder, the
     GitHub repository and the brainkit workspace.
   - `description`: one professional, benefit-led sentence with plain category
     keywords — the GitHub description, README intro and plugin manifest.
     ≤ ~250 chars, no hype words.
   - `idea`: the user's intent, 1–4 sentences, as literally as possible — it
     seeds the goal prompt.
   - `gitignore`: the GitHub `.gitignore` template for the skills' dominant
     technology (`Python` default — the scaffold's own tooling is Python).
2. **Find brainkit.** `command -v brainkit`; if it is not on `PATH` but there is
   a checkout, the command is `uv run --directory <checkout> brainkit`.
   `<command> setup --help` must succeed (0.6+). With none, say the project will
   have no brain and go on. **Before scaffolding, tell the user what
   `brainkit setup` does on their machine** and take `--no-timer` or
   `--no-brain` if they prefer: it installs one background timer (unless one is
   already installed), and in the new workspace it turns on nightly page
   drafting with their agent CLI. (The scaffolder adds a morning job that plans
   the repository's update, and turns off the filing of sessions as records —
   it conflicts with the check before a push; the script prints all of this.)
3. **Scaffold** (deterministic — always via the script, never by hand or raw `gh`):
   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/scaffold.py" \
     <name> --description "<description>" --idea "<idea>" \
     [--brainkit "<brainkit command>"] [--gitignore <Template>]
   ```
   Brain options: none = set one up if brainkit is found, else note it and go
   on; `--brain` = require it (fails before anything is created without
   brainkit); `--no-brain`; `--brain-dir DIR` (the workspace's own folder;
   default `~/brains/<name>`); `--no-timer`. Other options: `--owner` (default: the authenticated `gh`
   user), `--public`, `--topics a,b`, `--dest DIR` (default: cwd),
   `--local-only` (offline: no GitHub; needs `--owner`), `--keep-on-fail`.
   The script validates inputs (the goal prompt must fit 4000 characters —
   shorten the idea if it fails), checks `gh` auth (`workflow` scope), refuses
   names taken locally, on GitHub or by an existing workspace, validates the
   scaffold, and removes the clone if the *repository* step fails. It NEVER
   commits or pushes and never deletes a remote repository.
4. **Verify**: success ⇔ the script's final line is `SCAFFOLD OK: <path>` (exit 0).
   A `WARNING: … its brain was not set up` above it means the repository is
   fine and the brain step is not: relay the reason, and the
   `attach_brain.py` command it printed finishes it later. On any other failure
   read the report and fix the cause — never by weakening the generated repo's
   `scripts/validate_skills.py`.
5. **Hand off** — relay, from the script's output:
   - the repository is live (private) on GitHub but the scaffold is
     uncommitted: review, commit, push;
   - where research goes (see below), and that the owner then says which runs
     the skills may be built from;
   - `cd <name> && claude`, then paste `.local/PROMPT.md` (starts with `/goal`);
     the goal ends with each skill measured against a real agent;
   - what `brainkit setup` turned on, as the script lists it;
   - publishing later runs via the repository's bundled `/publish-repo`.

## Research: in, then opened

With a brain, nothing is dropped into the repository:

| You have | Command |
| --- | --- |
| a finished researchkit run | `brainkit --workspace <name> ingest <path-to-run>` |
| a question | `researchkit "<topic>" --brain <name>` |
| notes, a transcript, a spec, a PDF | copy it into `~/brains/<name>/drop/` |

Everything in a brain is private until the owner says otherwise, research
included, and whatever writes a public repository reads only what is public.
So the owner opens the runs the skills may be built from:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/open_research.py" --workspace <name> [--brainkit "<command>"]            # list
python3 "${CLAUDE_SKILL_DIR}/scripts/open_research.py" --workspace <name> [--brainkit "<command>"] <run> …    # open
```

It labels those runs' synthesis (their domain, topic and report notes) public;
the archived pages stay labelled private, so a passage copied from one is still
caught before a push. **Run the second form only for runs the user named, in a
session they are driving** — it is their decision about what may shape a public
repository; a build session never runs it. After that a build
session can read the research, and brainkit's morning `update` job plans changes
to the repository from it. The workspace's `README.md` has the daily commands
and the gate an update must pass.

## An existing repository

`scripts/attach_brain.py <repo> [--name NAME] [--brainkit "<command>"]
[--brain-dir DIR] [--no-timer]` gives a skills repository that already exists
the same brain, and finishes a brain step that failed. It is safe to repeat:
nothing the owner wrote is overwritten (`.local/BRAIN.md` is generated, and
regenerated), a profile brainkit rejects is put back, and a workspace that is
recognisably another project's — inside a code checkout, or with a `skills`
target that is another repository — is refused before brainkit touches it. A
workspace that already exists under the folder's name is used only if the
repository is already linked to it, or the user names it with `--name` — ask
them; a folder name is not an identity. The repository must ignore `.local/*`
(every scaffold does): the note is never written where Git would commit it.

## Output spec

`<name>/`: a clone of the new GitHub repository with the template overlaid,
validator passing, topics set, `.local/PROMPT.md` filled with the idea (≤ 4000
chars), no leftover `{{PLACEHOLDER}}`, nothing committed. With a brain:
a registered workspace at `~/brains/<name>/` whose profile declares
`[targets.skills]` (this repository; audience and visibility `public`;
`update = "plan"`; `check = ["make", "check"]`), `[jobs.update]`, and
`[sessions] records = false`, with `targets/skills.md` and `README.md`;
`<name>/.local/BRAIN.md`, gitignored, carrying this machine's brain commands;
and a `PROMPT.md` whose line under the idea names the brain and says to ask it
first, for the idea and for each skill (that line costs about 200 characters
of the idea's room).

## Gotchas

- **Always name the workspace and the repository** (`--workspace <name>`,
  `--repo <path>`) when brainkit runs as `uv run --directory …`: that form
  changes the working directory, so brainkit cannot see where it was called
  from — `setup` would take brainkit's own checkout for the project. The script
  does this; do it too in anything you run by hand.
- The brain is never inside the repository, and the repository never names it
  in a committed file: `.local/BRAIN.md` is the only pointer, and Git ignores it.
- A workspace of that name that already exists may be another project's; the
  script stops before creating anything. If it is this project's, scaffold with
  `--no-brain` and run `attach_brain.py`.
- brainkit runs `make check` before it delivers an update; it cannot run the
  live evals. An update is unmeasured until the owner runs the gate.
- On a second machine the brain is joined, not set up again:
  `brainkit setup <name> --join <host>:<path> --repo <clone>`.
- Requires an authenticated `gh` with the `workflow` scope; the script prints
  the `gh auth refresh` command if it is missing.
- Names match `^[a-z0-9]+(-[a-z0-9]+)*$` and must not contain "claude" or
  "anthropic"; free locally and on GitHub.
- The template ships its gitignore as `_gitignore` (a live one inside skill
  assets would be applied by the host repo's git); the script restores the name.

## Files

- `scripts/scaffold.py` — the deterministic scaffolder (stdlib only).
- `scripts/attach_brain.py` — the brain step alone, for an existing repository.
- `scripts/open_research.py` — lists a workspace's research runs and opens the
  named ones to the skills.
- `assets/template/` — the repository scaffold that gets overlaid.
- `assets/workspace/` — what is added to the workspace (`README.md`,
  `targets/skills.md`, the project section of `RULES.md`) and the
  `.local/BRAIN.md` note for the repository.
