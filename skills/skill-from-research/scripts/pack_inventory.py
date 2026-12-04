#!/usr/bin/env python3
"""Inventory a research pack before anyone reads it.

Usage:
    pack_inventory.py [<path> ...]          what is in the pack, and may it be used
    pack_inventory.py --claims [<path> ...] every cited claim with its source and label

A path is a file, a folder, a researchkit run, or a brainkit workspace (its packs
are under `raw/research/`). With no path the script looks for a workspace above
the current directory, then `.local/sources/`, then `.local/`. A workspace that
sits BESIDE the repository (what `brainkit setup` makes) is not searched for:
pass its folder, or one run under its `raw/research/`.

It reports every file with size, type and word count; flags EMPTY files,
DUPLICATE content (same hash under different names - it happens), unreadable
formats, symlinks that escape the pack, and per-file read errors. The archive
folders of a researchkit run (materials/, brain/, repos/) are summarized as one
line each: a run archives a thousand sources, and listing them buries the report.

A researchkit run is also held to its contract (docs/research-pack.md there, v2):
no `result.json` means the run never finished; a manifest that is incomplete, of
an unknown version, or whose hashes do not match the files is REFUSED - a pack
that changed after it was sealed is not the evidence its claims cite.

Exit 1 when a pack is refused or holds no readable content. Reads are capped at
8 MB per file (larger files are sampled and flagged). Stdlib only.
"""

from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

