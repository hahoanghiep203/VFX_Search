# §3 Methodology

Library $V = \{v_i\}_{i=1}^N$. For each effect, build dual representation:

$$R_i = (S_i, K_i)$$

$S_i$ = semantic embedding from rendered frames; $K_i$ = kinematic descriptor from runtime simulation observations. User query $q$ → ranked list → adaptation suggestions for top result.

---

## 3.1 Pipeline overview

Two stages:

1. **Offline indexing** — each effect simulated in Unity, rendered at fixed intervals, transformed into semantic + kinematic descriptors.
2. **Online retrieval + adaptation** — query encoded, distances computed per modality, scores normalized/fused, LLM generates edit suggestions for top result.

This bifurcation keeps query latency low while keeping representations physically grounded (see Fig. 1).

---

## 3.2 Black-box simulation and data acquisition

### The core problem it solves
Real VFX are opaque: custom shaders, procedural geometry nodes, deeply nested sub-emitter hierarchies, engine-specific scripts — none with a uniform programmatic interface. Parsing prefabs / shader graphs / sub-emitter topologies is **brittle** (breaks on compiled shaders, version-locked assets, proprietary node types). Only works with guaranteed source access and known asset schema — rarely holds in production.

### The approach
Interact with each asset **only through the engine's runtime simulation API**. Never read asset files or component graphs. Observe the *output*: world-space positions, colors, sizes of all active elements at each sampled time step. Uniform interface across particle emitters, mesh animators, shader-driven geometry, VFX Graph nodes, or any combination.

### Sampling procedure
- Instantiate prefab at world origin with fixed random seed (reproducibility).
- **Scale-normalize**: largest bounding dimension clamped to 4 world units → consistent spatial framing.
- Advance simulation through **N = 20** uniformly spaced time steps with mid-interval sampling:

$$t_k = \frac{T}{N}(k + 0.5), \quad k = 0, 1, \ldots, N-1$$

  where $T$ = effect duration estimated from active component lifetimes/emission windows.
  The $+0.5$ offset avoids $t_0 = 0$ (empty frame before spawn) and $t_{N-1} = T$ (after dissipation).
- At each step: read observable state of every active component through the runtime API. Complex VFX have multiple components (particles, mesh, lights, shader elements); **each is sampled separately, preserving per-component identity**.
- At each of N steps, render from **V = 8 viewpoints** on an orbit above the origin → **N × V = 160 PNG frames per effect**.
- Pass frames through a **frame cleaner** that removes captures matching a "no-VFX" reference image → filters empty / near-empty frames before semantic description.

### Per-snapshot data collected
1. Per-element observable state $(p_n, c_n, s_n)$ — world-space position, RGBA color, size for all $N(t_k)$ active elements across components.
2. Per-component centroid trajectory and average color → kinematic extraction.
3. Rendered frames from the V viewpoints → semantic description.

### Three practical properties
- **Schema-independent** — 2-node particle burst, 40-component layered spell, GPU-simulated fluid → same pipeline, no YAML parsed.
- **Source-agnostic** — packaged/compiled/encrypted assets work the same as open source, because we never read the asset file.
- **Engine-portable** — any rendering environment exposing per-particle state at a queried time step satisfies the interface. Only the extraction script is engine-specific; downstream representation/embedding/retrieval are tool-independent.

---

## 3.3 Semantic representation S

- Rendered frame sequence $I_i^{1:m}$ → Gemma E4B VLM (Gemma 4 family) → concise textual description emphasizing: material impression, color palette, temporal rhythm, perceived intensity, high-level intent tags.
- Text → fixed-length embedding:

$$S_i = f_{\text{embed}}\big(g_{\text{vlm}}(I_i^{1:m})\big)$$

- At query time, user prompt may be expanded into paraphrases / style synonyms, then embedded into same space as $S_q$.
- **Semantic distance** — cosine distance:

$$d_S(i, q) = \tfrac{1}{2}\big(1 - \cos(S_i, S_q)\big)$$

- In current backend path: if explicit query embedding is unavailable, a **deterministic hashed embedding** is generated from query text to keep retrieval operational.

---

## 3.4 Kinematic representation K

Unlike prior approaches that pool all sampled particles into one global representation (fine for single particle system), production VFX have **heterogeneous simulatable components** whose per-component motion and color histories carry distinct information.

### Per-component preservation
For each simulatable component in the prefab hierarchy, record:
- fixed-length center-of-mass trajectory
- HSVA color history
- shape label derived from spatial extent

Structured descriptor:

$$K_i = \{\text{duration},\ \{c_j\}_{j=1}^{M_i}\}$$

where $M_i$ = number of simulatable components in effect $v_i$ and each $c_j$ carries per-component trail, color trail, shape label.

### Query-side kinematic descriptor
Optional kinematic constraints mapped to $K_q$ (shape, motion, duration dropdowns etc.).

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

---

## 3.6 Score normalization and fusion

Final ranking — lower is better:

$$\text{score}(i \mid q) = w_S^{\text{eff}}\,d_S(i, q) + w_K^{\text{eff}}\,d_K(i, q)$$

- $(w_S, w_K)$ user-specified channel weights.
- $(w_S^{\text{eff}}, w_K^{\text{eff}})$ after channel-availability normalization — if a channel is absent (e.g. text-only query with $w_K = 0$), effective weights redistribute so the present channel carries 1.0.

### Why independent distances are possible
$S_i$ and $K_i$ come from **orthogonal observations of the same simulation** — rendered frames for appearance, runtime component state for motion. So they can be compared independently and fused at any ratio:
- text-only query → entirely $d_S$
- motion-constraint query → primarily $d_K$
- combined → balanced

Only possible because the two channels were **built from distinct observation types** rather than entangled into one feature vector.

---

## 3.7 LLM-based adaptation

Retrieval narrows candidates; top-ranked is rarely an exact match. Normal artist flow: adjust emission rate, lifetime, speed curves, colors, force fields, mesh shape keys, shader properties, lighting. This manual tuning is the main remaining friction after search.

### Why K is the right substrate for LLM adaptation
$K_i$ already encodes the dimensions most likely to need adjustment: duration, component trails (motion, expansion), color trails, semantic tags (type, element, motion style, speed).

### Target adaptation workflow
1. Express intent gap as structured delta: $\Delta K = K_q - K_{v^*}$ across duration, trail, color, tag.
2. Translate $\Delta K$ into natural-language edit brief using the effect's kinematic metadata.
3. Submit brief + effect's parameter schema to an LLM → specific parameter-change recommendations.

### Current status
Retrieval + benchmarking fully operational. **Adaptation prompt construction is designed but not yet active in the command path.**

Grounding insight: even though $v^*$'s internals are opaque, its **observable behavior** is fully described by $K_{v^*}$. The LLM doesn't need to know how the effect is built — only how its observable behavior differs from the query intent and which surface parameters the artist can adjust.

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
Bottleneck: **LLM translation** of user text into structured $K_q$. **~99.6% of query latency** (measured 2.17 s avg under Google AI Studio `gemma-4-31b-it`; Ollama `gemma4:e4b` is host-GPU-dependent).

Retrieval itself — compute $d_S$ and $d_K$ for all N effects and sort — runs in $O(N \cdot d)$ and takes **< 10 ms at N = 22**. Grows linearly but bounded by ANN indexing when N scales to thousands.

### Black-box portability
Changing rendering backend, upgrading engine, switching pipeline (Built-in / URP / HDRP) does **not** alter the retrieval formulation. Only the extraction script is engine-specific. Downstream schema, embedding, distances, ranking are tool-independent. Direct consequence of refusing to read asset internals.
