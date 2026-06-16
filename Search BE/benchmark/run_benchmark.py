from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import shutil
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Sequence, Tuple

import requests


BENCHMARK_DIR = Path(__file__).resolve().parent
SEARCH_BE_DIR = BENCHMARK_DIR.parent
REPO_ROOT = SEARCH_BE_DIR.parent
if str(SEARCH_BE_DIR) not in sys.path:
    sys.path.insert(0, str(SEARCH_BE_DIR))

from engine import VFXSearchEngine
from k_menu import TAG_CATEGORIES, effect_k_to_menu, menu_options_from_database, menu_to_k, menu_to_query_label, normalize_menu


DEFAULT_ARTIFACT_DIR = "Search BE/benchmark_artifacts"
DEFAULT_SOURCE_DATABASE = "Search BE/benchmark_artifacts/database.local_gemma4_12b.generated.json"
DEFAULT_MULTIK_DIR = "Search BE/benchmark_artifacts/temp_multik_clean"
DEFAULT_FRAMES_DIR = "Unity CLI/VFXData/Frames"
DEFAULT_GEMMA_MODEL = "gemma4:12b"
DEFAULT_QWEN_MODEL = "qwen3-embedding:4b"
DEFAULT_QUERY_INSTRUCTION = "Retrieve Unity VFX particle effects relevant to the user query."
DEFAULT_PROMPT_LEVELS = "simple,medium,complex"
DEFAULT_K_LEVELS = "tags,core,full"
DEFAULT_FUSION_WEIGHTS = "0.7,0.3;0.5,0.5;0.3,0.7"
BASE_WEIGHT_SETTINGS: List[Tuple[str, float, float]] = [
    ("s_only", 1.0, 0.0),
    ("s_plus_k", 0.7, 0.3),
    ("s_plus_k", 0.5, 0.5),
    ("s_plus_k", 0.3, 0.7),
    ("k_only", 0.0, 1.0),
]


def resolve_repo_path(path_value: str | Path) -> Path:
    path = Path(path_value)
    if path.is_absolute():
        return path
    return (REPO_ROOT / path).resolve()


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def load_search_be_env() -> Dict[str, str]:
    dotenv_path = SEARCH_BE_DIR / ".env"
    if not dotenv_path.exists():
        return {}
    values: Dict[str, str] = {}
    for raw_line in dotenv_path.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip().lstrip("\ufeff")
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: Any) -> None:
    ensure_parent(path)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8")


def slug(value: str) -> str:
    return re.sub(r"[^\w.-]+", "_", str(value or "").strip()).strip("._-").lower() or "local_baseline"


def model_slug(value: str) -> str:
    return slug(str(value or "").replace(":", "_").replace("/", "_"))


def slug_from_database(path: Path) -> str:
    stem = path.stem
    stem = re.sub(r"^database[._-]?", "", stem)
    stem = re.sub(r"[.]?generated$", "", stem)
    stem = re.sub(r"[.]?qwen3_embedding_4b$", "", stem)
    return slug(stem)


def split_csv(value: str) -> List[str]:
    return [item.strip().lower() for item in str(value or "").split(",") if item.strip()]


def parse_weight_pairs(value: str) -> List[Tuple[float, float]]:
    pairs: List[Tuple[float, float]] = []
    for raw_pair in str(value or "").split(";"):
        raw_pair = raw_pair.strip()
        if not raw_pair:
            continue
        left, right = raw_pair.split(",", 1)
        pairs.append((float(left), float(right)))
    return pairs


def weight_slug(weights: List[Tuple[str, float, float]]) -> str:
    parts = []
    for mode, w_s, w_k in weights:
        if mode == "s_only":
            parts.append("s100")
        elif mode == "k_only":
            parts.append("k100")
        else:
            parts.append(f"s{int(round(w_s * 100)):02d}k{int(round(w_k * 100)):02d}")
    return "-".join(parts)


def build_run_detail(args: argparse.Namespace, run_name: str, case_suffix: str, weights: List[Tuple[str, float, float]]) -> str:
    pieces = [
        slug(run_name),
        f"semantic-{slug(args.semantic_source)}",
        f"vision-{model_slug(args.vision_model)}",
        f"embed-{model_slug(args.ollama_model)}",
        case_suffix.replace("_", "-"),
        f"top{int(args.top_k)}",
        weight_slug(weights),
    ]
    if int(args.max_effects) > 0:
        pieces.append(f"n{int(args.max_effects)}")
    return "__".join(piece for piece in pieces if piece)


def create_run_dir(artifact_dir: Path, detail: str, explicit_run_dir: str) -> Path:
    if str(explicit_run_dir or "").strip():
        run_dir = resolve_repo_path(explicit_run_dir)
        run_dir.mkdir(parents=True, exist_ok=True)
        return run_dir

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base = artifact_dir / f"{timestamp}__{detail}"
    run_dir = base
    suffix = 2
    while run_dir.exists():
        run_dir = artifact_dir / f"{timestamp}__{detail}__{suffix}"
        suffix += 1
    run_dir.mkdir(parents=True, exist_ok=False)
    return run_dir


