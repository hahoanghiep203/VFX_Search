using UnityEngine;
using UnityEngine.UI;
using System.Collections;
using System.IO;
using UnityEngine.VFX;
using UnityEngine.Rendering.Universal;
using VFXPipeline;

public class VFXSceneManager : MonoBehaviour
{
    [Header("Target")]
    public GameObject currentPrefab;
    public Transform groundReference;

    [Header("Pipeline")]
    public string outputRoot = "VFXData";
    public string prefabFolderPath = "Assets/VFX Prefabs";
    public float captureDuration = 5f;
    public int captureFrameRate = 8;
    public CaptureSettings captureSettings = new CaptureSettings();
    public MultiCaptureSettings multiCaptureSettings = new MultiCaptureSettings();

    [Header("UI Buttons")]
    public Button btnLoadPrefab;
    public Button btnRecordMultiK;
    public Button btnCaptureImages;
    public Button btnToggleVFX;
    public Button btnProcessFolder;

    private GameObject activeInstance;

    void Start()
    {
        if (btnLoadPrefab != null)    btnLoadPrefab.onClick.AddListener(LoadPrefab);
        if (btnRecordMultiK != null)  btnRecordMultiK.onClick.AddListener(RecordMultiComponentK);
        if (btnCaptureImages != null) btnCaptureImages.onClick.AddListener(CaptureImages);
        if (btnToggleVFX != null)     btnToggleVFX.onClick.AddListener(ToggleVFX);
        if (btnProcessFolder != null) btnProcessFolder.onClick.AddListener(ProcessFolder);
    }

    // ───────────────────── Prefab loading ─────────────────────

    private Vector3 SpawnPosition => groundReference != null ? groundReference.position : Vector3.zero;

    public void LoadPrefab()
    {
        LoadPrefab(verbose: true);
    }

    private void LoadPrefab(bool verbose)
    {
        if (currentPrefab == null)
        {
            Debug.LogError("[VFXManager] No prefab assigned!");
            return;
        }

        if (activeInstance != null) Destroy(activeInstance);

        activeInstance = Instantiate(currentPrefab, SpawnPosition, Quaternion.identity);
        activeInstance.name = $"VFX_Instance_{currentPrefab.name}";
        StripMissingScripts(activeInstance);

        if (verbose)
            Debug.Log($"[VFXManager] Loaded {currentPrefab.name} at {SpawnPosition}.");
    }

    private static void StripMissingScripts(GameObject root)
    {
#if UNITY_EDITOR
        foreach (var t in root.GetComponentsInChildren<Transform>(true))
        {
            if (t == null) continue;
            UnityEditor.GameObjectUtility.RemoveMonoBehavioursWithMissingScript(t.gameObject);
        }
#endif
    }

    // ───────────────────── MultiK recording ─────────────────────

    public void RecordMultiComponentK()
    {
        if (activeInstance == null) { Debug.LogError("[VFXManager] Load prefab first!"); return; }
        StartCoroutine(RecordMultiComponentKStandalone());
    }

    private IEnumerator RecordMultiComponentKStandalone()
    {
        yield return RecordMultiComponentKRoutine(activeInstance, currentPrefab);
        string prefabName = currentPrefab != null ? currentPrefab.name : activeInstance.name;
        Debug.Log($"[VFXManager] Multi-component K recorded for {prefabName}.");
    }

    private IEnumerator RecordMultiComponentKRoutine(GameObject instance, GameObject sourcePrefab)
    {
        ResetAllVfx(instance);
        yield return null;

        var components = VFXMultiCapture.Discover(instance);
        if (components.Count == 0)
        {
            Debug.LogWarning($"[VFXManager] No capturable components found on {instance.name}");
            yield break;
        }

        PlayAllVfx(instance);
        for (int w = 0; w < 5; w++) yield return null;

        float duration = captureDuration;
        int fc = Mathf.Max(1, Mathf.RoundToInt(captureDuration * captureFrameRate));
        float startTime = Time.time;

        for (int i = 0; i < fc; i++)
        {
            float targetT = duration * i / fc;
            while (Time.time - startTime < targetT)
            {
                if (instance == null) yield break;
                yield return null;
            }

            foreach (var c in components)
            {
                if (c.sourceTransform == null) continue;
                c.frames.Add(VFXMultiCapture.SampleFrame(c, targetT));
            }
        }

        string absoluteOutputPath = Path.Combine(Application.dataPath, "..", outputRoot);
        string prefabName = sourcePrefab != null ? sourcePrefab.name : instance.name.Replace("VFX_Instance_", "");
        string prefabPath = "SceneInstance";
#if UNITY_EDITOR
        if (sourcePrefab != null)
        {
            string p = UnityEditor.AssetDatabase.GetAssetPath(sourcePrefab);
            if (!string.IsNullOrEmpty(p)) prefabPath = p;
        }
#endif

        multiCaptureSettings.duration = captureDuration;
        multiCaptureSettings.frameCount = Mathf.RoundToInt(captureDuration * captureFrameRate);

        string outputPath = Path.Combine(absoluteOutputPath, "MultiK", $"{prefabName}.json");
        string renderedDir = Path.Combine("Frames", instance.name);

        VFXMultiCapture.WriteCapture(instance, components, multiCaptureSettings,
            prefabName, prefabPath, outputPath, renderedDir);
    }

