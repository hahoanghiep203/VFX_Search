using System;
using System.Collections.Generic;
using UnityEngine;

namespace VFXPipeline
{
    // ─── Settings ──────────────────────────────────────────────

    /// <summary>
    /// Configuration for how to sample a VFX prefab.
    /// </summary>
    [Serializable]
    public class SamplingSettings
    {
        /// <summary>Number of time steps to sample (default 8).</summary>
        public int sampleCount = 8;

        /// <summary>Maximum duration cap in seconds.</summary>
        public float maxDuration = 15f;

        /// <summary>Deterministic seed for all ParticleSystems.</summary>
        public int randomSeed = 42;
    }

    /// <summary>
    /// Configuration for frame capture.
    /// </summary>
    [Serializable]
    public class CaptureSettings
    {
        /// <summary>Output image width and height in pixels.</summary>
        public int resolution = 512;

        /// <summary>Number of camera angles to render per sampled frame.</summary>
        public int viewCount = 8;

        /// <summary>Camera distance from origin on Z axis.</summary>
        public float cameraDistance = 5f;

        /// <summary>Camera height (Y position).</summary>
        public float cameraHeight = 2f;

        /// <summary>If true, auto-adjust camera to fit effect bounds.</summary>
        public bool autoFrame = true;

        /// <summary>Background color behind the effect.</summary>
        public Color backgroundColor = Color.black;
    }

    // ─── Snapshot Data ─────────────────────────────────────────

    /// <summary>
    /// One serializable 3D vector (because Unity's Vector3 has issues with some serializers).
    /// </summary>
    [Serializable]
    public struct SerializableVector3
    {
        public float x, y, z;

        public SerializableVector3(float x, float y, float z)
        {
            this.x = x;
            this.y = y;
            this.z = z;
        }

        public SerializableVector3(Vector3 v)
        {
            x = v.x;
            y = v.y;
            z = v.z;
        }

        public Vector3 ToVector3() => new Vector3(x, y, z);
    }

    /// <summary>
    /// One serializable RGBA color.
    /// </summary>
    [Serializable]
    public struct SerializableColor
    {
        public float r, g, b, a;

        public SerializableColor(float r, float g, float b, float a)
        {
            this.r = r;
            this.g = g;
            this.b = b;
            this.a = a;
        }

        public SerializableColor(Color c)
        {
            r = c.r;
            g = c.g;
            b = c.b;
            a = c.a;
        }

        public Color ToColor() => new Color(r, g, b, a);
    }

    /// <summary>
    /// One snapshot = one time step.
    /// Contains all particle positions, colors, and sizes at that moment.
    /// </summary>
    [Serializable]
    public class ParticleSnapshot
    {
        /// <summary>Simulation time in seconds when this snapshot was taken.</summary>
        public float time;

        /// <summary>Number of alive particles at this time step.</summary>
        public int particleCount;

        /// <summary>World-space positions of all particles.</summary>
        public List<SerializableVector3> positions = new List<SerializableVector3>();

        /// <summary>RGBA colors of all particles.</summary>
        public List<SerializableColor> colors = new List<SerializableColor>();

        /// <summary>Sizes (current size3D.x) of all particles.</summary>
        public List<float> sizes = new List<float>();
    }

    /// <summary>
    /// Full sampling result for one VFX prefab.
    /// </summary>
    [Serializable]
    public class SamplingResult
    {
        /// <summary>Name of the prefab (e.g. "FX_Fireball").</summary>
        public string prefabName;

        /// <summary>Asset path of the prefab (e.g. "Assets/VFX Prefabs/FX_Fireball.prefab").</summary>
        public string prefabPath;

        /// <summary>Calculated total duration in seconds.</summary>
        public float duration;

        /// <summary>Number of ParticleSystem components found.</summary>
        public int particleSystemCount;

        /// <summary>Number of snapshots taken.</summary>
        public int snapshotCount;

        /// <summary>Whether progressive (stepped) simulation was used for sub-emitters.</summary>
        public bool usedProgressiveMode;

        /// <summary>The snapshot data at each time step.</summary>
        public List<ParticleSnapshot> snapshots = new List<ParticleSnapshot>();

        /// <summary>Average particle count across all snapshots.</summary>
        public float averageParticleCount;

        /// <summary>Timestamp of when this was sampled.</summary>
        public string sampledAt;
    }
}
