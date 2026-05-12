using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEngine;
using UnityEngine.VFX;
#if UNITY_EDITOR
using UnityEditor;
#endif

namespace VFXPipeline
{
    [Serializable]
    public class MultiCaptureSettings
    {
        public int frameCount = 8;
        public float duration = 2f;
        public string schemaVersion = "1.0-multicomponent";
    }

    public class CapturedComponent
    {
        public string id;
        public string type;
        public string role;

        public Component sourceComponent;
        public Transform sourceTransform;
        public Renderer sourceRenderer;

        public JObject staticBlock;
        public List<string> frameSchema = new List<string>();
        public List<JObject> frames = new List<JObject>();
    }

    public static class VFXMultiCapture
    {
        // ────────────────────────── Discovery ──────────────────────────

        public static List<CapturedComponent> Discover(GameObject root)
        {
            var list = new List<CapturedComponent>();
            CollectFrom(root.transform, root.transform, list);
            return list;
        }

        private static void CollectFrom(Transform root, Transform t, List<CapturedComponent> list)
        {
            var ps = t.GetComponent<ParticleSystem>();
            if (ps != null) list.Add(BuildParticleSystem(root, t, ps));

            var vfx = t.GetComponent<VisualEffect>();
            if (vfx != null) list.Add(BuildVfxGraph(root, t, vfx));

            var light = t.GetComponent<Light>();
            if (light != null) list.Add(BuildLight(root, t, light));

            var trail = t.GetComponent<TrailRenderer>();
            if (trail != null) list.Add(BuildTrail(root, t, trail));

            // Plain mesh — skip if a ParticleSystem owns the renderer
            if (ps == null)
            {
                var mr = t.GetComponent<MeshRenderer>();
                var mf = t.GetComponent<MeshFilter>();
                if (mr != null && mf != null && mf.sharedMesh != null)
                    list.Add(BuildMesh(root, t, mf, mr));
            }

            var smr = t.GetComponent<SkinnedMeshRenderer>();
            if (smr != null && smr.sharedMesh != null)
                list.Add(BuildSkinnedMesh(root, t, smr));

            for (int i = 0; i < t.childCount; i++)
                CollectFrom(root, t.GetChild(i), list);
        }

        // ────────────────────────── Static block builders ──────────────────────────

        private static CapturedComponent BuildParticleSystem(Transform root, Transform t, ParticleSystem ps)
        {
            var main = ps.main;
            var psr = ps.GetComponent<ParticleSystemRenderer>();

            var modules = new JObject
            {
                ["noise"] = ps.noise.enabled,
                ["trails"] = ps.trails.enabled,
                ["collision"] = ps.collision.enabled,
                ["subEmitters"] = ps.subEmitters.enabled,
                ["colorOverLifetime"] = ps.colorOverLifetime.enabled,
                ["sizeOverLifetime"] = ps.sizeOverLifetime.enabled,
                ["velocityOverLifetime"] = ps.velocityOverLifetime.enabled,
                ["forceOverLifetime"] = ps.forceOverLifetime.enabled,
                ["rotationOverLifetime"] = ps.rotationOverLifetime.enabled,
                ["inheritVelocity"] = ps.inheritVelocity.enabled,
                ["externalForces"] = ps.externalForces.enabled,
                ["limitVelocityOverLifetime"] = ps.limitVelocityOverLifetime.enabled
            };

            var staticBlock = new JObject
            {
                ["emissionShape"] = ps.shape.enabled ? ps.shape.shapeType.ToString() : "none",
                ["simulationSpace"] = main.simulationSpace.ToString(),
                ["gravityScale"] = R3(MaxOf(main.gravityModifier)),
                ["startLifetime"] = R3(MaxOf(main.startLifetime)),
                ["startSize"] = R3(MaxOf(main.startSize)),
                ["startColor"] = ColorRGBA(main.startColor.color),
                ["maxParticles"] = main.maxParticles,
                ["rendererMode"] = psr != null ? psr.renderMode.ToString() : "billboard",
                ["modules"] = modules,
                ["materialFlags"] = MaterialFlagsFromRenderer(psr)
            };

            return new CapturedComponent
            {
                id = BuildId(root, t),
                type = "particleSystem",
                role = InferRole("particleSystem", t.name),
                sourceComponent = ps,
                sourceTransform = t,
                sourceRenderer = psr,
                staticBlock = staticBlock,
                frameSchema = new List<string> { "t", "pos", "scale", "aabb", "emissive", "alpha", "count", "velocity" }
            };
        }

