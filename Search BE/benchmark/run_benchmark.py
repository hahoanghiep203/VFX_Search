from __future__ import annotations

import argparse
from datetime import datetime
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

SEARCH_BE_DIR = Path(__file__).resolve().parents[1]
if str(SEARCH_BE_DIR) not in sys.path:
    sys.path.insert(0, str(SEARCH_BE_DIR))

try:
    from .benchmark_common import ensure_parent, load_search_be_env, resolve_repo_path
    from .benchmark_k_menu import build_parser as build_k_menu_parser
    from .benchmark_k_menu import run_from_namespace as run_k_menu_benchmark
    from .build_prompt_k_cases import build_parser as build_cases_parser
    from .build_prompt_k_cases import run_from_namespace as run_build_cases
    from .summarize_prompt_k_benchmarks import load_rows, write_report as write_summary_report
except ImportError:
    from benchmark_common import ensure_parent, load_search_be_env, resolve_repo_path
    from benchmark_k_menu import build_parser as build_k_menu_parser
    from benchmark_k_menu import run_from_namespace as run_k_menu_benchmark
    from build_prompt_k_cases import build_parser as build_cases_parser
    from build_prompt_k_cases import run_from_namespace as run_build_cases
    from summarize_prompt_k_benchmarks import load_rows, write_report as write_summary_report


