using UnityEngine;

/// <summary>
/// Constrains the camera's rendering to the "Scene View" area of the UI layout.
/// Instead of rendering fullscreen, the camera renders only in the center viewport,
/// leaving room for the Hierarchy (left), Search bar (top), and VFX Library (bottom).
/// 
/// Attach this to the same GameObject as the Camera.
/// Adjust the panel sizes to match your UI layout.
/// </summary>
[RequireComponent(typeof(Camera))]
public class SceneViewport : MonoBehaviour
{
    [Header("Panel Sizes (in pixels at reference resolution)")]
    [Tooltip("Width of the Hierarchy panel on the left")]
    public float hierarchyWidth = 250f;

    [Tooltip("Height of the Search bar at the top")]
    public float searchBarHeight = 44f;

    [Tooltip("Height of the VFX Library panel at the bottom")]
    public float libraryHeight = 220f;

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

        // Convert pixel sizes to normalized screen coordinates (0-1)
        float left   = hierarchyWidth / screenW;
        float bottom = libraryHeight / screenH;
        float top    = searchBarHeight / screenH;

        // Camera.rect is (x, y, width, height) in normalized coords
        // x = left edge, y = bottom edge
        float rectX = left;
        float rectY = bottom;
        float rectW = 1f - left;
        float rectH = 1f - bottom - top;

        // Clamp to valid range
        rectW = Mathf.Max(rectW, 0.1f);
        rectH = Mathf.Max(rectH, 0.1f);

        cam.rect = new Rect(rectX, rectY, rectW, rectH);
    }
}
