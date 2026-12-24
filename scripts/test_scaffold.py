#!/usr/bin/env python3
"""Self-check for create-skill-repo's scaffolder, offline.

Run: python3 scripts/test_scaffold.py

Every case is built with `--local-only` (no GitHub). The brain step runs against
a stand-in for the brainkit CLI, so the test pins what the scaffolder does around
`brainkit setup` - the repository first and unchanged, the workspace beside it,
what is appended to the profile, what happens when the brain step fails - without
brainkit installed and without touching this machine's real workspaces.
"""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "skills" / "create-skill-repo" / "scripts"
SCAFFOLD = SCRIPTS / "scaffold.py"
ATTACH = SCRIPTS / "attach_brain.py"
OPEN = SCRIPTS / "open_research.py"

# The profile the real `brainkit setup` writes into a new workspace (0.6.0).
REAL_PROFILE = """[workspace]
name = "NAME"
bundle = "brain"

[intake]
sensitivity = "restricted"

[sessions]
records = true

[jobs.compile]
enabled = true
"""

# Just enough of brainkit 0.6 for the scripts: `setup`, `workspaces`, `config`,
# `targets`, `label`. Its "machine registry" is a file beside the script, so
# nothing real is read. It says what the real one says - `config` is the profile
# merged with the machine-local file, as JSON under two `#` lines - and marker
# files beside it make it fail in the ways that matter. Like brainkit itself it
# needs Python 3.11 (`tomllib`); the scripts under test do not.
FAKE_BRAINKIT = """
import json
import sys
import tomllib
from pathlib import Path
here = Path(__file__).resolve().parent
registry = here / "registry.tsv"
args = sys.argv[1:]
(here / "calls.log").open("a").write(" ".join(args) + "\\n")
if args == ["setup", "--help"]:
    sys.exit(0)
if args == ["workspaces"]:
    print(registry.read_text() if registry.exists() else "No workspaces registered", end="")
    sys.exit(0)
if args[0] == "setup":
    if (here / "fail-setup").exists():
        print("Error: the workspace would land inside a Git checkout", file=sys.stderr)
        sys.exit(1)
    name, repo = args[1], args[args.index("--repo") + 1]
    known = dict(ln.split("\\t") for ln in registry.read_text().splitlines()) if registry.exists() else {}
    root = Path(args[args.index("--dir") + 1]) if "--dir" in args else None
    root = root or Path(known.get(name) or here.parent / "brains" / name)
    (root / ".brainkit").mkdir(parents=True, exist_ok=True)
    (root / "drop").mkdir(exist_ok=True)
    print("Workspace %r at %s (this machine, mac, writes it)" % (name, root))
    if not (root / "brainkit.toml").exists():  # like the real one: safe to run again
        (root / "brainkit.toml").write_text((here / "profile.toml").read_text().replace("NAME", name))
        (root / "RULES.md").write_text("# Rules\\n")
        registry.open("a").write("%s\\t%s\\n" % (name, root))
        print("  wrote brainkit.toml")
    if (here / "corrupt-profile").exists():
        (root / "brainkit.toml").write_bytes(b"\\xff\\xfe not text")
    local = root / ".brainkit" / "local.toml"
    if not local.exists() or repo not in local.read_text():
        local.open("a").write('[repos.%s]\\npath = "%s"\\n' % (Path(repo).name, repo))
    sys.exit(0)
assert args[0] == "--workspace", args
if args[2] == "config":
    root = Path(args[1])
    # "corrupt-profile": brainkit copes with a profile these scripts cannot decode.
    layers = [{} if (here / "corrupt-profile").exists() else tomllib.loads((root / "brainkit.toml").read_text())]
    local = root / ".brainkit" / "local.toml"
    layers += [tomllib.loads(local.read_text())] if local.exists() else []
    if args[3:] == ["jobs.update"]:
        mine = layers[0].get("jobs", {}).get("update")
        print("%s  (%s)" % (json.dumps(mine or {"run": "update", "enabled": False}), "profile" if mine else "built-in"))
        sys.exit(0)
    merged = {"repos": {}, "targets": {}, "jobs": {}, "sessions": {"records": False}}
    for layer in layers:
        for key, value in layer.items():
            merged[key] = {**merged.get(key, {}), **value}
    print("# workspace %s at %s" % (root.name, root))
    print("# machine mac (writer); machine config: %s" % here)
    print(json.dumps(merged, indent=1, sort_keys=True))
    sys.exit(0)
if args[2] == "label":
    hits = list(Path(args[1]).glob("brain/notes/*/%s.md" % args[3]))
    assert len(hits) == 1 and args[4] == "public", args
    text = hits[0].read_text().replace('sensitivity: "restricted"', 'sensitivity: "public"')
    hits[0].write_text(text)
    sys.exit(0)
assert args[2] == "targets", args
if (here / "reject-targets").exists():
    print("Error: brainkit.toml: bad table", file=sys.stderr)
    sys.exit(2)
print("skills  public  plan  up to date")
"""

