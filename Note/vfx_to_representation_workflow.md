# Stage 1: VFX to Representation (Current Workflow)

> Stage 1 produces structured representations R = (S, K) that Stage 2 can search.
>
> This file documents the CURRENT project workflow as of April 2026,
> and separates implemented behavior from planned upgrades.

---

## 1. Scope and Status

Stage 1 in this project is operationally split into two layers:

- Unity extraction layer (upstream): black-box simulation and raw representation generation.
- Backend conversion layer (Search BE): sanitation, semantic enrichment, normalization, and Stage2-ready database build.

Status summary:

- Implemented now: robust conversion bridge from Stage1 artifacts to Stage2 search database.
- Partially implemented: semantic quality path depends on deterministic embeddings unless external embeddings are injected.
- Planned next: richer visual component support and broader non-particle coverage.

---

## 2. Stage1 Data Contract (Handoff to Stage 2)

Stage 2 expects Stage 1 artifacts with enough information to recover:

- identity and metadata (effect id, prefab path, artwork source)
- semantic fields (description text and embedding)
- kinematic fields (duration, shape/trail/color trajectories, optional component breakdown)

The conversion layer is tolerant to schema variation and malformed records so that partially inconsistent Stage1 dumps can still be processed.

---

## 3. Current Operational Pipeline

```text
Unity Project (.prefab assets)
         │
         │  [Step 1] Unity Simulation
         ▼
Simulation Data Export (JSON files) 
  - particle positions over time
  - colors, sizes, lifetimes
  - metadata (name, description)
  - rendered frames (PNG sequence)
VFX simlatation capture frames 
  - 8-direction Isometric
  - 512 x 512 pixel
  - 20 frames in 1 second
         │
         │  [Step 2] Python Ingestion
    ┌────┴──────────────────────────────┐
    │                                   │
    ▼                                   ▼
[Step 3] Kinematic Pipeline          [Step 4] Semantic Pipeline
  - symmetry axis detection             - text label cleaning
  - shape classification                - Gemma 4 segmentation and extract
  - spherical coordinate conv.          details from frame
  - trail delta calculation             - sentence-transformer embed
  - duration measurement        
    │                                   │
    ▼                                   ▼
  K = {shape, trail, duration, etc...}  S = [384-dim float vector]
    │                                   │
    └───────────┬───────────────────────┘
                ▼
          R = (S, K)
      stored in DB (JSON)
```

---

## 4. Unity Extraction Layer (Upstream)

Design intent remains black-box extraction:

- instantiate prefab and simulate output behavior
- sample particle state across fixed time steps
- capture frames for semantic vision description
- export per-effect representations

Important practical boundary:

- Search BE does not re-implement Unity simulation logic.
- Search BE consumes the Stage1 outputs and ensures they are usable for search.

---

## 5. Conversion Layer (Implemented in Search BE)

### 5.1 Intake and sanitation

Implemented behavior:

- accepts folder-style and record-style Stage1 JSON inputs
- sanitizes malformed JSON artifacts (token issues, trailing commas, NaN/Infinity)
- applies last-resort embedding strip when record body is salvageable

Outcome:

- conversion can continue even when some Stage1 dumps are imperfect.

### 5.2 Semantic enrichment

Implemented behavior:

- selects representative captured frames per effect
- uses configured provider to generate concise visual description
- normalizes output text to plain description

Current embedding strategy:

- deterministic 1536-d embedding from description text
- stable and reproducible for benchmark runs

Limitation:

- deterministic embeddings are not equivalent to production semantic embedding APIs.

### 5.3 K normalization and tagging

Implemented behavior:

- converts Stage1 kinematic shapes into normalized Stage2 fields
- supports multi-component and single-component inputs
- normalizes trail/color length and value ranges for consistent search consumption
- infers faceted tags (type, element, motion, shape, color, speed)

Outcome:

- Stage2 ranking receives standardized and tag-aware K representations.

### 5.4 Output generation

Implemented behavior:

- writes combined Stage2 database JSON
- optional per-effect converted JSON files
- optional Stage1 write-back of enriched semantic fields

Outcome:

- one conversion run can feed both search and benchmark pipelines.

---

## 6. Current Limitations

- Stage1 semantic embeddings in operational backend are deterministic rather than full production embeddings.
- Shader-only and non-particle-heavy effects remain constrained by current representation assumptions.
- Full visual-component pathway is still a roadmap item.

---

## 7. Implementation Matrix

Implemented now:

- resilient Stage1 JSON intake and sanitation
- frame-based semantic description generation
- deterministic semantic embedding path
- normalized Stage2 output schema generation
- component-aware kinematic conversion
- inferred faceted K tags
- combined and per-effect database outputs

Partial:

- semantic realism depends on deterministic embedding fallback
- visual-only effects are not yet fully first-class in Stage1-to-Stage2 representation path

Planned:

- richer visual component integration for shader-only behavior
- stronger production semantic embedding path
- expanded representation fidelity for advanced effect structures

---

## 8. Practical Guidance

For current experiments and reports:

- treat this file as source of truth for the operational Stage1-to-Stage2 bridge
- treat older design-heavy Stage1 descriptions as methodology direction
- clearly distinguish implemented conversion behavior from planned representation upgrades

This keeps Stage 1 claims consistent with current backend reality and Stage 2 evaluation outputs.
