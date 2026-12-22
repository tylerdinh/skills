# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "pillow", "playwright==1.56.0"]
# ///
import argparse
import asyncio
import collections
import itertools
import json
import pathlib
import re
import shutil
import sys

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None

READ_FACTS = """() => {
  const clean = text => text.replace(/\\s+/g, ' ').trim();
  const px = value => Math.round(value * 100) / 100;
  const clear = value => value === 'rgba(0, 0, 0, 0)' || value === 'transparent';
  const box = el => {
    const r = el.getBoundingClientRect();
    return [px(r.x + scrollX), px(r.y + scrollY), px(r.width), px(r.height)];
  };
  const surface = start => {
    for (let el = start; el && el !== document.documentElement; el = el.parentElement) {
      const s = getComputedStyle(el);
      if (!clear(s.backgroundColor) || s.backgroundImage !== 'none' ||
          s.boxShadow !== 'none' || parseFloat(s.borderTopWidth) ||
          parseFloat(s.borderBottomWidth)) {
        return {at: box(el), style: {'surface size': box(el).slice(2).join(' x '),
          'background': s.backgroundColor,
          'background image': s.backgroundImage.slice(0, 200),
          'radius': s.borderRadius, 'shadow': s.boxShadow, 'padding': s.padding,
          'border': ['Top', 'Right', 'Bottom', 'Left'].filter(d => parseFloat(s[`border${d}Width`]))
            .map(d => `${d.toLowerCase()} ${s[`border${d}Width`]} ${s[`border${d}Style`]} ${s[`border${d}Color`]}`).join(', ') || 'none'}};
      }
    }
    return {at: null, style: {}};
  };
  const found = [];
  for (const el of document.body.querySelectorAll('*')) {
    const tag = el.tagName.toLowerCase();
    if (/^(script|style|noscript|template|br)$/.test(tag) || el.closest('svg') !== (tag === 'svg' ? el : null)) continue;
    const own = clean([...el.childNodes].filter(n => n.nodeType === 3).map(n => n.data).join(' '));
    const visual = /^(img|svg|video|canvas)$/.test(tag);
    const key = own || (visual ? `[${tag}]` : el.placeholder ? clean(el.placeholder) : '');
    const at = box(el);
    if (!key || !at[2] || !at[3] || !el.checkVisibility({opacityProperty: true, visibilityProperty: true})) continue;
    const s = getComputedStyle(el);
    const type = visual ? {} : {
      'font': s.fontFamily.split(',')[0].replace(/["']/g, ''), 'font size': s.fontSize,
      'weight': s.fontWeight, 'line height': s.lineHeight, 'tracking': s.letterSpacing,
      'color': s.color, 'case': s.textTransform, 'align': s.textAlign, 'decoration': s.textDecorationLine};
    const motion = s.transitionDuration.split(',').some(d => parseFloat(d))
      ? {'transition': `${s.transitionProperty} ${s.transitionDuration} ${s.transitionTimingFunction}`} : {};
    const moving = s.animationName !== 'none'
      ? {'animation': `${s.animationName} ${s.animationDuration} ${s.animationTimingFunction}`} : {};
    const behind = surface(el);
    found.push({key: key.slice(0, 80), box: at, surface: behind.at,
      style: {...type, ...behind.style, ...motion, ...moving}});
  }
  return found;
}"""

SURFACE = frozenset(
    (
        "surface size",
        "background",
        "background image",
        "radius",
        "shadow",
        "padding",
        "border",
    )
)

READ_PAGE = """() => ({
  sideways_scroll: Math.max(0, document.documentElement.scrollWidth - innerWidth),
  tab_stops: [...document.querySelectorAll('a[href], button, input, select, textarea, [tabindex]')]
    .filter(el => el.tabIndex >= 0 && !el.disabled && el.checkVisibility({visibilityProperty: true})).length,
  requests: performance.getEntriesByType('resource').length + 1,
  kilobytes: Math.round(performance.getEntriesByType('resource')
    .concat(performance.getEntriesByType('navigation'))
    .reduce((sum, entry) => sum + entry.encodedBodySize, 0) / 102.4) / 10,
})"""

LOAD_LAZY = """async () => {
  const wait = ms => new Promise(done => setTimeout(done, ms));
  for (let y = 0; y < Math.min(document.body.scrollHeight, 30000); y += innerHeight) {
    scrollTo(0, y);
    await wait(60);
  }
  scrollTo(0, 0);
  await document.fonts.ready;
  await Promise.race([wait(3000), Promise.all([...document.images].map(i => i.decode().catch(() => 0)))]);
}"""


