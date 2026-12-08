from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import List


SEARCH_BE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SEARCH_BE_DIR.parent


def _load_local_env() -> None:
    env_path = SEARCH_BE_DIR / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def _prepare_import_paths() -> None:
    for path in (SEARCH_BE_DIR,):
        path_str = str(path)
        if path.exists() and path_str not in sys.path:
            sys.path.insert(0, path_str)


def _run_convert(forwarded_args: List[str]) -> None:
    _prepare_import_paths()
    from convert_be import build_parser as build_convert_parser
    from convert_be import run_conversion

    parser = build_convert_parser()
    args = parser.parse_args(forwarded_args)
    run_conversion(args)


def _run_clean_frames(forwarded_args: List[str]) -> None:
    _prepare_import_paths()
    from frame_cleaner import build_parser as build_clean_parser
    from frame_cleaner import run_from_namespace

    parser = build_clean_parser()
    args = parser.parse_args(forwarded_args)
    run_from_namespace(args)


def _run_benchmark_plus(forwarded_args: List[str]) -> None:
    _prepare_import_paths()
    from benchmark.benchmark_plus import build_parser as build_benchmark_plus_parser
    from benchmark.benchmark_plus import run_from_namespace

    parser = build_benchmark_plus_parser()
    args = parser.parse_args(forwarded_args)
    run_from_namespace(args)


def _run_benchmark_top5(forwarded_args: List[str]) -> None:
    _prepare_import_paths()
    from benchmark.intent_weight_top5_compare import build_parser as build_top5_parser
    from benchmark.intent_weight_top5_compare import run as run_top5

    parser = build_top5_parser()
    args = parser.parse_args(forwarded_args)
    run_top5(
        config_path=args.config,
        database_path_arg=args.database_path,
        provider_arg=args.provider,
        model_arg=args.model,
        timeout_seconds_arg=int(args.timeout_seconds),
        max_retries_arg=int(args.max_retries),
        google_api_key_arg=args.google_api_key,
        top_k=int(args.top_k),
        output_report=args.output_report,
        output_raw=args.output_raw,
    )


def _run_benchmark_k_menu(forwarded_args: List[str]) -> None:
    _prepare_import_paths()
    from benchmark.benchmark_k_menu import build_parser as build_k_menu_parser
    from benchmark.benchmark_k_menu import run_from_namespace

    parser = build_k_menu_parser()
    args = parser.parse_args(forwarded_args)
    run_from_namespace(args)


def _run_benchmark(forwarded_args: List[str]) -> None:
    _prepare_import_paths()
    from benchmark.run_benchmark import build_parser as build_benchmark_parser
    from benchmark.run_benchmark import run_from_namespace

    parser = build_benchmark_parser()
    args = parser.parse_args(forwarded_args)
    run_from_namespace(args)


def _run_combine_benchmarks(forwarded_args: List[str]) -> None:
    _prepare_import_paths()
    from benchmark.combine_three_benchmarks import build_parser as build_combine_parser
    from benchmark.combine_three_benchmarks import combine_reports

    parser = build_combine_parser()
    args = parser.parse_args(forwarded_args)
    out = combine_reports(
        query10_report=args.query10_report,
        full22_report=args.full22_report,
        top5_report=args.top5_report,
        output_report=args.output_report,
    )
    print(f"[combine] Combined report: {out}")


def _run_serve(forwarded_args: List[str]) -> None:
    _prepare_import_paths()
    from search_server import build_parser as build_server_parser
    from search_server import run_from_namespace

    parser = build_server_parser()
    args = parser.parse_args(forwarded_args)
    run_from_namespace(args)