        private static CapturedComponent BuildVfxGraph(Transform root, Transform t, VisualEffect vfx)
        {
            string guid = "";
            string assetName = "";
            if (vfx.visualEffectAsset != null)
            {
                assetName = vfx.visualEffectAsset.name;
#if UNITY_EDITOR
                string path = AssetDatabase.GetAssetPath(vfx.visualEffectAsset);
                if (!string.IsNullOrEmpty(path)) guid = AssetDatabase.AssetPathToGUID(path);
#endif
            }

            var exposed = new JObject();
            var exposedTypes = new JObject();
#if UNITY_EDITOR
            if (vfx.visualEffectAsset != null)
            {
                var props = new List<VFXExposedProperty>();
                vfx.visualEffectAsset.GetExposedProperties(props);
                foreach (var p in props)
                {
                    if (p.type == null) continue;
                    exposedTypes[p.name] = p.type.Name;
                    try
                    {
                        if (p.type == typeof(float)) exposed[p.name] = R3(vfx.GetFloat(p.name));
                        else if (p.type == typeof(int)) exposed[p.name] = vfx.GetInt(p.name);
                        else if (p.type == typeof(bool)) exposed[p.name] = vfx.GetBool(p.name);
                        else if (p.type == typeof(uint)) exposed[p.name] = (long)vfx.GetUInt(p.name);
                        else if (p.type == typeof(Vector2)) exposed[p.name] = Vec2(vfx.GetVector2(p.name));
                        else if (p.type == typeof(Vector3)) exposed[p.name] = Vec3(vfx.GetVector3(p.name));
                        else if (p.type == typeof(Vector4)) exposed[p.name] = ColorRGBA(vfx.GetVector4(p.name));
                    }
                    catch { /* unsupported types skipped */ }
                }
            }
#endif

            var renderer = vfx.GetComponent<Renderer>();

            var staticBlock = new JObject
            {
                ["assetGUID"] = guid,
                ["assetName"] = assetName,
                ["outputType"] = "unknown",
                ["systemNames"] = new JArray(),
                ["dataTier"] = 1,
                ["hasGraphicsBufferOutput"] = false,
                ["exposedParamsHash"] = ShortHash(exposed.ToString(Formatting.None)),
                ["exposedParams"] = exposed,
                ["exposedParamTypes"] = exposedTypes,
                ["materialFlags"] = MaterialFlagsFromRenderer(renderer)
            };

            return new CapturedComponent
            {
                id = BuildId(root, t),
                type = "vfxGraph",
                role = InferRole("vfxGraph", t.name),
                sourceComponent = vfx,
                sourceTransform = t,
                sourceRenderer = renderer,
                staticBlock = staticBlock,
                frameSchema = new List<string> { "t", "pos", "scale", "aabb", "emissive", "alpha", "count" }
            };
        }

        private static CapturedComponent BuildMesh(Transform root, Transform t, MeshFilter mf, MeshRenderer mr)
        {
            var staticBlock = MeshFingerprint(mf.sharedMesh, false, t.GetComponent<Animator>() != null);
            staticBlock["materialFlags"] = MaterialFlagsFromRenderer(mr);

            return new CapturedComponent
            {
                id = BuildId(root, t),
                type = "mesh",
                role = InferRole("mesh", t.name),
                sourceComponent = mf,
                sourceTransform = t,
                sourceRenderer = mr,
                staticBlock = staticBlock,
                frameSchema = new List<string> { "t", "pos", "scale", "aabb", "emissive", "alpha" }
            };
        }

