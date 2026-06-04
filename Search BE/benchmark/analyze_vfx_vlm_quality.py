from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

SEARCH_BE_DIR = Path(__file__).resolve().parents[1]
if str(SEARCH_BE_DIR) not in sys.path:
    sys.path.insert(0, str(SEARCH_BE_DIR))

try:
    from .benchmark_common import load_google_api_key, load_search_be_env
except ImportError:
    from benchmark_common import load_google_api_key, load_search_be_env

from convert_be import _build_contact_sheets, _clean_llm_output, _image_to_base64, _mime_from_path  # noqa: E402


PROMPT = """You are reviewing a Unity VFX prefab dataset before benchmark/database generation.

Use BOTH the visual contact-sheet images and the MultiK runtime metadata summary.
The images show captured frames over time. In all-views mode, each image is one fixed camera view timeline.

Judge whether this is a useful, visible, working VFX prefab for a search benchmark.
Do not reward helper objects, cameras, demo scenes, UI canvases, static props, mostly blank renders, broken captures, or effects whose metadata conflicts with the images.

Return ONLY valid JSON with this schema:
{
  "qualityScore": 1-5,
  "status": "keep" | "review_candidate" | "remove_candidate",
  "reasons": ["short_machine_reason"],
  "visualSummary": "one sentence about visible appearance and animation",
  "metadataSummary": "one sentence about what MultiK indicates",
  "issues": ["specific issue if any"],
  "confidence": 0.0-1.0
}

Scoring:
5 = clear, visible, complete, animated VFX with useful search value.
4 = good VFX with minor limitations.
3 = usable but weak, tiny, static, ambiguous, or needs review.
2 = likely bad benchmark item; broken/unclear/helper-like/poorly visible.
1 = remove; blank, missing, invalid, helper/camera/demo scene, or not a VFX.

Effect metadata:
<<<METADATA>>>
"""