def slug(name: str) -> str:
    """Turns a state name into a file name."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def read_json(path: pathlib.Path, default=None):
    """Reads a JSON file, or returns the default when it does not exist."""
    if default is not None and not path.exists():
        return default
    return json.loads(path.read_text())


def write_json(path: pathlib.Path, value) -> None:
    """Writes a value as indented JSON, creating the folder if needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=1, ensure_ascii=False) + "\n")


def load_states(root: pathlib.Path, only: list[str] | None) -> list[dict]:
    """Returns the recipe's states, limited to the named ones if given."""
    states = read_json(root / "recipe.json")["states"]
    slugs = [slug(state["name"]) for state in states]
    if "" in slugs or len(set(slugs)) != len(slugs):
        sys.exit("State names must be unique and contain letters or digits.")
    if not only:
        return states
    wanted = {slug(name) for name in only}
    if unknown := wanted - set(slugs):
        sys.exit(f"Not in recipe.json: {', '.join(sorted(unknown))}")
    return [state for state in states if slug(state["name"]) in wanted]


async def run_steps(page, steps: list) -> None:
    """Performs recipe steps such as ["click", "text=Menu"] on the page."""
    for name, *values in steps:
        if name in ("click", "hover", "focus", "fill"):
            await getattr(page.locator(values[0]).first, name)(*values[1:])
        elif name == "press":
            await page.keyboard.press(values[0])
        elif name == "scroll":
            await page.evaluate("y => scrollTo(0, y)", values[0])
        elif name == "wait":
            await page.wait_for_timeout(values[0])
        elif name == "eval":
            await page.evaluate(values[0])
        else:
            raise ValueError(f"Unknown step in recipe.json: {name}")


def for_side(value, side: str):
    """Picks one side's value from {"ref": ..., "product": ...}, or a shared one."""
    return value.get(side) if isinstance(value, dict) else value


async def capture_state(
    browser, recipe: dict, side: str, state: dict, out: pathlib.Path
) -> None:
    """Screenshots one state of one side and records its exact styles."""
    from playwright import async_api

    width, height = state.get("viewport", [1440, 900])
    context = await browser.new_context(
        viewport={"width": width, "height": height},
        device_scale_factor=state.get("scale", 2),
        color_scheme=state.get("theme", "light"),
        storage_state=for_side(recipe.get("login"), side),
    )
    page = await context.new_page()
    page.set_default_timeout(8000)
    page.set_default_navigation_timeout(30000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)[:200]))
    page.on(
        "console",
        lambda m: errors.append(m.text[:200]) if m.type == "error" else None,
    )
    if recipe.get("time"):
        await page.clock.set_fixed_time(recipe["time"])
    await page.goto(recipe[side] + (for_side(state.get("path"), side) or ""))
    try:
        await page.wait_for_load_state("networkidle", timeout=5000)
    except async_api.TimeoutError:
        pass
    await page.evaluate(LOAD_LAZY)
    failed = None
    try:
        await run_steps(page, for_side(state.get("steps"), side) or [])
    except async_api.Error as error:
        if side == "ref":
            raise
        failed = str(error).split("\n")[0]
    masks = for_side(recipe.get("mask"), side) or []
    name = slug(state["name"])
    await page.screenshot(
        path=out / f"{name}.png",
        full_page=state.get("full", True),
        animations="disabled",
        mask=[page.locator(mask) for mask in masks],
    )
    write_json(out / f"{name}.json", await page.evaluate(READ_FACTS))
    health = await page.evaluate(READ_PAGE) | {"errors": errors[:5]}
    if failed:
        health["step_failed"] = failed
    write_json(out / f"{name}.page.json", health)
    await context.close()


async def capture(
    root: pathlib.Path, side: str, states: list[dict], outs: list[pathlib.Path]
) -> None:
    """Captures every state into every folder, a few pages at a time."""
    from playwright import async_api

    recipe = read_json(root / "recipe.json")
    if not recipe.get(side):
        sys.exit(f'recipe.json needs a "{side}" URL, or pass --images.')
    limit = asyncio.Semaphore(4)

    async def one(browser, state, out):
        """Captures one state, naming it if anything goes wrong."""
        async with limit:
            try:
                await capture_state(browser, recipe, side, state, out)
            except (async_api.Error, ValueError) as error:
                sys.exit(f"{side}, {state['name']}: {error}")

    for out in outs:
        out.mkdir(parents=True, exist_ok=True)
    async with async_api.async_playwright() as playwright:
        try:
            browser = await playwright.chromium.launch()
        except async_api.Error as error:
            if "playwright install" not in str(error):
                raise
            sys.exit(
                "Chromium is missing. Run: "
                "uv run --with playwright==1.56.0 playwright install chromium"
            )
        await asyncio.gather(
            *(one(browser, state, out) for out in outs for state in states)
        )
        await browser.close()