        private static CapturedComponent BuildSkinnedMesh(Transform root, Transform t, SkinnedMeshRenderer smr)
        {
            var staticBlock = MeshFingerprint(smr.sharedMesh, true, t.GetComponentInParent<Animator>() != null);
            staticBlock["materialFlags"] = MaterialFlagsFromRenderer(smr);

            return new CapturedComponent
            {
                id = BuildId(root, t),
                type = "mesh",
                role = InferRole("mesh", t.name),
                sourceComponent = smr,
                sourceTransform = t,
                sourceRenderer = smr,
                staticBlock = staticBlock,
                frameSchema = new List<string> { "t", "pos", "scale", "aabb", "emissive", "alpha" }
            };
        }

        private static CapturedComponent BuildLight(Transform root, Transform t, Light light)
        {
            var staticBlock = new JObject
            {
                ["lightType"] = light.type.ToString(),
                ["range"] = R3(light.range),
                ["coneAngle"] = light.type == LightType.Spot ? (JToken)R3(light.spotAngle) : JValue.CreateNull(),
                ["innerSpotAngle"] = light.type == LightType.Spot ? (JToken)R3(light.innerSpotAngle) : JValue.CreateNull(),
                ["castShadows"] = light.shadows != LightShadows.None,
                ["mode"] = light.lightmapBakeType.ToString(),
                ["temperature"] = light.useColorTemperature ? (JToken)R3(light.colorTemperature) : JValue.CreateNull()
            };

            return new CapturedComponent
            {
                id = BuildId(root, t),
                type = "light",
                role = "flash",
                sourceComponent = light,
                sourceTransform = t,
                sourceRenderer = null,
                staticBlock = staticBlock,
                frameSchema = new List<string> { "t", "pos", "scale", "aabb", "emissive", "alpha", "intensity" }
            };
        }

        private static CapturedComponent BuildTrail(Transform root, Transform t, TrailRenderer trail)
        {
            float widthStart = trail.widthCurve != null && trail.widthCurve.length > 0
                ? trail.widthCurve.keys[0].value * trail.widthMultiplier
                : trail.startWidth * trail.widthMultiplier;
            float widthEnd = trail.widthCurve != null && trail.widthCurve.length > 0
                ? trail.widthCurve.keys[trail.widthCurve.length - 1].value * trail.widthMultiplier
                : trail.endWidth * trail.widthMultiplier;
            float widthPeak = widthStart;
            if (trail.widthCurve != null)
                foreach (var k in trail.widthCurve.keys)
                    if (k.value * trail.widthMultiplier > widthPeak)
                        widthPeak = k.value * trail.widthMultiplier;

            JObject gradient = null;
            if (trail.colorGradient != null)
            {
                gradient = new JObject
                {
                    ["startColor"] = ColorRGBA(trail.colorGradient.Evaluate(0f)),
                    ["midColor"] = ColorRGBA(trail.colorGradient.Evaluate(0.5f)),
                    ["endColor"] = ColorRGBA(trail.colorGradient.Evaluate(1f))
                };
            }

            var staticBlock = new JObject
            {
                ["time"] = R3(trail.time),
                ["minVertexDistance"] = R3(trail.minVertexDistance),
                ["autodestruct"] = trail.autodestruct,
                ["widthCurve"] = new JObject
                {
                    ["start"] = R3(widthStart),
                    ["mid"] = R3((widthStart + widthEnd) * 0.5f),
                    ["end"] = R3(widthEnd),
                    ["peak"] = R3(widthPeak)
                },
                ["colorGradient"] = (JToken)gradient ?? JValue.CreateNull(),
                ["materialFlags"] = MaterialFlagsFromRenderer(trail)
            };

            return new CapturedComponent
            {
                id = BuildId(root, t),
                type = "trail",
                role = "trail",
                sourceComponent = trail,
                sourceTransform = t,
                sourceRenderer = trail,
                staticBlock = staticBlock,
                frameSchema = new List<string> { "t", "pos", "scale", "aabb", "emissive", "alpha" }
            };
        }

