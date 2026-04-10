# How KinemaFX Converts VFX into Structured Representation

> Based on the full paper: *KinemaFX: A Kinematic-Driven Interactive System for Particle Effect Exploration and Customization* — UIST 2025, arXiv:2507.19782

---

## 1. The Core Problem: Why Text Alone Fails for VFX

From their formative study (interviews with 6 creators), the authors found:

> *"I typically summarize kinematic behavior with just one or two words rather than describing specifics"* — Creator C6  
> *"I struggle to describe the dynamic shapes I observe"* — Creator C3  
> *"It would require lengthy paragraphs to accurately describe the complete motion characteristics"* — Creator C5

**The fundamental issue:** Particle effects have two distinct types of information:

| Type | What it captures | Easy to put in words? |
|---|---|---|
| **Semantic** | Style, color, mood, use-case ("magical", "fire", "explosion") | ✅ Yes — language works well |
| **Kinematic** | 3D trajectory, shape over time, speed, rotation, spread | ❌ No — language fails or is very verbose |

This led to the two-component conceptual model: **R = (S, K)**.

---

## 2. The Conceptual Model: R = (S, K)

Every particle effect is represented as a **structured tuple**:

```
R = (S, K)
│    │  └── Kinematic component (mathematical)
│    └────── Semantic component (text embedding)
└─────────── Full structured representation
```

---

## 3. Semantic Component — S (The "Word" Part)

### How it's built

**Step 1 — Natural language → standardized text**

When a user types something like *"a magical sparkle rising upward"*, this raw input is passed through **GPT-4o-mini** which cleans and standardizes it into a concise, consistent particle-effect description.

> *Why?* Raw user language is too inconsistent and noisy for embedding. The LLM normalizes it into a canonical form (e.g., removing filler words, expanding vague references).

**Step 2 — Text embedding**

The standardized description is then encoded by **`sentence-transformers` model `all-MiniLM-L6-v2`** into a dense vector:

```
"sparkling gold trail rising upward"
        ↓  GPT-4o-mini
"golden particle stream with upward trajectory"
        ↓  sentence-transformers / all-MiniLM-L6-v2
[0.12, -0.45, 0.33, 0.07, ...]  ← 384-dimensional vector
```

For effects already in the **database** (not user input), the semantic description is built by concatenating:
- the effect's own textual label/description
- the artwork-level description it belongs to

This gives the semantic context of both the individual effect AND the larger composition it came from.

### What semantic words capture

Semantic words in KinemaFX primarily describe:
- **Visual style** — magical, realistic, stylized, cartoonish
- **Material/element** — fire, ice, electric, wind, water
- **Emotional quality** — mystical, intense, gentle, dangerous
- **Usage context** — buff, explosion, portal, hit, aura
- **Color mood** — golden, dark, blue-cold, warm-orange

---

## 4. Kinematic Component — K (The Mathematical Part)

The kinematic component is the **core innovation** of KinemaFX. Instead of trying to describe motion in words (which fails), they represent it as **mathematical transformations of geometric shapes over time**.

### Core idea

> *"We model the aggregated motion of particles over time as the translation, rotation, and scaling of an overall geometric shape."*

Multiple particles → abstracted as → **one composite shape transforming over time**

This is feasible because 97.4% of real-world particle effects have **axial symmetry** (verified on 839 effects from their dataset).

### K is decomposed into 3 sub-components

```
K = { shape, trail, duration }
```

#### 4.1 shape — The Emission Region

Describes where particles are born (the initial volume/surface):

```
shape = { s, r, h }
```

| Field | Meaning | Options |
|---|---|---|
| `s` | Shape type | `circle`, `cylinder`, `sphere` *(point = circle with r≈0)* |
| `r` | Outer radius / radii | Float |
| `h` | Height (cylinders only) | Float |

**Why these 4?** — Their analysis of 839 effects showed these 4 account for almost all real emission shapes.

#### 4.2 trail — How the Shape Evolves Over Time

This is the most technically novel part. The trajectory is encoded in **spherical coordinates (r, θ, φ)**, taking advantage of axial symmetry.

The axis of symmetry of the effect is aligned with the **polar axis** of the spherical coordinate system. Then, for boundary particles of the shape:

| Spherical component | Physical meaning |
|---|---|
| Change in `r · cos(θ)` | **Vertical translation** (up/down movement) |
| Change in `φ` | **Rotation** around the vertical axis (spin) |
| Change in `r · sin(θ)` | **Radial scaling** (expansion/contraction in horizontal plane) |

The particle lifetime is divided into **N = 8 equal time steps**. For each step `i`, the trail records:

```
trail = [ (Δr₁, Δθ₁, Δφ₁), (Δr₂, Δθ₂, Δφ₂), ..., (Δrₙ, Δθₙ, Δφₙ) ]
```

So `trail` is an **8×3 matrix of spherical coordinate deltas** — a compact mathematical encoding of "how does the overall shape move over time".

**Reading trail intuitively:**

