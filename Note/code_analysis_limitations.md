# Code Analysis: Technical Limitations and Design Gaps

Derived from reading the full source of `Search BE/` and `Unity CLI/Assets/Scripts/VFXPipeline/` (April 2026).

---

## 1. Unity CLI — Stage 1 Capture (VFXCore.cs, VFXSceneManager.cs)

### 1.1 Only ParticleSystem is sampled; VFX Graph is not
- `VFXCore.SampleInstance()` calls `GetComponentsInChildren<ParticleSystem>()` and simulates them.
- `VisualEffect` (VFX Graph) components are found and activated via `vfx.Play()` but are never sampled into kinematic data.
- The `Vfxgraphcontroller.cs` script also simply calls `PlayAllVFX()` / `StopAllVFX()` — no kinematic extraction.
- **Effect**: Any VFX Graph–based effect enters the database with an empty or near-zero kinematic representation. Its behavior is invisible to the retrieval system.

### 1.2 Duration capped at 2 seconds
- `SamplingSettings.maxDuration = 2f` (VFXCore.cs line 16).
- All kinematic captures are truncated to ≤2 seconds regardless of actual effect length.
- Effects with 5–10 second loops have their trails compressed to this window, losing late-cycle behavior.

### 1.3 Shape classification is only 3 types
- `ClassifyShape()` and `BuildFallbackShapeFromTrail()` classify shape as `"circle"`, `"sphere"`, or `"cylinder"` using a single h/r aspect ratio threshold:
  - h/r < 0.3 → `"circle"`
  - h/r > 1.5 → `"cylinder"`
  - else → `"sphere"`
- Actual VFX shapes (cones, toruses, mesh-based, fan shapes, disk vs. ring) all collapse into these 3 buckets.
- Engine.py shape distance is binary: 0 if match, 0.5 if not. So shape contributes weakly and is coarse.

### 1.4 PCA axis is a simplified 10-step power iteration
- `ComputePCA()` (VFXCore.cs line 481) runs 10 power-iteration steps with `Vector3.up` as initialization.
- This can converge to wrong axis for effects with symmetry around non-Y axes, or fail to distinguish a cone from a sphere.

### 1.5 Color = only unweighted average per snapshot
- `ComputeAverageColor()` averages all particle start colors uniformly.
- No size-weighted or brightness-weighted averaging. Large dim particles and small bright particles have equal weight.
- `convert_be.py` stores full HSV (h, s, v, a) in colorTrail, but `engine.py` only reads `h`. Saturation and value are discarded entirely in distance computation.

### 1.6 Frame capture is 8 fixed-angle views, not semantically selected
- `VFXCore.CaptureSingleFrame()` positions camera at `(sin(angle) * dist, height, -cos(angle) * dist)` for `viewIndex` in 0..viewCount.
- Frames are taken during a single rendering pass, not at multiple time points (that happens in `VFXSceneManager.CaptureImages()`).
- Only up to 4 frames are passed to the vision LLM (`--max-frames 4` default). The rest are discarded.

---

## 2. Search BE — Stage 2 Conversion (convert_be.py)

### 2.1 Semantic embedding is hashed text, not a real semantic vector
- `_hashed_embedding(text, dim=1536)`: tokenizes text with `re.findall(r"[a-z0-9_]+", ...)`, SHA-256 hashes each token, scatters `±1` into a 1536-dim vector, then L2-normalizes.
- This is a deterministic bag-of-words projection. It preserves token identity, not meaning.
- "crimson explosion" and "red blast" share zero tokens → cosine similarity ≈ 0 even though they are semantically near-identical.
- "green hit effect" and "green impact vfx" share "green" but differ otherwise → low similarity despite high conceptual overlap.

### 2.2 Five effects rely on fallback semantic descriptions
- Effects with no matching frame folder (or zero frames found) get the fallback: `f"VFX {effect_name} captured from gameplay-like frames."` (convert_be.py line 559).
- Their hashed embeddings are derived from this near-identical template string, making them all semantically equidistant from any query.
- The benchmark shows 22/22 representation files populated, but 5/22 use fallback descriptions.

### 2.3 JSON corruption repair is partially lossy
- `_sanitize_stage1_json_text()` repairs NaN, Infinity, trailing commas, and the `"0.0,e"` corruption pattern seen in some Unity outputs.
- As a last resort, the embedding array is stripped entirely (`"embedding": []`) and the effect is still included.
- Effects with stripped embeddings fall back to hashed semantic vectors silently.

