using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

public class UnityPackageImporterWindow : EditorWindow
{
    private const string DefaultTargetFolder = "Assets/All VFX component";

    private string packagePath = string.Empty;
    private string targetFolder = DefaultTargetFolder;
    private bool moveImportedAssetsToTarget = true;
    private bool setModelReadWrite = true;
    private bool setTextureReadWrite = true;

    [MenuItem("Tools/VFX/Import UnityPackage To All VFX Component")]
    private static void ShowWindow()
    {
        GetWindow<UnityPackageImporterWindow>("UnityPackage Import");
    }

    private void OnGUI()
    {
        GUILayout.Label("Import UnityPackage", EditorStyles.boldLabel);
        EditorGUILayout.HelpBox(
            "Imports a .unitypackage, moves imported files into Assets/All VFX component, and enables read/write on models/textures.",
            MessageType.Info);

        EditorGUILayout.BeginHorizontal();
        packagePath = EditorGUILayout.TextField("UnityPackage", packagePath);
        if (GUILayout.Button("Browse", GUILayout.Width(80)))
        {
            string chosen = EditorUtility.OpenFilePanel("Select UnityPackage", "", "unitypackage");
            if (!string.IsNullOrEmpty(chosen))
                packagePath = chosen;
        }
        EditorGUILayout.EndHorizontal();

        targetFolder = NormalizeAssetPath(EditorGUILayout.TextField("Target Folder", targetFolder));
        moveImportedAssetsToTarget = EditorGUILayout.Toggle("Move Imported To Target", moveImportedAssetsToTarget);

        GUILayout.Space(6);
        GUILayout.Label("Read/Write Options", EditorStyles.boldLabel);
        setModelReadWrite = EditorGUILayout.Toggle("Enable Model Read/Write", setModelReadWrite);
        setTextureReadWrite = EditorGUILayout.Toggle("Enable Texture Read/Write", setTextureReadWrite);

        GUILayout.Space(10);
        if (GUILayout.Button("Import And Configure", GUILayout.Height(30)))
            ImportAndConfigure();
    }

    private void ImportAndConfigure()
    {
        if (string.IsNullOrWhiteSpace(packagePath) || !File.Exists(packagePath))
        {
            EditorUtility.DisplayDialog("Invalid package", "Please select a valid .unitypackage file.", "OK");
            return;
        }

        if (string.IsNullOrWhiteSpace(targetFolder) || !targetFolder.StartsWith("Assets/"))
        {
            EditorUtility.DisplayDialog("Invalid target", "Target folder must start with Assets/.", "OK");
            return;
        }

        EnsureFolderPath(targetFolder);

        HashSet<string> beforeImport = SnapshotAssetPaths();

        AssetDatabase.ImportPackage(packagePath, false);
        AssetDatabase.Refresh();

        HashSet<string> afterImport = SnapshotAssetPaths();
        List<string> importedAssets = new List<string>();
        foreach (string path in afterImport)
        {
            if (!beforeImport.Contains(path) && path.StartsWith("Assets/"))
                importedAssets.Add(path);
        }

        int movedCount = 0;
        if (moveImportedAssetsToTarget)
        {
            foreach (string assetPath in importedAssets)
            {
                if (AssetDatabase.IsValidFolder(assetPath) || assetPath.EndsWith(".meta"))
                    continue;

                string relativePath = assetPath.Substring("Assets/".Length);
                string destinationPath = NormalizeAssetPath(Path.Combine(targetFolder, relativePath));
                EnsureFolderPath(Path.GetDirectoryName(destinationPath));

                string uniqueDestination = AssetDatabase.GenerateUniqueAssetPath(destinationPath);
                if (uniqueDestination == assetPath)
                    continue;

                string moveError = AssetDatabase.MoveAsset(assetPath, uniqueDestination);
                if (string.IsNullOrEmpty(moveError))
                    movedCount++;
                else
                    Debug.LogWarning($"[UnityPackageImporter] Could not move '{assetPath}' -> '{uniqueDestination}': {moveError}");
            }
        }

        AssetDatabase.Refresh();

        int readableUpdatedCount = EnableReadWriteInFolder(targetFolder, setModelReadWrite, setTextureReadWrite);
        AssetDatabase.SaveAssets();
        AssetDatabase.Refresh();

        Debug.Log($"[UnityPackageImporter] Imported {importedAssets.Count} new assets. Moved {movedCount}. Read/write updated: {readableUpdatedCount}.");
        EditorUtility.DisplayDialog(
            "Import complete",
            $"Imported: {importedAssets.Count}\nMoved: {movedCount}\nRead/Write updated: {readableUpdatedCount}\n\nTarget: {targetFolder}",
            "OK");
    }

    private static int EnableReadWriteInFolder(string folder, bool setModels, bool setTextures)
    {
        if (!setModels && !setTextures)
            return 0;

        int updatedCount = 0;
        string[] guids = AssetDatabase.FindAssets(string.Empty, new[] { folder });
        foreach (string guid in guids)
        {
            string path = AssetDatabase.GUIDToAssetPath(guid);
            AssetImporter importer = AssetImporter.GetAtPath(path);
            if (importer == null)
                continue;

            bool changed = false;

            if (setModels && importer is ModelImporter modelImporter && !modelImporter.isReadable)
            {
                modelImporter.isReadable = true;
                changed = true;
            }

            if (setTextures && importer is TextureImporter textureImporter && !textureImporter.isReadable)
            {
                textureImporter.isReadable = true;
                changed = true;
            }

            if (!changed)
                continue;

            importer.SaveAndReimport();
            updatedCount++;
        }

        return updatedCount;
    }

    private static HashSet<string> SnapshotAssetPaths()
    {
        return new HashSet<string>(AssetDatabase.GetAllAssetPaths());
    }

    private static void EnsureFolderPath(string folderPath)
    {
        string normalized = NormalizeAssetPath(folderPath);
        if (string.IsNullOrWhiteSpace(normalized) || normalized == "Assets")
            return;

        string[] parts = normalized.Split('/');
        string current = parts[0];
        for (int i = 1; i < parts.Length; i++)
        {
            string next = $"{current}/{parts[i]}";
            if (!AssetDatabase.IsValidFolder(next))
                AssetDatabase.CreateFolder(current, parts[i]);
            current = next;
        }
    }

    private static string NormalizeAssetPath(string path)
    {
        return string.IsNullOrEmpty(path) ? string.Empty : path.Replace('\\', '/');
    }
}