        // ────────────────────────── Per-frame sampling ──────────────────────────

        public static JObject SampleFrame(CapturedComponent c, float t)
        {
            var f = new JObject
            {
                ["t"] = R3(t),
                ["pos"] = Vec3(c.sourceTransform.position),
                ["scale"] = Vec3(c.sourceTransform.localScale)
            };

            switch (c.type)
            {
                case "particleSystem": SampleParticleSystem(c, f); break;
                case "vfxGraph":       SampleVfxGraph(c, f); break;
                case "mesh":           SampleMesh(c, f); break;
                case "light":          SampleLight(c, f); break;
                case "trail":          SampleTrail(c, f); break;
            }
            return f;
        }

        private static void SampleParticleSystem(CapturedComponent c, JObject f)
        {
            var ps = (ParticleSystem)c.sourceComponent;
            int count = ps.particleCount;

            f["aabb"] = (count > 0 && c.sourceRenderer != null && c.sourceRenderer.isVisible)
                ? AabbToJson(c.sourceRenderer.bounds)
                : JValue.CreateNull();

            Color emissive = Color.black;
            float alpha = 0f;
            Vector3 avgVel = Vector3.zero;
            if (count > 0)
            {
                var arr = new ParticleSystem.Particle[count];
                int n = ps.GetParticles(arr);
                if (n > 0)
                {
                    float r = 0, g = 0, b = 0, a = 0;
                    Vector3 velSum = Vector3.zero;
                    bool isWorld = ps.main.simulationSpace == ParticleSystemSimulationSpace.World;
                    for (int i = 0; i < n; i++)
                    {
                        Color cc = arr[i].GetCurrentColor(ps);
                        r += cc.r; g += cc.g; b += cc.b; a += cc.a;
                        Vector3 vel = arr[i].velocity;
                        if (!isWorld) vel = ps.transform.TransformDirection(vel);
                        velSum += vel;
                    }
                    emissive = new Color(r / n, g / n, b / n);
                    alpha = a / n;
                    avgVel = velSum / n;
                }
            }
            f["emissive"] = ColorRGB(emissive);
            f["alpha"] = R3(alpha);
            f["count"] = count;
            f["velocity"] = Vec3(avgVel);
        }

        private static void SampleVfxGraph(CapturedComponent c, JObject f)
        {
            var vfx = (VisualEffect)c.sourceComponent;
            int alive = vfx.aliveParticleCount;

            f["aabb"] = (alive > 0 && c.sourceRenderer != null && c.sourceRenderer.isVisible)
                ? AabbToJson(c.sourceRenderer.bounds)
                : JValue.CreateNull();

            // VFX Graph cannot expose per-particle color in Tier 1.
            // Use the renderer's material emissive color as a proxy.
            Color proxy = Color.black;
            float alpha = alive > 0 ? 1f : 0f;
            if (c.sourceRenderer != null && c.sourceRenderer.sharedMaterial != null)
            {
                var mat = c.sourceRenderer.sharedMaterial;
                if (mat.HasProperty("_EmissionColor")) proxy = mat.GetColor("_EmissionColor");
                else if (mat.HasProperty("_TintColor")) proxy = mat.GetColor("_TintColor");
                else if (mat.HasProperty("_Color")) proxy = mat.GetColor("_Color");
            }
            f["emissive"] = ColorRGB(proxy);
            f["alpha"] = R3(alpha);
            f["count"] = alive;
        }

        private static void SampleMesh(CapturedComponent c, JObject f)
        {
            var renderer = c.sourceRenderer;
            f["aabb"] = (renderer != null && renderer.enabled && renderer.isVisible)
                ? AabbToJson(renderer.bounds)
                : JValue.CreateNull();

            Color emissive = Color.black;
            float alpha = renderer != null && renderer.enabled ? 1f : 0f;
            if (renderer != null && renderer.sharedMaterial != null)
            {
                var mat = renderer.sharedMaterial;
                if (mat.HasProperty("_EmissionColor")) emissive = mat.GetColor("_EmissionColor");
                else if (mat.HasProperty("_Color"))    emissive = mat.GetColor("_Color");
                if (mat.HasProperty("_Color"))         alpha = mat.GetColor("_Color").a;
            }
            f["emissive"] = ColorRGB(emissive);
            f["alpha"] = R3(alpha);
        }

