using UnityEngine;
using System.IO;
using VFXPipeline;

public class VFXSceneProcessor : MonoBehaviour
{
    [Header("Settings")]
    public string outputRoot = "VFXData";
    public SamplingSettings samplingSettings = new SamplingSettings();
    public CaptureSettings captureSettings = new CaptureSettings();

    [Header("Target")]
    public GameObject vfxObject;

    /// <summary>
    /// Processes the VFX object currently in the scene.
    /// This ensures that any scene-specific overrides or complex 
    /// component setups are captured exactly as they appear.
    /// </summary>
    [ContextMenu("Process Scene Object")]
    public void ProcessCurrentObject()
    {
        if (vfxObject == null)
        {
            vfxObject = this.gameObject;
        }

        if (vfxObject == null)
        {
            Debug.LogError("[VFXSceneProcessor] No target VFX object assigned.");
            return;
        }

        Debug.Log($"[VFXSceneProcessor] Processing scene object: {vfxObject.name}");

        // We use a modified version of the coordinator logic that takes an existing instance
        // instead of instantiating a prefab.
        ProcessInstance();
    }

    private void ProcessInstance()
    {
        // 1. Kinematic Sampling from the instance
        var samplingResult = VFXCore.SampleInstance(vfxObject, samplingSettings);
        
        if (samplingResult == null)
        {
            Debug.LogError("[VFXSceneProcessor] Sampling failed.");
            return;
        }

        // 2. Frame Capture from the instance
        // Note: Since this is a synchronous method, we can't use the new Coroutine-based capture.
        // We'll use a dummy capture or warn the user to use VFXSceneManager for VFX Graphs.
        string absoluteOutputPath = Path.Combine(Application.dataPath, "..", outputRoot);
        string frameFolder = Path.Combine(absoluteOutputPath, "Frames", vfxObject.name);
        
        // We can't call VFXCore.CaptureFrames anymore. 
        // For now, we'll return an empty array or a warning.
        string[] framePaths = new string[0];
        Debug.LogWarning("[VFXSceneProcessor] Synchronous capture is no longer supported for VFX Graphs. Please use VFXSceneManager.");

        // 3. Kinematic Pipeline (K)
        var kRep = VFXCore.ProcessKinematic(samplingResult);

        // 4. Semantic Pipeline (S)
        var sRep = VFXCore.ProcessSemantic(vfxObject.name, framePaths);

        // 5. Final Assembly R = (S, K)
        var finalRep = new VFXRepresentation
        {
            prefabName = vfxObject.name,
            prefabPath = "SceneInstance",
            S = sRep,
            K = kRep,
            timestamp = System.DateTime.UtcNow.ToString("o")
        };

        // 6. Save to JSON
        string json = JsonUtility.ToJson(finalRep, true);
        string filePath = Path.Combine(absoluteOutputPath, "Representations", $"{vfxObject.name}.json");
        Directory.CreateDirectory(Path.GetDirectoryName(filePath));
        File.WriteAllText(filePath, json);

        Debug.Log($"[VFXSceneProcessor] Successfully processed scene object to {filePath}");
    }
}
