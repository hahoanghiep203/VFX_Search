from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List


SEARCH_BE_DIR = Path(__file__).resolve().parents[1]
if str(SEARCH_BE_DIR) not in sys.path:
    sys.path.insert(0, str(SEARCH_BE_DIR))

try:
    from .benchmark_common import ensure_parent, resolve_repo_path
except ImportError:
    from benchmark_common import ensure_parent, resolve_repo_path

from k_menu import TAG_CATEGORIES, effect_k_to_menu, normalize_menu


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build explicit S prompt + K-menu benchmark cases from a Stage2 VFX database."
    )
    parser.add_argument("--database-path", default="Search BE/benchmark_artifacts/database.local_gemma_qwen3_embedding_4b.generated.json")
    parser.add_argument("--output", default="Search BE/benchmark_artifacts/prompt_k_cases_full44.json")
    parser.add_argument("--max-effects", type=int, default=0, help="0 = all effects")
    parser.add_argument(
        "--prompt-levels",
        default="simple,medium,complex",
        help="Comma list from: simple, medium, complex",
    )
    parser.add_argument(
        "--k-levels",
        default="tags,core,full",
        help="Comma list from: tags, core, full",
    )
    return parser


def load_effects(path: Path) -> List[Dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict) and isinstance(payload.get("effects"), list):
        return [x for x in payload["effects"] if isinstance(x, dict)]
    if isinstance(payload, list):
        return [x for x in payload if isinstance(x, dict)]
    raise ValueError(f"Unsupported database format: {path}")


def words(values: Iterable[Any]) -> List[str]:
    out: List[str] = []
    for value in values:
        text = str(value or "").strip().lower()
        if text and text not in out:
            out.append(text)
    return out


def effect_description(effect: Dict[str, Any]) -> str:
    s = effect.get("S", {}) if isinstance(effect.get("S"), dict) else {}
    desc = re.sub(r"\s+", " ", str(s.get("description", "") or "").strip())
    return desc or effect_id_words(str(effect.get("id", "") or "vfx effect"))


def effect_id_words(effect_id: str) -> str:
    text = str(effect_id or "").replace("_", " ")
    text = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", text)
    return re.sub(r"\s+", " ", text).strip().lower() or "vfx effect"


def first_sentence(text: str, max_chars: int = 220) -> str:
    clean = re.sub(r"\s+", " ", text).strip()
    match = re.search(r"(?<=[.!?])\s+", clean)
    if match:
        clean = clean[: match.start()].strip()
    if len(clean) > max_chars:
        clean = clean[:max_chars].rsplit(" ", 1)[0].strip() + "."
    return clean


def simple_prompt(effect: Dict[str, Any], menu: Dict[str, Any]) -> str:
    tags = menu.get("tags", {}) if isinstance(menu.get("tags"), dict) else {}
    candidates: List[str] = []
    for category in ("color", "element", "type", "motion", "shape"):
        candidates.extend(words(tags.get(category, []))[:1])
    if not candidates:
        candidates = effect_id_words(str(effect.get("id", ""))).split()[:4]
    return " ".join(candidates[:5]) or "vfx effect"


def prompt_for_level(effect: Dict[str, Any], menu: Dict[str, Any], level: str) -> str:
    description = effect_description(effect)
    if level == "simple":
        return simple_prompt(effect, menu)
    if level == "medium":
        return first_sentence(description)
    if level == "complex":
        return description
    raise ValueError(f"Unsupported prompt level: {level}")


def menu_for_level(menu: Dict[str, Any], level: str) -> Dict[str, Any]:
    full = normalize_menu(menu)
    if level == "full":
        return full

    out = {
        "tags": {category: list(full["tags"].get(category, [])) for category in TAG_CATEGORIES},
        "shape": "",
        "role": "",
        "duration": "",
        "speed": "",
        "motion": "",
        "color": "",
        "countCurve": "",
        "componentCount": "",
    }
    if level == "tags":
        return normalize_menu(out)
    if level == "core":
        for key in ("shape", "role", "duration", "speed", "motion", "color"):
            out[key] = full.get(key, "")
        return normalize_menu(out)
    raise ValueError(f"Unsupported K-menu level: {level}")


def split_list(value: str) -> List[str]:
    return [item.strip().lower() for item in value.split(",") if item.strip()]


def build_cases(effects: List[Dict[str, Any]], prompt_levels: List[str], k_levels: List[str]) -> List[Dict[str, Any]]:
    cases: List[Dict[str, Any]] = []
    for effect in effects:
        effect_id = str(effect.get("id", "")).strip()
        if not effect_id:
            continue
        base_menu = effect_k_to_menu(effect.get("K", {}))
        for prompt_level in prompt_levels:
            query_text = prompt_for_level(effect, base_menu, prompt_level)
            for k_level in k_levels:
                cases.append(
                    {
                        "id": effect_id,
                        "query_type": f"s-{prompt_level}__k-{k_level}",
                        "query_text": query_text,
                        "strict_targets": [effect_id],
                        "relaxed_targets": [effect_id],
                        "k_menu": menu_for_level(base_menu, k_level),
                    }
                )
    return cases


def run_from_namespace(args: argparse.Namespace) -> Path:
    database_path = resolve_repo_path(args.database_path)
    effects = load_effects(database_path)
    if args.max_effects > 0:
        effects = effects[: args.max_effects]
    prompt_levels = split_list(args.prompt_levels)
    k_levels = split_list(args.k_levels)
    cases = build_cases(effects, prompt_levels, k_levels)
    output = resolve_repo_path(args.output)
    ensure_parent(output)
    output.write_text(json.dumps(cases, ensure_ascii=True, indent=2), encoding="utf-8")
    print(f"[cases] Database: {database_path}")
    print(f"[cases] Effects: {len(effects)}")
    print(f"[cases] Prompt levels: {', '.join(prompt_levels)}")
    print(f"[cases] K levels: {', '.join(k_levels)}")
    print(f"[cases] Cases: {len(cases)}")
    print(f"[cases] Output: {output}")
    return output


def main() -> None:
    run_from_namespace(build_parser().parse_args())


if __name__ == "__main__":
    main()
