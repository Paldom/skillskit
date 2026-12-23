# AGENTS.md

Canonical agent instructions for this repository — `CLAUDE.md` simply imports this
file, so every agent (Claude Code, Copilot, Cursor, Codex, …) reads the same rules.

Agent Skills repository — skills live in `skills/<name>/` (one purpose per skill),
distributed via the plugin manifest in `.claude-plugin/`.

## Commands

- Validate everything (the only gate): `make check` — validator (frontmatter,
  evals, security rules, manifests), `make lint` (ruff), `make evals` (trigger
  scoring), then the self-checks and the copy-sync check
- Validate one file: `python3 scripts/validate_skills.py --file skills/<name>/SKILL.md`
- Measure against a real agent (local only — needs a logged-in `claude`, spends
  quota, never runs in CI): `make live`; what is measured and still current:
  `python3 scripts/live_evals.py status`; the publish gate: `make release-check`
- Re-sync the duplicated copies after editing a source: `python3 scripts/check_sync.py --fix`
- Install the commit-time hooks once per clone: `make hooks`

## Non-negotiable conventions

- **Eval-first**: write `skills/<name>/evals/evals.json` before the SKILL.md body.
- **Measured, not assumed**: a skill is done when `scripts/live_evals.py` has
  recorded that it is loaded when it should be (`route`) and that it beats no skill
  (`lift`). An existing skill changes only through `compare` — reproduce the
  failure as a case, one kind of edit, keep it on `ACCEPT`. One exception: a choice
  the owner made in a `/quick-picks` round stays when `compare` finds no existing case worse,
  labelled "owner's choice, not measured". Never open the sealed
  holdout, never delete an eval case or an `evidence.jsonl` line to get a better
  verdict, never rerun a gate hoping for one.
- Frontmatter `description` is a **single line** (multi-line silently disables the
  skill), third person. Model-invoked skills add trigger phrasings and a "Not for …"
  exclusion; user-invoked ones (`disable-model-invocation: true`) are never routed,
  so they get one verb-first line and no trigger cases.
- `name` equals the folder name, kebab-case.
- SKILL.md bodies target 25–150 lines (< 500 is the hard ceiling); long material goes
  to `references/` (linked one level deep); deterministic steps go to `scripts/` with
  non-zero exit on failure.
- Files duplicated on purpose (the scaffold template, the `references/` rulebook
  copies) are listed in `scripts/check_sync.py`; edit the source, then `--fix`.
- Shipped Python is **stdlib-only** (skills run on other people's machines); ruff
  and pre-commit are dev tooling, pinned in `requirements-dev.txt`. A ruff finding
  is fixed at the line with a reason (`# noqa: S603` plus why), never by dropping
  the rule from `select` in `ruff.toml`.
- The validator scans skill content and bundled scripts for the patterns registry
  scanners flag (remote payloads, credential exfiltration, `shell=True`,
  instruction-override phrasing). Never suppress a security finding to get green —
  rewrite the instruction.
- **Changing anything under `skills/create-skill-repo/assets/template/` requires an
  entry in `skills/upgrade-repo/references/upgrade-log.md` in the same change** —
  with its Managed files and its Manual steps. Without one the improvement reaches
  newly scaffolded repos and silently skips every repo already generated.
- Skills that are the steps of one job get an **entry skill** over them
  (`docs/skill-authoring.md`, "One flow, one entry skill"): declared with
  `"orchestrates"` in its `evals.json`, steps never manual-only, measured
  against the steps without it. No router over skills that are alternatives.
- Every added/changed skill updates the README catalog table, `CHANGELOG.md`, and
  its `skills.sh.json` grouping.
- Publication to skills.sh happens ONLY via the bundled `/publish-repo` skill
  (slash-invoked, needs the owner's go-ahead) — never flip repo visibility ad hoc.
  Deployment model: docs/deploying.md.
- **Never run `git commit` or `git push`.** Leave every change in the working
  tree for the owner to review and commit. (The bash-guard hook additionally
  blocks `--no-verify` and force-pushes as a safety net; the server-side `main`
  ruleset is the real gate.)
- **Private context never enters this repo.** `.local/` is the gitignored
  personal area (only its README is committed) — read ALL of it recursively. If
  it holds `BRAIN.md`, the project's research is in a private brain: that note
  has the only commands to read it with, and they read as the public does. Never
  query the brain any other way, and when it returns nothing, ask the owner — do
  not widen the query. Never commit private material, never cite its paths or
  note ids.
- When brainkit or researchkit runs as `uv run --directory <checkout> …`, always
  name the workspace, the brain and the repository explicitly (`--workspace`,
  `--brain`, `--repo`, absolute paths): that form changes the working directory,
  so brainkit cannot see where it was called from and falls back to a `./brain`
  beside its own checkout — and `brainkit setup` would take that checkout for
  the project.

## Where things are

- Authoring rules: `docs/skill-authoring.md` · Eval methodology: `docs/evals.md`
- Live harness: `scripts/live_evals.py` (real agent; evidence in each skill's
  `evals/evidence.jsonl`, raw transcripts in the gitignored `.live-evals/`)
- README shape (enforced by `make check`): `docs/readme-standard.md`
- `.local/` is the gitignored personal working area (research packs, drafts) —
  read it when present, never commit its contents.
- Hooks: `.claude/hooks/` (SKILL.md write-time validation, bash guard) — wired in
  `.claude/settings.json`; changes to them get PR-level scrutiny.
- The `add-skill` skill (`skills/add-skill/`) walks the authoring
  workflow — prefer it over ad-hoc skill writing. The `publish-repo` skill
  (`skills/publish-repo/`) walks skills.sh deployment. The `upgrade-repo` skill
  (`skills/upgrade-repo/`) carries template changes into repos already generated.
  `create-skill-repo` also holds the brain step (`scripts/attach_brain.py`,
  `scripts/open_research.py`, `assets/workspace/`): what skillskit adds to a
  workspace `brainkit setup` made. Test it only with a temp `BRAINKIT_CONFIG_DIR`,
  `--brain-dir` under a temp folder and `--no-timer` — never against `~/brains`
  or this machine's timer.
  `quick-picks` (`skills/quick-picks/`) asks the owner to choose between results in
  the browser. After a change to its page run `make page` (local, needs a Chromium).
  The `evolve-skill` skill (`skills/evolve-skill/`) changes an existing skill
  behind the `compare` gate; its `scripts/live_evals.py` and `references/evals.md`
  are synced copies — edit `scripts/` and `docs/`, then `check_sync.py --fix`.