### 2.4 Component weight = averageParticleCount, which inflates dense particle systems
- Weight is set to `averageParticleCount` when available. Very dense particle bursts dominate the kinematic representation even if visually small.
- Rare multi-component effects with one main body and small accent emitters may over-weight the accent.

---

## 3. Search BE — Retrieval (engine.py)

### 3.1 Semantic channel measures token overlap, not meaning
- At query time: `_hashed_embedding(query_text)` uses the same hash function on the raw query string.
- At database side: each effect has `_hashed_embedding(llm_description)`.
- So semantic similarity = cosine(hash(query), hash(llm_description)) = essentially a text token co-occurrence score.
- If the LLM uses consistent vocabulary (e.g., always "fire" not "flame"), and the user also types "fire", this works. If the user types "flame" and the LLM wrote "fire", there is no semantic bridge.
- This explains why wS=1.0 performs best: the LLM descriptions tend to use canonical effect vocabulary that overlaps with plain query words.

### 3.2 Kinematic formula weights are fixed and not calibrated
```
D_k = 0.20 * dur_dist + 0.45 * comp_term + 0.35 * tag_dist
comp_term = 0.85 * avg_comp_dist + 0.15 * count_penalty
comp_dist = 0.5 * trail_dist + 0.3 * color_dist + 0.2 * shape_dist
```
- Sub-weights (0.20/0.45/0.35, 0.5/0.3/0.2) are hand-tuned, not learned.
- The tag sub-weight (0.35) is very high for a signal derived from keyword matching.
- Trail sub-weight (0.5 × 0.45 = 0.225 effective) is the primary spatial signal but uses L2-mean of 8 delta steps, which averages out directional variety.

### 3.3 Color uses only hue, discarding saturation and value
- `c_dist = np.mean(np.minimum(np.abs(h1 - h2), 1.0 - np.abs(h1 - h2)))` (engine.py line 654).
- A glowing white explosion (h≈0, v≈1) and a deep dark red ember (h≈0, v≈0.1) are hue-distance 0 (identical color).
- Saturation and value are stored in convert_be.py's `_normalize_color_trail()` output but never read.

### 3.4 Tag-based distance is Jaccard over flat token set
- Both category labels (`"fire"`) and category:value pairs (`"element:fire"`) are included in the flat set.
- This double-counts category information: if both query and target have `element:fire`, it contributes twice.
- Missing tags default to `["generic"]` type + `["medium"]` speed, so all under-tagged effects look similar to each other.

### 3.5 Brute-force O(n) ranking, no indexing
- `results.sort(key=lambda x: x['distance'])` over all effects.
- At 22 effects: trivially fast. At 2,000 effects: still manageable. At 50,000 effects: problematic.

### 3.6 LLM translation dominates latency
- From benchmark timing: translate = 45.98s, search = 0.0075s.
- Translation accounts for 99.98% of total query time.
- No caching layer: same or similar query issued twice runs two full LLM calls.
- Two providers: Ollama (local, potentially slow/offline) and Google AI Studio (network-dependent).

---

## 4. Benchmark Design

### 4.1 Ground truth is a single "target" effect per query
- Each query specifies one target effect ID. Metrics (Hit@1, Hit@3, MRR@5) measure whether that ID appears at the right rank.
- This doesn't capture near-misses or cases where a different effect would be creatively acceptable.

### 4.2 Repeat runs (10 or 20) use the same LLM translation each time due to caching behavior
- benchmark_plus.py runs multiple repeats. If the LLM returns different K outputs across repeats, score variance is real. If results are deterministic, repeats don't add information.

### 4.3 Weight-pair sweep covers only 5 values
- Tested: (1.0,0.0), (0.7,0.3), (0.5,0.5), (0.3,0.7), (0.0,1.0)
- Resolution is coarse. Optimal weight may lie between tested points.

---

## 5. Summary of Key Gaps to Address in Future Work

| Gap | Severity | Effort |
|-----|----------|--------|
| Hashed embedding → no real semantic similarity | High | High (needs embedding API or local model) |
| VFX Graph not sampled | High | Medium (requires VisualEffect API) |
| Duration capped at 2s | Medium | Low (increase maxDuration) |
| Color = hue only | Medium | Low (use saturation/value already stored) |
| Shape = 3-class coarse | Medium | Medium (richer descriptors) |
| 5 fallback semantic descriptions | Medium | Medium (improve frame coverage) |
| No query caching | Medium | Low (add LRU cache keyed on query text) |
| Tag sub-weight 35% but heuristic quality | Medium | Medium (learn weights or improve tags) |
| Brute-force search | Low | Medium (FAISS/ANN) |
| No artist-facing evaluation | High | High (user study required) |
