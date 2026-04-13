# Stage 1: Unity VFX → Structured Representation R = (S, K)

> **Approach: Black Box Simulation**  
> We do NOT parse prefab YAML or understand internal structure.  
> Every prefab is a black box → Instantiate → Simulate → Sample output.

---

## Architecture Overview

```
Unity Project (.prefab assets)
         │
         │  ANY prefab — don't care what's inside
         │  (billboard, mesh, shader, sub-emitter... doesn't matter)
         │
    ┌────┴────────────────────────────────┐
    │   UNITY ENGINE (Black Box)          │
    │   Instantiate → Simulate(t)         │
    │   → GetParticles() → positions[]    │
    │   → Camera.Render() → PNG frames    │
    └────┬────────────────────────────────┘
         │
         │  Output always same format:
         │  positions[], colors[], sizes[] at 8 time steps
         │  + PNG frames (for semantic description)
    ┌────┴──────────────────────┐
    │                           │
    ▼                           ▼
Kinematic Pipeline             Semantic Pipeline
  PCA → symmetry axis            name + artwork context
  → shape classification         + captured frames (vision)
  → spherical trail              → LLM describe (Gemma 4)
  → color trajectory             → embed → 1536-dim vector
    │                           │
    ▼                           ▼
  K = {shape, trail[8×3],     S = {description, embedding}
       colorTrail[8], dur}          │
    │                           │
    └───────────┬───────────────┘
                ▼
          R = (S, K)  →  stored as JSON
```

---

## Why "Black Box"?

Real VFX prefabs are complex composites:

```
FX_Fireball.prefab (actual):
  11 ParticleSystem sub-systems
  7 render meshes, 2 stretched billboards, 2 flat billboards
  4 decorative layers (maxParticles=1)
  2 actual emitters (maxParticles=200)
```

**We don't parse any of this.** We just ask Unity:
"At time t, where are all particles and what color are they?"

| VFX Type | GetParticles()? | Our Approach |
|---|---|---|
| Billboard particles | ✅ | Standard sampling |
| Mesh particles | ✅ (returns center) | Same sampling |
| Shader-only animation | ❌ | Rely on frame capture (V) |

---

## Phase 0: Setup

```
Requirements:
  - Unity 2021.3+ LTS
  - Newtonsoft JSON package
  - OpenAI API key (stored in EditorPrefs)

Folder structure:
  Assets/Effects/          ← VFX prefabs
  Assets/Editor/VFXPipeline/  ← pipeline scripts
  VFXData/Representations/ ← output JSON + database
```

---

## Phase 1: Black Box Sampling

### 1.1 — Pre-Simulation Setup

```
FOR each ParticleSystem in prefab:
    ps.randomSeed ← 42           // deterministic
    ps.autoRandomSeed ← false
    ps.playOnAwake ← false        // manual control
    ps.Stop() and Clear()
```

### 1.2 — Duration Calculation

```
FUNCTION CalculateDuration(allSystems):
    maxDur ← 0
    FOR each ps in allSystems:
        lifetime ← ps.startLifetime.max
        delay ← ps.startDelay

        IF ps.isLooping:
            dur ← ps.duration + lifetime     // one cycle
        ELSE:
            dur ← ps.duration + lifetime + delay

        maxDur ← MAX(maxDur, dur)

    RETURN MIN(maxDur, 15.0)  // hard cap
```

### 1.3 — Sampling

```
FUNCTION Sample(prefab, N=8):
    instance ← Instantiate(prefab) at origin
    systems ← GetAllParticleSystems(instance)

    PrepareForSimulation(systems)
    totalDuration ← CalculateDuration(systems)

    // Sample at midpoints of N intervals
    // avoids t=0 (empty) and t=end (dead)
    sampleTimes ← [dur/N * (i + 0.5) for i in 0..N-1]

    // Check if sub-emitters need progressive mode
    useProgressive ← ANY system has sub-emitters enabled

    snapshots ← []
    FOR each t in sampleTimes:

        IF useProgressive:
            // step forward in small dt (sub-emitters need this)
            Reset all systems
            Play all systems
            WHILE elapsed < t:
                Simulate(dt=0.016, restart=false)
                elapsed += 0.016
        ELSE:
            // fast: jump directly to time t
            FOR each ps: ps.Simulate(t, restart=true)

        // Collect ALL particles from ALL systems
        positions ← []
        colors ← []
        sizes ← []

        FOR each ps in systems:
            particles ← ps.GetParticles()
            FOR each p in particles:
                pos ← IF localSpace THEN TransformToWorld(p.pos)
                       ELSE p.pos
                positions.ADD(pos)
                colors.ADD(p.GetCurrentColor())
                sizes.ADD(p.GetCurrentSize())

        snapshots.ADD({time: t, positions, colors, sizes})

    Destroy(instance)
    RETURN snapshots
```

