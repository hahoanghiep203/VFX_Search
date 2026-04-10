# Workflow: Unity VFX → Structured Representation (Python)

## Architecture Overview

```
Unity Project (.prefab assets)
         │
         │  [Step 1] Unity C# Editor Script
         ▼
Simulation Data Export (JSON files)
  - particle positions over time
  - colors, sizes, lifetimes
  - metadata (name, description)
  - rendered frames (PNG sequence)
         │
         │  [Step 2] Python Ingestion
         ▼
Raw Particle Data (numpy arrays)
         │
    ┌────┴──────────────────────┐
    │                           │
    ▼                           ▼
[Step 3] Kinematic Pipeline    [Step 4] Semantic Pipeline
  - symmetry axis detection     - text label cleaning
  - shape classification        - GPT-4o-mini standardize
  - spherical coordinate conv.  - sentence-transformer embed
  - trail delta calculation     
  - duration measurement        
    │                           │
    ▼                           ▼
  K = {shape, trail, duration}  S = [384-dim float vector]
    │                           │
    └───────────┬───────────────┘
                ▼
          R = (S, K)
         stored in DB
         (JSON + numpy)
```

---

## Step 1: Unity C# Export Script

Create this as `Assets/Editor/ParticleExporter.cs` in your Unity project.

### 1.1 — What the Script Does

- Iterates over all particle effect `.prefab` files in a target folder
- Instantiates each prefab in a temporary scene
- **Plays the simulation** for its full duration
- Samples all active particles at **N=8 equally-spaced time steps**
- Records: `position (x,y,z)`, `size`, `color (r,g,b,a)`, `velocity`, `remaining lifetime`
- Exports as a JSON file per prefab
- Renders a PNG frame at each time step for the V (visual) component

### 1.2 — Script Structure

