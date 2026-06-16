# 03b Methodology Figure: Search Pipeline Diagram

This note is a figure-ready explanation for the current method/search pipeline. It replaces the older block-by-block Figure 1 note and matches the newer code path in `Search BE`, especially:

- `Search BE/convert_be.py`
- `Search BE/engine.py`
- `Search BE/main.py`
- `Search BE/search_server.py`
- `Search BE/k_menu.py`

The goal of this figure is to show how a Unity VFX prefab, or more generally a game-engine / 3D-application VFX asset, becomes a searchable dual representation `R = (S, K)`, then how user text and K-menu input are ranked by weighted fusion.

Editable SVG asset:

- `../figures/research_03b_methodology_pipeline.svg`

---

## Figure Title

**AI-Assisted Semantic--Kinematic VFX Search Pipeline**

---

## One-Sentence Caption

The method treats each VFX asset as a black-box executable runtime object, captures visual frames and recordable kinematic telemetry, converts them into semantic `S` and kinematic `K` database records, then retrieves effects by text-first semantic search, K-menu refinement, or weighted `S + K` fusion.

---

## Clean Figure Layout

Use a left-to-right two-stage diagram:

```text
STAGE A: OFFLINE INDEXING                            STAGE B: ONLINE SEARCH

[Game-engine / 3D-application VFX Asset]
        |
        v
[Runtime Simulation + Capture]
        |------------------------------|
        v                              v
[Multi-view Frames / Contact Sheets]  [MultiK Runtime Telemetry]
        |                              |
        v                              v
[VLM Semantic Description]            [K Normalization + K Menu Fields]
        |                              |
        v                              v
[Text Embedding]                      [Structured K Descriptor]
        |                              |
        |-------------|----------------|
                      v
        [Search Database Record R = (S, K)]
                      |
                      v
          =================================
                      |
                      v
[User Search Input]
        |------------------------------|
        v                              v
[Text Query q]                    [K Menu / Tags / Filters]
        |                              |
        v                              v
[Query Embedding Sq]              [Menu -> Query Kq]
        |                              |
        v                              v
[Semantic Distance dS]            [Kinematic Distance dK]
        |--------------|---------------|
                       v
       [Weighted Fusion: score = wS*dS + wK*dK]
                       |
                       v
              [Ranked Top-k VFX Results]
                       |
                       v
[Preview / Survey / Future AI-Assisted Adaptation]
```

---

## Mermaid Version

This can be pasted into a Mermaid renderer and exported as SVG/PNG.

```mermaid
flowchart LR
    subgraph A["Stage A: Offline Indexing"]
        P["VFX Asset<br/>Unity prefab today; extensible to Unreal / Blender / 3D apps"]
        C["Runtime Simulation + Capture<br/>fixed scene, fixed timing, 8 camera views"]
        F["Multi-view Frames / Contact Sheets<br/>visual evidence over time"]
        M["MultiK Runtime Telemetry<br/>prefab metadata, component type/role/static data, per-frame t/pos/scale/aabb/color/alpha/count/velocity"]
        D["VLM Semantic Description<br/>appearance, motion, likely usage"]
        E["Text Embedding<br/>normal / Qwen / Google embedding"]
        KN["K Normalization<br/>duration, components, role, shape, trail, colorTrail, countCurve, weight, origin, axis, tags"]
        KM["K Menu Fields<br/>tags plus shape, role, duration, speed, motion, color, countCurve, componentCount"]
        DB["Database Record<br/>R = (S, K)"]

        P --> C
        C --> F
        C --> M
        F --> D --> E --> DB
        M --> KN --> KM --> DB
    end

    subgraph B["Stage B: Online Search"]
        Q["User Search Input"]
        QT["Text Query"]
        QKMenu["K Menu / Tags / Filters"]
        QE["Query Embedding Sq"]
        QK["Menu to Query Kq"]
        DS["Semantic Distance dS<br/>cosine distance"]
        DK["Kinematic Distance dK<br/>duration + component + tag distance"]
        Fuse["Weighted Fusion<br/>score = wS*dS + wK*dK"]
        Top["Ranked Top-k VFX Results"]
        Out["Preview / Survey / Future AI-Assisted Adaptation"]

        Q --> QT --> QE --> DS
        Q --> QKMenu --> QK --> DK
        DB --> DS
        DB --> DK
        DS --> Fuse
        DK --> Fuse
        Fuse --> Top --> Out
    end
```

