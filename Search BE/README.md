# VFX Search Backend

Backend tools for the report pipeline:

```text
Unity MultiK + Frames -> S.description -> S.embedding
K JSON -> K-menu query -> dS/dK fusion -> ranked VFX results
```

The current benchmark baseline is local-only:

- `gemma4:12b` through Ollama for visual semantic descriptions.
- `qwen3-embedding:4b` through Ollama for semantic embeddings.
- Explicit K-menu cases for kinematic search.

## Setup

From the repository root:

```powershell
pip install -r "Search BE/requirement.txt"
ollama pull gemma4:12b
ollama pull qwen3-embedding:4b
```

Optional `.env`:

```text
OLLAMA_URL=http://localhost:11434
OLLAMA_EMBED_MODEL=qwen3-embedding:4b
LLM_PROVIDER=ollama
LLM_MODEL=gemma4:12b
```

## Commands

Run from the repository root:

```powershell
python "Search BE/main.py" <command>
```

Active commands:

```text
convert        Build a Stage2 database from MultiK and Frames
clean-frames   Move no-VFX-like captured frames
benchmark      Run the local Gemma4:12B + Qwen3 baseline
serve          Start the HTTP search backend
search         Run one command-line search
```

## Benchmark

Reuse an existing Stage2 database:

```powershell
python "Search BE/main.py" benchmark `
  --database-path "Search BE/benchmark_artifacts/database.local_gemma4_12b.generated.json" `
  --name local_gemma4_12b
```

Build the local Gemma database first, then benchmark it:

```powershell
python "Search BE/main.py" benchmark `
  --semantic-source local `
  --database-path "Search BE/benchmark_artifacts/database.local_gemma4_12b.generated.json" `
  --multik-dir "Search BE/benchmark_artifacts/temp_multik_clean" `
  --frames-dir "Unity CLI/VFXData/Frames" `
  --vision-model "gemma4:12b" `
  --name local_gemma4_12b
```

Smoke test:

```powershell
python "Search BE/main.py" benchmark `
  --semantic-source local `
  --database-path "Search BE/benchmark_artifacts/database.smoke.local_gemma4_12b.generated.json" `
  --multik-dir "Search BE/benchmark_artifacts/temp_multik_clean" `
  --frames-dir "Unity CLI/VFXData/Frames" `
  --name smoke_local_gemma4_12b `
  --max-effects 5 `
  --force-cases `
  --force-benchmark
```

The benchmark writes resumable checkpoints:

```text
Search BE/benchmark_artifacts/
  <timestamp>__<benchmark-detail>/
    00_run_manifest.json
    01_source_database.<vision-model>.json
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

Resume a specific run folder:

```powershell
python "Search BE/main.py" benchmark `
  --run-dir "Search BE/benchmark_artifacts/<run-folder>"
```

## Search

```powershell
python "Search BE/main.py" search `
  --database-path "Search BE/benchmark_artifacts/database.local_gemma4_12b.qwen3_embedding_4b.generated.json" `
  --query-text "fast blue lightning beam" `
  --w-s 0.3 `
  --w-k 0.7 `
  --top-k 5
```

Use an explicit K-menu JSON:

```powershell
python "Search BE/main.py" search `
  --database-path "Search BE/benchmark_artifacts/database.local_gemma4_12b.qwen3_embedding_4b.generated.json" `
  --query-k-menu-file my_k_menu.json `
  --w-s 0.0 `
  --w-k 1.0
```

## HTTP Server

```powershell
python "Search BE/main.py" serve `
  --host 127.0.0.1 `
  --port 8008 `
  --database-path "Search BE/benchmark_artifacts/database.local_gemma4_12b.qwen3_embedding_4b.generated.json"
```

Health check:

```powershell
Invoke-RestMethod http://127.0.0.1:8008/health
```

K-menu choices:

```powershell
Invoke-RestMethod http://127.0.0.1:8008/k-menu-options
```
