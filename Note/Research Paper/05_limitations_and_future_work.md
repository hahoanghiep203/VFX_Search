# §5 Limitations and Future Work, §6 Conclusion

Prototype status: the clean1004 benchmark demonstrates a working AI-assisted semantic--kinematic retrieval pipeline, but several limitations bound how far the current numbers generalize.

---

## 5.1 Limitations

### No human relevance labels yet

This is the strongest current limitation.

The clean1004 benchmark evaluates exact-id retrieval: it checks whether the known target prefab appears at rank 1, rank 3, or inside the top 5. That is useful for controlled evaluation, but VFX search is not only exact-target lookup. A different effect may still satisfy the user's idea if it has similar color, shape, motion, timing, intensity, or gameplay purpose.

Without human relevance labels:

- `Relaxed@k` is not yet meaningful.
- The system cannot measure whether non-target results are useful alternatives.
- The report cannot claim reduced artist search time or adaptation effort.
- K-menu and S+K improvements are retrieval signals, not yet validated creative-utility results.

The survey website should therefore become the next major evaluation step. Reviewers should see the target preview, target description, and top-k results from S-only, K-only, and S+K systems, then select useful alternatives and rate result quality.

### Explicit K-menu does not fully solve automatic text-to-K

The clean1004 benchmark uses explicit K-menu fields generated from target records. This is valuable because it shows that the normalized K representation and K distance are highly discriminative when query-side K is aligned.

However, the result should be framed carefully:

- K-menu search **partially solves** the query-side K problem by exposing behavior controls directly to the user.
- It does **not** prove that arbitrary free text can be converted into complete and accurate K automatically.
- Automatic prompt-to-K remains a future improvement, especially for short queries such as `fireball`, `blue shield`, or `green magic aura`.

The practical workflow should therefore be text-first search followed by K-menu refinement, not hidden text-to-K-only search.

### Dataset licensing and intellectual-property risk

The clean1004 dataset is built from VFX assets gathered from internet sources and multiple collections. This improves diversity, but it creates a reporting and deployment limitation.

The final report should clarify:

- whether the assets are used only for internal research and benchmarking,
- whether asset files, previews, or derived artifacts will be redistributed,
- whether each collection has known license terms,
- whether public release should include only metadata/results rather than raw assets.

This is not only a legal issue. Licensing constraints affect reproducibility because other researchers may not be able to access the same asset collection.

### Dataset quality, duplication, and coverage bias

Using multiple collections helps avoid a single-pack benchmark, but it can introduce:

- duplicated or near-duplicated VFX,
- uneven category coverage,
- inconsistent art style,
- inconsistent naming conventions,
- weak captures or visually unclear effects,
- overrepresentation of common categories such as fire, magic, hits, or slashes.

The final report should not claim full production-library generalization yet. It can claim a 1004-effect Unity benchmark assembled from multiple VFX sources, with the caveat that category balance and duplicate analysis need further audit.

### Telemetry is bounded by what the host engine exposes

`K` is recordable runtime behavior. This is a strength because it avoids fragile file parsing, but it also means K is limited by what the extractor and host engine can observe.

Some behavior may remain partially hidden:

- shader-only color or dissolve logic,
- GPU-side VFX Graph / Niagara internals,
- procedural geometry with no direct component telemetry,
- custom scripts that affect appearance indirectly,
- post-processing or lighting interactions,
- effects whose visible behavior depends on scene context.

This will always be a challenge for black-box VFX indexing. The goal is not perfect reconstruction; the goal is a useful behavioral fingerprint for search and refinement.

### Model dependency and generated-description bias

Semantic descriptions depend on the VLM, prompt, contact-sheet layout, and visual quality of captured frames. Different models may describe the same effect differently, and longer generated descriptions may overfit exact target identity in automatic benchmarks.

The report should state:

- S-only results depend on description quality and embedding model choice.
- Qwen improves the semantic channel in the current benchmark, but model comparisons should keep dataset, descriptions, query cases, and weights fixed.
- Generated text should be audited for mismatches between asset name, visible color, and described behavior.

### Exact benchmark does not yet measure end-user workflow

The intended workflow is:

1. user searches with text,
2. user inspects visual results,
3. user refines with K menus,
4. system reranks with S+K,
5. future AI assistance suggests adaptation edits.

