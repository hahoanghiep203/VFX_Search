# VFX Search Backend

Search engine for Unity VFX effects. Loads MultiK capture data, translates text queries via LLM, and ranks results using dual semantic + kinematic distance.

## Setup

From the repository root:

```powershell
cd "D:\F1\VFXsearch"
pip install -r "Search BE/requirement.txt"
```

Create `.env` with your API key:

```text
GOOGLE_API_KEY=your_key_here
LLM_PROVIDER=google_ai_studio
LLM_MODEL=gemma-4-31b-it
```

## Commands

Recommended: run commands from the repository root so paths match the benchmark scripts.

```powershell
cd "D:\F1\VFXsearch"
```

Use:

```powershell
python "Search BE/main.py" <command>
```

---

## Start From Only `Unity CLI/VFXData`

Use this when you only have:

```text
Unity CLI/VFXData/MultiK/
Unity CLI/VFXData/Frames/
```

### 1. Audit / Clean Data

Scan MultiK and frame folders for missing, empty, mismatched, or unclear data:

```powershell
python "Search BE/benchmark/analyze_vfxdata_cleanup.py" `
  --multik-dir "Unity CLI/VFXData/MultiK" `
  --frames-dir "Unity CLI/VFXData/Frames" `
  --output-dir "Unity CLI/VFXData/CleanupAudit"
```

Create a temporary cleaned MultiK folder for benchmark/database generation:

```powershell
python "Search BE/benchmark/build_temp_clean_multik.py" `
  --source-dir "Unity CLI/VFXData/MultiK" `
  --audit-report "Unity CLI/VFXData/CleanupAudit/vfxdata_cleanup_report.json" `
  --output-dir "Search BE/benchmark_artifacts/temp_multik_clean"
```

### 2. Create Database + Run Benchmark With Local Ollama

This generates semantic descriptions with a local Ollama vision model, creates the searchable database, builds prompt/K cases, runs S-only/K-only/S+K benchmarks, and writes reports.

```powershell
python "Search BE/main.py" benchmark `
  --semantic-source local `
  --local-vision-model "gemma4:e4b" `
  --multik-dir "Search BE/benchmark_artifacts/temp_multik_clean" `
  --frames-dir "Unity CLI/VFXData/Frames" `
  --name clean.local_gemma4_e4b `
  --embeddings normal,qwen
```

Use the larger local model if available:

```powershell
python "Search BE/main.py" benchmark `
  --semantic-source local `
  --local-vision-model "gemma4:26b-a4b-it-q4_K_M" `
  --multik-dir "Search BE/benchmark_artifacts/temp_multik_clean" `
  --frames-dir "Unity CLI/VFXData/Frames" `
  --name clean.local_gemma4_26b `
  --embeddings normal,qwen
```

For slow local Ollama runs, increase both the vision and embedding timeouts:

```powershell
python "Search BE/main.py" benchmark `
  --semantic-source local `
  --local-vision-model "gemma4:26b-a4b-it-q4_K_M" `
  --multik-dir "Search BE/benchmark_artifacts/temp_multik_clean" `
  --frames-dir "Unity CLI/VFXData/Frames" `
  --name clean.local_gemma4_26b_long_timeout `
  --embeddings normal,qwen `
  --vision-timeout-seconds 1800 `
  --embedding-timeout-seconds 1800
```

### 3. Or Create Database + Run Benchmark With Cloud Gemma

Requires `Search BE/.env` with `GOOGLE_API_KEY=...`.

```powershell
python "Search BE/main.py" benchmark `
  --semantic-source cloud `
  --cloud-vision-model "gemma-4-31b-it" `
  --multik-dir "Search BE/benchmark_artifacts/temp_multik_clean" `
  --frames-dir "Unity CLI/VFXData/Frames" `
  --name clean.cloud_gemma4_31b `
  --embeddings normal,qwen
```

Cloud generation defaults to 15 requests/minute. Change it if your quota allows:

```powershell
--cloud-rate-limit-per-minute 30
```

### 4. Watch Benchmark Progress

Find the newest progress files:

```powershell
Get-ChildItem "Search BE/benchmark_artifacts" -Filter "*.progress.json" |
  Sort-Object LastWriteTime -Descending |
  Select-Object -First 5
```

Read one progress file:

```powershell
Get-Content "Search BE/benchmark_artifacts/<raw-file>.progress.json"
```

Read recent completed rows:

```powershell
Get-Content "Search BE/benchmark_artifacts/<raw-file>.rows.jsonl" -Tail 5
```

### 5. Analyze Results

Main outputs are written under:

```text
Search BE/benchmark_artifacts/
```

Look for:

```text
benchmark_prompt_k_<name>.summary.md
benchmark_prompt_k_<name>.pipeline_timing.json
benchmark_prompt_k_<name>.normal.s3_k3.report.md
benchmark_prompt_k_<name>.qwen.s3_k3.report.md
benchmark_prompt_k_<name>.normal.s3_k3.raw.json
benchmark_prompt_k_<name>.qwen.s3_k3.raw.json
```

The summary compares:

- S-only text retrieval.
- K-only menu/tag/kinematic retrieval.
- S+K fusion at S70/K30, S50/K50, and S30/K70.
- Normal embedding vs Qwen embedding when `--embeddings normal,qwen` is used.

Timing output:

- `<raw>.raw.json` contains `timing.benchmark_wall_seconds`, `timing.total_search_seconds`, `timing.avg_search_seconds`, and `timing.search_run_count` for one embedding benchmark.
- `benchmark_prompt_k_<name>.pipeline_timing.json` contains the total one-command pipeline time, database build/reuse stage time, case build/reuse stage time, benchmark stage time, combined average search time, and a best-effort Unity record estimate from MultiK metadata.
- `unity_record_estimate.total_simulation_duration_seconds` is the sum of simulated effect durations recorded in MultiK. It is not exact Unity editor wall-clock time unless the Unity capture script also writes a wall-clock timer.

Check timing after a run:

```powershell
Get-Content "Search BE/benchmark_artifacts/benchmark_prompt_k_<name>.pipeline_timing.json"
```

---

### Search

```bash
# Text query (uses LLM to translate to kinematic params)
python "Search BE/main.py" search --query-text "fire explosion" --database-path "Search BE/benchmark_artifacts/database.clean.cloud_gemma4_31b.generated.json"

# Adjust weights (semantic vs kinematic)
python "Search BE/main.py" search --query-text "blue shield" --w-s 0.3 --w-k 0.7 --top-k 5

# With explicit K query from JSON file
python "Search BE/main.py" search --query-k-file my_query.json --database-path "Search BE/benchmark_artifacts/database.clean.cloud_gemma4_31b.generated.json"

# Save results to JSON
python "Search BE/main.py" search --query-text "lightning" --output-json results.json
```

### HTTP Server

Run this backend when Unity CLI or another UI needs to call search over HTTP.

```bash
# Start server (default port 8008)
python "Search BE/main.py" serve --host 127.0.0.1 --port 8008 --database-path "Search BE/benchmark_artifacts/database.clean.cloud_gemma4_31b.generated.json"
```

For another machine or Unity process on the network, bind to all interfaces:

```powershell
python "Search BE/main.py" serve `
  --host 0.0.0.0 `
  --port 8008 `
  --database-path "Search BE/benchmark_artifacts/database.clean.cloud_gemma4_31b.generated.json" `
  --w-s 0.3 `
  --w-k 0.7 `
  --top-k 5
```

Health check:

```powershell
Invoke-RestMethod http://127.0.0.1:8008/health
```

Get K-menu choices for Unity UI:

```powershell
Invoke-RestMethod http://127.0.0.1:8008/k-menu-options
```

Then POST to `http://localhost:8008/search`:
```json
{
  "query": "fire explosion",
  "w_s": 0.3,
  "w_k": 0.7,
  "top_k": 5
}
```

PowerShell search request:

```powershell
$body = @{
  query = "blue fast lightning beam"
  w_s = 0.7
  w_k = 0.3
  top_k = 5
} | ConvertTo-Json

Invoke-RestMethod `
  -Method Post `
  -Uri "http://127.0.0.1:8008/search" `
  -ContentType "application/json" `
  -Body $body
```

K-menu search request:

```powershell
$body = @{
  query = ""
  query_k_menu = @{
    tags = @{
      type = @("beam")
      element = @("electric")
      motion = @("trail")
      shape = @("cylinder")
      color = @("blue")
      speed = @("fast")
    }
    shape = "cylinder"
    role = "core"
    duration = "short"
    speed = "fast"
    motion = "trail"
    color = "blue"
    countCurve = "burst"
    componentCount = "single"
  }
  w_s = 0.0
  w_k = 1.0
  top_k = 5
} | ConvertTo-Json -Depth 8

Invoke-RestMethod `
  -Method Post `
  -Uri "http://127.0.0.1:8008/search" `
  -ContentType "application/json" `
  -Body $body
```

### Convert MultiK to Stage 2 Database

Reads MultiK JSON + frame images, generates semantic descriptions via vision LLM, builds searchable database.

```bash
# Default: reads from ../Unity CLI/VFXData/MultiK, writes to database.converted.json
python "Search BE/main.py" convert

# Custom paths
python "Search BE/main.py" convert --multik-dir "Unity CLI/VFXData/MultiK" --frames-dir "Unity CLI/VFXData/Frames" --output "Search BE/benchmark_artifacts/database.manual.generated.json"

# Limit effects (useful for testing)
python "Search BE/main.py" convert --max-effects 5

# Use local Ollama instead of Google AI Studio
python "Search BE/main.py" convert --provider ollama --model gemma4:e4b
```

