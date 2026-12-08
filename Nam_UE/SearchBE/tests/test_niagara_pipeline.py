import json
import os
import sys
import tempfile
import threading
import unittest
from unittest import mock
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

import requests
from PIL import Image

SEARCH_BE_DIR = Path(__file__).resolve().parents[1]
if str(SEARCH_BE_DIR) not in sys.path:
    sys.path.insert(0, str(SEARCH_BE_DIR))

# Force deterministic offline fallback embeddings during unit tests
os.environ["EMBED_PROVIDER"] = "hash"

import convert_be
from engine import VFXSearchEngine
from search_server import SearchServerState, _make_handler


def _make_dummy_frames(frames_dir: Path, asset_name: str, color_rgb=(255, 100, 30)) -> None:
    d = frames_dir / asset_name
    d.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (64, 64), color=color_rgb)
    for step in range(4):
        for view in range(2):
            img.save(d / f"{asset_name}_{step}_{view}.jpg", format="JPEG", quality=85)


def _sample_niagarak_records() -> list[dict]:
    # 1. Symmetric 360-deg GPU Fire Explosion:
    # Cartesian average velocity would be ~0, but cylindrical [v_radial, v_axial, v_angular] preserves outward burst!
    explosion = {
        "schemaVersion": "2.0-niagara",
        "assetName": "NS_FireExplosion_GPU",
        "assetPath": "/Game/VFX/NS_FireExplosion_GPU.NS_FireExplosion_GPU",
        "coordinateConvention": "cylindrical-meters-z-axial",
        "simulationDuration": 1.5,
        "captureFrameCount": 8,
        "previewStripPath": "Previews/NS_FireExplosion_GPU_strip.jpg",
        "components": [
            {
                "id": "CoreBurst",
                "type": "niagaraEmitter",
                "simTarget": "GPUSim",
                "rendererTypes": ["Sprite"],
                "role": "core",
                "frames": [
                    {
                        "t": i * 0.2,
                        "centroid": [0.0, 0.0, 0.2],
                        "aabb": {"min": [-1.2, -1.2, -0.8], "max": [1.2, 1.2, 1.2]},
                        "emissive": {"r": 1.0, "g": 0.15, "b": 0.02},
                        "alpha": max(0.1, 1.0 - i * 0.1),
                        "count": max(10, 500 - i * 60),
                        "cylindricalVelocity": [1.4, 0.2, 0.0],
                        "meanSpeed": 1.45,
                        "avgScale": 0.35,
                    }
                    for i in range(8)
                ],
            },
            {
                "id": "FlashLight",
                "type": "niagaraEmitter",
                "simTarget": "CPUSim",
                "rendererTypes": ["Light"],
                "role": "flash",
                "frames": [
                    {
                        "t": i * 0.2,
                        "centroid": [0.0, 0.0, 0.0],
                        "aabb": None,
                        "emissive": {"r": 1.0, "g": 0.6, "b": 0.2},
                        "alpha": 1.0 if i < 2 else 0.0,
                        "count": 1 if i < 2 else 0,
                        "cylindricalVelocity": [0.0, 0.0, 0.0],
                        "meanSpeed": 0.0,
                        "avgScale": 1.0,
                    }
                    for i in range(8)
                ],
            },
        ],
    }

    # 2. Rising Blue Electric Beam (Ribbon renderer -> role="trail")
    beam = {
        "schemaVersion": "2.0-niagara",
        "assetName": "NS_BlueLightningBeam",
        "assetPath": "/Game/VFX/NS_BlueLightningBeam.NS_BlueLightningBeam",
        "coordinateConvention": "cylindrical-meters-z-axial",
        "simulationDuration": 2.5,
        "captureFrameCount": 8,
        "previewStripPath": "Previews/NS_BlueLightningBeam_strip.jpg",
        "components": [
            {
                "id": "MainArc",
                "type": "niagaraEmitter",
                "simTarget": "CPUSim",
                "rendererTypes": ["Ribbon"],
                "frames": [
                    {
                        "t": i * 0.3,
                        "centroid": [0.0, 0.0, 1.5],
                        "aabb": {"min": [-0.3, -0.3, 0.0], "max": [0.3, 0.3, 4.0]},
                        "emissive": {"r": 0.08, "g": 0.45, "b": 1.0},
                        "alpha": 0.95,
                        "count": 80,
                        "cylindricalVelocity": [0.02, 1.6, 0.05],
                        "meanSpeed": 1.62,
                        "avgScale": 0.2,
                    }
                    for i in range(8)
                ],
            }
        ],
    }

    # 3. Single-particle Mesh Shockwave expanding via Scale/AABB (zero particle velocity!)
    shockwave = {
        "schemaVersion": "2.0-niagara",
        "assetName": "NS_GreenShockwaveRing",
        "assetPath": "/Game/VFX/NS_GreenShockwaveRing.NS_GreenShockwaveRing",
        "coordinateConvention": "cylindrical-meters-z-axial",
        "simulationDuration": 1.2,
        "captureFrameCount": 8,
        "previewStripPath": "Previews/NS_GreenShockwaveRing_strip.jpg",
        "components": [
            {
                "id": "RingWave",
                "type": "niagaraEmitter",
                "simTarget": "CPUSim",
                "rendererTypes": ["Mesh"],
                "frames": [
                    {
                        "t": i * 0.15,
                        "centroid": [0.0, 0.0, 0.05],
                        "aabb": {
                            "min": [-(0.2 + i * 0.35), -(0.2 + i * 0.35), 0.0],
                            "max": [0.2 + i * 0.35, 0.2 + i * 0.35, 0.15],
                        },
                        "emissive": {"r": 0.1, "g": 0.95, "b": 0.25},
                        "alpha": 1.0 - i * 0.1,
                        "count": 1,
                        "cylindricalVelocity": [0.0, 0.0, 0.0],
                        "meanSpeed": 0.0,
                        "avgScale": 0.2 + i * 0.35,
                    }
                    for i in range(8)
                ],
            }
        ],
    }

    # 4. Slow Swirling Purple Portal
    portal = {
        "schemaVersion": "2.0-niagara",
        "assetName": "NS_PurplePortalSwirl",
        "assetPath": "/Game/VFX/NS_PurplePortalSwirl.NS_PurplePortalSwirl",
        "coordinateConvention": "cylindrical-meters-z-axial",
        "simulationDuration": 5.0,
        "captureFrameCount": 8,
        "previewStripPath": "Previews/NS_PurplePortalSwirl_strip.jpg",
        "components": [
            {
                "id": "VortexAura",
                "type": "niagaraEmitter",
                "simTarget": "GPUSim",
                "rendererTypes": ["Sprite"],
                "frames": [
                    {
                        "t": i * 0.625,
                        "centroid": [0.0, 0.0, 1.0],
                        "aabb": {"min": [-1.0, -1.0, 0.0], "max": [1.0, 1.0, 2.0]},
                        "emissive": {"r": 0.72, "g": 0.12, "b": 0.95},
                        "alpha": 0.85,
                        "count": 250,
                        "cylindricalVelocity": [0.01, 0.02, 0.35],
                        "meanSpeed": 0.36,
                        "avgScale": 0.25,
                    }
                    for i in range(8)
                ],
            }
        ],
    }

    return [explosion, beam, shockwave, portal]


