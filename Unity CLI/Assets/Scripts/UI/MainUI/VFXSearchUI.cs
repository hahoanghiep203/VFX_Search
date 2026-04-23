using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;
using TMPro;

/// <summary>
/// Main UI orchestrator. Attach this to an empty GameObject in the scene.
/// Creates a Canvas with Unity Editor-style dark theme panels:
///   - Hierarchy panel (left)
///   - Search bar (top center)
///   - VFX Library panel (bottom)
/// </summary>
public class VFXSearchUI : MonoBehaviour
{
    [Header("Layout")]
    public float hierarchyWidth = 250f;
    public float libraryHeight = 220f;
    public float searchBarHeight = 44f;
    public float titleBarHeight = 24f;

    [Header("Prefab Source")]
    public string prefabFolderPath = "Assets/VFX Prefabs";

    // UI References
    [HideInInspector] public TMP_InputField searchInput;
    [HideInInspector] public Slider sWeightSlider;
    [HideInInspector] public Slider kWeightSlider;
    [HideInInspector] public TMP_Dropdown kModeDropdown;
    [HideInInspector] public HierarchyPanel hierarchyPanel;
    [HideInInspector] public VFXLibraryPanel libraryPanel;

    // Theme Colors
    public static readonly Color BG_DARK      = new Color32(45, 45, 45, 255);    // #2D2D2D
    public static readonly Color BG_TITLE     = new Color32(51, 51, 51, 255);    // #333333
    public static readonly Color BG_CONTENT   = new Color32(56, 56, 56, 255);    // #383838
    public static readonly Color BG_INPUT     = new Color32(30, 30, 30, 255);    // #1E1E1E
    public static readonly Color BLUE_ACCENT  = new Color32(59, 130, 246, 255);  // #3B82F6
    public static readonly Color HOVER_COLOR  = new Color32(74, 74, 74, 255);    // #4A4A4A
    public static readonly Color TEXT_PRIMARY = new Color32(204, 204, 204, 255); // #CCCCCC
    public static readonly Color TEXT_HEADER  = Color.white;
    public static readonly Color BORDER_COLOR = new Color32(30, 30, 30, 255);    // #1E1E1E
    public static readonly Color SLIDER_BG    = new Color32(40, 40, 40, 255);
    public static readonly Color TRANSPARENT  = new Color(0, 0, 0, 0);

    private Canvas canvas;

    void Start()
    {
        EnsureEventSystem();
        BuildCanvas();
        BuildHierarchyPanel();
        BuildSearchBar();
        BuildVFXLibraryPanel();
    }

    // =========================================================================
    //  CANVAS
    // =========================================================================

    void BuildCanvas()
    {
        canvas = gameObject.AddComponent<Canvas>();
        canvas.renderMode = RenderMode.ScreenSpaceOverlay;
        canvas.sortingOrder = 100;

        var scaler = gameObject.AddComponent<CanvasScaler>();
        scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
        scaler.referenceResolution = new Vector2(1920, 1080);
        scaler.matchWidthOrHeight = 0.5f;

        gameObject.AddComponent<GraphicRaycaster>();
    }

    // =========================================================================
    //  HIERARCHY PANEL (Left, full height minus library)
    // =========================================================================

    void BuildHierarchyPanel()
    {
        // Window frame
        var panel = CreatePanel("HierarchyPanel", transform,
            new Vector2(0, 0), new Vector2(0, 1),
            new Vector2(0, libraryHeight), new Vector2(hierarchyWidth, 0),
            BG_DARK);

        // Title bar
        CreateTitleBar(panel, "Hierarchy");

        // Scroll content area
        var contentArea = CreatePanel("ContentArea", panel,
            new Vector2(0, 0), new Vector2(1, 1),
            new Vector2(0, 0), new Vector2(0, -titleBarHeight),
            BG_CONTENT);

        // Add HierarchyPanel component
        hierarchyPanel = contentArea.gameObject.AddComponent<HierarchyPanel>();
    }

    // =========================================================================
    //  SEARCH BAR (Top, right of hierarchy)
    // =========================================================================

