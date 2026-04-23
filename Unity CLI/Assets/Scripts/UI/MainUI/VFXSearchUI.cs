using UnityEngine;
using UnityEngine.UI;
using TMPro;

/// <summary>
/// Simple controller for the manually-built VFX Search UI.
/// Holds references to UI elements and handles events (slider changes, search input, etc.)
/// 
/// Setup:
/// 1. Attach to your Canvas or any UI object
/// 2. Drag the UI elements into the Inspector fields
/// </summary>
public class VFXSearchUI : MonoBehaviour
{
    [Header("Search Controls")]
    [SerializeField] private TMP_InputField searchInput;
    [SerializeField] private Slider skWeightSlider; // 0 = all S, 1 = all K
    [SerializeField] private TMP_Dropdown kModeDropdown;

    [Header("Weight Display (optional)")]
    [SerializeField] private TextMeshProUGUI sValueText;
    [SerializeField] private TextMeshProUGUI kValueText;

    [Header("Panels")]
    [SerializeField] private HierarchyPanel hierarchyPanel;
    [SerializeField] private VFXLibraryPanel libraryPanel;

    // Computed weights (S + K = 1)
    public float SWeight => skWeightSlider != null ? 1f - skWeightSlider.value : 0.5f;
    public float KWeight => skWeightSlider != null ? skWeightSlider.value : 0.5f;
    public string SearchQuery => searchInput != null ? searchInput.text : "";
    public int KModeIndex => kModeDropdown != null ? kModeDropdown.value : 0;

    void Start()
    {
        // Wire up slider event
        if (skWeightSlider != null)
        {
            skWeightSlider.onValueChanged.AddListener(OnWeightChanged);
            OnWeightChanged(skWeightSlider.value); // Initialize display
        }

        // Wire up search event
        if (searchInput != null)
        {
            searchInput.onEndEdit.AddListener(OnSearchSubmit);
        }

        // Wire up dropdown event
        if (kModeDropdown != null)
        {
            kModeDropdown.onValueChanged.AddListener(OnKModeChanged);
        }
    }

    void OnWeightChanged(float value)
    {
        float s = 1f - value;
        float k = value;

        // Update display labels
        if (sValueText != null) sValueText.text = s.ToString("F1");
        if (kValueText != null) kValueText.text = k.ToString("F1");

        Debug.Log($"[VFXSearch] Weights — S: {s:F2}, K: {k:F2}");
    }

    void OnSearchSubmit(string query)
    {
        if (string.IsNullOrWhiteSpace(query)) return;
        Debug.Log($"[VFXSearch] Search query: {query}");
        // TODO: Hook into VFX search pipeline
    }

    void OnKModeChanged(int index)
    {
        string mode = kModeDropdown.options[index].text;
        Debug.Log($"[VFXSearch] K Mode: {mode}");
        // TODO: Hook into VFX search pipeline
    }
}
