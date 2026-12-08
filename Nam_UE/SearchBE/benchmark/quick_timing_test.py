"""Quick timing benchmark - runs searches with Ollama and prints timing."""
from __future__ import annotations

import sys
import time
from pathlib import Path

# Ensure Search BE is on sys.path
SEARCH_BE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SEARCH_BE_DIR.parent
if str(SEARCH_BE_DIR) not in sys.path:
    sys.path.insert(0, str(SEARCH_BE_DIR))

# Load .env
def _load_env():
    env = SEARCH_BE_DIR / ".env"
    if not env.exists():
        return
    import os
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v

_load_env()

from engine import VFXSearchEngine
from translator import LLMTranslator

# --- Config ---
DATABASE_PATH = r"F:\Data\MultiK"
PROVIDER = "ollama"
MODEL = "gemma4:31b"
TIMEOUT = 180
MAX_RETRIES = 1

QUERIES = [
    "fireball",
    "blue shield",
    "lightning strike",
]

def main():
    print("=" * 60)
    print("  VFX Search -- Quick Timing Benchmark")
    print("  Provider: {}  |  Model: {}".format(PROVIDER, MODEL))
    print("=" * 60)

    # 1. Database load timing
    t0 = time.perf_counter()
    engine = VFXSearchEngine(DATABASE_PATH)
    db_load_time = time.perf_counter() - t0
    print("\n[TIME] Database load: {:.3f}s  ({} effects)".format(db_load_time, len(engine.database)))

    # 2. Translator init
    translator = LLMTranslator(
        model_name=MODEL,
        provider=PROVIDER,
        timeout_seconds=TIMEOUT,
        max_retries=MAX_RETRIES,
    )

    # 3. Run queries
    translate_times = []
    search_times = []
    total_times = []

    print("\n" + "-" * 60)
    print("  Running {} queries...".format(len(QUERIES)))
    print("-" * 60 + "\n")

    for i, query in enumerate(QUERIES, 1):
        print("[{}/{}] Query: \"{}\"".format(i, len(QUERIES), query))

        # Translate text -> K
        t_start = time.perf_counter()
        query_k = translator.translate_text_to_k(query)
        t_translate = time.perf_counter() - t_start
        translate_times.append(t_translate)

        # Embed query
        query_s = engine._embed_query(query)

        # Search
        t_search_start = time.perf_counter()
        results = engine.search(
            query_text=query,
            query_s=query_s,
            query_k=query_k,
            w_s=0.3,
            w_k=0.7,
            top_k=5,
            llm_provider=PROVIDER,
            llm_model=MODEL,
            llm_timeout_seconds=TIMEOUT,
            llm_max_retries=MAX_RETRIES,
        )
        t_search = time.perf_counter() - t_search_start
        search_times.append(t_search)

        t_total = t_translate + t_search
        total_times.append(t_total)

        # Print results
        top1 = results[0] if results else {"id": "N/A", "distance": 1.0}
        print("  +-- Translate (LLM): {:.3f}s".format(t_translate))
        print("  +-- Search:          {:.3f}s".format(t_search))
        print("  +-- Total:           {:.3f}s".format(t_total))
        print("  +-- Top1: {} (dist={:.4f})".format(top1.get("id", "N/A"), top1.get("distance", 0)))

        # Show top 5
        for j, r in enumerate(results[:5], 1):
            print("       {}. {}  dist={:.4f}".format(j, r["id"], r["distance"]))
        print()

    # 4. Summary
    avg_translate = sum(translate_times) / len(translate_times)
    avg_search = sum(search_times) / len(search_times)
    avg_total = sum(total_times) / len(total_times)
    total_all = sum(total_times)

    print("=" * 60)
    print("  TIMING SUMMARY")
    print("=" * 60)
    print("  Queries run:              {}".format(len(QUERIES)))
    print("  Database effects:         {}".format(len(engine.database)))
    print("  Database load time:       {:.3f}s".format(db_load_time))
    print("  -------------------------------------")
    print("  Avg translate (LLM):      {:.3f}s".format(avg_translate))
    print("  Avg search (engine):      {:.3f}s".format(avg_search))
    print("  Avg total per query:      {:.3f}s".format(avg_total))
    print("  -------------------------------------")
    print("  Min translate:            {:.3f}s".format(min(translate_times)))
    print("  Max translate:            {:.3f}s".format(max(translate_times)))
    print("  Min search:               {:.3f}s".format(min(search_times)))
    print("  Max search:               {:.3f}s".format(max(search_times)))
    print("  -------------------------------------")
    print("  Total benchmark time:     {:.3f}s".format(total_all))
    print("=" * 60)


if __name__ == "__main__":
    main()
