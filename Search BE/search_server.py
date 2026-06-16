from __future__ import annotations

import argparse
import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict

from engine import VFXSearchEngine
from k_menu import menu_options_from_database, menu_to_k


SEARCH_BE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SEARCH_BE_DIR.parent


def _load_local_env() -> None:
    env_path = SEARCH_BE_DIR / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


class SearchServerState:
    def __init__(
        self,
        database_path: str,
        default_w_s: float,
        default_w_k: float,
        default_top_k: int,
        llm_provider: str,
        llm_model: str,
        llm_timeout_seconds: int,
        llm_max_retries: int,
        google_api_key: str,
    ) -> None:
        self.engine = VFXSearchEngine(database_path)
        self.default_w_s = float(default_w_s)
        self.default_w_k = float(default_w_k)
        self.default_top_k = int(default_top_k)
        self.llm_provider = llm_provider
        self.llm_model = llm_model
        self.llm_timeout_seconds = int(llm_timeout_seconds)
        self.llm_max_retries = int(llm_max_retries)
        self.google_api_key = google_api_key

    def record_count(self) -> int:
        records = getattr(self.engine, "records", None)
        if isinstance(records, list):
            return len(records)

        database = getattr(self.engine, "database", None)
        if isinstance(database, list):
            return len(database)

        return 0

    @staticmethod
    def _as_float(payload: Dict[str, Any], key: str, fallback: float) -> float:
        value = payload.get(key, fallback)
        try:
            return float(value)
        except (TypeError, ValueError):
            return float(fallback)

    @staticmethod
    def _as_int(payload: Dict[str, Any], key: str, fallback: int) -> int:
        value = payload.get(key, fallback)
        try:
            return int(value)
        except (TypeError, ValueError):
            return int(fallback)

    def run_search(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        query_text = str(payload.get("query", "") or "")
        query_k = payload.get("query_k")
        if query_k is not None and not isinstance(query_k, dict):
            query_k = None
        query_k_menu = payload.get("query_k_menu")
        if query_k is None and isinstance(query_k_menu, dict):
            query_k = menu_to_k(query_k_menu)

        w_s = self._as_float(payload, "w_s", self.default_w_s)
        w_k = self._as_float(payload, "w_k", self.default_w_k)
        top_k = self._as_int(payload, "top_k", self.default_top_k)
        top_k = max(1, min(top_k, 50))

        llm_provider = str(payload.get("llm_provider", self.llm_provider) or self.llm_provider)
        llm_model = str(payload.get("llm_model", self.llm_model) or self.llm_model)
        llm_timeout_seconds = self._as_int(payload, "llm_timeout_seconds", self.llm_timeout_seconds)
        llm_max_retries = self._as_int(payload, "llm_max_retries", self.llm_max_retries)
        google_api_key = str(payload.get("google_api_key", self.google_api_key) or self.google_api_key)

        results = self.engine.search(
            query_text=query_text,
            query_s=None,
            query_k=query_k,
            w_s=w_s,
            w_k=w_k,
            top_k=top_k,
            llm_provider=llm_provider,
            llm_model=llm_model,
            llm_timeout_seconds=llm_timeout_seconds,
            llm_max_retries=llm_max_retries,
            google_api_key=google_api_key,
        )

        slim_results = []
        for item in results:
            slim_results.append(
                {
                    "id": str(item.get("id", "")),
                    "distance": float(item.get("distance", 0.0)),
                    "d_sem": float(item.get("d_sem", 0.0)),
                    "d_kin": float(item.get("d_kin", 0.0)),
                    "summary": str((item.get("S") or {}).get("summary", "")),
                    "tags": (item.get("K") or {}).get("tags", {}),
                }
            )

        return {"results": slim_results}

    def k_menu_options(self) -> Dict[str, Any]:
        return {"options": menu_options_from_database(self.engine.database)}


def _make_handler(state: SearchServerState):
    class SearchHandler(BaseHTTPRequestHandler):
        server_version = "VFXSearchHTTP/1.0"

        def _send_json(self, payload: Dict[str, Any], status: int = HTTPStatus.OK) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(int(status))
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            path = self.path.rstrip("/") or "/"
            if path == "/health":
                self._send_json(
                    {
                        "status": "ok",
                        "records": state.record_count(),
                    }
                )
                return
            if path == "/k-menu-options":
                self._send_json(state.k_menu_options())
                return
            self._send_json({"error": "Not Found"}, status=HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:
            path = self.path.rstrip("/")
            if path != "/search":
                self._send_json({"error": "Not Found"}, status=HTTPStatus.NOT_FOUND)
                return

            try:
                content_length = int(self.headers.get("Content-Length", "0") or "0")
            except ValueError:
                content_length = 0

            raw = self.rfile.read(content_length) if content_length > 0 else b"{}"
            try:
                payload = json.loads(raw.decode("utf-8"))
            except json.JSONDecodeError:
                self._send_json({"error": "Invalid JSON payload."}, status=HTTPStatus.BAD_REQUEST)
                return

            if not isinstance(payload, dict):
                self._send_json({"error": "JSON payload must be an object."}, status=HTTPStatus.BAD_REQUEST)
                return

            try:
                response = state.run_search(payload)
                self._send_json(response)
            except (ValueError, TypeError, RuntimeError) as exc:
                self._send_json({"error": str(exc)}, status=HTTPStatus.INTERNAL_SERVER_ERROR)

        def log_message(self, format: str, *args) -> None:
            return

    return SearchHandler


def build_parser() -> argparse.ArgumentParser:
    _load_local_env()

    parser = argparse.ArgumentParser(description="Run HTTP server for Unity VFX search UI.")
    default_database = str(REPO_ROOT / "Search BE" / "benchmark_artifacts" / "database.local_gemma4_12b.qwen3_embedding_4b.generated.json")
    default_llm_provider = os.getenv("LLM_PROVIDER", "ollama")
    default_llm_model = os.getenv("LLM_MODEL", "gemma4:12b")
    default_google_api_key = os.getenv("GOOGLE_API_KEY", "")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind.")
    parser.add_argument("--port", type=int, default=8008, help="Port to bind.")
    parser.add_argument("--database-path", default=default_database, help="Path to database file or folder.")
    parser.add_argument("--w-s", type=float, default=0.3, help="Default semantic weight.")
    parser.add_argument("--w-k", type=float, default=0.7, help="Default kinematic weight.")
    parser.add_argument("--top-k", type=int, default=5, help="Default number of results per query.")
    parser.add_argument("--llm-provider", default=default_llm_provider, choices=["ollama", "google_ai_studio"], help="LLM provider for text->K translation.")
    parser.add_argument("--llm-model", default=default_llm_model, help="LLM model for text->K translation.")
    parser.add_argument("--llm-timeout-seconds", type=int, default=120, help="LLM request timeout in seconds.")
    parser.add_argument("--llm-max-retries", type=int, default=2, help="Max retries for text->K translation.")
    parser.add_argument("--google-api-key", default=default_google_api_key, help="Google API key (used with google_ai_studio provider).")
    return parser


def run_from_namespace(args: argparse.Namespace) -> None:
    state = SearchServerState(
        database_path=str(args.database_path),
        default_w_s=float(args.w_s),
        default_w_k=float(args.w_k),
        default_top_k=int(args.top_k),
        llm_provider=str(args.llm_provider),
        llm_model=str(args.llm_model),
        llm_timeout_seconds=int(args.llm_timeout_seconds),
        llm_max_retries=int(args.llm_max_retries),
        google_api_key=str(args.google_api_key),
    )

    handler_cls = _make_handler(state)
    with ThreadingHTTPServer((str(args.host), int(args.port)), handler_cls) as server:
        print(f"[serve] VFX search backend listening at http://{args.host}:{args.port}")
        print(f"[serve] Loaded records: {state.record_count()}")
        server.serve_forever()


if __name__ == "__main__":
    run_from_namespace(build_parser().parse_args())
