# Pipeline and Benchmark Detail

This note expands the implementation details behind the research paper. It is written as a bridge between the high-level paper claim and the benchmark artifacts in `Search BE/benchmark_artifacts`.

---

## 1. System goal in plain language

The system helps an artist search a VFX library with intent-level language such as "blue defensive shield", "fast green hit burst", or "purple arcane portal". A normal asset library search usually depends on file names, manual tags, or folder structure. Those signals are weak for VFX because the visual result depends on many hidden components: particles, meshes, shader parameters, lights, nested emitters, and timeline behavior.

The core idea is to ignore the internal implementation and observe the effect as it runs. Each VFX asset is treated as a black box that can be simulated, rendered, described, and measured. The system then stores two complementary representations:

- `S` is the semantic representation: what the effect looks like and means to a human.
- `K` is the kinematic representation: how the effect moves, changes color, expands, emits, and disappears over time.

Search combines these two signals with user-controlled weights:

$$score(i \mid q) = w_S d_S(i, q) + w_K d_K(i, q)$$

Lower score ranks higher.

---

## 2. Offline indexing pipeline

Offline indexing runs once for each asset and builds the searchable database.

### Step 1: Load and simulate the effect

The Unity extractor instantiates each prefab in a controlled scene. The asset is not parsed by reading shader graphs, prefab YAML, or hand-authored metadata. Instead, the extractor advances the runtime simulation and samples what the engine exposes at each time step.

This matters because production VFX are heterogeneous. One effect may be a simple `ParticleSystem`; another may combine particle systems, VFX Graph components, mesh renderers, lights, shaders, and nested child objects. A file parser would need separate logic for every asset type. Runtime observation gives a single practical interface: run the effect, then record its visible and measurable behavior.

### Step 2: Capture rendered views

For each effect, the current full-frame dataset captures:

- 40 time steps.
- 8 camera views per time step.
- 320 rendered frames per effect.
- 44 effects total in the current database.

The rendered frames are grouped into contact-sheet views. These contact sheets let the vision-language model see both spatial appearance and temporal progression without processing hundreds of unrelated single images one by one.

### Step 3: Generate semantic description `S_text`

The rendered frames/contact sheets are sent to the vision-language description workflow. The current database descriptions were generated with local Ollama `gemma4:e4b`.

The description is expected to capture:

- dominant colors and material impression
- effect type, such as shield, slash, portal, burst, hit, beam, or aura
- temporal rhythm, such as instant flash, growing orb, looping pillar, or dissipating smoke
- perceived gameplay intent, such as attack, defense, pickup, teleport, or impact feedback

### Step 4: Embed the semantic description

The current Qwen database embeds each generated description with local Ollama `qwen3-embedding:4b`. The resulting semantic vector has 2560 dimensions.

Semantic distance uses cosine distance. A lower value means the query text and asset description are closer in embedding space.

### Step 5: Build kinematic descriptor `K`

The Unity MultiK data is converted into a normalized JSON descriptor. The current schema stores effect-level and component-level behavior, including:

- duration
- component roles
- component weights
- shape labels
- motion trails
- HSVA color trails
- count curves
- inferred tags

This descriptor is not meant to perfectly reconstruct the effect. It is a compact behavioral fingerprint that can answer questions such as:

- Does the effect expand outward or travel in a direction?
- Is it a burst, a looping aura, a pillar, a trail, or a projectile?
- Does it have one main component or multiple layered components?
- Does it stay near the origin or move through space?
- Does its color remain stable or shift over time?

### Step 6: Save the searchable database

The final per-effect record contains:

- asset id
- generated semantic text
- semantic embedding
- normalized kinematic descriptor
- source paths for frames/contact sheets and extracted JSON

The current audited database contains 44 valid effects, 44 frame folders, 44 per-effect JSON files, and 44 Qwen-embedded records.

---

## 3. Online search pipeline

Online retrieval runs when a user types a query.

### Step 1: Read the text query

Example queries include:

- "fx fireball"
- "blue shield defense"
- "purple arcane portal"
- "fast electric beam"
- "green hit burst"

