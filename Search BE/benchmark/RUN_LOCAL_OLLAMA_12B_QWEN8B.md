# Local Ollama 12B + Qwen Embedding 8B Workflow

This guide is for the local workflow where:

- semantic description model (`S` generation): local Ollama `gemma4:12b`
- semantic embedding model: local Ollama Qwen embedding 8B, usually `qwen3-embedding:8b`
- input data: cleaned Unity `MultiK` JSON plus captured frame folders
- benchmark modes: `S only`, `K only`, and weighted `S + K`

The important detail: the code defaults still use `qwen3-embedding:4b` in some places. If you want the 8B embedding run, always pass:

```powershell
--ollama-model "qwen3-embedding:8b"
```

If your local Ollama tag is different, replace `qwen3-embedding:8b` with the exact model name shown by `ollama list`.

## Folder Map

Run all commands from the repository root:

```text
VFXsearch/
```

Main folders:

```text
Unity CLI/
  VFXData/
    MultiK/          input K JSON, one file per kept prefab
    Frames/          original PNG frame folders
    Frames_JPG/      converted JPG frame folders, optional

Search BE/
  main.py            main entry point
  benchmark/
    run_benchmark.py main benchmark implementation
  benchmark_artifacts/
    ...              generated databases, cases, checkpoints, reports
```

Recommended output folder for this specific local 12B + Qwen 8B workflow:

```text
Search BE/benchmark_artifacts/local_ollama_12b_qwen8b/
```

## Model Check

Start Ollama if it is not already running:

```powershell
ollama serve
```

In another terminal:

```powershell
ollama list
ollama show gemma4:12b
ollama show qwen3-embedding:8b
```

If a model is missing:

```powershell
ollama pull gemma4:12b
ollama pull qwen3-embedding:8b
```

If your installed embedding model has another name, use that exact name in `--ollama-model`.

## Python Environment

Use the repo virtual environment when available:

```powershell
.\.venv\Scripts\python.exe "Search BE/main.py" benchmark --help
```

If `.venv` does not exist yet, create/install it using the current project setup before running the benchmark.

## Input Requirements

For the cleaned 999-effect dataset:

```text
Unity CLI/VFXData/MultiK/
Unity CLI/VFXData/Frames/
```

Expected count:

```powershell
(Get-ChildItem "Unity CLI/VFXData/MultiK" -File -Filter *.json | Measure-Object).Count
```

Expected result:

```text
999
```

For JPG comparison or JPG-based VLM generation:

```text
Unity CLI/VFXData/Frames_JPG/
```

## Fast Smoke Test

Run this first. It proves that Ollama, Gemma vision, Qwen embedding, paths, and output writing all work without committing to a multi-day run.

```powershell
.\.venv\Scripts\python.exe "Search BE/main.py" benchmark `
  --semantic-source local `
  --artifact-dir "Search BE/benchmark_artifacts/local_ollama_12b_qwen8b" `
  --name "smoke_gemma12b_qwen8b" `
  --database-path "Search BE/benchmark_artifacts/local_ollama_12b_qwen8b/database.smoke.gemma12b.qwen8b.generated.json" `
  --multik-dir "Unity CLI/VFXData/MultiK" `
  --frames-dir "Unity CLI/VFXData/Frames" `
  --vision-model "gemma4:12b" `
  --ollama-model "qwen3-embedding:8b" `
  --ollama-url "http://127.0.0.1:11434" `
  --vision-timeout-seconds 1800 `
  --embedding-timeout-seconds 1800 `
  --embedding-batch-size 2 `
  --prompt-levels "simple,medium,complex" `
  --k-levels "tags,core,full" `
  --fusion-weights "0.7,0.3;0.5,0.5;0.3,0.7" `
  --top-k 5 `
  --repeats 1 `
  --max-effects 5 `
  --force-cases `
  --force-benchmark `
  --progress-every 10
```

Expected output folder shape:

```text
Search BE/benchmark_artifacts/local_ollama_12b_qwen8b/
  2026...__smoke_gemma12b_qwen8b__semantic-local__vision-gemma4_12b__embed-qwen3-embedding_8b__s3-k3__top5__s100-s70k30-s50k50-s30k70-k100__n5/
