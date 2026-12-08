# §1 Introduction

## 1.1 Background and motivation

- VFX (fire, smoke, magical auras, explosions) are everywhere in games, films, interactive media — they signal genre, tone, and give immediate audience feedback.
- Creating or *selecting* a VFX that matches a specific intent still requires expert-level proficiency.
- Real-time authoring environments (classic particle systems [Reeves '83], shader-graph animators, GPU sim frameworks) expose effects through **hundreds of interdependent parameters**: emission rate, particle lifetime, speed, force fields, sub-emitter hierarchies, mesh deformers, shader properties, lighting contribution, etc.
- Translating *"a slow blue healing circle that expands gently from the ground"* into concrete parameters requires years of tool-specific practice — a long-recognized bottleneck in high-dimensional procedural design (Marks '97, Shimizu '20).
- Non-experts fall back on: reusing assets unchanged, or paying artists.

The report should frame the problem as broader than particle effects. A modern game VFX asset may include particle systems, VFX Graph/Niagara-style components, mesh renderers, trails, lights, shader animation, procedural geometry, timeline behavior, and nested prefabs. The user usually wants the visible result, not the internal component graph. This motivates an engine-level retrieval pipeline that indexes what the asset does when executed.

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

`K` should be defined carefully: in this project it is **recordable runtime behavior** that can be retrieved when the system loads and simulates a VFX asset. It includes duration, observable component activity, motion, shape, color evolution, count curves, and inferred tags. Query-side K is currently exposed mainly through a tag/choice menu. Users can select these K controls directly, and the system can partially suggest them from a prompt, but prompt-to-K automation still needs improvement.

They're genuinely independent:
- A fire spiral ~ an ice spiral kinematically but differ semantically.
- A fireball ~ a fire ring semantically but differ kinematically.

Text-only retrieval conflates them → results match appearance but wrong motion, or vice versa.

KinemaFX already demonstrates the value of semantic + kinematic reasoning for particle effects. The contribution here is not to claim that the S/K split is new by itself. The contribution is to expand that idea toward heterogeneous game-engine and 3D-application VFX retrieval, using black-box runtime capture and AI-assisted semantic indexing.

---

## 1.3 Proposed approach

Unity-Editor-extension pipeline that:
1. Builds a representation $R = (S, K)$ per library effect via **black-box simulation** — no parsing prefabs, shaders, or sub-systems.
2. Retrieves via **weighted fusion** of semantic and kinematic distances with channel-aware runtime normalization.
3. Leaves room on the roadmap for **LLM-assisted post-retrieval adaptation** toward user intent.

The final user workflow should be described as **text-first search plus K-menu refinement**:

1. User enters a natural-language search phrase, like "blue defensive shield" or "fast orange slash".
2. The system retrieves initial candidates using the semantic channel.
3. User refines using K-menu filters such as type, element, color, motion, speed, duration, shape, count curve, and component complexity.
4. The system reranks with S+K fusion and shows visually/behaviorally closer effects.

This is closer to familiar search interfaces such as Google, YouTube, Spotify, Steam, and marketplace filters: users begin with text, then narrow by structured categories.

### Primary insight (repeated for emphasis)
Treat VFX as opaque simulatable objects. One uniform engine query — *"at time t, positions and colors of all active particles"* — handles billboard, mesh, nested sub-emitter hierarchies, arbitrary complexity, no per-type special cases.

---

## 1.4 Contributions (see also [00_overview.md](00_overview.md))

1. Black-box game-engine VFX indexing pipeline that records runtime evidence instead of parsing internal asset files.
2. Vision-language semantic extraction pipeline (frames → VLM → text → embedding).
3. Structured K-menu retrieval layer for recordable behavior and similarity refinement.
4. Benchmarked clean1004 retrieval workflow + AI-assisted adaptation and cross-engine roadmap.

## 1.5 Key report claim

Suggested central claim:

> This work extends semantic--kinematic VFX retrieval beyond particle-effect-specific systems by treating game-engine VFX assets as black-box runtime objects. The system combines AI-generated semantic descriptions with recordable kinematic telemetry, then lets users search primarily through text and refine results through explicit K-menu controls.
