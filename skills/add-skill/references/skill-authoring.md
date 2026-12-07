# Skill Authoring Guide

How to write skills that trigger reliably and actually change agent behavior.
Distilled from Anthropic's official guidance, the Agent Skills specification and
published measurements (late 2026). Rules here are starting points; what a skill
actually does is settled by measuring it — see `evals.md`.

**Contents:** [What earns a skill its place](#what-earns-a-skill-its-place) ·
[Anatomy](#anatomy) · [Frontmatter](#frontmatter) ·
[The description](#the-description-is-the-activation-api) ·
[Body structure](#body-structure) · [Progressive disclosure](#progressive-disclosure) ·
[Scripts vs prose](#scripts-vs-prose) · [Gotchas](#gotchas-silent-failure-modes) ·
[Anti-patterns](#anti-patterns)

## What earns a skill its place

Type the request the way you would want to type it — one line — and look at what
comes back. A skill is worth building when that falls short, for either reason:

- **The agent does not know how.** It gets the task wrong, or does it worse than
  someone who knows the subject. The skill carries the method.
- **The agent does not know your way.** It gets the task right, but only once you
  spell everything out: your conventions, the steps, the format, where the
  result goes. The skill carries that brief, so the one line gets what the long
  prompt got. The model is no smarter for it; the request is shorter and the
  rules are applied every time, by everyone. That is a result worth shipping.

It is not worth building when the one-line request already gets the result —
that is restating defaults (see [Anti-patterns](#anti-patterns)).

The same test decides how the skill is measured: its quality cases are written
as that one line, never as the brief (`evals.md`).

## Anatomy

A skill is a **folder**, not a markdown file:

```
skills/<name>/
├── SKILL.md          # required — frontmatter + instructions, < 500 lines
├── evals/evals.json  # required here — trigger/quality cases, written FIRST
│   └── evidence.jsonl  # what was measured against a real agent, and on which content
├── scripts/          # deterministic helpers; code never enters context, only output
├── references/       # long docs loaded on demand — link ONE level deep only
└── assets/           # output templates
```

## Frontmatter

Only `name` and `description` are required. Rules the validator enforces:

| Field | Rule | Why |
| --- | --- | --- |
| `name` | kebab-case `^[a-z0-9]+(-[a-z0-9]+)*$`, ≤ 64 chars, **equals folder name**, no "claude"/"anthropic" | drives discovery and the `/slash-command` |
| `description` | **one physical line**, ≤ 1024 chars, third person | multi-line block scalars (`|`, `>`) have failed to load in some runtimes/versions, break naive frontmatter parsers, and bloat the catalog — this repo requires one line |

Useful optional fields: `argument-hint` (slash-command placeholder),
`disable-model-invocation: true` (side-effect skills: deploy, release — slash-only),
`user-invocable: false` (background knowledge, hidden from the `/` menu),
`allowed-tools` (least privilege; treat as best-effort, not a security boundary),
`context: fork` + `agent` (run isolated in a subagent), `model` / `effort` (route
mechanical skills cheaper), `compatibility` (the spec's field for environment
requirements, ≤ 500 chars). Keep frontmatter under ~20 lines; nest extras under
`metadata:`. Portability is uneven: an unquoted `: ` in a value is rejected by one
runtime and silently dropped by another, and `allowed-tools` is honoured by few —
which is why the validator enforces a strict subset rather than "valid YAML". Reference bundled scripts/files via `${CLAUDE_SKILL_DIR}` (e.g.
`python3 "${CLAUDE_SKILL_DIR}/scripts/check.py"`) so paths resolve regardless of
the working directory or install location; `${CLAUDE_PROJECT_DIR}` for repo files.

## The description is the activation API

**First decide who invokes the skill — it changes every rule below.**

| Mode | Frontmatter | Who reaches it | What the description is for |
| --- | --- | --- | --- |
| **Model-invoked** (default) | *(nothing)* | the router, from the user's words | a router API: triggers, phrasings, exclusions |
| **User-invoked** | `disable-model-invocation: true` | the user typing `/name` | one line in a slash menu |

For a **user-invoked** skill nothing is ever routed, so trigger phrasings, negative
triggers and the 150–400 char floor are dead weight — write one verb-first line that
reads well in a `/` menu and stop. The most-installed community skill in the
ecosystem is exactly this: `grill-me` is *"A relentless interview to sharpen a plan
or design."*, 51 characters, and its whole body is one line delegating to an engine
skill. `make check` applies the router rules only to model-invoked skills, and
`make evals` skips user-invoked ones entirely (no router weighs them, so their
trigger cases have nothing to prove — their `quality` cases still do).

Everything from here to the end of this section is the **model-invoked** rule.

At session start the model sees **only** `name` + `description` (~30–100 tokens).
If the description doesn't match the user's words, the body might as well not exist.
Write it for an LM router, not a human. Formula:

> **[What it does] + [When to use it — realistic trigger phrasings] + [What it is NOT for]**

```yaml
description: Generates unit and integration tests for the current file. Use when the user asks to "write tests", "add test coverage", or "create a test file". Not for reviewing existing tests or fixing failing ones.
```

Rules of thumb (community-measured, directional):

- **150–400 chars** is the sweet spot; front-load trigger keywords in the first
  ~120 chars (long descriptions can be truncated in the router).
- 3–5 intent-verb synonyms (write/draft/create/generate) and the concrete **output
  type** — the single highest-leverage word against false positives.
- Quote terse real phrasings users actually type: "fix the build", "tests failing".
- **How pushy?** The guidance conflicts: Anthropic's own advice is to lean pushy
  because models under-trigger; others find pushy descriptions turn greedy and
  fire on tasks the skill cannot do. Do not pick a side — measure missed and false
  triggers separately (`evals.md`), fix what the numbers show, and stop after one
  good rewrite: further rounds have measured inside the noise.
- State *when to use it*, never *how it works*. A description that summarizes the
  steps gets followed as if it were the skill, and the body is skipped.
- Add a negative trigger (`Not for …`) with 2–3 short noun phrases when a sibling
  skill shares keywords. Needing more than ~5 exclusions means the scope is too
  broad — split the skill.
- Skills that duplicate Claude's native competence (git commits, generic "code
  review") fail to trigger ~half the time; skills for novel domains trigger
  near-perfectly. Encode what the model *gets wrong*, not what it already knows.

### The alias-over-engine pattern

When one capability wants both a memorable command *and* reuse by other skills,
split it in two rather than compromising:

- **the engine** — model-invoked, holds all the substance, routed normally, and
  callable by name from any other skill;
- **the alias** — user-invoked, a few lines, whose body just invokes the engine.

The user gets a verb they remember; the engine stays a single source of truth that
other skills compose with; and the two are validated under the rules that actually
apply to each. This is how `grill-me` (alias, 1 line of body) and `grilling`
(engine, 25 lines) are built. Do not duplicate the engine's content into the
alias — the point is that there is one copy.

## Body structure

**Target 25–150 lines; 500 is the hard ceiling, not the goal.** The most-installed
skills in the ecosystem are short: `grilling` 25 lines, `web-design-guidelines` 39,
`frontend-design` 51. Length past that belongs in `references/`, where it loads only
when the body asks for it.

Recommended order — aggressive H2/H3 structure, no long prose walls:

1. Purpose (one paragraph)
2. When to use / **when NOT to use** (anti-triggers — the highest-leverage section
   most authors skip)
3. Numbered workflow with concrete commands
4. Output spec (what done looks like)
5. Failure modes & gotchas (the highest-signal content — grown from real failures)
6. Pointers to `references/` and `scripts/`

Write instructions as imperatives to the agent. Move volatile, time-sensitive facts
out of the body (they decay). Support `$ARGUMENTS` if the skill takes slash args.

## Progressive disclosure

Three tiers: (1) name+description always resident; (2) body loads on invocation —
keep **under 500 lines**; (3) `references/` read only when the body directs, and
`scripts/` executed via Bash so their source never enters context. Link references
**one level deep only** — reference-to-reference chains get partially read. Give any
reference over 100 lines a table of contents so a partial read reveals its scope.
**Name every bundled file in the body, and say when to open it**: agents do not
prefetch, and in one test a linked reference was read in 16 of 16 runs while an
unmentioned one was read in 0 of 4. `make check` errors on a named file that is
missing and warns on a shipped one nothing names.
After context compaction each skill gets at most ~5k tokens re-attached — oversized
bodies get truncated mid-instruction.

## Scripts vs prose

Prose for judgment; **scripts for anything deterministic or fragile** (validation,
parsing, scaffolding, API calls). Scripts must exit non-zero on failure and print
machine-readable errors — that's what lets the agent self-correct. Pin every
downloaded dependency; a skill that runs `uvx`/`npx` unpinned is a supply-chain hole.

## Gotchas (silent failure modes)

1. **Multi-line description** (`description: >` / `|`, often introduced by a
   Markdown formatter) → has silently failed to load in some runtimes/versions and
   breaks naive Agent Skills parsers. Single line, always.
2. Missing opening `---` on line 1, or a missing closing `---` → frontmatter parsed
   as body (or body parsed as YAML). No error is shown.
3. Tabs, unquoted colons, angle brackets in frontmatter break parsing.
4. `name` ≠ folder name → discovery and `/name` break.
5. Trigger theft: two skills with overlapping descriptions — one silently wins.
   Make descriptions disjoint or add a router skill; `pdf-extract` + `pdf-create`,
   never `pdf` + `pdf-tools`.
6. Model upgrades shift trigger behavior — re-run trigger evals after each release.
7. Headless behaviour changes between harness versions: older Claude Code did not
   auto-trigger skills under `claude -p`, current versions do. Never assume either —
   the live harness proves its detector on a known load before every batch.
8. An `allowed-tools` empty list means deny-all; a missing field inherits everything.

## Anti-patterns

- **Persona skills** ("you are a world-class engineer") — prompt sludge; delete.
- Mega-skills covering a whole domain — 2–3 focused skills beat one comprehensive
  one, measurably.
- Restating what a one-line request already gets — zero delta, pure context tax.
- LLM-generated context files shipped unreviewed — measured to *hurt* success.
- A skill written in one pass and never run against an agent — as a class these
  scored below having no skill at all. Measure it against a no-skill baseline.
- "Improving" a working skill with no failing case to aim at — unguided rewrites
  drift toward what the model would have written anyway and drop the expert
  detail that was the point. Reproduce the failure first (`evals.md`).
- More than ~10 skills installed without a pruning audit — the shared description
  budget silently drops the rest.

**A good skill is a scar, not a resume**: it encodes the fix for a specific,
repeatable failure you have actually observed — the agent getting it wrong, or
the brief you had to type out again to get it right.
