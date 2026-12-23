#!/usr/bin/env python3
"""Ask the owner of a skill to choose between results, and bring the answers back.

    python3 picks.py ask ROUND.json            open the page here, wait for the answers
    python3 picks.py ask ROUND.json --phone    the same, plus a code to scan with a phone
    python3 picks.py ask ROUND.json --file     only write the page; the owner copies and pastes
    python3 picks.py keep ROUND.json           read pasted answers from stdin and save them
    python3 picks.py check ROUND.json          only say what is wrong with the round

`ask` prints the answers and stops when they arrive, or after an hour. Asking again uses
the same address when it can: the browser keeps answers per address. Answers are appended
to <skill>.md in the folder above `open/`. The round format: references/round-format.md.
Beside the round lies round.html, the same page as a file, for when nothing can be served.
PICKS_WAIT=<seconds> changes the hour (a test run has nobody to answer).

Exit codes: 0 = done, 1 = no answers yet or they do not fit, 2 = the round is wrong.
"""

from __future__ import annotations

import argparse
import base64
import http.server
import ipaddress
import json
import os
import re
import secrets
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path

PAGE = Path(__file__).resolve().parent.parent / "assets" / "page.html"
NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
ROUND = re.compile(r"\d{4}-\d{2}-\d{2}-\d+")
MAX_CARDS, MAX_WORDS, MAX_IMAGE, MAX_BODY = 10, 40, 8_000_000, 64 * 1024
WAIT = 3600


class RoundError(Exception):
    """The round cannot be asked; the message lists every reason."""


# --- the round -----------------------------------------------------------------------


def image_type(data: bytes) -> str:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return "svg+xml" if data.lstrip()[:1] == b"<" and b"<svg" in data[:4000] else ""


