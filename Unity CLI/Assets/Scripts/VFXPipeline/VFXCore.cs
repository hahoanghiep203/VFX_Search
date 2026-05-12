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
        private const float OrbitRadius = 5f;
        private const float OrbitHeight = 4f;
        private const float OrbitPitch  = 25f;

        public static void CaptureView(Camera cam, RenderTexture rt, string path, int viewIndex, int viewCount)
        {
            float yaw = -360f * viewIndex / viewCount;
            float yawRad = yaw * Mathf.Deg2Rad;

            cam.transform.position = new Vector3(
                Mathf.Sin(yawRad) * OrbitRadius,
                OrbitHeight,
                -Mathf.Cos(yawRad) * OrbitRadius);
            cam.transform.eulerAngles = new Vector3(OrbitPitch, -yaw, 0f);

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