COMMON = [
    "--local-only",
    "--owner",
    "example",
    "--description",
    "Skills that make agents design paginated list APIs the way production needs.",
    "--idea",
    "Agents keep proposing offset pagination for large, changing collections.",
]


class Bench:
    """A temp folder with a code area, a brains area and a stand-in brainkit."""

    def __init__(self) -> None:
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        (self.tmp / "code").mkdir()
        self.fake = self.tmp / "fake" / "brainkit.py"
        self.fake.parent.mkdir()
        self.fake.write_text(FAKE_BRAINKIT, encoding="utf-8")
        (self.fake.parent / "profile.toml").write_text(REAL_PROFILE, encoding="utf-8")
        self.repo = self.tmp / "code" / "demo-skills"
        self.brain = self.tmp / "brains" / "demo-skills"

    def marker(self, name: str) -> Path:
        path = self.fake.parent / name
        path.write_text("", encoding="utf-8")
        return path

    def scaffold(self, *extra: str, brainkit: bool = True) -> subprocess.CompletedProcess:
        argv = [sys.executable, str(SCAFFOLD), "demo-skills", "--dest", str(self.tmp / "code")]
        argv += [*COMMON, "--brain-dir", str(self.brain), *extra]
        argv += ["--brainkit", f"{sys.executable} {self.fake}" if brainkit else "false"]
        return subprocess.run(argv, capture_output=True, text=True, check=False)

    def attach(self, *extra: str, repo: Path | None = None) -> subprocess.CompletedProcess:
        argv = [sys.executable, str(ATTACH), str(repo or self.repo), *extra]
        argv += ["--brainkit", f"{sys.executable} {self.fake}"]
        return subprocess.run(argv, capture_output=True, text=True, check=False)

    def open_research(self, *runs: str) -> subprocess.CompletedProcess:
        argv = [sys.executable, str(OPEN), "--workspace", "demo-skills", *runs]
        argv += ["--brainkit", f"{sys.executable} {self.fake}"]
        return subprocess.run(argv, capture_output=True, text=True, check=False)

    def note(self, level: str, slug: str, run: str) -> Path:
        """A synthesis or source note as brainkit files one, private."""
        path = self.brain / "brain" / "notes" / level / f"{slug}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        head = f'slug: "{slug}"\nproject: "{run}"\nsensitivity: "restricted"\n'
        path.write_text(f"---\n{head}---\n\nbody\n", encoding="utf-8")
        return path

    def existing_repo(self, path: Path | None = None) -> Path:
        """A skills repository made before the brain: a checkout that ignores `.local/`."""
        path = path or self.repo
        (path / "skills").mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(path)], check=True)
        (path / ".gitignore").write_text(".local/*\n", encoding="utf-8")
        return path

    def profile(self) -> str:
        return (self.brain / "brainkit.toml").read_text(encoding="utf-8")

    def calls(self) -> str:
        log = self.fake.parent / "calls.log"
        return log.read_text(encoding="utf-8") if log.exists() else ""

    def close(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)


