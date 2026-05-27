using UnityEngine;

public class SpawnOnCollisionWithTag : MonoBehaviour
{
    public string collisionTag = "Obstacle"; // Tag of the object to collide with
    public GameObject objectToSpawn; // Object to spawn on collision

    void OnCollisionEnter(Collision collision)
    {
        // Check if the collided object has the specified tag
        if (collision.gameObject.CompareTag(collisionTag))
        {
            // Spawn the object at the collision point
            Instantiate(objectToSpawn, collision.contacts[0].point, Quaternion.identity);
        }
    }
}

