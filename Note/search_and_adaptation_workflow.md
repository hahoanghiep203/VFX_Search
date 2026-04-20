# Stage 2: Search, Retrieval, and Adaptation (Current Workflow)

> Stage 1 converts VFX prefabs into representations R = (S, K).
> Stage 2 consumes those representations for retrieval and evaluation.
>
> This file documents the CURRENT backend behavior in Search BE as of April 2026,
> and explicitly marks planned features.

---

## 1. Scope and Status

This Stage 2 workflow is split into two tracks:

- Implemented now: conversion-to-search bridge, query construction, distance scoring, ranking, benchmarking.
- Planned next: interactive refine loop ("more like this"), adaptation suggestions, image-query mode, full runtime normalization.

---

## 2. Backend Entry Points

Current Stage 2 operations are driven by CLI subcommands:

- convert: build Stage 2 search database from Stage 1 outputs.
- clean-frames: remove no-VFX frames against reference image.
- search: run retrieval from text and/or K query input.
- benchmark-plus: run query suites (baseline, extended, noisy, full22).
- benchmark-top5: run 5-intent x 5-weight timing and top5 comparison.
- combine-benchmarks: merge reports into one markdown artifact.

This is the active workflow used in daily testing and reporting.

---

## 3. Current Architecture

```text
User Input 
  - Text - query: "blue healing circle"
  - Weight slider: semantic ↔ kinematic balance
  - K controls, Prefab, Image (optional): shape, motion, duration dropdowns/slider
        |
        v
QUERY CONSTRUCTION                  
  - Text → LLM expand - > S -> embed
                      ⌊ > Simple K formats   
  - K controls → BuildKFromControls → K 
  - (or: click result → refine query)
        |
        v
Search Engine
  - Semantic distance
  - Kinematic distance (component + tags + duration)
  - Weight normalization when channels are unavailable
        |
        v
Brute-force ranking over all effects
        |
        v
Top-K results + benchmark/report pipeline
```

---

## 4. Query Construction (Implemented)

### 4.1 Active modes

Mode A: Text query (implemented)
- Input: query text.
- Backend translates text to K via LLM translator.
- If semantic vector is not supplied by caller, backend creates deterministic hashed embedding from query text.

Mode B: Text + explicit K (implemented)
- Input: query text plus K JSON file or K object.
- Backend normalizes K shape/trail/color fields and infers/merges faceted tags.

Mode C: Refine from selected result (planned)
- Design intent exists, but not yet integrated as a stateful CLI or UI loop.

Mode D: Image query (planned)
- Kept as future extension with visual encoders.

### 4.2 Weight handling (implemented)

- User provides wS and wK.
- If one channel is unavailable (no semantic or no kinematic), backend renormalizes to available channel(s).
- If both channels are unavailable, search falls back to whichever channel can be constructed.

### 4.3 Current defaults (implemented)

- Semantic weight default: 0.3
- Kinematic weight default: 0.7
- Top-K default: 5

---

## 5. Distance Computation (Implemented)

### 5.1 Total score

For each effect e:

```text
D_total = wS_eff * D_semantic + wK_eff * D_kinematic
```

where wS_eff and wK_eff are effective normalized weights after channel-availability checks.

### 5.2 Semantic distance

Current runtime semantic distance is:

```text
D_semantic = 0.5 * (1 - cosine_similarity(S_query, S_db))
```

Properties:
- Bounded to [0, 1].
- Stable with deterministic fallback semantic vectors.
- Ready to use with externally provided semantic embeddings as well.

### 5.3 Kinematic distance

Current runtime kinematic distance is component-aware and tag-aware.

Step 1: Duration term

```text
durDist = 1 - exp(-0.5 * abs(dur_q - dur_e) / (dur_q + 1e-6))
```

Step 2: Component matching term
- Greedy one-to-one component matching.
- Component distance:

```text
compDist = 0.5 * trailDist + 0.3 * colorDist + 0.2 * shapeDist
```

- shapeDist = 0.0 if same shape else 0.5.
- Unmatched query components receive penalty 1.0.
- Aggregate component term:

```text
avgCompDist = weighted mean by query component weights
countPenalty = abs(n_q - n_e) / max(n_q, n_e, 1)
compTerm = 0.85 * avgCompDist + 0.15 * countPenalty
```

Step 3: Tag term
- Tag sets are flattened from faceted tags (type, element, motion, shape, color, speed).
- Jaccard-style distance:

```text
tagDist = 1 - |Tq intersection Te| / |Tq union Te|
```

Step 4: Final kinematic distance

```text
D_kinematic = 0.20 * durDist + 0.45 * compTerm + 0.35 * tagDist
```

---

## 6. Ranking and Retrieval (Implemented)

- Search runs brute-force across all normalized effects in database.
- For each effect, compute semantic and kinematic terms, then D_total.
- Sort ascending by D_total.
- Return top-K results (default 5).

Result payload includes:
- effect id
- total distance
- semantic object S
- kinematic object K (including tags)

---

## 7. Normalization Status

Design goal:
- Dataset-level normalization so semantic and kinematic channels are scale-calibrated.

Current status:
- Full runtime Z-score normalization is not active in default search path.
- Weighting still works, but interpretation is not fully calibration-normalized.

---

## 8. Adaptation Status

Design goal:
- After retrieval, suggest parameter edits to make selected effect closer to user intent.

Current status:
- Not integrated in active backend command flow.
- Retrieval and benchmarking are production-ready; adaptation remains planned.

---

## 9. Benchmark Workflow (Implemented)

Current benchmark workflow is first-class in Stage 2:

- query-suite benchmark (query10 + noisy + full22)
- intent-weight top5 benchmark
- combined markdown reporting

This benchmark pipeline is currently the main validation path for ranking behavior and runtime.

---

## 10. Implementation Matrix

Implemented now:
- text to K translation
- weighted semantic + kinematic ranking
- component-aware kinematic distance
- tag-aware similarity
- deterministic semantic fallback
- brute-force top-K retrieval
- reportable benchmark pipeline

Partial:
- semantic path quality depends on deterministic fallback unless explicit embeddings are supplied
- normalization design exists, but not full runtime calibration path

Planned:
- refine mode (more-like-this state loop)
- adaptation suggestion module
- image query mode
- full runtime normalized scoring path

---

## 11. Practical Guidance

For current experiments:
- Treat this document as source of truth for runtime behavior.
- Treat older design-only formulas as target-direction context.
- When reporting results, distinguish implemented behavior from planned workflow features.

This keeps methodology, benchmarks, and conclusions consistent.
