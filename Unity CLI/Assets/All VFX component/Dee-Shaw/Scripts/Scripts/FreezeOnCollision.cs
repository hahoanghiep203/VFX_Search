using UnityEngine;

public class FreezeOnCollision : MonoBehaviour
{
    void OnCollisionEnter(Collision collision)
    {
        // Check if the collided object has a Collider component
        if (collision.collider != null)
        {
            // Freeze position and rotation upon collision
            Rigidbody rigidbody = GetComponent<Rigidbody>();
            if (rigidbody != null)
            {
                rigidbody.constraints = RigidbodyConstraints.FreezeAll;
            }

            // Disable further collisions
            GetComponent<Collider>().enabled = false;
        }
    }
}

