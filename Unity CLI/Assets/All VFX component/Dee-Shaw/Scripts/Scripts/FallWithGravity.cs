using UnityEngine;

public class FallWithGravity : MonoBehaviour
{
    public float gravityForce = 9.8f; // Adjust this in the Unity Editor
    private Rigidbody rigidbody;

    void Start()
    {
        // Ensure the object has a Rigidbody component
        rigidbody = GetComponent<Rigidbody>();
        if (rigidbody == null)
        {
            Debug.LogError("FallWithAdjustableGravity script requires a Rigidbody component on the GameObject.");
            enabled = false; // Disable the script if Rigidbody is not present
        }
    }

    void Update()
    {
        // Allow the object to fall under gravity
        Fall();
    }

    void Fall()
    {
        // Apply adjustable gravity force to the Rigidbody
        rigidbody.AddForce(Vector3.down * gravityForce, ForceMode.Acceleration);
    }
}