```csharp
// Assets/Editor/ParticleExporter.cs
using UnityEngine;
using UnityEditor;
using System.Collections.Generic;
using System.IO;
using Newtonsoft.Json;  // or use Unity's JsonUtility

public class ParticleExporter : EditorWindow
{
    // ── Config ─────────────────────────────────────────────────
    public string prefabFolder   = "Assets/Effects";
    public string outputFolder   = "ExportedData";
    public int    timeSteps      = 8;       // N — number of samples
    public int    maxParticles   = 2000;    // buffer size
    public float  simTimeScale   = 1.0f;

    // ── Data Structures ────────────────────────────────────────
    [System.Serializable]
    public class ParticleSnapshot
    {
        public float  time;
        public List<float[]> positions;    // [[x,y,z], ...]
        public List<float[]> velocities;   // [[vx,vy,vz], ...]
        public List<float[]> colors;       // [[r,g,b,a], ...]
        public List<float>   sizes;
        public List<float>   lifetimeRemaining;
        public int           count;
    }

    [System.Serializable]
    public class EffectExportData
    {
        public string               prefabName;
        public string               prefabPath;
        public string               artworkName;   // parent folder = artwork
        public float                totalDuration;
        public List<ParticleSnapshot> snapshots;   // one per time step
        public List<string>         framePaths;    // PNG paths
    }

    // ── Main Export Loop ───────────────────────────────────────
    [MenuItem("Tools/Export Particle Effects")]
    public static void ExportAll()
    {
        string[] guids = AssetDatabase.FindAssets("t:Prefab", 
                             new[] { "Assets/Effects" });

        foreach (string guid in guids)
        {
            string path   = AssetDatabase.GUIDToAssetPath(guid);
            GameObject go = AssetDatabase.LoadAssetAtPath<GameObject>(path);

            if (go.GetComponentInChildren<ParticleSystem>() == null)
                continue;   // skip non-particle prefabs

            ExportPrefab(path, go);
        }

        AssetDatabase.Refresh();
        Debug.Log("Export complete.");
    }

    static void ExportPrefab(string prefabPath, GameObject prefabAsset)
    {
        // 1. Instantiate in scene
        GameObject instance = (GameObject)PrefabUtility
                                .InstantiatePrefab(prefabAsset);
        instance.transform.position = Vector3.zero;

        // 2. Get all particle systems (effect may have multiple)
        ParticleSystem[] systems = instance
                                   .GetComponentsInChildren<ParticleSystem>();

        // 3. Calculate total duration (max of all systems)
        float totalDuration = 0f;
        foreach (var ps in systems)
        {
            float d = ps.main.duration + ps.main.startLifetime.constant;
            totalDuration = Mathf.Max(totalDuration, d);
        }
        totalDuration = Mathf.Min(totalDuration, 10f);  // cap at 10s

        // 4. Simulate and sample at N time steps
        var data = new EffectExportData
        {
            prefabName    = prefabAsset.name,
            prefabPath    = prefabPath,
            artworkName   = Path.GetFileName(Path.GetDirectoryName(prefabPath)),
            totalDuration = totalDuration,
            snapshots     = new List<ParticleSnapshot>(),
            framePaths    = new List<string>()
        };

        float[] sampleTimes = GetSampleTimes(totalDuration, 8);

        foreach (float t in sampleTimes)
        {
            // Simulate forward to time t
            foreach (var ps in systems)
            {
                ps.Simulate(t, true, true);
            }

            // Collect all particles across all sub-systems
            var snapshot = new ParticleSnapshot { time = t };
            snapshot.positions  = new List<float[]>();
            snapshot.velocities = new List<float[]>();
            snapshot.colors     = new List<float[]>();
            snapshot.sizes      = new List<float>();

            UnityEngine.ParticleSystem.Particle[] buffer =
                new UnityEngine.ParticleSystem.Particle[2000];

            foreach (var ps in systems)
            {
                int count = ps.GetParticles(buffer);
                for (int i = 0; i < count; i++)
                {
                    var p = buffer[i];
                    snapshot.positions.Add(new float[]
                        { p.position.x, p.position.y, p.position.z });
                    snapshot.velocities.Add(new float[]
                        { p.velocity.x, p.velocity.y, p.velocity.z });
                    snapshot.colors.Add(new float[]
                        { p.GetCurrentColor(ps).r,
                          p.GetCurrentColor(ps).g,
                          p.GetCurrentColor(ps).b,
                          p.GetCurrentColor(ps).a });
                    snapshot.sizes.Add(p.GetCurrentSize(ps));
                }
                snapshot.count += count;
            }

            data.snapshots.Add(snapshot);

            // Capture PNG frame (optional, for V component)
            // string framePath = CaptureFrame(prefabAsset.name, t);
            // data.framePaths.Add(framePath);
        }

        // 5. Write JSON
        string outPath = Path.Combine("ExportedData",
                                      prefabAsset.name + ".json");
        File.WriteAllText(outPath,
                          JsonConvert.SerializeObject(data, 
                          Formatting.Indented));

        // 6. Clean up
        Object.DestroyImmediate(instance);
    }

    static float[] GetSampleTimes(float duration, int N)
    {
        // Sample mid-points of equal intervals so t=0 and t=duration
        // are avoided (particles may not exist yet/anymore)
        float[] times = new float[N];
        float   step  = duration / N;
        for (int i = 0; i < N; i++)
            times[i] = step * (i + 0.5f);
        return times;
    }
}
```

### 1.3 — Output JSON Format (one file per prefab)

```json
{
  "prefabName": "Fire_Burst_01",
  "prefabPath": "Assets/Effects/Explosions/Fire_Burst_01.prefab",
  "artworkName": "Explosions",
  "totalDuration": 2.5,
  "snapshots": [
    {
      "time": 0.15,
      "count": 312,
      "positions":  [[-0.1, 0.3, 0.05], [0.2, 0.8, -0.1], ...],
      "velocities": [[0.0, 1.2, 0.0],   [0.1, 0.9, -0.05], ...],
      "colors":     [[1.0, 0.4, 0.0, 1.0], ...],
      "sizes":      [0.12, 0.08, ...]
    },
    ... (8 snapshots total)
  ],
  "framePaths": ["frames/Fire_Burst_01_t0.png", ...]
}
```

---

## Step 2: Python Ingestion

```
ExportedData/
  Fire_Burst_01.json
  Fire_Burst_01_t0.png
  ...
  Ice_Ring_03.json
  ...
metadata.csv          ← effect name, artwork name, text description
```

