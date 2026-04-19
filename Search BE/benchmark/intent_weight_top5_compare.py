from __future__ import annotations

import argparse
import contextlib
import io
import json
import math
import re
import statistics
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Tuple

try:
    from .benchmark_common import ensure_parent, load_config, load_google_api_key, resolve_repo_path
except ImportError:
    from benchmark_common import ensure_parent, load_config, load_google_api_key, resolve_repo_path


WEIGHT_PAIRS: List[Tuple[float, float]] = [
    (1.0, 0.0),
    (0.7, 0.3),
    (0.5, 0.5),
    (0.3, 0.7),
    (0.0, 1.0),
]


@dataclass
class IntentCase:
    name: str
    query_text: str


def _hashed_embedding(text: str, dim: int = 1536) -> List[float]:
    import hashlib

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


def _score_from_distance(distance: float) -> float:
    return max(0.0, min(1.0, 1.0 - float(distance)))


def _intent_cases() -> List[IntentCase]:
    return [
        IntentCase(
            name="Fire Projectile",
            query_text="A fast red-orange fireball projectile with sparks and a long flame trail.",
        ),
        IntentCase(
            name="Blue Shield Defense",
            query_text="A defensive blue energy shield dome expanding around the player.",
        ),
        IntentCase(
            name="Electric Beam",
            query_text="A rapid blue electric directional beam strike with bright impact.",
        ),
        IntentCase(
            name="Earth Eruption",
            query_text="A ground eruption where rocky earth spikes burst upward with dust.",
        ),
        IntentCase(
            name="Arcane Portal",
            query_text="A magical yellow arcane portal with rotating ring and vertical light column.",
        ),
    ]


def _top5_inline(results: List[Dict[str, Any]]) -> str:
    parts: List[str] = []
    for idx, item in enumerate(results, start=1):
        rank = int(item.get("rank", idx))
        fx_id = str(item.get("id", "N/A"))
        distance = float(item.get("distance", 1.0))
        score = float(item.get("score", _score_from_distance(distance)))
        parts.append(f"{rank}.{fx_id} (s={score:.3f}, d={distance:.3f})")
    return "; ".join(parts)


def _safe_md_cell(value: str) -> str:
    return str(value).replace("|", "/").replace("\n", " ").strip()


