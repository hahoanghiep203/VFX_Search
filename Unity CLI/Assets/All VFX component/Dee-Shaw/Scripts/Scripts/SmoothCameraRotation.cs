using UnityEngine;

public class SmoothCameraRotation : MonoBehaviour



{
    public float rotationSpeed = 2f; // Adjust the speed of the camera rotation
    private bool isRotating = false;
    private Vector3 lastMousePosition;

    void Update()
    {
        // Check if the right mouse button is clicked
        if (Input.GetMouseButtonDown(1))
        {
            StartRotation();
        }

        // Check if the right mouse button is held down
        if (Input.GetMouseButton(1))
        {
            RotateCamera();
        }

        // Check if the right mouse button is released
        if (Input.GetMouseButtonUp(1))
        {
            StopRotation();
        }
    }

    void StartRotation()
    {
        isRotating = true;
        lastMousePosition = Input.mousePosition;
    }

    void RotateCamera()
    {
        if (isRotating)
        {
            // Calculate the mouse movement since the last frame
            Vector3 mouseDelta = Input.mousePosition - lastMousePosition;

            // Invert the Y-axis for camera rotation
            float rotationY = -mouseDelta.y * rotationSpeed;
            float rotationX = -mouseDelta.x * rotationSpeed;

            // Rotate the camera based on the inverted mouse movement
            transform.Rotate(Vector3.right, rotationY);
            transform.Rotate(Vector3.down, rotationX);

            // Update the last mouse position
            lastMousePosition = Input.mousePosition;
        }
    }

    void StopRotation()
    {
        isRotating = false;
    }
}

