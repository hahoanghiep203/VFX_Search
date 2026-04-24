using UnityEngine;

public class CameraControl : MonoBehaviour
{
    [Header("Target Settings")]
    public Transform target; 
    public float distance = 10.0f;
    public float minDistance = 0.5f;
    public float maxDistance = 100.0f;

    [Header("Speed Settings")]
    public float xSpeed = 150.0f;
    public float ySpeed = 150.0f;
    public float zoomSpeed = 10.0f;
    public float panSpeed = 0.3f; 

    [Header("Rotation Limits")]
    public float yMinLimit = -20f;
    public float yMaxLimit = 80f;

    [Header("UI Panels (for viewport checking)")]
    public RectTransform hierarchyPanel;
    public RectTransform searchBar;
    public RectTransform libraryPanel;

    private float x = 0.0f;
    private float y = 0.0f;

    // Drag-lock: once a camera action starts inside the viewport, keep it
    // active until all relevant buttons are released (even if mouse leaves viewport).
    private bool isDragging = false;

    void Start()
    {
        Vector3 angles = transform.eulerAngles;
        x = angles.y;
        y = angles.x;

        if (target == null)
        {
            GameObject go = new GameObject("Camera Target");
            go.transform.position = Vector3.zero;
            target = go.transform;
        }
    }

    void LateUpdate()
    {
        bool altHeld = Input.GetKey(KeyCode.LeftAlt) || Input.GetKey(KeyCode.RightAlt);
        bool anyDragButton = Input.GetMouseButton(0) || Input.GetMouseButton(1) || Input.GetMouseButton(2);

        // Start a drag-lock when a drag button is first pressed inside the viewport.
        if (!isDragging && anyDragButton && altHeld && IsMouseInViewport())
            isDragging = true;

        // Release drag-lock when all buttons are up.
        if (!anyDragButton)
            isDragging = false;

        // Allow scroll zoom any time the mouse is in the viewport (no drag needed).
        if (IsMouseInViewport())
        {
            float scroll = Input.GetAxis("Mouse ScrollWheel");
            if (scroll != 0)
                distance -= scroll * zoomSpeed;
        }

        // Only process drag-based actions while drag-lock is held.
        if (isDragging && altHeld)
        {
            if (Input.GetMouseButton(0))
            {
                x += Input.GetAxis("Mouse X") * xSpeed * 0.02f;
                y -= Input.GetAxis("Mouse Y") * ySpeed * 0.02f;
                y = ClampAngle(y, yMinLimit, yMaxLimit);
            }

            if (Input.GetMouseButton(2))
            {
                Vector3 panDirection = -transform.right * (Input.GetAxis("Mouse X") * panSpeed) +
                                       -transform.up   * (Input.GetAxis("Mouse Y") * panSpeed);
                target.position += panDirection;
            }

            if (Input.GetMouseButton(1))
            {
                distance -= Input.GetAxis("Mouse Y") * zoomSpeed * 0.2f;
            }
        }

        distance = Mathf.Clamp(distance, minDistance, maxDistance);

        Quaternion rotation = Quaternion.Euler(y, x, 0);
        Vector3 negDistance = new Vector3(0.0f, 0.0f, -distance);
        Vector3 position = rotation * negDistance + target.position;

        transform.rotation = rotation;
        transform.position = position;
    }

    bool IsMouseInViewport()
    {
        Vector2 mousePos = Input.mousePosition;

        float hierarchyWidth  = hierarchyPanel != null ? hierarchyPanel.rect.width  : 350f;
        float searchBarHeight = searchBar      != null ? searchBar.rect.height      : 150f;
        float libraryHeight   = libraryPanel   != null ? libraryPanel.rect.height   : 250f;

        float minX = hierarchyWidth;
        float maxX = Screen.width;
        float minY = searchBarHeight;
        float maxY = Screen.height - libraryHeight;

        return mousePos.x >= minX && mousePos.x <= maxX &&
               mousePos.y >= minY && mousePos.y <= maxY;
    }

    public static float ClampAngle(float angle, float min, float max)
    {
        if (angle < -360F) angle += 360F;
        if (angle >  360F) angle -= 360F;
        return Mathf.Clamp(angle, min, max);
    }
}