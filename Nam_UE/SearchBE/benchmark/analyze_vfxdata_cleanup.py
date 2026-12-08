from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


HELPER_MARKERS = (
    "camera",
    "demo",
    "sample",
    "example",
    "scene",
    "controller",
    "manager",
    "empty",
    "canvas",
    "ui",
    "light setup",
    "postprocess",
    "post process",
)

REMOVE_SEVERITIES = {"invalid_json", "empty_components", "missing_frame_folder", "empty_frame_folder"}
REVIEW_SEVERITIES = {
    "missing_prefab_source",
    "component_frame_mismatch",
    "incomplete_frame_images",
    "no_runtime_signal",
    "helper_or_scene_named",
    "duplicate_name",
    "orphan_frame_folder",
    "frame_dir_whitespace_mismatch",
    "duplicate_normalized_name",
    "frame_folder_prefix_collision",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Audit UE5 NiagaraK / legacy MultiK JSON and frame folders before cleaning benchmark data."
    )
    parser.add_argument(
        "--unity-project",
        default="",
        help="Legacy project folder relative to the repo root.",
    )
    parser.add_argument(
        "--vfxdata",
        default=None,
        help="VFXData folder. Defaults to VFXData (or <unity-project>/VFXData).",
    )
    parser.add_argument(
        "--multik-dir",
        default=None,
        help="Optional explicit NiagaraK/MultiK JSON directory.",
    )
    parser.add_argument(
        "--frames-dir",
        default=None,
        help="Optional explicit rendered frames directory.",
    )
    parser.add_argument(
        "--output",
        "--output-dir",
        dest="output",
        default=None,
        help="Audit output folder. Defaults to <vfxdata>/CleanupAudit.",
    )
    parser.add_argument(
        "--expected-views",
        type=int,
        default=8,
        help="Expected rendered views per captured frame.",
    )
    parser.add_argument(
        "--apply-safe-fixes",
        action="store_true",
        help="Normalize trailing-space MultiK names and renderedFrameDir values. Does not delete files or rename source prefabs.",
    )
    return parser.parse_args()