### 1.4 — What Sampling Produces

```
ANY prefab → same output format:

FX_Fireball (11 systems, 7 meshes): snapshots[8], ~209 particles each
Simple smoke (1 system):            snapshots[8], ~50 particles each
Complex portal (20 systems):        snapshots[8], ~1000 particles each
```

### 1.5 — Frame Capture (MANDATORY — feeds Semantic Extraction)

Captured frames are used by Phase 3 (Semantic Extraction) to generate
richer descriptions via Gemma 4 vision. Instead of describing VFX
from name alone, the LLM can **see** what the effect actually looks like.

Also provides thumbnails for search result display.

```
FUNCTION CaptureFrames(prefab, duration, N=8):
    instance ← Instantiate(prefab)
    camera ← CreateCamera(pos=(0,2,-5), lookAt=origin, bg=black)

    FOR each t in sampleTimes:
        SimulateAll(t)
        camera.Render() → RenderTexture
        ReadPixels → save as PNG

    RETURN framePaths[]
```

---

## Phase 2: Kinematic Extraction — K

### 2.1 — Pipeline Overview

```
snapshots[]  (from Phase 1 — same format for ALL effects)
     │
     ├── [2.2] PCA → symmetry axis
     ├── [2.3] centroid of first snapshot → emission origin
     ├── [2.4] axial/radial ratio → shape classification
     ├── [2.5] spherical coords → trail deltas
     ├── [2.6] mean HSV per step → color trajectory
     └── [2.7] normalize by initial radius
     │
     ▼
K = { shape, trail[8×3], colorTrail[8], duration }
```

### 2.2 — Find Symmetry Axis (PCA)

**Why:** Most VFX effects have a natural axis of symmetry — fire rises
along Y, a shockwave expands along the ground plane, a vortex spins
around a central axis. Finding this axis lets us describe motion in a
coordinate system aligned to the effect itself, making the trail
representation **rotation-invariant**. A fireball pointing up and the
same fireball pointing sideways will produce the same trail.

**Method:** Principal Component Analysis on all particle positions across
all 8 snapshots. The eigenvector with the **smallest** eigenvalue is
the symmetry axis because particles spread the **least** along it
(they spread outward *perpendicular* to the axis).

```
FUNCTION FindSymmetryAxis(snapshots):
    allPositions ← FLATTEN all positions from all snapshots
    IF count < 4: RETURN Vector.UP  // fallback

    centroid ← MEAN(allPositions)
    centered ← allPositions - centroid

    // 3×3 covariance matrix
    C ← (centeredᵀ × centered) / N

    // Power iteration + deflation → 3 eigenpairs
    // (no external library needed for 3×3)
    FOR i in 0..2:
        v ← random unit vector
        REPEAT 100 times:
            v ← C × v
            λ ← |v|
            v ← v / λ
        eigenPairs.ADD(λ, v)
        C ← C - λ × v × vᵀ   // deflate

    SORT eigenPairs by λ descending

    // SMALLEST eigenvalue = symmetry axis
    // (particles spread PERPENDICULAR to the axis)
    axis ← eigenPairs[last].vector

    IF dot(axis, UP) < 0: axis ← -axis  // consistent orientation
    RETURN normalize(axis)
```

### 2.3 — Find Emission Origin

**Why:** The origin anchors the coordinate system. All positions are
measured relative to it. Using the centroid of the *first* non-empty
snapshot approximates where particles are born.

```
FUNCTION FindOrigin(snapshots):
    firstNonEmpty ← first snapshot with count > 0
    RETURN MEAN(firstNonEmpty.positions)
```

### 2.4 — Classify Emission Shape

**Why:** Shape type is a coarse but powerful filter. An expanding ring
(circle) behaves fundamentally differently from a rising column
(cylinder) or a radiating burst (sphere). This classification lets
users filter by shape type in Mode 2 and provides a quick visual
identifier in search results.

**Method:** Compare the axial spread (height along symmetry axis) to the
radial spread (distance from axis). The ratio determines the shape:

```
FUNCTION ClassifyShape(positions, origin, axis):
    IF count < 4: RETURN {type: "circle", r: 0.1}

    // Build perpendicular basis
    xBasis ← cross(axis, arbitrary) normalized
    yBasis ← cross(axis, xBasis)

    FOR each position:
        rel ← position - origin
        axial ← dot(rel, axis)          // height along axis
        radial ← √(dot(rel,xB)² + dot(rel,yB)²)  // distance from axis

    r ← percentile(radials, 90th)
    h ← percentile(axials, 90th) - percentile(axials, 10th)
    ratio ← h / r

    IF r < 0.05:        RETURN "circle"
    IF ratio < 0.3:     RETURN "circle"    // flat
    IF ratio > 1.5:     RETURN "cylinder"  // tall
    ELSE:               RETURN "sphere"    // balanced
```

### 2.5 — Build Trail (8×3 Delta Matrix)

**Why:** The trail is the **most important kinematic feature**. It
captures *how* the effect moves over time in three dimensions:
- **Δr** — radial expansion/contraction (explosion vs implosion)
- **Δθ** — vertical drift (rising fire vs falling rain)
- **Δφ** — rotational spin (vortex, spiral)

By tracking deltas between consecutive time steps, the trail becomes
independent of absolute position or scale — only the *pattern of
movement* matters.

**Boundary 20%:** We only track the *outermost* 20% of particles
(by radius). These represent the expanding front of the effect,
which is the most visually distinctive part. Interior particles
are often chaotic and noisy.

**Scale invariance:** Δr is divided by the initial radius r₀,
so a small fireball and a large fireball with the same expansion
pattern produce identical trails.

```
FUNCTION BuildTrail(snapshots, origin, axis):
    xBasis, yBasis ← perpendicular basis from axis

    // Step 1: mean spherical coords of boundary particles per step
    FOR each snapshot:
        Convert all positions → spherical (r, θ, φ) aligned to axis:
            rel ← pos - origin
            z ← dot(rel, axis)
            x ← dot(rel, xBasis)
            y ← dot(rel, yBasis)
            r ← √(x² + y² + z²)
            θ ← arccos(z / r)      // polar angle [0, π]
            φ ← atan2(y, x)        // azimuth [-π, π]

        boundary ← top 20% particles by r  // expanding front
        stepMean[i] ← MEAN(boundary.r, boundary.θ, boundary.φ)

    // Step 2: compute deltas between consecutive steps
    trail[0] ← [0, 0, 0]
    FOR i in 1..N-1:
        trail[i] ← stepMean[i] - stepMean[i-1]
                  = [Δr, Δθ, Δφ]

    // Step 3: normalize Δr by initial radius (scale-invariant)
    r₀ ← stepMean[0].r
    IF r₀ > 0.01:
        trail[*].Δr /= r₀

    RETURN trail  // shape: [8, 3]
```

### 2.6 — Build Color Trail

**Why:** Color trajectory distinguishes effects with the *same motion*
but different appearance — e.g., "fire spiral" (orange→red) vs
"ice spiral" (blue→white). Without color, those two effects would
have identical K representations.

**Saturation-weighted hue:** Hue is meaningless for gray/white/black
particles (low saturation). A white spark and a faint red spark
should not be treated as "maximally different" in hue. Weighting
hue by saturation handles this naturally.

```
FUNCTION BuildColorTrail(snapshots):
    FOR each snapshot:
        FOR each particle color:
            Convert RGB → HSV
            // Weight hue by saturation (handles circular averaging)
            sumH += hue × saturation
            sumS += saturation
            sumV += value
            sumA += alpha

        colorTrail[i] ← {
            h: sumH / sumS,     // saturation-weighted hue
            s: mean(saturation),
            v: mean(value),
            a: mean(alpha)
        }

    RETURN colorTrail  // shape: [8]
```

### 2.7 — Assemble K

The complete kinematic descriptor for one VFX effect:

```
K = {
    shape:      {type, r, h},        // "circle"/"cylinder"/"sphere" + dimensions
    trail:      float[8][3],          // Δr, Δθ, Δφ per step — HOW it moves
    colorTrail: {h,s,v,a}[8],        // mean color per step — HOW it looks
    duration:   float,                // seconds — HOW LONG it lasts
    origin:     float[3],             // emission origin xyz (for reference)
    axis:       float[3]              // symmetry axis xyz (for reference)
}
```

**What each field contributes to search:**

