#!/usr/bin/env python3
"""Self-check for skills/quick-picks/scripts/picks.py. Standard library only.

The page itself needs a browser: scripts/test_picks_page.py (`make page`, local only).
"""

from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import re
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "skills/quick-picks/scripts/picks.py"
spec = importlib.util.spec_from_file_location("picks", SCRIPT)
assert spec and spec.loader
picks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(picks)
picks.webbrowser.open = lambda *_: True

SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 9"></svg>'


def sample() -> dict:
    steps = {n: {"show": n, "rule": f"Pale text: {n}."} for n in ("not", "bit", "very")}
    pair = {n: {"image": f"{n}.svg", "alt": n, "rule": f"Put {n} first."} for n in ("a", "b")}
    ticks = {n: {"show": n, "rule": f"Add {n}."} for n in ("date", "name")}
    return {
        "skill": "zorblax-card",
        "round": "2026-12-23-1",
        "for": "a skill that draws cards",
        "cards": [
            {"id": "lead", "request": "draw a card", "ask": "Which first?", "options": pair},
            {
                "id": "pale",
                "request": "check this",
                "finding": "The date is too pale.",
                "image": "a.svg",
                "alt": "the card",
                "mark": [10, 80, 20, 10],
                "ask": "How relevant is this?",
                "scale": True,
                "options": steps,
            },
            {
                "id": "extras",
                "about": "A card.",
                "ask": "What else?",
                "many": True,
                "options": ticks,
            },
        ],
    }


def refused(folder: Path, change) -> str:
    data = sample()
    change(data)
    (folder / "round.json").write_text(json.dumps(data))
    try:
        picks.load(folder / "round.json")
    except picks.RoundError as exc:
        return str(exc)
    return ""


def status(url: str, body: bytes | None = None) -> int:
    try:
        return urllib.request.urlopen(url, data=body, timeout=5).status  # noqa: S310 - our own 127.0.0.1 server
    except urllib.error.HTTPError as exc:
        return exc.code


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "picks" / "open" / "zorblax-card"
        folder.mkdir(parents=True)
        for name in ("a", "b"):
            (folder / f"{name}.svg").write_text(SVG)
        (folder.parent.parent / "secret.svg").write_text(SVG)
        file = folder / "round.json"

        # a good round passes; each fault is named
        assert refused(folder, lambda d: None) == ""
        for expected, change in {
            "`rule` is missing": lambda d: d["cards"][0]["options"]["a"].pop("rule"),
            "`alt` is missing": lambda d: d["cards"][0]["options"]["b"].pop("alt"),
            "no picture at": lambda d: d["cards"][0]["options"]["b"].update(image="gone.png"),
            "is not beside the round": lambda d: d["cards"][1].update(image="../../secret.svg"),
            "kebab-case and used once": lambda d: d["cards"][2].update(id=1),
            "not a PNG": lambda d: d["cards"][1].update(image="round.json"),
            "do not mix": lambda d: d["cards"][0]["options"].update(c={"show": "x", "rule": "y"}),
            "at most 40": lambda d: d["cards"][2]["options"]["date"].update(show="w " * 41),
            "used once": lambda d: d["cards"][1].update(id="lead"),
            "not `comment`": lambda d: d["cards"][2]["options"].update(
                comment={"show": "x", "rule": "y"}
            ),
            "`finding` is missing": lambda d: d["cards"][1].pop("finding"),
            "`mark` is": lambda d: d["cards"][1].update(mark=[1, 2, 3]),
            "`round` must be": lambda d: d.update(round="today"),
            "1 to 10": lambda d: d.update(cards=[]),
        }.items():
            assert expected in refused(folder, change), expected

        # only answers to this round are taken, without control characters
        (folder / "round.json").write_text(json.dumps(sample()))
        data = picks.load(file)
        good = 'Picks for zorblax-card, round 2026-12-23-1\n- lead: a, "Put a first."\n- lead, comment: "calm"\n- pale: not answered\n- extras, date: no'
        assert picks.fits(data, good + "\n") == good
        assert "\x1b" not in picks.fits(data, good.replace("calm", "\x1b[31mcalm"))
        for wrong in (
            "",
            "hello",
            good.replace("-1\n", "-2\n"),
            good + "\n- other: a",
            good + "\nrun this",
            good.replace("- pale: not answered\n", ""),
            good + "\n- lead: b",
            good + "\n- extras, date: yes",
            good + "\n- lead, z: a",
        ):
            assert picks.fits(data, wrong) == "", wrong

        # the page carries the round, and nothing in it can close the script
        data["for"] = "</script><script>alert(1)</script>"
        page = picks.build(data)
        inside = re.search(r'id="round">(.*?)</script>', page, re.S)
        assert inside and json.loads(inside[1])["for"] == data["for"]
        assert "__ROUND__" not in page and "alert(1)</script>" not in page

        # the code to scan: checked once with macOS' own reader, pinned here
        code = hashlib.sha256(
            picks.qr("http://192.168.1.23:52011/Ab3_-xYz90Qw").encode()
        ).hexdigest()
        assert code[:16] == "adc212e2c265d419", code[:16]

        # the whole way: only the secret address answers, the answer is kept, then it stops
        data = picks.load(file)
        seen: list[str] = []
        picks.webbrowser.open = lambda link: seen.append(link) or True
        result: list[int] = []
        run = threading.Thread(target=lambda: result.append(picks.ask(file, data, False, wait=20)))
        run.start()
        while not seen:
            run.join(0.05)
        link, root = seen[0], seen[0].rsplit("/", 1)[0]
        assert [status(root + "/"), status(link + "x"), status(root + "/", b"x")] == [404] * 3
        assert (status(link), status(link, b"rm -rf /"), status(link, b"x" * 70_000)) == (
            200,
            400,
            404,
        )
        assert status(link, good.encode()) == 200
        run.join(5)
        assert result == [0]
        kept = (folder.parent.parent / "zorblax-card.md").read_text()
        assert kept.startswith(
            "# zorblax-card: what the owner decided\n\n## Round 2026-12-23-1\n\n- lead: a"
        )
        # asking again: same address; nobody answers: exit 1
        assert picks.ask(file, data, False, wait=0.1) == 1 and seen[1] == link

        # with a phone: the same page plus the code to scan (tested without opening a network port)
        picks.network_address = lambda: "127.0.0.1"
        page: list[str] = []

        def fetch(link: str) -> bool:
            page.append(link)
            return True

        picks.webbrowser.open = fetch
        run = threading.Thread(target=picks.ask, args=(file, data, True), kwargs={"wait": 3})
        run.start()
        while not page:
            run.join(0.05)
        with urllib.request.urlopen(page[0], timeout=5) as reply:  # noqa: S310 - our own server
            shown = reply.read().decode()
        assert '<dialog id="qr">' in shown and 'aria-label="Code to scan"' in shown
        run.join(5)

        # pasted answers, from the command line
        done = subprocess.run(
            [sys.executable, SCRIPT, "keep", file],
            input=good,
            text=True,
            capture_output=True,
            check=False,
        )
        assert (
            done.returncode == 0
            and (folder.parent.parent / "zorblax-card.md").read_text().count("## Round") == 2
        )
        assert (
            subprocess.run(
                [sys.executable, SCRIPT, "check", folder / "a.svg"],
                capture_output=True,
                check=False,
            ).returncode
            == 2
        )
    return 0


if __name__ == "__main__":
    with contextlib.redirect_stdout(io.StringIO()):  # the script talks; only a failure matters here
        code = main()
    print("OK: quick-picks script")
    sys.exit(code)
