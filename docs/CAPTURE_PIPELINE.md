# VFX Search Capture Pipeline

Unity records prefab telemetry with `VFXMultiCapture`. Unreal uses the
Blueprint-facing C++ Editor plugin in
[UE CLI](../UE%20CLI/Plugins/VFXSearchCapture/README.md).

## What can be recorded

| Area | Unity | Unreal Engine | Shared search field |
|---|---|---|---|
| Identity | Prefab path/GUID, component path | Object path, package, class | `identity` |
| Structure | ParticleSystem/VFX Graph components | Niagara systems/emitters, Cascade systems | `structure` |
| Parameters | Particle modules, exposed VFX Graph values | Niagara user parameters | `parameters` |
| Rendering | Renderer, material, shader, mesh | Renderer materials and meshes | `rendering` |
| Motion | Per-frame bounds, count, velocity | Timed image frames in phase one | `temporal` |
| Dependencies | Materials, meshes, graphs | Asset Registry hard/soft dependencies | `dependencies` |
| Images | Orbit views and time samples | Editor viewport poster/time samples | `captures` |
| Health | Missing scripts, broken prefabs | Missing dependencies and capture errors | `quality` |

## Unreal capture

In an Editor Utility Widget, get the `VFXCaptureEditorSubsystem`. Use
**Scan VFX Assets** to populate the list, **Export Metadata** to export data
alone, or **Start Capture** to write data and preview images.

Use `UE CLI/CaptureData/UnrealCpp/` for new exports. The earlier Unreal
capture is available under `UE CLI/CaptureData/Unreal/`.

## Build a combined local index

From the VFX Search root, pass the engine capture paths to the archived
index builder. This example reads the earlier Unreal capture.

```powershell
python "../VFX_Search_Archive/Capture/build_capture_index.py" `
  --unity-folder "Unity CLI/VFXData/MultiK" `
  --unreal-manifest "UE CLI/CaptureData/Unreal/manifest.json" `
  --output "UE CLI/CaptureData/capture_index.json"
```

For a new capture, change the manifest argument to
`UE CLI/CaptureData/UnrealCpp/manifest.json`.

## Unreal capture to local LLM, search, and benchmark

In UE 5.7, open **Window → VFX Search Capture**, choose a Content Browser
folder, and run **Full Capture** in Edit Mode. The plugin writes a timestamped
folder with PNGs and `manifest.json`.

Run Ollama locally with `gemma4:12b-it-q8_0` and `qwen3-embedding:4b` installed.
The adapter checks Gemma's quantization, parameter count, and vision capability
against the running server. Use a Python environment with the archived
backend's requirements installed.

For this workspace's standalone Ollama install, start the server in a
separate PowerShell session from the repository root.

```powershell
$env:OLLAMA_MODELS = (Resolve-Path ".runtime/ollama-models").Path
$env:OLLAMA_HOST = "127.0.0.1:11434"
$env:OLLAMA_MAX_LOADED_MODELS = "1"
& ".runtime/ollama/ollama.exe" serve
```

```powershell
python scripts/unreal_search_pipeline.py `
  --manifest "path/to/manifest.json" `
  --output "UE CLI/CaptureData/SearchRuns/my-run" `
  --query "blue particles orbiting a glowing center"
```

The run saves contact sheets, Gemma captions, the semantic database, dense
embeddings, ranked search results, and the original backend's benchmark
report. Repeat `--manifest` to combine capture runs or `--effect` to select exact
asset names. An incomplete render stops the run by default. Use
`--allow-incomplete` to skip partial assets and record them in `pipeline.json`.
The default minimum of 40 time samples matches Full Capture.

Pass `--cases` with a JSON list of independent relevance judgments for a
meaningful retrieval check. Each case uses `query_text`, `k_menu`, and
`strict_targets` containing Unreal object paths. Without a supplied case list,
the benchmark generates queries from the indexed descriptions and tags. This
checks pipeline execution and does not establish independent retrieval quality.

To use the resulting database with the existing search client, start the
archived HTTP backend with the `03_qwen_database` path recorded in
`benchmark/00_run_manifest.json`.

```powershell
$env:OLLAMA_QUERY_INSTRUCTION = "Retrieve visual effects matching the description."
python "../VFX_Search_Archive/Search BE/main.py" serve `
  --database-path "path/to/benchmark/03_qwen_database.qwen3_embedding_4b.json" `
  --llm-provider ollama --llm-model "gemma4:12b-it-q8_0"
```