def _run_search(args: argparse.Namespace) -> None:
    _prepare_import_paths()
    from engine import VFXSearchEngine
    from k_menu import menu_to_k

    query_k = None
    if args.query_k_file:
        query_k = json.loads(Path(args.query_k_file).read_text(encoding="utf-8"))
    if args.query_k_menu_file:
        query_k_menu = json.loads(Path(args.query_k_menu_file).read_text(encoding="utf-8"))
        query_k = menu_to_k(query_k_menu)

    if not args.query_text and query_k is None:
        raise ValueError("Provide --query-text, --query-k-file, or --query-k-menu-file for search command.")

    engine = VFXSearchEngine(args.database_path)
    results = engine.search(
        query_text=args.query_text,
        query_s=None,
        query_k=query_k,
        w_s=float(args.w_s),
        w_k=float(args.w_k),
        top_k=int(args.top_k),
        llm_provider=args.llm_provider,
        llm_model=args.llm_model,
        llm_timeout_seconds=int(args.llm_timeout_seconds),
        llm_max_retries=int(args.llm_max_retries),
        google_api_key=args.google_api_key,
    )

    if args.output_json:
        out_path = Path(args.output_json).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print("Search results:")
    for idx, result in enumerate(results, start=1):
        print(f"{idx}. {result['id']} | distance={result['distance']:.4f}")
        print(f"   tags={result['K'].get('tags', {})}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Modular runner for VFXsearch (notebook-like workflow). "
            "Use subcommands to run conversion, search, and frame cleaning as separate modules."
        )
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    convert_parser = subparsers.add_parser(
        "convert",
        help="Run the Stage1->Stage2 converter module (forwards args to Search BE/convert_be.py).",
    )

    clean_parser = subparsers.add_parser(
        "clean-frames",
        help=(
            "Remove/move frames similar to NO_FX reference image "
            "(forwards args to Search BE/frame_cleaner.py)."
        ),
    )

    subparsers.add_parser(
        "benchmark-plus",
        help="Run Search BE benchmark plus suites (query10/noisy/full22).",
    )

    subparsers.add_parser(
        "benchmark-top5",
        help="Run Search BE 5-intent x 5-weight Top5 timing benchmark.",
    )

    subparsers.add_parser(
        "benchmark-k-menu",
        help="Run S-only, K-menu-only, and S+K benchmark modes.",
    )

    subparsers.add_parser(
        "benchmark",
        help="One-command prompt/K benchmark runner with cases, progress files, and summary report.",
    )

    subparsers.add_parser(
        "combine-benchmarks",
        help="Combine Search BE query10/full22/top5 benchmark reports into one markdown file.",
    )

    subparsers.add_parser(
        "serve",
        help="Run HTTP search backend for UE5 VFXSearch Editor Plugin.",
    )

    data_dir_env = os.getenv("VFX_DATA_DIR", "").strip()
    vfx_data_root = Path(data_dir_env).expanduser().resolve() if data_dir_env else (REPO_ROOT / "VFXData")
    stage2_db = vfx_data_root / "Database" / "database.niagara.json"
    default_database = str(stage2_db if stage2_db.exists() else (vfx_data_root / "NiagaraK"))
    default_llm_provider = os.getenv("LLM_PROVIDER", "ollama")
    default_llm_model = os.getenv("LLM_MODEL", "gemma4:12b-it-qat")
    default_google_api_key = os.getenv("GOOGLE_API_KEY", "")
    search_parser = subparsers.add_parser(
        "search",
        help="Run search module with text query and optional K JSON query.",
    )
    search_parser.add_argument("--database-path", default=default_database, help="Path to database file or folder.")
    search_parser.add_argument("--query-text", default="", help="Natural-language query.")
    search_parser.add_argument("--query-k-file", default="", help="Optional path to JSON file containing query K.")
    search_parser.add_argument("--query-k-menu-file", default="", help="Optional path to JSON file containing K menu choices.")
    search_parser.add_argument("--w-s", type=float, default=0.3, help="Semantic weight.")
    search_parser.add_argument("--w-k", type=float, default=0.7, help="Kinematic weight.")
    search_parser.add_argument("--top-k", type=int, default=5, help="Number of results to return.")
    search_parser.add_argument("--llm-provider", default=default_llm_provider, choices=["ollama", "google_ai_studio", "heuristic"], help="LLM provider for text->K translation.")
    search_parser.add_argument("--llm-model", default=default_llm_model, help="LLM model name.")
    search_parser.add_argument("--llm-timeout-seconds", type=int, default=120, help="LLM request timeout in seconds.")
    search_parser.add_argument("--llm-max-retries", type=int, default=2, help="Max retries for text->K translation.")
    search_parser.add_argument("--google-api-key", default=default_google_api_key, help="Google API key (used with google_ai_studio provider).")
    search_parser.add_argument("--output-json", default="", help="Optional output path for full JSON search results.")

    return parser


def main() -> None:
    _load_local_env()

    if len(sys.argv) > 1:
        command = sys.argv[1]
        forwarded_args = sys.argv[2:]

        if command == "convert":
            _run_convert(forwarded_args)
            return

        if command == "clean-frames":
            _run_clean_frames(forwarded_args)
            return

        if command == "benchmark-plus":
            _run_benchmark_plus(forwarded_args)
            return

        if command == "benchmark-top5":
            _run_benchmark_top5(forwarded_args)
            return

        if command == "benchmark-k-menu":
            _run_benchmark_k_menu(forwarded_args)
            return

        if command == "benchmark":
            _run_benchmark(forwarded_args)
            return

        if command == "combine-benchmarks":
            _run_combine_benchmarks(forwarded_args)
            return

        if command == "serve":
            _run_serve(forwarded_args)
            return

    parser = build_parser()
    args = parser.parse_args()

    if args.command == "convert":
        _run_convert([])
        return

    if args.command == "clean-frames":
        _run_clean_frames([])
        return

    if args.command == "benchmark-plus":
        _run_benchmark_plus([])
        return

    if args.command == "benchmark-top5":
        _run_benchmark_top5([])
        return

    if args.command == "benchmark-k-menu":
        _run_benchmark_k_menu([])
        return

    if args.command == "benchmark":
        _run_benchmark([])
        return

    if args.command == "combine-benchmarks":
        _run_combine_benchmarks([])
        return

    if args.command == "serve":
        _run_serve([])
        return

    if args.command == "search":
        _run_search(args)
        return

    raise ValueError(f"Unsupported command: {args.command}")


if __name__ == "__main__":
    main()
