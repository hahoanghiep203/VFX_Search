using UnityEngine;

public class DestroyOnCollisionWithTag : MonoBehaviour
{
    public string targetTag = "Target"; // Tag of the object that triggers destruction

    void OnCollisionEnter(Collision collision)
    {
        // Check if the collided object has the specified tag
        if (collision.gameObject.CompareTag(targetTag))
        {
            // Destroy the object
            Destroy(gameObject);
        }
    }
}