| Pattern in trail | VFX behavior |
|---|---|
| `Δr·cos(θ)` increases over time | Effect rises upward |
| `Δφ` is consistently non-zero | Effect spins/rotates |
| `Δr·sin(θ)` increases over time | Effect spreads outward (explosion-like) |
| `Δr·sin(θ)` decreases over time | Effect converges inward (implosion-like) |
| Combination of spin + rise | Spiral upward effect |

#### 4.3 duration — Temporal Length

Simply the time from first particle emission to last particle disappearance (in seconds). Used as a scalar in the distance metric.

---

## 5. Full Representation Structure

```
R = (S, K)

S = sentence-embedding-vector(text_description)
    ← 384-dim float vector (all-MiniLM-L6-v2)

K = {
    shape: {
        s:  "circle" | "cylinder" | "sphere"
        r:  float (radius)
        h:  float (height, for cylinders)
    },
    trail: [
        (Δr₁, Δθ₁, Δφ₁),   // time step 1/8
        (Δr₂, Δθ₂, Δφ₂),   // time step 2/8
        ...
        (Δr₈, Δθ₈, Δφ₈)    // time step 8/8 = N=8
    ],
    duration: float  // seconds
}
```

---

## 6. How a VFX Asset Gets Converted Into This Representation

For effects already in the database (offline preprocessing):

```
Particle Effect Asset (Unity .prefab)
         │
         ▼
  Simulate the effect in engine
         │
         ▼
  Sample all particles at N=8 time steps
  — record: position (x,y,z), size, orientation
         │
         ▼
  Convert positions → spherical coordinates (r, θ, φ)
         │
         ▼
  Average across all particles at each time step
  → gives one (Δr, Δθ, Δφ) per time step
         │
         ▼
  K = { shape(from mesh), trail(8×3), duration(measured) }
         │
         ▼
  S = LLM-process text label → sentence-transformer → embedding
         │
         ▼
  R = (S, K)  — stored in database
```

---

## 7. How User Input Gets Converted Into the Same Structure

When a user provides input in KinemaFX:

```
User Input:
  Semantic: "I want a magical fire explosion"
  Graphical:
    - Shape: sphere (radius = 2.0)
    - Trail: drawn arrowed lines → captured as Δθ/Δr/Δφ
    - Duration: slider → 1.5 seconds

            ↓
  Semantic text → GPT-4o-mini → "stylized fire burst effect, magical"
                              → sentence-transformer → S_user (embedding)

  Graphical → directly maps to:
    K_user = {
      shape: { s: "sphere", r: 2.0 },
      trail: [user's drawn trajectory as 8×3 deltas],
      duration: 1.5
    }

            ↓
  R_user = (S_user, K_user)
```

The user's graphical input maps **directly** to the K format — no further processing needed.

---

## 8. How Two Representations Are Compared (Distance Metric)

```
D(Rₐ, Rᵦ) = wₛ · Dₛ(Sₐ, Sᵦ)  +  wₖ · Dₖ(Kₐ, Kᵦ)
              └─ semantic dist ──┘  └─ kinematic dist ──┘
                 (cosine distance      (Hausdorff distance
                  of S vectors)         at each time step
                                        + rotation penalty
                                        + duration factor)
```

The **weights wₛ and wₖ are user-controlled** via a slider — you can emphasize either semantic or kinematic similarity.

**Kinematic distance** at each time step uses **Hausdorff distance** between transformed boundary shapes:

```
Dₖ(Kc, Ki) = Σⱼ [ H(shapeᶜ⁽ʲ⁾, shapeⁱ⁽ʲ⁾) + λ · Δφⱼ ]
                                                   └─ rotation penalty
             + non-linear duration factor
```

This allows transformation-invariant matching: the system can **translate, rotate, and scale** an effect's kinematic representation to optimally align it with the query before computing the distance.

---

## 9. Summary: The Full VFX → Words Pipeline

```
                    VFX ASSET
                       │
           ┌───────────┴───────────┐
           ▼                       ▼
    [SEMANTIC PART]          [KINEMATIC PART]
           │                       │
  Text label + context     Simulate → sample particles
           │                       │
    GPT-4o-mini             Spherical coordinate
  standardization           conversion + averaging
           │                       │
  sentence-transformers      8×3 delta trail matrix
     embedding               + shape params
           │                       │
           └───────────┬───────────┘
                       ▼
             R = (S, K)
          Structured Representation

                       │
                       ▼ (at search time)
          Compare against user's R_query
          using weighted D(Rₐ, Rᵦ)
                       │
                       ▼
              Ranked VFX results
```

---

## 10. Key Design Decisions and Why

| Decision | Reason |
|---|---|
| Use spherical coordinates for trail | Naturally captures vertical movement, rotation, and radial spread — the 3 primary ways particle effects move |
| N=8 time steps | Balance between expressiveness and computation cost |
| Use LLM to standardize text before embedding | Raw user text is inconsistent; standardization improves embedding quality |
| Keep S and K separate, not merged | They serve different purposes: S for style/category matching, K for motion matching. Users need to weight them differently |
| Geometric primitive shapes | 97.4% of real effects are axially symmetric — primitives are sufficient and cheap to compute |
| Hausdorff distance for shape comparison | Captures geometric shape dissimilarity well; complements the rotation penalty for spiral/spin effects |

---

*Compiled from full paper reading — April 2026*
