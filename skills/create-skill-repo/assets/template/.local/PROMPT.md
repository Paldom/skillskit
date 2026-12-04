/goal Build production-quality Agent Skills in this repository until `make check` passes with zero errors and every skill meets the Definition of Done. Work autonomously; use the bundled add-skill skill for each skill. NEVER run git commit or git push - leave every change in the working tree for me to review and commit.

Idea / scope: {{IDEA}}

Method:
1. Read ALL of `.local/` recursively first. If it has BRAIN.md, start there and obey it: it has the only commands for the project's private brain. If the brain has nothing open for this repo, STOP and ask me - do not go on from the web alone, do not open anything yourself. Then docs/skill-authoring.md + docs/evals.md.
2. Research beyond it: web-search current facts, official docs, prior art; verify every load-bearing claim against primary sources. Verified findings go into each skill's references/ with their public source - never a brain or `.local/` path, never a copied note.
3. Split the idea into single-purpose skills (one folder each under skills/; "and" in a description means split). Cross-validate the split and contested topics (APIs, schemas, security claims) with /cross BEFORE writing bodies.
4. Per skill, eval-first via add-skill: evals/evals.json (>=8 should-trigger, >=8 should-not-trigger, 3-5 quality cases with deterministic `checks`) BEFORE the SKILL.md body; then SKILL.md per docs/skill-authoring.md; then `make check`, fix everything.
5. /cross-validate each skill (concept, description, body) once evals + draft exist; fix or reject-with-evidence each finding. If /cross is unavailable, note that per skill.
6. Measure each skill on a real agent per docs/evals.md: `python3 scripts/live_evals.py holdout`, then `route`, then `lift` (`--skill <name>`). One description rewrite per failing route; fix or delete what HURTS or shows no effect. Never open the holdout, never rerun for a better verdict.
7. Deterministic steps in scripts/ via ${CLAUDE_SKILL_DIR}; long material in references/, each file named in the body.
8. After each skill: update the README catalog, CHANGELOG.md and its skills.sh.json grouping (one group each; one engaging line per group).
9. If the skills compose into a workflow, write docs/setup-prompt.md: a paste-ready /goal (max 4000 chars) that orders them, gates each skill and takes no git action. Fact-check its commands; link it from the README.
10. README LAST, per docs/readme-standard.md. Icon via /icon-brief -> /icon-draw -> /icon-critique (show me candidates; the pick is mine). Demo committed with its source (/tape-demo, or /walkthrough-storyboard + /walkthrough-record). Then /deslop on README PROSE ONLY - never code, commands, flags, paths, numbers, headings, table cells or step markers; never soften a claim, negation or limitation. Re-run `make check`.

Definition of Done:
- `make check` exits 0 (warnings triaged or fixed)
- every skill has evals and a single-line, disjoint description
- every skill measured: `python3 scripts/live_evals.py status` shows current route + lift evidence, or the summary says what is open and why
- every skill /cross-validated (findings dispositioned) or absence noted
- README catalog, CHANGELOG, skills.sh.json consistent; no placeholder tokens remain
- multi-skill repos ship docs/setup-prompt.md linked from the README
- README passes docs/readme-standard.md (icon, demo + source, skills-level examples, marked steps, deslopped prose)
- nothing private entered this repo (with a brain: the check in BRAIN.md passes, or the summary says why it could not run); zero git commits/pushes; the final summary lists exactly what changed
