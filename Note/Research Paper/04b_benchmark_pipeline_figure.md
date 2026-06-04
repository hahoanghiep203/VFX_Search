# 04b Benchmark Figure: Evaluation Pipeline Diagram

This note is a figure-ready explanation for the current benchmark pipeline. It is based on the newer benchmark code path:

- `Search BE/benchmark/build_temp_clean_multik.py`
- `Search BE/convert_be.py`
- `Search BE/benchmark/build_prompt_k_cases.py`
- `Search BE/benchmark/benchmark_k_menu.py`
- `Search BE/benchmark/run_prompt_k_model_sweep.ps1`
- `Search BE/benchmark/run_qwen_clean1004_chunked.ps1`
- `Search BE/benchmark/summarize_prompt_k_benchmarks.py`
- `Search BE/benchmark/generate_benchmark_deliverables.py`

The goal of this figure is to show how the benchmark dataset is prepared, how prompt/K-menu cases are generated, how S-only/K-only/S+K runs are executed, and how the final report and survey artifacts are produced.

Editable SVG asset:

- `../figures/research_04b_benchmark_pipeline.svg`

---

## Figure Title

**Prompt + K-Menu Benchmark Pipeline**

---

## One-Sentence Caption

The benchmark pipeline cleans captured Unity VFX data, builds semantic/kinematic databases, generates prompt and K-menu query cases, evaluates S-only, K-only, and fused S+K retrieval under several weights and embedding models, then writes progress logs, raw rows, reports, and survey artifacts.

---

## Clean Figure Layout

Use a top-to-bottom pipeline with three horizontal lanes: **Data Preparation**, **Benchmark Execution**, and **Analysis / Survey**.

```text
DATA PREPARATION

[Raw Unity VFXData]
   |-- MultiK JSON
   |-- Frame folders
   |-- Contact sheets / GIF previews
        |
        v
[Dataset Audit + Cleanup]
        |
        v
[Clean MultiK Dataset]
        |
        v
[Generate S Descriptions + Build Database]
        |-------------------------|
        v                         v
[Normal Database]          [Qwen / Google Embedded Database]
        |                         |
        |-----------|-------------|
                    v
[Build Prompt + K-Menu Cases]
   |-- S prompt: simple / medium / complex
   |-- K menu: tags / core / full
   |-- target id + strict/relaxed targets
                    |
                    v
BENCHMARK EXECUTION

[Benchmark Runner]
   |-- S only: wS=1.0, wK=0.0
   |-- K only: wS=0.0, wK=1.0
   |-- S+K: 0.7/0.3, 0.5/0.5, 0.3/0.7
        |
        |------------------------------|
        v                              v
[Progress JSON + Rows JSONL]      [Final Raw JSON]
        |                              |
        |--------------|---------------|
                       v
ANALYSIS / SURVEY

[Markdown Benchmark Report]
        |
        v
[Combined Model Summary]
        |
        v
[Survey Cases + Website]
        |
        v
[Human Opinion Benchmark]
```

---

## Mermaid Version

This can be pasted into a Mermaid renderer and exported as SVG/PNG.

