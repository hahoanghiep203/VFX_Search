# Paper Overview — AI-Powered Retrieval Pipeline of Complex Visual Effects

**Authors**: Ha Hoang Hiep, Doan Nguyen Nam — Hanoi University of Science and Technology
**Target journal**: Journal of Science and Technology (JST), Smart Systems and Devices (SSaD)
**Keywords**: computer graphics · information retrieval · large language models · visual effects
**Source**: [Papers/LaTex Files/v001/v001.tex](../../Papers/LaTex%20Files/v001/v001.tex) · [Papers/LaTex Files/v001/v001.pdf](../../Papers/LaTex%20Files/v001/v001.pdf)

---

## Abstract — one paragraph

VFX retrieval from large asset libraries is hard because effect parameters (particle emitters, meshes, shaders, lighting, textures) are opaque and intent is hard to express. We propose a **simulation-based pipeline** treating VFX as **black boxes**, with a **dual representation**: (i) semantic meaning from LLM embeddings, (ii) physical behavior from sampled kinematic trajectories. At query time users give natural language (and optional motion/appearance hints); ranking combines semantic similarity and kinematic distance via user-controlled weights. Experiments show the hybrid improves retrieval over tag-based or semantic-only baselines. Decoupling visual representation from technical implementation enables intuitive design-space exploration and scales for intent-driven VFX discovery.

---

## Four contributions

1. **Black-box multi-component kinematic extraction** — per-component motion trails, color histories, shape labels over every simulatable element (particles, meshes, lights, shader geometry), aggregated into a structured distance without per-type special cases.
2. **Vision-language semantic extraction** — discriminative descriptions from rendered frames fed to a multimodal LLM; more specific than name-only baselines.
3. **Multimodal search** — semantic + kinematic distances with channel-aware runtime weighting; supports text-only and text+K modes today.
4. **Benchmarked workflow + adaptation roadmap** — bridges initial retrieval to intent-aligned customization.

---

## Core insight

Treat VFX as **opaque, simulatable objects** rather than structured data. Don't parse YAML, shaders, or sub-emitter graphs. Ask the engine: *"At time t, what are the positions and colors of all active particles?"* That uniform interface handles billboard particles, mesh particles, arbitrarily nested sub-emitters, and any complexity.

---

## Paper map

| § | Title | Note file |
|---|-------|-----------|
| 1 | Introduction | [01_introduction.md](01_introduction.md) |
| 2 | Related Work | [02_related_work.md](02_related_work.md) |
| 3 | Methodology | [03_methodology.md](03_methodology.md) |
| 4 | Experiments and Results | [04_experiments.md](04_experiments.md) |
| 5 | Limitations and Future Work | [05_limitations_and_future_work.md](05_limitations_and_future_work.md) |
| 6 | Conclusion | end of [05_limitations_and_future_work.md](05_limitations_and_future_work.md) |

Appendix has three retrieval-result figures (Fireball / Electric Beam / Portal) at $(w_S, w_K) = (1.0, 0.0)$ — see paper PDF directly.

---

## TL;DR numbers

- Library: 22 effects (prototype scale)
- Sampling: **N = 20 time steps × V = 8 views = 160 frames/effect**, mid-interval offset
- Best config on Full22: **semantic-only (1.0, 0.0) → Strict Hit@1 = 0.9545**
- Query latency: **~2.18 s total**, of which ~99.6% is LLM translation; search itself < 10 ms for N = 22
- Highest avg score shifts to kinematic-only (0.6069 at (0.0, 1.0)) but rank quality collapses — the **score-vs-rank divergence** pattern cited against prior fusion literature.
