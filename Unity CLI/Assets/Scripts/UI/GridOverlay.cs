using UnityEngine;

public class GridOverlay : MonoBehaviour
{
    public int gridSize = 20;
    public float cellSize = 1.0f;
    public Color gridColor = new Color(0.5f, 0.5f, 0.5f, 0.8f);
    public bool isVertical = false; // Chỉnh true nếu muốn grid đứng ở Z=0

    private Material lineMaterial;

    void CreateLineMaterial()
    {
        if (!lineMaterial)
        {
            // Shader cơ bản nhất để vẽ đường thẳng không bị ảnh hưởng bởi ánh sáng
            Shader shader = Shader.Find("Hidden/Internal-Colored");
            lineMaterial = new Material(shader);
        }
    }

    // Vẽ trong cửa sổ Scene (Editor)
    void OnDrawGizmos()
    {
        Gizmos.color = gridColor;
        DrawGrid(true);
    }

    // Vẽ trong cửa sổ Game (Runtime)
    void OnRenderObject()
    {
        CreateLineMaterial();
        lineMaterial.SetPass(0);

        GL.Begin(GL.LINES);
        GL.Color(gridColor);
        DrawGrid(false);
        GL.End();
    }

    void DrawGrid(bool isGizmo)
    {
        float halfSize = (gridSize * cellSize) / 2.0f;

        for (int i = 0; i <= gridSize; i++)
        {
            float pos = -halfSize + (i * cellSize);

            if (!isVertical) // Mặt phẳng Y = 0 (Nằm ngang)
            {
                Vector3 startV = new Vector3(pos, 0, -halfSize);
                Vector3 endV = new Vector3(pos, 0, halfSize);
                Vector3 startH = new Vector3(-halfSize, 0, pos);
                Vector3 endH = new Vector3(halfSize, 0, pos);

                if (isGizmo) { Gizmos.DrawLine(startV, endV); Gizmos.DrawLine(startH, endH); }
                else { GL.Vertex(startV); GL.Vertex(endV); GL.Vertex(startH); GL.Vertex(endH); }
            }
            else // Mặt phẳng Z = 0 (Đứng)
            {
                Vector3 startV = new Vector3(pos, -halfSize, 0);
                Vector3 endV = new Vector3(pos, halfSize, 0);
                Vector3 startH = new Vector3(-halfSize, pos, 0);
                Vector3 endH = new Vector3(halfSize, pos, 0);

                if (isGizmo) { Gizmos.DrawLine(startV, endV); Gizmos.DrawLine(startH, endH); }
                else { GL.Vertex(startV); GL.Vertex(endV); GL.Vertex(startH); GL.Vertex(endH); }
            }
        }
    }
}