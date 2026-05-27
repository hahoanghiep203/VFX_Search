using UnityEngine;

public class ExpandSphereCollider : MonoBehaviour
{
    public float expansionSpeed = 1f; // Adjust this in the Unity Editor
    public float maxRadius = 5f; // Adjust this in the Unity Editor

    private SphereCollider sphereCollider;

    void Start()
    {
        // Ensure the object has a SphereCollider component
        sphereCollider = GetComponent<SphereCollider>();
        if (sphereCollider == null)
        {
            Debug.LogError("ExpandSphereCollider script requires a SphereCollider component on the GameObject.");
            enabled = false; // Disable the script if SphereCollider is not present
        }
    }

    void Update()
    {
        ExpandColliderOverTime();
    }

    void ExpandColliderOverTime()
    {
        // Gradually increase the sphere collider radius
        float newRadius = Mathf.MoveTowards(sphereCollider.radius, maxRadius, expansionSpeed * Time.deltaTime);
        sphereCollider.radius = newRadius;
    }
}

