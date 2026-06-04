# Paper Overview — AI-Powered Retrieval Pipeline of Complex Visual Effects

**Authors**: Ha Hoang Hiep, Doan Nguyen Nam, Le Chi Anh — Hanoi University of Science and Technology.

**Supervisors**: Nguyen Dinh Van, Tran Dai Nam — Hanoi University of Science and Technology.

**Keywords**: computer graphics · information retrieval · large language models · visual effects.

**Source**: [Papers/LaTex Files/v001-IEEE/paper.pdf](../../Papers/LaTex%20Files/v001-IEEE/paper.pdf) · [Papers/LaTex Files/v001-JST/v001.pdf](../../Papers/LaTex%20Files/v001-JST/v001.pdf).

---

## Abstract — one paragraph

    Visual effects (VFX) combine computer-generated imagery with real or digital scenes to create vivid experiences in film, animation, games, and interactive media. However, VFX assets often mix particles, meshes, shaders, lighting, textures, timing, and nested emitters across categories such as fire, smoke, shields, portals, and explosions, making them difficult to organize, reuse, and describe in natural language. This creates a gap between designer intent, visual appearance, and engine-specific parameters. We propose a simulation-based pipeline that treats each VFX asset as a black box. Instead of parsing prefab files or shader graphs, the system runs each effect in the host engine, samples its visible behavior over time, and stores two representations: semantic meaning (S) from vision-language descriptions and LLM embeddings, and physical behavior (K) from sampled motion, color, duration, and component changes. At query time, users provide natural language descriptions and optional motion or appearance hints; ranking combines semantic similarity and kinematic distance through user-controlled weights. Experiments on a small Unity VFX dataset show complementary strengths: the semantic channel supports accurate exact-intent matching, while the kinematic channel helps identify effects with similar motion and physical behavior. Although semantic retrieval is strongest in the current benchmark, light kinematic fusion remains competitive, and oracle-K tests confirm that measured motion descriptors are valuable when motion intent is aligned. By separating appearance from implementation, the pipeline lets users search by intent, appearance, and motion rather than technical parameters, supporting flexible VFX discovery and future adaptation tools.
---

## Prior inspiration

The semantic/kinematic split used in this project is inspired by **KinemaFX (Zhang et al., 2025)**, which combines language-based VFX intent with motion information for effect exploration. Our pipeline adapts this idea into a black-box retrieval setting: semantic meaning (S) is extracted from rendered VFX descriptions and LLM embeddings, while kinematic behavior (K) is measured from runtime simulation observations instead of requiring users to provide trajectory sketches.

---

## Four contributions

1. **Black-box multi-component kinematic extraction** — per-component motion trails, color histories, shape labels over every simulatable element (particles, meshes, lights, shader geometry), aggregated into a structured distance without per-type special cases.
2. **Vision-language semantic extraction** — discriminative descriptions from rendered frames fed to a multimodal LLM; more specific than name-only baselines.
3. **Multimodal search** — semantic + kinematic distances with channel-aware runtime weighting; supports text-only and text+K modes today.
4. **Benchmarked workflow + adaptation roadmap** — includes the cleaned 1004-effect prompt/K-menu benchmark, normal-vs-Qwen embedding comparison, Full44 diagnostics, and a path from initial retrieval to intent-aligned customization.

---

## Core insight

Treat VFX as **opaque, simulatable objects** rather than structured data. Don't parse YAML, shaders, or sub-emitter graphs. Ask the engine: *"At time t, what are the positions and colors of all active particles?"* That uniform interface handles billboard particles, mesh particles, arbitrarily nested sub-emitters, and any complexity.

---

## Paper map

| § | Title | Note file |
|---|-------|-----------|
| 1 | Introduction | [01_introduction.md](01_introduction.md) |
| 2 | Related Work | [02_related_work.md](02_related_work.md) |
| 3 | Methodology | [03_methodology.md](03_methodology.md) |
| 3b | Method/Search Pipeline Figure | [03b_methodology_pipeline_figure.md](03b_methodology_pipeline_figure.md) |
| 4 | Experiments and Results | [04_experiments.md](04_experiments.md) |
| 4b | Benchmark Pipeline Figure | [04b_benchmark_pipeline_figure.md](04b_benchmark_pipeline_figure.md) |
| 5 | Limitations and Future Work | [05_limitations_and_future_work.md](05_limitations_and_future_work.md) |
| 6 | Conclusion | end of [05_limitations_and_future_work.md](05_limitations_and_future_work.md) |
| Extra | Pipeline and Benchmark Detail | [06_pipeline_benchmark_detail.md](06_pipeline_benchmark_detail.md) |

Appendix has three retrieval-result figures (Fireball / Electric Beam / Portal) at $(w_S, w_K) = (1.0, 0.0)$ — see paper PDF directly.

---

## Current implementation snapshot

The notes now distinguish the older **v001 Full22** and **Full44** diagnostic runs from the newer **v002 1004-effect prompt/K-menu** benchmark:

- v001 paper run: 22 effects, 20 time steps x 8 views = 160 frames/effect, Google/Gemma cloud descriptions.
- Current local database: 44 effects, 40 time steps x 8 views = 320 frames/effect, local `gemma4:e4b` descriptions, Qwen3 4B semantic embeddings.
- Current audit: 44 MultiK files, 44 frame folders, 44 per-effect JSON files, 44 Qwen-embedded database records, and no malformed K/schema/embedding issues.
- v002 benchmark database: 1004 cleaned Unity VFX effects, Google AI Studio Gemma 4 31B semantic descriptions, normal and Qwen embedding variants, and 9036 prompt/K-menu cases.

---

## TL;DR numbers

- Main v002 library: **1004 cleaned Unity VFX effects**.
- Main benchmark cases: **9036 prompt/K-menu cases** = 1004 effects x 3 semantic prompt levels x 3 K-menu levels.
- Full benchmark rows: **45180 rows** = 9036 cases x 5 retrieval settings.
- Qwen S-only: **Strict@1 = 0.465, Strict@3 = 0.562, MRR@5 = 0.516**.
- Qwen K-only with explicit K menu: **Strict@1 = 0.882, Strict@3 = 0.957, MRR@5 = 0.918**.
- Best Qwen fused setting: **`(w_S, w_K) = (0.3, 0.7)` -> Strict@1 = 0.924, Strict@3 = 0.971, MRR@5 = 0.948**.
- Prompt detail matters: Qwen S-only improves from **Strict@1 = 0.012** on simple prompts to **0.889** on complex prompts.
- K-menu detail matters: Qwen K-only improves from **Strict@1 = 0.736** with tags-only menus to **0.974** with full K menus.
- Practical conclusion: use free text for semantic intent and explicit K-menu controls for motion/behavior constraints; do not treat high explicit-K results as proof that automatic text-to-K generation is solved.
