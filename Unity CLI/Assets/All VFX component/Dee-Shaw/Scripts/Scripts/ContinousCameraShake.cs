using UnityEngine;

public class ContinuousCameraShake : MonoBehaviour
{
    public float shakeMagnitude = 0.2f; // Intensity of the shake
    public float shakeSpeed = 10f; // Speed of the shake

    private Vector3 originalPosition;
    private bool isShaking = false;

    void Start()
    {
        originalPosition = transform.localPosition;
    }

    void Update()
    {
        if (Input.GetMouseButtonDown(0)) // Check for the first mouse button press
        {
            StartShake();
        }

        if (Input.GetMouseButton(0)) // Check if the first mouse button is held down
        {
            if (!isShaking)
            {
                StartShake();
            }

            // Shake the camera continuously while the button is held down
            transform.localPosition = originalPosition + Random.insideUnitSphere * shakeMagnitude * shakeSpeed;
        }
        else if (isShaking)
        {
            // Stop shaking when the button is released
            isShaking = false;
            transform.localPosition = originalPosition;
        }
    }

    void StartShake()
    {
        // Start the shake
        isShaking = true;
    }
}