        private static void SampleLight(CapturedComponent c, JObject f)
        {
            var light = (Light)c.sourceComponent;
            float intensity = light.enabled ? light.intensity : 0f;

            if (intensity > 0.001f)
            {
                Vector3 p = light.transform.position;
                float r = light.range;
                f["aabb"] = new JObject
                {
                    ["min"] = Vec3(new Vector3(p.x - r, p.y - r, p.z - r)),
                    ["max"] = Vec3(new Vector3(p.x + r, p.y + r, p.z + r))
                };
            }
            else
            {
                f["aabb"] = JValue.CreateNull();
            }
            f["emissive"] = ColorRGB(light.color);
            f["alpha"] = R3(intensity > 0 ? 1f : 0f);
            f["intensity"] = R3(intensity);
        }

        private static void SampleTrail(CapturedComponent c, JObject f)
        {
            var trail = (TrailRenderer)c.sourceComponent;
            int n = trail.positionCount;

            if (n > 0 && trail.enabled)
            {
                var positions = new Vector3[n];
                trail.GetPositions(positions);
                Vector3 min = positions[0], max = positions[0];
                for (int i = 1; i < n; i++)
                {
                    min = Vector3.Min(min, positions[i]);
                    max = Vector3.Max(max, positions[i]);
                }
                f["aabb"] = new JObject { ["min"] = Vec3(min), ["max"] = Vec3(max) };
            }
            else
            {
                f["aabb"] = JValue.CreateNull();
            }

            Color startC = trail.colorGradient != null ? trail.colorGradient.Evaluate(0f) : Color.white;
            f["emissive"] = ColorRGB(startC);
            f["alpha"] = R3(n > 0 ? startC.a : 0f);
        }

        // ────────────────────────── Mesh fingerprint ──────────────────────────

        private static JObject MeshFingerprint(Mesh mesh, bool skinned, bool animated)
        {
            string guid = "";
            string assetName = mesh.name;
#if UNITY_EDITOR
            string path = AssetDatabase.GetAssetPath(mesh);
            if (!string.IsNullOrEmpty(path)) guid = AssetDatabase.AssetPathToGUID(path);
#endif

            int vertCount = mesh.vertexCount;
            int triCount = ComputeMeshTriangleCount(mesh);
            string triBucket = triCount < 200 ? "tiny"
                             : triCount < 1000 ? "small"
                             : triCount < 5000 ? "medium"
                             : triCount < 20000 ? "large" : "xlarge";

            var b = mesh.bounds;
            Vector3 size = b.size;
            float[] aspect = size.y > 1e-4f && size.z > 1e-4f
                ? new[] { R3(size.x / Mathf.Max(size.y, 1e-4f)), R3(size.y / Mathf.Max(size.z, 1e-4f)), R3(size.x / Mathf.Max(size.z, 1e-4f)) }
                : new[] { 1f, 1f, 1f };

            var pcaRatios = ComputePcaEigenratios(mesh);

            return new JObject
            {
                ["assetGUID"] = guid,
                ["assetName"] = assetName,
                ["contentHash"] = ComputeMeshContentHash(mesh),
                ["vertexCount"] = vertCount,
                ["triCount"] = triCount,
                ["triCountBucket"] = triBucket,
                ["topology"] = mesh.subMeshCount > 0 ? mesh.GetTopology(0).ToString() : "triangles",
                ["subMeshCount"] = mesh.subMeshCount,
                ["blendShapeCount"] = mesh.blendShapeCount,
                ["skinned"] = skinned,
                ["animated"] = animated,
                ["animatorClipHash"] = "",
                ["localBounds"] = new JObject { ["min"] = Vec3(b.min), ["max"] = Vec3(b.max) },
                ["aspectRatios"] = new JArray(aspect.Cast<object>().ToArray()),
                ["pcaEigenratios"] = new JArray(new object[] { R3(pcaRatios.r1), R3(pcaRatios.r2), R3(pcaRatios.r3) })
            };
        }

