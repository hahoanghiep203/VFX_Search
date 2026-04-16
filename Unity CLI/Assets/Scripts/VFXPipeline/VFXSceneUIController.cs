using UnityEngine;
using UnityEngine.UI;
using System.Collections.Generic;
using System.IO;
using VFXPipeline;

public class VFXSceneUIController : MonoBehaviour
{
    [Header("UI Buttons")]
    public Button btnLoadPrefab;
    public Button btnRecordKinematic;
    public Button btnCaptureImages;
    public Button btnToggleVFX;
    public Button btnProcessFolder;

    [Header("Settings")]
    public GameObject prefabToLoad;
    public Transform spawnPoint;
    public string outputRoot = "VFXData";
    public SamplingSettings samplingSettings = new SamplingSettings();
    public CaptureSettings captureSettings = new CaptureSettings();

    private GameObject activeInstance;

    void Start()
    {
        // Assign listeners
        btnLoadPrefab.onClick.AddListener(LoadPrefab);
        btnRecordKinematic.onClick.AddListener(RecordKinematic);
        btnCaptureImages.onClick.AddListener(CaptureImages);
        btnToggleVFX.onClick.AddListener(ToggleVFX);
        btnProcessFolder.onClick.AddListener(ProcessFolder);
    }

    public void LoadPrefab()
    {
        if (prefabToLoad == null)
        {
            Debug.LogError("Please assign a prefab to load!");
            return;
        }

        VFXSceneManager manager = FindFirstObjectByType<VFXSceneManager>();
        if (manager != null)
        {
            manager.currentPrefab = prefabToLoad;
            manager.LoadPrefab();
            // Sync the active instance back to the UI controller for other buttons
            activeInstance = manager.GetComponentInChildren<VFXSceneManager>().currentPrefab != null ? 
                GameObject.Find($"VFX_Instance_{prefabToLoad.name}") : null;
        }
        else
        {
            Debug.LogError("[VFX UI] No VFXSceneManager found in scene to handle loading.");
        }
    }

    public void RecordKinematic()
    {
        VFXSceneManager manager = FindFirstObjectByType<VFXSceneManager>();
        if (manager == null) { Debug.LogError("No VFXSceneManager found!"); return; }
        
        manager.RecordKinematic();
    }

    public void CaptureImages()
    {
        if (prefabToLoad == null)
        {
            Debug.LogError("Please assign a prefab to load!");
            return;
        }

        VFXSceneManager manager = FindFirstObjectByType<VFXSceneManager>();
        if (manager != null)
        {
            manager.currentPrefab = prefabToLoad; 
            manager.LoadPrefab(); 
            manager.CaptureImages();
        }
        else
        {
            Debug.LogError("[VFX UI] No VFXSceneManager found in scene to handle capture.");
        }
    }

    public void ToggleVFX()
    {
        if (activeInstance == null) return;
        
        Vfxgraphcontroller controller = activeInstance.GetComponent<Vfxgraphcontroller>();
        if (controller == null) controller = activeInstance.GetComponentInChildren<Vfxgraphcontroller>();

        if (controller != null)
        {
            // We'll use a simple toggle based on a custom state or just Play for now
            controller.PlayAllVFX(); 
            Debug.Log("[VFX UI] VFX Played");
        }
    }

    [ContextMenu("Process Folder")]
    public void ProcessFolder()
    {
        #if UNITY_EDITOR
        // We can use the logic from VFXSceneManager since we are in the editor
        // To avoid duplicating the heavy loop, we can find a VFXSceneManager in the scene and call it
        VFXSceneManager manager = FindFirstObjectByType<VFXSceneManager>();
        if (manager != null)
        {
            manager.ProcessFolder();
        }
        else
        {
            Debug.LogError("[VFX UI] No VFXSceneManager found in scene to handle folder processing.");
        }
        #else
        Debug.LogError("[VFX UI] Folder processing is only available in the Unity Editor.");
        #endif
    }

    private void SaveKRepresentation(KinematicRepresentation k)
    {
        string absolutePath = Path.Combine(Application.dataPath, "..", outputRoot);
        string filePath = Path.Combine(absolutePath, "Representations", $"{activeInstance.name}_K.json");
        
        Directory.CreateDirectory(Path.GetDirectoryName(filePath));
        File.WriteAllText(filePath, JsonUtility.ToJson(k, true));
        Debug.Log($"[VFX UI] Kinematic data saved to {filePath}");
    }
}
