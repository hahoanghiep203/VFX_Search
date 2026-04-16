using UnityEngine;
using UnityEditor;
using System.IO;
using VFXPipeline;

public class VFXPipelineTester : EditorWindow
{
    // Pipeline Settings
    private GameObject prefabToTest;
    private string outputRoot = "VFXData";

    // Runtime Control Settings
    private GameObject runtimeTarget;

    [MenuItem("VFX Pipeline/VFX Manager")]
    public static void ShowWindow()
    {
        GetWindow<VFXPipelineTester>("VFX Manager");
    }

    private void OnGUI()
    {
        // --- SECTION 1: Pipeline Processing ---
        GUILayout.Label("VFX Representation Pipeline", EditorStyles.boldLabel);
        EditorGUILayout.BeginVertical("box");
        
        prefabToTest = (GameObject)EditorGUILayout.ObjectField("Prefab to Process", prefabToTest, typeof(GameObject), true);
        outputRoot = EditorGUILayout.TextField("Output Root", outputRoot);

        if (GUILayout.Button("Run Full Pipeline (S, K)"))
        {
            if (prefabToTest == null)
            {
                Debug.LogError("Please assign a prefab to test.");
            }
            else
            {
                var samplingSettings = new SamplingSettings();
                var captureSettings = new CaptureSettings();
                string absoluteOutputPath = Path.Combine(Application.dataPath, "..", outputRoot);

                // Use VFXCore instead of the deleted Coordinator
                var samplingResult = VFXCore.Sample(prefabToTest, samplingSettings);
                if (samplingResult != null)
                {
                    string frameFolder = Path.Combine(absoluteOutputPath, "Frames", prefabToTest.name);
                    
                    // Synchronous capture is no longer supported for VFX Graphs.
                    // We return an empty array and warn the user to use the Scene Manager.
                    string[] framePaths = new string[0];
                    Debug.LogWarning($"[VFXPipelineTester] Synchronous capture is not supported for {prefabToTest.name}. Please use the VFXSceneManager in-scene for correct images.");

                    var kRep = VFXCore.ProcessKinematic(samplingResult);
                    var sRep = VFXCore.ProcessSemantic(prefabToTest.name, framePaths);

                    var finalRep = new VFXRepresentation
                    {
                        prefabName = prefabToTest.name,
                        prefabPath = samplingResult.prefabPath,
                        S = sRep,
                        K = kRep,
                        timestamp = System.DateTime.UtcNow.ToString("o")
                    };

                    string json = JsonUtility.ToJson(finalRep, true);
                    string filePath = Path.Combine(absoluteOutputPath, "Representations", $"{prefabToTest.name}.json");
                    Directory.CreateDirectory(Path.GetDirectoryName(filePath));
                    File.WriteAllText(filePath, json);
                }
                Debug.Log($"Pipeline complete. Check folder: {absoluteOutputPath}");
            }
        }
        EditorGUILayout.EndVertical();

        GUILayout.Space(20);

        // --- SECTION 2: Runtime Control ---
        GUILayout.Label("VFX Runtime Control", EditorStyles.boldLabel);
        EditorGUILayout.BeginVertical("box");

        runtimeTarget = (GameObject)EditorGUILayout.ObjectField("Target Object", runtimeTarget, typeof(GameObject), true);

        GUILayout.Space(5);
        EditorGUILayout.BeginHorizontal();
        if (GUILayout.Button("▶ Play All"))
        {
            ExecuteRuntimeCommand("PlayAllVFX");
        }
        if (GUILayout.Button("⏹ Stop All"))
        {
            ExecuteRuntimeCommand("StopAllVFX");
        }
        EditorGUILayout.EndHorizontal();
        
        EditorGUILayout.EndVertical();
    }

    private void ExecuteRuntimeCommand(string methodName)
    {
        if (runtimeTarget == null)
        {
            Debug.LogError("Please assign a Target Object first.");
            return;
        }

        Vfxgraphcontroller controller = runtimeTarget.GetComponent<Vfxgraphcontroller>();
        if (controller == null)
        {
            controller = runtimeTarget.GetComponentInChildren<Vfxgraphcontroller>();
        }

        if (controller != null)
        {
            if (methodName == "PlayAllVFX") controller.PlayAllVFX();
            else if (methodName == "StopAllVFX") controller.StopAllVFX();
        }
        else
        {
            Debug.LogError("No Vfxgraphcontroller script found on the target object or its children.");
        }
    }
}

