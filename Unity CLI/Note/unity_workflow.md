# Unity Workflow: VFX → Structured Representation R = (S, K)

> Complete guide to extracting structured representations from Unity particle effects,
> entirely within the Unity Editor using C# scripts.

---

## High-Level Architecture

```
Unity Project
│
├── Assets/Effects/              ← Your VFX .prefab files
│   ├── Explosions/
│   │   ├── Fire_Burst_01.prefab
│   │   └── Shockwave_02.prefab
│   ├── Auras/
│   │   ├── Ice_Ring_03.prefab
│   │   └── Magic_Glow_01.prefab
│   └── ...
│
├── Assets/Editor/               ← Editor-only scripts (don't ship with game)
│   ├── VFXPipeline/
│   │   ├── ParticleSimulator.cs        ← Phase 1: Simulate & sample
│   │   ├── FrameCapturer.cs            ← Phase 2: Render PNG frames
│   │   ├── KinematicExtractor.cs       ← Phase 3: Compute K
│   │   ├── SemanticClient.cs           ← Phase 4: Call API for S
│   │   ├── RepresentationBuilder.cs    ← Phase 5: Assemble R
│   │   └── VFXPipelineWindow.cs        ← EditorWindow UI
│   └── ...
│
└── VFXData/                     ← Output (outside Assets, not imported)
    ├── RawSnapshots/            ← intermediate particle data
    ├── Frames/                  ← rendered PNG frames
    ├── Representations/         ← final R = (S, K) JSON files
    └── database.json            ← all representations in one file
```

---

## Phase 0: Prerequisites & Project Setup

### 0.1 — Required Unity Setup

| Requirement | Version | Why |
|---|---|---|
| Unity Editor | 2021.3+ (LTS) or 2022.3+ | `ParticleSystem.Simulate()` API, Shuriken |
| Render Pipeline | URP or Built-in | For frame capture (camera rendering) |
| Newtonsoft JSON | via Package Manager | Better JSON than `JsonUtility` (supports float[] etc.) |

### 0.2 — Install Newtonsoft JSON

```
Unity Editor → Window → Package Manager
  → + → Add package by name
  → com.unity.nuget.newtonsoft-json
  → Install
```

### 0.3 — Organize Your VFX Assets

**Required folder structure:**

```
Assets/Effects/
  ├── ArtworkName_01/             ← each subfolder = one "artwork"
  │   ├── Effect_A.prefab         ← individual particle effects
  │   ├── Effect_B.prefab
  │   └── Effect_C.prefab
  ├── ArtworkName_02/
  │   └── ...
  └── ...
```

Each prefab must contain at least one `ParticleSystem` component (including children).

> **If your assets are flat (no subfolders):** The script will use the filename itself as the artwork name. The subfolder convention is optional but gives richer semantic metadata.

---

## Phase 1: Simulate & Sample Particles

### What This Phase Does

```
.prefab → Instantiate → ps.Simulate(t) → ps.GetParticles(buffer) → raw data
```

For each prefab:
1. Instantiate it at world origin `(0, 0, 0)`
2. Get ALL `ParticleSystem` components (including children/sub-emitters)
3. Calculate the total duration
4. At each of N=8 time steps, simulate forward and read every active particle
5. Store `position`, `velocity`, `color`, `size` per particle per time step

### Why Simulate Instead of Play

`ps.Simulate(t, withChildren: true, restart: true)` jumps the simulation to time `t` **deterministically** — same result every time. This is critical for reproducibility. `Play()` + `Update()` would vary with frame rate.

### Key Unity API Details

```csharp
// The simulation call — this is the core of the entire pipeline
ps.Simulate(
    time:         t,          // simulate forward to this exact time
    withChildren: true,       // include sub-emitters
    restart:      true        // reset from t=0 each call (deterministic)
);

// Reading particles
ParticleSystem.Particle[] buffer = new ParticleSystem.Particle[maxParticles];
int count = ps.GetParticles(buffer);
// buffer[0..count-1] are valid particles

// Per-particle data available:
buffer[i].position              // Vector3 (world space if ps uses world sim)
buffer[i].velocity              // Vector3
buffer[i].GetCurrentColor(ps)   // Color32 (accounts for color-over-lifetime)
buffer[i].GetCurrentSize(ps)    // float   (accounts for size-over-lifetime)
buffer[i].remainingLifetime     // float
buffer[i].startLifetime         // float
```

### Duration Calculation

Each `ParticleSystem` has:
- `ps.main.duration` — how long the emitter emits
- `ps.main.startLifetime` — how long each particle lives after emission

Total visual duration = `duration + startLifetime` (last emitted particle fully fades).

For the whole prefab, take `max` across all sub-systems.

```csharp
float CalculateTotalDuration(ParticleSystem[] systems)
{
    float maxDur = 0f;
    foreach (var ps in systems)
    {
        var main = ps.main;

        // startLifetime can be constant, random between two, or curve
        float lifetime;
        switch (main.startLifetime.mode)
        {
            case ParticleSystemCurveMode.Constant:
                lifetime = main.startLifetime.constant;
                break;
            case ParticleSystemCurveMode.TwoConstants:
                lifetime = main.startLifetime.constantMax;
                break;
            default:
                lifetime = main.startLifetime.constant;
                break;
        }

        float dur = main.duration + lifetime;

        // Account for start delay
        if (main.startDelay.mode == ParticleSystemCurveMode.Constant)
            dur += main.startDelay.constant;

        maxDur = Mathf.Max(maxDur, dur);
    }

    return Mathf.Min(maxDur, 15f);  // hard cap to prevent infinite loops
}
```

