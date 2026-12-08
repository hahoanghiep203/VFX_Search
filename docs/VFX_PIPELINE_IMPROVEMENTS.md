# VFX search pipeline review and improvements

Reviewed: 17 September 2026. Scope: Unity capture, semantic conversion, embeddings, ranking, HTTP API, Unity search UI, prefab previews, and evaluation.

The most useful immediate changes are to repair query/data compatibility and preserve user intent. The original live path could ignore text when a menu was supplied, compare unrelated embedding spaces, and add constraints the user never requested. Those paths are now corrected. Unity also has fixes for stale searches, prefab identity, preview cleanup, and repeated child simulation during bounds estimation.

The next large improvement should be better capture telemetry and independently judged search queries. The existing benchmark is largely target reconstruction and should not determine production weights by itself.

## 1. Pipeline reviewed

```mermaid
flowchart TD
    A[Unity prefab library] --> B[VFXSceneManager: simulate and capture]
    B --> C[VFXMultiCapture: component telemetry]
    B --> D[VFXCore: images from orbit views]
    C --> E[convert_be: normalize K]
    D --> F[Vision model: describe appearance and motion]
    F --> G[Embedding model: encode description]
    E --> H[Stage2 database]
    G --> H
    U[Unity search UI: text and weights] --> S[HTTP search server]
    M[Explicit K-menu API input] --> S
    S --> Q[Text embedding or lexical fallback]
    S --> K[Only requested K constraints]
    H --> R[Weighted ranking]
    Q --> R
    K --> R
    R --> P[Prefab path and ranked result data]
    P --> L[Unity library cards and preview]
```

The Unity scene currently exposes a category dropdown, not the full structured K-menu editor supported by the HTTP API.

## 2. Findings from the bundled database

Audited file: `Search BE/database/jpg_clean999_qwen3_embedding_8b.json`.

| Observation | Measured value | Implication |
|---|---:|---|
| Effects | 999 | Current review corpus |
| Components | 3,265 | Multiple render/simulation components per effect |
| Stored embedding model | Qwen3 embedding 8B | Live query embeddings must use this model |
| Stored embedding dimensions | 4,096 for all 999 effects | Truncating to the 4B/default or hash dimension is invalid |
| Stored K duration | 5.0 seconds for all 999 effects | This is the capture window, not a useful effect-lifetime discriminator |
| Components with entirely zero motion trails | 2,047 / 3,265 | Motion has limited discrimination; some may be static, others may have missing/cancelled measurements |
| Components with negative count samples | 128 | Unknown/sentinel values need an explicit validity mask |
| Descriptions mentioning background/grid/floor/striped gray | 147 | Candidates for visual audit; these mentions alone do not prove incorrect captions |
| Effects carrying a red tag in the stored JSON | 768 | Inspect hue defaults, transparency, and substring matching |
| Effects carrying red after corrected in-memory tag extraction | 124 | Removes substantial systematic tag contamination; not a measured color-accuracy score |

There are no duplicate `id` strings in this particular database. Prefab-name collisions remain possible when indexing other folders or asset packs.

## 3. Implemented backend improvements

