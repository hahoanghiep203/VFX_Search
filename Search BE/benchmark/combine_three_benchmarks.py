from __future__ import annotations

import argparse
from pathlib import Path
from typing import List

try:
    from .benchmark_common import resolve_repo_path
except ImportError:
    from benchmark_common import resolve_repo_path


def _read_text(path: Path) -> str:
    if not path.exists():
        raise FileNotFoundError(f"Missing input file: {path}")
    return path.read_text(encoding="utf-8")


def _strip_title(markdown_text: str) -> str:
    lines = markdown_text.splitlines()
    if lines and lines[0].startswith("# "):
        return "\n".join(lines[1:]).lstrip()
    return markdown_text


def _section(title: str, content: str) -> str:
    out: List[str] = []
    out.append(f"## {title}")
    out.append("")
    out.append(_strip_title(content).rstrip())
    out.append("")
    return "\n".join(out)


def combine_reports(
    *,
    query10_report: str,
    full22_report: str,
    top5_report: str,
    output_report: str,
) -> Path:
    query10_path = resolve_repo_path(query10_report)
    full22_path = resolve_repo_path(full22_report)
    top5_path = resolve_repo_path(top5_report)
    out_path = resolve_repo_path(output_report)

    query10_text = _read_text(query10_path)
    full22_text = _read_text(full22_path)
    top5_text = _read_text(top5_path)

    lines: List[str] = []
    lines.append("# Search BE Combined Benchmark Report")
    lines.append("")
    lines.append("This file combines the 3 benchmark outputs into one place:")
    lines.append("- Query10 benchmark")
    lines.append("- Full22 benchmark")
    lines.append("- Top5 intent-weight comparison")
    lines.append("")
    lines.append(_section("Query10", query10_text))
    lines.append(_section("Full22", full22_text))
    lines.append(_section("Top5", top5_text))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Combine query10, full22, and top5 benchmark reports into one file")
    parser.add_argument(
        "--query10-report",
        default="Search BE/benchmark_artifacts/benchmark_plus_report.md",
        help="Path to query10 benchmark report",
    )
    parser.add_argument(
        "--full22-report",
        default="Search BE/benchmark_artifacts/benchmark_full22_report.md",
        help="Path to full22 benchmark report",
    )
    parser.add_argument(
        "--top5-report",
        default="Search BE/benchmark_artifacts/intent_weight_top5_compare_report.md",
        help="Path to top5 comparison report",
    )
    parser.add_argument(
        "--output-report",
        default="Search BE/benchmark_artifacts/combined_query10_full22_top5_report.md",
        help="Output combined report path",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    out = combine_reports(
        query10_report=args.query10_report,
        full22_report=args.full22_report,
        top5_report=args.top5_report,
        output_report=args.output_report,
    )
    print(f"[combine] Combined report: {out}")


if __name__ == "__main__":
    main()
