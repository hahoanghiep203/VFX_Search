from __future__ import annotations

import argparse
import csv
import json
import math
import re
import struct
import zlib
from html import escape
from os.path import relpath
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
FRAME_RE = re.compile(r"^(?P<prefix>.+)_(?P<frame>\d+)_(?P<view>\d+)\.(?:png|jpe?g)$", re.IGNORECASE)
IMAGE_EXTS = {".png", ".jpg", ".jpeg"}


@dataclass
class ImageStats:
    width: int
    height: int
    mean_luma: float
    max_luma: int
    nonblack_ratio: float
    alpha_visible_ratio: float
    checksum: int


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Audit rendered VFX frames (.jpg/.png) for visual data quality.")
    parser.add_argument("--unity-project", default="")
    parser.add_argument("--vfxdata", default=None)
    parser.add_argument("--frames-dir", default=None)
    parser.add_argument("--output", default=None)
    parser.add_argument("--view", type=int, default=2, help="View index to audit visually. Default is 2, the 45-degree survey view.")
    parser.add_argument("--expected-frames", type=int, default=40)
    parser.add_argument("--expected-views", type=int, default=8)
    parser.add_argument("--max-folders", type=int, default=0)
    parser.add_argument(
        "--sample-frames",
        default="0,5,10,20,30,39",
        help="Comma-separated frame indexes to decode for visual statistics. Use 'all' to decode every frame in the selected view.",
    )
    parser.add_argument(
        "--decode-content",
        action="store_true",
        help="Decode PNG pixels for luma/visibility stats. Slower. Default uses fast header/size/hash proxy.",
    )
    return parser.parse_args()


def read_png_stats(path: Path) -> ImageStats:
    data = path.read_bytes()
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("not a PNG file")

    offset = len(PNG_SIGNATURE)
    width = height = bit_depth = color_type = None
    palette: list[tuple[int, int, int]] = []
    transparency: bytes = b""
    idat = bytearray()

    while offset + 8 <= len(data):
        length = struct.unpack(">I", data[offset : offset + 4])[0]
        chunk_type = data[offset + 4 : offset + 8]
        chunk_data = data[offset + 8 : offset + 8 + length]
        offset += 12 + length

        if chunk_type == b"IHDR":
            width, height, bit_depth, color_type, compression, filter_method, interlace = struct.unpack(">IIBBBBB", chunk_data)
            if compression != 0 or filter_method != 0 or interlace != 0:
                raise ValueError("unsupported PNG compression/filter/interlace")
        elif chunk_type == b"PLTE":
            palette = [
                tuple(chunk_data[i : i + 3])  # type: ignore[arg-type]
                for i in range(0, len(chunk_data), 3)
            ]
        elif chunk_type == b"tRNS":
            transparency = chunk_data
        elif chunk_type == b"IDAT":
            idat.extend(chunk_data)
        elif chunk_type == b"IEND":
            break

    if width is None or height is None or bit_depth is None or color_type is None:
        raise ValueError("missing IHDR")
    if bit_depth not in (8, 16):
        raise ValueError(f"unsupported bit depth {bit_depth}")

    channels = channels_for_color_type(color_type)
    bytes_per_sample = 2 if bit_depth == 16 else 1
    bpp = channels * bytes_per_sample
    row_bytes = width * bpp
    raw = zlib.decompress(bytes(idat))
    rows = unfilter(raw, width, height, row_bytes, bpp)

    luma_sum = 0.0
    max_luma = 0
    nonblack = 0
    alpha_visible = 0
    checksum = 2166136261
    total = width * height

    for row in rows:
        for x in range(width):
            r, g, b, a = pixel_rgba(row, x, color_type, bit_depth, palette, transparency)
            luma = int(round(0.2126 * r + 0.7152 * g + 0.0722 * b))
            luma_sum += luma
            max_luma = max(max_luma, luma)
            if luma > 8 or a > 8:
                nonblack += 1
            if a > 8:
                alpha_visible += 1
            checksum = fnv1a(checksum, r, g, b, a)

    return ImageStats(
        width=width,
        height=height,
        mean_luma=luma_sum / max(total, 1),
        max_luma=max_luma,
        nonblack_ratio=nonblack / max(total, 1),
        alpha_visible_ratio=alpha_visible / max(total, 1),
        checksum=checksum,
    )