| Priority | Original behavior | Change | Main code |
|---|---|---|---|
| P0 | Adding explicit K skipped text embedding | Text and K are processed independently; combined input uses both weights | `engine.py: search` |
| P0 | 8B database searched with a default 4B query model | Preserve model metadata and request the database's model | `engine.py: __init__, _embed_query`; `embedder.py: embed_query` |
| P0 | Cosine comparison silently truncated vectors | Reject incompatible explicit vectors; incompatible generated vectors trigger lexical fallback | `engine.py: cosine_similarity, search` |
| P0 | Model failure silently produced hash vectors compared with learned vectors | Use BM25 over readable names and descriptions; conversions store an empty vector when embedding fails | `search_features.py: LexicalIndex`; `convert_be.py: _embed` |
| P1 | Blank menu fields became a static sphere with default color and duration | Score only selected facets; extra properties of an effect do not count as mismatches | `k_menu.py: menu_distance`; `engine.py: calculate_kinematic_distance` |
| P1 | Component-count choice only changed a synthetic weight that cancelled during normalization | Compare the requested component-count bucket with actual target component count | `k_menu.py: menu_distance` |
| P1 | Substring tags matched `ray` inside `gray`, `red` inside `colored`, and `light` inside `lightning` | Shared word/inflection matching with CamelCase and underscore handling | `search_features.py: extract_text_tags` |
| P1 | Hue-only averaging interpreted invisible or white samples as red and mishandled hue wraparound | Preserve alpha; skip transparent samples; use saturation/value and a circular hue mean | `search_features.py: color_name`; `engine.py: _normalize_color_trail_full` |
| P1 | Unspecified query speed became medium; inferred speed depended on duration | Leave query speed unspecified; derive fallback target speed from motion samples | `search_features.py`; `engine.py`; `convert_be.py` |
| P1 | Every plain-text search could invoke a slow LLM to invent numeric motion | Use sparse text tags by default; retain numeric LLM translation behind explicit `infer_k` | `engine.py: search`; `main.py` |
| P1 | Empty/invalid queries could return misleading perfect matches | Validate vectors, weights, depth, and presence of a usable query channel; HTTP input errors return 400 | `engine.py`; `search_server.py` |
| P1 | HTTP summary read a field not present in normal records | Return the description, prefab path, effective weights, and retrieval mode | `search_server.py: run_search` |
| P2 | Dense scoring rebuilt NumPy vectors for every effect on every query | Normalize matrices once; score compatible embeddings together; cache successful query embeddings | `engine.py: __init__, search`; `embedder.py` |
| P2 | Vision prompt encouraged guessed game usage and background descriptions | Ask for visible color, shape, motion and onset/decay; explicitly exclude background/UI details | `convert_be.py: SemanticVisionClient.describe_effect` |

Existing generated descriptions and embeddings were not regenerated. The new vision prompt affects future conversion runs. Generated tags are rebuilt in memory for records marked `source.semanticFromFrames`; tags in other records remain inputs to normalization.

The lexical fallback is for service outages and incompatible/missing model metadata. It is not currently blended with dense retrieval. Explicit caller-supplied vectors must still originate from the same model as the database; vector values alone cannot reveal their model identity.

## 4. Implemented Unity improvements

| Priority | Finding | Change | Code |
|---|---|---|---|
| P1 | `k_mode` was sent by Unity but ignored by the backend | Connect supported modes to text-derived facets. MainScene labels are now All, Shape, Motion, Color | `VFXSearchUI.cs`; `MainScene.unity`; `search_server.py`; `engine.py` |
| P1 | Clearing a query did not cancel pending debounce or active HTTP work | Abort/dispose the request and stop pending work when clearing, replacing, or disabling search | `VFXSearchUI.cs: CancelSearch` |
| P1 | Stopped result coroutines could leave a preview instance or inactive camera behind | Track the current preview objects directly and clean them up when result loading is cancelled | `VFXLibraryPanel.cs: CancelResultLoading, CleanupThumbnailCameraObjects` |
| P1 | Results resolved by prefab name, which can select the wrong asset across packs | Return and prefer `prefabPath`; index prefabs and cached cards by asset path while retaining old name lookup | `VFXSearchUI.cs`; `VFXLibraryPanel.cs: PrefabKey` |
| P1 | Bounds loop enumerated every particle system but simulated each with children enabled | Set `withChildren=false` for that loop, avoiding repeated simulation of nested systems | `VFXSceneManager.cs: CalculateMaxBounds` |

The old Position and Velocity labels were misleading: this text-search UI does not supply a measured position or velocity trajectory. Shape and Motion describe the available facet behavior. The backend rejects unknown modes instead of silently ignoring them. Other scenes or clients using the old labels must be updated.

These Unity edits passed C# syntax parsing for both editor and player preprocessing. They have not been compiled or exercised inside Unity Editor in this session.

## 5. Remaining high-impact work

### P1 — Make capture time and effect lifetime meaningful

Evidence: `VFXSceneManager.RecordMultiComponentKRoutine` and `ProcessFolderRoutine` play effects, wait five frames, then start a clock and label samples using the requested `targetT`. Capture/render work can delay sampling, and those warm-up frames are not represented in the timeline. `VFXMultiCapture.WriteCapture` stores the configured capture duration; the converter uses it as `K.duration`.

Recommended implementation:

1. Introduce a versioned capture record with requested time, actual sample time, warm-up duration, fixed step, and random seed.
2. Use explicit simulation steps for supported particle systems. Record actual time for components that require real frame progression; flag the sampling mode.
3. Compute onset, active duration, peak time, decay time, and looping status from visible activity. Retain capture-window duration as a separate field.
4. Sample onset, peak and decay more densely; eight uniformly resampled points can miss short flashes.

