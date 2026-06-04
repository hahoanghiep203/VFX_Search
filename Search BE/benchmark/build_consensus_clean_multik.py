from __future__ import annotations

import argparse
import csv
import json
import shutil
from collections import Counter
from pathlib import Path
from typing import Any


STATUS_POINTS = {
    "keep": 20.0,
    "review_candidate": -12.0,
    "remove_candidate": -80.0,
}

REASON_PENALTIES = {
    "invalid_json": 1000.0,
    "missing_frame_folder": 450.0,
    "empty_frame_folder": 450.0,
    "empty_components": 300.0,
    "no_runtime_signal": 140.0,
    "incomplete_frame_images": 90.0,
    "missing_prefab_source": 45.0,
    "helper_or_scene_named": 45.0,
    "component_frame_mismatch": 30.0,
    "duplicate_name": 25.0,
    "duplicate_normalized_name": 25.0,
    "frame_folder_prefix_collision": 25.0,
    "frame_dir_whitespace_mismatch": 15.0,
    "orphan_frame_folder": 15.0,
    "vlm_blank_or_invisible": 180.0,
    "vlm_not_vfx": 180.0,
    "vlm_helper_or_scene": 160.0,
    "vlm_broken_capture": 150.0,
    "vlm_missing_images": 140.0,
    "vlm_metadata_visual_mismatch": 80.0,
    "vlm_review_failed": 20.0,
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Merge repeated cleanup audits and build a stable clean MultiK folder by consensus ranking. "
            "Use this after running cleanup/image audit multiple times per model."
        )
    )
    parser.add_argument("--multik", default="Unity CLI/VFXData/MultiK", help="Source MultiK JSON folder.")
    parser.add_argument(
        "--audit-dir",
        action="append",
        default=[],
        help=(
            "Audit folder containing vfxdata_cleanup_report.json and optionally vfx_image_audit_report.json/vfx_vlm_quality_audit_report.json. "
            "Pass this flag multiple times for repeated/model-specific cleanup runs."
        ),
    )
    parser.add_argument(
        "--audit-glob",
        default="",
        help="Optional glob for audit folders, e.g. 'Unity CLI/VFXData/CleanupAudit_*'.",
    )
    parser.add_argument("--target-count", type=int, default=967, help="Number of best-ranked VFX JSON files to copy.")
    parser.add_argument("--output", default="Search BE/benchmark_artifacts/temp_multik_consensus967")
    parser.add_argument("--manifest", default="Search BE/benchmark_artifacts/temp_multik_consensus967_manifest.json")
    parser.add_argument("--csv", default="Search BE/benchmark_artifacts/temp_multik_consensus967_ranking.csv")
    parser.add_argument("--report", default="Search BE/benchmark_artifacts/temp_multik_consensus967_report.md")
    return parser


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def norm(value: Any) -> str:
    return str(value or "").strip().casefold()


def row_name(row: dict[str, Any], fallback_key: str) -> str:
    for key in ("prefabName", "folderName", "name"):
        value = row.get(key)
        if value:
            return norm(value)
    json_path = str(row.get("jsonPath") or "")
    if json_path:
        return norm(Path(json_path).stem)
    return fallback_key


def audit_dirs_from_args(args: argparse.Namespace) -> list[Path]:
    dirs = [Path(value) for value in args.audit_dir]
    if args.audit_glob.strip():
        dirs.extend(sorted(Path().glob(args.audit_glob)))
    unique: dict[str, Path] = {}
    for path in dirs:
        resolved = path.resolve()
        unique[str(resolved)] = resolved
    return sorted(unique.values(), key=lambda item: str(item).casefold())


