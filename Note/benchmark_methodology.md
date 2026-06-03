# Benchmark Methodology Note

This note explains how the VFX search benchmark is designed and how to run it. It intentionally describes benchmark structure, inputs, metrics, and interpretation, not the current result numbers.

For exact command examples, see:

- `Search BE/benchmark/RUN_BENCHMARK.md`

---

## 1. Benchmark purpose

The benchmark measures whether a VFX prefab can be retrieved from a database using:

- semantic text `S`
- structured kinematic/menu data `K`
- a weighted combination of `S + K`

The goal is not only to find the exact prefab by name. The benchmark also checks whether the system returns visually and behaviorally similar VFX when the query describes color, shape, motion, effect role, or gameplay intent.

The benchmark is useful for answering these questions:

- Can generated semantic descriptions represent each VFX well enough for text search?
- Can K data such as tags, shape, motion, duration, color, and component behavior retrieve the right effect?
- Does combining semantic and kinematic signals improve retrieval?
- Which weight setting works best for different query styles?
- Does a stronger model improve semantic description, query text, or query-K generation?

---

## 2. Data used by the benchmark

Each database record represents one VFX prefab after Unity capture and Search BE conversion.

### Semantic data `S`

`S` is the human-readable side of the record.

Typical fields:

- `S.description`: generated text describing appearance, motion, and likely use.
- `S.embedding`: vector embedding of the description.
- `S.rawText`: original text used to create or store the semantic representation.

The semantic description may be generated from rendered contact sheets using a vision-language model, such as local Gemma through Ollama or a Google AI Studio model.

### Kinematic data `K`

`K` is the structured behavior side of the record.

Typical fields:

- duration
- component count
- component role
- shape
- motion trail
- color trail
- count curve
- inferred tags
- motion/shape/color menu labels

`K` is captured from Unity runtime behavior and normalized by Search BE. It is intended to describe what the effect does over time, not how the prefab is authored internally.

### Visual frame data

The S-generation workflow uses rendered frames/contact sheets from Unity capture.

The current full-style workflow can use:

- multiple camera views
- multiple time steps
- contact sheets that preserve temporal progression
- one or more frames per view, depending on the script settings

These images are used to generate better `S.description` text before embedding.

---

## 3. Main benchmark types

### A. S-only benchmark

S-only tests semantic retrieval.

Input:

- natural-language query text
- or generated target description
- or generated prompt cases at different detail levels

Search signal:

- query text embedding compared with stored `S.embedding`

Weight:

```text
wS = 1.0
wK = 0.0
```

This benchmark answers: "Can text alone find the correct or visually similar VFX?"

### B. K-only benchmark

K-only tests structured metadata and kinematic retrieval.

Input:

- K menu choices
- tags
- shape
- motion type
- color
- duration
- component count
- count curve
- role or usage label

Search signal:

- query-side K compared with stored database `K`

Weight:

```text
wS = 0.0
wK = 1.0
```

This benchmark answers: "Can menu-like structured choices retrieve a useful VFX without semantic text?"

### C. S + K benchmark

S + K tests fusion between semantic and kinematic signals.

Input:

- text query for `S`
- K menu choices for `K`

Search signal:

```text
score = wS * dS + wK * dK
```

Lower score ranks higher.

Common weights:

```text
1.0 / 0.0   S only
0.7 / 0.3   S-heavy fusion
0.5 / 0.5   balanced fusion
0.3 / 0.7   K-heavy fusion
0.0 / 1.0   K only
```

This benchmark answers: "Does adding K help semantic search, and how much K is useful?"

---

## 4. Prompt and K-menu case types

The prompt/K benchmark creates multiple query variants per target effect.

### Semantic prompt levels

Simple:

- short query
- usually close to a user search phrase
- may include only effect name or a simple description

Medium:

- includes more visual detail
- may describe color, effect type, and basic motion

Complex:

- includes richer generated description
- may mention appearance, timeline, usage, and detailed motion

### K-menu levels

Tags:

- high-level tags only
- useful for genre-style browsing
- examples: fire, aura, shield, projectile, smoke, impact

Core:

- tags plus major structured properties
- examples: shape, role, duration, dominant color, motion type

Full:

- most available K-menu information
- examples: tags, shape, role, duration, color, motion, count curve, component count

Combining prompt levels and K-menu levels gives multiple test cases per prefab. This checks whether the system works with both short user input and richer controlled input.

---

## 5. Query-source modes

The benchmark runner supports different query sources.

### `id`

Uses effect ids or names as queries.

Use this for a basic identity-style check.

### `s-description`

Uses each effect's generated `S.description` as the query.

Use this to check whether the database can retrieve itself from its generated semantic text.

