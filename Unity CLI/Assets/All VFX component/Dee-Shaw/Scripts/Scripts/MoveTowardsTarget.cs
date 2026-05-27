using UnityEngine;

public class MoveTowardsTarget : MonoBehaviour
{
    public Transform target; // The target object to move towards
    public float moveSpeed = 5f; // Speed at which the object moves
    public float detectionRadius = 5f; // Radius within which the object detects the target

    private Rigidbody rb; // Reference to the Rigidbody component

    void Start()
    {
        rb = GetComponent<Rigidbody>();
    }

    void FixedUpdate()
    {
        // Check if the target is within the detection radius
        if (target != null && Vector3.Distance(transform.position, target.position) <= detectionRadius)
        {
            // Calculate the direction towards the target
            Vector3 direction = (target.position - transform.position).normalized;

            // Move the object towards the target using physics
            rb.MovePosition(rb.position + direction * moveSpeed * Time.fixedDeltaTime);
        }
    }
}

