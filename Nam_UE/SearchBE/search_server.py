from __future__ import annotations

import argparse
import json
import mimetypes
import os
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import unquote, urlparse

from engine import VFXSearchEngine
from k_menu import effect_k_to_menu, menu_options_from_database, menu_to_k, text_to_menu
from translator import LLMTranslator


SEARCH_BE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SEARCH_BE_DIR.parent


def _load_local_env() -> None:
    env_path = SEARCH_BE_DIR / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def resolve_vfx_data_root() -> Path:
    env_dir = os.getenv("VFX_DATA_DIR", "").strip()
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    return (REPO_ROOT / "VFXData").resolve()


def resolve_default_database_path() -> str:
    data_root = resolve_vfx_data_root()
    stage2_db = data_root / "Database" / "database.niagara.json"
    if stage2_db.exists():
        return str(stage2_db)
    niagarak_dir = data_root / "NiagaraK"
    return str(niagarak_dir)


def _extract_pack_name(asset_path: str) -> str:
    raw = str(asset_path or "").strip()
    if not raw:
        return "Other"
    parts = [p for p in raw.split("/") if p]
    if len(parts) >= 2 and parts[0].lower() == "game":
        return parts[1]
    return parts[0] if parts else "Other"


class SearchServerState:
    def __init__(
        self,
        database_path: str,
        default_w_s: float,
        default_w_k: float,
        default_top_k: int,
        llm_provider: str,
        llm_model: str,
        llm_timeout_seconds: int,
        llm_max_retries: int,
        google_api_key: str,
    ) -> None:
        self._lock = threading.RLock()
        self.database_path = database_path
        self.engine = VFXSearchEngine(database_path)
        self.default_w_s = float(default_w_s)
        self.default_w_k = float(default_w_k)
        self.default_top_k = int(default_top_k)
        self.llm_provider = llm_provider
        self.llm_model = llm_model
        self.llm_timeout_seconds = int(llm_timeout_seconds)
        self.llm_max_retries = int(llm_max_retries)
        self.google_api_key = google_api_key

    def record_count(self) -> int:
        with self._lock:
            database = getattr(self.engine, "database", None)
            return len(database) if isinstance(database, list) else 0

    @staticmethod
    def _as_float(payload: Dict[str, Any], key: str, fallback: float) -> float:
        value = payload.get(key, fallback)
        try:
            return float(value)
        except (TypeError, ValueError):
            return float(fallback)

    @staticmethod
    def _as_int(payload: Dict[str, Any], key: str, fallback: int) -> int:
        value = payload.get(key, fallback)
        try:
            return int(value)
        except (TypeError, ValueError):
            return int(fallback)

    def reload_database(self, payload: Dict[str, Any] | None = None) -> Dict[str, Any]:
        req_path = ""
        if isinstance(payload, dict):
            req_path = str(payload.get("database_path", "") or "").strip()

        target_path = req_path or resolve_default_database_path()
        with self._lock:
            self.database_path = target_path
            count = self.engine.reload_database(target_path)
            return {
                "status": "reloaded",
                "records": count,
                "database_path": self.database_path,
            }

    def infer_k(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        query_text = str(payload.get("query", "") or "").strip()
        mode = str(payload.get("mode", "heuristic") or "heuristic").strip().lower()
        if not query_text:
            return {"k_menu": text_to_menu("")}

        if mode == "llm":
            translator = LLMTranslator(
                model_name=self.llm_model,
                provider=self.llm_provider,
                timeout_seconds=self.llm_timeout_seconds,
                max_retries=self.llm_max_retries,
                google_api_key=self.google_api_key,
            )
            k_obj = translator.translate_text_to_k(query_text)
            return {"k_menu": effect_k_to_menu(k_obj or {})}

        return {"k_menu": text_to_menu(query_text)}

    def run_search(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        query_text = str(payload.get("query", "") or "")
        query_k = payload.get("query_k")
        if query_k is not None and not isinstance(query_k, dict):
            query_k = None
        query_k_menu = payload.get("query_k_menu")
        if query_k is None and isinstance(query_k_menu, dict):
            # Only convert K-menu if at least one constraint was selected
            has_menu_selection = any(
                bool(v)
                for k, v in query_k_menu.items()
                if k != "tags" and k != "role"
            ) or any(
                bool(vals)
                for vals in (query_k_menu.get("tags") or {}).values()
                if isinstance(query_k_menu.get("tags"), dict)
            )
            if has_menu_selection:
                query_k = menu_to_k(query_k_menu)

        w_s = self._as_float(payload, "w_s", self.default_w_s)
        w_k = self._as_float(payload, "w_k", self.default_w_k)
        top_k = self._as_int(payload, "top_k", self.default_top_k)
        top_k = max(1, min(top_k, 1000))
        pack_filter = str(payload.get("pack", "") or "").strip()
        use_pack_filter = bool(pack_filter) and pack_filter.lower() != "all"
        search_mode = str(payload.get("search_mode", "description") or "description").strip().lower()

        llm_provider = str(payload.get("llm_provider", self.llm_provider) or self.llm_provider)
        llm_model = str(payload.get("llm_model", self.llm_model) or self.llm_model)
        llm_timeout_seconds = self._as_int(payload, "llm_timeout_seconds", self.llm_timeout_seconds)
        llm_max_retries = self._as_int(payload, "llm_max_retries", self.llm_max_retries)
        google_api_key = str(payload.get("google_api_key", self.google_api_key) or self.google_api_key)

        # Fallback to fast heuristic translation if google_ai_studio is selected without an API key
        if llm_provider == "google_ai_studio" and not google_api_key:
            llm_provider = "heuristic"

        with self._lock:
            search_top_k = max(top_k, self.record_count() or 1000) if use_pack_filter else top_k
            results = self.engine.search(
                query_text=query_text,
                query_s=None,
                query_k=query_k,
                w_s=w_s,
                w_k=w_k,
                top_k=search_top_k,
                llm_provider=llm_provider,
                llm_model=llm_model,
                llm_timeout_seconds=llm_timeout_seconds,
                llm_max_retries=llm_max_retries,
                google_api_key=google_api_key,
                search_mode=search_mode,
            )

        if use_pack_filter:
            pack_norm = pack_filter.lower()
            results = [
                item
                for item in results
                if _extract_pack_name(str(item.get("assetPath") or item.get("prefabPath") or "")).lower() == pack_norm
            ][:top_k]

        vfx_data_root = resolve_vfx_data_root()
        slim_results = []
        for item in results:
            eid = str(item.get("id", ""))
            s_block = item.get("S") or {}
            summary = str(s_block.get("summary") or s_block.get("description") or "")
            rel_strip = str(item.get("previewStripPath") or "").replace("\\", "/").lstrip("/")
            abs_strip = ""
            if rel_strip:
                cand = (vfx_data_root / rel_strip).resolve() if not Path(rel_strip).is_absolute() else Path(rel_strip)
                abs_strip = str(cand)

            sim3d_rel = f"SimCache3D/{eid}.sim3d.json"
            sim3d_file = vfx_data_root / sim3d_rel
            has_sim3d = bool(eid and sim3d_file.is_file())
            k_comps = (item.get("K") or {}).get("components") or []
            has_particles = has_sim3d and any(
                max((float(x or 0.0) for x in (c.get("countCurve") or [0])), default=0.0) > 0.0
                for c in k_comps
                if isinstance(c, dict)
            )

            asset_path_str = str(item.get("assetPath") or item.get("prefabPath") or "")
            slim_results.append(
                {
                    "id": eid,
                    "pack": _extract_pack_name(asset_path_str),
                    "asset_path": asset_path_str,
                    "preview_strip_path": abs_strip or rel_strip,
                    "preview_strip_url": f"/vfxdata/{rel_strip}" if rel_strip else "",
                    "has_sim3d": has_sim3d,
                    "has_particles": has_particles,
                    "sim3d_url": f"/vfxdata/{sim3d_rel}" if has_sim3d else "",
                    "distance": float(item.get("distance", 0.0)),
                    "d_sem": float(item.get("d_sem", 0.0)),
                    "d_kin": float(item.get("d_kin", 0.0)),
                    "summary": summary,
                    "tags": (item.get("K") or {}).get("tags", {}),
                }
            )

        return {"results": slim_results}

    def get_effect_detail(self, effect_id: str) -> Dict[str, Any] | None:
        eid_norm = str(effect_id or "").strip().lower()
        if not eid_norm:
            return None

        matched_item: Dict[str, Any] | None = None
        with self._lock:
            for item in self.engine.database or []:
                if str(item.get("id", "")).strip().lower() == eid_norm:
                    matched_item = item
                    break

        if not matched_item:
            return None

        eid = str(matched_item.get("id", ""))
        vfx_data_root = resolve_vfx_data_root()
        rel_strip = str(matched_item.get("previewStripPath") or "").replace("\\", "/").lstrip("/")
        sim3d_rel = f"SimCache3D/{eid}.sim3d.json"
        has_sim3d = (vfx_data_root / sim3d_rel).is_file()

        niagara_k_path = vfx_data_root / "NiagaraK" / f"{eid}.json"
        niagara_k_data: Dict[str, Any] = {}
        if niagara_k_path.is_file():
            try:
                niagara_k_data = json.loads(niagara_k_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                niagara_k_data = {}

        # Collect multi-view reference frames grouped by step index: <id>_<step>_<view>.jpg
        frames_dir = vfx_data_root / "Frames" / eid
        grouped_views: Dict[int, Dict[int, str]] = {}
        prefix = f"{eid}_"
        if frames_dir.is_dir():
            for file_path in frames_dir.iterdir():
                if not file_path.is_file() or file_path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
                    continue
                stem = file_path.stem
                if not stem.startswith(prefix):
                    continue
                suffix_parts = stem[len(prefix):].rsplit("_", 1)
                if len(suffix_parts) != 2:
                    continue
                try:
                    step_idx = int(suffix_parts[0])
                    view_idx = int(suffix_parts[1])
                except ValueError:
                    continue
                grouped_views.setdefault(step_idx, {})[view_idx] = f"/vfxdata/Frames/{eid}/{file_path.name}"

        duration = float(niagara_k_data.get("simulationDuration", 5.0) or 5.0)
        total_steps = max(len(grouped_views), int(niagara_k_data.get("captureFrameCount", len(grouped_views)) or 1))
        dt = duration / max(1, total_steps)
        frame_timeline: List[Dict[str, Any]] = []
        for step_idx in sorted(grouped_views.keys()):
            view_map = grouped_views[step_idx]
            views_ordered = [view_map[v] for v in sorted(view_map.keys())]
            frame_timeline.append(
                {
                    "step": step_idx,
                    "t": round(step_idx * dt, 3),
                    "views": views_ordered,
                }
            )

        emitters = []
        has_mesh = False
        has_ribbon = False
        has_light = False
        has_distortion = False
        renderable_count = 0
        light_only_count = 0
        opaque_non_emissive_count = 0

        for comp in niagara_k_data.get("components", []) or []:
            if not isinstance(comp, dict):
                continue
            rtypes = list(comp.get("rendererTypes") or [])
            static_obj = comp.get("static") or {}
            mat_flags = static_obj.get("materialFlags") or {}
            if "Mesh" in rtypes:
                has_mesh = True
            if "Ribbon" in rtypes:
                has_ribbon = True
            if "Light" in rtypes:
                has_light = True
            if mat_flags.get("isDistortion"):
                has_distortion = True
            if any(rt in {"Sprite", "Mesh", "Ribbon", "Decal", "Light"} for rt in rtypes):
                renderable_count += 1
                if rtypes == ["Light"]:
                    light_only_count += 1
                if mat_flags.get("blendMode") in {"Opaque", "Masked"} and not mat_flags.get("hasEmissive"):
                    opaque_non_emissive_count += 1
            emitters.append(
                {
                    "id": str(comp.get("id", "")),
                    "simTarget": str(comp.get("simTarget", "CPUSim")),
                    "role": str(comp.get("role", "core")),
                    "rendererTypes": rtypes,
                    "static": static_obj,
                    "frames": list(comp.get("frames") or []),
                }
            )

        asset_path_str = str(matched_item.get("assetPath") or matched_item.get("prefabPath") or "")
        asset_lower = asset_path_str.lower()
        needs_demo_stage = (
            has_distortion
            or (renderable_count > 0 and (light_only_count == renderable_count or opaque_non_emissive_count == renderable_count))
            or any(k in asset_lower for k in ("distort", "refract", "linear_wipe", "bubbles", "invisible", "vertex_collapse", "blood_splat", "poo_splat", "_floor", "footstep"))
        )

        s_block = matched_item.get("S") or {}
        return {
            "id": eid,
            "asset_path": asset_path_str,
            "summary": str(s_block.get("summary") or s_block.get("description") or ""),
            "preview_strip_url": f"/vfxdata/{rel_strip}" if rel_strip else "",
            "has_sim3d": has_sim3d,
            "sim3d_url": f"/vfxdata/{sim3d_rel}" if has_sim3d else "",
            "has_mesh_renderers": has_mesh,
            "has_ribbon_renderers": has_ribbon,
            "has_light_renderers": has_light,
            "needs_demo_stage": needs_demo_stage,
            "simulationDuration": duration,
            "frameCount": int(niagara_k_data.get("captureFrameCount", len(frame_timeline)) or len(frame_timeline)),
            "K": matched_item.get("K") or {},
            "emitters": emitters,
            "referenceFrames": frame_timeline,
        }

    def k_menu_options(self) -> Dict[str, Any]:
        with self._lock:
            opts = menu_options_from_database(self.engine.database)
            packs = sorted(
                {
                    _extract_pack_name(str(item.get("assetPath") or item.get("prefabPath") or ""))
                    for item in (self.engine.database or [])
                    if isinstance(item, dict)
                }
            )
            opts["packs"] = packs
            return {"options": opts}


def _make_handler(state: SearchServerState):
    class SearchHandler(BaseHTTPRequestHandler):
        server_version = "VFXSearchUE5HTTP/2.0"

        def _send_cors_headers(self) -> None:
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")

        def _send_json(self, payload: Dict[str, Any], status: int = HTTPStatus.OK) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(int(status))
            self._send_cors_headers()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_vfxdata_file(self, rel_subpath: str) -> None:
            vfx_data_root = resolve_vfx_data_root()
            clean_rel = unquote(rel_subpath).lstrip("/\\")
            target = (vfx_data_root / clean_rel).resolve()
            if not target.is_relative_to(vfx_data_root) or not target.is_file():
                self._send_json({"error": "Asset file not found."}, status=HTTPStatus.NOT_FOUND)
                return

            content_type, _ = mimetypes.guess_type(str(target))
            if not content_type:
                content_type = "application/json; charset=utf-8" if target.suffix.lower() == ".json" else "application/octet-stream"

            data = target.read_bytes()
            self.send_response(int(HTTPStatus.OK))
            self._send_cors_headers()
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            cache_ctrl = "public, max-age=604800" if clean_rel.replace("\\", "/").startswith(("Meshes/", "Materials/")) else "public, max-age=300"
            self.send_header("Cache-Control", cache_ctrl)
            self.end_headers()
            self.wfile.write(data)

        def do_OPTIONS(self) -> None:
            self.send_response(int(HTTPStatus.NO_CONTENT))
            self._send_cors_headers()
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/") or "/"
            if path == "/health":
                self._send_json(
                    {
                        "status": "ok",
                        "engine": "UE5-Niagara",
                        "records": state.record_count(),
                        "database_path": state.database_path,
                        "llm_provider": state.llm_provider,
                        "llm_model": state.llm_model,
                    }
                )
                return
            if path == "/k-menu-options":
                self._send_json(state.k_menu_options())
                return
            if path.startswith("/effect/"):
                effect_id = unquote(path[len("/effect/"):]).strip("/")
                detail = state.get_effect_detail(effect_id)
                if detail is None:
                    self._send_json({"error": f"Effect '{effect_id}' not found."}, status=HTTPStatus.NOT_FOUND)
                else:
                    self._send_json(detail)
                return
            if path.startswith("/vfxdata/"):
                self._send_vfxdata_file(path[len("/vfxdata/"):])
                return
            self._send_json({"error": "Not Found"}, status=HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:
            path = self.path.rstrip("/")
            if path not in {"/search", "/reload-db", "/infer-k"}:
                self._send_json({"error": "Not Found"}, status=HTTPStatus.NOT_FOUND)
                return

            try:
                content_length = int(self.headers.get("Content-Length", "0") or "0")
            except ValueError:
                content_length = 0

            raw = self.rfile.read(content_length) if content_length > 0 else b"{}"
            try:
                payload = json.loads(raw.decode("utf-8"))
            except json.JSONDecodeError:
                self._send_json({"error": "Invalid JSON payload."}, status=HTTPStatus.BAD_REQUEST)
                return

            if not isinstance(payload, dict):
                self._send_json({"error": "JSON payload must be an object."}, status=HTTPStatus.BAD_REQUEST)
                return

            try:
                if path == "/reload-db":
                    self._send_json(state.reload_database(payload))
                elif path == "/infer-k":
                    self._send_json(state.infer_k(payload))
                else:
                    self._send_json(state.run_search(payload))
            except (ValueError, TypeError, RuntimeError) as exc:
                self._send_json({"error": str(exc)}, status=HTTPStatus.INTERNAL_SERVER_ERROR)

        def log_message(self, format: str, *args) -> None:
            return

    return SearchHandler


def build_parser() -> argparse.ArgumentParser:
    _load_local_env()

    parser = argparse.ArgumentParser(description="Run HTTP server for UE5 Niagara VFX Search Editor Plugin.")
    default_database = resolve_default_database_path()
    default_google_api_key = os.getenv("GOOGLE_API_KEY", "")
    default_llm_provider = os.getenv("SEARCH_LLM_PROVIDER") or os.getenv(
        "LLM_PROVIDER",
        "google_ai_studio" if default_google_api_key else "ollama",
    )
    default_llm_model = os.getenv("LLM_MODEL", "gemma-4-31b-it" if default_llm_provider == "google_ai_studio" else "gemma4:12b")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind.")
    parser.add_argument("--port", type=int, default=8008, help="Port to bind.")
    parser.add_argument("--database-path", default=default_database, help="Path to database file or NiagaraK folder.")
    parser.add_argument("--w-s", type=float, default=0.3, help="Default semantic weight.")
    parser.add_argument("--w-k", type=float, default=0.7, help="Default kinematic weight.")
    parser.add_argument("--top-k", type=int, default=12, help="Default number of results per query.")
    parser.add_argument(
        "--llm-provider",
        default=default_llm_provider,
        choices=["ollama", "google_ai_studio", "heuristic"],
        help="LLM provider for text->K translation.",
    )
    parser.add_argument("--llm-model", default=default_llm_model, help="LLM model for text->K translation.")
    parser.add_argument("--llm-timeout-seconds", type=int, default=120, help="LLM request timeout in seconds.")
    parser.add_argument("--llm-max-retries", type=int, default=2, help="Max retries for text->K translation.")
    parser.add_argument("--google-api-key", default=default_google_api_key, help="Google API key (used with google_ai_studio provider).")
    return parser


def run_from_namespace(args: argparse.Namespace) -> None:
    state = SearchServerState(
        database_path=str(args.database_path),
        default_w_s=float(args.w_s),
        default_w_k=float(args.w_k),
        default_top_k=int(args.top_k),
        llm_provider=str(args.llm_provider),
        llm_model=str(args.llm_model),
        llm_timeout_seconds=int(args.llm_timeout_seconds),
        llm_max_retries=int(args.llm_max_retries),
        google_api_key=str(args.google_api_key),
    )

    handler_cls = _make_handler(state)
    with ThreadingHTTPServer((str(args.host), int(args.port)), handler_cls) as server:
        print(f"[serve] UE5 VFX Search backend listening at http://{args.host}:{args.port}", flush=True)
        print(f"[serve] Database path: {state.database_path} | Loaded records: {state.record_count()}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    run_from_namespace(build_parser().parse_args())
