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
  ├── Reference prefab (optional): select existing effect
  └── Weight slider: semantic ↔ kinematic balance
  │
  ▼
┌──────────────────────────────────────┐
│  QUERY CONSTRUCTION                  │
│  Build R_query = (S_query, K_query)  │
│  from whatever input is available    │
└────┬─────────────────────────────────┘
     │
     ▼
┌──────────────────────────────────────┐
│  DISTANCE COMPUTATION                │
│  D = wS × D_semantic                │
│    + wK × D_kinematic               │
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

### 1.1 — Three Input Modes
```
Mode A: Text Only
  User types: "blue healing circle on ground"
  ├── S_query ← embed(standardize(text))   // 1536-dim
  └── K_query ← null
      wS = 1.0, wK = 0.0                   // semantic only

Mode B: Example Effect
  User selects: existing prefab from project
  │
  ├── Sample prefab (Phase 1 from Stage 1)
  ├── S_query ← extract S from prefab
  └── K_query ← extract K from prefab
      wS = 0.5, wK = 0.5                   // balanced

Mode C: Text + Reference + Sliders
  User types: "like this but blue and slower"
  User selects: reference prefab
  User adjusts: wS/wK slider
  │
  ├── S_query ← embed("like reference but blue and slower")
  ├── K_query ← extract K from reference prefab
  └── wS, wK from slider
```

### 1.2 — Query Construction Pseudocode

```
FUNCTION BuildQuery(textInput, referencePrefab, wS, wK):

    // ── Semantic component ──────────────────
    IF textInput is not empty:
        standardized ← LLM_standardize(textInput)
        S_query ← embed(standardized)
    ELSE IF referencePrefab is not null:
        S_query ← extract S from referencePrefab
    ELSE:
        S_query ← null
        wS ← 0   // can't use semantic

    // ── Kinematic component ─────────────────
    IF referencePrefab is not null:
        snapshots ← BlackBoxSample(referencePrefab)
        K_query ← ExtractKinematic(snapshots)
    ELSE:
        K_query ← null
        wK ← 0   // can't use kinematic

    // ── Normalize weights ───────────────────
    total ← wS + wK
    IF total > 0:
        wS ← wS / total
        wK ← wK / total

    RETURN R_query = { S: S_query, K: K_query, wS, wK }
```

---

## Phase 2: Distance Computation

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
- Captures style, color mood, game context similarity
- "fire explosion" is close to "flame burst" even though words differ
- Fails for motion: "spiral upward" ≈ "rising helix" but distance may be large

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

Raw D_semantic and D_kinematic are on different scales.
Without normalization, one may dominate even with equal weights.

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

### 4.2 — Interactive Refinement

```
User flow:
  1. Type query → get 8 results
  2. Click one result → becomes new reference
  3. Adjust wS/wK slider → results re-rank in real time
  4. Type refinement: "like this but bigger"
     → S_query updates, K_query stays from reference
  5. Repeat until satisfied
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

    suggestions ← GPT-4o-mini(prompt)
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
                    ┌─────────┴─────────────┐
                    │                       │
                    ▼                       ▼
              User Text              User Reference
              "blue fire"            (existing prefab)
                    │                       │
                    ▼                       ▼
                S_query                 K_query
                    │                       │
                    └───────┬───────────────┘
                            │
                            ▼
              D = wS×Ds + wK×Dk
              for each effect in DB
                            │
                            ▼
                    Sort → Top-K results
                            │
                            ▼
                    User selects best match
                            │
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

*Stage 2: Search & Adaptation Workflow — April 2026*
