from __future__ import annotations

import colorsys
import json
from typing import Any, Dict, Iterable, List


TAG_CATEGORIES = ("type", "element", "motion", "shape", "color", "speed")


def default_menu() -> Dict[str, Any]:
    return {
        "tags": {category: [] for category in TAG_CATEGORIES},
        "shape": "",
        "role": "core",
        "duration": "",
        "speed": "",
        "motion": "",
        "color": "",
        "countCurve": "",
        "componentCount": "",
    }


def normalize_menu(menu: Dict[str, Any] | None) -> Dict[str, Any]:
    out = default_menu()
    if not isinstance(menu, dict):
        return out

    tags = menu.get("tags") if isinstance(menu.get("tags"), dict) else {}
    for category in TAG_CATEGORIES:
        values = tags.get(category, [])
        if not isinstance(values, list):
            values = [values]
        out["tags"][category] = dedupe(values)

    for key in ("shape", "role", "duration", "speed", "motion", "color", "countCurve", "componentCount"):
        value = str(menu.get(key, "") or "").strip().lower()
        out[key] = value

    for key in ("shape", "speed", "motion", "color"):
        if out[key] and out[key] not in out["tags"][key if key in out["tags"] else "motion"]:
            tag_key = key if key in out["tags"] else "motion"
            out["tags"][tag_key].append(out[key])

    return out


def menu_to_k(menu: Dict[str, Any] | None) -> Dict[str, Any]:
    m = normalize_menu(menu)
    duration = duration_from_bucket(m["duration"])
    shape = m["shape"] or first_tag(m, "shape", "sphere")
    role = m["role"] or role_from_tags(m["tags"])
    color_name = m["color"] or first_tag(m, "color", "")
    hue, saturation, value = color_to_hsv(color_name)
    speed = m["speed"] or first_tag(m, "speed", "medium")
    motion = m["motion"] or first_tag(m, "motion", "static")

    component = {
        "id": "Menu",
        "role": role,
        "shape": normalize_shape(shape),
        "trail": trail_from_menu(motion, speed),
        "meanSpeed": {"slow": 0.05, "medium": 0.12, "fast": 0.32}.get(speed, 0.12),
        "colorTrail": [{"h": hue, "s": saturation, "v": value, "a": 1.0} for _ in range(8)],
        "weight": weight_from_component_count(m["componentCount"]),
        "countCurve": count_curve_from_menu(m["countCurve"], motion),
    }
    return {
        "duration": duration,
        "components": [component],
        "origin": [0.0, 0.0, 0.0],
        "axis": [0.0, 1.0, 0.0],
        "tags": m["tags"],
        "menu": m,
    }


def effect_k_to_menu(k: Dict[str, Any]) -> Dict[str, Any]:
    menu = default_menu()
    tags = k.get("tags") if isinstance(k, dict) and isinstance(k.get("tags"), dict) else {}
    for category in TAG_CATEGORIES:
        menu["tags"][category] = dedupe(tags.get(category, []))

    components = k.get("components", []) if isinstance(k, dict) else []
    first = first_component(components)
    if first:
        menu["shape"] = normalize_shape(first.get("shape", "sphere"))
        menu["role"] = str(first.get("role", "core") or "core").strip().lower()
        menu["color"] = color_name_from_component(first)
        menu["motion"] = motion_from_component(first)
        menu["speed"] = speed_from_component(first)
        menu["countCurve"] = count_curve_bucket(first.get("countCurve", []))

    try:
        menu["duration"] = duration_bucket(float(k.get("duration", 3.0)))
    except (TypeError, ValueError, AttributeError):
        menu["duration"] = "medium"
    menu["componentCount"] = component_count_bucket(len(components) if isinstance(components, list) else 0)

    for key, category in (("shape", "shape"), ("color", "color"), ("motion", "motion"), ("speed", "speed")):
        if menu[key] and menu[key] not in menu["tags"][category]:
            menu["tags"][category].append(menu[key])

    return normalize_menu(menu)


def text_to_menu(text: str) -> Dict[str, Any]:
    from translator import LLMTranslator

    k = LLMTranslator(provider="heuristic")._heuristic_k_from_text(text)
    return effect_k_to_menu(k)


