using UnityEngine;
using UnityEngine.UI;
using TMPro;
using System.Collections;
using System.Collections.Generic;
using System;

/// <summary>
/// VFX Library panel — loads prefabs and populates a manually-built ScrollView with thumbnail cards.
/// 
/// Setup:
/// 1. Build the Library panel UI manually in Unity (Panel + ScrollView + Content)
/// 2. Attach this script to any object (e.g. the VFXLibraryPanel itself)
/// 3. Drag the ScrollView's "Content" RectTransform into the contentRoot field
/// </summary>
public class VFXLibraryPanel : MonoBehaviour
{
    [Header("References (drag from scene)")]
    [Tooltip("The Content object inside your ScrollView (must have HorizontalLayoutGroup + ContentSizeFitter)")]
    [SerializeField] private RectTransform contentRoot;
    
    [Tooltip("Optional: Card template to clone. If left empty, cards will be built from code.")]
    [SerializeField] private GameObject cardTemplate;

    [Header("Settings")]
    [SerializeField] private string prefabFolderPath = "Assets/VFX Prefabs";

    [Header("Card Styling")]
    [SerializeField] private float cardSize = 130f;
    [SerializeField] private float thumbSize = 100f;
    [SerializeField] private int thumbnailResolution = 128;

    [Header("Colors")]
    [SerializeField] private Color cardColor = new Color32(45, 45, 45, 255);
    [SerializeField] private Color cardHoverColor = new Color32(74, 74, 74, 255);
    [SerializeField] private Color cardPressedColor = new Color32(59, 130, 246, 255);
    [SerializeField] private Color textColor = new Color32(204, 204, 204, 255);

    private List<GameObject> prefabRefs = new List<GameObject>();
    private readonly List<GameObject> createdCards = new List<GameObject>();
    private readonly Dictionary<string, GameObject> cardByPrefabName = new Dictionary<string, GameObject>(StringComparer.OrdinalIgnoreCase);
    private readonly Dictionary<string, GameObject> prefabByName = new Dictionary<string, GameObject>(StringComparer.OrdinalIgnoreCase);
    private Coroutine activeResultRoutine;
    private GameObject thumbnailCameraObject;
    private GameObject thumbnailInstance;
    private RenderTexture thumbnailRenderTexture;

    void Start()
    {
        if (contentRoot == null)
        {
            Debug.LogError("[VFXLibraryPanel] contentRoot is not assigned! Drag your ScrollView's Content object into the Inspector.");
            return;
        }

        LoadPrefabList();
        ClearVisibleCards();
    }

    void OnDisable()
    {
        CancelResultLoading();
    }

    private void CancelResultLoading()
    {
        if (activeResultRoutine != null)
        {
            StopCoroutine(activeResultRoutine);
            activeResultRoutine = null;
        }
        CleanupThumbnailCameraObjects();
    }

    public void ClearVisibleCards()
    {
        CancelResultLoading();
        HideCards();
    }

    private void HideCards()
    {
        for (int i = 0; i < createdCards.Count; i++)
        {
            if (createdCards[i] != null)
                createdCards[i].SetActive(false);
        }
    }

    IEnumerator LoadSearchResultsRoutine(IReadOnlyList<string> prefabNames)
    {
        var orderedPrefabNames = new List<string>();
        var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        for (int i = 0; i < prefabNames.Count; i++)
        {
            if (!TryResolvePrefab(prefabNames[i], out var canonicalName, out _))
                continue;
            if (seen.Add(canonicalName))
                orderedPrefabNames.Add(canonicalName);
        }

        if (orderedPrefabNames.Count == 0)
        {
            HideCards();
            activeResultRoutine = null;
            yield break;
        }

        GameObject camGO = null;
        Camera cam = null;
        RenderTexture rt = null;
        bool needsThumbnailCamera = false;
        for (int i = 0; i < orderedPrefabNames.Count; i++)
        {
            if (!cardByPrefabName.ContainsKey(orderedPrefabNames[i]))
            {
                needsThumbnailCamera = true;
                break;
            }
        }

        if (needsThumbnailCamera)
        {
            camGO = new GameObject("__ThumbnailCam__");
            thumbnailCameraObject = camGO;
            camGO.SetActive(false);
            cam = camGO.AddComponent<Camera>();
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0.15f, 0.15f, 0.15f, 1f);
            cam.orthographic = false;
            cam.fieldOfView = 30f;
            cam.nearClipPlane = 0.1f;
            cam.farClipPlane = 100f;

            rt = new RenderTexture(thumbnailResolution, thumbnailResolution, 24, RenderTextureFormat.ARGB32);
            thumbnailRenderTexture = rt;
            cam.targetTexture = rt;

            for (int i = 0; i < orderedPrefabNames.Count; i++)
            {
                string prefabName = orderedPrefabNames[i];
                if (cardByPrefabName.ContainsKey(prefabName))
                    continue;
                if (!prefabByName.TryGetValue(prefabName, out var prefab) || prefab == null)
                    continue;

                Texture2D thumbnail = null;
                yield return RenderThumbnailForPrefab(prefab, camGO, cam, rt, tex => thumbnail = tex);
                if (thumbnail != null)
                    CreateCard(prefab, thumbnail);
            }
        }