### 2.1 — Load raw data

```python
# pipeline/ingestion.py
import json
import numpy as np
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class RawSnapshot:
    time:      float
    positions: np.ndarray   # shape (N_particles, 3)
    velocities:np.ndarray   # shape (N_particles, 3)
    colors:    np.ndarray   # shape (N_particles, 4)  RGBA
    sizes:     np.ndarray   # shape (N_particles,)

@dataclass
class RawEffectData:
    name:          str
    artwork_name:  str
    duration:      float
    snapshots:     List[RawSnapshot]
    frame_paths:   List[str]
    text_label:    str = ""     # filled in from metadata.csv

def load_effect(json_path: Path, metadata: dict) -> RawEffectData:
    with open(json_path) as f:
        raw = json.load(f)

    snapshots = []
    for snap in raw["snapshots"]:
        if snap["count"] == 0:
            # Empty snapshot — create a zero placeholder
            snapshots.append(RawSnapshot(
                time=snap["time"],
                positions=np.zeros((1, 3)),
                velocities=np.zeros((1, 3)),
                colors=np.zeros((1, 4)),
                sizes=np.zeros(1)
            ))
            continue

        snapshots.append(RawSnapshot(
            time       = snap["time"],
            positions  = np.array(snap["positions"],  dtype=np.float32),
            velocities = np.array(snap["velocities"], dtype=np.float32),
            colors     = np.array(snap["colors"],     dtype=np.float32),
            sizes      = np.array(snap["sizes"],      dtype=np.float32),
        ))

    return RawEffectData(
        name         = raw["prefabName"],
        artwork_name = raw["artworkName"],
        duration     = raw["totalDuration"],
        snapshots    = snapshots,
        frame_paths  = raw.get("framePaths", []),
        text_label   = metadata.get(raw["prefabName"], ""),
    )
```

---

## Step 3: Kinematic Pipeline (Raw Data → K)

### 3.1 — Overview of K extraction steps

```
Raw positions at 8 time steps
         │
    [3.2] Find symmetry axis
         │
    [3.3] Classify emission shape
         │
    [3.4] Convert to spherical coords (aligned to symmetry axis)
         │
    [3.5] Compute mean Δ(r, θ, φ) per time step
         │
    K = { shape, trail[8×3], duration }
```

### 3.2 — Find Symmetry Axis

```python
# pipeline/kinematic.py
import numpy as np
from sklearn.decomposition import PCA

def find_symmetry_axis(snapshots: list) -> np.ndarray:
    """
    Returns a unit vector representing the dominant axis of symmetry.
    Strategy: PCA on ALL particle positions across all snapshots.
    The axis of least variance = the symmetry axis.
    (Most particle effects are symmetric AROUND the emitter axis,
     so particles spread PERPENDICULAR to it.)
    """
    all_positions = np.vstack([s.positions for s in snapshots
                                if len(s.positions) > 1])

    # Center at origin
    centroid = all_positions.mean(axis=0)
    centered = all_positions - centroid

    pca = PCA(n_components=3)
    pca.fit(centered)

    # The axis of LEAST variance = symmetry (polar) axis
    # PCA components are sorted descending by variance
    # → last component = least variance = symmetry axis
    symmetry_axis = pca.components_[-1]

    return symmetry_axis / np.linalg.norm(symmetry_axis)


def find_origin(snapshots: list) -> np.ndarray:
    """
    Estimate the emission origin = centroid of t=0 (first snapshot)
    or global centroid if first snapshot is empty.
    """
    first = snapshots[0]
    if len(first.positions) > 0:
        return first.positions.mean(axis=0)
    # fallback: global centroid
    all_pos = np.vstack([s.positions for s in snapshots])
    return all_pos.mean(axis=0)
```

### 3.3 — Classify Emission Shape

