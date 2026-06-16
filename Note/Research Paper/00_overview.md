# Paper Overview — AI-Assisted Semantic--Kinematic Retrieval for Game-Engine VFX

**Authors**: Ha Hoang Hiep, Doan Nguyen Nam, Le Chi Anh — Hanoi University of Science and Technology.

**Supervisors**: Nguyen Dinh Van, Tran Dai Nam — Hanoi University of Science and Technology.

**Keywords**: computer graphics, information retrieval, visual effects, large language models, vision-language models


**Source**: [Papers/LaTex Files/v002-IEEE/paper.pdf](../../Papers/LaTex%20Files/v002-IEEE/paper.pdf) · [Papers/LaTex Files/v002-JST/v002.pdf](../../Papers/LaTex%20Files/v002-JST/v002.pdf).

---

## Abstract — one paragraph

    Visual effects (VFX) in games and 3D applications combine particles, meshes, shaders, lighting, timing, procedural animation, and nested emitters. Because their visible behavior is more complex than names or tags can express, they are difficult to organize, reuse, and search. Prior work such as KinemaFX shows that semantic and kinematic information can support particle-effect exploration, but production-style VFX libraries require a broader engine-level retrieval pipeline that can handle more varied assets. We propose an AI-assisted black-box method that runs each VFX asset in the host engine, captures visual output and recordable behavior, and stores two representations: a semantic representation, S, from VLM descriptions, and a kinematic representation, K, from runtime data such as duration, motion, color change, component activity, shape, and tags. At query time, users search with natural language first, then refine results with explicit K-menu controls, similar to filters in media and marketplace search. Experiments on the clean1004 Unity VFX benchmark show that semantic retrieval supports natural-language intent, explicit K-menu input is effective at finding behaviorally similar effects, and fused S+K retrieval is strongest when both channels are aligned. The current K-menu benchmark partially addresses how users provide K information at search time, while fully automatic free-text-to-K generation remains a future improvement. The pipeline is currently implemented in Unity, but the black-box design is intended to extend to other game engines and 3D applications such as Unreal Engine, Blender, and related runtime-capable environments.

## Relation to KinemaFX and Prior Inspiration

The semantic/kinematic split is inspired by **KinemaFX (Zhang et al., 2025)**, which combines language-based VFX intent with motion information for particle-effect exploration and customization. The final report should explicitly acknowledge that KinemaFX already covers semantic + kinematic reasoning for particle effects.

The novelty of this project is the broader setting and workflow:

1. **Scope expansion** — from particle-effect-specific exploration toward heterogeneous game-engine VFX assets that may include particles, meshes, trails, lights, shader animation, VFX Graph/Niagara-style components, and nested objects.
2. **Black-box runtime capture** — index what the host engine can render and expose at runtime, rather than relying on prefab/shader parsing or a fixed internal asset schema.
3. **AI-assisted semantic indexing** — use rendered frame/contact-sheet evidence to generate searchable semantic descriptions with a VLM, then embed those descriptions for text retrieval.
4. **Text-first + K-menu refinement** — users begin with natural language, then narrow results with explicit K-menu choices, similar to search filters in Google, YouTube, Spotify, Steam, and asset marketplaces.
5. **Cross-engine direction** — Unity is the current implementation, but the representation and retrieval formulation are intended to transfer to other engines and 3D applications once their extraction layers are implemented.

---

## Four contributions

1. **Engine-level black-box VFX indexing** — a pipeline that treats VFX assets as executable runtime objects and records both visual evidence and observable behavior instead of depending on internal file parsing.
2. **Vision-language semantic extraction** — discriminative descriptions from rendered frames fed to a multimodal LLM; more specific than name-only baselines.
3. **Structured kinematic menu retrieval** — K is defined as recordable runtime behavior and exposed through tags/menus that users can select or that the system can partially suggest from text.
4. **Benchmarked AI-assisted workflow + expansion roadmap** — includes the cleaned 1004-effect prompt/K-menu benchmark, normal-vs-Qwen embedding comparison, Full44 diagnostics, and a path toward cross-engine retrieval and post-retrieval AI assistance.

---

## Core insight

Treat VFX as **opaque, simulatable runtime objects** rather than static structured files. Do not make the retrieval method depend on YAML, shader graphs, or a single component schema. Ask the host engine/application for rendered evidence and observable behavior over time, then convert that evidence into `S` and `K`. This keeps the retrieval formulation independent from Unity-specific internals and prepares the method for Unreal, Blender, and other 3D environments.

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
| Extra | References and Appendices | [06_references_and_appendices.md](06_references_and_appendices.md) |

Appendix has three retrieval-result figures (Fireball / Electric Beam / Portal) at $(w_S, w_K) = (1.0, 0.0)$ — see paper PDF directly.

---

## Current implementation snapshot

The notes now distinguish the older **v001 Full22** and **Full44** diagnostic runs from the newer **clean1004 prompt/K-menu** benchmark. The final report should use clean1004 as the main result and keep Full44 as diagnostic evidence:

- v001 paper run: 22 effects, 20 time steps x 8 views = 160 frames/effect, Google/Gemma cloud descriptions.
- Current local database: 44 effects, 40 time steps x 8 views = 320 frames/effect, local `gemma4:e4b` descriptions, Qwen3 4B semantic embeddings.
- Current audit: 44 MultiK files, 44 frame folders, 44 per-effect JSON files, 44 Qwen-embedded database records, and no malformed K/schema/embedding issues.
- main clean1004 benchmark database: 1004 cleaned Unity VFX effects, Google AI Studio Gemma 4 31B semantic descriptions, normal and Qwen embedding variants, and 9036 prompt/K-menu cases.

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
- Practical conclusion: use free text for semantic intent first, then explicit K-menu controls for motion/behavior refinement. High explicit-K results show that K menus are useful and partially solve query-side K control, but they should not be reported as proof that fully automatic free-text-to-K generation is solved.
