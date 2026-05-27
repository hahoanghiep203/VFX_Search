using UnityEngine;

public class TemporaryChild : MonoBehaviour
{
    public GameObject objectToSpawn; // Assign the prefab to be spawned in the Unity Editor

    void Start()
    {
        // Spawn the object and set its parent to the object that spawned it
        GameObject spawnedObject = Instantiate(objectToSpawn, transform.position, transform.rotation);
        spawnedObject.transform.parent = transform;
    }
}