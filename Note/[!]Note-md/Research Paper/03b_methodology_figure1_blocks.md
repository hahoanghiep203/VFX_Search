# Methodology Companion: Figure 1 Block-by-Block Explanation

This file rewrites the methodology around `figure1.PNG` from `Papers/LaTex Files/v001-IEEE/`. The figure can still change later, so the text is organized by conceptual blocks rather than exact icon positions.

---

## Figure 1 Reading Guide

Figure 1 summarizes the complete retrieval workflow as two connected paths:

1. **Offline database construction**: Unity VFX assets are simulated, observed, described, embedded, and stored as searchable semantic and kinematic records.
2. **Online search and evaluation**: a user query is converted into semantic and optional kinematic intent, compared with the database, ranked by weighted fusion, and evaluated through benchmark metrics or human survey feedback.

The central idea is that each VFX asset is represented by two complementary channels:

$$R_i = (S_i, K_i)$$

where `S` is the semantic representation of what the effect looks like and means, while `K` is the kinematic representation of how the effect behaves over time.

---

## Block 1: VFX Asset Input

### What is a VFX prefab?

A VFX prefab is a reusable Unity asset that packages an entire visual effect into one object. It can contain particle systems, VFX Graph components, mesh renderers, trail renderers, lights, materials, shaders, animation controllers, nested child objects, and custom scripts. For example, a single "fireball" prefab may include a glowing core, sparks, smoke, a light flash, a trail, and a dissolve material.

The important point is that a prefab is not only an image or a mesh. It is a small executable effect setup. Its appearance depends on how Unity simulates it over time. Because the visual behavior is spread across many engine-specific components, the pipeline does not try to understand the prefab by reading the asset file directly. Instead, it treats the prefab as a black box and observes what happens when Unity runs it.

The input block therefore contains three kinds of raw information:

- The **prefab identity**, such as effect name and source path.
- The **visual output**, captured as rendered frames from multiple views.
- The **runtime behavior**, captured as structured kinematic telemetry.

---

## Block 2: Unity Runtime Capture

### How did it capture the data?

The Unity capture stage loads each prefab into a controlled scene, resets the effect, starts playback, and samples it during simulation. In the current Full44 workflow, each effect is captured for 5 seconds at 8 samples per second, producing 40 time steps.

At each time step, the system records two synchronized views of the same running effect:

1. **Rendered frames**, which show what the effect looks like from camera viewpoints.
2. **Kinematic telemetry**, which stores measurable runtime behavior from Unity components.

This produces two output folders. The visual frames are written to `Unity CLI/VFXData/Frames`, while structured kinematic JSON files are written to `Unity CLI/VFXData/MultiK`.

### How does frame capture work?

For every sampled time step, Unity places a camera on an orbit around the effect and renders the scene from multiple angles. The current capture uses 8 viewpoints. With 40 time steps and 8 views, each effect produces:

$$40 \times 8 = 320 \text{ frames per effect}$$

Each frame is saved as a PNG named with the effect, time-step index, and view index. These frames are later grouped into contact sheets or converted into GIF previews. The semantic description model uses these frames to understand appearance and temporal change, while the survey website uses the 45-degree view GIF to help human reviewers inspect each result.

### What data is captured as K metrics?

The K metrics are recorded from Unity runtime telemetry. They describe how the effect behaves, not only what it looks like in a screenshot. For each detected component, the capture stores static component metadata and per-frame measurements.

The component-level metadata includes:

- component `id`
- component `type`, such as `particleSystem`, `vfxGraph`, `mesh`, `light`, or `trail`
- inferred component `role`, such as `core`, `trail`, `flash`, `aura`, or `debris`
- material flags, such as emissive, dissolve, distortion, noise, and transparency
- particle-system settings, such as emission shape, simulation space, lifetime, start size, start color, max particles, and enabled modules

The per-frame K measurements include:

- time `t`
- world position `pos`
- local scale `scale`
- visible bounding box `aabb`
- emissive color
- alpha
- active particle count or alive count
- average particle velocity, when available
- light intensity, for light components
- trail bounds and color, for trail renderers

Search BE then normalizes this raw telemetry into compact K descriptors: duration, component shape, motion trail, color trail, component weight, count curve, and inferred tags such as color, motion, speed, and effect type.

This block is important because it grounds the system in observed behavior rather than metadata alone. If an effect appears as a burst, beam, trail, portal, shield, or expanding ring, that behavior is measured from the running simulation and stored as K.

---

## Block 3: Multi-View Visual Evidence

The rendered-frame block provides the visual evidence for semantic understanding. A single viewpoint can miss depth, occlusion, or the direction of motion, so the system captures each time step from multiple camera angles around the effect. In the current implementation, View 2, the 45-degree view, is also used for survey GIF previews because it is easier for human reviewers to interpret than a flattened contact sheet.

