import argparse
import base64
import colorsys
import hashlib
import json
import math
import os
import re
import time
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


def _embed(text: str, frame_path: str = None, dim: int = 2048) -> List[float]:
    try:
        from embedder import is_available, embed_effect, get_dim
        if is_available():
            return embed_effect(text, frame_path)
    except Exception:
        pass
    return _hashed_embedding(text, dim=dim)


def _hashed_embedding(text: str, dim: int = 2048) -> List[float]:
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


def _redact_api_keys(message: Any) -> str:
    return re.sub(r"key=[^&\s)]+", "key=<redacted>", str(message))


def _build_semantic_text(effect_name: str, description: str, include_name: bool = False) -> str:
    name = str(effect_name or "").replace("_", " ").strip()
    desc = re.sub(r"\s+", " ", str(description or "").strip())

    if not desc:
        return name or "vfx effect"
    # Strip any leading "<name>. " prefix if VLM echoed it
    if name:
        prefix = f"{name}."
        if desc.lower().startswith(prefix.lower()):
            stripped = desc[len(prefix) :].strip()
            if stripped:
                desc = stripped
    if include_name and name:
        return f"{name}. {desc}"
    return desc


def _is_niagara_k(data: Dict[str, Any]) -> bool:
    return isinstance(data.get("schemaVersion"), str) and "niagara" in data["schemaVersion"].lower()


def _is_multik(data: Dict[str, Any]) -> bool:
    if not isinstance(data.get("schemaVersion"), str):
        return False
    ver = data["schemaVersion"].lower()
    return "multicomponent" in ver or "niagara" in ver


def _resample(values: List[Any], target: int) -> List[Any]:
    if not values:
        return [None] * target
    if len(values) <= target:
        out = list(values)
        while len(out) < target:
            out.append(out[-1])
        return out
    step = (len(values) - 1) / (target - 1)
    return [values[round(i * step)] for i in range(target)]


def _infer_niagara_role(comp: Dict[str, Any]) -> str:
    explicit = str(comp.get("role") or "").strip().lower()
    renderer_types = [str(r).strip().lower() for r in (comp.get("rendererTypes") or []) if r]
    name = str(comp.get("id") or "").lower()

    if renderer_types == ["light"] or ("light" in renderer_types and len(renderer_types) == 1):
        return "flash"
    if "ribbon" in renderer_types:
        return "trail"
    if any(k in name for k in ("spark", "ember", "debris", "shard", "chunk")):
        return "debris"
    if any(k in name for k in ("trail", "wake", "tail", "ribbon", "streak")):
        return "trail"
    if any(k in name for k in ("flash", "burst", "impact", "hit", "flare")):
        return "flash"
    if "decal" in renderer_types or any(k in name for k in ("smoke", "haze", "aura", "glow", "distort", "ring", "scorch")):
        return "aura"
    if explicit in {"core", "aura", "debris", "flash", "trail"}:
        return explicit
    return "core"


