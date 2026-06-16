from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import List


SEARCH_BE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SEARCH_BE_DIR.parent
DEFAULT_DATABASE = REPO_ROOT / "Search BE" / "benchmark_artifacts" / "database.local_gemma4_12b.qwen3_embedding_4b.generated.json"


def _load_local_env() -> None:
    env_path = SEARCH_BE_DIR / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip().lstrip("\ufeff")
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def _prepare_import_paths() -> None:
    path_str = str(SEARCH_BE_DIR)
    if SEARCH_BE_DIR.exists() and path_str not in sys.path:
        sys.path.insert(0, path_str)


def _run_convert(forwarded_args: List[str]) -> None:
    _prepare_import_paths()
    from convert_be import build_parser as build_convert_parser
    from convert_be import run_conversion

    run_conversion(build_convert_parser().parse_args(forwarded_args))


def _run_clean_frames(forwarded_args: List[str]) -> None:
    _prepare_import_paths()
    from frame_cleaner import build_parser as build_clean_parser
    from frame_cleaner import run_from_namespace

    run_from_namespace(build_clean_parser().parse_args(forwarded_args))


def _run_benchmark(forwarded_args: List[str]) -> None:
    _prepare_import_paths()
    from benchmark.run_benchmark import build_parser as build_benchmark_parser
    from benchmark.run_benchmark import run_from_namespace

    run_from_namespace(build_benchmark_parser().parse_args(forwarded_args))


def _run_serve(forwarded_args: List[str]) -> None:
    _prepare_import_paths()
    from search_server import build_parser as build_server_parser
    from search_server import run_from_namespace

    run_from_namespace(build_server_parser().parse_args(forwarded_args))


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
        raise ValueError("Provide --query-text, --query-k-file, or --query-k-menu-file.")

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
        print(f"   d_sem={result.get('d_sem', 0.0):.4f} d_kin={result.get('d_kin', 0.0):.4f}")
        print(f"   tags={result['K'].get('tags', {})}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="VFXsearch backend runner for conversion, local baseline benchmarking, serving, and search."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("convert", help="Run Stage1 MultiK/Frames to Stage2 database conversion.")
    subparsers.add_parser("clean-frames", help="Move frames similar to the no-VFX reference image.")
    subparsers.add_parser("benchmark", help="Run the local Gemma4:12B + Qwen3 baseline benchmark.")
    subparsers.add_parser("serve", help="Run the HTTP search backend.")

    default_llm_provider = os.getenv("LLM_PROVIDER", "ollama")
    default_llm_model = os.getenv("LLM_MODEL", "gemma4:12b")
    default_google_api_key = os.getenv("GOOGLE_API_KEY", "")
    search_parser = subparsers.add_parser("search", help="Run one search from the command line.")
    search_parser.add_argument("--database-path", default=str(DEFAULT_DATABASE), help="Stage2 database JSON.")
    search_parser.add_argument("--query-text", default="", help="Natural-language query.")
    search_parser.add_argument("--query-k-file", default="", help="Optional JSON file containing query K.")
    search_parser.add_argument("--query-k-menu-file", default="", help="Optional JSON file containing K-menu choices.")
    search_parser.add_argument("--w-s", type=float, default=0.3, help="Semantic weight.")
    search_parser.add_argument("--w-k", type=float, default=0.7, help="Kinematic weight.")
    search_parser.add_argument("--top-k", type=int, default=5, help="Number of results to return.")
    search_parser.add_argument(
        "--llm-provider",
        default=default_llm_provider,
        choices=["ollama", "google_ai_studio"],
        help="Provider for optional text-to-K translation.",
    )
    search_parser.add_argument("--llm-model", default=default_llm_model, help="Model for optional text-to-K translation.")
    search_parser.add_argument("--llm-timeout-seconds", type=int, default=120)
    search_parser.add_argument("--llm-max-retries", type=int, default=2)
    search_parser.add_argument("--google-api-key", default=default_google_api_key)
    search_parser.add_argument("--output-json", default="", help="Optional output path for full JSON results.")
    return parser


def main() -> None:
    _load_local_env()
    forwarded = {"convert", "clean-frames", "benchmark", "serve"}
    if len(sys.argv) > 1 and sys.argv[1] in forwarded:
        command = sys.argv[1]
        forwarded_args = sys.argv[2:]
        if command == "convert":
            _run_convert(forwarded_args)
            return
        if command == "clean-frames":
            _run_clean_frames(forwarded_args)
            return
        if command == "benchmark":
            _run_benchmark(forwarded_args)
            return
        if command == "serve":
            _run_serve(forwarded_args)
            return

    args = build_parser().parse_args()
    if args.command == "search":
        _run_search(args)
        return
    raise ValueError(f"Unsupported command: {args.command}")


if __name__ == "__main__":
    main()