Acceptance: repeatedly capturing a seeded test effect yields stable trajectories; a short impact and a sustained aura have different active-duration features even when both are recorded for five seconds.

### P1 — Replace ambiguous motion measurements

Evidence: `VFXMultiCapture.SampleParticleSystem` averages particle velocity vectors. Opposing velocities cancel, so an energetic radial explosion can have near-zero mean velocity. Custom simulation space is transformed using the particle-system transform rather than the custom simulation transform. `k_menu.motion_from_component` interprets Cartesian X/Z components as radial/angular clues. The experimental LLM translator produces spherical-style deltas, while Unity emits Cartesian velocity.

Recommended implementation:

- Record mean particle speed, RMS speed, velocity variance, centroid velocity, radial expansion/contraction relative to the effect center, and signed angular motion separately.
- Define coordinates and units in the schema. Respect world/local/custom simulation spaces.
- Give VFX Graph, mesh, light and trail components capability/validity flags instead of treating unavailable particle values as zero.
- Treat negative particle counts as unknown. Current normalization clamps them to zero, which makes missing telemetry look inactive.
- Compare only mutually available measurements and report how much evidence contributed.

Acceptance: a stationary explosion center still produces high particle-speed/expansion values; rotating the root transform does not arbitrarily change the motion category.

### P1 — Improve frame fidelity and visual descriptions

Evidence: `VFXCore.CaptureView` clamps maximum extent to six units and uses a framing approximation; large effects may be cropped. Bounds estimation advances ParticleSystems but does not equivalently evaluate VFX Graph, animated meshes or custom scripts. `SampleParticleSystem` and `SampleVfxGraph` gate bounds on `Renderer.isVisible`, which depends on camera state. Thumbnails are captured after two yielded frames, which can miss an effect's visible phase.

Recommended implementation:

- Capture in an isolated stage/layer with controlled lighting and a known background. Restore render targets through `try/finally`.
- Measure screen-space occupancy across views; retry framing when particles touch image borders. Flag invalid/huge bounds rather than silently clipping legitimate large effects.
- Select a visible peak frame for thumbnails and provide a short animated preview.
- Keep visual color separate from material/emissive proxy color. Store provenance and confidence for each.
- Audit captions against frames, then regenerate only affected records and their embeddings. Use structured fields for effect type, palette, geometry and temporal phases alongside concise prose.

Acceptance: a review set covering beams, large explosions, delayed bursts, shader effects and VFX Graph has visible, uncropped previews and captions that describe the effect rather than the grid/floor.

### P1 — Evaluate real search intent before changing fusion weights

Evidence: `benchmark/run_benchmark.py: prompt_for_level` uses the stored target description verbatim for complex queries and its first sentence for medium queries. `build_cases` derives the menu from the target's K. `strict_targets` and `relaxed_targets` are identical. This is useful for controlled reconstruction but optimistic for real user intent.

The checked-in JPG research report records S-only Strict@1 of 0.006 for simple prompts versus 0.968 for complex prompts. Those are historical values from the existing report, not measurements of the revised engine. The difference is a strong reason to test short independent queries.

Recommended evaluation:

1. Write 100–200 independent queries before inspecting candidate descriptions: short phrases, paraphrases, color/motion combinations, and missing-feature requests.
2. Label multiple useful assets per query using previews and at least two reviewers. Keep query-development and final test sets separate.
3. Group near-duplicate effects/asset families when splitting and report exact lookup separately from graded relevance.
4. Compare dense only, lexical only, sparse K only, and combined search. Tune weights on development queries only.
5. Report nDCG@10, Recall@10, top-5 usefulness, and complete interaction latency, including embedding and preview loading.
6. Record model, prompt, dataset hash, case hash, and ranking version in every checkpoint key. Current document cache keys omit model identity; query cache keys omit model/instruction identity; row keys omit the full configuration.

Acceptance: improvements hold on unseen human-authored queries, not only copied descriptions or target-derived menus. Use a fresh benchmark directory for this revision; old row checkpoints must not be mixed with new results.

### P2 — Improve ranking after the data/evaluation fixes

