from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import math
import re
import statistics
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

from engine import VFXSearchEngine
from translator import LLMTranslator


SIMPLE_QUERIES: List[str] = [
    "fireball",
    "blue shield",
    "ice burst",
    "green hit",
    "light pillar",
]

DETAILED_QUERIES: List[str] = [
    "A fast expanding red fire projectile with sparks that explodes on impact.",
    "A defensive blue hexagonal energy dome that expands quickly around the player and then stabilizes.",
    "A magical yellow portal with a rotating ground ring and vertical arcane energy column.",
    "An earth attack where a brown rock pillar erupts from the ground with dust and debris.",
    "A pink orb with a swirling aura and dark fragments used as a dark magic projectile.",
]

WEIGHT_PAIRS: List[Tuple[float, float]] = [
    (1.0, 0.0),
    (0.7, 0.3),
    (0.5, 0.5),
    (0.3, 0.7),
    (0.0, 1.0),
]


def _load_google_key(dotenv_path: Path) -> str:
    if not dotenv_path.exists():
        return ""

    for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("GOOGLE_API_KEY="):
            return line.split("=", 1)[1].strip()
    return ""


def _load_frame_cleaning_summary(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def _summarize_conversion_outputs(
    converted_db_path: Path,
    representations_dir: Path,
) -> Dict[str, Any]:
    summary: Dict[str, Any] = {
        "converted_effect_count": 0,
        "fallback_description_count": 0,
        "representation_file_count": 0,
        "representation_with_s_count": 0,
        "representation_with_embedding_count": 0,
    }

    if converted_db_path.exists():
        try:
            db = json.loads(converted_db_path.read_text(encoding="utf-8"))
            effects = db.get("effects", []) if isinstance(db, dict) else []
            summary["converted_effect_count"] = len(effects)
            fallback_phrase = "captured from gameplay-like frames"
            fallback_count = 0
            for effect in effects:
                s = effect.get("S", {}) if isinstance(effect, dict) else {}
                desc = str(s.get("description", "")).lower()
                if fallback_phrase in desc:
                    fallback_count += 1
            summary["fallback_description_count"] = fallback_count
        except json.JSONDecodeError:
            pass

    rep_files = sorted(representations_dir.glob("*.json")) if representations_dir.exists() else []
    summary["representation_file_count"] = len(rep_files)

    with_s = 0
    with_embedding = 0
    for rep_path in rep_files:
        try:
            payload = json.loads(rep_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue

        s_obj = payload.get("S", {}) if isinstance(payload, dict) else {}
        if isinstance(s_obj, dict) and str(s_obj.get("description", "")).strip():
            with_s += 1

        embedding = s_obj.get("embedding", []) if isinstance(s_obj, dict) else []
        if isinstance(embedding, list) and len(embedding) >= 1:
            with_embedding += 1

    summary["representation_with_s_count"] = with_s
    summary["representation_with_embedding_count"] = with_embedding
    return summary


def _build_queries() -> List[Tuple[str, str]]:
    queries: List[Tuple[str, str]] = []
    for q in SIMPLE_QUERIES:
        queries.append(("simple", q))
    for q in DETAILED_QUERIES:
        queries.append(("detailed", q))
    return queries


def _score_from_distance(distance: float) -> float:
    # Lower distance is better. Convert to a bounded intuitive score.
    return max(0.0, min(1.0, 1.0 - float(distance)))


def _hashed_embedding(text: str, dim: int = 1536) -> List[float]:
    tokens = re.findall(r"[a-z0-9_]+", (text or "").lower())
    vec = [0.0] * dim
    if not tokens:
        return vec

    for token in tokens:
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:4], "big") % dim
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vec[idx] += sign

    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 1e-9:
        vec = [v / norm for v in vec]
    return vec


