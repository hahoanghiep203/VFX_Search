# Local Baseline Benchmark

The active benchmark path is intentionally narrow:

- Vision description model: local Ollama `gemma4:12b`
- Semantic embedding model: local Ollama `qwen3-embedding:4b`
- Retrieval modes: `S only`, `K only`, and `S + K`
- Fusion weights: `1.0/0.0`, `0.7/0.3`, `0.5/0.5`, `0.3/0.7`, `0.0/1.0`
- Top-k: `5`

This follows the report pipeline:

```text
Unity MultiK + Frames -> Gemma S.description -> Qwen S.embedding
K JSON -> K-menu cases -> dS/dK weighted fusion -> top-k metrics
```

Run from the repository root.

## Reuse An Existing Stage2 Database

Use this when `S.description` records already exist:

```powershell
python "Search BE/main.py" benchmark `
  --database-path "Search BE/benchmark_artifacts/database.local_gemma4_12b.generated.json" `
  --name local_gemma4_12b
```

Each invocation creates a new detail-named run folder under `Search BE/benchmark_artifacts/`.
The folder name includes the timestamp, run name, semantic source, vision model, embedding model, case levels, top-k, and weights.

Example:

```text
Search BE/benchmark_artifacts/
  20260612_143012__local_gemma4_12b__semantic-existing__vision-gemma4_12b__embed-qwen3-embedding_4b__s3-k3__top5__s100-s70k30-s50k50-s30k70-k100/
```

Inside the folder, files are named by pipeline stage:

```text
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

Use `--run-dir <folder>` to resume a specific benchmark folder.

## Build The Local Gemma Database First

Use this when starting from cleaned MultiK and frame captures:

```powershell
python "Search BE/main.py" benchmark `
  --semantic-source local `
  --database-path "Search BE/benchmark_artifacts/database.local_gemma4_12b.generated.json" `
  --multik-dir "Search BE/benchmark_artifacts/temp_multik_clean" `
  --frames-dir "Unity CLI/VFXData/Frames" `
  --vision-model "gemma4:12b" `
  --name local_gemma4_12b
```

For a quick smoke test:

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

## Checkpoints

Long local runs are resumable by default.

```text
*.embeddings.jsonl          Qwen document embedding checkpoint
*.query_embeddings.jsonl    Qwen query embedding checkpoint
*.rows.jsonl                completed benchmark rows
*.progress.json             current progress and ETA
```

To restart row generation from scratch, pass:

```powershell
--force-benchmark
```

To resume an existing run folder:

```powershell
python "Search BE/main.py" benchmark `
  --run-dir "Search BE/benchmark_artifacts/<run-folder>"
```

To force Qwen document re-embedding, pass:

```powershell
--reembed-qwen
```

To force Gemma `S.description` regeneration, pass:

```powershell
--semantic-source local --force-database
```

## Progress

```powershell
Get-Content "Search BE/benchmark_artifacts/<raw>.progress.json"
Get-Content "Search BE/benchmark_artifacts/<raw>.rows.jsonl" -Tail 5
```

## Outputs

The report table contains the core metrics used by `Note/Research Paper/04_experiments.md`:

- `Strict@1`
- `Strict@3`
- `Strict MRR@5`
- average top-1 score
- average search latency
