using UnityEngine;
using UnityEngine.UI;
using TMPro;
using System.Collections.Generic;

/// <summary>
/// Hierarchy panel — populates a manually-built ScrollView with scene objects.
/// 
/// Setup:
/// 1. Build the Hierarchy panel UI manually in Unity (Panel + ScrollView + Content)
/// 2. Attach this script to any object (e.g. the HierarchyPanel itself)
/// 3. Drag the ScrollView's "Content" RectTransform into the contentRoot field
/// </summary>
public class HierarchyPanel : MonoBehaviour
{
    [Header("References (drag from scene)")]
    [Tooltip("The Content object inside your ScrollView (must have VerticalLayoutGroup + ContentSizeFitter)")]
    [SerializeField] private RectTransform contentRoot;

    [Header("Styling")]
    [SerializeField] private float rowHeight = 22f;
    [SerializeField] private float indentSize = 18f;
    [SerializeField] private float arrowWidth = 18f;

    [Header("Colors")]
    [SerializeField] private Color selectedColor = new Color32(59, 130, 246, 255);
    [SerializeField] private Color textColor = new Color32(204, 204, 204, 255);
    [SerializeField] private Color transparentColor = new Color(0, 0, 0, 0);

    // State
    private HashSet<Transform> expandedNodes = new HashSet<Transform>();
    private Transform selectedObject;
    private RuntimeGizmos.TransformGizmo transformGizmo;

    private const float REFRESH_INTERVAL = 0.5f;
    private float refreshTimer;
    private List<GameObject> rowPool = new List<GameObject>();
    private int activeRowCount;

    void Start()
    {
        transformGizmo = FindObjectOfType<RuntimeGizmos.TransformGizmo>();

        if (contentRoot == null)
        {
            Debug.LogError("[HierarchyPanel] contentRoot is not assigned! Drag your ScrollView's Content object into the Inspector.");
            return;
        }

        RefreshHierarchy();
    }

    void Update()
    {
        if (contentRoot == null) return;

        refreshTimer += Time.unscaledDeltaTime;
        if (refreshTimer >= REFRESH_INTERVAL)
        {
            refreshTimer = 0;
            RefreshHierarchy();
        }
    }

    public void RefreshHierarchy()
    {
        activeRowCount = 0;

        // Get scene root objects
        GameObject[] roots;
        if (gameObject.scene.IsValid())
            roots = gameObject.scene.GetRootGameObjects();
        else
            roots = UnityEngine.SceneManagement.SceneManager.GetActiveScene().GetRootGameObjects();

        foreach (var root in roots)
        {
            if (root == null) continue;

            // Skip UI Canvas objects
            Canvas canvas = root.GetComponent<Canvas>();
            if (canvas != null && canvas.renderMode == RenderMode.ScreenSpaceOverlay) continue;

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

        // Background color
        var bg = row.GetComponent<Image>();
        bg.color = isSelected ? selectedColor : transparentColor;

        // Arrow
        var arrowText = row.transform.Find("Arrow").GetComponent<TextMeshProUGUI>();
        if (hasChildren)
        {
            arrowText.text = isExpanded ? "▼" : "▶";
            arrowText.color = textColor;
        }
        else
        {
            arrowText.text = "";
        }

        // Set indent via arrow position
        var arrowRT = arrowText.GetComponent<RectTransform>();
        arrowRT.offsetMin = new Vector2(depth * indentSize, 0);
        arrowRT.offsetMax = new Vector2(depth * indentSize + arrowWidth, 0);

        // Name
        var nameText = row.transform.Find("Name").GetComponent<TextMeshProUGUI>();
        nameText.text = node.name;
        nameText.color = isSelected ? Color.white : textColor;

        var nameRT = nameText.GetComponent<RectTransform>();
        nameRT.offsetMin = new Vector2(depth * indentSize + arrowWidth + 2, 0);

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
        le.preferredHeight = rowHeight;
        le.minHeight = rowHeight;

        var img = row.GetComponent<Image>();
        img.color = transparentColor;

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
        arrowRT.offsetMax = new Vector2(arrowWidth, 0);

        var arrowTMP = arrowGO.GetComponent<TextMeshProUGUI>();
        arrowTMP.fontSize = 10;
        arrowTMP.alignment = TextAlignmentOptions.Center;
        arrowTMP.color = textColor;

        // Name text
        var nameGO = new GameObject("Name", typeof(RectTransform), typeof(TextMeshProUGUI));
        nameGO.transform.SetParent(row.transform, false);
        var nameRT = nameGO.GetComponent<RectTransform>();
        nameRT.anchorMin = new Vector2(0, 0);
        nameRT.anchorMax = new Vector2(1, 1);
        nameRT.offsetMin = new Vector2(arrowWidth + 2, 0);
        nameRT.offsetMax = new Vector2(-4, 0);

        var nameTMP = nameGO.GetComponent<TextMeshProUGUI>();
        nameTMP.fontSize = 12;
        nameTMP.alignment = TextAlignmentOptions.MidlineLeft;
        nameTMP.color = textColor;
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