def load(path: Path) -> dict:
    """Read a round, check all of it, and put its pictures into it."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RoundError(f"cannot read {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise RoundError("the round is not a JSON object")
    bad: list[str] = []

    def text(where: str, owner: dict, key: str, limit: int = MAX_WORDS) -> None:
        value = owner.get(key)
        if not isinstance(value, str) or not value.strip():
            bad.append(f"{where}: `{key}` is missing")
        elif len(value.split()) > limit:
            bad.append(f"{where}: `{key}` has {len(value.split())} words, at most {limit}")

    def picture(where: str, owner: dict) -> None:
        text(where, owner, "alt", 15)
        file = path.parent / str(owner["image"])
        try:
            # only from the round's own folder: with --phone the page leaves this computer
            if file.resolve(strict=True).parent != path.parent.resolve():
                bad.append(f"{where}: {owner['image']} is not beside the round")
                return
            raw = file.read_bytes()
        except OSError:
            bad.append(f"{where}: no picture at {file}")
            return
        kind = image_type(raw)
        if not kind:
            bad.append(f"{where}: {file.name} is not a PNG, JPEG, WebP, GIF or SVG")
        elif len(raw) > MAX_IMAGE:
            bad.append(f"{where}: {file.name} is over {MAX_IMAGE // 1_000_000} MB")
        owner["image"] = f"data:image/{kind};base64,{base64.b64encode(raw).decode()}"

    def named(value: object, shape: re.Pattern[str] = NAME) -> bool:
        return isinstance(value, str) and bool(shape.fullmatch(value))

    if not named(data.get("skill")):
        bad.append("`skill` must be the skill's kebab-case name")
    if not named(data.get("round"), ROUND):
        bad.append("`round` must be a date and a number, like 2026-12-23-1")
    text("round", data, "for")
    cards = data.get("cards")
    if not isinstance(cards, list) or not 1 <= len(cards) <= MAX_CARDS:
        raise RoundError("\n".join([*bad, f"`cards` must be a list of 1 to {MAX_CARDS}"]))
    seen: set[str] = set()
    for number, card in enumerate(cards, 1):
        if not isinstance(card, dict) or not isinstance(card.get("options"), dict):
            bad.append(f"card {number}: needs `options`")
            continue
        where, options = f"card {card.get('id', number)}", card["options"]
        if not named(card.get("id")) or card["id"] in seen:
            bad.append(f"card {number}: `id` must be kebab-case and used once")
        seen.add(str(card.get("id")))
        text(where, card, "ask", 25)
        text(where, card, "request" if card.get("request") else "about")
        kinds = [k for k in ("many", "scale") if card.get(k)]
        if len(kinds) > 1:
            bad.append(f"{where}: `many` and `scale` do not go together")
        if card.get("scale"):
            text(where, card, "finding")
        if "image" in card:
            if not card.get("scale"):
                bad.append(f"{where}: only a card with `scale` has a picture of its own")
            picture(where, card)
        low, high = (3, 5) if card.get("scale") else (2, 9)
        if not low <= len(options) <= high:
            bad.append(f"{where}: needs {low} to {high} options")
        pictures = 0
        for name, option in options.items():
            at = f"{where}, option {name}"
            if not named(name) or name == "comment":
                bad.append(f"{at}: the name must be kebab-case, and not `comment`")
            if not isinstance(option, dict):
                bad.append(f"{at}: must be an object")
                continue
            text(at, option, "rule")
            if "image" in option:
                pictures += 1
                picture(at, option)
            else:
                text(at, option, "show")
        if pictures and (pictures != len(options) or kinds):
            bad.append(f"{where}: pictures and texts do not mix, and pictures are pick-one")
        for owner in (card, *(o for o in options.values() if isinstance(o, dict))):
            mark = owner.get("mark")
            good = isinstance(mark, list) and len(mark) == 4 and "image" in owner
            if "mark" in owner and not (
                good and all(type(n) in (int, float) and 0 <= n <= 100 for n in mark)
            ):
                bad.append(f"{where}: `mark` is [left, top, width, height] in % of a picture")
    if bad:
        raise RoundError("\n".join(bad))
    return data


def build(data: dict, box: str = "") -> str:
    body = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return PAGE.read_text(encoding="utf-8").replace("<!--QR-->", box).replace("__ROUND__", body)


def fits(data: dict, text: str) -> str:
    """The answers without control characters, or "" when they are not for this round."""
    text = "".join(c for c in text.strip() if c == "\n" or c.isprintable())
    first, *lines = text.split("\n")
    if first.strip() != f"Picks for {data['skill']}, round {data['round']}" or not lines:
        return ""
    known = {c["id"]: c for c in data["cards"]}
    seen: set[tuple[str, str | None]] = set()
    for line in lines:
        m = re.match(r"- ([a-z0-9-]+)(?:, ([a-z0-9-]+))?: \S", line)
        if not m or m[1] not in known or (m[1], m[2]) in seen:
            return ""
        ticks = known[m[1]]["options"] if known[m[1]].get("many") else ()
        if m[2] and m[2] not in (*ticks, "comment"):
            return ""
        seen.add((m[1], m[2]))
    answered = {card for card, part in seen if part != "comment"}
    return text if answered == set(known) else ""


def keep(path: Path, data: dict, text: str) -> Path:
    """Append the answers to the one file per skill that stays."""
    folder = path.parent
    if folder.parent.name == "open":
        folder = folder.parent.parent
    file = folder / f"{data['skill']}.md"
    head = "" if file.exists() else f"# {data['skill']}: what the owner decided\n"
    with file.open("a", encoding="utf-8") as out:
        title, _, answers = text.partition("\n")
        out.write(f"{head}\n## {title.split(', ')[-1].capitalize()}\n\n{answers}\n")
    return file


# --- the code to scan ------------------------------------------------------------------


def qr(text: str) -> str:
    """SVG of a QR code: version 3, level L, mask 0, at most 53 bytes."""
    data = text.encode()
    if len(data) > 53:
        raise ValueError("link too long for this code")
    bits = f"0100{len(data):08b}" + "".join(f"{b:08b}" for b in data) + "0000"
    words = [int(bits[i : i + 8], 2) for i in range(0, len(bits), 8)]
    words += [(0xEC, 0x11)[i % 2] for i in range(55 - len(words))]
    exp, x = [], 1  # Reed-Solomon over GF(256), 15 check words
    for _ in range(255):
        exp.append(x)
        x = x << 1 ^ (0x11D if x & 128 else 0)
    log = {v: i for i, v in enumerate(exp)}

    def mul(a: int, b: int) -> int:
        return exp[(log[a] + log[b]) % 255] if a and b else 0

    gen = [1]
    for i in range(15):
        low, high = [*gen, 0], [0, *gen]
        gen = [low[j] ^ mul(high[j], exp[i]) for j in range(len(low))]
    rest = words + [0] * 15
    for i in range(55):
        for j, g in enumerate(gen[1:], 1):
            rest[i + j] ^= mul(g, rest[i])
    stream = "".join(f"{w:08b}" for w in words + rest[55:]) + "0" * 7
    n, m = 29, {}
    for r0, c0 in ((0, 0), (0, 22), (22, 0)):  # the three corners
        for r in range(-1, 8):
            for c in range(-1, 8):
                if 0 <= r0 + r < n and 0 <= c0 + c < n:
                    m[r0 + r, c0 + c] = max(abs(r - 3), abs(c - 3)) not in (2, 4)
    for r in range(-2, 3):
        for c in range(-2, 3):
            m[22 + r, 22 + c] = max(abs(r), abs(c)) != 1
    for i in range(8, 21):
        m[6, i] = m[i, 6] = i % 2 == 0
    for i, bit in enumerate("111011111000100"):  # level L, mask 0, written twice
        m[8, i if i < 6 else i + 1 if i < 8 else n - 15 + i] = bit == "1"
        m[n - 1 - i if i < 7 else 15 - i if i < 9 else 14 - i, 8] = bit == "1"
    m[21, 8] = m[8, 21] = True  # always dark, and bit 7 of the second copy
    k, up = 0, True
    for c in (27, 25, 23, 21, 19, 17, 15, 13, 11, 9, 7, 4, 2, 0):
        for r in range(n - 1, -1, -1) if up else range(n):
            for cc in (c + 1, c):
                if (r, cc) not in m:
                    m[r, cc] = (stream[k] == "1") ^ ((r + cc) % 2 == 0)
                    k += 1
        up = not up
    path = "".join(f"M{c + 4} {r + 4}h1v1h-1z" for (r, c), on in sorted(m.items()) if on)
    return f'<svg viewBox="0 0 37 37" role="img" aria-label="Code to scan"><path d="{path}"/></svg>'


# --- asking ------------------------------------------------------------------------------


def network_address() -> str:
    """This computer's address on the home or office network."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))  # sends nothing, only picks the network card
            host = s.getsockname()[0]
    except OSError:
        host = "0.0.0.0"  # noqa: S104 - never bound: it is refused two lines down
    ip = ipaddress.ip_address(host)
    if ip.is_unspecified or ip.is_loopback or not ip.is_private:
        raise RoundError("no home or office network found; connect to Wi-Fi, or leave out --phone")
    return host