class TestNiagaraPipeline(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp_dir.name)
        self.niagarak_dir = self.root / "NiagaraK"
        self.frames_dir = self.root / "Frames"
        self.db_path = self.root / "Database" / "database.niagara.json"
        self.per_effect_dir = self.root / "Database" / "PerEffect"
        self.niagarak_dir.mkdir(parents=True, exist_ok=True)
        self.frames_dir.mkdir(parents=True, exist_ok=True)

        for rec in _sample_niagarak_records():
            name = rec["assetName"]
            (self.niagarak_dir / f"{name}.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
            _make_dummy_frames(self.frames_dir, name)

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def test_convert_niagara_v2_and_scale_expansion(self) -> None:
        args = SimpleNamespace(
            multik_dir=str(self.niagarak_dir),
            frames_dir=str(self.frames_dir),
            output=str(self.db_path),
            output_per_effect_dir=str(self.per_effect_dir),
            database_folder="",
            provider="mock",
            model="mock",
            google_api_key="",
            max_frames=4,
            frame_input_mode="selected",
            contact_sheet_dir=str(self.root / "ContactSheets"),
            contact_sheet_thumb_size=64,
            contact_sheet_rows=4,
            contact_sheet_view_count=2,
            contact_sheet_layout="view-timelines",
            max_effects=0,
            resume_existing=False,
            timeout_seconds=10,
            max_retries=1,
            rate_limit_per_minute=0.0,
            ollama_num_ctx=4096,
            exclude_name_hint=False,
        )
        convert_be.run_conversion(args)

        self.assertTrue(self.db_path.exists())
        db = json.loads(self.db_path.read_text(encoding="utf-8"))
        self.assertEqual(db["version"], "2.0-niagara")
        self.assertEqual(db["effectCount"], 4)

        by_id = {e["id"]: e for e in db["effects"]}

        # GPU symmetric explosion keeps outward radial speed instead of cancelling to 0
        exp = by_id["NS_FireExplosion_GPU"]
        self.assertEqual(exp["assetPath"], "/Game/VFX/NS_FireExplosion_GPU.NS_FireExplosion_GPU")
        self.assertGreater(exp["K"]["components"][0]["meanSpeed"], 1.0)
        self.assertIn("expand", exp["K"]["tags"]["motion"])
        self.assertIn("fast", exp["K"]["tags"]["speed"])
        self.assertEqual(exp["K"]["components"][1]["role"], "flash")

        # Ribbon emitter automatically maps to role='trail' and shape='cylinder'
        beam = by_id["NS_BlueLightningBeam"]
        self.assertEqual(beam["K"]["components"][0]["role"], "trail")
        self.assertEqual(beam["K"]["components"][0]["shape"], "cylinder")
        self.assertIn("blue", beam["K"]["tags"]["color"])

        # Single-particle Mesh shockwave derives radial expansion velocity from AABB/Scale growth!
        wave = by_id["NS_GreenShockwaveRing"]
        wave_trail = wave["K"]["components"][0]["trail"]
        self.assertGreater(wave_trail[3][0], 1.5)
        self.assertEqual(wave["K"]["components"][0]["shape"], "circle")
        self.assertIn("expand", wave["K"]["tags"]["motion"])

        # Purple portal detects swirl from cylindrical angular velocity
        portal = by_id["NS_PurplePortalSwirl"]
        self.assertIn("swirl", portal["K"]["tags"]["motion"])
        self.assertIn("purple", portal["K"]["tags"]["color"])

    def test_http_server_endpoints(self) -> None:
        engine = VFXSearchEngine(str(self.niagarak_dir))
        self.assertEqual(len(engine.database), 4)

        state = SearchServerState(
            database_path=str(self.niagarak_dir),
            default_w_s=0.3,
            default_w_k=0.7,
            default_top_k=5,
            llm_provider="heuristic",
            llm_model="mock",
            llm_timeout_seconds=10,
            llm_max_retries=1,
            google_api_key="",
        )
        handler_cls = _make_handler(state)
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        try:
            base = f"http://127.0.0.1:{port}"

            # 1. GET /health
            r_health = requests.get(f"{base}/health", timeout=5)
            self.assertEqual(r_health.status_code, 200)
            health = r_health.json()
            self.assertEqual(health["status"], "ok")
            self.assertEqual(health["engine"], "UE5-Niagara")
            self.assertEqual(health["records"], 4)

            # 2. GET /k-menu-options
            r_opts = requests.get(f"{base}/k-menu-options", timeout=5)
            self.assertEqual(r_opts.status_code, 200)
            opts = r_opts.json()["options"]
            self.assertIn("circle", opts["shape"])
            self.assertIn("cylinder", opts["shape"])
            self.assertIn("trail", opts["role"])

            # 3. POST /infer-k
            r_inf = requests.post(
                f"{base}/infer-k",
                json={"query": "fast expanding red fire explosion", "mode": "heuristic"},
                timeout=5,
            )
            self.assertEqual(r_inf.status_code, 200)
            k_menu = r_inf.json()["k_menu"]
            self.assertIn("fire", k_menu["tags"]["element"])
            self.assertIn("red", k_menu["tags"]["color"])

            # 4. POST /search (hybrid + K-menu)
            r_search = requests.post(
                f"{base}/search",
                json={
                    "query": "blue lightning beam",
                    "query_k_menu": {"shape": "cylinder", "color": "blue", "motion": "trail"},
                    "w_s": 0.3,
                    "w_k": 0.7,
                    "top_k": 3,
                },
                timeout=5,
            )
            self.assertEqual(r_search.status_code, 200)
            results = r_search.json()["results"]
            self.assertGreaterEqual(len(results), 1)
            self.assertEqual(results[0]["id"], "NS_BlueLightningBeam")
            self.assertEqual(results[0]["asset_path"], "/Game/VFX/NS_BlueLightningBeam.NS_BlueLightningBeam")
            self.assertEqual(results[0]["pack"], "VFX")

            r_opt = requests.get(f"{base}/k-menu-options", timeout=5)
            self.assertEqual(r_opt.status_code, 200)
            self.assertIn("VFX", r_opt.json().get("options", {}).get("packs", []))

            r_pack = requests.post(
                f"{base}/search",
                json={"query": "", "w_s": 0.3, "w_k": 0.7, "top_k": 250, "pack": "VFX"},
                timeout=5,
            )
            self.assertEqual(r_pack.status_code, 200)
            pack_results = r_pack.json()["results"]
            self.assertEqual(len(pack_results), 4)
            self.assertTrue(all(item.get("pack") == "VFX" for item in pack_results))

            # 4b. GET /effect/<id> capability flags & /vfxdata/Meshes + /vfxdata/Materials serving
            (self.root / "Meshes").mkdir(parents=True, exist_ok=True)
            (self.root / "Materials").mkdir(parents=True, exist_ok=True)
            (self.root / "Meshes" / "abc123.mesh.json").write_text('{"id":"abc123"}', encoding="utf-8")
            (self.root / "Materials" / "def456.png").write_bytes(b"\x89PNG\r\n\x1a\n")
            with mock.patch.dict(os.environ, {"VFX_DATA_DIR": str(self.root)}):
                r_eff = requests.get(f"{base}/effect/NS_BlueLightningBeam", timeout=5)
                self.assertEqual(r_eff.status_code, 200)
                eff_json = r_eff.json()
                self.assertTrue(eff_json.get("has_ribbon_renderers"))
                self.assertFalse(eff_json.get("needs_demo_stage"))

                r_mesh = requests.get(f"{base}/vfxdata/Meshes/abc123.mesh.json", timeout=5)
                self.assertEqual(r_mesh.status_code, 200)
                self.assertEqual(r_mesh.json()["id"], "abc123")
                self.assertIn("max-age=604800", r_mesh.headers.get("Cache-Control", ""))

                r_mat = requests.get(f"{base}/vfxdata/Materials/def456.png", timeout=5)
                self.assertEqual(r_mat.status_code, 200)
                self.assertIn("image/png", r_mat.headers.get("Content-Type", ""))

            # 5. POST /reload-db
            r_reload = requests.post(
                f"{base}/reload-db",
                json={"database_path": str(self.niagarak_dir)},
                timeout=5,
            )
            self.assertEqual(r_reload.status_code, 200)
            self.assertEqual(r_reload.json()["status"], "reloaded")
            self.assertEqual(r_reload.json()["records"], 4)
        finally:
            server.shutdown()
            server.server_close()

    def test_two_pass_conversion_order_and_resume(self) -> None:
        call_log: list[tuple[str, str]] = []

        def fake_describe(self_client, effect_name: str, image_paths, **kwargs) -> str:
            call_log.append(("vlm", effect_name))
            return f"Visual description for {effect_name}"

        def fake_embed(text: str, frame_path: str = None, dim: int = 2048) -> list[float]:
            call_log.append(("embed", text.split(".")[0]))
            return [0.25, 0.5, 0.75]

        args = SimpleNamespace(
            multik_dir=str(self.niagarak_dir),
            frames_dir=str(self.frames_dir),
            output=str(self.db_path),
            output_per_effect_dir=str(self.per_effect_dir),
            database_folder="",
            provider="mock",
            model="mock",
            google_api_key="",
            max_frames=4,
            frame_input_mode="selected",
            contact_sheet_dir=str(self.root / "ContactSheets"),
            contact_sheet_thumb_size=64,
            contact_sheet_rows=4,
            contact_sheet_view_count=2,
            contact_sheet_layout="view-timelines",
            max_effects=0,
            resume_existing=False,
            timeout_seconds=10,
            max_retries=1,
            rate_limit_per_minute=0.0,
            ollama_num_ctx=4096,
            exclude_name_hint=False,
        )

        with mock.patch.object(convert_be.SemanticVisionClient, "describe_effect", fake_describe), mock.patch.object(
            convert_be, "_embed", side_effect=fake_embed
        ):
            convert_be.run_conversion(args)

        self.assertEqual(len(call_log), 8)
        self.assertEqual([kind for kind, _ in call_log[:4]], ["vlm"] * 4)
        self.assertEqual([kind for kind, _ in call_log[4:]], ["embed"] * 4)

        # Simulate interrupted Pass 1 on one PerEffect file (description saved, embedding empty)
        partial_file = self.per_effect_dir / "NS_BlueLightningBeam.json"
        partial_data = json.loads(partial_file.read_text(encoding="utf-8"))
        partial_data["S"]["embedding"] = []
        partial_file.write_text(json.dumps(partial_data), encoding="utf-8")

        call_log.clear()
        args.resume_existing = True
        with mock.patch.object(convert_be.SemanticVisionClient, "describe_effect", fake_describe), mock.patch.object(
            convert_be, "_embed", side_effect=fake_embed
        ):
            convert_be.run_conversion(args)

        self.assertEqual(len(call_log), 1)
        self.assertEqual(call_log[0][0], "embed")
        repaired = json.loads(partial_file.read_text(encoding="utf-8"))
        self.assertEqual(repaired["S"]["embedding"], [0.25, 0.5, 0.75])

    def test_ue5_cleanup_and_image_audit_jpg(self) -> None:
        from PIL import Image
        from benchmark import analyze_vfx_images, analyze_vfxdata_cleanup

        for json_path in sorted(self.niagarak_dir.glob("*.json")):
            data = json.loads(json_path.read_text(encoding="utf-8"))
            data["assetPath"] = "/Niagara/DefaultAssets/Templates/Systems/Test.Test"
            json_path.write_text(json.dumps(data), encoding="utf-8")

            # Expand dummy frames from 4 steps to 8 steps so frame count matches captureFrameCount=8
            frame_dir = self.frames_dir / json_path.stem
            img = Image.new("RGB", (64, 64), color=(255, 100, 30))
            for step in range(4, 8):
                for view in range(2):
                    img.save(frame_dir / f"{json_path.stem}_{step}_{view}.jpg", format="JPEG", quality=85)

            row = analyze_vfxdata_cleanup.audit_one(
                json_path=json_path,
                frames_root=self.frames_dir,
                unity_project=self.root,
                expected_views=2,
                duplicate_names=set(),
                duplicate_normalized_names=set(),
            )
            self.assertEqual(row["status"], "keep", f"Unexpected cleanup reasons: {row['reasons']}")
            self.assertEqual(row["framePngCount"], 16)

            img_row = analyze_vfx_images.audit_folder(
                folder=frame_dir,
                view=0,
                expected_frames=8,
                expected_views=2,
                sample_frames={0, 1, 2, 3, 4, 5, 6, 7},
                decode_content=True,
            )
            self.assertEqual(img_row["pngCount"], 16)
            self.assertEqual(img_row["resolutionCounts"], {"64x64": 8})
            self.assertGreater(img_row["maxLuma"], 50)
            self.assertNotIn("no_parseable_png_names", img_row["reasons"])
            self.assertNotIn("corrupt_png", img_row["reasons"])


if __name__ == "__main__":
    unittest.main()