def take_images(states: list[dict], source: str, out: pathlib.Path) -> None:
    """Uses images made elsewhere in place of browser captures."""
    out.mkdir(parents=True, exist_ok=True)
    for state in states:
        name = f"{slug(state['name'])}.png"
        path = pathlib.Path(source) / name
        if not path.exists():
            sys.exit(f"Missing {path}")
        shutil.copy(path, out / name)


def load_image(path: pathlib.Path) -> Image.Image:
    """Opens an image as RGB, flattening transparency onto white."""
    image = Image.open(path).convert("RGBA")
    background = Image.new("RGBA", image.size, "white")
    return Image.alpha_composite(background, image).convert("RGB")


def difference(left: Image.Image, right: Image.Image) -> np.ndarray:
    """Returns per-pixel difference from 0 to 1.

    Area covered by only one image counts as fully different, so a size mismatch
    can never score as a match.
    """
    shared = (min(left.width, right.width), min(left.height, right.height))
    diff = np.ones(
        (max(left.height, right.height), max(left.width, right.width)),
        dtype=np.float32,
    )
    a = np.asarray(left.crop((0, 0, *shared)), dtype=np.int16)
    b = np.asarray(right.crop((0, 0, *shared)), dtype=np.int16)
    diff[: shared[1], : shared[0]] = np.abs(a - b).max(axis=2) / 255
    return diff


def score_of(diff: np.ndarray) -> float:
    """Returns the mean difference as a percentage, where 0 is identical."""
    return round(float(diff.mean(dtype=np.float64)) * 100, 4)


def worst_boxes(diff: np.ndarray, scale: float, count: int = 3) -> list[list[int]]:
    """Returns the areas that differ most, as [x, y, w, h] in CSS pixels."""
    cell = max(1, round(64 * scale))
    rows = np.arange(0, diff.shape[0], cell)
    columns = np.arange(0, diff.shape[1], cell)
    totals = np.add.reduceat(np.add.reduceat(diff, rows, axis=0), columns, axis=1)
    boxes = []
    for index in np.argsort(totals, axis=None)[::-1][:count]:
        row, column = np.unravel_index(index, totals.shape)
        if totals[row, column] > 0:
            boxes.append([int(column) * 64, int(row) * 64, 64, 64])
    return boxes


def write_sheet(
    left: Image.Image,
    right: Image.Image,
    diff: np.ndarray,
    box: list[int],
    scale: float,
    path: pathlib.Path,
) -> None:
    """Writes reference, product, and heatmap side by side, zoomed to one area."""
    width = min(diff.shape[1], round(560 * scale))
    height = min(diff.shape[0], round(560 * scale))
    x = round((box[0] + box[2] / 2) * scale - width / 2)
    y = round((box[1] + box[3] / 2) * scale - height / 2)
    x = max(0, min(x, diff.shape[1] - width))
    y = max(0, min(y, diff.shape[0] - height))
    area = (x, y, x + width, y + height)
    heat = np.zeros((height, width, 3), dtype=np.uint8)
    heat[..., 0] = np.sqrt(diff[y : y + height, x : x + width]) * 255
    sheet = Image.new("RGB", (width * 3 + 32, height), "gray")
    for index, part in enumerate(
        (left.crop(area), right.crop(area), Image.fromarray(heat))
    ):
        sheet.paste(part, (index * (width + 16), 0))
    sheet.thumbnail((2000, 2000))
    sheet.save(path)


def number_items(facts: list[dict]) -> dict[tuple[str, int], dict]:
    """Indexes facts by text and occurrence, so repeated text still pairs up."""
    seen = collections.Counter()
    items = {}
    for fact in facts:
        items[fact["key"], seen[fact["key"]]] = fact
        seen[fact["key"]] += 1
    return items


