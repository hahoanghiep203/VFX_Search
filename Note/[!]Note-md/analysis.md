# Code Analysis, Paper Audit & Related Work

Derived from reading full source of `Search BE/` and `Unity CLI/Assets/Scripts/VFXPipeline/` and auditing against `Papers/LaTex Files/v001/v001.tex` (April 2026).

---

## 1. Technical limitations

### Unity CLI — Stage 1 capture

| # | Limitation | Impact |
|---|-----------|--------|
| 1.1 | `VFXCore.SampleInstance()` only samples `ParticleSystem`; `VisualEffect` (VFX Graph) components are played but never sampled | VFX Graph effects land in the DB with empty K |
| 1.2 | `SamplingSettings.maxDuration = 2f` truncates all captures to ≤2 s | Long (5–10 s) loops lose late-cycle behavior |
| 1.3 | `ClassifyShape()` supports only `circle`/`sphere`/`cylinder` via h/r threshold (<0.3, >1.5) | Cones, toruses, meshes collapse into 3 buckets; engine shape dist is binary 0/0.5 |
| 1.4 | `ComputePCA()` uses 10-step power iteration init'd to `Vector3.up` | Wrong axis for non-Y symmetry; weak cone/sphere separation |
| 1.5 | `ComputeAverageColor()` unweighted mean; HSV stored in colorTrail but only `h` read by engine | Saturation and value discarded; dim-large = bright-small |
| 1.6 | `CaptureSingleFrame()` fixes 8 angles; only 4 frames forwarded to vision LLM (`--max-frames 4`) | No semantic frame selection |

### Search BE — conversion (`convert_be.py`)

- **2.1** `_hashed_embedding(text, dim=1536)`: SHA-256 per token, ±1 scatter, L2-normalize. Deterministic bag-of-words, not semantics. `"crimson explosion"` vs `"red blast"` → cos ≈ 0.
- **2.2** 5 of 22 effects (FX_LootDrop_Blue, FX_Magic Door_Gold, FX_Orange_Slash_1, FX_Purple_Hit_02, FX_Weapon Effect) use fallback `"VFX <name> captured from gameplay-like frames."` → near-identical embeddings.
- **2.3** JSON sanitizer is partially lossy: last-resort strips `"embedding": []` silently; effect still proceeds with hashed fallback.
- **2.4** Component weight = `averageParticleCount`; dense bursts dominate K even if visually small.

### Search BE — retrieval (`engine.py`)

- **3.1** Both query and DB side use the same `_hashed_embedding` → semantic similarity ≈ token co-occurrence. Explains why w_S = 1.0 performs best: LLM descriptions use canonical vocabulary overlapping with queries.
- **3.2** Kinematic sub-weights (0.20 / 0.45 / 0.35; comp split 0.5 / 0.3 / 0.2) are hand-tuned, not learned. Trail effective weight = 0.225 but averages 8 delta steps → directional variety lost.
- **3.3** Color distance = `mean(min(|h1−h2|, 1−|h1−h2|))` hue only. Glowing white explosion (h≈0, v≈1) == deep dark red ember (h≈0, v≈0.1).
- **3.4** Tag distance = Jaccard over flat set mixing bare labels (`"fire"`) and pairs (`"element:fire"`) → category double-counted. Missing tags default to `["generic"]`+`["medium"]` → under-tagged effects cluster.
- **3.5** `results.sort(key=lambda x: x['distance'])` — fine at 22 effects, problematic at 50 k.
- **3.6** LLM translate = 45.98 s vs search = 0.0075 s → 99.98 % of latency. No cache; two providers (Ollama local, Google AI Studio).

### Benchmark design

- **4.1** Single-target ground truth per query — no near-miss credit.
- **4.2** Repeats (10/20) may run identical LLM output if deterministic.
- **4.3** Weight sweep tests only 5 pairs: (1.0,0), (0.7,0.3), (0.5,0.5), (0.3,0.7), (0,1.0).

### Priority gap table

| Gap | Severity | Effort |
|-----|:-:|:-:|
| Hashed embedding → no real semantic similarity | High | High (needs embedding API or local model) |
| VFX Graph not sampled | High | Medium |
| Duration cap 2 s | Medium | Low |
| Color = hue only | Medium | Low (use stored s, v) |
| Shape = 3 classes | Medium | Medium |
| 5 fallback descriptions | Medium | Medium (frame coverage) |
| No query caching | Medium | Low (LRU on query text) |
| Tag sub-weight 35 % but heuristic | Medium | Medium |
| Brute-force search | Low | Medium (FAISS/ANN) |
| No artist-facing evaluation | High | High (user study) |