### Sampling Strategy

```csharp
// Sample at MIDPOINTS of N equal intervals
// Avoids t=0 (no particles yet) and t=end (particles already dead)

float[] GetSampleTimes(float totalDuration, int N)
{
    float[] times = new float[N];
    float step = totalDuration / N;
    for (int i = 0; i < N; i++)
        times[i] = step * (i + 0.5f);
    return times;
}

// For duration = 2.0s, N = 8:
// times = [0.125, 0.375, 0.625, 0.875, 1.125, 1.375, 1.625, 1.875]
```

### Simulation Space Warning

⚠️ **Critical:** Check if the particle system uses **World** or **Local** simulation space:

```csharp
var main = ps.main;
if (main.simulationSpace == ParticleSystemSimulationSpace.Local)
{
    // Positions are relative to the GameObject's transform
    // Convert to world space:
    Vector3 worldPos = instance.transform.TransformPoint(buffer[i].position);
}
else
{
    // Already world space — use directly
    Vector3 worldPos = buffer[i].position;
}
```

Since we instantiate at `Vector3.zero` with no rotation, local and world are the same for most effects. But some prefabs have offset child transforms — always convert to be safe.

### Full Phase 1 Script

```csharp
// Assets/Editor/VFXPipeline/ParticleSimulator.cs
using UnityEngine;
using System.Collections.Generic;

namespace VFXPipeline
{
    [System.Serializable]
    public class ParticleSnapshot
    {
        public float       time;
        public int         particleCount;
        public Vector3[]   positions;
        public Vector3[]   velocities;
        public Color[]     colors;
        public float[]     sizes;
    }

    [System.Serializable]
    public class SimulationResult
    {
        public string             prefabName;
        public string             prefabPath;
        public string             artworkName;
        public float              totalDuration;
        public int                timeSteps;
        public ParticleSnapshot[] snapshots;
    }

    public static class ParticleSimulator
    {
        public static SimulationResult Simulate(
            GameObject prefab,
            string prefabPath,
            int timeSteps = 8,
            int maxParticlesPerSystem = 2000)
        {
            // 1. Instantiate
            var instance = Object.Instantiate(prefab);
            instance.transform.position = Vector3.zero;
            instance.transform.rotation = Quaternion.identity;
            instance.transform.localScale = Vector3.one;

            try
            {
                // 2. Gather all particle systems
                var systems = instance.GetComponentsInChildren<ParticleSystem>();
                if (systems.Length == 0)
                    throw new System.Exception("No ParticleSystem found");

                // Disable auto-play so we control simulation manually
                foreach (var ps in systems)
                {
                    var main = ps.main;
                    main.playOnAwake = false;
                    ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
                }

                // 3. Calculate duration
                float totalDuration = CalculateTotalDuration(systems);

                // 4. Sample at N time steps
                float[] sampleTimes = GetSampleTimes(totalDuration, timeSteps);
                var snapshots = new ParticleSnapshot[timeSteps];
                var buffer = new ParticleSystem.Particle[maxParticlesPerSystem];

                for (int step = 0; step < timeSteps; step++)
                {
                    float t = sampleTimes[step];

                    // Simulate all systems to time t (restart each time for determinism)
                    foreach (var ps in systems)
                    {
                        ps.Simulate(t, withChildren: false, restart: true);
                    }
                    // Note: we call with withChildren:false because we iterate
                    // all systems ourselves. Calling with true on the root
                    // would also work, but then child systems might double-count.

                    // Alternatively, just call on root:
                    // systems[0].Simulate(t, withChildren: true, restart: true);

                    // Collect particles
                    var positions  = new List<Vector3>();
                    var velocities = new List<Vector3>();
                    var colors     = new List<Color>();
                    var sizes      = new List<float>();

                    foreach (var ps in systems)
                    {
                        int count = ps.GetParticles(buffer);
                        Transform trans = ps.transform;
                        var main = ps.main;
                        bool isLocal = main.simulationSpace ==
                                       ParticleSystemSimulationSpace.Local;

                        for (int i = 0; i < count; i++)
                        {
                            Vector3 pos = isLocal
                                ? trans.TransformPoint(buffer[i].position)
                                : buffer[i].position;

                            positions.Add(pos);
                            velocities.Add(buffer[i].velocity);
                            colors.Add(buffer[i].GetCurrentColor(ps));
                            sizes.Add(buffer[i].GetCurrentSize(ps));
                        }
                    }

                    snapshots[step] = new ParticleSnapshot
                    {
                        time          = t,
                        particleCount = positions.Count,
                        positions     = positions.ToArray(),
                        velocities    = velocities.ToArray(),
                        colors        = colors.ToArray(),
                        sizes         = sizes.ToArray()
                    };
                }

                // 5. Determine artwork name from folder structure
                string artworkName = System.IO.Path.GetFileName(
                    System.IO.Path.GetDirectoryName(prefabPath));
                if (string.IsNullOrEmpty(artworkName) || artworkName == "Effects")
                    artworkName = prefab.name;

                return new SimulationResult
                {
                    prefabName    = prefab.name,
                    prefabPath    = prefabPath,
                    artworkName   = artworkName,
                    totalDuration = totalDuration,
                    timeSteps     = timeSteps,
                    snapshots     = snapshots
                };
            }
            finally
            {
                // Always clean up
                Object.DestroyImmediate(instance);
            }
        }

        static float CalculateTotalDuration(ParticleSystem[] systems)
        {
            float maxDur = 0f;
            foreach (var ps in systems)
            {
                var main = ps.main;

                float lifetime;
                switch (main.startLifetime.mode)
                {
                    case ParticleSystemCurveMode.TwoConstants:
                        lifetime = main.startLifetime.constantMax;
                        break;
                    default:
                        lifetime = main.startLifetime.constant;
                        break;
                }

                float delay = 0f;
                if (main.startDelay.mode == ParticleSystemCurveMode.Constant)
                    delay = main.startDelay.constant;

                maxDur = Mathf.Max(maxDur, main.duration + lifetime + delay);
            }
            return Mathf.Min(maxDur, 15f);
        }

        static float[] GetSampleTimes(float totalDuration, int N)
        {
            float[] times = new float[N];
            float step = totalDuration / N;
            for (int i = 0; i < N; i++)
                times[i] = step * (i + 0.5f);
            return times;
        }
    }
}
```

