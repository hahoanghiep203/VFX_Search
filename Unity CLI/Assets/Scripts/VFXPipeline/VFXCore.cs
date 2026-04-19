using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;
using UnityEngine.VFX;

namespace VFXPipeline
{
    // --- DATA MODELS ---

    [Serializable]
    public class SamplingSettings
    {
        public int sampleCount = 8;
        public float maxDuration = 2f;
        public int randomSeed = 42;
    }

    [Serializable]
    public class CaptureSettings
    {
        public int resolution = 512;
        public int viewCount = 8;
        public float cameraDistance = 5f;
        public float cameraHeight = 2f;
        public Color backgroundColor = Color.black;
    }

    [Serializable]
    public struct SerializableVector3
    {
        public float x, y, z;
        public SerializableVector3(Vector3 v) { x = v.x; y = v.y; z = v.z; }
        public Vector3 ToVector3() => new Vector3(x, y, z);
    }

    [Serializable]
    public struct SerializableColor
    {
        public float r, g, b, a;
        public SerializableColor(Color c) { r = c.r; g = c.g; b = c.b; a = c.a; }
        public Color ToColor() => new Color(r, g, b, a);
    }

    [Serializable]
    public class ParticleSnapshot
    {
        public float time;
        public int particleCount;
        public List<SerializableVector3> positions = new List<SerializableVector3>();
        public List<SerializableColor> colors = new List<SerializableColor>();
        public List<float> sizes = new List<float>();
    }

    [Serializable]
    public class ComponentSamplingResult
    {
        public string componentId;
        public string systemName;
        public List<ParticleSnapshot> snapshots = new List<ParticleSnapshot>();
        public float averageParticleCount;
    }

    [Serializable]
    public class SamplingResult
    {
        public string prefabName;
        public string prefabPath;
        public float duration;
        public int particleSystemCount;
        public int snapshotCount;
        public bool usedProgressiveMode;
        public List<ParticleSnapshot> snapshots = new List<ParticleSnapshot>();
        public List<ComponentSamplingResult> componentSamples = new List<ComponentSamplingResult>();
        public float averageParticleCount;
        public string sampledAt;
    }

    [Serializable]
    public class ShapeData
    {
        public string type;
        public float radius;
        public float height;
    }

    [Serializable]
    public class KinematicRepresentation
    {
        public ShapeData shape;
        public Vector3 symmetryAxis;
        public List<Vector3> centerTrail = new List<Vector3>();
        public List<Color> colorTrail = new List<Color>();
        public float duration;
        public Vector3 origin;
        public List<KinematicComponentRepresentation> components = new List<KinematicComponentRepresentation>();
    }

    [Serializable]
    public class KinematicComponentRepresentation
    {
        public string id;
        public ShapeData shape;
        public Vector3 symmetryAxis;
        public List<Vector3> centerTrail = new List<Vector3>();
        public List<Color> colorTrail = new List<Color>();
        public Vector3 origin;
        public float averageParticleCount;
    }

    [Serializable]
    public class SemanticRepresentation
    {
        public string description;
        public float[] embedding = new float[1536];
    }

    [Serializable]
    public class VFXRepresentation
    {
        public string prefabName;
        public string prefabPath;
        public SemanticRepresentation S;
        public KinematicRepresentation K;
        public string timestamp;
    }

    // --- CORE LOGIC ---

    public static class VFXCore
    {
        // SAMPLING LOGIC
        public static SamplingResult Sample(GameObject prefab, SamplingSettings settings)
        {
            var instance = UnityEngine.Object.Instantiate(prefab, Vector3.zero, Quaternion.identity);
            instance.hideFlags = HideFlags.HideAndDontSave;
            try { return SampleInstance(instance, settings); }
            finally { UnityEngine.Object.DestroyImmediate(instance); }
        }

