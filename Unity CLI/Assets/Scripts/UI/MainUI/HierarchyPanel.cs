using UnityEngine;
using UnityEngine.UI;
using TMPro;
using System.Collections.Generic;

/// <summary>
/// Unity Editor-style Hierarchy panel with tree view, expand/collapse, and selection.
/// Attach to a container RectTransform — it builds the UI inside it.
/// </summary>
public class HierarchyPanel : MonoBehaviour
{
    // State
    private HashSet<Transform> expandedNodes = new HashSet<Transform>();
    private Transform selectedObject;
    private ScrollRect scrollRect;
    private RectTransform contentRoot;
    private RuntimeGizmos.TransformGizmo transformGizmo;

    // Styling
    const float ROW_HEIGHT = 22f;
    const float INDENT_SIZE = 18f;
    const float ARROW_WIDTH = 18f;
    const float REFRESH_INTERVAL = 0.5f;

    private float refreshTimer;
    private List<GameObject> rowPool = new List<GameObject>();
    private int activeRowCount;

    void Start()
    {
        transformGizmo = FindObjectOfType<RuntimeGizmos.TransformGizmo>();
        BuildScrollView();
        RefreshHierarchy();
    }

    void Update()
    {
        refreshTimer += Time.unscaledDeltaTime;
        if (refreshTimer >= REFRESH_INTERVAL)
        {
            refreshTimer = 0;
            RefreshHierarchy();
        }
    }

    void BuildScrollView()
    {
        // Scroll view container
        var scrollGO = new GameObject("ScrollView", typeof(RectTransform), typeof(ScrollRect), typeof(Image));
        scrollGO.transform.SetParent(transform, false);
        var scrollRT = scrollGO.GetComponent<RectTransform>();
        scrollRT.anchorMin = Vector2.zero;
        scrollRT.anchorMax = Vector2.one;
        scrollRT.offsetMin = Vector2.zero;
        scrollRT.offsetMax = Vector2.zero;

        scrollGO.GetComponent<Image>().color = VFXSearchUI.TRANSPARENT;

        scrollRect = scrollGO.GetComponent<ScrollRect>();
        scrollRect.horizontal = false;
        scrollRect.vertical = true;
        scrollRect.scrollSensitivity = 20f;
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

        // Content
        var content = new GameObject("Content", typeof(RectTransform), typeof(VerticalLayoutGroup), typeof(ContentSizeFitter));
        content.transform.SetParent(viewport.transform, false);
        contentRoot = content.GetComponent<RectTransform>();
        contentRoot.anchorMin = new Vector2(0, 1);
        contentRoot.anchorMax = new Vector2(1, 1);
        contentRoot.pivot = new Vector2(0, 1);
        contentRoot.offsetMin = Vector2.zero;
        contentRoot.offsetMax = Vector2.zero;

        var vlg = content.GetComponent<VerticalLayoutGroup>();
        vlg.childControlWidth = true;
        vlg.childControlHeight = false;
        vlg.childForceExpandWidth = true;
        vlg.childForceExpandHeight = false;
        vlg.spacing = 0;
        vlg.padding = new RectOffset(0, 0, 2, 2);

        var csf = content.GetComponent<ContentSizeFitter>();
        csf.verticalFit = ContentSizeFitter.FitMode.PreferredSize;

        scrollRect.content = contentRoot;
    }

    public void RefreshHierarchy()
    {
        activeRowCount = 0;

        // Get scene root objects (skip the UI canvas itself)
        var roots = gameObject.scene.GetRootGameObjects();
        foreach (var root in roots)
        {
            if (root == null) continue;
            // Skip the Canvas object that contains this UI
            if (root.GetComponentInChildren<VFXSearchUI>() != null) continue;

            AddNodeRecursive(root.transform, 0);
        }

        // Hide unused rows
        for (int i = activeRowCount; i < rowPool.Count; i++)
        {
            rowPool[i].SetActive(false);
        }
    }

    void AddNodeRecursive(Transform node, int depth)
    {
        bool hasChildren = node.childCount > 0;
        bool isExpanded = expandedNodes.Contains(node);
        bool isSelected = selectedObject == node;

        CreateRow(node, depth, hasChildren, isExpanded, isSelected);

        if (hasChildren && isExpanded)
        {
            for (int i = 0; i < node.childCount; i++)
            {
                AddNodeRecursive(node.GetChild(i), depth + 1);
            }
        }
    }