def copy_stage_file(source: Path, destination: Path) -> Path:
    source = resolve_repo_path(source)
    destination = resolve_repo_path(destination)
    if source.resolve() == destination.resolve():
        return destination
    if not source.exists():
        raise FileNotFoundError(f"Stage source file not found: {source}")
    ensure_parent(destination)
    shutil.copy2(source, destination)
    return destination


def mirror_output_if_requested(stage_path: Path, output_value: str) -> None:
    if not str(output_value or "").strip():
        return
    destination = resolve_repo_path(output_value)
    if stage_path.resolve() == destination.resolve():
        return
    ensure_parent(destination)
    shutil.copy2(stage_path, destination)


def effect_id_words(effect_id: str) -> str:
    text = str(effect_id or "").replace("_", " ")
    text = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", text)
    return re.sub(r"\s+", " ", text).strip().lower() or "vfx effect"


def load_effects(path: Path) -> List[Dict[str, Any]]:
    payload = load_json(path)
    if isinstance(payload, dict) and isinstance(payload.get("effects"), list):
        return [effect for effect in payload["effects"] if isinstance(effect, dict)]
    if isinstance(payload, list):
        return [effect for effect in payload if isinstance(effect, dict)]
    raise ValueError(f"Unsupported Stage2 database format: {path}")


def effect_description(effect: Dict[str, Any]) -> str:
    s = effect.get("S", {}) if isinstance(effect.get("S"), dict) else {}
    description = re.sub(r"\s+", " ", str(s.get("description", "") or "").strip())
    return description or effect_id_words(str(effect.get("id", "") or "vfx effect"))


def first_sentence(text: str, max_chars: int = 220) -> str:
    clean = re.sub(r"\s+", " ", str(text or "").strip())
    match = re.search(r"(?<=[.!?])\s+", clean)
    if match:
        clean = clean[: match.start()].strip()
    if len(clean) > max_chars:
        clean = clean[:max_chars].rsplit(" ", 1)[0].strip() + "."
    return clean or "vfx effect"


def words(values: Iterable[Any]) -> List[str]:
    out: List[str] = []
    for value in values:
        text = str(value or "").strip().lower()
        if text and text not in out:
            out.append(text)
    return out


def simple_prompt(effect: Dict[str, Any], menu: Dict[str, Any]) -> str:
    tags = menu.get("tags", {}) if isinstance(menu.get("tags"), dict) else {}
    candidates: List[str] = []
    for category in ("color", "element", "type", "motion", "shape"):
        candidates.extend(words(tags.get(category, []))[:1])
    if not candidates:
        candidates = effect_id_words(str(effect.get("id", ""))).split()[:4]
    return " ".join(candidates[:5]) or "vfx effect"


def prompt_for_level(effect: Dict[str, Any], menu: Dict[str, Any], level: str) -> str:
    description = effect_description(effect)
    if level == "simple":
        return simple_prompt(effect, menu)
    if level == "medium":
        return first_sentence(description)
    if level == "complex":
        return description
    raise ValueError(f"Unsupported prompt level: {level}")


def menu_for_level(menu: Dict[str, Any], level: str) -> Dict[str, Any]:
    full = normalize_menu(menu)
    if level == "full":
        return full

    out = {
        "tags": {category: list(full["tags"].get(category, [])) for category in TAG_CATEGORIES},
        "shape": "",
        "role": "",
        "duration": "",
        "speed": "",
        "motion": "",
        "color": "",
        "countCurve": "",
        "componentCount": "",
    }
    if level == "tags":
        return normalize_menu(out)
    if level == "core":
        for key in ("shape", "role", "duration", "speed", "motion", "color"):
            out[key] = full.get(key, "")
        return normalize_menu(out)
    raise ValueError(f"Unsupported K-menu level: {level}")


def build_cases(effects: List[Dict[str, Any]], prompt_levels: List[str], k_levels: List[str]) -> List[Dict[str, Any]]:
    cases: List[Dict[str, Any]] = []
    for effect in effects:
        effect_id = str(effect.get("id", "")).strip()
        if not effect_id:
            continue
        base_menu = effect_k_to_menu(effect.get("K", {}))
        for prompt_level in prompt_levels:
            query_text = prompt_for_level(effect, base_menu, prompt_level)
            for k_level in k_levels:
                cases.append(
                    {
                        "id": effect_id,
                        "query_type": f"s-{prompt_level}__k-{k_level}",
                        "query_text": query_text,
                        "strict_targets": [effect_id],
                        "relaxed_targets": [effect_id],
                        "k_menu": menu_for_level(base_menu, k_level),
                    }
                )
    return cases