    void BuildSearchBar()
    {
        // Bar container
        var bar = CreatePanel("SearchBar", transform,
            new Vector2(0, 1), new Vector2(1, 1),
            new Vector2(hierarchyWidth, -searchBarHeight), new Vector2(0, 0),
            BG_DARK);

        // Horizontal layout
        var layout = bar.gameObject.AddComponent<HorizontalLayoutGroup>();
        layout.padding = new RectOffset(8, 8, 6, 6);
        layout.spacing = 10;
        layout.childAlignment = TextAnchor.MiddleLeft;
        layout.childControlWidth = false;
        layout.childControlHeight = true;
        layout.childForceExpandWidth = false;
        layout.childForceExpandHeight = true;

        // Search input field
        searchInput = CreateInputField(bar, "Search VFX effects...", 360f);

        // S Weight slider
        sWeightSlider = CreateLabeledSlider(bar, "S", 150f);

        // K Weight slider
        kWeightSlider = CreateLabeledSlider(bar, "K", 150f);

        // K Mode dropdown
        kModeDropdown = CreateDropdown(bar, new string[] { "All", "Position", "Velocity", "Color" }, 120f);
    }

    // =========================================================================
    //  VFX LIBRARY PANEL (Bottom, full width)
    // =========================================================================

    void BuildVFXLibraryPanel()
    {
        // Window frame
        var panel = CreatePanel("VFXLibraryPanel", transform,
            new Vector2(0, 0), new Vector2(1, 0),
            new Vector2(0, 0), new Vector2(0, libraryHeight),
            BG_DARK);

        // Title bar
        CreateTitleBar(panel, "VFX Library");

        // Content area
        var contentArea = CreatePanel("ContentArea", panel,
            new Vector2(0, 0), new Vector2(1, 1),
            new Vector2(0, 0), new Vector2(0, -titleBarHeight),
            BG_CONTENT);

        // Add VFXLibraryPanel component
        libraryPanel = contentArea.gameObject.AddComponent<VFXLibraryPanel>();
        libraryPanel.prefabFolderPath = prefabFolderPath;
    }

    // =========================================================================
    //  UI FACTORY HELPERS
    // =========================================================================

    /// <summary>Creates a panel with Image, anchored and sized via offsets.</summary>
    public static RectTransform CreatePanel(string name, Transform parent,
        Vector2 anchorMin, Vector2 anchorMax, Vector2 offsetMin, Vector2 offsetMax, Color color)
    {
        var go = new GameObject(name, typeof(RectTransform), typeof(Image));
        go.transform.SetParent(parent, false);

        var rt = go.GetComponent<RectTransform>();
        rt.anchorMin = anchorMin;
        rt.anchorMax = anchorMax;
        rt.offsetMin = offsetMin;
        rt.offsetMax = offsetMax;

        var img = go.GetComponent<Image>();
        img.color = color;

        return rt;
    }

    /// <summary>Creates a title bar at the top of a panel.</summary>
    public static RectTransform CreateTitleBar(RectTransform parent, string title)
    {
        var bar = CreatePanel("TitleBar", parent,
            new Vector2(0, 1), new Vector2(1, 1),
            new Vector2(0, -24), new Vector2(0, 0),
            BG_TITLE);

        // Border line at bottom
        var border = CreatePanel("Border", bar,
            new Vector2(0, 0), new Vector2(1, 0),
            new Vector2(0, 0), new Vector2(0, 1),
            BORDER_COLOR);

        // Title text
        var textGO = new GameObject("Title", typeof(RectTransform), typeof(TextMeshProUGUI));
        textGO.transform.SetParent(bar, false);
        var textRT = textGO.GetComponent<RectTransform>();
        textRT.anchorMin = Vector2.zero;
        textRT.anchorMax = Vector2.one;
        textRT.offsetMin = new Vector2(10, 0);
        textRT.offsetMax = new Vector2(-10, 0);

        var tmp = textGO.GetComponent<TextMeshProUGUI>();
        tmp.text = title;
        tmp.fontSize = 13;
        tmp.color = TEXT_HEADER;
        tmp.alignment = TextAlignmentOptions.MidlineLeft;
        tmp.fontStyle = FontStyles.Bold;

        return bar;
    }

