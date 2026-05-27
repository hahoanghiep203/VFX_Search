using UnityEngine;

public class FreezeCameraRotation : MonoBehaviour
{
    void LateUpdate()
    {
        // Get the current rotation of the camera
        Vector3 currentRotation = transform.rotation.eulerAngles;

        // Freeze the Z-axis rotation
        currentRotation.z = 0f;

        // Apply the updated rotation to the camera
        transform.rotation = Quaternion.Euler(currentRotation);
    }
}

