from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path
from typing import Any, Dict, List, Tuple

try:
    from .benchmark_common import ensure_parent, resolve_repo_path
except ImportError:
    from benchmark_common import ensure_parent, resolve_repo_path


WEIGHTS: List[Tuple[float, float]] = [(1.0, 0.0), (0.7, 0.3), (0.5, 0.5), (0.3, 0.7), (0.0, 1.0)]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Summarize explicit S prompt + K-menu benchmark raw JSON files.")
    parser.add_argument("--inputs", nargs="+", required=True, help="Raw benchmark JSON files")
    parser.add_argument("--labels", nargs="*", default=[], help="Optional labels matching --inputs")
    parser.add_argument("--output", default="Search BE/benchmark_artifacts/benchmark_prompt_k_combined_report.md")
    return parser


def load_rows(path: Path) -> tuple[Dict[str, Any], List[Dict[str, Any]]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    rows: List[Dict[str, Any]] = []
    for result in payload.get("results", []):
        rows.extend(result.get("rows", []))
    return payload, rows


def mean(rows: List[Dict[str, Any]], key: str) -> float:
    if not rows:
        return 0.0
    return float(statistics.mean(float(row[key]) for row in rows))


def subset_for(rows: List[Dict[str, Any]], ws: float, wk: float, query_type: str | None = None) -> List[Dict[str, Any]]:
    out = [r for r in rows if abs(float(r["w_s"]) - ws) < 1e-9 and abs(float(r["w_k"]) - wk) < 1e-9]
    if query_type is not None:
        out = [r for r in out if str(r.get("query_type", "")) == query_type]
    return out


def metric_cells(rows: List[Dict[str, Any]]) -> List[str]:
    return [
        f"{mean(rows, 'strict_hit@1'):.3f}",
        f"{mean(rows, 'strict_hit@3'):.3f}",
        f"{mean(rows, 'strict_mrr@5'):.3f}",
        f"{mean(rows, 'top1_score'):.3f}",
    ]


def write_report(path: Path, entries: List[tuple[str, Dict[str, Any], List[Dict[str, Any]]]]) -> None:
    lines: List[str] = []
    lines.append("# Prompt + K-Menu Benchmark Combined Report")
    lines.append("")
    lines.append("This report compares explicit S prompt input and explicit K-menu input. Each case has a target effect, a free-text S query, and a K menu generated from database tags/shape/motion/color/duration choices.")
    lines.append("")
    lines.append("## Runs")
    lines.append("")
    lines.append("| Label | Database | Effects | Cases | Embedding | Menu source | Query source |")
    lines.append("| --- | --- | ---: | ---: | --- | --- | --- |")
    for label, payload, rows in entries:
        case_count = len([r for r in rows if float(r.get("w_s", 0)) == 1.0 and float(r.get("w_k", 0)) == 0.0])
        lines.append(
            f"| {label} | `{payload.get('database_path', '')}` | {payload.get('effect_count', '')} | {case_count} | {payload.get('embedding_mode', '')} | {payload.get('menu_source', '')} | {payload.get('query_source', '')} |"
        )
    lines.append("")
    lines.append("## Overall Weight Comparison")
    lines.append("")
    lines.append("| Run | wS | wK | Strict@1 | Strict@3 | MRR@5 | Avg score |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for label, _, rows in entries:
        for ws, wk in WEIGHTS:
            w_rows = subset_for(rows, ws, wk)
            if not w_rows:
                continue
            cells = metric_cells(w_rows)
            lines.append(f"| {label} | {ws:.1f} | {wk:.1f} | {' | '.join(cells)} |")
    lines.append("")
    lines.append("## By Prompt And K-Menu Input")
    lines.append("")
    lines.append("| Run | Query type | wS | wK | Strict@1 | Strict@3 | MRR@5 | Avg score |")
    lines.append("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for label, _, rows in entries:
        for query_type in sorted({str(r.get("query_type", "")) for r in rows}):
            for ws, wk in WEIGHTS:
                q_rows = subset_for(rows, ws, wk, query_type)
                if not q_rows:
                    continue
                cells = metric_cells(q_rows)
                lines.append(f"| {label} | `{query_type}` | {ws:.1f} | {wk:.1f} | {' | '.join(cells)} |")
    lines.append("")
    lines.append("## Interpretation Notes")
    lines.append("")
    lines.append("- `s-simple` is intentionally short user text, so S-only is a weak condition.")
    lines.append("- `s-medium` uses the first generated semantic sentence.")
    lines.append("- `s-complex` uses the full generated semantic description.")
    lines.append("- `k-tags` uses only multi-select tag choices.")
    lines.append("- `k-core` adds the main menu choices: shape, role, duration, speed, motion, and color.")
    lines.append("- `k-full` adds the complete generated K-menu including temporal/count and component-count options.")
    ensure_parent(path)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    args = build_parser().parse_args()
    labels = list(args.labels)
    entries = []
    for idx, input_value in enumerate(args.inputs):
        path = resolve_repo_path(input_value)
        payload, rows = load_rows(path)
        label = labels[idx] if idx < len(labels) else path.stem
        entries.append((label, payload, rows))
    write_report(resolve_repo_path(args.output), entries)
    print(f"[summary] Output: {resolve_repo_path(args.output)}")


if __name__ == "__main__":
    main()
