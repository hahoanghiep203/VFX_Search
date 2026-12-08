# 04e Benchmark Result: Qwen8B + Gemma4 12B-QAT PNG vs JPG

This note summarizes the complete clean999 PNG-vs-JPG benchmark using local Ollama `gemma4:12b-it-qat` for semantic description generation and local Ollama `qwen3-embedding:8b` for semantic embeddings. It follows the same benchmark structure as `04d_benchmark_result_clean999.md`, but compares two visual-input encodings:

- PNG contact-sheet/frame source.
- JPG contact-sheet/frame source converted at JPEG quality 85.

---

## 1. Dataset and Evaluation Configuration

Both benchmark runs evaluated the same **999 cleaned Unity VFX effects** using the same search engine and the same prompt/K-menu benchmark design.

| Item | PNG Run | JPG Run |
| :--- | :--- | :--- |
| Effects | 999 | 999 |
| Semantic VLM | `gemma4:12b-it-qat` | `gemma4:12b-it-qat` |
| Embedding model | `qwen3-embedding:8b` | `qwen3-embedding:8b` |
| Semantic prompt levels | `simple`, `medium`, `complex` | `simple`, `medium`, `complex` |
| K-menu levels | `tags`, `core`, `full` | `tags`, `core`, `full` |
| Total cases | 8,991 | 8,991 |
| Weight settings | 5 | 5 |
| Total search runs | 44,955 | 44,955 |
| Retrieval depth | Top-5 | Top-5 |
| Run folder | `Search BE/benchmark_artifacts/local_ollama_12b_qwen8b_png/png_20260617_163031` | `Search BE/benchmark_artifacts/local_ollama_12b_qwen8b_jpg/jpg_20260618_165822` |

The benchmark crosses:

$$999 \times 3 \times 3 = 8991 \text{ prompt/K cases}$$

Each case is evaluated with five retrieval settings:

| Run Mode | Semantic Weight ($w_S$) | Kinematic Weight ($w_K$) | Meaning |
| :--- | :---: | :---: | :--- |
| **S-only** | `1.0` | `0.0` | Semantic text retrieval only |
| **S70/K30** | `0.7` | `0.3` | Semantic-heavy fusion |
| **S50/K50** | `0.5` | `0.5` | Balanced semantic and K-menu fusion |
| **S30/K70** | `0.3` | `0.7` | K-heavy fusion |
| **K-only** | `0.0` | `1.0` | Structured K-menu retrieval only |

---

## 2. Evaluation Metrics

- **Strict@1**: Exact target prefab appears at rank 1.
- **Strict@3**: Exact target prefab appears within the top 3.
- **MRR@5**: Mean reciprocal rank of the target within the top 5.
- **Avg score**: Average top-1 similarity score.
- **Avg search**: Average wall-clock search time per row.

---

## 3. Overall PNG vs JPG Results

The overall results show that JPG quality 85 is very close to PNG in retrieval accuracy. PNG is slightly stronger in semantic-heavy settings, while the best K-heavy fused setting is effectively identical.

| Source | Run Mode | $w_S$ | $w_K$ | Strict@1 | Strict@3 | MRR@5 | Avg Score | Avg Search |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| PNG | **S-only** | `1.0` | `0.0` | **0.479** | **0.554** | **0.520** | `0.882` | `0.4874s` |
| PNG | **S70/K30** | `0.7` | `0.3` | **0.761** | **0.837** | **0.802** | `0.851` | `1.1097s` |
| PNG | **S50/K50** | `0.5` | `0.5` | **0.881** | **0.938** | **0.910** | `0.843` | `1.1097s` |
| PNG | **S30/K70** | `0.3` | `0.7` | **0.899** | **0.955** | **0.928** | `0.838` | `1.1102s` |
| PNG | **K-only** | `0.0` | `1.0` | **0.843** | **0.931** | **0.887** | `0.833` | `0.6058s` |
| JPG | **S-only** | `1.0` | `0.0` | **0.471** | **0.548** | **0.512** | `0.883` | `0.3513s` |
| JPG | **S70/K30** | `0.7` | `0.3` | **0.742** | **0.820** | **0.784** | `0.852` | `0.7560s` |
| JPG | **S50/K50** | `0.5` | `0.5` | **0.870** | **0.934** | **0.903** | `0.843` | `0.7549s` |
| JPG | **S30/K70** | `0.3` | `0.7` | **0.899** | **0.957** | **0.928** | `0.838` | `0.7554s` |
| JPG | **K-only** | `0.0` | `1.0` | **0.835** | **0.929** | **0.882** | `0.833` | `0.3951s` |

