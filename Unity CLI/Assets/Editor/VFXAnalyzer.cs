using UnityEngine;
using UnityEditor;
using System.Collections.Generic;
using System.IO;
using System.Linq;

public class VFXAnalyzer : EditorWindow
{
    [MenuItem("Tools/VFX/Analyze VFX Prefabs")]
    public static void Analyze()
    {
        string folderPath = "Assets/VFX Prefabs";
        string[] guids = AssetDatabase.FindAssets("t:Prefab", new[] { folderPath });
        
        List<string> brokenPrefabs = new List<string>();
        List<string> missingScriptPrefabs = new List<string>();
        
        Dictionary<string, List<string>> signatureToPaths = new Dictionary<string, List<string>>();
        
        int totalAnalyzed = 0;
        
        EditorUtility.DisplayProgressBar("Analyzing VFX Prefabs", "Starting...", 0f);
        
        try
        {
            for (int i = 0; i < guids.Length; i++)
            {
                string path = AssetDatabase.GUIDToAssetPath(guids[i]);
                GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                
                if (prefab == null) continue;
                
                EditorUtility.DisplayProgressBar("Analyzing VFX Prefabs", $"Analyzing {prefab.name}", (float)i / guids.Length);
                totalAnalyzed++;
                
                Transform[] transforms = prefab.GetComponentsInChildren<Transform>(true);
                
                bool hasMissingScript = false;
                bool hasVisuals = false;
                
                int goCount = transforms.Length;
                int compCount = 0;
                float psHash = 0f;
                
                foreach (Transform t in transforms)
                {
                    Component[] components = t.GetComponents<Component>();
                    compCount += components.Length;
                    
                    foreach (Component c in components)
                    {
                        if (c == null)
                        {
                            hasMissingScript = true;
                        }
                        else
                        {
                            if (c is ParticleSystem || c is Renderer || c.GetType().Name == "VisualEffect")
                            {
                                hasVisuals = true;
                            }
                            
                            if (c is ParticleSystem ps)
                            {
                                psHash += ps.main.maxParticles + ps.main.duration + ps.main.startDelay.constantMax;
                            }
                        }
                    }
                }
                
                if (hasMissingScript)
                {
                    missingScriptPrefabs.Add(path);
                }
                
                if (!hasVisuals)
                {
                    brokenPrefabs.Add(path);
                }
                
                // Signature ignores name, only uses structure and file size
                long fileSize = new System.IO.FileInfo(path).Length;
                string signature = $"{goCount}_{compCount}_{psHash:F2}_{fileSize}";
                
                if (!signatureToPaths.ContainsKey(signature))
                {
                    signatureToPaths[signature] = new List<string>();
                }
                signatureToPaths[signature].Add(path);
            }
        }
        finally
        {
            EditorUtility.ClearProgressBar();
        }
        
        // Find duplicates
        var duplicateGroups = signatureToPaths.Where(kvp => kvp.Value.Count > 1).ToList();
        int totalDuplicates = duplicateGroups.Sum(kvp => kvp.Value.Count - 1);
        
        GenerateReport(totalAnalyzed, missingScriptPrefabs, brokenPrefabs, duplicateGroups, totalDuplicates);
        
        Debug.Log($"[VFX Analyzer] Finished! Analyzed {totalAnalyzed} prefabs. Found {missingScriptPrefabs.Count} with missing scripts, {brokenPrefabs.Count} empty/broken, and {totalDuplicates} duplicates. See Assets/VFX_Analysis_Report.md for details.");
    }
    