These frames support two later tasks:

- They allow a vision-language model to generate a natural-language description of the effect.
- They allow humans to inspect the retrieval results during the opinion benchmark.

The visual evidence is not only a screenshot of the final state. It is a temporal sequence, so the model and reviewers can observe whether the effect expands, contracts, rises, falls, pulses, rotates, appears instantly, or dissipates gradually.

---

## Block 4: Semantic Description Generation

The semantic block converts visual evidence into text. A vision-language model receives the rendered frames or contact sheets and generates a concise description of the effect. The description is expected to mention appearance, color, motion, and likely game usage.

For example, a fireball effect may be described as a red-orange projectile that expands and leaves a plume of flame or smoke. This description captures information that may not appear in the prefab name and is closer to how an artist would search for an asset.

The output of this block is the semantic text field:

$$T_i = g_{\text{vlm}}(I_i)$$

where `I_i` is the set of rendered frames for effect `i`, and `g_vlm` is the vision-language model.

This text becomes the source for the semantic representation `S`.

---

## Block 5: Semantic Embedding S

The semantic embedding block converts the generated description into a vector. In the current Full44 benchmark, descriptions are embedded with Qwen3-Embedding-4B through Ollama. The resulting vector represents the visual and functional meaning of the VFX in a space where similar descriptions are close together.

The full semantic path is:

$$\text{frames} \rightarrow \text{VLM description} \rightarrow \text{text embedding} \rightarrow S_i$$

This means the system does not embed the Unity prefab directly. It first converts the visual evidence into a natural-language description, then embeds that description. The description acts as a bridge between raw rendered frames and text-based search.

The database semantic vector is:

$$S_i = f_{\text{embed}}(T_i)$$

where $T_i$ is the generated description of effect $i$, and $f_{\text{embed}}$ is the embedding model.

The database keeps both the readable description and the numeric vector:

```json
"S": {
  "description": "A red-orange fireball projectile expands forward with flame and smoke.",
  "embedding": [0.012, -0.034, ...],
  "rawText": "..."
}
```

The readable description is useful for inspection and debugging. The embedding is what the search engine uses for fast semantic comparison.

At query time, the user's search text is embedded with the same embedding model:

$$S_q = f_{\text{embed}}(q)$$

The semantic distance is computed by cosine distance:

$$d_S(i, q) = \frac{1}{2}(1 - \cos(S_i, S_q))$$

This channel is strongest for exact-intent search, especially when the user's words match visual concepts that the generated descriptions capture well.

In short, `S` is the embedded meaning of the effect. It captures appearance, element, visual style, and likely usage in a language-aligned vector space.

---

## Block 6: Kinematic Telemetry K

The kinematic block records how the effect behaves over time. Unity samples each capturable component and stores frame-level data such as:

- time `t`
- position `pos`
- scale `scale`
- bounding box `aabb`
- emissive color
- alpha
- particle count
- velocity, when available
- light intensity, for lights
- trail bounds, for trail renderers

Each component also keeps static metadata, such as component type, role, emission shape, renderer mode, material flags, particle modules, mesh fingerprint, or VFX Graph exposed parameters.

This is the source of `K`. Unlike `S`, which describes meaning in language, `K` describes measurable behavior. It captures whether an effect is fast or slow, compact or expanding, red or blue, linear or swirling, single-component or layered, persistent or burst-like.

K is not embedded with the same text embedding model as S. It remains a structured numeric descriptor because the system needs to compare motion, color history, shape, duration, and component activity directly. This preserves physical behavior that may be lost if all K information were compressed into text.

---

## Block 7: Kinematic Normalization and Tags

Raw Unity telemetry is too detailed and engine-specific for direct retrieval, so Search BE converts it into a normalized kinematic schema. Each effect receives a `K` object containing duration, origin, axis, component descriptors, and inferred tags.

Each normalized component stores:

- `id`: component identity
- `role`: core, trail, flash, aura, debris, or similar
- `shape`: sphere, circle, cylinder, or another coarse shape class
- `trail`: resampled 3D motion or velocity sequence
- `colorTrail`: resampled HSVA color sequence
- `weight`: approximate component importance, often derived from average particle count
- `countCurve`: resampled activity curve over time

The converter also derives tags such as:

- color: red, orange, blue, green, purple
- motion: rise, fall, expand, contract, swirl, linear
- speed: fast, medium, slow
- type: projectile, portal, hit, slash, aura, shield, generic

This block compresses raw runtime data into a searchable behavioral fingerprint.

The normalized K path is:

$$\text{Unity telemetry} \rightarrow \text{component summaries} \rightarrow \text{normalized K schema} \rightarrow K_i$$

The important distinction is that `K_i` is not one opaque embedding vector. It is a structured record:

```json
"K": {
  "duration": 5.0,
  "components": [
    {
      "id": "Particle_up_(1)",
      "role": "core",
      "shape": "sphere",
      "trail": [[0.42, 0.58, -0.77], ...],
      "colorTrail": [{"h": 0.05, "s": 1.0, "v": 1.0, "a": 1.0}, ...],
      "weight": 12.4,
      "countCurve": [0, 4, 12, 18, 8, 2, 0, 0]
    }
  ],
  "tags": {
    "color": ["orange"],
    "motion": ["rise", "expand"],
    "speed": ["slow"],
    "type": ["projectile"]
  }
}
```

During retrieval, the search engine compares these fields with a kinematic distance function instead of cosine similarity. For example, trails are compared as motion sequences, color trails are compared as hue/saturation/value histories, shape labels are compared as categories, and tags are compared with set distance.

---

## Block 8: Search Database Construction

The database block stores the final searchable representation for every effect:

```json
{
  "id": "FX_Fireball",
  "prefabPath": "Assets/VFX Prefabs/FX_Fireball.prefab",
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

The database is therefore not a raw Unity project dump. It is an indexed representation built from both visual-language meaning and runtime kinematic observation. This separation allows the retrieval engine to compare effects by meaning, behavior, or a weighted combination of both.

The database construction step combines the two branches into one record per effect:

$$D_i = \{id_i,\ prefabPath_i,\ S_i,\ K_i,\ source_i\}$$

where:

- `id` identifies the effect.
- `prefabPath` links the record back to the Unity asset.
- `S.description` stores the generated semantic text.
- `S.embedding` stores the semantic vector used for cosine search.
- `K` stores the structured kinematic descriptor used for motion/behavior search.
- `source` stores provenance, such as schema version, timestamp, and whether the semantic description came from frames.

This means the final database has two different searchable forms at the same time:

1. **Vector search over S**: compare query text embedding with `S.embedding`.
2. **Structured K search**: compare query K with `K.duration`, `K.components`, `K.trail`, `K.colorTrail`, `K.countCurve`, and `K.tags`.

The two channels are intentionally stored separately. If K were converted into the same text embedding as S, the system would lose explicit control over motion, duration, and component-level behavior. If S were removed, the system would lose natural-language meaning and artist-facing intent. Keeping both in one database record allows the search engine to switch between semantic-only, kinematic-only, or mixed retrieval.

The fusion happens at search time, not when writing the database. The database stores `S` and `K`; the search engine later computes:

$$d_S(i, q) = \text{semantic distance between } S_i \text{ and } S_q$$

and:

$$d_K(i, q) = \text{kinematic distance between } K_i \text{ and } K_q$$

Then it combines the distances using user or benchmark weights:

$$\text{score}(i \mid q) = w_S d_S(i, q) + w_K d_K(i, q)$$

So the database is a dual-index record: semantic information is embedded as a vector, while kinematic information is stored as structured numeric/time-series data.

In the current Full44 workflow, the audited database contains 44 effects with complete frame folders, MultiK files, per-effect JSON files, Qwen semantic embeddings, and normalized K descriptors.

---

## Block 9: User Query Input

The online path begins when the user enters a natural-language search query. The query may be short, such as "fireball", or descriptive, such as "a fast orange projectile with trailing flame". The system treats this query as semantic intent by default.

The query can also imply kinematic intent. For example:

- "fast" suggests speed.
- "expanding ring" suggests radial growth.
- "blue beam" suggests color and shape.
- "falling sparks" suggests downward particle motion.

However, natural language rarely specifies full component structure, exact duration, count curves, or color histories. This mismatch is one reason query-side K generation is harder than database-side K extraction.

---

## Block 10: Query Semantic Embedding

The query text is embedded using the same embedding model used for database descriptions. This produces `S_q`, which can be compared with every database semantic vector `S_i`.

This block is computationally simple and stable. It does not require a vision model at query time because the database has already converted VFX visuals into descriptions and embeddings during offline indexing.

For text-only search, the system can rank effects entirely by semantic distance.

---

## Block 11: Query-K Generation

When kinematic retrieval is enabled, the query also needs a structured `K_q`. The system can produce this in two ways:

1. **Heuristic query-K**: deterministic rules map words such as "blue", "fast", "beam", "slash", or "explosion" into tags and approximate K fields.
2. **LLM query-K**: a language model translates the query into a richer structured kinematic descriptor.

The current benchmark shows that this block is the main bottleneck. Oracle K retrieval, where the query uses the target's database K, reaches perfect retrieval. In contrast, natural-language query-K is much weaker because the generated K often does not match the measured Unity telemetry distribution.

This means the stored K data is meaningful, but query-K generation still needs calibration.

---

## Block 12: Distance Computation

For every database effect, the search engine computes two distances:

$$d_S(i, q)$$

for semantic similarity, and:

$$d_K(i, q)$$

for kinematic similarity.

The kinematic distance compares duration, component motion trails, color histories, shape classes, activity curves, and inferred tags. Component matching is weighted so that visually dominant or particle-dense components contribute more to the final K distance.

The two distances answer different questions:

- `d_S`: Does this effect mean or look like the user's text?
- `d_K`: Does this effect move and evolve like the user's intended behavior?

---

## Block 13: Weighted Fusion and Ranking

The ranking block combines semantic and kinematic distances:

$$\text{score}(i \mid q) = w_S d_S(i, q) + w_K d_K(i, q)$$

where lower score is better. The user or benchmark can choose different weights:

- `wS=1.0, wK=0.0`: semantic-only search
- `wS=0.7, wK=0.3`: mostly semantic with light kinematic influence
- `wS=0.0, wK=1.0`: kinematic-only search

This weighted design is useful because VFX search has multiple valid notions of similarity. An artist may want the exact named effect, a visually similar effect, or a physically similar motion pattern.

Current results show that semantic-only is strongest for exact identity retrieval, while light K fusion can remain competitive. K-only search is weaker under natural-language query-K but becomes strong under oracle K, confirming that K is valuable when the query descriptor is aligned.

---

## Block 14: Retrieval Output

The output block returns a ranked top-k list of VFX assets. Each result includes its effect ID, score, and preview media. In the survey version, each top-5 result is shown with a looping View-2 GIF so reviewers can judge whether the retrieved effects are visually and semantically useful.

The retrieval output is not only a final answer. It also provides evidence for analysis:

- Which system found the exact target?
- Which system found plausible alternatives?
- Where did K help or hurt?
- Did the retrieved list look useful to humans?

This makes the output usable both as an artist-facing search result and as benchmark material.

---

## Block 15: Automated Benchmark

The benchmark block evaluates the retrieval engine with known query-target pairs. It computes strict and relaxed metrics:

- Strict Hit@1, Hit@3, Hit@5
- Relaxed Hit@1, Hit@3, Hit@5
- MRR@5
- top-1 distance and score

The current Full44 benchmark compares semantic-only, mixed S/K, and K-only settings. It also includes query-K experiments with heuristic K, local Gemma, online Gemma, and oracle database K.

Important current findings:

- Semantic-only remains strongest for exact target retrieval.
- Mixed `S70/K30` is competitive when query K is generated by a stronger model.
- K-only is weak with natural-language query K.
- Oracle K is perfect, showing that the stored K descriptors and distance function are internally coherent.

---

## Block 16: Human Opinion Survey

The survey block adds human judgment beyond automated target-hit metrics. The website presents the target effect, its description, and the top-5 results from three retrieval settings:

- System A: S-only
- System B: S70/K30
- System C: K-only

Reviewers can select multiple useful matches from each top-5 list and rate each system from 1 to 5. Responses are submitted to a server and stored in SQLite. This supports evaluation of visual usefulness, not only whether the exact target appears in the top-k list.

The survey is important because VFX retrieval is subjective. A result may miss the exact target but still be useful if it has similar motion, color, energy, or game function.

---

## Block 17: Feedback and Future Adaptation

The final block points toward future adaptation. Once an effect is retrieved, the system can compare the query intent with the selected effect's `S` and `K` representation. The difference can be expressed as a structured edit direction:

- make it faster or slower
- change color
- increase duration
- make the motion more radial
- add or reduce trail behavior
- shift from burst-like to sustained

This is not yet the main evaluated contribution, but it follows naturally from the representation. Because `K` describes observable behavior, it can support future LLM-guided editing even when the internal prefab implementation is opaque.

---

## Methodology Summary

Figure 1 can be summarized as a dual-representation retrieval method:

1. Run each Unity VFX asset in a controlled simulation.
2. Capture multi-view visual frames and runtime kinematic telemetry.
3. Generate semantic descriptions and semantic embeddings from the rendered frames.
4. Normalize runtime telemetry into structured kinematic descriptors.
5. Store both channels in a searchable database.
6. Convert user queries into semantic and optional kinematic intent.
7. Rank effects by weighted fusion of semantic distance and kinematic distance.
8. Evaluate with both automated retrieval benchmarks and human opinion surveys.

The key methodological claim is that VFX assets should be searched through what they **look like** and how they **move**, not through engine-specific implementation details.