DEFAULT_DATABASE = "Search BE/benchmark_artifacts/database.clean1004.cloud_gemma4_31b.generated.json"
DEFAULT_ARTIFACT_DIR = "Search BE/benchmark_artifacts"
DEFAULT_MULTIK_DIR = "Search BE/benchmark_artifacts/temp_multik_clean"
DEFAULT_FRAMES_DIR = "Unity CLI/VFXData/Frames"
DEFAULT_WEIGHTS = "0.7,0.3;0.5,0.5;0.3,0.7"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "One-command benchmark runner. Builds prompt/K cases, runs S-only/K-only/S+K "
            "benchmarks, writes progress files, and optionally writes a combined report."
        )
    )
    parser.add_argument("--database-path", default=DEFAULT_DATABASE, help="Existing Stage2 database JSON. Used when --semantic-source existing.")
    parser.add_argument("--name", default="", help="Run name used in artifact filenames. Defaults to database stem.")
    parser.add_argument("--artifact-dir", default=DEFAULT_ARTIFACT_DIR, help="Folder for generated benchmark artifacts.")
    parser.add_argument(
        "--semantic-source",
        choices=["existing", "local", "cloud"],
        default="existing",
        help="existing reuses --database-path; local/cloud build a fresh S database from MultiK and frames before benchmarking.",
    )
    parser.add_argument("--multik-dir", default=DEFAULT_MULTIK_DIR, help="MultiK JSON folder used when building a fresh database.")
    parser.add_argument("--frames-dir", default=DEFAULT_FRAMES_DIR, help="Captured frame folder used when building a fresh database.")
    parser.add_argument("--database-output", default="", help="Output path for a fresh semantic database. Auto-generated if omitted.")
    parser.add_argument("--force-convert", action="store_true", help="Regenerate semantic database even if --database-output exists.")
    parser.add_argument("--local-vision-model", default="gemma4:e4b", help="Ollama vision model for --semantic-source local.")
    parser.add_argument("--cloud-vision-model", default="gemma-4-31b-it", help="Google AI Studio vision model for --semantic-source cloud.")
    parser.add_argument("--vision-max-frames", type=int, default=0, help="Max raw frames considered per effect during S generation. 0 = full folder.")
    parser.add_argument("--vision-frame-input-mode", choices=["selected", "contact-sheet"], default="contact-sheet")
    parser.add_argument("--vision-contact-sheet-layout", choices=["view-timelines", "time-rows"], default="view-timelines")
    parser.add_argument("--vision-contact-sheet-view-count", type=int, default=8)
    parser.add_argument("--vision-contact-sheet-rows", type=int, default=8)
    parser.add_argument(
        "--vision-timeout-seconds",
        type=int,
        default=900,
        help="Per-request timeout for semantic VLM calls. Local Ollama models can need 600-1800 seconds.",
    )
    parser.add_argument("--vision-max-retries", type=int, default=2)
    parser.add_argument("--cloud-rate-limit-per-minute", type=float, default=15.0)
    parser.add_argument("--local-rate-limit-per-minute", type=float, default=0.0)
    parser.add_argument("--vision-ollama-num-ctx", type=int, default=8192)
    parser.add_argument("--cases-path", default="", help="Optional explicit prompt/K cases JSON path.")
    parser.add_argument("--force-cases", action="store_true", help="Regenerate cases even if the cases file exists.")
    parser.add_argument("--max-effects", type=int, default=0, help="Limit effects when building cases. 0 = all effects.")
    parser.add_argument("--prompt-levels", default="simple,medium,complex")
    parser.add_argument("--k-levels", default="tags,core,full")
    parser.add_argument(
        "--embeddings",
        default="normal,qwen",
        help="Comma list: normal, qwen, google001, google. Example: normal,qwen",
    )
    parser.add_argument("--fusion-weights", default=DEFAULT_WEIGHTS, help="S+K weights, e.g. '0.7,0.3;0.5,0.5;0.3,0.7'.")
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--progress-every", type=int, default=25)
    parser.add_argument("--skip-benchmark", action="store_true", help="Only build/reuse cases and print planned outputs.")
    parser.add_argument("--force-benchmark", action="store_true", help="Run benchmark even when raw and report outputs already exist.")
    parser.add_argument("--no-summary", action="store_true", help="Skip combined summary generation.")
    parser.add_argument("--summary-output", default="", help="Optional combined summary report path.")

    parser.add_argument("--ollama-url", default="http://localhost:11434")
    parser.add_argument("--ollama-model", default="qwen3-embedding:4b")
    parser.add_argument("--qwen-database-path", default="", help="Existing Qwen-embedded database path. Auto-detected if omitted.")
    parser.add_argument("--reembed-qwen", action="store_true", help="Force Qwen database regeneration from --database-path.")
    parser.add_argument(
        "--embedding-timeout-seconds",
        type=int,
        default=900,
        help="Per-request timeout for query/database embedding calls. Increase for slow local Ollama embedding.",
    )
    parser.add_argument("--embedding-batch-size", type=int, default=4)
    parser.add_argument("--ollama-num-ctx", type=int, default=2048)

    parser.add_argument("--google-api-key", default=os.getenv("GOOGLE_API_KEY", ""))
    parser.add_argument("--google-embedding-model", default="gemini-embedding-001")
    parser.add_argument("--google-embedding-rate-limit-per-minute", type=float, default=60.0)
    parser.add_argument("--google-database-path", default="", help="Existing Google-embedded database path. Auto-detected if omitted.")
    parser.add_argument("--reembed-google", action="store_true", help="Force Google embedding database regeneration from --database-path.")
    return parser


def _load_env_once() -> None:
    for key, value in load_search_be_env().items():
        if key and key not in os.environ:
            os.environ[key] = value


def _slug_from_database(database_path: Path) -> str:
    stem = database_path.stem
    stem = re.sub(r"^database[._-]?", "", stem)
    stem = re.sub(r"[^\w.-]+", "_", stem).strip("._-")
    return stem or "benchmark"


def _slug(value: str) -> str:
    return re.sub(r"[^\w.-]+", "_", str(value or "").strip()).strip("._-").lower() or "model"


def _default_run_name(args: argparse.Namespace, database_path: Path) -> str:
    if args.semantic_source == "existing":
        return _slug_from_database(database_path)
    model = args.local_vision_model if args.semantic_source == "local" else args.cloud_vision_model
    return f"{args.semantic_source}_{_slug(model)}"


def _split_csv(value: str) -> List[str]:
    return [item.strip().lower() for item in value.split(",") if item.strip()]