def compare_facts(left: list[dict], right: list[dict], told: set) -> dict:
    """Lists exact style differences between elements with the same text.

    Equal changes are grouped, because one wrong token shows up on many elements.
    Differences already in told are only counted, and new ones are added to it.
    """
    reference, product = number_items(left), number_items(right)
    groups = collections.defaultdict(list)
    surfaces = set()
    shift = None
    for key, fact in reference.items():
        if key not in product:
            continue
        other = product[key]
        styles = fact["style"], other["style"]
        behind = str((fact["surface"], other["surface"]))
        if behind in surfaces:
            styles = tuple(
                {k: v for k, v in style.items() if k not in SURFACE}
                for style in styles
            )
        surfaces.add(behind)
        for name in dict.fromkeys(itertools.chain(*styles)):
            values = tuple(style.get(name, "none") for style in styles)
            if values[0] != values[1]:
                groups[(name, *values)].append(key[0])
        moved = [b - a for a, b in zip(fact["box"], other["box"])]
        if shift is None and max(abs(moved[0]), abs(moved[1])) > 0.5:
            shift = {"text": key[0], "ref": fact["box"], "product": other["box"]}
    fresh = [group for group in groups.items() if group[0] not in told]
    ordered = sorted(fresh, key=lambda group: -len(group[1]))
    told.update(groups)
    result = {
        "styles": [
            {
                "property": name,
                "ref": ref,
                "product": value,
                "count": len(texts),
                "on": list(dict.fromkeys(texts))[:3],
            }
            for (name, ref, value), texts in ordered[:60]
        ],
        "styles_not_shown": max(0, len(ordered) - 60),
        "styles_in_earlier_states": len(groups) - len(fresh),
        "first_shift": shift,
        "missing": [key[0] for key in reference if key not in product][:20],
        "extra": [key[0] for key in product if key not in reference][:20],
    }
    return {name: value for name, value in result.items() if value}


def audit(root: pathlib.Path, lap: pathlib.Path, states: list[dict]) -> list[dict]:
    """Compares one lap with the reference and returns what still differs."""
    noise = read_json(root / "noise.json")
    kept = read_json(root / "scores.json", {})
    results = []
    told = set()
    for state in states:
        name = slug(state["name"])
        scale = state.get("scale", 2)
        left = load_image(root / "ref" / f"{name}.png")
        right = load_image(lap / f"{name}.png")
        diff = difference(left, right)
        score = score_of(diff)
        result = {"state": state["name"], "score": score, "noise": noise[name]}
        if name in kept:
            result["kept_score"] = kept[name]
            result["worse"] = score > kept[name] + noise[name]
        page = lap / f"{name}.page.json"
        if page.exists():
            result["page"] = read_json(page)
        if state.get("held_out"):
            results.append(result | {"held_out": True})
            continue
        result["pixels_match"] = score <= noise[name]
        if left.size != right.size:
            sizes = [[round(n / scale) for n in i.size] for i in (left, right)]
            result["size"] = dict(zip(("ref", "product"), sizes))
        shared = diff[
            : min(left.height, right.height), : min(left.width, right.width)
        ]
        if boxes := worst_boxes(shared, scale) or worst_boxes(diff, scale):
            sheet = lap / f"{name}-sheet.png"
            write_sheet(left, right, diff, boxes[0], scale, sheet)
            result |= {"worst": boxes, "sheet": str(sheet)}
        facts = [folder / f"{name}.json" for folder in (root / "ref", lap)]
        if all(path.exists() for path in facts):
            result |= compare_facts(*(read_json(path) for path in facts), told)
        results.append(result)
    return results


def find_fact(path: pathlib.Path, text: str) -> dict | None:
    """Finds the first recorded element with this text."""
    if not path.exists():
        return None
    facts = read_json(path)
    return next((fact for fact in facts if fact["key"] == text[:80]), None)


def crop_box(fact: dict, piece: dict) -> list[float]:
    """Returns the area to show for an element, in CSS pixels."""
    x, y, width, height = (piece.get("whole") and fact["surface"]) or fact["box"]
    pad = piece.get("pad", 16)
    left, top = max(0, x - pad), max(0, y - pad)
    return [
        round(n, 2) for n in (left, top, x + width + pad - left, y + height + pad - top)
    ]


