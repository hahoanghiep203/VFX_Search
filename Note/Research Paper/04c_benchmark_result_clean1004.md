# 04c Benchmark Result: Clean1004 S/K Retrieval

This note summarizes the complete clean1004 benchmark. It should be treated as the main paper-ready result section and shortened later for the final report. Older Full44 experiments should be presented only as diagnostics for text-to-K and oracle-K behavior.

---

## 1. Dataset Used in This Benchmark

The benchmark uses the cleaned 1004-effect Unity VFX dataset. Each item is a Unity VFX prefab/effect that has:

| Data type | Meaning |
| --- | --- |
| VFX prefab identity | The Unity prefab/effect name and stable target id used for retrieval evaluation. |
| Rendered visual evidence | Contact-sheet frames captured from the Unity CLI pipeline. These images show how the effect evolves over time and from the selected camera view. |
| Semantic description `S` | A generated natural-language description of the VFX. In this run, descriptions were generated with Google AI Studio Gemma 4 31B from the rendered visual evidence. |
| Multi-K raw data | Runtime and visual/kinematic measurements recorded from Unity, including tags, shape cues, color cues, motion cues, spatial behavior, timing, density, and other measurable properties. |
| Normalized K menu | A structured search menu derived from Multi-K fields. This is the final kinematic/attribute input used by K-only and S+K benchmark modes. |

The clean1004 benchmark contains:

| Item | Value |
| --- | ---: |
| Effects | 1004 |
| Semantic prompt levels | 3 |
| K-menu levels | 3 |
| Prompt/K cases | 9036 |
| Retrieval weight settings | 5 |
| Rows per embedding benchmark | 45180 |
| Retrieval depth | Top-5 |

The benchmark is built from `1004 effects x 3 semantic prompt levels x 3 K-menu levels = 9036` query cases. Each query case is evaluated with five search weights:

| Setting | wS | wK | Meaning |
| --- | ---: | ---: | --- |
| S-only | 1.0 | 0.0 | Semantic text retrieval only. |
| S70/K30 | 0.7 | 0.3 | Semantic-heavy fusion. |
| S50/K50 | 0.5 | 0.5 | Balanced semantic and K-menu fusion. |
| S30/K70 | 0.3 | 0.7 | K-heavy fusion. |
| K-only | 0.0 | 1.0 | Structured K-menu retrieval only. |

Two embedding/database variants are compared:

| Run | Semantic embedding path | Database |
| --- | --- | --- |
| normal | Existing Search BE embedding path | `database.clean1004.cloud_gemma4_31b.generated.json` |
| qwen | Ollama `qwen3-embedding:4b` | `database.clean1004.cloud_gemma4_31b.qwen3_embedding_4b.generated.json` |

Important scope note: this benchmark uses explicit `user-file` K-menu inputs generated from the target records. Therefore, the K-only and S+K results test whether the normalized K representation is discriminative when a user or interface provides aligned K fields. This partially supports the K-menu workflow, where users choose behavior facets directly. It does not prove that arbitrary free text can already be converted into perfect K automatically.

---

## 2. Evaluation Metrics

| Metric | Meaning |
| --- | --- |
| Strict@1 | The exact target effect appears at rank 1. |
| Strict@3 | The exact target effect appears within the top 3. |
| MRR@5 | Mean reciprocal rank of the exact target within the top 5. Higher means the target appears earlier. |
| Avg score | Average retrieval similarity score reported by the benchmark. Higher means the retrieved result is closer under the configured scoring function. |
| Avg distance | Average retrieval distance. Lower means closer matching. |

In this automatic benchmark, strict and relaxed target labels are effectively the same because the case file is built around exact known target ids. Human survey labels are still needed to evaluate visually acceptable alternatives that are not the exact prefab.

---

## 3. Overall Result Table