    /// <summary>Creates a TMP_InputField.</summary>
    public static TMP_InputField CreateInputField(RectTransform parent, string placeholder, float width)
    {
        var go = new GameObject("InputField", typeof(RectTransform), typeof(Image), typeof(TMP_InputField));
        go.transform.SetParent(parent, false);

        var rt = go.GetComponent<RectTransform>();
        rt.SetSizeWithCurrentAnchors(RectTransform.Axis.Horizontal, width);

        var img = go.GetComponent<Image>();
        img.color = BG_INPUT;

        // Text area
        var textArea = new GameObject("TextArea", typeof(RectTransform), typeof(RectMask2D));
        textArea.transform.SetParent(go.transform, false);
        var textAreaRT = textArea.GetComponent<RectTransform>();
        textAreaRT.anchorMin = Vector2.zero;
        textAreaRT.anchorMax = Vector2.one;
        textAreaRT.offsetMin = new Vector2(10, 2);
        textAreaRT.offsetMax = new Vector2(-10, -2);

        // Input text
        var textGO = new GameObject("Text", typeof(RectTransform), typeof(TextMeshProUGUI));
        textGO.transform.SetParent(textArea.transform, false);
        var textRT = textGO.GetComponent<RectTransform>();
        textRT.anchorMin = Vector2.zero;
        textRT.anchorMax = Vector2.one;
        textRT.offsetMin = Vector2.zero;
        textRT.offsetMax = Vector2.zero;

        var inputText = textGO.GetComponent<TextMeshProUGUI>();
        inputText.fontSize = 13;
        inputText.color = TEXT_PRIMARY;
        inputText.alignment = TextAlignmentOptions.MidlineLeft;

        // Placeholder text
        var placeholderGO = new GameObject("Placeholder", typeof(RectTransform), typeof(TextMeshProUGUI));
        placeholderGO.transform.SetParent(textArea.transform, false);
        var placeholderRT = placeholderGO.GetComponent<RectTransform>();
        placeholderRT.anchorMin = Vector2.zero;
        placeholderRT.anchorMax = Vector2.one;
        placeholderRT.offsetMin = Vector2.zero;
        placeholderRT.offsetMax = Vector2.zero;

        var placeholderText = placeholderGO.GetComponent<TextMeshProUGUI>();
        placeholderText.text = placeholder;
        placeholderText.fontSize = 13;
        placeholderText.color = new Color(0.5f, 0.5f, 0.5f, 0.6f);
        placeholderText.fontStyle = FontStyles.Italic;
        placeholderText.alignment = TextAlignmentOptions.MidlineLeft;

        // Wire up TMP_InputField
        var inputField = go.GetComponent<TMP_InputField>();
        inputField.textComponent = inputText;
        inputField.placeholder = placeholderText;
        inputField.textViewport = textAreaRT;
        inputField.fontAsset = inputText.font;

        return inputField;
    }