---

## Phase 2: Render Frames (for V component)

### What This Phase Does

For each prefab at each time step, render a PNG screenshot from a fixed camera angle. These frames are later used for CLIP visual embedding.

```
Instantiate prefab → simulate to time t → render camera → save PNG
```

### Camera Setup

```csharp
// Assets/Editor/VFXPipeline/FrameCapturer.cs
using UnityEngine;

namespace VFXPipeline
{
    public static class FrameCapturer
    {
        /// <summary>
        /// Captures PNG frames of a particle effect at each sample time.
        /// Returns array of saved file paths.
        /// </summary>
        public static string[] CaptureFrames(
            GameObject prefab,
            float totalDuration,
            int timeSteps,
            string outputDir,
            int resolution = 512)
        {
            // Create temporary scene objects
            var instance = Object.Instantiate(prefab);
            instance.transform.position = Vector3.zero;

            // Create camera
            var camObj = new GameObject("_CaptureCamera");
            var cam    = camObj.AddComponent<Camera>();
            cam.clearFlags      = CameraClearFlags.SolidColor;
            cam.backgroundColor = Color.black;  // black bg for VFX
            cam.fieldOfView     = 60f;
            cam.nearClipPlane   = 0.1f;
            cam.farClipPlane    = 100f;

            // Position camera to frame the effect
            // Orbit slightly above and in front
            camObj.transform.position = new Vector3(0, 1.5f, -4f);
            camObj.transform.LookAt(Vector3.zero);

            // Render texture
            var rt = new RenderTexture(resolution, resolution, 24);
            cam.targetTexture = rt;

            var tex = new Texture2D(resolution, resolution, TextureFormat.RGB24, false);

            System.IO.Directory.CreateDirectory(outputDir);
            var paths = new string[timeSteps];

            try
            {
                var systems = instance.GetComponentsInChildren<ParticleSystem>();

                float[] sampleTimes = new float[timeSteps];
                float step = totalDuration / timeSteps;
                for (int i = 0; i < timeSteps; i++)
                    sampleTimes[i] = step * (i + 0.5f);

                for (int i = 0; i < timeSteps; i++)
                {
                    // Simulate
                    foreach (var ps in systems)
                        ps.Simulate(sampleTimes[i], false, true);

                    // Render
                    cam.Render();

                    // Read pixels
                    RenderTexture.active = rt;
                    tex.ReadPixels(new Rect(0, 0, resolution, resolution), 0, 0);
                    tex.Apply();
                    RenderTexture.active = null;

                    // Save PNG
                    byte[] png = tex.EncodeToPNG();
                    string path = System.IO.Path.Combine(outputDir,
                        $"{prefab.name}_t{i}.png");
                    System.IO.File.WriteAllBytes(path, png);
                    paths[i] = path;
                }
            }
            finally
            {
                Object.DestroyImmediate(instance);
                Object.DestroyImmediate(camObj);
                Object.DestroyImmediate(rt);
                Object.DestroyImmediate(tex);
            }

            return paths;
        }
    }
}
```

### Camera Position Strategy

Most particle effects are designed to be viewed from a specific angle. For a generic database, capture **3 angles** and average the CLIP embeddings:

```
Angle 1: Front    (0, 1.5, -4)  looking at origin
Angle 2: Side     (4, 1.5, 0)   looking at origin
Angle 3: Top-down (0, 5, -0.1)  looking at origin
```

For the initial prototype, a single front view is sufficient.

---

## Phase 3: Kinematic Extraction — K

### What This Phase Does

```
ParticleSnapshot[] (from Phase 1)
        │
   [3.1] Find symmetry axis (PCA via power iteration)
        │
   [3.2] Find emission origin (centroid of first snapshot)
        │
   [3.3] Classify emission shape (circle / cylinder / sphere)
        │
   [3.4] Convert all positions to spherical coords
        │
   [3.5] Compute trail: mean boundary Δ(r, θ, φ) per step
        │
   [3.6] Normalize (scale-invariant)
        │
   K = { shape, trail[8×3], duration }
```

### Full Script

