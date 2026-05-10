# §5 Limitations and Future Work, §6 Conclusion

Prototype status: directional viability demonstrated, but several limitations bound how far the [04_experiments.md](04_experiments.md) numbers generalize.

---

## 5.1 Limitations

### Incomplete kinematic capture
- Stage 1 sampler operates only on `ParticleSystem`; activates but **never reads from `VisualEffect` (VFX Graph)**.
- Primary cause of the Full22 collapse at $(w_S, w_K) = (0.0, 1.0)$ to Strict Hit@1 = **0.1818** — those effects enter the DB with empty/minimal K.
- Sampling capped at **2 seconds**.
- Shape classification reduces every effect to one of **{circle, sphere, cylinder}**.
- Color distance uses **only the hue channel**.
- Together these compress the kinematic signal.

### Semantic channel is a placeholder, dataset scale
- Semantic embedding is a **deterministic SHA-256 hash projection** → cosine measures surface-token overlap, not meaning.
- Strong performance of semantic-only weighting reflects **vocabulary consistency between the vision LLM and the query set**, not synonym/paraphrase handling.
- 22-effect library is a functional subset, not a designed sample.
- **5 effects received fallback template descriptions** due to frame-discovery failures.
- Import failures exclude shader- and pipeline-sensitive assets → selection bias.
- Weight pairs tested at 0.3-unit intervals → reported "best" is best-of-5, not global optimum.

### External LLM dependency + missing artist evaluation
- Both offline description generation and online query translation depend on external LLM calls.
- Translation alone accounts for **~99.6% of total query latency** (2.17 s under Google AI Studio `gemma-4-31b-it`).
- Provider outages or parse failures cascade into degraded representations.
- Evaluation is **entirely automated retrieval metrics (Hit@k, MRR@5)**. These measure whether the target ranks correctly but **not edit effort, iteration count, or perceived relevance** for practicing artists — the actual determinants of creative utility.
- **No structured user study has been conducted.**

---

## 5.2 Future Work

Priority ordering matters — §5.2.1 is the highest-impact next step because later changes depend on a real semantic distribution.

### 5.2.1 Real embeddings with Z-score calibration
Replace the hashed projection with a real text embedding model (`text-embedding-004`, `text-embedding-ada-002`, or local Ollama) on both DB and query sides.

Because real embeddings shift the empirical distribution of $d_S$ independently of $d_K$, apply **Z-score normalization** before fusion so $(w_S, w_K)$ control equal contributions:

$$\tilde d = \frac{d - \mu}{\sigma} \qquad \text{score}(i \mid q) = w_S\,\tilde d_S(i, q) + w_K\,\tilde d_K(i, q)$$

Calibration stats stored alongside the library index, refreshed on embedding-pipeline rebuild.

**Implication**: the current finding that semantic-only is optimal **must be re-established under real embeddings** before the kinematic formula can be meaningfully re-tuned.

### 5.2.2 Complete kinematic capture + dataset expansion
- Extend sampler to read from **VFX Graph components** (bounding box, dominant color, lifetime).
- Make **duration cap per-effect configurable** (lift 2 s ceiling).
- Incorporate **saturation and value** alongside hue in color distance.
- Broaden **shape vocabulary** beyond 3 classes.

Validate on an expanded library of **100–200 effects** with explicit coverage:
- Effect categories: hit, explosion, projectile, aura, environmental, UI.
- Element types: fire, ice, electric, earth, shadow, arcane.
- Document per-asset import compatibility instead of silently filtering.

### 5.2.3 Artist-facing interface + cross-engine scaling
- **Visual UI** presenting top-k thumbnails with kinematic tags, previewable in-engine, supporting iterative refinement queries ("find more like this, but faster") — required before an artist user study can measure whether the system reduces search/adaptation time in practice.
- **Cross-engine demonstration**: adapt Stage 1 extraction to **Blender** (via `bpy.context.scene.frame_set`) and **Unreal Niagara** — would show the downstream retrieval stack is tool-agnostic. Stage 2 JSON schema (`id`, `S`, `K`, `prefabPath`) serves as neutral interchange format.

---

## §6 Conclusion

- **Black-box dual-representation pipeline** for complex VFX retrieval, interacting with each asset only through the host engine's runtime simulation API.
- From **N = 20 mid-interval time steps × V = 8 camera viewpoints**, construct $R = (S, K)$:
  - $S$ = semantic embedding from vision-language descriptions of rendered frames
  - $K$ = structured multi-component kinematic descriptor with per-component motion trails, color histories, shape labels across every simulatable element
- Retrieve via **explicit user-controlled weighted fusion** of the two channel distances.

### Headline findings (prototype scale)
- **Semantic-only weighting dominates Hit@1** (0.9545 on Full22).
- A moderate kinematic component improves robustness under noisy phrasing.
- Retrieval runs **> 2 orders of magnitude faster** than the LLM translation call preceding it.

### Honest caveats
- Hashed semantic embeddings (placeholder, not real embeddings).
- Incomplete VFX Graph kinematic capture.
- No artist user study yet.

Authors hope the black-box, dual-representation design inspires further research on intent-driven VFX retrieval and adaptation.

---

## Acknowledgments

Authors thank Hanoi University of Science and Technology for supporting this research; colleagues and reviewers for constructive feedback on pipeline design and benchmark methodology.
