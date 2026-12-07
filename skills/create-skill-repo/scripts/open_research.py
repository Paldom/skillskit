#!/usr/bin/env python3
"""Say which research runs a project's skills may be built from.

Usage:
    open_research.py --workspace NAME [--brainkit "COMMAND"]             # list the runs
    open_research.py --workspace NAME [--brainkit "COMMAND"] RUN [RUN…]  # open these

In a workspace made by `brainkit setup`, everything new is `restricted`, research
included: neither a build session reading as the public nor brainkit's own
updates to the skills repository can see it. Opening a run labels its
SYNTHESIS - its domain, topic and report notes - `public`, one
`brainkit label <id> public` per note. The archived pages stay private, so a
passage copied from one still fails the pre-push check.

That is a decision about what may shape a public repository, so it is the
owner's: runs are named one by one, there is no "all", and an agent runs this
only for the runs its owner named. Opening is not undone here
(`brainkit label <id> restricted` relabels a note). Stdlib only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import scaffold

# Report sections first, a run's topic next, a boosted run's domain last: the
# order in which nothing is opened above something still closed.
LEVELS = ("reports", "topics", "domains")
FIELD_RE = re.compile(r"^(slug|project|sensitivity): (.+)$", re.M)


def read_notes(bundle: Path) -> dict[str, list[tuple[str, str]]]:
    """run -> [(note id, label)] for every synthesis note in the bundle."""
    runs: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for level in LEVELS:
        for note in sorted((bundle / "notes" / level).glob("*.md")):
            head = note.read_text(encoding="utf-8").split("\n---\n", 1)[0]
            meta = {}
            for key, raw in FIELD_RE.findall(head):
                try:
                    meta[key] = str(json.loads(raw))  # brainkit writes values JSON-encoded
                except ValueError:
                    meta[key] = raw.strip()
            if meta.get("project"):  # level indexes and hand-written pages have none
                runs[meta["project"]].append(
                    (meta.get("slug") or note.stem, meta.get("sensitivity", ""))
                )
    return runs


def is_open(label: str) -> bool:
    return label in ("public", "")  # an unlabelled note is visible to every audience


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("runs", nargs="*", metavar="RUN", help="research runs to open (as listed)")
    ap.add_argument("--workspace", required=True, help="the workspace: its name, or its folder")
    ap.add_argument("--brainkit", default=None, metavar="COMMAND", help="how to run brainkit")
    args = ap.parse_args()

    bk = scaffold.brainkit_command(args.brainkit)
    known = scaffold.registered_workspaces(bk, Path.cwd()) or {}
    root = (known.get(args.workspace) or Path(args.workspace)).expanduser().resolve()
    cfg, _ = scaffold.settings(bk, root, root) if (root / "brainkit.toml").is_file() else (None, 0)
    if cfg is None:
        print(
            f"ERROR: no brainkit workspace {args.workspace!r} that brainkit can read "
            f"(looked at {root})",
            file=sys.stderr,
        )
        return 1
    # The bundle `brainkit label` acts on, as brainkit itself resolves it: the
    # profile, or this machine's override of it, may name another folder.
    notes = read_notes(root / (scaffold.table(cfg, "workspace").get("bundle") or "brain"))
    if not notes:
        print(f"No research in {root} yet. Put a run in first: brainkit ingest <run>")
        return 1 if args.runs else 0  # asked to open something that is not there
    if not args.runs:
        print(f"Research runs in {root.name} (synthesis notes open to the skills / in all):")
        for run, rows in sorted(notes.items()):
            opened = sum(1 for _, label in rows if is_open(label))
            state = "open" if opened == len(rows) else "private" if not opened else "partly open"
            print(f"  {state:12} {opened:3}/{len(rows):<3} {run}")
        print("Open the ones the skills may be built from: add their names to this command.")
        return 0
    unknown = [run for run in args.runs if run not in notes]
    if unknown:
        said = ", ".join(unknown)
        print(f"ERROR: no such run: {said} (run without names to list them)", file=sys.stderr)
        return 1
    failed = 0
    for run in args.runs:
        todo = [slug for slug, label in notes[run] if not is_open(label)]
        opened = 0
        for slug in todo:
            done = scaffold.run([*bk, "--workspace", str(root), "label", slug, "public"], root)
            if done.returncode == 0:
                opened += 1
                continue
            # Say which note and why, and go on: the rest of the run is still wanted.
            failed += 1
            why = (done.stderr or done.stdout).strip()
            print(f"ERROR: could not label {slug}: {why}", file=sys.stderr)
        print(f"{run}: {opened} note(s) now public, {len(notes[run]) - len(todo)} already were")
        # Sub-runs named in this same command are being opened too: not "left".
        nested = sorted(
            other for other in notes if other.startswith(f"{run}/") and other not in args.runs
        )
        if nested:
            print(f"  its sub-runs are runs of their own, left as they were: {', '.join(nested)}")
    if failed:
        print(f"{failed} note(s) could not be opened - see above.", file=sys.stderr)
        return 1
    print("Archived pages stay labelled private: copy nothing from them, cite their public URL.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