```python
def classify_emission_shape(snapshot: RawSnapshot,
                             origin: np.ndarray,
                             axis: np.ndarray) -> dict:
    """
    Classify the emission region as circle / cylinder / sphere.
    Uses the positions at the FIRST time step (closest to emission).

    Returns:
        {
          "type": "circle" | "cylinder" | "sphere",
          "r":    float,   # outer radius
          "h":    float    # height (cylinder only)
        }
    """
    positions = snapshot.positions  # (N, 3)
    if len(positions) < 4:
        return {"type": "circle", "r": 0.1, "h": 0.0}

    # Project positions along axis (axial component)
    # and perpendicular to axis (radial component)
    rel = positions - origin          # (N, 3)
    axial  = rel.dot(axis)            # (N,)   — height
    radial = np.linalg.norm(
        rel - np.outer(axial, axis),
        axis=1
    )                                 # (N,)   — horizontal dist from axis

    r = np.percentile(radial, 90)     # outer radius (90th percentile)
    h = np.percentile(axial,  90) - np.percentile(axial, 10)  # height range

    # Classify based on ratios
    point_threshold    = 0.1
    flat_ratio         = h / (r + 1e-6)

    if r < point_threshold:
        # treat as very small circle
        return {"type": "circle", "r": float(r), "h": 0.0}
    elif flat_ratio < 0.3:
        # mostly flat → circle
        return {"type": "circle", "r": float(r), "h": 0.0}
    elif flat_ratio > 1.5:
        # tall and narrow → cylinder
        return {"type": "cylinder", "r": float(r), "h": float(h)}
    else:
        # balanced → sphere
        return {"type": "sphere", "r": float(r), "h": 0.0}
```

### 3.4 — Convert to Spherical Coordinates

```python
def cartesian_to_spherical(positions: np.ndarray,
                            origin: np.ndarray,
                            axis: np.ndarray) -> np.ndarray:
    """
    Convert particle positions to spherical coordinates
    aligned with the symmetry axis as the polar axis.

    Returns array of shape (N, 3): columns = [r, theta, phi]
      r     = distance from origin
      theta = polar angle from axis (0 = along axis)
      phi   = azimuthal angle (rotation around axis)
    """
    # Build orthonormal basis: axis is polar (z-like)
    # Pick an arbitrary perpendicular for x-like
    arb = np.array([1, 0, 0]) if abs(axis[0]) < 0.9 else np.array([0, 1, 0])
    x_basis = np.cross(axis, arb)
    x_basis /= np.linalg.norm(x_basis)
    y_basis = np.cross(axis, x_basis)

    rel = positions - origin   # (N, 3)

    # Project onto basis
    z = rel.dot(axis)           # axial (polar)
    x = rel.dot(x_basis)        # horizontal 1
    y = rel.dot(y_basis)        # horizontal 2

    r     = np.sqrt(x**2 + y**2 + z**2) + 1e-9
    theta = np.arccos(np.clip(z / r, -1, 1))   # polar angle [0, π]
    phi   = np.arctan2(y, x)                    # azimuth [-π, π]

    return np.stack([r, theta, phi], axis=1)    # (N, 3)
```

### 3.5 — Build Trail (8-Step Delta Matrix)

```python
def build_trail(snapshots: list,
                origin: np.ndarray,
                axis: np.ndarray) -> np.ndarray:
    """
    Compute the mean change in spherical coordinates per time step.
    Returns trail array of shape (N_steps, 3): [Δr, Δθ, Δφ] per step.
    """
    N = len(snapshots)
    step_means = []   # mean (r, θ, φ) per snapshot

    for snap in snapshots:
        if len(snap.positions) == 0:
            step_means.append(np.array([0., 0., 0.]))
            continue

        sph = cartesian_to_spherical(snap.positions, origin, axis)
        # Use boundary particles (top 20% by r distance) to represent
        # the shape boundary — avoids interior clutter
        r_vals  = sph[:, 0]
        thresh  = np.percentile(r_vals, 80)
        boundary = sph[r_vals >= thresh]

        mean_r     = boundary[:, 0].mean()
        mean_theta = boundary[:, 1].mean()
        mean_phi   = boundary[:, 2].mean()
        step_means.append(np.array([mean_r, mean_theta, mean_phi]))

    step_means = np.array(step_means)   # (N, 3)

    # Trail = deltas between consecutive steps
    trail = np.diff(step_means, axis=0) # (N-1, 3)

    # Pad back to N steps (prepend zeros for the first step)
    trail = np.vstack([np.zeros((1, 3)), trail])  # (N, 3)

    return trail.astype(np.float32)
```

