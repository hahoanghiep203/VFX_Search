from __future__ import annotations

import argparse
import copy
import os
import json
import statistics
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

import requests

SEARCH_BE_DIR = Path(__file__).resolve().parents[1]
if str(SEARCH_BE_DIR) not in sys.path:
    sys.path.insert(0, str(SEARCH_BE_DIR))

try:
    from .benchmark_common import ensure_parent, load_google_api_key, resolve_repo_path
    from .benchmark_plus import (
        QueryCase,
        _baseline_queries,
        _extended_queries,
        _full_queries_from_database,
        _hit_at_k,
        _mrr_at_k,
        _noisy_queries,
        _score_from_distance,
    )
    from .benchmark_embeddings import OllamaEmbedder, TASK_INSTRUCTION
except ImportError:
    from benchmark_common import ensure_parent, load_google_api_key, resolve_repo_path
    from benchmark_plus import (
        QueryCase,
        _baseline_queries,
        _extended_queries,
        _full_queries_from_database,
        _hit_at_k,
        _mrr_at_k,
        _noisy_queries,
        _score_from_distance,
    )
    from benchmark_embeddings import OllamaEmbedder, TASK_INSTRUCTION

from engine import VFXSearchEngine
from k_menu import effect_k_to_menu, menu_options_from_database, menu_to_k, menu_to_query_label, text_to_menu


DEFAULT_DATABASE = "Search BE/benchmark_artifacts/database.local_gemma_qwen3_embedding_4b.generated.json"


@dataclass
class KMenuQueryCase(QueryCase):
    k_menu: Dict[str, Any] | None = None