```

## Build Database Only

Use this when you want to generate/reuse:

- `S.description` with `gemma4:12b`
- Qwen 8B embeddings
- prompt/K cases

but you do not want to run the search benchmark rows yet.

```powershell
.\.venv\Scripts\python.exe "Search BE/main.py" benchmark `
  --semantic-source local `
  --artifact-dir "Search BE/benchmark_artifacts/local_ollama_12b_qwen8b" `
  --name "clean999_gemma12b_qwen8b" `
  --database-path "Search BE/benchmark_artifacts/local_ollama_12b_qwen8b/database.clean999.gemma12b.qwen8b.generated.json" `
  --multik-dir "Unity CLI/VFXData/MultiK" `
  --frames-dir "Unity CLI/VFXData/Frames" `
  --vision-model "gemma4:12b" `
  --ollama-model "qwen3-embedding:8b" `
  --ollama-url "http://127.0.0.1:11434" `
  --vision-timeout-seconds 1800 `
  --embedding-timeout-seconds 1800 `
  --embedding-batch-size 2 `
  --prompt-levels "simple,medium,complex" `
  --k-levels "tags,core,full" `
  --fusion-weights "0.7,0.3;0.5,0.5;0.3,0.7" `
  --top-k 5 `
  --repeats 1 `
  --skip-benchmark `
  --progress-every 25
```

For 999 effects, the local `gemma4:12b` vision stage can take many hours or days. The stage is resumable by reusing the same run folder and leaving off `--force-database`.

## Full Benchmark

Run the full benchmark from cleaned `MultiK` and original PNG frames:

```powershell
.\.venv\Scripts\python.exe "Search BE/main.py" benchmark `
  --semantic-source local `
  --artifact-dir "Search BE/benchmark_artifacts/local_ollama_12b_qwen8b" `
  --name "clean999_gemma12b_qwen8b" `
  --database-path "Search BE/benchmark_artifacts/local_ollama_12b_qwen8b/database.clean999.gemma12b.qwen8b.generated.json" `
  --multik-dir "Unity CLI/VFXData/MultiK" `
  --frames-dir "Unity CLI/VFXData/Frames" `
  --vision-model "gemma4:12b" `
  --ollama-model "qwen3-embedding:8b" `
  --ollama-url "http://127.0.0.1:11434" `
  --vision-timeout-seconds 1800 `
  --embedding-timeout-seconds 1800 `
  --embedding-batch-size 2 `
  --prompt-levels "simple,medium,complex" `
  --k-levels "tags,core,full" `
  --fusion-weights "0.7,0.3;0.5,0.5;0.3,0.7" `
  --top-k 5 `
  --repeats 1 `
  --progress-every 25
```

This creates five weight settings:

```text
s_only  = wS 1.0, wK 0.0
s+k     = wS 0.7, wK 0.3
s+k     = wS 0.5, wK 0.5
s+k     = wS 0.3, wK 0.7
k_only  = wS 0.0, wK 1.0
```

With 999 effects, 3 prompt levels, 3 K levels, 5 weight settings, and 1 repeat:

```text
999 effects * 3 S prompt levels * 3 K menu levels * 5 weights = 44,955 search rows
```

If `--repeats 20`, this becomes:

```text
899,100 search rows
```

So start with `--repeats 1` unless you really want a long run.

## Use JPG Frames Instead Of PNG Frames

If `Frames_JPG` already exists:

```powershell
.\.venv\Scripts\python.exe "Search BE/main.py" benchmark `
  --semantic-source local `
  --artifact-dir "Search BE/benchmark_artifacts/local_ollama_12b_qwen8b_jpg" `
  --name "clean999_gemma12b_qwen8b_jpg" `
  --database-path "Search BE/benchmark_artifacts/local_ollama_12b_qwen8b_jpg/database.clean999.gemma12b.qwen8b.jpg.generated.json" `
  --multik-dir "Unity CLI/VFXData/MultiK" `
  --frames-dir "Unity CLI/VFXData/Frames_JPG" `
  --vision-model "gemma4:12b" `
  --ollama-model "qwen3-embedding:8b" `
  --ollama-url "http://127.0.0.1:11434" `
  --vision-timeout-seconds 1800 `
  --embedding-timeout-seconds 1800 `
  --embedding-batch-size 2 `
  --prompt-levels "simple,medium,complex" `
  --k-levels "tags,core,full" `
  --fusion-weights "0.7,0.3;0.5,0.5;0.3,0.7" `
  --top-k 5 `
  --repeats 1 `
  --progress-every 25
```

