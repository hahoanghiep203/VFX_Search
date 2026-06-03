from __future__ import annotations

import argparse
import collections
import json
import statistics
import sys
from pathlib import Path
from typing import Any


SEARCH_BE_DIR = Path(__file__).resolve().parents[1]
if str(SEARCH_BE_DIR) not in sys.path:
    sys.path.insert(0, str(SEARCH_BE_DIR))

from engine import VFXSearchEngine


TAG_CATEGORIES = ["type", "element", "motion", "shape", "color", "speed"]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Audit which K-only menu options are supported by raw MultiK data.")
    parser.add_argument("--multik", default="Unity CLI/VFXData/MultiK")
    parser.add_argument("--output", default="Unity CLI/VFXData/CleanupAudit/multik_k_option_coverage.md")
    parser.add_argument("--raw-output", default="Unity CLI/VFXData/CleanupAudit/multik_k_option_coverage.json")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    engine = VFXSearchEngine(args.multik)

    tag_counts = {category: collections.Counter() for category in TAG_CATEGORIES}
    roles: collections.Counter[str] = collections.Counter()
    shapes: collections.Counter[str] = collections.Counter()
    component_counts: collections.Counter[int] = collections.Counter()
    durations: list[float] = []
    component_total = 0
    components_with_trail = 0
    components_with_color = 0
    components_with_curve = 0

    for effect in engine.database:
        k = effect.get("K", {}) if isinstance(effect, dict) else {}
        durations.append(float(k.get("duration", 0.0) or 0.0))
        components = k.get("components", []) if isinstance(k.get("components"), list) else []
        component_counts[len(components)] += 1
        for category, values in (k.get("tags", {}) or {}).items():
            if category in tag_counts and isinstance(values, list):
                tag_counts[category].update(str(v) for v in values)
        for component in components:
            if not isinstance(component, dict):
                continue
            component_total += 1
            roles[str(component.get("role", ""))] += 1
            shapes[str(component.get("shape", ""))] += 1
            if component.get("trail"):
                components_with_trail += 1
            if component.get("colorTrail"):
                components_with_color += 1
            if component.get("countCurve"):
                components_with_curve += 1

    summary: dict[str, Any] = {
        "effect_count": len(engine.database),
        "component_total": component_total,
        "duration": {
            "min": min(durations) if durations else 0,
            "max": max(durations) if durations else 0,
            "mean": statistics.mean(durations) if durations else 0,
        },
        "tag_counts": {category: dict(counter.most_common()) for category, counter in tag_counts.items()},
        "roles": dict(roles.most_common()),
        "shapes": dict(shapes.most_common()),
        "component_counts": dict(component_counts.most_common()),
        "components_with_trail": components_with_trail,
        "components_with_colorTrail": components_with_color,
        "components_with_countCurve": components_with_curve,
    }

    raw_path = Path(args.raw_output)
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    raw_path.write_text(json.dumps(summary, ensure_ascii=True, indent=2), encoding="utf-8")

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_markdown(summary), encoding="utf-8")
    print(f"[audit] Report: {out}")
    print(f"[audit] Raw: {raw_path}")


def render_markdown(summary: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# MultiK K-Only Option Coverage")
    lines.append("")
    lines.append(f"- Effects loaded: `{summary['effect_count']}`")
    lines.append(f"- Components loaded: `{summary['component_total']}`")
    duration = summary["duration"]
    lines.append(
        f"- Duration min/mean/max: `{duration['min']:.2f}` / `{duration['mean']:.2f}` / `{duration['max']:.2f}` seconds"
    )
    lines.append("")
    lines.append("## Existing Tag Options")
    lines.append("")
    for category, counts in summary["tag_counts"].items():
        values = ", ".join(f"`{name}` ({count})" for name, count in list(counts.items())[:25])
        lines.append(f"- `{category}`: {values or 'none'}")
    lines.append("")
    lines.append("## Component Metrics")
    lines.append("")
    lines.append(f"- Roles: {format_counts(summary['roles'])}")
    lines.append(f"- Shapes: {format_counts(summary['shapes'])}")
    lines.append(f"- Component counts per effect: {format_counts(summary['component_counts'])}")
    total = max(1, int(summary["component_total"]))
    lines.append(f"- Components with trail vectors: `{summary['components_with_trail']}` / `{total}`")
    lines.append(f"- Components with color trails: `{summary['components_with_colorTrail']}` / `{total}`")
    lines.append(f"- Components with count curves: `{summary['components_with_countCurve']}` / `{total}`")
    lines.append("")
    lines.append("## K-Only Menu Coverage")
    lines.append("")
    lines.append("| Recommended option | MultiK support | Notes |")
    lines.append("| --- | --- | --- |")
    rows = [
        ("Effect type", "Partial/inferred", "Available as inferred `K.tags.type`, not directly recorded in raw MultiK."),
        ("Element/theme", "Partial/inferred", "Available as inferred `K.tags.element`; raw MultiK mainly records color/material and names."),
        ("Main shape", "Yes", "Recorded as component shape and inferred `K.tags.shape`. Raw particle shape also exists in static blocks."),
        ("Motion style", "Yes/inferred", "Derived from component `trail`, count curve, and frame motion into `K.tags.motion`."),
        ("Speed", "Yes/inferred", "Derived from trail magnitude and duration into `K.tags.speed`."),
        ("Duration", "Yes", "Raw `simulationDuration`, `captureFrameCount`, and `captureFrameRate` are recorded."),
        ("Color", "Yes/inferred", "Recorded as `colorTrail`; converted to color tags."),
        ("Intensity", "Partial", "Raw frames include alpha/emissive/light intensity, but no normalized menu bucket yet."),
        ("Timing curve", "Yes", "Recorded/normalized as `countCurve`; can map to instant/burst/sustain/fade/pulse."),
        ("Direction", "Yes", "Component `trail` vectors support upward/forward/outward/inward style buckets."),
        ("Component count", "Yes", "Raw `components` array gives single/few/many."),
        ("Visual role", "Yes/inferred", "Component `role` exists: core/flash/trail/aura/etc."),
        ("Gameplay use", "No/semantic only", "Attack/buff/environment/loot is not a raw K metric; infer from name/S text if needed."),
    ]
    for option, support, notes in rows:
        lines.append(f"| {option} | {support} | {notes} |")
    return "\n".join(lines) + "\n"


def format_counts(values: dict[str, Any]) -> str:
    if not values:
        return "none"
    return ", ".join(f"`{key}` ({value})" for key, value in list(values.items())[:20])


if __name__ == "__main__":
    main()