```csharp
// Assets/Editor/VFXPipeline/KinematicExtractor.cs
using UnityEngine;
using System.Collections.Generic;
using System.Linq;

namespace VFXPipeline
{
    [System.Serializable]
    public class ShapeRepr
    {
        public string type;   // "circle", "cylinder", "sphere"
        public float  r;      // outer radius
        public float  h;      // height (cylinder only)
    }

    [System.Serializable]
    public class KinematicRepr
    {
        public ShapeRepr  shape;
        public float[][]  trail;      // [N][3] — Δr, Δθ, Δφ per step
        public float      duration;

        // Debug / metadata
        public float[]    origin;     // emission origin [x,y,z]
        public float[]    axis;       // symmetry axis [x,y,z]
    }

    public static class KinematicExtractor
    {
        // ═══════════════════════════════════════════════════════
        // 3.1 — Find Symmetry Axis via PCA
        // ═══════════════════════════════════════════════════════

        /// <summary>
        /// PCA on all particle positions across all snapshots.
        /// The eigenvector with SMALLEST eigenvalue = symmetry axis.
        /// (Particles spread PERPENDICULAR to the axis of symmetry.)
        /// </summary>
        public static Vector3 FindSymmetryAxis(ParticleSnapshot[] snapshots)
        {
            // Collect all positions
            var allPositions = snapshots
                .Where(s => s.particleCount > 0)
                .SelectMany(s => s.positions)
                .ToArray();

            if (allPositions.Length < 4)
                return Vector3.up;  // fallback: vertical axis

            // Centroid
            Vector3 centroid = Vector3.zero;
            foreach (var p in allPositions) centroid += p;
            centroid /= allPositions.Length;

            // 3×3 covariance matrix (upper triangle, symmetric)
            float cxx = 0, cxy = 0, cxz = 0;
            float         cyy = 0, cyz = 0;
            float                  czz = 0;

            foreach (var p in allPositions)
            {
                float dx = p.x - centroid.x;
                float dy = p.y - centroid.y;
                float dz = p.z - centroid.z;
                cxx += dx * dx; cxy += dx * dy; cxz += dx * dz;
                                cyy += dy * dy; cyz += dy * dz;
                                                czz += dz * dz;
            }
            float n = allPositions.Length;
            cxx /= n; cxy /= n; cxz /= n;
                      cyy /= n; cyz /= n;
                                czz /= n;

            // We need the SMALLEST eigenvector.
            // Strategy: power iteration finds the LARGEST.
            // Run it 3 times with deflation to get all 3 eigen-pairs,
            // then take the smallest.
            float[,] cov = {
                { cxx, cxy, cxz },
                { cxy, cyy, cyz },
                { cxz, cyz, czz }
            };

            var eigenPairs = ComputeEigenPairs(cov);

            // Sorted descending by eigenvalue — last is smallest
            Vector3 axis = eigenPairs[eigenPairs.Count - 1].vector;

            // Ensure axis points "up-ish" for consistency
            if (Vector3.Dot(axis, Vector3.up) < 0)
                axis = -axis;

            return axis.normalized;
        }

        struct EigenPair
        {
            public float eigenvalue;
            public Vector3 vector;
        }

        static List<EigenPair> ComputeEigenPairs(float[,] mat)
        {
            var results = new List<EigenPair>();
            float[,] m = (float[,])mat.Clone();

            for (int ep = 0; ep < 3; ep++)
            {
                // Power iteration for dominant eigenvector
                Vector3 v = new Vector3(1, 1.01f, 0.99f).normalized;
                float eigenvalue = 0f;

                for (int iter = 0; iter < 100; iter++)
                {
                    Vector3 mv = MatMul(m, v);
                    eigenvalue = mv.magnitude;
                    if (eigenvalue < 1e-10f) break;
                    v = mv / eigenvalue;
                }

                results.Add(new EigenPair
                {
                    eigenvalue = eigenvalue,
                    vector     = v
                });

                // Deflate: M = M - λ * v * vᵀ
                for (int i = 0; i < 3; i++)
                    for (int j = 0; j < 3; j++)
                        m[i, j] -= eigenvalue * Comp(v, i) * Comp(v, j);
            }

            results.Sort((a, b) => b.eigenvalue.CompareTo(a.eigenvalue));
            return results;
        }

        static float Comp(Vector3 v, int i)
            => i == 0 ? v.x : (i == 1 ? v.y : v.z);

        static Vector3 MatMul(float[,] m, Vector3 v)
        {
            return new Vector3(
                m[0,0]*v.x + m[0,1]*v.y + m[0,2]*v.z,
                m[1,0]*v.x + m[1,1]*v.y + m[1,2]*v.z,
                m[2,0]*v.x + m[2,1]*v.y + m[2,2]*v.z
            );
        }

        // ═══════════════════════════════════════════════════════
        // 3.2 — Find Emission Origin
        // ═══════════════════════════════════════════════════════

        /// <summary>
        /// Origin = centroid of first snapshot (closest to emission time).
        /// Falls back to global centroid if first snapshot is empty.
        /// </summary>
        public static Vector3 FindOrigin(ParticleSnapshot[] snapshots)
        {
            // Try first non-empty snapshot
            foreach (var snap in snapshots)
            {
                if (snap.particleCount > 0)
                {
                    Vector3 sum = Vector3.zero;
                    foreach (var p in snap.positions) sum += p;
                    return sum / snap.particleCount;
                }
            }
            return Vector3.zero;
        }

        // ═══════════════════════════════════════════════════════
        // 3.3 — Classify Emission Shape
        // ═══════════════════════════════════════════════════════

        /// <summary>
        /// From first snapshot particles, determine if the emission
        /// region is a circle, cylinder, or sphere.
        /// </summary>
        public static ShapeRepr ClassifyShape(
            Vector3[] positions,
            Vector3 origin,
            Vector3 axis)
        {
            if (positions.Length < 4)
                return new ShapeRepr { type = "circle", r = 0.1f, h = 0f };

            // Build perpendicular basis
            Vector3 arb = Mathf.Abs(axis.x) < 0.9f
                          ? Vector3.right : Vector3.up;
            Vector3 xBasis = Vector3.Cross(axis, arb).normalized;
            Vector3 yBasis = Vector3.Cross(axis, xBasis);

            float[] axials  = new float[positions.Length];
            float[] radials = new float[positions.Length];

            for (int i = 0; i < positions.Length; i++)
            {
                Vector3 rel = positions[i] - origin;
                axials[i]   = Vector3.Dot(rel, axis);
                float rx    = Vector3.Dot(rel, xBasis);
                float ry    = Vector3.Dot(rel, yBasis);
                radials[i]  = Mathf.Sqrt(rx * rx + ry * ry);
            }

            float r = Percentile(radials, 90f);
            float h = Percentile(axials, 90f) - Percentile(axials, 10f);
            float flatRatio = h / (r + 1e-6f);

            string type;
            if (r < 0.05f)       type = "circle";
            else if (flatRatio < 0.3f) type = "circle";
            else if (flatRatio > 1.5f) type = "cylinder";
            else                       type = "sphere";

            return new ShapeRepr { type = type, r = r, h = h };
        }

        // ═══════════════════════════════════════════════════════
        // 3.4 — Spherical Coordinate Conversion
        // ═══════════════════════════════════════════════════════

        /// <summary>
        /// Convert position to spherical coords (r, θ, φ) aligned
        /// with the symmetry axis as the polar axis.
        /// </summary>
        public static Vector3 ToSpherical(
            Vector3 position,
            Vector3 origin,
            Vector3 axis,
            Vector3 xBasis,
            Vector3 yBasis)
        {
            Vector3 rel = position - origin;
            float z = Vector3.Dot(rel, axis);     // axial
            float x = Vector3.Dot(rel, xBasis);   // perpendicular 1
            float y = Vector3.Dot(rel, yBasis);   // perpendicular 2

            float r     = Mathf.Sqrt(x*x + y*y + z*z) + 1e-9f;
            float theta = Mathf.Acos(Mathf.Clamp(z / r, -1f, 1f));
            float phi   = Mathf.Atan2(y, x);

            return new Vector3(r, theta, phi);
        }

        // ═══════════════════════════════════════════════════════
        // 3.5 — Build Trail (8×3 Delta Matrix)
        // ═══════════════════════════════════════════════════════

        /// <summary>
        /// For each time step, compute mean spherical coords of boundary
        /// particles (top 20% by radius), then compute deltas between
        /// consecutive steps.
        /// </summary>
        public static float[][] BuildTrail(
            ParticleSnapshot[] snapshots,
            Vector3 origin,
            Vector3 axis)
        {
            int N = snapshots.Length;

            // Build orthonormal basis (consistent for all steps)
            Vector3 arb = Mathf.Abs(axis.x) < 0.9f
                          ? Vector3.right : Vector3.up;
            Vector3 xBasis = Vector3.Cross(axis, arb).normalized;
            Vector3 yBasis = Vector3.Cross(axis, xBasis);

            // Mean (r, θ, φ) per step, using boundary particles
            Vector3[] stepMeans = new Vector3[N];

            for (int step = 0; step < N; step++)
            {
                var positions = snapshots[step].positions;
                if (positions == null || positions.Length == 0)
                {
                    stepMeans[step] = Vector3.zero;
                    continue;
                }

                // Convert to spherical
                var sphericals = new Vector3[positions.Length];
                for (int i = 0; i < positions.Length; i++)
                    sphericals[i] = ToSpherical(
                        positions[i], origin, axis, xBasis, yBasis);

                // Take boundary particles (top 20% by r)
                var sorted = sphericals.OrderByDescending(s => s.x).ToArray();
                int boundaryCount = Mathf.Max(1, sorted.Length / 5);

                float meanR     = 0f, meanTheta = 0f, meanPhi = 0f;
                for (int i = 0; i < boundaryCount; i++)
                {
                    meanR     += sorted[i].x;
                    meanTheta += sorted[i].y;
                    meanPhi   += sorted[i].z;
                }
                meanR     /= boundaryCount;
                meanTheta /= boundaryCount;
                meanPhi   /= boundaryCount;

                stepMeans[step] = new Vector3(meanR, meanTheta, meanPhi);
            }

            // Compute deltas
            float[][] trail = new float[N][];
            trail[0] = new float[] { 0f, 0f, 0f };
            for (int i = 1; i < N; i++)
            {
                trail[i] = new float[]
                {
                    stepMeans[i].x - stepMeans[i-1].x,  // Δr
                    stepMeans[i].y - stepMeans[i-1].y,  // Δθ
                    stepMeans[i].z - stepMeans[i-1].z   // Δφ
                };
            }

            return trail;
        }

        // ═══════════════════════════════════════════════════════
        // 3.6 — Normalize
        // ═══════════════════════════════════════════════════════

        /// <summary>
        /// Scale-normalize: divide Δr by shape.r so small/large
        /// versions of the same effect have identical trail values.
        /// </summary>
        public static void NormalizeTrailByScale(float[][] trail, float shapeR)
        {
            float divisor = Mathf.Max(shapeR, 0.01f);
            for (int i = 0; i < trail.Length; i++)
            {
                trail[i][0] /= divisor;  // Δr → dimensionless
                // Δθ and Δφ are already in radians — no change needed
            }
        }

        // ═══════════════════════════════════════════════════════
        // Full K Extraction
        // ═══════════════════════════════════════════════════════

        public static KinematicRepr Extract(SimulationResult sim)
        {
            var snapshots = sim.snapshots;

            // 3.1 Symmetry axis
            Vector3 axis = FindSymmetryAxis(snapshots);

            // 3.2 Emission origin
            Vector3 origin = FindOrigin(snapshots);

            // 3.3 Shape classification (from first non-empty snapshot)
            Vector3[] firstPositions = snapshots
                .Where(s => s.particleCount > 0)
                .Select(s => s.positions)
                .FirstOrDefault() ?? new Vector3[0];
            ShapeRepr shape = ClassifyShape(firstPositions, origin, axis);

            // 3.5 Trail
            float[][] trail = BuildTrail(snapshots, origin, axis);

            // 3.6 Normalize trail by scale
            NormalizeTrailByScale(trail, shape.r);

            // Log-normalize duration
            float normalizedDuration = Mathf.Log(sim.totalDuration + 1f);

            return new KinematicRepr
            {
                shape    = shape,
                trail    = trail,
                duration = normalizedDuration,
                origin   = new float[] { origin.x, origin.y, origin.z },
                axis     = new float[] { axis.x, axis.y, axis.z }
            };
        }

        // ═══════════════════════════════════════════════════════
        // Utility
        // ═══════════════════════════════════════════════════════

        static float Percentile(float[] data, float pct)
        {
            var sorted = data.OrderBy(x => x).ToArray();
            float idx  = (pct / 100f) * (sorted.Length - 1);
            int lo     = (int)idx;
            int hi     = Mathf.Min(lo + 1, sorted.Length - 1);
            return Mathf.Lerp(sorted[lo], sorted[hi], idx - lo);
        }
    }
}
```

