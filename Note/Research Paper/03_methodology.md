# §3 Methodology

Companion diagram/spec file for the final report figure:

- `03b_methodology_pipeline_figure.md`

Library $V = \{v_i\}_{i=1}^N$. For each effect, build dual representation:

$$R_i = (S_i, K_i)$$

$S_i$ = semantic embedding from rendered frames; $K_i$ = kinematic descriptor from recordable runtime behavior. User query $q$ → text-first ranked list → K-menu refinement → optional adaptation suggestions for top result.

---

## 3.1 Pipeline overview

Two stages:

1. **Offline indexing** — each effect simulated in Unity, rendered at fixed intervals, transformed into semantic + kinematic descriptors.
2. **Online retrieval + adaptation** — query encoded, distances computed per modality, scores normalized/fused, user refines with K-menu choices, and future AI assistance generates edit suggestions for top results.

This bifurcation keeps query latency low while keeping representations physically grounded (see Fig. 1).

Figure 1 should be read as two connected paths. The left/offline path constructs the database by running VFX assets in the host engine, observing both visual frames and recordable runtime behavior, converting those observations into `S` and `K`, and storing one searchable record per effect. The right/online path starts with user text, then supports optional K-menu refinement, compares both channels with the database, ranks results by weighted fusion, and feeds the outputs into automated benchmarks, survey interfaces, or later adaptation.

### Expanded end-to-end pipeline

The practical implementation can be understood as a six-step offline indexer followed by a five-step online search path.

**Offline indexer**

1. Load each Unity prefab in a controlled capture scene.
2. Simulate the prefab with fixed timing and camera placement.
3. Capture multi-view frames and contact sheets for semantic understanding.
4. Extract or convert measured runtime behavior into a normalized kinematic JSON descriptor.
5. Ask a vision-language model to describe the rendered effect, then embed that text.
6. Store `id`, prefab path, generated description, semantic embedding, normalized `K`, provenance, and source artifact paths in the database.

**Online search path**

1. Accept a natural-language query.
2. Embed the query text into the same semantic space as the database descriptions.
3. Convert optional K-menu choices into query-side kinematic intent. The system may partially suggest menu values from text, but user-visible menu choices are the more reliable current path.
4. Compute `d_S` and `d_K` against every database effect.
5. Fuse distances with `(w_S, w_K)`, sort, and return top-k effects with previews and scores.

The important design choice is that the semantic and kinematic channels are built independently. Rendered frames support human-level appearance/intent matching, while runtime telemetry supports behavior matching. The final weighted score decides how much each channel should matter for a particular search.

---

## 3.2 Black-box simulation and data acquisition

### The core problem it solves
Real VFX are opaque: custom shaders, procedural geometry nodes, deeply nested sub-emitter hierarchies, engine-specific scripts — none with a uniform programmatic interface. Parsing prefabs / shader graphs / sub-emitter topologies is **brittle** (breaks on compiled shaders, version-locked assets, proprietary node types). Only works with guaranteed source access and known asset schema — rarely holds in production.

A Unity VFX prefab is therefore treated as an executable effect package rather than as a static file. One prefab may contain particle systems, VFX Graph components, mesh renderers, trail renderers, lights, materials, shaders, animation controllers, nested child objects, and custom scripts. The raw input identity is still preserved (`id`, name, source path), but the representation is derived from what the prefab does when Unity runs it. The same method should transfer to other game engines and 3D applications if they provide equivalent simulation, rendering, and observable-state APIs.

### The approach
Interact with each asset primarily through the engine's runtime simulation and rendering APIs. Avoid making retrieval depend on asset-file parsing or a fixed internal schema. Observe the output: rendered frames plus recordable runtime data such as positions, colors, sizes, bounds, activity, counts, and timing for supported components. This supports particle emitters, mesh animators, trails, lights, shader-driven geometry when observable, VFX Graph/Niagara-like nodes when extractor support exists, or any combination.

