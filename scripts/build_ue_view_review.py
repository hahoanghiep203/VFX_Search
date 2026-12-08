"""Make a labeled, same-time angle sheet for every effect in a UE review run."""

import argparse
import json
import os
from pathlib import Path
from statistics import median
from urllib.parse import quote

from PIL import Image, ImageChops, ImageDraw, ImageFont


def font(size):
    try:
        return ImageFont.truetype("segoeui.ttf", size)
    except OSError:
        return ImageFont.load_default()


def read(path, size, check_preview=False):
    with Image.open(path) as img:
        if check_preview and "A" in img.getbands() and img.getchannel("A").getextrema() != (255, 255):
            raise ValueError(f"non-opaque review frame: {path}")
        rgb = img.convert("RGB")
        if check_preview and all(high == 0 for _low, high in rgb.getextrema()):
            raise ValueError(f"black review frame: {path}")
        return rgb.resize((size, size), Image.Resampling.LANCZOS)


def best_frame(frames):
    """Use the two closest front views to find a representative time."""
    if len(frames) < 3:
        return max(frames, key=lambda frame: frame["t"])
    # An adaptive shot changes the backdrop as the camera zooms. A plain
    # temporal difference can mistake an empty startup frame for peak action.
    if all(frame.get("camera_framing") and
           all("probe_coverage" in camera for camera in frame["camera_framing"])
           for frame in frames):
        def score(i):
            visible = [min(camera["probe_coverage"], 0.5) for camera in frames[i]["camera_framing"]]
            return (sum(value >= 0.02 for value in visible), sum(visible), -abs(i - len(frames) // 2))
        return frames[max(range(len(frames)), key=score)]
    scores = [0] * len(frames)
    for view in (0, 1):
        rows = []
        for frame in frames:
            image = read(frame["images"][view], 24)
            pixels = image.get_flattened_data() if hasattr(image, "get_flattened_data") else image.getdata()
            rows.append(list(pixels))
        for pixels in zip(*rows):
            baseline = [median(values) for values in zip(*pixels)]
            for i, pixel in enumerate(pixels):
                difference = sum(abs(v - b) for v, b in zip(pixel, baseline))
                scores[i] += max(0, difference - 22)
    return frames[max(range(len(frames)), key=lambda i: (scores[i], -abs(i - len(frames) // 2)))]


def fit_views(frames, view_count):
    """Estimate a stable zoom per angle from foreground colors across the clip."""
    size = 192
    windows = []
    for view in range(view_count):
        accumulated = Image.new("L", (size, size))
        for frame in frames:
            r, g, b = read(frame["images"][view], size).split()
            # The current UE stage is pale blue with a neutral translucent floor.
            # Look for warm/neutral highlights, saturated blues, and deep shadows.
            mask = ImageChops.subtract(g, r).point(lambda n: 255 if n <= 4 else 0)
            for signal in (
                ImageChops.subtract(b, g).point(lambda n: 255 if n >= 14 else 0),
                g.point(lambda n: 255 if n >= 240 else 0),
                b.point(lambda n: 255 if n <= 172 else 0),
            ):
                mask = ImageChops.lighter(mask, signal)
            accumulated = ImageChops.lighter(accumulated, mask)
        # Ignore isolated sample pixels, but preserve thin arcs and trails.
        if accumulated.histogram()[255] < 8 or not (bounds := accumulated.getbbox()):
            windows.append([0, 0, 1])
            continue
        x0, y0, x1, y1 = bounds
        width = min(1, max(0.125, max(x1 - x0, y1 - y0) / (size * 0.86)))
        x = min(1 - width, max(0, (x0 + x1) / (2 * size) - width / 2))
        y = min(1 - width, max(0, (y0 + y1) / (2 * size) - width / 2))
        windows.append([round(n, 5) for n in (x, y, width)])
    return windows


def draw_effect(canvas, record, frame, views, y, size, cols):
    draw = ImageDraw.Draw(canvas)
    draw.text((12, y + 3), f"{record['name']}   •   {record['source_pack']}   •   {frame['t']:.2f} s",
              fill="white", font=font(20))
    y += 36
    for i, (view, path) in enumerate(zip(views, frame["images"])):
        x = (size + 8) * (i % cols) + 8
        top = y + (size + 32) * (i // cols)
        draw.text((x, top), view["name"], fill="#d2e5ff", font=font(15))
        canvas.paste(read(path, size, check_preview=True), (x, top + 22))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--feature", nargs="*", default=[])
    parser.add_argument("--samples", type=int, default=12)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8-sig"))
    views = manifest["camera_views"]
    if len(views) != 8:
        raise ValueError("Expected eight review views")
    args.output.mkdir(parents=True, exist_ok=True)
    sheets = args.output / "effects"
    sheets.mkdir(exist_ok=True)
    index = ["# Unreal VFX — camera review", "", "Each sheet compares eight views at one time.", ""]
    featured = []
    feature_names = {name.casefold() for name in args.feature}
    review = []
    output_root = args.output.resolve()
    problems = []
    images = complete = metadata_only = 0
    for record in manifest["records"]:
        if not record["placeable"]:
            metadata_only += 1
            continue
        frames = record.get("frames", [])
        try:
            if len(frames) != args.samples or record.get("capture_error"):
                raise ValueError(record.get("capture_error", f"{len(frames)} time samples"))
            for frame in frames:
                if len(frame["images"]) != len(views) or len(set(frame["images"])) != len(views):
                    raise ValueError(f"incomplete camera set at {frame['t']} s")
                for path in frame["images"]:
                    with Image.open(path) as img:
                        if img.format != "PNG" or img.size != (record["resolution"],) * 2:
                            raise ValueError(f"unexpected PNG format or size: {path}")
                        img.verify()
            frame = best_frame(frames)
            sheet = Image.new("RGB", (1096, 630), "#151d2a")
            draw_effect(sheet, record, frame, views, 4, 264, 4)
            stem = Path(frame["images"][0]).parent.name
            name = f"{stem}.jpg"
            sheet.save(sheets / name, quality=91, subsampling=0, optimize=True)
        except (OSError, ValueError, SyntaxError) as error:
            problems.append({"asset": record["asset_path"], "error": str(error)})
            continue
        index.append(f"- [{record['name']}](effects/{quote(name)}) — {record['source_pack']} · {frame['t']:.2f} s")
        review.append({
            "name": record["name"],
            "path": record["asset_path"],
            "pack": record["source_pack"],
            "featured": frames.index(frame),
            "fit": fit_views(frames, len(views)),
            "frames": [
                {"t": sample["t"], "images": [
                    quote(Path(os.path.relpath(path, output_root)).as_posix())
                    for path in sample["images"]
                ]}
                for sample in frames
            ],
        })
        if record["name"].casefold() in feature_names:
            featured.append((record, frame))
            feature_names.remove(record["name"].casefold())
        images += len(frames) * len(views)
        complete += 1
    if not featured:
        featured = [
            (rec, best_frame(rec["frames"])) for rec in manifest["records"]
            if rec.get("frames") and not any(item["asset"] == rec["asset_path"] for item in problems)
        ][:4]
    if featured:
        size, row = 152, 224
        overview = Image.new("RGB", ((size + 8) * len(views) + 8, row * len(featured) + 8), "#151d2a")
        for i, (record, frame) in enumerate(featured):
            draw_effect(overview, record, frame, views, i * row + 4, size, len(views))
        overview.save(args.output / "comparison.png", optimize=True)
    (args.output / "index.md").write_text("\n".join(index) + "\n", encoding="utf-8")
    report = {"complete_effects": complete, "verified_pngs": images, "metadata_only": metadata_only, "problems": problems}
    (args.output / "validation.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    data = json.dumps({
        "run": args.manifest.parent.name, "views": views, "effects": review,
        "metadata_only": metadata_only, "incomplete": len(problems),
    }, separators=(",", ":"))
    template = Path(__file__).with_name("ue_view_review.html").read_text(encoding="utf-8")
    (args.output / "index.html").write_text(
        template.replace("%%CAPTURE_DATA%%", data.replace("<", "\\u003c")), encoding="utf-8"
    )
    print(json.dumps(report))
    return bool(problems)


if __name__ == "__main__":
    raise SystemExit(main())