def run(
    *,
    config_path: str,
    database_path_arg: str,
    provider_arg: str,
    model_arg: str,
    timeout_seconds_arg: int,
    max_retries_arg: int,
    google_api_key_arg: str,
    top_k: int,
    output_report: str,
    output_raw: str,
) -> Dict[str, Any]:
    cfg: Dict[str, Any] = {}
    paths_cfg: Dict[str, Any] = {}
    search_cfg: Dict[str, Any] = {}

    if str(config_path).strip():
        cfg = load_config(config_path)
        paths_cfg = cfg.get("paths", {})
        search_cfg = cfg.get("search", {})

    default_database = "Search BE/benchmark_artifacts/database.converted.full.json"
    database_path = resolve_repo_path(
        database_path_arg.strip() or paths_cfg.get("database_output", default_database)
    )

    provider = (provider_arg.strip() or str(search_cfg.get("provider", "google_ai_studio")).strip()).lower()
    model = model_arg.strip() or str(search_cfg.get("model", "gemma-4-31b-it")).strip()
    timeout_seconds = int(timeout_seconds_arg) if int(timeout_seconds_arg) > 0 else int(search_cfg.get("timeout_seconds", 120))
    max_retries = int(max_retries_arg) if int(max_retries_arg) >= 0 else int(search_cfg.get("max_retries", 2))

    google_api_key = (
        google_api_key_arg.strip()
        or str(search_cfg.get("google_api_key", "")).strip()
        or load_google_api_key()
    )
    if provider == "google_ai_studio" and not google_api_key:
        raise ValueError("Google provider selected but GOOGLE_API_KEY not found in environment or Search BE/.env")

    from engine import VFXSearchEngine
    from translator import LLMTranslator

    engine = VFXSearchEngine(str(database_path))
    translator = LLMTranslator(
        model_name=model,
        provider=provider,
        timeout_seconds=timeout_seconds,
        max_retries=max_retries,
        google_api_key=google_api_key,
    )

    rows: List[Dict[str, Any]] = []
    intents = _intent_cases()

    for intent in intents:
        t_translate_start = time.perf_counter()
        with contextlib.redirect_stdout(io.StringIO()):
            query_k = translator.translate_text_to_k(intent.query_text)
        translate_seconds = time.perf_counter() - t_translate_start

        query_s = _hashed_embedding(intent.query_text)

        for w_s, w_k in WEIGHT_PAIRS:
            t_search_start = time.perf_counter()
            results = engine.search(
                query_text=intent.query_text,
                query_s=query_s,
                query_k=query_k,
                w_s=float(w_s),
                w_k=float(w_k),
                top_k=int(top_k),
                llm_provider=provider,
                llm_model=model,
                llm_timeout_seconds=timeout_seconds,
                llm_max_retries=max_retries,
                google_api_key=google_api_key,
            )
            search_seconds = time.perf_counter() - t_search_start

            top_results: List[Dict[str, Any]] = []
            for idx, item in enumerate(results, start=1):
                distance = float(item.get("distance", 1.0))
                top_results.append(
                    {
                        "rank": idx,
                        "id": str(item.get("id", "N/A")),
                        "distance": distance,
                        "score": _score_from_distance(distance),
                    }
                )

            rows.append(
                {
                    "intent_name": intent.name,
                    "query_text": intent.query_text,
                    "w_s": float(w_s),
                    "w_k": float(w_k),
                    "translate_seconds": float(translate_seconds),
                    "search_seconds": float(search_seconds),
                    "total_seconds": float(translate_seconds + search_seconds),
                    "top_results": top_results,
                }
            )

    summary_by_weight: List[Dict[str, Any]] = []
    for w_s, w_k in WEIGHT_PAIRS:
        w_rows = [r for r in rows if r["w_s"] == w_s and r["w_k"] == w_k]
        summary_by_weight.append(
            {
                "w_s": w_s,
                "w_k": w_k,
                "runs": len(w_rows),
                "avg_translate_seconds": statistics.mean(r["translate_seconds"] for r in w_rows),
                "avg_search_seconds": statistics.mean(r["search_seconds"] for r in w_rows),
                "avg_total_seconds": statistics.mean(r["total_seconds"] for r in w_rows),
            }
        )

    overall = {
        "intent_count": len(intents),
        "weight_count": len(WEIGHT_PAIRS),
        "total_runs": len(rows),
        "provider": provider,
        "model": model,
        "avg_translate_seconds": statistics.mean(r["translate_seconds"] for r in rows),
        "avg_search_seconds": statistics.mean(r["search_seconds"] for r in rows),
        "avg_total_seconds": statistics.mean(r["total_seconds"] for r in rows),
    }

    output = {
        "overall": overall,
        "summary_by_weight": summary_by_weight,
        "rows": rows,
    }

    report_path = resolve_repo_path(output_report)
    raw_path = resolve_repo_path(output_raw)
    ensure_parent(report_path)
    ensure_parent(raw_path)

    raw_path.write_text(json.dumps(output, ensure_ascii=True, indent=2), encoding="utf-8")

    lines: List[str] = []
    lines.append("# Search BE Intent x Weight Top5 Timing Compare")
    lines.append("")
    lines.append(f"- Intents: {overall['intent_count']}")
    lines.append(f"- Weight variations: {overall['weight_count']}")
    lines.append(f"- Total runs: {overall['total_runs']}")
    lines.append(f"- Provider/Model: {overall['provider']} / {overall['model']}")
    lines.append(f"- Avg translate time: {overall['avg_translate_seconds']:.4f}s")
    lines.append(f"- Avg search time: {overall['avg_search_seconds']:.4f}s")
    lines.append(f"- Avg total time: {overall['avg_total_seconds']:.4f}s")
    lines.append("")

    lines.append("## Intent Prompts")
    lines.append("")
    for intent in intents:
        lines.append(f"- {intent.name}: {_safe_md_cell(intent.query_text)}")
    lines.append("")

    lines.append("## Side-by-side by Intent and Weight")
    lines.append("")
    lines.append("| Intent | Prompt | wS | wK | Translate(s) | Search(s) | Total(s) | Top 5 (ID, Score, Dist) |")
    lines.append("|---|---|---:|---:|---:|---:|---:|---|")
    for row in rows:
        top5 = _top5_inline(row["top_results"])
        lines.append(
            "| {intent_name} | {prompt} | {w_s:.1f} | {w_k:.1f} | {translate_seconds:.4f} | {search_seconds:.4f} | {total_seconds:.4f} | {top5} |".format(
                intent_name=_safe_md_cell(row["intent_name"]),
                prompt=_safe_md_cell(row["query_text"]),
                w_s=row["w_s"],
                w_k=row["w_k"],
                translate_seconds=row["translate_seconds"],
                search_seconds=row["search_seconds"],
                total_seconds=row["total_seconds"],
                top5=top5,
            )
        )
    lines.append("")

    lines.append("## Weight Timing Summary")
    lines.append("")
    lines.append("| wS | wK | Runs | Avg Translate(s) | Avg Search(s) | Avg Total(s) |")
    lines.append("|---:|---:|---:|---:|---:|---:|")
    for w in summary_by_weight:
        lines.append(
            "| {w_s:.1f} | {w_k:.1f} | {runs} | {avg_translate_seconds:.4f} | {avg_search_seconds:.4f} | {avg_total_seconds:.4f} |".format(
                **w
            )
        )

    report_path.write_text("\n".join(lines), encoding="utf-8")

    print(f"[intent-compare] Report: {report_path}")
    print(f"[intent-compare] Raw: {raw_path}")
    print(f"[intent-compare] Runs: {overall['total_runs']}")

    return output


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run 5 intents x 5 weight variations and compare timing with Top 5 side-by-side"
    )
    parser.add_argument("--config", default="", help="Optional path to config JSON (supports test1 config format)")
    parser.add_argument("--database-path", default="", help="Optional database path override")
    parser.add_argument("--provider", default="", help="Optional LLM provider override")
    parser.add_argument("--model", default="", help="Optional LLM model override")
    parser.add_argument("--timeout-seconds", type=int, default=-1, help="Optional timeout override")
    parser.add_argument("--max-retries", type=int, default=-1, help="Optional max retries override")
    parser.add_argument("--google-api-key", default="", help="Optional explicit Google API key")
    parser.add_argument("--top-k", type=int, default=5, help="Top-K results to keep")
    parser.add_argument(
        "--output-report",
        default="Search BE/benchmark_artifacts/intent_weight_top5_compare_report.md",
        help="Output markdown report path",
    )
    parser.add_argument(
        "--output-raw",
        default="Search BE/benchmark_artifacts/intent_weight_top5_compare_raw.json",
        help="Output raw JSON path",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    run(
        config_path=args.config,
        database_path_arg=args.database_path,
        provider_arg=args.provider,
        model_arg=args.model,
        timeout_seconds_arg=int(args.timeout_seconds),
        max_retries_arg=int(args.max_retries),
        google_api_key_arg=args.google_api_key,
        top_k=args.top_k,
        output_report=args.output_report,
        output_raw=args.output_raw,
    )


if __name__ == "__main__":
    main()
