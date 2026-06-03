# Benchmark Run Guide

This folder contains the benchmark scripts for comparing VFX retrieval modes:

- `S only`: semantic text embedding search from the query text.
- `K only`: menu/tag/kinematic metadata search from structured K fields.
- `S + K`: fused search with configurable semantic and K weights.

The current full prompt/K benchmark uses:

- Clean dataset: `Search BE/benchmark_artifacts/temp_multik_clean`
- VFX frames: `Unity CLI/VFXData/Frames`
- Generated S database: `database.<dataset>.<model>.generated.json`
- Prompt/K test cases: `prompt_k_cases_<dataset>.<model>.s3_k3.json`
- Benchmark weights: `1/0`, `0/1`, `7/3`, `5/5`, `3/7`

## Requirements

Run commands from the repository root:

```powershell
cd "D:\F1\VFXsearch"
```

Install Python dependencies already used by the project, then make sure these are available:

- Python 3.10 or newer.
- Ollama, when using `qwen3-embedding:4b`.
- `Search BE/.env` with `GOOGLE_API_KEY=...`, when using Google AI Studio models.
- Unity frame captures under `Unity CLI/VFXData/Frames`.
- Multi-K JSON data under `Search BE/benchmark_artifacts/temp_multik_clean`.

Do not print or commit the real `.env` file.

## Full Sweep

The sweep script can generate S descriptions, build prompt/K cases, and run multiple embedding benchmarks.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "Search BE/benchmark/run_prompt_k_model_sweep.ps1"
```

Useful filters:

```powershell
# Run only one S-generation profile.
powershell -NoProfile -ExecutionPolicy Bypass -File "Search BE/benchmark/run_prompt_k_model_sweep.ps1" -OnlyProfile cloud_gemma4_31b

# Run only one embedding mode.
powershell -NoProfile -ExecutionPolicy Bypass -File "Search BE/benchmark/run_prompt_k_model_sweep.ps1" -OnlyEmbedding qwen

# Skip S generation if the database already exists.
powershell -NoProfile -ExecutionPolicy Bypass -File "Search BE/benchmark/run_prompt_k_model_sweep.ps1" -SkipConvert
```

Available S-generation profiles in the script:

- `cloud_gemma4_31b`
- `cloud_gemma4_26b`
- `cloud_gemini35_flash`
- `cloud_gemini31_pro`
- `local_gemma4_e4b`

Available embedding modes:

- `normal`: the existing local semantic embedding path.
- `qwen`: Ollama `qwen3-embedding:4b`.
- `google001`: Google `gemini-embedding-001`.

The Google S-generation profiles use a 15 request/minute rate limit.

## Restart From Existing Qwen Database

If the Qwen embedded database already exists, restart only the benchmark and skip database embedding:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "Search BE/benchmark/run_qwen_clean1004_chunked.ps1"
```

This uses:

```text
Search BE/benchmark_artifacts/database.clean1004.cloud_gemma4_31b.qwen3_embedding_4b.generated.json
```

and writes:

```text
Search BE/benchmark_artifacts/benchmark_prompt_k_clean1004.cloud_gemma4_31b.qwen.s3_k3.report.md
Search BE/benchmark_artifacts/benchmark_prompt_k_clean1004.cloud_gemma4_31b.qwen.s3_k3.raw.json
Search BE/benchmark_artifacts/k_menu_options_clean1004.cloud_gemma4_31b.qwen.json
```

## Watch Progress

The benchmark now writes sidecar progress files while it runs.

Progress snapshot:

```powershell
Get-Content "Search BE/benchmark_artifacts/benchmark_prompt_k_clean1004.cloud_gemma4_31b.qwen.s3_k3.raw.json.progress.json"
```

Recent completed result rows:

```powershell
Get-Content "Search BE/benchmark_artifacts/benchmark_prompt_k_clean1004.cloud_gemma4_31b.qwen.s3_k3.raw.json.rows.jsonl" -Tail 5
```

Check active benchmark processes:

```powershell
Get-CimInstance Win32_Process |
  Where-Object { $_.CommandLine -match "benchmark_k_menu.py|run_qwen_clean1004_chunked.ps1|run_prompt_k_model_sweep.ps1" } |
  Select-Object ProcessId,ParentProcessId,CommandLine |
  Format-List
```

Check benchmark logs:

```powershell
Get-ChildItem "Search BE/benchmark_artifacts/prompt_k_sweep_logs"
Get-Content "Search BE/benchmark_artifacts/prompt_k_sweep_logs/benchmark.clean1004.cloud_gemma4_31b.qwen.chunked.stdout.log" -Tail 80
Get-Content "Search BE/benchmark_artifacts/prompt_k_sweep_logs/benchmark.clean1004.cloud_gemma4_31b.qwen.chunked.stderr.log" -Tail 80
```

## Direct Benchmark Command

Use this when you want full control without the wrapper scripts:

```powershell
python "Search BE/benchmark/benchmark_k_menu.py" `
  --database-path "Search BE/benchmark_artifacts/database.clean1004.cloud_gemma4_31b.qwen3_embedding_4b.generated.json" `
  --suite-mode full `
  --query-source user-file `
  --user-query-file "Search BE/benchmark_artifacts/prompt_k_cases_clean1004.cloud_gemma4_31b.s3_k3.json" `
  --menu-source user-file `
  --fusion-weights "0.7,0.3;0.5,0.5;0.3,0.7" `
  --output-report "Search BE/benchmark_artifacts/benchmark_prompt_k_clean1004.cloud_gemma4_31b.qwen.s3_k3.report.md" `
  --output-raw "Search BE/benchmark_artifacts/benchmark_prompt_k_clean1004.cloud_gemma4_31b.qwen.s3_k3.raw.json" `
  --output-menu-options "Search BE/benchmark_artifacts/k_menu_options_clean1004.cloud_gemma4_31b.qwen.json" `
  --embedding-mode ollama-qwen3-4b `
  --progress-every 10
```

## Main Files

- `benchmark_k_menu.py`: runs S-only, K-only, and S+K benchmark modes.
- `build_prompt_k_cases.py`: builds query cases with simple, medium, and complex S prompts plus tags, core, and full K menus.
- `run_prompt_k_model_sweep.ps1`: end-to-end sweep across S-generation and embedding models.
- `run_qwen_clean1004_chunked.ps1`: restart Qwen benchmark from the already-built Qwen embedded database.
- `summarize_prompt_k_benchmarks.py`: combines benchmark results into summary tables.

## Output Meaning

Key metrics:

- `strict_hit@1`: target prefab is ranked first.
- `strict_hit@3`: target prefab appears in the top 3.
- `strict_mrr@5`: reciprocal rank of the target within top 5.
- `relaxed_hit@1` and `relaxed_hit@3`: same idea, but allows relaxed target matches.
- `avg_top1_score`: score converted from top-1 distance.

Expected interpretation:

- High `S only` means semantic descriptions are enough to retrieve the correct VFX.
- High `K only` means the K menu/tags/kinematic fields are discriminative.
- Strong `S + K` means semantic text and structured K data complement each other.