        private static string ComputeMeshContentHash(Mesh mesh)
        {
            if (mesh == null || !mesh.isReadable) return "";

            var verts = mesh.vertices;
            if (verts == null || verts.Length == 0) return "";

            // Normalize: center on bounds center, scale to bounds-max-extent = 1
            Vector3 c = mesh.bounds.center;
            Vector3 sz = mesh.bounds.size;
            float s = Mathf.Max(sz.x, sz.y, sz.z, 1e-4f);

            var key = new (float, float, float)[verts.Length];
            for (int i = 0; i < verts.Length; i++)
            {
                Vector3 p = (verts[i] - c) / s;
                key[i] = (Mathf.Round(p.x * 1000f) / 1000f,
                          Mathf.Round(p.y * 1000f) / 1000f,
                          Mathf.Round(p.z * 1000f) / 1000f);
            }
            Array.Sort(key, (a, b) =>
            {
                int cx = a.Item1.CompareTo(b.Item1); if (cx != 0) return cx;
                int cy = a.Item2.CompareTo(b.Item2); if (cy != 0) return cy;
                return a.Item3.CompareTo(b.Item3);
            });

            var sb = new StringBuilder(key.Length * 24);
            foreach (var k in key) sb.Append(k.Item1).Append(',').Append(k.Item2).Append(',').Append(k.Item3).Append(';');

            using (var sha = SHA1.Create())
            {
                byte[] h = sha.ComputeHash(Encoding.UTF8.GetBytes(sb.ToString()));
                return BitConverter.ToString(h, 0, 4).Replace("-", "").ToLowerInvariant();
            }
        }

        private static int ComputeMeshTriangleCount(Mesh mesh)
        {
            if (mesh == null || mesh.subMeshCount == 0) return 0;

            long triCount = 0;
            for (int i = 0; i < mesh.subMeshCount; i++)
            {
                long indexCount = (long)mesh.GetIndexCount(i);
                switch (mesh.GetTopology(i))
                {
                    case MeshTopology.Triangles: triCount += indexCount / 3; break;
                    case MeshTopology.Quads: triCount += indexCount / 2; break; // quad -> 2 triangles
                    case MeshTopology.Lines: triCount += indexCount / 2; break;
                    case MeshTopology.LineStrip: triCount += Math.Max(0L, indexCount - 1); break;
                    case MeshTopology.Points: triCount += indexCount; break;
                    default: triCount += indexCount / 3; break;
                }
            }

            return triCount > int.MaxValue ? int.MaxValue : (int)triCount;
        }

        private static (float r1, float r2, float r3) ComputePcaEigenratios(Mesh mesh)
        {
            if (mesh == null || !mesh.isReadable) return (1f, 1f, 1f);

            var verts = mesh.vertices;
            if (verts == null || verts.Length < 3) return (1f, 1f, 1f);

            Vector3 mean = Vector3.zero;
            for (int i = 0; i < verts.Length; i++) mean += verts[i];
            mean /= verts.Length;

            float c00 = 0, c01 = 0, c02 = 0, c11 = 0, c12 = 0, c22 = 0;
            for (int i = 0; i < verts.Length; i++)
            {
                Vector3 d = verts[i] - mean;
                c00 += d.x * d.x; c01 += d.x * d.y; c02 += d.x * d.z;
                c11 += d.y * d.y; c12 += d.y * d.z; c22 += d.z * d.z;
            }

            Vector3 v1 = PowerIter(c00, c01, c02, c11, c12, c22, Vector3.up);
            float lam1 = QuadForm(v1, c00, c01, c02, c11, c12, c22);

            // Deflate
            float d00 = c00 - lam1 * v1.x * v1.x;
            float d01 = c01 - lam1 * v1.x * v1.y;
            float d02 = c02 - lam1 * v1.x * v1.z;
            float d11 = c11 - lam1 * v1.y * v1.y;
            float d12 = c12 - lam1 * v1.y * v1.z;
            float d22 = c22 - lam1 * v1.z * v1.z;

            Vector3 v2 = PowerIter(d00, d01, d02, d11, d12, d22, Vector3.right);
            float lam2 = QuadForm(v2, c00, c01, c02, c11, c12, c22);

            Vector3 v3 = Vector3.Cross(v1, v2).normalized;
            float lam3 = QuadForm(v3, c00, c01, c02, c11, c12, c22);

            if (lam1 < 1e-6f) return (1f, 1f, 1f);
            return (1f, Mathf.Clamp01(lam2 / lam1), Mathf.Clamp01(lam3 / lam1));
        }