def read_png_header(path: Path) -> tuple[int, int]:
    with path.open("rb") as handle:
        data = handle.read(33)
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("not a PNG file")
    if data[12:16] != b"IHDR":
        raise ValueError("missing IHDR")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def quick_file_hash(path: Path) -> int:
    value = 2166136261
    size = path.stat().st_size
    value = fnv1a(value, size & 0xFF, (size >> 8) & 0xFF, (size >> 16) & 0xFF, (size >> 24) & 0xFF)
    with path.open("rb") as handle:
        chunk = handle.read(8192)
        for item in chunk:
            value ^= item
            value = (value * 16777619) & 0xFFFFFFFF
        if size > 8192:
            handle.seek(max(0, size - 8192))
            chunk = handle.read(8192)
            for item in chunk:
                value ^= item
                value = (value * 16777619) & 0xFFFFFFFF
    return value


def channels_for_color_type(color_type: int) -> int:
    if color_type == 0:
        return 1
    if color_type == 2:
        return 3
    if color_type == 3:
        return 1
    if color_type == 4:
        return 2
    if color_type == 6:
        return 4
    raise ValueError(f"unsupported color type {color_type}")


def unfilter(raw: bytes, width: int, height: int, row_bytes: int, bpp: int) -> list[bytes]:
    rows: list[bytes] = []
    pos = 0
    prev = bytearray(row_bytes)
    for _ in range(height):
        filter_type = raw[pos]
        pos += 1
        current = bytearray(raw[pos : pos + row_bytes])
        pos += row_bytes

        for i in range(row_bytes):
            left = current[i - bpp] if i >= bpp else 0
            up = prev[i]
            up_left = prev[i - bpp] if i >= bpp else 0
            if filter_type == 1:
                current[i] = (current[i] + left) & 0xFF
            elif filter_type == 2:
                current[i] = (current[i] + up) & 0xFF
            elif filter_type == 3:
                current[i] = (current[i] + ((left + up) >> 1)) & 0xFF
            elif filter_type == 4:
                current[i] = (current[i] + paeth(left, up, up_left)) & 0xFF
            elif filter_type != 0:
                raise ValueError(f"unsupported PNG filter {filter_type}")

        rows.append(bytes(current))
        prev = current
    return rows


def paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def pixel_rgba(
    row: bytes,
    x: int,
    color_type: int,
    bit_depth: int,
    palette: list[tuple[int, int, int]],
    transparency: bytes,
) -> tuple[int, int, int, int]:
    step = 2 if bit_depth == 16 else 1
    if color_type == 0:
        y = sample(row, x, step)
        return y, y, y, 255
    if color_type == 2:
        base = x * 3 * step
        return sample_at(row, base, step), sample_at(row, base + step, step), sample_at(row, base + 2 * step, step), 255
    if color_type == 3:
        idx = row[x]
        r, g, b = palette[idx] if idx < len(palette) else (0, 0, 0)
        a = transparency[idx] if idx < len(transparency) else 255
        return r, g, b, a
    if color_type == 4:
        base = x * 2 * step
        y = sample_at(row, base, step)
        a = sample_at(row, base + step, step)
        return y, y, y, a
    if color_type == 6:
        base = x * 4 * step
        return (
            sample_at(row, base, step),
            sample_at(row, base + step, step),
            sample_at(row, base + 2 * step, step),
            sample_at(row, base + 3 * step, step),
        )
    raise ValueError(f"unsupported color type {color_type}")