    // ───────────────────── Image capture ─────────────────────

    public void CaptureImages()
    {
        if (activeInstance == null) { Debug.LogError("[VFXManager] Load prefab first!"); return; }
        StartCoroutine(CaptureFramesRoutine());
    }

    private IEnumerator CaptureFramesRoutine()
    {
        string absolutePath = Path.Combine(Application.dataPath, "..", outputRoot);
        string folder = Path.Combine(absolutePath, "Frames", activeInstance.name);
        Directory.CreateDirectory(folder);
        var (cam, rt) = SetupCaptureCamera();

        Bounds maxBounds = CalculateMaxBounds(activeInstance, captureDuration);

        PlayAllVfx(activeInstance);
        for (int w = 0; w < 5; w++) yield return null;

        float duration = captureDuration;
        int fc = Mathf.Max(1, Mathf.RoundToInt(captureDuration * captureFrameRate));
        int vc = Mathf.Max(1, captureSettings.viewCount);
        float simStart = Time.time;

        for (int i = 0; i < fc; i++)
        {
            float targetTime = duration * i / fc;
            while (Time.time - simStart < targetTime) yield return null;

            for (int v = 0; v < vc; v++)
            {
                string path = Path.Combine(folder, $"{activeInstance.name}_{i}_{v}.png");
                VFXCore.CaptureView(cam, rt, path, v, vc, maxBounds);
            }
        }

        Object.DestroyImmediate(cam.gameObject);
        Object.DestroyImmediate(rt);
        Debug.Log($"[VFXManager] Images captured to {folder}");
    }

    // ───────────────────── VFX playback ─────────────────────

    public void ToggleVFX()
    {
        if (activeInstance == null) return;
        var controller = activeInstance.GetComponentInChildren<Vfxgraphcontroller>();
        if (controller != null) controller.PlayAllVFX();
    }

    public void StopVFX()
    {
        if (activeInstance == null) return;
        var controller = activeInstance.GetComponentInChildren<Vfxgraphcontroller>();
        if (controller != null) controller.StopAllVFX();
    }

    // ───────────────────── Batch processing ─────────────────────

    [ContextMenu("Process Folder")]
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
        string[] guids = UnityEditor.AssetDatabase.FindAssets("t:Prefab", new[] { prefabFolderPath });
        if (guids.Length == 0)
        {
            Debug.LogWarning($"[VFXManager] No prefabs found in {prefabFolderPath}");
            yield break;
        }

        Debug.Log($"[VFXManager] Batch processing {guids.Length} prefabs...");
        int processed = 0;
        string absoluteOutputPath = Path.Combine(Application.dataPath, "..", outputRoot);

        foreach (var guid in guids)
        {
            yield return new WaitForSeconds(0.2f);

            var prevFilter = Debug.unityLogger.filterLogType;
            Debug.unityLogger.filterLogType = LogType.Error;

            string path = UnityEditor.AssetDatabase.GUIDToAssetPath(guid);
            GameObject prefab = UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (prefab == null) { Debug.unityLogger.filterLogType = prevFilter; continue; }
            currentPrefab = prefab;
            
            string safeName = prefab.name.Length > 50 ? prefab.name.Substring(0, 50).Trim() : prefab.name;

            LoadPrefab(verbose: false);
            Debug.unityLogger.filterLogType = prevFilter;

            if (activeInstance == null)
            {
                Debug.LogWarning($"[VFXManager] Skipping {prefab.name}: instantiation failed.");
                continue;
            }

            // Discover MultiK components
            ResetAllVfx(activeInstance);
            yield return null;
            if (activeInstance == null)
            {
                Debug.LogWarning($"[VFXManager] Skipping {safeName}: destroyed itself immediately.");
                continue;
            }
            var mkComponents = VFXMultiCapture.Discover(activeInstance);

            // Setup capture camera + output folder
            string frameFolder = Path.Combine(absoluteOutputPath, "Frames", safeName);
            Directory.CreateDirectory(frameFolder);
            var (cam, rt) = SetupCaptureCamera();

            Bounds maxBounds = CalculateMaxBounds(activeInstance, captureDuration);

            // Play and capture
            PlayAllVfx(activeInstance);
            for (int w = 0; w < 5; w++) yield return null;

            float duration = captureDuration;
            int fc = Mathf.Max(1, Mathf.RoundToInt(captureDuration * captureFrameRate));
            int vc = Mathf.Max(1, captureSettings.viewCount);
            float simStart = Time.time;

            for (int i = 0; i < fc; i++)
            {
                float targetT = duration * i / fc;
                while (Time.time - simStart < targetT)
                {
                    if (activeInstance == null) break;
                    yield return null;
                }
                if (activeInstance == null) break;

                for (int v = 0; v < vc; v++)
                {
                    string framePath = Path.Combine(frameFolder, $"{safeName}_{i}_{v}.png");
                    VFXCore.CaptureView(cam, rt, framePath, v, vc, maxBounds);
                }

                foreach (var c in mkComponents)
                {
                    if (c.sourceTransform == null) continue;
                    c.frames.Add(VFXMultiCapture.SampleFrame(c, targetT));
                }
            }

            Object.DestroyImmediate(cam.gameObject);
            Object.DestroyImmediate(rt);

            // Write MultiK JSON
            multiCaptureSettings.duration = captureDuration;
            multiCaptureSettings.frameCount = Mathf.RoundToInt(captureDuration * captureFrameRate);

            string prefabName = safeName;
            string prefabPath = UnityEditor.AssetDatabase.GetAssetPath(prefab);
            string mkPath = Path.Combine(absoluteOutputPath, "MultiK", $"{prefabName}.json");
            string renderedDir = Path.Combine("Frames", safeName);

            VFXMultiCapture.WriteCapture(activeInstance != null ? activeInstance : null, mkComponents, multiCaptureSettings,
                prefabName, prefabPath, mkPath, renderedDir);

            processed++;
            Debug.Log($"[VFXManager] [{processed}/{guids.Length}] {prefab.name} — {mkComponents.Count} components, {fc} frames.");

            if (activeInstance != null) Destroy(activeInstance);
        }

