# VFX Search Pipeline — Implementation Checklist

> **2-Person Team:**
> - **Person A** → Stage 1: VFX → Representation R = (S, K)
> - **Person B** → Stage 2: Search, Retrieval & Adaptation
>
> Both work **in parallel**. The handoff point is `database.json`.

---

## Handoff Interface (Contract Between A and B)

Person A produces → Person B consumes:

```json
// database.json — THE interface between Stage 1 and Stage 2
{
  "version": "1.0",
  "effectCount": 10,
  "normStats": { "μ_s": 0.45, "σ_s": 0.12, "μ_k": 0.38, "σ_k": 0.15 },
  "effects": [
    {
      "id": "FX_Fireball",
      "prefabPath": "Assets/Effects/FX_Fireball.prefab",
      "artworkName": "Free Game VFX",
      "S": {
        "description": "Persistent fireball with rising orange sparks...",
        "embedding": [0.023, -0.041, ...],     // float[1536]
        "rawText": "FX_Fireball. From artwork: Free Game VFX"
      },
      "K": {
        "shape": { "type": "sphere", "r": 1.42, "h": 0.0 },
        "trail": [[0,0,0], [0.18,-0.04,0.01], ...],  // float[8][3]
        "colorTrail": [{"h":0.05,"s":0.85,"v":0.92,"a":0.78}, ...], // [8]
        "duration": 5.0,
        "origin": [0.0, 0.12, 0.0],
        "axis": [0.01, 0.99, 0.02]
      }
    },
    ...
  ]
}
```

**Person B can start immediately** using mock/dummy data in this format,
then swap in real data once Person A delivers.

---

## Person A — Stage 1: VFX → Representation

**Goal:** Take VFX prefabs → produce `database.json` with R = (S, K) per effect.

| # | Task | Detail | Status |
|---|---|---|---|
| **A0** | **Setup** | | |
| A0.1 | Install Unity 2021.3+ LTS | Editor environment | `[ ]` |
| A0.2 | Install Newtonsoft JSON package | `com.unity.nuget.newtonsoft-json` | `[ ]` |
| A0.3 | Get OpenAI API key | For Gemma 4 + embedding | `[ ]` |
| A0.4 | Create folder structure | `Assets/Editor/VFXPipeline/`, `VFXData/` | `[ ]` |
| A0.5 | Collect VFX prefab assets | Place in `Assets/Effects/` | `[ ]` |
| | | | |
| **A1** | **Black Box Sampling** | | |
| A1.1 | Write `VFXBlackBoxSampler.cs` | Core sampler script | `[ ]` |
| A1.2 | Pre-simulation setup | randomSeed=42, playOnAwake=false | `[ ]` |
| A1.3 | Duration calculation | Looping vs one-shot, cap 15s | `[ ]` |
| A1.4 | Sampling at 8 midpoints | Avoid t=0 and t=end | `[ ]` |
| A1.5 | GetParticles() all sub-systems | Collect positions, colors, sizes | `[ ]` |
| A1.6 | Local → world space conversion | Check simulationSpace per system | `[ ]` |
| A1.7 | Sub-emitter detection | Auto-switch to progressive simulation | `[ ]` |
| A1.8 | ✅ Test on 1 prefab (FX_Fireball) | Verify non-zero particle counts | `[ ]` |
| | | | |
| **A1b** | **Frame Capture (MANDATORY)** | Feeds Phase 3 Semantic | |
| A1b.1 | Write `FrameCapturer.cs` | Camera setup, render to PNG | `[ ]` |
| A1b.2 | Auto-frame camera | Position based on effect bounds | `[ ]` |
| A1b.3 | ✅ Test capture on 1 prefab | Verify PNG output | `[ ]` |
| | | | |
| **A2** | **Kinematic Extraction (K)** | | |
| A2.1 | Write `KinematicExtractor.cs` | Main K script | `[ ]` |
| A2.2 | PCA → symmetry axis | Power iteration on 3×3 covariance | `[ ]` |
| A2.3 | Emission origin | Centroid of first snapshot | `[ ]` |
| A2.4 | Shape classification | circle / cylinder / sphere | `[ ]` |
| A2.5 | Spherical coordinate conversion | Aligned to symmetry axis | `[ ]` |
| A2.6 | Trail computation | Boundary 20%, mean Δ(r,θ,φ), 8 steps | `[ ]` |
| A2.7 | Trail normalization | Divide Δr by initial radius | `[ ]` |
| A2.8 | Color trail extraction | Mean HSV+A per time step | `[ ]` |
| A2.9 | ✅ Test K on FX_Fireball | axis ≈ up, trail shows upward motion | `[ ]` |
| | | | |
| **A3** | **Semantic Extraction (S)** | | |
| A3.1 | Write `SemanticClient.cs` | API client for OpenAI | `[ ]` |
| A3.2 | API key via EditorPrefs | Not hardcoded | `[ ]` |
| A3.3 | Vision-based description | Gemma 4 + 3-4 captured frames | `[ ]` |
| A3.4 | Text embedding | text-embedding-3-small → 1536-dim | `[ ]` |
| A3.5 | ✅ Test S on "FX_Fireball" | Verify vision description + embedding | `[ ]` |
| | | | |
| **A4** | **Database Build** | | |
| A4.1 | Write `RepresentationBuilder.cs` | Batch orchestrator | `[ ]` |
| A4.2 | Per-effect JSON output | Individual R files | `[ ]` |
| A4.3 | Combined `database.json` | All R in one file | `[ ]` |
| A4.4 | Progress tracking | Resume via progress.txt | `[ ]` |
| A4.5 | ✅ Full batch run | All prefabs, fix errors | `[ ]` |
| | | | |
| **A5** | **Editor UI** | | |
| A5.1 | Write `VFXPipelineWindow.cs` | Build button + progress bar | `[ ]` |
| | | | |
| | **🔀 HANDOFF → deliver `database.json` to Person B** | | |

