# Presentation: AI-Powered Retrieval Pipeline of Complex Visual Effects

> **Total time: ~10 minutes** — Suggested pacing is noted per slide.
> Each slide has two sections:
> - **📊 Content** — What appears on the slide (text, figures, tables)
> - **🎤 Speech** — What you say while presenting

---

## Slide 1 — Title Slide *(~30s)*

### 📊 Content

**AI-Powered Retrieval Pipeline of Complex Visual Effects**

Ha Hoang Hiep, Doan Nguyen Nam

*Hanoi University of Science and Technology*

Keywords: Computer Graphics · Information Retrieval · Large Language Models · Visual Effects

### 🎤 Speech

> Good morning/afternoon everyone. My name is [Name], and today I will be presenting our work titled "AI-Powered Retrieval Pipeline of Complex Visual Effects." This is joint work with my co-author at Hanoi University of Science and Technology. Our work addresses the challenge of finding the right visual effect from large asset libraries by combining AI-powered semantic understanding with physics-based motion analysis.

---

## Slide 2 — Problem & Motivation *(~1 min)*

### 📊 Content

**The VFX Discovery Problem**

- Modern VFX authoring tools expose **hundreds of interdependent parameters** (emission rate, lifetime, speed, force fields, sub-emitters…)
- Translating *"a slow blue healing circle that expands gently from the ground"* into parameter values requires **years of domain expertise**
- Asset library names are **cryptic & inconsistent**: `FX_01b`, `ps_sparkle_v3`
- Two assets both called "fireball" can look **completely different** in motion, scale, and timing
- Manual browsing **does not scale** for libraries with thousands of effects

> 📷 **Picture description**: A collage showing (left) a Unity particle system inspector with dozens of parameters, (center) a list of cryptically named VFX assets in a project browser, (right) two visually different "fireball" effects side-by-side to illustrate naming inconsistency.

### 🎤 Speech

> Let me start with the core problem. Creating or even *finding* the right visual effect is surprisingly difficult. Modern engines like Unity expose hundreds of interdependent parameters — emission rates, lifetimes, force fields, sub-emitter hierarchies — and translating a simple description like "a slow blue healing circle" into those parameters requires significant domain expertise.
>
> Even if you don't need to create effects from scratch, finding the right one in a large library is its own challenge. Asset names are often cryptic — things like FX_01b — and even descriptive names can be misleading. Two assets both named "fireball" might look completely different in practice. Manual browsing simply does not scale when your library has thousands of entries.

---

## Slide 3 — Key Insight: Two Dimensions *(~45s)*

### 📊 Content

**Why One Dimension Is Not Enough**

| | Fire Spiral | Ice Spiral | Fire Ring |
|---|:---:|:---:|:---:|
| **Semantic** (appearance) | 🔥 Fire | ❄️ Ice | 🔥 Fire |
| **Kinematic** (motion) | 🌀 Spiral | 🌀 Spiral | ⭕ Ring |

Two orthogonal axes:
1. **Semantic similarity** (*S*) — *what* the effect looks like (fire, ice, heal, electric)
2. **Kinematic similarity** (*K*) — *how* the effect moves (expanding, rising, spinning, burst)

> Previous methods **conflate** these two → results match appearance but wrong motion, or vice versa.

### 🎤 Speech

> Our key insight is that effective VFX retrieval requires *two independent dimensions*. Consider this example: a fire spiral and an ice spiral share the same spiral motion pattern but look completely different. Conversely, a fireball and a fire ring share the fire appearance but move very differently.
>
> We call these two axes "semantic similarity" — capturing what the effect looks like — and "kinematic similarity" — capturing how it moves. Previous text-only retrieval methods tend to conflate these two, returning results that match appearance but miss the motion, or the other way around. Our system explicitly separates them.

---

## Slide 4 — Proposed Approach Overview *(~45s)*

### 📊 Content

**Our Approach: Black-Box Dual-Representation Retrieval**