        Debug.Log($"[VFXManager] Batch complete: {processed}/{guids.Length} prefabs processed.");
#else
        Debug.LogError("[VFXManager] ProcessFolder can only be run in the Unity Editor.");
        yield break;
#endif
    }

    // ───────────────────── Helpers ─────────────────────

    private static void PlayAllVfx(GameObject instance)
    {
        foreach (var comp in instance.GetComponentsInChildren<Component>(true))
        {
            if (comp == null) continue;
            if (comp is ParticleSystem ps)
            {
                ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
                ps.Clear(true);
                ps.Play();
            }
            else if (comp is VisualEffect vfx) { vfx.Stop(); vfx.Play(); }
            else if (comp is TrailRenderer tr) { tr.Clear(); tr.emitting = true; }
        }
    }

    private static void ResetAllVfx(GameObject instance)
    {
        foreach (var comp in instance.GetComponentsInChildren<Component>(true))
        {
            if (comp == null) continue;
            if (comp is ParticleSystem ps)
            {
                ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
                ps.Clear(true);
            }
            else if (comp is VisualEffect vfx) { vfx.Stop(); }
            else if (comp is TrailRenderer tr) { tr.Clear(); tr.emitting = false; }
        }
    }

    private Bounds CalculateMaxBounds(GameObject instance, float duration)
    {
        Bounds maxBounds = new Bounds(SpawnPosition, Vector3.zero);
        bool hasBounds = false;

        // Reset first
        ResetAllVfx(instance);
        
        // Fast forward simulation
        float step = 0.1f;
        for (float t = 0; t <= duration; t += step)
        {
            foreach (var ps in instance.GetComponentsInChildren<ParticleSystem>())
            {
                // simulate without updating children to avoid double simulation
                ps.Simulate(step, true, false, false);
            }
            
            foreach (var renderer in instance.GetComponentsInChildren<Renderer>())
            {
                // ONLY look at actual VFX renderers. Skip giant standard MeshRenderers (like ground planes).
                if (!(renderer is ParticleSystemRenderer) && !(renderer is TrailRenderer) && renderer.GetType().Name != "VFXRenderer")
                {
                    continue;
                }

                // Ignore empty bounds
                if (renderer.bounds.extents.sqrMagnitude > 0.001f)
                {
                    if (!hasBounds)
                    {
                        maxBounds = renderer.bounds;
                        hasBounds = true;
                    }
                    else
                    {
                        maxBounds.Encapsulate(renderer.bounds);
                    }
                }
            }
        }
        
        // Reset again so it plays normally during actual capture
        ResetAllVfx(instance);

        // Fallback if no renderer emitted anything (or it's completely invisible)
        if (!hasBounds)
        {
            maxBounds = new Bounds(SpawnPosition, new Vector3(5, 5, 5));
        }

        return maxBounds;
    }

    private (Camera cam, RenderTexture rt) SetupCaptureCamera()
    {
        var camGO = new GameObject("__VFXCam__");
        var cam = camGO.AddComponent<Camera>();

        var urpData = cam.GetUniversalAdditionalCameraData();
        if (urpData != null) urpData.renderPostProcessing = true;

        cam.clearFlags = CameraClearFlags.Skybox;
        cam.farClipPlane = 1000f;

        // Create the RenderTexture in sRGB space (LDR) so URP automatically applies 
        // gamma correction and tonemapping before we save it to a PNG.
        var rt = new RenderTexture(captureSettings.resolution, captureSettings.resolution, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
        cam.targetTexture = rt;
        return (cam, rt);
    }
}
