# Section 4: Experiments and Results

This section summarizes both the original v001 paper run and the newer Full44 benchmark artifacts. The current Full44 results should be treated as the main implementation evidence because they match the latest audited database and benchmark workflow.

---

## 4.1 Evaluation setup

### Tested weight settings

All main benchmarks use the same five fusion settings:

| Setting | Meaning |
| --- | --- |
| `(1.0, 0.0)` | semantic-only retrieval |
| `(0.7, 0.3)` | semantic-dominant retrieval with light K |
| `(0.5, 0.5)` | balanced semantic/kinematic retrieval |
| `(0.3, 0.7)` | kinematic-dominant retrieval |
| `(0.0, 1.0)` | kinematic-only retrieval |

The score is:

$$score(i \mid q) = w_S d_S(i, q) + w_K d_K(i, q)$$

Lower score ranks higher.

### Metrics

| Metric | Interpretation |
| --- | --- |
| `Strict@1` | exact target is ranked first |
| `Strict@3` | exact target appears in top 3 |
| `Strict MRR@5` | reciprocal rank of exact target inside top 5 |
| `Relaxed@k` | accepts manually defined similar targets for Query10 suites |
| `Avg Dist` | mean top-1 distance; lower is better |
| `Avg Score` | `1 - Avg Dist`; higher is better |

For Full44-by-ID queries, strict and relaxed targets are identical.

### Benchmark groups

| Group | Purpose |
| --- | --- |
| Full44 | identity-style queries over the 44-effect current database |
| Query10 | three 10-query suites: baseline, extended, noisy |
| Google query-K run | tests LLM-generated query K from Google AI Studio `gemma-4-31b-it` |
| Oracle database-K run | diagnostic check using each effect's own stored K as the query |

---

## 4.2 Dataset audit

The current dataset audit passed structural checks.

| Check | Current value |
| --- | ---: |
| Raw MultiK files | 44 |
| Frame folders | 44 |
| Per-effect JSON files | 44 |
| Contact-sheet folders | 44 |
| Normal database effects | 44 |
| Qwen database effects | 44 |
| Normal embedding lengths | 2048 x 44 |
| Qwen embedding lengths | 2560 x 44 |
| Malformed K/schema/embedding issues | 0 |

The audit also flags a few semantic cases for manual review, such as `FX_Orange_Slash_1`, `FX_Weapon Effect`, and `vfx_MagicOrb02_Tut`. These are useful review targets because they show where the generated description, file id, and measured visual palette can disagree.

---

## 4.3 Main Full44 result: Qwen S + heuristic query K

This is the repeated Full44 benchmark with Qwen semantic embeddings and deterministic heuristic query K. There are 44 queries, 5 weight settings, and 20 repeats, producing 880 runs per weight setting.

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1.0 | 0.0 | 880 | 0.8796 | 0.1204 | **0.9545** | **1.0000** | **0.9773** |
| 0.7 | 0.3 | 880 | 0.7928 | 0.2072 | 0.8636 | **1.0000** | 0.9318 |
| 0.5 | 0.5 | 880 | 0.7432 | 0.2568 | 0.5682 | 0.8182 | 0.6996 |
| 0.3 | 0.7 | 880 | 0.7032 | 0.2968 | 0.3182 | 0.5909 | 0.4879 |
| 0.0 | 1.0 | 880 | 0.6585 | 0.3415 | 0.0909 | 0.2045 | 0.1625 |

### Interpretation

Semantic-only retrieval is the strongest current setting for exact target identity. A small K contribution preserves top-3 accuracy in this run, but higher K weights reduce rank quality quickly.

This does not mean the measured K representation is useless. It means heuristic query K is not aligned well enough with measured multi-component Unity K to dominate ranking.

---

## 4.4 Full44 result: Qwen S + Google `gemma-4-31b-it` query K

This run uses online LLM-generated query K from Google AI Studio, with provider/model loaded from `.env`. It is a 1-repeat Full44 run with 44 queries per weight.

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1.0 | 0.0 | 44 | 0.8792 | 0.1208 | **0.9318** | **1.0000** | **0.9659** |
| 0.7 | 0.3 | 44 | 0.7474 | 0.2526 | 0.9091 | 0.9773 | 0.9489 |
| 0.5 | 0.5 | 44 | 0.6728 | 0.3272 | 0.5000 | 0.7727 | 0.6576 |
| 0.3 | 0.7 | 44 | 0.6160 | 0.3840 | 0.2727 | 0.4091 | 0.3417 |
| 0.0 | 1.0 | 44 | 0.5486 | 0.4514 | 0.1364 | 0.2500 | 0.1875 |