REMOVE_REASONS = {
    "vlm_blank_or_invisible",
    "vlm_not_vfx",
    "vlm_helper_or_scene",
    "vlm_broken_capture",
    "vlm_missing_images",
    "vlm_metadata_visual_mismatch",
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Use Gemma VLM to review VFX image/MultiK quality.")
    parser.add_argument("--multik", default="Unity CLI/VFXData/MultiK")
    parser.add_argument("--frames-dir", default="Unity CLI/VFXData/Frames")
    parser.add_argument("--output", default="Unity CLI/VFXData/CleanupAudit/gemma4_31b_vlm_run1")
    parser.add_argument("--provider", choices=["ollama", "google_ai_studio", "openai_compatible"], default="ollama")
    parser.add_argument("--model", default="gemma4:31b-it-q4_K_M")
    parser.add_argument("--google-api-key", default=os.getenv("GOOGLE_API_KEY", ""))
    parser.add_argument("--ollama-url", default="http://localhost:11434/api/generate")
    parser.add_argument("--openai-base-url", default="http://localhost:1234/v1")
    parser.add_argument("--openai-api-key", default=os.getenv("OPENAI_API_KEY", "lm-studio"))
    parser.add_argument("--openai-response-format", choices=["none", "json_object"], default="none")
    parser.add_argument("--timeout-seconds", type=int, default=1800)
    parser.add_argument("--max-retries", type=int, default=2)
    parser.add_argument("--retry-backoff-seconds", type=float, default=15.0)
    parser.add_argument("--fail-fast", action="store_true", help="Stop the audit if a model/API review fails after retries.")
    parser.add_argument("--rate-limit-per-minute", type=float, default=0.0)
    parser.add_argument("--ollama-num-ctx", type=int, default=16384)
    parser.add_argument("--max-effects", type=int, default=0)
    parser.add_argument("--resume", action="store_true", help="Reuse existing rows in vfx_vlm_quality_audit_report.json.")
    parser.add_argument("--force", action="store_true", help="Ignore previous VLM rows and review everything again.")
    parser.add_argument("--contact-sheet-dir", default="", help="Defaults to <output>/vlm_contact_sheets.")
    parser.add_argument("--contact-sheet-layout", choices=["view-timelines", "time-rows"], default="view-timelines")
    parser.add_argument("--contact-sheet-view-count", type=int, default=8)
    parser.add_argument("--contact-sheet-rows", type=int, default=8)
    parser.add_argument("--contact-sheet-thumb-size", type=int, default=128)
    parser.add_argument("--image-mode", choices=["all-views", "view-only"], default="all-views")
    parser.add_argument("--view", type=int, default=2, help="Used only when --image-mode view-only.")
    parser.add_argument("--progress-every", type=int, default=10)
    return parser


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def redact_api_keys(value: Any) -> str:
    return re.sub(r"key=[^&\s)]+", "key=<redacted>", str(value))


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def normalize_frame_dir(value: str | None, fallback_name: str) -> Path:
    if value:
        text = value.replace("\\", "/")
        if text.startswith("Frames/"):
            return Path(text[len("Frames/") :])
        return Path(text)
    return Path(fallback_name)


def frame_sort_key(path: Path) -> tuple[int, int, str]:
    match = re.search(r"_(\d+)_(\d+)$", path.stem)
    if match:
        return int(match.group(1)), int(match.group(2)), path.name
    return 10**9, 10**9, path.name


def effect_frame_paths(multik: dict[str, Any], json_path: Path, frames_dir: Path, image_mode: str, view: int) -> list[str]:
    prefab_name = str(multik.get("prefabName") or json_path.stem)
    folder = frames_dir / normalize_frame_dir(multik.get("renderedFrameDir"), prefab_name)
    if not folder.exists() or not folder.is_dir():
        stripped = frames_dir / Path(*[part.strip() for part in normalize_frame_dir(multik.get("renderedFrameDir"), prefab_name).parts])
        folder = stripped if stripped.exists() else folder
    paths = sorted(folder.glob("*.png"), key=frame_sort_key) if folder.exists() else []
    if image_mode == "view-only":
        paths = [path for path in paths if frame_sort_key(path)[1] == view]
    return [str(path) for path in paths]


def component_summary(components: list[Any], max_components: int = 8) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for comp in components[:max_components]:
        if not isinstance(comp, dict):
            continue
        frames = comp.get("frames") if isinstance(comp.get("frames"), list) else []
        counts = [float(frame.get("count", 0) or 0) for frame in frames if isinstance(frame, dict)]
        alphas = [float(frame.get("alpha", 0) or 0) for frame in frames if isinstance(frame, dict)]
        rows.append(
            {
                "id": comp.get("id", ""),
                "type": comp.get("type", ""),
                "role": comp.get("role", ""),
                "frameCount": len(frames),
                "maxCount": max(counts) if counts else 0.0,
                "maxAlpha": max(alphas) if alphas else 0.0,
                "hasAabb": any(isinstance(frame, dict) and frame.get("aabb") is not None for frame in frames),
            }
        )
    return rows


def metadata_for_prompt(multik: dict[str, Any], json_path: Path, image_count: int) -> str:
    components = multik.get("components") if isinstance(multik.get("components"), list) else []
    payload = {
        "jsonName": json_path.stem,
        "prefabName": multik.get("prefabName", json_path.stem),
        "prefabPath": multik.get("prefabPath", ""),
        "simulationDuration": multik.get("simulationDuration", 0),
        "captureFrameCount": multik.get("captureFrameCount", 0),
        "renderedFrameDir": multik.get("renderedFrameDir", ""),
        "imageCountSent": image_count,
        "componentCount": len(components),
        "componentSummary": component_summary(components),
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def extract_json(raw: str) -> dict[str, Any]:
    cleaned = _clean_llm_output(raw)
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start >= 0 and end > start:
        cleaned = cleaned[start : end + 1]
    return json.loads(cleaned)


def normalize_row(effect_name: str, json_path: Path, raw: str, parsed: dict[str, Any], image_paths: list[str]) -> dict[str, Any]:
    quality = parsed.get("qualityScore", 3)
    try:
        quality_score = max(1, min(5, int(round(float(quality)))))
    except (TypeError, ValueError):
        quality_score = 3
    status = str(parsed.get("status") or "").strip()
    reasons = [str(reason).strip() for reason in parsed.get("reasons", []) if str(reason).strip()]
    if status not in {"keep", "review_candidate", "remove_candidate"}:
        if quality_score <= 2 or set(reasons) & REMOVE_REASONS:
            status = "remove_candidate"
        elif quality_score <= 3 or reasons:
            status = "review_candidate"
        else:
            status = "keep"
    if quality_score <= 2 and status == "keep":
        status = "review_candidate"
    if quality_score <= 1:
        status = "remove_candidate"

    return {
        "name": effect_name,
        "prefabName": effect_name,
        "jsonPath": str(json_path),
        "status": status,
        "qualityScore": quality_score,
        "reasons": reasons,
        "visualSummary": str(parsed.get("visualSummary") or "").strip(),
        "metadataSummary": str(parsed.get("metadataSummary") or "").strip(),
        "issues": [str(issue).strip() for issue in parsed.get("issues", []) if str(issue).strip()],
        "confidence": float(parsed.get("confidence", 0.0) or 0.0),
        "imageCount": len(image_paths),
        "contactSheets": image_paths,
        "rawModelOutput": raw,
    }


def fallback_row(effect_name: str, json_path: Path, error: str, image_paths: list[str]) -> dict[str, Any]:
    return {
        "name": effect_name,
        "prefabName": effect_name,
        "jsonPath": str(json_path),
        "status": "review_candidate",
        "qualityScore": 3,
        "reasons": ["vlm_review_failed"],
        "visualSummary": "",
        "metadataSummary": "",
        "issues": [error],
        "confidence": 0.0,
        "imageCount": len(image_paths),
        "contactSheets": image_paths,
        "rawModelOutput": "",
    }


class VlmReviewer:
    def __init__(self, args: argparse.Namespace) -> None:
        self.provider = args.provider
        self.model = args.model
        self.ollama_url = args.ollama_url
        self.openai_base_url = args.openai_base_url.rstrip("/")
        self.openai_api_key = args.openai_api_key
        self.openai_response_format = args.openai_response_format
        self.google_base_url = "https://generativelanguage.googleapis.com/v1beta/models"
        self.google_api_key = (
            args.google_api_key.strip()
            or os.getenv("BACKUP_GOOGLE_API_KEY", "").strip()
            or load_google_api_key()
        )
        self.timeout_seconds = args.timeout_seconds
        self.max_retries = args.max_retries
        self.retry_backoff_seconds = max(0.0, float(args.retry_backoff_seconds))
        self.num_ctx = int(args.ollama_num_ctx)
        self.min_interval_seconds = 60.0 / args.rate_limit_per_minute if args.rate_limit_per_minute > 0 else 0.0
        self.last_request_at = 0.0

    def _throttle(self) -> None:
        elapsed = time.time() - self.last_request_at
        if self.min_interval_seconds > 0 and self.last_request_at > 0 and elapsed < self.min_interval_seconds:
            time.sleep(self.min_interval_seconds - elapsed)

    def _review_ollama(self, prompt: str, image_paths: list[str]) -> str:
        images = [_image_to_base64(path) for path in image_paths]
        payload = {
            "model": self.model,
            "prompt": prompt,
            "images": images,
            "stream": False,
            "format": "json",
            "options": {"num_ctx": self.num_ctx} if self.num_ctx > 0 else {},
        }
        self._throttle()
        response = requests.post(self.ollama_url, json=payload, timeout=self.timeout_seconds)
        self.last_request_at = time.time()
        response.raise_for_status()
        return str(response.json().get("response", "")).strip()

    def _review_google(self, prompt: str, image_paths: list[str]) -> str:
        if not self.google_api_key:
            raise ValueError("GOOGLE_API_KEY is missing. Set Search BE/.env or pass --google-api-key.")
        parts: list[dict[str, Any]] = [{"text": prompt}]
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
            "generationConfig": {
                "temperature": 0.1,
                "response_mime_type": "application/json",
            },
        }
        url = f"{self.google_base_url}/{self.model}:generateContent?key={self.google_api_key}"
        self._throttle()
        response = requests.post(url, json=payload, timeout=self.timeout_seconds)
        self.last_request_at = time.time()
        response.raise_for_status()
        data = response.json()
        candidates = data.get("candidates", [])
        if not candidates:
            raise ValueError(f"Google API returned no candidates: {data}")
        response_parts = candidates[0].get("content", {}).get("parts", [])
        text = "\n".join(part.get("text", "") for part in response_parts if isinstance(part, dict)).strip()
        if not text:
            raise ValueError(f"Google API returned empty text: {data}")
        return text

    def _review_openai_compatible(self, prompt: str, image_paths: list[str]) -> str:
        content: list[dict[str, Any]] = [{"type": "text", "text": prompt}]
        for image_path in image_paths:
            mime = _mime_from_path(image_path)
            content.append(
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:{mime};base64,{_image_to_base64(image_path)}"
                    },
                }
            )
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": content}],
            "temperature": 0.1,
        }
        if self.openai_response_format == "json_object":
            payload["response_format"] = {"type": "json_object"}
        headers = {"Content-Type": "application/json"}
        if self.openai_api_key:
            headers["Authorization"] = f"Bearer {self.openai_api_key}"
        self._throttle()
        response = requests.post(
            f"{self.openai_base_url}/chat/completions",
            json=payload,
            headers=headers,
            timeout=self.timeout_seconds,
        )
        self.last_request_at = time.time()
        try:
            response.raise_for_status()
        except requests.exceptions.HTTPError as exc:
            detail = response.text[:1000] if response.text else str(exc)
            raise requests.exceptions.HTTPError(f"{exc}; response={detail}") from exc
        data = response.json()
        choices = data.get("choices", [])
        if not choices:
            raise ValueError(f"OpenAI-compatible API returned no choices: {data}")
        message = choices[0].get("message", {})
        content_value = message.get("content", "")
        if isinstance(content_value, list):
            text = "\n".join(part.get("text", "") for part in content_value if isinstance(part, dict)).strip()
        else:
            text = str(content_value).strip()
        if not text:
            raise ValueError(f"OpenAI-compatible API returned empty text: {data}")
        return text

    def review(self, prompt: str, image_paths: list[str]) -> str:
        last_error = ""
        for attempt in range(1, self.max_retries + 1):
            try:
                if self.provider == "google_ai_studio":
                    return self._review_google(prompt, image_paths)
                if self.provider == "openai_compatible":
                    return self._review_openai_compatible(prompt, image_paths)
                return self._review_ollama(prompt, image_paths)
            except Exception as exc:  # noqa: BLE001 - preserve exact model/server error in audit row.
                last_error = f"{type(exc).__name__}: {exc}"
                print(f"[vlm] attempt {attempt}/{self.max_retries} failed: {redact_api_keys(last_error)}")
                if attempt < self.max_retries and self.retry_backoff_seconds > 0:
                    time.sleep(self.retry_backoff_seconds * attempt)
        raise RuntimeError(last_error or "VLM review failed")


