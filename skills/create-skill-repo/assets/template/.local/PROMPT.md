/goal Build production-quality Agent Skills in this repository until everything under Done holds, or the Stop rule applies. Work autonomously. NEVER run git commit or git push, never publish: every change stays in the working tree for review.

Idea / scope: {{IDEA}}

Sources: read ALL of `.local/` recursively first - my research and context for this idea go there. If it has BRAIN.md, this project has a private brain: start there and obey it.

Method - read docs/skill-authoring.md and docs/evals.md first, they are the rules:
1. Research beyond the sources: current facts, official docs, prior art. Verify every load-bearing claim against primary sources; it goes into a skill's references/ with its public source - never a brain or `.local/` path, never a copied note.
2. Split the idea into single-purpose skills ("and" in a description means split). A skill earns its place by a better result, or the same result from a one-line request. If they are the steps of ONE job (each feeds the next), plan an entry skill that runs them in order. No routers.
3. Have /advise-max attack the split and the contested facts (APIs, schemas, security claims) BEFORE any body is written, and all drafts together BEFORE step 5. It sees only the text you give it: nothing from `.local/` or the brain. Fix each finding or reject it with evidence.
4. Per skill: sources first, then eval-first via the bundled add-skill: evals/evals.json (prompts as short as I would type, deterministic `checks`) BEFORE the SKILL.md body; then its README catalog row, CHANGELOG.md line and skills.sh.json grouping; then `make check` (a missing icon can wait for step 6).
5. Measure each skill on a real agent: `python3 scripts/live_evals.py holdout`, then `route`, then `lift` (`--skill <name>`). One description rewrite per failing route. What HURTS or passes as well without it: fix it, or move it to `.local/dropped/`. Measure again after an edit, never unchanged content for a better verdict. Never open the holdout.
6. README LAST, by docs/readme-standard.md: icon, demo with its source, /deslop within the limits it sets. Put your best icon candidate in place and show me the others; the final pick is mine, so do not wait for it. Then `make check` again.
A skill named here or there that is not installed: say so and go on without it.

Done - only this list decides. Its judge sees nothing but this conversation, so run these commands last and let your LAST message show their output and say how every other line was met:
- `make check` exits 0; each warning left has a reason
- `python3 scripts/live_evals.py status` says ok for every skill
- `git log -1 --oneline` is the commit you started from; `git status -sb -uall` lists what changed
- each /advise-max finding, with its fix or the evidence against it
- a one-flow set has a measured entry skill, first in the README, or you say why not
- README meets that standard; no placeholder left
- nothing from `.local/` is in the repo; with a brain, BRAIN.md's check passes too

Stop - park an item when its check still fails after three different fixes, or it needs quota, a login or something only I can give, and go on with the rest. Stop when only parked items are open, or after 40 turns: show for each what failed and what it needs.