Short ID-like queries are harder than rich descriptions because they omit motion, timing, color transitions, and component structure. This explains why query-K generation is currently the weakest part of the K-heavy benchmark.

### Step 2: Generate query semantic vector

The query text is embedded into the same semantic space as the database descriptions. It is compared against each stored `S` vector with cosine distance.

### Step 3: Generate query kinematic intent

The system can create a query-side `K_q` in several ways:

- heuristic rules from the query text
- LLM-generated query K using Google AI Studio `gemma-4-31b-it`
- oracle K for diagnostics, where each effect queries with its own stored database K

The oracle case is not a real user scenario. It is used to check whether stored K and the K distance function are internally valid.

### Step 4: Compute distances

For every database effect, the backend computes:

- `d_S`: semantic distance between query embedding and effect embedding
- `d_K`: kinematic distance between query K and effect K

The kinematic distance compares duration, component structure, motion trails, color trails, count curves, roles, shapes, and tags. Unmatched components and poor component-count estimates can strongly affect the final K score.

### Step 5: Fuse and rank

The final score is a weighted sum:

$$score = w_S d_S + w_K d_K$$

Tested weights are:

- `(1.0, 0.0)`: semantic only
- `(0.7, 0.3)`: semantic dominant with light K
- `(0.5, 0.5)`: balanced
- `(0.3, 0.7)`: K dominant
- `(0.0, 1.0)`: K only

The ranked list is returned to the user with top-k candidates.

---

## 4. Benchmark data sources

The current benchmark evidence comes from these local artifacts:

- `benchmark_full_detailed_report.md`
- `benchmark_local_gemma_qwen3_4b_full44_repeats20_report.md`
- `benchmark_local_gemma_qwen3_4b_query10_repeats10_report.md`
- `benchmark_local_gemma_qwen3_4b_full44_llmK_google_env_report.md`
- `benchmark_oracle_databaseK_full44_report.md`
- `dataset_audit_local_gemma_fullframes.md`
- `benchmark_k_weight_diagnosis.md`
- `v001_comparison_local_gemma_qwen3.md`

The important distinction is:

- v001 paper numbers use a Full22 prototype.
- current local artifacts use a Full44 dataset.

The Full44 run is better for the updated paper notes because it reflects the latest database and benchmark workflow.

---

## 5. Dataset audit summary

| Check | Current value |
| --- | ---: |
| Raw MultiK files | 44 |
| Frame folders | 44 |
| Per-effect JSON files | 44 |
| Contact-sheet folders | 44 |
| Normal database effects | 44 |
| Qwen database effects | 44 |
| Normal embedding size | 2048 x 44 |
| Qwen embedding size | 2560 x 44 |
| Malformed K/schema/embedding issues | 0 |

The structural audit passes. The benchmark database is usable for retrieval experiments.

Semantic review still flagged a few cases for manual checking:

- `FX_Orange_Slash_1`: asset id suggests orange, but the captured visual palette is mostly cyan/blue after the initial red-orange arcs.
- `FX_Weapon Effect`: description includes two distinct attacks, so it may behave like a multi-effect asset.
- `vfx_MagicOrb02_Tut`: description mentions orange/gold, while the measured palette is largely cyan/blue/white.

These are not fatal errors. They are examples of why visual audit and human review remain important.

---

## 6. Main Full44 benchmark results

### Qwen S embedding + heuristic query K, 20 repeats

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1.0 | 0.0 | 880 | 0.8796 | 0.1204 | 0.9545 | 1.0000 | 0.9773 |
| 0.7 | 0.3 | 880 | 0.7928 | 0.2072 | 0.8636 | 1.0000 | 0.9318 |
| 0.5 | 0.5 | 880 | 0.7432 | 0.2568 | 0.5682 | 0.8182 | 0.6996 |
| 0.3 | 0.7 | 880 | 0.7032 | 0.2968 | 0.3182 | 0.5909 | 0.4879 |
| 0.0 | 1.0 | 880 | 0.6585 | 0.3415 | 0.0909 | 0.2045 | 0.1625 |