def build_or_load_cases(args: argparse.Namespace, database_path: Path, cases_path: Path) -> List[Dict[str, Any]]:
    if cases_path.exists() and not args.force_cases:
        payload = load_json(cases_path)
        if not isinstance(payload, list):
            raise ValueError(f"Cases file must contain a JSON list: {cases_path}")
        print(f"[cases] Reusing {len(payload)} cases: {cases_path}")
        return [case for case in payload if isinstance(case, dict)]

    effects = load_effects(database_path)
    if args.max_effects > 0:
        effects = effects[: args.max_effects]
    prompt_levels = split_csv(args.prompt_levels)
    k_levels = split_csv(args.k_levels)
    cases = build_cases(effects, prompt_levels, k_levels)
    write_json(cases_path, cases)
    print(f"[cases] Built {len(cases)} cases from {len(effects)} effects: {cases_path}")
    return cases


class OllamaEmbedder:
    def __init__(
        self,
        *,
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
        clean = str(text or "vfx effect").strip() or "vfx effect"
        if not self.query_instruction:
            return clean
        return f"Instruct: {self.query_instruction}\nQuery: {clean}"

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
        return [[float(x) for x in embedding] for embedding in embeddings]

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        out: List[List[float]] = []
        for start in range(0, len(texts), self.batch_size):
            out.extend(self._embed_batch(texts[start : start + self.batch_size]))
        return out

    def embed_query(self, text: str) -> List[float]:
        return self._embed_batch([self._format_query(text)])[0]


def hash_text(text: str) -> str:
    return hashlib.sha256(str(text or "").encode("utf-8")).hexdigest()


def load_jsonl(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    rows: List[Dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict):
            rows.append(item)
    return rows


def append_jsonl(path: Path, row: Dict[str, Any]) -> None:
    ensure_parent(path)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def load_embedding_checkpoint(path: Path) -> Dict[str, List[float]]:
    cache: Dict[str, List[float]] = {}
    for row in load_jsonl(path):
        key = str(row.get("key", ""))
        embedding = row.get("embedding")
        if key and isinstance(embedding, list):
            cache[key] = [float(x) for x in embedding]
    return cache


def write_qwen_database(
    *,
    source_database: Path,
    output_database: Path,
    embedder: OllamaEmbedder,
    checkpoint_path: Path,
    force: bool,
) -> Path:
    if output_database.exists() and not force:
        print(f"[embed] Reusing Qwen database: {output_database}")
        return output_database

    source = load_json(source_database)
    effects = source.get("effects") if isinstance(source, dict) else None
    if not isinstance(effects, list):
        raise ValueError(f"Qwen embedding requires a Stage2 database with effects: {source_database}")

    checkpoint = {} if force else load_embedding_checkpoint(checkpoint_path)
    descriptions = [effect_description(effect) for effect in effects]
    keys = [f"{effect.get('id', idx)}::{hash_text(description)}" for idx, (effect, description) in enumerate(zip(effects, descriptions))]

    missing_indices = [idx for idx, key in enumerate(keys) if key not in checkpoint]
    print(f"[embed] Qwen document embeddings: {len(effects) - len(missing_indices)}/{len(effects)} cached")
    for batch_start in range(0, len(missing_indices), embedder.batch_size):
        batch_indices = missing_indices[batch_start : batch_start + embedder.batch_size]
        batch_texts = [descriptions[idx] for idx in batch_indices]
        batch_embeddings = embedder.embed_documents(batch_texts)
        for idx, embedding in zip(batch_indices, batch_embeddings):
            row = {"key": keys[idx], "id": str(effects[idx].get("id", "")), "embedding": embedding}
            checkpoint[keys[idx]] = embedding
            append_jsonl(checkpoint_path, row)
        print(f"[embed] Cached {min(batch_start + len(batch_indices), len(missing_indices))}/{len(missing_indices)} missing embeddings")

    out = copy.deepcopy(source)
    out["version"] = f"{source.get('version', '2.0')}-qwen3-embedding-4b"
    out["embeddingProvider"] = {
        "type": "ollama",
        "model": embedder.model,
        "source": "S.description",
    }
    for idx, effect in enumerate(out["effects"]):
        s = effect.setdefault("S", {})
        s["embedding"] = checkpoint[keys[idx]]
        s["embeddingModel"] = embedder.model
        s["embeddingSource"] = "S.description"

    write_json(output_database, out)
    print(f"[embed] Wrote Qwen database: {output_database}")
    return output_database


def load_query_embedding_cache(path: Path) -> Dict[str, List[float]]:
    return load_embedding_checkpoint(path)


def cached_query_embedder(embedder: OllamaEmbedder, cache_path: Path) -> Callable[[str], List[float]]:
    cache = load_query_embedding_cache(cache_path)

    def embed(text: str) -> List[float]:
        key = hash_text(text)
        cached = cache.get(key)
        if cached is not None:
            return cached
        embedding = embedder.embed_query(text)
        cache[key] = embedding
        append_jsonl(cache_path, {"key": key, "text": text, "embedding": embedding})
        return embedding

    return embed


def score_from_distance(distance: float) -> float:
    return max(0.0, min(1.0, 1.0 - float(distance)))


def hit_at_k(ids: Sequence[str], targets: Sequence[str], k: int) -> float:
    target_set = {str(target) for target in targets}
    return 1.0 if any(str(item) in target_set for item in ids[:k]) else 0.0


def mrr_at_k(ids: Sequence[str], targets: Sequence[str], k: int) -> float:
    target_set = {str(target) for target in targets}
    for idx, item in enumerate(ids[:k], start=1):
        if str(item) in target_set:
            return 1.0 / idx
    return 0.0


def row_key(case_index: int, mode: str, w_s: float, w_k: float, repeat: int) -> str:
    return f"{case_index}|{mode}|{w_s:.6f}|{w_k:.6f}|{repeat}"


def mean(rows: List[Dict[str, Any]], key: str) -> float:
    if not rows:
        return 0.0
    return float(statistics.mean(float(row.get(key, 0.0)) for row in rows))


def summarize_group(rows: List[Dict[str, Any]], suite: str, mode: str, w_s: float, w_k: float) -> Dict[str, Any]:
    total_search_seconds = sum(float(row.get("search_seconds", 0.0)) for row in rows)
    return {
        "suite": suite,
        "mode": mode,
        "w_s": w_s,
        "w_k": w_k,
        "runs": len(rows),
        "total_search_seconds": total_search_seconds,
        "avg_search_seconds": total_search_seconds / len(rows) if rows else 0.0,
        "avg_top1_score": mean(rows, "top1_score"),
        "avg_top1_distance": mean(rows, "top1_distance"),
        "strict_hit@1": mean(rows, "strict_hit@1"),
        "strict_hit@3": mean(rows, "strict_hit@3"),
        "strict_mrr@5": mean(rows, "strict_mrr@5"),
        "relaxed_hit@1": mean(rows, "relaxed_hit@1"),
        "relaxed_hit@3": mean(rows, "relaxed_hit@3"),
        "relaxed_mrr@5": mean(rows, "relaxed_mrr@5"),
    }


def write_progress(
    path: Path,
    *,
    status: str,
    current_task: str,
    completed_rows: int,
    total_rows: int,
    started_at: float,
    rows_jsonl: Path,
    query_embedding_cache: Path,
) -> None:
    elapsed = max(0.001, time.perf_counter() - started_at)
    rate = completed_rows / elapsed
    remaining = max(0, total_rows - completed_rows)
    write_json(
        path,
        {
            "status": status,
            "current_task": current_task,
            "completed_rows": completed_rows,
            "total_rows": total_rows,
            "elapsed_seconds": elapsed,
            "rows_per_second": rate,
            "eta_seconds": remaining / rate if rate > 0 else None,
            "rows_jsonl": str(rows_jsonl),
            "query_embedding_cache": str(query_embedding_cache),
            "updated_at_epoch": time.time(),
        },
    )


def build_weight_settings(fusion_weights: str) -> List[Tuple[str, float, float]]:
    out: List[Tuple[str, float, float]] = [("s_only", 1.0, 0.0)]
    out.extend(("s_plus_k", w_s, w_k) for w_s, w_k in parse_weight_pairs(fusion_weights))
    out.append(("k_only", 0.0, 1.0))
    return out or BASE_WEIGHT_SETTINGS


def run_search_rows(
    *,
    engine: VFXSearchEngine,
    cases: List[Dict[str, Any]],
    embed_query: Callable[[str], List[float]],
    rows_path: Path,
    progress_path: Path,
    query_embedding_cache_path: Path,
    weights: List[Tuple[str, float, float]],
    repeats: int,
    top_k: int,
    progress_every: int,
    force: bool,
) -> List[Dict[str, Any]]:
    if force and rows_path.exists():
        rows_path.write_text("", encoding="utf-8")

    rows = load_jsonl(rows_path)
    completed = {str(row.get("row_key", "")) for row in rows if row.get("row_key")}
    total_rows = len(cases) * len(weights) * max(1, repeats)
    started_at = time.perf_counter()
    completed_count = len(completed)
    write_progress(
        progress_path,
        status="running",
        current_task="resume" if completed_count else "start",
        completed_rows=completed_count,
        total_rows=total_rows,
        started_at=started_at,
        rows_jsonl=rows_path,
        query_embedding_cache=query_embedding_cache_path,
    )

    for case_index, case in enumerate(cases):
        query_text = str(case.get("query_text", "") or "")
        strict_targets = [str(x) for x in case.get("strict_targets", [])]
        relaxed_targets = [str(x) for x in case.get("relaxed_targets", strict_targets)]
        query_k = menu_to_k(case.get("k_menu") if isinstance(case.get("k_menu"), dict) else {})
        query_s: List[float] | None = None

        for mode, w_s, w_k in weights:
            if mode in {"s_only", "s_plus_k"} and query_s is None:
                query_s = embed_query(query_text)
            for repeat in range(1, max(1, repeats) + 1):
                key = row_key(case_index, mode, w_s, w_k, repeat)
                if key in completed:
                    continue

                if mode == "s_only":
                    search_s, search_k = query_s, None
                elif mode == "k_only":
                    search_s, search_k = None, query_k
                else:
                    search_s, search_k = query_s, query_k

                search_started = time.perf_counter()
                results = engine.search(
                    query_text=None,
                    query_s=search_s,
                    query_k=search_k,
                    w_s=w_s,
                    w_k=w_k,
                    top_k=top_k,
                )
                search_seconds = time.perf_counter() - search_started
                top_ids = [str(result.get("id", "N/A")) for result in results]
                top1 = results[0] if results else {"id": "N/A", "distance": 1.0, "d_sem": 0.0, "d_kin": 0.0}
                top1_distance = float(top1.get("distance", 1.0))
                row = {
                    "row_key": key,
                    "case_index": case_index,
                    "suite": "PromptK",
                    "mode": mode,
                    "query_type": str(case.get("query_type", "")),
                    "query_text": query_text,
                    "menu_label": menu_to_query_label(case.get("k_menu", {})),
                    "repeat": repeat,
                    "w_s": float(w_s),
                    "w_k": float(w_k),
                    "top1_id": str(top1.get("id", "N/A")),
                    "top5_ids": top_ids,
                    "top1_distance": top1_distance,
                    "top1_score": score_from_distance(top1_distance),
                    "top1_d_sem": float(top1.get("d_sem", 0.0)),
                    "top1_d_kin": float(top1.get("d_kin", 0.0)),
                    "search_seconds": search_seconds,
                    "strict_targets": strict_targets,
                    "relaxed_targets": relaxed_targets,
                    "strict_hit@1": hit_at_k(top_ids, strict_targets, 1),
                    "strict_hit@3": hit_at_k(top_ids, strict_targets, 3),
                    "strict_mrr@5": mrr_at_k(top_ids, strict_targets, 5),
                    "relaxed_hit@1": hit_at_k(top_ids, relaxed_targets, 1),
                    "relaxed_hit@3": hit_at_k(top_ids, relaxed_targets, 3),
                    "relaxed_mrr@5": mrr_at_k(top_ids, relaxed_targets, 5),
                }
                append_jsonl(rows_path, row)
                rows.append(row)
                completed.add(key)
                completed_count += 1
                if completed_count % max(1, progress_every) == 0:
                    write_progress(
                        progress_path,
                        status="running",
                        current_task=f"case {case_index + 1}/{len(cases)} {mode} {w_s:.1f}/{w_k:.1f}",
                        completed_rows=completed_count,
                        total_rows=total_rows,
                        started_at=started_at,
                        rows_jsonl=rows_path,
                        query_embedding_cache=query_embedding_cache_path,
                    )

    write_progress(
        progress_path,
        status="complete",
        current_task="complete",
        completed_rows=len(completed),
        total_rows=total_rows,
        started_at=started_at,
        rows_jsonl=rows_path,
        query_embedding_cache=query_embedding_cache_path,
    )
    return rows


def build_results(rows: List[Dict[str, Any]], weights: List[Tuple[str, float, float]]) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    for mode, w_s, w_k in weights:
        group = [
            row
            for row in rows
            if str(row.get("mode")) == mode
            and abs(float(row.get("w_s", -1.0)) - w_s) < 1e-9
            and abs(float(row.get("w_k", -1.0)) - w_k) < 1e-9
        ]
        results.append(
            {
                "summary": summarize_group(group, "PromptK", mode, w_s, w_k),
                "rows": group,
            }
        )
    return results


def write_report(path: Path, payload: Dict[str, Any]) -> None:
    lines: List[str] = []
    lines.append("# Local Qwen3 + Gemma4 Baseline Benchmark")
    lines.append("")
    lines.append(f"- Run detail: `{payload.get('run_detail', '')}`")
    lines.append(f"- Run folder: `{payload.get('run_dir', '')}`")
    lines.append(f"- Source database: `{payload.get('source_database_path', '')}`")
    lines.append(f"- Qwen database: `{payload.get('database_path', '')}`")
    lines.append(f"- Effects: `{payload.get('effect_count', 0)}`")
    lines.append(f"- Cases: `{payload.get('case_count', 0)}`")
    lines.append(f"- Vision model: `{payload.get('vision_model', '')}`")
    lines.append(f"- Embedding model: `{payload.get('embedding_model', '')}`")
    lines.append(f"- Rows JSONL: `{payload.get('rows_jsonl', '')}`")
    lines.append(f"- Progress: `{payload.get('progress_path', '')}`")
    lines.append("")
    timing = payload.get("timing", {})
    if isinstance(timing, dict):
        lines.append("## Timing")
        lines.append("")
        lines.append(f"- Total wall time: `{float(timing.get('total_wall_seconds', 0.0)):.2f}` seconds")
        lines.append(f"- Database stage: `{float(timing.get('database_stage_seconds', 0.0)):.2f}` seconds")
        lines.append(f"- Qwen embedding stage: `{float(timing.get('qwen_embedding_stage_seconds', 0.0)):.2f}` seconds")
        lines.append(f"- Case stage: `{float(timing.get('case_stage_seconds', 0.0)):.2f}` seconds")
        lines.append(f"- Benchmark stage: `{float(timing.get('benchmark_stage_seconds', 0.0)):.2f}` seconds")
        lines.append(f"- Average search: `{float(timing.get('avg_search_seconds', 0.0)):.4f}` seconds")
        lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append("| Mode | wS | wK | Strict@1 | Strict@3 | MRR@5 | Avg score | Avg search (s) | Runs |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for result in payload.get("results", []):
        summary = result.get("summary", {})
        lines.append(
            "| {mode} | {ws:.1f} | {wk:.1f} | {h1:.3f} | {h3:.3f} | {mrr:.3f} | {score:.3f} | {lat:.4f} | {runs} |".format(
                mode=summary.get("mode", ""),
                ws=float(summary.get("w_s", 0.0)),
                wk=float(summary.get("w_k", 0.0)),
                h1=float(summary.get("strict_hit@1", 0.0)),
                h3=float(summary.get("strict_hit@3", 0.0)),
                mrr=float(summary.get("strict_mrr@5", 0.0)),
                score=float(summary.get("avg_top1_score", 0.0)),
                lat=float(summary.get("avg_search_seconds", 0.0)),
                runs=int(summary.get("runs", 0)),
            )
        )
    lines.append("")
    lines.append("## Notes")
    lines.append("")
    lines.append("- `s_only` uses Qwen3 query embeddings against stored `S.description` embeddings.")
    lines.append("- `k_only` uses the explicit K-menu converted to the structured K query.")
    lines.append("- `s_plus_k` follows the documented weighted fusion of semantic and kinematic distances.")
    lines.append("- The `.rows.jsonl`, `.query_embeddings.jsonl`, and `.progress.json` files are the checkpoint surface for interrupted local runs.")
    ensure_parent(path)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_local_conversion(args: argparse.Namespace, output_database: Path, run_dir: Path, run_name: str) -> Path:
    if output_database.exists() and not args.force_database:
        print(f"[database] Reusing source database: {output_database}")
        return output_database

    from convert_be import build_parser as build_convert_parser
    from convert_be import run_conversion

    per_effect_dir = run_dir / "01_source_database_per_effect"
    contact_sheet_dir = run_dir / "01_source_contact_sheets"
    convert_args = [
        "--multik-dir",
        str(resolve_repo_path(args.multik_dir)),
        "--frames-dir",
        str(resolve_repo_path(args.frames_dir)),
        "--output",
        str(output_database),
        "--output-per-effect-dir",
        str(per_effect_dir),
        "--provider",
        "ollama",
        "--model",
        args.vision_model,
        "--max-frames",
        str(args.vision_max_frames),
        "--frame-input-mode",
        "contact-sheet",
        "--contact-sheet-dir",
        str(contact_sheet_dir),
        "--contact-sheet-layout",
        args.contact_sheet_layout,
        "--contact-sheet-view-count",
        str(args.contact_sheet_view_count),
        "--contact-sheet-rows",
        str(args.contact_sheet_rows),
        "--timeout-seconds",
        str(args.vision_timeout_seconds),
        "--max-retries",
        str(args.vision_max_retries),
        "--rate-limit-per-minute",
        str(args.vision_rate_limit_per_minute),
        "--ollama-num-ctx",
        str(args.vision_ollama_num_ctx),
    ]
    if args.max_effects > 0:
        convert_args.extend(["--max-effects", str(args.max_effects)])
    if not args.force_database:
        convert_args.append("--resume-existing")

    print(f"[database] Building local Gemma database with {args.vision_model}")
    run_conversion(build_convert_parser().parse_args(convert_args))
    return output_database


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Run the current local baseline benchmark: Gemma4:12b S descriptions, "
            "Qwen3 Ollama embeddings, explicit K-menu cases, and S/K fusion."
        )
    )
    parser.add_argument("--artifact-dir", default=DEFAULT_ARTIFACT_DIR)
    parser.add_argument("--run-dir", default="", help="Existing benchmark run folder to resume/use. Default creates a new detail-named folder.")
    parser.add_argument("--name", default="", help="Run name for generated artifacts.")
    parser.add_argument("--semantic-source", choices=["existing", "local"], default="existing")
    parser.add_argument("--database-path", default=DEFAULT_SOURCE_DATABASE, help="Existing or generated Stage2 S database.")
    parser.add_argument("--force-database", action="store_true", help="Regenerate the local Gemma S database.")
    parser.add_argument("--multik-dir", default=DEFAULT_MULTIK_DIR)
    parser.add_argument("--frames-dir", default=DEFAULT_FRAMES_DIR)
    parser.add_argument("--vision-model", default=DEFAULT_GEMMA_MODEL)
    parser.add_argument("--vision-timeout-seconds", type=int, default=900)
    parser.add_argument("--vision-max-retries", type=int, default=2)
    parser.add_argument("--vision-max-frames", type=int, default=0)
    parser.add_argument("--vision-rate-limit-per-minute", type=float, default=0.0)
    parser.add_argument("--vision-ollama-num-ctx", type=int, default=8192)
    parser.add_argument("--contact-sheet-layout", choices=["view-timelines", "time-rows"], default="view-timelines")
    parser.add_argument("--contact-sheet-view-count", type=int, default=8)
    parser.add_argument("--contact-sheet-rows", type=int, default=8)
    parser.add_argument("--cases-path", default="")
    parser.add_argument("--force-cases", action="store_true")
    parser.add_argument("--max-effects", type=int, default=0, help="Limit effects/cases for smoke tests. 0 = all.")
    parser.add_argument("--prompt-levels", default=DEFAULT_PROMPT_LEVELS)
    parser.add_argument("--k-levels", default=DEFAULT_K_LEVELS)
    parser.add_argument("--qwen-database-path", default="")
    parser.add_argument("--reembed-qwen", action="store_true")
    parser.add_argument("--ollama-url", default=os.getenv("OLLAMA_URL", "http://localhost:11434"))
    parser.add_argument("--ollama-model", default=os.getenv("OLLAMA_EMBED_MODEL", DEFAULT_QWEN_MODEL))
    parser.add_argument("--embedding-timeout-seconds", type=int, default=900)
    parser.add_argument("--embedding-batch-size", type=int, default=4)
    parser.add_argument("--ollama-num-ctx", type=int, default=2048)
    parser.add_argument("--query-instruction", default=DEFAULT_QUERY_INSTRUCTION)
    parser.add_argument("--fusion-weights", default=DEFAULT_FUSION_WEIGHTS)
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--progress-every", type=int, default=100)
    parser.add_argument("--force-benchmark", action="store_true", help="Restart row checkpoints instead of resuming them.")
    parser.add_argument("--skip-benchmark", action="store_true", help="Build/reuse database and cases but do not run searches.")
    parser.add_argument("--output-raw", default="", help="Optional mirror copy path. Canonical raw output stays in the run folder.")
    parser.add_argument("--output-report", default="", help="Optional mirror copy path. Canonical report stays in the run folder.")
    parser.add_argument("--output-menu-options", default="", help="Optional mirror copy path. Canonical menu options stay in the run folder.")
    return parser


def run_from_namespace(args: argparse.Namespace) -> Path | None:
    for key, value in load_search_be_env().items():
        if key and key not in os.environ:
            os.environ[key] = value

    pipeline_started = time.perf_counter()
    artifact_dir = resolve_repo_path(args.artifact_dir)
    artifact_dir.mkdir(parents=True, exist_ok=True)
    input_database = resolve_repo_path(args.database_path)
    run_name = slug(args.name) if args.name else slug_from_database(input_database)
    case_suffix = f"s{len(split_csv(args.prompt_levels))}_k{len(split_csv(args.k_levels))}"
    weights = build_weight_settings(args.fusion_weights)
    run_detail = build_run_detail(args, run_name, case_suffix, weights)
    run_dir = create_run_dir(artifact_dir, run_detail, args.run_dir)

    source_database = run_dir / f"01_source_database.{model_slug(args.vision_model)}.json"
    cases_path = run_dir / f"02_prompt_k_cases.{case_suffix}.json"
    qwen_database = run_dir / f"03_qwen_database.{model_slug(args.ollama_model)}.json"
    embedding_checkpoint = run_dir / "03_qwen_database_embeddings.checkpoint.jsonl"
    raw_path = run_dir / "04_benchmark_raw.json"
    rows_path = run_dir / "04_benchmark_rows.jsonl"
    progress_path = run_dir / "04_benchmark_progress.json"
    query_embedding_cache = run_dir / "04_query_embeddings.checkpoint.jsonl"
    report_path = run_dir / "05_benchmark_report.md"
    options_path = run_dir / "06_k_menu_options.json"
    timing_path = run_dir / "07_pipeline_timing.json"
    manifest_path = run_dir / "00_run_manifest.json"

    print(f"[benchmark] Run folder: {run_dir}")

    database_started = time.perf_counter()
    if args.semantic_source == "local":
        source_database = run_local_conversion(args, source_database, run_dir, run_name)
    else:
        if input_database.exists():
            source_database = copy_stage_file(input_database, source_database)
        elif source_database.exists():
            print(f"[database] Reusing source database from run folder: {source_database}")
        else:
            raise FileNotFoundError(f"Database not found: {input_database}. Use --semantic-source local to build it.")
    database_stage_seconds = time.perf_counter() - database_started

    if args.cases_path and not args.force_cases:
        cases_path = copy_stage_file(resolve_repo_path(args.cases_path), cases_path)
    cases_started = time.perf_counter()
    cases = build_or_load_cases(args, source_database, cases_path)
    case_stage_seconds = time.perf_counter() - cases_started

    if args.qwen_database_path and not args.reembed_qwen:
        qwen_database = copy_stage_file(resolve_repo_path(args.qwen_database_path), qwen_database)
    embedder = OllamaEmbedder(
        model=args.ollama_model,
        base_url=args.ollama_url,
        timeout_seconds=args.embedding_timeout_seconds,
        batch_size=args.embedding_batch_size,
        query_instruction=args.query_instruction,
        num_ctx=args.ollama_num_ctx,
    )
    qwen_started = time.perf_counter()
    qwen_database = write_qwen_database(
        source_database=source_database,
        output_database=qwen_database,
        embedder=embedder,
        checkpoint_path=embedding_checkpoint,
        force=args.reembed_qwen,
    )
    qwen_embedding_stage_seconds = time.perf_counter() - qwen_started

    manifest = {
        "run_detail": run_detail,
        "run_name": run_name,
        "run_dir": str(run_dir),
        "pipeline": "local_gemma4_qwen3_prompt_k",
        "semantic_source": args.semantic_source,
        "vision_model": args.vision_model,
        "embedding_model": args.ollama_model,
        "case_suffix": case_suffix,
        "prompt_levels": split_csv(args.prompt_levels),
        "k_levels": split_csv(args.k_levels),
        "weights": [{"mode": mode, "w_s": w_s, "w_k": w_k} for mode, w_s, w_k in weights],
        "top_k": args.top_k,
        "repeats": args.repeats,
        "max_effects": args.max_effects,
        "input_database": str(input_database),
        "stage_files": {
            "01_source_database": str(source_database),
            "02_prompt_k_cases": str(cases_path),
            "03_qwen_database": str(qwen_database),
            "03_qwen_embedding_checkpoint": str(embedding_checkpoint),
            "04_benchmark_raw": str(raw_path),
            "04_benchmark_rows": str(rows_path),
            "04_benchmark_progress": str(progress_path),
            "04_query_embedding_checkpoint": str(query_embedding_cache),
            "05_benchmark_report": str(report_path),
            "06_k_menu_options": str(options_path),
            "07_pipeline_timing": str(timing_path),
        },
    }
    write_json(manifest_path, manifest)

    if args.skip_benchmark:
        print(f"[benchmark] Source database: {source_database}")
        print(f"[benchmark] Qwen database: {qwen_database}")
        print(f"[benchmark] Cases: {cases_path}")
        print(f"[benchmark] Manifest: {manifest_path}")
        return None

    benchmark_started = time.perf_counter()
    engine = VFXSearchEngine(str(qwen_database))
    rows = run_search_rows(
        engine=engine,
        cases=cases,
        embed_query=cached_query_embedder(embedder, query_embedding_cache),
        rows_path=rows_path,
        progress_path=progress_path,
        query_embedding_cache_path=query_embedding_cache,
        weights=weights,
        repeats=args.repeats,
        top_k=args.top_k,
        progress_every=args.progress_every,
        force=args.force_benchmark,
    )
    benchmark_stage_seconds = time.perf_counter() - benchmark_started
    results = build_results(rows, weights)
    total_search_seconds = sum(float(row.get("search_seconds", 0.0)) for row in rows)
    timing = {
        "database_stage_seconds": database_stage_seconds,
        "qwen_embedding_stage_seconds": qwen_embedding_stage_seconds,
        "case_stage_seconds": case_stage_seconds,
        "benchmark_stage_seconds": benchmark_stage_seconds,
        "total_wall_seconds": time.perf_counter() - pipeline_started,
        "total_search_seconds": total_search_seconds,
        "search_run_count": len(rows),
        "avg_search_seconds": total_search_seconds / len(rows) if rows else 0.0,
    }
    payload = {
        "pipeline": "local_gemma4_qwen3_prompt_k",
        "run_detail": run_detail,
        "run_dir": str(run_dir),
        "manifest_path": str(manifest_path),
        "source_database_path": str(source_database),
        "database_path": str(qwen_database),
        "cases_path": str(cases_path),
        "effect_count": len(engine.database),
        "case_count": len(cases),
        "vision_model": args.vision_model,
        "embedding_model": args.ollama_model,
        "semantic_source": args.semantic_source,
        "prompt_levels": split_csv(args.prompt_levels),
        "k_levels": split_csv(args.k_levels),
        "top_k": args.top_k,
        "repeats": args.repeats,
        "rows_jsonl": str(rows_path),
        "progress_path": str(progress_path),
        "query_embedding_cache": str(query_embedding_cache),
        "embedding_checkpoint": str(embedding_checkpoint),
        "timing": timing,
        "results": results,
    }
    write_json(raw_path, payload)
    write_report(report_path, payload)
    write_json(options_path, menu_options_from_database(engine.database))
    write_json(timing_path, timing)
    mirror_output_if_requested(raw_path, args.output_raw)
    mirror_output_if_requested(report_path, args.output_report)
    mirror_output_if_requested(options_path, args.output_menu_options)

    print(f"[benchmark] Report: {report_path}")
    print(f"[benchmark] Raw: {raw_path}")
    print(f"[benchmark] Rows: {rows_path}")
    print(f"[benchmark] Progress: {progress_path}")
    print(f"[benchmark] Menu options: {options_path}")
    print(f"[benchmark] Timing: {timing_path}")
    return raw_path


def main() -> None:
    run_from_namespace(build_parser().parse_args())


if __name__ == "__main__":
    main()