def load_resume_rows(report_path: Path) -> dict[str, dict[str, Any]]:
    if not report_path.exists():
        return {}
    try:
        report = load_json(report_path)
    except (OSError, json.JSONDecodeError):
        return {}
    rows = report.get("results") if isinstance(report, dict) else None
    if not isinstance(rows, list):
        return {}
    return {str(row.get("name") or row.get("prefabName") or Path(str(row.get("jsonPath", ""))).stem): row for row in rows if isinstance(row, dict)}


def write_csv_report(path: Path, rows: list[dict[str, Any]]) -> None:
    fields = ["status", "qualityScore", "reasons", "name", "confidence", "imageCount", "visualSummary", "metadataSummary", "issues", "jsonPath"]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "status": row.get("status", ""),
                    "qualityScore": row.get("qualityScore", ""),
                    "reasons": json.dumps(row.get("reasons", []), ensure_ascii=False),
                    "name": row.get("name", ""),
                    "confidence": row.get("confidence", ""),
                    "imageCount": row.get("imageCount", ""),
                    "visualSummary": row.get("visualSummary", ""),
                    "metadataSummary": row.get("metadataSummary", ""),
                    "issues": json.dumps(row.get("issues", []), ensure_ascii=False),
                    "jsonPath": row.get("jsonPath", ""),
                }
            )


