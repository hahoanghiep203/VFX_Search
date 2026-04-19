import argparse
import base64
import colorsys
import hashlib
import json
import math
import os
import re
from pathlib import Path
from typing import Any, Dict, List

import requests


def _to_vec3(value: Any) -> List[float]:
    if isinstance(value, dict):
        return [
            float(value.get("x", 0.0)),
            float(value.get("y", 0.0)),
            float(value.get("z", 0.0)),
        ]
    if isinstance(value, (list, tuple)) and len(value) >= 3:
        return [float(value[0]), float(value[1]), float(value[2])]
    return [0.0, 0.0, 0.0]


def _build_trail_from_center_trail(center_trail: Any, target_steps: int = 8) -> List[List[float]]:
    if not isinstance(center_trail, list) or not center_trail:
        return [[0.0, 0.0, 0.0] for _ in range(target_steps)]

    points = [_to_vec3(p) for p in center_trail]
    deltas: List[List[float]] = [[0.0, 0.0, 0.0]]
    for i in range(1, len(points)):
        prev = points[i - 1]
        cur = points[i]
        deltas.append([
            cur[0] - prev[0],
            cur[1] - prev[1],
            cur[2] - prev[2],
        ])
        if len(deltas) >= target_steps:
            break

    while len(deltas) < target_steps:
        deltas.append(deltas[-1])
    return deltas


def _normalize_color_trail(color_trail: Any, target_steps: int = 8) -> List[Dict[str, float]]:
    if not isinstance(color_trail, list) or not color_trail:
        return [{"h": 0.0, "s": 0.0, "v": 0.0, "a": 1.0} for _ in range(target_steps)]

    out: List[Dict[str, float]] = []
    for c in color_trail[:target_steps]:
        if isinstance(c, dict):
            if "h" in c:
                h = float(c.get("h", 0.0))
                s = float(c.get("s", 0.0))
                v = float(c.get("v", 0.0))
                a = float(c.get("a", 1.0))
            else:
                r = float(c.get("r", 0.0))
                g = float(c.get("g", 0.0))
                b = float(c.get("b", 0.0))
                a = float(c.get("a", 1.0))
                h, s, v = colorsys.rgb_to_hsv(
                    min(max(r, 0.0), 1.0),
                    min(max(g, 0.0), 1.0),
                    min(max(b, 0.0), 1.0),
                )
            out.append({"h": float(h), "s": float(s), "v": float(v), "a": float(a)})
        else:
            out.append({"h": 0.0, "s": 0.0, "v": 0.0, "a": 1.0})

    while len(out) < target_steps:
        out.append(out[-1])
    return out


def _hashed_embedding(text: str, dim: int = 1536) -> List[float]:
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


def _clean_llm_output(raw_output: str) -> str:
    output = raw_output.strip()
    if "```json" in output:
        output = output.split("```json", 1)[1].split("```", 1)[0].strip()
    elif "```" in output:
        output = output.split("```", 1)[1].split("```", 1)[0].strip()
    return output


def _build_semantic_text(effect_name: str, description: str) -> str:
    name = str(effect_name or "").replace("_", " ").strip()
    desc = re.sub(r"\s+", " ", str(description or "").strip())

    if not desc:
        return name or "vfx effect"
    if not name:
        return desc
    if desc.lower().startswith(name.lower()):
        return desc
    return f"{name}. {desc}"


def _extract_stage1_k(stage1: Dict[str, Any]) -> Dict[str, Any]:
    k = stage1.get("K")
    if isinstance(k, dict):
        return k

    # Support legacy/instance K-only files where kinematic fields are at top-level.
    k_keys = {"shape", "symmetryAxis", "centerTrail", "colorTrail", "duration", "origin", "components"}
    if any(key in stage1 for key in k_keys):
        return stage1

    return {}


def _shape_name(shape_value: Any, default: str = "sphere") -> str:
    if isinstance(shape_value, dict):
        shape_value = shape_value.get("type", default)
    shape_name = str(shape_value or default).lower()
    return shape_name


