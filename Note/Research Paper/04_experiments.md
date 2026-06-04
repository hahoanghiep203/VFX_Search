# Section 4: Experiments and Benchmark Results

This file is the current experiment note for the final report. It supersedes the older Full44-only framing and uses the new Search BE benchmark pipeline:

- `Search BE/benchmark/build_prompt_k_cases.py`
- `Search BE/benchmark/benchmark_k_menu.py`
- `Search BE/benchmark/run_prompt_k_model_sweep.ps1`
- `Search BE/benchmark/run_qwen_clean1004_chunked.ps1`
- `Search BE/benchmark/summarize_prompt_k_benchmarks.py`

The companion benchmark diagram note is:

- `04b_benchmark_pipeline_figure.md`

---

## 4.1 Evaluation Goal

The benchmark evaluates whether a Unity VFX prefab can be retrieved using three different search modes:

| Mode | Meaning |
| --- | --- |
| `S only` | Search with semantic text embedding only |
| `K only` | Search with structured K-menu / kinematic input only |
| `S + K` | Search with weighted fusion of semantic and kinematic distances |

The main question is not only "which setting finds the exact target?" but also:

- How much does richer text help semantic retrieval?
- How much does richer K-menu input help kinematic retrieval?
- Does Qwen embedding improve semantic retrieval compared with the normal embedding path?
- Which fusion weight is strongest when the K input is explicit and aligned?

---

## 4.2 Dataset and Artifacts

The current main benchmark uses the cleaned 1004-effect dataset.

| Item | Value |
| --- | ---: |
| Clean effects | 1004 |
| Semantic prompt levels | 3 |
| K-menu levels | 3 |
| Prompt/K cases | 9036 |
| Retrieval settings | 5 |
| Rows per full benchmark | 45180 |
| Top-k | 5 |

Main artifacts:

| Artifact | Path |
| --- | --- |
| Normal database | `Search BE/benchmark_artifacts/database.clean1004.cloud_gemma4_31b.generated.json` |
| Qwen database | `Search BE/benchmark_artifacts/database.clean1004.cloud_gemma4_31b.qwen3_embedding_4b.generated.json` |
| Prompt/K cases | `Search BE/benchmark_artifacts/prompt_k_cases_clean1004.cloud_gemma4_31b.s3_k3.json` |
| Normal raw benchmark | `Search BE/benchmark_artifacts/benchmark_prompt_k_clean1004.cloud_gemma4_31b.normal.s3_k3.raw.json` |
| Qwen raw benchmark | `Search BE/benchmark_artifacts/benchmark_prompt_k_clean1004.cloud_gemma4_31b.qwen.s3_k3.raw.json` |
| Combined summary | `Search BE/benchmark_artifacts/benchmark_prompt_k_clean1004.cloud_gemma4_31b.normal_vs_qwen_summary.md` |

The database descriptions were generated from contact-sheet visual evidence using Google AI Studio Gemma 4 31B. The Qwen database re-embeds the same generated descriptions with local Ollama `qwen3-embedding:4b`.

---

## 4.3 Query Case Design

Each benchmark case has:

- target effect id
- query text
- query type
- strict target list
- relaxed target list
- K menu input

The case generator crosses semantic prompt level and K-menu level:

$$1004 \times 3 \times 3 = 9036 \text{ cases}$$

### Semantic Prompt Levels

| Level | Meaning |
| --- | --- |
| `simple` | Short user-like query from high-level words/tags |
| `medium` | Concise visual sentence from the generated description |
| `complex` | Full generated semantic description |

### K-Menu Levels

| Level | Meaning |
| --- | --- |
| `tags` | High-level faceted tags only |
| `core` | Tags plus shape, role, duration, speed, motion, and color |
| `full` | Core fields plus count curve and component count |

---

## 4.4 Tested Weights

The benchmark uses five retrieval settings:

| Mode | wS | wK | Meaning |
| --- | ---: | ---: | --- |
| `S only` | 1.0 | 0.0 | Semantic text embedding only |
| `K only` | 0.0 | 1.0 | K-menu / kinematic input only |
| `S + K` | 0.7 | 0.3 | Semantic-heavy fusion |
| `S + K` | 0.5 | 0.5 | Balanced fusion |
| `S + K` | 0.3 | 0.7 | K-heavy fusion |

The search score is:

$$score(i|q)=w_S d_S(i,q)+w_K d_K(i,q)$$

Lower score ranks higher.

---

## 4.5 Metrics

| Metric | Meaning |
| --- | --- |
| `Strict@1` | Exact target is ranked first |
| `Strict@3` | Exact target appears in the top 3 |
| `Strict MRR@5` | Reciprocal rank of exact target inside top 5 |
| `Relaxed@1 / Relaxed@3` | Same metrics using relaxed target lists |
| `Avg score` | Average top-1 similarity score |

For the current 1004-effect benchmark, strict and relaxed targets are currently the same because relaxed human labels have not yet been collected. The survey website exists to collect human usefulness labels for later relaxed evaluation.

---

## 4.6 Main Result: Normal vs Qwen Embedding

This table compares the normal embedding path and Qwen embedding path using the same 1004 effects, same prompt/K case file, and same explicit K-menu input.

