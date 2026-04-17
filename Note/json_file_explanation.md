# JSON File Explanation for VFX Search

This document explains the actual JSON formats used by the current pipeline:

- Stage 1 Unity representation JSON (input to converter)
- Stage 2 search JSON (output from converter)
- Combined database JSON used by search

## 1. Current workflow

1. Unity Stage 1 writes per-effect files in VFXData/Representations.
2. convert_be.py reads those files and captured frames in VFXData/Frames.
3. The converter generates Stage 2 effects with S and K fields.
4. Output is written as:
   - one combined file (default: database.converted.json)
   - optional per-effect Stage 2 files

## 2. Stage 1 input schema (Unity representation)

Typical Stage 1 fields:

- prefabName
- prefabPath
- S.description
- S.embedding (may exist but is not reused by converter)
- K.shape.type
- K.centerTrail (positions)
- K.colorTrail (RGB or HSV-like)
- K.duration
- K.origin
- K.symmetryAxis
- timestamp

Important note:
The converter includes a sanitizer for malformed Stage 1 JSON (for example token corruption such as 0.0,e, NaN, Infinity, or trailing commas).

## 3. Stage 2 per-effect output schema (from converter)

Each converted effect contains:

- id
- prefabPath
- artworkName
- S
  - description
  - embedding (1536-dim deterministic hashed vector from description text)
  - rawText
- K
  - duration
  - components (currently one component: Main)
    - id
    - shape
    - trail (8x3)
    - colorTrail (8 items with h,s,v,a)
  - origin (vec3)
  - axis (vec3)
- source
  - stage1Timestamp
  - semanticFromFrames

## 4. How converter metrics are built

- Semantic description:
  - produced from frames by either:
    - Google AI Studio model (example: gemma-4-31b-it)
    - Ollama model (example: gemma4:e4b)
- embedding:
  - generated locally as a 1536-dim hashed text embedding from description
  - this keeps pipeline runnable even without a cloud embedding endpoint
- trail:
  - built from K.centerTrail as delta XYZ steps
  - first step is [0,0,0], next steps are point[i] - point[i-1]
  - padded/repeated to exactly 8 steps
- colorTrail:
  - if RGB is provided, converted to HSV
  - output stores h, s, v, a
  - padded/repeated to exactly 8 steps

## 5. Stage 2 per-effect example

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
    "components": [
      {
        "id": "Main",
        "shape": "cylinder",
        "trail": [
          [0.0, 0.0, 0.0],
          [0.02, -0.03, 0.26],
          [-0.01, 0.01, 0.12],
          [0.02, 0.01, 0.02],
          [-0.05, 0.01, 0.01],
          [0.01, 0.0, 0.01],
          [-0.01, -0.01, -0.01],
          [-0.02, 0.0, 0.04]
        ],
        "colorTrail": [
          { "h": 0.07, "s": 0.61, "v": 0.99, "a": 0.82 },
          { "h": 0.06, "s": 0.79, "v": 0.99, "a": 0.90 },
          { "h": 0.05, "s": 0.86, "v": 1.00, "a": 0.94 },
          { "h": 0.05, "s": 0.88, "v": 1.00, "a": 0.94 },
          { "h": 0.05, "s": 0.88, "v": 1.00, "a": 0.95 },
          { "h": 0.05, "s": 0.89, "v": 1.00, "a": 0.95 },
          { "h": 0.05, "s": 0.88, "v": 1.00, "a": 0.95 },
          { "h": 0.05, "s": 0.88, "v": 1.00, "a": 0.94 }
        ]
      }
    ],
    "origin": [-0.03, 0.02, -0.63],
    "axis": [0.05, 0.04, -1.0]
  },
  "source": {
    "stage1Timestamp": "2026-04-16T18:41:44.6835783Z",
    "semanticFromFrames": true
  }
}
```

## 6. Combined database schema (current)

Current converter output file structure:

```json
{
  "version": "2.0-converted-from-stage1",
  "effectCount": 1,
  "effects": [
    { "id": "FX_Fireball", "...": "Stage 2 effect object" }
  ]
}
```

## 7. Search engine compatibility

Current Search BE/engine.py can load all of these forms:

- folder of per-effect JSON files
- combined object containing effects array
- plain list of effects

It also normalizes Stage 1 and Stage 2 shapes into a single internal format before scoring.

## 8. Distance scoring reminder

Search score is:

- D_s = 1 - cosine_similarity(S_query, S_item)
- D_k = kinematic distance from duration plus component matching
- D_total = w_s * D_s + w_k * D_k

Lower distance means better match.