    /// <summary>Creates a labeled slider (label + slider + value text).</summary>
    public static Slider CreateLabeledSlider(RectTransform parent, string label, float width)
    {
        var container = new GameObject($"Slider_{label}", typeof(RectTransform));
        container.transform.SetParent(parent, false);
        var containerRT = container.GetComponent<RectTransform>();
        containerRT.SetSizeWithCurrentAnchors(RectTransform.Axis.Horizontal, width);

        var layout = container.AddComponent<HorizontalLayoutGroup>();
        layout.spacing = 4;
        layout.childAlignment = TextAnchor.MiddleLeft;
        layout.childControlWidth = false;
        layout.childControlHeight = true;
        layout.childForceExpandWidth = false;

        // Label
        var labelGO = new GameObject("Label", typeof(RectTransform), typeof(TextMeshProUGUI));
        labelGO.transform.SetParent(container.transform, false);
        var labelRT = labelGO.GetComponent<RectTransform>();
        labelRT.SetSizeWithCurrentAnchors(RectTransform.Axis.Horizontal, 18f);
        var labelTMP = labelGO.GetComponent<TextMeshProUGUI>();
        labelTMP.text = label;
        labelTMP.fontSize = 12;
        labelTMP.color = TEXT_PRIMARY;
        labelTMP.alignment = TextAlignmentOptions.MidlineRight;
        labelTMP.fontStyle = FontStyles.Bold;

        // Slider
        var sliderGO = new GameObject("Slider", typeof(RectTransform), typeof(Slider));
        sliderGO.transform.SetParent(container.transform, false);
        var sliderRT = sliderGO.GetComponent<RectTransform>();
        sliderRT.SetSizeWithCurrentAnchors(RectTransform.Axis.Horizontal, width - 55f);

        var slider = sliderGO.GetComponent<Slider>();
        slider.minValue = 0f;
        slider.maxValue = 1f;
        slider.value = 0.5f;

        // Slider background
        var bg = CreatePanel("Background", sliderRT,
            new Vector2(0, 0.4f), new Vector2(1, 0.6f),
            Vector2.zero, Vector2.zero, SLIDER_BG);

        // Fill area
        var fillArea = CreatePanel("FillArea", sliderRT,
            new Vector2(0, 0.4f), new Vector2(1, 0.6f),
            Vector2.zero, Vector2.zero, TRANSPARENT);
        var fill = CreatePanel("Fill", fillArea,
            new Vector2(0, 0), new Vector2(0, 1),
            Vector2.zero, Vector2.zero, BLUE_ACCENT);

        // Handle
        var handleArea = CreatePanel("HandleSlideArea", sliderRT,
            new Vector2(0, 0), new Vector2(1, 1),
            new Vector2(5, 0), new Vector2(-5, 0), TRANSPARENT);
        var handle = CreatePanel("Handle", handleArea,
            new Vector2(0, 0.15f), new Vector2(0, 0.85f),
            new Vector2(-6, 0), new Vector2(6, 0), TEXT_PRIMARY);

        slider.targetGraphic = handle.GetComponent<Image>();
        slider.fillRect = fill;
        slider.handleRect = handle;

        // Value text
        var valueGO = new GameObject("Value", typeof(RectTransform), typeof(TextMeshProUGUI));
        valueGO.transform.SetParent(container.transform, false);
        var valueRT = valueGO.GetComponent<RectTransform>();
        valueRT.SetSizeWithCurrentAnchors(RectTransform.Axis.Horizontal, 28f);
        var valueTMP = valueGO.GetComponent<TextMeshProUGUI>();
        valueTMP.text = "0.5";
        valueTMP.fontSize = 11;
        valueTMP.color = TEXT_PRIMARY;
        valueTMP.alignment = TextAlignmentOptions.MidlineLeft;

        // Update value text on change
        slider.onValueChanged.AddListener((val) => { valueTMP.text = val.ToString("F1"); });

        return slider;
    }