| Run | wS | wK | Rows | Strict@1 | Strict@3 | MRR@5 | Avg score | Avg distance |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| normal | 1.0 | 0.0 | 9036 | 0.445 | 0.505 | 0.477 | 0.763 | 0.237 |
| normal | 0.7 | 0.3 | 9036 | 0.689 | 0.791 | 0.745 | 0.757 | 0.243 |
| normal | 0.5 | 0.5 | 9036 | 0.894 | 0.954 | 0.924 | 0.775 | 0.225 |
| normal | 0.3 | 0.7 | 9036 | 0.933 | 0.975 | 0.955 | 0.799 | 0.201 |
| normal | 0.0 | 1.0 | 9036 | 0.882 | 0.957 | 0.918 | 0.839 | 0.161 |
| qwen | 1.0 | 0.0 | 9036 | 0.465 | 0.562 | 0.516 | 0.895 | 0.105 |
| qwen | 0.7 | 0.3 | 9036 | 0.804 | 0.879 | 0.843 | 0.865 | 0.135 |
| qwen | 0.5 | 0.5 | 9036 | 0.907 | 0.958 | 0.933 | 0.855 | 0.145 |
| qwen | 0.3 | 0.7 | 9036 | 0.924 | 0.971 | 0.948 | 0.848 | 0.152 |
| qwen | 0.0 | 1.0 | 9036 | 0.882 | 0.957 | 0.918 | 0.839 | 0.161 |

The strongest aggregate exact-retrieval result is the normal S30/K70 setting, with Strict@1 = 0.933, Strict@3 = 0.975, and MRR@5 = 0.955. The strongest Qwen fused setting is also S30/K70, with Strict@1 = 0.924, Strict@3 = 0.971, and MRR@5 = 0.948.

The K-only result is identical for normal and Qwen because K-only does not use semantic embeddings. It reaches Strict@1 = 0.882 and Strict@3 = 0.957 across all K-menu levels.

---

## 4. Normal vs Qwen Embedding Comparison

| wS | wK | Delta Strict@1 | Delta Strict@3 | Delta MRR@5 | Delta Avg score |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1.0 | 0.0 | +0.020 | +0.057 | +0.039 | +0.132 |
| 0.7 | 0.3 | +0.115 | +0.088 | +0.099 | +0.108 |
| 0.5 | 0.5 | +0.013 | +0.005 | +0.009 | +0.081 |
| 0.3 | 0.7 | -0.010 | -0.004 | -0.007 | +0.049 |
| 0.0 | 1.0 | 0.000 | 0.000 | 0.000 | 0.000 |

Qwen improves the semantic side of the system. The largest exact-rank gain appears in S70/K30, where Strict@1 improves from 0.689 to 0.804. This means the Qwen embedding is most helpful when semantic text still has a large role in the final distance.

The Qwen advantage becomes smaller when K has more weight. At S30/K70, the normal run is slightly higher on exact-rank metrics, while Qwen still keeps a higher average score. This suggests that once explicit K-menu fields dominate the search, embedding choice becomes less important than K normalization and K weighting.

---

## 5. Semantic Prompt Granularity

This table isolates S-only retrieval with `wS=1.0,wK=0.0`.

| Run | Prompt level | Rows | Strict@1 | Strict@3 | MRR@5 | Avg score |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| normal | simple | 3012 | 0.002 | 0.010 | 0.008 | 0.665 |
| normal | medium | 3012 | 0.332 | 0.504 | 0.424 | 0.624 |
| normal | complex | 3012 | 1.000 | 1.000 | 1.000 | 1.000 |
| qwen | simple | 3012 | 0.012 | 0.024 | 0.020 | 0.851 |
| qwen | medium | 3012 | 0.493 | 0.707 | 0.607 | 0.879 |
| qwen | complex | 3012 | 0.889 | 0.954 | 0.922 | 0.955 |

