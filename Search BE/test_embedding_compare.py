"""
Compare search quality: hashed embedding vs Qwen3-VL (when available).
Run: python test_embedding_compare.py
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))

from engine import VFXSearchEngine

QUERIES = [
    ("fireball",                    ["FX_Fireball"]),
    ("orange shield",               ["Shield01_Orange"]),
    ("lightning strike",            ["vfxgraph_LightningStrike07_blue", "vfx_Electricity_Burst_v2"]),
    ("green hit",                   ["FX_Green_Hit"]),
    ("purple portal",               ["vfx_ArcanePortal_v1_purple", "vfx_Portal_v6"]),
    ("sword slash attack",          ["vfx_SwordVFX_v4", "vfx_Slash_v2_03", "FX_Orange_Slash_1"]),
    ("meteor rain fire",            ["vfx_MeteorRain_v4"]),
    ("blue level up glow",          ["vfx_LevelUp_v2_blue"]),
    ("dark oil burst",              ["vfx_DarkOil_Burst_v1"]),
    ("earth rock pillar",           ["vfxgraph_Earthbender_v7"]),
    ("electric arc beam",           ["vfx_ElectricArc_v1", "vfx_StylizedBeam_simple"]),
    ("arcane tornado swirl",        ["vfx_ArcaneTornado_v1"]),
    ("muzzle flash gun",            ["vfx_MuzzleFlash_v1"]),
    ("blue tsunami wave",           ["vfx_TsunamiWave_v2_blue"]),
    ("purple trail magic",          ["vfx_SC_Trail_Purple_v1"]),
]

WEIGHT_CONFIGS = [
    ("S only",  1.0, 0.0),
    ("S=0.7",   0.7, 0.3),
    ("S=0.3",   0.3, 0.7),
    ("K only",  0.0, 1.0),
]


def run_test(engine, label, embed_fn):
    print(f"\n{'='*70}")
    print(f"  {label}")
    print(f"{'='*70}")

    stats = {cfg[0]: {"hit1": 0, "hit3": 0, "hit5": 0} for cfg in WEIGHT_CONFIGS}
    total = len(QUERIES)

    for query, targets in QUERIES:
        query_s = embed_fn(query)

        for cfg_name, w_s, w_k in WEIGHT_CONFIGS:
            results = engine.search(
                query_text=query,
                query_s=query_s,
                w_s=w_s, w_k=w_k, top_k=5,
                llm_provider="google_ai_studio",
                llm_model="gemma-4-31b-it",
                google_api_key=os.environ.get("GOOGLE_API_KEY", ""),
            )
            top_ids = [r["id"] for r in results]
            target_set = set(targets)

            hit1 = any(x in target_set for x in top_ids[:1])
            hit3 = any(x in target_set for x in top_ids[:3])
            hit5 = any(x in target_set for x in top_ids[:5])

            stats[cfg_name]["hit1"] += hit1
            stats[cfg_name]["hit3"] += hit3
            stats[cfg_name]["hit5"] += hit5

            if cfg_name == "S=0.3":
                marker = "HIT" if hit1 else ("top3" if hit3 else ("top5" if hit5 else "MISS"))
                print(f"  {query:30s} -> {top_ids[0]:40s} [{marker}]")

    print(f"\n  Results ({total} queries):")
    print(f"  {'Config':<10} {'Hit@1':>8} {'Hit@3':>8} {'Hit@5':>8}")
    print(f"  {'-'*38}")
    for cfg_name, w_s, w_k in WEIGHT_CONFIGS:
        s = stats[cfg_name]
        print(f"  {cfg_name:<10} {s['hit1']/total:>7.0%} {s['hit3']/total:>7.0%} {s['hit5']/total:>7.0%}")


def main():
    db_path = os.path.join("..", "Unity CLI", "VFXData", "MultiK")
    engine = VFXSearchEngine(db_path)
    print(f"Database: {len(engine.database)} effects")

    # Check if Qwen3-VL is available
    qwen_available = False
    try:
        from embedder import is_available
        qwen_available = is_available()
    except Exception:
        pass

    # Always run hashed baseline
    print("\n" + "="*70)
    print("  HASHED EMBEDDING BASELINE (deterministic, no GPU needed)")
    run_test(engine, "Hashed SHA-256 scatter (2048-d)", engine._hashed_embedding)

    # Run Qwen3-VL if available
    if qwen_available:
        from embedder import embed_query
        print("\n" + "="*70)
        print("  QWEN3-VL EMBEDDING (multimodal, GPU)")
        run_test(engine, "Qwen3-VL-Embedding-2B (2048-d)", embed_query)
    else:
        print("\n" + "-"*70)
        print("  Qwen3-VL not available (no CUDA or qwen3_vl_repo not found).")
        print("  Run on a GPU machine to compare against hashed baseline.")
        print("-"*70)


if __name__ == "__main__":
    main()