Core ideas:
1. **Treat VFX as black boxes** — no parsing of prefab files, shaders, or sub-system hierarchies
2. **Dual representation** $R = (S, K)$ for every effect:
   - $S$ — Semantic embedding from VLM-generated descriptions
   - $K$ — Kinematic descriptor from simulated particle trajectories
3. **Weighted fusion** at query time with user-controlled balance
4. **Roadmap** for LLM-assisted post-retrieval adaptation

**Single uniform query to the engine:**
> *"At time t, what are the positions and colors of all active particles?"*

Works for billboard particles, mesh particles, nested sub-emitters, arbitrary complexity.

### 🎤 Speech

> Here is our approach in a nutshell. We treat every VFX asset as a black box. We don't parse YAML configurations, shader graphs, or subsystem topologies. Instead, we ask the engine one simple question: "At time t, what are the positions and colors of all active particles?"
>
> From those observations, we construct a dual representation for each effect — a semantic embedding S derived from rendered frames through a vision-language model, and a kinematic descriptor K derived from the simulated particle trajectories. At query time, users provide a natural language description, and the system retrieves results using a weighted combination of both distances, with fully user-controllable balance.

---

## Slide 5 — Pipeline Architecture *(~1 min)*

### 📊 Content

**System Pipeline**

> 📷 **Picture description**: The full pipeline diagram (this is `figure1.PNG` from the paper). It should show two main stages:
> - **Stage 1 (Offline Indexing)**: VFX Prefab → Black-box Simulation → Rendered Frames + Particle Trajectories → VLM Description → Semantic Embedding *S* / PCA + Spherical Coords → Kinematic Descriptor *K* → JSON Database
> - **Stage 2 (Online Retrieval)**: User Query → Query Embedding + Translated K → Weighted Distance Scoring → Ranked Results → (Planned: Adaptation Suggestions)

Two-stage design:
- **Offline**: Heavy computation done once per library (simulation, rendering, VLM inference)
- **Online**: Lightweight scoring — search takes **~0.008s**, total query **~2.2s** (dominated by LLM translation)

### 🎤 Speech

> The system has a clean two-stage architecture. In the offline indexing stage, every effect in the library is simulated in Unity, rendered at fixed time intervals, and transformed into both semantic and kinematic descriptors. This is stored as a JSON database.
>
> At query time — the online stage — the user's natural language query is translated into a query representation, distances are computed across both modalities, and results are ranked. The beauty of this split is that the expensive work — simulation, rendering, VLM inference — is done once, while the actual search is nearly instantaneous at about 8 milliseconds. The total query time of roughly 2.2 seconds is dominated by the LLM translation step.

---

## Slide 6 — Black-Box Simulation *(~45s)*

### 📊 Content

**Stage 1a: Black-Box Simulation & Data Acquisition**

For each VFX asset, simulate for duration $T$ with $N = 8$ time steps:

$$t_k = \frac{T}{N}(k + 0.5), \quad k = 0, 1, \dots, N-1$$

At each step, collect:
- **Particle states**: position, velocity, size, color, lifetime
- **Global statistics**: active count, spatial extent, centroid
- **Rendered frames**: PNG from predefined camera viewpoints

> 📷 **Picture description**: A filmstrip-style row of 8 captured frames from a single VFX effect at different time steps, showing how the effect evolves over time (e.g., a fireball expanding, peaking, and fading).

✅ Engine-agnostic — works on any renderable VFX format
✅ No prefab YAML parsing, no shader graph inspection

### 🎤 Speech

> Let me walk through the offline stage. For each VFX asset, we instantiate it in Unity and simulate it, sampling at 8 evenly spaced time steps using mid-interval sampling to avoid empty initial frames and degenerate end states.
>
> At each time step, we collect the full particle state — positions, velocities, colors, sizes — along with global statistics like spatial extent, and we also capture a rendered image. The key advantage here is that this single interface works for any type of effect: billboard particles, mesh particles, nested sub-emitters, VFX Graph effects — anything that can be rendered.

---

## Slide 7 — Semantic Representation *(~45s)*

### 📊 Content

**Stage 1b: Semantic Representation *S***

