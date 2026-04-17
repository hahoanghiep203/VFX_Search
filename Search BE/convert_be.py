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
    k1 = stage1.get("K", {}) if isinstance(stage1.get("K"), dict) else {}
    shape = k1.get("shape", {}) if isinstance(k1.get("shape"), dict) else {}

    raw_text = f"{effect_name}. From prefab: {stage1.get('prefabPath', '')}".strip()
    description = semantic_description or s1.get("description", f"VFX {effect_name}")

    component = {
        "id": "Main",
        "shape": str(shape.get("type", "sphere")).lower(),
        "trail": _build_trail_from_center_trail(k1.get("centerTrail", []), target_steps=8),
        "colorTrail": _normalize_color_trail(k1.get("colorTrail", []), target_steps=8),
    }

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
            "duration": float(k1.get("duration", 1.0) or 1.0),
            "components": [component],
            "origin": _to_vec3(k1.get("origin", [0.0, 0.0, 0.0])),
            "axis": _to_vec3(k1.get("symmetryAxis", [0.0, 1.0, 0.0])),
        },
        "source": {
            "stage1Timestamp": stage1.get("timestamp", ""),
            "semanticFromFrames": True,
        },
    }


def run_conversion(args: argparse.Namespace) -> None:
    rep_root = Path(args.representations_dir).resolve()
    frames_root = Path(args.frames_dir).resolve()
    output_path = Path(args.output).resolve()

    if not rep_root.exists():
        raise FileNotFoundError(f"Representations folder not found: {rep_root}")
    if not frames_root.exists():
        raise FileNotFoundError(f"Frames folder not found: {frames_root}")

    model_name = args.model
    if not model_name:
        model_name = "gemma-4-31b-it" if args.provider == "google_ai_studio" else "gemma4:e4b"

    client = SemanticVisionClient(
        provider=args.provider,
        model_name=model_name,
        timeout_seconds=args.timeout_seconds,
        max_retries=args.max_retries,
        google_api_key=args.google_api_key or os.getenv("GOOGLE_API_KEY", ""),
    )

    stage1_files = sorted(rep_root.glob("*.json"))
    if args.max_effects > 0:
        stage1_files = stage1_files[: args.max_effects]

    converted_effects: List[Dict[str, Any]] = []

    output_per_effect_dir = Path(args.output_per_effect_dir).resolve() if args.output_per_effect_dir else None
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
        "--provider",
        choices=["google_ai_studio", "ollama"],
        default=os.getenv("LLM_PROVIDER", "google_ai_studio"),
        help="Semantic vision provider.",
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
