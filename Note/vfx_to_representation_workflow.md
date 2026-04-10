# Workflow: Unity VFX → Structured Representation R = (S, K)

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
         │
    ┌────┴──────────────────────┐
    │                           │
    ▼                           ▼
Kinematic Pipeline             Semantic Pipeline
  PCA → symmetry axis            name + artwork context
  → shape classification         → LLM standardize
  → spherical trail              → embed → 1536-dim vector
  → color trajectory           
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

### 1.5 — Frame Capture (optional, for V component)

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

```
FUNCTION FindOrigin(snapshots):
    firstNonEmpty ← first snapshot with count > 0
    RETURN MEAN(firstNonEmpty.positions)
```

### 2.4 — Classify Emission Shape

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

```
K = {
    shape:      {type, r, h},        // "circle"/"cylinder"/"sphere"
    trail:      float[8][3],          // Δr, Δθ, Δφ per step
    colorTrail: {h,s,v,a}[8],        // mean HSV per step
    duration:   float,                // seconds
    origin:     float[3],             // emission origin xyz
    axis:       float[3]              // symmetry axis xyz
}
```

---

## Phase 3: Semantic Extraction — S

```
FUNCTION ExtractSemantic(effectName, artworkName):

    // Step 1: Build raw text from available metadata
    rawText ← "{effectName}. From artwork: {artworkName}"

    // Step 2: Standardize via LLM
    prompt ← "Given this VFX name, write 1-2 sentence description
              covering: appearance, motion, game context.
              Input: {rawText}"
    description ← GPT-4o-mini(prompt, temperature=0.2)

    // Step 3: Embed
    embedding ← text-embedding-3-small(description)  // 1536-dim

    RETURN S = {description, embedding[1536], rawText}
```

```
Example:
  Input:  "FX_Fireball. From artwork: Free Game VFX"
  Output: "Persistent fireball with dense orange sparks
           rising from a glowing core with warm aura halos."
  → embed → [0.023, -0.041, 0.015, ...]  (1536 floats)
```

---

## Phase 4: Assemble R & Build Database

```
FUNCTION BuildAll(prefabFolder):
    processed ← LoadProgress("progress.txt")  // resume support

    FOR each prefab in FindAllPrefabs(prefabFolder):
        IF prefab.name IN processed: SKIP

        IF prefab has no ParticleSystem: SKIP

        // Phase 1: Black box sample
        snapshots ← Sample(prefab, N=8)

        // Phase 2: Extract K
        K ← ExtractKinematic(snapshots)

        // Phase 3: Extract S
        S ← ExtractSemantic(prefab.name, artworkName)

        // Assemble
        R ← { id: prefab.name, prefabPath, artworkName, S, K }

        SaveJSON(R, "VFXData/{prefab.name}.json")
        MarkProcessed(prefab.name)

    // Save combined database
    SaveJSON(allRepresentations, "VFXData/database.json")
```

---

## Phase 5: Search

### 5.1 — Distance Functions

```
FUNCTION SemanticDistance(S_a, S_b):
    RETURN 1 - cosine_similarity(S_a.embedding, S_b.embedding)


FUNCTION KinematicDistance(K_a, K_b):
    // Trail: mean per-step Euclidean distance in (Δr,Δθ,Δφ) space
    trailDist ← 0
    FOR i in 0..N-1:
        d ← √((Δr_a - Δr_b)² + (Δθ_a - Δθ_b)² + (Δφ_a - Δφ_b)²)
        trailDist += d
    trailDist /= N

    // Duration factor (exponential decay)
    durDist ← 1 - exp(-0.5 × |dur_a - dur_b| / dur_a)

    // Color trail distance (circular hue)
    colorDist ← 0
    FOR i in 0..N-1:
        dH ← MIN(|H_a - H_b|, 1 - |H_a - H_b|)  // circular wrap
        dS ← |S_a - S_b|
        dV ← |V_a - V_b|
        avgSat ← (sat_a + sat_b) / 2
        colorDist += avgSat × dH + dS + dV
    colorDist /= N

    RETURN 0.50 × trailDist
         + 0.15 × durDist
         + 0.35 × colorDist


FUNCTION TotalDistance(R_a, R_b, wS, wK):
    RETURN wS × SemanticDistance(R_a.S, R_b.S)
         + wK × KinematicDistance(R_a.K, R_b.K)
```

### 5.2 — Search Modes

```
Mode 1: Text-only  → "fire explosion"
  S ← embed(query), K ← null, wK = 0
  → pure semantic ranking

Mode 2: Example-based → user picks existing prefab
  S,K ← extract from prefab
  → full multimodal ranking

Mode 3: Mixed → text + weight sliders
  S ← embed(text), K ← from reference
  → user tunes wS / wK balance
```

### 5.3 — Search

```
FUNCTION Search(query_R, database, wS=0.5, wK=0.5, topK=8):
    FOR each effect in database:
        d ← TotalDistance(query_R, effect, wS, wK)
        results.ADD(effect.id, d)

    SORT results by distance ascending
    RETURN results[0..topK]
```

---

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

*Black Box VFX → R=(S,K) Workflow — April 2026*