def same_crop(
    paths: list[pathlib.Path], piece: dict, scale: float, noise: float
) -> bool:
    """Checks whether both sides of a crop show the same pixels."""
    boxes = [piece["box"], piece.get("productBox") or piece["box"]]
    images = []
    for path, (x, y, width, height) in zip(paths, boxes):
        edges = (x, y, x + width, y + height)
        images.append(load_image(path).crop([round(edge * scale) for edge in edges]))
    return score_of(difference(*images)) <= noise


def update_pieces(root: pathlib.Path, lap: pathlib.Path, pieces: list[dict]) -> None:
    """Fills in the values, crops, and status of pieces the lap can measure."""
    noise = read_json(root / "noise.json")
    recipe = {state["name"]: state for state in load_states(root, None)}
    for piece in pieces:
        state = recipe.get(piece.get("state"))
        if not state:
            continue
        name = slug(state["name"])
        images = [root / "ref" / f"{name}.png", lap / f"{name}.png"]
        if not images[1].exists():
            continue
        matches = None
        if text := piece.get("around"):
            ref = find_fact(root / "ref" / f"{name}.json", text)
            product = find_fact(lap / f"{name}.json", text)
            if ref is None:
                sys.exit(f'No "{text}" in the reference state {state["name"]}')
            if wanted := piece.get("property"):
                values = [
                    fact["style"].get(wanted, "none") if fact else "missing"
                    for fact in (ref, product)
                ]
                piece["ref"], piece["product"] = values
                matches = values[0] == values[1]
            else:
                piece["box"] = crop_box(ref, piece)
                if product:
                    piece["productBox"] = crop_box(product, piece)
                else:
                    matches = False
        if matches is None and piece.get("kind") == "crop" and piece.get("box"):
            matches = same_crop(images, piece, state.get("scale", 2), noise[name])
        if matches is not None and piece.get("status") != "twist":
            piece["status"] = "match" if matches else "gap"


def write_contact(root: pathlib.Path, states: list[dict]) -> pathlib.Path:
    """Writes one image showing every visible reference state."""
    images = []
    for state in states:
        if not state.get("held_out"):
            image = load_image(root / "ref" / f"{slug(state['name'])}.png")
            image.thumbnail((640, 1200))
            images.append(image)
    columns = min(3, len(images))
    rows = [images[i : i + columns] for i in range(0, len(images), columns)]
    heights = [max(image.height for image in row) + 16 for row in rows]
    sheet = Image.new("RGB", (columns * 656, sum(heights)), "gray")
    for row, top in zip(rows, itertools.accumulate(heights, initial=0)):
        for column, image in enumerate(row):
            sheet.paste(image, (column * 656, top))
    path = root / "ref" / "contact.png"
    sheet.save(path)
    return path


def lap_folder(root: pathlib.Path, number: int) -> pathlib.Path:
    """Returns the folder that holds one lap's captures."""
    return root / "laps" / f"{number:02d}"


def command_ref(args) -> None:
    """Freezes the reference and measures how much it varies by itself."""
    root = args.folder
    if (root / "scores.json").exists():
        sys.exit("The climb has started, so the reference is frozen.")
    states = load_states(root, None)
    if args.images:
        take_images(states, args.images, root / "ref")
        noise = {slug(state["name"]): 0.0 for state in states}
    else:
        folders = [root / "ref", root / "noise" / "2", root / "noise" / "3"]
        asyncio.run(capture(root, "ref", states, folders))
        noise = {}
        for state in states:
            name = slug(state["name"])
            images = [load_image(folder / f"{name}.png") for folder in folders]
            noise[name] = max(
                score_of(difference(a, b))
                for a, b in itertools.combinations(images, 2)
            )
    write_json(root / "noise.json", noise)
    contact = write_contact(root, states)
    print(json.dumps({"noise": noise, "contact_sheet": str(contact)}))


def command_lap(args) -> None:
    """Captures the product for one lap and prints the audit."""
    states = load_states(args.folder, args.only)
    out = lap_folder(args.folder, args.lap)
    if out.exists():
        shutil.rmtree(out)
    if args.images:
        take_images(states, args.images, out)
    else:
        asyncio.run(capture(args.folder, "product", states, [out]))
    results = audit(args.folder, out, states)
    write_json(out / "audit.json", results)
    for result in results:
        print(json.dumps(result, separators=(",", ":"), ensure_ascii=False))


