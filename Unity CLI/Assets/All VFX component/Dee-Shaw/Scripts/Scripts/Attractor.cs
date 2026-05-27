using UnityEngine;

public class Attractor : MonoBehaviour
{
    public float attractionRadius = 10f; // Adjust this in the Unity Editor
    public string targetTag = "Enemy"; // Adjust this in the Unity Editor
    public float rotationSpeed = 5f; // Adjust this in the Unity Editor
    public float attractSpeed = 5f; // Adjust this in the Unity Editor
    public float delayTimer = 2f; // Adjust this in the Unity Editor

    void Start()
    {
        // Start the delayed process when the script is spawned
        Invoke("StartAttractRotateAndDestroy", delayTimer);
    }

    void StartAttractRotateAndDestroy()
    {
        // Start attracting objects when the delay timer is complete
        InvokeRepeating("AttractRotateAndDestroyObjects", 0f, 0.1f); // Adjust the repeat rate as needed
    }

    void AttractRotateAndDestroyObjects()
    {
        // Find all objects with the specified tag within the attraction radius
        Collider[] colliders = Physics.OverlapSphere(transform.position, attractionRadius);

        foreach (Collider collider in colliders)
        {
            // Check if the collider has the specified tag
            if (collider.CompareTag(targetTag))
            {
                // Attract, apply rotation on the X-axis, and destroy the enemy objects
                AttractRotateAndDestroyEnemy(collider.gameObject);
            }
        }
    }

    void AttractRotateAndDestroyEnemy(GameObject enemy)
    {
        // Apply your attraction logic here
        // For demonstration purposes, let's just move the enemy towards the attractor position
        Vector3 direction = (transform.position - enemy.transform.position).normalized;
        enemy.transform.Translate(direction * Time.deltaTime * attractSpeed, Space.World);

        // Apply rotation on the X-axis to the enemy
        enemy.transform.Rotate(rotationSpeed * Time.deltaTime, 0f, 0f, Space.Self);

        // Check if the enemy is within a very small distance to consider it as a collision
        float collisionDistance = 0.6f;

        if (Vector3.Distance(transform.position, enemy.transform.position) < collisionDistance)
        {
            // Destroy the enemy on collision
            Destroy(enemy);
        }
    }
}
