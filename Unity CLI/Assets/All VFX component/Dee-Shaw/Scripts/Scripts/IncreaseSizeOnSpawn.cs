using UnityEngine;

public class IncreaseSizeOnSpawn : MonoBehaviour
{
    public float targetScale = 2f; // The target scale you want to reach
    public float growthSpeed = 1f; // The speed at which the object grows

    private Vector3 initialScale;
    private bool hasStartedGrowing;

    void Start()
    {
        // Record the initial scale of the object
        initialScale = transform.localScale;

        // Optionally, you can start the growth process immediately in the Start method
        // StartGrowing();
    }

    void Update()
    {
        // Check if the object has started growing
        if (hasStartedGrowing)
        {
            // Calculate the new scale using Lerp
            Vector3 newScale = Vector3.Lerp(transform.localScale, new Vector3(targetScale, targetScale, targetScale), growthSpeed * Time.deltaTime);

            // Apply the new scale to the object
            transform.localScale = newScale;
        }
    }

    // Call this method to start the growth process
  //  public void StartGrowing()
  //  {
   //     hasStartedGrowing = true;
  //  }
}

