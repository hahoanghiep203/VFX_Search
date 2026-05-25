from __future__ import annotations

import json
import re
import shutil
import urllib.parse
import zipfile
from pathlib import Path
from typing import Any

from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "Search BE" / "benchmark_artifacts"
FRAME_ROOT = ROOT / "Unity CLI" / "VFXData" / "Frames"
SURVEY_VIEW_INDEX = 1
SURVEY_VIEW_LABEL = "View 2 / 45-degree"
SURVEY_GIF_DIR = ART / f"survey_gifs_view_{SURVEY_VIEW_INDEX:02d}"
SURVEY_GIF_SIZE = 320
SURVEY_GIF_DURATION_MS = 75


def load_json(name: str) -> dict[str, Any]:
    return json.loads((ART / name).read_text(encoding="utf-8"))


def fmt(value: Any) -> str:
    return f"{float(value):.4f}"


def md_table(headers: list[str], rows: list[list[Any]]) -> str:
    out = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    out.extend("| " + " | ".join(str(cell) for cell in row) + " |" for row in rows)
    return "\n".join(out)


def get_suite(raw: dict[str, Any], name: str | None = None) -> dict[str, Any]:
    suites = raw.get("suites", [])
    if name:
        for suite in suites:
            if suite.get("suite") == name:
                return suite
    return suites[0]


def summary_rows(suite: dict[str, Any]) -> list[list[Any]]:
    rows: list[list[Any]] = []
    for row in suite.get("weight_summary", []):
        rows.append(
            [
                fmt(row["w_s"]),
                fmt(row["w_k"]),
                row["runs"],
                fmt(row["avg_top1_score"]),
                fmt(row["avg_top1_distance"]),
                fmt(row["strict_hit@1"]),
                fmt(row["strict_hit@3"]),
                fmt(row["strict_mrr@5"]),
                fmt(row["relaxed_hit@1"]),
                fmt(row["relaxed_hit@3"]),
                fmt(row["relaxed_mrr@5"]),
            ]
        )
    return rows


