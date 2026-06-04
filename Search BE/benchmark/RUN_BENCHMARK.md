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

## One-Command Runner

Use this first. It builds prompt/K cases if they do not exist, runs the selected embedding benchmarks, writes progress files while running, and writes a combined summary report.

Run from the repository root:

```powershell
python "Search BE/main.py" benchmark `
  --database-path "Search BE/benchmark_artifacts/database.clean1004.cloud_gemma4_31b.generated.json" `
  --name clean1004.cloud_gemma4_31b `
  --embeddings normal,qwen
```

## Consensus Clean Dataset

Use this when cleanup is repeated multiple times per model and you want a stable final benchmark subset. The intended workflow is:

1. Run data/image cleanup 3 times for each model or review setting.
2. Save each run in a separate audit folder.
3. Merge all audit folders by consensus ranking.
4. Copy the best `967` VFX JSON files into a fixed clean folder.

Example folder layout:

```text
Unity CLI/VFXData/CleanupAudit/local_gemma4_31b_run1/
Unity CLI/VFXData/CleanupAudit/local_gemma4_31b_run2/
Unity CLI/VFXData/CleanupAudit/local_gemma4_31b_run3/
Unity CLI/VFXData/CleanupAudit/cloud_gemma4_31b_run1/
Unity CLI/VFXData/CleanupAudit/cloud_gemma4_31b_run2/
Unity CLI/VFXData/CleanupAudit/cloud_gemma4_31b_run3/
```

Each folder should contain:

```text
vfxdata_cleanup_report.json
vfx_image_audit_report.json
vfx_vlm_quality_audit_report.json
```

Run the rule-based data/image audit first:

```powershell
python "Search BE/benchmark/analyze_vfxdata_cleanup.py" `
  --vfxdata "Unity CLI/VFXData" `
  --output "Unity CLI/VFXData/CleanupAudit/gemma4_31b_run1"

python "Search BE/benchmark/analyze_vfx_images.py" `
  --vfxdata "Unity CLI/VFXData" `
  --output "Unity CLI/VFXData/CleanupAudit/gemma4_31b_run1" `
  --view 2 `
  --expected-frames 40 `
  --expected-views 8 `
  --decode-content
```

Then run the Gemma VLM quality audit. This sends contact sheets plus a MultiK metadata summary to local Ollama and writes progress every few effects, so it can be resumed:

```powershell
python "Search BE/benchmark/analyze_vfx_vlm_quality.py" `
  --multik "Unity CLI/VFXData/MultiK" `
  --frames-dir "Unity CLI/VFXData/Frames" `
  --output "Unity CLI/VFXData/CleanupAudit/gemma4_31b_run1" `
  --model "gemma4:31b-it-q4_K_M" `
  --timeout-seconds 3600 `
  --ollama-num-ctx 16384 `
  --resume `
  --progress-every 5
```

Repeat the three audit commands into `gemma4_31b_run2` and `gemma4_31b_run3`, or add other model folders. The consensus builder uses `qualityScore`, `keep/review/remove` status, and detailed reasons from all audit folders.

Build the final best-967 clean folder:

```powershell
python "Search BE/benchmark/build_consensus_clean_multik.py" `
  --multik "Unity CLI/VFXData/MultiK" `
  --audit-glob "Unity CLI/VFXData/CleanupAudit/*_run*" `
  --target-count 967 `
  --output "Search BE/benchmark_artifacts/temp_multik_consensus967" `
  --manifest "Search BE/benchmark_artifacts/temp_multik_consensus967_manifest.json" `
  --csv "Search BE/benchmark_artifacts/temp_multik_consensus967_ranking.csv" `
  --report "Search BE/benchmark_artifacts/temp_multik_consensus967_report.md"
```

The ranking favors effects that repeatedly pass as `keep`, penalizes `review_candidate`, and strongly penalizes hard failures such as invalid JSON, missing frames, empty frames, empty components, and no runtime signal. Use `temp_multik_consensus967` as the `--multik-dir` for database generation and benchmark runs.

For the current cloud Gemma 31B cleanup target, run three full VLM review passes and keep at least 1000 VFX:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "Search BE/benchmark/run_cloud31b_vlm_consensus_clean.ps1" `
  -Runs 3 `
  -TargetCount 1000 `
  -Model "gemma-4-31b-it" `
  -RateLimitPerMinute 15 `
  -TimeoutSeconds 900 `
  -MaxRetries 4 `
  -RetryBackoffSeconds 60 `
  -ProgressEvery 5
```

This writes:

```text
Unity CLI/VFXData/CleanupAudit/cloud_gemma4_31b_run1/
Unity CLI/VFXData/CleanupAudit/cloud_gemma4_31b_run2/
Unity CLI/VFXData/CleanupAudit/cloud_gemma4_31b_run3/
Search BE/benchmark_artifacts/temp_multik_cloud31b_consensus1000/
Search BE/benchmark_artifacts/temp_multik_cloud31b_consensus1000_manifest.json
Search BE/benchmark_artifacts/temp_multik_cloud31b_consensus1000_report.md
```

Use `Search BE/benchmark_artifacts/temp_multik_cloud31b_consensus1000` as the clean `--multik-dir` for the next database build.

By default, `--semantic-source existing` reuses `--database-path`. To generate a fresh S database before benchmarking, switch the semantic source to `local` or `cloud`.

Local Ollama semantic generation:

```powershell
python "Search BE/main.py" benchmark `
  --semantic-source local `
  --local-vision-model "gemma4:e4b" `
  --multik-dir "Search BE/benchmark_artifacts/temp_multik_clean" `
  --frames-dir "Unity CLI/VFXData/Frames" `
  --name clean1004.local_gemma4_e4b `
  --embeddings normal,qwen