def sample(row: bytes, index: int, step: int) -> int:
    return sample_at(row, index * step, step)


def sample_at(row: bytes, offset: int, step: int) -> int:
    return row[offset] if step == 1 else row[offset]


def fnv1a(value: int, *items: int) -> int:
    for item in items:
        value ^= item
        value = (value * 16777619) & 0xFFFFFFFF
    return value


def read_image_header(path: Path) -> tuple[int, int]:
    if path.suffix.lower() == ".png":
        return read_png_header(path)
    from PIL import Image

    with Image.open(path) as img:
        return img.size


def read_image_stats(path: Path) -> ImageStats:
    if path.suffix.lower() == ".png":
        return read_png_stats(path)
    from PIL import Image

    with Image.open(path) as img:
        rgb = img.convert("RGB")
        width, height = rgb.size
        raw_bytes = rgb.tobytes()

    luma_sum = 0.0
    max_luma = 0
    nonblack = 0
    checksum = 2166136261
    total = max(width * height, 1)
    for idx in range(0, len(raw_bytes), 3):
        r = raw_bytes[idx]
        g = raw_bytes[idx + 1]
        b = raw_bytes[idx + 2]
        luma = int(round(0.2126 * r + 0.7152 * g + 0.0722 * b))
        luma_sum += luma
        if luma > max_luma:
            max_luma = luma
        if luma > 8:
            nonblack += 1
        checksum = fnv1a(checksum, r, g, b, 255)

    return ImageStats(
        width=width,
        height=height,
        mean_luma=luma_sum / total,
        max_luma=max_luma,
        nonblack_ratio=nonblack / total,
        alpha_visible_ratio=nonblack / total,
        checksum=checksum,
    )


def group_images(folder: Path) -> dict[str, dict[tuple[int, int], Path]]:
    groups: dict[str, dict[tuple[int, int], Path]] = {}
    for path in folder.iterdir():
        if not path.is_file() or path.suffix.lower() not in IMAGE_EXTS:
            continue
        match = FRAME_RE.match(path.name)
        if not match:
            continue
        prefix = match.group("prefix")
        frame = int(match.group("frame"))
        view = int(match.group("view"))
        groups.setdefault(prefix, {})[(frame, view)] = path
    return groups


def parse_sample_frames(value: str, expected_frames: int) -> set[int] | None:
    if value.strip().lower() == "all":
        return None
    frames: set[int] = set()
    for part in value.split(","):
        part = part.strip()
        if not part:
            continue
        frame = int(part)
        if 0 <= frame < expected_frames:
            frames.add(frame)
    return frames


