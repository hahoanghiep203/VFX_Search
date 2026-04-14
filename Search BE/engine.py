import json
import numpy as np
from typing import List, Dict, Any, Tuple
from translator import LLMTranslator

class VFXSearchEngine:
    def __init__(self, database_path: str):
        self.database_path = database_path
        self.database = self._load_database()

    def _load_database(self) -> List[Dict[str, Any]]:
        try:
            with open(self.database_path, 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            print(f"Warning: Database not found or invalid at {self.database_path}. Using empty database.")
            return []

    def cosine_similarity(self, v1: List[float], v2: List[float]) -> float:
        a = np.array(v1)
        b = np.array(v2)
        if np.linalg.norm(a) == 0 or np.linalg.norm(b) == 0:
            return 0.0
        return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

    def calculate_kinematic_distance(self, k1: Dict, k2: Dict) -> float:
        # Implementation of Component-Based Distance
        # k1 and k2 are expected to be: { "duration": float, "components": [ { "trail": [], "colorTrail": [], "shape": "" }, ... ] }
        
        dur1 = k1.get('duration', 1.0)
        dur2 = k2.get('duration', 1.0)
        dur_dist = 1.0 - np.exp(-0.5 * abs(dur1 - dur2) / (dur1 + 1e-6))

        comps1 = k1.get('components', [])
        comps2 = k2.get('components', [])

        if not comps1 or not comps2:
            return 1.0 # Max distance if components are missing

        # Greedy Component Matching
        total_comp_dist = 0
        matched_indices = set()
        
        for c1 in comps1:
            best_dist = float('inf')
            best_idx = -1
            
            for idx, c2 in enumerate(comps2):
                if idx in matched_indices: continue
                
                # Calculate distance between two components
                # 1. Trail distance
                t1 = np.array(c1.get('trail', [[0]*3]*8))
                t2 = np.array(c2.get('trail', [[0]*3]*8))
                t_dist = np.mean(np.linalg.norm(t1 - t2, axis=1))
                
                # 2. Color distance (Hue)
                h1 = np.array([v['h'] for v in c1.get('colorTrail', [{'h':0}]*8)])
                h2 = np.array([v['h'] for v in c2.get('colorTrail', [{'h':0}]*8)])
                c_dist = np.mean(np.minimum(np.abs(h1 - h2), 1.0 - np.abs(h1 - h2)))
                
                # 3. Shape distance
                s_dist = 0.0 if c1.get('shape') == c2.get('shape') else 0.5
                
                comp_dist = 0.5 * t_dist + 0.3 * c_dist + 0.2 * s_dist
                if comp_dist < best_dist:
                    best_dist = comp_dist
                    best_idx = idx
            
            if best_idx != -1:
                total_comp_dist += best_dist
                matched_indices.add(best_idx)
            else:
                total_comp_dist += 1.0 # Penalty for unmatched component

        avg_comp_dist = total_comp_dist / max(len(comps1), len(comps2))
        return 0.3 * dur_dist + 0.7 * avg_comp_dist

    def search(self, query_text: str = None, query_s: List[float] = None, query_k: Dict = None, w_s: float = 0.5, w_k: float = 0.5, top_k: int = 5):
        # 1. Handle Text Query via LLM
        if query_text and not query_k:
            print(f"Translating text query: '{query_text}' via Gemma 4...")
            translator = LLMTranslator()
            query_k = translator.translate_text_to_k(query_text)
            # If we have text, we should also have a semantic embedding. 
            # In a real system, we'd call an embedding API here.
            # For this MVP, if query_s is missing, we use a neutral one.
            if query_s is None:
                query_s = [0.0] * 1536

        results = []
        
        for effect in self.database:
            # Semantic Distance - Only calculate if query_s is provided
            s_dist = 0.0
            if query_s is not None:
                s_dist = 1.0 - self.cosine_similarity(query_s, effect['S']['embedding'])
            
            # Kinematic Distance
            k_dist = 1.0 # Default if no K query
            if query_k:
                k_dist = self.calculate_kinematic_distance(query_k, effect['K'])
            
            total_dist = (w_s * s_dist) + (w_k * k_dist)
            results.append({
                "id": effect['id'],
                "distance": total_dist,
                "S": effect['S'],
                "K": effect['K']
            })
        
        # Sort by distance ascending
        results.sort(key=lambda x: x['distance'])
        return results[:top_k]

if __name__ == "__main__":
    # This part will be handled by the test script
    pass
