# §6 References and Additional Appendices

This file replaces the older pipeline-benchmark-detail note. The detailed pipeline content is now covered by:

- [03_methodology.md](03_methodology.md)
- [03b_methodology_pipeline_figure.md](03b_methodology_pipeline_figure.md)
- [04_experiments.md](04_experiments.md)
- [04b_benchmark_pipeline_figure.md](04b_benchmark_pipeline_figure.md)
- [04c_benchmark_result_clean1004.md](04c_benchmark_result_clean1004.md)

Use this note for reference planning, appendix content, and final-report supporting material.

---

## 6.1 Reference groups to add

### A. VFX and particle systems

Purpose: establish the technical background of VFX assets and particle systems.

Candidate topics:

- particle systems,
- real-time VFX authoring,
- Unity particle systems / VFX Graph,
- Unreal Niagara,
- procedural visual effects,
- shader-based effects.

Already important:

- Reeves '83 particle systems.
- KinemaFX (Zhang '25) as closest semantic--kinematic VFX prior work.

### B. KinemaFX and motion-aware creative retrieval

Purpose: position the project clearly against existing semantic + kinematic particle-effect work.

Required framing:

> KinemaFX motivates the semantic--kinematic split for particle-effect exploration. This report extends that direction toward black-box retrieval over heterogeneous game-engine VFX assets and 3D-application effects, with AI-generated semantic indexing and user-facing K-menu refinement.

Questions to answer:

- What input does KinemaFX require?
- What type of effects does it focus on?
- Does it index existing engine VFX libraries?
- Does it use black-box runtime capture?
- Does it expose a faceted K-menu search workflow?

### C. Search engines and ranking algorithms

Purpose: support the final workflow: text-first search followed by structured filters.

Candidate references:

- vector space model / SMART retrieval,
- BM25 / probabilistic ranking,
- PageRank or multi-signal web ranking,
- dense semantic retrieval,
- approximate nearest-neighbor search,
- faceted search,
- exploratory search,
- relevance feedback and query refinement.

How to use in the report:

- `S` = dense semantic retrieval over AI-generated descriptions.
- `K` menu = faceted behavioral search/refinement.
- S+K fusion = multi-signal ranking.
- Future scaling = ANN for S and K reranking/filtering.

### D. Vision-language and multimodal retrieval

Purpose: justify the frame/contact-sheet -> VLM description -> embedding path.

Candidate references:

- CLIP,
- video-text retrieval,
- vision-language models,
- multimodal embedding models,
- generated-caption retrieval,
- retrieval using visual descriptions.

How to use in the report:

- Single-frame image retrieval is not enough for VFX because motion and timing matter.
- Contact sheets preserve temporal and multi-view evidence.
- Generated descriptions are auditable and align better with user language.

### E. Design-space exploration and creative tools

Purpose: connect to human-in-the-loop visual design.

Candidate references:

- Design Galleries,
- Sequential Gallery,
- Design Adjectives,
- Luminate,
- human-in-the-loop creative search/refinement.

How to use in the report:

- Existing systems show that creative intent is hard to map to parameters.
- This work focuses on retrieval and refinement from existing assets rather than generating a new parameter configuration from scratch.

### F. Dataset, licensing, and reproducibility

Purpose: address intellectual-property and benchmark-release limitations.

Candidate topics:

- dataset licensing,
- reproducible benchmarks without redistributing copyrighted assets,
- metadata-only benchmark release,
- asset provenance,
- non-commercial research use.

How to use in the report:

- The clean1004 dataset is assembled from internet/multiple collections.
- This improves diversity but creates IP/licensing risk.
- Final report should avoid implying that raw assets can be redistributed.

---

## 6.2 Appendix A — Clean1004 benchmark details

Include:

- dataset size: 1004 effects,
- semantic prompt levels: 3,
- K-menu levels: 3,
- cases: 9036,
- retrieval settings: 5,
- rows per embedding run: 45180,
- normal and Qwen database paths,
- Qwen run completion status,
- note that strict and relaxed targets are currently the same.

Short wording:

> The clean1004 benchmark is the main evaluation. It tests explicit prompt/K-menu retrieval over 1004 Unity VFX effects. The benchmark crosses three semantic prompt levels with three K-menu levels, producing 9036 cases, and evaluates five S/K weight settings per embedding configuration.

---

## 6.3 Appendix B — Semantic prompt examples

Use these examples to explain S prompt levels.

| Level | Meaning | Example |
|---|---|---|
| `simple` | short user-like query | `blue magic shield` |
| `medium` | concise visual sentence | `A blue circular shield expands outward with glowing particles.` |
| `complex` | full generated VLM-style description | `A bright blue magical barrier forms as a circular aura, expands from the center, emits small spark particles, then fades gradually as a defensive effect.` |

Notes:

- `simple` measures common user search language.
- `medium` measures one-sentence visual detail.
- `complex` measures rich semantic evidence similar to generated descriptions.

---

## 6.4 Appendix C — K-menu examples

Use these examples to explain K-menu levels.

| Level | Meaning | Example |
|---|---|---|
| `tags` | broad behavior/appearance facets | `type: shield`, `element: magic`, `color: blue`, `motion: expand` |
| `core` | tags plus major menu fields | `shape: circle`, `role: aura`, `duration: medium`, `speed: slow`, `motion: expand`, `color: blue` |
| `full` | core fields plus detailed runtime-derived fields | `countCurve: sustain`, `componentCount: multi`, plus core fields |

Definition to repeat:

> `K` is recordable runtime behavior that can be retrieved when a VFX asset is loaded and simulated. In the current user workflow, K is exposed through tags and menu choices selected by the user or partially suggested from text.

---

## 6.5 Appendix D — K schema summary

Include a compact schema table:

| Field | Meaning | Current use |
|---|---|---|
| `duration` | estimated effect duration | duration matching / menu bucket |
| `components[].id` | captured component id | audit and keyword inference |
| `components[].type` | particle, mesh, light, trail, VFX Graph, etc. | component analysis |
| `components[].role` | core, trail, flash, aura, debris, etc. | K menu and matching |
| `components[].shape` | inferred spatial shape | shape distance / menu |
| `components[].trail` | sampled motion behavior | motion distance |
| `components[].colorTrail` | sampled HSVA behavior | color distance / color menu |
| `components[].countCurve` | activity/count over time | temporal behavior menu |
| `components[].weight` | activity or visibility weight | component matching |
| `tags` | type, element, motion, speed, shape, color | K-menu and tag distance |

Appendix warning:

> K is not a full reconstruction of the VFX. It is a behavioral fingerprint used for search.

---

## 6.6 Appendix E — Survey design

Purpose: solve the strongest limitation, no human relevance labels.

Recommended survey content:

- target effect preview,
- target generated description,
- top-5 S-only results,
- top-5 K-only results,
- top-5 S+K results,
- multiple useful-result selection,
- 1--5 system rating,
- optional comments.

Questions for reviewers:

- Which returned effects are acceptable alternatives to the target?
- Which system gives the most useful top-5 list?
- Are K-refined results closer in motion/behavior?
- Are semantic-only results closer in meaning/style?
- Does any result look better than the exact target for the prompt?

Survey output should produce:

- relaxed relevance labels,
- qualitative error categories,
- system preference scores,
- evidence for or against K-menu usefulness.

---

## 6.7 Appendix F — Cross-engine roadmap

Current implementation: Unity.

Target expansion:

| Environment | Needed extraction layer | Downstream changes |
|---|---|---|
| Unity | current prefab/frame/MultiK pipeline | already implemented |
| Unreal Engine / Niagara | capture Niagara/component runtime observations and frames | ideally none after Stage-2 schema |
| Blender | step simulation with Python, capture frame evidence and observable particle/geometry data | ideally none after Stage-2 schema |
| Other 3D apps | implement runtime capture and preview extraction | ideally none after Stage-2 schema |

Core point:

> The retrieval method is engine-independent after extraction. Only the capture script should be engine/application-specific.

---

## 6.8 Appendix G — Claims checklist

Safe claims:

1. The project extends KinemaFX-style semantic--kinematic reasoning toward broader game-engine VFX retrieval.
2. The system treats VFX assets as black-box runtime objects.
3. The clean1004 benchmark is the main evaluation.
4. Semantic prompt detail improves S-only retrieval.
5. Explicit K-menu detail improves K-only retrieval.
6. S+K fusion is strong when both channels are aligned.
7. K menus partially solve user-side K control by exposing explicit behavioral facets.
8. Human labels are still required to evaluate useful alternatives.

Claims to avoid:

1. Do not claim semantic--kinematic VFX retrieval is entirely new; KinemaFX already exists.
2. Do not claim automatic text-to-K is solved.
3. Do not claim K perfectly captures shader-only or hidden GPU behavior.
4. Do not claim clean1004 proves production-wide generalization.
5. Do not redistribute crawled/multi-source assets unless licenses are clear.