def audit_folder(
    folder: Path,
    view: int,
    expected_frames: int,
    expected_views: int,
    sample_frames: set[int] | None,
    decode_content: bool,
) -> dict[str, Any]:
    groups = group_images(folder)
    prefixes = sorted(groups)
    png_count = sum(len(items) for items in groups.values())
    row: dict[str, Any] = {
        "folder": str(folder),
        "folderName": folder.name,
        "status": "keep",
        "reasons": [],
        "pngCount": png_count,
        "prefixes": prefixes,
        "prefixCount": len(prefixes),
        "view": view,
        "viewImageCount": 0,
        "sampledViewImageCount": 0,
        "sampleImagePaths": [],
        "missingViewFrames": [],
        "missingAnyImages": 0,
        "corruptImages": [],
        "resolutionCounts": {},
        "meanLuma": 0.0,
        "maxLuma": 0,
        "meanNonBlackRatio": 0.0,
        "maxNonBlackRatio": 0.0,
        "blankViewImages": 0,
        "uniqueViewImages": 0,
        "sampleFileSizeMin": 0,
        "sampleFileSizeMedian": 0,
        "sampleFileSizeMax": 0,
        "tinySampleImages": 0,
    }

    if not prefixes:
        row["status"] = "review_candidate"
        row["reasons"].append("no_parseable_png_names")
        return row
    if len(prefixes) > 1:
        row["reasons"].append("mixed_frame_prefixes")

    selected_prefix = folder.name if folder.name in groups else prefixes[0]
    images = groups[selected_prefix]
    expected_all = expected_frames * expected_views
    row["missingAnyImages"] = max(expected_all - len(images), 0)
    if len(images) < expected_all:
        row["reasons"].append("incomplete_frame_grid")

    view_paths_all = [images[(frame, view)] for frame in range(expected_frames) if (frame, view) in images]
    missing_view = [frame for frame in range(expected_frames) if (frame, view) not in images]
    row["viewImageCount"] = len(view_paths_all)
    row["missingViewFrames"] = missing_view
    if missing_view:
        row["reasons"].append("missing_view_frames")

    if sample_frames is None:
        view_paths = view_paths_all
    else:
        view_paths = [images[(frame, view)] for frame in sorted(sample_frames) if (frame, view) in images]
    row["sampledViewImageCount"] = len(view_paths)
    row["sampleImagePaths"] = [str(path) for path in view_paths]

    stats: list[ImageStats] = []
    resolution_counts: Counter[str] = Counter()
    checksums: set[int] = set()
    sample_sizes: list[int] = []
    for path in view_paths:
        try:
            width, height = read_image_header(path)
            size = path.stat().st_size
            sample_sizes.append(size)
            resolution_counts[f"{width}x{height}"] += 1
            checksums.add(quick_file_hash(path))
            if decode_content:
                stat = read_image_stats(path)
                stats.append(stat)
        except Exception as exc:  # noqa: BLE001 - report exact corrupt file.
            if len(row["corruptImages"]) < 20:
                row["corruptImages"].append({"path": str(path), "error": f"{type(exc).__name__}: {exc}"})
            continue

    row["resolutionCounts"] = dict(resolution_counts)
    row["uniqueViewImages"] = len(checksums)
    if sample_sizes:
        sizes = sorted(sample_sizes)
        row["sampleFileSizeMin"] = sizes[0]
        row["sampleFileSizeMedian"] = sizes[len(sizes) // 2]
        row["sampleFileSizeMax"] = sizes[-1]
        row["tinySampleImages"] = sum(1 for size in sizes if size < 6000)
        if row["sampleFileSizeMax"] < 6000:
            row["reasons"].append("very_small_render_files")
        if row["tinySampleImages"] >= max(3, math.ceil(len(sizes) * 0.8)):
            row["reasons"].append("mostly_tiny_render_files")
    if row["corruptImages"]:
        row["reasons"].append("corrupt_png")
    if not sample_sizes:
        row["reasons"].append("no_valid_view_images")
    elif len(sample_sizes) >= 4 and row["uniqueViewImages"] <= 2:
        row["reasons"].append("static_or_duplicate_view")

    if stats:
        row["meanLuma"] = round(sum(s.mean_luma for s in stats) / len(stats), 4)
        row["maxLuma"] = max(s.max_luma for s in stats)
        row["meanNonBlackRatio"] = round(sum(s.nonblack_ratio for s in stats) / len(stats), 6)
        row["maxNonBlackRatio"] = round(max(s.nonblack_ratio for s in stats), 6)
        row["blankViewImages"] = sum(1 for s in stats if s.max_luma < 12 and s.nonblack_ratio < 0.002)

        if row["blankViewImages"] >= max(5, math.ceil(len(stats) * 0.8)):
            row["reasons"].append("mostly_blank_view")
        if row["maxLuma"] < 20 or row["maxNonBlackRatio"] < 0.001:
            row["reasons"].append("very_low_visibility")
        if len(stats) >= 10 and row["uniqueViewImages"] <= 2:
            row["reasons"].append("static_or_duplicate_view")

    row["status"] = "review_candidate" if row["reasons"] else "keep"
    return row


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    fields = [
        "status",
        "reasons",
        "folderName",
        "pngCount",
        "prefixes",
        "view",
        "viewImageCount",
        "sampledViewImageCount",
        "missingAnyImages",
        "meanLuma",
        "maxLuma",
        "meanNonBlackRatio",
        "maxNonBlackRatio",
        "blankViewImages",
        "uniqueViewImages",
        "sampleFileSizeMin",
        "sampleFileSizeMedian",
        "sampleFileSizeMax",
        "tinySampleImages",
        "resolutionCounts",
        "corruptImages",
        "folder",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: csv_value(row.get(field)) for field in fields})