    /// <summary>Creates a TMP_Dropdown.</summary>
    public static TMP_Dropdown CreateDropdown(RectTransform parent, string[] options, float width)
    {
        var go = new GameObject("Dropdown", typeof(RectTransform), typeof(Image), typeof(TMP_Dropdown));
        go.transform.SetParent(parent, false);

        var rt = go.GetComponent<RectTransform>();
        rt.SetSizeWithCurrentAnchors(RectTransform.Axis.Horizontal, width);

        var img = go.GetComponent<Image>();
        img.color = BG_INPUT;

        // Caption text
        var captionGO = new GameObject("Label", typeof(RectTransform), typeof(TextMeshProUGUI));
        captionGO.transform.SetParent(go.transform, false);
        var captionRT = captionGO.GetComponent<RectTransform>();
        captionRT.anchorMin = Vector2.zero;
        captionRT.anchorMax = Vector2.one;
        captionRT.offsetMin = new Vector2(10, 0);
        captionRT.offsetMax = new Vector2(-25, 0);
        var captionTMP = captionGO.GetComponent<TextMeshProUGUI>();
        captionTMP.fontSize = 12;
        captionTMP.color = TEXT_PRIMARY;
        captionTMP.alignment = TextAlignmentOptions.MidlineLeft;

        // Arrow
        var arrowGO = new GameObject("Arrow", typeof(RectTransform), typeof(TextMeshProUGUI));
        arrowGO.transform.SetParent(go.transform, false);
        var arrowRT = arrowGO.GetComponent<RectTransform>();
        arrowRT.anchorMin = new Vector2(1, 0);
        arrowRT.anchorMax = new Vector2(1, 1);
        arrowRT.offsetMin = new Vector2(-25, 0);
        arrowRT.offsetMax = new Vector2(-5, 0);
        var arrowTMP = arrowGO.GetComponent<TextMeshProUGUI>();
        arrowTMP.text = "▾";
        arrowTMP.fontSize = 16;
        arrowTMP.color = TEXT_PRIMARY;
        arrowTMP.alignment = TextAlignmentOptions.Center;

        // Template (dropdown list)
        var template = CreatePanel("Template", rt,
            new Vector2(0, 0), new Vector2(1, 0),
            new Vector2(0, -150), new Vector2(0, 0),
            BG_INPUT);
        template.gameObject.AddComponent<ScrollRect>();
        template.gameObject.SetActive(false);

        var viewport = CreatePanel("Viewport", template,
            Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero, TRANSPARENT);
        viewport.gameObject.AddComponent<Mask>().showMaskGraphic = false;

        var content = new GameObject("Content", typeof(RectTransform));
        content.transform.SetParent(viewport, false);
        var contentRT = content.GetComponent<RectTransform>();
        contentRT.anchorMin = new Vector2(0, 1);
        contentRT.anchorMax = Vector2.one;
        contentRT.pivot = new Vector2(0.5f, 1);
        contentRT.offsetMin = Vector2.zero;
        contentRT.offsetMax = Vector2.zero;

        // Item template
        var item = CreatePanel("Item", content.transform as RectTransform ?? contentRT,
            Vector2.zero, Vector2.one, Vector2.zero, Vector2.zero, TRANSPARENT);
        item.gameObject.AddComponent<Toggle>();
        var itemRT = item.GetComponent<RectTransform>();
        itemRT.SetSizeWithCurrentAnchors(RectTransform.Axis.Vertical, 28);

        var itemLabel = new GameObject("Item Label", typeof(RectTransform), typeof(TextMeshProUGUI));
        itemLabel.transform.SetParent(item, false);
        var itemLabelRT = itemLabel.GetComponent<RectTransform>();
        itemLabelRT.anchorMin = Vector2.zero;
        itemLabelRT.anchorMax = Vector2.one;
        itemLabelRT.offsetMin = new Vector2(10, 0);
        itemLabelRT.offsetMax = new Vector2(-10, 0);
        var itemLabelTMP = itemLabel.GetComponent<TextMeshProUGUI>();
        itemLabelTMP.fontSize = 12;
        itemLabelTMP.color = TEXT_PRIMARY;

        // Wire up dropdown
        var dropdown = go.GetComponent<TMP_Dropdown>();
        dropdown.captionText = captionTMP;
        dropdown.itemText = itemLabelTMP;
        dropdown.template = template;

        var scrollRect = template.GetComponent<ScrollRect>();
        scrollRect.viewport = viewport;
        scrollRect.content = contentRT;

        // Add options
        dropdown.ClearOptions();
        var optList = new System.Collections.Generic.List<TMP_Dropdown.OptionData>();
        foreach (var opt in options)
            optList.Add(new TMP_Dropdown.OptionData(opt));
        dropdown.AddOptions(optList);

        return dropdown;
    }

    // =========================================================================
    //  UTILITY
    // =========================================================================

    void EnsureEventSystem()
    {
        if (FindObjectOfType<EventSystem>() == null)
        {
            var es = new GameObject("EventSystem", typeof(EventSystem), typeof(StandaloneInputModule));
        }
    }
}