def command_close(args) -> None:
    """Records a lap as kept or undone and puts the result on the board."""
    root, board = args.folder, args.folder / "board"
    data = read_json(board / "board.json")
    results = read_json(lap_folder(root, args.lap) / "audit.json")
    scores = read_json(root / "scores.json", {})
    shown = [result for result in results if not result.get("held_out")]
    kept = args.command == "keep"
    send, remove = {"board.json"}, []
    if not scores:
        send.add("index.html")
    if kept:
        entries = {entry["name"]: entry for entry in data.get("states", [])}
        recipe = {state["name"]: state for state in load_states(root, None)}
        for result in shown:
            name = slug(result["state"])
            entry = entries.setdefault(result["state"], {"name": result["state"]})
            old = entry.get("product")
            taken = lap_folder(root, args.lap) / f"{name}.png"
            if old and (board / old).exists():
                if (board / old).read_bytes() == taken.read_bytes():
                    continue
            entry["ref"] = f"ref/{name}.png"
            entry["product"] = f"product/{name}-{args.lap:02d}.png"
            entry["scale"] = recipe[result["state"]].get("scale", 2)
            for folder, source in (
                ("ref", root / "ref"),
                ("product", lap_folder(root, args.lap)),
            ):
                (board / folder).mkdir(parents=True, exist_ok=True)
                target = board / entry[folder]
                if folder == "product" or not target.exists():
                    shutil.copy(source / f"{name}.png", target)
                    send.add(entry[folder])
            if old and old != entry["product"]:
                (board / old).unlink(missing_ok=True)
                remove.append(old)
        data["states"] = list(entries.values())
    if kept:
        update_pieces(root, lap_folder(root, args.lap), data.get("pieces", []))
    if args.change:
        before = [scores[slug(r["state"])] for r in shown if slug(r["state"]) in scores]
        after = [r["score"] for r in shown]
        data.setdefault("laps", []).append(
            {
                "lap": args.lap,
                "gap": args.gap,
                "change": args.change,
                "before": f"{np.mean(before):.2f}% off" if before else "",
                "after": f"{np.mean(after):.2f}% off" if after else "",
                "kept": kept,
            }
        )
    if args.next:
        data["now"] = args.next
    if kept:
        scores |= {slug(result["state"]): result["score"] for result in results}
        write_json(root / "scores.json", scores)
    write_json(board / "board.json", data)
    gaps = [p["name"] for p in data.get("pieces", []) if p.get("status") == "gap"]
    print(json.dumps({"send": sorted(send), "remove": remove, "gaps": gaps}))


def command_say(args) -> None:
    """Changes the line on the board that says what is happening."""
    path = args.folder / "board" / "board.json"
    write_json(path, read_json(path) | {"now": args.text})
    print(json.dumps({"send": ["board.json"]}))


def command_compare(args) -> None:
    """Compares any two images."""
    left, right = load_image(args.ref), load_image(args.product)
    diff = difference(left, right)
    boxes = worst_boxes(diff, 1)
    if args.out and boxes:
        write_sheet(left, right, diff, boxes[0], 1, args.out)
    print(json.dumps({"score": score_of(diff), "worst": boxes}))


def main() -> None:
    """Runs one yoink command."""
    parser = argparse.ArgumentParser(description="Measure a yoink.")
    commands = parser.add_subparsers(dest="command", required=True)
    ref = commands.add_parser("ref", help="capture and freeze the reference")
    lap = commands.add_parser("lap", help="capture the product and audit it")
    keep = commands.add_parser("keep", help="record a lap that got closer")
    undo = commands.add_parser("undo", help="record a lap you reverted")
    say = commands.add_parser("say", help="change the board's status line")
    compare = commands.add_parser("compare", help="compare any two images")
    for command, run in (
        (ref, command_ref),
        (lap, command_lap),
        (keep, command_close),
        (undo, command_close),
        (say, command_say),
    ):
        command.add_argument("folder", type=pathlib.Path, help=".yoink/<name>")
        command.set_defaults(run=run)
    for command in (lap, keep, undo):
        command.add_argument("lap", type=int)
    for command in (ref, lap):
        command.add_argument("--images", help="folder of <state>.png files to use")
    lap.add_argument("--only", action="append", help="limit to this state")
    for command in (keep, undo):
        command.add_argument("--gap", default="", help="what was wrong")
        command.add_argument("--change", default="", help="what you changed")
        command.add_argument("--next", default="", help="what you will do next")
    say.add_argument("text")
    compare.add_argument("ref", type=pathlib.Path)
    compare.add_argument("product", type=pathlib.Path)
    compare.add_argument("--out", type=pathlib.Path)
    compare.set_defaults(run=command_compare)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
