# Guide — from research to published, measured skills

The end-to-end skillskit flow. It is built to sit between two sibling tools:
[researchkit](https://github.com/Paldom/researchkit) produces cited research
packs, and [brainkit](https://github.com/Paldom/brainkit) keeps them, with the
rest of a project's private context, in a brain that maintains its outputs.
A skills repository is such an output.

## 0. Install (once)

```bash
npx skills add Paldom/skillskit
```

(or `gh skill install Paldom/skillskit`, or the Claude Code plugin — see the
README). All eight skills work in any Claude Code session afterwards.

**The short way through everything below:** type `/skillskit <idea>` (or
`/skillskit` inside a skills repository). It reads where the project stands
from the files on disk, runs the next step with the skill that owns it, and
stops wherever the next move is yours: the commit, opening research, improving
a failed skill, publishing. The numbered sections are those steps, one by one.

## 1. Create the project

```
/create-skill-repo <name> <idea>
```

It creates the repository exactly as it always has — a private GitHub repo with
the complete scaffold, and the goal prompt at the gitignored `.local/PROMPT.md` —
and then, when brainkit 0.6 or later is available, has `brainkit setup` give the
project a brain:

```text
~/skills/<name>/              the repository (wherever you scaffold it)
└── .local/PROMPT.md          the /goal that builds the skills;  .local/BRAIN.md: how to ask the brain

~/brains/<name>/              the brain: a private brainkit workspace, beside the code
├── brainkit.toml             [targets.skills] = the repository, audience public, plan mode
├── drop/                     put files here and they are in the brain
├── brain/  raw/              compiled notes; originals and research packs (raw/research/)
└── targets/skills.md  README.md
```

The brain is never inside the repository, and nothing in it is pushed to the
skills remote. `brainkit setup` also installs one background timer for the
machine and, in the new workspace, turns on nightly page drafting; the
scaffolder adds a morning job that plans the repository's update, and turns the
filing of agent sessions as records off (a filed session quotes the files it
read, and the check before a push would then report the repository's own text
as private). It says all of this before it ends, and takes `--no-timer` or
`--no-brain`. Without brainkit, research goes in the repository's `.local/`, as
before.

## 2. Put research in, and open it

```bash
brainkit --workspace <name> ingest <path-to-researchkit-run>    # a finished run, now
researchkit "your question" --brain <name>                      # new research, straight in
cp notes.md transcript.vtt ~/brains/<name>/drop/                # anything else
```

Name the workspace every time when brainkit runs as `uv run --directory …`: that
form hides which folder it was called from.

Everything in a brain is private until you say otherwise — research too — and
whatever writes a public repository reads only what is public. So you say which
runs the skills may be built from:

```bash
python3 <skillskit>/skills/create-skill-repo/scripts/open_research.py --workspace <name>            # list
python3 <skillskit>/skills/create-skill-repo/scripts/open_research.py --workspace <name> <run> …    # open
```

That labels the runs' synthesis (topic and report notes) public. The archived
pages stay private, so a passage copied from one is still caught before a push.
Until you open something, a build session finds nothing in the brain and
brainkit's updates have nothing to do: that is the ceiling working.

What a good pack contains:
[research-pack reference](../skills/skill-from-research/references/research-pack.md).

## 3. Turn it into skills

```bash
cd <name> && claude        # then paste .local/PROMPT.md (starts with /goal)
```

To leave it alone with the work, switch the session to auto mode first: a goal does
not change what the agent has to ask you for. It ends when everything on its Done
list is shown to hold, or when only parked items are open: a check that failed after
three different fixes, or a step that needs quota, a login or something only you can
give (at the latest after 40 turns). Then it says what is open; paste it again to go
on. If your own usage limit is reached meanwhile, Claude Code pauses the goal.

The prompt names the brain and says to ask it first, right under the
idea: the session reads `.local/BRAIN.md` and asks the brain with the exact
commands that note gives — as the public would — before it goes to the web, for
the idea and again for every skill. If the brain has nothing
open for the repository, it stops and asks you instead of going on from the web
alone: open a run (step 2) and start again. For one pack,
`/skill-from-research <pack>`: the pack is inventoried and held to researchkit's
contract (an unfinished run, or one whose archived sources changed after it was
sealed, is refused), read in full, and verified claim by claim against its
archived sources; each finding becomes a single-purpose skill, authored
eval-first.

When the skills that come out are the steps of one job — each leaves what the
next one needs — the session also builds an **entry skill** over them: one
skill that runs the steps in order, checks a gate after each, and gives single
steps back to the step's own skill. Its user asks for the result in one line
and never has to know the order. Skills that are alternatives get no router in
front: that measured worse than none. The rules, and how such a set is
measured: [skill-authoring.md](skill-authoring.md#one-flow-one-entry-skill).

## 4. Review and commit — you, not the agent

Nothing in this kit ever runs `git commit` or `git push`. The handoff is a
dirty working tree plus a summary and fact ledger; review the diff, then:

```bash
git add -A && git commit -m "feat: <skills>" && git push
```

CI runs the same validator the hooks ran locally, plus a real `npx skills`
consumer install of every skill.

## 5. Measure — against a real agent

A skill that validates has not yet been shown to work. The goal prompt ends
here, and so should every hand-built skill:

```bash
python3 scripts/live_evals.py holdout    # once per skill: a sealed routing set, kept outside the repo
make live                                # routing, then outcome, for every skill
python3 scripts/live_evals.py status     # what is measured, and what has gone stale
```

`route` says whether the skill gets loaded on the prompts it should and left alone
on the near-misses; `lift` says whether using it beats not having it. Both append
to `skills/<name>/evals/evidence.jsonl` — commit that with the skill. It needs a
logged-in `claude` CLI and spends quota, so it never runs in CI. Method, verdicts
and limits: [evals.md](evals.md).

## 6. Publish to skills.sh

```
/publish-repo            # or /publish-repo --dry-run for a readiness report
```

It gates on the validator, discoverability, current evidence
(`make release-check`), with a brain on `brainkit targets skills --check`
(nothing private in what is about to be pushed — it cannot see commits already
on the remote, so run it before every push while the repository is private),
and your explicit confirmation of the manual blockers (full-history secret
scan, personal-file review). Then it
flips visibility, enables protections, cuts a `gh skill publish` release, and
verifies with a consumer-style install. The skills.sh page appears after the
first real (non-CI) `npx skills add <owner>/<repo>` install seeds telemetry.

## 7. Keep it current

The brain keeps developing its target. Each morning, when a note the public may
see has changed — that is, after you opened new research — brainkit has your
agent CLI plan the repository's update:

```bash
brainkit --workspace <name> targets                  # is the repository behind the brain?
brainkit --workspace <name> proposals list           # plans waiting for you
brainkit --workspace <name> proposals apply <job>    # have an approved plan carried out
```

`update = "plan"` (the default) proposes and changes nothing. `update = "apply"`
keeps one rolling pull request on `brainkit/skills`, delivered only after the
repository's own `make check` passed on it. brainkit cannot run the live evals,
so an update arrives unmeasured — gate it like any other edit:

```bash
git merge --no-commit --no-ff origin/brainkit/skills    # the update, uncommitted, on top of main
python3 scripts/live_evals.py compare --skill <skill>   # committed version vs this change
# ACCEPT -> commit the merge.   Anything else -> git merge --abort
```

By hand, the same rule: `/evolve-skill <skill>` when one misbehaves — the failure
becomes a test case, and an edit is kept only if it measurably beats the
committed version. New research → ingest, open, and `/skill-from-research`
again. Choices that only you can make, such as which of two pictures is better →
`/quick-picks <name>`, at any point. A one-off skill from an idea → `/add-skill <name or idea>`. The
workspace's own `README.md` has every command, written for that project.

## Giving an existing repository a brain

Any skills repository — skillskit itself included — gets the same brain without
a file in it changing (only the gitignored `.local/BRAIN.md` is added):

```bash
python3 <skillskit>/skills/create-skill-repo/scripts/attach_brain.py ~/skills/<name> \
    [--brainkit "uv run --directory <checkout> brainkit"] [--no-timer]
```

It runs `brainkit setup <name> --repo <path>` and declares the repository as the
target `skills`. It is safe to repeat, and it is how a brain step that failed
during scaffolding is finished. A workspace that already exists under the
folder's name is used only if the repository is already linked to it, or you
name it with `--name`: a folder name is not an identity, and another project's
brain is refused before anything is mapped into it. Then move the research in
(`brainkit --workspace <name> ingest <run>` for each pack that was in `.local/`),
open what the skills may use, and check the boundary before the next push:
`brainkit --workspace <name> targets skills --check`.

## Rules the kit enforces everywhere

- **Eval-first**: trigger evals exist before any skill body.
- **Measured, not assumed**: routing and outcome are run against a real agent and
  recorded against the exact content tested; edits to an existing skill pass a gate.
- **Verify-before-encode**: pack claims are checked against their archived
  sources; drift-prone facts are version-gated.
- **Private context stays private**: research, notes and sessions live in the
  brain or in `.local/`; the owner opens research run by run; a fact enters a
  skill only as cleaned text with its public source.
- **Owner-only git**: agents leave the working tree for your review, always.
- **Single purpose per skill**: descriptions stay disjoint; "and" means split.
