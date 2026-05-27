using UnityEngine;

public class ShootWithBulletSelection : MonoBehaviour
{
    public GameObject[] bulletPrefabs; // Assign your different bullet prefabs in the Unity Editor
    private int currentBulletIndex = 0;

    public Transform firepoint;
    public float shootForce = 10f;
    public float delayTime = 0.5f;
    private float counter;

    void Update()
    {
        // Scroll through bullet prefabs using the mouse wheel
        float scrollDelta = Input.mouseScrollDelta.y;

        if (scrollDelta > 0)
        {
            // Scroll up: Switch to the next bullet prefab
            SwitchBulletPrefab(1);
        }
        else if (scrollDelta < 0)
        {
            // Scroll down: Switch to the previous bullet prefab
            SwitchBulletPrefab(-1);
        }

        // Shooting logic
        if (Input.GetMouseButton(0) && counter > delayTime)
        {
            ShootBullet();
            counter = 0;
        }

        counter += Time.deltaTime;
    }

    void SwitchBulletPrefab(int direction)
    {
        // Increment or decrement the current bullet index based on the direction
        currentBulletIndex = (currentBulletIndex + direction + bulletPrefabs.Length) % bulletPrefabs.Length;

        // Log the selected bullet prefab (you can instantiate or use it as needed)
        Debug.Log("Selected Bullet Prefab: " + bulletPrefabs[currentBulletIndex].name);
    }

    void ShootBullet()
    {
        // Instantiate the selected bullet prefab at the firepoint position
        GameObject bullet = Instantiate(bulletPrefabs[currentBulletIndex], firepoint.position, firepoint.rotation);

        // Apply force to the bullet
        Rigidbody bulletRb = bullet.GetComponent<Rigidbody>();
        if (bulletRb != null)
        {
            bulletRb.AddForce(firepoint.forward * shootForce, ForceMode.Impulse);
        }
    }
}