def _build_components_from_stage1_k(k1: Dict[str, Any]) -> List[Dict[str, Any]]:
    components_out: List[Dict[str, Any]] = []

    raw_components = k1.get("components", []) if isinstance(k1.get("components"), list) else []
    for idx, comp in enumerate(raw_components):
        if not isinstance(comp, dict):
            continue

        comp_id = str(comp.get("id") or f"Component_{idx + 1}")
        shape = _shape_name(comp.get("shape", "sphere"))

        center_trail = comp.get("centerTrail")
        if isinstance(center_trail, list) and center_trail:
            trail = _build_trail_from_center_trail(center_trail, target_steps=8)
        else:
            trail = _build_trail_from_center_trail(comp.get("trail", []), target_steps=8)

        color_trail = _normalize_color_trail(comp.get("colorTrail", []), target_steps=8)

        out = {
            "id": comp_id,
            "shape": shape,
            "trail": trail,
            "colorTrail": color_trail,
        }

        if "averageParticleCount" in comp:
            try:
                out["weight"] = float(comp.get("averageParticleCount", 1.0))
            except (TypeError, ValueError):
                pass

        components_out.append(out)

    if components_out:
        return components_out

    # Fallback for single-body Stage1 K.
    shape = _shape_name(k1.get("shape", {}))
    return [
        {
            "id": "Main",
            "shape": shape,
            "trail": _build_trail_from_center_trail(k1.get("centerTrail", []), target_steps=8),
            "colorTrail": _normalize_color_trail(k1.get("colorTrail", []), target_steps=8),
        }
    ]


def _default_k_tags() -> Dict[str, List[str]]:
    return {
        "type": [],
        "element": [],
        "motion": [],
        "shape": [],
        "color": [],
        "speed": [],
    }


def _normalize_k_tags(tags: Any) -> Dict[str, List[str]]:
    out = _default_k_tags()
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


def _merge_k_tags(base: Dict[str, List[str]], extra: Dict[str, List[str]]) -> Dict[str, List[str]]:
    out = _normalize_k_tags(base)
    add = _normalize_k_tags(extra)
    for key in out:
        for value in add[key]:
            if value not in out[key]:
                out[key].append(value)
    return out


def _hue_to_color_name(h: float) -> str:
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


def _extract_text_tags(text: str) -> Dict[str, List[str]]:
    txt = (text or "").lower()
    out = _default_k_tags()

    explicit = re.findall(r"(type|element|motion|shape|color|speed)\s*:\s*([a-z0-9_\-]+)", txt)
    for key, value in explicit:
        if value not in out[key]:
            out[key].append(value)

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

    if not out["speed"]:
        out["speed"].append("medium")

    return out


def _infer_motion_tags_from_trail(trail: Any) -> List[str]:
    norm_trail = _build_trail_from_center_trail(trail, target_steps=8) if not isinstance(trail, list) else trail
    if not isinstance(norm_trail, list):
        norm_trail = [[0.0, 0.0, 0.0] for _ in range(8)]

    t: List[List[float]] = []
    for step in norm_trail[:8]:
        t.append(_to_vec3(step))
    while len(t) < 8:
        t.append(t[-1] if t else [0.0, 0.0, 0.0])

    speeds = [math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) for v in t]
    avg_speed = sum(speeds) / max(len(speeds), 1)

    tags: List[str] = []
    if avg_speed < 0.01:
        tags.append("static")
    elif avg_speed > 0.25:
        tags.extend(["burst", "trail"])
    else:
        tags.append("trail")

    cumulative: List[List[float]] = []
    cur = [0.0, 0.0, 0.0]
    for step in t:
        cur = [cur[0] + step[0], cur[1] + step[1], cur[2] + step[2]]
        cumulative.append([cur[0], cur[1], cur[2]])

    radius = [math.sqrt(p[0] * p[0] + p[1] * p[1] + p[2] * p[2]) for p in cumulative]
    radial_change = radius[-1] - radius[0]
    if radial_change > 0.2:
        tags.append("expand")
    elif radial_change < -0.2:
        tags.append("contract")

    dirs: List[List[float]] = []
    for step in t:
        mag = math.sqrt(step[0] * step[0] + step[1] * step[1] + step[2] * step[2])
        if mag > 1e-6:
            dirs.append([step[0] / mag, step[1] / mag, step[2] / mag])

    turns = 0
    for i in range(1, len(dirs)):
        dot = dirs[i - 1][0] * dirs[i][0] + dirs[i - 1][1] * dirs[i][1] + dirs[i - 1][2] * dirs[i][2]
        if dot < 0.2:
            turns += 1
    if turns >= 2:
        tags.append("swirl")

    return list(dict.fromkeys(tags))


