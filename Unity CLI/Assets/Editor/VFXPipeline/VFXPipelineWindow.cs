using System.IO;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Newtonsoft.Json;

namespace VFXPipeline.Editor
{
    /// <summary>
    /// Main Editor Window for the VFX Sampling Pipeline.
    ///
    /// Features:
    ///   - Drag-and-drop single prefab slot
    ///   - Batch mode: select folder of prefabs
    ///   - Sampling settings: count, duration cap, seed
    ///   - Camera/capture settings: resolution, distance, height, auto-frame
    ///   - Action buttons: Sample Single, Capture Frames, Build Full Database
    ///   - Progress bar for batch operations
    ///   - Preview panel shows last result info
    /// </summary>
    public class VFXPipelineWindow : EditorWindow
    {
        // ─── State ─────────────────────────────────────────────

        // Prefab input
        private GameObject _singlePrefab;
        private DefaultAsset _effectsFolder;
        private string _effectsFolderPath = "Assets/VFX Prefabs";

        // Sampling settings
        private SamplingSettings _samplingSettings = new SamplingSettings();

        // Capture settings
        private CaptureSettings _captureSettings = new CaptureSettings();

        // Output paths (relative to project root)
        private string _snapshotsFolder = "VFXData/Snapshots";
        private string _framesFolder = "VFXData/Frames";

        // Last result (preview)
        private SamplingResult _lastResult;
        private string _lastResultJson;

        // Batch processing state
        private bool _isBatchRunning;
        private int _batchTotal;
        private int _batchCurrent;
        private string _batchCurrentName = "";

        // Scroll
        private Vector2 _scrollPos;

        // Foldout states
        private bool _showSamplingSettings = true;
        private bool _showCameraSettings = true;
        private bool _showPreview = true;
        private bool _showOutput = false;

        // ─── Menu ──────────────────────────────────────────────

        [MenuItem("Tools/VFX Pipeline/Pipeline Window", false, 20)]
        public static void ShowWindow()
        {
            var window = GetWindow<VFXPipelineWindow>("VFX Pipeline");
            window.minSize = new Vector2(380, 500);
        }

        // ─── GUI ───────────────────────────────────────────────

        private void OnGUI()
        {
            _scrollPos = EditorGUILayout.BeginScrollView(_scrollPos);

            DrawHeader();
            EditorGUILayout.Space(8);
            DrawPrefabInput();
            EditorGUILayout.Space(4);
            DrawSamplingSettings();
            EditorGUILayout.Space(4);
            DrawCameraSettings();
            EditorGUILayout.Space(4);
            DrawActions();
            EditorGUILayout.Space(4);
            DrawPreview();
            EditorGUILayout.Space(4);
            DrawOutputInfo();

            EditorGUILayout.EndScrollView();
        }

        // ─── Header ───────────────────────────────────────────

        private void DrawHeader()
        {
            EditorGUILayout.Space(4);

            var headerStyle = new GUIStyle(EditorStyles.boldLabel)
            {
                fontSize = 16,
                alignment = TextAnchor.MiddleCenter
            };
            EditorGUILayout.LabelField("⚡ VFX Black Box Pipeline", headerStyle);

            var subtitleStyle = new GUIStyle(EditorStyles.centeredGreyMiniLabel)
            {
                fontSize = 10
            };
            EditorGUILayout.LabelField("Prefab → Simulate → Sample → JSON", subtitleStyle);

            DrawSeparator();
        }

        // ─── Prefab Input Section ──────────────────────────────

        private void DrawPrefabInput()
        {
            EditorGUILayout.LabelField("Prefab Input", EditorStyles.boldLabel);

            // Single prefab slot
            EditorGUILayout.BeginHorizontal();
            EditorGUILayout.PrefixLabel("Single Prefab");
            _singlePrefab = (GameObject)EditorGUILayout.ObjectField(
                _singlePrefab, typeof(GameObject), false);
            EditorGUILayout.EndHorizontal();

            // Show info about the dragged prefab
            if (_singlePrefab != null)
            {
                var systems = _singlePrefab.GetComponentsInChildren<ParticleSystem>(true);
                int count = systems != null ? systems.Length : 0;

                EditorGUI.indentLevel++;
                EditorGUILayout.LabelField($"  Name: {_singlePrefab.name}");
                EditorGUILayout.LabelField($"  ParticleSystems: {count}");

                if (count == 0)
                {
                    EditorGUILayout.HelpBox(
                        "This prefab has no ParticleSystem components. " +
                        "It may use VFX Graph (Visual Effect) which requires different handling.",
                        MessageType.Warning);
                }
                EditorGUI.indentLevel--;
            }

            EditorGUILayout.Space(4);

            // Batch folder
            EditorGUILayout.BeginHorizontal();
            EditorGUILayout.PrefixLabel("Effects Folder");
            _effectsFolder = (DefaultAsset)EditorGUILayout.ObjectField(
                _effectsFolder, typeof(DefaultAsset), false);
            EditorGUILayout.EndHorizontal();

            if (_effectsFolder != null)
            {
                _effectsFolderPath = AssetDatabase.GetAssetPath(_effectsFolder);
            }

            // Show prefab count in folder
            if (!string.IsNullOrEmpty(_effectsFolderPath) && AssetDatabase.IsValidFolder(_effectsFolderPath))
            {
                var prefabGUIDs = AssetDatabase.FindAssets("t:Prefab", new[] { _effectsFolderPath });
                EditorGUI.indentLevel++;
                EditorGUILayout.LabelField($"  Found: {prefabGUIDs.Length} prefabs in folder");
                EditorGUI.indentLevel--;
            }
        }

