using UnityEngine;
using UnityEngine.UI;
using TMPro;
using System.Collections.Generic;

/// <summary>
/// Hierarchy panel — populates a ScrollView with scene objects using a prefab row template.
/// 
/// Setup:
/// 1. Build the Hierarchy panel UI in Unity (Panel → ScrollView → Content)
/// 2. Attach this script to any GameObject (e.g. the HierarchyPanel itself)
/// 3. Drag the ScrollView's Content RectTransform into contentRoot
/// 4. Create a Row prefab with a child named Name (TextMeshProUGUI) for the label,
///    plus any static visuals (arrow image etc.) you want — the script only writes to Name.
/// </summary>
public class HierarchyPanel : MonoBehaviour
{
    [Header("References (drag from scene)")]
    [Tooltip("The Content object inside your ScrollView (must have VerticalLayoutGroup + ContentSizeFitter)")]
    [SerializeField] private RectTransform contentRoot;
    [Tooltip("Template row to clone for each hierarchy item. Expected child names: Arrow and Name (TextMeshProUGUI).")]
    [SerializeField] private GameObject rowTemplate;

    [Header("Hierarchy Filter")]
    [Tooltip("Only objects under a scene root with this name are shown. The root itself is hidden.")]
    [SerializeField] private string hierarchyRootName = "hierarchy";
    [Tooltip("Objects whose names match any entry here are hidden from the hierarchy and never reparented into it.")]
    [SerializeField] private string[] excludedNames = new string[0];

    [Header("Styling")]
    [SerializeField] private float indentSize = 18f;

    [Header("Colors")]
    [SerializeField] private Color selectedColor = new Color32(59, 130, 246, 255);
    [SerializeField] private Color textColor = new Color32(204, 204, 204, 255);
    [SerializeField] private Color transparentColor = new Color(0, 0, 0, 0);

    // State
    private HashSet<Transform> expandedNodes = new HashSet<Transform>();
    private Transform selectedObject;
    private RuntimeGizmos.TransformGizmo transformGizmo;
    private Transform hierarchyRoot;
    private HashSet<Transform> sceneRootsAtStartup = new HashSet<Transform>();

    private const float REFRESH_INTERVAL = 0.5f;
    private float refreshTimer;
    private List<GameObject> rowPool = new List<GameObject>();
    private int activeRowCount;
    private Vector2 nameBaseOffsetMin; // cached from template so indent is additive

    void Start()
    {
        transformGizmo = FindObjectOfType<RuntimeGizmos.TransformGizmo>();

        if (contentRoot == null)
        {
            Debug.LogError("[HierarchyPanel] contentRoot is not assigned! Drag your ScrollView's Content object into the Inspector.");
            return;
        }

        // If the template lives under Content, hide the source so only spawned clones appear.
        if (rowTemplate != null && rowTemplate.transform.parent == contentRoot)
        {
            rowTemplate.SetActive(false);
        }

        // Cache the Name child's original offsetMin from the template for use as the indent base.
        if (rowTemplate != null)
        {
            var nameTF = rowTemplate.transform.Find("Name");
            if (nameTF != null)
                nameBaseOffsetMin = nameTF.GetComponent<RectTransform>().offsetMin;
        }

        CacheInitialSceneRoots();
        RefreshHierarchy();
    }

    void Update()
    {
        if (contentRoot == null) return;

        if (Application.isPlaying)
        {
            ReparentNewRuntimeRoots();
            RefreshHierarchy();
            return;
        }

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

        // Find the dedicated hierarchy root(s) and display only their children.
        if (!TryGetHierarchyRoot())
            return;

        GameObject[] roots = gameObject.scene.IsValid()
            ? gameObject.scene.GetRootGameObjects()
            : UnityEngine.SceneManagement.SceneManager.GetActiveScene().GetRootGameObjects();

        foreach (var root in roots)
        {
            if (root == null) continue;

            if (!root.name.Equals(hierarchyRootName, System.StringComparison.OrdinalIgnoreCase)) continue;

            for (int i = 0; i < root.transform.childCount; i++)
            {
                AddNodeRecursive(root.transform.GetChild(i), 0);
            }
        }

        // Hide unused rows
        for (int i = activeRowCount; i < rowPool.Count; i++)
        {
            rowPool[i].SetActive(false);
        }
    }