def test_without_a_brain_the_flow_is_the_old_one() -> None:
    bench = Bench()
    try:
        done = bench.scaffold("--no-brain")
        assert done.returncode == 0, done.stderr
        assert done.stdout.strip().endswith(f"SCAFFOLD OK: {bench.repo}")
        prompt = (bench.repo / ".local" / "PROMPT.md").read_text(encoding="utf-8")
        assert prompt.startswith("/goal ") and "offset pagination" in prompt
        assert "Sources: read ALL of `.local/` recursively" in prompt
        assert "BRAIN FIRST" not in prompt and "--workspace" not in prompt
        assert not (bench.repo / ".local" / "BRAIN.md").exists()
        assert "live_evals.py" in prompt, "measuring the skills is part of the goal"
        # What judges a /goal sees the conversation only, so the proof has to be put
        # there; and a goal without a way out runs on when quota or a login is gone.
        assert "run these commands last" in prompt and "`git log -1 --oneline`" in prompt
        assert "\nStop - park an item" in prompt and "after 40 turns" in prompt
        assert "`.local/dropped/`" in prompt, "nothing is committed, so nothing is deleted"
        # `make check` fails a README without an icon, and the pick is the owner's.
        assert "do not wait for it" in prompt
        assert "/advise-max" in prompt and "/cross" not in prompt
        assert (bench.repo / "scripts" / "live_evals.py").is_file() and (
            bench.repo / ".git"
        ).is_dir()
        assert not (bench.repo / ".ruff_cache").exists(), "tool caches are not part of a scaffold"
        assert bench.calls() == "" and not bench.brain.exists()
    finally:
        bench.close()


def test_with_brainkit_the_repo_is_unchanged_and_the_brain_sits_beside_it() -> None:
    bench = Bench()
    try:
        done = bench.scaffold("--no-timer")
        assert done.returncode == 0, done.stderr
        assert done.stdout.strip().endswith(f"SCAFFOLD OK: {bench.repo}")
        # The repository is where it always was, with the goal prompt in .local/.
        assert (bench.repo / "skills").is_dir() and (bench.repo / ".git").is_dir()
        prompt = (bench.repo / ".local" / "PROMPT.md").read_text(encoding="utf-8")
        assert prompt.startswith("/goal ") and "live_evals.py" in prompt and len(prompt) <= 4000
        assert len(prompt) - len("offset pagination") <= 3600, "room for an idea of 400 characters"
        # The prompt names the brain where it cannot be missed, and leaves the
        # commands to the note (they are this machine's, and long).
        said = f"Sources - BRAIN FIRST: this project's private brain is {bench.brain} ("
        assert said in prompt and "Reach it only as `.local/BRAIN.md` says" in prompt
        assert "for the idea, then for each skill" in prompt, "asked per skill, not once"
        assert "4. Per skill: sources first, then eval-first" in prompt, "and the method says so"
        # A skill that spares the owner a long prompt counts, and only a short
        # test request can show it: both are said where the skills are decided.
        assert "or the same result from a one-line request" in prompt
        assert "prompts as short as I would type" in prompt
        # "Primary" stays the word for public primary sources (step 2), and one
        # unanswered question is a gap to research, not a reason to stop.
        assert "PRIMARY" not in prompt and "nothing at all, STOP" in prompt
        assert "Sources: " not in prompt and "--workspace" not in prompt
        # The brain announces itself in the private area the prompt already reads.
        note = (bench.repo / ".local" / "BRAIN.md").read_text(encoding="utf-8")
        assert "brainkit.py --workspace demo-skills --max-sensitivity public context" in note
        assert f"{bench.brain}/raw/research/" in note and "open_research.py" in note
        ignored = subprocess.run(
            ["git", "check-ignore", "-q", ".local/BRAIN.md"], cwd=bench.repo, check=False
        )
        assert ignored.returncode == 0, (
            "the note carries a machine path: it must never be committed"
        )
        # brainkit set the project up: name and repository named, timer left alone.
        setup = f"setup demo-skills --repo {bench.repo} --dir {bench.brain} --no-timer"
        assert setup in bench.calls(), bench.calls()
        # Nothing of the brain is inside the repository, and nothing committed tells
        # a session how to query it: only the private note does, under the ceiling.
        assert not (bench.repo / "brainkit.toml").exists()
        agents = (bench.repo / "AGENTS.md").read_text(encoding="utf-8")
        assert "brainkit-pointer" not in agents and "brainkit workspace, `" not in agents
        assert "brainkit context" not in agents and "brainkit brief" not in agents
        # The one thing brainkit could not know: the repository is the target.
        profile = bench.profile()
        for line in (
            "[targets.skills]",
            'repo = "demo-skills"',
            'audience = "public"',
            'visibility = "public"',
            'update = "plan"',
            'check = ["make", "check"]',
            'guide = "targets/skills.md"',
            "[jobs.update]\nenabled = true",
        ):
            assert line in profile, line
        assert "[repos." not in profile, (
            "the repo mapping stays machine-local (a join maps its own)"
        )
        # brainkit's own policy survives, with one default changed - and said.
        assert '[intake]\nsensitivity = "restricted"' in profile
        assert "[jobs.compile]\nenabled = true" in profile
        assert "records = false" in profile and "records = true" not in profile
        assert "NOT filed as searchable records" in done.stdout
        assert "Unmeasured:" in (bench.brain / "targets" / "skills.md").read_text(encoding="utf-8")
        assert "This project" in (bench.brain / "RULES.md").read_text(encoding="utf-8")
        readme = (bench.brain / "README.md").read_text(encoding="utf-8")
        assert "--workspace demo-skills" in readme and "{{" not in readme + profile + prompt + note
        for told in (
            f"{bench.brain}/drop/",
            "ingest <researchkit-run>",
            "open_research.py",
            "19:00",
        ):
            assert told in done.stdout, f"the hand-off must mention {told}"
    finally:
        bench.close()