---

## Phase 4: Semantic Embedding — S

### Using OpenAI API from Unity Editor

```csharp
// Assets/Editor/VFXPipeline/SemanticClient.cs
using UnityEngine;
using System.Threading.Tasks;
using System.Net.Http;
using System.Text;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;

namespace VFXPipeline
{
    [System.Serializable]
    public class SemanticRepr
    {
        public string  description;      // LLM-standardized text
        public float[] embedding;        // 1536-dim (text-embedding-3-small)
        public string  rawText;          // original input
    }

    public static class SemanticClient
    {
        static readonly HttpClient http = new HttpClient();

        // Store in EditorPrefs for security — not hardcoded
        static string ApiKey => UnityEditor.EditorPrefs.GetString(
            "VFXPipeline_OpenAI_Key", "");

        // ── Step 1: Standardize text ──────────────────────────
        public static async Task<string> StandardizeText(string rawText)
        {
            if (string.IsNullOrWhiteSpace(ApiKey))
            {
                Debug.LogWarning("OpenAI key not set. Using raw text.");
                return rawText;
            }

            string prompt = $@"Describe this game particle effect concisely.
Cover: visual appearance, motion, game context.
Effect: {rawText}
Reply with the description only, 1-2 sentences.";

            var payload = new
            {
                model       = "gpt-4o-mini",
                messages    = new[] { new { role = "user", content = prompt } },
                max_tokens  = 80,
                temperature = 0.2
            };

            var req = new HttpRequestMessage(HttpMethod.Post,
                "https://api.openai.com/v1/chat/completions");
            req.Headers.Add("Authorization", $"Bearer {ApiKey}");
            req.Content = new StringContent(
                JsonConvert.SerializeObject(payload),
                Encoding.UTF8, "application/json");

            var res  = await http.SendAsync(req);
            var body = await res.Content.ReadAsStringAsync();

            if (!res.IsSuccessStatusCode)
            {
                Debug.LogWarning($"GPT error: {body}");
                return rawText;
            }

            var json = JObject.Parse(body);
            return json["choices"]?[0]?["message"]?["content"]?
                   .ToString().Trim() ?? rawText;
        }

        // ── Step 2: Embed text ────────────────────────────────
        public static async Task<float[]> EmbedText(string text)
        {
            if (string.IsNullOrWhiteSpace(ApiKey))
                return new float[0];

            var payload = new
            {
                model = "text-embedding-3-small",
                input = text
            };

            var req = new HttpRequestMessage(HttpMethod.Post,
                "https://api.openai.com/v1/embeddings");
            req.Headers.Add("Authorization", $"Bearer {ApiKey}");
            req.Content = new StringContent(
                JsonConvert.SerializeObject(payload),
                Encoding.UTF8, "application/json");

            var res  = await http.SendAsync(req);
            var body = await res.Content.ReadAsStringAsync();

            if (!res.IsSuccessStatusCode)
            {
                Debug.LogWarning($"Embed error: {body}");
                return new float[0];
            }

            var json = JObject.Parse(body);
            var arr  = (JArray)json["data"]?[0]?["embedding"];
            return arr?.Select(v => (float)v).ToArray() ?? new float[0];
        }

        // ── Combined ──────────────────────────────────────────
        public static async Task<SemanticRepr> Extract(
            string effectName,
            string artworkName,
            string additionalLabel = "")
        {
            string rawText = $"{effectName}. {additionalLabel}. " +
                             $"From artwork: {artworkName}".Trim();

            string standardized = await StandardizeText(rawText);
            float[] embedding   = await EmbedText(standardized);

            return new SemanticRepr
            {
                description = standardized,
                embedding   = embedding,
                rawText     = rawText
            };
        }
    }
}
```