### PNG minus JPG Delta

| Run Mode | Delta Strict@1 | Delta Strict@3 | Delta MRR@5 | Interpretation |
| :--- | ---: | ---: | ---: | :--- |
| **S-only** | `+0.008` | `+0.006` | `+0.008` | PNG is slightly better for pure semantic retrieval. |
| **S70/K30** | `+0.019` | `+0.017` | `+0.018` | PNG has its largest advantage when semantic weight is high. |
| **S50/K50** | `+0.011` | `+0.004` | `+0.007` | PNG remains slightly higher. |
| **S30/K70** | `+0.000` | `-0.002` | `+0.000` | The best fused setting is effectively identical. |
| **K-only** | `+0.008` | `+0.002` | `+0.005` | Small difference, likely from database/K normalization side effects rather than image encoding itself. |

---

## 4. Query and Menu Granularity Analysis

This section isolates S-only performance by semantic prompt level and K-only performance by K-menu detail.

### PNG Granularity

| Granularity Group | Evaluated Cases | Strict@1 | Strict@3 | MRR@5 |
| :--- | :---: | :---: | :---: | :---: |
| **S-only, simple prompt** | 2,997 | **0.006** | **0.023** | **0.015** |
| **S-only, medium prompt** | 2,997 | **0.468** | **0.661** | **0.574** |
| **S-only, complex prompt** | 2,997 | **0.964** | **0.979** | **0.972** |
| **K-only, tags menu** | 2,997 | **0.679** | **0.839** | **0.762** |
| **K-only, core menu** | 2,997 | **0.901** | **0.970** | **0.934** |
| **K-only, full menu** | 2,997 | **0.949** | **0.984** | **0.966** |

### JPG Granularity

| Granularity Group | Evaluated Cases | Strict@1 | Strict@3 | MRR@5 |
| :--- | :---: | :---: | :---: | :---: |
| **S-only, simple prompt** | 2,997 | **0.006** | **0.020** | **0.014** |
| **S-only, medium prompt** | 2,997 | **0.439** | **0.643** | **0.548** |
| **S-only, complex prompt** | 2,997 | **0.968** | **0.981** | **0.975** |
| **K-only, tags menu** | 2,997 | **0.662** | **0.837** | **0.751** |
| **K-only, core menu** | 2,997 | **0.897** | **0.965** | **0.930** |
| **K-only, full menu** | 2,997 | **0.946** | **0.984** | **0.964** |

### Interpretation

Both image formats preserve the same core trend:

- Simple semantic prompts are too broad for exact VFX retrieval.
- Medium prompts become usable but are sensitive to whether the first generated sentence is descriptive or only the prefab name.
- Complex prompts are very strong because they closely match the stored `S.description`.
- K-menu retrieval improves steadily from tags to core fields to full structured menu input.

In this run, many generated descriptions begin with the prefab name as a standalone first sentence. Since the benchmark constructs the medium prompt as the first sentence of `S.description`, some medium prompts become name-like instead of visually descriptive. This should be considered when comparing the medium prompt numbers against earlier runs.

---

## 5. Detailed Breakdown: PNG

The full PNG breakdown across all nine prompt-menu intersections and five retrieval weights is shown below.