def _convert_multik_component(comp: Dict[str, Any], target_steps: int = 8, is_niagara: bool = False) -> Dict[str, Any]:
    frames = comp.get("frames", [])
    renderer_types = [str(r) for r in (comp.get("rendererTypes") or []) if r]
    sim_target = str(comp.get("simTarget") or "")
    role = _infer_niagara_role(comp) if is_niagara else comp.get("role", "core")

    if not frames:
        return {
            "id": comp.get("id", "Main"),
            "role": role,
            "shape": "cylinder" if any(r.lower() == "ribbon" for r in renderer_types) else "sphere",
            "trail": [[0.0, 0.0, 0.0] for _ in range(target_steps)],
            "colorTrail": [{"h": 0.0, "s": 0.0, "v": 0.0, "a": 0.0} for _ in range(target_steps)],
            "weight": 0.1,
            "countCurve": [0.0] * target_steps,
            "meanSpeed": 0.0,
            "rendererTypes": renderer_types,
            "simTarget": sim_target,
            "missingTelemetry": True,
        }

    # Precompute frame radii & scales for single-particle expansion fallback (e.g. Mesh shockwave / shield dome)
    frame_radii: List[float] = []
    frame_heights: List[float] = []
    valid_aabb_count = 0
    for f in frames:
        aabb = f.get("aabb")
        if isinstance(aabb, dict):
            mn = _to_vec3(aabb.get("min", [0, 0, 0]))
            mx = _to_vec3(aabb.get("max", [0, 0, 0]))
            if is_niagara:
                # UE5 Z-axial meters: X, Y horizontal; Z vertical
                h_ext = max(0.0, mx[2] - mn[2])
                r_ext = max(0.0, mx[0] - mn[0], mx[1] - mn[1]) * 0.5
            else:
                # Legacy Y-up: X, Z horizontal; Y vertical
                h_ext = max(0.0, mx[1] - mn[1])
                r_ext = max(0.0, mx[0] - mn[0], mx[2] - mn[2])
            frame_heights.append(h_ext)
            frame_radii.append(r_ext)
            valid_aabb_count += 1
        else:
            avg_scale = float(f.get("avgScale", 0.0) or 0.0)
            frame_heights.append(avg_scale)
            frame_radii.append(avg_scale)

    # Trail from cylindricalVelocity (NiagaraK v2: [v_radial, v_axial, v_angular]),
    # velocity (legacy particleSystem), or centroid/pos deltas
    velocities: List[List[float]] = []
    scalar_speeds: List[float] = []
    for i, f in enumerate(frames):
        cyl_v = f.get("cylindricalVelocity")
        v = f.get("velocity")
        mean_spd = f.get("meanSpeed")
        if cyl_v and isinstance(cyl_v, (list, tuple)) and len(cyl_v) >= 3:
            vec = [float(cyl_v[0]), float(cyl_v[1]), float(cyl_v[2])]
        elif v and isinstance(v, (list, tuple)) and len(v) >= 3:
            vec = [float(v[0]), float(v[1]), float(v[2])]
        elif i > 0:
            pos_key = "centroid" if "centroid" in f else "pos"
            prev_pos = _to_vec3(frames[i - 1].get(pos_key, [0, 0, 0]))
            cur_pos = _to_vec3(f.get(pos_key, [0, 0, 0]))
            prev_t = float(frames[i - 1].get("t", 0))
            cur_t = float(f.get("t", 0))
            dt = cur_t - prev_t if cur_t > prev_t else 0.125
            vec = [(cur_pos[j] - prev_pos[j]) / dt for j in range(3)]
        else:
            vec = [0.0, 0.0, 0.0]

        # Scale/AABB radial growth fallback when particle translational velocity is ~0
        vec_mag = math.sqrt(vec[0] * vec[0] + vec[1] * vec[1] + vec[2] * vec[2])
        if is_niagara and vec_mag < 0.02 and i > 0:
            prev_t = float(frames[i - 1].get("t", 0))
            cur_t = float(f.get("t", 0))
            dt = cur_t - prev_t if cur_t > prev_t else 0.125
            dr = (frame_radii[i] - frame_radii[i - 1]) / dt
            if abs(dr) > 0.02:
                vec[0] = dr
                vec_mag = abs(dr)

        velocities.append(vec)
        if mean_spd is not None:
            scalar_speeds.append(max(float(mean_spd), vec_mag))
        else:
            scalar_speeds.append(vec_mag)

    trail = _resample(velocities, target_steps)
    speed_curve = _resample(scalar_speeds, target_steps)
    mean_speed = sum(float(s or 0.0) for s in speed_curve) / max(len(speed_curve), 1)

    # Color from emissive RGB -> HSVA
    colors: List[Dict[str, float]] = []
    for f in frames:
        e = f.get("emissive", {})
        r = min(max(float(e.get("r", 0)), 0.0), 1.0)
        g = min(max(float(e.get("g", 0)), 0.0), 1.0)
        b = min(max(float(e.get("b", 0)), 0.0), 1.0)
        h, s, v = colorsys.rgb_to_hsv(r, g, b)
        colors.append({"h": h, "s": s, "v": v, "a": float(f.get("alpha", 1.0))})
    color_trail = _resample(colors, target_steps)

    # Shape from AABB aspect ratios (+ Ribbon awareness)
    if valid_aabb_count > 0:
        if is_niagara:
            # Diameter vs height so aspect threshold matches legacy diameter-based ratio
            diameters = [r * 2.0 for r, f in zip(frame_radii, frames) if isinstance(f.get("aabb"), dict)]
            heights = [h for h, f in zip(frame_heights, frames) if isinstance(f.get("aabb"), dict)]
            avg_h = sum(heights) / max(len(heights), 1)
            avg_d = max(sum(diameters) / max(len(diameters), 1), 0.001)
            ratio = avg_h / avg_d
        else:
            heights = [h for h, f in zip(frame_heights, frames) if isinstance(f.get("aabb"), dict)]
            radii = [r for r, f in zip(frame_radii, frames) if isinstance(f.get("aabb"), dict)]
            avg_h = sum(heights) / max(len(heights), 1)
            avg_r = max(sum(radii) / max(len(radii), 1), 0.001)
            ratio = avg_h / avg_r
        shape = "circle" if ratio < 0.3 else ("cylinder" if ratio > 1.5 else "sphere")
    else:
        shape = "cylinder" if any(r.lower() == "ribbon" for r in renderer_types) else "sphere"

    # Weight from average particle count (with minimum 1.0 for single-mesh/ribbon emitters that are visible)
    counts = [float(f.get("count", 0)) for f in frames]
    avg_count = sum(counts) / max(len(counts), 1)
    if avg_count <= 0.0 and valid_aabb_count > 0:
        weight = 1.0
    else:
        weight = max(avg_count, 0.1)

    count_curve = _resample(counts, target_steps)
    missing_telemetry = (avg_count <= 0.0 and valid_aabb_count == 0)

    return {
        "id": comp.get("id", "Main"),
        "role": role,
        "shape": shape,
        "trail": trail,
        "colorTrail": color_trail,
        "weight": weight,
        "countCurve": count_curve,
        "meanSpeed": round(mean_speed, 4),
        "rendererTypes": renderer_types,
        "simTarget": sim_target,
        "missingTelemetry": missing_telemetry,
    }


def _convert_multik_to_stage2(
    multik: Dict[str, Any],
    semantic_description: str,
    effect_name: str,
    frame_path: str = None,
    include_name_in_semantic: bool = True,
    compute_embedding: bool = True,
) -> Dict[str, Any]:
    is_niagara = _is_niagara_k(multik)
    components = [
        _convert_multik_component(c, is_niagara=is_niagara)
        for c in multik.get("components", [])
        if isinstance(c, dict)
    ]
    if not components:
        components = [
            {
                "id": "Main",
                "role": "core",
                "shape": "sphere",
                "trail": [[0.0, 0.0, 0.0] for _ in range(8)],
                "colorTrail": [{"h": 0.0, "s": 0.0, "v": 0.0, "a": 0.0} for _ in range(8)],
                "weight": 0.1,
                "countCurve": [0.0] * 8,
                "meanSpeed": 0.0,
                "missingTelemetry": True,
            }
        ]

    duration = float(multik.get("simulationDuration", 1.0) or 1.0)
    asset_path = multik.get("assetPath") or multik.get("prefabPath") or ""
    preview_strip_path = multik.get("previewStripPath", "")
    rendered_frame_dir = multik.get("renderedFrameDir", "")

    description = (
        _build_semantic_text(effect_name, semantic_description)
        if include_name_in_semantic
        else (str(semantic_description or "").strip() or effect_name)
    )
    raw_text = f"{description} From asset: {asset_path}".strip()

    tags = _infer_k_tags_from_components(
        effect_name=effect_name,
        description=description,
        duration=duration,
        components=components,
        existing_tags={},
        is_cylindrical=is_niagara,
    )

    return {
        "id": effect_name,
        "assetPath": asset_path,
        "prefabPath": asset_path,
        "previewStripPath": preview_strip_path,
        "renderedFrameDir": rendered_frame_dir,
        "artworkName": "",
        "S": {
            "description": description,
            "summary": description,
            "embedding": _embed(description, frame_path) if compute_embedding else [],
            "rawText": raw_text,
        },
        "K": {
            "duration": duration,
            "components": components,
            "origin": [0.0, 0.0, 0.0],
            "axis": [0.0, 0.0, 1.0] if is_niagara else [0.0, 1.0, 0.0],
            "coordinateConvention": multik.get("coordinateConvention", "cylindrical-meters-z-axial" if is_niagara else "cartesian"),
            "tags": tags,
        },
        "source": {
            "stage1Timestamp": multik.get("timestamp", ""),
            "schemaVersion": multik.get("schemaVersion", ""),
            "semanticFromFrames": True,
        },
    }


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