## PNG vs JPG Wrapper

There is also a wrapper script:

```text
Search BE/benchmark/run_png_vs_jpg_after_conversion.ps1
```

This script runs PNG first, then JPG, and writes a wrapper progress file.

Example:

```powershell
& "Search BE/benchmark/run_png_vs_jpg_after_conversion.ps1" `
  -RunStamp "20260613_011838" `
  -VisionModel "gemma4:12b" `
  -EmbeddingModel "qwen3-embedding:8b" `
  -OllamaUrl "http://127.0.0.1:11434" `
  -VisionTimeoutSeconds 1800 `
  -EmbeddingTimeoutSeconds 1800 `
  -ProgressEvery 25
```

Wrapper folders:

```text
Search BE/benchmark_artifacts/png_vs_jpg_local/
  logs_<RunStamp>/
    png_vs_jpg_after_conversion_progress.json
    png.stdout.log
    png.stderr.log
    jpg.stdout.log
    jpg.stderr.log
  <RunStamp>_png/
  <RunStamp>_jpg/
```

Use the same `-RunStamp` to resume the same PNG/JPG run.

## Output Files Inside A Run Folder

Each benchmark run folder uses this stage naming:

```text
00_run_manifest.json
01_source_database.<vision-model>.json
01_source_database_per_effect/
01_source_contact_sheets/
02_prompt_k_cases.s3_k3.json
03_qwen_database.<embedding-model>.json
03_qwen_database_embeddings.checkpoint.jsonl
04_benchmark_raw.json
04_benchmark_rows.jsonl
04_benchmark_progress.json
04_query_embeddings.checkpoint.jsonl
05_benchmark_report.md
06_k_menu_options.json
07_pipeline_timing.json
```

For `gemma4:12b` and `qwen3-embedding:8b`, expect names like:

```text
01_source_database.gemma4_12b.json
03_qwen_database.qwen3-embedding_8b.json
```

## Resume A Run

The safest resume command is the original full command plus `--run-dir`.

Example:

```powershell
.\.venv\Scripts\python.exe "Search BE/main.py" benchmark `
  --run-dir "Search BE/benchmark_artifacts/local_ollama_12b_qwen8b/<existing-run-folder>" `
  --semantic-source local `
  --artifact-dir "Search BE/benchmark_artifacts/local_ollama_12b_qwen8b" `
  --name "clean999_gemma12b_qwen8b" `
  --database-path "Search BE/benchmark_artifacts/local_ollama_12b_qwen8b/database.clean999.gemma12b.qwen8b.generated.json" `
  --multik-dir "Unity CLI/VFXData/MultiK" `
  --frames-dir "Unity CLI/VFXData/Frames" `
  --vision-model "gemma4:12b" `
  --ollama-model "qwen3-embedding:8b" `
  --ollama-url "http://127.0.0.1:11434" `
  --vision-timeout-seconds 1800 `
  --embedding-timeout-seconds 1800 `
  --embedding-batch-size 2 `
  --prompt-levels "simple,medium,complex" `
  --k-levels "tags,core,full" `
  --fusion-weights "0.7,0.3;0.5,0.5;0.3,0.7" `
  --top-k 5 `
  --repeats 1 `
  --progress-every 25
```

Do not pass `--force-database` unless you want to regenerate all Gemma descriptions.

Do not pass `--reembed-qwen` unless you want to regenerate all Qwen document embeddings.

Do not pass `--force-benchmark` unless you want to restart benchmark row generation.

## Check Progress

Database generation progress:

```powershell
(Get-ChildItem "Search BE/benchmark_artifacts/local_ollama_12b_qwen8b/<run-folder>/01_source_database_per_effect" -File -Filter *.json | Measure-Object).Count
```

Latest generated effect:

```powershell
Get-ChildItem "Search BE/benchmark_artifacts/local_ollama_12b_qwen8b/<run-folder>/01_source_database_per_effect" -File -Filter *.json |
  Sort-Object LastWriteTime -Descending |
  Select-Object -First 5 Name,Length,LastWriteTime
```

Benchmark row progress:

```powershell
Get-Content -Raw "Search BE/benchmark_artifacts/local_ollama_12b_qwen8b/<run-folder>/04_benchmark_progress.json"
```

Recent completed rows:

```powershell
Get-Content "Search BE/benchmark_artifacts/local_ollama_12b_qwen8b/<run-folder>/04_benchmark_rows.jsonl" -Tail 5
```

Wrapper progress for PNG/JPG script:

```powershell
Get-Content -Raw "Search BE/benchmark_artifacts/png_vs_jpg_local/logs_<RunStamp>/png_vs_jpg_after_conversion_progress.json"
```

## Pause Safely

If running in a terminal, press:

```text
Ctrl+C
```

The run can resume because checkpoints are written to:

```text
01_source_database_per_effect/
03_qwen_database_embeddings.checkpoint.jsonl
04_query_embeddings.checkpoint.jsonl
04_benchmark_rows.jsonl
04_benchmark_progress.json
```

If running in the background, stop only the wrapper and benchmark Python processes for that run. Do not delete the run folder.

## Search With The 8B Database

The `search` command default database path still points at a 4B-style filename. For Qwen 8B, always pass the database path explicitly:

```powershell
.\.venv\Scripts\python.exe "Search BE/main.py" search `
  --database-path "Search BE/benchmark_artifacts/local_ollama_12b_qwen8b/<run-folder>/03_qwen_database.qwen3-embedding_8b.json" `
  --query-text "blue lightning strike burst" `
  --w-s 1.0 `
  --w-k 0.0 `
  --top-k 5
```

K-only search needs a K-menu JSON file:

```powershell
.\.venv\Scripts\python.exe "Search BE/main.py" search `
  --database-path "Search BE/benchmark_artifacts/local_ollama_12b_qwen8b/<run-folder>/03_qwen_database.qwen3-embedding_8b.json" `
  --query-k-menu-file "my_query_k_menu.json" `
  --w-s 0.0 `
  --w-k 1.0 `
  --top-k 5
```

S+K search:

```powershell
.\.venv\Scripts\python.exe "Search BE/main.py" search `
  --database-path "Search BE/benchmark_artifacts/local_ollama_12b_qwen8b/<run-folder>/03_qwen_database.qwen3-embedding_8b.json" `
  --query-text "large purple portal opening with arcane glow" `
  --query-k-menu-file "my_query_k_menu.json" `
  --w-s 0.7 `
  --w-k 0.3 `
  --top-k 5
```

## Run Backend Server For Unity Search CLI

Use the Qwen 8B database explicitly:

```powershell
.\.venv\Scripts\python.exe "Search BE/main.py" serve `
  --host "127.0.0.1" `
  --port 8008 `
  --database-path "Search BE/benchmark_artifacts/local_ollama_12b_qwen8b/<run-folder>/03_qwen_database.qwen3-embedding_8b.json"
```

For LAN testing:

```powershell
.\.venv\Scripts\python.exe "Search BE/main.py" serve `
  --host "0.0.0.0" `
  --port 8008 `
  --database-path "Search BE/benchmark_artifacts/local_ollama_12b_qwen8b/<run-folder>/03_qwen_database.qwen3-embedding_8b.json"
```

## Common Problems

### It uses Qwen 4B instead of Qwen 8B

You forgot:

```powershell
--ollama-model "qwen3-embedding:8b"
```

Check the run manifest:

```powershell
Get-Content -Raw "<run-folder>/00_run_manifest.json"
```

Look for:

```json
"embedding_model": "qwen3-embedding:8b"
```

### It restarts Gemma description generation from scratch

You probably used a new run folder or passed `--force-database`.

Resume using the same `--run-dir` and avoid `--force-database`.

### It rebuilds Qwen embeddings

You probably changed the embedding model or passed `--reembed-qwen`.

Changing from 4B to 8B must rebuild embeddings because vector dimensions/model behavior differ.

### The benchmark is huge

Full default size:

```text
999 effects * 3 prompt levels * 3 K levels * 5 weights * repeats
```

Use `--max-effects 5` for smoke tests and `--repeats 1` for first full runs.

### Ollama timeout

Use longer timeouts:

```powershell
--vision-timeout-seconds 1800 `
--embedding-timeout-seconds 1800
```

If Qwen 8B is memory-heavy, reduce batch size:

```powershell
--embedding-batch-size 1
```