| Query Type | $w_S$ | $w_K$ | Strict@1 | Strict@3 | MRR@5 | Avg Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **s-complex__k-core** | `1.0` | `0.0` | 0.964 | 0.979 | 0.972 | 0.923 |
|  | `0.7` | `0.3` | 0.986 | 0.987 | 0.986 | 0.905 |
|  | `0.5` | `0.5` | 0.985 | 0.987 | 0.986 | 0.894 |
|  | `0.3` | `0.7` | 0.979 | 0.987 | 0.983 | 0.882 |
|  | `0.0` | `1.0` | 0.901 | 0.970 | 0.934 | 0.866 |
| **s-complex__k-full** | `1.0` | `0.0` | 0.964 | 0.979 | 0.972 | 0.923 |
|  | `0.7` | `0.3` | 0.986 | 0.987 | 0.986 | 0.908 |
|  | `0.5` | `0.5` | 0.986 | 0.987 | 0.986 | 0.898 |
|  | `0.3` | `0.7` | 0.982 | 0.987 | 0.984 | 0.888 |
|  | `0.0` | `1.0` | 0.949 | 0.984 | 0.966 | 0.874 |
| **s-complex__k-tags** | `1.0` | `0.0` | 0.964 | 0.979 | 0.972 | 0.923 |
|  | `0.7` | `0.3` | 0.983 | 0.987 | 0.985 | 0.870 |
|  | `0.5` | `0.5` | 0.976 | 0.987 | 0.981 | 0.836 |
|  | `0.3` | `0.7` | 0.915 | 0.967 | 0.942 | 0.802 |
|  | `0.0` | `1.0` | 0.679 | 0.839 | 0.762 | 0.758 |
| **s-medium__k-core** | `1.0` | `0.0` | 0.468 | 0.661 | 0.574 | 0.876 |
|  | `0.7` | `0.3` | 0.915 | 0.975 | 0.945 | 0.864 |
|  | `0.5` | `0.5` | 0.966 | 0.985 | 0.976 | 0.864 |
|  | `0.3` | `0.7` | 0.961 | 0.985 | 0.973 | 0.864 |
|  | `0.0` | `1.0` | 0.901 | 0.970 | 0.934 | 0.866 |
| **s-medium__k-full** | `1.0` | `0.0` | 0.468 | 0.661 | 0.574 | 0.876 |
|  | `0.7` | `0.3` | 0.921 | 0.975 | 0.949 | 0.866 |
|  | `0.5` | `0.5` | 0.971 | 0.986 | 0.979 | 0.868 |
|  | `0.3` | `0.7` | 0.969 | 0.986 | 0.978 | 0.870 |
|  | `0.0` | `1.0` | 0.949 | 0.984 | 0.966 | 0.874 |
| **s-medium__k-tags** | `1.0` | `0.0` | 0.468 | 0.661 | 0.574 | 0.876 |
|  | `0.7` | `0.3` | 0.886 | 0.960 | 0.924 | 0.829 |
|  | `0.5` | `0.5` | 0.917 | 0.968 | 0.943 | 0.806 |
|  | `0.3` | `0.7` | 0.848 | 0.945 | 0.898 | 0.785 |
|  | `0.0` | `1.0` | 0.679 | 0.839 | 0.762 | 0.758 |
| **s-simple__k-core** | `1.0` | `0.0` | 0.006 | 0.023 | 0.015 | 0.846 |
|  | `0.7` | `0.3` | 0.424 | 0.584 | 0.514 | 0.815 |
|  | `0.5` | `0.5` | 0.758 | 0.879 | 0.821 | 0.823 |
|  | `0.3` | `0.7` | 0.867 | 0.946 | 0.907 | 0.839 |
|  | `0.0` | `1.0` | 0.901 | 0.970 | 0.934 | 0.866 |
| **s-simple__k-full** | `1.0` | `0.0` | 0.006 | 0.023 | 0.015 | 0.846 |
|  | `0.7` | `0.3` | 0.457 | 0.629 | 0.552 | 0.816 |
|  | `0.5` | `0.5` | 0.830 | 0.936 | 0.882 | 0.826 |
|  | `0.3` | `0.7` | 0.924 | 0.976 | 0.951 | 0.845 |
|  | `0.0` | `1.0` | 0.949 | 0.984 | 0.966 | 0.874 |
| **s-simple__k-tags** | `1.0` | `0.0` | 0.006 | 0.023 | 0.015 | 0.846 |
|  | `0.7` | `0.3` | 0.289 | 0.451 | 0.377 | 0.787 |
|  | `0.5` | `0.5` | 0.537 | 0.728 | 0.635 | 0.772 |
|  | `0.3` | `0.7` | 0.650 | 0.816 | 0.736 | 0.765 |
|  | `0.0` | `1.0` | 0.679 | 0.839 | 0.762 | 0.758 |