    private static void GenerateReport(int total, List<string> missingScripts, List<string> broken, List<KeyValuePair<string, List<string>>> duplicates, int totalDuplicates)
    {
        string reportPath = "Assets/VFX_Analysis_Report.md";
        
        using (StreamWriter writer = new StreamWriter(reportPath))
        {
            writer.WriteLine("# VFX Prefab Analysis Report");
            writer.WriteLine($"**Total Prefabs Analyzed:** {total}  ");
            writer.WriteLine($"**Prefabs with Missing Scripts:** {missingScripts.Count}  ");
            writer.WriteLine($"**Empty/Broken Prefabs (No Visuals):** {broken.Count}  ");
            writer.WriteLine($"**Total Duplicates Found:** {totalDuplicates} (across {duplicates.Count} groups)  ");
            writer.WriteLine();
            
            writer.WriteLine("---");
            writer.WriteLine("## 🚨 Missing Scripts");
            if (missingScripts.Count == 0) writer.WriteLine("No prefabs have missing scripts! 🎉");
            else
            {
                foreach(var p in missingScripts) writer.WriteLine($"- `{p}`");
            }
            writer.WriteLine();
            
            writer.WriteLine("---");
            writer.WriteLine("## 💔 Empty / Broken Prefabs");
            writer.WriteLine("> These prefabs do not contain any Particle Systems, Visual Effects, or Renderers.");
            if (broken.Count == 0) writer.WriteLine("No broken prefabs found! 🎉");
            else
            {
                foreach(var p in broken) writer.WriteLine($"- `{p}`");
            }
            writer.WriteLine();
            
            writer.WriteLine("---");
            writer.WriteLine("## 👯 Duplicates");
            writer.WriteLine("> These groups of prefabs have identical structural signatures (same number of objects, components, and particle attributes), even if their names are different.");
            if (duplicates.Count == 0) writer.WriteLine("No duplicates found! 🎉");
            else
            {
                foreach(var group in duplicates.OrderByDescending(g => g.Value.Count))
                {
                    writer.WriteLine($"### Duplicate Group (Signature: {group.Key}) - {group.Value.Count} copies");
                    foreach(var p in group.Value)
                    {
                        writer.WriteLine($"- `{p}`");
                    }
                    writer.WriteLine();
                }
            }
        }
        
        AssetDatabase.Refresh();
        
        // Ping the report in the editor
        Object reportAsset = AssetDatabase.LoadAssetAtPath<Object>(reportPath);
        if (reportAsset != null)
        {
            EditorGUIUtility.PingObject(reportAsset);
        }
    }

    [MenuItem("Tools/VFX/Clean Missing Scripts")]
    public static void CleanMissingScripts()
    {
        string folderPath = "Assets/VFX Prefabs";
        string[] guids = AssetDatabase.FindAssets("t:Prefab", new[] { folderPath });
        
        int totalPrefabsCleaned = 0;
        int totalScriptsRemoved = 0;
        
        EditorUtility.DisplayProgressBar("Cleaning Prefabs", "Starting...", 0f);
        
        try
        {
            for (int i = 0; i < guids.Length; i++)
            {
                string path = AssetDatabase.GUIDToAssetPath(guids[i]);
                GameObject prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                
                if (prefab == null) continue;
                
                EditorUtility.DisplayProgressBar("Cleaning Prefabs", $"Checking {prefab.name}", (float)i / guids.Length);
                
                int removedFromThisPrefab = 0;
                Transform[] transforms = prefab.GetComponentsInChildren<Transform>(true);
                
                foreach (Transform t in transforms)
                {
                    // This Unity API removes the missing scripts on the given GameObject
                    removedFromThisPrefab += GameObjectUtility.RemoveMonoBehavioursWithMissingScript(t.gameObject);
                }
                
                if (removedFromThisPrefab > 0)
                {
                    totalScriptsRemoved += removedFromThisPrefab;
                    totalPrefabsCleaned++;
                    
                    // Mark the prefab as changed so it gets saved
                    EditorUtility.SetDirty(prefab);
                }
            }
        }
        finally
        {
            EditorUtility.ClearProgressBar();
            
            // Save all the modified prefabs to disk
            AssetDatabase.SaveAssets();
        }
        
        Debug.Log($"[VFX Analyzer] Finished! Cleaned {totalPrefabsCleaned} prefabs and removed {totalScriptsRemoved} missing script components in total.");
    }
}
