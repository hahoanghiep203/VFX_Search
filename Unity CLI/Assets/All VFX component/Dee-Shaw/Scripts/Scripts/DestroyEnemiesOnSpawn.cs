using UnityEngine;

public class DestroyEnemiesOnSpawn : MonoBehaviour
{
    public string enemyTag = "Enemy"; // Adjust this in the Unity Editor
    public float delayTime = 2f; // Adjust this in the Unity Editor

    void Start()
    {
        // Start the delayed destruction process when the script is spawned
        Invoke("DestroyEnemies", delayTime);
    }

    void DestroyEnemies()
    {
        // Find all objects with the specified tag using Physics.OverlapSphere
        Collider[] enemies = Physics.OverlapSphere(transform.position, 10f, LayerMask.GetMask(enemyTag));

        // Destroy each enemy
        foreach (Collider enemyCollider in enemies)
        {
            Destroy(enemyCollider.gameObject);
        }
    }
}