def _level_count(value: str) -> int:
    return len(_split_csv(value))


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _parse_datetime(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = f"{text[:-1]}+00:00"
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def _expected_database_output(args: argparse.Namespace, artifact_dir: Path, run_name: str) -> Path:
    if args.semantic_source == "existing":
        return resolve_repo_path(args.database_path)
    if args.database_output:
        return resolve_repo_path(args.database_output)
    return artifact_dir / f"database.{run_name}.generated.json"


def _unity_record_estimate(multik_dir: Path) -> Dict[str, Any]:
    estimate: Dict[str, Any] = {
        "multik_dir": str(multik_dir),
        "note": "Best-effort estimate from MultiK JSON metadata; exact Unity editor wall time requires an explicit Unity-side timer log.",
        "file_count": 0,
        "total_simulation_duration_seconds": 0.0,
        "total_capture_frames": 0,
    }
    if not multik_dir.exists():
        estimate["missing"] = True
        return estimate

    timestamps: List[datetime] = []
    for path in multik_dir.rglob("*.json"):
        try:
            payload = _load_json(path)
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(payload, dict):
            continue
        estimate["file_count"] += 1
        for key in ("simulationDuration", "simulation_duration", "durationSeconds"):
            value = payload.get(key)
            if isinstance(value, (int, float)):
                estimate["total_simulation_duration_seconds"] += float(value)
                break
        for key in ("captureFrameCount", "frameCount", "capturedFrames"):
            value = payload.get(key)
            if isinstance(value, (int, float)):
                estimate["total_capture_frames"] += int(value)
                break
        for key in ("timestamp", "captureTimestamp", "recordedAt", "createdAt"):
            parsed = _parse_datetime(payload.get(key))
            if parsed is not None:
                timestamps.append(parsed)
                break

    if timestamps:
        timestamps.sort()
        estimate["first_timestamp"] = timestamps[0].isoformat()
        estimate["last_timestamp"] = timestamps[-1].isoformat()
        estimate["timestamp_span_seconds"] = (timestamps[-1] - timestamps[0]).total_seconds()
    return estimate


def _load_benchmark_timing(raw_path: Path) -> Dict[str, Any]:
    if not raw_path.exists():
        return {}
    try:
        payload = _load_json(raw_path)
    except (OSError, json.JSONDecodeError):
        return {}
    timing = payload.get("timing") if isinstance(payload, dict) else None
    return timing if isinstance(timing, dict) else {}


def _namespace_from_parser(parser: argparse.ArgumentParser, args: List[str]) -> argparse.Namespace:
    return parser.parse_args(args)


def _run_convert_database(args: argparse.Namespace, artifact_dir: Path, run_name: str) -> Path:
    from convert_be import build_parser as build_convert_parser
    from convert_be import run_conversion

    output_path = resolve_repo_path(args.database_output) if args.database_output else artifact_dir / f"database.{run_name}.generated.json"
    per_effect_dir = artifact_dir / f"database_per_effect_{run_name}"
    contact_sheet_dir = artifact_dir / f"contact_sheets_{run_name}"

    if output_path.exists() and not args.force_convert:
        print(f"[one-benchmark] Reusing generated database: {output_path}")
        return output_path

    provider = "ollama" if args.semantic_source == "local" else "google_ai_studio"
    model = args.local_vision_model if args.semantic_source == "local" else args.cloud_vision_model
    rate_limit = args.local_rate_limit_per_minute if args.semantic_source == "local" else args.cloud_rate_limit_per_minute

    convert_args = [
        "--multik-dir",
        str(resolve_repo_path(args.multik_dir)),
        "--frames-dir",
        str(resolve_repo_path(args.frames_dir)),
        "--output",
        str(output_path),
        "--output-per-effect-dir",
        str(per_effect_dir),
        "--provider",
        provider,
        "--model",
        model,
        "--max-frames",
        str(args.vision_max_frames),
        "--frame-input-mode",
        args.vision_frame_input_mode,
        "--contact-sheet-dir",
        str(contact_sheet_dir),
        "--contact-sheet-layout",
        args.vision_contact_sheet_layout,
        "--contact-sheet-view-count",
        str(args.vision_contact_sheet_view_count),
        "--contact-sheet-rows",
        str(args.vision_contact_sheet_rows),
        "--timeout-seconds",
        str(args.vision_timeout_seconds),
        "--max-retries",
        str(args.vision_max_retries),
        "--rate-limit-per-minute",
        str(rate_limit),
        "--ollama-num-ctx",
        str(args.vision_ollama_num_ctx),
    ]
    if not args.force_convert:
        convert_args.append("--resume-existing")
    if args.max_effects > 0:
        convert_args.extend(["--max-effects", str(args.max_effects)])
    if provider == "google_ai_studio":
        google_key = args.google_api_key or os.getenv("GOOGLE_API_KEY", "")
        if google_key:
            convert_args.extend(["--google-api-key", google_key])

    print(f"[one-benchmark] Building semantic database with provider={provider}, model={model}")
    run_conversion(_namespace_from_parser(build_convert_parser(), convert_args))
    return output_path


def _resolve_source_database(args: argparse.Namespace, artifact_dir: Path, run_name: str) -> Path:
    if args.semantic_source == "existing":
        source_database = resolve_repo_path(args.database_path)
        if not source_database.exists():
            raise FileNotFoundError(f"Database not found: {source_database}")
        return source_database

    source_database = _run_convert_database(args, artifact_dir, run_name)
    if not source_database.exists():
        raise FileNotFoundError(f"Generated database was not created: {source_database}")
    return source_database


def _build_cases(args: argparse.Namespace, database_path: Path, cases_path: Path) -> None:
    if cases_path.exists() and not args.force_cases:
        print(f"[one-benchmark] Reusing cases: {cases_path}")
        return

    case_args = _namespace_from_parser(
        build_cases_parser(),
        [
            "--database-path",
            str(database_path),
            "--output",
            str(cases_path),
            "--max-effects",
            str(args.max_effects),
            "--prompt-levels",
            args.prompt_levels,
            "--k-levels",
            args.k_levels,
        ],
    )
    run_build_cases(case_args)


def _embedding_plan(args: argparse.Namespace, embedding: str, source_database: Path, artifact_dir: Path, run_name: str) -> Dict[str, Any]:
    embedding = embedding.lower()
    if embedding == "normal":
        return {"label": "normal", "mode": "normal", "database": source_database, "extra": []}

    if embedding == "qwen":
        default_qwen = artifact_dir / f"database.{run_name}.qwen3_embedding_4b.generated.json"
        explicit_qwen = resolve_repo_path(args.qwen_database_path) if args.qwen_database_path else default_qwen
        source_is_qwen = False
        if source_database.exists():
            try:
                db_data = _load_json(source_database)
                if isinstance(db_data, dict):
                    provider = db_data.get("embeddingProvider", {})
                    if isinstance(provider, dict) and "qwen" in str(provider.get("model", "")).lower():
                        source_is_qwen = True
                    else:
                        effects = db_data.get("effects", [])
                        if effects and isinstance(effects, list) and isinstance(effects[0], dict):
                            emb = effects[0].get("S", {}).get("embedding", [])
                            if len(emb) == 2560:
                                source_is_qwen = True
            except Exception:
                pass
        if explicit_qwen.exists() and not args.reembed_qwen:
            return {"label": "qwen", "mode": "ollama-qwen3-4b", "database": explicit_qwen, "extra": []}
        if source_is_qwen and not args.reembed_qwen:
            return {"label": "qwen", "mode": "ollama-qwen3-4b", "database": source_database, "extra": []}
        return {
            "label": "qwen",
            "mode": "ollama-qwen3-4b",
            "database": source_database,
            "extra": ["--qwen-database-output", str(explicit_qwen)],
        }

    if embedding in {"google", "google001"}:
        model = "gemini-embedding-001" if embedding == "google001" else args.google_embedding_model
        safe_model = re.sub(r"[^\w.-]+", "_", model)
        default_google = artifact_dir / f"database.{run_name}.{safe_model}.generated.json"
        explicit_google = resolve_repo_path(args.google_database_path) if args.google_database_path else default_google
        if explicit_google.exists() and not args.reembed_google:
            return {"label": embedding, "mode": "google", "database": explicit_google, "extra": ["--google-embedding-model", model]}
        return {
            "label": embedding,
            "mode": "google",
            "database": source_database,
            "extra": [
                "--google-embedding-model",
                model,
                "--google-embedding-database-output",
                str(explicit_google),
            ],
        }

    raise ValueError(f"Unsupported embedding mode '{embedding}'. Use normal, qwen, google001, or google.")


def _run_one_embedding(
    args: argparse.Namespace,
    *,
    plan: Dict[str, Any],
    cases_path: Path,
    artifact_dir: Path,
    run_name: str,
    case_suffix: str,
) -> Path:
    label = str(plan["label"])
    out_base = f"benchmark_prompt_k_{run_name}.{label}.{case_suffix}"
    raw_path = artifact_dir / f"{out_base}.raw.json"
    report_path = artifact_dir / f"{out_base}.report.md"
    options_path = artifact_dir / f"k_menu_options_{run_name}.{label}.json"

    if raw_path.exists() and report_path.exists() and not args.force_benchmark:
        print(f"[one-benchmark] Reusing benchmark: {raw_path}")
        return raw_path

    bench_args = [
        "--database-path",
        str(plan["database"]),
        "--suite-mode",
        "full",
        "--query-source",
        "user-file",
        "--user-query-file",
        str(cases_path),
        "--menu-source",
        "user-file",
        "--fusion-weights",
        args.fusion_weights,
        "--repeats",
        str(args.repeats),
        "--top-k",
        str(args.top_k),
        "--output-report",
        str(report_path),
        "--output-raw",
        str(raw_path),
        "--output-menu-options",
        str(options_path),
        "--embedding-mode",
        str(plan["mode"]),
        "--progress-every",
        str(args.progress_every),
        "--ollama-url",
        args.ollama_url,
        "--ollama-model",
        args.ollama_model,
        "--embedding-timeout-seconds",
        str(args.embedding_timeout_seconds),
        "--embedding-batch-size",
        str(args.embedding_batch_size),
        "--ollama-num-ctx",
        str(args.ollama_num_ctx),
        "--google-api-key",
        args.google_api_key or os.getenv("GOOGLE_API_KEY", ""),
        "--google-embedding-rate-limit-per-minute",
        str(args.google_embedding_rate_limit_per_minute),
    ]
    bench_args.extend([str(x) for x in plan.get("extra", [])])

    print(f"[one-benchmark] Running {label}: {raw_path}")
    run_k_menu_benchmark(_namespace_from_parser(build_k_menu_parser(), bench_args))
    return raw_path


def _write_summary(raw_paths: List[Path], labels: List[str], output_path: Path) -> None:
    entries = []
    for label, raw_path in zip(labels, raw_paths):
        payload, rows = load_rows(raw_path)
        entries.append((label, payload, rows))
    write_summary_report(output_path, entries)
    print(f"[one-benchmark] Summary: {output_path}")


def run_from_namespace(args: argparse.Namespace) -> None:
    pipeline_started = time.perf_counter()
    _load_env_once()
    artifact_dir = resolve_repo_path(args.artifact_dir)
    artifact_dir.mkdir(parents=True, exist_ok=True)
    input_database = resolve_repo_path(args.database_path)
    run_name = args.name.strip() or _default_run_name(args, input_database)
    expected_database_output = _expected_database_output(args, artifact_dir, run_name)
    database_reused_before_run = expected_database_output.exists() and not args.force_convert
    database_stage_started = time.perf_counter()
    source_database = _resolve_source_database(args, artifact_dir, run_name)
    database_stage_seconds = time.perf_counter() - database_stage_started
    case_suffix = f"s{_level_count(args.prompt_levels)}_k{_level_count(args.k_levels)}"
    cases_path = resolve_repo_path(args.cases_path) if args.cases_path else artifact_dir / f"prompt_k_cases_{run_name}.{case_suffix}.json"

    print(f"[one-benchmark] Database: {source_database}")
    print(f"[one-benchmark] Semantic source: {args.semantic_source}")
    print(f"[one-benchmark] Run name: {run_name}")
    print(f"[one-benchmark] Artifacts: {artifact_dir}")
    print(f"[one-benchmark] Cases: {cases_path}")

    cases_existed_before_run = cases_path.exists() and not args.force_cases
    case_stage_started = time.perf_counter()
    _build_cases(args, source_database, cases_path)
    case_stage_seconds = time.perf_counter() - case_stage_started

    embeddings = _split_csv(args.embeddings)
    if not embeddings:
        raise ValueError("--embeddings cannot be empty")

    raw_paths: List[Path] = []
    labels: List[str] = []
    benchmark_timings: Dict[str, Dict[str, Any]] = {}
    benchmark_stage_started = time.perf_counter()
    for embedding in embeddings:
        plan = _embedding_plan(args, embedding, source_database, artifact_dir, run_name)
        labels.append(str(plan["label"]))
        if args.skip_benchmark:
            print(f"[one-benchmark] Planned {plan['label']} database: {plan['database']}")
            continue
        raw_paths.append(
            _run_one_embedding(
                args,
                plan=plan,
                cases_path=cases_path,
                artifact_dir=artifact_dir,
                run_name=run_name,
                case_suffix=case_suffix,
            )
        )
        benchmark_timings[str(plan["label"])] = _load_benchmark_timing(raw_paths[-1])
    benchmark_stage_seconds = time.perf_counter() - benchmark_stage_started

    if raw_paths and not args.no_summary:
        summary_output = resolve_repo_path(args.summary_output) if args.summary_output else artifact_dir / f"benchmark_prompt_k_{run_name}.summary.md"
        _write_summary(raw_paths, labels[: len(raw_paths)], summary_output)

    total_search_seconds = sum(float(timing.get("total_search_seconds", 0.0)) for timing in benchmark_timings.values())
    total_search_runs = sum(int(timing.get("search_run_count", 0)) for timing in benchmark_timings.values())
    timing_payload = {
        "run_name": run_name,
        "semantic_source": args.semantic_source,
        "database_path": str(source_database),
        "cases_path": str(cases_path),
        "database_stage_seconds": database_stage_seconds,
        "database_stage_reused_existing_output": database_reused_before_run,
        "case_stage_seconds": case_stage_seconds,
        "case_stage_reused_existing_output": cases_existed_before_run,
        "benchmark_stage_seconds": benchmark_stage_seconds,
        "total_pipeline_seconds": time.perf_counter() - pipeline_started,
        "total_search_seconds": total_search_seconds,
        "avg_search_seconds": (total_search_seconds / total_search_runs if total_search_runs else 0.0),
        "search_run_count": total_search_runs,
        "benchmark_timings": benchmark_timings,
        "unity_record_estimate": _unity_record_estimate(resolve_repo_path(args.multik_dir)),
    }
    timing_path = artifact_dir / f"benchmark_prompt_k_{run_name}.pipeline_timing.json"
    ensure_parent(timing_path)
    timing_path.write_text(json.dumps(timing_payload, ensure_ascii=True, indent=2), encoding="utf-8")
    print(f"[one-benchmark] Pipeline timing: {timing_path}")
    print(f"[one-benchmark] Total pipeline time: {timing_payload['total_pipeline_seconds']:.2f}s")
    print(f"[one-benchmark] Average search time: {timing_payload['avg_search_seconds']:.4f}s")


def main() -> None:
    run_from_namespace(build_parser().parse_args())


if __name__ == "__main__":
    main()