def add_audit_rows(
    *,
    source_label: str,
    report_path: Path,
    per_effect: dict[str, dict[str, Any]],
) -> None:
    if not report_path.exists():
        return
    report = load_json(report_path)
    for row in report.get("results", []):
        if not isinstance(row, dict):
            continue
        name = row_name(row, "")
        if not name:
            continue
        entry = per_effect.setdefault(
            name,
            {
                "name": name,
                "score": 100.0,
                "audit_count": 0,
                "status_counts": Counter(),
                "reason_counts": Counter(),
                "quality_scores": [],
                "sources": [],
            },
        )
        status = str(row.get("status") or "unknown")
        reasons = [str(reason) for reason in row.get("reasons", []) if str(reason)]
        entry["audit_count"] += 1
        entry["status_counts"][status] += 1
        entry["sources"].append(source_label)
        entry["score"] += STATUS_POINTS.get(status, -8.0)
        quality_score = row.get("qualityScore")
        if isinstance(quality_score, (int, float)):
            entry["quality_scores"].append(float(quality_score))
            entry["score"] += (float(quality_score) - 3.0) * 18.0
        for reason in reasons:
            entry["reason_counts"][reason] += 1
            entry["score"] -= REASON_PENALTIES.get(reason, 20.0)


def build_rankings(multik: Path, audit_dirs: list[Path]) -> list[dict[str, Any]]:
    source_files = {norm(path.stem): path for path in sorted(multik.glob("*.json"))}
    per_effect: dict[str, dict[str, Any]] = {}

    for name, path in source_files.items():
        per_effect[name] = {
            "name": name,
            "source_path": str(path),
            "score": 100.0,
            "audit_count": 0,
            "status_counts": Counter(),
            "reason_counts": Counter(),
            "quality_scores": [],
            "sources": [],
        }

    for audit_dir in audit_dirs:
        add_audit_rows(
            source_label=f"{audit_dir.name}:data",
            report_path=audit_dir / "vfxdata_cleanup_report.json",
            per_effect=per_effect,
        )
        add_audit_rows(
            source_label=f"{audit_dir.name}:image",
            report_path=audit_dir / "vfx_image_audit_report.json",
            per_effect=per_effect,
        )
        add_audit_rows(
            source_label=f"{audit_dir.name}:vlm",
            report_path=audit_dir / "vfx_vlm_quality_audit_report.json",
            per_effect=per_effect,
        )

    rankings: list[dict[str, Any]] = []
    for name, entry in per_effect.items():
        if name not in source_files:
            continue
        status_counts: Counter[str] = entry["status_counts"]
        reason_counts: Counter[str] = entry["reason_counts"]
        quality_scores = entry["quality_scores"]
        rankings.append(
            {
                "name": name,
                "source_path": str(source_files[name]),
                "score": round(float(entry["score"]), 4),
                "audit_count": int(entry["audit_count"]),
                "keep_votes": int(status_counts.get("keep", 0)),
                "review_votes": int(status_counts.get("review_candidate", 0)),
                "remove_votes": int(status_counts.get("remove_candidate", 0)),
                "avg_quality_score": round(sum(quality_scores) / len(quality_scores), 4) if quality_scores else 0.0,
                "quality_vote_count": len(quality_scores),
                "reasons": dict(sorted(reason_counts.items())),
                "sources": sorted(set(entry["sources"])),
            }
        )

    return sorted(
        rankings,
        key=lambda row: (
            -float(row["score"]),
            -int(row["keep_votes"]),
            -float(row["avg_quality_score"]),
            int(row["remove_votes"]),
            str(row["name"]),
        ),
    )


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "rank",
        "selected",
        "name",
        "score",
        "audit_count",
        "keep_votes",
        "review_votes",
        "remove_votes",
        "avg_quality_score",
        "quality_vote_count",
        "reasons",
        "source_path",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for index, row in enumerate(rows, start=1):
            writer.writerow(
                {
                    "rank": index,
                    "selected": row.get("selected", False),
                    "name": row["name"],
                    "score": row["score"],
                    "audit_count": row["audit_count"],
                    "keep_votes": row["keep_votes"],
                    "review_votes": row["review_votes"],
                    "remove_votes": row["remove_votes"],
                    "avg_quality_score": row["avg_quality_score"],
                    "quality_vote_count": row["quality_vote_count"],
                    "reasons": json.dumps(row["reasons"], ensure_ascii=True, sort_keys=True),
                    "source_path": row["source_path"],
                }
            )


