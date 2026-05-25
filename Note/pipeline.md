# VFX Search Pipeline — Current Workflow & Schema

Source of truth for the operational Stage 1 → Stage 2 bridge as of April 2026.
Distinguishes implemented behavior from planned upgrades.

---

## 1. Architecture

```text
Unity Project (.prefab)
    │  Step 1 — Unity simulation
    ▼
Stage 1 export per effect
  - particle positions / colors / sizes / lifetimes over time
  - rendered frames: 8-dir isometric, 512×512, 20 frames/s
    │  Step 2 — Python ingestion (Search BE)
    ├────────────────────────┬
    ▼                        ▼
Kinematic pipeline         Semantic pipeline
  PCA symmetry axis          frame selection
  shape classification       vision-LLM description
  spherical coords           hashed 1536-d embedding
  trail deltas
  duration
    ▼                        ▼
K = {shape, trail, dur…}   S = {description, embedding, rawText}
    └──────────┬─────────────┘
               ▼
         R = (S, K) stored as JSON
               │
               ▼
       Stage 2: query → rank → top-K
```

- Unity layer (upstream) is black-box; Search BE consumes its outputs.
- Conversion layer sanitizes malformed JSON, normalizes K, generates S from frames, infers faceted tags.

---

## 2. Backend entry points (CLI)

- `convert` — build Stage 2 search database from Stage 1 outputs
- `clean-frames` — remove no-VFX frames against reference image
- `search` — retrieve from text and/or K input
- `benchmark-plus` — query suites (baseline, extended, noisy, full22)
- `benchmark-top5` — 5-intent × 5-weight timing and top-5 comparison
- `combine-benchmarks` — merge reports into one markdown artifact

---

## 3. JSON schemas

### Stage 1 input (Unity representation)
Fields: `prefabName`, `prefabPath`, `S.description`, `S.embedding` (not reused), `K.shape.type`, `K.centerTrail`, `K.colorTrail`, `K.duration`, `K.origin`, `K.symmetryAxis`, `timestamp`.
Converter sanitizes `0.0,e` tokens, NaN/Infinity, trailing commas; strips embedding as last resort.

### Stage 2 per-effect output
```json
{
  "id": "FX_Fireball",
  "prefabPath": "Assets/VFX Prefabs/FX_Fireball.prefab",
  "artworkName": "",
  "S": {
    "description": "A dark, magma-veined sphere propels forward, leaving a wake of orange flames.",
    "embedding": [0.0, 0.03, -0.03],
    "rawText": "FX_Fireball. From prefab: Assets/VFX Prefabs/FX_Fireball.prefab"
  },
  "K": {
    "duration": 2.0,
    "components": [{
      "id": "Main",
      "shape": "cylinder",
      "trail": [[0,0,0],[0.02,-0.03,0.26], ... 8 entries],
      "colorTrail": [{"h":0.07,"s":0.61,"v":0.99,"a":0.82}, ... 8 entries]
    }],
    "origin": [-0.03, 0.02, -0.63],
    "axis":   [ 0.05, 0.04, -1.00]
  },
  "source": { "stage1Timestamp": "...", "semanticFromFrames": true }
}
```

### Combined database
```json
{ "version": "2.0-converted-from-stage1", "effectCount": N, "effects": [ ... ] }
```
`engine.py` accepts folder of per-effect files, combined object, or plain list.

### Converter derivations
- **S.description**: Google AI Studio (gemma-4-31b-it) or Ollama (gemma4:e4b) on 4 frames.
- **S.embedding**: 1536-d deterministic hashed vector from description text (no cloud dependency).
- **trail**: 8-step delta XYZ from `K.centerTrail`; first step `[0,0,0]`, padded/repeated.
- **colorTrail**: RGB → HSV; stores h,s,v,a; padded/repeated to 8.

---

## 4. Distance scoring

```text
D_total = w_S · D_semantic + w_K · D_kinematic      (lower = better)
D_semantic = 0.5 · (1 − cos(S_q, S_db))             ∈ [0, 1]
```

### Kinematic
```text
D_K       = 0.20 · durDist + 0.45 · compTerm + 0.35 · tagDist
durDist   = 1 − exp(−0.5 · |Δdur| / (dur_q + ε))
compTerm  = 0.85 · avgCompDist + 0.15 · countPenalty   (greedy 1-to-1 matching)
compDist  = 0.50 · trailDist + 0.30 · colorDist + 0.20 · shapeDist
shapeDist = 0 if same shape else 0.5
tagDist   = 1 − |T_q ∩ T_e| / |T_q ∪ T_e|              (flat set of faceted tags)
```
Unmatched query components → penalty 1.0. Channel-availability fallback renormalizes weights if one channel is missing.

### Defaults
- `w_S = 0.3`, `w_K = 0.7`, `top-K = 5`
- Brute-force O(n) sort over all effects

---

## 5. Implementation matrix

**Implemented** — resilient Stage 1 intake + sanitation, frame-based semantic description, deterministic 1536-d hashed embedding, Stage 2 schema generation, component-aware K conversion, inferred faceted tags, weighted semantic + kinematic ranking with channel-availability renorm, brute-force top-K, full benchmark pipeline (query-suite + intent-weight + combined reporting).

**Partial** — semantic realism depends on deterministic fallback unless external embeddings supplied; normalization design exists but no runtime Z-score path.

**Planned** — refine mode (more-like-this stateful loop), adaptation suggestion module, image-query mode, production semantic embedding path, richer visual-component coverage for shader-only effects.