    void CreateRow(Transform node, int depth, bool hasChildren, bool isExpanded, bool isSelected)
    {
        GameObject row;

        if (activeRowCount < rowPool.Count)
        {
            row = rowPool[activeRowCount];
            row.SetActive(true);
        }
        else
        {
            row = BuildRowTemplate();
            rowPool.Add(row);
        }

        activeRowCount++;

        // Configure the row
        var rt = row.GetComponent<RectTransform>();
        var bg = row.GetComponent<Image>();
        bg.color = isSelected ? VFXSearchUI.BLUE_ACCENT : VFXSearchUI.TRANSPARENT;

        // Arrow
        var arrowText = row.transform.Find("Arrow").GetComponent<TextMeshProUGUI>();
        if (hasChildren)
        {
            arrowText.text = isExpanded ? "▼" : "▶";
            arrowText.color = VFXSearchUI.TEXT_PRIMARY;
        }
        else
        {
            arrowText.text = "";
        }

        // Set indent via arrow position
        var arrowRT = arrowText.GetComponent<RectTransform>();
        arrowRT.offsetMin = new Vector2(depth * INDENT_SIZE, 0);
        arrowRT.offsetMax = new Vector2(depth * INDENT_SIZE + ARROW_WIDTH, 0);

        // Name
        var nameText = row.transform.Find("Name").GetComponent<TextMeshProUGUI>();
        nameText.text = node.name;
        nameText.color = isSelected ? Color.white : VFXSearchUI.TEXT_PRIMARY;

        var nameRT = nameText.GetComponent<RectTransform>();
        nameRT.offsetMin = new Vector2(depth * INDENT_SIZE + ARROW_WIDTH + 2, 0);

        // Button click handler
        var btn = row.GetComponent<Button>();
        btn.onClick.RemoveAllListeners();

        Transform capturedNode = node;
        bool capturedHasChildren = hasChildren;
        btn.onClick.AddListener(() => OnRowClicked(capturedNode, capturedHasChildren));
    }

    GameObject BuildRowTemplate()
    {
        var row = new GameObject("Row", typeof(RectTransform), typeof(Image), typeof(Button), typeof(LayoutElement));
        row.transform.SetParent(contentRoot, false);

        var le = row.GetComponent<LayoutElement>();
        le.preferredHeight = ROW_HEIGHT;
        le.minHeight = ROW_HEIGHT;

        var img = row.GetComponent<Image>();
        img.color = VFXSearchUI.TRANSPARENT;

        // Make button have no visual transition (we handle highlighting manually)
        var btn = row.GetComponent<Button>();
        btn.transition = Selectable.Transition.None;

        // Arrow text
        var arrowGO = new GameObject("Arrow", typeof(RectTransform), typeof(TextMeshProUGUI));
        arrowGO.transform.SetParent(row.transform, false);
        var arrowRT = arrowGO.GetComponent<RectTransform>();
        arrowRT.anchorMin = new Vector2(0, 0);
        arrowRT.anchorMax = new Vector2(0, 1);
        arrowRT.pivot = new Vector2(0, 0.5f);
        arrowRT.offsetMin = new Vector2(0, 0);
        arrowRT.offsetMax = new Vector2(ARROW_WIDTH, 0);

        var arrowTMP = arrowGO.GetComponent<TextMeshProUGUI>();
        arrowTMP.fontSize = 10;
        arrowTMP.alignment = TextAlignmentOptions.Center;
        arrowTMP.color = VFXSearchUI.TEXT_PRIMARY;

        // Name text
        var nameGO = new GameObject("Name", typeof(RectTransform), typeof(TextMeshProUGUI));
        nameGO.transform.SetParent(row.transform, false);
        var nameRT = nameGO.GetComponent<RectTransform>();
        nameRT.anchorMin = new Vector2(0, 0);
        nameRT.anchorMax = new Vector2(1, 1);
        nameRT.offsetMin = new Vector2(ARROW_WIDTH + 2, 0);
        nameRT.offsetMax = new Vector2(-4, 0);

        var nameTMP = nameGO.GetComponent<TextMeshProUGUI>();
        nameTMP.fontSize = 12;
        nameTMP.alignment = TextAlignmentOptions.MidlineLeft;
        nameTMP.color = VFXSearchUI.TEXT_PRIMARY;
        nameTMP.overflowMode = TextOverflowModes.Ellipsis;

        return row;
    }

    void OnRowClicked(Transform node, bool hasChildren)
    {
        // Toggle expand/collapse
        if (hasChildren)
        {
            if (expandedNodes.Contains(node))
                expandedNodes.Remove(node);
            else
                expandedNodes.Add(node);
        }

        // Select
        selectedObject = node;

        // Integrate with TransformGizmo
        if (transformGizmo != null)
        {
            transformGizmo.ClearTargets(false);
            transformGizmo.AddTarget(node, false);
        }

        RefreshHierarchy();
    }

    /// <summary>Returns the currently selected transform.</summary>
    public Transform GetSelected() => selectedObject;
}
