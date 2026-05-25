from __future__ import annotations

import argparse
import contextlib
import copy
import io
import json
import statistics
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List

import requests


SEARCH_BE_DIR = Path(__file__).resolve().parents[1]
if str(SEARCH_BE_DIR) not in sys.path:
    sys.path.insert(0, str(SEARCH_BE_DIR))

try:
    from .benchmark_common import ensure_parent, load_config, load_google_api_key, load_search_be_env, resolve_repo_path
    from .benchmark_plus import (
        WEIGHT_PAIRS,
        _baseline_queries,
        _extended_queries,
        _full_queries_from_database,
        _hit_at_k,
        _mrr_at_k,
        _noisy_queries,
        _score_from_distance,
        _suite_section,
        write_report,
    )
except ImportError:
    from benchmark_common import ensure_parent, load_config, load_google_api_key, load_search_be_env, resolve_repo_path
    from benchmark_plus import (
        WEIGHT_PAIRS,
        _baseline_queries,
        _extended_queries,
        _full_queries_from_database,
        _hit_at_k,
        _mrr_at_k,
        _noisy_queries,
        _score_from_distance,
        _suite_section,
        write_report,
    )


DEFAULT_DATABASE = "Search BE/benchmark_artifacts/database.converted.full.json"
DEFAULT_K_CACHE = "Search BE/benchmark_artifacts/query_k_cache.json"
DEFAULT_QWEN_DATABASE = "Search BE/benchmark_artifacts/database.qwen3_embedding_4b.json"
TASK_INSTRUCTION = "Retrieve Unity VFX particle effects relevant to the user query."


class OllamaEmbedder:
    def __init__(
        self,
        model: str,
        base_url: str,
        timeout_seconds: int,
        batch_size: int,
        query_instruction: str,
        num_ctx: int,
    ) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = int(timeout_seconds)
        self.batch_size = max(1, int(batch_size))
        self.query_instruction = query_instruction.strip()
        self.num_ctx = int(num_ctx)

    def _format_query(self, text: str) -> str:
        if not self.query_instruction:
            return text
        return f"Instruct: {self.query_instruction}\nQuery: {text}"

    def _embed_batch(self, texts: List[str]) -> List[List[float]]:
        response = requests.post(
            f"{self.base_url}/api/embed",
            json={
                "model": self.model,
                "input": texts,
                "options": {"num_ctx": self.num_ctx} if self.num_ctx > 0 else {},
            },
            timeout=self.timeout_seconds,
        )
        if response.status_code >= 400:
            detail = response.text.strip()
            raise RuntimeError(f"Ollama embed failed for {self.model}: HTTP {response.status_code}: {detail}")
        payload = response.json()
        embeddings = payload.get("embeddings")
        if not isinstance(embeddings, list) or len(embeddings) != len(texts):
            raise ValueError(f"Unexpected Ollama embedding response: {payload}")
        return [[float(x) for x in emb] for emb in embeddings]

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        out: List[List[float]] = []
        for start in range(0, len(texts), self.batch_size):
            out.extend(self._embed_batch(texts[start : start + self.batch_size]))
        return out

    def embed_query(self, text: str) -> List[float]:
        return self._embed_batch([self._format_query(text)])[0]


def _load_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _effect_description(effect: Dict[str, Any]) -> str:
    s = effect.get("S", {}) if isinstance(effect.get("S"), dict) else {}
    desc = str(s.get("description", "") or "").strip()
    if desc:
        return desc
    return str(effect.get("id", "") or effect.get("prefabName", "") or "vfx effect")


def _write_qwen_database(
    *,
    source_database: Path,
    output_database: Path,
    embedder: OllamaEmbedder,
) -> Path:
    source = _load_json(source_database)
    effects = source.get("effects") if isinstance(source, dict) else None
    if not isinstance(effects, list):
        raise ValueError(f"Qwen embedding mode requires a Stage2 database with an effects list: {source_database}")

    texts = [_effect_description(effect) for effect in effects]
    print(f"[embed] Re-embedding {len(texts)} S descriptions with {embedder.model}")
    embeddings = embedder.embed_documents(texts)

    out = copy.deepcopy(source)
    out["version"] = f"{source.get('version', '2.0')}-qwen3-embedding-4b"
    out["embeddingProvider"] = {
        "type": "ollama",
        "model": embedder.model,
        "source": "S.description",
    }
    for effect, embedding in zip(out["effects"], embeddings):
        s = effect.setdefault("S", {})
        s["embedding"] = embedding
        s["embeddingModel"] = embedder.model
        s["embeddingSource"] = "S.description"

    ensure_parent(output_database)
    output_database.write_text(json.dumps(out, ensure_ascii=True, indent=2), encoding="utf-8")
    print(f"[embed] Qwen database: {output_database}")
    return output_database