        public static SamplingResult SampleInstance(GameObject instance, SamplingSettings settings)
        {
            if (instance == null) return null;
            
            // ── Step 0: Stop and Clear everything first ──
            // This prevents the "Setting random seed while system is still playing" error
            var allVFX = instance.GetComponentsInChildren<Component>(true);
            foreach (var comp in allVFX)
            {
                if (comp is ParticleSystem ps)
                {
                    ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
                    ps.Clear(true);
                }
                else if (comp is VisualEffect vfx)
                {
                    vfx.Stop();
                }
            }

            // Now it is safe to set seeds and play
            foreach (var comp in allVFX)
            {
                if (comp is ParticleSystem ps) 
                { 
                    ps.gameObject.SetActive(true); 
                    ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
                    ps.Clear(true);
                }
                else if (comp is VisualEffect vfx) { vfx.gameObject.SetActive(true); vfx.Play(); }
            }

            var systems = instance.GetComponentsInChildren<ParticleSystem>(true);
// ...existing code...
            if (systems == null || systems.Length == 0)
            {
                return new SamplingResult { prefabName = instance.name, prefabPath = "SceneInstance", duration = 1f };
            }

            PrepareForSimulation(systems, settings.randomSeed);
            float totalDuration = CalculateDuration(systems, settings.maxDuration);
            bool useProgressive = HasSubEmitters(systems);
            float[] sampleTimes = ComputeSampleTimes(totalDuration, settings.sampleCount);

            var snapshots = new List<ParticleSnapshot>();
            var componentSamples = new List<ComponentSamplingResult>();
            for (int i = 0; i < systems.Length; i++)
            {
                var system = systems[i];
                componentSamples.Add(new ComponentSamplingResult
                {
                    componentId = BuildComponentId(instance.transform, system.transform, i),
                    systemName = system.name,
                });
            }

            float totalParticles = 0f;

            for (int i = 0; i < sampleTimes.Length; i++)
            {
                float t = sampleTimes[i];

                var snapshot = new ParticleSnapshot { time = t };
                for (int c = 0; c < systems.Length; c++)
                {
                    var compSnapshot = CollectSnapshot(systems[c], t, useProgressive);
                    componentSamples[c].snapshots.Add(compSnapshot);

                    snapshot.particleCount += compSnapshot.particleCount;
                    snapshot.positions.AddRange(compSnapshot.positions);
                    snapshot.colors.AddRange(compSnapshot.colors);
                    snapshot.sizes.AddRange(compSnapshot.sizes);
                }

                snapshots.Add(snapshot);
                totalParticles += snapshot.particleCount;
            }

            foreach (var comp in componentSamples)
            {
                if (comp.snapshots.Count == 0)
                {
                    comp.averageParticleCount = 0f;
                    continue;
                }

                float compTotal = 0f;
                foreach (var s in comp.snapshots) compTotal += s.particleCount;
                comp.averageParticleCount = compTotal / comp.snapshots.Count;
            }

            return new SamplingResult
            {
                prefabName = instance.name,
                prefabPath = "SceneInstance",
                duration = totalDuration,
                particleSystemCount = systems.Length,
                snapshotCount = snapshots.Count,
                usedProgressiveMode = useProgressive,
                snapshots = snapshots,
                componentSamples = componentSamples,
                averageParticleCount = snapshots.Count > 0 ? totalParticles / snapshots.Count : 0f,
                sampledAt = System.DateTime.UtcNow.ToString("o")
            };
        }

        private static void PrepareForSimulation(ParticleSystem[] systems, int seed)
        {
            foreach (var ps in systems)
            {
                ps.randomSeed = (uint)seed;
                ps.useAutoRandomSeed = false;
                var main = ps.main;
                main.playOnAwake = false;
                ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
                ps.Clear(true);
            }
        }

        private static float CalculateDuration(ParticleSystem[] systems, float maxDuration)
        {
            float maxDur = 0f;
            foreach (var ps in systems)
            {
                var main = ps.main;
                float lifetime = GetMaxValue(main.startLifetime);
                float delay = GetMaxValue(main.startDelay);
                float dur = main.loop ? main.duration + lifetime : main.duration + lifetime + delay;
                maxDur = Mathf.Max(maxDur, dur);
            }
            return Mathf.Min(maxDur, maxDuration);
        }

        private static bool HasSubEmitters(ParticleSystem[] systems)
        {
            return systems.Any(ps => ps.subEmitters.enabled && ps.subEmitters.subEmittersCount > 0);
        }

        private static float[] ComputeSampleTimes(float duration, int count)
        {
            float[] times = new float[count];
            for (int i = 0; i < count; i++) times[i] = duration / count * (i + 0.5f);
            return times;
        }

        private static string BuildComponentId(Transform root, Transform node, int index)
        {
            var parts = new List<string>();
            var current = node;
            while (current != null && current != root)
            {
                var safeName = current.name.Replace(" ", "_").Replace("/", "_");
                parts.Add(safeName);
                current = current.parent;
            }

            parts.Reverse();
            string path = string.Join(".", parts);
            if (string.IsNullOrWhiteSpace(path))
            {
                path = $"Component_{index}";
            }
            return path;
        }

        private static ParticleSnapshot CollectSnapshot(ParticleSystem ps, float t, bool progressive)
        {
            var snapshot = new ParticleSnapshot { time = t };

            if (progressive) { /* Simplified for brevity: in real use, step simulation */ }
            ps.Simulate(t, false);
            var particles = new ParticleSystem.Particle[ps.main.maxParticles];
            int count = ps.GetParticles(particles);
            snapshot.particleCount += count;
            for (int i = 0; i < count; i++)
            {
                snapshot.positions.Add(new SerializableVector3(ps.transform.TransformPoint(particles[i].position)));
                snapshot.colors.Add(new SerializableColor(particles[i].startColor));
                snapshot.sizes.Add(particles[i].startSize);
            }

            return snapshot;
        }

