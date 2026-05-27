using UnityEngine;

public class SmartMissile : MonoBehaviour
{
    public string targetTag = "Enemy";
    public float speed = 5f;
    public float rotationSpeed = 10f;
    public float delayBeforeHoming = 2f;

    private Transform target;
    private bool isHoming = false;

    void Start()
    {
        // Start the delay before homing
        Invoke("StartHoming", delayBeforeHoming);
    }

    void Update()
    {
        // Check if the missile is homing
        if (isHoming)
        {
            // Check if the target is still valid
            if (target == null || !target.CompareTag(targetTag))
            {
                // Find a new target if the current one is null or not of the specified tag
                FindTarget();
            }

            // If there is a target, move and rotate towards it
            if (target != null)
            {
                MoveTowardsTarget();
                RotateTowardsTarget();
            }
        }
    }

    void StartHoming()
    {
        // Set isHoming to true after the delay
        isHoming = true;

        // Find the initial target
        FindTarget();
    }

    void FindTarget()
    {
        // Find the closest enemy with the specified tag
        GameObject[] enemies = GameObject.FindGameObjectsWithTag(targetTag);
        float closestDistance = Mathf.Infinity;

        foreach (GameObject enemy in enemies)
        {
            float distance = Vector3.Distance(transform.position, enemy.transform.position);

            if (distance < closestDistance)
            {
                closestDistance = distance;
                target = enemy.transform;
            }
        }
    }

    void MoveTowardsTarget()
    {
        // Move towards the target
        Vector3 direction = (target.position - transform.position).normalized;
        transform.Translate(direction * speed * Time.deltaTime, Space.World);
    }

    void RotateTowardsTarget()
    {
        // Rotate towards the target
        Quaternion targetRotation = Quaternion.LookRotation(target.position - transform.position);
        transform.rotation = Quaternion.Slerp(transform.rotation, targetRotation, rotationSpeed * Time.deltaTime);
    }

    // You may want to add logic for collision or destruction when the missile hits the target
}
