using UnityEngine;
using System.Collections.Generic;

/// <summary>
/// Prevents VFX prefabs in the scene from self-destructing during play mode.
/// 
/// Attach this to a persistent scene object (e.g. the camera).
/// On play mode start, it runs in Awake() BEFORE any Start() methods,
/// stripping all gameplay scripts that might call Destroy().
/// 
/// Visual components (ParticleSystem, VisualEffect, Animator, etc.) are unaffected.
/// 
/// It also monitors for any objects spawned at runtime (e.g. via Instantiate).
/// </summary>
[DefaultExecutionOrder(-32000)] // Run before everything else
public class VFXPreviewGuard : MonoBehaviour
{
    [Tooltip("Log when scripts are removed.")]
    public bool debugLog = true;

    // Track guarded objects so we don't process them twice
    private HashSet<GameObject> guardedObjects = new HashSet<GameObject>();

    // Whitelist of script type names that should NOT be removed
    private static readonly HashSet<string> whitelistedTypes = new HashSet<string>
    {
        "VFXSceneManager",
        "Vfxgraphcontroller",
        "VFXPreviewGuard",
        "TransformGizmo",
        "TransformGizmoCustomGizmo",
    };

    // Whitelist of namespaces that should NOT be removed
    private static readonly string[] whitelistedNamespaces = new string[]
    {
        "RuntimeGizmos",
        "UnityEngine",
        "TMPro",
        "CommandUndoRedo",
    };

    void Awake()
    {
        // Runs before ANY Start() in the scene.
        // Strip gameplay scripts from all scene objects so they can't call Destroy().
        GuardAllSceneObjects();
    }

    void Update()
    {
        // Also guard any objects spawned at runtime (e.g. via Instantiate)
        GuardAllSceneObjects();
    }

    /// <summary>
    /// Scans all root GameObjects in the scene and strips gameplay scripts
    /// from any that haven't been guarded yet.
    /// </summary>
    private void GuardAllSceneObjects()
    {
        var roots = gameObject.scene.GetRootGameObjects();
        foreach (var root in roots)
        {
            if (root == null) continue;
            if (guardedObjects.Contains(root)) continue;

            guardedObjects.Add(root);

            // Skip the object this guard is attached to
            if (root == transform.root.gameObject) continue;

            // Only guard objects that contain VFX components (ParticleSystem or VisualEffect)
            bool hasVFX = root.GetComponentInChildren<ParticleSystem>(true) != null
                       || root.GetComponentInChildren<UnityEngine.VFX.VisualEffect>(true) != null;

            if (!hasVFX) continue;

            GuardInstance(root);
        }
    }

    /// <summary>
    /// Removes all non-whitelisted MonoBehaviour scripts from a GameObject and its children.
    /// Uses DestroyImmediate so the scripts are gone before Start() can run.
    /// </summary>
    public static int GuardInstance(GameObject instance)
    {
        if (instance == null) return 0;

        MonoBehaviour[] allScripts = instance.GetComponentsInChildren<MonoBehaviour>(true);
        int removedCount = 0;

        foreach (var script in allScripts)
        {
            if (script == null) continue;

            System.Type type = script.GetType();
            string typeName = type.Name;
            string namespaceName = type.Namespace ?? "";

            // Check type whitelist
            if (whitelistedTypes.Contains(typeName)) continue;

            // Check namespace whitelist
            bool isWhitelistedNamespace = false;
            for (int i = 0; i < whitelistedNamespaces.Length; i++)
            {
                if (namespaceName.StartsWith(whitelistedNamespaces[i]))
                {
                    isWhitelistedNamespace = true;
                    break;
                }
            }
            if (isWhitelistedNamespace) continue;

            // Remove the script entirely so Start() never runs and Destroy() is never called
            DestroyImmediate(script);
            removedCount++;
        }

        if (removedCount > 0)
        {
            Debug.Log($"[VFXPreviewGuard] Removed {removedCount} gameplay script(s) from '{instance.name}'.");
        }

        return removedCount;
    }
}
