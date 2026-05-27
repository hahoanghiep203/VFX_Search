using UnityEngine;

public class SpawnObjectsOnKeyPress : MonoBehaviour
{
    public GameObject[] spawnableObjects; // Assign the objects to be spawned in the Unity Editor

    void Update()
    {
        // Check for key presses and spawn corresponding objects
        if (Input.GetKeyDown(KeyCode.Q) && spawnableObjects.Length > 0)
        {
            SpawnObject(0);
        }
        else if (Input.GetKeyDown(KeyCode.W) && spawnableObjects.Length > 1)
        {
            SpawnObject(1);
        }
        else if (Input.GetKeyDown(KeyCode.E) && spawnableObjects.Length > 2)
        {
            SpawnObject(2);
        }
        else if (Input.GetKeyDown(KeyCode.R) && spawnableObjects.Length > 3)
        {
            SpawnObject(3);
        }
        else if (Input.GetKeyDown(KeyCode.T) && spawnableObjects.Length > 4)
        {
            SpawnObject(4);
        }
        else if (Input.GetKeyDown(KeyCode.Y) && spawnableObjects.Length > 5)
        {
            SpawnObject(5);
        }
        else if (Input.GetKeyDown(KeyCode.U) && spawnableObjects.Length > 6)
        {
            SpawnObject(6);
        }
        else if (Input.GetKeyDown(KeyCode.I) && spawnableObjects.Length > 7)
        {
            SpawnObject(7);
        }
        else if (Input.GetKeyDown(KeyCode.O) && spawnableObjects.Length > 8)
        {
            SpawnObject(8);
        }
        else if (Input.GetKeyDown(KeyCode.P) && spawnableObjects.Length > 9)
        {
            SpawnObject(9);
        }
        // Add more conditions for other keys if needed
    }

    void SpawnObject(int index)
    {
        // Spawn the selected object at the current position
        Instantiate(spawnableObjects[index], transform.position, Quaternion.identity);
    }
}