        if (cam != null)
            cam.targetTexture = null;
        RenderTexture.active = null;
        if (rt != null)
        {
            rt.Release();
            DestroyImmediate(rt);
        }
        if (camGO != null)
            DestroyImmediate(camGO);
        thumbnailCameraObject = null;
        thumbnailRenderTexture = null;

        HideCards();

        int visibleIndex = 0;
        for (int i = 0; i < orderedPrefabNames.Count; i++)
        {
            if (!cardByPrefabName.TryGetValue(orderedPrefabNames[i], out var card) || card == null)
                continue;
            card.SetActive(true);
            card.transform.SetSiblingIndex(visibleIndex++);
        }

        activeResultRoutine = null;
        Debug.Log($"[VFXLibrary] Showing {visibleIndex} search result cards.");
    }

    IEnumerator RenderThumbnailForPrefab(
        GameObject prefab,
        GameObject camGO,
        Camera cam,
        RenderTexture rt,
        Action<Texture2D> onReady
    )
    {
        var instance = Instantiate(prefab, new Vector3(1000, 1000, 1000), Quaternion.identity);
        thumbnailInstance = instance;
        instance.name = "__thumb_" + prefab.name;
        VFXPreviewGuard.GuardInstance(instance);

        camGO.SetActive(true);
        yield return null;
        yield return null;

        Bounds bounds = GetCombinedBounds(instance);
        float maxDim = Mathf.Max(bounds.size.x, bounds.size.y, bounds.size.z, 0.5f);
        float camDist = maxDim * 2f;
        Vector3 center = bounds.center;
        cam.transform.position = center + new Vector3(0.5f, 0.3f, -1f).normalized * camDist;
        cam.transform.LookAt(center);
        cam.Render();

        RenderTexture.active = rt;
        var tex = new Texture2D(thumbnailResolution, thumbnailResolution, TextureFormat.RGBA32, false);
        tex.ReadPixels(new Rect(0, 0, thumbnailResolution, thumbnailResolution), 0, 0);
        tex.Apply();
        RenderTexture.active = null;

        DestroyImmediate(instance);
        thumbnailInstance = null;
        camGO.SetActive(false);

        onReady?.Invoke(tex);
    }

    void LoadPrefabList()
    {
        prefabRefs.Clear();
        prefabByName.Clear();

        #if UNITY_EDITOR
        string[] guids = UnityEditor.AssetDatabase.FindAssets("t:Prefab", new[] { prefabFolderPath });
        foreach (var guid in guids)
        {
            string path = UnityEditor.AssetDatabase.GUIDToAssetPath(guid);
            var prefab = UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (prefab != null)
            {
                prefabRefs.Add(prefab);
                prefabByName[prefab.name] = prefab;
                prefabByName[path] = prefab;
            }
        }
        Debug.Log($"[VFXLibrary] Found {prefabRefs.Count} prefabs in {prefabFolderPath}");
        #else
        Debug.LogWarning("[VFXLibrary] Runtime prefab loading requires Addressables or Resources folder.");
        #endif
    }

    void CreateCard(GameObject prefab, Texture2D thumbnail)
    {
        GameObject card;

        // If template is assigned, clone it; otherwise build from code
        if (cardTemplate != null)
        {
            card = Instantiate(cardTemplate, contentRoot, false);
            card.name = $"Card_{prefab.name}";
            card.SetActive(true);
        }
        else
        {
            // Fallback: build card from scratch
            card = new GameObject($"Card_{prefab.name}", typeof(RectTransform), typeof(Image), typeof(Button), typeof(LayoutElement));
            card.transform.SetParent(contentRoot, false);

            var le = card.GetComponent<LayoutElement>();
            le.preferredWidth = cardSize;
            le.preferredHeight = cardSize;

            var cardImg = card.GetComponent<Image>();
            cardImg.color = cardColor;

            // Thumbnail image
            var thumbGO = new GameObject("Thumbnail", typeof(RectTransform), typeof(RawImage));
            thumbGO.transform.SetParent(card.transform, false);
            var thumbRT = thumbGO.GetComponent<RectTransform>();
            thumbRT.anchorMin = new Vector2(0.5f, 1);
            thumbRT.anchorMax = new Vector2(0.5f, 1);
            thumbRT.pivot = new Vector2(0.5f, 1);
            thumbRT.anchoredPosition = new Vector2(0, -6);
            thumbRT.SetSizeWithCurrentAnchors(RectTransform.Axis.Horizontal, thumbSize);
            thumbRT.SetSizeWithCurrentAnchors(RectTransform.Axis.Vertical, thumbSize);

            // Name label
            var nameGO = new GameObject("Name", typeof(RectTransform), typeof(TextMeshProUGUI));
            nameGO.transform.SetParent(card.transform, false);
            var nameRT = nameGO.GetComponent<RectTransform>();
            nameRT.anchorMin = new Vector2(0, 0);
            nameRT.anchorMax = new Vector2(1, 0);
            nameRT.pivot = new Vector2(0.5f, 0);
            nameRT.offsetMin = new Vector2(2, 2);
            nameRT.offsetMax = new Vector2(-2, 22);
        }

        // Update thumbnail (works for both template and built cards)
        var thumbRawImg = card.transform.Find("Thumbnail").GetComponent<RawImage>();
        if (thumbRawImg != null)
        {
            thumbRawImg.texture = thumbnail;
        }

        // Update name label
        var nameText = card.transform.Find("Name").GetComponent<TextMeshProUGUI>();
        if (nameText != null)
        {
            nameText.text = prefab.name.Replace("vfx_", "").Replace("FX_", "");
        }

        // Wire up click to spawn
        var btn = card.GetComponent<Button>();
        GameObject capturedPrefab = prefab;
        btn.onClick.AddListener(() => SpawnPrefab(capturedPrefab));

        createdCards.Add(card);
        cardByPrefabName[PrefabKey(prefab)] = card;
    }

    public void ShowAllCards()
    {
        for (int i = 0; i < createdCards.Count; i++)
        {
            if (createdCards[i] != null)
                createdCards[i].SetActive(true);
        }
    }

    public void ShowOnlyPrefabs(IReadOnlyList<string> prefabNames)
    {
        CancelResultLoading();

        if (prefabNames == null || prefabNames.Count == 0)
        {
            ClearVisibleCards();
            return;
        }

        activeResultRoutine = StartCoroutine(LoadSearchResultsRoutine(prefabNames));
    }

    private void CleanupThumbnailCameraObjects()
    {
        if (thumbnailInstance != null)
            DestroyImmediate(thumbnailInstance);
        thumbnailInstance = null;
        if (thumbnailRenderTexture != null)
        {
            if (RenderTexture.active == thumbnailRenderTexture)
                RenderTexture.active = null;
            thumbnailRenderTexture.Release();
            DestroyImmediate(thumbnailRenderTexture);
        }
        thumbnailRenderTexture = null;
        if (thumbnailCameraObject != null)
            DestroyImmediate(thumbnailCameraObject);
        thumbnailCameraObject = null;
    }

    private static string PrefabKey(GameObject prefab)
    {
#if UNITY_EDITOR
        string path = UnityEditor.AssetDatabase.GetAssetPath(prefab);
        if (!string.IsNullOrEmpty(path)) return path;
#endif
        return prefab.name;
    }

    private bool TryResolvePrefab(string rawResultId, out string prefabName, out GameObject prefab)
    {
        prefabName = null;
        prefab = null;
        if (string.IsNullOrWhiteSpace(rawResultId))
            return false;

        var cleaned = rawResultId.Trim();
        if (prefabByName.TryGetValue(cleaned, out prefab) && prefab != null)
        {
            prefabName = PrefabKey(prefab);
            return true;
        }

        if (cleaned.EndsWith(".prefab", StringComparison.OrdinalIgnoreCase))
        {
            cleaned = cleaned.Substring(0, cleaned.Length - ".prefab".Length);
            if (prefabByName.TryGetValue(cleaned, out prefab) && prefab != null)
            {
                prefabName = PrefabKey(prefab);
                return true;
            }
        }

        return false;
    }

    void SpawnPrefab(GameObject prefab)
    {
        var instance = Instantiate(prefab, Vector3.zero, Quaternion.identity);
        instance.name = prefab.name;
        VFXPreviewGuard.GuardInstance(instance);
        Debug.Log($"[VFXLibrary] Spawned: {prefab.name}");
    }

    Bounds GetCombinedBounds(GameObject obj)
    {
        var renderers = obj.GetComponentsInChildren<Renderer>(true);
        if (renderers.Length == 0)
            return new Bounds(obj.transform.position, Vector3.one);

        Bounds bounds = renderers[0].bounds;
        for (int i = 1; i < renderers.Length; i++)
        {
            if (renderers[i].bounds.size != Vector3.zero)
                bounds.Encapsulate(renderers[i].bounds);
        }
        return bounds;
    }
}
