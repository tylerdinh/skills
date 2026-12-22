---
name: yoink
description: Yoink a reference (site, app, component, animation, video, image, document, code behaviour) by hill climbing the current product toward it until the two match. Use when the user says "yoink", or asks to copy, clone, or exactly match a reference.
argument-hint: "<reference> [what to yoink] [twists]"
---

# Yoink

**Hill climb** the product toward the **reference**: measure the gap, close the
biggest part of it, keep only what measures closer, repeat until they match. The
reference is the spec. Where it conflicts with your taste, the product's current
look, or a tidier design, the reference wins.

A **twist** is a difference the user asked for ("same thing, but green"). Twists
are the only intended differences. Everything else that differs is a gap.

## 1. Pin the reference

Settle three things from the request and the project: the reference, the part of
the product that should become it, and the twists. Ask only if the reference or
the target is still unknown after looking.

Create `.yoink/<name>/` in the project and add `.yoink/` to `.git/info/exclude`.
Copy this skill's `board/` folder into it. Capture the reference into
`.yoink/<name>/board/ref/` and treat it as frozen, so a live site changing
underneath you cannot move the goal.

Capture the real thing at its deepest available layer. Exact values beat values
guessed from a picture:

| Reference | Capture |
| --- | --- |
| Live page or app | Screenshots, plus DOM, computed styles, fonts, and assets |
| Motion or video | Frames at fixed timestamps, plus durations, easing curves, and keyframes from the source if it is reachable |
| Image only | The image at native size, with colours and distances measured from pixels |
| Code or API behaviour | Source, plus recorded outputs for a fixed set of inputs |
| Writing or document | Full text, structure, and rendered pages |

Cover every state in scope: viewports, themes, hover, focus, open, loading,
empty, error, scroll positions. Done when each state has a capture and a written
recipe that reproduces it (URL, viewport, scale, steps, wait).

## 2. Write the scorecard

