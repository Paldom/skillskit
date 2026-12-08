/goal Build production-quality Agent Skills in this repository until `make check` passes and every skill meets the Definition of Done. Work autonomously. NEVER run git commit or git push - leave every change in the working tree for review.

Idea / scope: {{IDEA}}

Sources: read ALL of `.local/` recursively first - my research and context for this idea go there. If it has BRAIN.md, this project has a private brain: start there and obey it.

Method:
1. Sources first (above), then docs/skill-authoring.md + docs/evals.md.
2. Research beyond them: web-search current facts, official docs, prior art; verify every load-bearing claim against primary sources. Verified findings go into each skill's references/ with their public source - never a brain or `.local/` path, never a copied note.
3. Split the idea into single-purpose skills (one folder each under skills/; "and" in a description means split). A skill earns its place by a better result, or the same result from a one-line request. Cross-validate the split and contested topics (APIs, schemas, security claims) with /cross BEFORE writing bodies.
4. Per skill: sources first, then eval-first via the bundled add-skill: evals/evals.json (>=8 should-trigger, >=8 should-not-trigger, 3-5 quality cases, prompts as short as I would type, deterministic `checks`) BEFORE the SKILL.md body; then SKILL.md per docs/skill-authoring.md; then `make check`, fix everything.
5. /cross-validate each skill once evals + draft exist; fix or reject-with-evidence each finding.
6. Measure each skill on a real agent per docs/evals.md: `python3 scripts/live_evals.py holdout`, then `route`, then `lift` (`--skill <name>`). One description rewrite per failing route; fix or delete what HURTS or passes as well without it. Never open the holdout, never rerun for a better verdict.
7. Deterministic steps in scripts/ via ${CLAUDE_SKILL_DIR}; long material in references/, each file named in the body.
8. After each skill: update the README catalog, CHANGELOG.md and its skills.sh.json grouping (one group each; one engaging line per group).
9. If the skills are steps of ONE job (each feeds the next), add an entry skill running them in order ("One flow, one entry skill", docs/skill-authoring.md); drop it if the steps pass without it. No routers.
10. README LAST, per docs/readme-standard.md. Icon via /icon-brief -> /icon-draw -> /icon-critique (show me candidates; the pick is mine). Demo saved with its source (/tape-demo, or /walkthrough-storyboard + /walkthrough-record). Then /deslop on README PROSE ONLY - never code, commands, flags, paths, numbers, headings, table cells or step markers; never soften a claim, negation or limitation. Re-run `make check`.

Definition of Done:
- `make check` exits 0 (warnings triaged or fixed)
- every skill has evals and a single-line, disjoint description
- every skill measured: `python3 scripts/live_evals.py status` shows current route + lift evidence, or the summary says what is open and why
- every skill /cross-validated (findings dispositioned) or absence noted
- README catalog, CHANGELOG, skills.sh.json consistent; no placeholder tokens remain
- one-flow set: a measured entry skill, first in the README - or the summary says why
- README passes docs/readme-standard.md (icon, demo + source, deslopped prose)
- nothing private entered this repo (with a brain: BRAIN.md's check passes, or the summary says why it could not run); zero git commits/pushes; the summary lists exactly what changed