        private static Vector3 PowerIter(float c00, float c01, float c02, float c11, float c12, float c22, Vector3 seed)
        {
            Vector3 v = seed.sqrMagnitude > 1e-6f ? seed.normalized : Vector3.up;
            for (int i = 0; i < 16; i++)
            {
                v = new Vector3(
                    c00 * v.x + c01 * v.y + c02 * v.z,
                    c01 * v.x + c11 * v.y + c12 * v.z,
                    c02 * v.x + c12 * v.y + c22 * v.z
                );
                float m = v.magnitude;
                if (m < 1e-8f) return seed.normalized;
                v /= m;
            }
            return v;
        }

        private static float QuadForm(Vector3 v, float c00, float c01, float c02, float c11, float c12, float c22)
        {
            return c00 * v.x * v.x + 2f * c01 * v.x * v.y + 2f * c02 * v.x * v.z
                 + c11 * v.y * v.y + 2f * c12 * v.y * v.z + c22 * v.z * v.z;
        }

        // ────────────────────────── Output ──────────────────────────

        public static void WriteCapture(GameObject root, List<CapturedComponent> components,
            MultiCaptureSettings settings, string prefabName, string prefabPath,
            string outputPath, string renderedFrameDir)
        {
            var rootObj = new JObject
            {
                ["schemaVersion"] = settings.schemaVersion,
                ["prefabName"] = prefabName ?? root.name,
                ["prefabPath"] = prefabPath ?? "SceneInstance",
                ["prefabFingerprint"] = ComputePrefabFingerprint(components),
                ["simulationDuration"] = R3(settings.duration),
                ["captureFrameCount"] = settings.frameCount,
                ["captureFrameRate"] = R3(settings.frameCount / Mathf.Max(0.001f, settings.duration)),
                ["timestamp"] = DateTime.UtcNow.ToString("o"),
                ["renderedFrameDir"] = renderedFrameDir ?? ""
            };

            var compArr = new JArray();
            foreach (var c in components)
            {
                compArr.Add(new JObject
                {
                    ["id"] = c.id,
                    ["type"] = c.type,
                    ["role"] = c.role,
                    ["frameSchema"] = new JArray(c.frameSchema.Cast<object>().ToArray()),
                    ["static"] = c.staticBlock,
                    ["frames"] = new JArray(c.frames.Cast<JToken>().ToArray())
                });
            }
            rootObj["components"] = compArr;

            Directory.CreateDirectory(Path.GetDirectoryName(outputPath));
            File.WriteAllText(outputPath, rootObj.ToString(Formatting.Indented));
        }

        // ────────────────────────── Helpers ──────────────────────────

        private static float R3(float v) => Mathf.Round(v * 1000f) / 1000f;

        private static JArray Vec2(Vector2 v) => new JArray(R3(v.x), R3(v.y));
        private static JArray Vec3(Vector3 v) => new JArray(R3(v.x), R3(v.y), R3(v.z));

        private static JObject ColorRGB(Color c) => new JObject
        {
            ["r"] = R3(c.r), ["g"] = R3(c.g), ["b"] = R3(c.b)
        };
        private static JObject ColorRGBA(Color c) => new JObject
        {
            ["r"] = R3(c.r), ["g"] = R3(c.g), ["b"] = R3(c.b), ["a"] = R3(c.a)
        };