def csv_value(value: Any) -> str:
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return "" if value is None else str(value)


def write_markdown(path: Path, summary: dict[str, Any], rows: list[dict[str, Any]]) -> None:
    reason_counts = Counter(reason for row in rows for reason in row["reasons"])
    with path.open("w", encoding="utf-8") as handle:
        handle.write("# VFX Rendered Image Audit\n\n")
        handle.write(f"- Generated UTC: `{summary['generatedAt']}`\n")
        handle.write(f"- Frames root: `{summary['framesRoot']}`\n")
        handle.write(f"- View audited: `{summary['view']}`\n")
        handle.write(f"- Frame folders: `{summary['folderCount']}`\n\n")
        handle.write("## Status Counts\n\n")
        for status, count in summary["statusCounts"].items():
            handle.write(f"- `{status}`: {count}\n")
        handle.write("\n## Reason Counts\n\n")
        for reason, count in sorted(reason_counts.items(), key=lambda item: (-item[1], item[0])):
            handle.write(f"- `{reason}`: {count}\n")
        handle.write("\n## Review Candidates\n\n")
        handle.write("| Reasons | Folder | PNGs | View images | Mean luma | Max nonblack | Unique | Prefixes |\n")
        handle.write("| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |\n")
        for row in rows:
            if row["status"] == "keep":
                continue
            handle.write(
                "| {reasons} | `{folder}` | {pngs} | {view_images} | {luma} | {nonblack} | {unique} | {prefixes} |\n".format(
                    reasons=", ".join(row["reasons"]),
                    folder=row["folderName"],
                    pngs=row["pngCount"],
                    view_images=row["viewImageCount"],
                    luma=row["meanLuma"],
                    nonblack=row["maxNonBlackRatio"],
                    unique=row["uniqueViewImages"],
                    prefixes=", ".join(row["prefixes"][:4]),
                )
            )


