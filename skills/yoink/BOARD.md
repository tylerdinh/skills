# The board

A private artifact where the user watches the reference and the product converge: a
mood board of the pieces, a full comparison, and every lap. It is also your scorecard.
`index.html` is finished; leave it as it is. The tool writes `states`, `laps`, and
`now`, and fills in the values, crops, and status of every piece that has a `state`.
You write the rest of `board.json` once:

```json
{
  "title": "Pricing page",
  "reference": {"label": "example.com pricing", "url": "https://example.com/pricing"},
  "twists": ["Keep our green"],
  "needs": [],
  "pieces": [
    {"name": "First card", "kind": "crop", "state": "Desktop", "around": "Bright rooms", "whole": true},
    {"name": "Card corners", "kind": "value", "state": "Desktop", "around": "Bright rooms", "property": "radius"},
    {"name": "Button colour", "kind": "color", "state": "Desktop", "around": "Get started", "property": "background", "status": "twist"},
    {"name": "Button hover", "kind": "curve", "state": "Desktop", "around": "Get started", "property": "transition"},
    {"name": "Menu closes on Escape", "kind": "value", "status": "gap", "ref": "yes", "product": "no"}
  ]
}
```

- Every property the reference shows belongs to a piece, and each piece names a fact
  that can be checked. "Looks clean" becomes the sizes and colours that cause it.
- Put the pieces that give the reference its character first: type, buttons, icons,
  photos, texture.
- `around` names an element by its exact text, and `property` is any style name the
  tool prints or `ref/<state>.json` lists. A piece without a `state` is yours to
  update, with `ref`, `product`, and `status` of `gap`, `match`, or `twist`.
- `crop` with `around` finds the element with that exact text in that state on both
  sides and follows it as the product changes. `whole` widens it to the card or button
  behind the text, and `pad` sets the margin (16). For anything without text, give
  `box`, and `productBox` if it sits elsewhere, as `[x, y, width, height]` in CSS
  pixels.
- `image` takes `ref` and `product` paths to files you put in the board folder
  yourself, including MP4 or WebM for motion, with optional `refValue` and
  `productValue`.
- `needs` lists only what the user must supply. Write names, gaps, and changes for the
  user, in plain words with the numbers.

## Publishing

Use the artifact tool that publishes files from disk (`publish_files`), after reading
its guide's pages topic. `keep` and `undo` print which files to `send` and `remove`,
relative to the board folder. The first time, send them all with the title
"Yoink <name>" and save the slug, version, and link in `.yoink/<name>/artifact.json`.
After that, publish to the same slug with the saved version as `base_version`, and
save the new one. Open boards reload themselves.

Publish kept laps. An undone lap goes out with the next kept one. View every capture
before it goes out the first time, and `mask` personal data and secrets.

If publishing is unavailable or refused, serve the folder with
`python3 -m http.server --bind 127.0.0.1` and give the user that address.