### Setting the API Key (Safe, Not Hardcoded)

Add a menu item or use the settings window:

```csharp
// In VFXPipelineWindow.cs or a separate settings script:
[MenuItem("Tools/VFX Pipeline/Set OpenAI Key")]
public static void SetApiKey()
{
    string key = UnityEditor.EditorInputDialog.Show(
        "OpenAI API Key", "Enter your API key:", "");
    if (!string.IsNullOrEmpty(key))
        EditorPrefs.SetString("VFXPipeline_OpenAI_Key", key);
}
```

---

## Phase 5: Assemble R = (S, K) and Save

```csharp
// Assets/Editor/VFXPipeline/RepresentationBuilder.cs
using UnityEngine;
using UnityEditor;
using System.Collections.Generic;
using System.IO;
using System.Threading.Tasks;
using System.Linq;
using Newtonsoft.Json;

namespace VFXPipeline
{
    [System.Serializable]
    public class EffectRepresentation
    {
        public string        id;
        public string        artworkName;
        public string        prefabPath;
        public SemanticRepr  S;
        public KinematicRepr K;
        public string[]      framePaths;   // for V component (optional)
    }

    public static class RepresentationBuilder
    {
        /// <summary>
        /// Run the full pipeline for a single prefab.
        /// </summary>
        public static async Task<EffectRepresentation> Build(
            GameObject prefab,
            string prefabPath,
            string frameOutputDir)
        {
            // Phase 1: Simulate
            var sim = ParticleSimulator.Simulate(prefab, prefabPath);

            // Phase 2: Capture frames (optional)
            string[] framePaths = null;
            if (!string.IsNullOrEmpty(frameOutputDir))
            {
                framePaths = FrameCapturer.CaptureFrames(
                    prefab, sim.totalDuration, sim.timeSteps, frameOutputDir);
            }

            // Phase 3: Extract K
            var K = KinematicExtractor.Extract(sim);

            // Phase 4: Extract S
            var S = await SemanticClient.Extract(
                sim.prefabName, sim.artworkName);

            return new EffectRepresentation
            {
                id          = sim.prefabName,
                artworkName = sim.artworkName,
                prefabPath  = prefabPath,
                S           = S,
                K           = K,
                framePaths  = framePaths
            };
        }

        /// <summary>
        /// Run the full pipeline for ALL prefabs in a folder.
        /// </summary>
        public static async Task<List<EffectRepresentation>> BuildAll(
            string prefabFolder,
            string outputDir)
        {
            Directory.CreateDirectory(outputDir);
            string frameDir = Path.Combine(outputDir, "Frames");

            string[] guids = AssetDatabase.FindAssets(
                "t:Prefab", new[] { prefabFolder });

            var results = new List<EffectRepresentation>();
            int total   = guids.Length;
            int current = 0;

            foreach (string guid in guids)
            {
                string path   = AssetDatabase.GUIDToAssetPath(guid);
                var    prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);

                if (prefab.GetComponentInChildren<ParticleSystem>() == null)
                    continue;

                current++;
                EditorUtility.DisplayProgressBar(
                    "VFX Pipeline",
                    $"Processing {prefab.name} ({current}/{total})",
                    (float)current / total);

                try
                {
                    var R = await Build(prefab, path, frameDir);

                    // Save individual JSON
                    string jsonPath = Path.Combine(outputDir,
                        R.id + "_repr.json");
                    File.WriteAllText(jsonPath,
                        JsonConvert.SerializeObject(R, Formatting.Indented));

                    results.Add(R);
                    Debug.Log($"✓ {R.id}");
                }
                catch (System.Exception e)
                {
                    Debug.LogWarning($"✗ {prefab.name}: {e.Message}");
                }
            }

            EditorUtility.ClearProgressBar();

            // Save combined database
            string dbPath = Path.Combine(outputDir, "database.json");
            File.WriteAllText(dbPath,
                JsonConvert.SerializeObject(results, Formatting.Indented));

            Debug.Log($"Pipeline complete. {results.Count}/{total} " +
                      $"representations saved to {outputDir}");

            return results;
        }
    }
}
```

