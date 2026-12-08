# Chat History Compact - VFX Search Project

Generated: 2026-06-16

## Project Summary

This project builds a searchable VFX prefab retrieval system. Unity CLI captures visual frames and multi-component kinematic data from VFX prefabs. Search BE converts this captured data into semantic descriptions (`S`) and normalized kinematic/menu features (`K`), embeds them, builds a searchable database, and benchmarks retrieval using S-only, K-only, and weighted S+K modes.

## Main System Pieces

- `Unity CLI/Assets/Scripts/VFXPipeline/VFXSceneManager.cs`: Unity-side VFX capture pipeline.
- `Unity CLI/VFXData/MultiK`: per-prefab JSON records containing captured K/motion/component data.
- `Unity CLI/VFXData/Frames`: original PNG frame captures.
- `Unity CLI/VFXData/Frames_JPG`: converted JPG frame captures for size and benchmark comparison.
- `Search BE`: backend search, embedding, benchmark, and database-building code.
- `Search BE/benchmark`: benchmark runner and benchmark documentation.
- `Note/Research Paper`: research notes, method explanations, benchmark writeups, and figure descriptions.
- `Papers/LaTex Files`: IEEE/LaTeX paper drafts and generated figures.
- `Servey WS`: web survey prototype for human opinion benchmark collection.

## Capture And Dataset Cleanup

- The cleaned VFXData dataset has 999 kept effects.
- `Unity CLI/VFXData/MultiK` contains 999 JSON files.
- `Unity CLI/VFXData/Frames` contains matching frame folders.
- The duplicate-name frame overwrite issue was identified with:
  - `Love Hit .prefab`
  - `Love Hit.prefab`
- The solution was to make frame/output folder names use a stable unique suffix instead of raw prefab name only, for example:
  - `Love Hit__bddb971e34eb`
  - `Love hit__356cf4dca146`
- Removed/excluded VFX were reviewed against `Note/removed_effects_list.md` and cloud Gemma cleanup runs.
- The final kept dataset preserves both Love Hit variants.

## K Data And K Menu

Unity records K data from particle systems and VFX Graph components. The captured data includes:

- prefab identity: prefab name, prefab path, fingerprint
- capture metadata: simulation duration, frame count, frame rate, timestamp
- component metadata: component id, type, role
- frame schema: time, position, scale, AABB, emissive color, alpha, particle count, velocity where available
- static particle/VFX properties: emission shape, simulation space, gravity, lifetime, size, color, max particles, renderer mode
- module flags: noise, trails, collision, sub-emitters, color/size/velocity/force/rotation over lifetime, inherit velocity, external forces, limit velocity
- material flags: emissive, dissolve, distortion, noise, transparency mode, shader GUID

The K normalization stage turns raw K into menu/search-friendly options such as type, role, motion behavior, shape, color/emissive behavior, alpha/visibility, particle density, lifetime, and spatial spread.

## Search And Benchmark Pipeline

The desired benchmark pipeline is:

1. Clean data.
2. Generate semantic descriptions (`S`) from frames using a VLM.
3. Embed S and K.
4. Build a database.
5. Run benchmark variants:
   - S-only text search.
   - K-only menu/tag search.
   - S+K weighted fusion.
6. Compare weights:
   - S/K `1/0`
   - S/K `7/3`
   - S/K `5/5`
   - S/K `3/7`
   - S/K `0/1`
7. Analyze `Strict@1`, `Strict@3`, `Strict@5`, relaxed similarity, and timing.

Expected interpretation:

- Higher S weight should generally improve exact target accuracy, especially `Strict@1`.
- Higher K weight should help find visually or behaviorally similar effects, especially relaxed `@3` or `@5`, though it may reduce strict exact-match accuracy.

## Models Used Or Tested

- Local Ollama embedding:
  - `qwen3-embedding:4b`
- Local Ollama VLM/text candidates:
  - `gemma4:e4b`
  - `gemma4:12b`
  - `gemma4:26b-a4b-it-q4_K_M`
  - `gemma4:31b-it-q4_K_M`
- Cloud candidates:
  - Google/Gemini/Gemma cloud models, including Gemma 4 31B style cloud runs.

Important note: `gemma4:12b` was missing locally at one point, then `ollama pull gemma4:12b` was run successfully. `ollama show gemma4:12b` confirmed it supports vision.

## Frame Compression Work

The VFXData frame folder was very large, so frame compression was explored.

For one test effect, compression results were approximately:

- original PNG frames: 320 files, about 9.396 MB
- JPG q85 per frame: 320 files, about 1.659 MB, around 82% smaller
- WebP q85 per frame: 320 files, about 0.635 MB, around 93% smaller
- timeline/contact-sheet JPG q85: 8 files, about 1.506 MB, around 84% smaller
- timeline WebM VP9 CRF32: 8 files, about 0.167 MB, around 98% smaller

`Unity CLI/VFXData/Frames_JPG` was created and populated from PNG frames.

Conversion result:

- total PNG: 306,960
- converted: 304,928
- skipped existing: 2,032
- errors: 0
- elapsed: about 3,717 seconds

## PNG vs JPG Benchmark Run

Script added:

- `Search BE/benchmark/run_png_vs_jpg_after_conversion.ps1`

The script:

- waits for JPG conversion
- starts or waits for Ollama
- runs PNG benchmark first
- then runs JPG benchmark
- uses the same run stamp when `-RunStamp` is supplied
- supports resuming via existing per-effect JSON files

Current long-running run:

- run stamp: `20260613_011838`
- PNG run folder: `Search BE/benchmark_artifacts/png_vs_jpg_local/20260613_011838_png`
- JPG run folder: `Search BE/benchmark_artifacts/png_vs_jpg_local/20260613_011838_jpg`
- progress file: `Search BE/benchmark_artifacts/png_vs_jpg_local/logs_20260613_011838/png_vs_jpg_after_conversion_progress.json`
- local VLM: `gemma4:12b`
- embedding model: `qwen3-embedding:4b`
- last paused checkpoint: 663 / 999 PNG per-effect JSON files generated
- benchmark search stage had not started yet at the last pause

## Git State

A large project update was committed and pushed to `origin/main`.

Latest pushed commit:

- `7091519c Update benchmark pipeline and research paper artifacts`

The working tree was clean immediately after that push.

## Useful Resume Commands

Resume PNG vs JPG benchmark from the existing run stamp:

```powershell
& "Search BE/benchmark/run_png_vs_jpg_after_conversion.ps1" `
  -RunStamp "20260613_011838" `
  -VisionModel "gemma4:12b" `
  -EmbeddingModel "qwen3-embedding:4b" `
  -OllamaUrl "http://127.0.0.1:11434" `
  -VisionTimeoutSeconds 1800 `
  -EmbeddingTimeoutSeconds 1800 `
  -ProgressEvery 25
```

Check generated PNG database count:

```powershell
(Get-ChildItem "Search BE/benchmark_artifacts/png_vs_jpg_local/20260613_011838_png/01_source_database_per_effect" -File -Filter *.json | Measure-Object).Count
```

Check progress JSON:

```powershell
Get-Content -Raw "Search BE/benchmark_artifacts/png_vs_jpg_local/logs_20260613_011838/png_vs_jpg_after_conversion_progress.json"
```

Pause by stopping active benchmark wrapper and Python processes, then mark the progress file as paused.

