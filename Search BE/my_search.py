import json
from engine import VFXSearchEngine

def run_custom_search():
    # Initialize engine with the database
    engine = VFXSearchEngine("database.json")
    
    # --- CHANGE THESE VALUES TO TEST ---
    query_text = "A slow green healing circle" 
    w_s = 0.3  # Semantic weight
    w_k = 0.7  # Kinematic weight
    # -----------------------------------
    
    print(f"Searching for: '{query_text}'...")
    print(f"Weights: Semantic={w_s}, Kinematic={w_k}")
    
    results = engine.search(query_text=query_text, w_s=w_s, w_k=w_k)
    
    print("\n--- Search Results ---")
    for i, res in enumerate(results):
        print(f"{i+1}. {res['id']} | Distance: {res['distance']:.4f}")
        print(f"   Description: {res['S']['description']}")
        print("-" * 30)

if __name__ == "__main__":
    run_custom_search()