---

## Phase 6: Editor Window (UI)

```csharp
// Assets/Editor/VFXPipeline/VFXPipelineWindow.cs
using UnityEngine;
using UnityEditor;
using System.IO;

namespace VFXPipeline
{
    public class VFXPipelineWindow : EditorWindow
    {
        string prefabFolder = "Assets/Effects";
        string outputFolder = "VFXData/Representations";
        bool   captureFrames = true;
        string statusText    = "Ready.";

        [MenuItem("Tools/VFX Pipeline/Run Pipeline")]
        public static void ShowWindow()
        {
            var w = GetWindow<VFXPipelineWindow>("VFX Pipeline");
            w.minSize = new Vector2(400, 300);
        }

        void OnGUI()
        {
            GUILayout.Label("VFX → Representation Pipeline",
                            EditorStyles.boldLabel);
            GUILayout.Space(10);

            // Settings
            prefabFolder  = EditorGUILayout.TextField(
                "Prefab Folder", prefabFolder);
            outputFolder  = EditorGUILayout.TextField(
                "Output Folder", outputFolder);
            captureFrames = EditorGUILayout.Toggle(
                "Capture PNG Frames", captureFrames);

            GUILayout.Space(10);

            // API Key
            string key = EditorPrefs.GetString("VFXPipeline_OpenAI_Key", "");
            string masked = string.IsNullOrEmpty(key) ? "(not set)"
                : "sk-..." + key.Substring(Mathf.Max(0, key.Length - 4));
            EditorGUILayout.LabelField("OpenAI Key", masked);

            if (GUILayout.Button("Set API Key"))
            {
                string newKey = EditorInputDialog.Show(
                    "API Key", "Enter OpenAI API key:", "");
                if (!string.IsNullOrEmpty(newKey))
                    EditorPrefs.SetString("VFXPipeline_OpenAI_Key", newKey);
            }

            GUILayout.Space(20);

            // Run
            if (GUILayout.Button("▶ Run Full Pipeline", GUILayout.Height(40)))
            {
                RunPipeline();
            }

            GUILayout.Space(10);

            // Status
            EditorGUILayout.HelpBox(statusText, MessageType.Info);

            // Results
            if (GUILayout.Button("Open Output Folder"))
            {
                string fullPath = Path.GetFullPath(outputFolder);
                if (Directory.Exists(fullPath))
                    System.Diagnostics.Process.Start("explorer.exe", fullPath);
            }
        }

        async void RunPipeline()
        {
            statusText = "Running pipeline...";
            Repaint();

            try
            {
                var results = await RepresentationBuilder.BuildAll(
                    prefabFolder, outputFolder);

                statusText = $"Done! {results.Count} effects processed. " +
                             $"Saved to {outputFolder}/database.json";
            }
            catch (System.Exception e)
            {
                statusText = $"Error: {e.Message}";
                Debug.LogException(e);
            }

            Repaint();
        }
    }
}
```