### Sampling procedure
- Instantiate prefab at world origin with fixed random seed (reproducibility).
- **Scale-normalize**: largest bounding dimension clamped to 4 world units → consistent spatial framing.
- Advance simulation through uniformly spaced time steps. The v001 paper run used **N = 20** time steps; the newer full-frame workflow uses **40** time steps.

$$t_k = \frac{T}{N}(k + 0.5), \quad k = 0, 1, \ldots, N-1$$

  where $T$ = effect duration estimated from active component lifetimes/emission windows.
  The $+0.5$ offset avoids $t_0 = 0$ (empty frame before spawn) and $t_{N-1} = T$ (after dissipation).
- At each step: read observable state of every active component through the runtime API. Complex VFX have multiple components (particles, mesh, lights, shader elements); **each is sampled separately, preserving per-component identity**.
- At each time step, render from **V = 8 viewpoints** on an orbit above the origin.
  - v001: 20 x 8 = 160 PNG frames per effect.
  - New full-frame workflow: 5 seconds at 8 samples per second = 40 time steps, so 40 x 8 = 320 PNG frames per effect.
- Pass frames through a **frame cleaner** that removes captures matching a "no-VFX" reference image → filters empty / near-empty frames before semantic description.

The current artifact workflow writes rendered frames to `Unity CLI/VFXData/Frames` and raw multi-component kinematic captures to `Unity CLI/VFXData/MultiK`. The 45-degree orbit view is also reused for GIF previews in the survey interface because it gives human reviewers a readable single-view summary of the effect.

### Per-snapshot data collected
1. Per-element observable state $(p_n, c_n, s_n)$ — world-space position, RGBA color, size for all $N(t_k)$ active elements across components.
2. Per-component centroid trajectory and average color → kinematic extraction.
3. Rendered frames from the V viewpoints → semantic description.

For each detected component, the raw capture also stores static metadata when available: component `id`, component type (`particleSystem`, `vfxGraph`, `mesh`, `light`, `trail`), inferred role (`core`, `trail`, `flash`, `aura`, `debris`), material flags (emissive, dissolve, distortion, noise, transparency), and particle-system settings such as emission shape, lifetime, start size, start color, max particles, and enabled modules. The synchronized frame-level measurements include time, position, scale, visible bounds, emissive color, alpha, active particle count or alive count, average velocity when available, light intensity, and trail bounds/color for trail renderers.

### Three practical properties
- **Schema-independent** — 2-node particle burst, 40-component layered spell, GPU-simulated fluid → same pipeline, no YAML parsed.
- **Source-agnostic** — packaged/compiled/encrypted assets work the same as open source, because we never read the asset file.
- **Engine-portable** — any rendering environment exposing per-particle state at a queried time step satisfies the interface. Only the extraction script is engine-specific; downstream representation/embedding/retrieval are tool-independent.

---

## 3.3 Semantic representation S

- Rendered frame sequence $I_i^{1:m}$ → Gemma-family VLM → concise textual description emphasizing: material impression, color palette, temporal rhythm, perceived intensity, motion, and high-level intent tags.
- Current v002 benchmark database descriptions were generated from full-frame contact-sheet views with Google AI Studio Gemma 4 31B.
- The current Qwen benchmark database embeds descriptions with local Ollama `qwen3-embedding:4b`, producing 2560-dimensional semantic vectors.
- The vision-language output is first stored as readable text:

$$T_i = g_{\text{vlm}}(I_i^{1:m})$$

  where $I_i^{1:m}$ is the multi-view rendered evidence for effect $i$.
- Text → fixed-length embedding:

$$S_i = f_{\text{embed}}\big(g_{\text{vlm}}(I_i^{1:m})\big)$$

  equivalently, $S_i = f_{\text{embed}}(T_i)$.

- At query time, user prompt may be expanded into paraphrases / style synonyms, then embedded into same space as $S_q$.
- **Semantic distance** — cosine distance:

$$d_S(i, q) = \tfrac{1}{2}\big(1 - \cos(S_i, S_q)\big)$$

- Earlier v001 notes used a deterministic hashed embedding fallback to keep retrieval operational when a real query embedding was unavailable. The newer v002 benchmark compares the normal embedding path with Qwen semantic embeddings for database and query-side semantic comparison.

The database keeps both the readable description and the numeric vector. The description is useful for auditing why an asset matches a query; the embedding is the searchable representation. This staged path:

$$\text{frames} \rightarrow \text{VLM description} \rightarrow \text{text embedding} \rightarrow S_i$$

means the system does not embed a Unity prefab directly. It first converts observed visual evidence into language aligned with artist queries, then embeds that text for cosine retrieval. This channel is strongest when the user query names visual concepts, game intent, material style, element type, or overall appearance.

---

## 3.4 Kinematic representation K

Unlike prior approaches that pool all sampled particles into one global representation (fine for single particle system), production VFX have **heterogeneous simulatable components** whose per-component motion and color histories carry distinct information.

`K` is the structured behavioral channel. It is not embedded with the same text model as `S`; it remains numeric and categorical so that duration, motion trails, color histories, shape, count curves, and component activity can be compared directly. This preserves behavior that may be lost if the runtime telemetry were compressed into a natural-language description.

### Per-component preservation
For each simulatable component in the prefab hierarchy, record:
- fixed-length center-of-mass trajectory
- HSVA color history
- shape label derived from spatial extent
- component role and type when available
- activity or count curve over the sampled lifetime
- component weight, often derived from visible activity or particle count

Structured descriptor:

$$K_i = \{\text{duration},\ \{c_j\}_{j=1}^{M_i}\}$$

where $M_i$ = number of simulatable components in effect $v_i$ and each $c_j$ carries per-component trail, color trail, shape label.

The converter derives behavior tags from the normalized telemetry, including color (`red`, `orange`, `blue`, `green`, `purple`), motion (`rise`, `fall`, `expand`, `contract`, `swirl`, `linear`), speed (`fast`, `medium`, `slow`), and effect type (`projectile`, `portal`, `hit`, `slash`, `aura`, `shield`, `generic`). These tags provide a compact bridge between raw kinematics and query-level intent.

### Query-side kinematic descriptor

Optional kinematic constraints are mapped to $K_q$ through K-menu choices such as type, element, motion, shape, color, speed, role, duration, count curve, and component count.

Current intended workflow:

1. The user starts with free text for semantic intent.
2. The system returns initial results.
3. The user refines with K-menu choices, similar to filters in search, media, game, and marketplace systems.
4. The backend fuses semantic distance and K-menu distance.

When the query is natural language, $K_q$ can still be produced in two ways: deterministic heuristics map words such as "blue", "fast", "beam", "slash", or "explosion" into tags and approximate fields; an LLM query-K generator can produce a richer structured descriptor. However, the final report should treat automatic prompt-to-K as partially solved only. The clean1004 K-menu benchmark shows that explicit K choices are useful and discriminative, while fully automatic text-to-K generation remains an improvement target.

### Component distance (for matched components)

$$D_{\text{comp}} = 0.5\,D_{\text{trail}} + 0.3\,D_{\text{color}} + 0.2\,D_{\text{shape}}$$

### Aggregate kinematic distance

$$d_K(i, q) = 0.20\,D_{\text{dur}} + 0.45\,D_{\text{compTerm}} + 0.35\,D_{\text{tag}}$$

- $D_{\text{compTerm}}$ = weighted component-matching term with unmatched/count penalties
- $D_{\text{tag}}$ = Jaccard-style distance over faceted kinematic tags

---

## 3.5 Kinematic JSON serialization

Each K serialized as structured JSON for reproducibility / backend compatibility. Core fields: `duration`, `components`, `origin`, `axis`.

