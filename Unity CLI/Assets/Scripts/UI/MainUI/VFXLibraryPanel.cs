using UnityEngine;
using UnityEngine.UI;
using TMPro;
using System.Collections;
using System.Collections.Generic;

/// <summary>
/// VFX Library panel — displays prefab cards with rendered thumbnails in a scrollable grid.
/// Attach to a container RectTransform — it builds the UI inside it.
/// </summary>
public class VFXLibraryPanel : MonoBehaviour
{
    [HideInInspector] public string prefabFolderPath = "Assets/VFX Prefabs";

    // Styling
    const float CARD_SIZE = 130f;
    const float THUMB_SIZE = 100f;
    const float CARD_SPACING = 8f;
    const int THUMBNAIL_RES = 128;

    private RectTransform contentRoot;
    private ScrollRect scrollRect;
    private List<GameObject> prefabRefs = new List<GameObject>();

    void Start()
    {
        BuildScrollView();
        StartCoroutine(LoadPrefabsAndRenderThumbnails());
    }

    void BuildScrollView()
    {
        // Scroll view
        var scrollGO = new GameObject("ScrollView", typeof(RectTransform), typeof(ScrollRect), typeof(Image));
        scrollGO.transform.SetParent(transform, false);
        var scrollRT = scrollGO.GetComponent<RectTransform>();
        scrollRT.anchorMin = Vector2.zero;
        scrollRT.anchorMax = Vector2.one;
        scrollRT.offsetMin = new Vector2(6, 6);
        scrollRT.offsetMax = new Vector2(-6, -6);

        scrollGO.GetComponent<Image>().color = VFXSearchUI.TRANSPARENT;

        scrollRect = scrollGO.GetComponent<ScrollRect>();
        scrollRect.horizontal = true;
        scrollRect.vertical = false;
        scrollRect.scrollSensitivity = 30f;
        scrollRect.movementType = ScrollRect.MovementType.Clamped;

        // Viewport
        var viewport = new GameObject("Viewport", typeof(RectTransform), typeof(Image), typeof(Mask));
        viewport.transform.SetParent(scrollGO.transform, false);
        var vpRT = viewport.GetComponent<RectTransform>();
        vpRT.anchorMin = Vector2.zero;
        vpRT.anchorMax = Vector2.one;
        vpRT.offsetMin = Vector2.zero;
        vpRT.offsetMax = Vector2.zero;
        viewport.GetComponent<Image>().color = VFXSearchUI.TRANSPARENT;
        viewport.GetComponent<Mask>().showMaskGraphic = false;

        scrollRect.viewport = vpRT;

        // Content with horizontal layout
        var content = new GameObject("Content", typeof(RectTransform), typeof(HorizontalLayoutGroup), typeof(ContentSizeFitter));
        content.transform.SetParent(viewport.transform, false);
        contentRoot = content.GetComponent<RectTransform>();
        contentRoot.anchorMin = new Vector2(0, 0);
        contentRoot.anchorMax = new Vector2(0, 1);
        contentRoot.pivot = new Vector2(0, 0.5f);
        contentRoot.offsetMin = Vector2.zero;
        contentRoot.offsetMax = Vector2.zero;

        var hlg = content.GetComponent<HorizontalLayoutGroup>();
        hlg.spacing = CARD_SPACING;
        hlg.padding = new RectOffset(4, 4, 4, 4);
        hlg.childAlignment = TextAnchor.MiddleLeft;
        hlg.childControlWidth = false;
        hlg.childControlHeight = false;
        hlg.childForceExpandWidth = false;
        hlg.childForceExpandHeight = false;

        var csf = content.GetComponent<ContentSizeFitter>();
        csf.horizontalFit = ContentSizeFitter.FitMode.PreferredSize;

        scrollRect.content = contentRoot;
    }