---

## How to Use (Step by Step)

```
 Step 1:  Import your VFX prefabs into Assets/Effects/
          Keep them organized in subfolders by artwork/theme

 Step 2:  Install Newtonsoft JSON package (see Phase 0)

 Step 3:  Copy all scripts from Phase 1–6 into Assets/Editor/VFXPipeline/

 Step 4:  Open Unity → Tools → VFX Pipeline → Run Pipeline
          Set your API key (first time only)
          Set prefab folder path
          Click "▶ Run Full Pipeline"

 Step 5:  Wait for progress bar to complete
          Check Console for ✓ / ✗ per effect

 Step 6:  Results in VFXData/Representations/
          ├── EffectName_repr.json   (individual)
          └── database.json          (all combined)
```

---

## Output: What R = (S, K) Looks Like

```json
{
  "id": "Fire_Burst_01",
  "artworkName": "Explosions",
  "prefabPath": "Assets/Effects/Explosions/Fire_Burst_01.prefab",
  "S": {
    "description": "A rapid orange-red fire burst with radial expansion, commonly used for explosion or impact effects in action games.",
    "embedding": [0.012, -0.045, 0.033, ...],  // 1536 floats
    "rawText": "Fire_Burst_01. From artwork: Explosions"
  },
  "K": {
    "shape": { "type": "sphere", "r": 1.2, "h": 0.0 },
    "trail": [
      [0.0, 0.0, 0.0],
      [0.83, 0.04, 0.0],
      [1.25, 0.06, 0.01],
      [0.91, 0.03, 0.0],
      [0.42, 0.01, 0.0],
      [0.15, 0.0, 0.0],
      [0.03, 0.0, 0.0],
      [0.0, 0.0, 0.0]
    ],
    "duration": 1.25,
    "origin": [0.0, 0.1, 0.0],
    "axis": [0.0, 1.0, 0.0]
  },
  "framePaths": [
    "VFXData/Representations/Frames/Fire_Burst_01_t0.png",
    "VFXData/Representations/Frames/Fire_Burst_01_t1.png",
    ...
  ]
}
```

---

## Common Pitfalls & Solutions

| Issue | Cause | Fix |
|---|---|---|
| `GetParticles()` returns 0 for all steps | `playOnAwake` interaction or wrong `Simulate()` params | Set `playOnAwake = false` before simulating; use `restart: true` |
| Particles in wrong position | Local vs World simulation space | Check `main.simulationSpace` and convert with `TransformPoint` |
| Duration = 0 or ∞ | Looping effects or curve-mode lifetime | Cap at 15s; handle `ParticleSystemCurveMode.Curve` |
| PCA gives wrong axis | Too few particles (< 4) | Fall back to `Vector3.up` |
| Shape always classified "sphere" | Emission shape ≠ visual boundary — visual spreads in all directions | Use first snapshot positions only (closest to emission region) |
| API call fails | No key, rate limit, network | Gracefully degrade — use raw text as S.description, empty embedding |

*Workflow for Unity-native VFX pipeline — April 2026*