| Run | wS | wK | Strict@1 | Strict@3 | MRR@5 | Avg score |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| normal | 1.0 | 0.0 | 0.445 | 0.505 | 0.477 | 0.763 |
| normal | 0.7 | 0.3 | 0.689 | 0.791 | 0.745 | 0.757 |
| normal | 0.5 | 0.5 | 0.894 | 0.954 | 0.924 | 0.775 |
| normal | 0.3 | 0.7 | 0.933 | 0.975 | 0.955 | 0.799 |
| normal | 0.0 | 1.0 | 0.882 | 0.957 | 0.918 | 0.839 |
| qwen | 1.0 | 0.0 | 0.465 | 0.562 | 0.516 | 0.895 |
| qwen | 0.7 | 0.3 | 0.804 | 0.879 | 0.843 | 0.865 |
| qwen | 0.5 | 0.5 | 0.907 | 0.958 | 0.933 | 0.855 |
| qwen | 0.3 | 0.7 | 0.924 | 0.971 | 0.948 | 0.848 |
| qwen | 0.0 | 1.0 | 0.882 | 0.957 | 0.918 | 0.839 |

### Interpretation

Qwen improves the semantic channel:

- S-only `Strict@1`: `0.445 -> 0.465`
- S-only `Strict@3`: `0.505 -> 0.562`
- S-only `MRR@5`: `0.477 -> 0.516`

The K-only result is identical between normal and Qwen because K-only does not use semantic embeddings.

The best Qwen exact top-1 result is:

| Setting | Strict@1 | Strict@3 | MRR@5 |
| --- | ---: | ---: | ---: |
| `S + K`, `wS=0.3`, `wK=0.7` | 0.924 | 0.971 | 0.948 |

The strongest normal result is slightly higher in `Strict@1` at `0.933`, but Qwen gives better semantic-only retrieval and better semantic-heavy fusion.

---

## 4.7 Prompt and K-Menu Granularity

The row-level Qwen analysis shows how input detail changes retrieval quality.

| Group | Rows | Strict@1 | Strict@3 | MRR@5 |
| --- | ---: | ---: | ---: | ---: |
| S-only, simple prompt | 3012 | 0.012 | 0.024 | 0.020 |
| S-only, medium prompt | 3012 | 0.493 | 0.707 | 0.607 |
| S-only, complex prompt | 3012 | 0.889 | 0.954 | 0.922 |
| K-only, tags menu | 3012 | 0.736 | 0.886 | 0.809 |
| K-only, core menu | 3012 | 0.935 | 0.984 | 0.958 |
| K-only, full menu | 3012 | 0.974 | 1.000 | 0.986 |

### Interpretation

This is one of the most important benchmark findings.

Short simple text is very weak for exact identity retrieval. Medium descriptions are much better, and complex generated descriptions are strong. This means semantic retrieval depends heavily on how much visual detail the query contains.

K-menu retrieval also improves as the K input becomes richer. Tags alone are useful but broad. Core and full K menus become highly discriminative because they include shape, duration, motion, role, count curve, and component information.

The practical conclusion is that the search UI should expose both:

- free text for semantic intent,
- K-menu controls for explicit behavior constraints.

---

## 4.8 Why K-Heavy Works Here But Failed in Older Text-to-K Runs

Earlier Full44 experiments showed that K-heavy retrieval can perform poorly when query K is generated from short text by heuristics or an LLM. The new 1004-effect benchmark is different because `menu-source=user-file` uses explicit K-menu fields generated from database K.

This separates two problems:

| Problem | Result |
| --- | --- |
| Stored K and K distance quality | Strong when K query is aligned |
| Natural-language-to-K generation | Still difficult and noisy |

Therefore, high K performance in this benchmark should be interpreted as evidence that explicit K-menu search works. It should not be misreported as proof that automatic text-to-K search is solved.

---

## 4.9 Long-Running Benchmark Progress

The Qwen benchmark was restarted from the completed Qwen embedded database and ran with chunked/progress-writing output.

Progress artifacts:

- `benchmark_prompt_k_clean1004.cloud_gemma4_31b.qwen.s3_k3.raw.json.progress.json`
- `benchmark_prompt_k_clean1004.cloud_gemma4_31b.qwen.s3_k3.raw.json.rows.jsonl`

Final state:

| Field | Value |
| --- | ---: |
| Completed cases | 45180 |
| Total cases | 45180 |
| Status | complete |

This progress-writing workflow is important because full embedding benchmarks can run for hours. The user can inspect progress even without the original terminal session.

---

## 4.10 Survey Benchmark Direction

The automatic benchmark only checks exact target ids. For VFX search, a non-target result can still be useful if it is visually or behaviorally similar. The survey website is designed to collect human opinion labels.

Survey design:

- target description
- target preview using View 2 / 45-degree GIF
- top-5 results from multiple systems
- multiple-choice useful-result selection
- 1--5 ratings for the three retrieval systems
- server-side answer saving

Survey labels can later define relaxed relevance sets, making `Relaxed@k` more meaningful.

---

## 4.11 Recommended Reporting Claims

Safe claims:

1. The current pipeline supports semantic-only, K-only, and fused semantic--kinematic retrieval.
2. Qwen improves semantic-only retrieval compared with the normal embedding baseline.
3. Explicit K-menu input is highly discriminative on the cleaned 1004-effect dataset.
4. Richer semantic prompts and richer K menus both improve retrieval quality.
5. K-heavy retrieval works when K input is explicit and aligned; text-to-K generation remains a separate challenge.

Claims to avoid:

1. Do not claim K-only natural-language search is solved.
2. Do not treat target-derived or user-file K as ordinary free-text query K.
3. Do not compare models unless the dataset, query cases, K source, and weights are fixed.