def _extract_text_tags(text: str, include_default_speed: bool = True) -> Dict[str, List[str]]:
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

    if include_default_speed and not out["speed"]:
        out["speed"].append("medium")

    return out


def _infer_motion_tags_from_trail(
    trail: Any,
    is_cylindrical: bool = False,
    mean_speed_override: float | None = None,
) -> List[str]:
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
    if mean_speed_override is not None and float(mean_speed_override) > avg_speed:
        avg_speed = float(mean_speed_override)

    tags: List[str] = []
    if is_cylindrical:
        # t[k] = [v_radial, v_axial, v_angular] in m/s
        avg_radial = sum(v[0] for v in t) / len(t)
        avg_axial = sum(abs(v[1]) for v in t) / len(t)
        avg_angular = sum(abs(v[2]) for v in t) / len(t)

        if avg_speed < 0.015:
            tags.append("static")
        else:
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
    is_cylindrical: bool = False,
) -> Dict[str, List[str]]:
    tags = _normalize_k_tags(existing_tags)
    max_comp_speed = 0.0

    for comp in components:
        shape = _shape_name(comp.get("shape", "sphere"))
        if shape and shape not in tags["shape"]:
            tags["shape"].append(shape)

        hues = [
            float(c.get("h", 0.0))
            for c in comp.get("colorTrail", [])
            if isinstance(c, dict) and float(c.get("v", 1.0)) > 0.05
        ]
        sats = [
            float(c.get("s", 1.0))
            for c in comp.get("colorTrail", [])
            if isinstance(c, dict) and float(c.get("v", 1.0)) > 0.05
        ]
        if hues:
            avg_sat = sum(sats) / len(sats) if sats else 1.0
            color = "white" if avg_sat < 0.12 else _hue_to_color_name(sum(hues) / len(hues))
            if color not in tags["color"]:
                tags["color"].append(color)

        comp_mean_speed = comp.get("meanSpeed")
        if comp_mean_speed is not None:
            max_comp_speed = max(max_comp_speed, float(comp_mean_speed))

        for motion in _infer_motion_tags_from_trail(
            comp.get("trail", []),
            is_cylindrical=is_cylindrical,
            mean_speed_override=comp_mean_speed,
        ):
            if motion not in tags["motion"]:
                tags["motion"].append(motion)

        # Pulse detection from normalized countCurve peaks
        curve = comp.get("countCurve", [])
        if isinstance(curve, list) and len(curve) >= 5:
            mx = max([float(x or 0.0) for x in curve] + [0.0])
            if mx > 0:
                norm_c = [float(x or 0.0) / mx for x in curve]
                peaks = sum(
                    1
                    for idx in range(1, len(norm_c) - 1)
                    if norm_c[idx] > norm_c[idx - 1] + 0.15 and norm_c[idx] > norm_c[idx + 1] + 0.15
                )
                if peaks >= 2 and "pulse" not in tags["motion"]:
                    tags["motion"].append("pulse")

        tags = _merge_k_tags(tags, _extract_text_tags(str(comp.get("id", "")), include_default_speed=False))

    if not tags["speed"] and max_comp_speed > 0.0:
        if max_comp_speed > 0.25:
            tags["speed"].append("fast")
        elif max_comp_speed < 0.04:
            tags["speed"].append("slow")
        else:
            tags["speed"].append("medium")

    tags = _merge_k_tags(tags, _extract_text_tags(f"{effect_name} {description}", include_default_speed=False))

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


def _load_dotenv_if_needed() -> None:
    if os.getenv("GOOGLE_API_KEY"):
        return
    candidates = [
        Path(__file__).resolve().parent / ".env",
        Path(__file__).resolve().parent.parent / ".env",
    ]
    for env_path in candidates:
        if not env_path.exists():
            continue
        try:
            for line in env_path.read_text(encoding="utf-8").splitlines():
                s = line.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                k, v = s.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k and k not in os.environ:
                    os.environ[k] = v
        except Exception:
            pass


def _select_even_frames(frame_paths: List[str], max_frames: int) -> List[str]:
    if max_frames <= 0:
        return frame_paths
    if len(frame_paths) <= max_frames:
        return frame_paths
    if max_frames == 1:
        return [frame_paths[0]]

    selected: List[str] = []
    step = (len(frame_paths) - 1) / (max_frames - 1)
    for i in range(max_frames):
        idx = round(i * step)
        selected.append(frame_paths[idx])
    return selected


def _frame_sort_key(path: str) -> tuple[int, int, str]:
    name = Path(path).stem
    match = re.search(r"_(\d+)_(\d+)$", name)
    if match:
        return (int(match.group(1)), int(match.group(2)), name)
    return (10**9, 10**9, name)