class ProgressWriter:
    def __init__(
        self,
        *,
        rows_path: Path,
        progress_path: Path,
        total_cases: int,
        progress_every: int,
    ) -> None:
        self.rows_path = rows_path
        self.progress_path = progress_path
        self.total_cases = total_cases
        self.progress_every = max(1, int(progress_every))
        self.completed_cases = 0
        self.completed_rows = 0
        self.started_at = time.time()
        self.current_task = ""
        ensure_parent(self.rows_path)
        ensure_parent(self.progress_path)
        self.rows_path.write_text("", encoding="utf-8")
        self.write(force=True)

    def set_task(self, task: str) -> None:
        self.current_task = task
        self.write(force=True)

    def append_row(self, row: Dict[str, Any]) -> None:
        with self.rows_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, ensure_ascii=True) + "\n")
        self.completed_rows += 1

    def case_done(self) -> None:
        self.completed_cases += 1
        if self.completed_cases % self.progress_every == 0:
            self.write(force=True)

    def write(self, *, force: bool = False) -> None:
        if not force:
            return
        elapsed = max(0.001, time.time() - self.started_at)
        rate = self.completed_cases / elapsed
        remaining = max(0, self.total_cases - self.completed_cases)
        eta_seconds = remaining / rate if rate > 0 else None
        payload = {
            "status": "running" if self.completed_cases < self.total_cases else "complete",
            "current_task": self.current_task,
            "completed_cases": self.completed_cases,
            "total_cases": self.total_cases,
            "completed_rows": self.completed_rows,
            "elapsed_seconds": elapsed,
            "cases_per_second": rate,
            "eta_seconds": eta_seconds,
            "rows_jsonl": str(self.rows_path),
            "updated_at_epoch": time.time(),
        }
        self.progress_path.write_text(json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8")


class GoogleEmbedder:
    def __init__(
        self,
        *,
        model: str,
        api_key: str,
        timeout_seconds: int,
        min_interval_seconds: float = 0.0,
    ) -> None:
        clean_model = model.strip()
        if clean_model.startswith("models/"):
            clean_model = clean_model.split("/", 1)[1]
        self.model = clean_model
        self.api_key = api_key.strip()
        self.timeout_seconds = int(timeout_seconds)
        self.min_interval_seconds = max(0.0, float(min_interval_seconds))
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models"
        self._last_call_at = 0.0
        if not self.api_key:
            raise ValueError("GOOGLE_API_KEY is required for google embedding mode")

    def _embed_one(self, text: str, task_type: str) -> List[float]:
        if self.min_interval_seconds > 0 and self._last_call_at > 0:
            elapsed = time.time() - self._last_call_at
            if elapsed < self.min_interval_seconds:
                time.sleep(self.min_interval_seconds - elapsed)

        url = f"{self.base_url}/{self.model}:embedContent?key={self.api_key}"
        payload = {
            "model": f"models/{self.model}",
            "content": {"parts": [{"text": text or "vfx effect"}]},
            "taskType": task_type,
        }
        response = requests.post(url, json=payload, timeout=self.timeout_seconds)
        self._last_call_at = time.time()
        if response.status_code >= 400:
            detail = response.text.strip()
            raise RuntimeError(f"Google embedding failed for {self.model}: HTTP {response.status_code}: {detail}")
        data = response.json()
        values = data.get("embedding", {}).get("values")
        if not isinstance(values, list):
            raise ValueError(f"Unexpected Google embedding response: {data}")
        return [float(x) for x in values]

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return [self._embed_one(text, "RETRIEVAL_DOCUMENT") for text in texts]

    def embed_query(self, text: str) -> List[float]:
        return self._embed_one(text, "RETRIEVAL_QUERY")


def _effect_description(effect: Dict[str, Any]) -> str:
    s = effect.get("S", {}) if isinstance(effect.get("S"), dict) else {}
    desc = str(s.get("description", "") or "").strip()
    return desc or str(effect.get("id", "") or "vfx effect")


def _write_reembedded_database(
    *,
    source_database: Path,
    output_database: Path,
    embeddings: List[List[float]],
    provider: Dict[str, Any],
) -> Path:
    source = json.loads(source_database.read_text(encoding="utf-8"))
    effects = source.get("effects") if isinstance(source, dict) else None
    if not isinstance(effects, list):
        raise ValueError(f"Embedding mode requires a Stage2 database with an effects list: {source_database}")
    if len(embeddings) != len(effects):
        raise ValueError(f"Embedding count mismatch: {len(embeddings)} embeddings for {len(effects)} effects")

    out = copy.deepcopy(source)
    out["version"] = f"{source.get('version', '2.0')}-{provider.get('model', 'embedding')}"
    out["embeddingProvider"] = provider
    for effect, embedding in zip(out["effects"], embeddings):
        s = effect.setdefault("S", {})
        s["embedding"] = embedding
        s["embeddingModel"] = str(provider.get("model", ""))
        s["embeddingSource"] = "S.description"

    ensure_parent(output_database)
    output_database.write_text(json.dumps(out, ensure_ascii=True, indent=2), encoding="utf-8")
    return output_database


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Benchmark S-only, K-menu-only, and S+K VFX search modes.")
    parser.add_argument("--database-path", default=DEFAULT_DATABASE)
    parser.add_argument("--suite-mode", choices=["all", "full"], default="all")
    parser.add_argument(
        "--query-source",
        choices=["id", "s-description", "user-file"],
        default="id",
        help=(
            "For --suite-mode full: id uses effect IDs/names, s-description uses each effect's generated "
            "S.description, user-file uses --user-query-file."
        ),
    )
    parser.add_argument(
        "--user-query-file",
        default="",
        help=(
            "JSON query file for --query-source user-file. Accepts {id: query} or a list of "
            "{id/query_text/strict_targets/relaxed_targets} objects."
        ),
    )
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument(
        "--menu-source",
        choices=["target-k", "text-heuristic", "user-file"],
        default="target-k",
        help="target-k derives menu from expected target K; text-heuristic derives menu from query text; user-file uses each case's k_menu field.",
    )
    parser.add_argument(
        "--fusion-weights",
        default="0.3,0.7;0.5,0.5",
        help="S+K weights to test, formatted as 'wS,wK;wS,wK'.",
    )
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument(
        "--embedding-mode",
        choices=["normal", "ollama-qwen3-4b", "google"],
        default="normal",
        help="normal uses engine._embed_query; ollama-qwen3-4b embeds queries with Ollama; google re-embeds DB and queries with Google embeddings.",
    )
    parser.add_argument("--ollama-url", default="http://localhost:11434")
    parser.add_argument("--ollama-model", default="qwen3-embedding:4b")
    parser.add_argument(
        "--qwen-database-output",
        default="",
        help="Optional output path to re-embed the source database's S.description with Qwen before benchmarking.",
    )
    parser.add_argument("--embedding-timeout-seconds", type=int, default=240)
    parser.add_argument("--embedding-batch-size", type=int, default=4)
    parser.add_argument("--ollama-num-ctx", type=int, default=2048)
    parser.add_argument("--query-instruction", default=TASK_INSTRUCTION)
    parser.add_argument("--google-api-key", default=os.getenv("GOOGLE_API_KEY", ""))
    parser.add_argument("--google-embedding-model", default="gemini-embedding-2")
    parser.add_argument("--google-embedding-database-output", default="Search BE/benchmark_artifacts/database.google_embedding.generated.json")
    parser.add_argument("--google-embedding-rate-limit-per-minute", type=float, default=60.0)
    parser.add_argument("--output-report", default="Search BE/benchmark_artifacts/benchmark_k_menu_report.md")
    parser.add_argument("--output-raw", default="Search BE/benchmark_artifacts/benchmark_k_menu_raw.json")
    parser.add_argument("--output-menu-options", default="Search BE/benchmark_artifacts/k_menu_options.json")
    parser.add_argument(
        "--output-rows-jsonl",
        default="",
        help="Optional streaming row output. Defaults to <output-raw>.rows.jsonl.",
    )
    parser.add_argument(
        "--output-progress",
        default="",
        help="Optional progress snapshot JSON. Defaults to <output-raw>.progress.json.",
    )
    parser.add_argument("--progress-every", type=int, default=25, help="Update progress JSON after this many completed cases.")
    return parser


def parse_weight_pairs(value: str) -> List[Tuple[float, float]]:
    pairs: List[Tuple[float, float]] = []
    for raw_pair in value.split(";"):
        raw_pair = raw_pair.strip()
        if not raw_pair:
            continue
        left, right = raw_pair.split(",", 1)
        pairs.append((float(left), float(right)))
    return pairs or [(0.5, 0.5)]


def query_cases_for_mode(
    engine: VFXSearchEngine,
    suite_mode: str,
    query_source: str,
    user_query_file: str,
) -> List[tuple[str, List[QueryCase]]]:
    if query_source == "user-file":
        cases = load_user_query_cases(user_query_file)
        return [(f"User-{len(cases)}", cases)]

    if suite_mode == "full":
        if query_source == "s-description":
            cases = _full_queries_from_s_description(engine)
            return [(f"Full-{len(cases)}-By-SDescription", cases)]
        cases = _full_queries_from_database(engine)
        return [(f"Full-{len(cases)}-By-ID", cases)]
    return [
        ("Baseline-10", _baseline_queries()),
        ("Extended-10", _extended_queries()),
        ("Noisy-10", _noisy_queries()),
    ]


def _full_queries_from_s_description(engine: VFXSearchEngine) -> List[QueryCase]:
    query_cases: List[QueryCase] = []
    for fx in engine.database:
        fx_id = str(fx.get("id", "")).strip()
        if not fx_id:
            continue
        s = fx.get("S", {}) if isinstance(fx.get("S"), dict) else {}
        description = str(s.get("description", "") or "").strip()
        if not description:
            description = str(fx_id).replace("_", " ")
        query_cases.append(QueryCase("full-s-description", description, [fx_id], [fx_id]))
    return query_cases


def load_user_query_cases(path_value: str) -> List[QueryCase]:
    if not path_value:
        raise ValueError("--user-query-file is required when --query-source user-file")
    path = resolve_repo_path(path_value)
    payload = json.loads(path.read_text(encoding="utf-8"))
    cases: List[QueryCase] = []

    if isinstance(payload, dict):
        payload = [{"id": key, "query_text": value} for key, value in payload.items()]
    if not isinstance(payload, list):
        raise ValueError("User query file must be a JSON object {id: query} or a list of query objects")

    for idx, item in enumerate(payload, start=1):
        if not isinstance(item, dict):
            continue
        target = str(item.get("id") or item.get("target") or "").strip()
        query_text = str(item.get("query_text") or item.get("query") or item.get("text") or "").strip()
        strict_targets = item.get("strict_targets")
        relaxed_targets = item.get("relaxed_targets")
        if not isinstance(strict_targets, list):
            strict_targets = [target] if target else []
        if not isinstance(relaxed_targets, list):
            relaxed_targets = list(strict_targets)
        if not query_text or not strict_targets:
            raise ValueError(f"Invalid user query case at index {idx}: needs query text and target id")
        query_type = str(item.get("query_type") or item.get("type") or "user-file")
        k_menu = item.get("k_menu") or item.get("menu")
        cases.append(KMenuQueryCase(query_type, query_text, [str(x) for x in strict_targets], [str(x) for x in relaxed_targets], k_menu))
    if not cases:
        raise ValueError(f"No valid query cases loaded from {path}")
    return cases


def effect_by_id(engine: VFXSearchEngine) -> Dict[str, Dict[str, Any]]:
    return {str(effect.get("id", "")): effect for effect in engine.database}


def build_menu_for_case(case: QueryCase, effects: Dict[str, Dict[str, Any]], menu_source: str) -> Dict[str, Any]:
    if menu_source == "user-file":
        k_menu = getattr(case, "k_menu", None)
        if isinstance(k_menu, dict):
            return k_menu
        return text_to_menu(case.text)

    if menu_source == "text-heuristic":
        return text_to_menu(case.text)

    for target in case.strict_targets + case.relaxed_targets:
        effect = effects.get(target)
        if effect:
            return effect_k_to_menu(effect.get("K", {}))
    return text_to_menu(case.text)


def run_mode(
    *,
    engine: VFXSearchEngine,
    effects: Dict[str, Dict[str, Any]],
    suite_name: str,
    query_cases: List[QueryCase],
    mode: str,
    menu_source: str,
    weights: Tuple[float, float],
    repeats: int,
    top_k: int,
    embed_query,
    progress: ProgressWriter | None = None,
) -> Dict[str, Any]:
    rows: List[Dict[str, Any]] = []
    started = time.time()

    for case in query_cases:
        menu = build_menu_for_case(case, effects, menu_source)
        query_k = menu_to_k(menu)
        query_s = embed_query(case.text) if mode in {"s_only", "s_plus_k"} else None
        w_s, w_k = weights

        for repeat in range(1, repeats + 1):
            search_started = time.perf_counter()
            if mode == "s_only":
                results = engine.search(query_text=None, query_s=query_s, query_k=None, w_s=1.0, w_k=0.0, top_k=top_k)
                effective_weights = (1.0, 0.0)
            elif mode == "k_only":
                results = engine.search(query_text=None, query_s=None, query_k=query_k, w_s=0.0, w_k=1.0, top_k=top_k)
                effective_weights = (0.0, 1.0)
            else:
                results = engine.search(query_text=None, query_s=query_s, query_k=query_k, w_s=w_s, w_k=w_k, top_k=top_k)
                effective_weights = (w_s, w_k)
            search_seconds = time.perf_counter() - search_started

            top_ids = [str(r.get("id", "N/A")) for r in results]
            top1 = results[0] if results else {"id": "N/A", "distance": 1.0}
            top1_dist = float(top1.get("distance", 1.0))
            rows.append(
                row := {
                    "suite": suite_name,
                    "mode": mode,
                    "menu_source": menu_source,
                    "query_type": case.query_type,
                    "query_text": case.text,
                    "menu_label": menu_to_query_label(menu),
                    "repeat": repeat,
                    "w_s": effective_weights[0],
                    "w_k": effective_weights[1],
                    "top1_id": str(top1.get("id", "N/A")),
                    "top5_ids": top_ids,
                    "top1_distance": top1_dist,
                    "top1_score": _score_from_distance(top1_dist),
                    "search_seconds": search_seconds,
                    "strict_hit@1": _hit_at_k(top_ids, case.strict_targets, 1),
                    "strict_hit@3": _hit_at_k(top_ids, case.strict_targets, 3),
                    "strict_mrr@5": _mrr_at_k(top_ids, case.strict_targets, 5),
                    "relaxed_hit@1": _hit_at_k(top_ids, case.relaxed_targets, 1),
                    "relaxed_hit@3": _hit_at_k(top_ids, case.relaxed_targets, 3),
                    "relaxed_mrr@5": _mrr_at_k(top_ids, case.relaxed_targets, 5),
                }
            )
            if progress is not None:
                progress.append_row(row)
        if progress is not None:
            progress.case_done()

    return summarize_rows(suite_name, mode, rows, time.time() - started)


def summarize_rows(suite_name: str, mode: str, rows: List[Dict[str, Any]], duration: float) -> Dict[str, Any]:
    total_search_seconds = sum(float(row.get("search_seconds", 0.0)) for row in rows)
    summary = {
        "suite": suite_name,
        "mode": mode,
        "runs": len(rows),
        "duration_seconds": duration,
        "total_search_seconds": total_search_seconds,
        "avg_search_seconds": (total_search_seconds / len(rows) if rows else 0.0),
        "avg_top1_score": mean(rows, "top1_score"),
        "avg_top1_distance": mean(rows, "top1_distance"),
        "strict_hit@1": mean(rows, "strict_hit@1"),
        "strict_hit@3": mean(rows, "strict_hit@3"),
        "strict_mrr@5": mean(rows, "strict_mrr@5"),
        "relaxed_hit@1": mean(rows, "relaxed_hit@1"),
        "relaxed_hit@3": mean(rows, "relaxed_hit@3"),
        "relaxed_mrr@5": mean(rows, "relaxed_mrr@5"),
    }
    return {"summary": summary, "rows": rows}


def mean(rows: List[Dict[str, Any]], key: str) -> float:
    if not rows:
        return 0.0
    return float(statistics.mean(float(row[key]) for row in rows))


def write_report(path: Path, payload: Dict[str, Any]) -> None:
    ensure_parent(path)
    lines: List[str] = []
    lines.append("# K Menu Search Benchmark")
    lines.append("")
    lines.append(f"- Database: `{payload['database_path']}`")
    lines.append(f"- Effects: `{payload['effect_count']}`")
    lines.append(f"- Query source: `{payload['query_source']}`")
    lines.append(f"- Menu source: `{payload['menu_source']}`")
    lines.append(f"- Embedding mode: `{payload['embedding_mode']}`")
    lines.append(f"- Repeats: `{payload['repeats']}`")
    lines.append("")
    timing = payload.get("timing") if isinstance(payload.get("timing"), dict) else {}
    if timing:
        lines.append("## Timing")
        lines.append("")
        lines.append(f"- Total benchmark wall time: `{float(timing.get('benchmark_wall_seconds', 0.0)):.2f}` seconds")
        lines.append(f"- Total measured search time: `{float(timing.get('total_search_seconds', 0.0)):.2f}` seconds")
        lines.append(f"- Average search time: `{float(timing.get('avg_search_seconds', 0.0)):.4f}` seconds/search")
        lines.append(f"- Search runs: `{int(timing.get('search_run_count', 0))}`")
        if float(timing.get("embedding_database_seconds", 0.0)):
            lines.append(f"- Database re-embedding time: `{float(timing.get('embedding_database_seconds', 0.0)):.2f}` seconds")
        lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append("| Suite | Mode | wS | wK | Strict @1 | Strict @3 | Relaxed @1 | Relaxed @3 | MRR@5 | Avg score | Avg search (s) |")
    lines.append("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for result in payload["results"]:
        s = result["summary"]
        first = result["rows"][0] if result["rows"] else {"w_s": 0.0, "w_k": 0.0}
        lines.append(
            "| {suite} | {mode} | {ws:.1f} | {wk:.1f} | {sh1:.3f} | {sh3:.3f} | {rh1:.3f} | {rh3:.3f} | {mrr:.3f} | {score:.3f} | {avg_search:.4f} |".format(
                suite=s["suite"],
                mode=s["mode"],
                ws=float(first["w_s"]),
                wk=float(first["w_k"]),
                sh1=s["strict_hit@1"],
                sh3=s["strict_hit@3"],
                rh1=s["relaxed_hit@1"],
                rh3=s["relaxed_hit@3"],
                mrr=s["relaxed_mrr@5"],
                score=s["avg_top1_score"],
                avg_search=float(s.get("avg_search_seconds", 0.0)),
            )
        )
    lines.append("")
    lines.append("## Notes")
    lines.append("")
    lines.append("- `s_only` uses the text query embedding only.")
    lines.append("- `k_only` uses the K menu converted to tags, shape, duration, motion, color, count curve, and component count.")
    lines.append("- `s_plus_k` fuses text S with K menu distance using the listed weights.")
    lines.append("- `query_source=s-description` uses each target effect's generated `S.description` as the query text.")
    lines.append("- `query_source=user-file` uses user-provided query text and targets from JSON.")
    lines.append("- `target-k` menu source is an oracle-style controlled test. Use `--menu-source text-heuristic` for automatic text-derived menu tests.")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_from_namespace(args: argparse.Namespace) -> None:
    benchmark_started = time.perf_counter()
    database_path = resolve_repo_path(args.database_path)
    embed_query: Callable[[str], List[float]]
    embedding_database_seconds = 0.0

    if args.embedding_mode == "google":
        source = json.loads(database_path.read_text(encoding="utf-8"))
        effects = source.get("effects") if isinstance(source, dict) else None
        if not isinstance(effects, list):
            raise ValueError(f"Google embedding mode requires a Stage2 database with effects: {database_path}")
        google_embedder = GoogleEmbedder(
            model=args.google_embedding_model,
            api_key=args.google_api_key.strip() or load_google_api_key(),
            timeout_seconds=args.embedding_timeout_seconds,
            min_interval_seconds=(60.0 / args.google_embedding_rate_limit_per_minute if args.google_embedding_rate_limit_per_minute > 0 else 0.0),
        )
        descriptions = [_effect_description(effect) for effect in effects]
        print(f"[embed] Re-embedding {len(descriptions)} S descriptions with Google {google_embedder.model}")
        embedding_started = time.perf_counter()
        database_path = _write_reembedded_database(
            source_database=database_path,
            output_database=resolve_repo_path(args.google_embedding_database_output),
            embeddings=google_embedder.embed_documents(descriptions),
            provider={"type": "google_ai_studio", "model": google_embedder.model, "source": "S.description"},
        )
        embedding_database_seconds += time.perf_counter() - embedding_started
        print(f"[embed] Google embedding database: {database_path}")

    if args.embedding_mode == "ollama-qwen3-4b":
        qwen_embedder = OllamaEmbedder(
            model=args.ollama_model,
            base_url=args.ollama_url,
            timeout_seconds=args.embedding_timeout_seconds,
            batch_size=args.embedding_batch_size,
            query_instruction=args.query_instruction,
            num_ctx=args.ollama_num_ctx,
        )
        if str(args.qwen_database_output).strip():
            source = json.loads(database_path.read_text(encoding="utf-8"))
            effects_payload = source.get("effects") if isinstance(source, dict) else None
            if not isinstance(effects_payload, list):
                raise ValueError(f"Qwen embedding mode requires a Stage2 database with effects: {database_path}")
            descriptions = [_effect_description(effect) for effect in effects_payload]
            print(f"[embed] Re-embedding {len(descriptions)} S descriptions with Ollama {args.ollama_model}")
            embedding_started = time.perf_counter()
            database_path = _write_reembedded_database(
                source_database=database_path,
                output_database=resolve_repo_path(args.qwen_database_output),
                embeddings=qwen_embedder.embed_documents(descriptions),
                provider={"type": "ollama", "model": args.ollama_model, "source": "S.description"},
            )
            embedding_database_seconds += time.perf_counter() - embedding_started
            print(f"[embed] Qwen embedding database: {database_path}")
        embed_query = qwen_embedder.embed_query
    elif args.embedding_mode == "google":
        embed_query = google_embedder.embed_query

    engine = VFXSearchEngine(str(database_path))
    if args.embedding_mode == "normal":
        embed_query = engine._embed_query
    query_embedding_cache: Dict[str, List[float]] = {}
    uncached_embed_query = embed_query

    def cached_embed_query(text: str) -> List[float]:
        key = str(text or "")
        cached = query_embedding_cache.get(key)
        if cached is not None:
            return cached
        embedding = uncached_embed_query(key)
        query_embedding_cache[key] = embedding
        return embedding

    embed_query = cached_embed_query
    effects = effect_by_id(engine)
    fusion_weights = parse_weight_pairs(args.fusion_weights)
    suites = query_cases_for_mode(engine, args.suite_mode, args.query_source, args.user_query_file)
    raw_path = resolve_repo_path(args.output_raw)
    report_path = resolve_repo_path(args.output_report)
    options_path = resolve_repo_path(args.output_menu_options)
    rows_jsonl_path = resolve_repo_path(args.output_rows_jsonl) if str(args.output_rows_jsonl).strip() else raw_path.with_suffix(raw_path.suffix + ".rows.jsonl")
    progress_path = resolve_repo_path(args.output_progress) if str(args.output_progress).strip() else raw_path.with_suffix(raw_path.suffix + ".progress.json")
    total_case_units = sum(len(query_cases) * (2 + len(fusion_weights)) for _, query_cases in suites)
    progress = ProgressWriter(
        rows_path=rows_jsonl_path,
        progress_path=progress_path,
        total_cases=total_case_units,
        progress_every=args.progress_every,
    )

    results: List[Dict[str, Any]] = []
    for suite_name, query_cases in suites:
        progress.set_task(f"{suite_name} s_only")
        results.append(
            run_mode(
                engine=engine,
                effects=effects,
                suite_name=suite_name,
                query_cases=query_cases,
                mode="s_only",
                menu_source=args.menu_source,
                weights=(1.0, 0.0),
                repeats=args.repeats,
                top_k=args.top_k,
                embed_query=embed_query,
                progress=progress,
            )
        )
        progress.set_task(f"{suite_name} k_only")
        results.append(
            run_mode(
                engine=engine,
                effects=effects,
                suite_name=suite_name,
                query_cases=query_cases,
                mode="k_only",
                menu_source=args.menu_source,
                weights=(0.0, 1.0),
                repeats=args.repeats,
                top_k=args.top_k,
                embed_query=embed_query,
                progress=progress,
            )
        )
        for weights in fusion_weights:
            progress.set_task(f"{suite_name} s_plus_k wS={weights[0]} wK={weights[1]}")
            results.append(
                run_mode(
                    engine=engine,
                    effects=effects,
                    suite_name=suite_name,
                    query_cases=query_cases,
                    mode="s_plus_k",
                    menu_source=args.menu_source,
                    weights=weights,
                    repeats=args.repeats,
                    top_k=args.top_k,
                    embed_query=embed_query,
                    progress=progress,
                )
            )

    all_rows = [row for result in results for row in result.get("rows", [])]
    total_search_seconds = sum(float(row.get("search_seconds", 0.0)) for row in all_rows)
    benchmark_wall_seconds = time.perf_counter() - benchmark_started
    timing = {
        "benchmark_wall_seconds": benchmark_wall_seconds,
        "embedding_database_seconds": embedding_database_seconds,
        "total_search_seconds": total_search_seconds,
        "avg_search_seconds": (total_search_seconds / len(all_rows) if all_rows else 0.0),
        "search_run_count": len(all_rows),
    }
    payload = {
        "database_path": str(database_path),
        "effect_count": len(engine.database),
        "suite_mode": args.suite_mode,
        "query_source": args.query_source,
        "user_query_file": args.user_query_file,
        "menu_source": args.menu_source,
        "embedding_mode": args.embedding_mode,
        "repeats": args.repeats,
        "top_k": args.top_k,
        "fusion_weights": fusion_weights,
        "rows_jsonl": str(rows_jsonl_path),
        "progress_path": str(progress_path),
        "timing": timing,
        "results": results,
    }

    ensure_parent(raw_path)
    raw_path.write_text(json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8")
    write_report(report_path, payload)
    ensure_parent(options_path)
    options_path.write_text(
        json.dumps(menu_options_from_database(engine.database), ensure_ascii=True, indent=2),
        encoding="utf-8",
    )
    progress.completed_cases = total_case_units
    progress.set_task("complete")
    progress.write(force=True)

    print(f"[benchmark] Report: {report_path}")
    print(f"[benchmark] Raw: {raw_path}")
    print(f"[benchmark] K menu options: {options_path}")
    print(f"[benchmark] Rows JSONL: {rows_jsonl_path}")
    print(f"[benchmark] Progress: {progress_path}")
    print(f"[benchmark] Total wall time: {benchmark_wall_seconds:.2f}s")
    print(f"[benchmark] Average search time: {timing['avg_search_seconds']:.4f}s")


def main() -> None:
    run_from_namespace(build_parser().parse_args())


if __name__ == "__main__":
    main()
