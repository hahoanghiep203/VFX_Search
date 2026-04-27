# §1 Introduction

## 1.1 Background and motivation

- VFX (fire, smoke, magical auras, explosions) are everywhere in games, films, interactive media — they signal genre, tone, and give immediate audience feedback.
- Creating or *selecting* a VFX that matches a specific intent still requires expert-level proficiency.
- Real-time authoring environments (classic particle systems [Reeves '83], shader-graph animators, GPU sim frameworks) expose effects through **hundreds of interdependent parameters**: emission rate, particle lifetime, speed, force fields, sub-emitter hierarchies, mesh deformers, shader properties, lighting contribution, etc.
- Translating *"a slow blue healing circle that expands gently from the ground"* into concrete parameters requires years of tool-specific practice — a long-recognized bottleneck in high-dimensional procedural design (Marks '97, Shimizu '20).
- Non-experts fall back on: reusing assets unchanged, or paying artists.

### Why generative AI isn't enough (yet)
- Text-driven 3D synthesis (DreamFusion, Magic3D) and layered 2D VFX (Text2Live) exist, but **production-ready, interactive, temporally complex 3D VFX** under physical / engine constraints remain open.
- So **retrieval + adaptation** of existing authored assets is still the workflow.

### Why asset marketplaces aren't a clean solution
- Libraries of thousands → manual browsing doesn't scale.
- Keyword search breaks because:
  1. Asset names like `FX_01b`, `ps_sparkle_v3` are cryptic and inconsistent.
  2. Descriptive names conflate perceptually/behaviorally distinct assets — two "fireball" assets can differ dramatically in motion, scale, timing.

---

## 1.2 Two orthogonal representational dimensions

Effective VFX retrieval needs two independent axes:

1. **Semantic similarity S** — how well appearance/phenomenological character match the description (fire, ice, heal, electric).
2. **Kinematic similarity K** — how well spatiotemporal motion matches (expanding, rising, spinning, burst).

They're genuinely independent:
- A fire spiral ~ an ice spiral kinematically but differ semantically.
- A fireball ~ a fire ring semantically but differ kinematically.

Text-only retrieval conflates them → results match appearance but wrong motion, or vice versa.

---

## 1.3 Proposed approach

Unity-Editor-extension pipeline that:
1. Builds a representation $R = (S, K)$ per library effect via **black-box simulation** — no parsing prefabs, shaders, or sub-systems.
2. Retrieves via **weighted fusion** of semantic and kinematic distances with channel-aware runtime normalization.
3. Leaves room on the roadmap for **LLM-assisted post-retrieval adaptation** toward user intent.

### Primary insight (repeated for emphasis)
Treat VFX as opaque simulatable objects. One uniform engine query — *"at time t, positions and colors of all active particles"* — handles billboard, mesh, nested sub-emitter hierarchies, arbitrary complexity, no per-type special cases.

---

## 1.4 Contributions (see also [00_overview.md](00_overview.md))

1. Black-box multi-component kinematic extraction algorithm.
2. Vision-language semantic extraction pipeline (frames → VLM → text → embedding).
3. Multimodal search with channel-aware runtime weighting (text, text + K modes implemented).
4. Benchmarked retrieval workflow + adaptation roadmap.
