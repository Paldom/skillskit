#!/usr/bin/env python3
"""Self-check for skill-from-research's pack inventory.

Run: python3 scripts/test_pack_inventory.py

The inventory decides whether a research pack may be distilled at all. A pack that
changed after it was sealed, or never finished, must be refused - these pin that,
and that a brainkit workspace is read through its `raw/research/` packs.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent / "skills" / "skill-from-research" / "scripts")
)

import pack_inventory as P


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def make_run(folder: Path, *, complete: bool = True, version: int = 2) -> Path:
    """A minimal sealed researchkit run: one archived source, one claim."""
    source = "---\nurl: https://example.org/a\n---\n\nCursor pagination is stable under inserts.\n"
    claims = json.dumps({"id": "c1", "sentence": "Cursors are stable.", "archive_status": "fetched",
                         "canonical_url": "https://example.org/a", "material_file": "001-a.md"}) + "\n"  # fmt: skip
    (folder / "materials").mkdir(parents=True)
    (folder / "materials" / "001-a.md").write_text(source, encoding="utf-8")
    (folder / "claims.jsonl").write_text(claims, encoding="utf-8")
    (folder / "report.md").write_text("# Report\n\nCursors are stable [1].\n", encoding="utf-8")
    result = {"topic": "pagination", "skill_candidates": ["https://skills.sh/x/y/z"]}
    (folder / "result.json").write_text(json.dumps(result), encoding="utf-8")
    manifest = {
        "schema_version": version,
        "complete": complete,
        "claims_sha256": digest(claims),
        "entries": [{"url": "https://example.org/a", "status": "fetched", "file": "001-a.md",
                     "sha256": digest(source)}],
    }  # fmt: skip
    (folder / "materials" / "index.json").write_text(json.dumps(manifest), encoding="utf-8")
    return folder


def refusals(run: Path) -> str:
    return " | ".join(P.check_run(run)[0])


def test_a_sealed_run_is_accepted_and_described() -> None:
    tmp = Path(tempfile.mkdtemp())
    try:
        run = make_run(tmp / "run")
        refused, notes = P.check_run(run)
        said = " | ".join(notes)
        assert refused == [], refused
        assert "manifest v2" in said and "1 cited sentences" in said and "skill_candidates" in said
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_a_run_that_changed_or_never_finished_is_refused() -> None:
    tmp = Path(tempfile.mkdtemp())
    try:
        edited = make_run(tmp / "edited")
        (edited / "materials" / "001-a.md").write_text("tampered\n", encoding="utf-8")
        assert "changed since the pack was sealed" in refusals(edited)

        reclaimed = make_run(tmp / "reclaimed")
        (reclaimed / "claims.jsonl").write_text('{"id": "c9"}\n', encoding="utf-8")
        assert "claims.jsonl is missing or changed" in refusals(reclaimed)

        assert "never sealed" in refusals(make_run(tmp / "open", complete=False))
        assert "unknown to this skill" in refusals(make_run(tmp / "future", version=9))

        partial = make_run(tmp / "partial")
        (partial / "result.json").unlink()
        assert "did not complete" in refusals(partial)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_a_workspace_is_read_through_its_research_packs() -> None:
    tmp = Path(tempfile.mkdtemp()).resolve()
    try:
        (tmp / "brainkit.toml").write_text('[workspace]\nname = "demo"\n', encoding="utf-8")
        run = make_run(tmp / "raw" / "research" / "run-1")
        (tmp / "brain" / "notes").mkdir(parents=True)  # compiled notes are not packs
        (tmp / "brain" / "notes" / "result.json").write_text("{}", encoding="utf-8")
        repo = tmp / "public" / "skills"
        repo.mkdir(parents=True)
        # From inside the public repo the workspace above it is found without a path.
        assert P.find_workspace(repo) == tmp
        assert P.default_paths(repo) == [tmp]
        assert P.expand(tmp) == tmp / "raw" / "research"
        assert P.find_runs(P.expand(tmp)) == [run]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_only_research_counts_as_a_pack() -> None:
    tmp = Path(tempfile.mkdtemp()).resolve()
    try:
        # A workspace with no research yet is not a pack - its notes are private context.
        empty = tmp / "ws"
        (empty / "brain" / "notes").mkdir(parents=True)
        (empty / "brainkit.toml").write_text('[workspace]\nname = "x"\n', encoding="utf-8")
        with contextlib.redirect_stderr(io.StringIO()) as said:
            assert P.expand(empty) is None
        assert "holds no research pack yet" in said.getvalue()
        # A scaffolded repo's .local/ with only its own files holds no research.
        repo = tmp / "repo"
        (repo / ".local").mkdir(parents=True)
        for name in ("PROMPT.md", "README.md", "BRAIN.md"):
            (repo / ".local" / name).write_text("/goal build the skills\n", encoding="utf-8")
        done = subprocess.run(
            [sys.executable, P.__file__], cwd=repo, capture_output=True, text=True, check=False
        )
        assert done.returncode == 1 and "no files at all" in done.stdout, done.stdout + done.stderr
        (repo / ".local" / "notes.md").write_text(
            "cursor pagination beats offsets\n", encoding="utf-8"
        )
        done = subprocess.run(
            [sys.executable, P.__file__], cwd=repo, capture_output=True, text=True, check=False
        )
        assert done.returncode == 0 and "notes.md" in done.stdout and "PROMPT.md" not in done.stdout
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_labels_join_claims_by_id() -> None:
    tmp = Path(tempfile.mkdtemp())
    try:
        run = make_run(tmp / "run")
        (run / "claims.labels.jsonl").write_text(
            '{"id": "c1", "label": "unsupported"}\n', encoding="utf-8"
        )
        assert P.labels_of(run) == {"c1": "unsupported"}
        assert "unsupported" in " | ".join(P.check_run(run)[1])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"OK: {len(tests)} passed")
