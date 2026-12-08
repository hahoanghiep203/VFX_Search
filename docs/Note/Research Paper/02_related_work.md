# §2 Related Work

The final report should cover four domains:

1. design space exploration for visual content,
2. information retrieval and search interfaces,
3. multimodal / vision-language retrieval,
4. VFX authoring, particle systems, and semantic--kinematic VFX systems.

---

## 2.1 Design space exploration and intent-driven retrieval

| Work | Idea | Relation to ours |
|------|------|------------------|
| **Design Galleries** (Marks '97) | Auto-generate diverse parameter samples into a browsable gallery | We adopt the gallery/search framing, but retrieve existing VFX assets rather than sampling a parametric design space |
| **Sequential Gallery** (Koyama '20) | Decompose visual design optimization into sequential low-dimensional decisions | Shares iterative refinement goal, but our interaction is search + filters rather than Bayesian optimization |
| **Design Adjectives** (Shimizu '20) | Map subjective adjectives to parameter-space models, including particle systems | Closest framing for intent-driven procedural design; ours replaces per-session annotation with AI-generated descriptions and separates semantic and kinematic channels |
| **Luminate** (Suh '24) | LLM identifies dimensions and generates/explores creative spaces | Related to our AI-assisted search/refinement direction |

Key takeaway: prior design-space systems show why subjective intent is difficult to map to parameters. This project focuses on retrieval from existing VFX libraries rather than direct parameter optimization.

---

## 2.2 Search engines, ranking, and faceted retrieval

This project should include search-engine literature because the intended user workflow is text search followed by K-menu refinement.

| Area | Why it matters |
|------|----------------|
| **Vector space retrieval** | Historical basis for representing documents/assets and queries as comparable vectors |
| **BM25 / lexical ranking** | Baseline family for keyword and asset-name search; useful contrast because VFX names are inconsistent |
| **Web ranking / multi-signal ranking** | Context for combining multiple evidence channels rather than depending on one score |
| **Dense semantic retrieval** | Main basis for the `S` channel: query text and VFX descriptions are compared in embedding space |
| **Approximate nearest-neighbor search** | Future scaling path when the asset library grows beyond brute-force ranking |
| **Faceted search / exploratory search** | Direct interface analogy for K menus: user searches by text, then filters by structured facets |
| **Interactive retrieval / relevance feedback** | Future path for "find more like this, but faster/brighter/slower" workflows |

Suggested references to add:

- Salton et al. / SMART or vector space retrieval.
- Robertson et al. / BM25 and probabilistic ranking.
- Brin and Page / PageRank as multi-signal search context.
- Dense Passage Retrieval or other dense-retrieval papers.
- HNSW or FAISS for approximate nearest-neighbor search.
- Faceted search and exploratory search papers.
- Relevance feedback / interactive query refinement.

How to connect this to the report:

- `S` is semantic dense retrieval over generated VFX descriptions.
- `K` menu is faceted behavioral refinement.
- Weighted fusion is a multi-signal ranking function.
- The UI should feel like familiar search systems: text first, then filters.

---

## 2.3 Multimodal language models and vision-language retrieval

- **CLIP** (Radford '21) aligns images and text for retrieval and zero-shot recognition.
- Video-language retrieval extends this idea to temporal evidence, which is important because VFX relevance often depends on motion, timing, and disappearance.
- This project does not directly embed a Unity prefab. It runs the VFX, captures visual evidence, asks a VLM to generate a description, and embeds that text.

Current project use:

1. rendered frames/contact sheets provide visual evidence,
2. VLM creates semantic description `S.description`,
3. text embedding model creates `S.embedding`,
4. query text is embedded into the same space for semantic distance.

This staged path is useful because the generated text can be inspected when retrieval fails.

---

## 2.4 Visual effects, particle systems, and procedural content

- **Reeves '83** introduced particle systems for fuzzy phenomena such as fire, smoke, and clouds.
- Modern engines expanded this into Unity Shuriken/VFX Graph, Unreal Niagara, shader animation, trails, lights, nested prefabs, and procedural components.
- This complexity motivates black-box runtime capture: the retrieval system should not depend on understanding every internal implementation detail.

### KinemaFX (Zhang '25) — closest prior work and boundary

KinemaFX combines natural language with kinematic/trajectory information for particle-effect exploration and customization. The final report should explicitly acknowledge that KinemaFX already covers the semantic + kinematic direction for particle effects.

The difference should be framed like this:

1. **Scope expansion** — KinemaFX focuses on particle effects; this work targets broader game-engine VFX assets and 3D-application effects.
2. **Black-box runtime capture** — this project indexes effects by executing them in the host engine and recording rendered/observable behavior.
3. **AI-assisted semantic indexing** — semantic descriptions are generated from frame/contact-sheet evidence, not only from names or direct user phrasing.
4. **Text-first + K-menu workflow** — users start with text and refine using explicit K choices, similar to faceted search in media, game, and marketplace systems.
5. **Cross-engine roadmap** — Unity is the current implementation, but the representation is intended to extend to Unreal, Blender, and other runtime-capable 3D environments.

Suggested wording:

> KinemaFX motivates the use of kinematic information in VFX search. Our work extends this direction from particle-effect-specific exploration toward black-box retrieval over heterogeneous game-engine VFX assets, where semantic descriptions are AI-generated from runtime visual evidence and K is exposed through user-facing menu controls for behavioral refinement.

---

## Figure 1 — Pipeline overview

For the final report, use the newer v002 pipeline figure rather than the older v001-only diagram if possible.

The figure should show:

1. engine/runtime capture,
2. semantic `S` branch,
3. kinematic `K` branch,
4. search database,
5. text query,
6. K-menu refinement,
7. weighted S+K ranking,
8. preview/survey/future adaptation output.