    void CacheInitialSceneRoots()
    {
        sceneRootsAtStartup.Clear();

        GameObject[] roots = gameObject.scene.IsValid()
            ? gameObject.scene.GetRootGameObjects()
            : UnityEngine.SceneManagement.SceneManager.GetActiveScene().GetRootGameObjects();

        foreach (var root in roots)
        {
            if (root == null) continue;
            if (root.name.Equals(hierarchyRootName, System.StringComparison.OrdinalIgnoreCase))
            {
                hierarchyRoot = root.transform;
                continue;
            }

            sceneRootsAtStartup.Add(root.transform);
        }
    }

    bool TryGetHierarchyRoot()
    {
        if (hierarchyRoot != null) return true;

        GameObject[] roots = gameObject.scene.IsValid()
            ? gameObject.scene.GetRootGameObjects()
            : UnityEngine.SceneManagement.SceneManager.GetActiveScene().GetRootGameObjects();

        foreach (var root in roots)
        {
            if (root == null) continue;
            if (!root.name.Equals(hierarchyRootName, System.StringComparison.OrdinalIgnoreCase)) continue;

            hierarchyRoot = root.transform;
            return true;
        }

        return false;
    }

    void ReparentNewRuntimeRoots()
    {
        if (!TryGetHierarchyRoot()) return;

        GameObject[] roots = gameObject.scene.IsValid()
            ? gameObject.scene.GetRootGameObjects()
            : UnityEngine.SceneManagement.SceneManager.GetActiveScene().GetRootGameObjects();

        foreach (var root in roots)
        {
            if (root == null) continue;
            if (root.transform == hierarchyRoot) continue;
            if (root.transform.parent != null) continue;
            if (sceneRootsAtStartup.Contains(root.transform)) continue;
            if (IsExcluded(root.name)) continue; // skip excluded objects

            root.transform.SetParent(hierarchyRoot, true);
            sceneRootsAtStartup.Add(root.transform);
        }
    }

    bool IsExcluded(string objName)
    {
        foreach (var excluded in excludedNames)
            if (!string.IsNullOrEmpty(excluded) && objName.Equals(excluded, System.StringComparison.OrdinalIgnoreCase))
                return true;
        return false;
    }

    void AddNodeRecursive(Transform node, int depth)
    {
        if (IsExcluded(node.name)) return; // skip excluded objects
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
        if (bg != null)
            bg.color = isSelected ? selectedColor : transparentColor;

        // Arrow block removed — arrow visuals are handled by the prefab template.

        // Name
        var nameTransform = row.transform.Find("Name");
        var nameText = nameTransform != null ? nameTransform.GetComponent<TextMeshProUGUI>() : null;
        if (nameText != null)
        {
            nameText.text = node.name;
            nameText.color = isSelected ? Color.white : textColor;

            var nameRT = nameText.GetComponent<RectTransform>();
            // Indent additive on top of the prefab's original X position.
            nameRT.offsetMin = new Vector2(nameBaseOffsetMin.x + depth * indentSize, nameBaseOffsetMin.y);
        }

        // Button click handler
        var btn = row.GetComponent<Button>();
        if (btn == null)
            btn = row.AddComponent<Button>();

        btn.transition = Selectable.Transition.None;
        btn.onClick.RemoveAllListeners();

        Transform capturedNode = node;
        bool capturedHasChildren = hasChildren;
        btn.onClick.AddListener(() => OnRowClicked(capturedNode, capturedHasChildren));
    }

    GameObject BuildRowTemplate()
    {
        if (rowTemplate == null)
        {
            Debug.LogError("[HierarchyPanel] rowTemplate is not assigned! Drag your Row prefab into the Inspector.");
            return null;
        }

        var row = Instantiate(rowTemplate, contentRoot, false);
        row.name = "Row";
        row.SetActive(true);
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
