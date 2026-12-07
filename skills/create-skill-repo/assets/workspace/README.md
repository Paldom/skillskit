# {{REPO_TITLE}} — the project's brain (private)

This folder is the brainkit workspace of `{{GITHUB_OWNER}}/{{REPO_NAME}}`, made
by `brainkit setup`. The skills repository is a checkout of its own, linked to
this workspace on this machine and declared here as the target `skills`. Nothing
in this folder is ever pushed to the skills remote.

| Path | What it is |
| --- | --- |
| `drop/` | put a file here and it is in the brain within minutes (the timer) |
| `brain/` | the compiled knowledge: research notes, records, pages |
| `raw/` | originals; research packs under `raw/research/` |
| `brainkit.toml`, `RULES.md` | the project's policy; `[targets.skills]` is the repository |
| `targets/skills.md` | how an automated update to the repository must be written |

Every command below is spelled the way brainkit runs on this machine and names
the workspace, so it works from any folder.

## 1. Put research in

```bash
{{BRAINKIT}} --workspace {{REPO_NAME}} ingest /path/to/researchkit/projects/<run>   # a finished run, now
researchkit "your question" --brain {{REPO_NAME}}                               # new research, straight in
cp notes.md transcript.vtt spec.pdf drop/                                       # anything else
{{BRAINKIT}} --workspace {{REPO_NAME}} research add "a question to keep researching"
```

A run folder copied into `drop/` is also taken, once it has been quiet for five
minutes and if nothing in it looks like a credential; `ingest` has neither wait.

## 2. Say which research the skills may be built from

Everything new is private (`restricted`) — research too. The skills repository
is public, so both readers that write it read as the public:

- a build session in the repository (the goal prompt, `/add-skill`,
  `/evolve-skill`) asks the brain with `--max-sensitivity public`;
- brainkit's own updates read under the target's `audience = "public"`.

Until you open something, both see nothing and `brainkit targets` says "up to
date". That is the ceiling working. To open a run:

```bash
python3 {{OPEN_RESEARCH}} --workspace {{REPO_NAME}} --brainkit {{BRAINKIT_ARG}}            # list the runs
python3 {{OPEN_RESEARCH}} --workspace {{REPO_NAME}} --brainkit {{BRAINKIT_ARG}} <run> …    # open the ones you name
```

It labels that run's synthesis — its domain, topic and report notes — `public`.
A boosted run's sub-runs are listed beside it and opened by name like any other.
The archived pages stay labelled private: that does not hide them (they are
copies of public web pages, and a build session checks claims against them), it
makes a passage copied from one fail the check in step 5. One note at a time:
`{{BRAINKIT}} --workspace {{REPO_NAME}} label <id> public`. What you never open stays
out of the repository: meetings, documents, sessions, other research.

## 3. Build the skills

```bash
cd <the repository> && claude        # then paste .local/PROMPT.md (starts with /goal)
```

The prompt names this brain as the source to ask first: before the web, for the
idea and for each skill. The session reads `.local/BRAIN.md`, which carries the exact brain commands for
this machine. The goal ends with each skill measured against a real agent.
When a hand-built round has used what was new:
`{{BRAINKIT}} --workspace {{REPO_NAME}} targets skills --mark-current`.

## 4. Let brainkit keep them current

```bash
{{BRAINKIT}} --workspace {{REPO_NAME}} targets            # is the repository behind the brain?
{{BRAINKIT}} --workspace {{REPO_NAME}} update skills      # plan the update now
{{BRAINKIT}} --workspace {{REPO_NAME}} proposals list     # plans waiting for you
{{BRAINKIT}} --workspace {{REPO_NAME}} proposals apply <job>    # have an approved plan carried out
{{BRAINKIT}} --workspace {{REPO_NAME}} brief              # everything that is waiting
```

With `[jobs.update]` enabled in `brainkit.toml`, the timer does the first two
each morning, and only when a public note changed. `create-skill-repo` turns
that job on where `skills` is the workspace's only target (it plans every
target); see `{{BRAINKIT}} --workspace {{REPO_NAME}} config jobs.update`.
`update = "plan"` proposes and changes nothing.
`update = "apply"` keeps one rolling pull request on the branch
`brainkit/skills`, built on the pushed base branch (push the repository first),
and delivered only if the repository's own `make check` passes on it.
`[jobs.refresh] enabled = true` adds the whole daily round (research included).

## 5. Before an update is merged, and before anything is pushed

brainkit's agent cannot run the live evals, so an update arrives unmeasured. A
skill changes only through the gate — in the repository:

```bash
git merge --no-commit --no-ff origin/brainkit/skills    # the update, uncommitted, on top of main
python3 scripts/live_evals.py compare --skill <name>    # an edited skill: committed version vs this change
python3 scripts/live_evals.py route --skill <name>      # a new skill: is it loaded when it should be…
python3 scripts/live_evals.py lift --skill <name>       # …and does it beat no skill
# all good -> commit the merge.   Anything else -> git merge --abort
{{BRAINKIT}} --workspace {{REPO_NAME}} targets skills --check   # nothing private, no credential, no generator signature
```

That last check reads only what is **not yet pushed**: run it before every
push, by hand or as the hook below. Once a commit is on the remote it is out of
the check's sight, so it cannot vouch for the history when a private repository
is later made public — that is what `/publish-repo`'s manual review is for.
To have Git ask before every push, in the repository:

```sh
#!/bin/sh
# .git/hooks/pre-push
exec {{BRAINKIT}} --workspace {{REPO_NAME}} targets skills --check
```

## What is on here, and a second machine

This file was written once; the workspace's settings are whatever
`{{BRAINKIT}} --workspace {{REPO_NAME}} config` prints now.

- **The timer**: one per machine, for every workspace, unless it was declined
  (`--no-timer`). It takes `drop/`, runs page drafting (`compile`, 19:00, your
  agent CLI; drafts wait for you) and the morning `update` plan.
  `{{BRAINKIT}} --workspace {{REPO_NAME}} doctor` shows what runs and what this
  machine lacks; `{{BRAINKIT}} --workspace {{REPO_NAME}} jobs status` what ran.
- **Sessions** in the repository are captured (and resumable on another
  machine). In a workspace `create-skill-repo` made, they are not filed as
  searchable records: it set `[sessions] records = false`. A filed session
  quotes the files it read and wrote, and the check in step 5 compares the
  repository with every private note — it would flag the repository's own
  text. A workspace that existed before keeps its setting:
  `{{BRAINKIT}} --workspace {{REPO_NAME}} config sessions.records`.
- **Git** for this folder is off unless this machine's brainkit defaults say
  otherwise (`{{BRAINKIT}} --workspace {{REPO_NAME}} config git.mode`).
  `[git] mode = "local"` gives the brain a local history and pushes nothing;
  `"remote"` also pushes, only to a remote confirmed private.
- **Another machine joins, it does not set up again** — a second `setup` there
  would be a second, empty brain. On that machine, however brainkit runs there:
  `brainkit setup {{REPO_NAME}} --join <this-host>:{{BRAIN_ROOT}} --repo <its clone>`.
  Keep the clone's folder name `{{REPO_NAME}}`: the target names the repository
  by it. Then run `attach_brain.py <its clone>` there for its `.local/BRAIN.md`.