**Person A total: 36 tasks**

---

## Person B — Stage 2: Search, Retrieval & Adaptation

**Goal:** Take `database.json` → build search engine + adaptation UI.

> **Person B can start immediately** with mock data:

```
// Create mock database with 3-5 fake effects
// Use random float[1536] for embeddings
// Use hand-written trail values
// Swap for real database.json when Person A delivers
```

| # | Task | Detail | Status |
|---|---|---|---|
| **B0** | **Setup** | | |
| B0.1 | Create mock `database.json` | 3-5 fake effects for testing | `[ ]` |
| B0.2 | Setup same Unity project | Or separate test project | `[ ]` |
| B0.3 | Install Newtonsoft JSON | Same as Person A | `[ ]` |
| B0.4 | Get OpenAI API key | For query embedding | `[ ]` |
| | | | |
| **B1** | **Query Construction** | | |
| B1.1 | Text query mode (Mode 1) | LLM_expand(text) → embed → S_query, K=null | `[ ]` |
| B1.2 | LLM query expansion | LLM_expand: rewrite query as VFX description | `[ ]` |
| B1.3 | Text + K controls mode (Mode 2) | Dropdowns → BuildKFromControls → K_query | `[ ]` |
| B1.4 | Define MOTION_TEMPLATES | 4 patterns: expanding, rising, spinning, static | `[ ]` |
| B1.5 | BuildKFromControls() function | Map dropdown values → K struct | `[ ]` |
| B1.6 | Refine from result mode (Mode 3) | Blend S: 0.7×clicked + 0.3×original, K from result | `[ ]` |
| B1.7 | Weight normalization | Ensure wS + wK = 1.0 | `[ ]` |
| | | | |
| **B2** | **Distance Functions** | | |
| B2.1 | Write `VFXSearch.cs` | All distance + search logic | `[ ]` |
| B2.2 | Semantic distance | Cosine on 1536-dim vectors | `[ ]` |
| B2.3 | Trail distance | Per-step Euclidean in Δ(r,θ,φ) | `[ ]` |
| B2.4 | Duration distance | Exponential decay factor | `[ ]` |
| B2.5 | Color trail distance | Circular hue + saturation + value | `[ ]` |
| B2.6 | Combined kinematic distance | 0.50×trail + 0.15×dur + 0.35×color | `[ ]` |
| B2.7 | Total distance | wS × Ds + wK × Dk | `[ ]` |
| B2.8 | ✅ Test with mock data | Known distances produce correct ranks | `[ ]` |
| | | | |
| **B3** | **Normalization** | | |
| B3.1 | Z-score computation | μ, σ for Ds and Dk (offline) | `[ ]` |
| B3.2 | Store norm stats in database | Add to database.json | `[ ]` |
| B3.3 | Normalized search function | (d - μ) / σ before weighting | `[ ]` |
| | | | |
| **B4** | **Search & Ranking** | | |
| B4.1 | Brute-force search | Loop all, sort by distance | `[ ]` |
| B4.2 | Top-K retrieval | Return best K=8 results | `[ ]` |
| B4.3 | ✅ Test with known queries | "fire" → fire effects ranked first | `[ ]` |
| | | | |
| **B5** | **Search UI** | | |
| B5.1 | Write `VFXSearchWindow.cs` | EditorWindow for search | `[ ]` |
| B5.2 | Text input field | Natural language query box | `[ ]` |
| B5.3 | wS / wK slider | Semantic ↔ Kinematic balance | `[ ]` |
| B5.4 | K controls panel | Shape dropdown, motion dropdown, duration slider | `[ ]` |
| B5.5 | K controls checkbox | Enable/disable K controls (toggles Mode 1↔2) | `[ ]` |
| B5.6 | Results list display | Name, distance breakdown, thumbnail | `[ ]` |
| B5.7 | Click to preview | Instantiate in Scene view | `[ ]` |
| B5.8 | Click to select | Highlight in Project window | `[ ]` |
| B5.9 | "More like this" button | Per result → triggers Mode 3 refinement | `[ ]` |
| | | | |
| **B6** | **Adaptation** | | |
| B6.1 | Build LLM adaptation prompt | Effect K context + user intent | `[ ]` |
| B6.2 | Parse LLM output | parameter: old → new format | `[ ]` |
| B6.3 | Display suggestions in UI | Show what to change | `[ ]` |
| B6.4 | (Optional) Auto-apply changes | Modify prefab params via script | `[ ]` |
| | | | |
| **B7** | **Validation & Testing** | | |
| B7.1 | Within-artwork consistency test | Same artwork → smaller Dk | `[ ]` |
| B7.2 | Retrieval accuracy test | Manual ground-truth cases | `[ ]` |
| B7.3 | Weight sensitivity analysis | wS = 0, 0.25, 0.5, 0.75, 1.0 | `[ ]` |
| B7.4 | User study design | 8-12 participants, 3 conditions | `[ ]` |
| B7.5 | Conduct user study | Time, satisfaction, SUS scores | `[ ]` |
| | | | |
| | **🔀 Receive real `database.json` from Person A** | | |
| B8.1 | Swap mock data for real data | Replace database.json | `[ ]` |
| B8.2 | Recompute Z-score normalization | With real distribution | `[ ]` |
| B8.3 | ✅ End-to-end test | Real query → real results | `[ ]` |

