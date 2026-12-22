import argparse
import json

import numpy as np
from PIL import Image


def parse_box(text: str) -> tuple[int, int, int, int]:
    """Parses "x,y,w,h" into a box."""
    try:
        x, y, w, h = (int(part) for part in text.split(","))
    except ValueError as error:
        raise argparse.ArgumentTypeError("expected x,y,w,h") from error
    if min(x, y) < 0 or min(w, h) <= 0:
        raise argparse.ArgumentTypeError("x,y must be >= 0 and w,h must be > 0")
    return x, y, w, h


def load(path: str) -> Image.Image:
    """Opens an image as RGB, flattening transparency onto white."""
    image = Image.open(path).convert("RGBA")
    background = Image.new("RGBA", image.size, "white")
    return Image.alpha_composite(background, image).convert("RGB")


def difference(
    reference: Image.Image,
    product: Image.Image,
    masks: list[tuple[int, int, int, int]],
) -> tuple[np.ndarray, np.ndarray]:
    """Returns per-pixel difference (0 to 1) and which pixels were counted.

    Area covered by only one image counts as fully different, so a size mismatch
    can never score as a match.
    """
    width = max(reference.width, product.width)
    height = max(reference.height, product.height)
    shared_w = min(reference.width, product.width)
    shared_h = min(reference.height, product.height)
    box = (0, 0, shared_w, shared_h)
    left = np.asarray(reference.crop(box), dtype=np.int16)
    right = np.asarray(product.crop(box), dtype=np.int16)

    covered = np.zeros((height, width), dtype=bool)
    covered[: reference.height, : reference.width] = True
    covered[: product.height, : product.width] = True
    diff = covered.astype(np.float64)
    diff[:shared_h, :shared_w] = np.abs(left - right).max(axis=2) / 255

    for x, y, w, h in masks:
        covered[y : y + h, x : x + w] = False
    diff[~covered] = 0
    return diff, covered


def worst_regions(diff: np.ndarray, cell: int, count: int) -> list[dict]:
    """Returns the grid cells that contribute most to the difference."""
    regions = []
    for y in range(0, diff.shape[0], cell):
        for x in range(0, diff.shape[1], cell):
            block = diff[y : y + cell, x : x + cell]
            total = float(block.sum())
            if total > 0:
                box = [x, y, block.shape[1], block.shape[0]]
                regions.append((total, box, float(block.mean())))
    regions.sort(key=lambda region: region[0], reverse=True)
    return [
        {"box": box, "score": round(mean * 100, 4)}
        for _, box, mean in regions[:count]
    ]


def write_sheet(
    reference: Image.Image, product: Image.Image, diff: np.ndarray, path: str
) -> None:
    """Writes reference, product, and heatmap next to each other."""
    height, width = diff.shape
    heat = np.zeros((height, width, 3), dtype=np.uint8)
    heat[..., 0] = (np.sqrt(diff) * 255).astype(np.uint8)
    gap = 16
    sheet = Image.new("RGB", (width * 3 + gap * 2, height), "gray")
    sheet.paste(reference, (0, 0))
    sheet.paste(product, (width + gap, 0))
    sheet.paste(Image.fromarray(heat), ((width + gap) * 2, 0))
    sheet.save(path)


def main() -> None:
    """Compares two images and prints the result as JSON."""
    parser = argparse.ArgumentParser(
        description="Measure how far a product image is from its reference."
    )
    parser.add_argument("reference")
    parser.add_argument("product")
    parser.add_argument("--out", help="write a side-by-side sheet here")
    parser.add_argument("--mask", type=parse_box, action="append", default=[])
    parser.add_argument("--cell", type=int, default=64)
    parser.add_argument("--top", type=int, default=8)
    args = parser.parse_args()
    if args.cell <= 0:
        parser.error("--cell must be > 0")

    reference = load(args.reference)
    product = load(args.product)
    diff, counted = difference(reference, product, args.mask)
    if not counted.any():
        parser.error("the masks cover the whole image")
    if args.out:
        write_sheet(reference, product, diff, args.out)
    print(
        json.dumps(
            {
                "score": round(float(diff[counted].mean()) * 100, 6),
                "changed_percent": round(
                    float((diff[counted] > 0).mean()) * 100, 6
                ),
                "same_size": reference.size == product.size,
                "reference_size": reference.size,
                "product_size": product.size,
                "worst_regions": worst_regions(diff, args.cell, args.top),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