        private static float GetMaxValue(UnityEngine.ParticleSystem.MinMaxCurve curve)
        {
            return curve.constant; // Simplified
        }

        // KINEMATIC PIPELINE
        public static KinematicRepresentation ProcessKinematic(SamplingResult res)
        {
            if (res == null || res.snapshots.Count == 0) return null;
            var k = new KinematicRepresentation { duration = res.duration };

            if (res.componentSamples != null)
            {
                foreach (var sample in res.componentSamples)
                {
                    if (sample == null || sample.snapshots == null || sample.snapshots.Count == 0) continue;

                    var comp = new KinematicComponentRepresentation
                    {
                        id = string.IsNullOrWhiteSpace(sample.componentId) ? "Main" : sample.componentId,
                        averageParticleCount = sample.averageParticleCount,
                    };

                    var firstComp = sample.snapshots.FirstOrDefault(s => s.particleCount > 0);
                    comp.origin = firstComp != null ? ComputeCenterOfMass(firstComp) : Vector3.zero;

                    foreach (var s in sample.snapshots)
                    {
                        comp.centerTrail.Add(ComputeCenterOfMass(s));
                        comp.colorTrail.Add(ComputeAverageColor(s));
                    }

                    var mergedComp = MergeSnapshots(sample.snapshots);
                    if (mergedComp.particleCount > 3)
                    {
                        var pcaComp = ComputePCA(mergedComp);
                        comp.symmetryAxis = pcaComp.axis;
                        comp.shape = ClassifyShape(mergedComp, comp.origin, comp.symmetryAxis);
                    }
                    else
                    {
                        comp.symmetryAxis = EstimateAxisFromTrail(comp.centerTrail, Vector3.up);
                        comp.shape = BuildFallbackShapeFromTrail(comp.centerTrail, comp.origin);
                    }

                    k.components.Add(comp);
                }
            }
            
            var first = res.snapshots.FirstOrDefault(s => s.particleCount > 0);
            k.origin = first != null ? ComputeCenterOfMass(first) : Vector3.zero;

            foreach (var s in res.snapshots)
            {
                k.centerTrail.Add(ComputeCenterOfMass(s));
                k.colorTrail.Add(ComputeAverageColor(s));
            }

            var merged = MergeSnapshots(res.snapshots);
            if (merged.particleCount > 3)
            {
                var pca = ComputePCA(merged);
                k.symmetryAxis = pca.axis;
                k.shape = ClassifyShape(merged, k.origin, k.symmetryAxis);
            }
            else
            {
                k.symmetryAxis = EstimateAxisFromTrail(k.centerTrail, Vector3.up);
                k.shape = BuildFallbackShapeFromTrail(k.centerTrail, k.origin);
            }

            // Backward compatible fallback when component extraction failed.
            if (k.components.Count == 0)
            {
                k.components.Add(new KinematicComponentRepresentation
                {
                    id = "Main",
                    shape = k.shape,
                    symmetryAxis = k.symmetryAxis,
                    centerTrail = new List<Vector3>(k.centerTrail),
                    colorTrail = new List<Color>(k.colorTrail),
                    origin = k.origin,
                    averageParticleCount = res.averageParticleCount,
                });
            }

            return k;
        }

        private static Vector3 ComputeCenterOfMass(ParticleSnapshot s)
        {
            if (s.particleCount == 0) return Vector3.zero;
            Vector3 sum = Vector3.zero;
            foreach (var p in s.positions) sum += p.ToVector3();
            return sum / s.particleCount;
        }

        private static Color ComputeAverageColor(ParticleSnapshot s)
        {
            if (s.particleCount == 0) return Color.clear;
            float r=0, g=0, b=0, a=0;
            foreach (var c in s.colors) { r+=c.r; g+=c.g; b+=c.b; a+=c.a; }
            return new Color(r/s.particleCount, g/s.particleCount, b/s.particleCount, a/s.particleCount);
        }

        private static ParticleSnapshot MergeSnapshots(List<ParticleSnapshot> snapshots)
        {
            var merged = new ParticleSnapshot();
            if (snapshots == null || snapshots.Count == 0) return merged;

            foreach (var s in snapshots)
            {
                if (s == null || s.particleCount == 0) continue;
                merged.particleCount += s.particleCount;
                merged.positions.AddRange(s.positions);
                merged.colors.AddRange(s.colors);
                merged.sizes.AddRange(s.sizes);
                merged.time = s.time;
            }

            return merged;
        }

        private static Vector3 EstimateAxisFromTrail(List<Vector3> trail, Vector3 fallback)
        {
            if (trail == null || trail.Count < 2) return fallback;

            Vector3 net = Vector3.zero;
            for (int i = 1; i < trail.Count; i++)
                net += (trail[i] - trail[i - 1]);

            return net.sqrMagnitude > 1e-6f ? net.normalized : fallback;
        }

