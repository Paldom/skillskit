#!/usr/bin/env python3
"""Click test for skills/quick-picks/assets/page.html, on a computer and on a phone.

Local only, never in CI: needs Playwright and a Chromium (`make page` brings the first;
`PICKS_CHROMIUM=/path/to/chrome` names the second when Playwright has none of its own).
`PICKS_SHOTS=folder` also saves pictures of every kind of card.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skills/quick-picks/scripts/picks.py"
failed = 0

# A stand-in for the browser's speech service: `said(text)` is what the person says.
VOICE = """
window.webkitSpeechRecognition = window.SpeechRecognition = class {
  start() { window.voice = this; this.results = []; setTimeout(() => this.onstart?.(), 20); }
  abort() { window.voice = null; }
  stop() { setTimeout(() => { if (window.tail) { said(tail); window.tail = ''; } window.voice = null; this.onend?.(); }, 120); }
};
window.said = t => { voice.results.push([{transcript: t}]); voice.onresult({results: voice.results}); };
Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en', 'hu-HU']});
"""
# Text that is too weak to read, and anything that is not grey.
LOOK = """() => {
  const rgb = s => (s.match(/[\\d.]+/g) || []).map(Number), lum = c => { const [r, g, b] = c.map(v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b; };
  const back = e => { for (; e; e = e.parentElement) { const c = rgb(getComputedStyle(e).backgroundColor); if (c.length === 3 || c[3] > 0) return c.slice(0, 3); } return [255, 255, 255]; };
  const bad = [], root = document.querySelector('dialog[open]') || document.body;
  for (const e of root.querySelectorAll('*')) {
    const s = getComputedStyle(e), r = e.getBoundingClientRect();
    if (!r.width || s.visibility === 'hidden' || e.closest('svg')) continue;
    for (const p of ['color', 'backgroundColor', 'borderTopColor']) { const c = rgb(s[p]); if (Math.max(...c.slice(0, 3)) - Math.min(...c.slice(0, 3)) > 1) bad.push('not grey: ' + p + ' ' + s[p] + ' ' + e.className); }
    if (![...e.childNodes].some(n => n.nodeType === 3 && n.data.trim()) || e.disabled || e.closest(':disabled')) continue;
    const [a, b] = [lum(rgb(s.color).slice(0, 3)), lum(back(e))].sort((x, y) => y - x), k = (a + .05) / (b + .05);
    if (k < 4.5) bad.push('contrast ' + k.toFixed(1) + ' ' + e.textContent.slice(0, 20));
  }
  return bad;
}"""
FITS = """() => {
  const seen = [...document.querySelectorAll('.pics button, .pics .hint')].map(b => b.getBoundingClientRect()).filter(r => r.width);
  const cut = seen.some(r => r.bottom > innerHeight + 1), scrolls = innerHeight < 600 && innerWidth < innerHeight && document.querySelector('.write');
  const over = seen.some((a, i) => seen.some((b, j) => j > i && Math.min(a.right, b.right) - Math.max(a.left, b.left) > 3 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 3));
  return document.documentElement.scrollWidth <= innerWidth && (scrolls || !cut) && !over;
}"""


def ok(good: object, what: str) -> None:
    global failed
    failed += not good
    if not good:
        print("FAIL", what)


def picture(w: int, h: int, word: str) -> str:
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}"><rect width="{w}" height="{h}" fill="#fd0"/><text x="60" y="200" font-size="120">{word}</text></svg>'


def make_round(folder: Path) -> Path:
    def pair(names: tuple[str, str], size: tuple[int, int]) -> dict:
        for n in names:
            (folder / f"{n}.svg").write_text(picture(*size, n))
        return {
            n: {"image": f"{n}.svg", "alt": f"the {n} one", "rule": f"Make it {n}."} for n in names
        }

    def texts(*names: str) -> dict:
        return {n: {"show": f"Do {n}", "rule": f"Always {n}."} for n in names}

    cards = [
        {"id": "wide", "ask": "Which is calmer?", "options": pair(("red", "blue"), (1200, 675))},
        {"id": "tall", "ask": "Where should it sit?", "options": pair(("top", "low"), (720, 1280))},
        {
            "id": "pale",
            "finding": "The date is too pale.",
            "image": "red.svg",
            "alt": "the card",
            "mark": [10, 80, 20, 10],
            "ask": "How relevant is this?",
            "scale": True,
            "options": texts("not", "bit", "relevant", "very"),
        },
        {"id": "long", "ask": "What should it do?", "options": texts("cut", "ask", "shrink")},
        {"id": "more", "ask": "What else belongs?", "many": True, "options": texts("date", "name")},
    ]
    for card in cards:
        card["request"] = "make a picture for my post about our faster builds"
    data = {
        "skill": "zorblax-card",
        "round": "2026-12-23-1",
        "for": "a skill that draws cards",
        "cards": cards,
    }
    file = folder / "round.json"
    file.write_text(json.dumps(data))
    return file


class Tab:
    """One page, with the few moves the checks are made of."""

    def __init__(self, browser, url: str, phone: bool = False, **more):
        size = {"width": 390, "height": 664} if phone else {"width": 1280, "height": 800}
        if phone:
            more = {"viewport": size, "has_touch": True, "is_mobile": True, **more}
        else:
            more = {
                "viewport": size,
                "permissions": ["clipboard-read", "clipboard-write"],
                **more,
            }
        self.page: Page = browser.new_context(**more).new_page()
        self.page.set_default_timeout(4000)
        self.errors: list[str] = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.add_init_script(VOICE)
        self.page.goto(url)
        self.page.wait_for_selector("h1")

    def keys(self, *keys: str) -> None:
        for k in keys:
            if not k.startswith("Arrow"):  # like a person: not within a blink of a new card
                self.until("performance.now() - shownAt > 260")
            self.page.keyboard.press(k)

    def until(self, code: str) -> None:
        for _ in range(100):  # the page's security policy forbids Playwright's own wait
            if self.js(code):
                return
            self.page.wait_for_timeout(30)
        raise AssertionError(f"never true: {code}")

    def type(self, text: str) -> None:
        self.page.keyboard.type(text)

    def press(self, name: str, i: int = 0) -> None:
        self.page.wait_for_timeout(310)  # a press right after a card changed is ignored
        b = self.page.get_by_role("button", name=name, exact=True).nth(i)
        b.tap() if self.page.evaluate("coarse") else b.click()

    def js(self, code: str):
        return self.page.evaluate(code)

    @property
    def card(self) -> str:
        return self.js("at < cards.length ? cards[at].id : 'end'")

    @property
    def text(self) -> str:
        return self.js("document.querySelector('pre').textContent")


def computer(browser, url: str) -> None:
    t = Tab(browser, url)
    order = t.js("cards.map(c => c.order.join())")
    # moving
    t.keys("ArrowRight", "ArrowRight", "ArrowLeft", "ArrowLeft", "ArrowLeft")
    ok(t.card == "wide" and t.js("Object.keys(ans).length") == 0, "arrows move and answer nothing")
    t.keys("2")
    ok(t.card == "tall" and t.js("ans.wide.pick === cards[0].order[1]"), "a key picks")
    t.page.go_back()
    ok(
        t.card == "wide" and t.page.locator(".take.on").count() == 1,
        "the browser's Back shows the pick",
    )
    t.page.reload()
    t.page.wait_for_selector("h1")
    ok(
        t.card == "wide" and t.js("cards.map(c => c.order.join())") == order,
        "a reload keeps place and order",
    )
    ok(t.js("ans.wide.pick === cards[0].order[1]"), "and the answer")
    # look closer
    t.keys(" ", " ")
    ok("Pick 2" in t.page.inner_text(".pick"), "space opens and switches")
    t.keys("1", "z")
    t.js("$('#pan').scrollTo(321, 123)")
    t.keys(" ")
    ok(
        t.js("[$('#pan').scrollLeft, $('#pan').scrollTop].join()") == "321,123",
        "switching keeps the spot",
    )
    t.keys("Escape")
    t.page.wait_for_timeout(60)
    ok(t.card == "wide" and not t.js("big.open"), "Esc closes, nothing is picked")
    t.keys(" ", "Enter")
    ok(t.card == "tall" and t.js("ans.wide.pick === cards[0].order[0]"), "Enter picks what you see")
    # a comment: typed, spoken, kept, and never moved to another card
    t.keys("c")
    t.type("the 2nd is 1 mess")
    t.keys("Enter")
    ok(
        t.card == "tall" and "the 2nd is 1 mess" in t.page.inner_text(".note"),
        "a comment stays on the card",
    )
    t.keys("c")
    t.press("Speak")
    t.page.wait_for_timeout(60)
    ok(
        t.js("voice.lang") == "en-US" and "Listening" in t.page.inner_text(".state"),
        "the microphone listens",
    )
    t.js("said('and too'); said('loud')")
    ok(t.js("notes.tall") == "the 2nd is 1 mess and too loud", "speech is added to the text")
    t.type("!")
    ok(
        t.js("voice === null && notes.tall.endsWith('loud!')"),
        "typing takes over from the microphone",
    )
    t.press("Speak")
    t.js("window.old = voice")
    t.keys("Escape")
    ok(
        t.js("voice === null && notes.tall.endsWith('loud!')"),
        "Esc while speaking only stops the microphone",
    )
    t.js("old.onresult?.({results: [[{transcript: 'late'}]]})")
    ok(t.js("notes.tall").endswith("loud!"), "speech that arrives after that is dropped")
    t.keys("Escape")
    ok(t.js("notes.tall") == "the 2nd is 1 mess", "a second Esc brings the earlier comment back")
    t.keys("c")
    t.page.select_option("select", "hu-HU")
    t.press("Speak")
    ok(t.js("voice.lang") == "hu-HU", "the language can be chosen")
    t.js("voice.onerror({error: 'not-allowed'}); voice.onend()")
    ok(
        "did not allow" in t.page.inner_text(".state"),
        "a refused microphone is said, and stays said",
    )
    t.press("Speak")
    t.js("said('')")
    ok("no words" in t.page.inner_text(".state"), "an empty reply is said")
    t.js("said('spoken only'); window.tail = 'to the end'")
    t.press("Pick 1")
    t.until("cards[at].id === 'pale'")
    ok(
        t.js("ans.tall && notes.tall.endsWith('spoken only to the end') && !notes.pale"),
        "answering while speaking waits for the last words, on the right card",
    )
    t.keys("ArrowLeft", "c")
    t.press("Speak")
    t.page.wait_for_timeout(60)
    t.js("voice.onend()")
    ok("Stopped" in t.page.inner_text(".state"), "a microphone that goes off by itself says so")
    t.keys("Enter", "ArrowRight")
    # rating
    ok(
        t.card == "pale" and t.js("cards[at].order.join()") == "not,bit,relevant,very",
        "a scale keeps its order",
    )
    t.keys("s")
    ok(t.card == "pale", "no 'no difference' on a rating")
    t.keys("c")
    t.type("must be readable")
    t.keys("Enter", "4")
    ok(
        t.js("ans.pale.pick + notes.pale") == "verymust be readable",
        "comment first, then the rating",
    )
    # neither: pressing it is the answer, also over an earlier pick
    t.keys("1", "ArrowLeft", "n")
    ok(
        t.js("[...document.querySelectorAll('#app .on')].map(b => b.dataset.pick).join()")
        == "=none",
        "the earlier pick is no longer shown",
    )
    t.keys("Escape")
    ok(t.js("ans.long.pick === cards[3].order[0]"), "Esc brings it back")
    t.keys("n")
    t.press("Next")
    ok(t.js("ans.long.pick") == "=none", "left empty, it still counts")
    t.keys("ArrowLeft")
    # own words
    t.keys("n")
    t.type("half typed")
    t.press("Next")
    t.keys("ArrowLeft", "n")
    ok(t.page.input_value("#words") == "half typed", "typed words survive leaving the card")
    t.keys("Enter", "e")
    ok(t.card == "end" and '- long: none of them, "half typed"' in t.text, "own words are sent")
    ok(
        "- more: not answered" in t.text and '- pale, comment: "must be readable"' in t.text,
        "comments and gaps too",
    )
    # the last page
    box = t.page.locator("li", has_text="half typed")
    box.locator("input").click()
    ok("- long: none of them, but leave it out" in t.text, "unticked")
    t.page.wait_for_timeout(310)
    box.get_by_role("button").click()
    t.keys("n", "ControlOrMeta+a")
    t.type("new words")
    t.keys("Enter")
    ok('- long: none of them, "new words"' in t.text, "new words are not left out")
    q = t.page.locator(".q", has_text="new words")
    q.click()
    t.keys("ControlOrMeta+a")
    t.type("Reworded 1 rule")
    t.keys("Enter")
    ok(
        '"Reworded 1 rule"' in t.text and t.card == "end",
        "a rule can be reworded, digits pick nothing",
    )
    t.press("Answer")
    t.keys("1", "1")
    ok(
        t.js("ans.more === undefined") and "None of these" in t.page.inner_text(".done"),
        "ticked and unticked is no answer",
    )
    t.page.wait_for_timeout(310)
    t.page.locator(".opt").first.click()
    t.keys("Enter")
    ok(
        "- more, date: yes" in t.text and "- more, name: no" in t.text,
        "click, then Enter: the tick stays",
    )
    # sending: once, and only what was on the screen
    sent: list[str] = []

    def answer(route) -> None:
        if route.request.method == "POST":
            sent.append(route.request.post_data)
            t.page.wait_for_timeout(150)
        route.fulfill(status=status[0])

    status = [500]
    t.page.route("**/*", answer)
    t.keys("Enter")
    t.page.wait_for_selector("text=Could not send")
    ok(t.js("navigator.clipboard.readText()") == t.text, "not sent: copied instead")
    status[0], want = 200, t.text
    t.keys("Enter")
    t.page.wait_for_selector("text=Sent.")
    ok(sent == [want, want], "tried again, as shown")
    t.page.locator("li input").first.click()
    ok(
        "Already sent" in t.page.inner_text("[role=status]")
        and t.page.get_by_role("button", name="Send").is_disabled(),
        "a change after sending is not promised to arrive",
    )
    # an old tab must not write over a newer one
    old = t.page.context.new_page()
    old.goto(url)
    old.wait_for_selector("h1")
    t.js("notes.wide = 'newer'; save()")
    old.wait_for_timeout(100)
    ok(old.evaluate("stale"), "an old tab knows it is old")
    old.evaluate("notes.wide = 'older'; save()")
    ok("newer" in t.js("localStorage.getItem(KEY)"), "an old tab does not write over a newer one")
    old.close()
    t.press("Start over")
    ok(t.card == "end", "start over asks first")
    t.press("Erase all answers?")
    ok(
        t.card == "wide" and t.js("Object.keys(ans).length + Object.keys(notes).length") == 0,
        "then clears",
    )
    # back on the page and back in the browser are the same steps
    t.keys("1", "1", "ArrowLeft")
    t.page.wait_for_timeout(80)
    ok(t.card == "tall", "back on the page")
    t.page.go_back()
    ok(t.card == "wide", "then back in the browser goes on back")
    t.until("performance.now() - shownAt > 260")
    t.page.keyboard.press("2")
    t.page.keyboard.press("2")
    ok(t.card == "tall", "a double key press answers one card")
    ok(not t.errors, f"no script errors {t.errors}")


def phone(browser, url: str) -> None:
    t = Tab(browser, url, phone=True)
    t.page.wait_for_timeout(310)
    b = t.page.get_by_role("button", name="Pick 1", exact=True).bounding_box()
    assert b
    for _ in range(2):
        t.page.touchscreen.tap(b["x"] + 20, b["y"] + 20)
    ok(
        t.card == "tall" and t.js("Object.keys(ans).join()") == "wide",
        "a double tap answers one card",
    )
    t.page.wait_for_timeout(310)
    t.page.locator(".pic").first.tap()
    ok(t.js("big.open") and t.card == "tall", "tapping a picture opens it, picks nothing")
    t.press("Show 2")
    t.page.locator(".pick").tap()
    ok(t.card == "pale" and t.js("ans.tall.pick === cards[1].order[1]"), "pick from the large view")
    t.press("Comment")
    t.page.fill("#words", "by thumb")
    t.press("OK")
    t.press("Do very")
    ok(
        t.card == "long" and t.js("notes.pale + ans.pale.pick") == "by thumbvery",
        "comment, then one tap",
    )
    t.press("Back")
    ok(
        t.page.locator(".scale .on").inner_text() == "Do very"
        and "by thumb" in t.page.inner_text("main"),
        "both are shown again",
    )
    t.press("Edit comment")
    small = t.js(
        "[...document.querySelectorAll('#app button')].filter(b => b.offsetHeight && b.offsetHeight < 40).map(b => b.textContent)"
    )
    ok(not small, f"every target is big enough for a thumb {small}")
    ok(not t.errors, f"no script errors {t.errors}")


def looks(browser, url: str) -> None:
    shots = os.environ.get("PICKS_SHOTS")
    views = {
        "computer": {"viewport": {"width": 1280, "height": 800}},
        "phone": {"viewport": {"width": 390, "height": 664}, "has_touch": True, "is_mobile": True},
        "small": {"viewport": {"width": 320, "height": 560}, "has_touch": True, "is_mobile": True},
        "sideways": {
            "viewport": {"width": 844, "height": 340},
            "has_touch": True,
            "is_mobile": True,
        },
    }
    for scheme in ("light", "dark"):
        for name, view in views.items():
            t = Tab(browser, url, color_scheme=scheme, **view)

            def look(what: str, t=t, tag=f"{name}-{scheme}") -> None:
                t.page.wait_for_timeout(180)
                bad = t.js(LOOK)
                ok(not bad, f"{tag} {what}: {bad[:3]}")
                ok(t.js(FITS), f"{tag} {what}: all on one screen, nothing overlaps")
                if shots:
                    t.page.screenshot(path=f"{shots}/{tag}-{what}.png")

            look("1-wide")
            t.keys(" ")
            look("2-large")
            t.keys("Enter")
            look("3-tall")
            t.keys("c")
            t.type("the first one is calmer")
            look("4-comment")
            t.keys("Enter", "1", "4", "ArrowLeft")
            look("5-rating")
            t.keys("ArrowRight", "3", "ArrowLeft")
            look("6-text")
            t.keys("ArrowRight", "1")
            look("7-ticks")
            t.keys("Enter")
            look("8-end")
            ok(not t.errors, f"no script errors {t.errors}")


def main() -> int:
    parts = {"computer": computer, "phone": phone, "looks": looks}
    chosen = sys.argv[1:] or list(parts)
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        file = make_round(Path(tmp))
        server = subprocess.Popen(
            [sys.executable, SCRIPT, "ask", file],
            stdout=subprocess.PIPE,
            text=True,
            env={**os.environ, "BROWSER": "true"},
        )
        try:
            assert server.stdout
            url = re.search(r"http\S+", server.stdout.readline())
            assert url
            browser = p.chromium.launch(executable_path=os.environ.get("PICKS_CHROMIUM") or None)
            for name in chosen:
                parts[name](browser, url[0])
            browser.close()
            ok(importlib.util.find_spec("playwright") and server.poll() is None, "the server lived")
        finally:
            server.kill()
    print(f"{'FAIL' if failed else 'OK'}: quick-picks page ({', '.join(chosen)})")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