The result shows that short semantic prompts are not enough for reliable exact VFX retrieval. Simple prompts often contain only broad labels such as fire, smoke, slash, glow, or magic. Those labels are shared by many effects, so the embedding space cannot reliably separate the exact target.

Medium prompts become usable because they add more visual and behavioral detail. Qwen improves this setting strongly: Strict@1 rises from 0.332 to 0.493, and Strict@3 rises from 0.504 to 0.707.

Complex prompts are strongest because they resemble full generated descriptions. The normal run reaches perfect exact retrieval in this subset, while Qwen reaches Strict@1 = 0.889 and Strict@3 = 0.954. This does not mean normal embeddings are universally better; it means the normal embedding/database path was especially aligned with these generated descriptions in this benchmark configuration.

Example semantic prompt levels:

| Level | Example |
| --- | --- |
| simple | `blue magic shield` |
| medium | `A blue circular shield expands outward with glowing particles.` |
| complex | `A bright blue magical barrier forms as a circular aura, expands from the center, emits small spark particles, then fades gradually as a defensive effect.` |

The report should explain that these levels intentionally measure how much semantic detail the search system receives.

---

## 6. K-Menu Granularity

This table isolates K-only retrieval with `wS=0.0,wK=1.0`.

| K-menu level | Rows | Strict@1 | Strict@3 | MRR@5 | Avg score |
| --- | ---: | ---: | ---: | ---: | ---: |
| tags | 3012 | 0.736 | 0.886 | 0.809 | 0.759 |
| core | 3012 | 0.935 | 0.984 | 0.958 | 0.875 |
| full | 3012 | 0.974 | 1.000 | 0.986 | 0.883 |

K-menu detail has a direct effect on retrieval accuracy. Tags-only search is useful but broad. It captures genre-like properties such as fire, projectile, glow, beam, explosion, slash, magic, smoke, and similar labels, but many VFX share the same tags.

Core K-menu search is much more discriminative because it includes stronger structured descriptors, such as shape, motion, color behavior, temporal behavior, spatial pattern, density, and high-level runtime cues.

Full K-menu search performs best, reaching Strict@1 = 0.974 and Strict@3 = 1.000. This supports the design decision to expose a K menu in the search interface: when users can provide structured visual/kinematic constraints, the search space can be narrowed much more effectively than with broad text tags alone.

Example K-menu levels:

| Level | Example |
| --- | --- |
| tags | `type: shield`, `element: magic`, `color: blue`, `motion: expand` |
| core | `shape: circle`, `role: aura`, `duration: medium`, `speed: slow`, `motion: expand`, `color: blue` |
| full | `countCurve: sustain`, `componentCount: multi`, plus the core fields above |

In final wording, define K as recordable runtime behavior exposed through choices. K-menu search is not a hidden replacement for text; it is a faceted behavioral refinement surface.

---

## 7. Selected Qwen Fusion Results

The full grid is large. The following rows show representative high-value combinations from the Qwen run.

| Prompt | K level | wS | wK | Strict@1 | Strict@3 | MRR@5 | Avg score |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| simple | full | 0.5 | 0.5 | 0.893 | 0.967 | 0.932 | 0.838 |
| simple | full | 0.3 | 0.7 | 0.959 | 0.996 | 0.977 | 0.856 |
| medium | full | 0.7 | 0.3 | 0.950 | 0.991 | 0.971 | 0.874 |
| medium | full | 0.5 | 0.5 | 0.989 | 0.999 | 0.994 | 0.876 |
| medium | full | 0.3 | 0.7 | 0.989 | 1.000 | 0.994 | 0.879 |
| complex | full | 0.7 | 0.3 | 0.992 | 0.998 | 0.995 | 0.932 |
| complex | full | 0.5 | 0.5 | 0.997 | 1.000 | 0.998 | 0.918 |
| complex | full | 0.3 | 0.7 | 0.995 | 1.000 | 0.997 | 0.904 |