def test_requiring_brainkit_without_it_fails_before_anything_is_created() -> None:
    bench = Bench()
    try:
        done = bench.scaffold("--brain", brainkit=False)
        assert done.returncode == 1 and "brainkit 0.6 or later is not available" in done.stderr
        assert not bench.repo.exists()
        # Without --brain the same situation falls back, and says so.
        done = bench.scaffold(brainkit=False)
        assert done.returncode == 0 and "has no brain" in done.stderr
        assert (bench.repo / ".local" / "PROMPT.md").is_file() and not bench.brain.exists()
    finally:
        bench.close()


def test_an_existing_workspace_of_that_name_is_the_owners_call() -> None:
    bench = Bench()
    try:
        (bench.fake.parent / "registry.tsv").write_text(
            "demo-skills\t/elsewhere\n", encoding="utf-8"
        )
        done = bench.scaffold()
        assert done.returncode == 1 and "already exists (/elsewhere)" in done.stderr, done.stderr
        assert "attach_brain.py" in done.stderr, "the way to use that workspace is named"
        assert not bench.repo.exists(), "refused before the repository was created"
        assert "setup demo-skills --repo" not in bench.calls()
    finally:
        bench.close()


def test_a_failed_brain_step_never_costs_the_repository_and_can_be_finished() -> None:
    bench = Bench()
    try:
        marker = bench.marker("fail-setup")
        done = bench.scaffold("--no-timer")
        assert done.returncode == 0, done.stderr
        assert "its brain was not set up" in done.stderr and "inside a Git checkout" in done.stderr
        # The way to finish it is given, with the choices this run was given.
        assert f"attach_brain.py {bench.repo} --name demo-skills --brainkit" in done.stderr
        assert f"--brain-dir {bench.brain} --no-timer" in done.stderr
        assert done.stdout.strip().endswith(f"SCAFFOLD OK: {bench.repo}")
        # Nothing in the repository may point a session at a brain that was never finished.
        assert not (bench.repo / ".local" / "BRAIN.md").exists()
        goal = bench.repo / ".local" / "PROMPT.md"
        assert "BRAIN FIRST" not in goal.read_text(encoding="utf-8")
        # Later, the same step again - and again: nothing is written twice.
        marker.unlink()
        for _ in range(2):
            again = bench.attach("--brain-dir", str(bench.brain), "--no-timer")
            assert again.returncode == 0, again.stderr
            assert again.stdout.strip().endswith(f"BRAIN OK: {bench.brain}")
        profile = bench.profile()
        assert profile.count("[targets.skills]") == 1 and 'repo = "demo-skills"' in profile
        assert profile.count("[jobs.update]") == 1
        assert (bench.brain / "RULES.md").read_text(encoding="utf-8").count("This project") == 1
        assert (bench.repo / ".local" / "BRAIN.md").is_file()
        assert goal.read_text(encoding="utf-8").count("BRAIN FIRST") == 1, (
            "said once, by the attach"
        )
    finally:
        bench.close()
    bench = Bench()
    try:
        bench.marker("fail-setup")
        done = bench.scaffold("--brain")
        assert done.returncode == 1 and "SCAFFOLD OK" not in done.stdout
        assert "is complete and was kept" in done.stdout and bench.repo.is_dir()
    finally:
        bench.close()


