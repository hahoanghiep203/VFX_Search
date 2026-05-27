using UnityEngine;

public class DestroyOnCollisionExceptSameTag : MonoBehaviour
{
    public GameObject explosionPrefab;

    private void OnCollisionEnter(Collision collision)
    {
        // Check if the collision is with a specific tag or layer if needed
        // Example: if (collision.gameObject.CompareTag("Enemy"))

        // Destroy the object on collision with different tags
        if (collision.gameObject.tag != gameObject.tag)
        {
            // Optionally, instantiate an explosion prefab
            

            // Destroy the current object
            Destroy(gameObject);
        }
    }
}