---

## 2. Paper ↔ project audit (2026-04-21)

**Benchmark source of truth**: `test1/output/test1_combined_query10_full22_top5_report.md`. The paper's Query10, Full22, Top5 tables are keyed to this snapshot. Newer `Search BE/benchmark_artifacts/` outputs are retained but not cited.

### Fixes applied

| # | Location | Before | Resolution |
|---|----------|--------|-----------|
| 1 | Related Work §2.3 (KinemaFX) | "dual-distance metric with Z-score normalization" | Not implemented in `engine.py`; reworded to "exposed, user-controlled weighted fusion". Z-score moved to Future Work §5.4.3. |
| 2 | Query10 / Full22 / Top5 tables + timing prose | Mixed source during edits | All rows verified: Baseline 431.61 s / 0.6791, Extended 371.79 s / 0.6896, Noisy 392.25 s / 0.5754; Full22 Hit@1 0.9545 at (1.0, 0.0); Top5 translation 2.1679 s, search 0.0085 s, total 2.1763 s |

### Query10 (500 runs each)

| Suite | Duration (s) | Best Avg Score | Best Relaxed@1 | Strict@1 @ w_S=1 | MRR@5 @ w_S=1 |
|-------|-------------:|----------------|----------------|-----------------:|---------------:|
| Baseline-10 | 431.61 | 0.6791 @ (1.0, 0.0) | 1.0000 @ (1.0, 0.0) | 0.9000 | 0.9500 |
| Extended-10 | 371.79 | 0.6896 @ (1.0, 0.0) | 0.9000 @ (1.0, 0.0) | 0.7000 | 0.7700 |
| Noisy-10    | 392.25 | 0.5754 @ (1.0, 0.0) | 1.0000 @ (0.7, 0.3) | 0.7000 | 0.7833 |

Pattern — Baseline and Extended won by semantic-only; Noisy shifts Relaxed@1 to (0.7, 0.3), a robustness signal for mixed weighting under typo noise.

### Full22 (2200 runs)

| w_S | w_K | Avg Score | Strict@1 | Strict@3 | MRR@5 | Relaxed@1 |
|----:|----:|----------:|---------:|---------:|------:|----------:|
| 1.0 | 0.0 | 0.6026 | 0.9545 | 0.9545 | 0.9659 | 0.9545 |
| 0.7 | 0.3 | 0.5917 | 0.9091 | 0.9545 | 0.9318 | 0.9091 |
| 0.5 | 0.5 | 0.5893 | 0.5909 | 0.8636 | 0.7455 | 0.5909 |
| 0.3 | 0.7 | 0.5938 | 0.4545 | 0.7727 | 0.6023 | 0.4545 |
| 0.0 | 1.0 | 0.6069 | 0.1818 | 0.5000 | 0.3561 | 0.1818 |

Score-vs-rank divergence: highest avg score at kinematic-only, best Hit@1 at semantic-only. This is the pattern cited against prior fusion-choice literature.

### Top5 timing (Google AI Studio / gemma-4-31b-it)

Translate avg = 2.1679 s, search avg = 0.0085 s, total ≈ 2.1763 s across all 5 weight pairs. Retrieval is >2 orders of magnitude faster than translation (99.6 % translation share).

### Verified as-is
5 fallback descriptions (22.7 %); N=20 steps × V=8 views = 160 frames per effect; 2-s cap; 1536-d hashed embedding; kinematic sub-weights 0.20/0.45/0.35 and 0.5/0.3/0.2; shape vocab {circle, sphere, cylinder}; hue-only color; VFX Graph activated but not sampled; mid-interval sampling t_k = T/N·(k+0.5); frame cleaner against NO_FX reference; two LLM providers (default Ollama; Top5 ran on Google AI Studio).

### Remaining alignment risk
- Abstract claim "significantly improves retrieval accuracy compared to traditional tag-based or purely semantic search methods" is not directly supported by current benchmarks (semantic-only wins top-1). Framing claim, left for author judgment.
- Future Work §5.4.2 "minimal implementation could extract per-frame bbox, dominant color, lifetime from VisualEffect API" describes intended work, not current code.
- §3.7 adaptation prompt construction "designed but not yet active in command path" — matches repo (scaffolding only).

