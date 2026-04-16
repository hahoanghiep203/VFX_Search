using UnityEngine;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine.VFX;
using UnityEngine.Rendering.Universal;
using VFXPipeline;

public class VFXSceneManager : MonoBehaviour
{
    [Header("Target Settings")]
    public GameObject currentPrefab;
    public Transform spawnPoint = null;
    
    [Header("Pipeline Settings")]
    public string outputRoot = "VFXData";
    public string prefabFolderPath = "Assets/VFX Prefabs";
    public float simulationSpeed = 1f;
    public SamplingSettings samplingSettings = new SamplingSettings();
    public CaptureSettings captureSettings = new CaptureSettings();

    private GameObject activeInstance;

    // --- BUTTON ACTIONS ---

    /// <summary>
    /// Loads the current prefab into the scene.
    /// </summary>
    public void LoadPrefab()
    {
        if (currentPrefab == null)
        {
            Debug.LogError("[VFXManager] No prefab assigned!");
            return;
        }

        // Cleanup previous
        if (activeInstance != null) Destroy(activeInstance);

        Vector3 pos = Vector3.zero;
        Quaternion rot = Quaternion.identity;

        activeInstance = Instantiate(currentPrefab, pos, rot);
        activeInstance.name = $"VFX_Instance_{currentPrefab.name}";

        // Scale down the instance so that its max dimension is 4
        float maxDim = 0f;
        var samplingResult = VFXCore.SampleInstance(activeInstance, samplingSettings);
        
        if (samplingResult != null && samplingResult.snapshots.Count > 0)
        {
            foreach (var snapshot in samplingResult.snapshots)
            {
                foreach (var p in snapshot.positions)
                {
                    Vector3 v = p.ToVector3();
                    maxDim = Mathf.Max(maxDim, Mathf.Abs(v.x), Mathf.Abs(v.y), Mathf.Abs(v.z));
                }
            }
        }
        else
        {
            // Fallback for VFX Graph: Use Renderer bounds
            var renderer = activeInstance.GetComponentInChildren<Renderer>();
            if (renderer != null)
            {
                Vector3 size = renderer.bounds.size;
                maxDim = Mathf.Max(size.x, size.y, size.z);
            }
        }

        if (maxDim > 4f)
        {
            float scaleFactor = 4f / maxDim;
            activeInstance.transform.localScale = Vector3.one * scaleFactor;
            Debug.Log($"[VFXManager] Scaled {currentPrefab.name} by {scaleFactor:F2} to fit max dimension of 4 (MaxDim: {maxDim:F2}).");
        }
        
        Debug.Log($"[VFXManager] Loaded {currentPrefab.name} into scene at (0,0,0).");
    }

    public void RecordKinematic()
    {
        if (activeInstance == null) { Debug.LogError("Load prefab first!"); return; }
        
        var result = VFXCore.SampleInstance(activeInstance, samplingSettings);
        if (result != null)
        {
            var kRep = VFXCore.ProcessKinematic(result);
            SaveKRepresentation(kRep);
        }
    }

    public void CaptureImages()
    {
        if (activeInstance == null) { Debug.LogError("Load prefab first!"); return; }
        StartCoroutine(CaptureFramesRoutine());
    }

    private (Camera cam, RenderTexture rt) SetupCaptureCamera()
    {
        var camGO = new GameObject("__VFXCam__");
        var cam = camGO.AddComponent<Camera>();
        
        // URP Specific Setup
        var urpData = cam.GetUniversalAdditionalCameraData();
        if (urpData != null)
        {
            urpData.renderPostProcessing = true; // Enable for better skybox blending
        }
        
        cam.clearFlags = CameraClearFlags.Skybox;
        cam.farClipPlane = 1000f; 
        
        // Use HDR format to better capture skybox colors
        var rt = new RenderTexture(captureSettings.resolution, captureSettings.resolution, 24, RenderTextureFormat.DefaultHDR);
        cam.targetTexture = rt;
        
        return (cam, rt);
    }