def write_html(path: Path, summary: dict[str, Any], rows: list[dict[str, Any]]) -> None:
    review_rows = [row for row in rows if row["status"] != "keep"]
    with path.open("w", encoding="utf-8") as handle:
        handle.write("""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>VFX Image Audit Review</title>
<style>
body { margin: 0; font-family: Arial, sans-serif; background: #f5f7fb; color: #111827; }
header { position: sticky; top: 0; background: #111827; color: white; padding: 16px 24px; z-index: 2; }
main { padding: 18px 24px 40px; }
.summary { display: flex; gap: 12px; flex-wrap: wrap; margin-bottom: 18px; }
.pill { background: white; border: 1px solid #d6dde8; border-radius: 6px; padding: 10px 12px; }
.case { background: white; border: 1px solid #d6dde8; border-radius: 6px; margin: 14px 0; overflow: hidden; }
.case h2 { font-size: 16px; margin: 0; padding: 12px 14px; background: #eef3f8; }
.meta { padding: 10px 14px; font-size: 13px; color: #374151; display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 6px 12px; }
.strip { display: flex; gap: 8px; padding: 12px 14px 16px; overflow-x: auto; background: #0b0f14; }
.strip img { width: 160px; height: 160px; object-fit: contain; background: #05070a; border: 1px solid #273244; }
.reasons { color: #991b1b; font-weight: 700; }
</style>
</head>
<body>
""")
        handle.write("<header><h1>VFX Image Audit Review</h1></header><main>\n")
        handle.write("<div class=\"summary\">\n")
        handle.write(f"<div class=\"pill\">Folders: <b>{summary['folderCount']}</b></div>\n")
        handle.write(f"<div class=\"pill\">Review candidates: <b>{len(review_rows)}</b></div>\n")
        handle.write(f"<div class=\"pill\">View: <b>{summary['view']}</b></div>\n")
        handle.write(f"<div class=\"pill\">Sample frames: <b>{escape(str(summary['sampleFrames']))}</b></div>\n")
        handle.write("</div>\n")
        for row in review_rows:
            handle.write("<section class=\"case\">\n")
            handle.write(f"<h2>{escape(row['folderName'])}</h2>\n")
            handle.write("<div class=\"meta\">\n")
            handle.write(f"<div class=\"reasons\">{escape(', '.join(row['reasons']))}</div>\n")
            handle.write(f"<div>PNGs: {row['pngCount']}</div>\n")
            handle.write(f"<div>View images: {row['viewImageCount']}</div>\n")
            handle.write(f"<div>Unique sampled: {row['uniqueViewImages']}</div>\n")
            handle.write(f"<div>Size max: {row['sampleFileSizeMax']}</div>\n")
            handle.write(f"<div>Prefixes: {escape(', '.join(row['prefixes']))}</div>\n")
            handle.write("</div>\n<div class=\"strip\">\n")
            for image_path in row.get("sampleImagePaths", []):
                src = relpath(image_path, path.parent).replace("\\", "/")
                handle.write(f"<img src=\"{escape(src)}\" loading=\"lazy\" alt=\"{escape(row['folderName'])}\">\n")
            handle.write("</div>\n</section>\n")
        handle.write("</main></body></html>\n")


def main() -> None:
    args = parse_args()
    repo_root = Path(__file__).resolve().parents[2]
    unity_project = (repo_root / args.unity_project).resolve() if args.unity_project else repo_root
    if args.vfxdata:
        vfxdata = (Path(args.vfxdata) if Path(args.vfxdata).is_absolute() else repo_root / args.vfxdata).resolve()
    elif args.unity_project:
        vfxdata = (unity_project / "VFXData").resolve()
    else:
        vfxdata = (repo_root / "VFXData").resolve()
    if args.frames_dir:
        frames_root = (Path(args.frames_dir) if Path(args.frames_dir).is_absolute() else repo_root / args.frames_dir).resolve()
    else:
        frames_root = vfxdata / "Frames"
    output = (Path(args.output) if args.output else vfxdata / "CleanupAudit").resolve()
    output.mkdir(parents=True, exist_ok=True)

    folders = sorted(path for path in frames_root.iterdir() if path.is_dir())
    if args.max_folders > 0:
        folders = folders[: args.max_folders]

    sample_frames = parse_sample_frames(args.sample_frames, args.expected_frames)
    rows = [
        audit_folder(folder, args.view, args.expected_frames, args.expected_views, sample_frames, args.decode_content)
        for folder in folders
    ]
    status_counts = Counter(row["status"] for row in rows)
    summary = {
        "schemaVersion": "1.0-vfx-image-audit",
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "framesRoot": str(frames_root),
        "folderCount": len(folders),
        "view": args.view,
        "expectedFrames": args.expected_frames,
        "expectedViews": args.expected_views,
        "sampleFrames": "all" if sample_frames is None else sorted(sample_frames),
        "decodeContent": args.decode_content,
        "statusCounts": dict(status_counts),
    }
    report = {**summary, "results": rows}

    (output / "vfx_image_audit_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    write_csv(output / "vfx_image_audit_candidates.csv", rows)
    write_markdown(output / "vfx_image_audit_report.md", summary, rows)
    write_html(output / "vfx_image_audit_review.html", summary, rows)

    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
