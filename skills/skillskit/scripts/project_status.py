#!/usr/bin/env python3
"""Where a skills project stands, read from the files on disk, and the next step.

Usage:
    project_status.py [REPO]     (default: the current directory)
    project_status.py --self-test

Prints one line per gate (`ok`, `OPEN` = a step to run, `STOP` = the owner's
move) and a last line `NEXT: …` for the first gate that is not ok. It writes
nothing. It asks Git what is committed, and only once the owner has committed
the scaffold does it run the repository's own gate and evidence report.
Exit 0 when it could read the project (whatever its state), 2 on a usage error.
Stdlib only.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

NEXT = {
    "repo": "step 1 - there is no skills repository here. Confirm the name and the idea with "
    "the owner, then create it (skill `create-skill-repo`)",
    "foreign": "STOP - this has skills/ but not this kit's tooling. Ask the owner whether to "
    "adopt it; do not scaffold over it",
    "tool": "STOP - a program this needs is not installed (named above). Installing it is "
    "the owner's; nothing can be checked until then",
    "git": "STOP - this folder is not the top of a Git repository of its own. How it is "
    "versioned is the owner's decision; nothing is changed before that",
    "scaffold": "STOP - the scaffold is not committed. The owner reviews it, commits and "
    "pushes; then run this again",
    "tooling": "step 2 - the tooling predates live evals: bring it up to date (skill "
    "`upgrade-repo`; its changes stay in the working tree for review - do not ask first)",
    "skills": "step 3 - no skill yet: build from the research in `.local/` (skill "
    "`skill-from-research`), or one skill from an idea (skill `add-skill`). A whole set is a "
    "session of its own: the owner pastes `.local/PROMPT.md`",
    "brain": "step 3 - no skill yet, and the research is in a private brain. Only READ it, "
    "with the query commands in `.local/BRAIN.md`; never open, label or list anything. If it "
    "returns research, build from it (skill `skill-from-research`). If it returns nothing, "
    "STOP: opening research is the owner's",
    "uncommitted": "STOP - the repository's tooling (Makefile, scripts/) has changes that are "
    "not committed. The owner reviews and commits them before anything runs them",
    "declared": "step 4 - an entry skill declares steps it cannot run: fix its `orchestrates` "
    "list (skill `add-skill`)",
    "check": "step 4 - the gate fails: fix what it reports (skill `add-skill`), nothing else",
    "harness": "step 2 - the live-eval harness did not report (too old, or broken): bring the "
    "tooling up to date (skill `upgrade-repo`). Measure nothing with it as it is",
    "evidence": "step 5 - measure the skills listed as unmeasured or changed, and only those: "
    "`python3 scripts/live_evals.py holdout`, then `route` and `lift` with `--skill <name>`. "
    "Say what will run first (it costs quota); never repeat a measurement that has a verdict",
    "verdict": "STOP - a skill has evidence that does not pass. Improving it is the owner's "
    "to start: they type `/evolve-skill <name>`. Do not measure anything again",
    "tree": "STOP - there are changes the owner has not committed or pushed: they review, "
    "commit and push",
    "done": "STOP - everything is measured, committed and pushed. Publishing is the owner's "
    "to start: they type `/publish-repo`",
}


def run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess:
    # Fixed argv lists (git, make, this interpreter on the repo's own scripts), never a shell.
    try:
        return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)
    except OSError as exc:  # git or make is not installed: a failed gate, not a crash
        return subprocess.CompletedProcess(cmd, 127, "", str(exc))


def gates(repo: Path) -> list[tuple[str, str, str]]:
    """(gate, state, detail) in flow order, ending at the first gate that is not ok."""
    if not (repo / "skills").is_dir():
        return [("repo", "OPEN", f"no skills/ in {repo}")]
    if not (repo / "scripts" / "validate_skills.py").is_file():
        return [("foreign", "STOP", "skills/ without scripts/validate_skills.py")]
    rows = [("repo", "ok", str(repo))]
    top = run(["git", "rev-parse", "--show-toplevel"], repo)
    if top.returncode == 127:
        return [*rows, ("tool", "STOP", "git: " + top.stderr)]
    if top.returncode != 0 or Path(top.stdout.strip()).resolve() != repo:
        return [*rows, ("git", "STOP", "not the top of a Git repository")]
    if run(["git", "cat-file", "-e", "HEAD:scripts/validate_skills.py"], repo).returncode != 0:
        return [*rows, ("scaffold", "STOP", "scripts/validate_skills.py is not in a commit")]
    rows.append(("scaffold", "ok", "committed"))
    # Tooling runs only as the owner committed it: an upgrade is reviewed first.
    # Checked before anything else looks at it - a deleted harness is a change too.
    tooling = ["Makefile", "GNUmakefile", "makefile", "scripts"]
    edited = run(["git", "status", "--porcelain", "--untracked-files=all", "--", *tooling], repo)
    if edited.returncode != 0 or edited.stdout.strip():
        count = len(edited.stdout.strip().splitlines())
        return [*rows, ("uncommitted", "STOP", f"{count} changed path(s) under Makefile, scripts/")]
    if not (repo / "scripts" / "live_evals.py").is_file():
        return [*rows, ("tooling", "OPEN", "scripts/live_evals.py is missing")]
    rows.append(("tooling", "ok", "live-eval harness present"))
    names = sorted(p.parent.name for p in (repo / "skills").glob("*/SKILL.md"))
    if not names:
        brain = (repo / ".local" / "BRAIN.md").is_file()
        return [*rows, ("brain" if brain else "skills", "OPEN", "no skill under skills/")]
    rows.append(("skills", "ok", ", ".join(names)))
    gate = ["make", "-s", "-f", "Makefile", "check"] if (repo / "Makefile").is_file() else None
    check = run(gate or [sys.executable, "scripts/validate_skills.py"], repo)
    if gate and check.returncode == 127 and not check.stdout:
        return [*rows, ("tool", "STOP", "make: " + check.stderr[:200])]
    if check.returncode != 0:
        tail = " | ".join((check.stdout + check.stderr).strip().splitlines()[-3:])
        return [*rows, ("check", "OPEN", f"exit {check.returncode}: {tail}"[:600])]
    rows.append(("check", "ok", "make check" if gate else "validator"))
    status = run([sys.executable, "scripts/live_evals.py", "status"], repo)
    # One `ok`/`OPEN` line per skill, details indented under an OPEN one. Only causes
    # known to mean "not measured on this content" are measured; a broken
    # declaration is fixed; anything else - a failing verdict, or a line this
    # script does not know - is the owner's, never a reason to measure again.
    remeasure_when = (
        "never measured", "changed since", "days ago", "future date", "tuning set",
        "used too often", "below the defaults", "fewer than", "only measured",
        "only the whole set",
    )  # fmt: skip
    seen: set[str] = set()
    name = ""
    remeasure, declared, failed = [], [], []
    for line in [*status.stdout.splitlines(), ""]:
        if name and not line.startswith("   "):
            if not any(row.startswith(f"{name}: ") for row in remeasure + declared + failed):
                failed.append(f"{name}: open, with no reason this script can read")
            name = ""
        if line.startswith(("ok ", "OPEN")) and len(line.split()) > 1:
            seen.add(line.split()[1])
            name = line.split()[1] if line.startswith("OPEN") else ""
        elif name and "- " in line:
            detail = line.split("- ", 1)[1].strip()
            if detail.startswith("entry skill:"):
                declared.append(f"{name}: {detail}")
            elif any(k in detail for k in remeasure_when):
                remeasure.append(f"{name}: {detail}")
            else:
                failed.append(f"{name}: {detail}")
    if not set(names) <= seen:
        tail = " | ".join((status.stdout + status.stderr).strip().splitlines()[-2:])
        missing = ", ".join(sorted(set(names) - seen))
        said = f"no result for {missing} (exit {status.returncode}): {tail}"
        return [*rows, ("harness", "OPEN", said[:600])]
    if failed:
        return [*rows, ("verdict", "STOP", "; ".join(failed)[:900])]
    if declared:
        return [*rows, ("declared", "OPEN", "; ".join(declared)[:900])]
    if remeasure:
        return [*rows, ("evidence", "OPEN", "; ".join(remeasure)[:900])]
    rows.append(("evidence", "ok", "every skill has current, passing evidence"))
    dirty = run(["git", "status", "--porcelain", "--branch"], repo)
    lines = dirty.stdout.strip().splitlines()
    changed = [ln for ln in lines if not ln.startswith("##")]
    head = next((ln for ln in lines if ln.startswith("##")), "## ")
    unpushed = "..." not in head or "[ahead " in head or "[gone]" in head
    if dirty.returncode != 0 or changed or unpushed:
        why = f"{len(changed)} uncommitted path(s)" + (", branch not pushed" if unpushed else "")
        return [*rows, ("tree", "STOP", why)]
    return [*rows, ("tree", "ok", "committed and pushed")]


def report(repo: Path) -> str:
    rows = gates(repo)
    gate, state, _ = rows[-1]
    out = [f"{state:5} {gate:9} {detail}" for gate, state, detail in rows]
    return "\n".join([*out, f"NEXT: {NEXT['done' if state == 'ok' else gate]}"])


def self_test() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp).resolve()
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
        harness = repo / "scripts" / "live_evals.py"
        validator = repo / "scripts" / "validate_skills.py"

        def committed(path: Path | None = None, text: str = "") -> str:
            """The report once `text` is in `path` and everything is committed."""
            if path is not None:
                path.write_text(text)
            run([*git, "add", "-A"], repo)
            run([*git, "commit", "-q", "-m", "x"], repo)
            return report(repo)

        assert "NEXT: step 1" in report(repo)
        (repo / "skills").mkdir()
        assert "NEXT: STOP - this has skills/ but not" in report(repo)
        (repo / "scripts").mkdir()
        validator.write_text("print('OK')\n")
        assert "NEXT: STOP - this folder is not the top of a Git repository" in report(repo)
        run(["git", "init", "-q", "."], repo)
        run(["git", "add", "-A"], repo)  # staged is not committed
        assert "NEXT: STOP - the scaffold is not committed" in report(repo), report(repo)
        (repo / ".gitignore").write_text(".local/\n")
        assert "NEXT: step 2" in committed(), report(repo)
        unmeasured = "print('OPEN demo')\nprint('       - never measured (lift)')\n"
        harness.write_text(unmeasured)
        assert "NEXT: STOP - the repository's tooling" in report(repo), "an upgrade is reviewed"
        assert "NEXT: step 3 - no skill yet: build from the research in `.local/`" in committed()
        (repo / ".local").mkdir()
        (repo / ".local" / "BRAIN.md").write_text("x")
        assert "Only READ it" in report(repo) and "STOP: opening research" in report(repo)
        (repo / "skills" / "demo").mkdir()
        (repo / "skills" / "demo" / "SKILL.md").write_text("x")
        said = report(repo)
        assert "NEXT: step 5" in said and "demo: never measured (lift)" in said, said
        # A failing verdict beside something unmeasured: the failure decides, nothing reruns.
        hurts = "print('OPEN demo')\nprint('       - lift: verdict is HURTS, not HELPS')\n"
        said = committed(harness, hurts + "print('       - never measured (route)')\n")
        assert "NEXT: STOP - a skill has evidence that does not pass" in said, said
        # A detail this script does not know is the owner's too, never a rerun.
        said = committed(harness, "print('OPEN demo')\nprint('       - lift: something new')\n")
        assert "NEXT: STOP - a skill has evidence" in said, said
        bare = "print('OPEN demo')\nprint('       - lift: only the whole set was measured')\n"
        assert "NEXT: step 5" in committed(harness, bare), "measured the wrong way is unmeasured"
        assert "no reason this script can read" in committed(harness, "print('OPEN demo')\n")
        harness.unlink()
        assert "NEXT: STOP - the repository's tooling" in report(repo), "a deleted harness too"
        said = committed(harness, "print('OPEN demo')\nprint('       - entry skill: declares x')\n")
        assert "NEXT: step 4 - an entry skill declares" in said, said
        # A harness that says nothing, or fails, is a tooling problem - not "all measured".
        assert "NEXT: step 2 - the live-eval harness did not report" in committed(harness, "pass\n")
        assert "did not report" in committed(harness, "import sys\nsys.exit(2)\n")
        assert "branch not pushed" in committed(harness, "print('ok   demo')\n")
        (repo / "README.md").write_text("x")
        assert "NEXT: STOP - there are changes the owner has not committed" in report(repo)
        assert "NEXT: step 4 - the gate fails" in committed(validator, "import sys\nsys.exit(1)\n")
    print("OK: self-test passed")


def main() -> int:
    args = sys.argv[1:]
    if args == ["--self-test"]:
        self_test()
        return 0
    if len(args) > 1 or (args and args[0].startswith("-")):
        print(__doc__, file=sys.stderr)
        return 2
    print(report(Path(args[0] if args else ".").expanduser().resolve()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