### 3.6 — Full Kinematic Extraction

```python
def extract_kinematic(raw: "RawEffectData") -> dict:
    """
    Full K extraction pipeline.
    Returns K as a dict matching the structured representation.
    """
    snapshots = raw.snapshots

    # Find symmetry axis and emission origin
    axis   = find_symmetry_axis(snapshots)
    origin = find_origin(snapshots)

    # Classify emission shape from first snapshot
    shape  = classify_emission_shape(snapshots[0], origin, axis)

    # Build 8-step trail
    trail  = build_trail(snapshots, origin, axis)

    return {
        "shape":    shape,                    # {type, r, h}
        "trail":    trail.tolist(),           # (8, 3) list
        "duration": float(raw.duration),
        # extra metadata for debugging / visual component
        "_origin":  origin.tolist(),
        "_axis":    axis.tolist(),
    }
```

---

## Step 4: Semantic Pipeline (Text → S)

### 4.1 — Text standardization with LLM

```python
# pipeline/semantic.py
from openai import OpenAI
from sentence_transformers import SentenceTransformer

client = OpenAI()  # uses OPENAI_API_KEY env var

STANDARDIZE_PROMPT = """
You are a particle effect description standardizer.
Given a raw name or description of a game particle effect,
write a concise, standardized description (1-2 sentences) covering:
- Visual appearance (color, texture, glow)
- Motion behavior (direction, speed, spread)
- Likely game context (buff, explosion, aura, hit, etc.)

Raw input: {raw_text}
Output only the standardized description, nothing else.
"""

def standardize_text(raw_text: str) -> str:
    if not raw_text or raw_text.strip() == "":
        return "particle effect"

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{
            "role": "user",
            "content": STANDARDIZE_PROMPT.format(raw_text=raw_text)
        }],
        max_tokens=100,
        temperature=0.2,
    )
    return response.choices[0].message.content.strip()


# Load once, reuse
_embed_model = None

def get_embed_model():
    global _embed_model
    if _embed_model is None:
        _embed_model = SentenceTransformer("all-MiniLM-L6-v2")
    return _embed_model


def extract_semantic(name: str, 
                     label: str, 
                     artwork_name: str) -> dict:
    """
    Build semantic component S from text metadata.
    Returns dict with embedding and standardized description.
    """
    # Combine available text
    raw_text = f"{name}. {label}. Artwork: {artwork_name}".strip(" .")

    # LLM standardization
    std_text = standardize_text(raw_text)

    # Embed
    model     = get_embed_model()
    embedding = model.encode(std_text, normalize_embeddings=True)

    return {
        "description": std_text,
        "embedding":   embedding.tolist(),   # 384-dim float list
        "_raw_text":   raw_text,
    }
```

### 4.2 — (Optional) Visual Component V via CLIP

```python
# pipeline/visual.py  — only if rendering frames are available
import torch
from PIL import Image
from transformers import CLIPProcessor, CLIPModel

_clip_model     = None
_clip_processor = None

def get_clip():
    global _clip_model, _clip_processor
    if _clip_model is None:
        _clip_model     = CLIPModel.from_pretrained("openai/clip-vit-base-patch32")
        _clip_processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
    return _clip_model, _clip_processor


def extract_visual(frame_paths: list) -> dict:
    """
    Extract visual embedding V by CLIP-encoding rendered frames
    and averaging across time steps.
    """
    if not frame_paths:
        return {"embedding": None}

    model, processor = get_clip()
    embeddings = []

    for path in frame_paths:
        try:
            img    = Image.open(path).convert("RGB")
            inputs = processor(images=img, return_tensors="pt")
            with torch.no_grad():
                feats = model.get_image_features(**inputs)
                feats = feats / feats.norm(dim=-1, keepdim=True)
            embeddings.append(feats.squeeze().numpy())
        except Exception:
            continue

    if not embeddings:
        return {"embedding": None}

    mean_embedding = np.mean(embeddings, axis=0)
    mean_embedding /= np.linalg.norm(mean_embedding)

    return {"embedding": mean_embedding.tolist()}   # 512-dim
```

---

## Step 5: Assemble Full Representation R = (S, K, V)

