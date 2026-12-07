#!/usr/bin/env python3
"""Give an existing skills repository a brain, or finish a brain step that failed.

Usage:
    attach_brain.py <repo> [--name NAME] [--brainkit "COMMAND"] [--brain-dir DIR] [--no-timer]

Runs `brainkit setup <name> --repo <repo>` (brainkit 0.6+: a private workspace
beside the code, the repository linked to it, a drop folder, the timer), then
declares the repository as the workspace's target `skills`, writes the
gitignored `.local/BRAIN.md` that tells sessions in the repository how to ask
the brain, and makes the goal prompt (`.local/PROMPT.md`, when it still has the
line the scaffold wrote) name the brain as the source to ask first. It is the
same step `scaffold.py` takes for a new project, and it is safe to repeat: nothing the owner wrote is overwritten (`.local/BRAIN.md` is
generated, and regenerated), a profile brainkit rejects is put back, and a
workspace that is another project's is refused before brainkit touches it.

A folder name is not an identity. With no --name, a workspace that already
exists under the folder's name is used only if this repository is already
linked to it; `--name NAME` is the owner's word that NAME is this project's
brain. `--brain-dir` names the workspace's own folder. The repository must
ignore `.local/*`: the note is never written where Git would commit it.
Nothing is committed or pushed.
The last line on success is `BRAIN OK: <workspace>`. Stdlib only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import scaffold


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("repo", type=Path, help="the skills repository (a Git checkout)")
    ap.add_argument(
        "--name", default=None, help="workspace name (default: the repository folder's)"
    )
    ap.add_argument("--brainkit", default=None, metavar="COMMAND", help="how to run brainkit")
    ap.add_argument(
        "--brain-dir", type=Path, default=None, metavar="DIR", help="where the workspace goes"
    )
    ap.add_argument("--no-timer", action="store_true", help="do not install brainkit's timer")
    args = ap.parse_args()

    repo = args.repo.expanduser().resolve()
    if not (repo / ".git").exists() or not (repo / "skills").is_dir():
        print(
            f"ERROR: {repo} is not a skills repository (a Git checkout with skills/)",
            file=sys.stderr,
        )
        return 1
    name = args.name or repo.name
    if not scaffold.NAME_RE.match(name):
        print(f"ERROR: {name!r} is not a kebab-case name - pass --name", file=sys.stderr)
        return 1
    bk = scaffold.brainkit_command(args.brainkit)
    if scaffold.run([*bk, "setup", "--help"], repo).returncode != 0:
        print(
            f"ERROR: `{' '.join(bk)} setup --help` failed - brainkit 0.6 or later is not "
            'available. Name it with --brainkit "uv run --directory <checkout> brainkit"',
            file=sys.stderr,
        )
        return 1
    try:
        manifest = json.loads((repo / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        description = str(manifest.get("description") or "")
    except (OSError, ValueError):
        description = ""
    origin = scaffold.run(["git", "remote", "get-url", "origin"], repo).stdout.strip()
    github = re.search(r"github\.com[:/]([^/]+)/(.+?)(?:\.git)?$", origin)
    tokens = {
        "{{REPO_NAME}}": name,
        "{{REPO_TITLE}}": " ".join(part.capitalize() for part in name.split("-")),
        "{{REPO_DESCRIPTION}}": description or "(describe the project here)",
        "{{GITHUB_OWNER}}": github.group(1) if github else "(owner)",
    }
    try:
        root, why_not = scaffold.setup_brain(
            bk, repo, name, tokens, args.brain_dir, args.no_timer, named_by_owner=bool(args.name)
        )
    except Exception as exc:  # broad on purpose: say what stopped it, not a traceback
        root, why_not = None, f"{type(exc).__name__}: {exc} (safe to run again once fixed)"
    if root is None:
        print(f"ERROR: {why_not}", file=sys.stderr)
        return 1
    print(
        f"Research goes in with: {' '.join(bk)} --workspace {name} ingest <run>  (or {root}/drop/)"
    )
    print(
        f"What setup turned on, how to open research to the skills, the daily commands: {root}/README.md"
    )
    print(f"BRAIN OK: {root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