    private IEnumerator CaptureFramesRoutine()
    {
        string absolutePath = Path.Combine(Application.dataPath, "..", outputRoot);
        string folder = Path.Combine(absolutePath, "Frames", activeInstance.name);
        Directory.CreateDirectory(folder);

        var (cam, rt) = SetupCaptureCamera();

        // Start VFX
        var allVFX = activeInstance.GetComponentsInChildren<Component>(true);
        foreach (var comp in allVFX)
        {
            if (comp is ParticleSystem ps) ps.Play();
            else if (comp is VisualEffect vfx) vfx.Play();
        }

        List<string> allPaths = new List<string>();
        float timeStep = samplingSettings.maxDuration / samplingSettings.sampleCount;

        for (int i = 0; i < samplingSettings.sampleCount; i++)
        {
            float targetTime = timeStep * (i + 0.5f);
            
            // Wait until the VFX has reached the target time
            float startTime = Time.time;
            while (Time.time - startTime < targetTime)
            {
                yield return null; 
            }

            for (int v = 0; v < captureSettings.viewCount; v++)
            {
                string path = Path.Combine(folder, $"{activeInstance.name}_{i}_{v}.png");
                string capturedPath = VFXCore.CaptureSingleFrame(activeInstance, cam, rt, path, v, captureSettings.viewCount, captureSettings);
                allPaths.Add(capturedPath);
            }
        }

        UnityEngine.Object.DestroyImmediate(cam.gameObject);
        UnityEngine.Object.DestroyImmediate(rt);
        Debug.Log($"[VFXManager] Images captured to {folder}");
    }

    public void ToggleVFX()
    {
        if (activeInstance == null) return;
        
        Vfxgraphcontroller controller = activeInstance.GetComponent<Vfxgraphcontroller>();
        if (controller == null) controller = activeInstance.GetComponentInChildren<Vfxgraphcontroller>();

        if (controller != null)
        {
            // Simple toggle logic: if it's playing, stop it; otherwise play.
            // Since we don't have a 'isPlaying' state, we'll just call Play for this demo
            // or you can implement a boolean in Vfxgraphcontroller.
            controller.PlayAllVFX(); 
            Debug.Log("[VFXManager] Triggered PlayAllVFX");
        }
    }

    public void StopVFX()
    {
        if (activeInstance == null) return;
        Vfxgraphcontroller controller = activeInstance.GetComponent<Vfxgraphcontroller>();
        if (controller == null) controller = activeInstance.GetComponentInChildren<Vfxgraphcontroller>();
        if (controller != null) controller.StopAllVFX();
    }

    public void ProcessFolder()
    {
        if (string.IsNullOrEmpty(prefabFolderPath))
        {
            Debug.LogError("[VFXManager] Prefab folder path is empty!");
            return;
        }

        StartCoroutine(ProcessFolderRoutine());
    }

