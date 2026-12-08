import json
import os
import re
import requests
from typing import Dict, Any


def _redact_api_keys(message: str) -> str:
    return re.sub(r"key=[^&\s)]+", "key=<redacted>", str(message))

class LLMTranslator:
    """
    Translates natural language queries into synthetic Kinematic (K) parameters
    using either local Ollama or Google AI Studio.
    """
    def __init__(
        self,
        model_name: str = "gemma-4-31b-it",
        provider: str = "google_ai_studio",
        timeout_seconds: int = 120,
        max_retries: int = 2,
        google_api_key: str = "",
    ):
        self.model_name = model_name
        self.provider = provider.lower()
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.api_url = "http://localhost:11434/api/generate"
        self.google_api_key = google_api_key or os.getenv("GOOGLE_API_KEY", "")
        self.google_base_url = "https://generativelanguage.googleapis.com/v1beta/models"
        self.last_used_fallback = False

    def _generate_with_ollama(self, prompt: str) -> str:
        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "stream": False
        }
        response = requests.post(self.api_url, json=payload, timeout=self.timeout_seconds)
        response.raise_for_status()
        return response.json().get("response", "").strip()

    def _generate_with_google_ai_studio(self, prompt: str) -> str:
        if not self.google_api_key:
            raise ValueError("GOOGLE_API_KEY is missing. Set it as an environment variable.")

        url = f"{self.google_base_url}/{self.model_name}:generateContent?key={self.google_api_key}"
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt}
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.1,
                "maxOutputTokens": 2048,
                "responseMimeType": "application/json",
            }
        }

        response = requests.post(url, json=payload, timeout=self.timeout_seconds)
        response.raise_for_status()

        data = response.json()
        candidates = data.get("candidates", [])
        if not candidates:
            raise ValueError(f"No candidates returned from Google AI Studio: {data}")

        parts = candidates[0].get("content", {}).get("parts", [])
        text_chunks = [
            p.get("text", "")
            for p in parts
            if isinstance(p, dict) and not p.get("thought")
        ]
        raw_text = "\n".join([c for c in text_chunks if c]).strip()
        if not raw_text:
            raise ValueError(f"Google AI Studio returned empty text: {data}")
        return raw_text

    def _clean_llm_output(self, raw_output: str) -> str:
        output = raw_output.strip()
        if "```json" in output:
            output = output.split("```json", 1)[1].split("```", 1)[0].strip()
        elif "```" in output:
            output = output.split("```", 1)[1].split("```", 1)[0].strip()
        return output

    def _default_tags(self) -> Dict[str, Any]:
        return {
            "type": [],
            "element": [],
            "motion": [],
            "shape": [],
            "color": [],
            "speed": [],
        }

    def _normalize_tags(self, tags: Any) -> Dict[str, Any]:
        out = self._default_tags()
        if not isinstance(tags, dict):
            return out

        key_alias = {
            "type": "type",
            "types": "type",
            "element": "element",
            "elements": "element",
            "motion": "motion",
            "motions": "motion",
            "style": "motion",
            "shape": "shape",
            "shapes": "shape",
            "color": "color",
            "colors": "color",
            "palette": "color",
            "speed": "speed",
            "tempo": "speed",
        }

        for raw_key, raw_value in tags.items():
            canonical = key_alias.get(str(raw_key).strip().lower())
            if not canonical:
                continue

            if isinstance(raw_value, list):
                values = raw_value
            else:
                values = [raw_value]

            for item in values:
                text = str(item).strip().lower()
                if text and text not in out[canonical]:
                    out[canonical].append(text)

        return out

    def _heuristic_k_from_text(self, text: str) -> Dict[str, Any]:
        txt = (text or "").lower()
        tags = self._default_tags()

        def has_any(words):
            return any(w in txt for w in words)

        # Type tags
        if has_any(["explosion", "blast", "impact", "hit"]):
            tags["type"].append("explosion")
        if has_any(["beam", "laser", "ray"]):
            tags["type"].append("beam")
        if has_any(["orb", "projectile", "bolt", "fireball"]):
            tags["type"].append("projectile")
        if has_any(["heal", "aura", "buff", "support"]):
            tags["type"].append("aura")
        if has_any(["shield", "barrier", "force field"]):
            tags["type"].append("shield")
        if not tags["type"]:
            tags["type"].append("generic")

        # Element tags
        element_map = {
            "fire": ["fire", "flame", "burn", "ember", "lava"],
            "ice": ["ice", "frost", "snow", "cold"],
            "electric": ["electric", "lightning", "thunder", "shock"],
            "poison": ["poison", "toxic", "acid", "venom"],
            "water": ["water", "aqua", "splash"],
            "wind": ["wind", "air", "storm", "gust"],
            "earth": ["earth", "rock", "stone", "dust"],
            "holy": ["holy", "light", "divine"],
            "shadow": ["shadow", "dark", "void", "curse"],
            "arcane": ["arcane", "magic", "mystic"],
        }
        for name, words in element_map.items():
            if has_any(words):
                tags["element"].append(name)

        # Motion tags
        if has_any(["swirl", "spiral", "vortex", "whirl", "orbit"]):
            tags["motion"].append("swirl")
        if has_any(["expand", "expanding", "burst", "explode"]):
            tags["motion"].append("expand")
        if has_any(["contract", "implode", "collapse"]):
            tags["motion"].append("contract")
        if has_any(["trail", "streak", "dash"]):
            tags["motion"].append("trail")
        if not tags["motion"]:
            tags["motion"].append("static")

        # Color tags
        for c in ["red", "orange", "yellow", "green", "cyan", "blue", "purple", "pink", "white", "black"]:
            if c in txt:
                tags["color"].append(c)

        # Speed tags and duration
        if has_any(["fast", "quick", "rapid", "instant"]):
            tags["speed"].append("fast")
            duration = 1.6
        elif has_any(["slow", "gentle", "lingering", "long"]):
            tags["speed"].append("slow")
            duration = 5.0
        else:
            tags["speed"].append("medium")
            duration = 3.0

        role = "core"
        if has_any(["spark", "ember", "debris", "shard", "chunk"]):
            role = "debris"
        elif has_any(["smoke", "haze", "aura", "glow"]):
            role = "aura"
        elif has_any(["flash", "impact", "hit"]):
            role = "flash"
        elif has_any(["trail", "streak", "tail", "slash"]):
            role = "trail"

        # Shape from keywords
        if has_any(["ring", "circle", "halo"]):
            shape = "circle"
            tags["shape"].append("circle")
        elif has_any(["beam", "pillar", "column", "ray", "line"]):
            shape = "cylinder"
            tags["shape"].append("cylinder")
        else:
            shape = "sphere"
            tags["shape"].append("sphere")

        # Simple hue guess from color words.
        hue = 0.0
        if "blue" in tags["color"]:
            hue = 0.60
        elif "green" in tags["color"]:
            hue = 0.33
        elif "yellow" in tags["color"]:
            hue = 0.16
        elif "orange" in tags["color"]:
            hue = 0.08
        elif "purple" in tags["color"]:
            hue = 0.78
        elif "pink" in tags["color"]:
            hue = 0.90
        elif "cyan" in tags["color"]:
            hue = 0.50

        delta_r = 0.08
        if "expand" in tags["motion"]:
            delta_r = 0.35
        elif "contract" in tags["motion"]:
            delta_r = -0.15

        delta_phi = 0.0
        if "swirl" in tags["motion"]:
            delta_phi = 0.30

        count_curve = [0.0, 0.25, 0.65, 1.0, 0.85, 0.55, 0.25, 0.0]
        if has_any(["beam", "shield", "barrier", "portal", "aura"]):
            count_curve = [0.15, 0.45, 0.75, 1.0, 1.0, 0.9, 0.75, 0.55]
        elif has_any(["instant", "flash", "hit", "impact"]):
            count_curve = [1.0, 0.55, 0.2, 0.0, 0.0, 0.0, 0.0, 0.0]

        saturation = 1.0 if tags["color"] else 0.2
        value = 1.0 if tags["color"] else 0.65

        component = {
            "id": "Main",
            "role": role,
            "shape": shape,
            "trail": [[delta_r, 0.0, delta_phi] for _ in range(8)],
            "colorTrail": [{"h": hue, "s": saturation, "v": value, "a": 1.0} for _ in range(8)],
            "countCurve": count_curve,
            "weight": 1.0,
        }
        return {
            "duration": float(duration),
            "components": [component],
            "origin": [0.0, 0.0, 0.0],
            "axis": [0.0, 1.0, 0.0],
            "tags": tags,
        }

    def _normalize_k_schema(self, k: Any, query_text: str) -> Dict[str, Any]:
        if not isinstance(k, dict):
            return self._heuristic_k_from_text(query_text)

        out = dict(k)

        # Duration
        try:
            out["duration"] = float(out.get("duration", 3.0))
        except (TypeError, ValueError):
            out["duration"] = 3.0
        out["duration"] = min(max(out["duration"], 0.2), 15.0)

        # Components
        components = out.get("components")
        if not isinstance(components, list) or not components:
            fallback = self._heuristic_k_from_text(query_text)
            out["components"] = fallback["components"]
        else:
            comp_out = []
            for idx, c in enumerate(components):
                if not isinstance(c, dict):
                    continue
                shape = str(c.get("shape", "sphere")).lower()
                if shape not in {"circle", "sphere", "cylinder"}:
                    shape = "sphere"

                trail = c.get("trail")
                if not isinstance(trail, list) or not trail:
                    trail = [[0.0, 0.0, 0.0] for _ in range(8)]
                trail_norm = []
                for t in trail[:8]:
                    if isinstance(t, (list, tuple)) and len(t) >= 3:
                        try:
                            trail_norm.append([float(t[0]), float(t[1]), float(t[2])])
                        except (TypeError, ValueError):
                            trail_norm.append([0.0, 0.0, 0.0])
                    else:
                        trail_norm.append([0.0, 0.0, 0.0])
                while len(trail_norm) < 8:
                    trail_norm.append(trail_norm[-1] if trail_norm else [0.0, 0.0, 0.0])

                color_trail = c.get("colorTrail")
                if not isinstance(color_trail, list) or not color_trail:
                    color_trail = [{"h": 0.0} for _ in range(8)]
                color_norm = []
                for v in color_trail[:8]:
                    if isinstance(v, dict):
                        try:
                            color_norm.append(
                                {
                                    "h": float(v.get("h", 0.0)) % 1.0,
                                    "s": float(v.get("s", 1.0)),
                                    "v": float(v.get("v", 1.0)),
                                    "a": float(v.get("a", 1.0)),
                                }
                            )
                        except (TypeError, ValueError):
                            color_norm.append({"h": 0.0, "s": 0.0, "v": 0.0, "a": 1.0})
                    else:
                        color_norm.append({"h": 0.0, "s": 0.0, "v": 0.0, "a": 1.0})
                while len(color_norm) < 8:
                    color_norm.append(color_norm[-1] if color_norm else {"h": 0.0, "s": 0.0, "v": 0.0, "a": 1.0})

                count_curve = c.get("countCurve")
                if not isinstance(count_curve, list) or not count_curve:
                    count_curve = [0.0] * 8
                count_norm = []
                for value in count_curve[:8]:
                    try:
                        count_norm.append(max(0.0, float(value)))
                    except (TypeError, ValueError):
                        count_norm.append(0.0)
                while len(count_norm) < 8:
                    count_norm.append(count_norm[-1] if count_norm else 0.0)
                mx = max(count_norm) if count_norm else 0.0
                if mx > 0:
                    count_norm = [v / mx for v in count_norm]

                try:
                    weight = max(0.1, float(c.get("weight", 1.0)))
                except (TypeError, ValueError):
                    weight = 1.0

                comp_out.append(
                    {
                        "id": str(c.get("id", f"Component_{idx + 1}")),
                        "role": str(c.get("role", "core") or "core").lower(),
                        "shape": shape,
                        "trail": trail_norm,
                        "colorTrail": color_norm,
                        "countCurve": count_norm,
                        "weight": weight,
                    }
                )

            if not comp_out:
                comp_out = self._heuristic_k_from_text(query_text)["components"]
            out["components"] = comp_out

        # Tags
        out["tags"] = self._normalize_tags(out.get("tags", {}))
        if not any(out["tags"][k] for k in out["tags"]):
            out["tags"] = self._heuristic_k_from_text(query_text)["tags"]

        return out

    def translate_text_to_k(self, text: str) -> Dict[str, Any]:
        self.last_used_fallback = False
        if self.provider == "heuristic":
            return self._heuristic_k_from_text(text)

        prompt = f"""
        You are a UE5 Niagara VFX Kinematic Expert. Translate the following user request into a JSON kinematic representation.
        The output is used like a search-engine faceted query, so include useful K tags.
        
        User Request: "{text}"
        
        Output MUST be a JSON object with this structure:
        {{
            "duration": float (1.0 to 15.0),
            "components": [
                {{
                    "id": "component_name",
                    "role": "core" | "trail" | "flash" | "aura" | "debris",
                    "shape": "circle" | "sphere" | "cylinder",
                    "trail": [[v_radial, v_axial, v_angular]] * 8,
                    "colorTrail": [{{ "h": hue_0_to_1, "s": saturation_0_to_1, "v": value_0_to_1, "a": alpha_0_to_1 }}] * 8,
                    "countCurve": [normalized_active_amount_0_to_1] * 8,
                    "weight": float
                }}
            ],
            "origin": [0.0, 0.0, 0.0],
            "axis": [0.0, 0.0, 1.0],
            "tags": {{
                "type": ["explosion" | "beam" | "projectile" | "aura" | "shield" | "impact"],
                "element": ["fire" | "ice" | "electric" | "poison" | "water" | "wind" | "earth" | "holy" | "shadow" | "arcane"],
                "motion": ["expand" | "contract" | "swirl" | "trail" | "pulse" | "burst" | "static"],
                "shape": ["circle" | "sphere" | "cylinder"],
                "color": ["red" | "orange" | "yellow" | "green" | "cyan" | "blue" | "purple" | "pink" | "white" | "black"],
                "speed": ["slow" | "medium" | "fast"]
            }}
        }}
        
        Guidelines (cylindrical velocities in m/s):
        - "Expanding/Burst" -> positive v_radial (e.g. 0.25 to 0.8), "Contracting" -> negative v_radial
        - "Rising/Falling/Beam" -> non-zero v_axial (positive for rising/beam, negative for falling)
        - "Swirling/Spiral/Orbit" -> non-zero v_angular
        - "Fast" -> higher velocity magnitude, lower duration
        - "Slow" -> lower velocity magnitude, higher duration
        - "Blue" -> h approx 0.6, "Red" -> h approx 0.0, "Green" -> h approx 0.3
        - Put persistent beams/shields/portals in role "core"; ribbons/streaks in "trail"; instant impacts/lights in "flash"; smoke/glow/decals in "aura"; sparks/rocks/shards in "debris".
        - countCurve should describe temporal visibility: impact flashes peak early and decay, beams/shields stay high, trails ramp then fade.
        
        Return ONLY the JSON.
        """
        
        for attempt in range(self.max_retries):
            try:
                if self.provider == "google_ai_studio":
                    raw_output = self._generate_with_google_ai_studio(prompt)
                elif self.provider == "ollama":
                    raw_output = self._generate_with_ollama(prompt)
                else:
                    raise ValueError(f"Unsupported provider '{self.provider}'. Use 'ollama' or 'google_ai_studio'.")

                if os.getenv("VFX_DEBUG_LLM", "").strip().lower() in {"1", "true", "yes"}:
                    print(
                        f"\n--- RAW {self.provider.upper()} OUTPUT (Attempt {attempt + 1}) ---\n"
                        f"{raw_output}\n"
                        "---------------------------\n"
                    )

                output = self._clean_llm_output(raw_output)
                parsed = json.loads(output)
                self.last_used_fallback = False
                return self._normalize_k_schema(parsed, text)
            except requests.exceptions.Timeout:
                print(f"Attempt {attempt+1}: LLM request timed out. Retrying...")
                if attempt == self.max_retries - 1:
                    print("Max retries reached. Using fallback.")
            except Exception as e:
                print(f"LLM Translation Error: {_redact_api_keys(str(e))}")
                if attempt == self.max_retries - 1:
                    break
                print(f"Attempt {attempt+1}: Retrying after LLM translation error...")
        
        # Fallback to heuristic K generated from user description.
        self.last_used_fallback = True
        return self._heuristic_k_from_text(text)

if __name__ == "__main__":
    translator = LLMTranslator()
    test_query = "A fast expanding red explosion"
    print(f"Query: {test_query}")
    print(json.dumps(translator.translate_text_to_k(test_query), indent=2))
