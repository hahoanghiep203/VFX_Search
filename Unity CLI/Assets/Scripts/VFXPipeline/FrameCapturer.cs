using System.IO;
using UnityEngine;
using UnityEngine.Rendering;

namespace VFXPipeline
{
    /// <summary>
    /// Captures VFX prefabs as PNG frames using an off-screen camera.
    /// Creates a temporary camera, simulates the effect at N time steps,
    /// and renders each frame to a PNG file.
    /// </summary>
    public static class FrameCapturer
    {
        // ─── Public API ────────────────────────────────────────

        /// <summary>
        /// Capture N frames of a VFX prefab and save as PNGs.
        /// </summary>
        /// <param name="prefab">The VFX prefab to capture.</param>
        /// <param name="samplingSettings">Controls time steps and duration.</param>
        /// <param name="captureSettings">Camera position, resolution, background.</param>
        /// <param name="outputFolder">Folder to save PNGs into.</param>
        /// <returns>Array of saved file paths, or null on failure.</returns>
        public static string[] CaptureFrames(
            GameObject prefab,
            SamplingSettings samplingSettings,
            CaptureSettings captureSettings,
            string outputFolder)
        {
            if (prefab == null)
            {
                Debug.LogError("[FrameCapturer] Prefab is null.");
                return null;
            }

            // Ensure output directory exists
            Directory.CreateDirectory(outputFolder);

            // Instantiate the prefab
            var instance = Object.Instantiate(prefab, Vector3.zero, Quaternion.identity);
            instance.name = $"__VFXCapture_{prefab.name}__";
            instance.hideFlags = HideFlags.HideAndDontSave;

            // Create camera
            var cameraGO = new GameObject("__VFXCaptureCamera__");
            cameraGO.hideFlags = HideFlags.HideAndDontSave;

            var camera = cameraGO.AddComponent<Camera>();
            SetupCamera(camera, captureSettings);

            // Create render texture
            var rt = new RenderTexture(
                captureSettings.resolution,
                captureSettings.resolution,
                24, // depth bits
                RenderTextureFormat.ARGB32);
            rt.antiAliasing = 4;
            camera.targetTexture = rt;

            try
            {
                // Get all particle systems
                var systems = instance.GetComponentsInChildren<ParticleSystem>(true);
                if (systems == null || systems.Length == 0)
                {
                    Debug.LogWarning($"[FrameCapturer] '{prefab.name}' has no ParticleSystems.");
                    return null;
                }

                // Activate all
                foreach (var ps in systems)
                    ps.gameObject.SetActive(true);

                // Prepare for deterministic simulation
                VFXBlackBoxSampler.PrepareForSimulation(systems, samplingSettings.randomSeed);

                // Calculate duration and sample times
                float duration = VFXBlackBoxSampler.CalculateDuration(systems, samplingSettings.maxDuration);
                float[] sampleTimes = VFXBlackBoxSampler.ComputeSampleTimes(duration, samplingSettings.sampleCount);
                bool useProgressive = VFXBlackBoxSampler.HasSubEmitters(systems);
                int viewCount = Mathf.Clamp(captureSettings.viewCount, 1, 16);

                Vector3 orbitTarget = Vector3.zero;
                float orbitDistance = captureSettings.cameraDistance;
                float orbitHeight = captureSettings.cameraHeight;

                // Auto-frame if enabled: use first mid-point to estimate bounds
                if (captureSettings.autoFrame)
                {
                    AutoFrameEffect(
                        camera,
                        instance,
                        systems,
                        sampleTimes,
                        useProgressive,
                        captureSettings,
                        out orbitTarget,
                        out orbitDistance,
                        out orbitHeight);
                }

                // Capture each frame
                var paths = new string[sampleTimes.Length * viewCount];
                for (int i = 0; i < sampleTimes.Length; i++)
                {
                    float t = sampleTimes[i];

                    // Simulate to time t
                    if (useProgressive)
                    {
                        // Reset and step forward
                        VFXBlackBoxSampler.PrepareForSimulation(systems, samplingSettings.randomSeed);
                        SimulateProgressiveForCapture(systems, t);
                    }
                    else
                    {
                        SimulateDirectForCapture(systems, t);
                    }

                    // Render all requested camera angles for this sampled time.
                    for (int viewIndex = 0; viewIndex < viewCount; viewIndex++)
                    {
                        PositionCameraForView(
                            camera,
                            orbitTarget,
                            orbitDistance,
                            orbitHeight,
                            viewIndex,
                            viewCount);

                        string filename = $"{prefab.name}_frame_{i:D2}_view_{viewIndex:D2}.png";
                        string path = Path.Combine(outputFolder, filename);
                        RenderFrame(camera, rt, path, captureSettings.resolution);
                        paths[(i * viewCount) + viewIndex] = path;
                    }
                }

                Debug.Log($"[FrameCapturer] Captured {paths.Length} frames for '{prefab.name}' → {outputFolder}");
                return paths;
            }
            finally
            {
                // Clean up
                camera.targetTexture = null;
                Object.DestroyImmediate(rt);
                Object.DestroyImmediate(cameraGO);
                Object.DestroyImmediate(instance);
            }
        }

        // ─── Camera Setup ──────────────────────────────────────

        /// <summary>
        /// Configures the capture camera: position, rotation, background.
        /// </summary>
        private static void SetupCamera(Camera camera, CaptureSettings settings)
        {
            // Position: offset from origin on Z, elevated on Y
            camera.transform.position = new Vector3(0f, settings.cameraHeight, -settings.cameraDistance);
            camera.transform.LookAt(Vector3.zero);

            // Camera settings
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = settings.backgroundColor;
            camera.nearClipPlane = 0.01f;
            camera.farClipPlane = 100f;
            camera.fieldOfView = 60f;

            // Disable unnecessary features
            camera.allowHDR = false;
            camera.allowMSAA = true;
        }

