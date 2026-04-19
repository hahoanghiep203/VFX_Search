from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path
from typing import Dict, Iterable, List

import numpy as np

try:
    from PIL import Image
except ImportError as exc:  # pragma: no cover - import-time guard
    raise ImportError(
        "Pillow is required for frame cleaning. Install it with: pip install pillow"
    ) from exc


REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FRAMES_ROOT = REPO_ROOT / "Unity CLI" / "VFXData" / "Frames"
DEFAULT_REFERENCE_IMAGE = DEFAULT_FRAMES_ROOT / "Pseudo Frame" / "NO_FX_Frame.png"
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


def _load_image_rgb(path: Path, size: tuple[int, int] | None = None) -> np.ndarray:
    with Image.open(path) as img:
        rgb = img.convert("RGB")
        if size is not None and rgb.size != size:
            rgb = rgb.resize(size, Image.BILINEAR)
        arr = np.asarray(rgb, dtype=np.float32) / 255.0
    return arr


def _iter_frame_files(frames_root: Path, exclude_dirs: List[str]) -> Iterable[Path]:
    excluded = {name.strip().lower() for name in exclude_dirs if name.strip()}

    for path in sorted(frames_root.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix.lower() not in IMAGE_EXTENSIONS:
            continue

        lower_parts = [part.lower() for part in path.parts]
        if any(name in lower_parts for name in excluded):
            continue

        yield path


def _compute_frame_metrics(
    frame_rgb: np.ndarray,
    reference_rgb: np.ndarray,
    reference_luma: np.ndarray,
    pixel_delta: float,
) -> Dict[str, float]:
    diff = np.abs(frame_rgb - reference_rgb)
    per_pixel_max = np.max(diff, axis=2)

    frame_luma = (
        (0.2126 * frame_rgb[:, :, 0])
        + (0.7152 * frame_rgb[:, :, 1])
        + (0.0722 * frame_rgb[:, :, 2])
    )
    bright_added = np.clip(frame_luma - reference_luma, 0.0, 1.0)

    return {
        "mean_abs_diff": float(np.mean(diff)),
        "changed_ratio": float(np.mean(per_pixel_max > pixel_delta)),
        "bright_added_ratio": float(np.mean(bright_added > 0.08)),
        "p95_diff": float(np.percentile(per_pixel_max, 95)),
        "p99_diff": float(np.percentile(per_pixel_max, 99)),
    }


def clean_frames(
    frames_root: Path,
    reference_image: Path,
    apply: bool,
    pixel_delta: float,
    min_changed_ratio: float,
    min_bright_ratio: float,
    exclude_dirs: List[str],
    max_files: int,
    trash_dir: Path | None,
    verbose: bool,
) -> Dict[str, object]:
    if not frames_root.exists():
        raise FileNotFoundError(f"Frames root not found: {frames_root}")
    if not reference_image.exists():
        raise FileNotFoundError(f"Reference image not found: {reference_image}")

    reference_rgb = _load_image_rgb(reference_image)
    reference_size = (reference_rgb.shape[1], reference_rgb.shape[0])
    reference_luma = (
        (0.2126 * reference_rgb[:, :, 0])
        + (0.7152 * reference_rgb[:, :, 1])
        + (0.0722 * reference_rgb[:, :, 2])
    )

    checked = 0
    kept = 0
    removed = 0
    removed_samples: List[str] = []
    kept_samples: List[str] = []

    for file_path in _iter_frame_files(frames_root, exclude_dirs):
        if file_path.resolve() == reference_image.resolve():
            continue

        if max_files > 0 and checked >= max_files:
            break
        checked += 1

        frame_rgb = _load_image_rgb(file_path, size=reference_size)
        metrics = _compute_frame_metrics(
            frame_rgb=frame_rgb,
            reference_rgb=reference_rgb,
            reference_luma=reference_luma,
            pixel_delta=pixel_delta,
        )

        has_vfx = (
            metrics["changed_ratio"] >= min_changed_ratio
            or metrics["bright_added_ratio"] >= min_bright_ratio
            or metrics["p99_diff"] >= 0.20
        )

        if has_vfx:
            kept += 1
            if len(kept_samples) < 10:
                kept_samples.append(str(file_path))
            if verbose:
                print(
                    f"KEEP  {file_path} | changed={metrics['changed_ratio']:.4f}, "
                    f"bright={metrics['bright_added_ratio']:.4f}, p99={metrics['p99_diff']:.4f}"
                )
            continue

        removed += 1
        if len(removed_samples) < 20:
            removed_samples.append(str(file_path))

        if apply:
            if trash_dir is not None:
                rel = file_path.relative_to(frames_root)
                dst = trash_dir / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(file_path), str(dst))
            else:
                file_path.unlink(missing_ok=True)

        if verbose:
            action = "REMOVE" if apply else "DRY-RUN REMOVE"
            print(
                f"{action} {file_path} | changed={metrics['changed_ratio']:.4f}, "
                f"bright={metrics['bright_added_ratio']:.4f}, p99={metrics['p99_diff']:.4f}"
            )

    return {
        "frames_root": str(frames_root),
        "reference_image": str(reference_image),
        "checked": checked,
        "kept": kept,
        "removed": removed,
        "apply": apply,
        "trash_dir": str(trash_dir) if trash_dir else "",
        "thresholds": {
            "pixel_delta": pixel_delta,
            "min_changed_ratio": min_changed_ratio,
            "min_bright_ratio": min_bright_ratio,
        },
        "removed_samples": removed_samples,
        "kept_samples": kept_samples,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Remove frames that look like the NO_FX reference image. "
            "By default runs in dry-run mode; use --apply to actually remove/move files."
        )
    )
    parser.add_argument(
        "--frames-root",
        default=str(DEFAULT_FRAMES_ROOT),
        help="Root folder containing captured frame subfolders.",
    )
    parser.add_argument(
        "--reference-image",
        default=str(DEFAULT_REFERENCE_IMAGE),
        help="Path to no-VFX reference image (for example NO_FX_Frame.png).",
    )
    parser.add_argument(
        "--pixel-delta",
        type=float,
        default=0.06,
        help="Per-pixel RGB delta threshold used when counting changed pixels.",
    )
    parser.add_argument(
        "--min-changed-ratio",
        type=float,
        default=0.0025,
        help="Minimum changed-pixel ratio to consider a frame as containing VFX.",
    )
    parser.add_argument(
        "--min-bright-ratio",
        type=float,
        default=0.0008,
        help="Minimum bright-added ratio to consider a frame as containing VFX.",
    )
    parser.add_argument(
        "--exclude-dir",
        action="append",
        default=["Pseudo Frame"],
        help="Directory name to skip. Repeat this option to add more exclusions.",
    )
    parser.add_argument(
        "--max-files",
        type=int,
        default=0,
        help="Optional cap on number of files to scan (0 = all).",
    )
    parser.add_argument(
        "--trash-dir",
        default="",
        help="If set with --apply, move removed files here instead of deleting.",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually remove/move files. Without this flag, only dry-run report is produced.",
    )
    parser.add_argument(
        "--output-json",
        default="",
        help="Optional path to save summary JSON report.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print per-file decision logs.",
    )
    return parser