**Person B total: 42 tasks**

---

## Parallel Timeline

```
        Week 1      Week 2      Week 3      Week 4      Week 5      Week 6
        ─────────── ─────────── ─────────── ─────────── ─────────── ───────────
A:      Setup +     K extract   S extract   Full batch  Polish +    
        Sampling    PCA,trail   API,embed   database    fix errors  
        A0,A1       A2          A3          A4,A5       A4.5 redo   
                                                    │               
                                            ────────┤ HANDOFF      
                                                    │ database.json 
B:      Setup +     Distance    Search +    Search UI   Adaptation  Validation
        Mock data   functions   ranking     + preview   LLM suggest user study
        B0          B1,B2       B3,B4       B5          B6          B7
                                                    │               
                                            ────────┤ SWAP          
                                                    │ real data     
```

### Key Sync Points

| When | What | Who → Who |
|---|---|---|
| Day 1 | Agree on `database.json` format | A ↔ B |
| Week 1 | Person B creates mock database | B alone |
| Week 3-4 | Person A delivers real `database.json` | A → B |
| Week 4 | Person B swaps mock → real data | B alone |
| Week 5 | Joint end-to-end test | A + B |
| Week 6 | User study (both present) | A + B |

---

## Task Count Summary

| | Person A | Person B |
|---|---|---|
| Setup | 5 | 4 |
| Core implementation | 24 | 22 |
| UI | 1 | 9 |
| Testing/Validation | 6 | 7+3 |
| **Total** | **36** | **42** |

---

*2-Person Checklist — Updated April 2026*