def _infer_k_tags_from_components(
    effect_name: str,
    description: str,
    duration: float,
    components: List[Dict[str, Any]],
    existing_tags: Any,
) -> Dict[str, List[str]]:
    tags = _normalize_k_tags(existing_tags)

    for comp in components:
        shape = _shape_name(comp.get("shape", "sphere"))
        if shape and shape not in tags["shape"]:
            tags["shape"].append(shape)

        hues = [float(c.get("h", 0.0)) for c in comp.get("colorTrail", []) if isinstance(c, dict)]
        if hues:
            color = _hue_to_color_name(sum(hues) / len(hues))
            if color not in tags["color"]:
                tags["color"].append(color)

        for motion in _infer_motion_tags_from_trail(comp.get("trail", [])):
            if motion not in tags["motion"]:
                tags["motion"].append(motion)

        tags = _merge_k_tags(tags, _extract_text_tags(str(comp.get("id", ""))))

    tags = _merge_k_tags(tags, _extract_text_tags(f"{effect_name} {description}"))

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


def _select_even_frames(frame_paths: List[str], max_frames: int) -> List[str]:
    if len(frame_paths) <= max_frames:
        return frame_paths
    if max_frames <= 1:
        return [frame_paths[0]]

    selected: List[str] = []
    step = (len(frame_paths) - 1) / (max_frames - 1)
    for i in range(max_frames):
        idx = round(i * step)
        selected.append(frame_paths[idx])
    return selected


def _image_to_base64(path: str) -> str:
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def _mime_from_path(path: str) -> str:
    ext = Path(path).suffix.lower()
    if ext in (".jpg", ".jpeg"):
        return "image/jpeg"
    if ext == ".webp":
        return "image/webp"
    return "image/png"


class SemanticVisionClient:
    def __init__(
        self,
        provider: str,
        model_name: str,
        timeout_seconds: int,
        max_retries: int,
        google_api_key: str,
        ollama_url: str = "http://localhost:11434/api/generate",
    ):
        self.provider = provider.lower()
        self.model_name = model_name
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.google_api_key = google_api_key
        self.ollama_url = ollama_url
        self.google_base_url = "https://generativelanguage.googleapis.com/v1beta/models"

    def _generate_with_ollama(self, prompt: str, image_paths: List[str]) -> str:
        images_b64 = [_image_to_base64(p) for p in image_paths]
        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "images": images_b64,
            "stream": False,
        }
        response = requests.post(self.ollama_url, json=payload, timeout=self.timeout_seconds)
        response.raise_for_status()
        return response.json().get("response", "").strip()

    def _generate_with_google(self, prompt: str, image_paths: List[str]) -> str:
        if not self.google_api_key:
            raise ValueError("GOOGLE_API_KEY is missing. Set environment variable or --google-api-key.")

        url = f"{self.google_base_url}/{self.model_name}:generateContent?key={self.google_api_key}"
        parts: List[Dict[str, Any]] = [{"text": prompt}]
        for image_path in image_paths:
            parts.append(
                {
                    "inline_data": {
                        "mime_type": _mime_from_path(image_path),
                        "data": _image_to_base64(image_path),
                    }
                }
            )

        payload = {
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"temperature": 0.2},
        }

        response = requests.post(url, json=payload, timeout=self.timeout_seconds)
        response.raise_for_status()

        data = response.json()
        candidates = data.get("candidates", [])
        if not candidates:
            raise ValueError(f"No candidates returned from Google API: {data}")

        response_parts = candidates[0].get("content", {}).get("parts", [])
        text_chunks = [p.get("text", "") for p in response_parts if isinstance(p, dict)]
        raw_text = "\n".join([t for t in text_chunks if t]).strip()
        if not raw_text:
            raise ValueError(f"Google API returned empty text: {data}")
        return raw_text

    def describe_effect(self, effect_name: str, image_paths: List[str]) -> str:
        prompt = (
            "You are analyzing captured Unity VFX frames. "
            "Write exactly 1-2 concise sentences describing appearance, motion, and likely game usage. "
            "Avoid markdown and bullet points. "
            f"Effect name hint: {effect_name}."
        )

        if not image_paths:
            return f"VFX {effect_name} with unknown visuals (no frame files found)."

        for attempt in range(self.max_retries):
            try:
                if self.provider == "google_ai_studio":
                    raw = self._generate_with_google(prompt, image_paths)
                elif self.provider == "ollama":
                    raw = self._generate_with_ollama(prompt, image_paths)
                else:
                    raise ValueError(f"Unsupported provider '{self.provider}'. Use 'google_ai_studio' or 'ollama'.")

                print(
                    f"\n--- RAW {self.provider.upper()} VISION OUTPUT ({effect_name}, attempt {attempt + 1}) ---\n"
                    f"{raw}\n"
                    "----------------------------------------------------------------\n"
                )

                cleaned = _clean_llm_output(raw)
                cleaned = re.sub(r"\s+", " ", cleaned).strip()
                return cleaned if cleaned else f"VFX {effect_name} visual effect."
            except requests.exceptions.Timeout:
                print(f"{effect_name}: attempt {attempt + 1} timed out, retrying...")
                if attempt == self.max_retries - 1:
                    print(f"{effect_name}: max retries reached.")
            except Exception as ex:
                print(f"{effect_name}: semantic extraction error: {ex}")
                break

        return f"VFX {effect_name} captured from gameplay-like frames."