```
Rendered Frames → Gemma 4 VLM → Text Description → Text Embedding Model → S ∈ ℝ^1536
```

$$S_i = f_{\text{embed}}\!\left(g_{\text{vlm}}\!\left(I_i^{1:m}\right)\right)$$

- **Gemma 4** (Google DeepMind): open-weight multimodal model, 256K context, Apache 2.0 license
- Generates concise descriptions emphasizing: material, color palette, temporal rhythm, intensity, intent tags
- Much more discriminative than cryptic asset names

**Semantic distance** (cosine):
$$d_S(i,q) = \frac{1}{2}\left(1 - \cos(S_i, S_q)\right) \in [0, 1]$$

> 📷 **Picture description**: An example showing 4 rendered frames of a VFX effect fed into the Gemma 4 model, producing a text description like: *"A bright golden portal ring with rotating particles, emitting vertical light beams with warm yellow glow, pulsing at medium tempo"*, and then that text being converted to an embedding vector.

### 🎤 Speech

> For the semantic channel, we take the rendered frame sequence and pass it to Gemma 4, an open-weight vision-language model from Google DeepMind. The model generates a concise textual description focusing on visible attributes — the material impression, color palette, temporal rhythm, and perceived intensity.
>
> This description is then embedded into a fixed-length vector using a text embedding model. The key advantage over name-based retrieval is that these descriptions are genuinely *discriminative*. Instead of relying on a cryptic name like "FX_01b", we get a rich semantic description that captures what the effect actually looks and feels like. Distance is measured using cosine similarity, bounded between 0 and 1.

---

## Slide 8 — Kinematic Representation *(~1 min)*

### 📊 Content

**Stage 1c: Kinematic Representation *K***

Pipeline:
1. **Center & align** — PCA-based symmetry axis detection → canonical frame
2. **Trail construction** — Fixed-length 8×3 motion trail from stepwise position deltas
3. **Color trail** — 8 samples in HSVA space
4. **Shape & duration** — Coarse labels (circle, sphere, cylinder…) + temporal length

**JSON Serialization:**
```json
{
  "duration": 2.5,
  "components": [{
    "shape": "sphere",
    "trail": [[0,0,0], [0.1,0.3,0], ...],   // 8×3
    "colorTrail": [[0.08,1.0,0.9,1.0], ...]  // 8× HSVA
  }],
  "origin": [0, 0, 0],
  "axis": [0, 1, 0]
}
```

**Kinematic distance** (component-aware):
$$d_K = 0.20 \cdot D_{\text{dur}} + 0.45 \cdot D_{\text{comp}} + 0.35 \cdot D_{\text{tag}}$$

### 🎤 Speech

> For the kinematic channel, we construct a compact motion descriptor directly from particle trajectories. First, all sampled positions are centered and aligned to a canonical frame using PCA-based principal axis estimation — this makes the descriptor rotation-invariant.
>
> We then build a fixed-length motion trail from stepwise position deltas, a color trail in HSVA space, and retain shape labels and duration as coarse priors. Everything is serialized as structured JSON.
>
> The kinematic distance is component-aware. It uses greedy one-to-one component matching with sub-distances for trail similarity, color similarity, and shape matching, plus a Jaccard-style tag distance and a duration term. The weights you see here — 0.20 for duration, 0.45 for component matching, 0.35 for tags — were tuned through our benchmark experiments.

---

## Slide 9 — Score Fusion *(~30s)*

### 📊 Content

**Weighted Fusion & Ranking**

Final ranking (lower is better):

$$\text{score}(i \mid q) = w_S^{\text{eff}} \cdot d_S(i, q) + w_K^{\text{eff}} \cdot d_K(i, q)$$

- User controls $(w_S, w_K)$ — e.g., (1.0, 0.0) for pure semantic, (0.5, 0.5) for balanced
- **Channel-aware normalization**: if one channel is unavailable, weights renormalize automatically
- Brute-force ranking over all effects — $O(Nd)$ complexity, practical for typical library sizes

### 🎤 Speech

