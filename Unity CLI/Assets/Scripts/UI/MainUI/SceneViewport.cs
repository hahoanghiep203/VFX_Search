using UnityEngine;

/// <summary>
/// Constrains the camera's rendering to the "Scene View" area of the UI layout.
/// Instead of rendering fullscreen, the camera renders only in the center viewport,
/// leaving room for the Hierarchy (left), Search bar (top), and VFX Library (bottom).
/// 
/// Fully responsive — reads actual panel sizes from RectTransforms each frame,
/// so it adapts to any screen resolution or panel size changes.
/// 
/// Attach this to the same GameObject as the Camera.
/// Drag your panel RectTransforms into the Inspector fields.
/// </summary>
[RequireComponent(typeof(Camera))]
public class SceneViewport : MonoBehaviour
{
    [Header("Panel References (drag from Hierarchy)")]
    [Tooltip("The Hierarchy panel on the left")]
    public RectTransform hierarchyPanel;

    [Tooltip("The Search bar at the top")]
    public RectTransform searchBar;

    [Tooltip("The VFX Library panel at the bottom")]
    public RectTransform libraryPanel;

    [Header("Fallback Sizes (used if no panel is assigned)")]
    public float fallbackHierarchyWidth = 250f;
    public float fallbackSearchBarHeight = 44f;
    public float fallbackLibraryHeight = 220f;

    private Camera cam;

    void Awake()
    {
        cam = GetComponent<Camera>();
    }

    void LateUpdate()
    {
        UpdateViewportRect();
    }

    void UpdateViewportRect()
    {
        float screenW = Screen.width;
        float screenH = Screen.height;

        if (screenW <= 0 || screenH <= 0) return;

        // Read actual panel sizes from RectTransforms, or use fallbacks
        float leftPx = hierarchyPanel != null
            ? GetWorldWidth(hierarchyPanel)
            : fallbackHierarchyWidth;

        float bottomPx = libraryPanel != null
            ? GetWorldHeight(libraryPanel)
            : fallbackLibraryHeight;

        float topPx = searchBar != null
            ? GetWorldHeight(searchBar)
            : fallbackSearchBarHeight;

        // Convert pixel sizes to normalized screen coordinates (0-1)
        float rectX = leftPx / screenW;
        float rectY = bottomPx / screenH;
        float rectW = 1f - (leftPx / screenW);
        float rectH = 1f - (bottomPx / screenH) - (topPx / screenH);

        // Clamp to valid range
        rectW = Mathf.Max(rectW, 0.1f);
        rectH = Mathf.Max(rectH, 0.1f);

        cam.rect = new Rect(rectX, rectY, rectW, rectH);
    }

    /// <summary>Gets the rendered width of a RectTransform in screen pixels.</summary>
    float GetWorldWidth(RectTransform rt)
    {
        Vector3[] corners = new Vector3[4];
        rt.GetWorldCorners(corners);

        // corners: 0=bottom-left, 1=top-left, 2=top-right, 3=bottom-right
        Canvas canvas = rt.GetComponentInParent<Canvas>();
        if (canvas != null && canvas.renderMode == RenderMode.ScreenSpaceOverlay)
        {
            return corners[2].x - corners[0].x;
        }

        // For other canvas modes, convert to screen space
        Camera uiCam = canvas != null ? canvas.worldCamera : null;
        Vector3 screenBL = RectTransformUtility.WorldToScreenPoint(uiCam, corners[0]);
        Vector3 screenTR = RectTransformUtility.WorldToScreenPoint(uiCam, corners[2]);
        return screenTR.x - screenBL.x;
    }

    /// <summary>Gets the rendered height of a RectTransform in screen pixels.</summary>
    float GetWorldHeight(RectTransform rt)
    {
        Vector3[] corners = new Vector3[4];
        rt.GetWorldCorners(corners);

        Canvas canvas = rt.GetComponentInParent<Canvas>();
        if (canvas != null && canvas.renderMode == RenderMode.ScreenSpaceOverlay)
        {
            return corners[1].y - corners[0].y;
        }

        Camera uiCam = canvas != null ? canvas.worldCamera : null;
        Vector3 screenBL = RectTransformUtility.WorldToScreenPoint(uiCam, corners[0]);
        Vector3 screenTR = RectTransformUtility.WorldToScreenPoint(uiCam, corners[1]);
        return screenTR.y - screenBL.y;
    }
}