- Trial dense-plus-lexical candidate fusion on the independent query set. Add a reranker only if it improves judged relevance enough to justify latency.
- Replace greedy component matching with a globally optimized assignment for full numeric K, and handle unobserved fields explicitly.
- Calibrate semantic and K contributions on real queries. Their score scales differ; the current 0.3/0.7 defaults are retained as configuration, not revalidated as optimal.
- Limit repeated effects from the same family in top results while retaining access to variants.
- Expand beyond basic word tags for negation, multilingual queries, synonyms and compound requests. The current extractor does not reliably understand “blue, not red.”

### P2 — Complete the Unity product path

- Add a real K-menu panel populated from `/k-menu-options`; the category dropdown alone cannot express explicit motion/timing/color refinements.
- Show loading, no-match and error states; display when results use lexical fallback and which constraints matched.
- Use an Addressables/catalog mapping for player builds. `VFXLibraryPanel.LoadPrefabList` currently loads assets only under `UNITY_EDITOR`; a standalone player cannot populate this library yet.
- Move to a stable GUID-backed asset ID through capture, database and UI. Prefab paths now disambiguate names but change when assets move.
- Bound the thumbnail cache and release cached textures when the library is destroyed; use precomputed thumbnails for larger catalogs.

## 6. Validation performed

| Check | Result | Scope |
|---|---|---|
| Python regression suite | 21 passing tests | Embedding/model handling, combined queries, sparse menus, color/tag extraction, offline fallback, API fields and a real local HTTP request |
| Bundled database load | 999 effects, 999 compatible stored embeddings | Stored 8B/4,096-dimensional data |
| Offline known-asset lookup | Before: 0/8 queries hit an accepted top-5 asset; after: 8/8 | Small manually specified asset-name/description lookup set, with embeddings deliberately unavailable |
| CLI smoke search | `purple arcane portal` returned `vfx_ArcanePortal_v1_purple` first | Actual offline command-line path |
| Unity C# syntax | 0 errors in the 3 edited scripts, with and without `UNITY_EDITOR` | Syntax only; not Unity API compilation or Play Mode |
| Diff whitespace check | Passed | Edited working tree |

The eight offline queries are blue magic shield, purple arcane portal, fire tornado, green portal, blue lightning strike, meteor rain, electric muzzle flash, and smoke vortex. The baseline used a saved copy of the original engine and its old hash fallback. The revised run used the same database and a disabled embedding service. Both used text weight 1 and K weight 0.

This demonstrates that the broken offline fallback was repaired. It does **not** establish 100% search accuracy, a general relevance gain, or superiority to working Qwen retrieval. Labels are based on known assets and are neither exhaustive nor visually judged. Ollama was not running, so a new end-to-end vision/embedding benchmark was not performed.

Local detailed outputs:

- `Search BE/benchmark_artifacts/review_offline_before.json`
- `Search BE/benchmark_artifacts/review_offline_after.json`

These outputs are under the repository's existing ignored benchmark-artifact directory. The reusable evaluator and case definitions are in `Search BE/benchmark/evaluate_offline.py`.

## 7. Reproduce and continue

From the sibling `VFX_Search_Archive` directory, with Python and `Search BE/requirement.txt` installed:

```powershell
python -m unittest discover -s "Search BE/tests" -v
python "Search BE/benchmark/evaluate_offline.py" --output "Search BE/benchmark_artifacts/offline_lookup.json"
python "Search BE/main.py" search --query-text "purple arcane portal" --w-s 1 --w-k 0 --top-k 5
python "Search BE/main.py" serve --host 127.0.0.1 --port 8008
```

This review installed the existing dependencies into `.venv/review`; on this machine the commands can use `.venv/review/Scripts/python.exe` in place of `python`.

For dense retrieval with the bundled database, start Ollama with `qwen3-embedding:8b` installed. The live engine selects that model from database metadata. The converter still uses `OLLAMA_EMBED_MODEL` for newly generated embeddings; set it deliberately and keep one consistent model for the resulting database.

Example explicit refinement request:

```json
{
  "query": "magic portal",
  "query_k_menu": {"color": "purple"},
  "w_s": 0.7,
  "w_k": 0.3,
  "top_k": 5
}
```

The weights above are an example, not a tuned recommendation. Experimental numeric text-to-K remains available with `--infer-k` or HTTP `"infer_k": true`.

Before treating the Unity fixes as validated, open MainScene in Unity 2022.3.62f3, check compilation, then exercise rapid query changes, clearing during an in-flight search, cancellation during thumbnail creation, each K mode, and two prefabs with the same display name in different folders. Run the nested-particle bounds case and compare captured frames. Follow that with the capture schema and independent relevance evaluation work above.