def ask(path: Path, data: dict, phone: bool, wait: float = WAIT) -> int:
    host = network_address() if phone else "127.0.0.1"
    memo = path.parent / "address.json"  # same address next time: the browser keeps answers by it
    try:
        old = json.loads(memo.read_text(encoding="utf-8"))
        port, secret = int(old["port"]), str(old["secret"])
        if not re.fullmatch(r"[\w-]{12}", secret):
            raise ValueError("not ours")
    except (OSError, ValueError, KeyError, TypeError):
        port, secret = 0, secrets.token_urlsafe(9)
    done, one = threading.Event(), threading.Lock()

    class Handler(http.server.BaseHTTPRequestHandler):
        timeout = 20

        def reply(self, code: int, body: str = "") -> None:
            raw = body.encode()
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            if self.path != f"/{secret}":
                return self.reply(404)
            here = phone and self.client_address[0] == host  # only this computer shows the code
            box = (
                ""
                if not here
                else (
                    f'<dialog id="qr"><h1>Scan it with your phone</h1>{qr(link)}'
                    "<p>Both must be on the same Wi-Fi.</p>"
                    '<form method="dialog"><button class="b">Answer here instead</button></form></dialog>'
                )
            )
            return self.reply(200, build(data, box))

        def do_POST(self) -> None:
            size = self.headers.get("Content-Length", "")
            if self.path != f"/{secret}" or not size.isdigit() or int(size) > MAX_BODY:
                return self.reply(404)
            text = fits(data, self.rfile.read(int(size)).decode("utf-8", "replace"))
            with one:
                if not text or done.is_set():
                    return self.reply(400)
                try:
                    file = keep(path, data, text)  # first keep it, then say it arrived
                except OSError as exc:
                    print(f"ERROR cannot save the answers: {exc}", file=sys.stderr, flush=True)
                    return self.reply(500)
                print(f"{text}\n\nSaved in {file}", flush=True)
                self.reply(200)
                done.set()
            return None

        def log_message(self, *args: object) -> None:
            pass

    try:
        server = http.server.ThreadingHTTPServer((host, port), Handler)
    except OSError:  # the old port is taken: a new address, so the browser starts empty
        server = http.server.ThreadingHTTPServer((host, 0), Handler)
    with server:
        link = f"http://{host}:{server.server_port}/{secret}"
        memo.write_text(json.dumps({"port": server.server_port, "secret": secret}))
        print(f"Waiting for the answers at {link}", flush=True)
        webbrowser.open(link)
        server.timeout, stop = 0.5, time.monotonic() + wait
        while not done.is_set() and time.monotonic() < stop:
            server.handle_request()
    if not done.is_set():
        print("No answers yet. You can ask again.")
    return 0 if done.is_set() else 1


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("what", choices=("ask", "keep", "check"))
    ap.add_argument("round", type=Path)
    how = ap.add_mutually_exclusive_group()
    how.add_argument("--phone", action="store_true", help="also reachable from your own Wi-Fi")
    how.add_argument("--file", action="store_true", help="write the page, serve nothing")
    args = ap.parse_args()
    path = args.round.resolve()
    try:
        data = load(path)
        if args.what == "check":
            print(f"OK: {len(data['cards'])} card(s) for {data['skill']}")
            return 0
        if args.what == "keep":
            text = fits(data, sys.stdin.read())
            if not text:
                print("These answers do not belong to this round.", file=sys.stderr)
                return 1
            print(f"Saved in {keep(path, data, text)}")
            return 0
        picks = path.parent.parent.parent
        if (picks.name, path.parent.parent.name) == ("picks", "open"):
            # private even in a repository that does not ignore .local/
            (picks / ".gitignore").write_text("*\n", encoding="utf-8")
        page = path.with_name("round.html")
        page.write_text(build(data), encoding="utf-8")
        if args.file:
            print(f"Answer in the browser, then paste the text into the chat: {page}")
            webbrowser.open(page.as_uri())
            return 0
        wait = os.environ.get("PICKS_WAIT", "")
        return ask(path, data, args.phone, int(wait) if wait.isdigit() else WAIT)
    except RoundError as exc:
        print(f"ERROR {exc}".replace("\n", "\nERROR "), file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 1


if __name__ == "__main__":
    sys.exit(main())