```python
# pipeline/representation.py
import json
import numpy as np
from pathlib import Path
from ingestion import load_effect
from kinematic import extract_kinematic
from semantic  import extract_semantic
from visual    import extract_visual


def build_representation(json_path: Path,
                         metadata: dict,
                         save_path: Path) -> dict:
    """
    Full pipeline: raw JSON → R = (S, K, V)
    """
    # Load raw data
    raw = load_effect(json_path, metadata)

    # Extract components
    K = extract_kinematic(raw)
    S = extract_semantic(raw.name, raw.text_label, raw.artwork_name)
    V = extract_visual(raw.frame_paths)

    # Assemble R
    R = {
        "id":           raw.name,
        "artwork":      raw.artwork_name,
        "S":            S,
        "K":            K,
        "V":            V,
        "_source_json": str(json_path),
    }

    # Save
    save_path.parent.mkdir(parents=True, exist_ok=True)
    with open(save_path, "w") as f:
        json.dump(R, f, indent=2)

    return R


def build_all(export_dir: Path,
              output_dir: Path,
              metadata_csv: Path):
    """
    Process all exported JSON files into structured representations.
    """
    import csv

    # Load metadata (effect name → text description)
    metadata = {}
    if metadata_csv.exists():
        with open(metadata_csv) as f:
            for row in csv.DictReader(f):
                metadata[row["name"]] = row.get("description", "")

    json_files = list(export_dir.glob("*.json"))
    print(f"Processing {len(json_files)} effects...")

    representations = []
    for jp in json_files:
        try:
            save_path = output_dir / (jp.stem + "_repr.json")
            R = build_representation(jp, metadata, save_path)
            representations.append(R)
            print(f"  ✓ {jp.stem}")
        except Exception as e:
            print(f"  ✗ {jp.stem}: {e}")

    print(f"\nDone. {len(representations)} representations built.")
    return representations


if __name__ == "__main__":
    build_all(
        export_dir   = Path("ExportedData"),
        output_dir   = Path("Representations"),
        metadata_csv = Path("metadata.csv"),
    )
```

---

## Step 6: Distance Metric & Search

```python
# pipeline/search.py
import numpy as np
import json
from pathlib import Path
from scipy.spatial.distance import cdist


def hausdorff_distance(shape_a: dict,
                       trail_a: np.ndarray,
                       shape_b: dict,
                       trail_b: np.ndarray,
                       t_idx: int) -> float:
    """
    Compute shape distance at a single time step using Hausdorff distance.
    Approximated by comparing sets of boundary sample points.
    """
    def shape_boundary_points(shape, trail, t):
        """Sample points on the shape boundary after t trail steps."""
        r = shape["r"]
        s = shape["type"]
        # Apply cumulative trail transformations up to step t
        delta_r     = sum(trail[i][0] for i in range(t+1))
        delta_theta = sum(trail[i][1] for i in range(t+1))
        delta_phi   = sum(trail[i][2] for i in range(t+1))

        # Sample 16 azimuthal points on the boundary
        angles   = np.linspace(0, 2*np.pi, 16, endpoint=False)
        r_eff    = max(r + delta_r, 1e-3)
        height   = r_eff * np.cos(np.pi/2 + delta_theta)
        radial   = r_eff * np.sin(np.pi/2 + delta_theta)

        points = np.stack([
            radial * np.cos(angles + delta_phi),
            radial * np.sin(angles + delta_phi),
            np.full(16, height)
        ], axis=1)

        return points

    pts_a = shape_boundary_points(shape_a, trail_a, t_idx)
    pts_b = shape_boundary_points(shape_b, trail_b, t_idx)

    dists = cdist(pts_a, pts_b)
    h = max(dists.min(axis=1).max(), dists.min(axis=0).max())
    return float(h)


def kinematic_distance(K_c: dict, K_i: dict,
                       lambda_rot: float = 0.3,
                       alpha: float = 0.5) -> float:
    """
    Compute kinematic distance between two K representations.
    """
    trail_c = np.array(K_c["trail"])   # (8, 3)
    trail_i = np.array(K_i["trail"])
    N = len(trail_c)

    total_trail_dist = 0.0
    for t in range(N):
        h = hausdorff_distance(K_c["shape"], trail_c,
                               K_i["shape"], trail_i, t)
        rot_penalty = lambda_rot * abs(trail_c[t][2] - trail_i[t][2])
        total_trail_dist += (h + rot_penalty)

    # Duration factor (non-linear)
    d_c = K_c["duration"]
    d_i = K_i["duration"]
    dur_factor = 1 - np.exp(-alpha * abs(d_c - d_i) / (d_c + 1e-6))

    return total_trail_dist + dur_factor


def semantic_distance(S_c: dict, S_i: dict) -> float:
    """Cosine distance (1 - cosine similarity) between embeddings."""
    e_c = np.array(S_c["embedding"])
    e_i = np.array(S_i["embedding"])
    cos_sim = np.dot(e_c, e_i) / (np.linalg.norm(e_c) * np.linalg.norm(e_i) + 1e-9)
    return float(1.0 - cos_sim)


def search(query_R: dict,
           database: list,
           w_s: float = 0.5,
           w_k: float = 0.5,
           top_k: int = 4) -> list:
    """
    Search the database for the top-K most similar effects.

    Args:
        query_R:  structured representation of the user's query
        database: list of all effect representations
        w_s:      weight for semantic distance
        w_k:      weight for kinematic distance
        top_k:    number of results to return
    """
    results = []
    for effect in database:
        d_s = semantic_distance(query_R["S"], effect["S"])
        d_k = kinematic_distance(query_R["K"], effect["K"])
        d_total = w_s * d_s + w_k * d_k

        results.append({
            "id":       effect["id"],
            "distance": d_total,
            "d_s":      d_s,
            "d_k":      d_k,
        })

    results.sort(key=lambda x: x["distance"])
    return results[:top_k]
```

