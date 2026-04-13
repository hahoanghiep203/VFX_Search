# Stage 2: Search, Retrieval & Adaptation

> **Stage 1** converts VFX prefabs → R = (S, K)
> **Stage 2** (this document) uses those representations to:
> find matching effects, rank them, and adapt parameters.

---

## Architecture Overview

```
USER INPUT
  │
  ├── Text query: "blue healing circle"
  ├── K controls (optional): shape, motion, duration dropdowns/slider
  └── Weight slider: semantic ↔ kinematic balance
  │
  ▼
┌──────────────────────────────────────┐
│  QUERY CONSTRUCTION                  │
│  Text → LLM expand → embed → S      │
│  K controls → BuildKFromControls → K │
│  (or: click result → refine query)   │
└────┬─────────────────────────────────┘
     │
     ▼
┌──────────────────────────────────────┐
│  DISTANCE COMPUTATION                │
│  D = wS × D_semantic                │
│    + wK × D_kinematic               │
│  (Z-score normalized)                │
│  for every effect in database        │
└────┬─────────────────────────────────┘
     │
     ▼
┌──────────────────────────────────────┐
│  RANKING & RETRIEVAL                 │
│  Sort by D ascending → top-K results │
└────┬─────────────────────────────────┘
     │
     ▼
┌──────────────────────────────────────┐
│  ADAPTATION (optional)               │
│  LLM suggests parameter changes      │
│  to make retrieved effect match       │
│  the user's intent more closely       │
└──────────────────────────────────────┘
```
---

## Phase 1: Query Construction

The search system accepts different types of input depending on what
the user knows about the effect they want. A user starting fresh
types text (Mode 1). A power user who knows the motion type adds
K controls (Mode 2). A user refining results clicks "More like this"
(Mode 3). Each mode constructs the same query format R = (S, K, wS, wK)
but fills it from different sources.

### 1.1 — Input Modes
```
Mode 1: Text Query (primary — most users start here)
  User types: "blue healing circle on ground"
  ├── S_query ← embed(LLM_expand(text))   // 1536-dim
  └── K_query ← null
      wS = 1.0, wK = 0.0                   // semantic only

Mode 2: Text + K Controls (enable via checkbox)
  User types: "fire effect"
  User sets: Shape [sphere▼], Motion [expanding▼], Duration [2.0s]
  │
  ├── S_query ← embed(LLM_expand(text))
  ├── K_query ← BuildKFromControls(shape, motion, duration)
  └── wS, wK from slider (default 0.5 / 0.5)

Mode 3: Refine from Result (click "More like this")
  User clicks a search result → refines query
  │
  ├── S_query ← 0.7 × result.S + 0.3 × original.S  // blend
  ├── K_query ← result.K
  └── wS, wK preserved from previous search

Mode 4: Image Query (DEFERRED — requires V component)
  User uploads screenshot/GIF of desired effect
  → CLIP encode → visual similarity search
```

### 1.2 — Query Expansion via LLM

**Why this is essential:**

