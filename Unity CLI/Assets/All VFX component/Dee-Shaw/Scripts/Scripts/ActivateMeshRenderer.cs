using UnityEngine;

public class ActivateMeshRenderer : MonoBehaviour
{
    private MeshRenderer meshRenderer;

    void Start()
    {
        // Get the MeshRenderer component attached to the GameObject
        meshRenderer = GetComponent<MeshRenderer>();

        // Ensure the MeshRenderer component is present
        if (meshRenderer == null)
        {
            Debug.LogError("ActivateMeshRenderer script requires a MeshRenderer component on the GameObject.");
            enabled = false; // Disable the script if MeshRenderer is not present
        }
    }

    void Update()
    {
        // Check if the right mouse button is pressed or held down
        if (Input.GetMouseButton(1)) // 1 corresponds to the right mouse button
        {
            // Turn on the mesh renderer
            if (meshRenderer != null)
            {
                meshRenderer.enabled = true;
            }
        }
        else
        {
            // Turn off the mesh renderer if the right mouse button is not pressed
            if (meshRenderer != null)
            {
                meshRenderer.enabled = false;
            }
        }
    }
}
