using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.UI;
using Object = UnityEngine.Object;

[InitializeOnLoad]
public static class VFXPipelineSmokeProbe
{
    private const string PhaseKey = "VFXPipelineSmokeProbe.Phase";
    private const string DeadlineKey = "VFXPipelineSmokeProbe.Deadline";
    private const string RunKey = "VFXPipelineSmokeProbe.RunDirectory";
    private const string Output = "Logs/VFXPipelineSmoke";
    private const string MainScene = "Assets/Scenes/MainScene.unity";
    private const string SamplingScene = "Assets/Scenes/VFX_Sampling.unity";
    private const string Query = "purple arcane portal";

    static VFXPipelineSmokeProbe()
    {
        EditorApplication.update += Tick;
    }

    [MenuItem("Tools/VFX/Run Pipeline Smoke Test")]
    public static void Run()
    {
        try
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Stop Play Mode before running the smoke test.");
            if (UnityEngine.SceneManagement.SceneManager.GetActiveScene().isDirty)
                throw new InvalidOperationException("Save the active scene before running the smoke test.");
            Directory.CreateDirectory(Output);
            string runDirectory = Path.Combine(Output, DateTime.UtcNow.ToString("yyyyMMdd-HHmmss-fff"));
            SessionState.SetString(RunKey, runDirectory);
            Write("Started Unity pipeline smoke test in " + runDirectory + ".");
            EditorSceneManager.OpenScene(MainScene);
            Advance(1, 50);
            EditorApplication.isPlaying = true;
        }
        catch (Exception ex)
        {
            Finish(ex);
        }
    }

    private static void Tick()
    {
        int phase = SessionState.GetInt(PhaseKey, 0);
        if (phase == 0)
            return;
        try
        {
            if (EditorApplication.timeSinceStartup > double.Parse(SessionState.GetString(DeadlineKey, "0"), System.Globalization.CultureInfo.InvariantCulture))
                throw new TimeoutException("Timed out in phase " + phase + ".");

            if (phase == 1 && EditorApplication.isPlaying && Time.frameCount > 3)
            {
                var search = Require(Object.FindObjectOfType<VFXSearchUI>(), "Search UI");
                Field<Slider>(search, "skWeightSlider").value = 1;
                var input = Field<TMP_InputField>(search, "searchInput");
                input.text = Query;
                input.onEndEdit.Invoke(Query);
                Advance(2, 60);
            }
            else if (phase == 2 && EditorApplication.isPlaying)
            {
                var library = Require(Object.FindObjectOfType<VFXLibraryPanel>(), "Prefab library");
                var cards = Field<List<GameObject>>(library, "createdCards").Where(card => card.activeInHierarchy).ToArray();
                if (cards.Length == 0 || Field<Coroutine>(library, "activeResultRoutine") != null)
                    return;
                if (cards.Any(card => card.GetComponentInChildren<RawImage>().texture == null))
                    throw new InvalidOperationException("One or more result cards have no thumbnail.");
                var prefabKeys = Field<Dictionary<string, GameObject>>(library, "cardByPrefabName");
                string path = prefabKeys.Single(item => item.Value == cards[0]).Key;
                var prefab = Require(AssetDatabase.LoadAssetAtPath<GameObject>(path), "Result prefab at " + path);
                int count = Object.FindObjectsOfType<Transform>().Count(t => t.name == prefab.name);
                cards[0].GetComponent<Button>().onClick.Invoke();
                if (Object.FindObjectsOfType<Transform>().Count(t => t.name == prefab.name) <= count)
                    throw new InvalidOperationException("Result card did not spawn a prefab.");
                Write($"Search success: {cards.Length} rendered cards. Spawned {path}.");
                SessionState.SetString("VFXPipelineSmokeProbe.Prefab", path);
                Advance(3, 30);
                EditorApplication.isPlaying = false;
            }
            else if (phase == 3 && !EditorApplication.isPlayingOrWillChangePlaymode)
            {
                EditorSceneManager.OpenScene(SamplingScene);
                Advance(4, 50);
                EditorApplication.isPlaying = true;
            }
            else if (phase == 4 && EditorApplication.isPlaying && Time.frameCount > 3)
            {
                var manager = Require(Object.FindObjectOfType<VFXSceneManager>(), "Sampling scene manager");
                string path = SessionState.GetString("VFXPipelineSmokeProbe.Prefab", "");
                manager.currentPrefab = Require(AssetDatabase.LoadAssetAtPath<GameObject>(path), "Capture prefab");
                manager.outputRoot = RunDirectory();
                manager.captureDuration = 1;
                manager.captureFrameRate = 4;
                manager.captureSettings.viewCount = 2;
                manager.captureSettings.resolution = 128;
                Application.logMessageReceived += OnCaptureLog;
                manager.LoadPrefab();
                manager.RecordMultiComponentK();
                Advance(5, 35);
            }
            else if (phase == 5 && EditorApplication.isPlaying)
            {
                string captureDir = Path.Combine(RunDirectory(), "MultiK");
                if (!Directory.Exists(captureDir) || Directory.GetFiles(captureDir, "*.json").Length != 1)
                    return;
                var manager = Require(Object.FindObjectOfType<VFXSceneManager>(), "Sampling scene manager");
                manager.CaptureImages();
                Advance(6, 45);
            }
            else if (phase == 7)
            {
                Finish(null);
            }
        }
        catch (Exception ex)
        {
            Finish(ex);
        }
    }

    private static void OnCaptureLog(string message, string stack, LogType type)
    {
        if (SessionState.GetInt(PhaseKey, 0) != 6 || !message.StartsWith("[VFXManager] Images captured to"))
            return;
        var files = Directory.GetFiles(Path.Combine(RunDirectory(), "Frames"), "*.png", SearchOption.AllDirectories);
        if (files.Length != 8)
        {
            Finish(new InvalidOperationException($"Expected 8 rendered frames, found {files.Length}."));
            return;
        }
        Write("Capture success: one MultiK JSON and 8 PNG frames.");
        Advance(7, 15);
    }

    private static T Require<T>(T value, string label) where T : Object
    {
        if (value == null)
            throw new InvalidOperationException("Missing " + label + ".");
        return value;
    }

    private static T Field<T>(object obj, string name) =>
        (T)obj.GetType().GetField(name, BindingFlags.Instance | BindingFlags.NonPublic).GetValue(obj);

    private static string RunDirectory() => SessionState.GetString(RunKey, Output);

    private static void Advance(int phase, int seconds)
    {
        SessionState.SetString(DeadlineKey, (EditorApplication.timeSinceStartup + seconds).ToString(System.Globalization.CultureInfo.InvariantCulture));
        SessionState.SetInt(PhaseKey, phase);
    }

    private static void Write(string text)
    {
        File.AppendAllText(Path.Combine(Output, "result.log"), text + Environment.NewLine);
        Debug.Log("[VFXPipelineSmoke] " + text);
    }

    private static void Finish(Exception error)
    {
        SessionState.EraseInt(PhaseKey);
        Application.logMessageReceived -= OnCaptureLog;
        Directory.CreateDirectory(Output);
        Write(error == null ? "PASS" : "FAIL " + error);
        if (EditorApplication.isPlaying)
            EditorApplication.isPlaying = false;
        if (Application.isBatchMode)
            EditorApplication.Exit(error == null ? 0 : 1);
    }
}
