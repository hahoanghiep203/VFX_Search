# 04d Benchmark Result: Clean999 S/K Retrieval

This note summarizes the complete clean999 benchmark run (`clean.local_gemma4_31b_qwen` database with `qwen3-embedding:4b` retrieval). It serves as the paper-ready result section for the final report/thesis.

---

## 1. Dataset and Evaluation Configuration

The benchmark evaluated **999 cleaned Unity VFX effects** using the local search engine. The configuration of the run is summarized below:

- **Effects**: 999
- **Semantic VLM**: `gemma4:12b` (local Ollama)
- **Embedding Model**: `qwen3-embedding:4b` (local Ollama, 2560 dimensions)
- **Semantic Prompt Levels**: 3 (`simple`, `medium`, `complex`)
- **K-menu Levels**: 3 (`tags`, `core`, `full`)
- **Total Cases**: 8,991 cases (`999 effects * 3 * 3`)
- **Weight Settings**: 5 (`S-only`, `S70/K30`, `S50/K50`, `S30/K70`, `K-only`)
- **Total Search Runs**: 44,955 searches (`8991 cases * 5`)
- **Retrieval Depth**: Top-5

---

## 2. Evaluation Metrics

- **Strict@1**: Exact target prefab appears at rank 1.
- **Strict@3**: Exact target prefab appears within the top 3.
- **MRR@5**: Mean reciprocal rank of the target within the top 5.
- **Avg score**: Average top-1 similarity score.

---

## 3. Overall Weight Comparison Results

The overall performance across all 44,955 search runs for the Qwen embedding configuration is summarized below:

| Run Mode | Semantic Weight ($w_S$) | Kinematic Weight ($w_K$) | Strict@1 | Strict@3 | MRR@5 | Avg Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **S-only** | `1.0` | `0.0` | **0.501** | **0.575** | **0.540** | `0.886` |
| **S70/K30** | `0.7` | `0.3` | **0.737** | **0.802** | **0.772** | `0.852` |
| **S50/K50** | `0.5` | `0.5` | **0.865** | **0.925** | **0.896** | `0.842` |
| **S30/K70** | `0.3` | `0.7` | **0.898** | **0.956** | **0.928** | `0.836` |
| **K-only** | `0.0` | `1.0` | **0.824** | **0.924** | **0.875** | `0.831` |

---

## 4. Query and Menu Granularity Analysis

Analyzing performance by granularity level highlights the effect of input detail on retrieval success:

| Granularity Group | Evaluated Cases | Strict@1 | Strict@3 | MRR@5 |
| :--- | :---: | :---: | :---: | :---: |
| **S-only, simple prompt** | 2,997 | **0.006** | **0.018** | **0.013** |
| **S-only, medium prompt** | 2,997 | **0.537** | **0.731** | **0.640** |
| **S-only, complex prompt**| 2,997 | **0.959** | **0.977** | **0.967** |
| **K-only, tags menu** | 2,997 | **0.669** | **0.837** | **0.755** |
| **K-only, core menu** | 2,997 | **0.873** | **0.954** | **0.914** |
| **K-only, full menu** | 2,997 | **0.932** | **0.982** | **0.957** |

---

## 5. Detailed Breakdown (All 9 Combinations)

The complete breakdown of the 9 prompt-menu intersections across all 5 retrieval settings is shown below:

| Query Type | wS | wK | Strict@1 | Strict@3 | MRR@5 | Avg Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **s-complex__k-core** | `1.0` | `0.0` | 0.959 | 0.977 | 0.967 | 0.924 |
| | `0.7` | `0.3` | 0.987 | 0.987 | 0.987 | 0.905 |
| | `0.5` | `0.5` | 0.986 | 0.987 | 0.986 | 0.893 |
| | `0.3` | `0.7` | 0.975 | 0.986 | 0.980 | 0.881 |
| | `0.0` | `1.0` | 0.873 | 0.954 | 0.914 | 0.865 |
| **s-complex__k-full** | `1.0` | `0.0` | 0.959 | 0.977 | 0.967 | 0.924 |
| | `0.7` | `0.3` | 0.987 | 0.987 | 0.987 | 0.908 |
| | `0.5` | `0.5` | 0.987 | 0.987 | 0.987 | 0.897 |
| | `0.3` | `0.7` | 0.981 | 0.987 | 0.984 | 0.887 |
| | `0.0` | `1.0` | 0.932 | 0.982 | 0.957 | 0.872 |
| **s-complex__k-tags** | `1.0` | `0.0` | 0.959 | 0.977 | 0.967 | 0.924 |
| | `0.7` | `0.3` | 0.984 | 0.987 | 0.985 | 0.869 |
| | `0.5` | `0.5` | 0.973 | 0.987 | 0.980 | 0.833 |
| | `0.3` | `0.7` | 0.925 | 0.976 | 0.949 | 0.798 |
| | `0.0` | `1.0` | 0.669 | 0.837 | 0.755 | 0.754 |
| **s-medium__k-core** | `1.0` | `0.0` | 0.537 | 0.731 | 0.640 | 0.883 |
| | `0.7` | `0.3` | 0.942 | 0.970 | 0.956 | 0.870 |
| | `0.5` | `0.5` | 0.970 | 0.982 | 0.977 | 0.868 |
| | `0.3` | `0.7` | 0.959 | 0.979 | 0.970 | 0.866 |
| | `0.0` | `1.0` | 0.873 | 0.954 | 0.914 | 0.865 |
| **s-medium__k-full** | `1.0` | `0.0` | 0.537 | 0.731 | 0.640 | 0.883 |
| | `0.7` | `0.3` | 0.947 | 0.974 | 0.960 | 0.873 |
| | `0.5` | `0.5` | 0.972 | 0.985 | 0.979 | 0.872 |
| | `0.3` | `0.7` | 0.972 | 0.986 | 0.979 | 0.872 |
| | `0.0` | `1.0` | 0.932 | 0.982 | 0.957 | 0.872 |
| **s-medium__k-tags** | `1.0` | `0.0` | 0.537 | 0.731 | 0.640 | 0.883 |
| | `0.7` | `0.3` | 0.919 | 0.966 | 0.943 | 0.835 |
| | `0.5` | `0.5` | 0.938 | 0.975 | 0.957 | 0.809 |
| | `0.3` | `0.7` | 0.892 | 0.960 | 0.926 | 0.784 |
| | `0.0` | `1.0` | 0.669 | 0.837 | 0.755 | 0.754 |
| **s-simple__k-core** | `1.0` | `0.0` | 0.006 | 0.018 | 0.013 | 0.852 |
| | `0.7` | `0.3` | 0.318 | 0.480 | 0.405 | 0.813 |
| | `0.5` | `0.5` | 0.691 | 0.840 | 0.769 | 0.818 |
| | `0.3` | `0.7` | 0.844 | 0.944 | 0.895 | 0.835 |
| | `0.0` | `1.0` | 0.873 | 0.954 | 0.914 | 0.865 |
| **s-simple__k-full** | `1.0` | `0.0` | 0.006 | 0.018 | 0.013 | 0.852 |
| | `0.7` | `0.3` | 0.331 | 0.515 | 0.429 | 0.814 |
| | `0.5` | `0.5` | 0.745 | 0.886 | 0.817 | 0.820 |
| | `0.3` | `0.7` | 0.896 | 0.973 | 0.934 | 0.840 |
| | `0.0` | `1.0` | 0.932 | 0.982 | 0.957 | 0.872 |
| **s-simple__k-tags** | `1.0` | `0.0` | 0.006 | 0.018 | 0.013 | 0.852 |
| | `0.7` | `0.3` | 0.219 | 0.355 | 0.295 | 0.784 |
| | `0.5` | `0.5` | 0.520 | 0.699 | 0.614 | 0.765 |
| | `0.3` | `0.7` | 0.641 | 0.816 | 0.731 | 0.757 |
| | `0.0` | `1.0` | 0.669 | 0.837 | 0.755 | 0.754 |

---

## 6. Execution Performance

- **Total Execution Time**: 19,651.15 seconds (~5.4 hours)
- **Average Matching Latency**: 0.3098 seconds per query
- **Database Re-embedding**: 579.82 seconds
