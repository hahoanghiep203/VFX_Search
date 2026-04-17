import json
import os
import glob
import colorsys
import numpy as np
from typing import List, Dict, Any
from translator import LLMTranslator

class VFXSearchEngine:
    def __init__(self, database_path: str):
        self.database_path = database_path
        self.database = self._load_database()

    def _load_database(self) -> List[Dict[str, Any]]:
        try:
            raw_effects: List[Dict[str, Any]] = []

            if os.path.isdir(self.database_path):
                json_files = sorted(glob.glob(os.path.join(self.database_path, "*.json")))
                for file_path in json_files:
                    with open(file_path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        if isinstance(data, dict):
                            raw_effects.append(data)
                print(f"Loaded {len(raw_effects)} raw effect files from folder: {self.database_path}")
            else:
                with open(self.database_path, "r", encoding="utf-8") as f:
                    data = json.load(f)

                if isinstance(data, dict) and isinstance(data.get("effects"), list):
                    raw_effects = data["effects"]
                elif isinstance(data, list):
                    raw_effects = data
                elif isinstance(data, dict):
                    raw_effects = [data]

            normalized: List[Dict[str, Any]] = []
            for effect in raw_effects:
                effect_norm = self._normalize_effect(effect)
                if effect_norm is not None:
                    normalized.append(effect_norm)

            if not normalized:
                print(f"Warning: no valid effects found in {self.database_path}. Using empty database.")
                return []

            print(f"Loaded {len(normalized)} normalized effects for search.")
            return normalized
        except (FileNotFoundError, json.JSONDecodeError):
            print(f"Warning: Database not found or invalid at {self.database_path}. Using empty database.")
            return []

    def _to_vec3(self, value: Any) -> List[float]:
        if isinstance(value, dict):
            return [
                float(value.get("x", 0.0)),
                float(value.get("y", 0.0)),
                float(value.get("z", 0.0)),
            ]
        if isinstance(value, (list, tuple)) and len(value) >= 3:
            return [float(value[0]), float(value[1]), float(value[2])]
        return [0.0, 0.0, 0.0]

    def _normalize_embedding(self, embedding: Any, dim: int = 1536) -> List[float]:
        if not isinstance(embedding, list):
            return [0.0] * dim
        out: List[float] = []
        for value in embedding[:dim]:
            try:
                out.append(float(value))
            except (TypeError, ValueError):
                out.append(0.0)
        while len(out) < dim:
            out.append(0.0)
        return out

    def _normalize_trail(self, trail: Any) -> List[List[float]]:
        if not isinstance(trail, list):
            return [[0.0, 0.0, 0.0] for _ in range(8)]
        out: List[List[float]] = []
        for step in trail[:8]:
            out.append(self._to_vec3(step))
        while len(out) < 8:
            out.append(out[-1] if out else [0.0, 0.0, 0.0])
        return out

    def _hue_from_color(self, color_value: Any) -> float:
        if isinstance(color_value, dict):
            if "h" in color_value:
                try:
                    return float(color_value.get("h", 0.0))
                except (TypeError, ValueError):
                    return 0.0
            r = float(color_value.get("r", 0.0))
            g = float(color_value.get("g", 0.0))
            b = float(color_value.get("b", 0.0))
        elif isinstance(color_value, (list, tuple)) and len(color_value) >= 3:
            r, g, b = float(color_value[0]), float(color_value[1]), float(color_value[2])
        else:
            r, g, b = 0.0, 0.0, 0.0

        r = min(max(r, 0.0), 1.0)
        g = min(max(g, 0.0), 1.0)
        b = min(max(b, 0.0), 1.0)
        h, _, _ = colorsys.rgb_to_hsv(r, g, b)
        return float(h)

    def _normalize_color_trail(self, color_trail: Any) -> List[Dict[str, float]]:
        if not isinstance(color_trail, list):
            return [{"h": 0.0} for _ in range(8)]
        out: List[Dict[str, float]] = []
        for color_value in color_trail[:8]:
            out.append({"h": self._hue_from_color(color_value)})
        while len(out) < 8:
            out.append(out[-1] if out else {"h": 0.0})
        return out

    def _build_trail_from_center_trail(self, center_trail: Any) -> List[List[float]]:
        if not isinstance(center_trail, list) or len(center_trail) == 0:
            return [[0.0, 0.0, 0.0] for _ in range(8)]

        points = [self._to_vec3(point) for point in center_trail]
        deltas: List[List[float]] = [[0.0, 0.0, 0.0]]
        for i in range(1, len(points)):
            prev = points[i - 1]
            cur = points[i]
            deltas.append([
                cur[0] - prev[0],
                cur[1] - prev[1],
                cur[2] - prev[2],
            ])
            if len(deltas) == 8:
                break

        while len(deltas) < 8:
            deltas.append(deltas[-1])
        return deltas

    def _is_stage2_effect(self, effect: Dict[str, Any]) -> bool:
        return (
            isinstance(effect, dict)
            and "S" in effect
            and "K" in effect
            and isinstance(effect.get("K", {}).get("components"), list)
        )

    def _normalize_stage2_effect(self, effect: Dict[str, Any]) -> Dict[str, Any]:
        s = effect.get("S", {}) if isinstance(effect.get("S"), dict) else {}
        k = effect.get("K", {}) if isinstance(effect.get("K"), dict) else {}
        components = k.get("components", []) if isinstance(k.get("components"), list) else []

        components_out: List[Dict[str, Any]] = []
        for component in components:
            if not isinstance(component, dict):
                continue
            components_out.append(
                {
                    "id": component.get("id", "Main"),
                    "shape": str(component.get("shape", "sphere")).lower(),
                    "trail": self._normalize_trail(component.get("trail", [])),
                    "colorTrail": self._normalize_color_trail(component.get("colorTrail", [])),
                }
            )

        if not components_out:
            components_out = [
                {
                    "id": "Main",
                    "shape": "sphere",
                    "trail": [[0.0, 0.0, 0.0] for _ in range(8)],
                    "colorTrail": [{"h": 0.0} for _ in range(8)],
                }
            ]

        effect_id = effect.get("id")
        if not effect_id:
            prefab_path = effect.get("prefabPath", "")
            effect_id = effect.get("prefabName") or os.path.splitext(os.path.basename(prefab_path))[0] or "unknown"

        return {
            "id": effect_id,
            "prefabPath": effect.get("prefabPath", ""),
            "artworkName": effect.get("artworkName", ""),
            "S": {
                "description": s.get("description", ""),
                "embedding": self._normalize_embedding(s.get("embedding", [])),
                "rawText": s.get("rawText", s.get("description", "")),
            },
            "K": {
                "duration": float(k.get("duration", 1.0) or 1.0),
                "components": components_out,
            },
        }

    def _convert_stage1_effect(self, effect: Dict[str, Any]) -> Dict[str, Any]:
        s = effect.get("S", {}) if isinstance(effect.get("S"), dict) else {}
        k = effect.get("K", {}) if isinstance(effect.get("K"), dict) else {}
        shape = k.get("shape", {}) if isinstance(k.get("shape"), dict) else {}

        component = {
            "id": "Main",
            "shape": str(shape.get("type", "sphere")).lower(),
            "trail": self._build_trail_from_center_trail(k.get("centerTrail", [])),
            "colorTrail": self._normalize_color_trail(k.get("colorTrail", [])),
        }

        prefab_path = effect.get("prefabPath", "")
        fallback_id = os.path.splitext(os.path.basename(prefab_path))[0] if prefab_path else "unknown"
        effect_id = effect.get("prefabName", fallback_id)

        return {
            "id": effect_id,
            "prefabPath": prefab_path,
            "artworkName": effect.get("artworkName", ""),
            "S": {
                "description": s.get("description", ""),
                "embedding": self._normalize_embedding(s.get("embedding", [])),
                "rawText": s.get("rawText", s.get("description", "")),
            },
            "K": {
                "duration": float(k.get("duration", 1.0) or 1.0),
                "components": [component],
            },
        }

    def _normalize_effect(self, effect: Dict[str, Any]) -> Dict[str, Any] | None:
        if not isinstance(effect, dict):
            return None

        if self._is_stage2_effect(effect):
            return self._normalize_stage2_effect(effect)

        # Stage 1 Unity output shape (VFXRepresentation)
        if "prefabName" in effect and "S" in effect and "K" in effect:
            return self._convert_stage1_effect(effect)

        return None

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

    def search(
        self,
        query_text: str = None,
        query_s: List[float] = None,
        query_k: Dict = None,
        w_s: float = 0.5,
        w_k: float = 0.5,
        top_k: int = 5,
        llm_provider: str = "ollama",
        llm_model: str = "gemma4:e4b",
        llm_timeout_seconds: int = 120,
        llm_max_retries: int = 2,
        google_api_key: str = "",
    ):
        # 1. Handle Text Query via LLM
        if query_text and not query_k:
            print(
                f"Translating text query via provider={llm_provider}, model={llm_model}: "
                f"'{query_text}'"
            )
            translator = LLMTranslator(
                model_name=llm_model,
                provider=llm_provider,
                timeout_seconds=llm_timeout_seconds,
                max_retries=llm_max_retries,
                google_api_key=google_api_key,
            )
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
            
            total_dist = float((w_s * s_dist) + (w_k * k_dist))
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