        // ─── Sampling Settings ─────────────────────────────────

        private void DrawSamplingSettings()
        {
            _showSamplingSettings = EditorGUILayout.Foldout(_showSamplingSettings,
                "Sampling Settings", true, EditorStyles.foldoutHeader);

            if (!_showSamplingSettings) return;

            EditorGUI.indentLevel++;

            _samplingSettings.sampleCount = EditorGUILayout.IntSlider(
                "Sample Count", _samplingSettings.sampleCount, 4, 30);

            _samplingSettings.maxDuration = EditorGUILayout.Slider(
                "Max Duration (s)", _samplingSettings.maxDuration, 1f, 15f);

            _samplingSettings.randomSeed = EditorGUILayout.IntField(
                "Random Seed", _samplingSettings.randomSeed);

            EditorGUI.indentLevel--;
        }

        // ─── Camera Settings ───────────────────────────────────

        private void DrawCameraSettings()
        {
            _showCameraSettings = EditorGUILayout.Foldout(_showCameraSettings,
                "Camera / Capture Settings", true, EditorStyles.foldoutHeader);

            if (!_showCameraSettings) return;

            EditorGUI.indentLevel++;

            _captureSettings.resolution = EditorGUILayout.IntPopup(
                "Resolution",
                _captureSettings.resolution,
                new[] { "256", "512", "1024" },
                new[] { 256, 512, 1024 });

            _captureSettings.viewCount = EditorGUILayout.IntSlider(
                "View Count", _captureSettings.viewCount, 1, 16);

            _captureSettings.cameraDistance = EditorGUILayout.Slider(
                "Camera Distance", _captureSettings.cameraDistance, 1f, 20f);

            _captureSettings.cameraHeight = EditorGUILayout.Slider(
                "Camera Height", _captureSettings.cameraHeight, 0f, 10f);

            _captureSettings.autoFrame = EditorGUILayout.Toggle(
                "Auto-Frame Effect", _captureSettings.autoFrame);

            _captureSettings.backgroundColor = EditorGUILayout.ColorField(
                "Background Color", _captureSettings.backgroundColor);

            EditorGUI.indentLevel--;
        }

        // ─── Action Buttons ────────────────────────────────────

        private void DrawActions()
        {
            EditorGUILayout.LabelField("Actions", EditorStyles.boldLabel);

            // Disable during batch processing
            EditorGUI.BeginDisabledGroup(_isBatchRunning);

            EditorGUILayout.BeginHorizontal();

            // ── Sample Single ──
            EditorGUI.BeginDisabledGroup(_singlePrefab == null);
            if (GUILayout.Button("▶  Sample Single", GUILayout.Height(30)))
            {
                SampleSinglePrefab();
            }
            EditorGUI.EndDisabledGroup();

            // ── Capture Frames ──
            EditorGUI.BeginDisabledGroup(_singlePrefab == null);
            if (GUILayout.Button("📷  Capture Frames", GUILayout.Height(30)))
            {
                CaptureSinglePrefab();
            }
            EditorGUI.EndDisabledGroup();

            EditorGUILayout.EndHorizontal();

            EditorGUILayout.Space(4);

            // ── Build Full Database ──
            bool hasFolderOrPrefab = !string.IsNullOrEmpty(_effectsFolderPath);
            EditorGUI.BeginDisabledGroup(!hasFolderOrPrefab);
            if (GUILayout.Button("⚙  Build Full Database (Batch)", GUILayout.Height(30)))
            {
                BatchSampleAll();
            }
            EditorGUI.EndDisabledGroup();

            EditorGUI.EndDisabledGroup(); // end batch disabled group

            // ── Progress bar ──
            if (_isBatchRunning)
            {
                EditorGUILayout.Space(4);
                float progress = _batchTotal > 0 ? (float)_batchCurrent / _batchTotal : 0f;
                EditorGUI.ProgressBar(
                    EditorGUILayout.GetControlRect(false, 20),
                    progress,
                    $"{_batchCurrentName}  ({_batchCurrent} / {_batchTotal})");

                if (GUILayout.Button("Cancel"))
                {
                    _isBatchRunning = false;
                }
            }
        }

