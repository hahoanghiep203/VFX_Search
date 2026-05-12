using System.Collections.Generic;
using System.IO;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;

public static class VFXCompatibilityRepair
{
    private static readonly Dictionary<string, string> AttributeReplacements = new Dictionary<string, string>
    {
        { "IndexNoSrc", "age" },
        { "indexNoSrc", "age" },
        { "start_end", "age" },
        { "Current", "age" },
        { "radius", "age" },
        { "Radius", "age" },
        { "Arc", "age" },
        { "Distance", "age" },
        { "CreatePos", "position" },
        { "StartPos", "position" },
        { "startPos", "position" },
        { "target", "position" },
        { "posw", "position" }
    };

    [MenuItem("Tools/VFX/Repair UNI VFX Compatibility")]
    public static void RepairUniVfxCompatibility()
    {
        CloseBrokenVfxWindows();

        string rootFsPath = Path.Combine(Application.dataPath, "UNI VFX");
        if (!Directory.Exists(rootFsPath))
        {
            Debug.LogWarning("[VFXCompatibilityRepair] Folder not found: Assets/UNI VFX");
            return;
        }

        string[] files = Directory.GetFiles(rootFsPath, "*.vfx", SearchOption.AllDirectories);
        int changedFiles = 0;
        int totalReplacements = 0;

        foreach (string fsPath in files)
        {
            string original = File.ReadAllText(fsPath);
            string updated = original;
            int fileReplacements = 0;

            foreach (var pair in AttributeReplacements)
            {
                string pattern = $@"(^\s*attribute:\s*){Regex.Escape(pair.Key)}(\s*$)";
                updated = Regex.Replace(
                    updated,
                    pattern,
                    match =>
                    {
                        fileReplacements++;
                        return $"{match.Groups[1].Value}{pair.Value}{match.Groups[2].Value}";
                    },
                    RegexOptions.Multiline);
            }

            if (fileReplacements == 0 || updated == original)
                continue;

            File.WriteAllText(fsPath, updated);
            string assetPath = "Assets" + fsPath.Replace(Application.dataPath, string.Empty).Replace('\\', '/');
            AssetDatabase.ImportAsset(assetPath, ImportAssetOptions.ForceUpdate);
            changedFiles++;
            totalReplacements += fileReplacements;
        }

        AssetDatabase.Refresh();
        Debug.Log(
            $"[VFXCompatibilityRepair] Completed. Changed files: {changedFiles}, " +
            $"attribute replacements: {totalReplacements}.");
    }

    [MenuItem("Tools/VFX/Close Broken VFX Windows")]
    public static void CloseBrokenVfxWindows()
    {
        var editorAssembly = typeof(EditorWindow).Assembly;
        var vfxViewWindowType = editorAssembly.GetType("UnityEditor.VFX.UI.VFXViewWindow");
        if (vfxViewWindowType == null)
            return;

        var windows = Resources.FindObjectsOfTypeAll(vfxViewWindowType);
        foreach (var windowObject in windows)
        {
            if (windowObject is EditorWindow window)
                window.Close();
        }
    }
}