def _select_peak_keyframes(
    frame_paths: List[str],
    max_frames: int = 5,
) -> tuple[List[str], Dict[str, Any]]:
    """
    AKS-inspired adaptive peak-keyframe selector (512x512 full-res frames).
    Scores V0 frames by non-background pixel energy and picks onset, peak, decay,
    plus oblique views (V2, V4) at peak.
    """
    ordered = sorted(frame_paths, key=_frame_sort_key)
    stats: Dict[str, Any] = {
        "max_diff_pixels": 0,
        "peak_luma_delta": 0.0,
        "is_near_empty": True,
        "peak_frame_idx": 0,
        "frame_labels": [],
    }
    if not ordered:
        return [], stats

    from PIL import Image
    import numpy as np

    by_view: Dict[int, Dict[int, str]] = {}
    for fp in ordered:
        f_idx, v_idx, _ = _frame_sort_key(fp)
        by_view.setdefault(v_idx, {})[f_idx] = fp

    v0_map = by_view.get(0) or next(iter(by_view.values()), {})
    v0_indices = sorted(v0_map.keys())
    if not v0_indices:
        fallback = _select_even_frames(ordered, max(1, max_frames))
        return fallback, stats

    scores: List[tuple[int, int, float]] = []
    for f_idx in v0_indices:
        fp = v0_map[f_idx]
        try:
            with Image.open(fp) as img:
                arr = np.asarray(img.convert("RGB"), dtype=np.int16)
            corner = arr[2, 2]
            diff = np.abs(arr - corner).max(axis=2)
            diff_px = int((diff > 18).sum())
            corner_luma = (0.2126 * corner[0] + 0.7152 * corner[1] + 0.0722 * corner[2]) / 255.0
            luma = (0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]) / 255.0
            peak_delta = float(np.abs(luma - corner_luma).max())
            scores.append((f_idx, diff_px, peak_delta))
        except Exception:
            scores.append((f_idx, 0, 0.0))

    best_idx, max_diff, max_luma = max(scores, key=lambda x: (x[1], x[2]))
    stats["max_diff_pixels"] = int(max_diff)
    stats["peak_luma_delta"] = round(float(max_luma), 3)
    stats["peak_frame_idx"] = int(best_idx)
    stats["is_near_empty"] = bool(max_diff < 50 or max_luma < 0.08)

    if max_diff < 25:
        early = [v0_map[i] for i in v0_indices[: min(4, len(v0_indices))]]
        stats["frame_labels"] = [f"V0@F{i}" for i in v0_indices[: len(early)]]
        return early[: max(1, max_frames)], stats

    thresh = max(25, int(max_diff * 0.10))
    active = [f for (f, d, _) in scores if d >= thresh]
    if not active:
        active = [best_idx]

    f_onset = active[0]
    f_peak = best_idx
    post_peak = [f for f in active if f >= f_peak]
    f_decay = post_peak[min(len(post_peak) - 1, max(0, int(len(post_peak) * 0.7)))] if post_peak else active[-1]

    picks: List[tuple[str, str]] = []
    seen: set[str] = set()
    candidates: List[tuple[str, str]] = [
        (v0_map.get(f_onset, ""), f"V0@F{f_onset} (onset)"),
        (v0_map.get(f_peak, ""), f"V0@F{f_peak} (peak)"),
        (v0_map.get(f_decay, ""), f"V0@F{f_decay} (decay)"),
    ]
    for alt_v in (2, 4, 1):
        alt_map = by_view.get(alt_v, {})
        if f_peak in alt_map:
            candidates.append((alt_map[f_peak], f"V{alt_v}@F{f_peak} (oblique)"))

    target_n = max(1, max_frames) if max_frames > 0 else 5
    for path_str, label in candidates:
        if path_str and path_str not in seen:
            seen.add(path_str)
            picks.append((path_str, label))
        if len(picks) >= target_n:
            break

    stats["frame_labels"] = [lbl for (_, lbl) in picks]
    return [p for (p, _) in picks], stats


def _summarize_niagarak_for_vlm(raw: Dict[str, Any]) -> str:
    """Build a compact factual telemetry block from NiagaraK v2 / MultiK for VLM grounding."""
    if not isinstance(raw, dict):
        return ""
    dur = float(raw.get("duration") or raw.get("K", {}).get("duration") or 0.0)
    emitters = raw.get("emitters") or raw.get("components") or raw.get("K", {}).get("components") or []
    asset_name = str(raw.get("assetName") or raw.get("prefabName") or "")
    is_loop = "loop" in asset_name.lower() or "infinite" in asset_name.lower()

    lines = [
        f"- Duration: {dur:.2f}s ({'looping/continuous' if is_loop else 'burst/finite'})",
        f"- Emitter count: {len(emitters)}",
    ]
    for em in emitters[:6]:
        if not isinstance(em, dict):
            continue
        em_id = str(em.get("id") or em.get("name") or "Emitter")
        sim = str(em.get("simTarget") or em.get("sim_target") or "")
        renderer = str(em.get("renderer") or em.get("shape") or em.get("role") or "")
        frames = em.get("frames") or []
        peak_p = 0
        max_rad = 0.0
        max_ax = 0.0
        max_ang = 0.0
        hues: List[float] = []
        sats: List[float] = []
        vals: List[float] = []
        for f in frames:
            if not isinstance(f, dict):
                continue
            peak_p = max(peak_p, int(f.get("activeCount") or f.get("particleCount") or 0))
            cv = f.get("cylindricalVelocity") or [0.0, 0.0, 0.0]
            if isinstance(cv, list) and len(cv) >= 3:
                max_rad = max(max_rad, abs(float(cv[0])))
                max_ax = max(max_ax, abs(float(cv[1])))
                max_ang = max(max_ang, abs(float(cv[2])))
            col = f.get("color") or f.get("dominantColor")
            if isinstance(col, dict) and "h" in col:
                hues.append(float(col.get("h", 0.0)))
                sats.append(float(col.get("s", 0.0)))
                vals.append(float(col.get("v", 0.0)))
        color_note = ""
        if hues:
            avg_h = sum(hues) / len(hues)
            avg_s = sum(sats) / len(sats)
            avg_v = sum(vals) / len(vals)
            if avg_v < 0.15:
                color_note = "very dark"
            elif avg_s < 0.18:
                color_note = "white/grey"
            else:
                color_note = _hue_to_color_name(avg_h)
        motion_parts: List[str] = []
        if max_rad > 0.35:
            motion_parts.append(f"radial={max_rad:.1f}m/s")
        if max_ax > 0.35:
            motion_parts.append(f"axial={max_ax:.1f}m/s")
        if max_ang > 0.35:
            motion_parts.append(f"angular={max_ang:.1f}m/s")
        motion_str = ", ".join(motion_parts) if motion_parts else "near-stationary"
        lines.append(
            f"  * {em_id} [{sim} {renderer}]: peakParticles={peak_p}, color={color_note or 'n/a'}, velocity=({motion_str})"
        )
    return "\n".join(lines)


