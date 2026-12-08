"""Convert Unity MultiK captures to a searchable Stage2 index using local Gemma."""

import argparse
import base64
import hashlib
import io
import json
import re
import socket
import sqlite3
import subprocess
import sys
import time
from contextlib import ExitStack, closing
from pathlib import Path
from tempfile import NamedTemporaryFile
from unittest.mock import patch

import numpy as np
import requests
from PIL import Image

UNITY = Path(__file__).resolve().parents[1]
DATA = UNITY / "VFXData"
BENCHMARK = DATA / "VLMBenchmark"
MODEL_DIR = BENCHMARK / "models" / "gemma12q8"
DEFAULT_OUTPUT = DATA / "Index" / "Stage2.json"
PROMPT = (
    "This contact sheet shows four chronological frames of one visual effect, read left to right "
    "and then down. In one or two short sentences, describe only the visible effect for a visual "
    "search index. Mention its dominant colors, geometry, motion, and how it changes where visible. "
    "Ignore the scene, floor, grid, lighting backdrop, and panel boundaries. Do not invent gameplay "
    "or off-screen details. Return the description only."
)
MAX_TOKENS = 64
RETRY_NOTE = "\nUse one short sentence. Return plain text and finish the sentence."
FRAME_NAME = re.compile(r"_(\d+)_(\d+)$")
IMAGE_TYPES = {".jpg", ".jpeg", ".png", ".webp"}
SERVER_FLAGS = (
    "--ctx-size", "4096", "--parallel", "1", "--flash-attn", "on",
    "--reasoning", "off", "--no-warmup", "--gpu-layers", "99",
)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path, data):
    encoded = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False, suffix=".tmp") as handle:
            temporary = Path(handle.name)
            handle.write(encoded)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def signature(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode("utf-8")).hexdigest()


def file_stamp(path):
    stat = path.stat()
    return (str(path.resolve()), stat.st_size, stat.st_mtime_ns)


