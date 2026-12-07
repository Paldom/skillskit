#!/usr/bin/env python3
"""Scaffold a new Agent Skills repository as a GitHub repo (gh repo create).

Usage:
    scaffold.py <name> --description "One engaging benefit-led sentence" --idea "High-level intent"
                [--owner Paldom] [--gitignore Python] [--public] [--topics t1,t2]
                [--dest DIR] [--template DIR] [--local-only] [--no-git] [--keep-on-fail]
                [--brain | --no-brain] [--brainkit "COMMAND"] [--brain-dir DIR] [--no-timer]

The repository is created first, exactly as it always was. Then, when brainkit
(0.6 or later) is available, the project gets a brain: `brainkit setup <name>
--repo <the repository>` makes a private workspace BESIDE the code
(`~/brains/<name>`), links the repository to it, creates its `drop/` folder and
installs brainkit's timer; this script then declares the repository as the
workspace's target `skills` (audience public, plan mode, `make check` as its
delivery gate). Research goes into that workspace, never into the repository.
The repository is complete without a brain: if the brain step fails, the
repository is kept and the command to retry is printed.

Default flow: create the repo on GitHub via `gh repo create <owner>/<name> --private
-d <description> --gitignore <tech> --license mit --add-readme --clone`, use the
clone as the folder, overlay the bundled template into it (tokens substituted, JSON-escaped
inside *.json; the GitHub tech .gitignore is merged, README/LICENSE stubs
replaced), chmod hooks/scripts, VALIDATE, set repo topics. The script NEVER runs
`git commit` or `git push` - the overlay stays in the working tree for the owner
to review, commit, and push. The seeded .local/PROMPT.md goal must fit in 4000
characters (enforced before any network action). On any failure after creation
the local clone is removed unless --keep-on-fail, and remote-cleanup
instructions are printed (the script never deletes remote repos either).
`--local-only` is the offline mode (folder + git init, no GitHub). The final
line on success is `SCAFFOLD OK: <path>` (grep for it). Stdlib only.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
OWNER_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?$")
GITIGNORE_RE = re.compile(r"^[A-Za-z0-9+._-]+$")
TOPIC_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,34}$")
RESERVED = ("claude", "anthropic")
DEFAULT_TOPICS = ("agent-skills", "claude-code", "skills", "skills-sh")
SKIP_FILES = {".DS_Store"}
# Tool caches a linter or interpreter may have left in the template on this
# machine. They are not part of the scaffold.
SKIP_DIRS = {".ruff_cache", "__pycache__", ".pytest_cache"}
GOAL_BUDGET = 4000  # characters a pasted /goal may have
# brainkit keeps workspaces here unless told otherwise (`brainkit setup --dir`).
BRAINS_DIRNAME = "brains"
# Files under assets/workspace/ that do not go into the workspace as they are.
# The daily look at the target. It starts an agent only when a note the public may
# see changed - that is, after the owner opened research - and in plan mode it
# proposes; it never touches the repository.
UPDATE_JOB = (
    "\n# Each morning: when a public note changed, plan the repository's update.\n"
    "# The plan waits for you (`brainkit proposals list`). Remove to stop.\n"
    "[jobs.update]\nenabled = true\n"
)
# What `brainkit setup` writes for session records, and what a skills workspace gets.
SESSION_RECORDS_ON = "[sessions]\nrecords = true"
SESSION_RECORDS_OFF = (
    "[sessions]\n"
    "# Off for a public target (skillskit): a filed session quotes the files it read and\n"
    "# wrote, and `brainkit targets skills --check` would then flag the repository's own\n"
    "# text. Transcripts are still captured and resumable.\n"
    "records = false"
)
RULES_SECTION = "RULES.project.md"  # appended to the workspace's RULES.md
REPO_NOTE = "BRAIN.repo.md"  # written to <repo>/.local/BRAIN.md (private, machine-local)
# The goal prompt says where its sources are in one line. A project with a brain
# gets this one instead: it names the brain and says to ask it first.
PROMPT_BRAIN = "PROMPT.brain.md"
SOURCES_LINE = "Sources: "  # how that line starts in the template's goal prompt
PLACEHOLDER_RE = re.compile(r"\{\{[A-Z_]+\}\}")
# The generated README carries a "Built with skillskit" footer between these
# markers. --no-attribution removes it: attribution is a courtesy the owner of the
# new repo can decline, and nothing in the gate ever checks for it.
ATTRIBUTION_RE = re.compile(r"\n*<!-- attribution:start -->.*?<!-- attribution:end -->\n*", re.S)


def fail(
    msg: str, dest: Path | None = None, keep: bool = False, remote_note: str | None = None
) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)
    if dest is not None and dest.exists() and not keep:
        shutil.rmtree(dest, ignore_errors=True)
        print(f"Cleaned up partial scaffold at {dest}", file=sys.stderr)
    elif dest is not None and dest.exists():
        print(f"Partial scaffold kept at {dest} (--keep-on-fail)", file=sys.stderr)
    if remote_note:
        print(remote_note, file=sys.stderr)
    sys.exit(1)


def delete_hint(remote: str) -> str:
    return (
        "  Delete it with: gh auth refresh -h github.com -s delete_repo"
        f" && gh repo delete {remote} --yes\n"
        "  (or via the repository's Settings page on GitHub)"
    )


def bundled_template(script_path: Path) -> Path:
    """The repo scaffold ships inside this skill: <skill>/assets/template."""
    return script_path.parent.parent / "assets" / "template"


def bundled_workspace(script_path: Path) -> Path:
    """What this skill adds to a brainkit workspace: <skill>/assets/workspace."""
    return script_path.parent.parent / "assets" / "workspace"


def brainkit_command(explicit: str | None) -> list[str]:
    """How to run brainkit: --brainkit, else $BRAINKIT_COMMAND, else `brainkit` on PATH.

    A command, not a path: `uv run --directory ~/git/brainkit brainkit` is a normal
    way to run it. That form changes the working directory, so this script names
    the workspace and the repository in every call and never relies on the cwd.
    """
    return shlex.split(explicit or os.environ.get("BRAINKIT_COMMAND") or "brainkit")


def registered_workspaces(bk: list[str], cwd: Path) -> dict[str, Path] | None:
    """name -> root of every workspace brainkit knows here (None: it could not say)."""
    listed = run([*bk, "workspaces"], cwd)
    if listed.returncode != 0:
        return None
    rows = [ln.split("\t") for ln in listed.stdout.splitlines() if "\t" in ln]
    return {row[0].strip(): Path(row[1].strip()) for row in rows}


def render(text: str, tokens: dict) -> str:
    for token, value in tokens.items():
        text = text.replace(token, value)
    return text


def settings(bk: list[str], root: Path, cwd: Path) -> tuple[dict | None, bool]:
    """(the workspace's settings as brainkit reads them, this machine only mirrors it).

    `brainkit config` prints the profile merged with this machine's overrides as
    JSON, under `#` lines that say whether this machine writes the brain. Asking
    brainkit beats reading its TOML here: these scripts run on Python 3.10 (no
    `tomllib`), and a table can be spelled more ways than a pattern will match.
    Settings are None when brainkit cannot read the workspace.
    """
    said = run([*bk, "--workspace", str(root), "config"], cwd)
    body = "\n".join(ln for ln in said.stdout.splitlines() if not ln.startswith("#"))
    try:
        read = json.loads(body) if said.returncode == 0 else None
    except ValueError:
        read = None
    mirror = bool(re.search(r"^# machine .*\(mirror of ", said.stdout, re.M))
    return (read if isinstance(read, dict) else None), mirror


def table(cfg: dict, *keys: str) -> dict:
    """A (sub)table of the settings; empty when absent or not a table."""
    node: object = cfg
    for key in keys:
        node = node.get(key) if isinstance(node, dict) else None
    return node if isinstance(node, dict) else {}


def mapped_repos(cfg: dict, root: Path) -> dict[str, Path]:
    """slug -> checkout, for every repository this machine maps to the workspace."""
    repos = {}
    for slug, entry in table(cfg, "repos").items():
        path = entry.get("path") if isinstance(entry, dict) else None
        if isinstance(path, str) and path:
            where = Path(path).expanduser()  # as brainkit places it: relative to the root
            repos[slug] = (where if where.is_absolute() else root / where).resolve()
    return repos


def enclosing_checkout(root: Path) -> Path | None:
    """The Git checkout a workspace folder sits inside, if any.

    Its own `.git` does not count: a workspace may be a Git repository of its
    own (brainkit's git mode). The home folder is skipped, as brainkit does.
    """
    for candidate in root.parents:
        if candidate != Path.home() and (candidate / ".git").exists():
            return candidate
    return None


def put(path: Path, data: bytes) -> None:
    """Replace a file in one step: a failure leaves the old one or the new one, never half."""
    path = path.resolve()  # a linked profile is edited where it lives
    tmp = path.with_name(f".{path.name}.skillskit-tmp")
    tmp.write_bytes(data)
    if path.exists():
        shutil.copymode(path, tmp)
    os.replace(tmp, path)


def brain_line(brain_root: Path) -> tuple[str, str, str]:
    """(what the goal prompt says about a brain at `brain_root`, and that line's fixed start and end)."""
    asset = bundled_workspace(Path(__file__).resolve()) / PROMPT_BRAIN
    start, _, end = asset.read_text(encoding="utf-8").strip().partition("{{BRAIN_ROOT}}")
    return f"{start}{brain_root}{end}", start, end


def prompt_with_brain(
    prompt: str, brain_root: Path, template: Path | None = None
) -> tuple[str, str]:
    """(the goal prompt naming the brain, "") - or (the prompt as it was, why not).

    One whole line is replaced, never part of one: the sources line the template
    seeds, or a brain line this script wrote before (for another folder, then).
    A line its owner reworded is theirs and is left alone, as is an idea that
    merely quotes one of them.
    """
    line, start, end = brain_line(brain_root)
    seeded = (template or bundled_template(Path(__file__).resolve())) / ".local" / "PROMPT.md"
    plain = ""
    if seeded.is_file():
        stock = seeded.read_text(encoding="utf-8").splitlines()
        plain = next((ln for ln in stock if ln.startswith(SOURCES_LINE)), "")
    lines = prompt.split("\n")
    for at, have in enumerate(lines):
        if have == line:
            return prompt, ""
        if (plain and have == plain) or (have.startswith(start) and have.endswith(end)):
            lines[at] = line
            return "\n".join(lines), ""
    return (
        prompt,
        "it has no sources line as the scaffold writes it (reworded, or from an older skillskit)",
    )


def claim_problem(bk: list[str], repo: Path, name: str, where: Path, named_by_owner: bool) -> str:
    """Why the workspace at `where` may not become this repository's brain ("" if it may).

    Checked BEFORE `brainkit setup` runs: setup adopts an existing workspace -
    one registered under the name, or any folder `--dir` points at - and maps
    the repository into it, and that cannot be taken back from here. A folder
    name is not an identity. A workspace that does not exist yet is brainkit's
    to place (it refuses a code checkout itself).
    """
    if not (where / "brainkit.toml").is_file():
        if where.is_dir() and any(where.iterdir()):
            # `--dir` is the workspace folder itself: brainkit would make this one a brain.
            return (
                f"{where} exists and is not a brainkit workspace - --brain-dir names the "
                f"workspace's own folder (for example {where / name})"
            )
        return ""
    held = enclosing_checkout(where)
    if held is not None or where == repo:
        return f"the workspace at {where} is inside the Git checkout {held or repo}: a brain lives beside the code"
    cfg, _ = settings(bk, where, repo)
    if cfg is None:
        return f"there is a workspace at {where}, but brainkit cannot read its settings - check it by hand"
    repos = mapped_repos(cfg, where)
    target = table(cfg, "targets", "skills").get("repo")
    mapping = f"[repos.{target}] in {where}/.brainkit/local.toml"
    if target and repos.get(target) not in (None, repo):
        if repos[target].exists():
            return (
                f"the workspace at {where} already has a `skills` target: "
                f"{repos[target]} - that is another project's brain"
            )
        return (
            f"the workspace at {where} has a `skills` target at {repos[target]}, which is no "
            f"longer there. If this is that repository, moved: correct its path ({mapping}) "
            "and run this again"
        )
    if target and target not in repos and target != repo.name:
        # brainkit maps a repository under its folder's name, so setup would file
        # this one under another name than the target's - and the two never meet.
        return (
            f"the workspace at {where} has a `skills` target for the repository {target!r}, "
            f"which this machine has not mapped. If this checkout is that repository, map it "
            f'under that name ({mapping}: path = "{repo}") and run this again'
        )
    if repo not in repos.values() and not named_by_owner:
        return (
            f"a workspace for {name!r} already exists at {where}, and this repository is not "
            f"linked to it. If it is this project's brain, say so: --name {name}; "
            "otherwise give this project a name of its own: --name <other>"
        )
    return ""


def setup_brain(
    bk: list[str],
    repo: Path,
    name: str,
    tokens: dict,
    brain_dir: Path | None = None,
    no_timer: bool = False,
    named_by_owner: bool = True,
    template: Path | None = None,
) -> tuple[Path | None, str]:
    """Give the repository a brain. Returns (workspace root, "") or (None, why not).

    `brainkit setup` does the work: the workspace beside the code, the repository
    mapped to it on this machine, the drop folder, the timer. This adds the one
    thing brainkit cannot know: that the repository is the workspace's target.

    Safe to run again on the same repository and workspace: every step checks
    what is already there, never overwrites a file the owner may have edited
    (the generated `.local/BRAIN.md` aside), puts the profile back if brainkit
    rejects the addition, and refuses a workspace that is some other project's.
    """
    repo = repo.resolve()
    # The note that tells sessions about the brain is private and machine-local
    # (it carries this machine's brainkit command): it is written only where Git
    # ignores it, never through a link - and that is settled before anything is made.
    note = repo / ".local" / "BRAIN.md"
    if run(["git", "check-ignore", "-q", str(note)], repo).returncode != 0:
        return None, (
            f"Git does not ignore {note}: add `.local/*` to the repository's .gitignore first "
            "(the note names this machine's brain and must never be committed)"
        )
    if note.is_symlink() or note.parent.is_symlink():
        return (
            None,
            f"{note} (or its folder) is a link: the brain's note is not written through one",
        )
    registry = registered_workspaces(bk, repo)
    if registry is None:
        return None, "brainkit could not list this machine's workspaces (`brainkit workspaces`)"
    # Where setup will put the workspace, or find it: --dir, else the registered
    # one of that name, else brainkit's default.
    where = brain_dir or registry.get(name) or Path.home() / BRAINS_DIRNAME / name
    where = where.expanduser().resolve()
    existed = (where / "brainkit.toml").is_file()
    problem = claim_problem(bk, repo, name, where, named_by_owner)
    if problem:
        return None, problem
    cmd = [*bk, "setup", name, "--repo", str(repo)]
    cmd += ["--dir", str(where)] if brain_dir else []
    cmd += ["--no-timer"] if no_timer else []
    proc = run(cmd, repo)
    sys.stdout.write(proc.stdout)
    if proc.returncode != 0:
        return None, (proc.stderr or proc.stdout).strip() or f"exit {proc.returncode}"
    root = (registered_workspaces(bk, repo) or {}).get(name)
    if root is None or not (root / "brainkit.toml").is_file():
        return None, "brainkit setup reported success, but the workspace is not registered"
    root = root.resolve()
    fresh = not existed and root == where  # this run created the workspace
    held = enclosing_checkout(root)
    if held is not None or root == repo:
        return (
            None,
            f"the workspace is inside the Git checkout {held or repo}: nothing was added to it",
        )
    cfg, mirror = settings(bk, root, repo)
    if cfg is None:
        return None, f"brainkit cannot read the settings of the workspace at {root}"
    # brainkit mapped the repository for this machine; the target names that mapping.
    slug = {path: key for key, path in mapped_repos(cfg, root).items()}.get(repo)
    if slug is None:
        return (
            None,
            f"brainkit did not map {repo} to the workspace (see {root}/.brainkit/local.toml)",
        )
    profile = root / "brainkit.toml"
    declared = "skills" in table(cfg, "targets")
    if declared and table(cfg, "targets", "skills").get("repo") != slug:
        return None, (
            f"{profile} already has a target `skills`, for the repository "
            f"{table(cfg, 'targets', 'skills').get('repo')!r}, not {slug!r} - "
            "that is another project's brain"
        )
    if not declared and mirror:
        return None, (
            "this machine mirrors the workspace, and its profile is the writer's to edit: "
            "run this on the machine that writes the brain first, sync, then run it here"
        )
    if fresh and not mirror and SESSION_RECORDS_ON in profile.read_text(encoding="utf-8"):
        # A filed session quotes the files it read and wrote, and brainkit's check
        # before a push compares the repository with every private note: it would
        # flag the repository's own text. Off in a workspace this run made for a
        # public repository (transcripts are still captured) - a step of its own,
        # so it holds even if what follows fails and is finished later.
        text = profile.read_text(encoding="utf-8")
        put(profile, text.replace(SESSION_RECORDS_ON, SESSION_RECORDS_OFF).encode("utf-8"))
    original = written = profile.read_bytes()
    if not declared:
        # brainkit reads the profile and never rewrites it, so this is appended as
        # TOML. No `[repos.*] url` goes with it: the mapping brainkit wrote is
        # machine-local on purpose, and a second machine that joins the workspace
        # maps its own clone under the same name only while the profile is silent.
        text = original.decode("utf-8")
        # The morning job plans EVERY target of the workspace, so it is added only
        # where this is the one target and the profile does not set the job itself
        # (brainkit says where a value comes from: `{...}  (built-in)`; a machine
        # default the owner set counts as set).
        job = run([*bk, "--workspace", str(root), "config", "jobs.update"], repo)
        unset = job.returncode != 0 or job.stdout.rstrip().endswith("(built-in)")
        written = (
            text.rstrip("\n")
            + "\n\n# --- written by skillskit's create-skill-repo --------------------------------\n"
            "# The skills repository is this project's public output.\n"
            "[targets.skills]\n"
            'kind = "agent skills repository (a skillskit project)"\n'
            f"repo = {json.dumps(slug)}\n"
            'paths = ["skills/**", "README.md", "CHANGELOG.md", "skills.sh.json"]\n'
            'audience = "public"      # an update reads only notes labelled public\n'
            'visibility = "public"    # written for the public, even while the repo is private\n'
            'update = "plan"          # plan: propose | apply: one rolling PR on brainkit/skills\n'
            'check = ["make", "check"]  # the repo\'s own gate, run on a change before delivery\n'
            'guide = "targets/skills.md"\n'
            'brief = "Keep the skills true to what the research says: correct what is stale, '
            'and add a skill only for a failure the brain documents."\n'
            + (UPDATE_JOB if not table(cfg, "targets") and unset else "")
        ).encode("utf-8")
        put(profile, written)
        if table(cfg, "targets") and unset:
            print(
                "NOTE: the workspace has other targets, so the morning `update` job was not "
                "turned on - it would plan those too. Plan this one when you want it: "
                f"{shlex.join(bk)} --workspace {name} update skills",
                file=sys.stderr,
            )
    seen = run([*bk, "--workspace", str(root), "targets"], repo)
    after, _ = settings(bk, root, repo)
    if seen.returncode != 0 or table(after or {}, "targets", "skills").get("repo") != slug:
        said = (seen.stderr or seen.stdout).strip() or "it does not list the target"
        if declared:
            return None, f"brainkit does not accept the workspace's `skills` target: {said}"
        if profile.read_bytes() != written:
            return None, (
                f"brainkit does not accept the `skills` target, and {profile} changed while "
                f"this ran, so it was left as it is - remove the skillskit block by hand: {said}"
            )
        put(profile, original)  # leave the workspace as it was, byte for byte
        return (
            None,
            f"brainkit does not accept the `skills` target (the profile was put back): {said}",
        )
    assets = bundled_workspace(Path(__file__).resolve())
    said = shlex.join(bk)
    tokens = {
        **tokens,
        "{{BRAINKIT}}": said,
        "{{BRAINKIT_ARG}}": shlex.quote(said),
        "{{BRAIN_ROOT}}": str(root),
        "{{OPEN_RESEARCH}}": shlex.quote(
            str(Path(__file__).resolve().with_name("open_research.py"))
        ),
    }
    if not mirror:  # the guide, the readme and the rulebook are the writer's files
        for src in sorted(assets.rglob("*")):
            target = root / src.relative_to(assets)
            if not src.is_file() or src.name in (
                *SKIP_FILES,
                RULES_SECTION,
                REPO_NOTE,
                PROMPT_BRAIN,
            ):
                continue
            if target.exists() or target.is_symlink():
                continue  # the workspace is the owner's: never overwrite a file in it
            if not target.parent.resolve().is_relative_to(root):
                continue  # a linked folder leads out of the workspace: not ours to fill
            target.parent.mkdir(parents=True, exist_ok=True)
            put(target, render(src.read_text(encoding="utf-8"), tokens).encode("utf-8"))
        rules = root / "RULES.md"
        extra = render((assets / RULES_SECTION).read_text(encoding="utf-8"), tokens)
        heading = extra.strip().splitlines()[0]
        if rules.is_file() and not rules.is_symlink():
            have = rules.read_text(encoding="utf-8")
            if heading not in have:
                put(rules, (have.rstrip("\n") + "\n" + extra).encode("utf-8"))
    if table(after or {}, "sessions").get("records"):
        print(
            f"NOTE: {profile} files finished agent sessions as private records. A filed session "
            "quotes the files it read and wrote, so `brainkit targets skills --check` will flag "
            "this repository's own text. For a public target, consider `[sessions] records = false`.",
            file=sys.stderr,
        )
    # Last, and only now: the repository learns that it has a brain. The goal
    # prompt reads `.local/`, which is how a build session finds the note - and why
    # a brain step that failed leaves no session chasing a workspace that is not there.
    note.parent.mkdir(exist_ok=True)
    put(note, render((assets / REPO_NOTE).read_text(encoding="utf-8"), tokens).encode("utf-8"))
    # And the goal prompt says so where it cannot be missed: its sources line names
    # the brain and says to ask it first. The prompt is the owner's file, so only a
    # line this scaffold wrote is replaced - never past what a pasted /goal may
    # hold, never where Git would commit this machine's path, and a prompt that
    # cannot be read costs a note, not the brain.
    goal = note.with_name("PROMPT.md")
    try:
        if not goal.is_file() or goal.is_symlink():
            why = "there is no goal prompt"
        elif run(["git", "check-ignore", "-q", str(goal)], repo).returncode != 0:
            why = "Git does not ignore it, and the line names a folder on this machine"
        else:
            was = goal.read_text(encoding="utf-8")
            now, why = prompt_with_brain(was, root, template)
            if not why and len(now) > GOAL_BUDGET:
                why = f"it would be {len(now)} characters and a /goal holds {GOAL_BUDGET}: shorten its idea"
            elif not why and now != was:
                put(goal, now.encode("utf-8"))
    except (OSError, UnicodeError) as exc:
        why = f"{type(exc).__name__}: {exc}"
    if why:
        print(
            f"NOTE: {goal} was not changed - {why}. It should say, above `Method:`:\n"
            f"  {brain_line(root)[0]}",
            file=sys.stderr,
        )
    return root, ""


def attach_command(repo: Path, name: str, bk: list[str], args: argparse.Namespace) -> str:
    """The attach_brain.py call that gives `repo` its brain, with this run's choices."""
    cmd = ["python3", str(Path(__file__).resolve().with_name("attach_brain.py")), str(repo)]
    cmd += ["--name", name, "--brainkit", shlex.join(bk)]
    cmd += ["--brain-dir", str(args.brain_dir)] if args.brain_dir else []
    cmd += ["--no-timer"] if args.no_timer else []
    return shlex.join(cmd)


def run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess:
    # S603: every caller passes a literal argv list (`git`, `gh`) with user input
    # only ever in argument position, never as the executable, and no shell — so
    # a repo name containing shell metacharacters is inert here.
    try:
        return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)
    except (OSError, FileNotFoundError) as exc:
        return subprocess.CompletedProcess(cmd, 127, stdout="", stderr=f"{cmd[0]}: {exc}")


def is_our_clone(dest: Path, remote: str) -> bool:
    """True only if dest is a git clone whose origin points at <remote>."""
    if not (dest / ".git").is_dir():
        return False
    url = run(["git", "remote", "get-url", "origin"], dest).stdout.strip()
    url = url.removesuffix(".git")
    return url.endswith(f"github.com/{remote}") or url.endswith(f"github.com:{remote}")


def merged_gitignore(existing: str, ours: str) -> str:
    """Append our template .gitignore to the GitHub-generated tech one, skipping
    pattern lines the tech template already covers (comments are kept)."""
    have = {
        ln.strip() for ln in existing.splitlines() if ln.strip() and not ln.lstrip().startswith("#")
    }
    block = [
        ln
        for ln in ours.splitlines()
        if not (ln.strip() and not ln.lstrip().startswith("#") and ln.strip() in have)
    ]
    return (
        existing.rstrip("\n")
        + "\n\n# --- Agent Skills scaffold ---\n"
        + "\n".join(block).strip("\n")
        + "\n"
    )


def gh_auth_check(cwd: Path) -> None:
    """Verify the ACTIVE github.com account is authenticated with the workflow
    scope (gh auth status exits 1 if ANY known account is broken, so scope the
    check to the active one where supported)."""
    auth = run(["gh", "auth", "status", "--hostname", "github.com", "--active"], cwd)
    if auth.returncode != 0 and "unknown flag" in (auth.stderr or "").lower():
        auth = run(["gh", "auth", "status", "--hostname", "github.com"], cwd)
    if auth.returncode != 0:
        fail(
            "gh is not authenticated — run `gh auth login` first (or use --local-only)\n"
            + (auth.stderr or auth.stdout).strip()
        )
    scopes_line = next(
        (ln for ln in (auth.stdout + auth.stderr).splitlines() if "Token scopes:" in ln), ""
    )
    if scopes_line and "workflow" not in scopes_line:
        fail(
            "the gh token lacks the `workflow` scope (needed to push .github/workflows/) — "
            "run: gh auth refresh -h github.com -s workflow"
        )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("name", help="kebab-case repo name, e.g. python-skills or icon-designer")
    ap.add_argument(
        "--description",
        required=True,
        help="one professional, benefit-led sentence; becomes the GitHub repo description and README intro",
    )
    ap.add_argument(
        "--idea", required=True, help="the user's high-level intent; seeds .local/PROMPT.md"
    )
    ap.add_argument(
        "--owner", default=None, help="GitHub owner/org (default: the authenticated gh user)"
    )
    ap.add_argument(
        "--gitignore",
        default="Python",
        metavar="TEMPLATE",
        help="GitHub .gitignore template for the repo's technology (default: Python; see gh api gitignore/templates)",
    )
    ap.add_argument(
        "--public", action="store_true", help="create the repo public (default: private)"
    )
    ap.add_argument(
        "--topics", default="", help="extra comma-separated repo topics (added to the defaults)"
    )
    ap.add_argument(
        "--dest", type=Path, default=None, help="parent directory (default: current directory)"
    )
    ap.add_argument("--template", type=Path, default=None, help="template directory override")
    ap.add_argument(
        "--local-only",
        action="store_true",
        help="offline mode: local folder + git init, no GitHub repo",
    )
    ap.add_argument(
        "--no-git", action="store_true", help="implies --local-only and skips git init/commit"
    )
    ap.add_argument(
        "--keep-on-fail", action="store_true", help="keep the folder if scaffolding fails"
    )
    ap.add_argument(
        "--no-attribution",
        action="store_true",
        help="omit the 'Built with skillskit' footer from the generated README",
    )
    brain = ap.add_mutually_exclusive_group()
    brain.add_argument(
        "--brain",
        action="store_true",
        help="require a brainkit workspace: fail early when brainkit cannot set one up",
    )
    brain.add_argument(
        "--no-brain",
        action="store_true",
        help="repository only; research goes in its gitignored .local/",
    )
    ap.add_argument(
        "--brainkit",
        default=None,
        metavar="COMMAND",
        help="how to run brainkit (default: $BRAINKIT_COMMAND, else `brainkit`), "
        'e.g. "uv run --directory ~/git/brainkit brainkit"',
    )
    ap.add_argument(
        "--brain-dir",
        type=Path,
        default=None,
        metavar="DIR",
        help="where the workspace goes (default: ~/brains/<name>; never inside a repository)",
    )
    ap.add_argument(
        "--no-timer",
        action="store_true",
        help="do not let `brainkit setup` install its background timer",
    )
    args = ap.parse_args()
    if args.no_git:
        args.local_only = True
        if args.brain:
            fail("--brain needs Git: a brainkit target is a repository (drop --no-git)")
        args.no_brain = True

    # ---- input validation (all before any filesystem or network change) ----
    name = args.name.strip()
    if not NAME_RE.match(name):
        fail(f"name {name!r} must be kebab-case: ^[a-z0-9]+(-[a-z0-9]+)*$")
    if len(name) > 64:
        fail(f"name is {len(name)} chars (max 64)")
    for word in RESERVED:
        if word in name:
            fail(f"name must not contain reserved word {word!r}")
    description = args.description.strip()
    if len(description) < 20 or any(ord(c) < 32 or ord(c) == 127 for c in description):
        fail("--description must be a single substantial line (>= 20 chars, no control characters)")
    if len(description) > 350:
        fail(
            f"--description is {len(description)} chars (max 350 — it becomes the GitHub repo description)"
        )
    idea = args.idea.strip()
    if len(idea) < 10 or any((ord(c) < 32 and c != "\n") or ord(c) == 127 for c in idea):
        fail(
            "--idea must carry real intent (>= 10 chars; newlines allowed, other control characters not)"
        )
    for label, value in (("--description", description), ("--idea", idea)):
        m = PLACEHOLDER_RE.search(value)
        if m:
            fail(
                f"{label} contains {m.group(0)!r}, which collides with the template's "
                "{{TOKEN}} placeholders — rephrase it (e.g. lowercase or spaced braces)"
            )
    if args.owner:
        owner = args.owner.strip()
    elif args.local_only:
        fail("--owner is required with --local-only (no gh session to resolve it from)")
    else:
        proc = run(["gh", "api", "user", "--jq", ".login"], Path.cwd())
        owner = proc.stdout.strip()
        if proc.returncode != 0 or not owner:
            fail("could not resolve the GitHub owner - run `gh auth login` or pass --owner")
    if not OWNER_RE.match(owner):
        fail(f"--owner {owner!r} is not a valid GitHub owner (letters/digits/hyphens, no spaces)")
    gitignore_tpl = args.gitignore.strip()
    if not GITIGNORE_RE.match(gitignore_tpl):
        fail(
            f"--gitignore {gitignore_tpl!r} is not a valid template name (see gh api gitignore/templates)"
        )
    topics = list(DEFAULT_TOPICS) + [t.strip() for t in args.topics.split(",") if t.strip()]
    for t in topics:
        if not TOPIC_RE.match(t):
            fail(
                f"topic {t!r} is invalid (lowercase letters/digits/hyphens, must start alphanumeric, <= 35 chars)"
            )

    if args.template:
        template = args.template.resolve()
        if not (template / "README.md").is_file():
            fail(f"--template {template} does not look like a template (no README.md)")
    else:
        template = bundled_template(Path(__file__).resolve())
        if not (template / "README.md").is_file():
            fail(f"bundled template missing at {template} - reinstall the skill or pass --template")
    dest_parent = (args.dest or Path.cwd()).resolve()
    if not dest_parent.is_dir():
        fail(f"--dest {dest_parent} does not exist or is not a directory")
    dest = dest_parent / name
    if dest.exists():
        fail(f"{dest} already exists — pick another name or remove it first")
    remote = f"{owner}/{name}"

    # ---- will this project get a brain? Decided before anything is created. ----
    bk = brainkit_command(args.brainkit)
    brain = not args.no_brain and run([*bk, "setup", "--help"], dest_parent).returncode == 0
    if args.brain and not brain:
        fail(
            f"`{' '.join(bk)} setup --help` failed — brainkit 0.6 or later is not available. "
            "Install it (uv tool install git+https://github.com/Paldom/brainkit), or name it: "
            '--brainkit "uv run --directory <checkout> brainkit"'
        )
    if not brain and not args.no_brain:
        print(
            "NOTE: brainkit (0.6+) was not found, so this project has no brain: research goes "
            'in the repository\'s gitignored .local/. Pass --brainkit "<command>" to set one '
            "up, or --no-brain to silence this note.",
            file=sys.stderr,
        )
    brain_root = (args.brain_dir or Path.home() / BRAINS_DIRNAME / name).expanduser().resolve()
    if brain:
        # A name is one workspace on a machine, and a folder name is not an identity:
        # an existing workspace may be another project's. That is the owner's call.
        known = (registered_workspaces(bk, dest_parent) or {}).get(name)
        if known is not None or brain_root.exists():
            fail(
                f"a brainkit workspace for {name!r} already exists ({known or brain_root}). "
                "If it is this project's, scaffold with --no-brain and then run: "
                f"{attach_command(dest, name, bk, args)}\n  Otherwise pick another name."
            )

    tokens = {
        "{{REPO_NAME}}": name,
        "{{REPO_TITLE}}": " ".join(part.capitalize() for part in name.split("-")),
        "{{REPO_DESCRIPTION}}": description,
        "{{GITHUB_OWNER}}": owner,
        "{{YEAR}}": str(datetime.date.today().year),
        "{{IDEA}}": idea,
    }
    # The seeded goal prompt must stay within the /goal budget.
    prompt_tpl = template / ".local" / "PROMPT.md"
    if prompt_tpl.is_file():
        seeded = render(prompt_tpl.read_text(encoding="utf-8"), tokens)
        # With a brain the prompt names it, which takes room: count that version.
        final_len = len(prompt_with_brain(seeded, brain_root, template)[0] if brain else seeded)
        if final_len > GOAL_BUDGET:
            fail(
                f"the seeded .local/PROMPT.md would be {final_len} chars (max {GOAL_BUDGET}) - "
                f"shorten --idea by at least {final_len - GOAL_BUDGET} chars or trim the template prompt"
            )

    # ---- GitHub preflight + repo creation (default mode) ----
    created_remote: str | None = None
    if not args.local_only:
        if run(["gh", "--version"], dest_parent).returncode != 0:
            fail("gh CLI not found — install it (https://cli.github.com) or use --local-only")
        gh_auth_check(dest_parent)
        if run(["gh", "repo", "view", remote], dest_parent).returncode == 0:
            fail(
                f"https://github.com/{remote} already exists — pick another name or delete it first"
            )
        known = run(["gh", "api", "gitignore/templates", "--jq", ".[]"], dest_parent)
        if known.returncode == 0 and gitignore_tpl not in known.stdout.split():
            fail(
                f"--gitignore {gitignore_tpl!r} is not a GitHub template "
                f"(names are case-sensitive; see gh api gitignore/templates)"
            )
        if dest.exists():  # re-check right before creating (shrink the race window)
            fail(f"{dest} appeared while preparing — pick another name or remove it first")

        visibility = "--public" if args.public else "--private"
        proc = run(
            [
                "gh",
                "repo",
                "create",
                remote,
                visibility,
                "--description",
                description,
                "--gitignore",
                gitignore_tpl,
                "--license",
                "mit",
                "--add-readme",
                "--clone",
            ],
            dest_parent,
        )
        if proc.returncode != 0:
            # Never delete or claim ownership of a remote we can't prove this run
            # created; only clean the local folder if it is provably our clone.
            note = None
            if run(["gh", "repo", "view", remote], dest_parent).returncode == 0:
                note = (
                    f"NOTE: https://github.com/{remote} exists on GitHub. If this failed run "
                    f"created it (it did not exist during preflight), remove it:\n{delete_hint(remote)}"
                )
            local = dest if is_our_clone(dest, remote) else None
            if local is None and dest.exists():
                print(f"NOTE: left {dest} untouched (not created by this run)", file=sys.stderr)
            fail(
                f"gh repo create failed: {(proc.stderr or proc.stdout).strip()}",
                local,
                args.keep_on_fail,
                note,
            )
        created_remote = remote
        print((proc.stdout or "").strip() or f"Created https://github.com/{remote}")
        if not (dest / ".git").is_dir():
            fail(
                f"gh repo create did not clone into {dest} as expected",
                dest if is_our_clone(dest, remote) else None,
                args.keep_on_fail,
                f"NOTE: the remote repo https://github.com/{remote} was created by this run "
                f"and still exists.\n{delete_hint(remote)}",
            )
    else:
        try:
            dest.mkdir(parents=False, exist_ok=False)
        except OSError as exc:
            fail(f"could not create {dest}: {exc}")

    remote_note = (
        (
            f"NOTE: the remote repo https://github.com/{remote} was created by this run "
            f"and still exists.\n{delete_hint(remote)}"
        )
        if created_remote
        else None
    )
    args.brainkit_argv = bk if brain else None
    try:
        scaffold_into(template, dest, tokens, args, created_remote, remote_note, topics)
    except SystemExit:
        raise
    except Exception as exc:  # broad on purpose: the cleanup guarantee outranks specificity
        fail(f"unexpected error while scaffolding: {exc!r}", dest, args.keep_on_fail, remote_note)
    return 0


def scaffold_into(
    template: Path,
    dest: Path,
    tokens: dict,
    args,
    remote: str | None,
    remote_note: str | None,
    topics: list[str],
) -> None:
    name = tokens["{{REPO_NAME}}"]
    owner = tokens["{{GITHUB_OWNER}}"]
    keep = args.keep_on_fail

    # ---- overlay the bundled template into dest with token substitution ----
    leftover: list[str] = []
    for src in sorted(template.rglob("*")):
        rel = src.relative_to(template)
        if not src.is_file() or src.name in SKIP_FILES or SKIP_DIRS.intersection(rel.parts):
            continue
        if rel.name == "_gitignore":
            rel = rel.with_name(".gitignore")
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            text = src.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            shutil.copy2(src, target)  # binary asset: copy verbatim
            continue
        # json.dumps produces a quoted JSON string; strip the quotes to get the
        # escaped payload so quotes/backslashes can't corrupt manifests.
        if src.suffix == ".json":
            text = render(text, {t: json.dumps(v)[1:-1] for t, v in tokens.items()})
        else:
            text = render(text, tokens)
        if rel == Path(".gitignore") and target.is_file():
            text = merged_gitignore(target.read_text(encoding="utf-8"), text)
        if rel == Path("README.md") and args.no_attribution:
            text = ATTRIBUTION_RE.sub("", text)
        target.write_text(text, encoding="utf-8")
        for m in PLACEHOLDER_RE.finditer(text):
            leftover.append(f"{rel}: {m.group(0)}")
    if leftover:
        fail("unreplaced placeholder tokens:\n  " + "\n  ".join(leftover), dest, keep, remote_note)

    for script_dir in (dest / "scripts", dest / ".claude" / "hooks"):
        if script_dir.is_dir():
            for f in script_dir.glob("*.py"):
                f.chmod(f.stat().st_mode | 0o111)

    # ---- validate BEFORE any commit so broken scaffolds are never committed ----
    validator = dest / "scripts" / "validate_skills.py"
    proc = run([sys.executable, str(validator), "--root", str(dest)], dest)
    sys.stdout.write(proc.stdout)
    sys.stderr.write(proc.stderr)
    if proc.returncode != 0:
        fail("validator failed on the fresh scaffold (see report above)", dest, keep, remote_note)

    # ---- git: repo setup only. The script NEVER commits or pushes - the
    # overlay stays in the working tree for the owner to review and commit. ----
    branch = "main"
    if not args.no_git:
        if remote is None:  # local-only: init the repo (no commit)
            proc = run(["git", "init", "-b", "main"], dest)
            if proc.returncode != 0:  # git < 2.28 has no -b (or git is missing entirely)
                proc = run(["git", "init"], dest)
                if proc.returncode != 0:
                    fail(f"git init failed: {proc.stderr.strip()}", dest, keep, remote_note)
                proc = run(["git", "symbolic-ref", "HEAD", "refs/heads/main"], dest)
                if proc.returncode != 0:
                    fail(
                        f"could not set default branch to main: {proc.stderr.strip()}",
                        dest,
                        keep,
                        remote_note,
                    )
        else:
            got = run(["git", "symbolic-ref", "--short", "HEAD"], dest).stdout.strip()
            branch = got or branch
            if branch != "main":
                print(
                    f"WARNING: default branch is {branch!r}, not 'main' — CI push triggers and "
                    "the ruleset advice below assume main; consider renaming.",
                    file=sys.stderr,
                )

    # ---- repo polish (non-fatal): topics improve GitHub discoverability ----
    if remote is not None:
        cmd = ["gh", "repo", "edit", remote]
        for t in topics:
            cmd += ["--add-topic", t]
        proc = run(cmd, dest)
        if proc.returncode != 0:
            print(
                f"WARNING: could not set topics ({(proc.stderr or proc.stdout).strip()}) — "
                f"set them later with: gh repo edit {remote} --add-topic <topic>",
                file=sys.stderr,
            )

    # ---- the brain: last, because the repository is complete without it ----
    bk = args.brainkit_argv
    brain_root, why_not = (None, "")
    if bk:
        try:
            # The name was free when this run began; a workspace that turned up
            # under it since is not this project's just because of the name.
            brain_root, why_not = setup_brain(
                bk,
                dest,
                name,
                tokens,
                args.brain_dir,
                args.no_timer,
                named_by_owner=False,
                template=template,
            )
        except Exception as exc:  # broad on purpose: the repository is done and must survive
            brain_root, why_not = None, f"{type(exc).__name__}: {exc}"
    said = shlex.join(bk) if bk else ""
    if bk and brain_root is None:
        made = (args.brain_dir or Path.home() / BRAINS_DIRNAME / name).expanduser()
        print(
            f"\nWARNING: the repository is ready, but its brain was not set up: {why_not}\n"
            + (
                f"  brainkit did make the workspace at {made} (with its timer, unless you "
                "declined it); what is missing is its link to this repository.\n"
                if (made / "brainkit.toml").is_file()
                else ""
            )
            + f"  Finish it later (safe to repeat): {attach_command(dest, name, bk, args)}\n"
            "  Until then the goal prompt reads .local/ only, and research goes there.",
            file=sys.stderr,
        )

    if remote is not None:
        print(
            f"\nCreated: https://github.com/{remote} ({'public' if args.public else 'private'}) — "
            "scaffold left UNCOMMITTED for your review"
        )
    print(f"Scaffolded: {dest}")
    if brain_root:
        ws = f"{said} --workspace {name}"
        timer = (
            "brainkit's timer was NOT installed by this run; if one already runs on this "
            "machine it serves this workspace too"
            if args.no_timer
            else "brainkit's timer is installed (one for every workspace on this machine)"
        )
        print(f"Brain:      {brain_root}  (private; this repository is its target `skills`)")
        print("  `brainkit setup` turned these on - they are brainkit's defaults, yours to change")
        print(f"  in {brain_root}/brainkit.toml:")
        print(f"   - {timer};")
        print("   - new material is private (`restricted`) until you label it public, research")
        print("     included: brainkit's own updates to the repository see only public notes;")
        print("   - page drafting (`compile`, 19:00) runs your agent CLI on new records - drafts")
        print("     wait for your approval, the runs use your quota;")
        now, _ = settings(bk, brain_root, dest)  # say what is so, not what was meant
        if table(now or {}, "jobs", "update").get("enabled"):
            print("   - (added by this scaffold) `update`, 07:00: when a public note changed, your")
            print(
                "     agent CLI writes a plan for the repository - nothing changes until you apply it;"
            )
        if not table(now or {}, "sessions").get("records"):
            print(
                "   - sessions in this repository are captured, but NOT filed as searchable records:"
            )
            print(
                "     this scaffold turned `[sessions] records` off, because a filed session quotes"
            )
            print("     the files it wrote and brainkit's check before a push would flag them.")
        print(f"  Check the machine: {ws} doctor")
    print("Next steps:")
    print("  1. review the scaffold, then commit + push it yourself:")
    print(
        f"     git -C {name} add -A && git -C {name} commit -m 'chore: scaffold {name}'"
        + (f" && git -C {name} push" if remote is not None else "")
    )
    if brain_root:
        print("  2. put research into the brain - nothing goes into the repository:")
        print(f"       {ws} ingest <researchkit-run>      # a finished run, now")
        print(f'       researchkit "<topic>" --brain {name}     # new research, straight in')
        print(f"       cp notes.md talk.vtt {brain_root}/drop/   # anything else: the timer")
        print(f"                                              # takes it; or now: {ws} drop")
        opener = Path(__file__).resolve().with_name("open_research.py")
        print("     then say which runs the skills may be built from (it lists them first):")
        print(f"       python3 {opener} --workspace {name} --brainkit {shlex.quote(said)}")
    else:
        print(f"  2. (optional) drop research/sources into {name}/.local/")
    print(f"  3. cd {name} && claude")
    print("  4. paste the contents of .local/PROMPT.md (starts with /goal)")
    step = 5
    if brain_root:
        print(
            f"  {step}. keeping the skills current, and the gate for an update: {brain_root}/README.md"
        )
        print("     (brainkit builds updates on the pushed branch: push the scaffold first)")
        step += 1
    if remote is None:
        print(
            f"  {step}. publish later: gh repo create {owner}/{name} --private --source {name} --push"
        )
        step += 1
    if not args.public:
        print(
            f"  {step}. when ready to go public: gh repo edit {owner}/{name} --visibility public"
            " --accept-visibility-change-consequences"
        )
        step += 1
    print(
        f"  {step}. then on GitHub: enable Private Vulnerability Reporting (public repos only;"
        " Settings -> Advanced Security)"
    )
    print(
        f"     and add a ruleset on {branch}: require PR + code-owner review + the `validate` check,"
        " block force pushes"
    )
    if bk and brain_root is None and args.brain:
        print(f"ERROR: --brain was required. The repository at {dest} is complete and was kept.")
        sys.exit(1)
    print(f"SCAFFOLD OK: {dest}")


if __name__ == "__main__":
    sys.exit(main())