Each entry in `components`:
1. shape label
2. fixed-length motion trail (8 × 3)
3. fixed-length color trail (8 HSVA samples)

$$K_i^{\text{json}} = \{\text{duration},\ \text{components}[\text{shape}, \text{trail}, \text{colorTrail}],\ \text{origin},\ \text{axis}\}$$

Robust to heterogeneous Stage 1 inputs.

### Current normalized K fields

The current normalized K schema is richer than the early v001 shorthand. In addition to duration and component trails, it stores or derives:

- component id
- component type
- component role
- component weight
- HSVA color trail
- count curve
- shape label
- inferred behavior tags

These fields make K useful as a behavioral fingerprint: it can represent whether an effect is a burst, slash, trail, pillar, portal, shield, looping aura, or multi-component layered effect. In the user workflow, K works as a similarity and refinement channel for the user's choices and ideas. The clean1004 benchmark shows that explicit K-menu input is highly discriminative; older Full44 diagnostics show that automatic query-side K generation is still less reliable.

A representative normalized record has this form:

```json
{
  "duration": 5.0,
  "components": [
    {
      "id": "Particle_up_(1)",
      "type": "particleSystem",
      "role": "core",
      "shape": "sphere",
      "trail": [[0.42, 0.58, -0.77]],
      "colorTrail": [{"h": 0.05, "s": 1.0, "v": 1.0, "a": 1.0}],
      "weight": 12.4,
      "countCurve": [0, 4, 12, 18, 8, 2, 0, 0]
    }
  ],
  "tags": {
    "color": ["orange"],
    "motion": ["rise", "expand"],
    "speed": ["slow"],
    "type": ["projectile"]
  }
}
```

The search database stores this `K` beside the semantic record, not inside it:

$$D_i = \{id_i,\ prefabPath_i,\ S_i,\ K_i,\ source_i\}$$

This produces a dual-index database. `S.embedding` supports vector search, while `K.duration`, `K.components`, `K.trail`, `K.colorTrail`, `K.countCurve`, and `K.tags` support structured behavioral search. Fusion is deferred until query time so the same stored record can support semantic-only, kinematic-only, and mixed retrieval.

---

## 3.6 Score normalization and fusion

Final ranking — lower is better:

$$\text{score}(i \mid q) = w_S^{\text{eff}}\,d_S(i, q) + w_K^{\text{eff}}\,d_K(i, q)$$

- $(w_S, w_K)$ user-specified channel weights.
- $(w_S^{\text{eff}}, w_K^{\text{eff}})$ after channel-availability normalization — if a channel is absent (e.g. text-only query with $w_K = 0$), effective weights redistribute so the present channel carries 1.0.
- Common benchmark settings include semantic-only (`w_S=1.0, w_K=0.0`), mixed retrieval (`w_S=0.7, w_K=0.3`), and kinematic-only (`w_S=0.0, w_K=1.0`).

The output is a ranked top-k list of effects. Each result can include the effect ID, score, prefab path, semantic description, and preview media such as the View-2 GIF used in the survey website. This makes the same ranking usable for artist-facing retrieval and for benchmark analysis.

### Why independent distances are possible
$S_i$ and $K_i$ come from **orthogonal observations of the same simulation** — rendered frames for appearance, runtime component state for motion. So they can be compared independently and fused at any ratio:
- text-only query → entirely $d_S$
- motion-constraint query → primarily $d_K$
- combined → balanced

Only possible because the two channels were **built from distinct observation types** rather than entangled into one feature vector.

The two distances answer different questions. $d_S$ asks whether the effect looks or means like the user's text; $d_K$ asks whether it moves and evolves like the intended behavior. Weighted fusion lets those notions of similarity be adjusted without rebuilding the database.

---

## 3.7 AI-assisted adaptation and cross-engine direction

Retrieval narrows candidates; top-ranked is rarely an exact match. Normal artist flow: adjust emission rate, lifetime, speed curves, colors, force fields, mesh shape keys, shader properties, lighting. This manual tuning is the main remaining friction after search.