```mermaid
flowchart TD
    subgraph A["Data Preparation"]
        Raw["Raw Unity VFXData<br/>Frames + MultiK JSON"]
        Audit["Dataset Audit + Cleanup<br/>remove failed / unclear / empty captures"]
        Clean["Clean MultiK Dataset<br/>temp_multik_clean"]
        Convert["Generate S + Build Database<br/>convert_be.py"]
        NormalDB["Normal Database<br/>hashed / normal semantic embedding"]
        QwenDB["Qwen Database<br/>qwen3-embedding:4b"]
        GoogleDB["Google Embedding Database<br/>optional"]
        Cases["Build Prompt + K-Menu Cases<br/>build_prompt_k_cases.py"]
        Raw --> Audit --> Clean --> Convert
        Convert --> NormalDB
        Convert --> QwenDB
        Convert --> GoogleDB
        NormalDB --> Cases
        QwenDB --> Cases
        GoogleDB --> Cases
    end

    subgraph B["Benchmark Execution"]
        Runner["benchmark_k_menu.py<br/>query-source=user-file<br/>menu-source=user-file"]
        SOnly["S only<br/>wS=1.0, wK=0.0"]
        KOnly["K only<br/>wS=0.0, wK=1.0"]
        Fuse73["S+K<br/>wS=0.7, wK=0.3"]
        Fuse55["S+K<br/>wS=0.5, wK=0.5"]
        Fuse37["S+K<br/>wS=0.3, wK=0.7"]
        Progress["Progress Snapshot<br/><raw>.progress.json"]
        Rows["Streaming Rows<br/><raw>.rows.jsonl"]
        RawOut["Final Raw Results<br/><raw>.json"]
        Report["Markdown Report<br/><report>.md"]

        Cases --> Runner
        Runner --> SOnly
        Runner --> KOnly
        Runner --> Fuse73
        Runner --> Fuse55
        Runner --> Fuse37
        SOnly --> Progress
        KOnly --> Progress
        Fuse73 --> Progress
        Fuse55 --> Progress
        Fuse37 --> Progress
        SOnly --> Rows
        KOnly --> Rows
        Fuse73 --> Rows
        Fuse55 --> Rows
        Fuse37 --> Rows
        Rows --> RawOut --> Report
    end

    subgraph C["Analysis and Survey"]
        Summary["Combined Model Summary<br/>normal vs Qwen vs Google"]
        Metrics["Metrics<br/>Strict@1, Strict@3, MRR@5, Avg score"]
        SurveyCases["Survey Cases<br/>target + top-5 systems"]
        SurveySite["Survey Website<br/>View-2 GIF previews + ratings"]
        Human["Human Opinion Benchmark<br/>multiple useful results + S/K ratings"]

        Report --> Summary --> Metrics
        RawOut --> SurveyCases --> SurveySite --> Human
    end
```

---

## Block Explanations for the Paper

### 1. Raw Unity VFXData

The benchmark starts from Unity capture artifacts:

- `Unity CLI/VFXData/Frames`: rendered multi-view frame folders
- `Unity CLI/VFXData/MultiK`: raw kinematic telemetry JSON
- contact sheets or GIF previews derived from frames

These artifacts are the evidence used to build both semantic and kinematic database fields.

Reader questions:

- What raw files enter the benchmark pipeline?
- Which files provide visual evidence?
- Which files provide kinematic/behavior evidence?
- Why does the benchmark start from capture artifacts instead of directly from prefab names?

### 2. Dataset Audit and Cleanup

Before benchmarking, the dataset is scanned for invalid or unclear effects. Cleanup removes or excludes effects with missing frames, empty K data, malformed JSON, failed capture, or visually unclear output. The cleaned 1004-effect workflow uses `temp_multik_clean` and a manifest file to keep track of what was retained.

This stage matters because benchmark accuracy is meaningless if the database includes empty captures or broken prefabs.

Reader questions:

- What makes a VFX capture invalid or unclear?
- Why should empty or failed captures be removed before benchmarking?
- What does the clean manifest record?
- How would broken data distort Strict@1 or MRR results?

### 3. Generate S and Build Database

`convert_be.py` reads the cleaned MultiK data and frame evidence, generates `S.description`, embeds it, normalizes K, and writes a combined Stage-2 database.

Important code options:

- `--frame-input-mode contact-sheet`
- `--contact-sheet-layout view-timelines`
- `--contact-sheet-view-count 8`
- `--resume-existing`
- `--rate-limit-per-minute`

The same database can be re-embedded with different embedding models for comparison.

Reader questions:

- What does `convert_be.py` read?
- What fields does it write into the database?
- Why does the conversion support contact sheets?
- Why do `--resume-existing` and `--rate-limit-per-minute` matter for long runs?

### 4. Normal, Qwen, and Google Databases

The current benchmark compares embedding variants:

- `normal`: existing Search BE embedding path
- `ollama-qwen3-4b`: local Ollama `qwen3-embedding:4b`
- `google`: optional Google embedding model

The Qwen benchmark can restart from the already-built Qwen database, which avoids recomputing database embeddings.

Reader questions:

- What changes between the normal database and Qwen database?
- Which parts of the database stay fixed when comparing embeddings?
- Why is K-only unchanged by the semantic embedding model?
- Why is it useful to restart benchmark runs from an already-built embedded database?

### 5. Prompt + K-Menu Case Generation

`build_prompt_k_cases.py` creates explicit benchmark cases. For every effect, it combines:

Semantic prompt levels:

- `simple`: short user-like query
- `medium`: first sentence / concise visual query
- `complex`: full generated description

K-menu levels:

- `tags`: high-level tags only
- `core`: tags plus major fields such as shape, role, duration, speed, motion, color
- `full`: complete available K-menu fields including count curve and component count

For 1004 effects with 3 semantic levels and 3 K levels:

$$1004 \times 3 \times 3 = 9036 \text{ cases}$$

Each case stores:

```json
{
  "id": "FX_Fireball",
  "query_type": "s-medium__k-core",
  "query_text": "...",
  "strict_targets": ["FX_Fireball"],
  "relaxed_targets": ["FX_Fireball"],
  "k_menu": {...}
}
```

Reader questions:

- How many cases are created from 1004 effects, 3 S levels, and 3 K levels?
- What is the difference between `s-simple`, `s-medium`, and `s-complex`?
- What is the difference between `k-tags`, `k-core`, and `k-full`?
- Why does each case store both query text and a K menu?
- Why are strict and relaxed targets currently the same in this benchmark?

### 6. Benchmark Runner

`benchmark_k_menu.py` loads the database and query cases, then runs:

- `s_only`: semantic query embedding only
- `k_only`: K menu converted to query K only
- `s_plus_k`: weighted fusion of both channels

The current main weights are:

| Mode | wS | wK |
| --- | ---: | ---: |
| S only | 1.0 | 0.0 |
| K only | 0.0 | 1.0 |
| S+K | 0.7 | 0.3 |
| S+K | 0.5 | 0.5 |
| S+K | 0.3 | 0.7 |

The output metrics are computed for every row and summarized by mode/weight.

Reader questions:

- What database and case file does the runner load?
- What does `query-source=user-file` mean?
- What does `menu-source=user-file` mean?
- Which five retrieval settings are tested?
- How many rows are produced by one full 1004-effect run?

### 7. Progress JSON and Rows JSONL

Long benchmark runs write progress while running:

- `<raw>.progress.json`
- `<raw>.rows.jsonl`

The progress snapshot stores current task, completed cases, total cases, completed rows, speed, elapsed time, and ETA. The rows JSONL file stores one completed benchmark row per line. This lets the user check progress without needing the original terminal session.

Reader questions:

- Why are progress sidecar files needed?
- What information is stored in the progress JSON?
- What is stored in the rows JSONL file?
- How can a user tell whether a benchmark is stalled or still running?

### 8. Final Raw JSON and Markdown Report

When the benchmark completes, it writes:

- final raw JSON with all rows and summaries
- markdown report with overall metrics
- K-menu options JSON

Example final artifacts:

- `benchmark_prompt_k_clean1004.cloud_gemma4_31b.normal.s3_k3.raw.json`
- `benchmark_prompt_k_clean1004.cloud_gemma4_31b.normal.s3_k3.report.md`
- `benchmark_prompt_k_clean1004.cloud_gemma4_31b.qwen.s3_k3.raw.json`
- `benchmark_prompt_k_clean1004.cloud_gemma4_31b.qwen.s3_k3.report.md`

Reader questions:

- What is the difference between raw JSON and Markdown report?
- Which file should be used for detailed row-level analysis?
- Which file should be used for a concise paper table?
- What extra K-menu options file is written for UI/filter design?

### 9. Combined Model Summary

`summarize_prompt_k_benchmarks.py` combines raw benchmark JSON files into a comparison report. The current normal-vs-Qwen summary shows:

| Run | wS | wK | Strict@1 | Strict@3 | MRR@5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| normal | 1.0 | 0.0 | 0.445 | 0.505 | 0.477 |
| normal | 0.7 | 0.3 | 0.689 | 0.791 | 0.745 |
| normal | 0.5 | 0.5 | 0.894 | 0.954 | 0.924 |
| normal | 0.3 | 0.7 | 0.933 | 0.975 | 0.955 |
| normal | 0.0 | 1.0 | 0.882 | 0.957 | 0.918 |
| qwen | 1.0 | 0.0 | 0.465 | 0.562 | 0.516 |
| qwen | 0.7 | 0.3 | 0.804 | 0.879 | 0.843 |
| qwen | 0.5 | 0.5 | 0.907 | 0.958 | 0.933 |
| qwen | 0.3 | 0.7 | 0.924 | 0.971 | 0.948 |
| qwen | 0.0 | 1.0 | 0.882 | 0.957 | 0.918 |

This table is useful for the final report, while detailed row-level analysis can be used for appendices.

Reader questions:

- What models or embedding modes are being compared?
- Which settings are fixed so the comparison is fair?
- What does it mean if Qwen improves S-only but not K-only?
- Which row gives the best exact target accuracy?

### 10. Prompt and K Granularity Analysis

The Qwen raw rows show how input detail changes retrieval:

| Group | Rows | Strict@1 | Strict@3 |
| --- | ---: | ---: | ---: |
| S-only, simple prompt | 3012 | 0.012 | 0.024 |
| S-only, medium prompt | 3012 | 0.493 | 0.707 |
| S-only, complex prompt | 3012 | 0.889 | 0.954 |
| K-only, tags menu | 3012 | 0.736 | 0.886 |
| K-only, core menu | 3012 | 0.935 | 0.984 |
| K-only, full menu | 3012 | 0.974 | 1.000 |

This is the clearest evidence that:

- short text alone is weak for exact identity search,
- richer semantic descriptions improve S-only retrieval,
- richer K-menu selections improve K-only retrieval,
- K is strongest when it is explicit menu input, not guessed from short text.

Reader questions:

- Why is simple text weak for exact identity retrieval?
- Why does complex semantic text perform better?
- Why does `k-full` outperform `k-tags`?
- What does this imply for the design of the search UI?

### 11. Survey Artifacts

Automatic strict metrics only check exact target rank. The survey site is used for human opinion benchmarking, where reviewers can judge whether alternatives are visually useful. Survey artifacts include:

- cases JSON
- HTML website
- server for saving responses
- View-2 / 45-degree GIF previews
- rating controls for the retrieval systems

Survey output can later provide relaxed relevance labels for better retrieval evaluation.

Reader questions:

- Why are automatic exact-target metrics not enough for VFX search?
- What visual information should a survey reviewer see?
- Why use View 2 / 45-degree GIF previews?
- How can survey answers improve relaxed benchmark metrics?

---

## Suggested Visual Style

For the final report image:

- Use three stacked bands:
  - **Data Preparation**
  - **Benchmark Execution**
  - **Analysis / Survey**
- Use blue for semantic `S` paths.
- Use orange for K-menu / kinematic paths.
- Use purple for fusion benchmark modes.
- Use green for final reports and survey outputs.
- Put the five weight settings in a compact mini-table inside the benchmark runner block.
- Put the metric names in a small output block: `Strict@1`, `Strict@3`, `MRR@5`, `Avg score`.

---

## Short Figure Caption for IEEE Paper

**Fig. Y. Prompt + K-menu benchmark pipeline.** The benchmark starts from cleaned Unity frame and MultiK artifacts, builds semantic/kinematic databases, generates 9036 query cases by crossing three semantic prompt levels with three K-menu levels over 1004 effects, then evaluates S-only, K-only, and three S+K fusion weights. Long runs write progress JSON and row-level JSONL before final raw JSON, Markdown reports, model summaries, and survey artifacts.
