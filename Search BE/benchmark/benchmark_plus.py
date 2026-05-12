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
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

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
class QueryCase:
    query_type: str
    text: str
    strict_targets: List[str]
    relaxed_targets: List[str]


def _score_from_distance(distance: float) -> float:
    return max(0.0, min(1.0, 1.0 - float(distance)))


def _hit_at_k(ids: Sequence[str], targets: Sequence[str], k: int) -> float:
    target_set = set(targets)
    return 1.0 if any(x in target_set for x in ids[:k]) else 0.0


def _mrr_at_k(ids: Sequence[str], targets: Sequence[str], k: int) -> float:
    target_set = set(targets)
    for idx, item in enumerate(ids[:k], start=1):
        if item in target_set:
            return 1.0 / idx
    return 0.0


# ───────────────────── Query Sets (44 MultiK effects) ─────────────────────

def _baseline_queries() -> List[QueryCase]:
    return [
        QueryCase("simple", "fireball",
                  ["FX_Fireball"], ["FX_Fireball", "vfx_Fire02_v2", "vfx_OrbExplosion_v1_orange"]),
        QueryCase("simple", "orange shield",
                  ["Shield01_Orange"], ["Shield01_Orange", "vfx_SciFi_Barrier_Dots_v2"]),
        QueryCase("simple", "lightning strike",
                  ["vfxgraph_LightningStrike07_blue"], ["vfxgraph_LightningStrike07_blue", "vfx_Electricity_Burst_v2", "vfx_ElectricArc_v1"]),
        QueryCase("simple", "green hit",
                  ["FX_Green_Hit"], ["FX_Green_Hit", "vfx_Hit_v14", "FX_Purple_Hit_02"]),
        QueryCase("simple", "light pillar",
                  ["FX_LightPillar"], ["FX_LightPillar", "FX_LootDrop_Blue", "vfx_LootDrop01_lvl1"]),
        QueryCase("detailed", "A fast expanding red fire projectile with sparks that explodes on impact.",
                  ["FX_Fireball"], ["FX_Fireball", "vfx_OrbExplosion_v1_orange", "vfx_Fire02_v2"]),
        QueryCase("detailed", "A purple arcane portal with swirling energy and magical runes.",
                  ["vfx_ArcanePortal_v1_purple"], ["vfx_ArcanePortal_v1_purple", "vfx_Portal_v6", "FX_Magic Door_Gold"]),
        QueryCase("detailed", "An earth attack where rocks erupt from the ground with dust and debris.",
                  ["vfxgraph_Earthbender_v7"], ["vfxgraph_Earthbender_v7"]),
        QueryCase("detailed", "A blue level up effect with rising particles and a bright glow.",
                  ["vfx_LevelUp_v2_blue"], ["vfx_LevelUp_v2_blue", "FX_LootDrop_Blue"]),
        QueryCase("detailed", "A dark oil burst with shadowy splatter expanding outward.",
                  ["vfx_DarkOil_Burst_v1"], ["vfx_DarkOil_Burst_v1"]),
    ]


def _extended_queries() -> List[QueryCase]:
    return [
        QueryCase("simple", "meteor rain",
                  ["vfx_MeteorRain_v4"], ["vfx_MeteorRain_v4"]),
        QueryCase("simple", "sword slash",
                  ["vfx_SwordVFX_v4"], ["vfx_SwordVFX_v4", "vfx_Slash_v2_03", "vfx_KassSlash_v0_lite", "FX_Orange_Slash_1"]),
        QueryCase("simple", "muzzle flash",
                  ["vfx_MuzzleFlash_v1"], ["vfx_MuzzleFlash_v1"]),
        QueryCase("simple", "purple trail",
                  ["vfx_SC_Trail_Purple_v1"], ["vfx_SC_Trail_Purple_v1"]),
        QueryCase("simple", "arcane tornado",
                  ["vfx_ArcaneTornado_v1"], ["vfx_ArcaneTornado_v1"]),
        QueryCase("detailed", "A blue tsunami wave crashing forward with water particles.",
                  ["vfx_TsunamiWave_v2_blue"], ["vfx_TsunamiWave_v2_blue"]),
        QueryCase("detailed", "A simple stylized beam of energy shooting forward.",
                  ["vfx_StylizedBeam_simple"], ["vfx_StylizedBeam_simple"]),
        QueryCase("detailed", "A shrinking green light orb collapsing into a small flash.",
                  ["FX_Greenlight_shrink"], ["FX_Greenlight_shrink", "FX_Green_Hit"]),
        QueryCase("detailed", "Orange ice attack with freezing shards and cold mist.",
                  ["vfx_IceAttack03_v2_orange"], ["vfx_IceAttack03_v2_orange"]),
        QueryCase("detailed", "A purple hit burst with sharp spikes and quick fade after impact.",
                  ["FX_Purple_Hit_02"], ["FX_Purple_Hit_02", "vfx_Hit_v14"]),
    ]


