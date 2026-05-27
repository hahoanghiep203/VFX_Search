using UnityEngine;

public class CycleAndSpawnGuns : MonoBehaviour
{
    public GameObject[] gunPrefabs; // Assign your different gun prefabs in the Unity Editor
    private int currentGunIndex = 1;

    void Update()
    {
        // Cycle through guns using number keys (1-9)
        int previousGunIndex = currentGunIndex;

        if (Input.GetKeyDown(KeyCode.Alpha1))
            currentGunIndex = 0;
        else if (Input.GetKeyDown(KeyCode.Alpha2))
            currentGunIndex = 1;
        else if (Input.GetKeyDown(KeyCode.Alpha3))
            currentGunIndex = 2;
        else if (Input.GetKeyDown(KeyCode.Alpha4))
            currentGunIndex = 3;
        else if (Input.GetKeyDown(KeyCode.Alpha5))
            currentGunIndex = 4;
        // Add more conditions for additional keys as needed

        // If the gun index has changed, switch and spawn the new gun
        if (currentGunIndex != previousGunIndex)
        {
            SwitchAndSpawnGun(currentGunIndex);
        }
    }

    void SwitchAndSpawnGun(int newIndex)
    {
        // Ensure the new index is within the array bounds
        if (newIndex >= 0 && newIndex < gunPrefabs.Length)
        {
            // Destroy the current gun (if any)
            DestroyCurrentGun();

            // Spawn the new gun
            SpawnGun(newIndex);
        }
    }

    void DestroyCurrentGun()
    {
        // Find and destroy the current gun (if any)
        GameObject currentGun = GameObject.FindGameObjectWithTag("Gun");
        if (currentGun != null)
        {
            Destroy(currentGun);
        }
    }

    void SpawnGun(int index)
    {
        // Spawn the new gun prefab at the same position and rotation as the player
        GameObject newGun = Instantiate(gunPrefabs[index], transform.position, transform.rotation);

        // Optional: Parent the new gun to the player or another GameObject
        newGun.transform.parent = transform;
    }
}
