using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace VFXPipeline
{
    /// <summary>
    /// Black Box Sampler: instantiates any VFX prefab, simulates it at N time steps,
    /// and collects particle positions / colors / sizes.
    ///
    /// This is the core of the "black box" approach — we never parse prefab YAML
    /// or understand internal structure. We just ask Unity:
    /// "At time t, where are all particles and what color are they?"
    /// </summary>
    public static class VFXBlackBoxSampler
    {
        // ─── Public API ────────────────────────────────────────

        /// <summary>
        /// Sample a VFX prefab: instantiate → simulate at N time steps → collect data → destroy.
        /// Works on ANY prefab with ParticleSystem(s) — billboard, mesh, sub-emitter, etc.
        /// </summary>
        /// <param name="prefab">The prefab asset to sample.</param>
        /// <param name="settings">Sampling config (count, duration cap, seed).</param>
        /// <returns>SamplingResult with all snapshot data, or null if no ParticleSystems found.</returns>
        public static SamplingResult Sample(GameObject prefab, SamplingSettings settings)
        {
            if (prefab == null)
            {
                Debug.LogError("[VFXSampler] Prefab is null.");
                return null;
            }

            // Instantiate at world origin, hidden from scene view
            var instance = Object.Instantiate(prefab, Vector3.zero, Quaternion.identity);
            instance.name = $"__VFXSampling_{prefab.name}__";
            instance.hideFlags = HideFlags.HideAndDontSave;

            try
            {
                // Find ALL ParticleSystems (including children / sub-emitters)
                var systems = instance.GetComponentsInChildren<ParticleSystem>(true);

                if (systems == null || systems.Length == 0)
                {
                    Debug.LogWarning($"[VFXSampler] '{prefab.name}' has no ParticleSystems. Skipping.");
                    return null;
                }

                // Ensure all GameObjects are active (some prefabs disable sub-systems)
                foreach (var ps in systems)
                {
                    ps.gameObject.SetActive(true);
                }

                // ── Step 1: Prepare for deterministic simulation ──
                PrepareForSimulation(systems, settings.randomSeed);

                // ── Step 2: Calculate duration ──
                float totalDuration = CalculateDuration(systems, settings.maxDuration);

                // ── Step 3: Detect sub-emitters ──
                bool useProgressive = HasSubEmitters(systems);

                // ── Step 4: Compute sample times (midpoints of N intervals) ──
                float[] sampleTimes = ComputeSampleTimes(totalDuration, settings.sampleCount);

                // ── Step 5: Collect snapshots ──
                var snapshots = new List<ParticleSnapshot>();
                float totalParticles = 0f;

                for (int i = 0; i < sampleTimes.Length; i++)
                {
                    float t = sampleTimes[i];
                    var snapshot = CollectSnapshot(systems, t, useProgressive);
                    snapshots.Add(snapshot);
                    totalParticles += snapshot.particleCount;
                }

                // ── Step 6: Build result ──
                var result = new SamplingResult
                {
                    prefabName = prefab.name,
                    prefabPath = UnityEditor.AssetDatabase.GetAssetPath(prefab),
                    duration = totalDuration,
                    particleSystemCount = systems.Length,
                    snapshotCount = snapshots.Count,
                    usedProgressiveMode = useProgressive,
                    snapshots = snapshots,
                    averageParticleCount = snapshots.Count > 0 ? totalParticles / snapshots.Count : 0f,
                    sampledAt = System.DateTime.UtcNow.ToString("o")
                };

                Debug.Log($"[VFXSampler] '{prefab.name}': {systems.Length} systems, " +
                          $"duration={totalDuration:F2}s, avg particles={result.averageParticleCount:F0}, " +
                          $"progressive={useProgressive}");

                return result;
            }
            finally
            {
                // Always clean up
                Object.DestroyImmediate(instance);
            }
        }

        // ─── Pre-Simulation Setup ──────────────────────────────

        /// <summary>
        /// Forces all ParticleSystems to be deterministic and manually controlled.
        /// </summary>
        public static void PrepareForSimulation(ParticleSystem[] systems, int seed)
        {
            foreach (var ps in systems)
            {
                // Deterministic: same seed → same output every time
                ps.randomSeed = (uint)seed;
                ps.useAutoRandomSeed = false;

                // Manual control: we drive simulation, not Unity's update loop
                var main = ps.main;
                main.playOnAwake = false;

                // Stop and clear any running state
                ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
                ps.Clear(true);
            }
        }

        // ─── Duration Calculation ──────────────────────────────

        /// <summary>
        /// Calculates the total duration to sample.
        /// For looping effects: one full cycle.
        /// For one-shot effects: duration + lifetime + delay.
        /// Always capped by maxDuration.
        /// </summary>
        public static float CalculateDuration(ParticleSystem[] systems, float maxDuration)
        {
            float maxDur = 0f;

            foreach (var ps in systems)
            {
                var main = ps.main;

                // Get the maximum possible start lifetime
                float lifetime = GetMaxValue(main.startLifetime);
                float delay = GetMaxValue(main.startDelay);
                float dur;

                if (main.loop)
                {
                    // Looping: show one full cycle (duration + particles dying)
                    dur = main.duration + lifetime;
                }
                else
                {
                    // One-shot: total time until all particles die
                    dur = main.duration + lifetime + delay;
                }

                maxDur = Mathf.Max(maxDur, dur);
            }

            // Hard cap
            return Mathf.Min(maxDur, maxDuration);
        }

        // ─── Sub-Emitter Detection ─────────────────────────────

        /// <summary>
        /// Checks if any system uses sub-emitters.
        /// Sub-emitters require progressive (stepped) simulation because
        /// they spawn based on events (birth, death, collision) that only
        /// fire when simulated frame-by-frame.
        /// </summary>
        public static bool HasSubEmitters(ParticleSystem[] systems)
        {
            foreach (var ps in systems)
            {
                var subEmitters = ps.subEmitters;
                if (subEmitters.enabled && subEmitters.subEmittersCount > 0)
                    return true;
            }
            return false;
        }

        // ─── Sample Time Computation ───────────────────────────

        /// <summary>
        /// Computes N sample times at the midpoints of equal intervals.
        /// Avoids t=0 (nothing spawned yet) and t=end (particles dying).
        /// </summary>
        public static float[] ComputeSampleTimes(float duration, int sampleCount)
        {
            var times = new float[sampleCount];
            float interval = duration / sampleCount;

            for (int i = 0; i < sampleCount; i++)
            {
                times[i] = interval * (i + 0.5f);
            }

            return times;
        }

        // ─── Snapshot Collection ───────────────────────────────

        /// <summary>
        /// Simulates all systems to time t and collects particle data.
        /// </summary>
        public static ParticleSnapshot CollectSnapshot(
            ParticleSystem[] systems, float time, bool useProgressive)
        {
            // ── Simulate to time t ──
            if (useProgressive)
            {
                SimulateProgressive(systems, time);
            }
            else
            {
                SimulateDirect(systems, time);
            }

            // ── Collect particle data from ALL systems ──
            var snapshot = new ParticleSnapshot
            {
                time = time,
                particleCount = 0
            };

            // Reusable buffer (avoids GC alloc per system)
            ParticleSystem.Particle[] buffer = null;

            foreach (var ps in systems)
            {
                int count = ps.particleCount;
                if (count == 0) continue;

                // Grow buffer if needed
                if (buffer == null || buffer.Length < count)
                    buffer = new ParticleSystem.Particle[count];

                int actual = ps.GetParticles(buffer);

                // Determine if we need to convert from local space
                bool isLocal = (ps.main.simulationSpace == ParticleSystemSimulationSpace.Local);
                Transform psTransform = ps.transform;

                for (int i = 0; i < actual; i++)
                {
                    ref var p = ref buffer[i];

                    // ── Position ──
                    Vector3 worldPos;
                    if (isLocal)
                    {
                        worldPos = psTransform.TransformPoint(p.position);
                    }
                    else
                    {
                        worldPos = p.position;
                    }
                    snapshot.positions.Add(new SerializableVector3(worldPos));

                    // ── Color ──
                    // GetCurrentColor returns the particle's color after all
                    // color-over-lifetime and color-by-speed modules are applied
                    Color32 color32 = p.GetCurrentColor(ps);
                    Color color = color32;
                    snapshot.colors.Add(new SerializableColor(color));

                    // ── Size ──
                    // GetCurrentSize returns the particle's size after all
                    // size-over-lifetime modules are applied
                    float size = p.GetCurrentSize(ps);
                    snapshot.sizes.Add(size);
                }

                snapshot.particleCount += actual;
            }

            return snapshot;
        }

        // ─── Simulation Strategies ─────────────────────────────

        /// <summary>
        /// Fast path: jumps directly to time t.
        /// Works for most effects without sub-emitters.
        /// </summary>
        private static void SimulateDirect(ParticleSystem[] systems, float time)
        {
            // Simulate only root systems — withChildren=true handles the rest
            foreach (var ps in systems)
            {
                if (ps.transform.parent == null ||
                    ps.transform.parent.GetComponent<ParticleSystem>() == null)
                {
                    // This is a root ParticleSystem
                    ps.Simulate(time, withChildren: true, restart: true, fixedTimeStep: false);
                }
            }
        }

        /// <summary>
        /// Slow path: steps forward in small increments.
        /// Required for sub-emitters which need frame-by-frame event processing.
        /// </summary>
        private static void SimulateProgressive(ParticleSystem[] systems, float time)
        {
            const float dt = 1f / 60f; // 60 fps steps

            // Reset all
            foreach (var ps in systems)
            {
                ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
                ps.Clear(true);
            }

            // Play all root systems
            foreach (var ps in systems)
            {
                if (ps.transform.parent == null ||
                    ps.transform.parent.GetComponent<ParticleSystem>() == null)
                {
                    ps.Play(true);
                }
            }

            // Step forward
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

        // ─── Utilities ─────────────────────────────────────────

        /// <summary>
        /// Extracts the maximum float value from a ParticleSystem.MinMaxCurve.
        /// Handles Constant, TwoConstants, Curve, and TwoCurves modes.
        /// </summary>
        private static float GetMaxValue(ParticleSystem.MinMaxCurve curve)
        {
            switch (curve.mode)
            {
                case ParticleSystemCurveMode.Constant:
                    return curve.constant;

                case ParticleSystemCurveMode.TwoConstants:
                    return Mathf.Max(curve.constantMin, curve.constantMax);

                case ParticleSystemCurveMode.Curve:
                    return EvaluateCurveMax(curve.curve) * curve.curveMultiplier;

                case ParticleSystemCurveMode.TwoCurves:
                    float maxA = EvaluateCurveMax(curve.curveMin);
                    float maxB = EvaluateCurveMax(curve.curveMax);
                    return Mathf.Max(maxA, maxB) * curve.curveMultiplier;

                default:
                    return curve.constant;
            }
        }

        /// <summary>
        /// Evaluates an AnimationCurve at several points to find its maximum value.
        /// </summary>
        private static float EvaluateCurveMax(AnimationCurve curve)
        {
            if (curve == null || curve.length == 0) return 0f;

            float max = float.MinValue;
            // Sample at 20 points across the curve's range
            for (int i = 0; i <= 20; i++)
            {
                float t = (float)i / 20f;
                float val = curve.Evaluate(t);
                if (val > max) max = val;
            }
            return max;
        }
    }
}
