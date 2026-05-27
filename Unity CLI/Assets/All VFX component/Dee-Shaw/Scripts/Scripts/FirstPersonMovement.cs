using UnityEngine;

public class FirstPersonMovement : MonoBehaviour
{
    public float moveSpeed = 5f;
    public float rotationSpeed = 2f;

    void Update()
    {
        // Get arrow key input
        float horizontalInput = Input.GetAxis("Horizontal");
        float verticalInput = Input.GetAxis("Vertical");

        // Calculate the movement direction
        Vector3 moveDirection = new Vector3(horizontalInput, 0f, verticalInput).normalized;

        // Move the player based on the input
        MovePlayer(moveDirection);

        
       
    }

    void MovePlayer(Vector3 moveDirection)
    {
        // Convert the local movement direction to world space
        Vector3 worldMoveDirection = transform.TransformDirection(moveDirection);

        // Move the player based on the calculated movement direction
        transform.Translate(worldMoveDirection * moveSpeed * Time.deltaTime, Space.World);
    }

    void RotatePlayer()
    {
        // Get mouse input for rotation (optional)
        float mouseX = Input.GetAxis("Mouse X");

        // Rotate the player around the Y-axis based on mouse input
        transform.Rotate(Vector3.up, mouseX * rotationSpeed);
    }
}
