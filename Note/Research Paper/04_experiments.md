# Section 4: Experiments and Benchmark Results

This file is the current experiment note for the final report. It reflects the latest benchmark run (`clean.local_gemma4_31b_qwen` database with `qwen3-embedding:4b` retrieval) on the cleaned 999-effect dataset.

---

## 4.1 Evaluation Goal

The benchmark evaluates whether a Unity VFX prefab can be retrieved using three different search modes:

| Mode | Meaning |
| --- | --- |
| `S only` | Search with semantic text embedding only |
| `K only` | Search with structured K-menu / kinematic input only |
| `S + K` | Search with weighted fusion of semantic and kinematic distances |

The main questions addressed are:
- How much does richer text help semantic retrieval?
- How much does richer K-menu input help kinematic retrieval?
- What is the performance of local `qwen3-embedding:4b` in the semantic channel?
- Which fusion weight configuration yields the strongest retrieval accuracy?

---

## 4.2 Dataset and Artifacts

The benchmark uses the cleaned 999-effect dataset.

| Item | Value |
| --- | ---: |
| Clean effects | 999 |
| Semantic prompt levels | 3 |
| K-menu levels | 3 |
| Prompt/K cases | 8991 |
| Retrieval settings | 5 |
| Rows per full benchmark | 44955 |
| Top-k | 5 |

Main artifacts:

| Artifact | Path |
| --- | --- |
| Database | `Search BE/benchmark_artifacts/database.clean.local_gemma4_31b_qwen.qwen3_embedding_4b.generated.json` |
| Prompt/K cases | `Search BE/benchmark_artifacts/prompt_k_cases_clean.local_gemma4_31b_qwen.s3_k3.json` |
| Raw benchmark | `Search BE/benchmark_artifacts/benchmark_prompt_k_clean.local_gemma4_31b_qwen.qwen.s3_k3.raw.json` |
| Combined summary | `Search BE/benchmark_artifacts/benchmark_prompt_k_clean.local_gemma4_31b_qwen.summary.md` |

The database descriptions were generated from contact-sheet visual evidence using local Ollama `gemma4:12b`. The database re-embeds these descriptions with local Ollama `qwen3-embedding:4b`.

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

$$999 \times 3 \times 3 = 8991 \text{ cases}$$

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
| `Avg score` | Average top-1 similarity score |

---

## 4.6 Main Result: Qwen Embedding Benchmark

This table displays the retrieval accuracy results using the Qwen embedding path across all 44,955 search runs:

| Run | wS | wK | Strict@1 | Strict@3 | MRR@5 | Avg score |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| qwen | 1.0 | 0.0 | 0.501 | 0.575 | 0.540 | 0.886 |
| qwen | 0.7 | 0.3 | 0.737 | 0.802 | 0.772 | 0.852 |
| qwen | 0.5 | 0.5 | 0.865 | 0.925 | 0.896 | 0.842 |
| qwen | 0.3 | 0.7 | 0.898 | 0.956 | 0.928 | 0.836 |
| qwen | 0.0 | 1.0 | 0.824 | 0.924 | 0.875 | 0.831 |

### Interpretation

The hybrid S+K configuration outperforms both single-channel baselines:
- **S-only Baseline**: Achieves `50.1%` Strict@1 accuracy.
- **K-only Baseline**: Achieves `82.4%` Strict@1 accuracy.
- **Fusion Success**: Fusing semantic and kinematic distance at `wS=0.3` / `wK=0.7` achieves the highest overall Strict@1 accuracy of **`89.8%`** and Strict@3 accuracy of **`95.6%`** with a Mean Reciprocal Rank of **`0.928`**.

---

## 4.7 Prompt and K-Menu Granularity

The row-level granularity analysis demonstrates how input complexity influences retrieval quality:

| Granularity Group | Evaluated Cases | Strict@1 | Strict@3 | MRR@5 |
| --- | ---: | :---: | :---: | :---: |
| S-only, simple prompt | 2,997 | 0.006 | 0.018 | 0.013 |
| S-only, medium prompt | 2,997 | 0.537 | 0.731 | 0.640 |
| S-only, complex prompt | 2,997 | 0.959 | 0.977 | 0.967 |
| K-only, tags menu | 2,997 | 0.669 | 0.837 | 0.755 |
| K-only, core menu | 2,997 | 0.873 | 0.954 | 0.914 |
| K-only, full menu | 2,997 | 0.932 | 0.982 | 0.957 |

### Interpretation

- **Semantic Granularity**: Short, simple visual prompts perform poorly (`0.6%` Strict@1) because they lack visual detail. Medium sentences improve retrieval to `53.7%`, and complete complex semantic descriptions achieve a strong `95.9%` Strict@1, showing that visual description depth is highly critical for semantic models.
- **Kinematic Granularity**: As K-menu input detail scales from tags to core fields to full curves, retrieval accuracy climbs from `66.9%` to `93.2%` Strict@1, highlighting that structured menu fields are highly discriminative.
- **Fusion Compensation**: Fusing simple text prompts with full K-menu fields at `wS=0.3 / wK=0.7` recovers retrieval performance to **`89.6%`**, validating that the kinematic channel effectively compensates for vague text queries.

---

## 4.8 Why K-Heavy Works Here

The high kinematic channel performance in this benchmark highlights that explicit K-menu options are mathematically discriminative. It isolates the quality of stored K structures and distance functions from the noisier task of natural-language-to-K translation. Under interactive use, exposing structured sliders and dropdowns in the search interface guarantees strong search capabilities.

---

## 4.9 Pipeline Timing

- **Total Execution Time**: 19,651.15 seconds (~5.4 hours)
- **Average Search Latency**: 0.3098 seconds per query
- **Database Re-embedding**: 579.82 seconds