### Benchmark

```bash
# One-command prompt/K benchmark. Builds cases, runs S-only/K-only/S+K,
# writes progress files, and writes a combined summary.
python "Search BE/main.py" benchmark --database-path "Search BE/benchmark_artifacts/database.clean1004.cloud_gemma4_31b.generated.json" --name clean1004.cloud_gemma4_31b --embeddings normal,qwen

# Generate S locally with Ollama before benchmarking.
python "Search BE/main.py" benchmark --semantic-source local --local-vision-model "gemma4:e4b" --name clean1004.local_gemma4_e4b --embeddings normal,qwen --vision-timeout-seconds 900 --embedding-timeout-seconds 900

# Generate S with Google AI Studio before benchmarking.
python "Search BE/main.py" benchmark --semantic-source cloud --cloud-vision-model "gemma-4-31b-it" --name clean1004.cloud_gemma4_31b --embeddings normal,qwen

# Quick smoke benchmark
python "Search BE/main.py" benchmark --database-path "Search BE/benchmark_artifacts/database.clean1004.cloud_gemma4_31b.generated.json" --name smoke --max-effects 10 --embeddings normal --force-cases --force-benchmark

# Quick test (1 repeat, 30 queries across 3 suites)
python "Search BE/main.py" benchmark-plus --repeats 1

# Full benchmark (10 repeats)
python "Search BE/main.py" benchmark-plus --repeats 10

# Test every effect by ID
python "Search BE/main.py" benchmark-plus --suite-mode full --repeats 1

# Custom database path
python "Search BE/main.py" benchmark-plus --database-path "Unity CLI/VFXData/MultiK"
```

Reports are written to `benchmark_artifacts/`.

Detailed benchmark instructions are in `benchmark/RUN_BENCHMARK.md`.

### Embedding Comparison Test

```bash
python test_embedding_compare.py
```

Runs 15 queries with hashed embedding baseline. On a GPU machine with `qwen3_vl_repo/`, also runs Qwen3-VL for side-by-side comparison.

### Clean Frames

Remove frames that are similar to a no-VFX reference image.

```bash
python "Search BE/main.py" clean-frames --frames-dir "Unity CLI/VFXData/Frames"
```

## Data Flow

```
Unity CLI/VFXData/MultiK/*.json    (MultiK capture, schema 1.0-multicomponent)
Unity CLI/VFXData/Frames/*/        (8-view PNG frames per effect)
        |
        |  python main.py convert
        v
database.converted.json            (Stage 2: S + K per effect)
        |
        |  python main.py search / serve
        v
ranked results                     (sorted by wS * D_semantic + wK * D_kinematic)
```

The engine can also load MultiK files directly (on-the-fly conversion at load time) without a pre-built database:
```bash
python "Search BE/main.py" search --query-text "fireball" --database-path "Unity CLI/VFXData/MultiK"
```

## Distance Formula

```
D_total = wS * D_semantic + wK * D_kinematic

D_semantic = 0.5 * (1 - cos(query_emb, effect_emb))

D_kinematic = 0.20 * duration_dist
            + 0.45 * component_dist
            + 0.35 * tag_dist

Per-component (role-aware greedy matching):
  0.25 * trail_dist      (velocity: speed + direction)
  0.25 * color_dist      (full HSV: hue + saturation + value)
  0.15 * temporal_dist   (count curve shape)
  0.15 * role_dist       (core/aura/flash/trail/debris)
  0.10 * shape_dist      (sphere/circle/cylinder)
```

## Embedding Modes

| Mode | Model | Dim | When |
|------|-------|-----|------|
| Real | Qwen3-VL-Embedding-2B | 2048 | GPU + qwen3_vl_repo available |
| Fallback | SHA-256 hash scatter | 2048 | No GPU (deterministic, no semantic similarity) |

## Project Structure

```
Search BE/
  main.py              CLI entry point
  engine.py            Search engine (load, normalize, distance, rank)
  convert_be.py        MultiK -> Stage 2 converter
  translator.py        LLM text -> kinematic K translation
  search_server.py     HTTP server
  embedder.py          Qwen3-VL embedding wrapper (lazy GPU load)
  frame_cleaner.py     Remove empty frames
  .env                 API keys
  benchmark/
    run_benchmark.py  One-command prompt/K benchmark orchestrator
    build_prompt_k_cases.py  Query case generation
    benchmark_k_menu.py  S-only, K-only, and S+K benchmark runner
    benchmark_plus.py  Query suites + weight sweep
    benchmark_common.py  Shared utilities
  benchmark_artifacts/ Reports + raw JSON
  test_embedding_compare.py  Hashed vs Qwen3-VL comparison
```
