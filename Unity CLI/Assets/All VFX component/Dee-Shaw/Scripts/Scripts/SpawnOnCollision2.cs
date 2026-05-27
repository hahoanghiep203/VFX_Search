using UnityEngine;

public class SpawnOnCollision2 : MonoBehaviour
{
    public string iceBulletTag = "IceBullet"; // Tag of the ice bullet
    public int targetLayer = 8; // Layer of the target objects
    public GameObject tinyObjectPrefab;
    public int numberOfTinyObjects = 10;

    private void OnCollisionEnter(Collision collision)
    {
        // Check if the collision is with the specified ice bullet tag or on the same layer
        if (collision.gameObject.CompareTag(iceBulletTag) || collision.gameObject.layer == targetLayer)
        {
            // Do not spawn tiny objects if hit by an ice bullet or on the same layer
            return;
        }

        // Spawn multiple tiny objects on collision
        for (int i = 0; i < numberOfTinyObjects; i++)
        {
            SpawnTinyObject();
        }
    }

    void SpawnTinyObject()
    {
        // Instantiate a tiny object at the current position with a random rotation
        Instantiate(tinyObjectPrefab, transform.position, Random.rotation);
    }
}