The scorecard is `.yoink/<name>/board/board.json`, in the format under
[The board](#the-board). Give it one row in `pieces` per observable property of the
reference: layout, sizes, spacing, type, colour, copy, assets, each state, each
interaction, each motion. Each row holds the reference's value, the product's
value, and `gap`, `match`, or `twist`. Keep how each row is measured, the noise,
the held-out scores, and the guardrails in `.yoink/<name>/checks.md`.

The scorecard is a **proxy** for "these are the same thing". A weak proxy lets the
score climb while the product drifts, so build it to these four rules:

- **Checkable rows.** Each row names a value or an observable fact, such as
  "heading is 48px/52px, weight 600". Split "feels the same" or "looks clean" into
  the facts that cause it.
- **Noise.** Capture the reference three times with the same recipe and compare
  the captures with each other. The largest difference is the noise. A measured
  row matches when its difference is within the noise. If the reference cannot be
  recaptured, the noise is zero.
- **Held-out captures.** Set aside a few captures in `.yoink/<name>/held-out/`,
  off the board, that the climb never opens: in-between
  viewports, longer or shorter real content, other inputs. Score them with a
  script, without viewing them. They reveal a product hardcoded to the captures
  you can see. A single still image has none, so say so in the final report.
- **Guardrails.** List what must survive the yoink, each with its worst acceptable
  result measured now: existing features and tests, load speed, keyboard and
  screen reader access, and the twists.

Done when every part of every capture is accounted for by a row, and the rows,
held-out captures, and guardrails all have a baseline. From here the captures,
recipes, checks, and masks are frozen. Only the product changes to close a gap. If
a check turns out to be wrong, fix it, log why, and measure the baseline again.

Publish the board and give the user the link before the first lap, so they can
watch the climb and redirect it.

## 3. Climb

Each lap:

1. **Pick** the biggest gap. Go structure first, then layout from top to bottom,
   type, colour, detail, motion. One wrong height near the top shifts everything
   below it and makes matching parts score as wrong.
2. **Diagnose** the cause by comparing exact values on both sides.
3. **Save** the files you are about to touch to `.yoink/<name>/best/`, then make
   one change aimed at that gap.
4. **Audit** your own work: recapture the product with the same recipe, compare it
   with the reference, and update every scorecard row the change could reach,
   adding a row for any new difference you see. Judge from the captures, since
   the code you just wrote only shows what you intended.
5. **Keep or revert.** Keep it if the targeted row improved by more than the
   noise, no `match` row regressed, the held-out captures got no worse beyond the
   noise, and every guardrail holds. Otherwise restore from `best/`. A structural
   fix may worsen the pixel score, held-out ones included, while its own row
   improves. Keep it only if you can name the shift that causes this, and make
   that shift the next gap.
6. **Show** the lap on the board: update the rows and captures, add the lap to
   `laps` whether kept or undone, set `now` to the gap you will take next and how,
   and publish. The board always shows the product as it is after keep or revert.

Look at the captures themselves every lap, reference and product side by side. A
score alone hides wrong fonts, wrong copy, and missing states.

After three laps on one row without improvement you are on a **local peak**.
Return to the reference for a deeper capture, or rebuild that part with the
technique the reference itself uses. Read `laps` first so you try something new.

Keep climbing across laps without checking in. Leave the loop only when every row
is `match` or a twist, or when the remaining gaps each need something only the
user can supply, such as a login, a licence, or a decision.

## 4. Final audit

Recapture every state from scratch. Give a fresh subagent only the reference
captures, the product captures, and the twists, with the held-out captures now
included, and ask it to list every difference it can find. Each one it finds that is not a twist becomes a `gap` row:
go back to step 3, replacing any held-out capture that has now been seen with a
new one. Done when a fresh pass finds none.

Publish the board one last time with `now` saying how it ended. Report the board
link, the final measurement against the noise, the held-out result, the
guardrails before and after, the twists applied, and any remaining gap with what
would close it. Say "exact" only when no gap remains.

## The board

The board is a private artifact where the user sees the reference next to the
current product: a mood board of the pieces being yoinked, a full comparison with a
slider and a difference view, and every lap. `board/index.html` is the finished
page and stays as it is. You write only `board.json` and the images:

```json
{
  "title": "Pricing page",
  "reference": {"label": "example.com pricing", "url": "https://example.com/pricing"},
  "now": "Next: match the card corners, 8px to 20px.",
  "twists": ["Keep our green"],
  "needs": [],
  "states": [{"name": "Desktop", "ref": "ref/desktop.png", "product": "product/desktop-03.png"}],
  "pieces": [
    {"name": "Heading", "kind": "image", "wide": true, "status": "gap",
     "ref": "ref/heading.png", "product": "product/heading-03.png",
     "refValue": "34px, weight 700", "productValue": "24px, weight 600"},
    {"name": "Button", "kind": "color", "status": "twist", "ref": "#b4532a", "product": "#3a6b4c"},
    {"name": "Menu open", "kind": "curve", "status": "gap",
     "ref": "200ms cubic-bezier(0.2, 0, 0, 1)", "product": "300ms cubic-bezier(0.4, 0, 0.2, 1)"},
    {"name": "Card padding", "kind": "value", "status": "match", "ref": "32px", "product": "32px"}
  ],
  "laps": [{"lap": 1, "gap": "Card is too short", "change": "Raised padding to 32px",
            "before": "13.06% off", "after": "10.11% off", "kept": true}]
}
```

- Make it a mood board: crop the pieces that give the reference its character
  (type, buttons, texture, icons, photos) from both sides at the same place and
  size, and put those rows first. `wide` stacks a wide crop instead of splitting it.
  Images can be PNG, JPEG, WebP, or GIF, and motion can be MP4 or WebM.
- `states` are the full captures, one per screen or viewport. `needs` lists only
  what the user must supply.
- Write `now`, `gap`, and `change` for the user, in plain words with the numbers.
- Put the lap in each product filename and remove the replaced file, so a browser
  cannot show an old capture.

**Publishing.** Use the artifact tool that publishes files from disk
(`publish_files`), after reading its guide's pages topic. The first time, send
`index.html`, `board.json`, and the images with the title "Yoink <name>", and save
the returned slug, version, and link in `.yoink/<name>/artifact.json`. After that,
send only the changed files to the same slug with the saved version as
`base_version`, list replaced captures in `remove`, and save the new version. Open
boards reload themselves. View every capture before publishing it, and mask
personal data and secrets in it.

If publishing is unavailable or refused, serve the folder with
`python3 -m http.server --bind 127.0.0.1` and give the user that address.

## Comparing

For images, `scripts/compare.py` in this skill's folder prints a score (0 is
identical), the share of changed pixels, and the worst regions as boxes. It also
writes a side-by-side image of reference, product, and heatmap:

```sh
uv run --with pillow --with numpy scripts/compare.py ref.png product.png --out diff.png
```

Pass `--mask x,y,w,h` (repeatable) for a twist or for content that changes on
every load. Every mask gets a reason in `checks.md`.

For motion, extract frames from both sides at the same timestamps with ffmpeg and
compare them pair by pair. For behaviour, replay the recorded inputs and diff the
outputs. For text, use a plain diff.

Freeze anything that varies between captures: clock, random seeds, network data,
animations, and font loading. Use the same browser and device scale on both sides.

## Rights

Match the design by building it in the product's own stack. Where a font, photo,
logo, or block of code belongs to someone else and the project has no right to
ship it, use the closest equivalent and list it as a remaining gap.
