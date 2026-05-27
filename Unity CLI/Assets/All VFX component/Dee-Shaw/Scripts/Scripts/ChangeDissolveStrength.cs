using UnityEngine;

public class ChangeDissolveStrength : MonoBehaviour
{
    public string dissolveParameter = "_DissolveStrength"; // The name of the DissolveStrength parameter in the material
    public float duration = 3f; // Time in seconds to complete the dissolve animation

    private Material material;
    private float startTime;

    void Start()
    {
        // Get the material attached to the GameObject's Renderer
        Renderer renderer = GetComponent<Renderer>();
        if (renderer != null)
        {
            material = renderer.material;
        }

        // Ensure the material and dissolveParameter are valid
        if (material == null || !material.HasProperty(dissolveParameter))
        {
            Debug.LogError("Invalid material or dissolveParameter in ChangeDissolveStrengthOnSpawn script. Please check your setup.");
            enabled = false; // Disable the script if the setup is incorrect
            return;
        }

        // Record the start time
        startTime = Time.time;
    }

    void Update()
    {
        // Calculate the elapsed time since the start
        float elapsedTime = Time.time - startTime;

        // Calculate the normalized progress (0 to 1) based on the elapsed time and duration
        float progress = Mathf.Clamp01(elapsedTime / duration);

        // Calculate the new DissolveStrength value (from 0 to 1)
        float dissolveStrength = Mathf.Lerp(0f, 1f, progress);

        // Apply the new DissolveStrength value to the material
        material.SetFloat(dissolveParameter, dissolveStrength);

        // Check if the animation is complete
        if (progress >= 1f)
        {
            enabled = false; // Disable the script when the animation is complete
        }
    }
}
