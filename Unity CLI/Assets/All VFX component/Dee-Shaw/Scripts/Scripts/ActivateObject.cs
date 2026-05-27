using UnityEngine;

public class ActivateObject : MonoBehaviour
{
    public GameObject targetObject; // Assign the object to be activated in the Unity Editor

    void Start()
    {
        // Ensure the targetObject is assigned
        if (targetObject == null)
        {
            Debug.LogError("ActivateObject script requires a target object. Assign the object in the Unity Editor.");
            enabled = false; // Disable the script if the target object is not assigned
        }
    }

    void Update()
    {
        // Check if the right mouse button is pressed or held down
        if (Input.GetMouseButton(1)) // 1 corresponds to the right mouse button
        {
            // Activate the target object
            if (targetObject != null)
            {
                targetObject.SetActive(true);
            }
        }
        else
        {
            // Deactivate the target object if the right mouse button is not pressed
            if (targetObject != null)
            {
                targetObject.SetActive(false);
            }
        }
    }
}