def _noisy_queries() -> List[QueryCase]:
    return [
        QueryCase("noisy", "firbal explod",
                  ["FX_Fireball"], ["FX_Fireball", "vfx_OrbExplosion_v1_orange", "vfx_Fire02_v2"]),
        QueryCase("noisy", "oragne sheild",
                  ["Shield01_Orange"], ["Shield01_Orange", "vfx_SciFi_Barrier_Dots_v2"]),
        QueryCase("noisy", "purpl portl magic",
                  ["vfx_ArcanePortal_v1_purple"], ["vfx_ArcanePortal_v1_purple", "vfx_Portal_v6", "FX_Magic Door_Gold"]),
        QueryCase("noisy", "eletric lazer zap",
                  ["vfx_ElectricArc_v1"], ["vfx_ElectricArc_v1", "vfx_Electricity_Burst_v2", "vfxgraph_LightningStrike07_blue"]),
        QueryCase("noisy", "grn hit splat",
                  ["FX_Green_Hit"], ["FX_Green_Hit", "vfx_Hit_v14", "FX_Purple_Hit_02"]),
        QueryCase("noisy", "need sword atk slash fx",
                  ["vfx_SwordVFX_v4"], ["vfx_SwordVFX_v4", "vfx_Slash_v2_03", "FX_Orange_Slash_1"]),
        QueryCase("noisy", "loot drop beam from floor for item",
                  ["FX_LootDrop_Blue"], ["FX_LootDrop_Blue", "vfx_LootDrop01_lvl1", "FX_LightPillar"]),
        QueryCase("noisy", "dark oily burst shadow",
                  ["vfx_DarkOil_Burst_v1"], ["vfx_DarkOil_Burst_v1"]),
        QueryCase("noisy", "earth spike pop from ground dust rock",
                  ["vfxgraph_Earthbender_v7"], ["vfxgraph_Earthbender_v7"]),
        QueryCase("noisy", "blue lvl up shine particles",
                  ["vfx_LevelUp_v2_blue"], ["vfx_LevelUp_v2_blue", "FX_LootDrop_Blue"]),
    ]


# ───────────────────── Full-N suite from database ─────────────────────

def _id_to_query_text(effect_id: str) -> str:
    text = str(effect_id).replace("_", " ")
    text = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", text)
    text = re.sub(r"\s+", " ", text).strip().lower()
    return text or str(effect_id)


def _full_queries_from_database(engine) -> List[QueryCase]:
    query_cases: List[QueryCase] = []
    for fx in engine.database:
        fx_id = str(fx.get("id", "")).strip()
        if not fx_id:
            continue
        query_cases.append(QueryCase("full-id", _id_to_query_text(fx_id), [fx_id], [fx_id]))
    return query_cases


# ───────────────────── Suite runner ─────────────────────