def write_markdown(path: Path, summary: dict[str, Any], rows: list[dict[str, Any]]) -> None:
    reason_counts = Counter(reason for row in rows for reason in row.get("reasons", []))
    low_rows = [row for row in rows if row.get("status") != "keep"]
    lines = [
        "# VFX VLM Quality Audit",
        "",
        f"- Generated UTC: `{summary['generatedAt']}`",
        f"- Model: `{summary['model']}`",
        f"- MultiK files reviewed: `{summary['reviewedCount']}`",
        f"- Contact sheet mode: `{summary['imageMode']}`",
        "",
        "## Status Counts",
        "",
    ]
    for status, count in summary["statusCounts"].items():
        lines.append(f"- `{status}`: {count}")
    lines.extend(["", "## Reason Counts", ""])
    for reason, count in sorted(reason_counts.items(), key=lambda item: (-item[1], item[0])):
        lines.append(f"- `{reason}`: {count}")
    lines.extend(["", "## Review / Remove Candidates", ""])
    lines.append("| Status | Score | Reasons | Name | Visual summary | Issues |")
    lines.append("| --- | ---: | --- | --- | --- | --- |")
    for row in sorted(low_rows, key=lambda item: (int(item.get("qualityScore", 3)), str(item.get("name", ""))))[:200]:
        lines.append(
            "| {status} | {score} | `{reasons}` | `{name}` | {summary} | `{issues}` |".format(
                status=row.get("status", ""),
                score=row.get("qualityScore", ""),
                reasons=", ".join(row.get("reasons", [])),
                name=row.get("name", ""),
                summary=str(row.get("visualSummary", "")).replace("|", "\\|"),
                issues=", ".join(row.get("issues", [])),
            )
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_outputs(output: Path, args: argparse.Namespace, rows: list[dict[str, Any]], started_at: float) -> None:
    status_counts = Counter(row["status"] for row in rows)
    score_counts = Counter(str(row.get("qualityScore", "")) for row in rows)
    summary = {
        "schemaVersion": "1.0-vfx-vlm-quality-audit",
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "provider": args.provider,
        "model": args.model,
        "multiKRoot": str(Path(args.multik)),
        "framesRoot": str(Path(args.frames_dir)),
        "reviewedCount": len(rows),
        "imageMode": args.image_mode,
        "statusCounts": dict(status_counts),
        "qualityScoreCounts": dict(score_counts),
        "elapsedSeconds": time.time() - started_at,
    }
    report = {**summary, "results": rows}
    write_json(output / "vfx_vlm_quality_audit_report.json", report)
    write_csv_report(output / "vfx_vlm_quality_audit_candidates.csv", rows)
    write_markdown(output / "vfx_vlm_quality_audit_report.md", summary, rows)


def main() -> None:
    args = build_parser().parse_args()
    for key, value in load_search_be_env().items():
        if key and key not in os.environ:
            os.environ[key] = value
    if args.provider == "google_ai_studio" and args.model == "gemma4:31b-it-q4_K_M":
        args.model = "gemma-4-31b-it"
    if args.provider == "google_ai_studio" and args.rate_limit_per_minute <= 0:
        args.rate_limit_per_minute = 15.0
    started_at = time.time()
    multik = Path(args.multik)
    frames_dir = Path(args.frames_dir)
    output = Path(args.output)
    contact_sheet_dir = Path(args.contact_sheet_dir) if args.contact_sheet_dir.strip() else output / "vlm_contact_sheets"
    report_path = output / "vfx_vlm_quality_audit_report.json"
    output.mkdir(parents=True, exist_ok=True)

    existing = {} if args.force else load_resume_rows(report_path)
    reviewer = VlmReviewer(args)
    json_paths = sorted(multik.glob("*.json"))
    if args.max_effects > 0:
        json_paths = json_paths[: args.max_effects]

    rows: list[dict[str, Any]] = []
    for index, json_path in enumerate(json_paths, start=1):
        effect_name = json_path.stem
        if args.resume and effect_name in existing:
            rows.append(existing[effect_name])
            continue

        try:
            multik_payload = load_json(json_path)
            frame_paths = effect_frame_paths(multik_payload, json_path, frames_dir, args.image_mode, args.view)
            sheet_paths = _build_contact_sheets(
                frame_paths,
                contact_sheet_dir,
                effect_name,
                thumb_size=args.contact_sheet_thumb_size,
                rows_per_sheet=args.contact_sheet_rows,
                view_count=(args.contact_sheet_view_count if args.image_mode == "all-views" else 1),
                layout=args.contact_sheet_layout,
            )
            metadata = metadata_for_prompt(multik_payload, json_path, len(sheet_paths))
            raw = reviewer.review(PROMPT.replace("<<<METADATA>>>", metadata), sheet_paths)
            parsed = extract_json(raw)
            row = normalize_row(effect_name, json_path, raw, parsed, sheet_paths)
        except Exception as exc:  # noqa: BLE001 - audit should continue unless fail-fast is requested.
            error = redact_api_keys(f"{type(exc).__name__}: {exc}")
            if args.fail_fast:
                write_outputs(output, args, rows, started_at)
                raise RuntimeError(f"VLM review failed for {effect_name}: {error}") from exc
            row = fallback_row(effect_name, json_path, error, [])
        rows.append(row)

        if index % max(1, args.progress_every) == 0:
            write_outputs(output, args, rows, started_at)
            print(f"[vlm] reviewed {index}/{len(json_paths)} -> {output / 'vfx_vlm_quality_audit_report.json'}")

    write_outputs(output, args, rows, started_at)
    print(json.dumps({"output": str(output), "reviewed": len(rows), "report": str(report_path)}, indent=2))


if __name__ == "__main__":
    main()
