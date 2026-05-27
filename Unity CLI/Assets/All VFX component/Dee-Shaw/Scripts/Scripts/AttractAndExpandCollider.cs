using UnityEngine;

public class AttractAndExpandCollider : MonoBehaviour
{
    public string targetTag = "AttractTarget"; // Adjust this in the Unity Editor
    public float attractionSpeed = 5f; // Adjust this in the Unity Editor
    public float delayTime = 2f; // Adjust this in the Unity Editor

    private bool isAttracting = false;

    void Start()
    {
        // Start the delayed attraction process when the script is spawned
        Invoke("StartAttraction", delayTime);
    }

    void StartAttraction()
    {
        isAttracting = true;
    }

    void Update()
    {
        if (isAttracting)
        {
            AttractToNearestWithTag();
        }
    }

    void AttractToNearestWithTag()
    {
        // Find all objects with the specified tag
        GameObject[] targetObjects = GameObject.FindGameObjectsWithTag(targetTag);

        // Check if there are any objects with the specified tag
        if (targetObjects.Length > 0)
        {
            // Find the nearest object with the specified tag
            GameObject nearestObject = FindNearestObject(targetObjects);

            // Move towards the nearest object with the specified speed
            Vector3 direction = (nearestObject.transform.position - transform.position).normalized;
            transform.Translate(direction * Time.deltaTime * attractionSpeed, Space.World);
        }
    }

    GameObject FindNearestObject(GameObject[] objects)
    {
        float nearestDistance = float.MaxValue;
        GameObject nearestObject = null;

        foreach (GameObject obj in objects)
        {
            float distance = Vector3.Distance(transform.position, obj.transform.position);

            if (distance < nearestDistance)
            {
                nearestDistance = distance;
                nearestObject = obj;
            }
        }

        return nearestObject;
    }
}