        private static JObject AabbToJson(Bounds b) => new JObject
        {
            ["min"] = Vec3(b.min),
            ["max"] = Vec3(b.max)
        };

        private static JObject MaterialFlagsFromRenderer(Renderer r)
        {
            var flags = new JObject
            {
                ["hasEmissive"] = false,
                ["hasDissolve"] = false,
                ["hasDistortion"] = false,
                ["hasNoise"] = false,
                ["transparencyMode"] = "opaque",
                ["shaderGUID"] = ""
            };
            if (r == null || r.sharedMaterial == null) return flags;
            var mat = r.sharedMaterial;

            flags["hasEmissive"]   = mat.IsKeywordEnabled("_EMISSION") || mat.HasProperty("_EmissionColor");
            flags["hasDissolve"]   = mat.HasProperty("_DissolveAmount") || mat.HasProperty("_Dissolve") || mat.HasProperty("_DissolveStrength");
            flags["hasDistortion"] = mat.HasProperty("_DistortionStrength") || mat.HasProperty("_Distortion") || mat.HasProperty("_DistortionAmount");
            flags["hasNoise"]      = mat.HasProperty("_NoiseScale") || mat.HasProperty("_Noise") || mat.HasProperty("_NoiseStrength");

            int q = mat.renderQueue;
            string tm = "opaque";
            if (q >= 3000) tm = "transparent";
            else if (q >= 2450) tm = "alphaTest";
            flags["transparencyMode"] = tm;

#if UNITY_EDITOR
            if (mat.shader != null)
            {
                string p = AssetDatabase.GetAssetPath(mat.shader);
                if (!string.IsNullOrEmpty(p)) flags["shaderGUID"] = AssetDatabase.AssetPathToGUID(p);
            }
#endif
            return flags;
        }

        private static string BuildId(Transform root, Transform t)
        {
            var parts = new List<string>();
            for (var cur = t; cur != null && cur != root; cur = cur.parent)
                parts.Add(cur.name.Replace(" ", "_").Replace("/", "_"));
            parts.Reverse();
            return parts.Count > 0 ? string.Join(".", parts) : root.name.Replace(" ", "_");
        }

        private static string InferRole(string type, string name)
        {
            string n = name.ToLowerInvariant();
            if (type == "light") return "flash";
            if (type == "trail") return "trail";
            if (n.Contains("spark") || n.Contains("ember") || n.Contains("debris") || n.Contains("shard") || n.Contains("chunk"))
                return "debris";
            if (n.Contains("smoke") || n.Contains("haze") || n.Contains("aura") || n.Contains("glow") || n.Contains("distort"))
                return "aura";
            if (n.Contains("flash") || n.Contains("burst") || n.Contains("impact") || n.Contains("hit"))
                return "flash";
            if (n.Contains("trail") || n.Contains("wake") || n.Contains("tail"))
                return "trail";
            return "core";
        }

        private static float MaxOf(ParticleSystem.MinMaxCurve curve)
        {
            switch (curve.mode)
            {
                case ParticleSystemCurveMode.Constant:     return curve.constant;
                case ParticleSystemCurveMode.TwoConstants: return curve.constantMax;
                default: return curve.constantMax;
            }
        }

        private static string ShortHash(string input)
        {
            using (var sha = SHA1.Create())
            {
                byte[] h = sha.ComputeHash(Encoding.UTF8.GetBytes(input ?? ""));
                return BitConverter.ToString(h, 0, 2).Replace("-", "").ToLowerInvariant();
            }
        }

        private static string ComputePrefabFingerprint(List<CapturedComponent> components)
        {
            var sb = new StringBuilder();
            foreach (var c in components) sb.Append(c.id).Append('|').Append(c.type).Append(';');
            return ShortHash(sb.ToString()) + ShortHash(components.Count.ToString());
        }
    }
}