Short queries like "fire" produce poor embeddings because the
embedding model treats "fire" as a general English word — it's
equally close to "fire truck", "fire exit", and "camp fire".
Meanwhile, the database effects were described by Gemma 4
*with vision* ("dense burst of bright orange sparks expanding
upward"). The query embedding and database embeddings live in
completely different regions of the 1536-dim space.

By expanding the query through the same LLM, we map both sides
into the **same VFX-specific language**, dramatically improving
cosine similarity between matching query-effect pairs.

```
FUNCTION LLM_expand(userText):
    // Stage 1 uses Gemma 4 with vision (frames) to describe effects.
    // Here we use the same model (text-only) to expand short user queries
    // into VFX-specific language for better embedding match.
    prompt ← "The user is searching for a VFX particle effect.
              Query: {userText}
              Rewrite as 1-2 sentence VFX description covering:
              appearance, motion, game context.
              Be specific to visual effects. Output only the description."
    expanded ← Gemma 4(prompt, temperature=0.2)
    RETURN expanded

// Example:
//   Input:  "fire"
//   Expanded: "A warm orange-red flame effect with particles rising
//              upward from a central point, suitable for campfire
//              or torch game effects."
//   → much better embedding for VFX search
```

### 1.3 — Motion Templates (for Mode 2)

```
MOTION_TEMPLATES = {
    "expanding":  [[0,0,0], [+0.15,0,0], [+0.15,0,0], ...]  // Δr increasing
    "rising":     [[0,0,0], [0,-0.12,0], [0,-0.12,0], ...]   // Δθ decreasing
    "spinning":   [[0,0,0], [0,0,+0.20], [0,0,+0.20], ...]   // Δφ increasing
    "static":     [[0,0,0], [0,0,0],     [0,0,0],     ...]   // no movement
}
// Δ values to be calibrated against real database after first batch.
// Later: add contracting, falling, spiral_up, burst.
// Later: combinable motions (e.g., rising + expanding).

FUNCTION BuildKFromControls(shape, motion, duration):
    K.shape ← {type: shape, r: 1.0, h: IF cylinder THEN 2.0 ELSE 0}
    K.trail ← MOTION_TEMPLATES[motion]
    K.duration ← duration
    RETURN K
```

### 1.4 — Query Construction Pseudocode

```
FUNCTION BuildQuery(textInput, kControls, previousResult, wS, wK):

    // ── Mode 3: Refine from result ──────────────
    IF previousResult is not null:
        S_query ← 0.7 × previousResult.S.embedding
                 + 0.3 × (previous S_query or embed(textInput))
        S_query ← normalize(S_query)
        K_query ← previousResult.K

    // ── Mode 2: Text + K controls ───────────────
    ELSE IF kControls is enabled:
        expanded ← LLM_expand(textInput)
        S_query ← embed(expanded)
        K_query ← BuildKFromControls(kControls.shape,
                                     kControls.motion,
                                     kControls.duration)

    // ── Mode 1: Text only ───────────────────────
    ELSE IF textInput is not empty:
        expanded ← LLM_expand(textInput)
        S_query ← embed(expanded)
        K_query ← null
        wK ← 0

    ELSE:
        ERROR "No input provided"

    // ── Normalize weights ───────────────────────
    total ← wS + wK
    IF total > 0:
        wS ← wS / total
        wK ← wK / total

    RETURN R_query = { S: S_query, K: K_query, wS, wK }
```

---

## Phase 2: Distance Computation

**The core design decision:** Different users care about different things.
Some want an effect that *looks like* fire (semantic). Some want an effect
that *moves like* an explosion (kinematic). The weighted sum `D = wS×Ds + wK×Dk`
lets users control this balance. But it only works correctly if both
distances are on the same scale — see Section 3.2 on Z-score normalization.

### 2.1 — Overall Distance Formula

```
D(R_query, R_db) = wS × D_semantic(S_query, S_db)
                 + wK × D_kinematic(K_query, K_db)

Where:
  wS + wK = 1.0
  wS, wK ∈ [0, 1]    ← user-controlled via slider
```

### 2.2 — Semantic Distance

```
FUNCTION SemanticDistance(S_a, S_b):
    // Cosine distance between embedding vectors
    similarity ← dot(S_a, S_b) / (|S_a| × |S_b|)
    RETURN 1.0 - similarity

    // Range: [0, 2]
    // 0 = identical meaning
    // 1 = orthogonal (unrelated)
    // 2 = opposite meaning (rare)
```

**Properties:**
- Fast to compute (dot product of 1536-dim vectors)
- **Strength:** Captures style, color mood, game context similarity
  - "fire explosion" is close to "flame burst" even though words differ
  - Works especially well with vision-based descriptions (Stage 1 Phase 3)
- **Weakness:** Cannot capture motion — "spiral upward" and "rising helix"
  may have large cosine distance despite meaning the same thing
  - This is exactly why K (kinematic) exists as a complement

### 2.3 — Kinematic Distance

```
FUNCTION KinematicDistance(K_a, K_b):

    // ─── Component 1: Trail Distance ────────────────
    // Compare how the two effects MOVE over time
    // trail is [8][3] = 8 time steps × (Δr, Δθ, Δφ)

    trailDist ← 0
    FOR i in 0..7:
        // Per-step Euclidean distance in spherical delta space
        d ← √( (Δr_a[i] - Δr_b[i])²
              + (Δθ_a[i] - Δθ_b[i])²
              + (Δφ_a[i] - Δφ_b[i])² )
        trailDist += d
    trailDist /= 8   // mean over steps

    // ─── Component 2: Duration Factor ───────────────
    // Non-linear: small differences matter less than large ones
    durDist ← 1 - exp(-0.5 × |dur_a - dur_b| / dur_a)

    // Examples:
    //   dur_a=2.0, dur_b=2.5 → durDist ≈ 0.22  (small penalty)
    //   dur_a=2.0, dur_b=5.0 → durDist ≈ 0.78  (large penalty)
    //   dur_a=2.0, dur_b=2.0 → durDist = 0.00  (identical)

    // ─── Component 3: Color Distance ────────────────
    // Compare color trajectory (HSV over time)
    colorDist ← 0
    FOR i in 0..7:
        // Hue distance (circular — red and magenta are close)
        dH ← |H_a[i] - H_b[i]|
        dH ← MIN(dH, 1.0 - dH)     // wrap around

        dS ← |S_a[i] - S_b[i]|     // saturation
        dV ← |V_a[i] - V_b[i]|     // brightness

        // Weight hue by saturation (gray has no hue)
        avgSat ← (sat_a[i] + sat_b[i]) / 2
        colorDist += avgSat × dH + dS + dV
    colorDist /= 8

    // ─── Combine ────────────────────────────────────
    RETURN   0.50 × trailDist     // motion shape
           + 0.15 × durDist       // timing
           + 0.35 × colorDist     // appearance

    // These weights can be tuned.
    // Trail is most important for kinematic identity.
    // Color is secondary but distinguishes
    //   "fire spiral" from "ice spiral".
```

### 2.4 — Why This Distance Works

```
Query: "fire explosion"

                     D_semantic  D_kinematic  D_total
Fire_Burst_01        0.08        0.32         0.20   ← best match
Flame_Ring_02        0.12        0.45         0.29
Ice_Explosion_01     0.35        0.31         0.33   ← motion similar
                                                        but wrong element
Magic_Glow_01        0.42        0.78         0.60   ← totally different
```

The semantic distance catches "fire" vs "ice".
The kinematic distance catches "explosion" vs "glow".
Together they rank correctly.

### 2.5 — Distance Intuition Table

| Δr pattern | Δθ pattern | Δφ pattern | What it looks like |
|---|---|---|---|
| Increasing | ~0 | ~0 | Expanding sphere (explosion) |
| Decreasing | ~0 | ~0 | Contracting sphere (implosion) |
| ~0 | Decreasing | ~0 | Rising upward (fire, smoke) |
| ~0 | Increasing | ~0 | Falling downward (rain, debris) |
| ~0 | ~0 | Constant | Spinning on axis (vortex) |
| Increasing | Decreasing | Constant | Spiral upward (tornado) |
| ~0 | ~0 | ~0 | Static (aura, glow) |

Two effects with similar trail patterns → small D_kinematic,
even if they use different assets, meshes, or shaders.

---

## Phase 3: Ranking & Retrieval

### 3.1 — Basic Ranking

```
FUNCTION Search(R_query, database, topK=8):

    results ← []
    FOR each R_db in database:
        d_s ← SemanticDistance(R_query.S, R_db.S)
        d_k ← KinematicDistance(R_query.K, R_db.K)
        d_total ← R_query.wS × d_s + R_query.wK × d_k

        results.ADD({
            id:       R_db.id,
            path:     R_db.prefabPath,
            distance: d_total,
            d_s:      d_s,
            d_k:      d_k
        })

    SORT results by distance ascending
    RETURN results[0..topK-1]
```

### 3.2 — Dataset-Level Normalization (Z-Score)

**The problem:** Raw D_semantic and D_kinematic are on different scales.
For example, if the average Ds = 0.5 but the average Dk = 0.05, then
even at wS=wK=0.5, semantic distance dominates because its numbers are
10× bigger. **The user thinks they're giving equal weight, but they're not.**

**The fix:** Z-score normalization transforms both distances to have
mean=0 and std=1, so the weights actually mean what the user intends.
This is computed once offline from all pairwise distances in the database.

```
FUNCTION NormalizeDistances(database):
    // Compute all pairwise distances once (offline)
    all_d_s ← []
    all_d_k ← []

    FOR each pair (R_a, R_b) in database:
        all_d_s.ADD(SemanticDistance(R_a.S, R_b.S))
        all_d_k.ADD(KinematicDistance(R_a.K, R_b.K))

    // Compute statistics
    μ_s ← MEAN(all_d_s)
    σ_s ← STD(all_d_s)
    μ_k ← MEAN(all_d_k)
    σ_k ← STD(all_d_k)

    // Store in database metadata
    SAVE { μ_s, σ_s, μ_k, σ_k } → database.normStats

    // At search time, normalize:
    // d_s_normalized ← (d_s - μ_s) / σ_s
    // d_k_normalized ← (d_k - μ_k) / σ_k
```

```
FUNCTION SearchNormalized(R_query, database, topK=8):
    stats ← database.normStats

    FOR each R_db in database:
        d_s ← (SemanticDistance(...) - stats.μ_s) / stats.σ_s
        d_k ← (KinematicDistance(...) - stats.μ_k) / stats.σ_k
        d_total ← wS × d_s + wK × d_k
        ...

    SORT and RETURN top-K
```

### 3.3 — Pre-computation for Speed

```
For a database of N effects:

Brute-force search: O(N) per query
  N = 839 → 839 distance computations
  Each takes ~0.1ms → total ~84ms per query → instant

IF N grows to 10,000+:
  Option 1: Approximate Nearest Neighbor (FAISS/Annoy)
    Build index on S embeddings → sub-millisecond semantic search
    Then re-rank top-100 by full D(S+K)

  Option 2: Pre-cluster by shape type
    Circle effects, Sphere effects, Cylinder effects
    → search only within matching cluster

For graduate project scope (N < 1000): brute-force is fine.
```

---

## Phase 4: Result Presentation

### 4.1 — What to Show Per Result

```
FOR each result in top-K:
    SHOW:
      ├── Prefab name and path
      ├── Preview thumbnail (captured frame from database)
      ├── Distance breakdown: d_total (d_s | d_k)
      ├── K summary: shape type, duration
      ├── Color preview: dominant HSV from colorTrail
      └── "Select" button → highlights prefab in Project
           "Preview" button → instantiates in Scene
```

### 4.2 — Interactive Refinement (Mode 3)

```
User flow:
  1. Type query → get 8 results              (Mode 1)
  2. Optionally enable K controls → re-search (Mode 2)
  3. Click "More like this" on a result       (Mode 3)
     → S blended: 0.7 × clicked + 0.3 × original
     → K from clicked result
     → re-search automatically
  4. Adjust wS/wK slider → results re-rank
  5. Repeat until satisfied

The blend preserves original intent while narrowing towards
the user's preference. Each click refines further.
```

---

## Phase 5: Adaptation — Making Retrieved Effects Match Intent

> This is the "last mile" — the retrieved effect is **close** but not **exact**.
> Instead of generating from scratch (extremely hard), we **suggest parameter edits**.

### 5.1 — The Problem

```
User wants:    "blue healing circle, slow expansion"
Best match:    FX_Green_Ring (green healing circle, medium expansion)

Gap:
  - Color: green → blue
  - Speed: medium → slow

Need: suggest specific Unity parameter changes to close the gap.
```

### 5.2 — Adaptation via LLM

```
FUNCTION SuggestAdaptation(queryText, retrievedEffect):

    // Build context from retrieved effect's K
    effectContext ← """
        Effect: {retrievedEffect.id}
        Shape: {K.shape.type}, radius={K.shape.r}
        Duration: {K.duration}s
        Dominant color: H={colorTrail[0].h}, S={colorTrail[0].s}
        Motion: {DescribeTrail(K.trail)}
        """

    prompt ← """
        The user wants: "{queryText}"
        The closest matching effect is: {effectContext}

        Suggest specific Unity ParticleSystem parameter changes
        to make this effect match the user's intent.
        List only the parameters that need changing.
        Format: parameter_name: old_value → new_value
        """

    suggestions ← Gemma 4(prompt)
    RETURN suggestions
```

### 5.3 — Example Adaptation Output

```
User: "blue healing circle, slow expansion"
Retrieved: FX_Green_Ring

Suggested changes:
  startColor:           (0.2, 0.8, 0.3) → (0.2, 0.4, 1.0)
  startSpeed:           3.0 → 1.5
  startLifetime:        1.0 → 2.0
  sizeOverLifetime:     curve endpoint 2.0 → 3.5
  emission.rateOverTime: 20 → 15
```

### 5.4 — Adaptation Scope

What the LLM CAN suggest (parameter tweaks):

```
✅ Color:      startColor, colorOverLifetime gradient keys
✅ Speed:      startSpeed, velocityOverLifetime
✅ Size:       startSize, sizeOverLifetime curve
✅ Lifetime:   startLifetime
✅ Emission:   rateOverTime, burst count
✅ Shape:      shape radius, arc, cone angle
✅ Gravity:    gravityModifier
✅ Rotation:   rotationOverLifetime
```

What the LLM CANNOT do (structural changes):

```
❌ Add/remove sub-systems
❌ Change mesh references
❌ Write new shaders
❌ Create new textures
❌ Restructure hierarchy
```

**This is why it's "adaptation" not "generation".**
Start from a working effect → nudge 3-5 parameters → close the gap.

### 5.5 — Auto-Apply (Optional Advanced Feature)

```
FUNCTION ApplyAdaptation(prefab, suggestions):
    instance ← Instantiate(prefab)

    FOR each suggestion in suggestions:
        ps ← FindParticleSystem(instance, suggestion.system)
        param ← FindParameter(ps, suggestion.paramName)
        param.value ← suggestion.newValue

    // Save as new prefab variant
    SavePrefab(instance, "Adapted_{originalName}")
```

---

## Phase 6: Validation — Is the Search Working?

### 6.1 — Within-Artwork Consistency Test

Effects from the same artwork SHOULD have smaller K distance
than effects from different artworks.

```
FUNCTION TestKinematicConsistency(database):
    withinDist ← []
    acrossDist ← []

    FOR each pair (R_a, R_b) in database:
        d_k ← KinematicDistance(R_a.K, R_b.K)

        IF R_a.artworkName == R_b.artworkName:
            withinDist.ADD(d_k)
        ELSE:
            acrossDist.ADD(d_k)

    LOG "Within artwork mean: {MEAN(withinDist)}"
    LOG "Across artwork mean: {MEAN(acrossDist)}"
    LOG "Ratio: {MEAN(acrossDist) / MEAN(withinDist)}×"

    // Expected: ratio > 1.5 (ideally > 2.0)
    // Paper reports: significant with p < 0.001
```

### 6.2 — Retrieval Accuracy Test

Manual ground-truth test cases:

```
testCases ← [
    ("fire explosion",      "Fire_Burst_01"),
    ("ice aura",            "Ice_Ring_03"),
    ("healing circle",      "Regen_Ring_02"),
    ("sword slash effect",  "FX_Orange_Slash_1"),
    ("rising sparks",       "Particle_up"),
    ("blue loot drop",      "FX_LootDrop_Blue"),
]

correct ← 0
FOR each (query, expected) in testCases:
    results ← Search(embed(query), database, topK=5)
    IF expected IN results:
        correct += 1
    ELSE:
        LOG "FAIL: '{query}' → got {results}, expected {expected}"

LOG "Retrieval accuracy: {correct}/{total}"
// Target: > 70% for top-5
```

### 6.3 — Weight Sensitivity Analysis

```
// How much do results change with different wS/wK?
FOR wS in [0.0, 0.25, 0.5, 0.75, 1.0]:
    wK ← 1.0 - wS
    results ← Search(query, database, wS, wK, topK=5)
    LOG "wS={wS}: {results.ids}"

// Expect:
//   wS=1.0 → pure semantic (style match)
//   wS=0.0 → pure kinematic (motion match)
//   wS=0.5 → balanced (best for general use)
```

### 6.4 — User Study Design (for thesis)

```
Study design:
  Participants: 8-12 (game dev students/professionals)
  Tasks: 6 search tasks per participant

  Conditions (within-subjects):
    A: text-only search (baseline, wK=0)
    B: multimodal search (wS=0.5, wK=0.5)
    C: multimodal + adaptation suggestions

  Metrics:
    - Time to find satisfactory effect (seconds)
    - Satisfaction rating (1-7 Likert)
    - Number of search iterations
    - SUS usability score

  Hypothesis:
    H1: Multimodal (B) reduces time vs text-only (A)
    H2: Adaptation (C) increases satisfaction vs retrieval-only (B)
```

---

## Full Pipeline Summary (Stage 1 + Stage 2)

```
                        OFFLINE (build once)
                              │
                    ┌─────────┴─────────┐
                    │  FOR each prefab   │
                    │  in asset library  │
                    │                    │
                    │  Sample → K        │
                    │  Name → S          │
                    │  Store R=(S,K)     │
                    └─────────┬─────────┘
                              │
                              ▼
                         DATABASE
                    (N effects × R each)
                              │
                        ONLINE (per query)
                              │
                    ┌─────────┴──────────────────┐
                    │                             │
                    ▼                             ▼
              User Text                    K Controls (opt.)
              "blue fire"                  shape, motion, dur
                    │                             │
                    ▼                             ▼
              LLM expand                   BuildKFromControls
                    │                             │
                    ▼                             ▼
                S_query                       K_query
                    │                             │
                    └────────┬────────────────────┘
                             │
                             ▼
               D = wS×Ds + wK×Dk (Z-score normalized)
               for each effect in DB
                             │
                             ▼
                    Sort → Top-K results
                             │
                    ┌────────┴────────┐
                    │                 │
                    ▼                 ▼
              User selects      "More like this"
              best match        → blend S, take K
                    │            → re-search (Mode 3)
                    ▼
              LLM suggests parameter edits
              to close remaining gap
                    │
                    ▼
              Adapted effect ready to use
```

---

## Key Numbers

| Metric | Value |
|---|---|
| Database build | ~22 min for 839 effects (one-time) |
| Search latency | < 100ms for N < 1000 |
| S embedding dim | 1536 (text-embedding-3-small) |
| K trail dim | 8 × 3 = 24 floats |
| K color trail dim | 8 × 4 = 32 floats |
| Total K size | ~60 floats per effect |
| Adaptation params | 3-5 parameter changes typical |

---

*Stage 2: Search & Adaptation Workflow — Updated April 2026*