def _find_frames_for_effect(frames_root: Path, effect_name: str) -> List[str]:
    direct_folder = frames_root / effect_name
    candidates: List[Path] = []

    if direct_folder.exists() and direct_folder.is_dir():
        candidates.append(direct_folder)
    else:
        effect_lower = effect_name.lower()
        for sub in frames_root.iterdir():
            if sub.is_dir() and effect_lower in sub.name.lower():
                candidates.append(sub)

    frame_files: List[str] = []
    for folder in candidates:
        for pattern in ("*.png", "*.jpg", "*.jpeg", "*.webp"):
            frame_files.extend([str(p) for p in sorted(folder.glob(pattern))])

    return sorted(frame_files)


def _sanitize_stage1_json_text(raw: str) -> str:
    text = raw.lstrip("\ufeff")

    # Repair minor corruption seen in Unity dumps, e.g. "0.0,e".
    text = re.sub(r",\s*[A-Za-z]+(?=\s*(?:\r?\n|\]))", ",", text)

    # Make non-standard numeric literals JSON-compatible.
    text = re.sub(r"\bNaN\b", "0.0", text)
    text = re.sub(r"\b-?Infinity\b", "0.0", text)

    # Remove trailing commas before object/array closes.
    text = re.sub(r",\s*([}\]])", r"\1", text)
    return text


def _load_stage1_json(path: Path) -> Dict[str, Any] | None:
    raw = path.read_text(encoding="utf-8")

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass

    sanitized = _sanitize_stage1_json_text(raw)
    try:
        return json.loads(sanitized)
    except json.JSONDecodeError:
        pass

    # Last-resort: if only embedding is broken, drop it and preserve the rest of the payload.
    embedding_stripped = re.sub(
        r'"embedding"\s*:\s*\[(?:.|\n|\r)*?\]\s*,',
        '"embedding": [],',
        sanitized,
        count=1,
    )
    try:
        return json.loads(embedding_stripped)
    except json.JSONDecodeError as ex:
        print(f"Skip invalid JSON: {path.name} ({ex})")
        return None


