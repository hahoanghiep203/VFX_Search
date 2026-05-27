using UnityEngine;

public class FreezeYPosition : MonoBehaviour
{
    public float fixedYPosition = 0f;

    void Update()
    {
        // Freeze the Y position
        Vector3 newPosition = new Vector3(transform.position.x, fixedYPosition, transform.position.z);
        transform.position = newPosition;
    }
}
