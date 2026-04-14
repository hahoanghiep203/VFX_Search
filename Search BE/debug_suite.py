import json
import numpy as np
from engine import VFXSearchEngine
from translator import LLMTranslator

def test_semantic_only():
    print("\n--- [TEST 1] SEMANTIC ONLY ---")
    engine = VFXSearchEngine("database.json")
    # Mock embedding for "Fire" (similar to FX_Fireball [0.1])
    query_s = [0.11] * 1536
    results = engine.search(query_s=query_s, w_s=1.0, w_k=0.0)
    print(f"Expected: FX_Fireball | Result: {results[0]['id']} | Dist: {results[0]['distance']:.4f}")

def test_kinematic_only():
    print("\n--- [TEST 2] KINEMATIC ONLY ---")
    engine = VFXSearchEngine("database.json")
    # Mock K for "Healing Circle" (Slow, Green, Circle)
    query_k = {
        "duration": 4.8,
        "components": [
            {
                "shape": "circle",
                "trail": [[0.02, 0, 0]] * 8,
                "colorTrail": [{"h": 0.31}] * 8
            }
        ]
    }
    results = engine.search(query_k=query_k, w_s=0.0, w_k=1.0)
    print(f"Expected: FX_HealingCircle | Result: {results[0]['id']} | Dist: {results[0]['distance']:.4f}")

def test_llm_translation():
    print("\n--- [TEST 3] LLM TRANSLATION ---")
    translator = LLMTranslator()
    test_queries = [
        "A fast red explosion",
        "A slow blue swirling vortex"
    ]
    for q in test_queries:
        print(f"Translating: {q}...")
        res = translator.translate_text_to_k(q)
        print(f"Result: {res['components'][0]['shape']} | Duration: {res['duration']}")

def test_full_pipeline():
    print("\n--- [TEST 4] FULL PIPELINE (Text -> K -> Search) ---")
    engine = VFXSearchEngine("database.json")
    query_text = "A fast red explosion"
    results = engine.search(query_text=query_text, w_s=0.2, w_k=0.8)
    print(f"Query: {query_text} | Top Result: {results[0]['id']} | Dist: {results[0]['distance']:.4f}")

if __name__ == "__main__":
    # Ensure database exists
    from test_engine import create_mock_database
    create_mock_database()
    
    test_semantic_only()
    test_kinematic_only()
    test_llm_translation()
    test_full_pipeline()
