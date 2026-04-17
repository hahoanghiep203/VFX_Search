import json
import os
from engine import VFXSearchEngine
from translator import LLMTranslator


def create_mock_database():
    db = [
        {
            "id": "FX_Fireball",
            "S": {"description": "Orange fireball", "embedding": [0.1] * 1536},
            "K": {
                "duration": 2.0,
                "components": [
                    {
                        "id": "Core",
                        "shape": "sphere",
                        "trail": [[0.1, 0, 0]] * 8,
                        "colorTrail": [{"h": 0.05}] * 8,
                    },
                    {
                        "id": "Tail",
                        "shape": "cylinder",
                        "trail": [[0.3, 0, 0]] * 8,
                        "colorTrail": [{"h": 0.08}] * 8,
                    },
                ],
            },
        },
        {
            "id": "FX_IceBlast",
            "S": {"description": "Blue ice blast", "embedding": [-0.1] * 1536},
            "K": {
                "duration": 1.0,
                "components": [
                    {
                        "id": "Main",
                        "shape": "cylinder",
                        "trail": [[0.5, 0, 0]] * 8,
                        "colorTrail": [{"h": 0.6}] * 8,
                    }
                ],
            },
        },
        {
            "id": "FX_HealingCircle",
            "S": {"description": "Green healing circle", "embedding": [0.0] * 1536},
            "K": {
                "duration": 5.0,
                "components": [
                    {
                        "id": "Ring",
                        "shape": "circle",
                        "trail": [[0.01, 0, 0]] * 8,
                        "colorTrail": [{"h": 0.3}] * 8,
                    }
                ],
            },
        },
    ]

    with open("database.json", "w", encoding="utf-8") as f:
        json.dump(db, f)

    print("Mock database created.")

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

def test_llm_translation(provider="ollama", model_name="gemma4:e4b", google_api_key=""):
    print(f"\n--- [TEST 3] LLM TRANSLATION ({provider}) ---")
    translator = LLMTranslator(
        provider=provider,
        model_name=model_name,
        google_api_key=google_api_key,
    )
    test_queries = [
        "A fast red explosion",
        "A slow blue swirling vortex"
    ]
    for q in test_queries:
        print(f"Translating: {q}...")
        res = translator.translate_text_to_k(q)
        print(f"Result: {res['components'][0]['shape']} | Duration: {res['duration']}")

def test_full_pipeline(provider="ollama", model_name="gemma4:e4b", google_api_key=""):
    print(f"\n--- [TEST 4] FULL PIPELINE (Text -> K -> Search) ({provider}) ---")
    engine = VFXSearchEngine("database.json")
    query_text = "A fast red explosion"
    results = engine.search(
        query_text=query_text,
        w_s=0.2,
        w_k=0.8,
        llm_provider=provider,
        llm_model=model_name,
        google_api_key=google_api_key,
    )
    print(f"Query: {query_text} | Top Result: {results[0]['id']} | Dist: {results[0]['distance']:.4f}")

if __name__ == "__main__":
    create_mock_database()

    test_semantic_only()
    test_kinematic_only()

    run_ollama_tests = os.getenv("RUN_OLLAMA_TESTS", "0") == "1"
    if run_ollama_tests:
        test_llm_translation(provider="ollama", model_name="gemma4:e4b")
        test_full_pipeline(provider="ollama", model_name="gemma4:e4b")
    else:
        print("\n--- [INFO] RUN_OLLAMA_TESTS!=1; skipping Ollama tests. ---")

    # Optional Google AI Studio path (runs only when key exists)
    google_key = os.getenv("GOOGLE_API_KEY", "")
    if google_key:
        test_llm_translation(provider="google_ai_studio", model_name="gemma-4-31b-it", google_api_key=google_key)
        test_full_pipeline(provider="google_ai_studio", model_name="gemma-4-31b-it", google_api_key=google_key)
    else:
        print("\n--- [INFO] GOOGLE_API_KEY not set; skipping Google AI Studio tests. ---")