def test_a_crash_in_the_brain_step_keeps_the_repository_too() -> None:
    bench = Bench()
    try:
        # brainkit "succeeds" and reads its profile, but this script cannot decode it.
        bench.marker("corrupt-profile")
        done = bench.scaffold()
        assert done.returncode == 0, done.stderr
        assert "UnicodeDecodeError" in done.stderr and "its brain was not set up" in done.stderr
        assert (bench.repo / "scripts" / "validate_skills.py").is_file(), "the repository survived"
        assert done.stdout.strip().endswith(f"SCAFFOLD OK: {bench.repo}")
    finally:
        bench.close()


def test_a_profile_brainkit_rejects_is_put_back() -> None:
    bench = Bench()
    try:
        marker = bench.marker("reject-targets")
        done = bench.scaffold()
        assert done.returncode == 0 and "the profile was put back" in done.stderr, done.stderr
        assert "brainkit did make the workspace" in done.stderr, "a half-made brain is said"
        before = REAL_PROFILE.replace("NAME", "demo-skills").split("[sessions]")
        profile = bench.profile()
        assert profile.startswith(before[0]) and profile.endswith(before[1].split("true\n", 1)[1])
        assert "[targets.skills]" not in profile, "the addition brainkit refused is gone"
        assert not (bench.repo / ".local" / "BRAIN.md").exists()
        assert not (bench.brain / "targets").exists(), (
            "nothing was added to a workspace left unfinished"
        )
        # What this run decided for the workspace it made holds for the retry:
        # session records stay off, though the workspace is no longer new.
        marker.unlink()
        again = bench.attach("--brain-dir", str(bench.brain))
        assert again.returncode == 0, again.stderr
        assert "records = false" in bench.profile() and "private records" not in again.stderr
    finally:
        bench.close()


def test_attaching_never_takes_over_another_projects_brain_or_the_owners_edits() -> None:
    bench = Bench()
    try:
        assert bench.scaffold("--no-timer").returncode == 0
        # The owner edits the guide; attaching again must leave it alone.
        guide = bench.brain / "targets" / "skills.md"
        guide.write_text("my own rules\n", encoding="utf-8")
        assert bench.attach().returncode == 0
        assert guide.read_text(encoding="utf-8") == "my own rules\n"
        # A second repository cannot claim the workspace's `skills` target - and is
        # stopped BEFORE brainkit maps it into that workspace.
        other = bench.existing_repo(bench.tmp / "code" / "other-skills")
        done = bench.attach("--name", "demo-skills", repo=other)
        assert done.returncode == 1 and "another project's brain" in done.stderr, done.stderr
        assert f"--repo {other}" not in bench.calls(), "brainkit setup must not have run for it"
        assert bench.attach(repo=bench.tmp).returncode == 1, "not a skills repository"
    finally:
        bench.close()


def test_a_folder_name_is_not_an_identity() -> None:
    bench = Bench()
    try:
        # A workspace called "demo-skills" exists, with no skills target, for some
        # other project. A repository that merely has the same folder name must
        # not be filed into it - unless its owner says the name out loud.
        (bench.brain / ".brainkit").mkdir(parents=True)
        (bench.brain / "brainkit.toml").write_text(
            REAL_PROFILE.replace("NAME", "demo-skills"), encoding="utf-8"
        )
        (bench.brain / "RULES.md").write_text("# Rules\n", encoding="utf-8")
        (bench.fake.parent / "registry.tsv").write_text(
            f"demo-skills\t{bench.brain}\n", encoding="utf-8"
        )
        bench.existing_repo()
        done = bench.attach()
        assert done.returncode == 1 and "not linked to it" in done.stderr, done.stderr
        assert "setup demo-skills" not in bench.calls()
        assert "[targets.skills]" not in bench.profile()
        named = bench.attach("--name", "demo-skills")
        assert named.returncode == 0, named.stderr
        assert "[targets.skills]" in bench.profile()
        # An existing workspace's policy is the owner's: it is reported, not rewritten.
        assert "records = true" in bench.profile() and "private records" in named.stderr
    finally:
        bench.close()