def _run_suite(
    *,
    suite_name: str,
    query_cases: List[QueryCase],
    repeats: int,
    provider: str,
    model: str,
    timeout_seconds: int,
    max_retries: int,
    google_api_key: str,
    engine,
) -> Dict[str, Any]:
    from translator import LLMTranslator

    translator = LLMTranslator(
        model_name=model,
        provider=provider,
        timeout_seconds=timeout_seconds,
        max_retries=max_retries,
        google_api_key=google_api_key,
    )

    rows: List[Dict[str, Any]] = []
    started = time.time()

    for case in query_cases:
        with contextlib.redirect_stdout(io.StringIO()):
            query_k = translator.translate_text_to_k(case.text)

        query_s = engine._embed_query(case.text)

        for repeat in range(1, repeats + 1):
            for w_s, w_k in WEIGHT_PAIRS:
                results = engine.search(
                    query_text=case.text,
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

                top_ids = [str(r.get("id", "N/A")) for r in results]
                top1 = results[0] if results else {"id": "N/A", "distance": 1.0}
                top1_dist = float(top1.get("distance", 1.0))

                rows.append(
                    {
                        "suite": suite_name,
                        "query_type": case.query_type,
                        "query_text": case.text,
                        "repeat": repeat,
                        "w_s": w_s,
                        "w_k": w_k,
                        "top1_id": str(top1.get("id", "N/A")),
                        "top5_ids": top_ids,
                        "top1_distance": top1_dist,
                        "top1_score": _score_from_distance(top1_dist),
                        "strict_hit@1": _hit_at_k(top_ids, case.strict_targets, 1),
                        "strict_hit@3": _hit_at_k(top_ids, case.strict_targets, 3),
                        "strict_mrr@5": _mrr_at_k(top_ids, case.strict_targets, 5),
                        "relaxed_hit@1": _hit_at_k(top_ids, case.relaxed_targets, 1),
                        "relaxed_hit@3": _hit_at_k(top_ids, case.relaxed_targets, 3),
                        "relaxed_mrr@5": _mrr_at_k(top_ids, case.relaxed_targets, 5),
                    }
                )

    duration = time.time() - started

    weight_summary: List[Dict[str, Any]] = []
    for w_s, w_k in WEIGHT_PAIRS:
        w_rows = [r for r in rows if r["w_s"] == w_s and r["w_k"] == w_k]
        if not w_rows:
            continue
        weight_summary.append(
            {
                "w_s": w_s,
                "w_k": w_k,
                "runs": len(w_rows),
                "avg_top1_score": statistics.mean(float(r["top1_score"]) for r in w_rows),
                "avg_top1_distance": statistics.mean(float(r["top1_distance"]) for r in w_rows),
                "strict_hit@1": statistics.mean(float(r["strict_hit@1"]) for r in w_rows),
                "strict_hit@3": statistics.mean(float(r["strict_hit@3"]) for r in w_rows),
                "strict_mrr@5": statistics.mean(float(r["strict_mrr@5"]) for r in w_rows),
                "relaxed_hit@1": statistics.mean(float(r["relaxed_hit@1"]) for r in w_rows),
                "relaxed_hit@3": statistics.mean(float(r["relaxed_hit@3"]) for r in w_rows),
                "relaxed_mrr@5": statistics.mean(float(r["relaxed_mrr@5"]) for r in w_rows),
            }
        )

    best_by_score = max(weight_summary, key=lambda x: float(x["avg_top1_score"])) if weight_summary else {}
    best_by_relaxed_hit1 = max(weight_summary, key=lambda x: float(x["relaxed_hit@1"])) if weight_summary else {}

    return {
        "suite": suite_name,
        "query_count": len(query_cases),
        "repeats": repeats,
        "duration_seconds": duration,
        "total_runs": len(rows),
        "weight_summary": weight_summary,
        "best_by_score": best_by_score,
        "best_by_relaxed_hit1": best_by_relaxed_hit1,
        "rows": rows,
        "queries": [
            {
                "query_type": q.query_type,
                "query_text": q.text,
                "strict_targets": q.strict_targets,
                "relaxed_targets": q.relaxed_targets,
            }
            for q in query_cases
        ],
    }


# ───────────────────── Report ─────────────────────

def _weight_table(weight_summary: List[Dict[str, Any]]) -> str:
    lines = [
        "| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 | Relaxed@1 | Relaxed@3 | Relaxed MRR@5 |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in weight_summary:
        lines.append(
            "| {w_s:.1f} | {w_k:.1f} | {runs} | {avg_top1_score:.4f} | {avg_top1_distance:.4f} | {strict_hit@1:.4f} | {strict_hit@3:.4f} | {strict_mrr@5:.4f} | {relaxed_hit@1:.4f} | {relaxed_hit@3:.4f} | {relaxed_mrr@5:.4f} |".format(
                **r
            )
        )
    return "\n".join(lines)


def _suite_section(suite: Dict[str, Any]) -> str:
    best_score = suite.get("best_by_score", {})
    best_hit = suite.get("best_by_relaxed_hit1", {})

    lines: List[str] = []
    lines.append(f"## {suite['suite']} Suite")
    lines.append(f"- Queries: {suite['query_count']}")
    lines.append(f"- Repeats: {suite['repeats']}")
    lines.append(f"- Total runs: {suite['total_runs']}")
    lines.append(f"- Duration: {suite['duration_seconds']:.2f}s")
    if best_score:
        lines.append(
            f"- Best by Avg Score: wS={best_score['w_s']:.1f}, wK={best_score['w_k']:.1f}, score={best_score['avg_top1_score']:.4f}"
        )
    if best_hit:
        lines.append(
            f"- Best by Relaxed Hit@1: wS={best_hit['w_s']:.1f}, wK={best_hit['w_k']:.1f}, hit@1={best_hit['relaxed_hit@1']:.4f}"
        )
    lines.append("")
    lines.append(_weight_table(suite["weight_summary"]))
    lines.append("")
    return "\n".join(lines)


def write_report(report_path: Path, suites: List[Dict[str, Any]]) -> None:
    lines: List[str] = []
    lines.append("# Search BE Benchmark — MultiK")
    lines.append("")
    lines.append("## Metrics")
    lines.append("- Ranking quality: Hit@1, Hit@3, MRR@5 (strict and relaxed target sets)")
    lines.append("- Retrieval score: average top1 score and distance")
    lines.append("- Weight sweep: (wS, wK) from (1,0) to (0,1)")
    lines.append("")

    for suite in suites:
        lines.append(_suite_section(suite))

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines), encoding="utf-8")