### Why K is the right substrate for LLM adaptation
$K_i$ already encodes the dimensions most likely to need adjustment: duration, component trails (motion, expansion), color trails, semantic tags (type, element, motion style, speed).

### Target adaptation workflow
1. Express intent gap as structured delta: $\Delta K = K_q - K_{v^*}$ across duration, trail, color, tag.
2. Translate $\Delta K$ into natural-language edit brief using the effect's kinematic metadata.
3. Submit brief + effect's parameter schema to an LLM → specific parameter-change recommendations.

### Current status
Retrieval + benchmarking are operational. **Adaptation prompt construction is designed but not yet active in the command path.** Cross-engine extraction is also roadmap work: Unity is the current implementation, while Unreal, Blender, and other 3D applications would need their own capture layer that emits the same Stage-2 `R = (S, K)` schema.

Grounding insight: even though $v^*$'s internals are opaque, its **observable behavior** is fully described by $K_{v^*}$. The LLM doesn't need to know how the effect is built — only how its observable behavior differs from the query intent and which surface parameters the artist can adjust.

The practical future edit directions follow directly from the normalized fields: make the effect faster or slower, change color, increase duration, make motion more radial, add or reduce trail behavior, or shift from burst-like to sustained behavior. These are expressed against the observable representation even when the underlying prefab implementation remains opaque.

---

## 3.8 Complexity and practical considerations

### Offline indexing cost
Proportional to $N$ assets × $M$ samples per asset. Dominant costs per effect:
- Advancing Unity simulation M times
- Reading observable state across active components
- Capturing $V \cdot m$ rendered frames
- One vision-LLM call per effect

All **one-time offline** — JSON re-used for every subsequent query. Reprocessing only on library change.

### Online query cost
Bottleneck: **LLM translation** of user text into structured $K_q$ when online query-K generation is enabled. In the v001 timing run, translation took about **2.17 s** and dominated total latency; search itself was below 10 ms at prototype scale. Current local/online timing depends on provider, model, cache state, and rate limits.

Retrieval itself — compute $d_S$ and $d_K$ for all N effects and sort — runs in $O(N \cdot d)$. At the current 1004-effect scale this remains practical and is still much cheaper than VLM description generation or query embedding. For larger production libraries, the semantic channel can be moved to approximate nearest-neighbor indexing and K reranking can be applied to the top semantic candidates.

### Evaluation artifacts
The automated benchmark evaluates known query-target pairs with strict and relaxed Hit@1/3, MRR@5, top-1 distance, and final score. The current v002 1004-effect benchmark compares semantic-only, K-menu-only, and fused S/K settings using explicit prompt/K-menu cases. Older Full44 runs remain useful as diagnostics for heuristic K, online LLM query-K, and oracle database-K variants.

The main empirical pattern is that semantic-only retrieval remains strongest for exact target lookup, mixed `S70/K30` can remain competitive with stronger query-K generation, and K-only is weak when $K_q$ is produced from natural language. Oracle K retrieval is perfect, which indicates that the stored K descriptors and distance function are internally coherent; the unresolved issue is aligning generated query K with measured Unity telemetry.

Human opinion evaluation adds a subjective usefulness layer. The survey presents the target effect, its description, and top-5 results from S-only, S70/K30, and K-only systems. Reviewers can select useful matches and rate each system from 1 to 5, capturing visual usefulness beyond exact target hit metrics.

### Black-box portability
Changing rendering backend, upgrading engine, switching pipeline (Built-in / URP / HDRP), or moving to another runtime-capable 3D environment should not alter the retrieval formulation. Only the extraction script is engine/application-specific. Downstream schema, embedding, distances, ranking, benchmark analysis, and K-menu logic are intended to remain tool-independent. This is the direct consequence of treating effects as opaque runtime objects rather than as files with a fixed parseable schema.