def test_a_folder_given_with_brain_dir_is_checked_like_a_registered_one() -> None:
    bench = Bench()
    try:
        # Another project's workspace that this machine's registry does not list:
        # `brainkit setup --dir` would adopt it and map the repository into it.
        (bench.brain / ".brainkit").mkdir(parents=True)
        (bench.brain / "brainkit.toml").write_text(
            REAL_PROFILE.replace("NAME", "theirs") + '\n[targets.skills]\nrepo = "theirs"\n',
            encoding="utf-8",
        )
        (bench.brain / ".brainkit" / "local.toml").write_text(
            f'[repos.theirs]\npath = "{bench.tmp}/code/theirs"\n', encoding="utf-8"
        )
        bench.existing_repo()
        (bench.tmp / "code" / "theirs").mkdir()
        done = bench.attach("--name", "demo-skills", "--brain-dir", str(bench.brain))
        assert done.returncode == 1 and "another project's brain" in done.stderr, done.stderr
        # Its repository gone from that path, it may be this one, moved: say how to tell brainkit.
        (bench.tmp / "code" / "theirs").rmdir()
        done = bench.attach("--name", "demo-skills", "--brain-dir", str(bench.brain))
        assert done.returncode == 1 and "correct its path ([repos.theirs]" in done.stderr
        assert "setup demo-skills" not in bench.calls(), "refused before brainkit mapped anything"
        # The folder that HOLDS workspaces is not one: `--dir` there would make it a brain.
        done = bench.attach("--name", "demo-skills", "--brain-dir", str(bench.brain.parent))
        assert done.returncode == 1 and "is not a brainkit workspace" in done.stderr, done.stderr
        assert "setup demo-skills" not in bench.calls()
    finally:
        bench.close()


def test_the_goal_prompt_is_the_owners_and_never_outgrows_a_goal() -> None:
    bench = Bench()
    try:
        # An idea that fits the prompt, but not once the prompt also names the brain:
        # refused before anything is created, and fine without a brain.
        argv = [sys.executable, str(SCAFFOLD), "demo-skills", "--dest", str(bench.tmp / "code")]
        # Sized from the template: a fixed length passed or failed with the temp path's.
        template = (SCAFFOLD.parents[1] / "assets/template/.local/PROMPT.md").read_text("utf-8")
        idea = "x" * (4000 - len(template))
        argv += [*COMMON[:-1], idea, "--brain-dir", str(bench.brain)]
        tight = [*argv, "--brainkit", f"{sys.executable} {bench.fake}"]
        done = subprocess.run(tight, capture_output=True, text=True, check=False)
        assert done.returncode == 1 and "shorten --idea" in done.stderr, done.stderr
        assert not bench.repo.exists() and "setup demo-skills" not in bench.calls()
        done = subprocess.run([*argv, "--no-brain"], capture_output=True, text=True, check=False)
        assert done.returncode == 0, done.stderr
        # A brain attached to that repository cannot fit its line in either: the
        # brain is set up all the same, the prompt is left byte for byte, and the
        # note says why and what the line is.
        goal = bench.repo / ".local" / "PROMPT.md"
        seeded = goal.read_bytes()
        done = bench.attach("--brain-dir", str(bench.brain))
        assert done.returncode == 0 and "a /goal holds 4000" in done.stderr, done.stderr
        assert "Sources - BRAIN FIRST: this project's private brain is" in done.stderr
        assert goal.read_bytes() == seeded and (bench.repo / ".local" / "BRAIN.md").is_file()
        # The owner rewords the sources line: the prompt is theirs, and stays so.
        mine = seeded.decode("utf-8").replace("Sources: read ALL", "Sources: skim")
        goal.write_text(mine.replace(idea, "short idea"), encoding="utf-8")
        mine = goal.read_text(encoding="utf-8")
        done = bench.attach("--brain-dir", str(bench.brain))
        assert done.returncode == 0 and "no sources line as the scaffold writes it" in done.stderr
        assert goal.read_text(encoding="utf-8") == mine
    finally:
        bench.close()


def test_a_brain_that_moved_is_named_where_it_is_now() -> None:
    bench = Bench()
    try:
        assert bench.scaffold("--no-timer").returncode == 0
        goal = bench.repo / ".local" / "PROMPT.md"
        assert f"private brain is {bench.brain} (" in goal.read_text(encoding="utf-8")
        # An idea may quote the stock line; only the line itself is ever replaced.
        other = bench.tmp / "brains" / "second"
        done = bench.attach("--name", "second", "--brain-dir", str(other))
        assert done.returncode == 0, done.stderr
        prompt = goal.read_text(encoding="utf-8")
        assert f"private brain is {other} (" in prompt and str(bench.brain) not in prompt
        assert prompt.count("BRAIN FIRST") == 1 and "was not changed" not in done.stderr
    finally:
        bench.close()