        private static ShapeData BuildFallbackShapeFromTrail(List<Vector3> trail, Vector3 origin)
        {
            if (trail == null || trail.Count == 0)
                return new ShapeData { type = "sphere", radius = 0f, height = 0f };

            float maxR = 0f;
            float maxH = 0f;

            foreach (var point in trail)
            {
                Vector3 rel = point - origin;
                float radial = Mathf.Sqrt(rel.x * rel.x + rel.z * rel.z);
                maxR = Mathf.Max(maxR, radial);
                maxH = Mathf.Max(maxH, Mathf.Abs(rel.y));
            }

            float ratio = maxH / (maxR + 0.001f);
            string type = ratio < 0.3f ? "circle" : (ratio > 1.5f ? "cylinder" : "sphere");
            return new ShapeData { type = type, radius = maxR, height = maxH };
        }

        private static (Vector3 axis, float var) ComputePCA(ParticleSnapshot s)
        {
            Vector3 mean = ComputeCenterOfMass(s);
            float c00=0, c01=0, c02=0, c11=0, c12=0, c22=0;
            foreach (var p in s.positions)
            {
                Vector3 v = p.ToVector3() - mean;
                c00 += v.x*v.x; c01 += v.x*v.y; c02 += v.x*v.z;
                c11 += v.y*v.y; c12 += v.y*v.z; c22 += v.z*v.z;
            }
            Vector3 ev = Vector3.up;
            for (int i=0; i<10; i++)
            {
                ev = new Vector3(c00*ev.x+c01*ev.y+c02*ev.z, c01*ev.x+c11*ev.y+c12*ev.z, c02*ev.x+c12*ev.y+c22*ev.z).normalized;
            }
            return (ev, 0f);
        }

        private static ShapeData ClassifyShape(ParticleSnapshot s, Vector3 origin, Vector3 axis)
        {
            Vector3 xB = Vector3.Cross(axis, Vector3.up).normalized;
            if (xB.sqrMagnitude < 0.01f) xB = Vector3.Cross(axis, Vector3.right).normalized;
            Vector3 yB = Vector3.Cross(axis, xB).normalized;

            float maxR = 0, maxH = 0;
            foreach (var p in s.positions)
            {
                Vector3 rel = p.ToVector3() - origin;
                float h = Mathf.Abs(Vector3.Dot(rel, axis));
                float r = Mathf.Sqrt(Mathf.Pow(Vector3.Dot(rel, xB), 2) + Mathf.Pow(Vector3.Dot(rel, yB), 2));
                maxR = Mathf.Max(maxR, r);
                maxH = Mathf.Max(maxH, h);
            }
            float ratio = maxH / (maxR + 0.001f);
            string type = ratio < 0.3f ? "circle" : (ratio > 1.5f ? "cylinder" : "sphere");
            return new ShapeData { type = type, radius = maxR, height = maxH };
        }

        // SEMANTIC PIPELINE
        public static SemanticRepresentation ProcessSemantic(string name, string[] frames)
        {
            return new SemanticRepresentation { 
                description = $"VFX {name} captured in {frames?.Length ?? 0} frames.",
                embedding = new float[1536] 
            };
        }

        // FRAME CAPTURE
        public static string CaptureSingleFrame(GameObject instance, Camera cam, RenderTexture rt, string path, int viewIndex, int viewCount, CaptureSettings cSet)
        {
            float angle = (Mathf.PI * 2f * viewIndex) / viewCount;
            cam.transform.position = new Vector3(Mathf.Sin(angle) * cSet.cameraDistance, cSet.cameraHeight, -Mathf.Cos(angle) * cSet.cameraDistance);
            cam.transform.LookAt(instance.transform.position);
            
            RenderFrame(cam, rt, path);
            return path;
        }

        private static void RenderFrame(Camera cam, RenderTexture rt, string path)
        {
            // Use URP's specific render call to ensure the background/skybox is actually rendered
            if (UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline is UnityEngine.Rendering.Universal.UniversalRenderPipelineAsset)
            {
                // In newer URP versions, RenderSingleCamera requires the ScriptableRenderContext.
                // Since we are in a static method, we can't easily get the context.
                // We fall back to cam.Render() but ensure the camera is configured correctly in the Manager.
                cam.Render();
            }
            else
            {
                cam.Render();
            }

            RenderTexture.active = rt;
            // Use RGBA32 to preserve the alpha channel for transparency
            Texture2D tex = new Texture2D(rt.width, rt.height, TextureFormat.RGBA32, false);
            tex.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0);
            tex.Apply();
            File.WriteAllBytes(path, tex.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(tex);
            RenderTexture.active = null;
        }
    }
}
