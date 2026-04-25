using UnityEngine;
using UnityEngine.UI;
using UnityEngine.VFX;
using TMPro;

/// <summary>
/// Drives the Effect Playback Controls bar.
///
/// Play/Pause button:
///   - When an effect is playing (time advancing), the button shows "Pause".
///     Pressing it freezes the effect at the current moment.
///   - When paused, the button shows "Play". Pressing it resumes playback.
///
/// Restart button:
///   - Stops the effect, clears particles, and replays from the beginning.
///
/// Stop button:
///   - Resets the effect back to time 0 and freezes it there.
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

    [Header("Play Button Label")]
    [Tooltip("The TMP_Text child of the Play button — its text swaps between ▶ and ❚❚.")]
    [SerializeField] private TMP_Text playButtonLabel;

    [Header("Stat Value Labels")]
    [SerializeField] private TMP_Text speedValueText;
    [SerializeField] private TMP_Text timeValueText;
    [SerializeField] private TMP_Text particlesValueText;

    // Cached components from the currently selected object
    private ParticleSystem cachedPS;
    private VisualEffect   cachedVFX;
    private Transform      cachedTarget;

    // Playback state
    private bool isPlaying;

    // We store the original simulation speed / play-rate so we can restore it
    // after un-pausing.
    private float savedPSSpeed  = 1f;
    private float savedVFXRate  = 1f;

    // -------------------------------------------------------------------------

    void Start()
    {
        // Wire buttons in code so the Inspector fields are all that's needed.
        if (playButton   != null) playButton.onClick.AddListener(OnPlayPauseClicked);
        if (restartButton != null) restartButton.onClick.AddListener(OnRestartClicked);
        if (stopButton   != null) stopButton.onClick.AddListener(OnStopClicked);

        SetStatsEmpty();
        SetButtonsInteractable(false);
        UpdatePlayButtonLabel();
    }

    void Update()
    {
        Transform selected = hierarchyPanel != null ? hierarchyPanel.GetSelected() : null;

        // Re-cache components when selection changes.
        if (selected != cachedTarget)
        {
            // Restore speed on the previous target before switching away.
            RestoreSpeed();

            cachedTarget = selected;
            cachedPS  = selected != null ? selected.GetComponentInChildren<ParticleSystem>(true) : null;
            cachedVFX = selected != null ? selected.GetComponentInChildren<VisualEffect>(true)   : null;

            // Default new selection to "playing" since effects auto-play on spawn.
            if (cachedPS != null || cachedVFX != null)
            {
                isPlaying = true;
                savedPSSpeed  = cachedPS  != null ? cachedPS.main.simulationSpeed : 1f;
                savedVFXRate  = cachedVFX != null ? cachedVFX.playRate            : 1f;
            }
            else
            {
                isPlaying = false;
            }

            UpdatePlayButtonLabel();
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

    void OnPlayPauseClicked()
    {
        if (isPlaying)
        {
            // --- PAUSE: freeze the effect at its current moment ---
            PauseEffects();
            isPlaying = false;
        }
        else
        {
            // --- PLAY / RESUME ---
            ResumeEffects();
            isPlaying = true;
        }

        UpdatePlayButtonLabel();
    }

    void OnRestartClicked()
    {
        // Clear everything and replay from the beginning.
        if (cachedPS != null)
        {
            var main = cachedPS.main;
            main.simulationSpeed = savedPSSpeed > 0f ? savedPSSpeed : 1f;
            cachedPS.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            cachedPS.Play();
        }

        if (cachedVFX != null)
        {
            cachedVFX.playRate = savedVFXRate > 0f ? savedVFXRate : 1f;
            cachedVFX.Stop();
            cachedVFX.Reinit();
            cachedVFX.Play();
        }

        isPlaying = true;
        UpdatePlayButtonLabel();
    }

    void OnStopClicked()
    {
        // Reset effects back to time 0 and freeze there.
        if (cachedPS != null)
        {
            cachedPS.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            cachedPS.Simulate(0f, true, true, false); // seek to t=0, frozen
            // Set speed to 0 so the system stays at time 0.
            var main = cachedPS.main;
            main.simulationSpeed = 0f;
        }

        if (cachedVFX != null)
        {
            cachedVFX.Stop();
            cachedVFX.Reinit();    // clear all particles and reset internal time
            cachedVFX.playRate = 0f;
            cachedVFX.Play();      // keep the component "active" but frozen at rate 0
        }

        isPlaying = false;
        UpdatePlayButtonLabel();
    }

    // -------------------------------------------------------------------------
    // Pause / Resume helpers
    // -------------------------------------------------------------------------

    void PauseEffects()
    {
        if (cachedPS != null)
        {
            cachedPS.Pause(true);
        }

        if (cachedVFX != null)
        {
            // VFX Graph has no Pause(). Setting playRate to 0 freezes it in place.
            if (cachedVFX.playRate != 0f)
                savedVFXRate = cachedVFX.playRate;
            cachedVFX.playRate = 0f;
        }
    }

    void ResumeEffects()
    {
        if (cachedPS != null)
        {
            // Restore speed and continue.
            var main = cachedPS.main;
            if (main.simulationSpeed == 0f)
                main.simulationSpeed = savedPSSpeed > 0f ? savedPSSpeed : 1f;
            cachedPS.Play(true);
        }

        if (cachedVFX != null)
        {
            cachedVFX.playRate = savedVFXRate > 0f ? savedVFXRate : 1f;
            // If the VFX was fully stopped (via Stop button), we need to restart.
            if (cachedVFX.aliveParticleCount == 0)
                cachedVFX.Play();
        }
    }

    /// <summary>
    /// Restores the original speed / play-rate on the currently cached effect.
    /// Called before switching to a new selection so we don't leave the old
    /// effect permanently frozen.
    /// </summary>
    void RestoreSpeed()
    {
        if (cachedPS != null)
        {
            var main = cachedPS.main;
            main.simulationSpeed = savedPSSpeed > 0f ? savedPSSpeed : 1f;
        }

        if (cachedVFX != null)
        {
            cachedVFX.playRate = savedVFXRate > 0f ? savedVFXRate : 1f;
        }
    }

    // -------------------------------------------------------------------------
    // Play button label
    // -------------------------------------------------------------------------

    void UpdatePlayButtonLabel()
    {
        if (playButtonLabel == null) return;
        playButtonLabel.text = isPlaying ? "Pause" : "Play";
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
        if (playButton   != null) playButton.interactable   = state;
        if (restartButton != null) restartButton.interactable = state;
        if (stopButton   != null) stopButton.interactable   = state;
    }

    // -------------------------------------------------------------------------
    // Public API — called externally when effects auto-play (e.g. on spawn)
    // -------------------------------------------------------------------------

    /// <summary>
    /// Call this when a new effect is spawned/selected externally so the
    /// controls know the effect is playing and update the button label.
    /// </summary>
    public void NotifyEffectStarted()
    {
        isPlaying = true;
        UpdatePlayButtonLabel();
    }
}