def _load_query_k_cache(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def _save_query_k_cache(path: Path, cache: Dict[str, Any]) -> None:
    ensure_parent(path)
    path.write_text(json.dumps(cache, ensure_ascii=True, indent=2), encoding="utf-8")


def _query_k_cache_key(provider: str, model: str, text: str) -> str:
    return f"{provider}::{model}::{text}"


def _get_query_k(
    *,
    cache: Dict[str, Any],
    query_k_mode: str,
    provider: str,
    model: str,
    timeout_seconds: int,
    max_retries: int,
    google_api_key: str,
    text: str,
) -> Dict[str, Any]:
    key = _query_k_cache_key(query_k_mode, model if query_k_mode == "llm" else "heuristic", text)
    cached = cache.get(key)
    if isinstance(cached, dict):
        return cached

    from translator import LLMTranslator

    if query_k_mode == "heuristic":
        translator = LLMTranslator(model_name=model, provider=provider)
        query_k = translator._heuristic_k_from_text(text)
        cache[key] = query_k
        return query_k

    translator = LLMTranslator(
        model_name=model,
        provider=provider,
        timeout_seconds=timeout_seconds,
        max_retries=max_retries,
        google_api_key=google_api_key,
    )
    with contextlib.redirect_stdout(io.StringIO()):
        query_k = translator.translate_text_to_k(text)
    if getattr(translator, "last_used_fallback", False):
        raise RuntimeError(
            f"LLM query-K generation failed and fell back to heuristic K for query: {text!r}. "
            "Not caching fallback as LLM K."
        )
    cache[key] = query_k
    return query_k


def _run_suite_with_embedder(
    *,
    suite_name: str,
    query_cases: List[Any],
    repeats: int,
    provider: str,
    model: str,
    timeout_seconds: int,
    max_retries: int,
    google_api_key: str,
    engine: Any,
    embed_query: Callable[[str], List[float]],
    query_k_cache: Dict[str, Any],
    query_k_mode: str,
    query_k_cache_path: Path | None,
    llm_min_interval_seconds: float,
) -> Dict[str, Any]:
    rows: List[Dict[str, Any]] = []
    started = time.time()
    last_uncached_llm_call_at = 0.0

    for case in query_cases:
        cache_model = model if query_k_mode == "llm" else "heuristic"
        cache_key = _query_k_cache_key(query_k_mode, cache_model, case.text)
        if query_k_mode == "llm" and cache_key not in query_k_cache and llm_min_interval_seconds > 0:
            elapsed = time.time() - last_uncached_llm_call_at
            if last_uncached_llm_call_at > 0 and elapsed < llm_min_interval_seconds:
                sleep_seconds = llm_min_interval_seconds - elapsed
                print(f"[benchmark] Rate limit sleep {sleep_seconds:.1f}s before query-K: {case.text}")
                time.sleep(sleep_seconds)
            last_uncached_llm_call_at = time.time()

        query_k = _get_query_k(
            cache=query_k_cache,
            query_k_mode=query_k_mode,
            provider=provider,
            model=model,
            timeout_seconds=timeout_seconds,
            max_retries=max_retries,
            google_api_key=google_api_key,
            text=case.text,
        )
        if query_k_cache_path is not None:
            _save_query_k_cache(query_k_cache_path, query_k_cache)
        query_s = embed_query(case.text)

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


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run benchmark_plus-style tests with selectable S embedding source.")
    parser.add_argument("--config", default="", help="Optional config JSON")
    parser.add_argument("--database-path", default=DEFAULT_DATABASE, help="Stage2 database JSON with generated S descriptions")
    parser.add_argument(
        "--embedding-mode",
        choices=["normal", "ollama-qwen3-4b"],
        default="normal",
        help="normal = existing DB embeddings and engine query embedding; ollama-qwen3-4b = re-embed S.description and queries with Ollama",
    )
    parser.add_argument("--ollama-url", default="http://localhost:11434")
    parser.add_argument("--ollama-model", default="qwen3-embedding:4b")
    parser.add_argument("--embedding-timeout-seconds", type=int, default=240)
    parser.add_argument("--embedding-batch-size", type=int, default=4)
    parser.add_argument("--ollama-num-ctx", type=int, default=2048)
    parser.add_argument("--query-instruction", default=TASK_INSTRUCTION)
    parser.add_argument("--qwen-database-output", default=DEFAULT_QWEN_DATABASE)
    parser.add_argument("--provider", default="", help="LLM provider for text->K")
    parser.add_argument("--model", default="", help="LLM model for text->K")
    parser.add_argument("--timeout-seconds", type=int, default=-1)
    parser.add_argument("--max-retries", type=int, default=-1)
    parser.add_argument("--google-api-key", default="")
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--suite-mode", choices=["all", "full"], default="all")
    parser.add_argument("--query-k-cache", default=DEFAULT_K_CACHE)
    parser.add_argument(
        "--llm-rate-limit-per-minute",
        type=float,
        default=0.0,
        help="Throttle uncached LLM query-K calls. Use 15 for Google AI Studio free-tier style limits.",
    )
    parser.add_argument(
        "--query-k-mode",
        choices=["llm", "heuristic"],
        default="llm",
        help="llm matches benchmark_plus text-to-K translation; heuristic is local/deterministic and avoids external calls.",
    )
    parser.add_argument("--output-report", default="Search BE/benchmark_artifacts/benchmark_embedding_normal_report.md")
    parser.add_argument("--output-raw", default="Search BE/benchmark_artifacts/benchmark_embedding_normal_raw.json")
    return parser


def run_from_namespace(args: argparse.Namespace) -> None:
    cfg: Dict[str, Any] = {}
    search_cfg: Dict[str, Any] = {}
    dotenv_cfg = load_search_be_env()
    if str(args.config).strip():
        cfg = load_config(args.config)
        search_cfg = cfg.get("search", {})

    source_database = resolve_repo_path(args.database_path)

    provider = (
        args.provider.strip()
        or str(search_cfg.get("provider", "")).strip()
        or dotenv_cfg.get("LLM_PROVIDER", "").strip()
        or "google_ai_studio"
    ).lower()
    model = (
        args.model.strip()
        or str(search_cfg.get("model", "")).strip()
        or dotenv_cfg.get("LLM_MODEL", "").strip()
        or "gemma-4-31b-it"
    )
    timeout_seconds = int(args.timeout_seconds) if int(args.timeout_seconds) > 0 else int(search_cfg.get("timeout_seconds", 120))
    max_retries = int(args.max_retries) if int(args.max_retries) >= 0 else int(search_cfg.get("max_retries", 2))
    google_api_key = args.google_api_key.strip() or str(search_cfg.get("google_api_key", "")).strip() or load_google_api_key()

    if provider == "google_ai_studio" and not google_api_key:
        raise ValueError("Google provider selected but GOOGLE_API_KEY not found")

    from engine import VFXSearchEngine

    qwen_embedder: OllamaEmbedder | None = None
    database_path = source_database
    if args.embedding_mode == "ollama-qwen3-4b":
        qwen_embedder = OllamaEmbedder(
            model=args.ollama_model,
            base_url=args.ollama_url,
            timeout_seconds=args.embedding_timeout_seconds,
            batch_size=args.embedding_batch_size,
            query_instruction=args.query_instruction,
            num_ctx=args.ollama_num_ctx,
        )
        database_path = _write_qwen_database(
            source_database=source_database,
            output_database=resolve_repo_path(args.qwen_database_output),
            embedder=qwen_embedder,
        )

    engine = VFXSearchEngine(str(database_path))
    print(f"[benchmark] Loaded {len(engine.database)} effects from {database_path}")
    print(f"[benchmark] embedding_mode={args.embedding_mode}")

    if qwen_embedder is None:
        embed_query = engine._embed_query
    else:
        embed_query = qwen_embedder.embed_query

    cache_path = resolve_repo_path(args.query_k_cache)
    query_k_cache = _load_query_k_cache(cache_path)
    llm_rate_limit_per_minute = max(0.0, float(args.llm_rate_limit_per_minute))
    llm_min_interval_seconds = 60.0 / llm_rate_limit_per_minute if llm_rate_limit_per_minute > 0 else 0.0

    suite_kwargs = dict(
        repeats=int(args.repeats),
        provider=provider,
        model=model,
        timeout_seconds=timeout_seconds,
        max_retries=max_retries,
        google_api_key=google_api_key,
        engine=engine,
        embed_query=embed_query,
        query_k_cache=query_k_cache,
        query_k_mode=args.query_k_mode,
        query_k_cache_path=cache_path,
        llm_min_interval_seconds=llm_min_interval_seconds,
    )

    suites: List[Dict[str, Any]] = []
    if args.suite_mode == "full":
        full_cases = _full_queries_from_database(engine)
        suites.append(_run_suite_with_embedder(suite_name=f"Full-{len(full_cases)}-By-ID", query_cases=full_cases, **suite_kwargs))
    else:
        suites.append(_run_suite_with_embedder(suite_name="Baseline-10", query_cases=_baseline_queries(), **suite_kwargs))
        suites.append(_run_suite_with_embedder(suite_name="Extended-10", query_cases=_extended_queries(), **suite_kwargs))
        suites.append(_run_suite_with_embedder(suite_name="Noisy-10", query_cases=_noisy_queries(), **suite_kwargs))

    _save_query_k_cache(cache_path, query_k_cache)

    report_path = resolve_repo_path(args.output_report)
    raw_path = resolve_repo_path(args.output_raw)
    write_report(report_path, suites)
    ensure_parent(raw_path)
    raw_path.write_text(
        json.dumps(
            {
                "embedding_mode": args.embedding_mode,
                "database_path": str(database_path),
                "query_k_mode": args.query_k_mode,
                "provider": provider,
                "model": model,
                "llm_rate_limit_per_minute": llm_rate_limit_per_minute,
                "suites": suites,
            },
            ensure_ascii=True,
            indent=2,
        ),
        encoding="utf-8",
    )

    print(f"\n[benchmark] Report: {report_path}")
    print(f"[benchmark] Raw: {raw_path}")
    print(f"[benchmark] Query-K cache: {cache_path}")
    for suite in suites:
        print(_suite_section(suite))


def main() -> None:
    run_from_namespace(build_parser().parse_args())


if __name__ == "__main__":
    main()
