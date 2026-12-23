# The round

One JSON file, with its pictures in the same folder (nowhere else). `picks.py check`
names every fault. A picture is a PNG, JPEG, WebP, GIF or SVG file of at most 8 MB.

```json
{
  "skill": "social-card",
  "round": "2026-12-23-1",
  "for": "a skill that draws the picture for a post",
  "cards": [
    {
      "id": "lead",
      "request": "make a picture for my post about our faster builds",
      "ask": "What should be the biggest thing?",
      "options": {
        "number": {
          "image": "lead-number.png",
          "alt": "the number is the biggest",
          "rule": "When the post has a number, make it the biggest thing in the picture."
        },
        "headline": {
          "image": "lead-headline.png",
          "alt": "the headline is the biggest",
          "rule": "Make the headline the biggest thing, even when the post has a number."
        }
      }
    },
    {
      "id": "pale-text",
      "request": "check this picture before I post it",
      "finding": "The name and date are too pale to read.",
      "image": "checked.png",
      "alt": "the picture that was checked",
      "mark": [11, 83, 26, 10],
      "ask": "How relevant is this?",
      "scale": true,
      "options": {
        "not": { "show": "Not relevant", "rule": "Text that is too pale to read: not relevant." },
        "bit": { "show": "A bit", "rule": "Text that is too pale to read: a bit relevant." },
        "relevant": { "show": "Relevant", "rule": "Text that is too pale to read: relevant." },
        "very": { "show": "Very relevant", "rule": "Text that is too pale to read: very relevant." }
      }
    }
  ]
}
```

| Field | Meaning |
| --- | --- |
| `round` | the date and a number; every new round gets its own |
| `for` | what the skill is, in a few words |
| `request` | what the user would have typed; or `about`, a sentence that sets the scene |
| `ask` | one question, and it names the one thing that differs |
| `options` | 2 to 9, by a short name; each has a `rule`, and a `show` text or an `image` with `alt` |
| `alt` | what this picture shows, in a few words, for the last page and for screen readers |
| `"ordered": true` | keep the order of text options (small to large); otherwise it is shuffled |
| `"many": true` | text options to tick, any number of them |
| `"scale": true` | rate a `finding` in 3 to 5 steps, low to high; `image` and `mark` are optional |
| `mark` | where the finding is: left, top, width, height, in percent of the picture |

A card has only pictures or only texts. At most 10 cards, 40 words per text, 25 per question.

## What comes back

```
Picks for social-card, round 2026-12-23-1
- lead: number, "When the post has a number, make it the biggest thing in the picture."
- lead, comment: "but not for dates"
- pale-text: not true, "that is the watermark"
```

Other answers: `no difference`, `none of them, "<own words>"`, `not answered`,
`<option>, but leave it out`; for ticked cards one line per option, `yes, "<rule>"` or `no`.
A rule in quotes may have been reworded by the owner: use the quoted one.