def menu_options_from_database(effects: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    options = {
        "tags": {category: set() for category in TAG_CATEGORIES},
        "shape": set(),
        "role": set(),
        "duration": {"short", "medium", "long"},
        "speed": {"slow", "medium", "fast"},
        "motion": set(),
        "color": set(),
        "countCurve": {"instant", "burst", "sustain", "fade", "pulse"},
        "componentCount": {"single", "few", "many"},
    }
    for effect in effects:
        k = effect.get("K", {}) if isinstance(effect, dict) else {}
        menu = effect_k_to_menu(k)
        for category in TAG_CATEGORIES:
            options["tags"][category].update(menu["tags"][category])
        for key in ("shape", "role", "duration", "speed", "motion", "color", "countCurve", "componentCount"):
            if menu.get(key):
                options[key].add(menu[key])

    return {
        key: {k: sorted(v) for k, v in value.items()} if isinstance(value, dict) else sorted(value)
        for key, value in options.items()
    }


def menu_to_query_label(menu: Dict[str, Any]) -> str:
    m = normalize_menu(menu)
    parts: List[str] = []
    for category in TAG_CATEGORIES:
        if m["tags"][category]:
            parts.append(f"{category}:{'/'.join(m['tags'][category])}")
    for key in ("shape", "role", "duration", "countCurve", "componentCount"):
        if m.get(key):
            parts.append(f"{key}:{m[key]}")
    return " ".join(parts) or "k-menu query"


def dedupe(values: Any) -> List[str]:
    if not isinstance(values, list):
        values = [values]
    out: List[str] = []
    for value in values:
        item = str(value).strip().lower()
        if item and item not in out:
            out.append(item)
    return out


def first_tag(menu: Dict[str, Any], category: str, fallback: str) -> str:
    values = menu.get("tags", {}).get(category, [])
    return values[0] if values else fallback


def normalize_shape(value: Any) -> str:
    text = str(value or "sphere").strip().lower()
    aliases = {
        "ring": "circle",
        "halo": "circle",
        "disc": "circle",
        "disk": "circle",
        "line": "cylinder",
        "beam": "cylinder",
        "pillar": "cylinder",
        "column": "cylinder",
        "orb": "sphere",
        "ball": "sphere",
    }
    text = aliases.get(text, text)
    return text if text in {"sphere", "circle", "cylinder"} else "sphere"


def duration_from_bucket(bucket: str) -> float:
    return {"short": 1.0, "medium": 3.0, "long": 5.0}.get(bucket, 3.0)


def duration_bucket(duration: float) -> str:
    if duration <= 1.8:
        return "short"
    if duration >= 4.5:
        return "long"
    return "medium"


def role_from_tags(tags: Dict[str, List[str]]) -> str:
    types = set(tags.get("type", []))
    motions = set(tags.get("motion", []))
    if "beam" in types:
        return "core"
    if "aura" in types or "shield" in types:
        return "aura"
    if "trail" in motions:
        return "trail"
    if "explosion" in types:
        return "flash"
    return "core"


def color_to_hsv(color: str) -> tuple[float, float, float]:
    hues = {
        "red": 0.0,
        "orange": 0.08,
        "yellow": 0.16,
        "green": 0.33,
        "cyan": 0.50,
        "blue": 0.60,
        "purple": 0.78,
        "pink": 0.90,
        "white": 0.0,
        "black": 0.0,
    }
    if color == "white":
        return 0.0, 0.0, 1.0
    if color == "black":
        return 0.0, 0.0, 0.1
    return hues.get(color, 0.0), 1.0 if color else 0.2, 1.0 if color else 0.65


def trail_from_menu(motion: str, speed: str) -> List[List[float]]:
    speed_scale = {"slow": 0.05, "medium": 0.12, "fast": 0.32}.get(speed, 0.12)
    if motion in {"burst", "expand"}:
        return [[speed_scale, 0.0, 0.0] for _ in range(8)]
    if motion == "contract":
        return [[-speed_scale, 0.0, 0.0] for _ in range(8)]
    if motion in {"swirl", "spiral", "orbit"}:
        return [[0.08, 0.0, speed_scale] for _ in range(8)]
    if motion == "fall":
        return [[0.0, -speed_scale, 0.0] for _ in range(8)]
    if motion in {"trail", "rise"}:
        return [[0.0, speed_scale, 0.0] for _ in range(8)]
    return [[0.0, 0.0, 0.0] for _ in range(8)]


def count_curve_from_menu(bucket: str, motion: str) -> List[float]:
    if bucket == "instant":
        return [1.0, 0.55, 0.2, 0.0, 0.0, 0.0, 0.0, 0.0]
    if bucket == "sustain":
        return [0.2, 0.5, 0.8, 1.0, 1.0, 0.9, 0.75, 0.55]
    if bucket == "fade":
        return [1.0, 0.85, 0.7, 0.5, 0.3, 0.15, 0.05, 0.0]
    if bucket == "pulse":
        return [0.1, 0.8, 0.2, 1.0, 0.2, 0.8, 0.1, 0.0]
    if motion in {"burst", "expand"}:
        return [0.0, 0.25, 0.65, 1.0, 0.85, 0.55, 0.25, 0.0]
    return [0.15, 0.45, 0.75, 1.0, 1.0, 0.9, 0.75, 0.55]


def weight_from_component_count(bucket: str) -> float:
    return {"single": 1.0, "few": 2.0, "many": 4.0}.get(bucket, 1.0)


def first_component(components: Any) -> Dict[str, Any]:
    if not isinstance(components, list) or not components:
        return {}
    weighted = [c for c in components if isinstance(c, dict)]
    if not weighted:
        return {}
    return max(weighted, key=lambda c: float(c.get("weight", 1.0) or 1.0))


def color_name_from_component(component: Dict[str, Any]) -> str:
    colors = component.get("colorTrail", [])
    hues: List[float] = []
    rgbs: List[tuple[float, float, float]] = []
    for color in colors if isinstance(colors, list) else []:
        if not isinstance(color, dict):
            continue
        if "h" in color:
            hues.append(float(color.get("h", 0.0) or 0.0))
        elif all(k in color for k in ("r", "g", "b")):
            rgbs.append((float(color.get("r", 0.0)), float(color.get("g", 0.0)), float(color.get("b", 0.0))))
    if rgbs:
        r = sum(c[0] for c in rgbs) / len(rgbs)
        g = sum(c[1] for c in rgbs) / len(rgbs)
        b = sum(c[2] for c in rgbs) / len(rgbs)
        h, _, _ = colorsys.rgb_to_hsv(max(0.0, min(1.0, r)), max(0.0, min(1.0, g)), max(0.0, min(1.0, b)))
    elif hues:
        h = sum(hues) / len(hues)
    else:
        return ""
    return hue_to_name(h)


def hue_to_name(hue: float) -> str:
    x = float(hue) % 1.0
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


def motion_from_component(component: Dict[str, Any]) -> str:
    trail = component.get("trail", [])
    if not isinstance(trail, list) or not trail:
        return "static"
    speeds = []
    radial = []
    angular = []
    for item in trail:
        if isinstance(item, list) and len(item) >= 3:
            x, y, z = float(item[0]), float(item[1]), float(item[2])
            speeds.append((x * x + y * y + z * z) ** 0.5)
            radial.append(x)
            angular.append(z)
    if not speeds or sum(speeds) / len(speeds) < 0.01:
        return "static"
    if angular and abs(sum(angular) / len(angular)) > 0.12:
        return "swirl"
    if radial and sum(radial) / len(radial) > 0.12:
        return "expand"
    if radial and sum(radial) / len(radial) < -0.12:
        return "contract"
    return "trail"


def speed_from_component(component: Dict[str, Any]) -> str:
    ms = component.get("meanSpeed")
    trail = component.get("trail", [])
    speeds = []
    for item in trail if isinstance(trail, list) else []:
        if isinstance(item, list) and len(item) >= 3:
            x, y, z = float(item[0]), float(item[1]), float(item[2])
            speeds.append((x * x + y * y + z * z) ** 0.5)
    avg = sum(speeds) / len(speeds) if speeds else 0.0
    if ms is not None:
        try:
            avg = max(avg, float(ms))
        except (TypeError, ValueError):
            pass
    if avg > 0.25:
        return "fast"
    if avg < 0.03:
        return "slow"
    return "medium"


def count_curve_bucket(curve: Any) -> str:
    values = [float(x) for x in curve] if isinstance(curve, list) and curve else []
    if not values:
        return ""
    if values[0] >= 0.8 and max(values[3:] or [0.0]) <= 0.2:
        return "instant"
    if min(values[3:6] or [0.0]) >= 0.75:
        return "sustain"
    if values[0] >= values[-1] and values[-1] <= 0.1:
        return "fade"
    peaks = sum(1 for i in range(1, len(values) - 1) if values[i] > values[i - 1] and values[i] > values[i + 1])
    if peaks >= 2:
        return "pulse"
    return "burst"


def component_count_bucket(count: int) -> str:
    if count <= 1:
        return "single"
    if count <= 4:
        return "few"
    return "many"


def menu_to_json(menu: Dict[str, Any]) -> str:
    return json.dumps(normalize_menu(menu), ensure_ascii=True, sort_keys=True)