```

Slow local models can need much longer HTTP timeouts. The one-command runner now defaults to 900 seconds for both vision and embedding calls; use 1800 seconds or more for large Ollama models:

```powershell
python "Search BE/main.py" benchmark `
  --semantic-source local `
  --local-vision-model "gemma4:26b-a4b-it-q4_K_M" `
  --multik-dir "Search BE/benchmark_artifacts/temp_multik_clean" `
  --frames-dir "Unity CLI/VFXData/Frames" `
  --name clean1004.local_gemma4_26b_long_timeout `
  --embeddings normal,qwen `
  --vision-timeout-seconds 1800 `
  --embedding-timeout-seconds 1800
```

Cloud Google AI Studio semantic generation:

```powershell
python "Search BE/main.py" benchmark `
  --semantic-source cloud `
  --cloud-vision-model "gemma-4-31b-it" `
  --multik-dir "Search BE/benchmark_artifacts/temp_multik_clean" `
  --frames-dir "Unity CLI/VFXData/Frames" `
  --name clean1004.cloud_gemma4_31b `
  --embeddings normal,qwen
```

Useful model switches:

```powershell
# Local larger Ollama model
python "Search BE/main.py" benchmark --semantic-source local --local-vision-model "gemma4:26b-a4b-it-q4_K_M" --name clean1004.local_gemma4_26b --embeddings normal,qwen

# Cloud smaller/faster model
python "Search BE/main.py" benchmark --semantic-source cloud --cloud-vision-model "gemma-4-26b-a4b-it" --name clean1004.cloud_gemma4_26b --embeddings normal,qwen
```

Default behavior:

- `--semantic-source existing` reuses an already generated Stage2 database.
- `--semantic-source local` builds S descriptions with Ollama.
- `--semantic-source cloud` builds S descriptions with Google AI Studio and defaults to 15 requests/minute.
- Builds `prompt_k_cases_<name>.s3_k3.json` from the database.
- Tests prompt levels `simple,medium,complex`.
- Tests K-menu levels `tags,core,full`.
- Runs five retrieval settings: S-only, K-only, S70/K30, S50/K50, S30/K70.
- Reuses existing cases, raw reports, and embedded databases unless forced.
- Writes `<raw>.progress.json` and `<raw>.rows.jsonl` during benchmark execution.
- Writes `benchmark_prompt_k_<name>.summary.md` after all selected embeddings finish.
- Writes `benchmark_prompt_k_<name>.pipeline_timing.json` with total pipeline time, database build/reuse time, case build/reuse time, benchmark time, average search time, and a best-effort Unity capture estimate.

Timing fields:

- `database_stage_seconds`: time spent creating or reusing the Stage2 database in this one-command run.
- `case_stage_seconds`: time spent creating or reusing prompt/K benchmark cases.
- `benchmark_stage_seconds`: total time spent inside selected embedding benchmarks.
- `total_pipeline_seconds`: total wall time for the one-command runner.
- `benchmark_timings.<embedding>.benchmark_wall_seconds`: total wall time for one embedding benchmark.
- `benchmark_timings.<embedding>.avg_search_seconds`: average time for one search call in that benchmark.
- `unity_record_estimate.total_simulation_duration_seconds`: sum of effect simulation durations found in MultiK files. This is a data-capture estimate, not exact Unity editor wall-clock time unless Unity writes an explicit timer.

Quick smoke test:

```powershell
python "Search BE/main.py" benchmark `
  --database-path "Search BE/benchmark_artifacts/database.clean1004.cloud_gemma4_31b.generated.json" `
  --name smoke_clean1004 `
  --max-effects 10 `
  --embeddings normal `
  --force-cases `
  --force-benchmark
```

Run only Qwen from an already embedded Qwen database:

```powershell
python "Search BE/main.py" benchmark `
  --database-path "Search BE/benchmark_artifacts/database.clean1004.cloud_gemma4_31b.generated.json" `
  --name clean1004.cloud_gemma4_31b `
  --embeddings qwen `
  --qwen-database-path "Search BE/benchmark_artifacts/database.clean1004.cloud_gemma4_31b.qwen3_embedding_4b.generated.json"
```

Force regeneration of Qwen embeddings:

```powershell
python "Search BE/main.py" benchmark `
  --database-path "Search BE/benchmark_artifacts/database.clean1004.cloud_gemma4_31b.generated.json" `
  --name clean1004.cloud_gemma4_31b `
  --embeddings qwen `
  --reembed-qwen `
  --force-benchmark
```

Force regeneration of the semantic S database:

```powershell
python "Search BE/main.py" benchmark `
  --semantic-source cloud `
  --cloud-vision-model "gemma-4-31b-it" `
  --name clean1004.cloud_gemma4_31b `
  --force-convert `
  --force-cases `
  --force-benchmark
```

Run Google embedding comparison:

```powershell
python "Search BE/main.py" benchmark `
  --database-path "Search BE/benchmark_artifacts/database.clean1004.cloud_gemma4_31b.generated.json" `
  --name clean1004.cloud_gemma4_31b `
  --embeddings normal,qwen,google001
```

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

## Full Model Sweep

Use this when you also want to regenerate semantic descriptions from multiple VLMs. It is heavier than the one-command benchmark runner because it can call local/cloud vision models and rebuild databases.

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

## Direct Low-Level Benchmark Command

Use this when you want full control without the one-command runner:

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

- `run_benchmark.py`: one-command benchmark orchestrator used by `python "Search BE/main.py" benchmark`.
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