def contact_sheet(folder, cache):
    by_view = {}
    for path in sorted(folder.iterdir()):
        match = FRAME_NAME.search(path.stem)
        if match and path.is_file() and path.suffix.lower() in IMAGE_TYPES:
            frame, view = map(int, match.groups())
            by_view.setdefault(view, {}).setdefault(frame, path)
    for view in sorted(by_view, key=lambda number: (number != 1, number)):
        frames = [path for _, path in sorted(by_view[view].items())]
        if len(frames) >= 4:
            break
    else:
        raise ValueError(f"{folder}: need at least four frames from one camera view")

    key = signature(["temporal-activity-jpeg-v1", [file_stamp(path) for path in frames]])
    row = cache.execute("SELECT data FROM sheets WHERE key = ?", (key,)).fetchone()
    if row:
        return row[0]

    probes = []
    for path in frames:
        with Image.open(path) as image:
            probes.append(np.asarray(image.convert("RGB").resize((96, 96)), dtype=np.float32))
    pixels = np.stack(probes)
    deviations = np.max(np.abs(pixels - np.median(pixels, axis=0)), axis=3)
    activity = np.quantile(deviations.reshape(len(frames), -1), 0.995, axis=1)
    sheet = Image.new("RGB", (512, 512))
    for panel, group in enumerate(np.array_split(np.arange(len(frames)), 4)):
        with Image.open(frames[group[np.argmax(activity[group])]]) as frame:
            tile = frame.convert("RGB").resize((256, 256), Image.Resampling.LANCZOS)
            sheet.paste(tile, (256 * (panel % 2), 256 * (panel // 2)))
    with io.BytesIO() as buffer:
        sheet.save(buffer, format="JPEG", quality=90)
        jpeg = buffer.getvalue()
    cache.execute("INSERT OR IGNORE INTO sheets VALUES (?, ?)", (key, jpeg))
    cache.commit()
    return jpeg


class CaptionServer:
    def __init__(self, args, stack):
        self.args = args
        self.stack = stack
        self.session = stack.enter_context(requests.Session())
        self.session.trust_env = False
        self.url = None

    def start(self):
        args = self.args
        log = self.stack.enter_context(NamedTemporaryFile(
            dir=args.cache.parent, delete=False, prefix="llama-", suffix=".log"
        ))
        print(f"Loading Gemma in llama.cpp. Log {log.name}", flush=True)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        child = subprocess.Popen(
            [str(args.server), "--model", str(args.model), "--mmproj", str(args.projector),
             "--host", "127.0.0.1", "--port", str(port), *SERVER_FLAGS],
            stdout=log, stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        self.stack.callback(self.stop, child)
        url = f"http://127.0.0.1:{port}"
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline and child.poll() is None:
            try:
                if self.session.get(url + "/health", timeout=2).ok:
                    self.url = url
                    return
            except requests.RequestException:
                pass
            time.sleep(0.25)
        raise RuntimeError(f"llama.cpp did not become ready. Check {log.name}")

    @staticmethod
    def stop(child):
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()

    def describe(self, jpeg, prompt, max_tokens):
        if self.url is None:
            self.start()
        image_url = "data:image/jpeg;base64," + base64.b64encode(jpeg).decode("ascii")
        started = time.perf_counter()
        for attempt in (1, 2):
            response = self.session.post(
                self.url + "/v1/chat/completions", timeout=(5, 120),
                json={
                    "messages": [{"role": "user", "content": [
                        {"type": "image_url", "image_url": {"url": image_url}},
                        {"type": "text", "text": prompt + (RETRY_NOTE if attempt == 2 else "")},
                    ]}],
                    "temperature": 0, "max_tokens": max_tokens, "seed": 42,
                    "chat_template_kwargs": {"enable_thinking": False},
                },
            )
            response.raise_for_status()
            result = response.json()
            choice = result["choices"][0]
            caption = " ".join((choice["message"].get("content") or "").split())
            if caption and choice["finish_reason"] == "stop":
                return {"caption": caption, "attempts": attempt, "usage": result.get("usage", {}),
                        "timings": result.get("timings", {}), "seconds": time.perf_counter() - started}
        raise ValueError("Gemma returned an empty or incomplete caption twice")


def index(args, converter):
    prompt = args.prompt_file.read_text(encoding="utf-8-sig").strip() if args.prompt_file else PROMPT
    if not prompt:
        raise ValueError("Caption prompt is empty")
    runtime = [file_stamp(path) for path in (args.model, args.projector, args.server)]
    recipe = signature(["caption-v1", runtime, SERVER_FLAGS, prompt, RETRY_NOTE, args.max_tokens])
    records = read_json(args.manifest) if args.manifest else [
        {"multik": str(path)} for path in sorted(args.multik_dir.glob("*.json")) if path.is_file()
    ]
    if not records:
        raise ValueError("No MultiK captures to index")
    args.cache.parent.mkdir(parents=True, exist_ok=True)
    effects, results, ids = [], [], set()
    started = time.perf_counter()
    with closing(sqlite3.connect(args.cache, timeout=30)) as cache, ExitStack() as stack:
        cache.execute("CREATE TABLE IF NOT EXISTS sheets (key TEXT PRIMARY KEY, data BLOB NOT NULL)")
        cache.execute("CREATE TABLE IF NOT EXISTS captions (key TEXT PRIMARY KEY, data TEXT NOT NULL)")
        server = CaptionServer(args, stack)
        for position, record in enumerate(records, 1):
            source = Path(record["multik"])
            effect_id = source.stem
            try:
                raw = read_json(source)
                effect_id = raw.get("prefabName") or effect_id
                if not converter._is_multik(raw) or not raw.get("prefabPath"):
                    raise ValueError("capture must contain MultiK components and a prefabPath")
                if effect_id in ids or record.get("id", effect_id) != effect_id:
                    raise ValueError("duplicate effect ID or manifest ID mismatch")
                # Generate from the original captures even when benchmarking a subset.
                jpeg = contact_sheet(args.frames_dir / source.stem, cache)
                image_hash = hashlib.sha256(jpeg).hexdigest()
                if record.get("sha256", image_hash) != image_hash:
                    raise ValueError("generated contact sheet differs from the benchmark image")
                key = f"{recipe}:{image_hash}"
                row = cache.execute("SELECT data FROM captions WHERE key = ?", (key,)).fetchone()
                if row:
                    detail = json.loads(row[0])
                else:
                    detail = server.describe(jpeg, prompt, args.max_tokens)
                    cache.execute("INSERT OR IGNORE INTO captions VALUES (?, ?)", (key, json.dumps(detail)))
                    cache.commit()
                with patch.object(converter, "_embed", return_value=[]):
                    effect = converter._convert_multik_to_stage2(raw, detail["caption"], effect_id)
                effect["S"]["embeddingModel"] = ""
                effect["source"].update(captionModel=args.model.name, captionRecipe=recipe,
                                        contactSheetSha256=image_hash)
            except (ValueError, OSError, KeyError, requests.RequestException) as exc:
                raise RuntimeError(f"{effect_id}: {exc}") from exc
            ids.add(effect_id)
            effects.append(effect)
            results.append(dict(detail, id=effect_id, image_sha256=image_hash, cached=bool(row)))
            print(f"[{position}/{len(records)}] {effect_id}: {'cached' if row else 'captioned'}", flush=True)
    write_json(args.output, {"version": "2.0-multik", "effectCount": len(effects), "effects": effects})
    if args.report:
        write_json(args.report, {"prompt": prompt, "model": args.model.name, "max_tokens": args.max_tokens,
                                "seconds": time.perf_counter() - started, "records": results})
    print(f"Wrote {len(effects)} effects to {args.output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend-dir", type=Path, default=UNITY.parents[1] / "VFX_Search_Archive" / "Search BE")
    parser.add_argument("--multik-dir", type=Path, default=DATA / "MultiK")
    parser.add_argument("--frames-dir", type=Path, default=DATA / "Frames_JPG")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--cache", type=Path, default=DEFAULT_OUTPUT.parent / "gemma-cache.sqlite")
    parser.add_argument("--model", type=Path, default=MODEL_DIR / "gemma-4-12b-it-Q8_0.gguf")
    parser.add_argument("--projector", type=Path, default=MODEL_DIR / "mmproj-F16.gguf")
    parser.add_argument("--server", type=Path, default=BENCHMARK / "runtime" / "llama-server.exe")
    parser.add_argument("--prompt-file", type=Path)
    parser.add_argument("--max-tokens", type=int, default=MAX_TOKENS)
    parser.add_argument("--manifest", type=Path, help="Index only the captures listed in a benchmark manifest")
    parser.add_argument("--report", type=Path, help="Write raw captions, timings and cache-hit flags as JSON")
    args = parser.parse_args()
    if args.manifest and args.output.resolve() == DEFAULT_OUTPUT.resolve():
        parser.error("--manifest requires an explicit output separate from the full index")
    destinations = [path.resolve() for path in (args.output, args.cache, args.report) if path]
    if len(set(destinations)) != len(destinations):
        parser.error("output, cache and report paths must differ")
    if not (args.backend_dir / "convert_be.py").is_file():
        parser.error(f"Search backend converter missing in {args.backend_dir}. Set --backend-dir.")
    if args.max_tokens < 1:
        parser.error("--max-tokens must be positive")
    sys.path.insert(0, str(args.backend_dir.resolve()))
    import convert_be

    try:
        index(args, convert_be)
    except (OSError, RuntimeError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f"Indexing failed: {exc}\n")


if __name__ == "__main__":
    main()
