# Gemma 4 12B Unity indexing

The Unity indexer captions existing captures with Gemma 4 12B IT Q8_0 and the
matching F16 vision projector on the local llama.cpp Vulkan runtime. It uses the
existing backend converter to preserve Unity prefab paths and MultiK kinematics.
The resulting Stage2 database uses BM25 for text similarity alongside kinematic
ranking. The indexer leaves dense embeddings empty, so captioning and search do
not need an embedding-model process.

## Build and serve an index

Run from the workspace root with the existing search backend Python environment.
The script uses NumPy, Pillow and Requests from that environment.

```powershell
$backend = '../VFX_Search_Archive/Search BE'
$python = Join-Path $backend '.venv/Scripts/python.exe'
& $python -B 'Unity CLI/scripts/index_vfx.py'
```

The input directories are `Unity CLI/VFXData/MultiK` and
`Unity CLI/VFXData/Frames_JPG`. The output is
`Unity CLI/VFXData/Index/Stage2.json`. To serve the new database through the
Unity HTTP API, use its path when starting the search backend.

```powershell
& $python -B "$backend/search_server.py" `
  --database-path 'Unity CLI/VFXData/Index/Stage2.json' `
  --w-s 0.3 --w-k 0.7
```

Run `index_vfx.py --help` for custom capture paths, a different backend
checkout, a prompt override or a raw-caption report. Use `--manifest` and
an explicit `--output` to build an isolated benchmark database. A benchmark
manifest can include the expected SHA-256 of each contact sheet.

The harness uses one fixed camera view per effect. It prefers view 1 and
picks one high-activity frame from each of four time intervals. A local SQLite
cache saves the contact sheets and successful captions as each effect finishes.
Caption requests are keyed by image content, prompt and inference settings,
plus the identity of the model, projector and runtime files. An unchanged
rerun can build the database from cache without loading the GPU. The indexer
retries an empty or truncated caption once and publishes the Stage2 database
only after all requested captures convert successfully.

## Local model files

The retained model and projector are under
`Unity CLI/VFXData/VLMBenchmark/models/gemma12q8/`. The adjacent
`model.json` records the repository revision and SHA-256 digests. The
benchmark's other downloaded checkpoints and projectors were removed from
the workspace and benchmark temp directory. Their manifests, reports,
contact sheets and existing Stage2 samples remain available.

## Prompt comparison

All runs used the same 12 Unity captures, Q8_0 weights, F16 projector,
and Vulkan runtime. The generated contact sheets matched the saved JPEG
hashes. The hybrid scores use 30% BM25 and 70% MultiK kinematics on the
visually reviewed queries. Warm request timings exclude the first image
and model startup.

| Prompt | Hybrid top 1 | Hybrid top 3 | Caption-only top 1 | Median output tokens | Median warm request |
| --- | ---: | ---: | ---: | ---: | ---: |
| Default, original with a 64-token cap | 11/12 | 11/12 | 9/12 | 42.5 | 1.736 s |
| Original, 112-token cap | 11/12 | 11/12 | 9/12 | 42.5 | 1.688 s |
| One sentence, 24-word limit | 9/12 | 12/12 | 7/12 | 17 | 0.882 s |
| One sentence, original structure | 6/12 | 10/12 | 6/12 | 24.5 | 1.129 s |
| Original with a 25–30-word target | 9/12 | 11/12 | 8/12 | 33.5 | 1.418 s |

The 64-token default produced the same 12 captions as the original
112-token setting, with 31–47 tokens each. The generated database
passed `/health`, `/search`, and Unity prefab path checks. The second
run reused all 12 cached captions and produced a byte-identical
database in 0.157 seconds without launching llama.cpp. A deliberate
contact-sheet hash mismatch left the existing output intact.

All 999 captures passed the preflight for frame coverage and prefab paths.
The measured indexing and retrieval runs used the 12-capture benchmark.

The [per-query rankings](../Unity%20CLI/VFXData/Index/prompt-evaluation.json),
[default captions](../Unity%20CLI/VFXData/Index/gemma12-default.json), and
[image manifest](../Unity%20CLI/VFXData/VLMBenchmark/input/manifest.json)
are saved locally. The three shorter-prompt reports are in the same output
folder as `prompt-short.json`, `prompt-compact.json`, and
`prompt-budget.json`.