| K field | Search contribution | Example |
|---|---|---|
| shape.type | Coarse filter — circle vs sphere vs cylinder | Ring effect ≠ burst effect |
| trail | Motion matching — the primary kinematic signal | Expanding = explosion, rising = fire |
| colorTrail | Appearance matching within same motion type | Fire spiral ≠ ice spiral |
| duration | Timing similarity | 1s burst ≠ 10s ambient loop |

---

## Phase 3: Semantic Extraction — S

**Why vision-based S is critical:**

VFX names are often cryptic (`FX_01b`, `ps_sparkle_v3`, `Effect_New_Final2`).
Describing effects from names alone produces vague, inaccurate embeddings
that fail to distinguish visually different effects. By showing captured
frames to Gemma 4 vision, the LLM can describe what the effect
*actually looks like* — its colors, shapes, motion patterns, and likely
game context — producing embeddings that are far more discriminative.

| Input | Name-only S | Vision-based S |
|---|---|---|
| `FX_01b` | "A visual effect" | "Bright cyan energy burst expanding radially with electric arc streaks" |
| `ps_sparkle_v3` | "A sparkle particle effect" | "Gentle golden sparkles drifting downward with soft fade, suitable for loot or magic items" |
| `FX_Fireball` | "A fire-themed visual effect" | "Dense burst of bright orange sparks expanding upward from a glowing yellow-white core" |

The vision descriptions are **dramatically** more specific, which means
the embeddings are more spread out in the 1536-dim space, and search
results are more accurate.

```
FUNCTION ExtractSemantic(effectName, artworkName, framePaths):

    // Step 1: Build raw text from available metadata
    rawText ← "{effectName}. From artwork: {artworkName}"

    // Step 2: Standardize + describe via LLM with vision
    //   Send captured frames so the LLM can SEE the effect,
    //   not just guess from the name.
    prompt ← "You are given a VFX particle effect name and
              captured frames showing it at 8 time steps.
              Write 1-2 sentence description covering:
              visual appearance, colors, motion behavior,
              and likely game context.
              Effect name: {rawText}"
    images ← select 3-4 representative frames from framePaths
             (e.g., frames at 25%, 50%, 75% of duration)
    description ← Gemma 4(prompt, images, temperature=0.2)

    // Step 3: Embed
    embedding ← text-embedding-3-small(description)  // 1536-dim

    RETURN S = {description, embedding[1536], rawText}
```

```
Example:
  Input:  "FX_Fireball. From artwork: Free Game VFX"
          + 3 frames showing orange particles expanding upward

  Name-only description (old):  "A fire-themed visual effect."
  Vision description (new):     "Dense burst of bright orange sparks
                                 expanding upward from a glowing
                                 yellow-white core, with soft additive
                                 halo rings. Suits explosion or
                                 projectile impact in action games."
  → embed → [0.023, -0.041, 0.015, ...]  (1536 floats)

  The vision-based description captures color, shape, motion,
  and context that the name alone cannot provide.
```

---

## Phase 4: Assemble R & Build Database

```
FUNCTION BuildAll(prefabFolder):
    processed ← LoadProgress("progress.txt")  // resume support

    FOR each prefab in FindAllPrefabs(prefabFolder):
        IF prefab.name IN processed: SKIP

        IF prefab has no ParticleSystem: SKIP
        // NOTE: This skips shader-only VFX. When V component is
        // added later, remove this filter and use frame capture
        // as the fallback data source for non-particle effects.

        // Phase 1: Black box sample
        snapshots ← Sample(prefab, N=8)

        // Phase 1.5: Capture frames (mandatory)
        framePaths ← CaptureFrames(prefab, duration, N=8)

        // Phase 2: Extract K
        K ← ExtractKinematic(snapshots)

        // Phase 3: Extract S (uses frames for vision-based description)
        S ← ExtractSemantic(prefab.name, artworkName, framePaths)

        // Assemble
        R ← { id: prefab.name, prefabPath, artworkName, S, K }

        SaveJSON(R, "VFXData/{prefab.name}.json")
        MarkProcessed(prefab.name)

    // Save combined database
    SaveJSON(allRepresentations, "VFXData/database.json")
```

---

## Phase 5: Search

> See [search_and_adaptation_workflow.md](search_and_adaptation_workflow.md) for full details:
> - Input modes (text, text + K controls, refine from result)
> - Distance functions (semantic + kinematic with Z-score normalization)
> - Query expansion via LLM
> - Motion templates for K controls
> - Adaptation via LLM