---

## 3. Related work (positioning)

### Anchor papers
- **KinemaFX** (UIST '25) — Zhang, Yuan, Zhao, Feng, Chen. DOI [10.1145/3746059.3747734](https://doi.org/10.1145/3746059.3747734). Non-experts create/explore/customize particle effects; LLM translates intent; kinematic-driven retrieval with semantic + kinematic distance; implicit preference-guided iteration; text + sketch input.
- **Design Adjectives** (UIST '20) — Shimizu, Fisher, Paris, McCann, Fatahalian. GP model of subjective intent over parametric design spaces (materials, fonts, particle systems); learned from small annotated examples.

### Cross-reference

| Paper | Particle/VFX | Param-space exploration | LLM/AI | Sketch/Motion | Preference learning | Non-expert |
|---|:-:|:-:|:-:|:-:|:-:|:-:|
| KinemaFX ('25)        | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Design Adjectives ('20)| ✓¹ | ✓ | — | — | ✓ | ✓ |
| Design Galleries ('97)| ✓ | ✓ | — | — | — | ✓ |
| Sequential Gallery ('20)| — | ✓ | — | — | ✓ | ✓ |
| BO as Assistant ('22) | — | ✓ | — | — | ✓ (implicit) | — |
| Crowd-Powered ('14)   | — | ✓ | — | — | ✓ | ✓ |
| Luminate ('24)        | — | ✓ | ✓ | — | — | ✓ |
| Inkspire ('25)        | — | ✓ | ✓ | ✓ | — | ✓ |
| Sketch2Anim ('25)     | — | — | — | ✓ | — | ✓ |
| SketchiMo             | — | — | — | ✓ | — | — |
| Reeves ('83)          | ✓ | — | — | — | — | — |

¹ one of several domains.

### Themes
- **A — Accessible authoring for procedural systems**: Design Galleries, Sequential Gallery, KinemaFX consistently show structured sample-based browsing beats manual parameter tweaking.
- **B — Intent-to-parameter bridging**: GP models (Design Adjectives, Sequential Gallery), LLMs (KinemaFX, Luminate), sketch (KinemaFX, Sketch2Anim, Inkspire). Trend is multi-modal intent.
- **C — Interactive iteration**: human-in-the-loop refinement (KinemaFX, Design Adjectives, Sequential Gallery, Luminate) over one-shot generation.
- **D — Kinematics as first-class**: KinemaFX uniquely foregrounds motion as a primary search axis; parallels Sketch2Anim / SketchiMo / MotionDoodles for character animation.

### Key references by theme
- **Design-space exploration** — Design Galleries (SIGGRAPH '97); Sequential Gallery (Koyama et al., TOG 39(4), [10.1145/3386569.3392444](https://doi.org/10.1145/3386569.3392444)); Crowd-Powered Parameter Analysis (Koyama, Sakamoto, Igarashi, UIST '14); BO as Assistant (Koyama, UIST '22); Photographer-in-the-Loop BO (Yamamoto et al., UIST '22).
- **LLM-assisted creative tools** — Luminate (Suh et al., CHI '24, [10.1145/3613904.3642400](https://doi.org/10.1145/3613904.3642400)); Inkspire (CHI '25); Pail (CHI '25, UC Berkeley).
- **Sketch/motion interaction** — Sketch2Anim (SIGGRAPH '25); SketchiMo; MotionDoodles.
- **Latent-space exploration** — GET3D-based latent browsers; Interactive Generative AI survey (arxiv '23–'25).
- **Particle systems** — Reeves 1983 (ToG 2(2), foundational); Unity Shuriken / Unreal Niagara — the "technical barrier" KinemaFX addresses.
- **HITL & mixed-initiative** — "Positive/Negative Qualities of HITL Optimization" (arxiv ~'22, designer-agency tension); HITL-BO tutorial (GI Digital Library '25).

### Search pointers for follow-up

| Topic | Where |
|---|---|
| HITL Bayesian optimization | ACM DL UIST/CHI — "human-in-the-loop optimization" |
| Particle-system authoring | ACM DL SIGGRAPH/UIST — "particle effect authoring" |
| LLM for design tools | ACM DL CHI 2023–2025 — "LLM creativity support" |
| Latent-space exploration | arxiv cs.GR + cs.HC — "latent space design exploration" |
| Sketch-based animation | ACM DL SIGGRAPH — "sketch-based motion control" |