        /// <summary>
        /// Automatically adjusts camera distance to fit the effect in frame.
        /// Simulates to a mid-point, measures particle bounds, then adjusts.
        /// </summary>
        private static void AutoFrameEffect(
            Camera camera,
            GameObject instance,
            ParticleSystem[] systems,
            float[] sampleTimes,
            bool useProgressive,
            CaptureSettings settings,
            out Vector3 target,
            out float distance,
            out float height)
        {
            target = Vector3.zero;
            distance = settings.cameraDistance;
            height = settings.cameraHeight;

            // Simulate to the middle time step to get a representative frame
            int midIndex = sampleTimes.Length / 2;
            float midTime = sampleTimes[midIndex];

            if (useProgressive)
            {
                VFXBlackBoxSampler.PrepareForSimulation(systems, 42);
                SimulateProgressiveForCapture(systems, midTime);
            }
            else
            {
                SimulateDirectForCapture(systems, midTime);
            }

            // Calculate bounds from all alive particles
            Bounds bounds = CalculateParticleBounds(systems);

            if (bounds.size.magnitude < 0.01f)
            {
                // Fallback: use default distance
                return;
            }

            // Calculate required distance to fit bounds in view
            float maxExtent = Mathf.Max(bounds.extents.x, bounds.extents.y, bounds.extents.z);
            distance = maxExtent / Mathf.Tan(camera.fieldOfView * 0.5f * Mathf.Deg2Rad);
            distance *= 1.5f; // Add some padding
            target = bounds.center;
            height = bounds.center.y;

            // Update camera position
            PositionCameraForView(camera, target, distance, height, 0, 1);

            // Reset systems for actual capture
            VFXBlackBoxSampler.PrepareForSimulation(systems, 42);
        }

        private static void PositionCameraForView(
            Camera camera,
            Vector3 target,
            float distance,
            float height,
            int viewIndex,
            int viewCount)
        {
            float angle = viewCount <= 1
                ? 0f
                : (Mathf.PI * 2f * viewIndex) / viewCount;

            var offset = new Vector3(
                Mathf.Sin(angle) * distance,
                height - target.y,
                -Mathf.Cos(angle) * distance);

            camera.transform.position = target + offset;
            camera.transform.LookAt(target);
        }

        // ─── Rendering ─────────────────────────────────────────

        /// <summary>
        /// Renders one frame to a PNG file.
        /// </summary>
        private static void RenderFrame(Camera camera, RenderTexture rt, string outputPath, int resolution)
        {
            // Force render
            camera.Render();

            // Read pixels from render texture
            var prevRT = RenderTexture.active;
            RenderTexture.active = rt;

            var tex = new Texture2D(resolution, resolution, TextureFormat.RGBA32, false);
            tex.ReadPixels(new Rect(0, 0, resolution, resolution), 0, 0);
            tex.Apply();

            RenderTexture.active = prevRT;

            // Encode to PNG and save
            byte[] pngData = tex.EncodeToPNG();
            File.WriteAllBytes(outputPath, pngData);

            Object.DestroyImmediate(tex);
        }

        // ─── Simulation Helpers (for capture) ──────────────────

        private static void SimulateDirectForCapture(ParticleSystem[] systems, float time)
        {
            foreach (var ps in systems)
            {
                if (ps.transform.parent == null ||
                    ps.transform.parent.GetComponent<ParticleSystem>() == null)
                {
                    ps.Simulate(time, withChildren: true, restart: true, fixedTimeStep: false);
                }
            }
        }

        private static void SimulateProgressiveForCapture(ParticleSystem[] systems, float time)
        {
            const float dt = 1f / 60f;

            foreach (var ps in systems)
            {
                ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
                ps.Clear(true);
            }

            foreach (var ps in systems)
            {
                if (ps.transform.parent == null ||
                    ps.transform.parent.GetComponent<ParticleSystem>() == null)
                {
                    ps.Play(true);
                }
            }

            float elapsed = 0f;
            while (elapsed < time)
            {
                float step = Mathf.Min(dt, time - elapsed);
                foreach (var ps in systems)
                {
                    if (ps.transform.parent == null ||
                        ps.transform.parent.GetComponent<ParticleSystem>() == null)
                    {
                        ps.Simulate(step, withChildren: true, restart: false, fixedTimeStep: false);
                    }
                }
                elapsed += step;
            }
        }

        // ─── Utility ───────────────────────────────────────────

        /// <summary>
        /// Calculates combined bounds of all alive particles across all systems.
        /// </summary>
        private static Bounds CalculateParticleBounds(ParticleSystem[] systems)
        {
            var bounds = new Bounds(Vector3.zero, Vector3.zero);
            bool initialized = false;
            ParticleSystem.Particle[] buffer = null;

            foreach (var ps in systems)
            {
                int count = ps.particleCount;
                if (count == 0) continue;

                if (buffer == null || buffer.Length < count)
                    buffer = new ParticleSystem.Particle[count];

                int actual = ps.GetParticles(buffer);
                bool isLocal = ps.main.simulationSpace == ParticleSystemSimulationSpace.Local;

                for (int i = 0; i < actual; i++)
                {
                    Vector3 pos = isLocal
                        ? ps.transform.TransformPoint(buffer[i].position)
                        : buffer[i].position;

                    if (!initialized)
                    {
                        bounds = new Bounds(pos, Vector3.zero);
                        initialized = true;
                    }
                    else
                    {
                        bounds.Encapsulate(pos);
                    }
                }
            }

            return bounds;
        }
    }
}