---

## 6. Detailed Breakdown: JPG

The full JPG breakdown across all nine prompt-menu intersections and five retrieval weights is shown below.

| Query Type | $w_S$ | $w_K$ | Strict@1 | Strict@3 | MRR@5 | Avg Score |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **s-complex__k-core** | `1.0` | `0.0` | 0.968 | 0.981 | 0.975 | 0.922 |
|  | `0.7` | `0.3` | 0.987 | 0.987 | 0.987 | 0.905 |
|  | `0.5` | `0.5` | 0.985 | 0.987 | 0.986 | 0.893 |
|  | `0.3` | `0.7` | 0.972 | 0.984 | 0.979 | 0.882 |
|  | `0.0` | `1.0` | 0.897 | 0.965 | 0.930 | 0.867 |
| **s-complex__k-full** | `1.0` | `0.0` | 0.968 | 0.981 | 0.975 | 0.922 |
|  | `0.7` | `0.3` | 0.987 | 0.987 | 0.987 | 0.908 |
|  | `0.5` | `0.5` | 0.986 | 0.987 | 0.986 | 0.898 |
|  | `0.3` | `0.7` | 0.979 | 0.987 | 0.983 | 0.888 |
|  | `0.0` | `1.0` | 0.946 | 0.984 | 0.964 | 0.874 |
| **s-complex__k-tags** | `1.0` | `0.0` | 0.968 | 0.981 | 0.975 | 0.922 |
|  | `0.7` | `0.3` | 0.983 | 0.987 | 0.985 | 0.870 |
|  | `0.5` | `0.5` | 0.973 | 0.987 | 0.979 | 0.835 |
|  | `0.3` | `0.7` | 0.912 | 0.970 | 0.941 | 0.801 |
|  | `0.0` | `1.0` | 0.662 | 0.837 | 0.751 | 0.758 |
| **s-medium__k-core** | `1.0` | `0.0` | 0.439 | 0.643 | 0.548 | 0.876 |
|  | `0.7` | `0.3` | 0.917 | 0.968 | 0.942 | 0.863 |
|  | `0.5` | `0.5` | 0.961 | 0.985 | 0.973 | 0.863 |
|  | `0.3` | `0.7` | 0.956 | 0.983 | 0.968 | 0.864 |
|  | `0.0` | `1.0` | 0.897 | 0.965 | 0.930 | 0.867 |
| **s-medium__k-full** | `1.0` | `0.0` | 0.439 | 0.643 | 0.548 | 0.876 |
|  | `0.7` | `0.3` | 0.926 | 0.972 | 0.948 | 0.866 |
|  | `0.5` | `0.5` | 0.968 | 0.986 | 0.977 | 0.868 |
|  | `0.3` | `0.7` | 0.969 | 0.987 | 0.977 | 0.870 |
|  | `0.0` | `1.0` | 0.946 | 0.984 | 0.964 | 0.874 |
| **s-medium__k-tags** | `1.0` | `0.0` | 0.439 | 0.643 | 0.548 | 0.876 |
|  | `0.7` | `0.3` | 0.882 | 0.951 | 0.917 | 0.829 |
|  | `0.5` | `0.5` | 0.920 | 0.975 | 0.947 | 0.806 |
|  | `0.3` | `0.7` | 0.869 | 0.956 | 0.910 | 0.784 |
|  | `0.0` | `1.0` | 0.662 | 0.837 | 0.751 | 0.758 |
| **s-simple__k-core** | `1.0` | `0.0` | 0.006 | 0.020 | 0.014 | 0.851 |
|  | `0.7` | `0.3` | 0.360 | 0.543 | 0.458 | 0.818 |
|  | `0.5` | `0.5` | 0.728 | 0.871 | 0.803 | 0.824 |
|  | `0.3` | `0.7` | 0.864 | 0.952 | 0.908 | 0.839 |
|  | `0.0` | `1.0` | 0.897 | 0.965 | 0.930 | 0.867 |
| **s-simple__k-full** | `1.0` | `0.0` | 0.006 | 0.020 | 0.014 | 0.851 |
|  | `0.7` | `0.3` | 0.394 | 0.586 | 0.498 | 0.819 |
|  | `0.5` | `0.5` | 0.785 | 0.922 | 0.853 | 0.827 |
|  | `0.3` | `0.7` | 0.929 | 0.977 | 0.952 | 0.844 |
|  | `0.0` | `1.0` | 0.946 | 0.984 | 0.964 | 0.874 |
| **s-simple__k-tags** | `1.0` | `0.0` | 0.006 | 0.020 | 0.014 | 0.851 |
|  | `0.7` | `0.3` | 0.245 | 0.400 | 0.330 | 0.789 |
|  | `0.5` | `0.5` | 0.523 | 0.703 | 0.622 | 0.772 |
|  | `0.3` | `0.7` | 0.644 | 0.821 | 0.734 | 0.764 |
|  | `0.0` | `1.0` | 0.662 | 0.837 | 0.751 | 0.758 |

