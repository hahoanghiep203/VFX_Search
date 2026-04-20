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

Grounded in KinemaFX [Zhang et al., UIST '25] — a concurrent work that independently validates this split:

> *"Relying solely on style and emotional impression makes the description too abstract"* — KinemaFX formative study (Finding F1)

Formal model: $R = (S, K)$ — same decomposition, independently arrived at

| | Fire Spiral | Ice Spiral | Fire Ring |
|---|:---:|:---:|:---:|
| **S** — Semantic (appearance, style, intent) | 🔥 warm, explosive | ❄️ cool, arcane | 🔥 warm, explosive |
| **K** — Kinematic (shape · trail · duration) | Sphere · Cone Curved · 2s | Sphere · Cone Curved · 2s | Circle · Sphere Linear · 2s |

- **S** = color palette, material, emotional tone, usage intent — well expressed in language
- **K** = shape ∈ {circle, cylinder, sphere} · trail (static / cone linear / cone curved / sphere linear / sphere curved) · duration — **poorly captured by language alone**

> Text-only retrieval **conflates** S and K → matches appearance but wrong motion, or vice versa.

### 🎤 Speech

> Our key insight is that effective VFX retrieval requires two orthogonal dimensions, each capturing something that language alone cannot fully express.
>
> This is independently validated by KinemaFX, a concurrent work published at UIST 2025. Their formative study with six VFX creators found that kinematic behavior — how an effect moves — is crucial but systematically under-described in text. Creators said things like: "Relying solely on style and emotional impression makes the description too abstract." They resorted to hand gestures and sketches to convey what words couldn't.
>
> We formalize this as R equals (S, K). S captures appearance, color, emotional tone, and usage intent — things language handles well. K captures emission shape, particle trajectory as spherical-coordinate deltas over time, and duration — things that need structured representation. A fire spiral and an ice spiral share the same K but differ in S. A fire spiral and a fire ring share the same S but differ in K. Our system exploits both axes independently.

---

## Slide 4 — Proposed Approach Overview *(~45s)*

### 📊 Content

**Our Approach: Two-Stage Dual-Representation Retrieval**

Inspired by the same two-stage decomposition independently proposed in KinemaFX [Zhang et al., UIST '25]:

| Stage | Goal | When |
|---|---|:---:|
| **Stage 1 — Indexing** | Convert every VFX prefab into a structured representation $R = (S, K)$ | Offline (once) |
| **Stage 2 — Search** | Given a user query, align & score via semantic + kinematic distance metric | Online (per query) |

**Dual representation** $R = (S, K)$ for every effect:
- $S$ — Semantic embedding: VLM-generated description → 1536-dim vector (appearance, material, tone, intent)
- $K$ — Kinematic descriptor: emission shape · delta motion trail · HSVA color trail · duration · tags

**Black-box capture interface** (Stage 1 foundation):
> *"At time t, what are the positions and colors of all active particles?"*

Works for billboard particles, mesh particles, nested sub-emitters, arbitrary complexity — no shader parsing required.

### 🎤 Speech

> Our approach is a two-stage pipeline, the same decomposition independently proposed by KinemaFX. Stage 1 is offline indexing: for every VFX prefab in the library, we convert it into a structured representation R equals (S, K). Stage 2 is online search: given a user's natural language query, we translate it into the same representation space and find the closest matches using a weighted combination of semantic and kinematic distance metrics.
>
> The foundation of Stage 1 is a single black-box capture interface. Rather than parsing shader graphs or internal subsystem configurations, we simply ask: "At time t, what are the positions and colors of all active particles?" This works for any renderable VFX format — billboard particles, mesh particles, nested sub-emitters — anything Unity can render.

---

## Slide 5 — Pipeline Architecture *(~1 min)*

### 📊 Content

**System Pipeline — Two Stages**

> 📷 **Picture description**: A two-row pipeline diagram modeled after KinemaFX Figure 7.
>
> **Stage 1 — Convert VFX into Structured Representation** (top row):
> - `VFX Prefab` → `Scale Normalize (max dim=4)` → `Simulate & Capture` → `160 Frames (8 views × 20 steps)` → `Frame Cleaner` → **two parallel tracks**:
>   - *Semantic track*: `Gemma 4 VLM (Python)` → `Text Description` → `Embed` → **S** (1536-dim)
>   - *Kinematic track*: `centerTrail + RGBA (Unity)` → `Δ-trail + HSVA + Tags (Python)` → **K** (shape · trail · color · duration)
> - → `database.json`
>
> **Stage 2 — Search via Alignment & Distance Metric** (bottom row):
> - `User Query (text)` → **two parallel tracks**:
>   - *Semantic*: `Text Embedding` → **query S**
>   - *Kinematic*: `LLM Translator` → **query K**
> - → `Weighted Distance: w_S · d_S + w_K · d_K` → `Brute-force Ranking` → **Top-K Results**

**Key properties:**
- Stage 1 is **offline** — heavy computation (VLM, simulation) done once per library
- Stage 2 is **online** — scoring ~**0.008s**; total query ~**2.2s** (dominated by LLM translation)
- Both stages share the same representation space $R = (S, K)$

### 🎤 Speech

> Here is the full two-stage pipeline. Stage 1 converts every VFX prefab into a structured representation stored in a database. Unity handles simulation and frame capture — 160 frames per effect across 8 camera views and 20 time steps. A frame cleaner removes empty captures. Then two parallel tracks build the representation: the semantic track passes cleaned frames through Gemma 4 to get a rich text description, which is embedded into a 1536-dimensional vector S. The kinematic track extracts particle center-of-mass trajectories in Unity, then converts them in Python to delta motion vectors, HSVA color trails, and inferred tags — forming the kinematic descriptor K.
>
> Stage 2 is the online search. The user's text is processed along the same two tracks — embedded into a query S, and translated by an LLM into a query K. We then compute weighted distances across both channels and rank all effects. Scoring itself takes 8 milliseconds; the total 2.2-second query time is dominated by the LLM translation step.

---

## Slide 6 — Black-Box Simulation *(~45s)*

### 📊 Content

**Stage 1a: Black-Box Simulation & Data Acquisition**

For each VFX prefab:
1. **Normalize scale** — largest bounding dimension clamped to 4 world units for consistent capture
2. **Simulate** for duration $T$ with $N = 20$ evenly-spaced time steps using **mid-interval sampling**:

$$t_k = \frac{T}{N}\!\left(k + 0.5\right), \quad k = 0, 1, \dots, N-1$$

> **Why mid-interval?** Shifting each sample to the *center* of its interval — not the boundary — avoids two failure modes: $t_0 = 0$ would capture the first frame before any particles have spawned (empty), and $t_{N-1} = T$ may capture after all particles have dissipated (also empty). The $+0.5$ offset guarantees every sample falls inside an active phase of the effect.

3. At each step, collect:
   - **Particle states**: world-space position, color (RGBA), size
   - **Centroid trajectory**: center-of-mass per snapshot
4. **Capture frames** — 8 orbiting camera viewpoints × 20 time steps = **160 PNG frames** per effect
5. **Frame cleaning** — remove frames matching the "No-FX" reference set (8 baseline frames) to filter empty captures

> 📷 **Picture description**: A filmstrip-style row of captured frames from a single VFX effect at different time steps and viewing angles, showing how the effect evolves over time (e.g., a fireball expanding, peaking, and fading across multiple camera angles).

✅ Engine-agnostic — works on any renderable VFX format
✅ No prefab YAML parsing, no shader graph inspection

### 🎤 Speech

> Let me walk through Stage 1. For each VFX prefab, we first normalize its scale so the largest dimension is exactly 4 world units — this ensures consistent framing across effects of wildly different sizes.
>
> We then simulate each effect and sample at 20 evenly spaced time steps. The formula divides the total duration T into N equal intervals, then places each sample at the center of its interval — that's the plus-half offset. Sampling at exactly t equals zero would capture the very first frame before any particles have spawned; sampling at t equals T might catch the tail end after all particles have faded. The mid-interval offset sidesteps both problems, ensuring every sample hits an active, visible phase of the effect. We capture 8 orbiting camera views at each of 20 time steps, giving us 160 PNG frames per effect. A frame cleaner then filters out frames that are too similar to a "no-VFX" baseline — empty captures that would only add noise to the VLM analysis. The key advantage of this whole approach is that this single interface works for any renderable effect: billboard particles, mesh particles, nested sub-emitters, VFX Graph — anything.

---

## Slide 7 — Semantic Representation *(~45s)*

### 📊 Content

**Stage 1b: Semantic Representation *S***

```
Cleaned Frames → Gemma 4 VLM (Python) → Text Description → Text Embedding → S ∈ ℝ^1536
```

$$S_i = f_{\text{embed}}\!\left(g_{\text{vlm}}\!\left(I_i^{1:m}\right)\right)$$

- **Gemma 4** (Google DeepMind): open-weight multimodal model, Apache 2.0 license
  - Run locally via **Ollama** (`gemma4:e4b`) or via **Google AI Studio** cloud API
- Generates concise descriptions emphasizing: material, color palette, temporal rhythm, intensity, likely game usage intent
- Description embedded to a 1536-dim vector (deterministic hash-based for reproducible benchmarking)
- Much more discriminative than cryptic asset names

**Semantic distance** (cosine):
$$d_S(i,q) = \frac{1}{2}\left(1 - \cos(S_i, S_q)\right) \in [0, 1]$$

> 📷 **Picture description**: An example showing several cleaned rendered frames of a VFX effect fed into the Gemma 4 model (run in Python), producing a text description like: *"A bright golden portal ring with rotating particles, emitting vertical light beams with warm yellow glow, pulsing at medium tempo"*, and then that text being converted to a 1536-dim embedding vector.

### 🎤 Speech

> For the semantic channel, the cleaned frames are passed to Gemma 4, an open-weight vision-language model from Google DeepMind, running in Python — either locally via Ollama or through the Google AI Studio API. The model generates a concise textual description focusing on visible attributes — the material, color palette, temporal rhythm, and perceived game intent.
>
> This description is embedded into a 1536-dimensional vector. For our benchmarking experiments we use a deterministic hash-based embedding, which makes results fully reproducible without requiring an external embedding API. The key advantage over name-based retrieval is that these descriptions are genuinely discriminative — instead of a cryptic name like "FX_01b", we get a rich characterization of what the effect actually looks and feels like. Semantic distance is measured using cosine similarity, normalized to the range zero to one.

---

## Slide 8 — Kinematic Representation *(~1 min)*

### 📊 Content

**Stage 1c: Kinematic Representation *K***

Two-step construction (Unity → Python):

**Unity** (`VFXCore.ProcessKinematic`):
1. **PCA symmetry axis** — principal eigenvector of particle covariance → rotation-invariant canonical frame
2. **centerTrail** — center-of-mass at each of 8 time steps (absolute positions)
3. **colorTrail** — mean RGBA color per time step
4. **Shape classification** — sphere / circle / cylinder from bounding box height-to-radius ratio

**Python** (`convert_be.py`):
5. **Delta trail** — `trail[i] = centerTrail[i] − centerTrail[i−1]` (relative motion, clipped to [−2, 2])
6. **HSVA conversion** — RGBA → HSVA; hue circular for color distance
7. **Tag inference** — auto-detect: type, element, motion, shape, color, speed from trail analysis

**JSON output:**
```json
{
  "duration": 2.5,
  "components": [{
    "shape": "sphere",
    "trail": [[0,0,0], [0.1,0.3,0], ...],   // 8×3 delta
    "colorTrail": [[0.08,1.0,0.9,1.0], ...]  // 8× HSVA
  }],
  "origin": [0, 0, 0],
  "axis": [0, 1, 0],
  "tags": {"type": ["explosion"], "element": ["fire"], "motion": ["burst"], ...}
}
```

**Kinematic distance** (component-aware):
$$d_K = 0.20 \cdot D_{\text{dur}} + 0.45 \cdot D_{\text{comp}} + 0.35 \cdot D_{\text{tag}}$$

### 🎤 Speech

> The kinematic representation is built in two steps. Inside Unity, we run PCA on all sampled particle positions to find the principal symmetry axis — this gives us a rotation-invariant canonical frame. We record the center-of-mass trajectory and mean color at each of 8 time steps, along with a coarse shape label from the bounding box geometry.
>
> In the Python conversion step, absolute positions are converted to delta vectors — each step records how far the centroid moved relative to the previous step. Colors are converted from RGBA to HSVA so that hue comparisons can be done circularly. The Python stage also automatically infers semantic tags from the trail — for instance, detecting "expand" from an increasing radial distance, or "swirl" from a pattern of direction reversals.
>
> The kinematic distance is component-aware, using greedy one-to-one matching with sub-distances for trail, color, and shape, plus a Jaccard tag distance and a duration term. These weights were tuned through our benchmark experiments.

---

## Slide 9 — Stage 2: Query Translation *(~45s)*

### 📊 Content

**Stage 2a: Translating Text to a Query Representation**

At query time, the user's natural language is mapped to *both* dimensions:

```
User Text Query
   ├─► Text Embedding Model → query S (1536-dim vector)
   └─► LLM Translator (Python) → query K (structured JSON)
```

**LLM Translator** (`translator.py`):
- Supported providers: **Ollama** (local, `gemma4:e4b`) · **Google AI Studio** (`gemma-4-31b-it`)
- Maps text to kinematic parameters:
  - **Duration**: "fast" → 1.6 s · "slow" → 5.0 s · default 3.0 s
  - **Shape**: ring/circle → `circle` · beam/pillar → `cylinder` · else → `sphere`
  - **Motion trail**: synthetic δ-vectors from motion keywords (expand, swirl, burst…)
  - **Color hue**: inferred from color words (fire→red, ice→cyan, electric→yellow…)
  - **Tags**: keyword matching across type / element / motion / shape / color / speed

**Heuristic fallback** (when LLM unavailable): regex + keyword matching — fast, deterministic, reproducible

### 🎤 Speech

> Stage 2 begins the moment a user submits a query. The text is processed in parallel along both dimensions. First, it is embedded using a text embedding model to produce the semantic query vector S. Second, it is passed to the LLM Translator, which converts the free-form description into a structured kinematic representation K.
>
> The translator uses Gemma 4 — running either locally through Ollama or via the Google AI Studio API — to infer duration from speed keywords, shape from geometry words, a synthetic motion trail from motion descriptors, and color hue from color names. If the LLM is unavailable, a fast deterministic heuristic fallback takes over using regex keyword matching.
>
> This translation step is the only part of the online query that takes meaningful time — about 2.2 seconds — while the downstream scoring is nearly instantaneous.

---

## Slide 10 — Stage 2: Score Fusion & Ranking *(~30s)*

### 📊 Content

**Stage 2b: Weighted Fusion & Ranking**

Final ranking score (lower is better):

$$\text{score}(i \mid q) = w_S^{\text{eff}} \cdot d_S(i, q) + w_K^{\text{eff}} \cdot d_K(i, q)$$

- **Default weights**: $(w_S, w_K) = (0.3, 0.7)$ — kinematic-weighted; favors motion matching for ambiguous queries
- User can override: (1.0, 0.0) for pure semantic · (0.5, 0.5) for balanced · (0.0, 1.0) for pure kinematic
- **Channel-aware normalization**: if one channel is unavailable, weights renormalize automatically
- Brute-force ranking over all $N$ effects — $O(N)$ complexity, ~**0.008s** for 22 effects

### 🎤 Speech

> With both query representations ready, scoring is a simple weighted sum of semantic and kinematic distances. The system defaults to kinematic-weighted at 0.3 semantic, 0.7 kinematic — this default was chosen because motion cues tend to disambiguate effects that share similar visual appearance but behave differently.
>
> Users can override these weights directly. Semantic-only works best for identity retrieval when the description is precise; balanced or kinematic-weighted works better for noisy or ambiguous queries, as we will see in the results. An important practical detail: if one channel is unavailable, the system automatically renormalizes to the other channel. The actual ranking is brute-force over all effects and takes about 8 milliseconds.

---

## Slide 11 — Experimental Setup *(~30s)*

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

## Slide 12 — Key Results *(~1 min 15s)*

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

## Slide 13 — Qualitative Demo *(~45s)*

### 📊 Content

**Qualitative: Top-3 Intent Retrieval Examples**

---

**Example 1**

> **Prompt:** "A fast red-orange fireball projectile with sparks and a long flame trail."
> *(w_S = 0.7, w_K = 0.3)*

The figure below shows the top retrieved results ranked by similarity score. The highest-ranked result, **Fireball** (s = 0.658), closely matches the described visual intent — a fast-moving, luminous projectile with trailing sparks. The remaining retrieved candidates (ranked 2–5) follow in descending similarity order, demonstrating the model's ability to surface semantically relevant assets from the intent query alone.

![Top-3 Retrieval Results — Fireball](figures/qualitative_fireball.png)

This example illustrates that combining semantic weight (w_S) and kinematic weight (w_K) at 0.7/0.3 effectively prioritizes intent-aligned matches, with the top result reflecting the core visual concept described in the prompt.

---

**Example 2**

> **Prompt:** "A rapid blue electric directional beam strike with bright impact."
> *(w_S = 0.7, w_K = 0.3)*

The top result, **vfx_StylizedBeam_v2** (s = 0.696), matches the directional beam shape and electric blue coloring. Ranked candidates 2–5 show progressively lower alignment with the beam-strike intent, confirming the discriminative power of the semantic channel for color- and shape-specific queries.

![Top-3 Retrieval Results — Beam](figures/qualitative_beam.png)

---

**Example 3**

> **Prompt:** "A magical yellow arcane portal with rotating ring and vertical light column."
> *(w_S = 0.7, w_K = 0.3)*

The top result, **vfx_ArcanePortal_v11_Yellow** (s = 0.718), accurately retrieves the yellow portal with the described rotational and vertical structure. This case demonstrates the system's ability to resolve both color specificity ("yellow") and structural intent ("rotating ring + vertical column") from a single free-form query.

![Top-3 Retrieval Results — Portal](figures/qualitative_portal.png)

### 🎤 Speech

> Let me show you three qualitative examples. In each case the user types a free-form intent query and we retrieve the top-K results using semantic and kinematic weighting at 0.7 / 0.3.
>
> For the fireball query, the top result is the Fireball effect with a score of 0.658 — a fast-moving luminous projectile with trailing sparks, exactly matching the described intent. For the electric beam query, the Stylized Beam effect comes out on top, correctly capturing the directional shape and blue electric coloring. And for the arcane portal query, the system correctly surfaces the Yellow Arcane Portal — matching both the color and the structural description of a rotating ring with a vertical light column.
>
> In all three cases the system never sees the asset name during retrieval. It is working entirely from VLM-generated descriptions compared against the embedded query text.

---

## Slide 14 — Conclusion & Future Work *(~45s)*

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
| 9 | Query Translation | 0:45 |
| 10 | Score Fusion & Ranking | 0:30 |
| 11 | Experimental Setup | 0:30 |
| 12 | Key Results | 1:15 |
| 13 | Qualitative Demo | 0:45 |
| 14 | Conclusion & Future Work | 0:45 |
| | **Total** | **~11:00** |
