"""Build and benchmark a local VFX Search database from Unreal capture manifests."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import sys
from pathlib import Path

import requests
from PIL import Image, ImageOps


VISION_MODEL = "gemma4:12b-it-q8_0"
EMBED_MODEL = "qwen3-embedding:4b"
REPO = Path(__file__).resolve().parents[1]


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def capture_records(manifests, names, allow_incomplete, minimum_samples):
    selected = {}
    failures = {}
    for manifest in manifests:
        payload = read_json(manifest)
        for record in payload["records"]:
            asset_path = record["asset_path"]
            if not record.get("placeable") or (names and record["name"] not in names):
                continue
            try:
                frames = record.get("frames", [])
                count, views = int(record["captureFrameCount"]), int(record["view_count"])
                if record.get("capture_error") or count < minimum_samples or views < 1 or len(frames) != count:
                    raise ValueError(record.get("capture_error") or "incomplete time samples")
                if record["simulationDuration"] * record["captureFrameRate"] - frames[0]["t"] * record["captureFrameRate"] + 1 > count + 0.1:
                    raise ValueError("sample count does not match capture duration")
                paths = []
                for frame in frames:
                    row = [manifest.parent / path for path in frame["images"]]
                    if len(row) != views or not all(path.is_file() for path in row):
                        raise ValueError("missing camera views")
                    paths.append(row)
            except (KeyError, TypeError, ValueError) as exc:
                failures[asset_path] = str(exc)
                continue
            selected[asset_path] = (record, paths, manifest, payload["engine_version"], payload.get("capture_background", "black"))
    failures = {path: error for path, error in failures.items() if path not in selected}
    if failures and not allow_incomplete:
        raise ValueError(f"{len(failures)} incomplete captures. Fix or explicitly skip them: {list(failures.items())[:4]}")
    missing = set(names) - {data[0]["name"] for data in selected.values()}
    if missing or not selected:
        raise ValueError(f"No complete capture found for: {sorted(missing) or 'requested inputs'}")
    return selected, failures


def contact_sheet(paths, out):
    # Rows are fixed viewpoints, columns are evenly spaced times.
    times = sorted({round(i * (len(paths) - 1) / 5) for i in range(6)})
    view_count = min(4, len(paths[0]))
    views = [i * len(paths[0]) // view_count for i in range(view_count)]
    tile = 192
    canvas = Image.new("RGB", (len(times) * tile, len(views) * tile))
    for y, view in enumerate(views):
        for x, time in enumerate(times):
            with Image.open(paths[time][view]) as source:
                thumb = ImageOps.fit(source.convert("RGB"), (tile, tile), method=Image.Resampling.LANCZOS)
                canvas.paste(thumb, (x * tile, y * tile))
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out)
    return times, views


def describe(url, sheet, rows, columns):
    prompt = (
        f"This contact sheet shows one visual effect. There are {rows} rows of separate camera views "
        f"and {columns} columns of chronological time samples. Describe the visible effect in one "
        "or two concise sentences, including color, shape and motion when visible. Ignore the "
        "background, floor, grid and camera changes. Avoid inferring unseen features or gameplay purpose. "
        "If the effect is indistinguishable from the background, say so."
    )
    payload = {
            "model": VISION_MODEL, "prompt": prompt, "stream": False, "think": False,
            "images": [base64.b64encode(sheet.read_bytes()).decode("ascii")],
            "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 192, "seed": 42},
    }
    for attempt, budget in enumerate((192, 512, 256)):
        payload["options"]["num_predict"] = budget
        if attempt == 2:
            payload["prompt"] = prompt + " Return one short caption under 30 words in the caption field."
            payload["format"] = {"type":"object","properties":{"caption":{"type":"string","maxLength":220}},
                                 "required":["caption"],"additionalProperties":False}
            payload["options"]["repeat_penalty"] = 1.15
        response = requests.post(f"{url}/api/generate", json=payload, timeout=900)
        response.raise_for_status()
        result = response.json()
        if result.get("done_reason") != "length":
            break
    description = " ".join(result.get("response", "").split())
    if not result.get("done") or not description or result.get("done_reason") == "length":
        raise RuntimeError(f"Gemma did not return a complete caption for {sheet.name}: {result.get('done_reason')}")
    if "format" in payload:
        description = json.loads(result["response"])["caption"].strip()
        if not description:
            raise RuntimeError("Empty structured caption")
    return description


def unity_axes(values):
    x, y, z = values
    return [y / 100, z / 100, x / 100]


def stage2(record, description, effect_id, source):
    from convert_be import _convert_multik_component, _infer_k_tags_from_components

    frames = []
    for sample in record["frames"]:
        center, extent = unity_axes(sample["bounds_center"]), unity_axes(sample["bounds_extent"])
        frames.append({
            "t": sample["t"], "pos": center,
            "aabb": {"min": [c - e for c, e in zip(center, extent)], "max": [c + e for c, e in zip(center, extent)]},
            "count": sample.get("count", sum(sample.get("niagara_reported_emitter_counts", []))),
        })
    component = _convert_multik_component({"id": "SystemBounds", "frames": frames})
    # Unreal exports bounds and particle counts, not per-particle RGB or velocity.
    component["colorTrail"] = []
    duration = record["simulationDuration"]
    tags = _infer_k_tags_from_components(record["name"], description, duration, [component], {})
    return {
        "id": effect_id, "prefabPath": record["asset_path"],
        "S": {"description": description, "rawText": description, "embedding": []},
        "K": {"duration": duration, "components": [component], "origin": [0, 0, 0], "axis": [0, 1, 0], "tags": tags},
        "source": {**source, "name": record["name"], "asset_type": record["asset_type"],
                   "emitters": record.get("niagara_emitters", []), "dependencies": record.get("dependencies", []),
                   "motion_basis": "system bounds center displacement, not particle velocity"},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, action="append", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--backend", type=Path, default=REPO.parent / "VFX_Search_Archive" / "Search BE")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    parser.add_argument("--effect", action="append", default=[], help="Select an exact engine asset name. Repeatable.")
    parser.add_argument("--allow-incomplete", action="store_true")
    parser.add_argument("--minimum-samples", type=int, default=40, help="Reject truncated full captures by default.")
    parser.add_argument("--cases", type=Path, help="Independent archived-benchmark-format relevance judgments.")
    parser.add_argument("--query", required=True, help="Text query to run on the new database.")
    args = parser.parse_args()
    if args.minimum_samples < 2:
        parser.error("--minimum-samples must be at least 2")
    output = args.output.resolve()
    backend = args.backend.resolve()
    if not (backend / "benchmark" / "run_benchmark.py").is_file():
        parser.error(f"Search backend is missing at {backend}")
    sys.path.insert(0, str(backend))
    from benchmark import run_benchmark
    from engine import VFXSearchEngine

    manifest_paths = [path.resolve() for path in args.manifest]
    captures, skipped = capture_records(manifest_paths, args.effect, args.allow_incomplete, args.minimum_samples)
    url = args.ollama_url.rstrip("/")
    model = requests.post(f"{url}/api/show", json={"model": VISION_MODEL}, timeout=30)
    model.raise_for_status()
    model = model.json()
    details = model["details"]
    size = re.fullmatch(r"(\d+(?:\.\d+)?)B", details.get("parameter_size", ""))
    if (details.get("family") != "gemma4" or details.get("quantization_level") != "Q8_0"
            or not size or round(float(size[1])) != 12 or "vision" not in model.get("capabilities", [])):
        raise RuntimeError(f"Expected Gemma 4 12B Q8_0 with vision; got {details}")
    tags = requests.get(f"{url}/api/tags", timeout=30)
    tags.raise_for_status()
    installed = {entry["name"]: entry["digest"] for entry in tags.json()["models"]}
    vision_digest = installed[VISION_MODEL]
    embed_digest = installed[EMBED_MODEL]
    configuration = {
        "vision_model": VISION_MODEL, "vision_digest": vision_digest, "vision_details": details,
        "embedding_model": EMBED_MODEL, "embedding_digest": embed_digest,
        "inputs": {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in manifest_paths},
        "pipeline_revision": 2, "effect_names": args.effect, "minimum_samples": args.minimum_samples,
        "skipped_incomplete": skipped, "query": args.query,
        "cases_sha256": hashlib.sha256(args.cases.read_bytes()).hexdigest() if args.cases else None,
    }
    config_path = output / "pipeline.json"
    if config_path.exists() and read_json(config_path) != configuration:
        raise ValueError("Use a new output directory when pipeline inputs or models change.")
    write_json(config_path, configuration)

    converted = []
    for index, (asset_path, data) in enumerate(sorted(captures.items()), 1):
        record, paths, manifest, engine_version, background = data
        slug = re.sub(r"[^a-zA-Z0-9_.-]", "_", record["name"])
        effect_id = f"{slug}__{hashlib.sha256(asset_path.encode()).hexdigest()[:12]}"
        entry = output / "captions" / f"{effect_id}.json"
        if entry.is_file():
            converted.append(read_json(entry))
            continue
        print(f"[{index}/{len(captures)}] {record['name']}", flush=True)
        sheet = output / "contact-sheets" / f"{effect_id}.png"
        times, views = contact_sheet(paths, sheet)
        description = describe(url, sheet, len(views), len(times))
        source = {
            "manifest": str(manifest), "engine_version": engine_version, "capture_background": background,
            "vision_model": VISION_MODEL, "vision_digest": vision_digest, "contact_sheet": str(sheet),
            "images": [[str(paths[t][v]) for t in times] for v in views],
        }
        result = stage2(record, description, effect_id, source)
        write_json(entry, result)
        converted.append(result)

    source_database = output / "semantic.json"
    write_json(source_database, {"version": "2.0-multik", "effectCount": len(converted), "effects": converted})
    run_folder = output / "benchmark"
    flags = [
        "--run-dir", str(run_folder), "--artifact-dir", str(output), "--name", "unreal",
        "--database-path", str(source_database), "--vision-model", VISION_MODEL,
        "--ollama-url", url, "--ollama-model", EMBED_MODEL,
        "--query-instruction", "Retrieve visual effects matching the description.",
    ]
    if args.cases:
        # Case authors can use an exact Unreal asset path without knowing the internal ID.
        ids = {effect["prefabPath"]: effect["id"] for effect in converted}
        cases = read_json(args.cases)
        for case in cases:
            for key in ("strict_targets", "relaxed_targets"):
                if key in case:
                    case[key] = [ids[target] for target in case[key]]
        case_path = output / "benchmark-cases.json"
        write_json(case_path, cases)
        flags.extend(["--cases-path", str(case_path)])
    result = run_benchmark.run_from_namespace(run_benchmark.build_parser().parse_args(flags))
    benchmark_manifest = read_json(run_folder / "00_run_manifest.json")
    database = benchmark_manifest["stage_files"]["03_qwen_database"]
    engine = VFXSearchEngine(database)
    embedder = run_benchmark.OllamaEmbedder(
        model=EMBED_MODEL, base_url=url, timeout_seconds=900, batch_size=1,
        query_instruction="Retrieve visual effects matching the description.", num_ctx=2048,
    )
    results = engine.search(query_text=None, query_s=embedder.embed_query(args.query), query_k=None, w_s=1, w_k=0, top_k=5)
    if not results:
        raise RuntimeError("Search returned no ranked results.")
    write_json(output / "search.json", {"query": args.query, "database": database, "results": results})
    print(f"Search: {output / 'search.json'}\nBenchmark: {result}", flush=True)


if __name__ == "__main__":
    main()