TEXT_EXT = {
    ".md",
    ".txt",
    ".rst",
    ".json",
    ".jsonl",
    ".yaml",
    ".yml",
    ".csv",
    ".html",
    ".htm",
    ".xml",
    ".log",
    ".adoc",
    "",
}
SKIP_NAMES = {".DS_Store", "Thumbs.db"}
# What a scaffolded repo keeps in `.local/` that is not research: the goal prompt,
# the folder's readme, the note about the project's brain.
LOCAL_HOUSEKEEPING = {"PROMPT.md", "README.md", "BRAIN.md"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv"}
READ_CAP = 8 * 1024 * 1024  # bytes
# Inside a researchkit run these hold the archive, not the synthesis: one line each.
ARCHIVE_DIRS = ("materials", "brain", "repos", "article-assets")
KNOWN_MANIFESTS = (1, 2)


def classify(p: Path) -> str:
    if p.suffix.lower() in {".pdf", ".docx", ".pptx", ".xlsx"}:
        return "document (needs extraction)"
    if p.suffix.lower() in TEXT_EXT:
        return "text"
    return "binary/other"


def find_workspace(start: Path) -> Path | None:
    """The brainkit workspace at or above `start` (the folder holding brainkit.toml)."""
    for folder in (start, *start.parents):
        if (folder / "brainkit.toml").is_file():
            return folder
    return None


def default_paths(cwd: Path) -> list[Path]:
    workspace = find_workspace(cwd)
    if workspace and (workspace / "raw" / "research").is_dir():
        return [workspace]
    return [p for p in (cwd / ".local" / "sources", cwd / ".local") if p.is_dir()][:1]


def expand(path: Path) -> Path | None:
    """A workspace stands for its research packs; anything else for itself.

    None for a workspace that holds no pack yet: the rest of a workspace (its
    notes, records, sessions) is private context, never a pack to distill.
    """
    if not (path / "brainkit.toml").is_file():
        return path
    packs = path / "raw" / "research"
    if not packs.is_dir():
        print(
            f"ERROR: the workspace {path} holds no research pack yet (no raw/research/) - "
            "put a run in first: brainkit ingest <run>",
            file=sys.stderr,
        )
        return None
    print(f"WORKSPACE: {path} - reading its packs under raw/research/", file=sys.stderr)
    return packs


def find_runs(root: Path) -> list[Path]:
    """Every researchkit run at or under `root`: a folder with a manifest or a result."""
    if not root.is_dir():
        return []
    marks = [*root.rglob("result.json"), *root.rglob("materials/index.json")]
    runs = {m.parent.parent if m.name == "index.json" else m.parent for m in marks}
    return sorted(r for r in runs if not SKIP_DIRS.intersection(r.parts) and "brain" not in r.parts)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                if isinstance(row, dict):
                    rows.append(row)
    except (OSError, ValueError):
        return []
    return rows


def labels_of(run: Path) -> dict[str, str]:
    """claim id -> supported | unsupported | contradicted | unavailable (`researchkit verify`)."""
    rows = load_jsonl(run / "claims.labels.jsonl")
    return {str(r.get("id")): str(r.get("label")) for r in rows}


def check_run(run: Path) -> tuple[list[str], list[str]]:
    """(reasons this run must be refused, things worth knowing about it)."""
    refused, notes = [], []
    if not (run / "result.json").is_file():
        refused.append("no result.json - the run did not complete; a partial run is not a pack")
    manifest_path = run / "materials" / "index.json"
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            manifest = None
            refused.append(f"materials/index.json is unreadable ({exc}) - it fails closed")
        if isinstance(manifest, dict):
            version = manifest.get("schema_version", 1)
            if version not in KNOWN_MANIFESTS:
                refused.append(f"manifest schema_version {version!r} is unknown to this skill")
            elif version >= 2:
                if manifest.get("complete") is not True:
                    refused.append("manifest says complete: false - the pack was never sealed")
                entries = manifest.get("entries") or []
                fetched = [
                    e for e in entries if isinstance(e, dict) and e.get("status") == "fetched"
                ]
                bad = [
                    e.get("file")
                    for e in fetched
                    if not (run / "materials" / str(e.get("file"))).is_file()
                    or sha256(run / "materials" / str(e.get("file"))) != e.get("sha256")
                ]
                if bad:
                    refused.append(
                        f"{len(bad)} archived source(s) are missing or changed since the pack was "
                        f"sealed (e.g. {bad[0]}) - the claims no longer cite what is on disk"
                    )
                expected = manifest.get("claims_sha256")
                claims = run / "claims.jsonl"
                if expected and (not claims.is_file() or sha256(claims) != expected):
                    refused.append("claims.jsonl is missing or changed since the pack was sealed")
                notes.append(
                    f"manifest v2: {len(fetched)} of {len(entries)} cited sources archived, all verified"
                )
            else:
                notes.append("manifest v1: no file hashes - integrity not verifiable")
    claims = load_jsonl(run / "claims.jsonl")
    if claims:
        status = Counter(str(c.get("archive_status")) for c in claims)
        unarchived = sum(n for s, n in status.items() if s != "fetched")
        hedged = sum(1 for c in claims if c.get("hedges"))
        notes.append(
            f"claims.jsonl: {len(claims)} cited sentences - {status.get('fetched', 0)} with an "
            f"archived source, {unarchived} without (never encode those unverified), {hedged} hedged"
        )
        labels = labels_of(run)
        if labels:
            notes.append(f"claims.labels.jsonl: {dict(Counter(labels.values()))}")
        else:
            notes.append("no claims.labels.jsonl - `researchkit verify <run>` labels each claim")
    try:
        result = json.loads((run / "result.json").read_text(encoding="utf-8"))
        prior = [u for u in result.get("skill_candidates") or [] if "skills.sh" in str(u)]
    except (OSError, ValueError, AttributeError):
        prior = []
    if prior:
        notes.append(
            f"{len(prior)} published skill(s) on this topic already exist (result.json "
            f"skill_candidates) - check them before scoping: {', '.join(prior[:3])}"
        )
    return refused, notes


def print_claims(runs: list[Path]) -> int:
    """One line per cited claim: label, archive status, source, sentence (tab-separated)."""
    total = 0
    for run in runs:
        labels = labels_of(run)
        for claim in load_jsonl(run / "claims.jsonl"):
            total += 1
            sentence = " ".join(str(claim.get("sentence", "")).split())
            print(
                "\t".join(
                    [
                        labels.get(str(claim.get("id")), "unlabelled"),
                        str(claim.get("archive_status")),
                        str(claim.get("canonical_url")),
                        str(claim.get("material_file") or "-"),
                        sentence,
                    ]
                )
            )
    if not total:
        print("ERROR: no claims.jsonl found in the given packs", file=sys.stderr)
        return 1
    return 0


def main() -> int:
    args = [a for a in sys.argv[1:] if a != "--claims"]
    want_claims = "--claims" in sys.argv[1:]
    paths = [Path(a) for a in args] or default_paths(Path.cwd())
    if not paths:
        print(
            "ERROR: pass a pack path - no brainkit workspace above this folder and no .local/ here",
            file=sys.stderr,
        )
        return 1
    expanded = [expand(p) for p in paths]
    if None in expanded:
        return 1
    roots = [p for p in expanded if p is not None]
    runs = sorted({r for root in roots for r in find_runs(root)})
    if want_claims:
        return print_claims(runs)

    archived = {run / name for run in runs for name in ARCHIVE_DIRS}
    files: list[tuple[Path, Path]] = []  # (file, pack_root)
    folded: Counter[Path] = Counter()
    for p in roots:
        if p.is_dir():
            root = p.resolve()
            for f in sorted(p.rglob("*")):
                if any(part in SKIP_DIRS for part in f.parts):
                    continue
                if not f.is_file() or f.name in SKIP_NAMES:
                    continue
                if f.parent.name == ".local" and f.name in LOCAL_HOUSEKEEPING:
                    continue  # the scaffold's own files, not research
                home = next((a for a in archived if a in f.parents), None)
                if home is not None:
                    folded[home] += 1
                else:
                    files.append((f, root))
        elif p.is_file():
            files.append((p, p.resolve().parent))
        else:
            print(f"WARN: {p} does not exist")
    if not files and not folded:
        print("ERROR: the pack contains no files at all")
        return 1

    readable_words = 0
    hashes: dict[str, Path] = {}
    empties, dups, unreadable, escapes, errors, oversized = [], [], [], [], [], []
    print(f"{'size':>9}  {'words':>7}  {'type':<26} file")
    for f, root in files:
        try:
            if f.is_symlink() and not f.resolve().is_relative_to(root):
                escapes.append(f)
                print(f"{'?':>9}  {0:>7}  {'symlink (escapes pack)':<26} {f}")
                continue
            size = f.stat().st_size
        except OSError as exc:
            errors.append((f, exc))
            print(f"{'?':>9}  {0:>7}  {'stat error':<26} {f}")
            continue
        kind = classify(f)
        words = 0
        if size == 0:
            empties.append(f)
        elif kind == "text":
            try:
                raw = f.open("rb").read(READ_CAP + 1)
            except OSError as exc:
                errors.append((f, exc))
                print(f"{size:>9}  {0:>7}  {'read error':<26} {f}")
                continue
            if b"\x00" in raw[:8192]:  # extensionless/mislabeled binaries
                kind = "binary/other"
                unreadable.append(f)
            else:
                if len(raw) > READ_CAP:
                    oversized.append(f)
                    raw = raw[:READ_CAP]
                text = raw.decode("utf-8", errors="replace")
                words = len(text.split())
                readable_words += words
                digest = hashlib.sha256(raw).hexdigest()
                if digest in hashes and words > 0:
                    dups.append((f, hashes[digest]))
                else:
                    hashes[digest] = f
        else:
            unreadable.append(f)
        print(f"{size:>9}  {words:>7}  {kind:<26} {f}")
    for folder, count in sorted(folded.items()):
        print(f"{'':>9}  {'':>7}  {'archive (' + str(count) + ' files)':<26} {folder}/")

    print()
    for f in empties:
        print(f"EMPTY: {f} is 0 bytes - if you meant to paste content here, it did not land")
    for f, orig in dups:
        print(f"DUPLICATE: {f} has identical content to {orig}")
    for f in unreadable:
        print(f"UNREADABLE: {f} ({classify(f)}) - extract to text first or it will be skipped")
    for f in escapes:
        print(f"SYMLINK-ESCAPE: {f} points outside the pack - not followed")
    for f, exc in errors:
        print(f"READ-ERROR: {f}: {exc}")
    for f in oversized:
        print(f"OVERSIZED: {f} exceeds the 8 MB cap - inventoried from a sample; read it in chunks")

    refused_any = False
    for run in runs:
        refused, notes = check_run(run)
        print(f"\nRUN: {run}")
        for note in notes:
            print(f"  {note}")
        for why in refused:
            refused_any = True
            print(f"  REFUSED: {why}")

    print(
        f"\nTOTAL: {len(files)} file(s) listed, {sum(folded.values())} archived, ~{readable_words} "
        f"readable words ({len(empties)} empty, {len(dups)} duplicate, {len(unreadable)} unreadable,"
        f" {len(escapes)} escaping symlink(s), {len(errors)} error(s), {len(runs)} research run(s))"
    )
    if refused_any:
        print("ERROR: a research run failed its contract - fix or drop it; do not distill it")
        return 1
    if readable_words == 0:
        print("ERROR: no readable content in the pack - nothing to distill")
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:  # `... --claims | head`: the reader left, which is fine
        sys.stderr.close()
        sys.exit(0)