        // ─── Preview Panel ─────────────────────────────────────

        private void DrawPreview()
        {
            _showPreview = EditorGUILayout.Foldout(_showPreview,
                "Last Result Preview", true, EditorStyles.foldoutHeader);

            if (!_showPreview || _lastResult == null) return;

            EditorGUI.indentLevel++;

            var r = _lastResult;
            EditorGUILayout.LabelField("Prefab", r.prefabName);
            EditorGUILayout.LabelField("Path", r.prefabPath);
            EditorGUILayout.LabelField("Duration", $"{r.duration:F2}s");
            EditorGUILayout.LabelField("ParticleSystems", r.particleSystemCount.ToString());
            EditorGUILayout.LabelField("Snapshots", r.snapshotCount.ToString());
            EditorGUILayout.LabelField("Avg Particles", $"{r.averageParticleCount:F0}");
            EditorGUILayout.LabelField("Progressive Mode", r.usedProgressiveMode ? "Yes (sub-emitters)" : "No");

            // Per-snapshot particle counts
            EditorGUILayout.Space(2);
            EditorGUILayout.LabelField("Per-Snapshot Counts:", EditorStyles.miniLabel);
            string counts = string.Join(", ",
                r.snapshots.Select(s => s.particleCount.ToString()));
            EditorGUILayout.LabelField($"  [{counts}]", EditorStyles.miniLabel);

            EditorGUI.indentLevel--;
        }

        // ─── Output Info ───────────────────────────────────────

        private void DrawOutputInfo()
        {
            _showOutput = EditorGUILayout.Foldout(_showOutput,
                "Output Paths", true, EditorStyles.foldoutHeader);

            if (!_showOutput) return;

            EditorGUI.indentLevel++;

            EditorGUILayout.LabelField("Snapshots", GetFullPath(_snapshotsFolder));
            EditorGUILayout.LabelField("Frames", GetFullPath(_framesFolder));

            EditorGUILayout.Space(2);
            if (GUILayout.Button("Open Snapshots Folder"))
            {
                OpenFolder(_snapshotsFolder);
            }
            if (GUILayout.Button("Open Frames Folder"))
            {
                OpenFolder(_framesFolder);
            }

            EditorGUI.indentLevel--;
        }

        // ─── Actions Implementation ────────────────────────────

        private void SampleSinglePrefab()
        {
            if (_singlePrefab == null) return;

            Debug.Log($"[VFXPipeline] Sampling '{_singlePrefab.name}'...");

            var result = VFXBlackBoxSampler.Sample(_singlePrefab, _samplingSettings);
            if (result == null)
            {
                EditorUtility.DisplayDialog("Sampling Failed",
                    $"Could not sample '{_singlePrefab.name}'.\nCheck Console for details.",
                    "OK");
                return;
            }

            // Save JSON
            string outputDir = GetFullPath(_snapshotsFolder);
            Directory.CreateDirectory(outputDir);
            string jsonPath = Path.Combine(outputDir, $"{result.prefabName}.json");

            var jsonSettings = new JsonSerializerSettings
            {
                Formatting = Formatting.Indented,
                NullValueHandling = NullValueHandling.Ignore
            };
            string json = JsonConvert.SerializeObject(result, jsonSettings);
            File.WriteAllText(jsonPath, json);

            _lastResult = result;
            _lastResultJson = json;

            Debug.Log($"[VFXPipeline] ✅ Saved → {jsonPath} ({new FileInfo(jsonPath).Length / 1024}KB)");

            // Force repaint to update preview
            Repaint();
        }

        private void CaptureSinglePrefab()
        {
            if (_singlePrefab == null) return;

            Debug.Log($"[VFXPipeline] Capturing frames for '{_singlePrefab.name}'...");

            string outputDir = Path.Combine(
                GetFullPath(_framesFolder),
                _singlePrefab.name);

            var paths = FrameCapturer.CaptureFrames(
                _singlePrefab,
                _samplingSettings,
                _captureSettings,
                outputDir);

            if (paths == null)
            {
                EditorUtility.DisplayDialog("Capture Failed",
                    $"Could not capture frames for '{_singlePrefab.name}'.\nCheck Console for details.",
                    "OK");
                return;
            }

            Debug.Log($"[VFXPipeline] ✅ Captured {paths.Length} frames → {outputDir}");
        }

