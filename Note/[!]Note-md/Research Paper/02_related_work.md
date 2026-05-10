# §2 Related Work

Three domains covered: design space exploration for visual content, vision-language models, VFX authoring and retrieval.

---

## 2.1 Design space exploration & intent-driven retrieval

| Work | Idea | Relation to ours |
|------|------|------------------|
| **Design Galleries** (Marks '97) | Auto-generate diverse parameter samples into browsable gallery | We adopt gallery metaphor but replace uniform sampling with **ranked retrieval** on semantic + kinematic distance |
| **Sequential Gallery** (Koyama '20) | Decompose optimization into sequential 2-D sub-tasks via Bayesian optimization + adaptive grid | Different interaction model; shares iterative-selection goal |
| **Design Adjectives** (Shimizu '20) | Map subjective aesthetics ("rugged", "playful") to Gaussian-process models over parametric spaces (incl. particle systems) | **Closest prior work in framing.** We differ: pre-trained LLM embeddings replace GP models → no per-session annotation burden; explicit separation of semantic and kinematic axes |
| **Luminate** (Suh '24) | LLM identifies design dimensions, generates diverse responses for structured creative spaces | Parallels our multi-mode query system |

---

## 2.2 Multimodal language models / vision-language

- **Gemma 4** (Google DeepMind, 2026) — open-weight multimodal family; interleaved text+image, video understanding over frame sequences; 256K-token context fits long ordered VFX renderings; Apache 2.0.
  - We use the Gemma E4B configuration for per-effect VLM descriptions.
- **CLIP** (Radford '21) — image/text aligned embeddings, widely used for retrieval and zero-shot classification.
- Our pipeline extends the CLIP direction: **VLM generates natural-language descriptions** + **dedicated text embedding model** → richer and more interference-resilient than direct visual embeddings. Critical because temporal appearance dynamics matter as much as any single frame.

---

## 2.3 Visual effects, particle systems, procedural content

- **Reeves '83** — defined particle systems for stochastic phenomena (fire, smoke, clouds).
- Modern engines expanded this into huge complexity (Unity Shuriken / VFX Graph, Unreal Niagara) → the authoring/retrieval barrier motivating this paper.

### KinemaFX (Zhang '25) — closest prior work
Combines natural language queries + graphical trajectory sketches to drive VFX exploration/customization via LLMs.

**Three key differences from ours**:

1. **Black-box simulation** vs prefab parsing — we require no trajectory sketch input and no parsing of prefab internals; we only query engine-level runtime observations (position, color, size, activity of all active elements) at fixed time steps. Works for any renderable VFX format regardless of internal component structure.
2. **Vision-language on rendered frames** vs name-based prompting — produces substantially more discriminative semantic descriptors.
3. **User-controlled weighted fusion** — semantic/kinematic balance exposed as explicit, interpretable parameter rather than entangled inside a single learned score.

---

## Figure 1 — Pipeline overview
See [Papers/LaTex Files/v001/figure1.PNG](../../Papers/LaTex%20Files/v001/figure1.PNG). High-level diagram of VFX retrieval and adaptation pipeline.
