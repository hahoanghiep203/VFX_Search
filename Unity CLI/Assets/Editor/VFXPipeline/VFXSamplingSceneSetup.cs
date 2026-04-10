using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace VFXPipeline.Editor
{
    /// <summary>
    /// Creates and configures the VFX Sampling Scene with:
    /// - Capture Camera (positioned to view effects at origin)
    /// - Directional Light (subtle fill for mesh particles)
    /// - Spawn Point marker (empty GameObject at origin)
    /// - Correct ambient/environment settings
    /// </summary>
    public static class VFXSamplingSceneSetup
    {
        private const string ScenePath = "Assets/Scenes/VFX_Sampling.unity";

        [MenuItem("Tools/VFX Pipeline/Setup Sampling Scene", false, 10)]
        public static void SetupScene()
        {
            // Check if scene already exists
            bool sceneExists = System.IO.File.Exists(
                System.IO.Path.Combine(Application.dataPath, "../", ScenePath));

            if (sceneExists)
            {
                // Open existing scene
                if (EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                {
                    EditorSceneManager.OpenScene(ScenePath);
                    Debug.Log("[VFXSceneSetup] Opened existing VFX_Sampling scene.");

                    // Ensure all required objects exist
                    EnsureSceneObjects();
                }
                return;
            }

            // Create new scene
            if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                return;

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

            // ── 1. Capture Camera ─────────────────────────────────
            var cameraGO = new GameObject("Capture Camera");
            var camera = cameraGO.AddComponent<Camera>();
            camera.transform.position = new Vector3(0f, 2f, -5f);
            camera.transform.LookAt(Vector3.zero);
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = Color.black;
            camera.fieldOfView = 60f;
            camera.nearClipPlane = 0.01f;
            camera.farClipPlane = 100f;
            camera.allowHDR = false;
            camera.allowMSAA = true;
            camera.tag = "MainCamera";

            // Add audio listener (Unity expects one in the scene)
            cameraGO.AddComponent<AudioListener>();

            // ── 2. Directional Light ──────────────────────────────
            var lightGO = new GameObject("Directional Light");
            var light = lightGO.AddComponent<Light>();
            light.type = LightType.Directional;
            light.intensity = 0.5f;
            light.color = new Color(1f, 0.95f, 0.9f); // warm white
            lightGO.transform.rotation = Quaternion.Euler(50f, -30f, 0f);

            // ── 3. Spawn Point (visual marker at origin) ──────────
            var spawnPoint = new GameObject("── Spawn Point ──");
            spawnPoint.transform.position = Vector3.zero;
            // Add a small icon for visibility in Scene view
            SetIcon(spawnPoint, "sv_icon_dot14_pix16_gizmo"); // green dot

            // ── 4. Ground Reference (optional visual aid) ─────────
            var groundRef = new GameObject("Ground Reference");
            groundRef.transform.position = Vector3.zero;
            // Could add a thin plane here, but keeping it clean for now

            // ── 5. Scene settings ─────────────────────────────────
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
            RenderSettings.ambientLight = new Color(0.15f, 0.15f, 0.15f); // dark gray ambient
            RenderSettings.fog = false;

            // ── Save scene ────────────────────────────────────────
            EditorSceneManager.SaveScene(scene, ScenePath);
            AssetDatabase.Refresh();

            Debug.Log($"[VFXSceneSetup] Created VFX Sampling Scene → {ScenePath}");
            Debug.Log("  - Capture Camera at (0, 2, -5) looking at origin");
            Debug.Log("  - Directional Light (subtle fill, intensity 0.5)");
            Debug.Log("  - Spawn Point at world origin");
        }

        /// <summary>
        /// Ensures all required objects exist in the current scene.
        /// Adds any that are missing.
        /// </summary>
        private static void EnsureSceneObjects()
        {
            // Check for camera
            if (Camera.main == null)
            {
                var cam = new GameObject("Capture Camera");
                var camera = cam.AddComponent<Camera>();
                camera.transform.position = new Vector3(0f, 2f, -5f);
                camera.transform.LookAt(Vector3.zero);
                camera.clearFlags = CameraClearFlags.SolidColor;
                camera.backgroundColor = Color.black;
                cam.tag = "MainCamera";
                cam.AddComponent<AudioListener>();
                Debug.Log("[VFXSceneSetup] Added missing Capture Camera.");
            }

            // Check for spawn point
            if (GameObject.Find("── Spawn Point ──") == null)
            {
                var sp = new GameObject("── Spawn Point ──");
                sp.transform.position = Vector3.zero;
                Debug.Log("[VFXSceneSetup] Added missing Spawn Point.");
            }

            EditorSceneManager.MarkSceneDirty(SceneManager.GetActiveScene());
        }

        /// <summary>
        /// Sets a built-in icon on a GameObject for visibility in Scene view.
        /// </summary>
        private static void SetIcon(GameObject go, string iconName)
        {
            // Try to set a gizmo icon (works in 2021.3+)
            var iconContent = EditorGUIUtility.IconContent(iconName);
            if (iconContent != null && iconContent.image != null)
            {
                var tex = iconContent.image as Texture2D;
                if (tex != null)
                {
                    EditorGUIUtility.SetIconForObject(go, tex);
                }
            }
        }
    }
}