def test_a_repository_that_would_commit_the_note_gets_no_brain() -> None:
    bench = Bench()
    try:
        bench.existing_repo()
        (bench.repo / ".gitignore").write_text("", encoding="utf-8")
        done = bench.attach("--brain-dir", str(bench.brain))
        assert done.returncode == 1 and "Git does not ignore" in done.stderr, done.stderr
        assert "setup demo-skills" not in bench.calls(), "settled before anything is made"
    finally:
        bench.close()


def test_the_workspace_is_read_as_brainkit_reads_it() -> None:
    bench = Bench()
    try:
        # A workspace that is a Git repository of its own (brainkit's git mode) and
        # already has a target, spelled as a dotted key no header pattern would see.
        (bench.brain / ".brainkit").mkdir(parents=True)
        (bench.brain / ".git").mkdir()
        (bench.brain / "brainkit.toml").write_text(
            'targets.docs.update = "apply"\n' + REAL_PROFILE.replace("NAME", "demo-skills"),
            encoding="utf-8",
        )
        (bench.brain / "RULES.md").write_text("# Rules\n", encoding="utf-8")
        (bench.fake.parent / "registry.tsv").write_text(
            f"demo-skills\t{bench.brain}\n", encoding="utf-8"
        )
        bench.existing_repo()
        done = bench.attach("--name", "demo-skills")
        assert done.returncode == 0, done.stderr
        profile = bench.profile()
        assert "[targets.skills]" in profile
        # The morning job would run the other target too: it is the owner's to turn on.
        assert "[jobs.update]" not in profile
        # A workspace INSIDE a code checkout is another matter.
        (bench.tmp / "brains" / ".git").mkdir()
        inside = bench.attach("--name", "demo-skills")
        assert inside.returncode == 1 and "inside the Git checkout" in inside.stderr, inside.stderr
    finally:
        bench.close()


def test_research_is_opened_run_by_run_and_only_its_synthesis() -> None:
    bench = Bench()
    try:
        assert bench.scaffold("--no-timer").returncode == 0
        assert bench.open_research("run-a").returncode == 1, "nothing there to open is not success"
        topic = bench.note("topics", "pagination-topic", "run-a")
        report = bench.note("reports", "pagination-report", "run-a")
        other = bench.note("topics", "pricing-topic", "run-b")
        child = bench.note("reports", "pagination-sub-report", "run-a/sub_01")
        source = bench.note("sources", "0a1b-example", "run-a")
        listed = bench.open_research()
        assert listed.returncode == 0 and " label " not in bench.calls()
        assert "private        0/2   run-a" in listed.stdout and "run-b" in listed.stdout, (
            listed.stdout
        )
        assert bench.open_research("run-zzz").returncode == 1, "an unknown run is an error"
        done = bench.open_research("run-a")
        assert done.returncode == 0 and "run-a: 2 note(s) now public" in done.stdout, done.stderr
        assert "run-a/sub_01" in done.stdout, "a sub-run is named, and left as it was"
        for path, label in (
            (topic, "public"),
            (report, "public"),
            (other, "restricted"),
            (child, "restricted"),
        ):
            assert f'sensitivity: "{label}"' in path.read_text(encoding="utf-8"), path.name
        # The archived pages are never opened: a passage copied from one must still be caught.
        assert 'sensitivity: "restricted"' in source.read_text(encoding="utf-8")
        again = bench.open_research("run-a")
        assert "0 note(s) now public, 2 already were" in again.stdout
        # Named together, the sub-run is opened too - and not reported as left behind.
        both = bench.open_research("run-a", "run-a/sub_01")
        assert both.returncode == 0 and "left as they were" not in both.stdout, both.stdout
        assert 'sensitivity: "public"' in child.read_text(encoding="utf-8")
        assert "open           2/2   run-a" in bench.open_research().stdout
    finally:
        bench.close()


if __name__ == "__main__":
    if importlib.util.find_spec("tomllib") is None:
        # brainkit itself needs 3.11; the scripts under test run on 3.10.
        print("SKIP: the stand-in brainkit needs Python 3.11+ (tomllib)")
        sys.exit(0)
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print(f"ok  {t.__name__}")
    print(f"OK: {len(tests)} passed")