    IEnumerator LoadPrefabsAndRenderThumbnails()
    {
        // Load prefabs
        LoadPrefabList();

        if (prefabRefs.Count == 0)
        {
            Debug.LogWarning("[VFXLibrary] No prefabs found.");
            yield break;
        }

        // Setup thumbnail camera
        var camGO = new GameObject("__ThumbnailCam__");
        camGO.SetActive(false);
        var cam = camGO.AddComponent<Camera>();
        cam.clearFlags = CameraClearFlags.SolidColor;
        cam.backgroundColor = new Color(0.15f, 0.15f, 0.15f, 1f);
        cam.orthographic = false;
        cam.fieldOfView = 30f;
        cam.nearClipPlane = 0.1f;
        cam.farClipPlane = 100f;

        var rt = new RenderTexture(THUMBNAIL_RES, THUMBNAIL_RES, 24, RenderTextureFormat.ARGB32);
        cam.targetTexture = rt;

        Vector3 stagingPos = new Vector3(1000, 1000, 1000); // Far away staging area

        foreach (var prefab in prefabRefs)
        {
            if (prefab == null) continue;

            // Instantiate off-screen
            var instance = Instantiate(prefab, stagingPos, Quaternion.identity);
            instance.name = "__thumb_" + prefab.name;

            // Disable gameplay scripts
            VFXPreviewGuard.GuardInstance(instance);

            // Wait a frame for VFX to initialize
            camGO.SetActive(true);
            yield return null;
            yield return null;

            // Calculate bounds
            Bounds bounds = GetCombinedBounds(instance);
            float maxDim = Mathf.Max(bounds.size.x, bounds.size.y, bounds.size.z, 0.5f);

            // Position camera to frame the object
            float camDist = maxDim * 2f;
            Vector3 center = bounds.center;
            cam.transform.position = center + new Vector3(0.5f, 0.3f, -1f).normalized * camDist;
            cam.transform.LookAt(center);

            // Render
            cam.Render();

            // Read pixels
            RenderTexture.active = rt;
            var tex = new Texture2D(THUMBNAIL_RES, THUMBNAIL_RES, TextureFormat.RGBA32, false);
            tex.ReadPixels(new Rect(0, 0, THUMBNAIL_RES, THUMBNAIL_RES), 0, 0);
            tex.Apply();
            RenderTexture.active = null;

            // Create card
            CreateCard(prefab, tex);

            // Cleanup instance
            DestroyImmediate(instance);
            camGO.SetActive(false);

            yield return null;
        }

        // Cleanup camera
        DestroyImmediate(rt);
        DestroyImmediate(camGO);

        Debug.Log($"[VFXLibrary] Created {prefabRefs.Count} prefab cards.");
    }

    void LoadPrefabList()
    {
        prefabRefs.Clear();

        #if UNITY_EDITOR
        string[] guids = UnityEditor.AssetDatabase.FindAssets("t:Prefab", new[] { prefabFolderPath });
        foreach (var guid in guids)
        {
            string path = UnityEditor.AssetDatabase.GUIDToAssetPath(guid);
            var prefab = UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (prefab != null)
                prefabRefs.Add(prefab);
        }
        Debug.Log($"[VFXLibrary] Found {prefabRefs.Count} prefabs in {prefabFolderPath}");
        #else
        Debug.LogWarning("[VFXLibrary] Runtime prefab loading requires Addressables or Resources folder.");
        #endif
    }

    void CreateCard(GameObject prefab, Texture2D thumbnail)
    {
        // Card container
        var card = new GameObject($"Card_{prefab.name}", typeof(RectTransform), typeof(Image), typeof(Button), typeof(LayoutElement));
        card.transform.SetParent(contentRoot, false);

        var le = card.GetComponent<LayoutElement>();
        le.preferredWidth = CARD_SIZE;
        le.preferredHeight = CARD_SIZE;

        var cardImg = card.GetComponent<Image>();
        cardImg.color = VFXSearchUI.BG_DARK;

        // Thumbnail image
        var thumbGO = new GameObject("Thumbnail", typeof(RectTransform), typeof(RawImage));
        thumbGO.transform.SetParent(card.transform, false);
        var thumbRT = thumbGO.GetComponent<RectTransform>();
        thumbRT.anchorMin = new Vector2(0.5f, 1);
        thumbRT.anchorMax = new Vector2(0.5f, 1);
        thumbRT.pivot = new Vector2(0.5f, 1);
        thumbRT.anchoredPosition = new Vector2(0, -6);
        thumbRT.SetSizeWithCurrentAnchors(RectTransform.Axis.Horizontal, THUMB_SIZE);
        thumbRT.SetSizeWithCurrentAnchors(RectTransform.Axis.Vertical, THUMB_SIZE);

        var rawImg = thumbGO.GetComponent<RawImage>();
        rawImg.texture = thumbnail;

        // Name label
        var nameGO = new GameObject("Name", typeof(RectTransform), typeof(TextMeshProUGUI));
        nameGO.transform.SetParent(card.transform, false);
        var nameRT = nameGO.GetComponent<RectTransform>();
        nameRT.anchorMin = new Vector2(0, 0);
        nameRT.anchorMax = new Vector2(1, 0);
        nameRT.pivot = new Vector2(0.5f, 0);
        nameRT.offsetMin = new Vector2(2, 2);
        nameRT.offsetMax = new Vector2(-2, 22);

        var nameTMP = nameGO.GetComponent<TextMeshProUGUI>();
        nameTMP.text = prefab.name.Replace("vfx_", "").Replace("FX_", "");
        nameTMP.fontSize = 10;
        nameTMP.color = VFXSearchUI.TEXT_PRIMARY;
        nameTMP.alignment = TextAlignmentOptions.Bottom;
        nameTMP.overflowMode = TextOverflowModes.Ellipsis;

        // Click to spawn
        var btn = card.GetComponent<Button>();
        btn.transition = Selectable.Transition.ColorTint;
        var colors = btn.colors;
        colors.normalColor = VFXSearchUI.BG_DARK;
        colors.highlightedColor = VFXSearchUI.HOVER_COLOR;
        colors.pressedColor = VFXSearchUI.BLUE_ACCENT;
        btn.colors = colors;

        GameObject capturedPrefab = prefab;
        btn.onClick.AddListener(() => SpawnPrefab(capturedPrefab));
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