---

## Step 7: Project File Layout

```
VFXSearch/
│
├── unity_project/
│   └── Assets/
│       ├── Effects/              ← your .prefab files
│       └── Editor/
│           └── ParticleExporter.cs   ← Step 1 script
│
├── ExportedData/                 ← JSON + PNG output from Unity
│   ├── Fire_Burst_01.json
│   ├── Fire_Burst_01_t0.png
│   └── ...
│
├── metadata.csv                  ← effect name, text description
│
├── pipeline/
│   ├── ingestion.py              ← Step 2
│   ├── kinematic.py              ← Step 3
│   ├── semantic.py               ← Step 4
│   ├── visual.py                 ← Step 4 (V component)
│   ├── representation.py         ← Step 5 (main assembler)
│   └── search.py                 ← Step 6
│
├── Representations/              ← Output R=(S,K,V) JSON files
│   ├── Fire_Burst_01_repr.json
│   └── ...
│
├── requirements.txt
└── run_pipeline.py               ← entry point
```

### requirements.txt

```
numpy
scikit-learn
sentence-transformers
openai
torch
transformers
pillow
scipy
tqdm
```

---

## Step 8: Run the Full Pipeline

```python
# run_pipeline.py
from pathlib import Path
from pipeline.representation import build_all

build_all(
    export_dir   = Path("ExportedData"),
    output_dir   = Path("Representations"),
    metadata_csv = Path("metadata.csv"),
)
```

```bash
# In Unity: Tools > Export Particle Effects  (runs Step 1)
# Then in Python:
python run_pipeline.py
```

---

## Common Issues & Solutions

| Issue | Cause | Fix |
|---|---|---|
| `GetParticles()` returns 0 | Particle system not simulated yet | Call `ps.Simulate(t, true, true)` before sampling |
| Symmetry axis is wrong | Effect not centered at origin | Always instantiate at `Vector3.zero` in the C# script |
| Shape classified as wrong type | Too few particles at t=0 | Use 90th-percentile radius; fall back to `circle` if `count < 4` |
| Trail values are huge | Particles move far from origin | Normalize trail by `r` of the shape |
| GPT-4o-mini hallucinating descriptions | Vague prefab name | Include artwork folder name in the prompt as context |
| CLIP embedding is None | No frame PNGs captured | Ensure `CaptureFrame()` is called in C# export script |

---

*Workflow designed for KinemaFX-style R=(S,K) + V extension — April 2026*
