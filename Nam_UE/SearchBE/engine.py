import json
import os
import glob
import colorsys
import hashlib
import math
import re
import numpy as np
from typing import List, Dict, Any, Set
from translator import LLMTranslator

class VFXSearchEngine:
    def __init__(self, database_path: str):
        self.database_path = database_path
        self.database = self._load_database()

    def reload_database(self, database_path: str | None = None) -> int:
        if database_path:
            self.database_path = database_path
        self.database = self._load_database()
        return len(self.database)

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

    def _embed_query(self, text: str) -> List[float]:
        try:
            from embedder import is_available, embed_query, get_dim
            if is_available():
                return embed_query(text)
        except Exception:
            pass
        return self._hashed_embedding(text)

    def _normalize_embedding(self, embedding: Any) -> List[float]:
        if not isinstance(embedding, list) or not embedding:
            return []
        out: List[float] = []
        for value in embedding:
            try:
                out.append(float(value))
            except (TypeError, ValueError):
                out.append(0.0)
        return out

    def _has_nonzero_embedding(self, embedding: Any, eps: float = 1e-12) -> bool:
        if not isinstance(embedding, list):
            return False
        for value in embedding:
            try:
                if abs(float(value)) > eps:
                    return True
            except (TypeError, ValueError):
                continue
        return False

    def _hashed_embedding(self, text: str, dim: int = 2048) -> List[float]:
        tokens = re.findall(r"[a-z0-9_]+", (text or "").lower())
        vec = [0.0] * dim
        if not tokens:
            return vec

        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:4], "big") % dim
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vec[idx] += sign

        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 1e-9:
            vec = [v / norm for v in vec]
        return vec

    def _normalize_trail(self, trail: Any) -> List[List[float]]:
        if not isinstance(trail, list):
            return [[0.0, 0.0, 0.0] for _ in range(8)]
        out: List[List[float]] = []
        for step in trail[:8]:
            v = self._to_vec3(step)
            out.append(
                [
                    float(np.clip(v[0], -2.0, 2.0)),
                    float(np.clip(v[1], -2.0, 2.0)),
                    float(np.clip(v[2], -2.0, 2.0)),
                ]
            )
        while len(out) < 8:
            out.append(out[-1] if out else [0.0, 0.0, 0.0])
        return out

    def _normalize_shape_name(self, shape_value: Any, default: str = "sphere") -> str:
        if isinstance(shape_value, dict):
            shape_value = shape_value.get("type", default)
        return str(shape_value or default).lower()

    def _extract_stage1_k(self, effect: Dict[str, Any]) -> Dict[str, Any]:
        k = effect.get("K")
        if isinstance(k, dict):
            return k

        # Support instance K-only files where fields are at top-level.
        k_keys = {"shape", "symmetryAxis", "centerTrail", "colorTrail", "duration", "origin", "components"}
        if any(key in effect for key in k_keys):
            return effect
        return {}

    def _to_component_weight(self, component: Dict[str, Any]) -> float:
        for key in ("weight", "averageParticleCount"):
            if key in component:
                try:
                    return max(0.1, float(component.get(key, 1.0)))
                except (TypeError, ValueError):
                    pass
        return 1.0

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

    def _normalize_color_trail_full(self, color_trail: Any) -> List[Dict[str, float]]:
        if not isinstance(color_trail, list):
            return [{"h": 0.0, "s": 0.0, "v": 0.0} for _ in range(8)]
        out: List[Dict[str, float]] = []
        for c in color_trail[:8]:
            if isinstance(c, dict):
                if "s" in c and "v" in c:
                    out.append({"h": float(c.get("h", 0)), "s": float(c.get("s", 0)), "v": float(c.get("v", 0))})
                elif "h" in c:
                    out.append({"h": float(c.get("h", 0)), "s": 1.0, "v": 1.0})
                else:
                    r = min(max(float(c.get("r", 0)), 0), 1)
                    g = min(max(float(c.get("g", 0)), 0), 1)
                    b = min(max(float(c.get("b", 0)), 0), 1)
                    h, s, v = colorsys.rgb_to_hsv(r, g, b)
                    out.append({"h": h, "s": s, "v": v})
            else:
                out.append({"h": 0.0, "s": 0.0, "v": 0.0})
        while len(out) < 8:
            out.append(out[-1] if out else {"h": 0.0, "s": 0.0, "v": 0.0})
        return out

    def _normalize_count_curve(self, curve: Any) -> List[float]:
        if not isinstance(curve, list) or not curve:
            return [0.0] * 8
        out = [max(0.0, float(v)) for v in curve[:8]]
        while len(out) < 8:
            out.append(out[-1] if out else 0.0)
        mx = max(out) if out else 1.0
        if mx > 0:
            out = [v / mx for v in out]
        return out

    def _default_k_tags(self) -> Dict[str, List[str]]:
        return {
            "type": [],
            "element": [],
            "motion": [],
            "shape": [],
            "color": [],
            "speed": [],
        }

    def _has_any_tags(self, tags: Dict[str, List[str]]) -> bool:
        return any(bool(v) for v in tags.values())

    def _normalize_k_tags(self, tags: Any) -> Dict[str, List[str]]:
        out = self._default_k_tags()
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
            key = key_alias.get(str(raw_key).strip().lower())
            if not key:
                continue

            values = raw_value if isinstance(raw_value, list) else [raw_value]
            for value in values:
                item = str(value).strip().lower()
                if item and item not in out[key]:
                    out[key].append(item)

        return out

    def _merge_k_tags(self, base: Dict[str, List[str]], extra: Dict[str, List[str]]) -> Dict[str, List[str]]:
        out = self._normalize_k_tags(base)
        add = self._normalize_k_tags(extra)
        for key in out:
            for value in add[key]:
                if value not in out[key]:
                    out[key].append(value)
        return out

    def _hue_to_color_name(self, h: float) -> str:
        x = float(h) % 1.0
        if x < 0.03 or x >= 0.97:
            return "red"
        if x < 0.10:
            return "orange"
        if x < 0.18:
            return "yellow"
        if x < 0.40:
            return "green"
        if x < 0.55:
            return "cyan"
        if x < 0.72:
            return "blue"
        if x < 0.86:
            return "purple"
        return "pink"

    def _infer_motion_tags_from_trail(
        self,
        trail: List[List[float]],
        is_cylindrical: bool = False,
        mean_speed_override: float | None = None,
    ) -> List[str]:
        t = np.array(self._normalize_trail(trail), dtype=float)
        speeds = np.linalg.norm(t, axis=1)
        avg_speed = float(np.mean(speeds))
        if mean_speed_override is not None:
            avg_speed = max(avg_speed, float(mean_speed_override))

        tags: List[str] = []
        if is_cylindrical:
            avg_radial = float(np.mean(t[:, 0]))
            avg_axial = float(np.mean(np.abs(t[:, 1])))
            avg_angular = float(np.mean(np.abs(t[:, 2])))

            if avg_speed < 0.015:
                return ["static"]
            if avg_speed > 0.25:
                tags.append("burst")
            if avg_radial > 0.08:
                tags.append("expand")
            elif avg_radial < -0.08:
                tags.append("contract")
            if avg_angular > 0.10:
                tags.append("swirl")
            if avg_axial > 0.10 or not tags:
                tags.append("trail")
            return list(dict.fromkeys(tags))

        if avg_speed < 0.01:
            tags.append("static")
        elif avg_speed > 0.25:
            tags.extend(["burst", "trail"])
        else:
            tags.append("trail")

        cumulative = np.cumsum(t, axis=0)
        radius = np.linalg.norm(cumulative, axis=1)
        radial_change = float(radius[-1] - radius[0])
        if radial_change > 0.2:
            tags.append("expand")
        elif radial_change < -0.2:
            tags.append("contract")

        dirs: List[np.ndarray] = []
        for step in t:
            mag = np.linalg.norm(step)
            if mag > 1e-6:
                dirs.append(step / mag)
        turns = 0
        for i in range(1, len(dirs)):
            if float(np.dot(dirs[i - 1], dirs[i])) < 0.2:
                turns += 1
        if turns >= 2:
            tags.append("swirl")

        # Preserve insertion order while deduplicating.
        return list(dict.fromkeys(tags))

    def _extract_text_tags(self, text: str, include_default_speed: bool = True) -> Dict[str, List[str]]:
        txt = (text or "").lower()
        out = self._default_k_tags()

        explicit = re.findall(r"(type|element|motion|shape|color|speed)\s*:\s*([a-z0-9_\-]+)", txt)
        for key, value in explicit:
            if value not in out[key]:
                out[key].append(value)

        for tag in re.findall(r"#([a-z0-9_\-]+)", txt):
            if tag not in out["type"]:
                out["type"].append(tag)

        keyword_map = {
            "type": {
                "explosion": ["explosion", "blast", "impact", "hit"],
                "beam": ["beam", "laser", "ray", "pillar"],
                "projectile": ["projectile", "orb", "bolt", "fireball"],
                "aura": ["aura", "heal", "buff", "support", "ring"],
                "shield": ["shield", "barrier"],
            },
            "element": {
                "fire": ["fire", "flame", "burn", "ember", "lava"],
                "ice": ["ice", "frost", "snow", "cold"],
                "electric": ["electric", "lightning", "thunder", "shock"],
                "poison": ["poison", "toxic", "acid", "venom"],
                "water": ["water", "aqua", "splash"],
                "wind": ["wind", "air", "storm", "gust"],
                "earth": ["earth", "rock", "stone", "dust"],
                "holy": ["holy", "divine", "light"],
                "shadow": ["shadow", "dark", "void", "curse"],
                "arcane": ["arcane", "magic", "mystic"],
            },
            "motion": {
                "swirl": ["swirl", "spiral", "vortex", "orbit", "whirl"],
                "expand": ["expand", "expanding", "burst", "explode"],
                "contract": ["contract", "implode", "collapse"],
                "trail": ["trail", "streak", "dash"],
                "pulse": ["pulse", "pulsing", "wave"],
            },
            "shape": {
                "circle": ["circle", "ring", "halo"],
                "sphere": ["sphere", "orb", "ball"],
                "cylinder": ["cylinder", "beam", "pillar", "column", "line"],
            },
            "color": {
                "red": ["red", "scarlet", "crimson"],
                "orange": ["orange", "amber"],
                "yellow": ["yellow", "gold"],
                "green": ["green", "lime"],
                "cyan": ["cyan", "teal"],
                "blue": ["blue", "azure"],
                "purple": ["purple", "violet"],
                "pink": ["pink", "magenta"],
                "white": ["white"],
                "black": ["black"],
            },
            "speed": {
                "fast": ["fast", "quick", "rapid", "instant"],
                "slow": ["slow", "gentle", "linger", "lingering"],
            },
        }

        for cat, mapping in keyword_map.items():
            for tag, words in mapping.items():
                if any(w in txt for w in words) and tag not in out[cat]:
                    out[cat].append(tag)

        if include_default_speed and not out["speed"]:
            out["speed"].append("medium")

        return out

    def _infer_k_tags(
        self,
        name_hint: str,
        description: str,
        duration: float,
        components: List[Dict[str, Any]],
        existing_tags: Any,
        is_cylindrical: bool = False,
    ) -> Dict[str, List[str]]:
        tags = self._normalize_k_tags(existing_tags)

        max_comp_speed = 0.0
        for comp in components:
            shape = self._normalize_shape_name(comp.get("shape", "sphere"))
            if shape and shape not in tags["shape"]:
                tags["shape"].append(shape)

            hues = [float(c.get("h", 0.0)) for c in comp.get("colorTrail", []) if isinstance(c, dict)]
            if hues:
                color_name = self._hue_to_color_name(float(np.mean(hues)))
                if color_name not in tags["color"]:
                    tags["color"].append(color_name)

            comp_ms = comp.get("meanSpeed")
            if comp_ms is not None:
                max_comp_speed = max(max_comp_speed, float(comp_ms))
            for motion in self._infer_motion_tags_from_trail(
                comp.get("trail", []),
                is_cylindrical=is_cylindrical,
                mean_speed_override=comp_ms,
            ):
                if motion not in tags["motion"]:
                    tags["motion"].append(motion)

            comp_id_tags = self._extract_text_tags(str(comp.get("id", "")), include_default_speed=False)
            tags = self._merge_k_tags(tags, comp_id_tags)

        if not tags["speed"] and max_comp_speed > 0.0:
            if max_comp_speed > 0.25:
                tags["speed"].append("fast")
            elif max_comp_speed < 0.04:
                tags["speed"].append("slow")
            else:
                tags["speed"].append("medium")

        text_tags = self._extract_text_tags(f"{name_hint} {description}", include_default_speed=False)
        tags = self._merge_k_tags(tags, text_tags)

        if not tags["speed"]:
            if duration <= 1.8:
                tags["speed"].append("fast")
            elif duration >= 4.5:
                tags["speed"].append("slow")
            else:
                tags["speed"].append("medium")

        if not tags["type"]:
            tags["type"].append("generic")

        return tags

    def _flatten_tag_tokens(self, tags: Dict[str, List[str]]) -> Set[str]:
        tokens: Set[str] = set()
        for category, values in tags.items():
            for value in values:
                v = str(value).strip().lower()
                if not v:
                    continue
                tokens.add(v)
                tokens.add(f"{category}:{v}")
        return tokens

    def _calculate_tag_distance(self, k1: Dict[str, Any], k2: Dict[str, Any]) -> float:
        t1 = self._flatten_tag_tokens(self._normalize_k_tags(k1.get("tags", {})))
        t2 = self._flatten_tag_tokens(self._normalize_k_tags(k2.get("tags", {})))

        if not t1 and not t2:
            return 0.0
        if not t1 or not t2:
            return 1.0

        overlap = len(t1 & t2)
        union = len(t1 | t2)
        if union == 0:
            return 1.0
        return 1.0 - (overlap / union)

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

        effect_id = effect.get("id")
        asset_path = effect.get("assetPath") or effect.get("prefabPath") or ""
        if not effect_id:
            effect_id = effect.get("assetName") or effect.get("prefabName") or os.path.splitext(os.path.basename(asset_path))[0] or "unknown"

        coord_conv = str(k.get("coordinateConvention", "") or "")
        is_cylindrical = "cylindrical" in coord_conv.lower()

        components_out: List[Dict[str, Any]] = []
        for component in components:
            if not isinstance(component, dict):
                continue
            comp_norm = {
                "id": component.get("id", "Main"),
                "role": component.get("role", "core"),
                "shape": self._normalize_shape_name(component.get("shape", "sphere")),
                "trail": self._normalize_trail(component.get("trail", [])),
                "colorTrail": self._normalize_color_trail_full(component.get("colorTrail", [])),
                "weight": self._to_component_weight(component),
                "countCurve": self._normalize_count_curve(component.get("countCurve", [])),
                "missingTelemetry": bool(component.get("missingTelemetry", False)),
            }
            if component.get("meanSpeed") is not None:
                comp_norm["meanSpeed"] = float(component.get("meanSpeed", 0.0))
            if component.get("rendererTypes"):
                comp_norm["rendererTypes"] = list(component.get("rendererTypes", []))
            if component.get("simTarget"):
                comp_norm["simTarget"] = str(component.get("simTarget", ""))
            components_out.append(comp_norm)

        if not components_out:
            components_out = [
                {
                    "id": "Main",
                    "role": "core",
                    "shape": "sphere",
                    "trail": [[0.0, 0.0, 0.0] for _ in range(8)],
                    "colorTrail": [{"h": 0.0, "s": 0.0, "v": 0.0} for _ in range(8)],
                    "weight": 1.0,
                    "countCurve": [0.0] * 8,
                    "missingTelemetry": True,
                }
            ]

        duration = float(k.get("duration", 1.0) or 1.0)
        tags = self._infer_k_tags(
            name_hint=f"{effect_id} {asset_path}",
            description=s.get("description", ""),
            duration=duration,
            components=components_out,
            existing_tags=k.get("tags", {}),
            is_cylindrical=is_cylindrical,
        )

        desc_str = s.get("description", "")
        return {
            "id": effect_id,
            "assetPath": asset_path,
            "prefabPath": asset_path,
            "previewStripPath": effect.get("previewStripPath", ""),
            "renderedFrameDir": effect.get("renderedFrameDir", ""),
            "artworkName": effect.get("artworkName", ""),
            "S": {
                "description": desc_str,
                "summary": s.get("summary") or desc_str,
                "embedding": self._normalize_embedding(s.get("embedding", [])),
                "rawText": s.get("rawText", desc_str),
            },
            "K": {
                "duration": duration,
                "components": components_out,
                "origin": self._to_vec3(k.get("origin", [0.0, 0.0, 0.0])),
                "axis": self._to_vec3(k.get("axis", k.get("symmetryAxis", [0.0, 0.0, 1.0] if is_cylindrical else [0.0, 1.0, 0.0]))),
                "coordinateConvention": coord_conv or ("cylindrical-meters-z-axial" if is_cylindrical else "cartesian"),
                "tags": tags,
            },
        }

    def _convert_stage1_effect(self, effect: Dict[str, Any]) -> Dict[str, Any]:
        s = effect.get("S", {}) if isinstance(effect.get("S"), dict) else {}
        k = self._extract_stage1_k(effect)

        components_out: List[Dict[str, Any]] = []
        raw_components = k.get("components", []) if isinstance(k.get("components"), list) else []
        for idx, comp in enumerate(raw_components):
            if not isinstance(comp, dict):
                continue

            center_trail = comp.get("centerTrail")
            if isinstance(center_trail, list) and center_trail:
                trail = self._build_trail_from_center_trail(center_trail)
            else:
                trail = self._normalize_trail(comp.get("trail", []))

            components_out.append(
                {
                    "id": comp.get("id", f"Component_{idx + 1}"),
                    "shape": self._normalize_shape_name(comp.get("shape", "sphere")),
                    "trail": trail,
                    "colorTrail": self._normalize_color_trail(comp.get("colorTrail", [])),
                    "weight": self._to_component_weight(comp),
                }
            )

        if not components_out:
            components_out = [
                {
                    "id": "Main",
                    "shape": self._normalize_shape_name(k.get("shape", {})),
                    "trail": self._build_trail_from_center_trail(k.get("centerTrail", [])),
                    "colorTrail": self._normalize_color_trail(k.get("colorTrail", [])),
                    "weight": 1.0,
                }
            ]

        prefab_path = effect.get("prefabPath", "")
        fallback_id = os.path.splitext(os.path.basename(prefab_path))[0] if prefab_path else "unknown"
        effect_id = effect.get("prefabName", fallback_id)
        duration = float(k.get("duration", 1.0) or 1.0)
        tags = self._infer_k_tags(
            name_hint=f"{effect_id} {prefab_path}",
            description=s.get("description", ""),
            duration=duration,
            components=components_out,
            existing_tags=k.get("tags", {}),
        )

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
                "duration": duration,
                "components": components_out,
                "origin": self._to_vec3(k.get("origin", [0.0, 0.0, 0.0])),
                "axis": self._to_vec3(k.get("symmetryAxis", [0.0, 1.0, 0.0])),
                "tags": tags,
            },
        }

    def _is_multik_effect(self, effect: Dict[str, Any]) -> bool:
        if not isinstance(effect.get("schemaVersion"), str):
            return False
        ver = effect["schemaVersion"].lower()
        return "multicomponent" in ver or "niagara" in ver

    def _convert_multik_effect(self, effect: Dict[str, Any]) -> Dict[str, Any]:
        from convert_be import _convert_multik_component, _is_niagara_k
        is_niagara = _is_niagara_k(effect)
        components_out = []
        for comp in effect.get("components", []):
            if not isinstance(comp, dict):
                continue
            c = _convert_multik_component(comp, target_steps=8, is_niagara=is_niagara)
            comp_item = {
                "id": c["id"],
                "role": c.get("role", "core"),
                "shape": self._normalize_shape_name(c.get("shape", "sphere")),
                "trail": self._normalize_trail(c.get("trail", [])),
                "colorTrail": self._normalize_color_trail_full(c.get("colorTrail", [])),
                "weight": max(0.1, float(c.get("weight", 1.0))),
                "countCurve": self._normalize_count_curve(c.get("countCurve", [])),
                "missingTelemetry": bool(c.get("missingTelemetry", False)),
            }
            if c.get("meanSpeed") is not None:
                comp_item["meanSpeed"] = float(c.get("meanSpeed", 0.0))
            if c.get("rendererTypes"):
                comp_item["rendererTypes"] = list(c.get("rendererTypes", []))
            if c.get("simTarget"):
                comp_item["simTarget"] = str(c.get("simTarget", ""))
            components_out.append(comp_item)

        if not components_out:
            components_out = [{"id": "Main", "role": "core", "shape": "sphere", "trail": [[0]*3]*8, "colorTrail": [{"h": 0}]*8, "weight": 1.0, "missingTelemetry": True}]

        effect_id = effect.get("assetName") or effect.get("prefabName") or "unknown"
        asset_path = effect.get("assetPath") or effect.get("prefabPath") or ""
        duration = float(effect.get("simulationDuration", 1.0) or 1.0)
        tags = self._infer_k_tags(
            name_hint=f"{effect_id} {asset_path}",
            description="",
            duration=duration,
            components=components_out,
            existing_tags={},
            is_cylindrical=is_niagara,
        )

        return {
            "id": effect_id,
            "assetPath": asset_path,
            "prefabPath": asset_path,
            "previewStripPath": effect.get("previewStripPath", ""),
            "renderedFrameDir": effect.get("renderedFrameDir", ""),
            "artworkName": "",
            "S": {
                "description": f"VFX {effect_id}",
                "summary": f"VFX {effect_id}",
                "embedding": self._hashed_embedding(f"VFX {effect_id}"),
                "rawText": f"VFX {effect_id}",
            },
            "K": {
                "duration": duration,
                "components": components_out,
                "origin": [0.0, 0.0, 0.0],
                "axis": [0.0, 0.0, 1.0] if is_niagara else [0.0, 1.0, 0.0],
                "coordinateConvention": "cylindrical-meters-z-axial" if is_niagara else "cartesian",
                "tags": tags,
            },
        }

    def _normalize_effect(self, effect: Dict[str, Any]) -> Dict[str, Any] | None:
        if not isinstance(effect, dict):
            return None

        if self._is_multik_effect(effect):
            return self._convert_multik_effect(effect)

        if self._is_stage2_effect(effect):
            return self._normalize_stage2_effect(effect)

        # Stage 1 Unity output shape (VFXRepresentation)
        if "prefabName" in effect and "S" in effect and "K" in effect:
            return self._convert_stage1_effect(effect)

        return None

    def cosine_similarity(self, v1: List[float], v2: List[float]) -> float:
        if not v1 or not v2:
            return 0.0
        min_len = min(len(v1), len(v2))
        a = np.array(v1[:min_len])
        b = np.array(v2[:min_len])
        na, nb = np.linalg.norm(a), np.linalg.norm(b)
        if na == 0 or nb == 0:
            return 0.0
        return float(np.dot(a, b) / (na * nb))

    def _component_distance(self, c1: Dict, c2: Dict) -> float:
        # #1 Role matching
        role_dist = 0.0 if c1.get("role", "core") == c2.get("role", "core") else 1.0

        # #2 Velocity: split into speed + direction (with explicit missing-telemetry handling)
        if c1.get("missingTelemetry") or c2.get("missingTelemetry"):
            trail_dist = 0.5
        else:
            t1 = np.array(c1.get("trail", [[0]*3]*8), dtype=float)
            t2 = np.array(c2.get("trail", [[0]*3]*8), dtype=float)
            speed1 = np.linalg.norm(t1, axis=1)
            speed2 = np.linalg.norm(t2, axis=1)
            if c1.get("meanSpeed") is not None:
                speed1 = np.maximum(speed1, float(c1.get("meanSpeed", 0.0)) * 0.5)
            if c2.get("meanSpeed") is not None:
                speed2 = np.maximum(speed2, float(c2.get("meanSpeed", 0.0)) * 0.5)
            avg_speed = np.mean(speed1) + np.mean(speed2)
            speed_dist = np.mean(np.abs(speed1 - speed2)) / (avg_speed + 1e-6) if avg_speed > 1e-6 else 0.0

            dir_dists = []
            for i in range(len(t1)):
                m1, m2 = float(np.linalg.norm(t1[i])), float(np.linalg.norm(t2[i]))
                if m1 > 1e-6 and m2 > 1e-6:
                    cos = float(np.dot(t1[i], t2[i])) / (m1 * m2)
                    dir_dists.append(0.5 * (1.0 - max(-1.0, min(1.0, cos))))
            dir_dist = float(np.mean(dir_dists)) if dir_dists else 0.0
            trail_dist = 0.6 * speed_dist + 0.4 * dir_dist

        # #3 Full color: hue + saturation + value
        ct1 = c1.get("colorTrail", [{"h": 0, "s": 0, "v": 0}] * 8)
        ct2 = c2.get("colorTrail", [{"h": 0, "s": 0, "v": 0}] * 8)
        h1 = np.array([v.get("h", 0) for v in ct1], dtype=float)
        h2 = np.array([v.get("h", 0) for v in ct2], dtype=float)
        s1 = np.array([v.get("s", 1) for v in ct1], dtype=float)
        s2 = np.array([v.get("s", 1) for v in ct2], dtype=float)
        v1a = np.array([v.get("v", 1) for v in ct1], dtype=float)
        v2a = np.array([v.get("v", 1) for v in ct2], dtype=float)
        hue_dist = float(np.mean(np.minimum(np.abs(h1 - h2), 1.0 - np.abs(h1 - h2))))
        sat_dist = float(np.mean(np.abs(s1 - s2)))
        val_dist = float(np.mean(np.abs(v1a - v2a)))
        color_dist = 0.50 * hue_dist + 0.25 * sat_dist + 0.25 * val_dist

        # #4 Temporal count curve
        cnt1 = np.array(c1.get("countCurve", [0.0]*8), dtype=float)
        cnt2 = np.array(c2.get("countCurve", [0.0]*8), dtype=float)
        temporal_dist = float(np.mean(np.abs(cnt1 - cnt2)))

        # Shape
        shape_dist = 0.0 if c1.get("shape") == c2.get("shape") else 0.5

        return (0.25 * trail_dist +
                0.25 * color_dist +
                0.15 * temporal_dist +
                0.15 * role_dist +
                0.10 * shape_dist +
                0.10 * 0.0)  # reserved

    def calculate_kinematic_distance(self, k1: Dict, k2: Dict) -> float:
        dur1 = k1.get("duration", 1.0)
        dur2 = k2.get("duration", 1.0)
        dur_dist = 1.0 - np.exp(-0.5 * abs(dur1 - dur2) / (dur1 + 1e-6))
        tag_dist = self._calculate_tag_distance(k1, k2)

        comps1 = k1.get("components", [])
        comps2 = k2.get("components", [])

        query_has_tags = self._has_any_tags(self._normalize_k_tags(k1.get("tags", {})))
        target_has_tags = self._has_any_tags(self._normalize_k_tags(k2.get("tags", {})))

        if not comps1 or not comps2:
            if query_has_tags or target_has_tags:
                return 0.35 * dur_dist + 0.65 * tag_dist
            return 1.0

        # Role-aware greedy matching: prefer same-role pairs
        total_comp_dist = 0.0
        total_comp_weight = 0.0
        matched = set()

        for c1 in comps1:
            best_dist = float("inf")
            best_idx = -1
            c1_role = c1.get("role", "core")

            for idx, c2 in enumerate(comps2):
                if idx in matched:
                    continue
                d = self._component_distance(c1, c2)
                if c1_role != c2.get("role", "core"):
                    d += 0.1
                if d < best_dist:
                    best_dist = d
                    best_idx = idx

            w = self._to_component_weight(c1)
            if best_idx != -1:
                total_comp_dist += best_dist * w
                matched.add(best_idx)
            else:
                total_comp_dist += 1.0 * w
            total_comp_weight += w

        avg_comp_dist = total_comp_dist / max(total_comp_weight, 1e-6)
        count_penalty = abs(len(comps1) - len(comps2)) / max(len(comps1), len(comps2), 1)
        comp_term = 0.85 * avg_comp_dist + 0.15 * count_penalty
        return 0.20 * dur_dist + 0.45 * comp_term + 0.35 * tag_dist

    def _calculate_name_distance(self, query_text: str, effect_id: str) -> float:
        q_raw = str(query_text or "").strip().lower()
        id_raw = str(effect_id or "").strip().lower()
        if not q_raw or not id_raw:
            return 1.0

        q_compact = re.sub(r"[^a-z0-9]+", "", q_raw)
        id_compact = re.sub(r"[^a-z0-9]+", "", id_raw)
        if q_compact and q_compact == id_compact:
            return 0.0
        if q_compact and len(q_compact) >= 3 and q_compact in id_compact:
            return 0.04

        def _tokenize_name(text: str) -> set[str]:
            # Split snake_case and CamelCase
            spaced = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
            toks = set(re.findall(r"[a-z0-9]+", spaced.lower()))
            toks.discard("ns")
            toks.discard("vfx")
            return toks

        q_tokens = _tokenize_name(query_text)
        id_tokens = _tokenize_name(effect_id)
        if not q_tokens or not id_tokens:
            return 1.0
        overlap = len(q_tokens & id_tokens) / float(len(q_tokens))
        return max(0.0, min(1.0, 1.0 - overlap))

    def search(
        self,
        query_text: str = None,
        query_s: List[float] = None,
        query_k: Dict = None,
        w_s: float = 0.5,
        w_k: float = 0.5,
        top_k: int = 5,
        llm_provider: str = "google_ai_studio",
        llm_model: str = "gemma-4-31b-it",
        llm_timeout_seconds: int = 120,
        llm_max_retries: int = 2,
        google_api_key: str = "",
        search_mode: str = "description",
    ):
        w_s = max(0.0, float(w_s))
        w_k = max(0.0, float(w_k))
        query_text_tags = self._extract_text_tags(query_text or "") if query_text else self._default_k_tags()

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
            if query_s is None:
                query_s = self._embed_query(query_text)

        query_s_vec: List[float] | None = None
        if query_s is not None:
            normalized_query_s = self._normalize_embedding(query_s)
            if self._has_nonzero_embedding(normalized_query_s):
                query_s_vec = normalized_query_s

        semantic_available = query_s_vec is not None
        kinematic_available = query_k is not None

        eff_w_s = w_s if semantic_available else 0.0
        eff_w_k = w_k if kinematic_available else 0.0
        if eff_w_s <= 0.0 and eff_w_k <= 0.0:
            if semantic_available:
                eff_w_s = 1.0
            elif kinematic_available:
                eff_w_k = 1.0

        weight_sum = eff_w_s + eff_w_k
        if weight_sum > 0.0:
            eff_w_s /= weight_sum
            eff_w_k /= weight_sum

        # 2. Normalize/augment query K for stable tag-aware matching.
        if query_k:
            try:
                duration = float(query_k.get("duration", 3.0))
            except (TypeError, ValueError):
                duration = 3.0

            raw_components = query_k.get("components", []) if isinstance(query_k.get("components"), list) else []
            components_out: List[Dict[str, Any]] = []
            for idx, component in enumerate(raw_components):
                if not isinstance(component, dict):
                    continue
                comp_q = {
                    "id": component.get("id", f"Q_{idx + 1}"),
                    "role": component.get("role", "core"),
                    "shape": self._normalize_shape_name(component.get("shape", "sphere")),
                    "trail": self._normalize_trail(component.get("trail", [])),
                    "colorTrail": self._normalize_color_trail_full(component.get("colorTrail", [])),
                    "weight": self._to_component_weight(component),
                    "countCurve": self._normalize_count_curve(component.get("countCurve", [])),
                }
                if component.get("meanSpeed") is not None:
                    comp_q["meanSpeed"] = float(component.get("meanSpeed", 0.0))
                components_out.append(comp_q)

            if not components_out:
                components_out = [
                    {
                        "id": "Main",
                        "role": "core",
                        "shape": "sphere",
                        "trail": [[0.0, 0.0, 0.0] for _ in range(8)],
                        "colorTrail": [{"h": 0.0, "s": 0.0, "v": 0.0} for _ in range(8)],
                        "weight": 1.0,
                        "countCurve": [0.0] * 8,
                    }
                ]

            tags = self._infer_k_tags(
                name_hint=query_text or "query",
                description=query_text or "",
                duration=duration,
                components=components_out,
                existing_tags=query_k.get("tags", {}),
            )
            if self._has_any_tags(query_text_tags):
                tags = self._merge_k_tags(tags, query_text_tags)

            query_k = {
                "duration": duration,
                "components": components_out,
                "tags": tags,
            }
        elif query_text and self._has_any_tags(query_text_tags):
            # Tag-only search fallback when no translator K exists.
            query_k = {
                "duration": 3.0,
                "components": [
                    {
                        "id": "Main",
                        "role": "core",
                        "shape": "sphere",
                        "trail": [[0.0, 0.0, 0.0] for _ in range(8)],
                        "colorTrail": [{"h": 0.0, "s": 0.0, "v": 0.0} for _ in range(8)],
                        "weight": 1.0,
                        "countCurve": [0.0] * 8,
                    }
                ],
                "tags": query_text_tags,
            }

        results = []
        mode = str(search_mode or "description").strip().lower()
        use_name_mode = mode in {"description_and_name", "desc+name", "with_name"} and bool(str(query_text or "").strip())

        for effect in self.database:
            # Semantic Distance - Only calculate if query_s is provided
            s_dist = 0.0
            if semantic_available:
                # Rescale cosine distance to [0, 1] to align with score conversion.
                s_dist = 0.5 * (1.0 - self.cosine_similarity(query_s_vec, effect['S']['embedding']))
            
            # Kinematic Distance
            k_dist = 0.0
            if kinematic_available:
                k_dist = self.calculate_kinematic_distance(query_k, effect['K'])
            
            base_dist = float((eff_w_s * s_dist) + (eff_w_k * k_dist))
            total_dist = base_dist
            if use_name_mode:
                d_name = self._calculate_name_distance(query_text or "", str(effect.get("id", "")))
                total_dist = float(0.65 * base_dist + 0.35 * d_name)
                if d_name <= 0.05:
                    total_dist = float(min(total_dist, 0.20 * base_dist + d_name))
            results.append({
                "id": effect['id'],
                "assetPath": effect.get('assetPath', effect.get('prefabPath', '')),
                "prefabPath": effect.get('prefabPath', ''),
                "previewStripPath": effect.get('previewStripPath', ''),
                "distance": total_dist,
                "d_sem": float(s_dist),
                "d_kin": float(k_dist),
                "w_s": float(eff_w_s),
                "w_k": float(eff_w_k),
                "S": effect['S'],
                "K": effect['K']
            })
        
        # Sort by distance ascending
        results.sort(key=lambda x: x['distance'])
        return results[:top_k]

if __name__ == "__main__":
    # This part will be handled by the test script
    pass