---

## Block Explanations for the Paper

### 1. Unity VFX Prefab

A VFX prefab is the current executable asset unit in Unity. More generally, the method treats a VFX asset in a game engine or 3D application as something that can be simulated, rendered, and observed. It may contain particle systems, VFX Graph/Niagara-like components, mesh renderers, trail renderers, lights, materials, animation clips, shaders, and nested child objects. The system does not assume the asset has a clean internal schema. It records the asset identity, but the searchable representation is derived from observed runtime behavior.

Reader questions:

- What is the input asset unit in the current implementation, and how would it map to another engine/application?
- Why is a prefab treated as an executable effect instead of a static file?
- What information is preserved before simulation, such as id and prefab path?
- What internal prefab details does the method intentionally avoid depending on?

### 2. Runtime Simulation and Capture

The Unity capture stage instantiates the prefab in a controlled scene, simulates it using fixed timing, and captures synchronized visual and kinematic evidence. The current full workflow uses 40 time steps and 8 camera views, producing up to 320 frames per effect. The same simulation also produces raw MultiK telemetry from runtime-observable components.

Reader questions:

- What happens when the prefab enters the capture scene?
- Why does the system capture the effect over time instead of using one screenshot?
- How many time steps and camera views are used in the current full workflow?
- What are the two synchronized outputs of this block?

### 3. Multi-View Frames and Contact Sheets

The visual branch stores rendered frames and groups them into contact sheets. Contact sheets preserve temporal order and multiple camera views, letting the vision-language model understand not only what the effect looks like but also how it changes over time.

Reader questions:

- What visual evidence does the semantic branch use?
- Why are multiple views useful for VFX?
- Why are contact sheets used instead of sending hundreds of unrelated frames?
- What motion information can be seen from ordered frames?

### 4. VLM Semantic Description

The semantic branch sends frames or contact sheets to a vision-language model. The model generates a concise natural-language description covering appearance, color, motion, and likely game usage. This description is stored in `S.description`.

Reader questions:

- What does the VLM receive as input?
- What should the generated description include?
- Why is `S.description` useful even before embedding?
- What kinds of errors can happen if the visual evidence is unclear?

### 5. Text Embedding

The generated description is embedded into a semantic vector. In current experiments, the database can use the normal Search BE embedding path, local Ollama `qwen3-embedding:4b`, or a Google embedding model. Query text is embedded in the same space for semantic distance.

Reader questions:

- What text is embedded for the database effect?
- Why must query text use the same embedding space as the database?
- Which embedding modes are currently supported by the benchmark code?
- What does the semantic vector represent: raw pixels or language-aligned meaning?

### 6. MultiK Runtime Telemetry

The kinematic branch writes the raw Unity-side MultiK JSON. This is the direct recorded evidence before Search BE reduces it into the final K descriptor. The current recorder stores:

| Level | Recorded data |
| --- | --- |
| Prefab capture metadata | `schemaVersion`, `prefabName`, `prefabPath`, `prefabFingerprint`, `simulationDuration`, `captureFrameCount`, `captureFrameRate`, `timestamp`, and `renderedFrameDir` |
| Captured component identity | `id`, component `type`, inferred `role`, and `frameSchema` |
| Supported component types | `particleSystem`, `vfxGraph`, `mesh`, `light`, and `trail` |
| Particle-system static data | emission shape, simulation space, gravity scale, start lifetime, start size, start color, max particles, renderer mode, enabled module flags, and material flags |
| VFX Graph static data | asset GUID/name, data tier, exposed parameter hash, exposed parameter values/types, graphics-buffer flag, and material flags |
| Mesh static data | mesh asset GUID/name, content hash, vertex count, triangle count/bucket, topology, submesh count, blend-shape count, skinned/animated flags, local bounds, aspect ratios, and PCA eigenratios |
| Light static data | light type, range, spot/cone angles, shadow flag, bake mode, and color temperature when used |
| Trail static data | trail lifetime, minimum vertex distance, autodestruct flag, width curve summary, color gradient summary, and material flags |
| Per-frame shared samples | time `t`, world position `pos`, local `scale`, world-space AABB `aabb`, emissive RGB proxy, and alpha/activity value |
| Per-frame component-specific samples | particle count and average velocity for particle systems; alive count for VFX Graph; light intensity for lights; trail-position bounds for trails |

