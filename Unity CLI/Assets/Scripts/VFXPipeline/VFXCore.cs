using System;
using System.IO;
using UnityEngine;

namespace VFXPipeline
{
    [Serializable]
    public class CaptureSettings
    {
        public int resolution = 512;
        public int viewCount = 8;
    }

    public static class VFXCore
    {
        private const float OrbitPitch  = 25f;

        public static void CaptureView(Camera cam, RenderTexture rt, string path, int viewIndex, int viewCount, Bounds bounds)
        {
            float yaw = -360f * viewIndex / viewCount;
            float yawRad = yaw * Mathf.Deg2Rad;

            // Calculate framing based on bounds
            float maxExtent = Mathf.Max(bounds.extents.x, bounds.extents.y, bounds.extents.z);
            
            // Limit the maximum extent to ignore mathematically broken bounds 
            // (e.g., custom bounds or stray rogue sparks flying off to infinity)
            maxExtent = Mathf.Clamp(maxExtent, 0.1f, 6f);

            // Add a slight padding multiplier so the effect isn't touching the screen edges
            maxExtent *= 1.15f;
            
            // Calculate radius needed to fit the bounds in the camera's FOV (minimum 0.5 radius for tiny effects)
            float radius = Mathf.Max(0.5f, maxExtent / Mathf.Tan(cam.fieldOfView * 0.5f * Mathf.Deg2Rad));

            // Position camera relative to the bounds center
            Vector3 center = bounds.center;
            
            // Apply orbit height and radius based on the pitch angle
            float orbitHeight = center.y + (Mathf.Sin(OrbitPitch * Mathf.Deg2Rad) * radius);
            float orbitRadius = Mathf.Cos(OrbitPitch * Mathf.Deg2Rad) * radius;

            cam.transform.position = new Vector3(
                center.x + Mathf.Sin(yawRad) * orbitRadius,
                orbitHeight,
                center.z - Mathf.Cos(yawRad) * orbitRadius);

            // Look directly at the center of the bounds
            cam.transform.LookAt(center);

            cam.Render();

            RenderTexture.active = rt;
            Texture2D tex = new Texture2D(rt.width, rt.height, TextureFormat.RGBA32, false);
            tex.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0);
            tex.Apply();
            File.WriteAllBytes(path, tex.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(tex);
            RenderTexture.active = null;
        }
    }
}