def run_benchmark(
    database_path: Path,
    provider: str,
    model: str,
    google_api_key: str,
    repeats: int,
    timeout_seconds: int,
    max_retries: int,
) -> Dict[str, Any]:
    engine = VFXSearchEngine(str(database_path))

    translator = LLMTranslator(
        model_name=model,
        provider=provider,
        timeout_seconds=timeout_seconds,
        max_retries=max_retries,
        google_api_key=google_api_key,
    )

    all_rows: List[Dict[str, Any]] = []
    queries = _build_queries()

    started_at = time.time()

    for query_type, query_text in queries:
        # Online translation is intentionally attempted first, then reused across repeats
        # to keep benchmark cost/time practical while preserving 10 runs per query-weight pair.
        with contextlib.redirect_stdout(io.StringIO()):
            query_k = translator.translate_text_to_k(query_text)

        # Deterministic query embedding keeps semantic channel active for benchmark comparisons.
        query_s = _hashed_embedding(query_text, dim=1536)

        for repeat_index in range(1, repeats + 1):
            for w_s, w_k in WEIGHT_PAIRS:
                results = engine.search(
                    query_text=query_text,
                    query_s=query_s,
                    query_k=query_k,
                    w_s=w_s,
                    w_k=w_k,
                    top_k=5,
                    llm_provider=provider,
                    llm_model=model,
                    llm_timeout_seconds=timeout_seconds,
                    llm_max_retries=max_retries,
                    google_api_key=google_api_key,
                )

                top1 = results[0] if results else {"id": "N/A", "distance": 1.0}
                top1_distance = float(top1.get("distance", 1.0))
                top1_score = _score_from_distance(top1_distance)

                all_rows.append(
                    {
                        "query_type": query_type,
                        "query_text": query_text,
                        "repeat": repeat_index,
                        "w_s": w_s,
                        "w_k": w_k,
                        "top1_id": str(top1.get("id", "N/A")),
                        "top1_distance": top1_distance,
                        "top1_score": top1_score,
                    }
                )

    duration_seconds = time.time() - started_at

    combo_summary: List[Dict[str, Any]] = []
    for query_type, query_text in queries:
        for w_s, w_k in WEIGHT_PAIRS:
            rows = [
                r
                for r in all_rows
                if r["query_text"] == query_text and r["w_s"] == w_s and r["w_k"] == w_k
            ]
            distances = [r["top1_distance"] for r in rows]
            scores = [r["top1_score"] for r in rows]
            top1_ids = [r["top1_id"] for r in rows]
            top1_mode = statistics.multimode(top1_ids)

            combo_summary.append(
                {
                    "query_type": query_type,
                    "query_text": query_text,
                    "w_s": w_s,
                    "w_k": w_k,
                    "runs": len(rows),
                    "avg_top1_distance": statistics.mean(distances) if distances else 1.0,
                    "avg_top1_score": statistics.mean(scores) if scores else 0.0,
                    "std_top1_score": statistics.pstdev(scores) if len(scores) > 1 else 0.0,
                    "most_frequent_top1": top1_mode[0] if top1_mode else "N/A",
                }
            )

    weight_summary: List[Dict[str, Any]] = []
    for w_s, w_k in WEIGHT_PAIRS:
        rows = [r for r in all_rows if r["w_s"] == w_s and r["w_k"] == w_k]
        scores = [r["top1_score"] for r in rows]
        distances = [r["top1_distance"] for r in rows]
        weight_summary.append(
            {
                "w_s": w_s,
                "w_k": w_k,
                "runs": len(rows),
                "avg_top1_score": statistics.mean(scores) if scores else 0.0,
                "avg_top1_distance": statistics.mean(distances) if distances else 1.0,
                "std_top1_score": statistics.pstdev(scores) if len(scores) > 1 else 0.0,
            }
        )

    overall_scores = [r["top1_score"] for r in all_rows]
    overall_distances = [r["top1_distance"] for r in all_rows]

    return {
        "provider": provider,
        "model": model,
        "repeats": repeats,
        "query_count": len(queries),
        "weight_count": len(WEIGHT_PAIRS),
        "total_search_runs": len(all_rows),
        "duration_seconds": duration_seconds,
        "overall": {
            "avg_top1_score": statistics.mean(overall_scores) if overall_scores else 0.0,
            "avg_top1_distance": statistics.mean(overall_distances) if overall_distances else 1.0,
            "std_top1_score": statistics.pstdev(overall_scores) if len(overall_scores) > 1 else 0.0,
        },
        "weight_summary": weight_summary,
        "combo_summary": combo_summary,
        "raw_rows": all_rows,
        "queries": [
            {"type": t, "text": q}
            for t, q in queries
        ],
    }


