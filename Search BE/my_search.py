import os
from engine import VFXSearchEngine

def run_custom_search():
    # Initialize engine with Stage 1 output by default.
    # Override with DATABASE_PATH env var when needed.
    default_stage1_path = os.path.normpath(os.path.join("..", "Unity CLI", "VFXData", "Representations"))
    database_path = os.getenv("DATABASE_PATH", default_stage1_path)
    if not os.path.exists(database_path):
        database_path = "database.json"

    engine = VFXSearchEngine(database_path)
    
    # --- CHANGE THESE VALUES TO TEST ---
    query_text = "A slow green healing circle" 
    w_s = 0.3  # Semantic weight
    w_k = 0.7  # Kinematic weight

    # LLM options:
    # - ollama with model like gemma4:e4b
    # - google_ai_studio with model like gemma-4-31b-it (or your enabled model name)
    llm_provider = os.getenv("LLM_PROVIDER", "ollama")
    llm_model = os.getenv(
        "LLM_MODEL",
        "gemma-4-31b-it" if llm_provider == "google_ai_studio" else "gemma4:e4b",
    )
    google_api_key = os.getenv("GOOGLE_API_KEY", "")
    # -----------------------------------
    
    print(f"Searching for: '{query_text}'...")
    print(f"Weights: Semantic={w_s}, Kinematic={w_k}")
    print(f"LLM Provider={llm_provider}, Model={llm_model}")
    print(f"Database source={database_path}")
    
    results = engine.search(
        query_text=query_text,
        w_s=w_s,
        w_k=w_k,
        llm_provider=llm_provider,
        llm_model=llm_model,
        google_api_key=google_api_key,
    )
    
    print("\n--- Search Results ---")
    for i, res in enumerate(results):
        print(f"{i+1}. {res['id']} | Distance: {res['distance']:.4f}")
        print(f"   Description: {res['S']['description']}")
        print("-" * 30)

if __name__ == "__main__":
    run_custom_search()
