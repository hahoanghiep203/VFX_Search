using UnityEngine;

public class ContinuousRandomObjectSpawner : MonoBehaviour
{
    public GameObject objectToSpawn; // Assign your prefab in the Unity Editor
    public int numberOfObjects = 10;
    public float spawnRadius = 10f;
    public float spawnInterval = 3f; // Adjust the interval as needed

    void Start()
    {
        // Start spawning objects after a delay, then repeat at the specified interval
        InvokeRepeating("SpawnObjects", 0f, spawnInterval);
    }

    void SpawnObjects()
    {
        for (int i = 0; i < numberOfObjects; i++)
        {
            // Generate a random position within the spawn radius
            Vector3 randomPosition = GetRandomPosition();

            // Instantiate the object at the generated position
            Instantiate(objectToSpawn, randomPosition, Quaternion.identity);
        }
    }

    Vector3 GetRandomPosition()
    {
        // Generate a random point within a circular area
        Vector2 randomCirclePoint = Random.insideUnitCircle * spawnRadius;

        // Set the Y-coordinate to a value slightly above the ground
        float yOffset = 0.1f;
        Vector3 randomPosition = new Vector3(randomCirclePoint.x, yOffset, randomCirclePoint.y);

        // Convert the random point to world space
        randomPosition += transform.position;

        // Raycast to find the ground height at the random position
        RaycastHit hit;
        if (Physics.Raycast(new Vector3(randomPosition.x, transform.position.y + spawnRadius, randomPosition.z), Vector3.down, out hit, Mathf.Infinity, LayerMask.GetMask("Ground")))
        {
            randomPosition.y = hit.point.y + yOffset;
        }

        return randomPosition;
    }
}