def _weights_markdown_table(weight_summary: List[Dict[str, Any]]) -> str:
    lines = [
        "| wS | wK | Runs | Avg Top1 Score | Avg Top1 Distance | Std Score |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for row in weight_summary:
        lines.append(
            "| {w_s:.1f} | {w_k:.1f} | {runs} | {avg_top1_score:.4f} | {avg_top1_distance:.4f} | {std_top1_score:.4f} |".format(
                **row
            )
        )
    return "\n".join(lines)


def _per_query_markdown_table(combo_summary: List[Dict[str, Any]]) -> str:
    lines = [
        "| Query Type | Query | wS | wK | Runs | Avg Top1 Score | Avg Top1 Distance | Std Score | Most Frequent Top1 |",
        "|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for row in combo_summary:
        lines.append(
            "| {query_type} | {query_text} | {w_s:.1f} | {w_k:.1f} | {runs} | {avg_top1_score:.4f} | {avg_top1_distance:.4f} | {std_top1_score:.4f} | {most_frequent_top1} |".format(
                **row
            )
        )
    return "\n".join(lines)


def write_markdown_report(
    report_path: Path,
    frame_cleaning_summary: Dict[str, Any],
    conversion_summary: Dict[str, Any],
    benchmark_result: Dict[str, Any],
    suggestions: List[str],
    questions: List[str],
) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)

    overall = benchmark_result["overall"]
    weights_md = _weights_markdown_table(benchmark_result["weight_summary"])
    per_query_md = _per_query_markdown_table(benchmark_result["combo_summary"])

    lines: List[str] = []
    lines.append("# Full Workflow Testing Report")
    lines.append("")
    lines.append("## Run Summary")
    lines.append(f"- Provider: {benchmark_result['provider']}")
    lines.append(f"- Model: {benchmark_result['model']}")
    lines.append(f"- Queries: {benchmark_result['query_count']} (5 simple + 5 detailed)")
    lines.append(f"- Weights: {benchmark_result['weight_count']} pairs")
    lines.append(f"- Repeats per query-weight pair: {benchmark_result['repeats']}")
    lines.append(f"- Total search runs: {benchmark_result['total_search_runs']}")
    lines.append(f"- Benchmark duration: {benchmark_result['duration_seconds']:.2f} seconds")
    lines.append("- Method note: each query is translated online once, then evaluated for all weight pairs across 10 repeats.")
    lines.append("- Semantic query embedding: deterministic hashed text embedding (same dimension as stored S.embedding).")
    lines.append("")

    lines.append("## Step 1 - Remove No VFX Frames")
    if frame_cleaning_summary:
        lines.append(f"- Checked: {frame_cleaning_summary.get('checked', 0)}")
        lines.append(f"- Kept: {frame_cleaning_summary.get('kept', 0)}")
        lines.append(f"- Removed: {frame_cleaning_summary.get('removed', 0)}")
        lines.append(f"- Apply mode: {frame_cleaning_summary.get('apply', False)}")
        lines.append(f"- Trash dir: {frame_cleaning_summary.get('trash_dir', '')}")
    else:
        lines.append("- Frame cleaning summary file not found.")
    lines.append("")

    lines.append("## Step 2 - Generate S from Frames+Name and Embed into Representation")
    lines.append(f"- Converted effects: {conversion_summary.get('converted_effect_count', 0)}")
    lines.append(f"- Converted fallback descriptions: {conversion_summary.get('fallback_description_count', 0)}")
    lines.append(f"- Representation files: {conversion_summary.get('representation_file_count', 0)}")
    lines.append(f"- Representation files with S.description: {conversion_summary.get('representation_with_s_count', 0)}")
    lines.append(f"- Representation files with S.embedding: {conversion_summary.get('representation_with_embedding_count', 0)}")
    lines.append("")

    lines.append("## Step 3 - Search Benchmark Averages")
    lines.append("- Score formula: `score = max(0, min(1, 1 - top1_distance))`")
    lines.append(f"- Overall Avg Top1 Score: {overall['avg_top1_score']:.4f}")
    lines.append(f"- Overall Avg Top1 Distance: {overall['avg_top1_distance']:.4f}")
    lines.append(f"- Overall Std Top1 Score: {overall['std_top1_score']:.4f}")
    lines.append("")

    lines.append("### Average by Weight Pair")
    lines.append(weights_md)
    lines.append("")

    lines.append("### Average by Query and Weight")
    lines.append(per_query_md)
    lines.append("")

    lines.append("## Suggestions")
    if suggestions:
        for item in suggestions:
            lines.append(f"- {item}")
    else:
        lines.append("- No additional suggestions.")
    lines.append("")

    lines.append("## Questions")
    if questions:
        for item in questions:
            lines.append(f"- {item}")
    else:
        lines.append("- No open questions.")
    lines.append("")

    report_path.write_text("\n".join(lines), encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run full search workflow benchmark and write markdown report.")
    parser.add_argument(
        "--database-path",
        default=str(Path("Search BE") / "benchmark_artifacts" / "database.converted.full.json"),
        help="Path to converted database JSON used for benchmark search.",
    )
    parser.add_argument(
        "--representations-dir",
        default=str(Path("Unity CLI") / "VFXData" / "Representations"),
        help="Path to representation JSON files that should already contain K and updated S.",
    )
    parser.add_argument(
        "--frame-cleaning-summary",
        default=str(Path("Search BE") / "benchmark_artifacts" / "frame_cleaning_summary.json"),
        help="Path to frame cleaning summary JSON.",
    )
    parser.add_argument(
        "--report-path",
        default=str(Path("Search BE") / "benchmark_artifacts" / "full_workflow_test_report.md"),
        help="Path to output markdown report.",
    )
    parser.add_argument(
        "--raw-output-json",
        default=str(Path("Search BE") / "benchmark_artifacts" / "full_workflow_raw_results.json"),
        help="Path to output raw benchmark JSON.",
    )
    parser.add_argument(
        "--provider",
        choices=["google_ai_studio", "ollama"],
        default="google_ai_studio",
        help="LLM provider for text-to-K translation in benchmark.",
    )
    parser.add_argument(
        "--model",
        default="gemma-4-31b-it",
        help="LLM model name.",
    )
    parser.add_argument(
        "--google-api-key",
        default="",
        help="Optional API key override. If missing, key is loaded from Search BE/.env.",
    )
    parser.add_argument("--repeats", type=int, default=10, help="Repeat count per query-weight pair.")
    parser.add_argument("--timeout-seconds", type=int, default=120, help="LLM timeout in seconds.")
    parser.add_argument("--max-retries", type=int, default=2, help="LLM max retries.")
    return parser


def main() -> None:
    args = build_parser().parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    dotenv_path = Path(__file__).resolve().parent / ".env"

    google_api_key = args.google_api_key.strip() or _load_google_key(dotenv_path)

    if args.provider == "google_ai_studio" and not google_api_key:
        raise ValueError("Google provider selected but no API key was provided or found in Search BE/.env")

    frame_cleaning_summary = _load_frame_cleaning_summary((repo_root / args.frame_cleaning_summary).resolve())
    conversion_summary = _summarize_conversion_outputs(
        converted_db_path=(repo_root / args.database_path).resolve(),
        representations_dir=(repo_root / args.representations_dir).resolve(),
    )

    benchmark_result = run_benchmark(
        database_path=(repo_root / args.database_path).resolve(),
        provider=args.provider,
        model=args.model,
        google_api_key=google_api_key,
        repeats=int(args.repeats),
        timeout_seconds=int(args.timeout_seconds),
        max_retries=int(args.max_retries),
    )

    suggestions = [
        "Consider replacing hashed query embeddings with model-based semantic embeddings for stronger semantic ranking quality.",
        "Consider caching text-to-K translation results per query during benchmarking to reduce API cost and improve reproducibility.",
        "Some Google API calls may fail intermittently (5xx/connection reset); adding exponential backoff can reduce fallback frequency.",
    ]

    questions = [
        "Do you want me to add real query-text embeddings so wS reflects semantic similarity instead of a constant baseline?",
        "For future evaluation, should we score against expected target effect IDs (ground truth) instead of only using top1 distance?",
    ]

    report_path = (repo_root / args.report_path).resolve()
    raw_json_path = (repo_root / args.raw_output_json).resolve()

    write_markdown_report(
        report_path=report_path,
        frame_cleaning_summary=frame_cleaning_summary,
        conversion_summary=conversion_summary,
        benchmark_result=benchmark_result,
        suggestions=suggestions,
        questions=questions,
    )

    raw_json_path.parent.mkdir(parents=True, exist_ok=True)
    raw_json_path.write_text(json.dumps(benchmark_result, ensure_ascii=True, indent=2), encoding="utf-8")

    print(f"Report written to: {report_path}")
    print(f"Raw results written to: {raw_json_path}")
    print(f"Total search runs: {benchmark_result['total_search_runs']}")
    print(f"Overall avg score: {benchmark_result['overall']['avg_top1_score']:.4f}")


if __name__ == "__main__":
    main()