        private void BatchSampleAll()
        {
            if (string.IsNullOrEmpty(_effectsFolderPath))
            {
                EditorUtility.DisplayDialog("No Folder",
                    "Please set the Effects Folder first.", "OK");
                return;
            }

            // Find all prefabs in folder
            var prefabGUIDs = AssetDatabase.FindAssets("t:Prefab", new[] { _effectsFolderPath });
            if (prefabGUIDs.Length == 0)
            {
                EditorUtility.DisplayDialog("No Prefabs",
                    $"No prefabs found in '{_effectsFolderPath}'.", "OK");
                return;
            }

            // Confirm
            if (!EditorUtility.DisplayDialog("Build Database",
                $"Sample {prefabGUIDs.Length} prefabs from:\n{_effectsFolderPath}\n\n" +
                $"Settings: {_samplingSettings.sampleCount} samples, " +
                $"seed={_samplingSettings.randomSeed}, max {_samplingSettings.maxDuration}s\n\n" +
                "Continue?", "Build", "Cancel"))
            {
                return;
            }

            string outputDir = GetFullPath(_snapshotsFolder);
            Directory.CreateDirectory(outputDir);

            // Load progress file for resume support
            string progressPath = Path.Combine(outputDir, "progress.txt");
            var processed = new HashSet<string>();
            if (File.Exists(progressPath))
            {
                processed = new HashSet<string>(File.ReadAllLines(progressPath));
            }

            _isBatchRunning = true;
            _batchTotal = prefabGUIDs.Length;
            _batchCurrent = 0;

            var jsonSettings = new JsonSerializerSettings
            {
                Formatting = Formatting.Indented,
                NullValueHandling = NullValueHandling.Ignore
            };

            int skipped = 0, failed = 0, success = 0;

            try
            {
                foreach (var guid in prefabGUIDs)
                {
                    if (!_isBatchRunning) break; // cancelled

                    string assetPath = AssetDatabase.GUIDToAssetPath(guid);
                    var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(assetPath);

                    if (prefab == null)
                    {
                        _batchCurrent++;
                        continue;
                    }

                    _batchCurrentName = prefab.name;
                    _batchCurrent++;

                    // Skip if already processed
                    if (processed.Contains(prefab.name))
                    {
                        skipped++;
                        continue;
                    }

                    // Update progress bar (force repaint)
                    if (EditorUtility.DisplayCancelableProgressBar(
                        "Building VFX Database",
                        $"Sampling: {prefab.name} ({_batchCurrent}/{_batchTotal})",
                        (float)_batchCurrent / _batchTotal))
                    {
                        break; // user cancelled via progress bar
                    }

                    // Sample
                    var result = VFXBlackBoxSampler.Sample(prefab, _samplingSettings);

                    if (result == null)
                    {
                        Debug.LogWarning($"[VFXPipeline] Skipped '{prefab.name}' (no ParticleSystems or error)");
                        failed++;
                        continue;
                    }

                    // Save individual JSON
                    string jsonPath = Path.Combine(outputDir, $"{result.prefabName}.json");
                    string json = JsonConvert.SerializeObject(result, jsonSettings);
                    File.WriteAllText(jsonPath, json);

                    // Also capture frames
                    string frameDir = Path.Combine(GetFullPath(_framesFolder), prefab.name);
                    FrameCapturer.CaptureFrames(prefab, _samplingSettings, _captureSettings, frameDir);

                    // Mark as processed
                    processed.Add(prefab.name);
                    File.AppendAllText(progressPath, prefab.name + "\n");

                    success++;
                    _lastResult = result;
                }
            }
            finally
            {
                _isBatchRunning = false;
                EditorUtility.ClearProgressBar();
            }

            Debug.Log($"[VFXPipeline] ✅ Batch complete: {success} sampled, {skipped} skipped, {failed} failed");
            EditorUtility.DisplayDialog("Batch Complete",
                $"Results:\n  Sampled: {success}\n  Skipped (already done): {skipped}\n  Failed: {failed}",
                "OK");

            Repaint();
        }

        // ─── Utilities ─────────────────────────────────────────

        private static string GetFullPath(string relativePath)
        {
            return Path.GetFullPath(Path.Combine(Application.dataPath, "..", relativePath));
        }

        private static void OpenFolder(string relativePath)
        {
            string fullPath = GetFullPath(relativePath);
            if (Directory.Exists(fullPath))
            {
                EditorUtility.RevealInFinder(fullPath);
            }
            else
            {
                EditorUtility.DisplayDialog("Folder Not Found",
                    $"The folder does not exist yet:\n{fullPath}\n\nRun a sample first to create it.",
                    "OK");
            }
        }

        private static void DrawSeparator()
        {
            EditorGUILayout.Space(2);
            var rect = EditorGUILayout.GetControlRect(false, 1);
            EditorGUI.DrawRect(rect, new Color(0.5f, 0.5f, 0.5f, 0.3f));
            EditorGUILayout.Space(2);
        }
    }
}