def load_json(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig")), None
    except Exception as exc:  # noqa: BLE001 - report exact broken file.
        return None, f"{type(exc).__name__}: {exc}"


def has_runtime_signal(component: dict[str, Any]) -> bool:
    for frame in component.get("frames") or []:
        if not isinstance(frame, dict):
            continue
        if frame.get("aabb") is not None:
            return True
        if number(frame.get("alpha")) > 0.01:
            return True
        if number(frame.get("count")) > 0:
            return True
        if number(frame.get("intensity")) > 0.01:
            return True
        if number(frame.get("meanSpeed")) > 0.01:
            return True
        emissive = frame.get("emissive")
        if isinstance(emissive, dict):
            if max(number(emissive.get("r")), number(emissive.get("g")), number(emissive.get("b"))) > 0.01:
                return True
    return False


def number(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def normalize_frame_dir(value: str | None, fallback_name: str) -> Path:
    if value:
        value = value.replace("\\", "/")
        if value.startswith("Frames/"):
            return Path(value[len("Frames/") :])
        return Path(value)
    return Path(fallback_name)


def looks_like_helper(path: str, name: str) -> bool:
    if path.startswith("/"):
        # For Unreal package paths like /Game/NiagaraExamples/FX_Explosions/NS_Explosion.NS_Explosion,
        # avoid matching the pack root folder name ("NiagaraExamples" -> "example").
        text = name.lower()
    else:
        text = f"{path}/{name}".lower()
    return any(marker in text for marker in HELPER_MARKERS)


IMAGE_EXTS = {".png", ".jpg", ".jpeg"}


def count_frame_images(folder: Path) -> int:
    if not folder.exists() or not folder.is_dir():
        return 0
    try:
        return sum(1 for child in folder.iterdir() if child.is_file() and child.suffix.lower() in IMAGE_EXTS)
    except OSError:
        return 0


def frame_prefixes(folder: Path) -> set[str]:
    if not folder.exists() or not folder.is_dir():
        return set()
    prefixes: set[str] = set()
    pattern = re.compile(r"^(?P<prefix>.+)_\d+_\d+\.(?:png|jpe?g)$", re.IGNORECASE)
    try:
        for child in folder.iterdir():
            if not child.is_file() or child.suffix.lower() not in IMAGE_EXTS:
                continue
            match = pattern.match(child.name)
            if match:
                prefixes.add(match.group("prefix"))
    except OSError:
        return prefixes
    return prefixes


def resolve_ue_asset_exists(repo_root: Path, asset_path: str) -> bool:
    if not asset_path:
        return False
    clean = asset_path.split(".", 1)[0]
    if clean.startswith("/Game/"):
        rel = clean[len("/Game/") :]
        return (repo_root / "VFXSearchHost" / "Content" / f"{rel}.uasset").exists()
    # Engine/plugin built-in package paths (e.g. /Niagara/...) are valid without a Content/ file.
    if clean.startswith("/"):
        return True
    return False


def resolve_frame_folder(frames_root: Path, frame_rel: Path) -> tuple[Path, list[str]]:
    reasons: list[str] = []
    frame_folder = frames_root / frame_rel
    stripped_parts = [part.strip() for part in frame_rel.parts]
    if stripped_parts != list(frame_rel.parts):
        stripped_folder = frames_root / Path(*stripped_parts)
        if stripped_folder.exists():
            reasons.append("frame_dir_whitespace_mismatch")
            return stripped_folder, reasons

    if frame_folder.exists():
        return frame_folder, reasons

    return frame_folder, reasons


def component_type_counts(components: list[dict[str, Any]]) -> Counter[str]:
    return Counter(str(component.get("type") or "unknown") for component in components)


def audit_one(
    json_path: Path,
    frames_root: Path,
    unity_project: Path,
    expected_views: int,
    duplicate_names: set[str],
    duplicate_normalized_names: set[str],
) -> dict[str, Any]:
    data, error = load_json(json_path)
    stem = json_path.stem
    row: dict[str, Any] = {
        "name": stem,
        "jsonPath": str(json_path),
        "status": "keep",
        "reasons": [],
        "errors": [],
        "prefabName": "",
        "prefabPath": "",
        "prefabSourceExists": False,
        "frameFolder": "",
        "framePngCount": 0,
        "expectedFrameCount": 0,
        "expectedImageCount": 0,
        "componentCount": 0,
        "componentTypes": {},
        "componentsWithFrames": 0,
        "componentsWithRuntimeSignal": 0,
        "framePrefixes": [],
    }

    if data is None:
        row["status"] = "remove_candidate"
        row["reasons"].append("invalid_json")
        row["errors"].append(error)
        return row

    prefab_name = str(data.get("assetName") or data.get("prefabName") or stem)
    prefab_path = str(data.get("assetPath") or data.get("prefabPath") or "")
    capture_frame_count = int(number(data.get("captureFrameCount")))
    expected_image_count = capture_frame_count * max(expected_views, 1)
    frame_rel = normalize_frame_dir(data.get("renderedFrameDir"), prefab_name)
    frame_folder, frame_reasons = resolve_frame_folder(frames_root, frame_rel)
    png_count = count_frame_images(frame_folder)
    prefixes = sorted(frame_prefixes(frame_folder))
    components = data.get("components") if isinstance(data.get("components"), list) else []
    type_counts = component_type_counts(components)
    if prefab_path.startswith("/"):
        source_exists = resolve_ue_asset_exists(unity_project, prefab_path)
    else:
        source_exists = bool(prefab_path) and (unity_project / prefab_path).exists()

    row.update(
        {
            "prefabName": prefab_name,
            "prefabPath": prefab_path,
            "prefabSourceExists": source_exists,
            "frameFolder": str(frame_folder),
            "framePngCount": png_count,
            "expectedFrameCount": capture_frame_count,
            "expectedImageCount": expected_image_count,
            "componentCount": len(components),
            "componentTypes": dict(type_counts),
            "framePrefixes": prefixes,
        }
    )

    if stem in duplicate_names:
        row["reasons"].append("duplicate_name")
    if stem.strip().casefold() in duplicate_normalized_names:
        row["reasons"].append("duplicate_normalized_name")
    row["reasons"].extend(frame_reasons)
    if prefab_path and not source_exists:
        row["reasons"].append("missing_prefab_source")
    if looks_like_helper(prefab_path, prefab_name):
        row["reasons"].append("helper_or_scene_named")
    if not components:
        row["reasons"].append("empty_components")

    is_niagara = str(data.get("schemaVersion") or "").startswith("2.0-niagara")
    components_with_frames = 0
    components_with_runtime_signal = 0
    frame_mismatches = 0
    all_stateless = bool(components) and all(
        isinstance(c, dict) and str(c.get("simTarget") or "") == "Stateless"
        for c in components
    )
    for component in components:
        frames = component.get("frames") if isinstance(component.get("frames"), list) else []
        if frames:
            components_with_frames += 1
        if capture_frame_count > 0:
            if is_niagara:
                # Short one-shot Niagara bursts terminate early once all particles die.
                if len(frames) == 0 or len(frames) > capture_frame_count:
                    frame_mismatches += 1
            elif len(frames) != capture_frame_count:
                frame_mismatches += 1
        if has_runtime_signal(component):
            components_with_runtime_signal += 1

    row["componentsWithFrames"] = components_with_frames
    row["componentsWithRuntimeSignal"] = components_with_runtime_signal

    if frame_mismatches:
        row["reasons"].append("component_frame_mismatch")
        row["errors"].append(f"{frame_mismatches} components do not match captureFrameCount")
    if components and components_with_runtime_signal == 0 and not (is_niagara and all_stateless and png_count > 0):
        row["reasons"].append("no_runtime_signal")
    if not frame_folder.exists():
        row["reasons"].append("missing_frame_folder")
    elif png_count == 0:
        row["reasons"].append("empty_frame_folder")
    elif expected_image_count > 0 and png_count < expected_image_count:
        row["reasons"].append("incomplete_frame_images")
    if len(prefixes) > 1:
        row["reasons"].append("frame_folder_prefix_collision")

    reason_set = set(row["reasons"])
    if reason_set & REMOVE_SEVERITIES:
        row["status"] = "remove_candidate"
    elif reason_set & REVIEW_SEVERITIES:
        row["status"] = "review_candidate"
    else:
        row["status"] = "keep"

    return row


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    fields = [
        "status",
        "reasons",
        "prefabName",
        "prefabPath",
        "prefabSourceExists",
        "framePngCount",
        "expectedImageCount",
        "componentCount",
        "componentTypes",
        "framePrefixes",
        "componentsWithFrames",
        "componentsWithRuntimeSignal",
        "jsonPath",
        "frameFolder",
        "errors",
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


def write_remove_manifest(path: Path, rows: list[dict[str, Any]], orphan_frame_folders: list[Path]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        handle.write("# Non-destructive cleanup candidates. Review before deleting.\n")
        handle.write("# MultiK/frame pairs marked remove_candidate:\n")
        for row in rows:
            if row["status"] != "remove_candidate":
                continue
            handle.write(f"MULTIK\t{row['jsonPath']}\t{','.join(row['reasons'])}\n")
            handle.write(f"FRAMES\t{row['frameFolder']}\t{','.join(row['reasons'])}\n")
        handle.write("# Orphan frame folders without matching MultiK JSON:\n")
        for folder in orphan_frame_folders:
            handle.write(f"ORPHAN_FRAMES\t{folder}\torphan_frame_folder\n")


def write_markdown(
    path: Path,
    summary: dict[str, Any],
    rows: list[dict[str, Any]],
    orphan_frame_folders: list[Path],
) -> None:
    reason_counts = Counter(reason for row in rows for reason in row["reasons"])
    with path.open("w", encoding="utf-8") as handle:
        handle.write("# VFXData Cleanup Audit\n\n")
        handle.write(f"- Generated UTC: `{summary['generatedAt']}`\n")
        handle.write(f"- VFXData root: `{summary['vfxdataRoot']}`\n")
        handle.write(f"- MultiK files: `{summary['multiKFileCount']}`\n")
        handle.write(f"- Frame folders: `{summary['frameFolderCount']}`\n")
        handle.write(f"- Orphan frame folders: `{summary['orphanFrameFolderCount']}`\n\n")
        handle.write("## Status Counts\n\n")
        for status, count in summary["statusCounts"].items():
            handle.write(f"- `{status}`: {count}\n")
        handle.write("\n## Reason Counts\n\n")
        for reason, count in sorted(reason_counts.items(), key=lambda item: (-item[1], item[0])):
            handle.write(f"- `{reason}`: {count}\n")
        handle.write("\n## Highest Priority Cleanup Candidates\n\n")
        handle.write("| Status | Reasons | Prefab | Components | Images | Source exists | JSON |\n")
        handle.write("| --- | --- | --- | ---: | ---: | --- | --- |\n")
        for row in rows:
            if row["status"] == "keep":
                continue
            handle.write(
                "| {status} | {reasons} | {prefab} | {components} | {images}/{expected} | {source} | `{json_path}` |\n".format(
                    status=row["status"],
                    reasons=", ".join(row["reasons"]),
                    prefab=md(row["prefabName"]),
                    components=row["componentCount"],
                    images=row["framePngCount"],
                    expected=row["expectedImageCount"],
                    source=row["prefabSourceExists"],
                    json_path=row["jsonPath"],
                )
            )
        if orphan_frame_folders:
            handle.write("\n## Orphan Frame Folders\n\n")
            for folder in orphan_frame_folders[:200]:
                handle.write(f"- `{folder}`\n")
            if len(orphan_frame_folders) > 200:
                handle.write(f"- ... {len(orphan_frame_folders) - 200} more\n")


def apply_safe_fixes(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    fixes: list[dict[str, Any]] = []
    for row in rows:
        if "frame_dir_whitespace_mismatch" not in row["reasons"]:
            continue

        json_path = Path(row["jsonPath"])
        data, error = load_json(json_path)
        if data is None:
            fixes.append({"jsonPath": str(json_path), "status": "skipped", "reason": error})
            continue

        original_prefab_name = str(data.get("prefabName") or json_path.stem)
        trimmed_prefab_name = original_prefab_name.strip()
        original_frame_dir = str(data.get("renderedFrameDir") or "")
        trimmed_frame_dir = original_frame_dir.replace("\\", "/").strip()
        if trimmed_frame_dir.startswith("Frames/"):
            trimmed_frame_dir = "Frames/" + trimmed_frame_dir[len("Frames/") :].strip()
        elif trimmed_frame_dir:
            trimmed_frame_dir = "Frames/" + Path(trimmed_frame_dir).name.strip()
        else:
            trimmed_frame_dir = "Frames/" + trimmed_prefab_name

        target_json_path = json_path.with_name(json_path.stem.strip() + json_path.suffix)
        if not trimmed_prefab_name:
            fixes.append({"jsonPath": str(json_path), "status": "skipped", "reason": "trimmed name is empty"})
            continue
        if target_json_path != json_path and target_json_path.exists():
            fixes.append(
                {
                    "jsonPath": str(json_path),
                    "targetJsonPath": str(target_json_path),
                    "status": "skipped",
                    "reason": "target JSON already exists",
                }
            )
            continue

        data["prefabName"] = trimmed_prefab_name
        data["renderedFrameDir"] = trimmed_frame_dir.replace("/", "\\")
        json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        if target_json_path != json_path:
            json_path.rename(target_json_path)

        fixes.append(
            {
                "jsonPath": str(json_path),
                "targetJsonPath": str(target_json_path),
                "status": "applied",
                "prefabName": [original_prefab_name, trimmed_prefab_name],
                "renderedFrameDir": [original_frame_dir, data["renderedFrameDir"]],
            }
        )

    return fixes


def md(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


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

    if args.multik_dir:
        multik_root = (Path(args.multik_dir) if Path(args.multik_dir).is_absolute() else repo_root / args.multik_dir).resolve()
    elif (vfxdata / "NiagaraK").exists():
        multik_root = vfxdata / "NiagaraK"
    else:
        multik_root = vfxdata / "MultiK"

    if args.frames_dir:
        frames_root = (Path(args.frames_dir) if Path(args.frames_dir).is_absolute() else repo_root / args.frames_dir).resolve()
    else:
        frames_root = vfxdata / "Frames"

    if args.output:
        output = (Path(args.output) if Path(args.output).is_absolute() else repo_root / args.output).resolve()
    else:
        output = (vfxdata / "CleanupAudit").resolve()
    output.mkdir(parents=True, exist_ok=True)

    json_paths = sorted(multik_root.glob("*.json"))
    frame_folders = sorted(path for path in frames_root.iterdir() if path.is_dir()) if frames_root.exists() else []

    stem_counts = Counter(path.stem for path in json_paths)
    duplicate_names = {name for name, count in stem_counts.items() if count > 1}
    normalized_stem_counts = Counter(path.stem.strip().casefold() for path in json_paths)
    duplicate_normalized_names = {
        name for name, count in normalized_stem_counts.items()
        if count > 1
    }

    rows = [
        audit_one(path, frames_root, unity_project, args.expected_views, duplicate_names, duplicate_normalized_names)
        for path in json_paths
    ]

    json_stems = {path.stem for path in json_paths}
    json_stems_stripped = {path.stem.strip().casefold() for path in json_paths}
    orphan_frame_folders = [
        folder for folder in frame_folders
        if folder.name not in json_stems and folder.name.strip().casefold() not in json_stems_stripped
    ]

    status_counts = Counter(row["status"] for row in rows)
    summary = {
        "schemaVersion": "1.0-vfxdata-cleanup-audit",
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "unityProject": str(unity_project),
        "vfxdataRoot": str(vfxdata),
        "multiKFileCount": len(json_paths),
        "frameFolderCount": len(frame_folders),
        "orphanFrameFolderCount": len(orphan_frame_folders),
        "statusCounts": dict(status_counts),
        "expectedViews": args.expected_views,
    }

    safe_fixes: list[dict[str, Any]] = []
    if args.apply_safe_fixes:
        safe_fixes = apply_safe_fixes(rows)
        json_paths = sorted(multik_root.glob("*.json"))
        stem_counts = Counter(path.stem for path in json_paths)
        duplicate_names = {name for name, count in stem_counts.items() if count > 1}
        normalized_stem_counts = Counter(path.stem.strip().casefold() for path in json_paths)
        duplicate_normalized_names = {
            name for name, count in normalized_stem_counts.items()
            if count > 1
        }
        rows = [
            audit_one(path, frames_root, unity_project, args.expected_views, duplicate_names, duplicate_normalized_names)
            for path in json_paths
        ]
        status_counts = Counter(row["status"] for row in rows)
        summary["multiKFileCount"] = len(json_paths)
        summary["statusCounts"] = dict(status_counts)
        json_stems = {path.stem for path in json_paths}
        json_stems_stripped = {path.stem.strip().casefold() for path in json_paths}
        orphan_frame_folders = [
            folder for folder in frame_folders
            if folder.name not in json_stems and folder.name.strip().casefold() not in json_stems_stripped
        ]
        summary["orphanFrameFolderCount"] = len(orphan_frame_folders)

    report = {
        **summary,
        "safeFixes": safe_fixes,
        "orphanFrameFolders": [str(folder) for folder in orphan_frame_folders],
        "results": rows,
    }

    (output / "vfxdata_cleanup_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    write_csv(output / "vfxdata_cleanup_candidates.csv", rows)
    write_remove_manifest(output / "remove_candidates_manifest.txt", rows, orphan_frame_folders)
    write_markdown(output / "vfxdata_cleanup_report.md", summary, rows, orphan_frame_folders)

    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