def run_from_namespace(args: argparse.Namespace) -> Dict[str, object]:
    trash_dir = Path(args.trash_dir).resolve() if args.trash_dir else None
    if trash_dir is not None and args.apply:
        trash_dir.mkdir(parents=True, exist_ok=True)

    summary = clean_frames(
        frames_root=Path(args.frames_root).resolve(),
        reference_image=Path(args.reference_image).resolve(),
        apply=bool(args.apply),
        pixel_delta=float(args.pixel_delta),
        min_changed_ratio=float(args.min_changed_ratio),
        min_bright_ratio=float(args.min_bright_ratio),
        exclude_dirs=list(args.exclude_dir),
        max_files=int(args.max_files),
        trash_dir=trash_dir,
        verbose=bool(args.verbose),
    )

    if args.output_json:
        out_path = Path(args.output_json).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    mode = "APPLY" if args.apply else "DRY-RUN"
    print(f"Frame cleaner mode: {mode}")
    print(f"Checked: {summary['checked']} | Kept: {summary['kept']} | Removed: {summary['removed']}")
    if summary["removed_samples"]:
        print("Sample removed/no-fx frames:")
        for item in summary["removed_samples"][:10]:
            print(f"  - {item}")

    return summary


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    run_from_namespace(args)


if __name__ == "__main__":
    main()
