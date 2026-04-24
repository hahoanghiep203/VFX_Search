using UnityEngine;
using UnityEngine.UI;
using UnityEngine.VFX;
using TMPro;

/// <summary>
/// Drives the Effect Playback Controls bar.
///
/// Setup:
/// 1. Add this script to the EffectPlaybackControls panel GameObject.
/// 2. Assign all references in the Inspector (see fields below).
/// 3. Wire button OnClick events in Inspector OR leave them — Start() wires them in code.
/// </summary>
public class EffectPlaybackControls : MonoBehaviour
{
    [Header("Scene Reference")]
    [Tooltip("The HierarchyPanel script — used to read the currently selected object.")]
    [SerializeField] private HierarchyPanel hierarchyPanel;

    [Header("Transport Buttons")]
    [SerializeField] private Button playButton;
    [SerializeField] private Button restartButton;
    [SerializeField] private Button stopButton;

    [Header("Stat Value Labels")]
    [SerializeField] private TMP_Text speedValueText;
    [SerializeField] private TMP_Text timeValueText;
    [SerializeField] private TMP_Text particlesValueText;

    // Cached components from the currently selected object
    private ParticleSystem cachedPS;
    private VisualEffect    cachedVFX;
    private Transform       cachedTarget;

    // -------------------------------------------------------------------------

    void Start()
    {
        // Wire buttons in code so the Inspector fields are all that's needed.
        if (playButton    != null) playButton.onClick.AddListener(OnPlayClicked);
        if (restartButton != null) restartButton.onClick.AddListener(OnRestartClicked);
        if (stopButton    != null) stopButton.onClick.AddListener(OnStopClicked);

        SetStatsEmpty();
        SetButtonsInteractable(false);
    }

    void Update()
    {
        Transform selected = hierarchyPanel != null ? hierarchyPanel.GetSelected() : null;

        // Re-cache components when selection changes.
        if (selected != cachedTarget)
        {
            cachedTarget = selected;
            cachedPS  = selected != null ? selected.GetComponentInChildren<ParticleSystem>(true) : null;
            cachedVFX = selected != null ? selected.GetComponentInChildren<VisualEffect>(true)    : null;
        }

        bool hasEffect = cachedPS != null || cachedVFX != null;
        SetButtonsInteractable(hasEffect);

        if (!hasEffect)
        {
            SetStatsEmpty();
            return;
        }

        UpdateStats();
    }

    // -------------------------------------------------------------------------
    // Button handlers
    // -------------------------------------------------------------------------

    void OnPlayClicked()
    {
        if (cachedPS != null)
        {
            cachedPS.Play();
        }

        if (cachedVFX != null)
        {
            cachedVFX.Play();
        }
    }

    void OnRestartClicked()
    {
        if (cachedPS != null)
        {
            cachedPS.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            cachedPS.Play();
        }

        if (cachedVFX != null)
        {
            cachedVFX.Stop();
            cachedVFX.Play();
        }
    }

    void OnStopClicked()
    {
        if (cachedPS != null)
        {
            cachedPS.Stop(true, ParticleSystemStopBehavior.StopEmitting);
        }

        if (cachedVFX != null)
        {
            cachedVFX.Stop();
        }
    }

    // -------------------------------------------------------------------------
    // Stats
    // -------------------------------------------------------------------------

    void UpdateStats()
    {
        // ParticleSystem takes priority when present.
        if (cachedPS != null)
        {
            float speed = cachedPS.main.simulationSpeed;
            float time  = cachedPS.time;
            int   count = cachedPS.particleCount;

            if (speedValueText     != null) speedValueText.text     = speed.ToString("0.0") + "×";
            if (timeValueText      != null) timeValueText.text      = time.ToString("0.00") + " s";
            if (particlesValueText != null) particlesValueText.text = count.ToString();
        }
        else if (cachedVFX != null)
        {
            // VisualEffect does not expose a playback time property.
            if (speedValueText     != null) speedValueText.text     = cachedVFX.playRate.ToString("0.0") + "×";
            if (timeValueText      != null) timeValueText.text      = "--";
            if (particlesValueText != null) particlesValueText.text = cachedVFX.aliveParticleCount.ToString();
        }
    }

    void SetStatsEmpty()
    {
        if (speedValueText     != null) speedValueText.text     = "--";
        if (timeValueText      != null) timeValueText.text      = "--";
        if (particlesValueText != null) particlesValueText.text = "--";
    }

    void SetButtonsInteractable(bool state)
    {
        if (playButton    != null) playButton.interactable    = state;
        if (restartButton != null) restartButton.interactable = state;
        if (stopButton    != null) stopButton.interactable    = state;
    }
}