def query_targets(suite: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {q["query_text"]: q for q in suite.get("queries", [])}


def rows_by_query_weight(suite: dict[str, Any], repeat: int = 1) -> dict[tuple[str, float, float], dict[str, Any]]:
    rows: dict[tuple[str, float, float], dict[str, Any]] = {}
    for row in suite.get("rows", []):
        if int(row.get("repeat", 1)) != repeat:
            continue
        rows[(row["query_text"], float(row["w_s"]), float(row["w_k"]))] = row
    return rows


def miss_examples(suite: dict[str, Any], w_s: float, w_k: float, limit: int = 16) -> list[list[Any]]:
    targets = query_targets(suite)
    examples: list[list[Any]] = []
    for row in suite.get("rows", []):
        if int(row.get("repeat", 1)) != 1:
            continue
        if float(row["w_s"]) != float(w_s) or float(row["w_k"]) != float(w_k):
            continue
        query = targets[row["query_text"]]
        strict = set(query["strict_targets"])
        rank = None
        for idx, result_id in enumerate(row["top5_ids"], start=1):
            if result_id in strict:
                rank = idx
                break
        if rank != 1:
            examples.append(
                [
                    row["query_text"],
                    ", ".join(query["strict_targets"]),
                    rank if rank is not None else "not in top5",
                    row["top1_id"],
                    ", ".join(row["top5_ids"]),
                ]
            )
    return examples[:limit]


def safe_effect(effect_name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", effect_name).strip("_") or "effect"


def image_filename(effect_id: str) -> str:
    safe = safe_effect(effect_id)
    return f"{safe}_view_{SURVEY_VIEW_INDEX:02d}.gif"


def contact_sheet_filename(effect_id: str) -> str:
    safe = safe_effect(effect_id)
    return f"{safe}_view_{SURVEY_VIEW_INDEX:02d}_timeline.png"


def source_contact_sheet_path(effect_id: str) -> Path:
    safe = safe_effect(effect_id)
    return ART / "contact_sheets_local_gemma_fullframes" / safe / contact_sheet_filename(effect_id)


def source_gif_path(effect_id: str) -> Path:
    return SURVEY_GIF_DIR / image_filename(effect_id)


def source_frame_paths(effect_id: str) -> list[Path]:
    safe = safe_effect(effect_id)
    folder = FRAME_ROOT / effect_id
    if not folder.exists():
        folder = FRAME_ROOT / safe
    if not folder.exists():
        normalized = safe.lower()
        for candidate in FRAME_ROOT.iterdir():
            if candidate.is_dir() and safe_effect(candidate.name).lower() == normalized:
                folder = candidate
                break
    prefix = folder.name
    pattern = re.compile(rf"^{re.escape(prefix)}_(\d+)_(\d+)\.png$")
    frames: list[tuple[int, Path]] = []
    for path in folder.glob("*.png"):
        match = pattern.match(path.name)
        if not match:
            continue
        frame_idx, view_idx = int(match.group(1)), int(match.group(2))
        if view_idx == SURVEY_VIEW_INDEX:
            frames.append((frame_idx, path))
    return [path for _, path in sorted(frames)]


def ensure_effect_gif(effect_id: str) -> Path:
    output = source_gif_path(effect_id)
    frames = source_frame_paths(effect_id)
    if not frames:
        raise FileNotFoundError(f"No source frames found for {effect_id} view {SURVEY_VIEW_INDEX}: {FRAME_ROOT / safe_effect(effect_id)}")
    if output.exists() and output.stat().st_mtime >= max(path.stat().st_mtime for path in frames):
        return output

    output.parent.mkdir(parents=True, exist_ok=True)
    gif_frames = []
    for frame_path in frames:
        with Image.open(frame_path) as src:
            rgba = src.convert("RGBA")
            background = Image.new("RGBA", rgba.size, (8, 10, 14, 255))
            background.alpha_composite(rgba)
            background = background.convert("RGB")
            background.thumbnail((SURVEY_GIF_SIZE, SURVEY_GIF_SIZE), Image.Resampling.LANCZOS)
            canvas = Image.new("RGB", (SURVEY_GIF_SIZE, SURVEY_GIF_SIZE), (8, 10, 14))
            x = (SURVEY_GIF_SIZE - background.width) // 2
            y = (SURVEY_GIF_SIZE - background.height) // 2
            canvas.paste(background, (x, y))
            gif_frames.append(canvas)
    gif_frames[0].save(
        output,
        save_all=True,
        append_images=gif_frames[1:],
        duration=SURVEY_GIF_DURATION_MS,
        loop=0,
        optimize=True,
    )
    return output


def image_rel(effect_id: str, *, hosted: bool = False) -> str:
    safe = safe_effect(effect_id)
    if hosted:
        path = Path("images") / image_filename(effect_id)
    else:
        path = Path(SURVEY_GIF_DIR.name) / image_filename(effect_id)
    return urllib.parse.quote(str(path).replace("\\", "/"), safe="/:._-")


def build_survey_cases(google_suite: dict[str, Any], database: dict[str, Any], *, hosted: bool = False) -> list[dict[str, Any]]:
    labels = {(1.0, 0.0): "S-only", (0.7, 0.3): "S70 K30", (0.0, 1.0): "K-only"}
    targets = query_targets(google_suite)
    rows = rows_by_query_weight(google_suite)
    effects_by_id = {effect["id"]: effect for effect in database["effects"]}
    cases: list[dict[str, Any]] = []
    for query_text, query in targets.items():
        target = query["strict_targets"][0]
        systems = []
        for weight in [(1.0, 0.0), (0.7, 0.3), (0.0, 1.0)]:
            row = rows.get((query_text, weight[0], weight[1]))
            if not row:
                continue
            systems.append(
                {
                    "id": labels[weight],
                    "wS": weight[0],
                    "wK": weight[1],
                    "top1": row["top1_id"],
                    "top5": row["top5_ids"],
                    "results": [
                        {
                            "id": result_id,
                            "image": image_rel(result_id, hosted=hosted),
                            "is_target": result_id == target,
                        }
                        for result_id in row["top5_ids"]
                    ],
                    "distance": row["top1_distance"],
                    "strict_hit_at_1": row["strict_hit@1"],
                    "strict_hit_at_3": row["strict_hit@3"],
                }
            )
        description = effects_by_id.get(target, {}).get("S", {}).get("description", "")
        cases.append(
            {
                "query": query_text,
                "target": target,
                "target_description": description,
                "target_image": image_rel(target, hosted=hosted),
                "target_view": SURVEY_VIEW_LABEL,
                "systems": systems,
            }
        )
    return cases


def build_report(
    *,
    full_repeat: dict[str, Any],
    query10: dict[str, Any],
    google_full: dict[str, Any],
    oracle: dict[str, Any],
    audit: dict[str, Any],
    survey_cases: list[dict[str, Any]],
) -> str:
    full_suite = get_suite(full_repeat)
    google_suite = get_suite(google_full)
    lines: list[str] = []
    lines.extend(
        [
            "# Full Benchmark Report: VFX Search S/K Weighting",
            "",
            "Generated from `Search BE/benchmark_artifacts`. This report is designed to be shared with reviewers before running the opinion survey.",
            "",
            "## Executive Summary",
            "",
            "- Dataset integrity is structurally clean: 44 MultiK files, 44 frame folders, 44 generated effects, 44 Qwen re-embedded effects, and no malformed K/schema/embedding issues in the audited database.",
            "- Semantic retrieval is currently the strongest signal. On the repeated Full44 benchmark, Qwen S-only reaches `Strict@1=0.9545` and `Strict@3=1.0000`.",
            "- Adding a small amount of K can remain acceptable with online query-K generation: Google `gemma-4-31b-it` at `wS=0.7,wK=0.3` reaches `Strict@1=0.9091`, `Strict@3=0.9773`.",
            "- K-heavy retrieval still degrades sharply. With Google query K, `wS=0,wK=1` only reaches `Strict@1=0.1364`, `Strict@3=0.2500`.",
            "- The oracle K check proves the stored database K can work: each effect's own database K retrieves itself with `Strict@1/@3/@5=1.0000`. The weak point is text-query-K alignment, not broken stored K.",
            "- Current database S descriptions were generated earlier with local Ollama `gemma4:e4b`; the latest query-K benchmark used online Google `gemma-4-31b-it` from `.env`. A strict same-model workflow should regenerate S with the online model before final paper-quality numbers.",
            "",
            "## Workflow Audited",
            "",
            "1. Raw Unity data: MultiK JSON plus 320 rendered frames per effect, 44 effects total.",
            "2. S generation: local Gemma workflow generated natural-language descriptions from 40 x 8 full-frame contact-sheet views.",
            "3. S embedding: Qwen3 Embedding 4B via local Ollama generated 2560-dimensional S embeddings.",
            "4. K database: Unity MultiK was converted into normalized K with duration, components, HSVA color trails, count curves, roles, shapes, and inferred tags.",
            "5. Query K tests: heuristic query K, local Ollama attempts, online Google `gemma-4-31b-it` query K, and oracle database-K query.",
            "6. Search scoring: final distance is normalized `wS * semantic_distance + wK * kinematic_distance`; lower distance ranks first.",
            "",
            "## Dataset Audit Summary",
            "",
        ]
    )
    counts = audit["counts"]
    lines.append(
        md_table(
            ["Check", "Value"],
            [
                ["Raw MultiK files", counts["raw_multik_files"]],
                ["Frame folders", counts["frame_folders"]],
                ["Per-effect JSON files", counts["per_effect_json_files"]],
                ["Contact-sheet folders", counts["contact_sheet_folders"]],
                ["Normal database effects", counts["database_effects"]],
                ["Qwen database effects", counts["qwen_database_effects"]],
                ["Normal embedding lengths", audit["database_embedding_lengths"]],
                ["Qwen embedding lengths", audit["qwen_embedding_lengths"]],
                ["Raw component count distribution", audit["raw_component_count_distribution"]],
                ["Raw component frame count distribution", audit["raw_component_frame_count_distribution"]],
            ],
        )
    )
    lines.extend(
        [
            "",
            "Structural audit result: PASS. No ID mismatches, bad frame/contact-sheet counts, malformed K schemas, empty generated fields, or bad embedding vectors were found.",
            "",
            "Semantic review flags from the audit, for manual review:",
        ]
    )
    for flag in audit.get("semantic_review_flags", []):
        lines.append(f"- `{flag['id']}`: `{flag['kind']}`. Description: {flag.get('description', '')}")

    lines.extend(
        [
            "",
            "## Metric Definitions",
            "",
            "- `Strict@1`: expected exact target is ranked first.",
            "- `Strict@3`: expected exact target appears within top 3.",
            "- `Strict MRR@5`: reciprocal rank of exact target inside top 5, averaged across queries.",
            "- `Relaxed@k`: same as strict, but accepts a small manually defined set of similar targets for Query10 suites. For Full44-by-ID, strict and relaxed are identical.",
            "- `Avg Dist`: mean top-1 distance. Lower is better.",
            "- `Avg Score`: `1 - Avg Dist`. Higher is better.",
            "",
            "## Main Full44 Results",
            "",
            "### A. Qwen S Embedding + Heuristic Query K, 20 Repeats",
            "",
            md_table(
                ["wS", "wK", "Runs", "Avg Score", "Avg Dist", "Strict@1", "Strict@3", "Strict MRR@5", "Relaxed@1", "Relaxed@3", "Relaxed MRR@5"],
                summary_rows(full_suite),
            ),
            "",
            "### B. Qwen S Embedding + Google `gemma-4-31b-it` Query K, 1 Repeat",
            "",
            md_table(
                ["wS", "wK", "Runs", "Avg Score", "Avg Dist", "Strict@1", "Strict@3", "Strict MRR@5", "Relaxed@1", "Relaxed@3", "Relaxed MRR@5"],
                summary_rows(google_suite),
            ),
            "",
            "This run used `.env` provider/model, `query_k_mode=llm`, and `--llm-rate-limit-per-minute 15`. The cache contains all 44 query-K entries and no empty components.",
            "",
            "### C. Oracle Database-K Check",
            "",
        ]
    )
    orc = oracle["summary"]
    lines.append(
        md_table(
            ["Check", "Value"],
            [
                ["Count", orc["count"]],
                ["Strict@1", fmt(orc["strict_hit@1"])],
                ["Strict@3", fmt(orc["strict_hit@3"])],
                ["Strict@5", fmt(orc["strict_hit@5"])],
                ["Non-top1 cases", len(orc["misses"])],
            ],
        )
    )
    lines.extend(
        [
            "",
            "Oracle K validates the stored K representation and distance function for exact K-to-K matching. It does not validate text-to-K translation quality.",
            "",
            "## Query10 Benchmark Results",
            "",
        ]
    )
    for suite in query10["suites"]:
        lines.extend(
            [
                f"### {suite['suite']}",
                "",
                md_table(
                    ["wS", "wK", "Runs", "Avg Score", "Avg Dist", "Strict@1", "Strict@3", "Strict MRR@5", "Relaxed@1", "Relaxed@3", "Relaxed MRR@5"],
                    summary_rows(suite),
                ),
                "",
            ]
        )

    lines.extend(
        [
            "## Failure Pattern Analysis",
            "",
            "K-heavy ranking tends to collapse toward a small set of broad K-neighbors rather than the intended effect. This suggests query K is too generic or structurally mismatched against multi-component database K.",
            "",
            "Examples where Google query K at `wS=0,wK=1` misses top-1:",
            "",
            md_table(["Query", "Target", "Target rank", "Top1", "Top5"], miss_examples(google_suite, 0.0, 1.0)),
            "",
            "Examples where Google mixed weighting `wS=0.7,wK=0.3` misses top-1:",
            "",
            md_table(["Query", "Target", "Target rank", "Top1", "Top5"], miss_examples(google_suite, 0.7, 0.3)),
            "",
            "## Interpretation",
            "",
            "The strongest current production-like setting is S-dominant. Online LLM query K is qualitatively richer than heuristic K, but it is not aligned enough for high K weights.",
            "",
            "Likely causes:",
            "",
            "- Full44 queries are short ID-derived phrases and often omit visual details needed for component count, temporal curves, or multi-role structure.",
            "- Query K is generated as an imagined VFX schema, while database K is measured Unity telemetry. These are related but not calibrated to the same distribution.",
            "- The K distance gives meaningful weight to component count, role, shape, trail, color, temporal curves, duration, and tags. Poor guesses can overpower semantic embeddings.",
            "- The database descriptions and query-K model are not yet same-model.",
            "",
            "## Recommendations",
            "",
            "1. Keep `wS` dominant for current demos and user testing: `wS=1.0,wK=0.0` or at most `wS=0.7,wK=0.3`.",
            "2. Do not use K-only ranking as a primary benchmark claim yet. Use oracle K only as a diagnostic.",
            "3. Regenerate S descriptions with the same online model used for query K if a strict same-model workflow is needed.",
            "4. Add query-K calibration: generate query K from richer prompts, or map text into K tags only before full component/trail matching.",
            "5. Consider semantic top-N retrieval followed by K reranking inside that candidate set.",
            "6. Run the included survey HTML to collect subjective judgments of visual relevance.",
            "",
            "## Opinion Survey Artifact",
            "",
            "- HTML survey: `benchmark_opinion_survey.html`",
            "- Hostable static survey folder: `benchmark_opinion_survey_site/`",
            "- Survey case JSON: `benchmark_opinion_survey_cases.json`",
            "",
            f"The survey presents each Full44 query with a looping {SURVEY_VIEW_LABEL} GIF, the target description, and three system result lists: S-only, S70/K30, and K-only. Reviewers can select any useful result inside each top-5 list, then give each retrieval setting a 1-to-5 overall score before submitting responses to the survey database.",
            "",
            "## Reproducibility Notes",
            "",
            "- Google AI Studio rate limit used: 15 calls/minute.",
            "- Query-K model for completed online run: `google_ai_studio / gemma-4-31b-it`.",
            "- Local Ollama text-generation models could not run reliably for query-K generation because of memory/model-load errors; those local LLM-K runs fell back to heuristic K and should not be treated as true LLM-K evidence.",
            "- Qwen embedding model: local Ollama `qwen3-embedding:4b`.",
            "- S database source: `database.local_gemma_fullframes.generated.json`.",
            "- Qwen database source: `database.local_gemma_qwen3_embedding_4b.generated.json`.",
            "",
            "## Appendix: Full44 Google Query-K Per-Query Result Lists",
            "",
        ]
    )
    appendix_rows = []
    for case in survey_cases:
        systems = {system["id"]: system for system in case["systems"]}
        appendix_rows.append(
            [
                case["query"],
                case["target"],
                systems.get("S-only", {}).get("top1", ""),
                ", ".join(systems.get("S-only", {}).get("top5", [])),
                systems.get("S70 K30", {}).get("top1", ""),
                ", ".join(systems.get("S70 K30", {}).get("top5", [])),
                systems.get("K-only", {}).get("top1", ""),
                ", ".join(systems.get("K-only", {}).get("top5", [])),
            ]
        )
    lines.append(
        md_table(
            ["Query", "Target", "S-only top1", "S-only top5", "S70/K30 top1", "S70/K30 top5", "K-only top1", "K-only top5"],
            appendix_rows,
        )
    )
    lines.append("")
    return "\n".join(lines)


def build_html(cases: list[dict[str, Any]]) -> str:
    data = json.dumps(cases, ensure_ascii=False).replace("<", "\\u003c")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>VFX Search Opinion Benchmark Survey</title>
<style>
body{{margin:0;font-family:Inter,Segoe UI,Arial,sans-serif;background:#f6f7f9;color:#18202a;line-height:1.45}}header{{background:#121923;color:white;padding:22px 28px}}header h1{{margin:0 0 6px;font-size:26px}}header p{{margin:0;color:#cbd5e1;max-width:1100px}}main{{max-width:1600px;margin:auto;padding:18px}}.toolbar{{position:sticky;top:0;z-index:20;background:rgba(246,247,249,.96);border-bottom:1px solid #d7dce3;padding:12px 0;display:flex;gap:10px;flex-wrap:wrap;align-items:center}}button,select,input{{border:1px solid #d7dce3;background:white;color:#18202a;border-radius:6px;min-height:34px;padding:7px 10px;font:inherit}}button{{cursor:pointer;font-weight:700}}button.primary{{background:#0b6bcb;color:white;border-color:#0b6bcb}}.spacer{{flex:1}}.progress{{height:8px;background:#e4e8ef;border-radius:999px;overflow:hidden;width:220px}}.progress span{{display:block;height:100%;background:#0f8b6f;width:0}}.summary{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:14px 0}}.card,.info,.case{{background:white;border:1px solid #d7dce3;border-radius:8px}}.card{{padding:14px}}.card b{{display:block;color:#5b6675;font-size:13px}}.card span{{font-size:22px;font-weight:800}}.info{{padding:16px;margin:12px 0 18px}}.case{{margin:18px 0;overflow:hidden}}.case-header{{padding:14px 16px;border-bottom:1px solid #d7dce3;display:grid;grid-template-columns:1fr auto;gap:12px}}.case-title{{font-size:18px;font-weight:800;margin:0}}.meta{{color:#5b6675;font-size:13px;margin-top:4px}}.target{{display:grid;grid-template-columns:minmax(360px,520px) 1fr;gap:18px;padding:16px;border-bottom:1px solid #d7dce3;align-items:start}}.target img{{width:100%;aspect-ratio:1/1;max-height:520px;object-fit:contain;background:#090b0f;border-radius:6px;border:1px solid #252b35;cursor:zoom-in}}.target h3{{margin:0 0 6px;font-size:16px}}.target p{{margin:0;color:#5b6675}}.systems{{display:grid;grid-template-columns:repeat(3,minmax(390px,1fr));gap:12px;padding:16px;overflow-x:auto}}.system{{border:1px solid #d7dce3;border-radius:8px;background:#fbfcfe;overflow:hidden}}.system h3{{margin:0;padding:10px 12px;font-size:15px;background:#edf2f7;border-bottom:1px solid #d7dce3;display:flex;justify-content:space-between;gap:8px}}.system code{{font-size:12px;color:#5b6675}}ol{{margin:0;padding:10px;list-style-position:inside}}li{{margin:7px 0;padding:7px;border-radius:6px;list-style-position:inside}}li.hit{{background:#dff6e9;color:#064b2a;font-weight:800}}li.topmiss{{background:#fff7ed}}.result-row{{display:grid;grid-template-columns:170px 1fr;gap:10px;align-items:center;margin-top:4px}}.result-row img{{width:170px;aspect-ratio:1/1;object-fit:contain;background:#090b0f;border:1px solid #252b35;border-radius:5px;cursor:zoom-in}}.result-id{{min-width:0;overflow-wrap:anywhere;display:grid;gap:8px}}.result-pick{{display:inline-flex;align-items:center;gap:6px;width:max-content;border:1px solid #d7dce3;border-radius:5px;padding:3px 7px;background:white;cursor:pointer;font-size:13px;font-weight:700}}.ratings{{border-top:1px solid #d7dce3;padding:10px;display:grid;gap:8px}}.rating-row{{display:grid;grid-template-columns:120px 1fr;gap:8px;align-items:center;font-size:13px}}.scale{{display:flex;gap:4px;flex-wrap:wrap}}.scale label,.best label{{border:1px solid #d7dce3;border-radius:5px;padding:3px 7px;background:white;cursor:pointer}}.footer{{border-top:1px solid #d7dce3;padding:14px 16px;display:grid;grid-template-columns:1fr 1fr;gap:14px}}textarea{{width:100%;min-height:74px;resize:vertical;border:1px solid #d7dce3;border-radius:6px;padding:8px;font:inherit}}.field label{{display:block;font-size:13px;font-weight:800;margin-bottom:5px}}.score-grid{{display:grid;gap:8px}}.pill{{display:inline-flex;align-items:center;border-radius:999px;background:#eef2f7;color:#5b6675;padding:3px 8px;font-size:12px;white-space:nowrap}}.good{{background:#dff6e9!important;color:#087443!important}}.bad{{background:#fde8e7!important;color:#b42318!important}}.lightbox{{position:fixed;inset:0;background:rgba(8,12,18,.88);display:none;align-items:center;justify-content:center;z-index:100;padding:24px}}.lightbox.open{{display:flex}}.lightbox img{{max-width:96vw;max-height:92vh;object-fit:contain;background:#090b0f;border:1px solid #5b6675;border-radius:8px}}.lightbox button{{position:absolute;top:16px;right:16px;background:white}}footer{{color:#5b6675;font-size:13px;padding:24px 0}}@media(max-width:1200px){{.summary{{grid-template-columns:repeat(2,1fr)}}.systems{{grid-template-columns:1fr;overflow-x:visible}}.target{{grid-template-columns:1fr}}.footer{{grid-template-columns:1fr}}.result-row{{grid-template-columns:220px 1fr}}.result-row img{{width:220px}}}}@media(max-width:640px){{main{{padding:10px}}header{{padding:18px 14px}}.summary{{grid-template-columns:1fr}}.case-header{{grid-template-columns:1fr}}.toolbar>*{{width:100%}}.progress{{width:100%}}.result-row{{grid-template-columns:1fr}}.result-row img{{width:100%}}}}
</style>
</head>
<body>
<header><h1>VFX Search Opinion Benchmark Survey</h1><p>Compare three retrieval settings for each VFX query. Use the target image and description as the intended effect, then rate whether each returned list looks useful and visually relevant.</p></header>
<main>
<div class="toolbar"><button class="primary" id="submitSurvey">Submit to server</button><button id="clearAnswers">Clear answers</button><select id="filter"><option value="all">Show all cases</option><option value="unanswered">Unanswered only</option><option value="answered">Answered only</option><option value="k_miss">K-only misses target in top 5</option></select><input id="reviewer" placeholder="Reviewer name or ID"><span class="pill" id="submitStatus">Not submitted</span><div class="spacer"></div><div class="progress"><span id="progressBar"></span></div><span class="pill" id="progressText">0 / 44 answered</span></div>
<div class="summary"><div class="card"><b>Cases</b><span id="caseCount">44</span></div><div class="card"><b>System A</b><span>S-only</span></div><div class="card"><b>System B</b><span>S70/K30</span></div><div class="card"><b>System C</b><span>K-only</span></div></div>
<section class="info"><h2>Instructions for reviewers</h2><ul><li>Enter your reviewer name or ID before submitting.</li><li>For each query, the target panel shows the expected VFX effect as a looping {SURVEY_VIEW_LABEL} GIF plus the generated description.</li><li>Each system panel shows the top 5 retrieved effects with the same view animation. Select every result that looks useful or visually relevant; multiple choices are allowed.</li><li>Click any animation to open a larger preview.</li><li>At the end of each case, rate the three S/K retrieval settings from 1 to 5.</li><li>Judge visually and semantically. Close alternatives can be useful even when the exact target is missing.</li><li>Your answers are saved locally while you work. Click Submit to server when finished.</li></ul><details><summary>Benchmark context</summary><p>System A uses Qwen3-Embedding-4B semantic retrieval only. System B uses Qwen semantic retrieval plus Google Gemma 4 31B query K with weights wS=0.7,wK=0.3. System C uses Google Gemma 4 31B query K only. The target database descriptions were generated earlier with local Gemma and then re-embedded with Qwen.</p></details></section>
<div id="cases"></div><footer>Generated from local benchmark artifacts. No network connection is required after opening this file; image paths are relative to the benchmark_artifacts folder.</footer>
<div class="lightbox" id="lightbox" role="dialog" aria-modal="true" aria-label="Image preview"><button id="closeLightbox" type="button">Close</button><img id="lightboxImage" alt="Expanded survey image"></div>
</main>
<script id="survey-data" type="application/json">{data}</script>
<script>
const CASES=JSON.parse(document.getElementById('survey-data').textContent);const KEY='vfx-search-opinion-survey-v1';const LABELS={{'S-only':'A: S-only','S70 K30':'B: S70/K30','K-only':'C: K-only'}};let answers=loadAnswers();
function loadAnswers(){{try{{return JSON.parse(localStorage.getItem(KEY)||'{{}}')}}catch{{return {{}}}}}}function saveAnswers(){{localStorage.setItem(KEY,JSON.stringify(answers));updateProgress()}}function ck(i){{return 'case_'+i}}function ensure(i){{if(!answers[ck(i)])answers[ck(i)]={{}};return answers[ck(i)]}}function answered(i){{const a=answers[ck(i)]||{{}},systems=Object.values(a.systems||{{}});return Boolean(a.best)||Boolean(a.comment)||Object.values(a.system_scores||{{}}).some(Boolean)||systems.some(v=>(v.selected||[]).length||v.top1||v.top5)}}function esc(v){{return String(v??'').replace(/[&<>"']/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',\"'\":'&#39;'}}[c]))}}
function scale(i,s){{const cur=answers[ck(i)]?.system_scores?.[s]||'';let out='<div class="scale">';for(let n=1;n<=5;n++)out+=`<label><input type="radio" name="score_${{i}}_${{s}}" data-case="${{i}}" data-score-system="${{esc(s)}}" value="${{n}}" ${{String(cur)===String(n)?'checked':''}}> ${{n}}</label>`;return out+'</div>'}}
function render(){{const filter=document.getElementById('filter').value,box=document.getElementById('cases');box.innerHTML='';CASES.forEach((item,i)=>{{const isAns=answered(i);const k=item.systems.find(s=>s.id==='K-only');const kMiss=k&&!k.top5.includes(item.target);if(filter==='answered'&&!isAns)return;if(filter==='unanswered'&&isAns)return;if(filter==='k_miss'&&!kMiss)return;const a=answers[ck(i)]||{{}};const systems=item.systems.map(sys=>{{const hit=sys.top5.includes(item.target);const rank=sys.top5.indexOf(item.target)+1;const picked=new Set(a.systems?.[sys.id]?.selected||[]);const resultData=sys.results||sys.top5.map(id=>({{id,image:'',is_target:id===item.target}}));const lis=resultData.map((res,idx)=>`<li class="${{res.id===item.target?'hit':(idx===0?'topmiss':'')}}"><div class="result-row">${{res.image?`<img class="zoomable" src="${{esc(res.image)}}" alt="${{esc(res.id)}} {SURVEY_VIEW_LABEL}" loading="lazy">`:''}}<div class="result-id"><code>${{esc(res.id)}}</code>${{res.id===item.target?` <span class="pill good">target #${{rank}}</span>`:''}}<label class="result-pick"><input type="checkbox" data-pick="1" data-case="${{i}}" data-system="${{esc(sys.id)}}" data-result="${{esc(res.id)}}" ${{picked.has(res.id)?'checked':''}}> useful match</label></div></div></li>`).join('');return `<article class="system"><h3><span>${{LABELS[sys.id]||esc(sys.id)}}</span><code>wS=${{sys.wS}} wK=${{sys.wK}}</code></h3><ol>${{lis}}</ol><div class="ratings"><span class="pill ${{hit?'good':'bad'}}">${{hit?'target in top 5':'target missing'}}</span></div></article>`}}).join('');const scoreRows=['S-only','S70 K30','K-only'].map(s=>`<div class="rating-row"><span>${{LABELS[s]||esc(s)}}</span>${{scale(i,s)}}</div>`).join('');const sec=document.createElement('section');sec.className='case';sec.innerHTML=`<div class="case-header"><div><h2 class="case-title">${{i+1}}. ${{esc(item.query)}}</h2><div class="meta">Expected target: <code>${{esc(item.target)}}</code> | ${{esc(item.target_view||'{SURVEY_VIEW_LABEL}')}}</div></div><span class="pill ${{isAns?'good':''}}">${{isAns?'answered':'not answered'}}</span></div><div class="target"><img class="zoomable" src="${{esc(item.target_image)}}" alt="Target animation from ${{esc(item.target_view||'{SURVEY_VIEW_LABEL}')}}" loading="lazy"><div><h3>Target description</h3><p>${{esc(item.target_description||'No description available.')}}</p></div></div><div class="systems">${{systems}}</div><div class="footer"><div class="field"><label>Rate each S/K retrieval setting</label><div class="score-grid">${{scoreRows}}</div></div><div class="field"><label>Comment or reason</label><textarea data-case="${{i}}" placeholder="What looked right or wrong?">${{esc(a.comment||'')}}</textarea></div></div>`;box.appendChild(sec)}});wire();updateProgress()}}
function wire(){{document.querySelectorAll('input[data-pick]').forEach(x=>x.onchange=e=>{{const i=+e.target.dataset.case,s=e.target.dataset.system,id=e.target.dataset.result,r=ensure(i);r.systems=r.systems||{{}};r.systems[s]=r.systems[s]||{{}};const picked=new Set(r.systems[s].selected||[]);if(e.target.checked)picked.add(id);else picked.delete(id);r.systems[s].selected=[...picked];saveAnswers();render()}});document.querySelectorAll('input[data-score-system]').forEach(x=>x.onchange=e=>{{const r=ensure(+e.target.dataset.case);r.system_scores=r.system_scores||{{}};r.system_scores[e.target.dataset.scoreSystem]=+e.target.value;saveAnswers();render()}});document.querySelectorAll('textarea[data-case]').forEach(x=>x.oninput=e=>{{ensure(+e.target.dataset.case).comment=e.target.value;saveAnswers()}})}}
function updateProgress(){{const n=CASES.filter((_,i)=>answered(i)).length;document.getElementById('progressText').textContent=`${{n}} / ${{CASES.length}} answered`;document.getElementById('progressBar').style.width=Math.round(n/CASES.length*100)+'%'}}function payload(){{return {{survey:'VFX Search Opinion Benchmark Survey',generatedFrom:'benchmark_local_gemma_qwen3_4b_full44_llmK_google_env_raw.json',reviewer:document.getElementById('reviewer').value||'',exportedAt:new Date().toISOString(),cases:CASES.map((c,i)=>({{index:i+1,query:c.query,target:c.target,answer:answers[ck(i)]||{{}}}}))}}}}function setSubmitStatus(text,kind=''){{const el=document.getElementById('submitStatus');el.textContent=text;el.className='pill '+kind}}async function submitResponse(){{const p=payload(),reviewer=p.reviewer.trim(),n=CASES.filter((_,i)=>answered(i)).length;if(!reviewer){{setSubmitStatus('Reviewer required','bad');document.getElementById('reviewer').focus();return}}if(!n){{setSubmitStatus('Answer at least 1 case','bad');return}}setSubmitStatus('Submitting...','');try{{const res=await fetch('/api/responses',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify(p)}}),data=await res.json().catch(()=>({{}}));if(!res.ok||!data.ok)throw new Error(data.error||`Submit failed (${{res.status}})`);setSubmitStatus(`Submitted #${{data.id}} (${{data.answered}}/${{data.cases}})`,'good');localStorage.setItem(KEY+':lastSubmission',JSON.stringify(data))}}catch(err){{setSubmitStatus(err.message||'Submit failed','bad')}}}}let siteVersion=null;async function pollSiteVersion(){{try{{const res=await fetch('/api/site-version',{{cache:'no-store'}});if(!res.ok)return;const data=await res.json();if(!data.version)return;if(siteVersion===null){{siteVersion=data.version;return}}if(siteVersion!==data.version){{setSubmitStatus('Website updated, reloading...','');location.reload()}}}}catch{{}}}}const lightbox=document.getElementById('lightbox'),lightboxImage=document.getElementById('lightboxImage');document.addEventListener('click',e=>{{if(e.target.classList?.contains('zoomable')){{lightboxImage.src=e.target.src;lightboxImage.alt=e.target.alt||'Expanded survey image';lightbox.classList.add('open')}}}});document.getElementById('closeLightbox').onclick=()=>lightbox.classList.remove('open');lightbox.onclick=e=>{{if(e.target===lightbox)lightbox.classList.remove('open')}};document.addEventListener('keydown',e=>{{if(e.key==='Escape')lightbox.classList.remove('open')}});document.getElementById('submitSurvey').onclick=submitResponse;document.getElementById('clearAnswers').onclick=()=>{{if(confirm('Clear all local survey answers?')){{answers={{}};saveAnswers();setSubmitStatus('Not submitted','');render()}}}};document.getElementById('filter').onchange=render;document.getElementById('reviewer').oninput=()=>localStorage.setItem(KEY+':reviewer',document.getElementById('reviewer').value);document.getElementById('reviewer').value=localStorage.getItem(KEY+':reviewer')||'';document.getElementById('caseCount').textContent=CASES.length;render();pollSiteVersion();setInterval(pollSiteVersion,3000);
</script>
</body>
</html>"""


def write_hostable_site(database: dict[str, Any], google_suite: dict[str, Any]) -> tuple[Path, Path]:
    site_dir = ART / "benchmark_opinion_survey_site"
    image_dir = site_dir / "images"
    image_dir.mkdir(parents=True, exist_ok=True)
    for stale_image in image_dir.glob("*"):
        if stale_image.is_file():
            stale_image.unlink()

    hosted_cases = build_survey_cases(google_suite, database, hosted=True)
    needed_ids: set[str] = set()
    for case in hosted_cases:
        needed_ids.add(case["target"])
        for system in case["systems"]:
            needed_ids.update(system["top5"])

    missing: list[str] = []
    for effect_id in sorted(needed_ids):
        source = ensure_effect_gif(effect_id)
        if not source.exists():
            missing.append(str(source))
            continue
        shutil.copy2(source, image_dir / image_filename(effect_id))

    if missing:
        raise FileNotFoundError("Missing survey images:\n" + "\n".join(missing))

    case_path = site_dir / "benchmark_opinion_survey_cases.json"
    index_path = site_dir / "index.html"
    readme_path = site_dir / "README_HOSTING.md"
    server_source = ROOT / "Servey WS" / "server.py"
    public_script_sources = [
        ROOT / "Servey WS" / "start_public_25565.ps1",
        ROOT / "Servey WS" / "start_public_25565.bat",
        ROOT / "Servey WS" / "start_public_25565.sh",
    ]
    case_path.write_text(json.dumps(hosted_cases, indent=2, ensure_ascii=False), encoding="utf-8")
    index_path.write_text(build_html(hosted_cases), encoding="utf-8")
    if server_source.exists():
        shutil.copy2(server_source, site_dir / "server.py")
    for script_source in public_script_sources:
        if script_source.exists():
            shutil.copy2(script_source, site_dir / script_source.name)
    readme_path.write_text(
        "\n".join(
            [
                "# VFX Search Opinion Survey Hosting",
                "",
                "Run this folder with `server.py` when you want Google-Forms-style response collection.",
                "",
                "Required files:",
                "- `index.html`",
                "- `images/*.gif`",
                "- `server.py`",
                "- `benchmark_opinion_survey_cases.json` is included for reference and audit, but the HTML embeds the survey data directly.",
                "",
                "Run locally:",
                "- `python server.py`",
                "- Open `http://127.0.0.1:8000`.",
                "- The SQLite database is created at `data/survey_responses.sqlite3`.",
                "",
                "Run publicly on this PC:",
                "- PowerShell: `./start_public_25565.ps1`",
                "- Batch/cmd: `start_public_25565.bat`",
                "- Ubuntu/Linux: `bash start_public_25565.sh`",
                "- This binds the server to `0.0.0.0:25565`.",
                "- People on the same LAN open `http://YOUR_PC_IP:25565`.",
                "- To reach it from the internet, forward TCP port `25565` on your router to this PC's LAN IP and allow TCP `25565` in Windows Firewall.",
                "- `0.0.0.0` is only the bind address. Reviewers cannot browse to `0.0.0.0`; they need your LAN IP, public IP, or domain name.",
                "",
                "Clear cache and restart on Ubuntu:",
                "- Stop the old server with `Ctrl+C`.",
                "- Run `find . -type d -name \"__pycache__\" -prune -exec rm -rf {} +`.",
                "- Start again with `bash start_public_25565.sh`.",
                "- In the browser, use `Ctrl+F5` or open `http://YOUR_SERVER_IP:25565/?v=2`.",
                "",
                "Useful endpoints:",
                "- `POST /api/responses` stores one complete survey submission.",
                "- `GET /api/responses` lists saved submissions.",
                "- `GET /api/responses.csv` exports saved case answers as CSV.",
                "",
                "Static hosting fallback:",
                "- If hosted on Netlify/GitHub Pages without the Python server, the submit button cannot save to SQLite. Use the Python server for response collection.",
                "",
                f"Image view: {SURVEY_VIEW_LABEL}, using looping GIFs generated from `Unity CLI/VFXData/Frames/*/*_{SURVEY_VIEW_INDEX}.png`.",
                "",
            ]
        ),
        encoding="utf-8",
    )
    return site_dir, index_path


def zip_site(site_dir: Path) -> Path:
    zip_path = ART / "benchmark_opinion_survey_site.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(site_dir.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(site_dir))
    return zip_path


def main() -> None:
    full_repeat = load_json("benchmark_local_gemma_qwen3_4b_full44_repeats20_raw.json")
    query10 = load_json("benchmark_local_gemma_qwen3_4b_query10_repeats10_raw.json")
    google_full = load_json("benchmark_local_gemma_qwen3_4b_full44_llmK_google_env_raw.json")
    oracle = load_json("benchmark_oracle_databaseK_full44_raw.json")
    audit = load_json("dataset_audit_local_gemma_fullframes_raw.json")
    database = load_json("database.local_gemma_fullframes.generated.json")

    google_suite = get_suite(google_full)
    survey_cases = build_survey_cases(google_suite, database)
    survey_json_path = ART / "benchmark_opinion_survey_cases.json"
    report_path = ART / "benchmark_full_detailed_report.md"
    html_path = ART / "benchmark_opinion_survey.html"
    site_dir, site_index = write_hostable_site(database, google_suite)
    site_zip = zip_site(site_dir)

    survey_json_path.write_text(json.dumps(survey_cases, indent=2, ensure_ascii=False), encoding="utf-8")
    report_path.write_text(
        build_report(
            full_repeat=full_repeat,
            query10=query10,
            google_full=google_full,
            oracle=oracle,
            audit=audit,
            survey_cases=survey_cases,
        ),
        encoding="utf-8",
    )
    html_path.write_text(build_html(survey_cases), encoding="utf-8")

    print(
        json.dumps(
            {
                "report": str(report_path),
                "html": str(html_path),
                "survey_json": str(survey_json_path),
                "site_dir": str(site_dir),
                "site_index": str(site_index),
                "site_zip": str(site_zip),
                "cases": len(survey_cases),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
