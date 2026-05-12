# VFX Search Backend

Search engine for Unity VFX effects. Loads MultiK capture data, translates text queries via LLM, and ranks results using dual semantic + kinematic distance.

## Setup

```bash
cd "Search BE"
pip install numpy requests
```

Create `.env` with your API key:
```
GOOGLE_API_KEY=your_key_here
LLM_PROVIDER=google_ai_studio
LLM_MODEL=gemma-4-31b-it
```

## Commands

All commands run from the `Search BE/` directory via `main.py`.

### Search

```bash
# Text query (uses LLM to translate to kinematic params)
python main.py search --query-text "fire explosion" --database-path "../Unity CLI/VFXData/MultiK"

# Adjust weights (semantic vs kinematic)
python main.py search --query-text "blue shield" --w-s 0.3 --w-k 0.7 --top-k 5

# With explicit K query from JSON file
python main.py search --query-k-file my_query.json --database-path "../Unity CLI/VFXData/MultiK"

# Save results to JSON
python main.py search --query-text "lightning" --output-json results.json
```

### HTTP Server

```bash
# Start server (default port 8008)
python main.py serve --port 8008 --database-path "../Unity CLI/VFXData/MultiK"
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

### Convert MultiK to Stage 2 Database

Reads MultiK JSON + frame images, generates semantic descriptions via vision LLM, builds searchable database.

```bash
# Default: reads from ../Unity CLI/VFXData/MultiK, writes to database.converted.json
python main.py convert

# Custom paths
python main.py convert --multik-dir "../Unity CLI/VFXData/MultiK" --frames-dir "../Unity CLI/VFXData/Frames" --output database.json

# Limit effects (useful for testing)
python main.py convert --max-effects 5

# Use local Ollama instead of Google AI Studio
python main.py convert --provider ollama --model gemma4:e4b
```

### Benchmark

```bash
# Quick test (1 repeat, 30 queries across 3 suites)
python main.py benchmark-plus --repeats 1

# Full benchmark (10 repeats)
python main.py benchmark-plus --repeats 10

# Test every effect by ID
python main.py benchmark-plus --suite-mode full --repeats 1

# Custom database path
python main.py benchmark-plus --database-path "../Unity CLI/VFXData/MultiK"
```

Reports are written to `benchmark_artifacts/`.

### Embedding Comparison Test

```bash
python test_embedding_compare.py
```

Runs 15 queries with hashed embedding baseline. On a GPU machine with `qwen3_vl_repo/`, also runs Qwen3-VL for side-by-side comparison.

### Clean Frames

Remove frames that are similar to a no-VFX reference image.

```bash
python main.py clean-frames --frames-dir "../Unity CLI/VFXData/Frames"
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
python main.py search --query-text "fireball" --database-path "../Unity CLI/VFXData/MultiK"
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
    benchmark_plus.py  Query suites + weight sweep
    benchmark_common.py  Shared utilities
  benchmark_artifacts/ Reports + raw JSON
  test_embedding_compare.py  Hashed vs Qwen3-VL comparison
```