def write_report(path: Path, manifest: dict[str, Any]) -> None:
    selected = manifest["selected"]
    rejected = manifest["rejected"]
    reason_counts = Counter(reason for row in rejected for reason in row["reasons"])
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Consensus Clean MultiK Report",
        "",
        f"- Source MultiK: `{manifest['source']}`",
        f"- Output: `{manifest['output']}`",
        f"- Audit folders: `{len(manifest['audit_dirs'])}`",
        f"- Source count: `{manifest['source_count']}`",
        f"- Selected count: `{len(selected)}`",
        f"- Rejected count: `{len(rejected)}`",
        f"- Target count: `{manifest['target_count']}`",
        "",
        "## Rejected Reason Counts",
        "",
    ]
    if reason_counts:
        for reason, count in sorted(reason_counts.items(), key=lambda item: (-item[1], item[0])):
            lines.append(f"- `{reason}`: {count}")
    else:
        lines.append("- None")
    lines.extend(["", "## Lowest Selected Scores", ""])
    lines.append("| Rank | Name | Score | VLM quality | Keep | Review | Remove | Reasons |")
    lines.append("| ---: | --- | ---: | ---: | ---: | ---: | ---: | --- |")
    selected_by_score = sorted(selected, key=lambda row: (float(row["score"]), str(row["name"])))[:25]
    for row in selected_by_score:
        lines.append(
            "| {rank} | `{name}` | {score:.2f} | {quality:.2f} | {keep} | {review} | {remove} | `{reasons}` |".format(
                rank=row["rank"],
                name=row["name"],
                score=float(row["score"]),
                quality=float(row.get("avg_quality_score", 0.0)),
                keep=row["keep_votes"],
                review=row["review_votes"],
                remove=row["remove_votes"],
                reasons=", ".join(row["reasons"].keys()),
            )
        )
    lines.extend(["", "## Highest Rejected Scores", ""])
    lines.append("| Rank | Name | Score | VLM quality | Keep | Review | Remove | Reasons |")
    lines.append("| ---: | --- | ---: | ---: | ---: | ---: | ---: | --- |")
    for row in rejected[:25]:
        lines.append(
            "| {rank} | `{name}` | {score:.2f} | {quality:.2f} | {keep} | {review} | {remove} | `{reasons}` |".format(
                rank=row["rank"],
                name=row["name"],
                score=float(row["score"]),
                quality=float(row.get("avg_quality_score", 0.0)),
                keep=row["keep_votes"],
                review=row["review_votes"],
                remove=row["remove_votes"],
                reasons=", ".join(row["reasons"].keys()),
            )
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    args = build_parser().parse_args()
    multik = Path(args.multik)
    output = Path(args.output)
    manifest_path = Path(args.manifest)
    audit_dirs = audit_dirs_from_args(args)

    if not multik.exists():
        raise FileNotFoundError(f"MultiK folder not found: {multik}")
    if not audit_dirs:
        raise ValueError("Provide at least one --audit-dir or --audit-glob.")

    rankings = build_rankings(multik, audit_dirs)
    if args.target_count <= 0:
        raise ValueError("--target-count must be positive")
    if len(rankings) < args.target_count:
        raise ValueError(f"Only {len(rankings)} source JSON files found; cannot select {args.target_count}.")

    selected = []
    rejected = []
    output.mkdir(parents=True, exist_ok=True)
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True, exist_ok=True)

    for index, row in enumerate(rankings, start=1):
        out_row = {**row, "rank": index, "selected": index <= args.target_count}
        if index <= args.target_count:
            src = Path(row["source_path"])
            shutil.copy2(src, output / src.name)
            selected.append(out_row)
        else:
            rejected.append(out_row)

    manifest = {
        "schemaVersion": "1.0-consensus-clean-multik",
        "source": str(multik),
        "output": str(output),
        "audit_dirs": [str(path) for path in audit_dirs],
        "target_count": args.target_count,
        "source_count": len(rankings),
        "selected_count": len(selected),
        "rejected_count": len(rejected),
        "selected": selected,
        "rejected": rejected,
    }

    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=True, indent=2), encoding="utf-8")
    write_csv(Path(args.csv), selected + rejected)
    write_report(Path(args.report), manifest)
    print(json.dumps({key: manifest[key] for key in ("source", "output", "source_count", "selected_count", "rejected_count")}, indent=2))


if __name__ == "__main__":
    main()
