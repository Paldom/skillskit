<p align="center">
  <img src="assets/icon.svg" alt="skillskit icon" width="128"/>
</p>

# skillskit

**Turn research into agent skills that are measured before they ship: evals
first, one gate, installable in 70+ agents through skills.sh.**

[![CI](https://github.com/Paldom/skillskit/actions/workflows/ci.yml/badge.svg)](https://github.com/Paldom/skillskit/actions/workflows/ci.yml)
![License](https://img.shields.io/badge/license-MIT-green)
[![skills.sh](https://skills.sh/b/Paldom/skillskit)](https://skills.sh/Paldom/skillskit)

<p align="center">
  <img src="assets/how-it-works.png" alt="A research pack becomes a measured, installable skill: claims are verified, trigger evals are written before the skill body, each skill has one purpose, make check gates it, and the repository is published to skills.sh" width="100%">
</p>

skillskit is for people who write Agent Skills and want proof that a skill is
loaded when it should be and beats having no skill. It gives you eight skills:
they scaffold the repository, write trigger evals before the skill body,
validate every `SKILL.md`, and publish deliberately.

## What you get

- 🎯 **Skills that load when they should.** Trigger evals are written before
  the skill body, and routing is scored on every `make check`.
- 📈 **Proof a skill beats no skill.** `make live` runs each skill against a
  real agent and records the result against the exact content tested.
- 🔎 **Claims you can trace.** A research pack is verified claim by claim
  against its archived sources before anything becomes a skill.
- 🚦 **One gate, everywhere.** The same `make check` runs in hooks, locally and
  in CI: validator, lint, routing evals, self-tests.
- 📦 **Installable in 70+ agents.** Published deliberately to skills.sh with
  `/publish-repo`; nothing is committed or pushed for you.

## Quick start

Install with the [skills CLI](https://skills.sh) — auto-detects 70+ agents
(Claude Code, Codex, Cursor, Copilot, pi, …):

```bash
npx skills add Paldom/skillskit                  # all detected agents
npx skills add Paldom/skillskit -a codex -a pi   # or target specific agents
```

Or with the [GitHub CLI](https://cli.github.com/manual/gh_skill_install) (≥ 2.90):

```bash
gh skill install Paldom/skillskit
```

Or as a Claude Code plugin:

```
/plugin marketplace add Paldom/skillskit
/plugin install skillskit@skillskit
```

Then drop your research into a folder and say **"turn this research pack into a
skill"** — or invoke any skill directly with `/<skill-name>`.

Working inside this checkout? Codex and other Agent-Skills-standard agents
discover the same eight skills via the repo's `.agents/skills/` — no install
needed.

## Demo

![A Claude Code session: the user asks to turn a research pack into a skill, the skill-from-research skill loads, make check reports rank-1 accuracy 33 of 36 and zero errors, and the work stays uncommitted for review](docs/demo/demo.gif)

<sub>Illustrative session, compiled from <a href="docs/demo/demo.json">docs/demo/demo.json</a>: nothing was executed; the output lines are this repository's real <code>make check</code> output, shortened.</sub>

## Skills

| Skill | Description |
| --- | --- |
| [skillskit](skills/skillskit/) | **Start here.** `/skillskit <idea or repo>` drives the whole flow: it reads where the project stands from the files on disk, runs the next step with the skill that owns it, checks that step's gate, and stops wherever the next move is yours — the commit, opening research, publishing. |
| [skill-from-research](skills/skill-from-research/) | Turns a research pack (reports, notes, transcripts) into installable skills — inventories the pack and holds a researchkit run to its contract, verifies each cited claim against its archived source, authors each skill eval-first. Reads a brainkit workspace's packs when given one. |
| [create-skill-repo](skills/create-skill-repo/) | Scaffolds a complete skills project — the GitHub repository (OSS hygiene, CI with a skills.sh consumer job, validator, live-eval harness, hooks, manifests, a goal prompt) and, with brainkit, a private brain beside it that holds the research and keeps the repository current. The scaffold stays uncommitted for your review. |
| [add-skill](skills/add-skill/) | Authors or improves a single skill in any repository via the eval-first workflow — trigger evals before the body, validated before done, then measured against a real agent: does it get loaded, and does it beat no skill. |
| [quick-picks](skills/quick-picks/) | *Optional.* When only you can decide — which of two pictures, what tone, which findings matter — it asks on a page for computer or phone, one tap per card, and turns your answers into rules for the skill. |
| [publish-repo](skills/publish-repo/) | Publishes a skills repository to skills.sh deliberately — pre-flight gates, visibility flip, protections, a versioned `gh skill` release, and consumer-style verification. |
| [evolve-skill](skills/evolve-skill/) | Improves an existing skill from a reproduced failure — one small edit, measured against the committed version side by side, accepted or rejected by a gate that never commits. |
| [upgrade-repo](skills/upgrade-repo/) | Carries later skillskit improvements back into a repo scaffolded by an older version — refreshes the validator, eval runner, hooks and docs, and reports the customized files to merge by hand. |

## How it works

Evals come before the skill body, so a skill is written to pass a test that
already exists. `make check` is the one gate (validator, lint, routing evals,
self-tests); hooks and CI run the same gate. Nothing is committed for you.

## The flow

One command walks it: `/skillskit <idea>` in an empty folder, or `/skillskit` in
a skills repository, reads where the project stands and runs the next step —
and stops wherever the move is yours. The steps, each also usable on its own:

1. **Create** — `/create-skill-repo <name> <idea>`: the skills repository, with
   a `/goal` prompt in its gitignored `.local/`, and — when
   [brainkit](https://github.com/Paldom/brainkit) is available — a private brain
   beside it (`brainkit setup`), with the repository declared as its target.
2. **Research** — into the brain, not into the repo:
   `researchkit "<topic>" --brain <name>`, or `brainkit ingest <run>` for a pack
   you have; then you say which runs the skills may be built from. Everything in
   a brain is private until then. (No brainkit: the gitignored `.local/`.) See
   [what makes a good pack](skills/skill-from-research/references/research-pack.md).
3. **Distill** — paste `.local/PROMPT.md` into a session in the repository, or
   `/skill-from-research <pack>`: the pack is inventoried, held to researchkit's
   contract, and verified claim by claim against its archived sources; each
   finding becomes an eval-first, single-purpose skill. Skills that are the
   steps of one job also get an **entry skill** that runs them in order, so
   their user has one thing to ask for
   ([how](docs/skill-authoring.md#one-flow-one-entry-skill)).
4. **Review** — everything stays uncommitted in your working tree; you review,
   commit, and push.
5. **Measure** — `make live` runs each skill against a real agent and records the
   result against the exact content tested: is it loaded on the prompts it should
   be, and is the outcome better than with no skill. Method and limits:
   [docs/evals.md](docs/evals.md).
6. **Ship** — `/publish-repo` walks the deliberate path to the skills.sh
   catalogue: gates, evidence, visibility, protections, release, verification.
7. **Keep current** — the brain keeps developing its target: each morning, when
   research you opened has changed, brainkit plans the repository's update (or,
   in apply mode, opens a rolling pull request that already passed `make check`).
   By hand, `/evolve-skill <name>` when a skill misbehaves. Either way the
   failure becomes a test case, and an edit is kept only if it measurably beats
   the committed version.

Full walkthrough: [docs/guide.md](docs/guide.md).

## Choose by eye (optional)

Some choices in a skill have no right answer a test could find. Type
`/quick-picks <skill>` whenever you want to make them yourself:

![Four phone screens, light and dark: two cards with two pictures and a Pick button each, a finding rated from not relevant to very relevant with a comment, and the last page with the rules](assets/quick-picks.png)

- **Two pictures, one tap.** Or a finding to rate, or texts. Tap a picture to
  see both large on the same spot.
- **A comment on any card**, typed or spoken.
- **On your phone:** say so and scan the code. The page stays on your own Wi-Fi, but it is
  not encrypted.
- **Your answers become rules** in the skill. Each option shows its rule on the
  last page, where you can reword it or leave it out.

A pick is your decision, not a measurement: the skill's changes are labelled
that way. For a skill that already works, the old and new version still run side by
side, to see whether any test case got worse.

## Works with researchkit and brainkit

```mermaid
flowchart LR
    T(["💡 any topic"]) --> RK["🔍 <b>researchkit</b><br/>12 AI search providers in parallel:<br/>one cited report + archived sources"]
    RK -- "one-shot:<br/>teach every agent" --> SK["⚡ <b>skillskit</b><br/>research pack in, validated skill out —<br/>installable in 70+ agents via skills.sh"]
    RK -- "compounding:<br/>grow a memory" --> BK["🧠 <b>brainkit</b><br/>portable hybrid brain (OKF wiki + retrieval ladder),<br/>cited answers for agents and harnesses"]
    classDef here stroke:#f97316,stroke-width:3px;
    class SK here
```

Three tools, each useful alone:
[researchkit](https://github.com/Paldom/researchkit) digs (many AI search
providers in parallel, one cited report), [brainkit](https://github.com/Paldom/brainkit)
remembers (a private, cited brain that keeps the repository current), and
**skillskit** packages what you learned as skills.

**The one-shot path.** [researchkit](https://github.com/Paldom/researchkit) does the digging; skillskit turns the pack into a skill you install once and reuse in every agent. Prefer compounding memory over a packaged skill? Grow a brain with [brainkit](https://github.com/Paldom/brainkit).

```
research pack ──▶ /skill-from-research ──▶ validated skills ──▶ /publish-repo ──▶ skills.sh
                        │
                        └─▶ /create-skill-repo (when a new repo is needed)
```

## Limits

- **`make check` proves shape and routing, not quality.** Routing evals score
  prompts against descriptions; only `make live` runs a real agent.
- **`make live` needs a logged-in `claude` CLI and spends quota**, so it never
  runs in CI. `make release-check` refuses a release without current, passing
  live evidence.
- **Publishing is yours to start.** `/publish-repo` and `/evolve-skill` run only
  when you type them.
- **Without a research pack, use a different skill:** `/add-skill` authors from
  an idea; `/skill-from-research` needs a pack.

## Repository structure

```
skills/                        # the eight distributed skills (this is what installs)
  create-skill-repo/assets/template/   # the complete repo scaffold, shipped inside the skill
docs/                          # flow guide, authoring rulebook, eval methodology, deploying
scripts/                       # validator and lexical evals (hooks, CI); live_evals.py (real agent, local)
.claude/                       # dogfood: hooks that validate every SKILL.md write here
.claude-plugin/                # plugin + marketplace manifests
skills.sh.json                 # skills.sh repo-page groupings
```

## Working on this repo with an agent

This repo is agent-native and dogfoods its own rules: canonical agent
instructions live in [AGENTS.md](AGENTS.md) (CLAUDE.md imports it), hooks
validate every `SKILL.md` on write, `make check` runs the full validator, and CI
enforces the same gate plus a real `npx skills` consumer install on every PR.

## Contributing

Contributions welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) for the
skill-proposal process and the eval-first authoring workflow. Please note the
[Code of Conduct](CODE_OF_CONDUCT.md).

## Support

Questions, ideas, or something not working? Start with [SUPPORT.md](SUPPORT.md) —
bugs and skill proposals have [issue templates](../../issues/new/choose), and
security concerns go through [SECURITY.md](SECURITY.md) (never a public issue).

## License

[MIT](LICENSE) © 2026 Domonkos PAL