> At query time, the final ranking score is a simple weighted sum of semantic and kinematic distances. The user has direct control over the balance: for example, setting semantic weight to 1.0 for pure appearance matching, or 0.5/0.5 for a balanced search.
>
> An important practical detail is channel-aware normalization: if one channel is unavailable for a query, the system automatically renormalizes to the available channel. Ranking is brute-force over all effects, which is efficient enough for typical game production library sizes.

---

## Slide 10 — Experimental Setup *(~30s)*

### 📊 Content

**Evaluation Setup**

- **Environment**: Unity 2022.3 + Python 3.13
- **Library**: 22 VFX effects
- **Three benchmark suites**:

| Suite | Queries | Repeats | Total Runs | Purpose |
|---|:---:|:---:|:---:|---|
| Query10 (Baseline / Extended / Noisy) | 10 each | 10 | 500 each | Robustness & phrasing sensitivity |
| Full22 (ID-based) | 22 | 20 | 2,200 | Identity retrieval precision |
| Top5 (Intent-weight) | 5 intents × 5 weights | 1 | 25 | Qualitative weight behavior |

- **Metrics**: Hit@1, Hit@3, MRR@5 (strict & relaxed), Avg Score, Avg Distance
- **Weight sweep**: $(w_S, w_K) \in \{(1.0,0.0),\ (0.7,0.3),\ (0.5,0.5),\ (0.3,0.7),\ (0.0,1.0)\}$

### 🎤 Speech

> We evaluated our system across three benchmark suites. The Query10 suite tests retrieval with baseline, extended, and noisy phrasings — 500 runs per suite — to measure robustness. The Full22 suite uses 22 identity-based queries with 20 repeats each — 2,200 runs total — to stress-test retrieval precision. And the Top5 suite evaluates five specific intents across all weight settings to study qualitative weight behavior.
>
> All experiments sweep five weight settings from pure semantic to pure kinematic. We report standard retrieval metrics including Hit@1, Hit@3, and MRR@5 under both strict and relaxed target matching.

---

## Slide 11 — Key Results *(~1 min 15s)*

### 📊 Content

**Results: Full22 Benchmark (22 effects, 2200 runs)**

| $w_S$ | $w_K$ | Strict Hit@1 | Strict MRR@5 | Avg Score |
|:---:|:---:|:---:|:---:|:---:|
| **1.0** | **0.0** | **0.9545** | **0.9659** | 0.6026 |
| 0.7 | 0.3 | 0.9091 | 0.9318 | 0.5917 |
| 0.5 | 0.5 | 0.5909 | 0.7455 | 0.5893 |
| 0.3 | 0.7 | 0.4545 | 0.6023 | 0.5938 |
| 0.0 | 1.0 | 0.1818 | 0.3561 | 0.6069 |

**Key findings:**
- ✅ Semantic-heavy weighting → **best ranking quality** (95.5% Hit@1)
- ✅ Kinematic channel adds **robustness for noisy queries** (Noisy-10: Hit@1 jumps from 0.80 → 1.00 at (0.7, 0.3))
- ⚡ Search time **~8ms** — translation dominates at ~2.2s total
- ⚠️ Kinematic-only can improve avg score but **degrades rank correctness**

### 🎤 Speech

> Here are our key results on the Full22 benchmark, which is our most rigorous evaluation. Pure semantic weighting achieves 95.5% strict Hit@1 and a 96.6% MRR@5 — that's outstanding retrieval precision.
>
> As we increase the kinematic weight, ranking quality degrades progressively. However — and this is an important nuance — kinematic-only weighting actually achieves the highest average score. This shows that score optimization and rank quality can diverge, a well-known phenomenon in fusion-based retrieval.
>
> The kinematic channel proves its value in the noisy query suite, where adding a moderate kinematic component at 0.7/0.3 weighting improved the relaxed Hit@1 from 0.80 to a perfect 1.00. This demonstrates that the kinematic axis provides genuine complementary robustness.
>
> From a practical standpoint, search takes only about 8 milliseconds — the total query time of 2.2 seconds is almost entirely the LLM translation step.

---

## Slide 12 — Qualitative Demo *(~45s)*