    private IEnumerator ProcessFolderRoutine()
    {
        #if UNITY_EDITOR
        float originalTimeScale = Time.timeScale;
        Time.timeScale = simulationSpeed; // Use custom speed variable

        string[] guids = UnityEditor.AssetDatabase.FindAssets("t:Prefab", new[] { prefabFolderPath });
        if (guids.Length == 0)
        {
            Debug.LogWarning($"[VFXManager] No prefabs found in {prefabFolderPath}");
            Time.timeScale = originalTimeScale;
            yield break;
        }

        Debug.Log($"[VFXManager] Starting batch process for {guids.Length} prefabs (TimeScale: {simulationSpeed}x)...");

        foreach (var guid in guids)
        {
            string path = UnityEditor.AssetDatabase.GUIDToAssetPath(guid);
            GameObject prefab = UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (prefab == null) continue;

            // 1. Load into scene (Visual feedback and ensures initialization)
            currentPrefab = prefab;
            LoadPrefab();
            
            // Wait a frame to ensure Unity has fully initialized the instance and VFX Graph
            yield return null;

            string absoluteOutputPath = Path.Combine(Application.dataPath, "..", outputRoot);
            
            // 2. Sample Kinematics from the active instance
            var samplingResult = VFXCore.SampleInstance(activeInstance, samplingSettings);
            if (samplingResult == null)
            {
                Debug.LogWarning($"[VFXManager] Skipping {prefab.name}: Sampling failed.");
                continue;
            }

            // 3. Capture Frames from the active instance
            string frameFolder = Path.Combine(absoluteOutputPath, "Frames", prefab.name);
            Directory.CreateDirectory(frameFolder);
            
            var (cam, rt) = SetupCaptureCamera();

            // Start VFX
            float currentBatchScale = Time.timeScale;
            Time.timeScale = 1.0f; // Force 1x speed during capture to prevent "skipping" short effects

            var allVFX = activeInstance.GetComponentsInChildren<Component>(true);
            foreach (var comp in allVFX)
            {
                if (comp is ParticleSystem ps) 
                {
                    ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
                    ps.Play();
                }
                else if (comp is VisualEffect vfx) 
                {
                    vfx.Stop();
                    vfx.Play();
                }
            }

            // IMPORTANT: Wait a few frames for the VFX to actually start emitting
            // This prevents the "first frame is empty" issue
            for(int w = 0; w < 5; w++) yield return null;

            List<string> framePathsList = new List<string>();
            float timeStep = samplingSettings.maxDuration / samplingSettings.sampleCount;

            for (int i = 0; i < samplingSettings.sampleCount; i++)
            {
                float targetTime = timeStep * (i + 0.5f);
                float startTime = Time.time;
                while (Time.time - startTime < targetTime)
                {
                    if (activeInstance == null) break;
                    yield return null; 
                }

                if (activeInstance == null) break;

                for (int v = 0; v < captureSettings.viewCount; v++)
                {
                    string framePath = Path.Combine(frameFolder, $"{prefab.name}_{i}_{v}.png");
                    string capturedPath = VFXCore.CaptureSingleFrame(activeInstance, cam, rt, framePath, v, captureSettings.viewCount, captureSettings);
                    framePathsList.Add(capturedPath);
                }
            }
            
            Time.timeScale = currentBatchScale; // Restore batch speed
            string[] framePaths = framePathsList.ToArray();
            UnityEngine.Object.DestroyImmediate(cam.gameObject);
            UnityEngine.Object.DestroyImmediate(rt);

            // 4. Process K and S
            var kRep = VFXCore.ProcessKinematic(samplingResult);
            var sRep = VFXCore.ProcessSemantic(prefab.name, framePaths);

            // 5. Assemble and Save
            var finalRep = new VFXRepresentation
            {
                prefabName = prefab.name,
                prefabPath = path,
                S = sRep,
                K = kRep,
                timestamp = System.DateTime.UtcNow.ToString("o")
            };

            string json = JsonUtility.ToJson(finalRep, true);
            string filePath = Path.Combine(absoluteOutputPath, "Representations", $"{prefab.name}.json");
            Directory.CreateDirectory(Path.GetDirectoryName(filePath));
            File.WriteAllText(filePath, json);

            Debug.Log($"[VFXManager] Processed: {prefab.name}");

            // Cleanup instance before next prefab
            if (activeInstance != null) Destroy(activeInstance);
            
            // Small delay to prevent Unity from freezing during large batches
            yield return new WaitForSeconds(0.1f);
        }
        
        Time.timeScale = originalTimeScale; // Restore original speed
        Debug.Log($"[VFXManager] Batch processing complete for folder: {prefabFolderPath}");
        #else
        Debug.LogError("[VFXManager] ProcessFolder can only be run in the Unity Editor.");
        #endif
    }

    private void SaveKRepresentation(KinematicRepresentation k)
    {
        string absolutePath = Path.Combine(Application.dataPath, "..", outputRoot);
        string filePath = Path.Combine(absolutePath, "Representations", $"{activeInstance.name}_K.json");
        
        Directory.CreateDirectory(Path.GetDirectoryName(filePath));
        File.WriteAllText(filePath, JsonUtility.ToJson(k, true));
        Debug.Log($"[VFXManager] Kinematic data saved to {filePath}");
    }
}
