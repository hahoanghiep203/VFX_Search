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
        // Only allow camera controls if mouse is in viewport (not over UI panels)
        if (!IsMouseInViewport())
            return;

        float scroll = Input.GetAxis("Mouse ScrollWheel");
        if (scroll != 0)
        {
            distance -= scroll * zoomSpeed;
        }

        if (Input.GetKey(KeyCode.LeftAlt) || Input.GetKey(KeyCode.RightAlt))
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
                                       -transform.up * (Input.GetAxis("Mouse Y") * panSpeed);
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

    bool IsMouseInViewport()
    {
        Vector2 mousePos = Input.mousePosition;

        // Calculate panel sizes (fallback if not assigned)
        float hierarchyWidth = hierarchyPanel != null ? hierarchyPanel.rect.width : 350f;
        float searchBarHeight = searchBar != null ? searchBar.rect.height : 150f;
        float libraryHeight = libraryPanel != null ? libraryPanel.rect.height : 250f;

        // Valid viewport: right of hierarchy panel, below search bar, above library panel
        float minX = hierarchyWidth;
        float maxX = Screen.width;
        float minY = searchBarHeight;
        float maxY = Screen.height - libraryHeight;

        return mousePos.x >= minX && mousePos.x <= maxX &&
               mousePos.y >= minY && mousePos.y <= maxY;
    }

        transform.rotation = rotation;
        transform.position = position;
    }

    public static float ClampAngle(float angle, float min, float max)
    {
        if (angle < -360F) angle += 360F;
        if (angle > 360F) angle -= 360F;
        return Mathf.Clamp(angle, min, max);
    }
}