# Unity Workflow: Detailed Suggestions & Additional Workflows

> Supplements [unity_workflow.md](./unity_workflow.md) with practical edge cases,
> debugging tools, extended features, and production-readiness improvements.

---

## Table of Contents

1. [Edge Cases That Will Break the Pipeline](#1-edge-cases-that-will-break-the-pipeline)
2. [VFX Graph vs Shuriken — What This Pipeline Can't Handle](#2-vfx-graph-vs-shuriken)
3. [Color Trajectory Extraction (Additional K Component)](#3-color-trajectory-extraction)
4. [Debugging & Visualization Tools](#4-debugging--visualization-tools)
5. [Smart Camera Placement for Frame Capture](#5-smart-camera-placement)
6. [Batch Processing & Performance](#6-batch-processing--performance)
7. [Database Management & Versioning](#7-database-management--versioning)
8. [In-Editor Search Tool](#8-in-editor-search-tool)
9. [Metadata Enrichment Workflow](#9-metadata-enrichment-workflow)
10. [Testing & Validation](#10-testing--validation)
11. [Suggested Development Order](#11-suggested-development-order)

---

## 1. Edge Cases That Will Break the Pipeline

The basic workflow assumes every prefab is a simple ParticleSystem emitting billboard particles. Real VFX assets are much more complex. Here's everything that can go wrong and how to handle it.

### 1.1 — Sub-Emitters

Many effects trigger secondary particle systems on events (birth, death, collision).

```
Root ParticleSystem (fire burst)
  └── Sub-Emitter: triggered on particle death → sparks
      └── Sub-Emitter: triggered on spark death → smoke
```

**Problem:** `ps.Simulate()` with `restart: true` resets sub-emitter state. Sub-emitters that trigger on death events may never fire because particles don't actually "die" during a single `Simulate()` call — they just exist or don't.

**Solution:**

```csharp
// Instead of calling ps.Simulate(t, restart: true) per time step,
// simulate progressively for sub-emitter effects:

static ParticleSnapshot SimulateProgressive(
    ParticleSystem rootPS,
    ParticleSystem[] allSystems,
    float targetTime,
    float deltaStep,              // e.g., 0.016f (60fps)
    ParticleSystem.Particle[] buffer,
    int maxParticles)
{
    // Clear everything
    rootPS.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
    rootPS.Play(true);

    // Step forward in small increments
    float elapsed = 0f;
    while (elapsed < targetTime)
    {
        float step = Mathf.Min(deltaStep, targetTime - elapsed);
        rootPS.Simulate(step, withChildren: true, restart: false,
                        fixedTimeStep: true);
        elapsed += step;
    }

    // Now sample
    return CollectAllParticles(allSystems, buffer, targetTime);
}
```

**When to use:** Check if ANY ParticleSystem in the prefab has sub-emitters enabled:

```csharp
static bool HasSubEmitters(ParticleSystem[] systems)
{
    foreach (var ps in systems)
    {
        if (ps.subEmitters.enabled && ps.subEmitters.subEmittersCount > 0)
            return true;
    }
    return false;
}
```

If `HasSubEmitters` is true, use progressive simulation. Otherwise use the fast `restart: true` method.

### 1.2 — Trail Renderers

Some effects use `TrailModule` or `TrailRenderer` components that draw lines behind particles.

**Problem:** Trails are visual but don't exist as particles. `GetParticles()` doesn't capture trail geometry.

**Solution:**

```csharp
// Check if prefab uses trails
static bool HasTrails(ParticleSystem[] systems)
{
    foreach (var ps in systems)
    {
        if (ps.trails.enabled) return true;
    }
    return systems.Any(ps =>
        ps.GetComponent<TrailRenderer>() != null);
}

// If trails exist, they contribute to visual shape but not to particles.
// Strategy: tag the effect metadata so searches can factor this in.
```

For basic pipeline: **ignore trails, note them in metadata**. For advanced: bake trail meshes with `ParticleSystemRenderer.BakeMesh()` and sample those vertices.

### 1.3 — Mesh Particles

Instead of billboard quads, some effects render meshes (swords, skulls, geometric shapes).

**Problem:** `position` is correct but `size` means something different for meshes vs billboards.

**Solution:**

```csharp
// Check render mode
var renderer = ps.GetComponent<ParticleSystemRenderer>();
if (renderer != null)
{
    switch (renderer.renderMode)
    {
        case ParticleSystemRenderMode.Mesh:
            // Size applies to mesh scale
            // Visual footprint depends on mesh.bounds * size
            Mesh mesh = renderer.mesh;
            if (mesh != null)
            {
                float meshRadius = mesh.bounds.extents.magnitude;
                effectiveSize = buffer[i].GetCurrentSize(ps) * meshRadius;
            }
            break;

        case ParticleSystemRenderMode.Billboard:
        case ParticleSystemRenderMode.Stretch:
        default:
            effectiveSize = buffer[i].GetCurrentSize(ps);
            break;
    }
}
```

### 1.4 — Looping Effects

Many effects (auras, ambient, persistent buffs) loop indefinitely.

**Problem:** `ps.main.loop == true` and duration might be set to 0.1s but the effect visually runs forever.

**Solution:**

```csharp
static float CalculateTotalDuration(ParticleSystem[] systems)
{
    float maxDur = 0f;
    bool anyLooping = false;

    foreach (var ps in systems)
    {
        var main = ps.main;

        if (main.loop)
        {
            anyLooping = true;
            // For looping, meaningful duration = one full cycle
            // = duration (emission cycle) + max lifetime
            float lifetime = GetMaxLifetime(main);
            float cycle = main.duration + lifetime;
            maxDur = Mathf.Max(maxDur, cycle);
        }
        else
        {
            float lifetime = GetMaxLifetime(main);
            float delay = GetDelay(main);
            maxDur = Mathf.Max(maxDur, main.duration + lifetime + delay);
        }
    }

    // For looping effects, sample exactly one cycle
    // For non-looping, sample the full duration
    return Mathf.Min(maxDur, 15f);
}
```

### 1.5 — GPU Instanced Particles

Some systems use GPU instancing or custom vertex streams.

**Problem:** `GetParticles()` might not reflect GPU-side modifications. Custom shaders may move particles visually without changing their CPU-side position.

**Solution:** There's no clean workaround. The positions from `GetParticles()` are the **CPU-side** positions before any vertex shader displacement.

**Mitigation:** Note this in metadata. For GPU-heavy effects, rely more on frame capture (V component) than kinematic extraction (K component).

```csharp
static bool UsesGPUInstancing(ParticleSystem ps)
{
    var renderer = ps.GetComponent<ParticleSystemRenderer>();
    return renderer != null && renderer.enableGPUInstancing;
}
```

### 1.6 — Texture Sheet Animation

Effects that use flipbook animation on particle textures.

**Problem:** Not a kinematic issue but affects frame capture — the visual appearance changes frame-to-frame even if particles don't move.

**Solution:** No code change needed, but sample more frames for the V component (e.g., 16 instead of 8) to capture the animation variety.

### 1.7 — Noise Module / Turbulence

The `NoiseModule` adds per-particle randomness to positions.

**Problem:** `ps.Simulate(t, restart: true)` with the noise module produces different results each call unless the random seed is fixed.

**Solution:**

```csharp
// Fix the random seed for deterministic results
foreach (var ps in systems)
{
    var main = ps.main;
    // Fix random seed
    ps.randomSeed = 42;  // any constant
    main.simulationSpeed = 1f;

    // If the system uses auto random seed, override it
    if (ps.useAutoRandomSeed)
        ps.useAutoRandomSeed = false;
}
```

### Summary: Edge Case Handling Decision Tree

```csharp
// Add this to ParticleSimulator before simulation:

public class EffectAnalysis
{
    public bool hasSubEmitters;
    public bool hasTrails;
    public bool hasMeshParticles;
    public bool isLooping;
    public bool usesGPUInstancing;
    public bool hasNoise;

    public static EffectAnalysis Analyze(ParticleSystem[] systems)
    {
        var result = new EffectAnalysis();
        foreach (var ps in systems)
        {
            if (ps.subEmitters.enabled)         result.hasSubEmitters = true;
            if (ps.trails.enabled)              result.hasTrails = true;
            if (ps.noise.enabled)               result.hasNoise = true;
            if (ps.main.loop)                   result.isLooping = true;

            var rend = ps.GetComponent<ParticleSystemRenderer>();
            if (rend != null)
            {
                if (rend.renderMode == ParticleSystemRenderMode.Mesh)
                    result.hasMeshParticles = true;
                if (rend.enableGPUInstancing)
                    result.usesGPUInstancing = true;
            }
        }
        return result;
    }
}
```

Then use the analysis to select simulation strategy:

```
hasSubEmitters?    → use progressive simulation
hasNoise?          → fix random seed
isLooping?         → sample one cycle only
usesGPUInstancing? → flag for V-component priority
hasTrails?         → note in metadata
hasMeshParticles?  → adjust effective size calculation
```

---

## 2. VFX Graph vs Shuriken

### The Problem

Unity has **two** particle systems:

| System | API Name | Era | Simulation |
|---|---|---|---|
| **Shuriken** | `ParticleSystem` | 2013+ | CPU-based, `GetParticles()` works |
| **VFX Graph** | `VisualEffect` | 2019+ | GPU-based, NO `GetParticles()` |

The entire pipeline above works only with **Shuriken**.

### How to Detect Which System a Prefab Uses

```csharp
static string DetectVFXType(GameObject prefab)
{
    if (prefab.GetComponentInChildren<ParticleSystem>() != null)
        return "Shuriken";

    // VFX Graph uses VisualEffect component
    // Requires: com.unity.visualeffectgraph package
    var vfx = prefab.GetComponentInChildren<UnityEngine.VFX.VisualEffect>();
    if (vfx != null)
        return "VFXGraph";

    return "Unknown";
}
```

### Handling VFX Graph Effects

VFX Graph runs entirely on GPU. You **cannot** read back individual particle positions like with Shuriken. Your options:

**Option A — Frame Capture Only (Recommended for now)**

Skip K extraction. Only build S (semantic) and V (visual embedding from rendered frames).

```csharp
if (effectType == "VFXGraph")
{
    // Can only extract S and V, not K
    var S = await SemanticClient.Extract(name, artwork);
    var V = CaptureVFXGraphFrames(prefab);

    return new EffectRepresentation
    {
        S = S,
        K = null,   // not available for VFX Graph
        V = V,
        metadata = { type = "VFXGraph" }
    };
}
```

**Option B — GPU Readback (Advanced)**

Use `AsyncGPUReadback` to read the particle buffer from GPU. Requires knowledge of the VFX Graph's internal buffer layout (varies per graph).

```csharp
// This only works if you know the attribute buffer structure:
var vfx = instance.GetComponent<VisualEffect>();
vfx.Simulate(deltaTime);

// Read position attribute
var posBuffer = vfx.GetTexture("positionBuffer");
// ... complex GPU readback code
```

**Recommendation:** For your graduate project, focus on **Shuriken**. Tag VFX Graph effects as V-only. Note VFX Graph support as explicit future work.

---

## 3. Color Trajectory Extraction (Additional K Component)

We discussed adding color information. Here's the implementation.

### Why Color Matters

Two effects with identical shape/trail trajectories but different colors serve completely different purposes:

```
Blue swirl + convergent → healing / ice aura
Red swirl + convergent  → fire vortex / damage
```

### Color Representation

Add to K:

```
K = {
    shape,
    trail,         // [8×3]  — Δr, Δθ, Δφ
    colorTrail,    // [8×3]  — H, S, V per time step (mean)
    duration
}
```

### Extraction Code

```csharp
// Add to KinematicExtractor.cs

[System.Serializable]
public class ColorTrailEntry
{
    public float h;   // hue [0..1]
    public float s;   // saturation [0..1]
    public float v;   // value/brightness [0..1]
    public float a;   // alpha [0..1]
}

public static ColorTrailEntry[] BuildColorTrail(ParticleSnapshot[] snapshots)
{
    int N = snapshots.Length;
    var colorTrail = new ColorTrailEntry[N];

    for (int step = 0; step < N; step++)
    {
        var colors = snapshots[step].colors;
        if (colors == null || colors.Length == 0)
        {
            colorTrail[step] = new ColorTrailEntry
                { h = 0, s = 0, v = 0, a = 0 };
            continue;
        }

        float sumH = 0, sumS = 0, sumV = 0, sumA = 0;
        int count = 0;

        foreach (var c in colors)
        {
            // Unity Color → HSV
            Color.RGBToHSV(c, out float ch, out float cs, out float cv);

            // Hue averaging needs circular mean to handle wrapping
            // (e.g., 0.95 and 0.05 are close, not far apart)
            // For simplicity, use weighted-by-saturation approach
            sumH += ch * cs;  // weight hue by saturation
            sumS += cs;
            sumV += cv;
            sumA += c.a;
            count++;
        }

        if (count > 0)
        {
            // Recover hue from weighted sum
            float meanH = sumS > 0.01f ? sumH / sumS : 0f;
            colorTrail[step] = new ColorTrailEntry
            {
                h = meanH,
                s = sumS / count,
                v = sumV / count,
                a = sumA / count
            };
        }
        else
        {
            colorTrail[step] = new ColorTrailEntry();
        }
    }

    return colorTrail;
}
```

### Color Distance Metric

```csharp
public static float ColorTrailDistance(
    ColorTrailEntry[] trailA,
    ColorTrailEntry[] trailB)
{
    int N = Mathf.Min(trailA.Length, trailB.Length);
    float totalDist = 0f;

    for (int i = 0; i < N; i++)
    {
        // Hue distance (circular)
        float dH = Mathf.Abs(trailA[i].h - trailB[i].h);
        dH = Mathf.Min(dH, 1f - dH);  // wrap around (0.9 vs 0.1 = 0.2 not 0.8)

        float dS = Mathf.Abs(trailA[i].s - trailB[i].s);
        float dV = Mathf.Abs(trailA[i].v - trailB[i].v);

        // Weight hue more when saturation is high
        float avgSat = (trailA[i].s + trailB[i].s) * 0.5f;
        float stepDist = avgSat * dH + dS + dV;

        totalDist += stepDist;
    }

    return totalDist / N;  // normalize by step count
}
```

### Updated K Structure

```csharp
[System.Serializable]
public class KinematicRepr
{
    public ShapeRepr        shape;
    public float[][]        trail;         // [N][3]   Δr, Δθ, Δφ
    public ColorTrailEntry[] colorTrail;   // [N]      H, S, V, A
    public float            duration;
    public float[]          origin;
    public float[]          axis;
}
```

### Updated Distance Formula

```
D_k = w_trail * trail_distance
    + w_color * color_trail_distance
    + w_dur   * duration_factor

// Suggested defaults: w_trail = 0.6, w_color = 0.25, w_dur = 0.15
```

---

## 4. Debugging & Visualization Tools

When your PCA gives a wrong axis or your shape is misclassified, you need to **see** what the extraction computed. Build these debug tools.

### 4.1 — Gizmo Visualizer

Draws the extracted representation on top of the actual effect in the Scene view.

```csharp
// Assets/Editor/VFXPipeline/DebugVisualizer.cs
using UnityEngine;
using UnityEditor;

namespace VFXPipeline
{
    public class DebugVisualizer : MonoBehaviour
    {
        // Set these from the extraction result
        public Vector3   symmetryAxis;
        public Vector3   emissionOrigin;
        public ShapeRepr shape;
        public float[][] trail;

        void OnDrawGizmos()
        {
            if (symmetryAxis == Vector3.zero) return;

            // Draw symmetry axis (cyan line)
            Gizmos.color = Color.cyan;
            Gizmos.DrawLine(
                emissionOrigin - symmetryAxis * 3f,
                emissionOrigin + symmetryAxis * 3f);

            // Draw origin (white sphere)
            Gizmos.color = Color.white;
            Gizmos.DrawWireSphere(emissionOrigin, 0.05f);

            // Draw emission shape
            Gizmos.color = Color.yellow;
            switch (shape.type)
            {
                case "circle":
                    DrawCircleGizmo(emissionOrigin, symmetryAxis, shape.r);
                    break;
                case "sphere":
                    Gizmos.DrawWireSphere(emissionOrigin, shape.r);
                    break;
                case "cylinder":
                    DrawCylinderGizmo(emissionOrigin, symmetryAxis,
                                     shape.r, shape.h);
                    break;
            }

            // Draw trail trajectory (green → red over time)
            if (trail != null && trail.Length > 0)
            {
                Vector3 arb = Mathf.Abs(symmetryAxis.x) < 0.9f
                              ? Vector3.right : Vector3.up;
                Vector3 xBasis = Vector3.Cross(symmetryAxis, arb).normalized;
                Vector3 yBasis = Vector3.Cross(symmetryAxis, xBasis);

                Vector3 cumR = Vector3.zero;
                Vector3 prevPos = emissionOrigin;

                for (int i = 0; i < trail.Length; i++)
                {
                    float t = (float)i / trail.Length;
                    Gizmos.color = Color.Lerp(Color.green, Color.red, t);

                    // Reconstruct position from cumulative trail deltas
                    float dr     = trail[i][0];
                    float dtheta = trail[i][1];
                    float dphi   = trail[i][2];

                    // Approximate: shift origin outward by deltas
                    Vector3 offset = symmetryAxis * dr * Mathf.Cos(dtheta)
                                   + xBasis * dr * Mathf.Sin(dtheta)
                                               * Mathf.Cos(dphi)
                                   + yBasis * dr * Mathf.Sin(dtheta)
                                               * Mathf.Sin(dphi);
                    Vector3 pos = prevPos + offset;

                    Gizmos.DrawLine(prevPos, pos);
                    Gizmos.DrawWireSphere(pos, 0.03f);
                    prevPos = pos;
                }
            }
        }

        static void DrawCircleGizmo(Vector3 center, Vector3 normal,
                                     float radius, int segments = 32)
        {
            Vector3 arb = Mathf.Abs(normal.x) < 0.9f
                          ? Vector3.right : Vector3.up;
            Vector3 right = Vector3.Cross(normal, arb).normalized;
            Vector3 forward = Vector3.Cross(normal, right);

            Vector3 prev = center + right * radius;
            for (int i = 1; i <= segments; i++)
            {
                float angle = (float)i / segments * 2 * Mathf.PI;
                Vector3 next = center
                    + right   * Mathf.Cos(angle) * radius
                    + forward * Mathf.Sin(angle) * radius;
                Gizmos.DrawLine(prev, next);
                prev = next;
            }
        }

        static void DrawCylinderGizmo(Vector3 center, Vector3 axis,
                                       float radius, float height)
        {
            Vector3 top = center + axis * height * 0.5f;
            Vector3 bot = center - axis * height * 0.5f;
            DrawCircleGizmo(top, axis, radius);
            DrawCircleGizmo(bot, axis, radius);

            // Vertical lines
            Vector3 arb = Mathf.Abs(axis.x) < 0.9f
                          ? Vector3.right : Vector3.up;
            Vector3 right = Vector3.Cross(axis, arb).normalized;
            for (int i = 0; i < 4; i++)
            {
                float angle = i * Mathf.PI / 2;
                Vector3 offset = Quaternion.AngleAxis(
                    angle * Mathf.Rad2Deg, axis) * right * radius;
                Gizmos.DrawLine(top + offset, bot + offset);
            }
        }
    }
}
```

### 4.2 — Single-Effect Test Button

Add a context menu to test one effect without running the whole pipeline:

```csharp
// Assets/Editor/VFXPipeline/SingleEffectTest.cs
using UnityEngine;
using UnityEditor;

namespace VFXPipeline
{
    public static class SingleEffectTest
    {
        [MenuItem("Assets/VFX Pipeline/Test Extract K", true)]
        static bool Validate()
        {
            var go = Selection.activeGameObject;
            return go != null &&
                   go.GetComponentInChildren<ParticleSystem>() != null;
        }

        [MenuItem("Assets/VFX Pipeline/Test Extract K")]
        static void TestExtract()
        {
            var prefab = Selection.activeGameObject;
            string path = AssetDatabase.GetAssetPath(prefab);

            // Simulate
            var sim = ParticleSimulator.Simulate(prefab, path);

            // Extract K
            var K = KinematicExtractor.Extract(sim);

            // Log results
            Debug.Log($"=== {prefab.name} ===");
            Debug.Log($"Duration: {sim.totalDuration:F2}s");
            Debug.Log($"Shape: {K.shape.type} (r={K.shape.r:F3}, h={K.shape.h:F3})");
            Debug.Log($"Axis: ({K.axis[0]:F2}, {K.axis[1]:F2}, {K.axis[2]:F2})");
            Debug.Log($"Origin: ({K.origin[0]:F2}, {K.origin[1]:F2}, {K.origin[2]:F2})");

            Debug.Log("Trail (Δr, Δθ, Δφ):");
            for (int i = 0; i < K.trail.Length; i++)
            {
                Debug.Log($"  t{i}: ({K.trail[i][0]:F4}, " +
                          $"{K.trail[i][1]:F4}, {K.trail[i][2]:F4})");
            }

            // Snapshot particle counts
            Debug.Log("Particle counts per step:");
            for (int i = 0; i < sim.snapshots.Length; i++)
            {
                Debug.Log($"  t{i} ({sim.snapshots[i].time:F3}s): " +
                          $"{sim.snapshots[i].particleCount} particles");
            }

            // Create debug visualizer in scene
            var debugObj = new GameObject($"DEBUG_{prefab.name}");
            var vis = debugObj.AddComponent<DebugVisualizer>();
            vis.symmetryAxis  = new Vector3(K.axis[0], K.axis[1], K.axis[2]);
            vis.emissionOrigin = new Vector3(K.origin[0], K.origin[1], K.origin[2]);
            vis.shape = K.shape;
            vis.trail = K.trail;

            Selection.activeGameObject = debugObj;
            SceneView.lastActiveSceneView?.FrameSelected();
        }
    }
}
```

### 4.3 — Snapshot Inspector Window

View particle clouds per time step:

```csharp
// Assets/Editor/VFXPipeline/SnapshotInspector.cs
using UnityEngine;
using UnityEditor;

namespace VFXPipeline
{
    public class SnapshotInspector : EditorWindow
    {
        SimulationResult currentSim;
        int selectedStep = 0;
        bool showPositions = true;
        bool showColors = true;
        float pointSize = 0.02f;

        [MenuItem("Tools/VFX Pipeline/Snapshot Inspector")]
        public static void Open() => GetWindow<SnapshotInspector>();

        void OnGUI()
        {
            if (currentSim == null)
            {
                EditorGUILayout.HelpBox(
                    "Right-click a prefab → VFX Pipeline → Test Extract K " +
                    "to populate this inspector.", MessageType.Info);
                return;
            }

            EditorGUILayout.LabelField($"Effect: {currentSim.prefabName}",
                                        EditorStyles.boldLabel);
            selectedStep = EditorGUILayout.IntSlider(
                "Time Step", selectedStep, 0, currentSim.timeSteps - 1);
            showPositions = EditorGUILayout.Toggle("Show Positions", showPositions);
            showColors    = EditorGUILayout.Toggle("Color Points", showColors);
            pointSize     = EditorGUILayout.Slider("Point Size", pointSize,
                                                    0.005f, 0.1f);

            var snap = currentSim.snapshots[selectedStep];
            EditorGUILayout.LabelField(
                $"Time: {snap.time:F3}s | Particles: {snap.particleCount}");

            SceneView.RepaintAll();
        }

        void OnEnable()
        {
            SceneView.duringSceneGui += DrawSnapshotGizmos;
        }

        void OnDisable()
        {
            SceneView.duringSceneGui -= DrawSnapshotGizmos;
        }

        void DrawSnapshotGizmos(SceneView sv)
        {
            if (currentSim == null) return;
            if (!showPositions) return;

            var snap = currentSim.snapshots[selectedStep];
            for (int i = 0; i < snap.particleCount; i++)
            {
                if (showColors && snap.colors != null)
                    Handles.color = snap.colors[i];
                else
                    Handles.color = Color.white;

                Handles.DotHandleCap(0, snap.positions[i],
                    Quaternion.identity, pointSize, EventType.Repaint);
            }
        }

        // Call this from SingleEffectTest to populate
        public void SetSimulation(SimulationResult sim)
        {
            currentSim = sim;
            selectedStep = 0;
            Repaint();
        }
    }
}
```

---

## 5. Smart Camera Placement for Frame Capture

The basic workflow places the camera at a fixed position. For diverse effects, this produces bad frames.

### Problem

```
Tall vertical effect (pillar of fire):    camera at (0,1.5,-4) → only sees the base
Tiny ground effect (magic circle):        camera at (0,1.5,-4) → effect is tiny dot
Wide horizontal effect (shockwave):       camera at (0,1.5,-4) → clips the edges
```

### Solution: Auto-Framing Based on Particle Bounds

```csharp
public static class SmartCameraPlacement
{
    /// <summary>
    /// Calculate camera position and FOV to frame all particles
    /// at a given time step.
    /// </summary>
    public static (Vector3 position, Quaternion rotation, float fov)
        CalculateCameraSetup(
            ParticleSnapshot[] snapshots,
            float padding = 1.3f)
    {
        // Compute bounding box across ALL time steps
        var allPos = snapshots
            .Where(s => s.particleCount > 0)
            .SelectMany(s => s.positions);

        if (!allPos.Any())
            return (new Vector3(0, 1.5f, -4), Quaternion.identity, 60f);

        Bounds bounds = new Bounds(allPos.First(), Vector3.zero);
        foreach (var p in allPos)
            bounds.Encapsulate(p);

        // Expand bounds by padding factor
        bounds.Expand(bounds.size * (padding - 1f));

        Vector3 center = bounds.center;
        float extent   = bounds.extents.magnitude;

        // Place camera to see the full bounds
        float fov      = 60f;
        float distance = extent / Mathf.Tan(fov * 0.5f * Mathf.Deg2Rad);
        distance = Mathf.Max(distance, 1f);

        // Camera looking at center, angled slightly above
        Vector3 camDir = new Vector3(0, 0.3f, -1f).normalized;
        Vector3 camPos = center - camDir * distance;

        Quaternion camRot = Quaternion.LookRotation(center - camPos);

        return (camPos, camRot, fov);
    }
}
```

Use this in FrameCapturer to auto-position the camera per effect.

---

## 6. Batch Processing & Performance

### How Long Does It Take?

Estimated per effect:

| Step | Time | Bottleneck |
|---|---|---|
| Instantiate + Simulate 8 steps | ~0.5s | `ps.Simulate()` |
| GetParticles × 8 | ~0.1s | Memory allocation |
| Frame capture × 8 | ~1.0s | RenderTexture + PNG encode |
| K extraction (PCA + trail) | ~0.05s | Math |
| S extraction (API call) | ~1.0s | Network latency |
| JSON write | ~0.01s | Disk |
| **Total per effect** | **~2.7s** | |

For 839 effects: **~38 minutes** (acceptable for one-time database build).

### Optimization: Skip Frame Capture Initially

Frame capture is the slowest part and V is optional. Run in two passes:

```csharp
// Pass 1: K + S only (fast)
await RepresentationBuilder.BuildAll(
    prefabFolder, outputDir, captureFrames: false);

// Pass 2: add frames later for effects that need V
await FrameCapturer.BatchCapture(outputDir + "/database.json");
```

### Optimization: Batch API Calls

Instead of one API call per effect, batch embeddings:

```csharp
// OpenAI embedding API supports batch input
public static async Task<float[][]> EmbedBatch(string[] texts)
{
    var payload = new
    {
        model = "text-embedding-3-small",
        input = texts  // array of strings — up to 2048 at once
    };

    // ... one API call, returns array of embeddings
}
```

Reduces 839 API calls → ~1 call (within the 2048 limit).

### Progress Tracking

```csharp
// Save progress so you can resume after crashes / interruptions
static HashSet<string> LoadProcessedEffects(string progressFile)
{
    if (!File.Exists(progressFile))
        return new HashSet<string>();
    return new HashSet<string>(File.ReadAllLines(progressFile));
}

static void MarkProcessed(string progressFile, string effectName)
{
    File.AppendAllText(progressFile, effectName + "\n");
}

// In pipeline loop:
var processed = LoadProcessedEffects("VFXData/progress.txt");
foreach (string guid in guids)
{
    string name = prefab.name;
    if (processed.Contains(name))
    {
        Debug.Log($"  ⏭ {name} (already processed)");
        continue;
    }

    // ... process ...

    MarkProcessed("VFXData/progress.txt", name);
}
```

---

## 7. Database Management & Versioning

### Database Schema

```json
{
  "version": "1.0",
  "buildDate": "2026-04-05T07:00:00Z",
  "unityVersion": "2022.3.48f1",
  "config": {
    "timeSteps": 8,
    "maxParticles": 2000,
    "embeddingModel": "text-embedding-3-small",
    "embeddingDim": 1536
  },
  "normalization": {
    "trailMean": [[0.12, 0.03, 0.01], ...],
    "trailStd":  [[0.45, 0.18, 0.22], ...],
    "durationMean": 1.85,
    "durationStd": 1.42
  },
  "effects": [
    { "id": "Fire_Burst_01", "S": {...}, "K": {...} },
    ...
  ]
}
```

### Why Store Normalization Stats In the Database

When you search, the query must be normalized with **the same stats** as the database. If you recompute stats ad-hoc, adding new effects changes all distances retroactively.

```csharp
// Compute after building all representations:
public static NormalizationStats ComputeStats(List<EffectRepresentation> effects)
{
    // Collect all trail deltas
    var allDeltas = effects
        .Where(e => e.K != null)
        .SelectMany(e => e.K.trail)
        .ToArray();

    // Mean and std per component (Δr, Δθ, Δφ)
    float[] mean = new float[3];
    float[] std  = new float[3];

    for (int c = 0; c < 3; c++)
    {
        var values = allDeltas.Select(d => d[c]).ToArray();
        mean[c] = values.Average();
        float variance = values.Average(v => (v - mean[c]) * (v - mean[c]));
        std[c] = Mathf.Sqrt(variance) + 1e-6f;
    }

    var durations = effects
        .Where(e => e.K != null)
        .Select(e => e.K.duration)
        .ToArray();

    return new NormalizationStats
    {
        trailMean    = mean,
        trailStd     = std,
        durationMean = durations.Average(),
        durationStd  = Mathf.Sqrt(durations.Average(
            d => (d - durations.Average()) * (d - durations.Average()))) + 1e-6f
    };
}
```

### Re-indexing After Adding New Effects

When you add new VFX assets:

```
1. Run pipeline on new prefabs only (use progress tracking)
2. Append to database.json
3. Recompute normalization stats from ALL effects
4. Re-normalize ALL trail values with new stats
5. Save updated database.json
```

Do NOT just normalize the new effects with the old stats — the distribution has changed.

---

## 8. In-Editor Search Tool

Once you have the database, build a search UI inside Unity:

```csharp
// Assets/Editor/VFXPipeline/VFXSearchWindow.cs
using UnityEngine;
using UnityEditor;
using System.Collections.Generic;
using System.Linq;
using System.IO;
using Newtonsoft.Json;
using System.Threading.Tasks;

namespace VFXPipeline
{
    public class VFXSearchWindow : EditorWindow
    {
        // Search state
        string searchQuery    = "";
        float  semanticWeight = 0.5f;
        float  kinematicWeight = 0.5f;
        int    topK           = 8;

        // Results
        List<SearchResult> results = new List<SearchResult>();

        // Database (loaded once)
        List<EffectRepresentation> database;
        bool dbLoaded = false;

        [MenuItem("Tools/VFX Pipeline/Search")]
        public static void Open() => GetWindow<VFXSearchWindow>("VFX Search");

        void OnGUI()
        {
            EditorGUILayout.LabelField("VFX Semantic Search",
                                        EditorStyles.boldLabel);

            // Load database button
            if (!dbLoaded)
            {
                if (GUILayout.Button("Load Database"))
                    LoadDatabase();
                return;
            }

            EditorGUILayout.LabelField($"Database: {database.Count} effects");
            EditorGUILayout.Space();

            // Search input
            searchQuery = EditorGUILayout.TextField("Search", searchQuery);

            EditorGUILayout.LabelField("Weights");
            semanticWeight  = EditorGUILayout.Slider("Semantic",
                                  semanticWeight, 0f, 1f);
            kinematicWeight = 1f - semanticWeight;
            EditorGUILayout.LabelField($"Kinematic: {kinematicWeight:F2}");

            topK = EditorGUILayout.IntSlider("Results", topK, 1, 20);

            if (GUILayout.Button("🔍 Search", GUILayout.Height(30)))
            {
                _ = RunSearch();
            }

            EditorGUILayout.Space();

            // Results
            if (results.Count > 0)
            {
                EditorGUILayout.LabelField("Results:", EditorStyles.boldLabel);
                foreach (var r in results)
                {
                    EditorGUILayout.BeginHorizontal("box");

                    EditorGUILayout.BeginVertical();
                    EditorGUILayout.LabelField(r.effectName,
                                                EditorStyles.boldLabel);
                    EditorGUILayout.LabelField(
                        $"Distance: {r.totalDistance:F4} " +
                        $"(S:{r.semanticDist:F3} K:{r.kinematicDist:F3})");
                    EditorGUILayout.LabelField(
                        $"Shape: {r.shape} | Dur: {r.duration:F1}s");
                    EditorGUILayout.EndVertical();

                    // Button to select the prefab in Project
                    if (GUILayout.Button("Select", GUILayout.Width(60)))
                    {
                        var obj = AssetDatabase.LoadAssetAtPath<GameObject>(
                            r.prefabPath);
                        if (obj != null)
                        {
                            Selection.activeObject = obj;
                            EditorGUIUtility.PingObject(obj);
                        }
                    }

                    // Button to preview in scene
                    if (GUILayout.Button("Preview", GUILayout.Width(60)))
                    {
                        PreviewEffect(r.prefabPath);
                    }

                    EditorGUILayout.EndHorizontal();
                }
            }
        }

        void LoadDatabase()
        {
            string path = "VFXData/Representations/database.json";
            if (!File.Exists(path))
            {
                Debug.LogError($"Database not found at {path}");
                return;
            }

            string json = File.ReadAllText(path);
            database = JsonConvert.DeserializeObject<
                List<EffectRepresentation>>(json);
            dbLoaded = true;
            Debug.Log($"Loaded {database.Count} effects");
        }

        async Task RunSearch()
        {
            if (string.IsNullOrWhiteSpace(searchQuery)) return;

            // Get query embedding
            var queryS = await SemanticClient.Extract(
                searchQuery, "user query");

            results.Clear();

            foreach (var effect in database)
            {
                if (effect.S?.embedding == null ||
                    effect.S.embedding.Length == 0)
                    continue;

                // Semantic distance
                float dS = CosineDistance(queryS.embedding, effect.S.embedding);

                // For text-only search, kinematic = 0
                float dK = 0f;

                float total = semanticWeight * dS + kinematicWeight * dK;

                results.Add(new SearchResult
                {
                    effectName    = effect.id,
                    prefabPath    = effect.prefabPath,
                    totalDistance  = total,
                    semanticDist  = dS,
                    kinematicDist = dK,
                    shape = effect.K?.shape?.type ?? "?",
                    duration = effect.K?.duration ?? 0f
                });
            }

            results = results.OrderBy(r => r.totalDistance)
                             .Take(topK).ToList();

            Repaint();
        }

        static float CosineDistance(float[] a, float[] b)
        {
            if (a.Length != b.Length) return 1f;
            float dot = 0, normA = 0, normB = 0;
            for (int i = 0; i < a.Length; i++)
            {
                dot   += a[i] * b[i];
                normA += a[i] * a[i];
                normB += b[i] * b[i];
            }
            float sim = dot / (Mathf.Sqrt(normA) * Mathf.Sqrt(normB) + 1e-9f);
            return 1f - sim;
        }

        static void PreviewEffect(string prefabPath)
        {
            // Remove any existing preview
            var old = GameObject.Find("_VFXPreview");
            if (old != null) Object.DestroyImmediate(old);

            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);
            if (prefab == null) return;

            var instance = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
            instance.name = "_VFXPreview";
            instance.transform.position = Vector3.zero;
            Selection.activeGameObject = instance;
            SceneView.lastActiveSceneView?.FrameSelected();
        }

        class SearchResult
        {
            public string effectName;
            public string prefabPath;
            public float  totalDistance;
            public float  semanticDist;
            public float  kinematicDist;
            public string shape;
            public float  duration;
        }
    }
}
```

---

## 9. Metadata Enrichment Workflow

Beyond automatic extraction, manually add metadata that improves search quality.

### CSV Metadata File

Create `VFXData/metadata.csv`:

```csv
name,description,tags,category,usage_context,color_primary
Fire_Burst_01,"Rapid expanding fire burst",fire;explosion;impact,Explosions,attack_hit,orange
Ice_Ring_03,"Slowly expanding frost ring on ground",ice;frost;aura,Auras,buff_area,blue
Magic_Glow_01,"Persistent glowing magical aura",magic;glow;energy,Auras,character_aura,purple
```

### Loading Metadata Into Pipeline

```csharp
public static Dictionary<string, EffectMetadata> LoadMetadata(string csvPath)
{
    var result = new Dictionary<string, EffectMetadata>();
    if (!File.Exists(csvPath)) return result;

    var lines = File.ReadAllLines(csvPath);
    // Skip header
    for (int i = 1; i < lines.Length; i++)
    {
        var parts = lines[i].Split(',');
        if (parts.Length < 2) continue;

        result[parts[0].Trim()] = new EffectMetadata
        {
            description   = parts.Length > 1 ? parts[1].Trim('"') : "",
            tags          = parts.Length > 2 ? parts[2].Split(';') : new string[0],
            category      = parts.Length > 3 ? parts[3] : "",
            usageContext  = parts.Length > 4 ? parts[4] : "",
            colorPrimary  = parts.Length > 5 ? parts[5] : ""
        };
    }
    return result;
}
```

When this metadata exists, use it **instead of** GPT-4o-mini for description standardization — human-written metadata is more accurate.

---

## 10. Testing & Validation

### 10.1 — Sanity Checks

After extracting K for your entire database, run these automated checks:

```csharp
public static void ValidateDatabase(List<EffectRepresentation> db)
{
    int issues = 0;

    foreach (var effect in db)
    {
        // Check: K exists
        if (effect.K == null)
        {
            Debug.LogWarning($"{effect.id}: K is null");
            issues++; continue;
        }

        // Check: trail has correct length
        if (effect.K.trail.Length != 8)
        {
            Debug.LogWarning($"{effect.id}: trail length = " +
                             $"{effect.K.trail.Length}, expected 8");
            issues++;
        }

        // Check: shape radius > 0
        if (effect.K.shape.r <= 0)
        {
            Debug.LogWarning($"{effect.id}: shape.r = {effect.K.shape.r}");
            issues++;
        }

        // Check: duration is reasonable
        if (effect.K.duration <= 0 || effect.K.duration > 20)
        {
            Debug.LogWarning($"{effect.id}: duration = {effect.K.duration}");
            issues++;
        }

        // Check: all trail values are finite
        foreach (var step in effect.K.trail)
        {
            if (step.Any(v => float.IsNaN(v) || float.IsInfinity(v)))
            {
                Debug.LogWarning($"{effect.id}: NaN/Inf in trail");
                issues++; break;
            }
        }

        // Check: S embedding exists and has correct dimension
        if (effect.S?.embedding == null || effect.S.embedding.Length == 0)
        {
            Debug.LogWarning($"{effect.id}: S embedding is empty");
            issues++;
        }

        // Check: axis is unit vector
        if (effect.K.axis != null)
        {
            float axisLen = Mathf.Sqrt(
                effect.K.axis.Sum(v => v * v));
            if (Mathf.Abs(axisLen - 1f) > 0.01f)
            {
                Debug.LogWarning($"{effect.id}: axis not normalized " +
                                 $"(length={axisLen:F3})");
                issues++;
            }
        }
    }

    Debug.Log($"Validation complete: {issues} issues in {db.Count} effects");
}
```

### 10.2 — Retrieval Quality Test

Manually create a small test set of "query → expected top result" pairs:

```csharp
// Test cases: (query, expected_top_result_name)
var testCases = new (string query, string expected)[]
{
    ("fire explosion", "Fire_Burst_01"),
    ("ice aura",       "Ice_Ring_03"),
    ("healing circle", "Regen_Ring_02"),
    ("sword slash",    "Slash_Effect_01"),
};

int correct = 0;
foreach (var (query, expected) in testCases)
{
    var results = await Search(query, database, topK: 5);
    if (results.Any(r => r.effectName == expected))
        correct++;
    else
        Debug.LogWarning($"Query '{query}': expected '{expected}' " +
                         $"not in top 5. Got: {string.Join(", ",
                         results.Select(r => r.effectName))}");
}
Debug.Log($"Retrieval accuracy: {correct}/{testCases.Length}");
```

### 10.3 — K Distance Sanity

Effects from the same artwork should have smaller K distance than effects from different artworks (the paper validated this with p < 0.001):

```csharp
public static void TestKinematicConsistency(List<EffectRepresentation> db)
{
    float withinSum = 0; int withinCount = 0;
    float acrossSum = 0; int acrossCount = 0;

    for (int i = 0; i < db.Count; i++)
    {
        for (int j = i + 1; j < db.Count; j++)
        {
            if (db[i].K == null || db[j].K == null) continue;

            float dk = KinematicDistance(db[i].K, db[j].K);

            if (db[i].artworkName == db[j].artworkName)
            { withinSum += dk; withinCount++; }
            else
            { acrossSum += dk; acrossCount++; }
        }
    }

    float withinMean = withinSum / Mathf.Max(withinCount, 1);
    float acrossMean = acrossSum / Mathf.Max(acrossCount, 1);

    Debug.Log($"Mean K distance WITHIN artworks: {withinMean:F4} " +
              $"(n={withinCount})");
    Debug.Log($"Mean K distance ACROSS artworks: {acrossMean:F4} " +
              $"(n={acrossCount})");
    Debug.Log($"Ratio (across/within): {acrossMean / withinMean:F2}x");
    // Should be > 1.0 — ideally > 2.0
}
```

---

## 11. Suggested Development Order

For your graduate project, build in this order:

```
Phase A — Core Pipeline (Week 1–2)
  ☐ ParticleSimulator.cs (Phase 1 from unity_workflow.md)
  ☐ KinematicExtractor.cs (Phase 3)
  ☐ SingleEffectTest.cs (debug tool)
  ☐ DebugVisualizer.cs (see and validate results)
  ☐ Test on 5–10 hand-picked effects across categories

Phase B — Semantic + Database  (Week 3)
  ☐ SemanticClient.cs (Phase 4, API-based)
  ☐ RepresentationBuilder.cs (Phase 5)
  ☐ Run on full dataset (839 effects)
  ☐ ValidateDatabase() sanity checks
  ☐ TestKinematicConsistency() verification

Phase C — Search (Week 4)
  ☐ Distance metric implementation (search.cs)
  ☐ VFXSearchWindow.cs (in-editor search UI)
  ☐ Retrieval quality test with manual test cases

Phase D — Enhancements (Week 5–6)
  ☐ Color trajectory extraction
  ☐ Edge case handling (sub-emitters, looping)
  ☐ Smart camera placement + frame capture
  ☐ Metadata CSV enrichment

Phase E — Evaluation (Week 7–8)
  ☐ User study design
  ☐ Full system integration
  ☐ Quantitative metrics + qualitative feedback
```

---

*Supplementary workflow — April 2026*