def _build_contact_sheets(
    frame_paths: List[str],
    output_root: Path,
    effect_name: str,
    thumb_size: int,
    rows_per_sheet: int,
    view_count: int,
    layout: str,
) -> List[str]:
    from PIL import Image, ImageOps

    ordered = sorted(frame_paths, key=_frame_sort_key)
    if not ordered:
        return []

    columns = max(1, int(view_count))
    rows = max(1, int(rows_per_sheet))
    thumb = max(32, int(thumb_size))
    safe_effect = re.sub(r"[^A-Za-z0-9_.-]+", "_", effect_name).strip("_") or "effect"
    output_dir = output_root / safe_effect
    output_dir.mkdir(parents=True, exist_ok=True)

    if layout == "view-timelines":
        by_view: Dict[int, List[str]] = {view_idx: [] for view_idx in range(columns)}
        fallback_view = 0
        for frame_path in ordered:
            _, view_idx, _ = _frame_sort_key(frame_path)
            if view_idx >= columns:
                view_idx = fallback_view % columns
                fallback_view += 1
            by_view[view_idx].append(frame_path)

        out_paths: List[str] = []
        for view_idx in range(columns):
            view_frames = by_view.get(view_idx, [])
            if not view_frames:
                continue
            sheet_cols = max(1, math.ceil(len(view_frames) / rows))
            canvas = Image.new("RGB", (sheet_cols * thumb, rows * thumb), color=(8, 8, 8))

            for idx, image_path in enumerate(view_frames):
                with Image.open(image_path) as image:
                    tile = ImageOps.fit(image.convert("RGB"), (thumb, thumb), method=Image.Resampling.LANCZOS)
                x = (idx % sheet_cols) * thumb
                y = (idx // sheet_cols) * thumb
                canvas.paste(tile, (x, y))

            out_path = output_dir / f"{safe_effect}_view_{view_idx:02d}_timeline.png"
            canvas.save(out_path)
            out_paths.append(str(out_path))
        return out_paths

    frames_per_sheet = columns * rows
    out_paths: List[str] = []
    for sheet_idx, start in enumerate(range(0, len(ordered), frames_per_sheet), start=1):
        chunk = ordered[start : start + frames_per_sheet]
        sheet_rows = max(1, math.ceil(len(chunk) / columns))
        canvas = Image.new("RGB", (columns * thumb, sheet_rows * thumb), color=(8, 8, 8))

        for idx, image_path in enumerate(chunk):
            with Image.open(image_path) as image:
                tile = ImageOps.fit(image.convert("RGB"), (thumb, thumb), method=Image.Resampling.LANCZOS)
            x = (idx % columns) * thumb
            y = (idx // columns) * thumb
            canvas.paste(tile, (x, y))

        out_path = output_dir / f"{safe_effect}_contact_sheet_{sheet_idx:02d}.png"
        canvas.save(out_path)
        out_paths.append(str(out_path))

    return out_paths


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
        ollama_num_ctx: int = 8192,
        min_interval_seconds: float = 0.0,
    ):
        self.provider = provider.lower()
        self.model_name = model_name
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.google_api_key = google_api_key
        self.ollama_url = ollama_url
        self.ollama_num_ctx = int(ollama_num_ctx)
        self.google_base_url = "https://generativelanguage.googleapis.com/v1beta/models"
        self.min_interval_seconds = max(0.0, float(min_interval_seconds))
        self._last_request_at = 0.0
        self.last_structured_aspects: Dict[str, Any] = {}

    def _throttle(self) -> None:
        if self.min_interval_seconds <= 0.0 or self._last_request_at <= 0.0:
            return
        elapsed = time.time() - self._last_request_at
        if elapsed < self.min_interval_seconds:
            time.sleep(self.min_interval_seconds - elapsed)

    def _generate_with_ollama(self, prompt: str, image_paths: List[str], use_json: bool = False) -> str:
        self._throttle()
        images_b64 = [_image_to_base64(p) for p in image_paths]
        options = {"num_ctx": self.ollama_num_ctx} if self.ollama_num_ctx > 0 else {}
        if self.ollama_url.endswith("/api/generate"):
            chat_url = self.ollama_url[: -len("/api/generate")] + "/api/chat"
            payload: Dict[str, Any] = {
                "model": self.model_name,
                "messages": [{"role": "user", "content": prompt, "images": images_b64}],
                "stream": False,
                "think": False,
                "options": options,
            }
            if use_json:
                payload["format"] = "json"
            response = requests.post(chat_url, json=payload, timeout=self.timeout_seconds)
            self._last_request_at = time.time()
            response.raise_for_status()
            data = response.json()
            msg = data.get("message")
            if isinstance(msg, dict):
                return str(msg.get("content", "") or "").strip()
            return str(data.get("response", "") or "").strip()

        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "images": images_b64,
            "stream": False,
            "think": False,
            "options": options,
        }
        response = requests.post(self.ollama_url, json=payload, timeout=self.timeout_seconds)
        self._last_request_at = time.time()
        response.raise_for_status()
        return str(response.json().get("response", "") or "").strip()

    def _generate_with_google(self, prompt: str, image_paths: List[str], use_json: bool = False) -> str:
        if not self.google_api_key:
            raise ValueError("GOOGLE_API_KEY is missing. Set environment variable or --google-api-key.")
        self._throttle()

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

        gen_cfg: Dict[str, Any] = {"temperature": 0.2}
        if use_json:
            gen_cfg["responseMimeType"] = "application/json"
        if "gemma-4" in self.model_name.lower():
            gen_cfg["thinkingConfig"] = {"thinkingLevel": "MINIMAL"}

        payload = {
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": gen_cfg,
        }

        response = requests.post(url, json=payload, timeout=self.timeout_seconds)
        self._last_request_at = time.time()
        response.raise_for_status()

        data = response.json()
        candidates = data.get("candidates", [])
        if not candidates:
            raise ValueError(f"No candidates returned from Google API: {data}")

        response_parts = candidates[0].get("content", {}).get("parts", [])
        text_chunks = [
            p.get("text", "")
            for p in response_parts
            if isinstance(p, dict) and not p.get("thought", False)
        ]
        if not text_chunks:
            text_chunks = [p.get("text", "") for p in response_parts if isinstance(p, dict)]
        raw_text = "\n".join([t for t in text_chunks if t]).strip()
        if not raw_text:
            raise ValueError(f"Google API returned empty text: {data}")
        return raw_text

    def describe_effect(
        self,
        effect_name: str,
        image_paths: List[str],
        layout_note: str = "",
        exclude_name_hint: bool = False,
        telemetry_summary: str = "",
        vision_stats: Dict[str, Any] | None = None,
    ) -> str:
        self.last_structured_aspects = {}
        if self.provider == "mock":
            clean_label = str(effect_name or "Niagara VFX").replace("NS_", "").replace("_", " ").strip()
            return f"Unreal Engine 5 Niagara visual effect depicting {clean_label}."

        name_clause = "" if exclude_name_hint else f"Effect name hint: {effect_name}."
        vstats = vision_stats or {}
        labels = vstats.get("frame_labels") or []
        labels_str = ", ".join(labels) if labels else f"{len(image_paths)} captured frames"
        is_near_empty = bool(vstats.get("is_near_empty", False))
        telemetry_block = (
            f"\nVerified NiagaraK Telemetry:\n{telemetry_summary}\n"
            if telemetry_summary.strip()
            else ""
        )
        visibility_note = (
            "IMPORTANT: Pixel analysis shows the captured frames are very dark, sparse, or nearly empty "
            f"(max_diff_pixels={vstats.get('max_diff_pixels', 0)}, peak_luma_delta={vstats.get('peak_luma_delta', 0.0)}). "
            "Set visual_confidence to 'insufficient_visuals' or 'low' if particles are barely visible, and anchor your description strictly on Verified NiagaraK Telemetry without inventing unseen shapes or backgrounds.\n"
            if is_near_empty
            else ""
        )

        prompt = (
            "You are analyzing captured Unreal Engine 5 Niagara VFX frames rendered on a clean dark studio background (no floor/backdrop objects).\n"
            f"Provided frames ({labels_str}). {name_clause}\n"
            f"{layout_note.strip()}\n"
            f"{telemetry_block}"
            f"{visibility_note}"
            "Strict Grounding Rules:\n"
            "- Describe ONLY visual elements actually visible in the frames or physical facts explicitly present in Verified NiagaraK Telemetry.\n"
            "- NEVER invent floors, spheres, props, rooms, or environments.\n"
            "- Write concise, accurate English suitable for semantic VFX search.\n\n"
            "Return ONLY valid JSON with this exact schema:\n"
            "{\n"
            '  "visual_appearance": "1-2 sentences on colors, shapes, particle/ribbon/mesh look, and glow",\n'
            '  "temporal_motion": "1 sentence on onset-to-peak-to-decay motion, expansion, swirl, or trajectory",\n'
            '  "gameplay_usage": "1 short phrase/sentence on likely combat/environment game VFX role",\n'
            '  "visual_confidence": "high | low | insufficient_visuals",\n'
            '  "search_keywords": ["4 to 6 short search terms"]\n'
            "}"
        ).strip()

        if not image_paths:
            return f"Niagara VFX {effect_name} with unknown visuals (no frame files found)."

        for attempt in range(self.max_retries):
            try:
                if self.provider == "google_ai_studio":
                    raw = self._generate_with_google(prompt, image_paths, use_json=True)
                elif self.provider == "ollama":
                    raw = self._generate_with_ollama(prompt, image_paths, use_json=True)
                else:
                    raise ValueError(f"Unsupported provider '{self.provider}'. Use 'google_ai_studio' or 'ollama'.")

                print(
                    f"\n--- RAW {self.provider.upper()} VISION OUTPUT ({effect_name}, attempt {attempt + 1}) ---\n"
                    f"{raw}\n"
                    "----------------------------------------------------------------\n"
                )

                cleaned = _clean_llm_output(raw)
                try:
                    parsed = json.loads(cleaned)
                    if isinstance(parsed, dict):
                        self.last_structured_aspects = parsed
                        parts = [
                            str(parsed.get("visual_appearance") or "").strip(),
                            str(parsed.get("temporal_motion") or "").strip(),
                            str(parsed.get("gameplay_usage") or "").strip(),
                        ]
                        assembled = " ".join(p.rstrip(".") + "." for p in parts if p)
                        assembled = re.sub(r"\s+", " ", assembled).strip()
                        if assembled:
                            return assembled
                except json.JSONDecodeError:
                    pass

                fallback = re.sub(r"\s+", " ", cleaned).strip()
                return fallback if fallback else f"VFX {effect_name} visual effect."
            except requests.exceptions.Timeout:
                print(f"{effect_name}: attempt {attempt + 1} timed out, retrying...")
                if attempt == self.max_retries - 1:
                    print(f"{effect_name}: max retries reached.")
                else:
                    time.sleep(min(10.0, 2.0 * (attempt + 1)))
            except requests.exceptions.RequestException as ex:
                print(f"{effect_name}: attempt {attempt + 1} request failed: {_redact_api_keys(ex)}")
                if attempt == self.max_retries - 1:
                    print(f"{effect_name}: max retries reached.")
                else:
                    time.sleep(min(10.0, 2.0 * (attempt + 1)))
            except Exception as ex:
                print(f"{effect_name}: semantic extraction error: {_redact_api_keys(ex)}")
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
    compute_embedding: bool = True,
    include_name_in_semantic: bool = False,
) -> Dict[str, Any]:
    s1 = stage1.get("S", {}) if isinstance(stage1.get("S"), dict) else {}
    k1 = _extract_stage1_k(stage1)

    base_description = semantic_description or s1.get("description", f"VFX {effect_name}")
    description = _build_semantic_text(effect_name, base_description, include_name=include_name_in_semantic)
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
            "embedding": _embed(description) if compute_embedding else [],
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
    multik_root = Path(args.multik_dir).resolve()
    frames_root = Path(args.frames_dir).resolve()
    output_path = Path(args.output).resolve()

    if not multik_root.exists():
        raise FileNotFoundError(f"MultiK folder not found: {multik_root}")
    if not frames_root.exists():
        raise FileNotFoundError(f"Frames folder not found: {frames_root}")

    _load_dotenv_if_needed()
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
        ollama_num_ctx=args.ollama_num_ctx,
        min_interval_seconds=(60.0 / args.rate_limit_per_minute if args.rate_limit_per_minute > 0 else 0.0),
    )

    source_files = sorted(multik_root.glob("*.json"))
    if args.max_effects > 0:
        source_files = source_files[: args.max_effects]

    converted_effects: List[Dict[str, Any]] = []
    pending_embeddings: List[tuple[int, Optional[str], Optional[Path]]] = []

    output_per_effect_dir_arg = args.output_per_effect_dir or args.database_folder
    output_per_effect_dir = Path(output_per_effect_dir_arg).resolve() if output_per_effect_dir_arg else None
    if output_per_effect_dir:
        output_per_effect_dir.mkdir(parents=True, exist_ok=True)

    # Pass 1: Visual description generation (keeps VLM resident in VRAM across all effects).
    for idx, file_path in enumerate(source_files, start=1):
        raw = _load_stage1_json(file_path)
        if not raw:
            continue

        effect_name = raw.get("assetName") or raw.get("prefabName") or file_path.stem
        per_file = output_per_effect_dir / f"{effect_name}.json" if output_per_effect_dir else None
        frame_paths = _find_frames_for_effect(frames_root, effect_name)
        vision_stats: Dict[str, Any] = {}
        if args.frame_input_mode == "peak-frames":
            selected_frames, vision_stats = _select_peak_keyframes(
                frame_paths, args.max_frames if args.max_frames > 0 else 5
            )
        else:
            selected_frames = _select_even_frames(frame_paths, args.max_frames)
        best_frame = selected_frames[0] if selected_frames else None

        if args.resume_existing and per_file and per_file.exists():
            try:
                existing_obj = json.loads(per_file.read_text(encoding="utf-8"))
                existing_s = existing_obj.get("S", {}) if isinstance(existing_obj, dict) else {}
                if isinstance(existing_s, dict) and existing_s.get("embedding"):
                    converted_effects.append(existing_obj)
                    print(f"[{idx}/{len(source_files)}] {effect_name}: reused existing converted output")
                    continue
                if isinstance(existing_s, dict) and existing_s.get("description"):
                    out_idx = len(converted_effects)
                    converted_effects.append(existing_obj)
                    pending_embeddings.append((out_idx, best_frame, per_file))
                    print(f"[{idx}/{len(source_files)}] {effect_name}: reused description, queued for Pass 2 embedding")
                    continue
            except json.JSONDecodeError:
                print(f"[{idx}/{len(source_files)}] {effect_name}: existing output is invalid, regenerating")

        semantic_inputs = selected_frames
        layout_note = ""
        if args.frame_input_mode == "contact-sheet":
            semantic_inputs = _build_contact_sheets(
                selected_frames,
                Path(args.contact_sheet_dir).resolve(),
                effect_name,
                thumb_size=args.contact_sheet_thumb_size,
                rows_per_sheet=args.contact_sheet_rows,
                view_count=args.contact_sheet_view_count,
                layout=args.contact_sheet_layout,
            )
            if args.contact_sheet_layout == "view-timelines":
                layout_note = (
                    "The images are contact sheets covering the full capture sequence. "
                    "Each image is one fixed camera view across time; read each sheet left-to-right, top-to-bottom as the timeline. "
                    f"There are up to {args.contact_sheet_view_count} viewpoint sheets. Infer appearance and temporal motion from all views."
                )
            else:
                layout_note = (
                    "The images are contact sheets covering the full capture sequence. "
                    f"Each row is a later time step, each row contains {args.contact_sheet_view_count} camera views, "
                    "and consecutive sheets continue the timeline. Infer appearance and temporal motion from the full sequence."
                )

        print(
            f"[{idx}/{len(source_files)}] {effect_name}: "
            f"found {len(frame_paths)} frames, selected {len(selected_frames)}, "
            f"vision inputs {len(semantic_inputs)}"
        )

        telemetry_summary = _summarize_niagarak_for_vlm(raw)
        semantic_description = client.describe_effect(
            effect_name,
            semantic_inputs,
            layout_note=layout_note,
            exclude_name_hint=bool(getattr(args, "exclude_name_hint", False)),
            telemetry_summary=telemetry_summary,
            vision_stats=vision_stats,
        )

        if _is_multik(raw):
            converted = _convert_multik_to_stage2(
                raw,
                semantic_description,
                effect_name,
                frame_path=best_frame,
                include_name_in_semantic=False,
                compute_embedding=False,
            )
        else:
            converted = _convert_stage1_to_stage2(
                raw,
                semantic_description,
                effect_name,
                compute_embedding=False,
                include_name_in_semantic=False,
            )

        out_idx = len(converted_effects)
        converted_effects.append(converted)
        pending_embeddings.append((out_idx, best_frame, per_file))

        if per_file:
            with per_file.open("w", encoding="utf-8") as f:
                json.dump(converted, f, ensure_ascii=True, indent=2)

    # Pass 2: Dense semantic embedding generation (avoids VRAM swapping between VLM and embedder).
    if pending_embeddings:
        print(f"\n[Pass 2] Computing semantic embeddings for {len(pending_embeddings)} effects...")
        for pass2_idx, (out_idx, best_frame, per_file) in enumerate(pending_embeddings, start=1):
            converted = converted_effects[out_idx]
            desc = str((converted.get("S") or {}).get("description") or converted.get("id") or "")
            converted.setdefault("S", {})["embedding"] = _embed(desc, best_frame)
            if per_file:
                with per_file.open("w", encoding="utf-8") as f:
                    json.dump(converted, f, ensure_ascii=True, indent=2)
            if pass2_idx % 25 == 0 or pass2_idx == len(pending_embeddings):
                print(f"[Pass 2] Embedded {pass2_idx}/{len(pending_embeddings)}")

    db = {
        "version": "2.0-niagara",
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


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Convert UE5 NiagaraK v2 (or legacy MultiK) captures into Stage 2 search JSON, using Gemma vision on captured frames."
    )
    parser.add_argument(
        "--multik-dir",
        default=os.path.join("..", "VFXData", "NiagaraK"),
        help="Path to NiagaraK / MultiK JSON files (schema 2.0-niagara).",
    )
    parser.add_argument(
        "--frames-dir",
        default=os.path.join("..", "VFXData", "Frames"),
        help="Path to captured frame folders.",
    )
    parser.add_argument(
        "--output",
        default=os.path.join("..", "VFXData", "Database", "database.niagara.json"),
        help="Path to output combined database JSON.",
    )
    parser.add_argument(
        "--output-per-effect-dir",
        default="",
        help="Optional folder to also write per-effect converted JSON.",
    )
    parser.add_argument(
        "--database-folder",
        default=os.path.join("..", "VFXData", "Database", "PerEffect"),
        help="Folder for per-effect converted JSON database files (used when --output-per-effect-dir is empty).",
    )
    parser.add_argument(
        "--provider",
        choices=["auto", "google_ai_studio", "ollama", "mock"],
        default=os.getenv("LLM_PROVIDER", "auto"),
        help="Semantic vision provider ('auto', 'google_ai_studio', 'ollama', or 'mock' for offline testing).",
    )
    parser.add_argument(
        "--exclude-name-hint",
        action="store_true",
        help="Exclude asset name hint from VLM prompt and semantic text to prevent identity leakage in benchmarks.",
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
    parser.add_argument(
        "--max-frames",
        type=int,
        default=5,
        help="Max raw frames considered per effect before semantic packaging. Use 0 for the full folder.",
    )
    parser.add_argument(
        "--frame-input-mode",
        choices=["peak-frames", "selected", "contact-sheet"],
        default="peak-frames",
        help="peak-frames picks 512x512 onset/peak/decay+oblique frames; selected picks even frames; contact-sheet builds timeline sheets.",
    )
    parser.add_argument(
        "--contact-sheet-dir",
        default=os.path.join("benchmark_artifacts", "contact_sheets"),
        help="Output directory for generated contact sheets when --frame-input-mode contact-sheet is used.",
    )
    parser.add_argument("--contact-sheet-thumb-size", type=int, default=128, help="Tile size for contact sheets.")
    parser.add_argument("--contact-sheet-rows", type=int, default=8, help="Timeline rows per contact sheet.")
    parser.add_argument("--contact-sheet-view-count", type=int, default=8, help="Camera views per captured timestep.")
    parser.add_argument(
        "--contact-sheet-layout",
        choices=["view-timelines", "time-rows"],
        default="view-timelines",
        help="view-timelines keeps each camera view temporally coherent; time-rows packs all 8 views per row.",
    )
    parser.add_argument("--max-effects", type=int, default=0, help="Limit number of effects to convert (0 = all).")
    parser.add_argument(
        "--resume-existing",
        action="store_true",
        help="Reuse existing per-effect converted JSON files from --output-per-effect-dir and continue missing effects.",
    )
    parser.add_argument("--timeout-seconds", type=int, default=180, help="HTTP timeout in seconds.")
    parser.add_argument("--max-retries", type=int, default=2, help="Retries for model requests.")
    parser.add_argument(
        "--rate-limit-per-minute",
        type=float,
        default=0.0,
        help="Throttle semantic model requests. Use 15 for Google AI Studio free-tier style limits.",
    )
    parser.add_argument(
        "--ollama-num-ctx",
        type=int,
        default=8192,
        help="Ollama context window for local vision requests.",
    )
    return parser


if __name__ == "__main__":
    args = build_parser().parse_args()
    run_conversion(args)