## Output JSON Format

```json
{
  "id": "FX_Fireball",
  "prefabPath": "Assets/Effects/FX_Fireball.prefab",
  "artworkName": "Free Game VFX",
  "S": {
    "description": "Persistent fireball with dense orange sparks...",
    "embedding": [0.023, -0.041, ...],
    "rawText": "FX_Fireball. From artwork: Free Game VFX"
  },
  "K": {
    "shape": { "type": "sphere", "r": 1.42, "h": 0.0 },
    "trail": [[0,0,0], [0.18,-0.04,0.01], ...],
    "colorTrail": [{"h":0.05,"s":0.85,"v":0.92,"a":0.78}, ...],
    "duration": 5.0,
    "origin": [0.0, 0.12, 0.0],
    "axis": [0.01, 0.99, 0.02]
  }
}
```

---

## How to Run

```
1. Tools → VFX Pipeline → Set OpenAI API Key
2. Tools → VFX Pipeline → Pipeline Window
3. Set prefab folder, click "Build Database"
4. Type query → Search → results in Console
```

---

## Performance

| Step | Per Effect | 839 Effects |
|---|---|---|
| Black box sample | ~0.5s | ~7 min |
| K extraction | ~0.05s | ~42s |
| S extraction (API) | ~1.0s | ~14 min |
| **Total** | **~1.6s** | **~22 min** |

---

## Common Issues

| Issue | Fix |
|---|---|
| GetParticles() returns 0 | Simulate(t, restart=true) before sampling |
| Trail all zeros | Looping effect → use 1 cycle as duration |
| PCA axis wrong | < 4 particles → fallback to UP |
| Sub-emitter particles missing | Auto-detect → progressive simulation |
| Different results each run | Force randomSeed = 42 |
| NaN in trail | Guard r₀ > 0.01 before dividing |

---

## Why Black Box?

```
Parse YAML:                       Black Box:
  53,000 lines per prefab           1 call: Simulate → GetParticles
  understand 11 sub-systems         same code for ALL prefabs
  handle mesh/billboard/stretch     Unity handles complexity
  breaks on format changes          always works
                                  
  ✗ Fragile & complex              ✅ Robust & simple
```

---

## Future Improvements (deferred)

| Feature | Description | When |
|---|---|---|
| **V (visual component)** | Extract motion/color from rendered frames (optical flow, CLIP embedding). Enables shader-only VFX search. | After v1 ships |
| **Component-based K** | Per-sub-system K extraction instead of global cloud. Enables matching "core" vs "tail" vs "sparks". See details below. | After v1 ships |
| **Remove ParticleSystem skip** | Allow shader-only VFX into database (requires V). | With V component |
| **Image query (Mode 4)** | User uploads screenshot → CLIP → visual search. For static images: SAM segmentation → shape inference + dominant HSV. For GIFs: optical flow → Δr + frame-by-frame color trail. | With V component |
| **More motion templates** | contracting, falling, spiral_up, burst + combinable motions. | After initial testing |
| **Learned K weights** | Use within-artwork ground truth to optimize inner weights (0.50/0.15/0.35). | After real database |
| **Auto-weighting** | If query is text-heavy, auto-increase wS. If query has K controls, auto-increase wK. Replace manual slider. | Optional enhancement |
| **Negative constraints** | "Fireball but NOT red" — subtract the embedding of "red" from S_query. | Optional enhancement |

### Component-Based K — Phased Approach

Instead of treating a prefab as a single particle cloud, analyze it as a hierarchy of components (Core, Tail, Sparks, Decorative). Each component gets its own shape/trail/color.

**Phase B (first upgrade):**
1. Modify `Sample()` to return snapshots grouped by `systemId`
2. Run PCA and trail extraction per individual system
3. Read `renderMode` (Billboard/Mesh/Trail) per system — 1 line, doesn't break black box
4. Distance: sort components by particle count, compare pairwise (no Hungarian needed)

**Phase C (full version):**
1. Auto-classify components (Core/Tail/Sparks) based on particle count + velocity + render type
2. Hungarian matching for optimal component assignment
3. Lighting/Physics extraction (partially breaks black box — read material properties, infer forces from trajectory curvature)

> ⚠️ Categories C (Lighting) and D (Physics) require reading shader/material data or placing colliders during simulation. These partially break the black-box approach and should be the last features added.

---

*Black Box VFX → R=(S,K) Workflow — Updated April 2026*
