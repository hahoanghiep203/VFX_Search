# §5 Limitations and Future Work, §6 Conclusion

Prototype status: directional viability demonstrated, but several limitations bound how far the [04_experiments.md](04_experiments.md) numbers generalize.

---

## 5.1 Limitations

### Incomplete kinematic capture
- Stage 1 sampler operates only on `ParticleSystem`; activates but **never reads from `VisualEffect` (VFX Graph)**.
- Primary cause of earlier K-only collapse in v001 Full22, and still a risk for any asset whose visible behavior is not fully exposed to the sampler.
- Sampling capped at **2 seconds**.
- Shape classification reduces every effect to one of **{circle, sphere, cylinder}**.
- Color distance uses **only the hue channel**.
- Together these compress the kinematic signal.

### Query-K alignment remains the main bottleneck
- Current Full44 oracle K retrieval is perfect (`Strict@1/@3/@5 = 1.0000`), so stored K and the distance function are internally coherent when query K is aligned.
- Natural-language query K is much weaker: Google `gemma-4-31b-it` query K reaches only `Strict@1 = 0.1364` under K-only Full44 retrieval.
- Short ID-style queries often do not specify component count, motion curves, duration, count curves, role structure, or color history.
- The LLM therefore produces a plausible imagined descriptor, while the database stores measured Unity telemetry. These two distributions are related but not calibrated.

### Semantic channel and dataset scale
- The current Full44 database uses real Qwen3 4B semantic embeddings, improving over the earlier hashed fallback path.
- Strong semantic-only performance still partly reflects vocabulary consistency between generated descriptions and ID-like benchmark queries.
- The current library has 44 effects: larger than v001 Full22, but still much smaller than a production VFX marketplace or studio asset library.
- Some semantic audit cases still need manual review because file ids, generated descriptions, and measured visual palettes can disagree.
- Import failures and engine-specific asset issues may exclude shader- and pipeline-sensitive assets, creating selection bias.
- Weight pairs tested at coarse intervals, so the reported best setting is best-of-tested, not a global optimum.

### External LLM dependency + missing artist evaluation
- Both offline description generation and online query translation depend on external LLM calls.
- Translation dominated the v001 timing run (about 2.17 s under Google AI Studio `gemma-4-31b-it`); current timing depends on provider, cache state, model, and rate limit.
- Provider outages or parse failures cascade into degraded representations.
- Evaluation is **entirely automated retrieval metrics (Hit@k, MRR@5)**. These measure whether the target ranks correctly but **not edit effort, iteration count, or perceived relevance** for practicing artists — the actual determinants of creative utility.
- **No structured user study has been conducted.**

---

## 5.2 Future Work

Priority ordering matters — §5.2.1 is the highest-impact next step because later changes depend on a real semantic distribution.

### 5.2.1 Same-model semantic regeneration + Z-score calibration
The current Full44 benchmark uses local `gemma4:e4b` for database descriptions, Qwen3 4B for semantic embeddings, and Google `gemma-4-31b-it` for the latest online query-K run. For final paper-quality numbers, regenerate the semantic descriptions with the same online model used for query-K generation, then re-embed with Qwen3 4B and rebuild the database.

Because real embeddings and K distances have different empirical distributions, apply **Z-score normalization** before fusion so $(w_S, w_K)$ control equal contributions:

$$\tilde d = \frac{d - \mu}{\sigma} \qquad \text{score}(i \mid q) = w_S\,\tilde d_S(i, q) + w_K\,\tilde d_K(i, q)$$

Calibration stats stored alongside the library index, refreshed on embedding-pipeline rebuild.

**Implication**: the current finding that semantic-only is optimal should be re-established after same-model regeneration and calibration before the kinematic formula is retuned.

### 5.2.2 Complete kinematic capture + dataset expansion
- Extend sampler to read from **VFX Graph components** (bounding box, dominant color, lifetime).
- Make **duration cap per-effect configurable** (lift 2 s ceiling).
- Incorporate **saturation and value** alongside hue in color distance.
- Broaden **shape vocabulary** beyond 3 classes.
- Add query-K calibration: generate K from richer text prompts, map short queries to coarse K tags before full component matching, or rerank K only within the top semantic candidates.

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
- From sampled time steps and **V = 8 camera viewpoints** (v001: 20 x 8 frames/effect; current Full44: 40 x 8 frames/effect), construct $R = (S, K)$:
  - $S$ = semantic embedding from vision-language descriptions of rendered frames
  - $K$ = structured multi-component kinematic descriptor with per-component motion trails, color histories, shape labels across every simulatable element
- Retrieve via **explicit user-controlled weighted fusion** of the two channel distances.

### Headline findings (prototype scale)
- **Semantic-only weighting dominates exact identity search** on the current Full44 benchmark (`Strict@1 = 0.9545`, `Strict@3 = 1.0000`).
- A light kinematic component remains viable with online query-K generation (`Strict@1 = 0.9091`, `Strict@3 = 0.9773` at `(0.7, 0.3)` with Google `gemma-4-31b-it` query K).
- Oracle K retrieval is perfect (`Strict@1/@3/@5 = 1.0000`), showing stored measured K is valid when query K is aligned.
- K-heavy natural-language retrieval remains unsolved because query-side K is not calibrated to measured Unity telemetry.
- Retrieval computation is cheap at current scale; LLM query translation is the main latency cost when enabled.

### Honest caveats
- Full44 is still small compared with production libraries.
- Query-K alignment is the main bottleneck.
- Incomplete VFX Graph kinematic capture remains a risk.
- No artist user study yet.

Authors hope the black-box, dual-representation design inspires further research on intent-driven VFX retrieval and adaptation.

---

## Acknowledgments

Authors thank Hanoi University of Science and Technology for supporting this research; colleagues and reviewers for constructive feedback on pipeline design and benchmark methodology.