---

## 7. Execution Performance

| Timing Field | PNG | JPG |
| :--- | ---: | ---: |
| Total execution time | `72,766s` (~20.2h wall) | `55,333.22s` (~15.4h) |
| Database stage | `31,931s` (~8.9h wall) | `27,344.32s` (~7.6h) |
| Qwen embedding stage | `186.68s` | `142.09s` |
| Case generation stage | `1.19s` | `1.27s` |
| Benchmark stage | `40,642.32s` (~11.3h) | `27,845.37s` (~7.7h) |
| Average search time | `0.8846s` | `0.6025s` |

The PNG run was paused and resumed during database construction. The benchmark-generated timing file reports only the final resume process for the PNG database stage (`11,064.17s`, or ~3.1h), so the table above uses log-derived wall time instead. The source database was built across three processes from `2026-06-17 16:30:31` to `2026-06-18 01:22:42`; per-effect JSON timestamps span `31,893s` (~8.9h). If obvious pause gaps are capped out, the active database-build estimate is approximately `30,803-31,344s` (~8.6-8.7h).

The JPG benchmark appears to be a cleaner uninterrupted run, so its timing file is more directly usable. Since both runs used the same model family and local runtime, timing should still be interpreted as a practical local-run measurement rather than a pure image-format efficiency result.

---

## 8. Main Conclusions

1. **JPG quality 85 is viable for this benchmark.** Across the main settings, JPG is within approximately 0.0 to 1.9 Strict@1 percentage points of PNG.
2. **The best overall setting remains S30/K70.** Both PNG and JPG reach `Strict@1 = 0.899` and `MRR@5 = 0.928` at `w_S=0.3,w_K=0.7`.
3. **Semantic-heavy settings slightly prefer PNG.** PNG is higher than JPG for S-only, S70/K30, and S50/K50.
4. **K-menu detail remains highly discriminative.** Full K-only reaches `0.949` Strict@1 for PNG and `0.946` Strict@1 for JPG.
5. **Medium-prompt results should be read carefully.** Because the medium prompt is created from the first sentence of `S.description`, descriptions that begin with the prefab name can make medium prompts less descriptive than intended.

Overall, the PNG-vs-JPG comparison supports using compressed JPG frame/contact-sheet inputs for faster storage and practical workflows, while retaining PNG when maximum semantic-description fidelity is preferred.