The current automatic benchmark measures ranking accuracy, not the full workflow. It does not yet measure search time, number of iterations, perceived relevance, edit effort, or final artist satisfaction.

---

## 5.2 Future Work

### 5.2.1 Human relevance survey and relaxed labels

Highest priority: collect human labels.

The survey should ask reviewers to judge whether retrieved results are useful alternatives, not only whether the exact target appears. These labels can produce:

- relaxed target sets,
- `Relaxed@1`, `Relaxed@3`, `Relaxed@5`,
- system preference comparisons,
- qualitative failure cases,
- evidence for whether K-menu refinement improves perceived usefulness.

This directly addresses the strongest limitation.

### 5.2.2 Search-engine and retrieval literature expansion

The related-work section should add a search/retrieval foundation:

- lexical ranking and BM25,
- vector-space retrieval,
- dense semantic retrieval,
- approximate nearest-neighbor indexing,
- faceted search,
- exploratory search,
- relevance feedback and interactive refinement.

This matters because the final interface is closer to a search engine with filters than to a pure generative AI system.

### 5.2.3 Better prompt-to-K assistance

K menus already give users direct control, but the system can still assist by suggesting likely K choices from text.

Future options:

- map short queries to coarse K tags first,
- let the user confirm or edit suggested K facets,
- generate K only after a semantic top-k candidate set is available,
- rerank with K only inside the top semantic candidates,
- learn prompt-to-K calibration from future human-labeled interactions.

The target should be assisted K selection, not fully hidden automatic K generation.

### 5.2.4 Cross-engine and 3D-application extraction

Unity is the current implementation, but the final research direction is broader:

- Unreal Engine / Niagara extraction,
- Blender particle or geometry-node extraction,
- other runtime-capable 3D tools,
- standardized Stage-2 JSON schema: `id`, `source`, `S`, `K`, artifact paths, provenance.

Only the capture layer should change. The downstream semantic description, embedding, K normalization, database record, search, ranking, and benchmark analysis should remain mostly engine-independent.

### 5.2.5 Telemetry expansion

Improve K coverage by adding or strengthening:

- VFX Graph / Niagara observable bounds and color proxies,
- shader/dissolve/alpha behavior when observable,
- saturation/value in color distance, not only hue,
- richer shape vocabulary such as ring, cone, disc, beam, trail, pillar,
- scene-context metadata when effects depend on lighting or post-processing,
- duplicate and near-duplicate detection.

### 5.2.6 AI-assisted adaptation after retrieval

After a user selects a candidate, future AI assistance can compare user intent and candidate behavior:

$$\Delta K = K_q - K_{v^*}$$

Then the system can suggest edits such as:

- make the effect faster/slower,
- increase/decrease duration,
- shift color,
- add/remove trail behavior,
- make motion more radial or directional,
- reduce component density,
- adjust emission rate or lifetime.

This should be framed as a roadmap, not a completed result.

---

## §6 Conclusion

This project extends semantic--kinematic retrieval beyond particle-effect-specific systems such as KinemaFX toward a broader black-box VFX retrieval pipeline for game engines and 3D applications.

The core method treats each VFX asset as an executable runtime object. The system captures rendered evidence and recordable behavior, then stores:

- `S`: semantic meaning from AI-generated visual descriptions and text embeddings,
- `K`: recordable kinematic/runtime behavior exposed through structured descriptors and K-menu fields.

The clean1004 benchmark is the main result. It shows that:

- semantic text retrieval supports natural-language intent,
- explicit K-menu input is highly discriminative for behavior/similarity search,
- richer S prompts and richer K menus improve retrieval quality,
- fused S+K search is strongest when both channels are aligned,
- K-menu search partially solves user-side K control, while fully automatic text-to-K remains future work.

The practical design lesson is text-first search followed by K-menu refinement. Users should be able to search like they do in familiar systems: begin with a phrase, inspect results, then narrow using structured filters. For VFX, those filters should expose behavior: motion, speed, duration, shape, color, effect type, count curve, and component complexity.

The main unresolved evidence gap is human relevance. Exact target retrieval is useful, but final claims about creative utility require artist/user labels showing whether returned effects are visually and behaviorally acceptable alternatives.