### `user-file`

Uses explicit query cases from a JSON file.

This is the main mode for prompt/K testing because each case can store:

- target id
- query text
- strict targets
- relaxed targets
- K menu input
- query type label

---

## 6. Menu-source modes

The K side can be generated in several ways.

### `target-k`

Builds the query K menu from the target effect's stored K.

This is an oracle-style diagnostic. It is useful for checking whether the stored K and K distance function are internally consistent. It is not a realistic user-input benchmark.

### `text-heuristic`

Builds K menu fields from the query text using heuristic rules.

This is closer to automatic search, but it is weaker when the user query is short or ambiguous.

### `user-file`

Reads explicit K menu selections from the benchmark case JSON.

This is the preferred mode for K-menu benchmark design because it represents a user selecting menu/tag filters directly.

---

## 7. Embedding-model modes

### Normal embedding

Uses the existing Search BE embedding path.

This is the baseline and usually the fastest mode.

### Ollama Qwen embedding

Uses local Ollama `qwen3-embedding:4b`.

This mode can re-embed the database descriptions, then embed each query in the same model space. Once the Qwen database is built, restart benchmark runs should use the already-built Qwen database instead of rebuilding it.

### Google embedding

Uses a Google embedding model through Google AI Studio.

This mode requires a Google API key in `Search BE/.env` or the environment. It should respect rate limits and avoid printing the key in logs.

---

## 8. Metrics

The benchmark stores per-query rows and summary metrics.

### Strict metrics

Strict metrics count only the exact intended target as correct.

- `strict_hit@1`: target is ranked first.
- `strict_hit@3`: target appears in top 3.
- `strict_mrr@5`: reciprocal rank of the target within top 5.

Strict metrics are best for identity retrieval.

### Relaxed metrics

Relaxed metrics allow a wider list of acceptable targets.

- `relaxed_hit@1`
- `relaxed_hit@3`
- `relaxed_mrr@5`

Relaxed metrics are useful when multiple VFX are visually or behaviorally similar and any of them could satisfy a user.

### Score and distance

The search engine ranks by distance.

```text
lower distance = better rank
higher score = better similarity
```

`avg_top1_score` summarizes how close the top result is on average.

---

## 9. Progress-writing benchmark runs

Long benchmarks can run for hours, so the runner writes progress sidecar files before the final report is complete.

Progress JSON:

```text
<output-raw>.progress.json
```

Streaming row JSONL:

```text
<output-raw>.rows.jsonl
```

The progress JSON contains:

- current task
- completed cases
- total cases
- completed rows
- elapsed time
- cases per second
- estimated remaining time
- path to the rows JSONL file

The rows JSONL file contains one completed benchmark row per line. It can be inspected while the benchmark is still running.

---

## 10. Practical run order

A full benchmark should usually run in this order:

1. Clean or select the dataset.
2. Generate `S.description` from captured frames/contact sheets.
3. Embed `S.description` into the selected semantic model.
4. Build the combined database.
5. Build prompt/K-menu query cases.
6. Run S-only, K-only, and S+K benchmarks.
7. Write raw rows, final raw JSON, final markdown report, and menu options.
8. Compare models and weights.

For reruns, skip earlier steps if their artifacts already exist and are valid. For example, if the Qwen embedded database exists, restart from the benchmark step instead of rebuilding the database.

---

## 11. How to interpret benchmark behavior

S-only is expected to perform well when the generated description is accurate and the query is semantically close to the target.

K-only is expected to perform well when the menu choices are specific and aligned with the database K fields. It may find visually similar alternatives instead of the exact target if many effects share the same tags, shape, or motion pattern.

S + K is expected to help when text gives broad intent and K adds specific behavior such as duration, motion, shape, or component count.

If K-heavy results are worse than expected, common causes include:

- query K is too vague
- text-to-K generation is misaligned with stored K
- K menu options are too broad
- many effects share similar tags
- component matching over-penalizes count or role differences
- semantic query already identifies the target, so adding K introduces noise

If K-only results are very high in a controlled test, check whether the benchmark is using target-derived or oracle K. Oracle K is valid for diagnostics but should not be presented as normal user search performance.

---

## 12. What should be reported

A benchmark report should state:

- dataset name and effect count
- source of frames and K data
- S-generation model
- embedding model
- query-source mode
- menu-source mode
- tested weights
- top-k setting
- whether K input is oracle, heuristic, or explicit menu
- strict and relaxed metrics
- any known dataset cleanup rules
- any rate limit or retry settings

When comparing models, keep all other settings fixed. Changing both the S-generation model and embedding model at the same time makes it harder to identify what caused the metric change.

