from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path
from typing import Any


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build a temporary clean MultiK JSON folder from audit reports.")
    parser.add_argument("--multik", default="Unity CLI/VFXData/MultiK")
    parser.add_argument("--data-audit", default="Unity CLI/VFXData/CleanupAudit/vfxdata_cleanup_report.json")
    parser.add_argument("--image-audit", default="Unity CLI/VFXData/CleanupAudit/vfx_image_audit_report.json")
    parser.add_argument("--output", default="Search BE/benchmark_artifacts/temp_multik_clean")
    parser.add_argument("--manifest", default="Search BE/benchmark_artifacts/temp_multik_clean_manifest.json")
    return parser


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def norm(value: str) -> str:
    return str(value or "").strip().casefold()


def main() -> None:
    args = build_parser().parse_args()
    multik = Path(args.multik)
    output = Path(args.output)
    manifest_path = Path(args.manifest)

    data_audit = load_json(Path(args.data_audit))
    image_audit = load_json(Path(args.image_audit))

    excluded: dict[str, list[str]] = {}

    for row in data_audit.get("results", []):
        if not isinstance(row, dict) or row.get("status") == "keep":
            continue
        name = norm(row.get("prefabName") or Path(str(row.get("jsonPath", ""))).stem)
        excluded.setdefault(name, []).extend(f"data:{reason}" for reason in row.get("reasons", []))

    for row in image_audit.get("results", []):
        if not isinstance(row, dict) or row.get("status") == "keep":
            continue
        name = norm(row.get("folderName", ""))
        excluded.setdefault(name, []).extend(f"image:{reason}" for reason in row.get("reasons", []))

    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True, exist_ok=True)

    kept: list[str] = []
    removed: list[dict[str, Any]] = []
    for src in sorted(multik.glob("*.json")):
        key = norm(src.stem)
        if key in excluded:
            removed.append({"path": str(src), "name": src.stem, "reasons": sorted(set(excluded[key]))})
            continue
        dst = output / src.name
        shutil.copy2(src, dst)
        kept.append(str(dst))

    manifest = {
        "source": str(multik),
        "output": str(output),
        "kept_count": len(kept),
        "removed_count": len(removed),
        "kept": kept,
        "removed": removed,
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=True, indent=2), encoding="utf-8")
    print(json.dumps({k: manifest[k] for k in ("source", "output", "kept_count", "removed_count")}, indent=2))


if __name__ == "__main__":
    main()
