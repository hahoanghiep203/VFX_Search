using UnityEngine;

public class CameraSwitcher : MonoBehaviour
{
    public Camera camera1;
    public Camera camera2;

    void Start()
    {
        // Ensure both cameras are initially enabled
        EnableBothCameras();
    }

    void Update()
    {
        // Check for key presses
        if (Input.GetKeyDown(KeyCode.Alpha1))
        {
            SwitchToCamera1();
        }
        else if (Input.GetKeyDown(KeyCode.Alpha2))
        {
            SwitchToCamera2();
        }
    }

    void SwitchToCamera1()
    {
        // Enable Camera 1 and disable Camera 2
        camera1.enabled = true;
        camera2.enabled = false;
    }

    void SwitchToCamera2()
    {
        // Enable Camera 2 and disable Camera 1
        camera1.enabled = false;
        camera2.enabled = true;
    }

    void EnableBothCameras()
    {
        // Enable both cameras at the start
        if (camera1 != null)
            camera1.enabled = true;

        if (camera2 != null)
            camera2.enabled = true;
    }
}

