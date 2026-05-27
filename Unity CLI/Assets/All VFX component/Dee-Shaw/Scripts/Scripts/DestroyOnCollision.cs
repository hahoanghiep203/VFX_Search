using UnityEngine;

public class DestroyOnCollision : MonoBehaviour
{
    void OnCollisionEnter(Collision collision)
    {
        // Check if the collision involves a specific tag or layer (optional)
        // if (collision.gameObject.CompareTag("YourTag") || collision.gameObject.layer == yourLayer)
        // {
        // Disable the Collider component
        Collider collider = GetComponent<Collider>();
        if (collider != null)
        {
            collider.enabled = false;
        }

        // Make the Rigidbody kinematic
        Rigidbody rigidbody = GetComponent<Rigidbody>();
        if (rigidbody != null)
        {
            rigidbody.isKinematic = true;
        }
        // }
    }
}