Main reading: semantic-only is the strongest identity retrieval setting. Adding light K can preserve top-3 quality, but high K weight sharply reduces exact target rank.

### Qwen S embedding + Google `gemma-4-31b-it` query K, 1 repeat

| wS | wK | Runs | Avg Score | Avg Dist | Strict@1 | Strict@3 | Strict MRR@5 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1.0 | 0.0 | 44 | 0.8792 | 0.1208 | 0.9318 | 1.0000 | 0.9659 |
| 0.7 | 0.3 | 44 | 0.7474 | 0.2526 | 0.9091 | 0.9773 | 0.9489 |
| 0.5 | 0.5 | 44 | 0.6728 | 0.3272 | 0.5000 | 0.7727 | 0.6576 |
| 0.3 | 0.7 | 44 | 0.6160 | 0.3840 | 0.2727 | 0.4091 | 0.3417 |
| 0.0 | 1.0 | 44 | 0.5486 | 0.4514 | 0.1364 | 0.2500 | 0.1875 |

Main reading: online query K is better than the heuristic K at the light mixed setting, but it still fails when K dominates. The bottleneck is not only the model; it is the alignment gap between short text queries and detailed measured Unity telemetry.

### Oracle database-K check

| Check | Value |
| --- | ---: |
| Count | 44 |
| Strict@1 | 1.0000 |
| Strict@3 | 1.0000 |
| Strict@5 | 1.0000 |
| Non-top1 cases | 0 |

Main reading: the stored database K and K distance can identify an effect when the query K is perfectly aligned. Therefore the weak K-heavy results are caused mainly by text-to-K translation and calibration, not by a broken stored K database.

---

## 7. Query10 benchmark summary

Query10 uses three groups of 10 queries:

- Baseline-10: simple direct queries.
- Extended-10: more descriptive variants.
- Noisy-10: less clean or less exact phrasing.

Current repeated Query10 result:

| Suite | Runs | Best Avg Score | Best Relaxed@1 | Strict@1 at S-only |
| --- | ---: | --- | --- | ---: |
| Baseline-10 | 500 | 0.8603 at `(1.0, 0.0)` | 0.8000 at `(1.0, 0.0)` | 0.8000 |
| Extended-10 | 500 | 0.8739 at `(1.0, 0.0)` | 1.0000 at `(1.0, 0.0)` | 0.9000 |
| Noisy-10 | 500 | 0.8516 at `(1.0, 0.0)` | 0.8000 at `(1.0, 0.0)` | 0.6000 |

Compared with v001, the broad trend remains: semantic-heavy retrieval is strongest for target identity. The earlier v001 noisy-query improvement at `(0.7, 0.3)` does not reproduce in the current local heuristic-K run.

---

## 8. How to explain the benchmark result

The cleanest interpretation is:

1. `S` is currently the reliable retrieval signal for exact target identity.
2. `K` is structurally meaningful, but query-side K is not yet calibrated enough for K-heavy ranking.
3. Light K can be useful as a reranking or robustness signal, especially when generated by a stronger online model.
4. K-only should be presented as a diagnostic and research direction, not as a production-quality result.
5. The oracle K result is important because it separates two problems:
   - stored measured K is valid
   - text-to-K translation needs improvement

This distinction strengthens the paper. Instead of saying "K does not work", the result says "measured K works under aligned queries, but natural-language query K needs calibration before it can dominate ranking."

---

## 9. Suggested paper wording

Use this phrasing when expanding the manuscript:

> On the current Full44 dataset, semantic-only retrieval is the strongest setting for exact identity search, reaching Strict@1 = 0.9545 and Strict@3 = 1.0000 with Qwen semantic embeddings. Adding a small kinematic component remains viable in the online query-K setting, where Google `gemma-4-31b-it` query K with `(wS, wK) = (0.7, 0.3)` reaches Strict@1 = 0.9091 and Strict@3 = 0.9773. However, K-heavy ranking degrades sharply. Oracle K retrieval reaches perfect Strict@1/@3/@5, indicating that the stored kinematic representation and distance function are valid when query K is aligned. The main remaining limitation is the translation of short natural-language queries into detailed multi-component kinematic descriptors.