def _convert_stage1_to_stage2(
    stage1: Dict[str, Any],
    semantic_description: str,
    effect_name: str,
) -> Dict[str, Any]:
    s1 = stage1.get("S", {}) if isinstance(stage1.get("S"), dict) else {}
    k1 = _extract_stage1_k(stage1)

    base_description = semantic_description or s1.get("description", f"VFX {effect_name}")
    description = _build_semantic_text(effect_name, base_description)
    raw_text = f"{description} From prefab: {stage1.get('prefabPath', '')}".strip()

    components = _build_components_from_stage1_k(k1)
    duration = float(k1.get("duration", 1.0) or 1.0)

    origin = _to_vec3(k1.get("origin", [0.0, 0.0, 0.0]))
    axis = _to_vec3(k1.get("symmetryAxis", [0.0, 1.0, 0.0]))

    # If top-level origin/axis are missing, derive from first component when present.
    raw_components = k1.get("components", []) if isinstance(k1.get("components"), list) else []
    if raw_components and np_is_zero_vec(origin):
        first_origin = raw_components[0].get("origin") if isinstance(raw_components[0], dict) else None
        origin = _to_vec3(first_origin)
    if raw_components and np_is_zero_vec(axis):
        first_axis = raw_components[0].get("symmetryAxis") if isinstance(raw_components[0], dict) else None
        axis = _to_vec3(first_axis)

    tags = _infer_k_tags_from_components(
        effect_name=effect_name,
        description=description,
        duration=duration,
        components=components,
        existing_tags=k1.get("tags", {}),
    )

    return {
        "id": effect_name,
        "prefabPath": stage1.get("prefabPath", ""),
        "artworkName": stage1.get("artworkName", ""),
        "S": {
            "description": description,
            "embedding": _hashed_embedding(description, dim=1536),
            "rawText": raw_text,
        },
        "K": {
            "duration": duration,
            "components": components,
            "origin": origin,
            "axis": axis,
            "tags": tags,
        },
        "source": {
            "stage1Timestamp": stage1.get("timestamp", ""),
            "semanticFromFrames": True,
        },
    }


def np_is_zero_vec(v: List[float]) -> bool:
    return len(v) >= 3 and abs(v[0]) < 1e-9 and abs(v[1]) < 1e-9 and abs(v[2]) < 1e-9


def _update_stage1_semantic(stage1: Dict[str, Any], effect_name: str, semantic_description: str) -> Dict[str, Any]:
    stage1_out = dict(stage1)
    s_in = stage1_out.get("S", {}) if isinstance(stage1_out.get("S"), dict) else {}

    base_description = semantic_description or s_in.get("description", f"VFX {effect_name}")
    description = _build_semantic_text(effect_name, base_description)

    s_out = dict(s_in)
    s_out["description"] = description
    s_out["embedding"] = _hashed_embedding(description, dim=1536)
    stage1_out["S"] = s_out
    return stage1_out


def _resolve_provider(requested_provider: str, google_api_key: str) -> str:
    provider = (requested_provider or "auto").lower()
    if provider == "auto":
        return "google_ai_studio" if google_api_key else "ollama"
    return provider