This subset shows how S and K compensate for each other. A simple prompt alone is weak, but simple text plus full K at S30/K70 reaches Strict@1 = 0.959. Medium or complex text with full K reaches near-perfect top-3 retrieval. This suggests the most practical user interface is not pure text search or pure menu search, but a combined interface where the user can write a short description and optionally refine the result with structured K filters.

---

## 8. Result Analysis

### 8.1 S-only Search

S-only retrieval depends heavily on the amount and quality of semantic text. A VFX effect is often visually specific but linguistically ambiguous. For example, many effects can be described as "orange fire projectile" or "blue magic burst." Without extra details about motion, shape, timing, density, trail behavior, expansion, or disappearance, exact target retrieval is difficult.

The benchmark confirms this. Simple S-only prompts produce very low exact retrieval. Medium prompts are much better, and complex prompts become strong. Therefore, semantic search is useful, but it should be supported by better prompt generation, user guidance, or additional structured controls.

### 8.2 K-only Search

K-only retrieval performs strongly because the K menu contains structured properties that separate visually similar text categories. Two effects can both be "fire attacks" but differ in trajectory, emission pattern, duration, spread, density, color distribution, shape, and temporal evolution. These differences are exactly what K is designed to represent.

The result supports the core idea of semantic-kinematic retrieval: semantic text captures what the effect is, while K captures how the effect behaves.

### 8.3 S+K Fusion

Fusion improves robustness because S and K fail in different ways. S can match high-level meaning but may confuse effects with similar names or themes. K can match structured behavior but may miss intent or gameplay meaning. Weighted fusion lets the system combine both.

The best aggregate setting is K-heavy fusion, especially S30/K70. This does not mean text is unimportant. It means that in this benchmark, the K menu is explicit and highly aligned with the target. In a real user search, the best weight may depend on whether the user gives a detailed natural-language prompt, a precise K menu, or only a few broad tags.

### 8.4 Why Previous K-Heavy Results Could Look Worse

Earlier experiments showed cases where higher K weight reduced Strict@3 or Relaxed@5. The clean1004 prompt/K-menu benchmark clarifies the likely reason: K works well when query K is accurate and normalized, but it can hurt retrieval when query K is generated poorly from text or does not match the database K format.

Therefore, low K-heavy performance is not necessarily evidence that K is weak. It can also indicate a query-construction problem. This benchmark separates that issue by using explicit K-menu inputs. The practical conclusion is that users should be allowed to select K facets directly after an initial text search.

---

## 9. Claims Supported by This Result

The clean1004 benchmark supports the following claims:

1. A 1004-effect VFX retrieval benchmark can be built from Unity-captured visual evidence, generated semantic descriptions, and normalized Multi-K data.
2. S-only semantic retrieval is sensitive to prompt detail; richer descriptions substantially improve exact retrieval.
3. Explicit K-menu retrieval is highly discriminative, especially when core or full K fields are used.
4. S+K fusion is stronger than S-only in most practical settings, especially when query text is short or medium length.
5. Qwen3-Embedding-4B improves the semantic channel compared with the normal embedding path, especially in semantic-heavy settings.
6. The system should expose both natural-language search and K-menu refinement, because they solve different parts of the retrieval problem.
7. The intended workflow is text-first search followed by K-menu filtering/refinement, similar to common search and media-browsing interfaces.

---

## 10. Limitations

This result should be reported with several limitations:

| Limitation | Explanation |
| --- | --- |
| Exact-id evaluation | The automatic benchmark checks whether the exact target prefab is retrieved. It does not fully measure whether visually similar alternatives are acceptable to users. |
| Explicit K input | K-menu queries are generated from target records. This tests K discriminativeness, not automatic free-text-to-K generation. |
| Dataset quality | The clean1004 dataset is cleaner than the raw 1k+ set, but it may still contain weak captures, near-duplicates, unclear effects, or effects whose visual evidence is incomplete. |
| Dataset licensing / IP | If assets are crawled from internet sources or multiple collections, the report should clarify that they are used for internal research/benchmarking and should not be redistributed without license review. |
| Dataset bias | Multiple collections increase diversity but can introduce uneven categories, inconsistent quality, naming bias, and duplicated or near-duplicated effects. |
| Model dependency | Semantic descriptions were generated by Gemma 4 31B. Different VLMs may produce different S quality and therefore different S-only results. |
| No human relevance labels yet | Human survey evaluation is still required to validate relaxed visual similarity and usefulness. |

---

## 11. Paper-Ready Summary

The clean1004 benchmark evaluates VFX retrieval over 1004 Unity effects using semantic descriptions, normalized kinematic K-menu data, and weighted S/K fusion. The benchmark contains 9036 prompt/K query cases and 45180 retrieval rows per embedding configuration. Results show that S-only retrieval depends strongly on prompt detail, while explicit K-menu retrieval is highly discriminative. Full K-only search reaches Strict@1 = 0.974 and Strict@3 = 1.000, and the best aggregate fused setting reaches Strict@1 = 0.933 with S30/K70. Qwen3-Embedding-4B improves the semantic channel, especially in S-only and S70/K30 settings. These results support a combined semantic-kinematic search interface where users begin with text and refine results with structured K controls.

---

## 12. Conclusion for S and K

The clean1004 benchmark supports the main hypothesis, but with one important condition: S and K improve different parts of retrieval.

Increasing the quality/detail of `S` improves exact target accuracy, especially for `@1`. In S-only search, simple semantic prompts are weak, medium prompts are much stronger, and complex VLM-generated descriptions produce the strongest exact-match retrieval. This means semantic text is useful for identifying the intended effect when the description contains enough visual and behavioral detail.

Increasing the amount/detail of `K` improves top-k retrieval coverage and similarity, especially for `@3` and `@5`. Tags-only K is useful but broad, while core/full K menus retrieve the correct or highly similar effect much more reliably. Full K-only reaches Strict@3 = 1.000 in this benchmark, showing that structured kinematic/visual attributes are strong for narrowing the result list to similar effects.

Therefore, the practical conclusion is:

| Question | Conclusion |
| --- | --- |
| Does better `S` increase exact `@1` accuracy? | Yes. More detailed semantic descriptions improve exact target retrieval, especially when using a stronger embedding model. |
| Does better `K` increase similarity/top-k retrieval at `@3` or `@5`? | Yes. More complete K-menu input strongly improves top-k coverage and finds similar/nearby effects more reliably. |
| Should the system use only S or only K? | No. S is better for user intent and exact semantic meaning; K is better for visual/kinematic similarity and filtering. The best interface should combine both. |

For the final system design, `S` should be treated as the intent channel and `K` should be treated as the similarity/refinement channel. A user can start with text, then use K-menu controls to make the result list more visually and behaviorally similar.

---

## 13. Source Artifacts

| Artifact | Path |
| --- | --- |
| Latest report | `Search BE/benchmark_artifacts/benchmark_clean1004_latest_report.md` |
| Normal raw benchmark | `Search BE/benchmark_artifacts/benchmark_prompt_k_clean1004.cloud_gemma4_31b.normal.s3_k3.raw.json` |
| Qwen raw benchmark | `Search BE/benchmark_artifacts/benchmark_prompt_k_clean1004.cloud_gemma4_31b.qwen.s3_k3.raw.json` |
| Prompt/K cases | `Search BE/benchmark_artifacts/prompt_k_cases_clean1004.cloud_gemma4_31b.s3_k3.json` |
| Normal database | `Search BE/benchmark_artifacts/database.clean1004.cloud_gemma4_31b.generated.json` |
| Qwen database | `Search BE/benchmark_artifacts/database.clean1004.cloud_gemma4_31b.qwen3_embedding_4b.generated.json` |