This telemetry is structured behavior rather than natural language. It records what the extractor can observe at runtime; shader-only behavior, custom scripts, or deeper VFX Graph internals may still be partially visible unless additional extractor support is added.

Reader questions:

- Which fields describe the whole prefab capture?
- Which fields describe each captured component before the frame sequence?
- Which per-frame values are shared across most component types?
- Which fields only exist for specific component types such as particles, lights, trails, or VFX Graph?

### 7. K Normalization

Search BE converts the raw MultiK telemetry into the compact K fields that search can compare and expose through menus. The final database K record contains:

| Final K field | How it is produced | Used by K menu/search |
| --- | --- | --- |
| `duration` | copied from `simulationDuration` | bucketed into `short`, `medium`, or `long` |
| `components[].id` | copied from raw component `id` | also scanned for keyword tags |
| `components[].role` | copied from raw inferred role, defaulting to `core` | exposed as role menu value |
| `components[].shape` | inferred from AABB height/radius over frames; normalized to `sphere`, `circle`, or `cylinder` | exposed as shape menu value and `shape` tag |
| `components[].trail` | resampled from particle velocity when available, otherwise from position deltas | used for motion and speed matching |
| `components[].colorTrail` | per-frame emissive RGB converted to HSVA and resampled | exposed as color menu value and `color` tag |
| `components[].weight` | average particle/alive count, or a fallback value | used in component matching and component-count bucketing |
| `components[].countCurve` | resampled count over time | bucketed into `instant`, `burst`, `sustain`, `fade`, or `pulse` |
| `origin` | currently normalized to `[0, 0, 0]` for MultiK conversion | stored for future spatial matching |
| `axis` | currently normalized to `[0, 1, 0]` for MultiK conversion | stored for future orientation/symmetry matching |
| `tags.type` | inferred from explicit text, component id, effect name, and semantic description; defaults to `generic` | K menu tag category |
| `tags.element` | inferred from keyword matches such as fire, ice, electric, poison, water, wind, earth, holy, shadow, or arcane | K menu tag category |
| `tags.motion` | inferred from normalized trail behavior and text keywords | K menu tag category |
| `tags.shape` | inferred from normalized component shape | K menu tag category |
| `tags.color` | inferred from average hue in `colorTrail` | K menu tag category |
| `tags.speed` | inferred from text or duration bucket when missing | K menu tag category |

This normalization step is where high-volume raw Unity samples become stable search fields. It also separates final K data from raw capture data: raw MultiK is useful for auditing, while normalized K is what the search engine and K menu actually consume.

Reader questions:

- Which raw MultiK fields become final database K fields?
- Which final K fields become direct K-menu choices?
- Which final K fields become inferred tags?
- Which raw information is kept only for audit and not directly used by the current K menu?

### 8. K Menu Fields

The K menu maps normalized K into user-facing options such as effect type, element, motion, shape, color, speed, role, duration, count curve, and component count. The current tag categories are `type`, `element`, `motion`, `shape`, `color`, and `speed`, with additional direct menu fields for shape, role, duration, motion, color, count curve, and component count. This is the bridge between raw kinematic data and practical tag/filter search.

Reader questions:

- Which K values become user-facing menu choices?
- How is a K menu different from a free-text query?
- Why can K-menu input be more reliable than automatic text-to-K generation?
- Which K fields would a user understand as tags or filters?

