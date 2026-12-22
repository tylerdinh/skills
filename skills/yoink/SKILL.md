---
name: yoink
description: Yoink a reference (site, app, component, animation, video, image, document, code behaviour) by hill climbing the current product toward it until the two match. Use when the user says "yoink", or asks to copy, clone, or exactly match a reference.
argument-hint: "<reference> [what to yoink] [twists]"
---

# Yoink

**Hill climb** the product toward the **reference**: measure the gap, close it, keep
only what measures closer, repeat until they match. The reference is the spec.
Where it conflicts with your taste, the product's current look, or a tidier design,
the reference wins.

A **twist** is a difference the user asked for ("same thing, but green"). Everything
else that differs is a **gap**.

`yoink` below means `uv run <this skill's folder>/scripts/yoink.py`. It captures,
scores, and updates the board, so your turns go to closing gaps.

## 1. Pin the reference

Settle the reference, the part of the product that should become it, and the twists.
Ask only if one is still unknown after looking.

Create `.yoink/<name>/` in the project, add `.yoink/` to `.git/info/exclude`, and copy
this skill's `board/` folder into it. Write `.yoink/<name>/recipe.json`:

```json
{
  "ref": "https://example.com", "product": "http://localhost:3000",
  "mask": [".live-visitor-count"],
  "states": [
    {"name": "Desktop", "viewport": [1440, 900]},
    {"name": "Menu open", "viewport": [390, 844], "steps": [["click", "text=Menu"]]},
    {"name": "Tablet", "viewport": [900, 900], "held_out": true}
  ]
}
```

- Cover every state in scope: viewports, themes, hover, focus, open, empty, error.
- Mark one or two in-between viewports or alternate contents `held_out`. The tool
  scores them and tells you nothing else, which exposes a product hardcoded to the
  captures you can see. Leave their images unopened until the final audit.
- Steps are `click`, `hover`, `focus`, `fill`, `press`, `scroll`, `wait`, and `eval`.
  A state can also set `path`, `theme`, `scale`, and `"full": false` for the viewport
  only. The recipe can set `time` to fix the clock and `login` to a Playwright
  storage state file. `path`, `steps`, `mask`, and `login` accept
  `{"ref": ..., "product": ...}` when the two sides need different values. A step the
  product cannot do yet is reported as `step_failed`, and is a gap.
- `mask` hides content that changes on every load, and twists that would drown out
  the score. Log the reason for each in `checks.md`.

Run `yoink ref .yoink/<name>`. It captures every state three times and reports the
**noise**, which is how much the reference differs from itself. Open the contact sheet
and confirm each state shows what you meant. The reference is now frozen.

Read exact values from the source where you can reach it: stylesheets, scripts,
keyframes, fonts, assets. For a reference or product that is not a web page, read
[OTHER-REFERENCES.md](OTHER-REFERENCES.md).

## 2. Set the baseline

Run `yoink lap .yoink/<name> 0`. For each state it prints the score (0 is identical),
the worst areas, and every style that differs between elements with the same text, as
exact values. `page` lists console errors, sideways scroll, tab stops, and weight. A
state's `sheet` image shows its worst area as reference, product, and heatmap.

Write down what must survive in `.yoink/<name>/checks.md`, each with its worst
acceptable result measured now: tests, existing features, load speed, keyboard and
screen reader access, and the twists. These are the **guardrails**.

Fill in the board as [BOARD.md](BOARD.md) describes, run
`yoink keep .yoink/<name> 0 --next "<first change>"`, publish it, and give the user
the link before the first change.

## 3. Climb

Each lap:

1. **Pick** the biggest gap, structure and missing parts first, then layout from the
   top down, type, colour, detail, motion. One wrong height near the top makes
   everything below it score as wrong; `first_shift` names where that starts.
2. **Change.** Copy the files you will touch, as they are now, to
   `.yoink/<name>/before/<n>/`, so any lap and the original can be restored. Put every gap
   whose exact value you already know into one lap. Give a lap to a single gap when
   you are inferring its value or trying a technique.
3. **Audit** with `yoink lap .yoink/<name> <n>`, adding `--only "<state>"` while
   working on one state. Judge from what it prints and from the sheets, since your
   code only shows what you intended. Look for what styles cannot tell you: icons,
   images, wrong copy, missing parts.
4. **Keep** it if the targeted gap shrank and nothing else got `worse`, held-out
   states included. If a structural fix makes a score worse, keep it only when
   `first_shift` or `size` explains why, and fix that next. Otherwise restore from
   `before/<n>/`, and split a lap that held several changes.
5. **Record** it with `yoink keep` or `yoink undo`, which also updates the board's
   pieces and lists the remaining `gaps`, then publish:

   ```sh
   yoink keep .yoink/<name> 3 --gap "Cards too square" --change "Rounded cards to 20px" --next "Match the button colour"
   ```

Rerun the guardrails whenever a lap could reach them, and audit every state before
you call one finished. Recipe, masks, and reference stay frozen: only the product
changes to close a gap.

Three laps on one gap without improvement is a **local peak**. Read `laps` in
`board.json`, then go back to the reference's source and rebuild that part with the
technique it uses.

Keep climbing without checking in. Stop when every piece is `match` or `twist` and
every state, held-out ones included, is within its noise, or when each remaining gap
needs something only the user can supply: a login, a licence, a decision. A twist
that shows in the pixels keeps a state above its noise; then its worst areas must
contain only the twist.

## 4. Final audit

Audit every state and rerun every guardrail, unless the last lap already did and
nothing has changed since. Give a fresh subagent only the
reference captures, the latest product captures, held-out ones included, and the
twists. Ask it for every difference it can see. Each one that is not a twist becomes a
gap: go back to step 3. Done when a fresh pass finds none.

Run `yoink say .yoink/<name> "<how it ended>"` and publish the board. Report the board link, the scores
against the noise, held-out scores, guardrails before and after, the twists, and any
remaining gap with what would close it. Say "exact" only when no gap remains.

## Rights

Read the source for its values: sizes, colours, spacing, timing. Write the code
yourself in the product's own stack. Where a font, photo, logo, illustration, custom
icon, or block of code belongs to someone else and the project has no right to ship
it, use the closest equivalent and list it as a remaining gap.