### 📊 Content

**Qualitative: Top-5 Intent Retrieval Examples**

| Intent Query | Top-1 Result (at $w_S$=1.0) | Score |
|---|---|:---:|
| *"A fast red-orange fireball projectile with sparks and a long flame trail"* | FX_Fireball | 0.772 |
| *"A defensive blue energy shield dome expanding around the player"* | FX_LootDrop_Blue | 0.682 |
| *"A rapid blue electric directional beam strike with bright impact"* | vfx_StylizedBeam_v2 | 0.696 |
| *"A ground eruption where rocky earth spikes burst upward with dust"* | vfxgraph_Earthbender_v1 | 0.672 |
| *"A magical yellow arcane portal with rotating ring and vertical light column"* | vfx_ArcanePortal_v11_Yellow | 0.718 |

> 📷 **Picture description**: A 5-row gallery showing each intent query on the left and a screenshot/render of the top-1 retrieved VFX effect on the right. Example: "Fire Projectile" query → screenshot of FX_Fireball, "Arcane Portal" query → screenshot of vfx_ArcanePortal_v11_Yellow, etc. Show the VFX renders side by side with the query text so the audience can visually verify the match quality.

### 🎤 Speech

> Let me show you some qualitative results. Here are five intent queries and their top-1 retrieved results with semantic-only weighting. The system correctly identifies a fireball for a fire projectile query, the earth bender effect for a ground eruption, and the arcane portal for a portal query.
>
> What's notable is that these matches are achieved purely from VLM-generated descriptions — the system never sees the asset names during retrieval. The descriptions produced by Gemma 4 are discriminative enough to distinguish between effects that might have similar names but very different appearances.

---

## Slide 13 — Conclusion & Future Work *(~45s)*

### 📊 Content

**Contributions**

1. 🔲 **Black-box kinematic extraction** — rotation-invariant motion descriptor via PCA + spherical coords, works on any VFX format
2. 👁️ **Vision-language semantic pipeline** — Gemma 4 VLM generates descriptors far richer than asset names
3. 🔀 **Multimodal fusion search** — channel-aware weighted scoring with user-controlled balance
4. 📊 **Benchmarked retrieval workflow** — 3,200+ runs across multiple suites

**Future Work**

- **LLM-assisted adaptation**: after retrieval, auto-suggest parameter edits to match user intent
- **Image query mode**: search by uploading a reference image or sketch
- **Full Z-score normalization**: dataset-level calibration for consistent cross-channel weighting
- **Interactive refine loop**: "more like this" iterative exploration

### 🎤 Speech

> To summarize, we make four main contributions. First, a black-box kinematic extraction method that works on any renderable VFX without parsing internal structures. Second, a vision-language pipeline using Gemma 4 that produces far more discriminative descriptors than asset names. Third, a multimodal fusion search with user-controlled semantic-kinematic balance. And fourth, a thoroughly benchmarked retrieval workflow with over 3,200 experimental runs.
>
> Looking forward, we are working on LLM-assisted adaptation — where after retrieval, the system would automatically suggest parameter edits to better match user intent. We also plan to support image-based queries, full dataset-level normalization, and an interactive "more like this" refinement loop.
>
> Thank you for your attention. I'm happy to take any questions.

---

## Summary: Slide Timing

| Slide | Topic | Time |
|:---:|---|:---:|
| 1 | Title | 0:30 |
| 2 | Problem & Motivation | 1:00 |
| 3 | Key Insight: Two Dimensions | 0:45 |
| 4 | Proposed Approach | 0:45 |
| 5 | Pipeline Architecture | 1:00 |
| 6 | Black-Box Simulation | 0:45 |
| 7 | Semantic Representation | 0:45 |
| 8 | Kinematic Representation | 1:00 |
| 9 | Score Fusion | 0:30 |
| 10 | Experimental Setup | 0:30 |
| 11 | Key Results | 1:15 |
| 12 | Qualitative Demo | 0:45 |
| 13 | Conclusion & Future Work | 0:45 |
| | **Total** | **~10:15** |