# ───────────────────── CLI ─────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run benchmark suites for Search BE")
    parser.add_argument("--config", default="", help="Optional config JSON")
    parser.add_argument(
        "--database-path",
        default=str(Path("Unity CLI", "VFXData", "MultiK")),
        help="Path to MultiK folder or Stage2 database JSON (relative to repo root)",
    )
    parser.add_argument("--provider", default="", help="LLM provider")
    parser.add_argument("--model", default="", help="LLM model")
    parser.add_argument("--timeout-seconds", type=int, default=-1)
    parser.add_argument("--max-retries", type=int, default=-1)
    parser.add_argument("--google-api-key", default="")
    parser.add_argument("--repeats", type=int, default=1, help="Repeats per query-weight pair")
    parser.add_argument(
        "--suite-mode",
        choices=["all", "full"],
        default="all",
        help="all (baseline+extended+noisy) or full (one query per effect by ID)",
    )
    parser.add_argument(
        "--output-report",
        default="Search BE/benchmark_artifacts/benchmark_multik_report.md",
    )
    parser.add_argument(
        "--output-raw",
        default="Search BE/benchmark_artifacts/benchmark_multik_raw.json",
    )
    return parser


def run_from_namespace(args: argparse.Namespace) -> None:
    cfg: Dict[str, Any] = {}
    paths_cfg: Dict[str, Any] = {}
    search_cfg: Dict[str, Any] = {}
    if str(args.config).strip():
        cfg = load_config(args.config)
        paths_cfg = cfg.get("paths", {})
        search_cfg = cfg.get("search", {})

    database_path = resolve_repo_path(
        args.database_path.strip() or paths_cfg.get("database_output", str(Path("Unity CLI", "VFXData", "MultiK")))
    )

    provider = (args.provider.strip() or str(search_cfg.get("provider", "google_ai_studio")).strip()).lower()
    model = args.model.strip() or str(search_cfg.get("model", "gemma-4-31b-it")).strip()

    timeout_seconds = int(args.timeout_seconds) if int(args.timeout_seconds) > 0 else int(search_cfg.get("timeout_seconds", 120))
    max_retries = int(args.max_retries) if int(args.max_retries) >= 0 else int(search_cfg.get("max_retries", 2))

    google_api_key = args.google_api_key.strip() or str(search_cfg.get("google_api_key", "")).strip() or load_google_api_key()

    if provider == "google_ai_studio" and not google_api_key:
        raise ValueError("Google provider selected but GOOGLE_API_KEY not found")

    from engine import VFXSearchEngine
    engine = VFXSearchEngine(str(database_path))
    print(f"[benchmark] Loaded {len(engine.database)} effects from {database_path}")

    suite_kwargs = dict(
        repeats=int(args.repeats),
        provider=provider,
        model=model,
        timeout_seconds=timeout_seconds,
        max_retries=max_retries,
        google_api_key=google_api_key,
        engine=engine,
    )

    suites: List[Dict[str, Any]] = []
    if args.suite_mode == "full":
        full_cases = _full_queries_from_database(engine)
        suites.append(_run_suite(suite_name=f"Full-{len(full_cases)}-By-ID", query_cases=full_cases, **suite_kwargs))
    else:
        suites.append(_run_suite(suite_name="Baseline-10", query_cases=_baseline_queries(), **suite_kwargs))
        suites.append(_run_suite(suite_name="Extended-10", query_cases=_extended_queries(), **suite_kwargs))
        suites.append(_run_suite(suite_name="Noisy-10", query_cases=_noisy_queries(), **suite_kwargs))

    report_path = resolve_repo_path(args.output_report)
    raw_path = resolve_repo_path(args.output_raw)

    write_report(report_path, suites)
    ensure_parent(raw_path)
    raw_path.write_text(json.dumps({"suites": suites}, ensure_ascii=True, indent=2), encoding="utf-8")

    print(f"\n[benchmark] Report: {report_path}")
    print(f"[benchmark] Raw: {raw_path}")
    for suite in suites:
        b = suite.get("best_by_score", {})
        if b:
            print(
                f"[benchmark] {suite['suite']} best => "
                f"wS={b['w_s']:.1f}, wK={b['w_k']:.1f}, score={b['avg_top1_score']:.4f}, "
                f"strict@1={b['strict_hit@1']:.2f}, relaxed@1={b['relaxed_hit@1']:.2f}"
            )


def main() -> None:
    args = build_parser().parse_args()
    run_from_namespace(args)


if __name__ == "__main__":
    main()