### 9. Database Record `R = (S, K)`

Each effect is stored as one searchable record:

```json
{
  "id": "FX_Fireball",
  "prefabPath": "...",
  "S": {
    "description": "...",
    "embedding": [...]
  },
  "K": {
    "duration": 5.0,
    "components": [...],
    "tags": {...}
  }
}
```

The database keeps the two channels separate so they can be queried independently or fused at runtime.

Reader questions:

- What information is stored in `S`?
- What information is stored in `K`?
- Why are `S` and `K` kept separate instead of merged into one vector?
- What data would be needed to reproduce or audit one database record?

### 10. User Search Input

The current backend supports three input styles:

- text only: semantic search
- K menu only: structured behavior/tag search
- text + K menu: mixed semantic--kinematic search

The final user-facing workflow should emphasize text first, then K-menu refinement. K-menu-only search is useful for benchmarking and expert filtering, but the report's practical workflow is closer to ordinary search systems: write a query, inspect results, then narrow by structured facets.

The CLI path supports `--query-text`, `--query-k-file`, and `--query-k-menu-file`. The server path accepts `query_text`, `query_k`, or `query_k_menu`.

Reader questions:

- What can a user provide at search time?
- Which input mode corresponds to semantic search?
- Which input mode corresponds to K-only search?
- How does the mixed mode combine text intent and behavior constraints?

### 11. Semantic Distance `dS`

The search engine embeds the user's text and compares it with each stored `S.embedding` using cosine distance:

$$d_S(i,q)=\frac{1}{2}(1-\cos(S_i,S_q))$$

This distance answers: "Does the effect look or mean like the query text?"

Reader questions:

- What two vectors are compared by `dS`?
- Why is cosine distance used for semantic comparison?
- What does a lower `dS` mean?
- What kinds of query are best handled by semantic distance?

### 12. Kinematic Distance `dK`

The K menu is converted into query K and compared with database K. The distance combines:

- duration distance
- component trail/color/shape distance
- component count and unmatched-component penalties
- tag distance

This distance answers: "Does the effect move, evolve, and behave like the selected K constraints?"

Reader questions:

- What is compared by `dK`?
- Which terms contribute to K distance?
- Why can component count or unmatched components affect K ranking?
- What kinds of query are best handled by K distance?

### 13. Weighted Fusion

The final ranking score is:

$$score(i|q)=w_S d_S(i,q)+w_K d_K(i,q)$$

The search engine returns `d_sem`, `d_kin`, `w_s`, and `w_k` with each result so the ranking can be inspected.

Reader questions:

- What does `wS` control?
- What does `wK` control?
- What happens when one channel is missing?
- How can the returned `d_sem` and `d_kin` explain why a result ranked highly?

### 14. Ranked Top-k Results

The output is a ranked list of candidate effects. Each result can be used by:

- the search UI
- the survey website
- benchmark evaluation
- future adaptation or edit-suggestion workflows

Reader questions:

- What is the final output of the retrieval pipeline?
- Why does the system return top-k instead of only one result?
- How can the same top-k output support both search UI and benchmark evaluation?
- What additional human feedback is needed to judge visually useful alternatives?

---

## Suggested Visual Style

For the final report image:

- Use two large bands: **Offline Indexing** and **Online Search**.
- Use blue blocks for semantic `S`.
- Use orange blocks for kinematic `K`.
- Use a green block for the final database record.
- Use a purple block for weighted fusion.
- Draw the semantic and kinematic paths in parallel until they meet at the database and again at fusion.

---

## Short Figure Caption for IEEE Paper

**Fig. X. AI-assisted semantic--kinematic VFX retrieval pipeline.** Each VFX asset is simulated as a black-box runtime object. Rendered frames produce semantic descriptions and embeddings (`S`), while recordable runtime telemetry produces normalized kinematic descriptors and K-menu fields (`K`). At query time, users search primarily with text and refine with optional K-menu controls; the engine ranks effects by weighted fusion of semantic and kinematic distance.