def run_conversion(args: argparse.Namespace) -> None:
    rep_root = Path(args.representations_dir).resolve()
    frames_root = Path(args.frames_dir).resolve()
    output_path = Path(args.output).resolve()

    if not rep_root.exists():
        raise FileNotFoundError(f"Representations folder not found: {rep_root}")
    if not frames_root.exists():
        raise FileNotFoundError(f"Frames folder not found: {frames_root}")

    google_api_key = args.google_api_key or os.getenv("GOOGLE_API_KEY", "")
    provider = _resolve_provider(args.provider, google_api_key)

    if provider == "google_ai_studio" and not google_api_key:
        raise ValueError("GOOGLE_API_KEY is missing. Set environment variable or --google-api-key.")

    model_name = args.model
    if not model_name:
        model_name = "gemma-4-31b-it" if provider == "google_ai_studio" else "gemma4:e4b"

    print(f"Semantic provider={provider}, model={model_name}")

    client = SemanticVisionClient(
        provider=provider,
        model_name=model_name,
        timeout_seconds=args.timeout_seconds,
        max_retries=args.max_retries,
        google_api_key=google_api_key,
    )

    stage1_files = sorted(rep_root.glob("*.json"))
    if args.max_effects > 0:
        stage1_files = stage1_files[: args.max_effects]

    converted_effects: List[Dict[str, Any]] = []
    write_stage1_semantics = args.write_back_representations or bool(args.write_back_representations_dir)
    write_back_dir = Path(args.write_back_representations_dir).resolve() if args.write_back_representations_dir else None
    if write_back_dir:
        write_back_dir.mkdir(parents=True, exist_ok=True)

    output_per_effect_dir_arg = args.output_per_effect_dir or args.database_folder
    output_per_effect_dir = Path(output_per_effect_dir_arg).resolve() if output_per_effect_dir_arg else None
    if output_per_effect_dir:
        output_per_effect_dir.mkdir(parents=True, exist_ok=True)

    for idx, file_path in enumerate(stage1_files, start=1):
        stage1 = _load_stage1_json(file_path)
        if not stage1:
            continue

        effect_name = stage1.get("prefabName") or file_path.stem
        frame_paths = _find_frames_for_effect(frames_root, effect_name)
        selected_frames = _select_even_frames(frame_paths, args.max_frames)

        print(
            f"[{idx}/{len(stage1_files)}] {effect_name}: "
            f"found {len(frame_paths)} frames, using {len(selected_frames)}"
        )

        semantic_description = client.describe_effect(effect_name, selected_frames)
        converted = _convert_stage1_to_stage2(stage1, semantic_description, effect_name)
        converted_effects.append(converted)

        if write_stage1_semantics:
            updated_stage1 = _update_stage1_semantic(stage1, effect_name, semantic_description)
            write_target = (write_back_dir / file_path.name) if write_back_dir else file_path
            with write_target.open("w", encoding="utf-8") as f:
                json.dump(updated_stage1, f, ensure_ascii=True, indent=4)

        if output_per_effect_dir:
            per_file = output_per_effect_dir / f"{effect_name}.json"
            with per_file.open("w", encoding="utf-8") as f:
                json.dump(converted, f, ensure_ascii=True, indent=2)

    db = {
        "version": "2.0-converted-from-stage1",
        "effectCount": len(converted_effects),
        "effects": converted_effects,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=True, indent=2)

    print(f"\nDone. Converted {len(converted_effects)} effects.")
    print(f"Output database: {output_path}")
    if output_per_effect_dir:
        print(f"Per-effect outputs: {output_per_effect_dir}")
    if write_stage1_semantics:
        if write_back_dir:
            print(f"Updated Stage1 copies: {write_back_dir}")
        else:
            print(f"Updated Stage1 representations in place: {rep_root}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Convert Stage 1 Unity outputs into Stage 2 search JSON, using Gemma vision on captured frames."
    )
    parser.add_argument(
        "--representations-dir",
        default=os.path.join("..", "Unity CLI", "VFXData", "Representations"),
        help="Path to Stage 1 representation JSON files.",
    )
    parser.add_argument(
        "--frames-dir",
        default=os.path.join("..", "Unity CLI", "VFXData", "Frames"),
        help="Path to captured frame folders.",
    )
    parser.add_argument(
        "--output",
        default="database.converted.json",
        help="Path to output combined database JSON.",
    )
    parser.add_argument(
        "--output-per-effect-dir",
        default="",
        help="Optional folder to also write per-effect converted JSON.",
    )
    parser.add_argument(
        "--database-folder",
        default=os.path.join("..", "Unity CLI", "VFXData", "Database"),
        help="Folder for per-effect converted JSON database files (used when --output-per-effect-dir is empty).",
    )
    parser.add_argument(
        "--write-back-representations",
        action="store_true",
        help="Write enriched S (description + embedding) back into JSON files in representations-dir.",
    )
    parser.add_argument(
        "--write-back-representations-dir",
        default="",
        help="Optional output folder for updated Stage1 copies. When set, source representations are not overwritten.",
    )
    parser.add_argument(
        "--provider",
        choices=["auto", "google_ai_studio", "ollama"],
        default=os.getenv("LLM_PROVIDER", "auto"),
        help="Semantic vision provider. Use 'auto' to prefer Google AI Studio when API key is available.",
    )
    parser.add_argument(
        "--model",
        default=os.getenv("LLM_MODEL", ""),
        help="Model name. Example cloud: gemma-4-31b-it, local: gemma4:e4b",
    )
    parser.add_argument(
        "--google-api-key",
        default=os.getenv("GOOGLE_API_KEY", ""),
        help="Google API key (optional if GOOGLE_API_KEY env is set).",
    )
    parser.add_argument("--max-frames", type=int, default=4, help="Max frames per effect sent to vision model.")
    parser.add_argument("--max-effects", type=int, default=0, help="Limit number of effects to convert (0 = all).")
    parser.add_argument("--timeout-seconds", type=int, default=180, help="HTTP timeout in seconds.")
    parser.add_argument("--max-retries", type=int, default=2, help="Retries for model requests.")
    return parser


if __name__ == "__main__":
    args = build_parser().parse_args()
    run_conversion(args)