### Interpretation

The online model improves the light mixed-K setting compared with fully heuristic K, reaching `Strict@1 = 0.9091` and `Strict@3 = 0.9773` at `(0.7, 0.3)`. However, K-heavy settings still degrade sharply.

The main issue is that a short text query like "vfx arcane tornado v1" does not contain enough information to predict component count, role structure, count curves, detailed motion trails, and HSVA color history. The LLM can imagine a plausible K descriptor, but it is not guaranteed to match the measured Unity telemetry distribution.

---

## 4.5 Oracle K diagnostic

Oracle K uses each effect's own stored database K as the query. This is not a user-facing retrieval setup; it is a diagnostic that checks whether the stored K and K distance function are internally coherent.

| Check | Value |
| --- | ---: |
| Count | 44 |
| Strict@1 | 1.0000 |
| Strict@3 | 1.0000 |
| Strict@5 | 1.0000 |
| Non-top1 cases | 0 |

### Interpretation

The oracle result is important because it separates two problems:

- Stored measured K + K distance are valid when query K is aligned.
- Natural-language-to-K translation is not yet reliable enough for K-heavy search.

This supports a more precise paper claim: the kinematic channel is a useful representation, but query-K calibration remains an open engineering and research problem.

---

## 4.6 Query10 benchmark

Query10 has three 10-query suites:

- `Baseline-10`: direct/simple queries.
- `Extended-10`: more descriptive queries.
- `Noisy-10`: less exact phrasing.

Current repeated Query10 summary:

| Suite | Runs | Best Avg Score | Best Relaxed@1 | Strict@1 at S-only |
| --- | ---: | --- | --- | ---: |
| Baseline-10 | 500 | 0.8603 at `(1.0, 0.0)` | 0.8000 at `(1.0, 0.0)` | 0.8000 |
| Extended-10 | 500 | 0.8739 at `(1.0, 0.0)` | 1.0000 at `(1.0, 0.0)` | 0.9000 |
| Noisy-10 | 500 | 0.8516 at `(1.0, 0.0)` | 0.8000 at `(1.0, 0.0)` | 0.6000 |

The semantic-heavy trend is preserved. Unlike the original v001 noisy-query result, the current local heuristic-K run does not show best relaxed accuracy at `(0.7, 0.3)`. This difference is expected because the current run uses a larger dataset, local descriptions/embeddings, and heuristic query K.

---

## 4.7 Comparison with v001 Full22

The original v001 paper reported a smaller Full22 benchmark.

| wS | wK | Avg Score | Strict@1 | Strict@3 | MRR@5 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1.0 | 0.0 | 0.6026 | 0.9545 | 0.9545 | 0.9659 |
| 0.7 | 0.3 | 0.5917 | 0.9091 | 0.9545 | 0.9318 |
| 0.5 | 0.5 | 0.5893 | 0.5909 | 0.8636 | 0.7455 |
| 0.3 | 0.7 | 0.5938 | 0.4545 | 0.7727 | 0.6023 |
| 0.0 | 1.0 | 0.6069 | 0.1818 | 0.5000 | 0.3561 |

The main trend is stable across v001 Full22 and current Full44:

- Semantic-only is strongest for exact identity.
- Light K can remain acceptable.
- K-heavy ranking lowers Hit@k and MRR.
- Average score and rank quality can diverge.

The updated Full44 evidence is stronger because it uses a larger audited database and includes the oracle K diagnostic.

---

## 4.8 Failure pattern analysis

K-heavy ranking tends to collapse toward broad behavioral neighbors. For example, several K-only misses retrieve generic burst/hit/loot/portal-like effects instead of the intended exact target.

Likely causes:

- Full44 ID-style queries are short and underspecified.
- Query K is generated from language, while database K is measured from Unity runtime telemetry.
- K distance includes component count, roles, shape, trail, color, count curves, duration, and tags; a bad query-K guess can overpower a good semantic match.
- Current database S descriptions were generated by local `gemma4:e4b`, while the latest online query-K run used Google `gemma-4-31b-it`; this is not a same-model workflow.

---

## 4.9 Practical conclusions

1. Use semantic-dominant settings for demos and paper headline retrieval accuracy.
2. Present `(0.7, 0.3)` as the most credible current mixed setting, especially with online Google query K.
3. Do not claim K-only natural-language retrieval is solved.
4. Use oracle K as evidence that stored K and the distance function are valid under aligned queries.
5. Treat query-K calibration, richer prompts, candidate-set reranking, and same-model regeneration as future work.
