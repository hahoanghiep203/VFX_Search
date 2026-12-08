using UnityEngine;
using UnityEngine.UI;
using TMPro;
using System.Collections;
using System.Collections.Generic;
using System.Text;
using UnityEngine.Networking;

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
    [System.Serializable]
    private class SearchRequestPayload
    {
        public string query;
        public float w_s;
        public float w_k;
        public int top_k;
        public string k_mode;
    }

    [System.Serializable]
    private class SearchResultPayload
    {
        public string id;
        public string prefabPath;
        public float distance;
    }

    [System.Serializable]
    private class SearchResponsePayload
    {
        public List<SearchResultPayload> results;
    }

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

    [Header("Backend")]
    [SerializeField] private string backendSearchUrl = "http://127.0.0.1:8008/search";
    [SerializeField] private int requestTimeoutSeconds = 120; // 0 = no timeout
    [SerializeField] private int resultCount = 5;
    [SerializeField] private bool autoSearchOnWeightChange = true;
    [SerializeField] private float autoSearchDebounceSeconds = 0.35f;

    // Computed weights (S + K = 1)
    public float SWeight => skWeightSlider != null ? 1f - skWeightSlider.value : 0.5f;
    public float KWeight => skWeightSlider != null ? skWeightSlider.value : 0.5f;
    public string SearchQuery => searchInput != null ? searchInput.text : "";
    public int KModeIndex => kModeDropdown != null ? kModeDropdown.value : 0;

    private Coroutine activeSearchRoutine;
    private Coroutine pendingDebounceRoutine;
    private UnityWebRequest activeRequest;
    private string lastQuery = "";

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
        if (sValueText != null) sValueText.text = s.ToString("F2");
        if (kValueText != null) kValueText.text = k.ToString("F2");

        Debug.Log($"[VFXSearch] Weights — S: {s:F2}, K: {k:F2}");

        if (autoSearchOnWeightChange && !string.IsNullOrWhiteSpace(lastQuery))
            QueueDebouncedSearch(lastQuery);
    }

    void OnSearchSubmit(string query)
    {
        if (string.IsNullOrWhiteSpace(query))
        {
            CancelSearch();
            lastQuery = "";
            libraryPanel?.ClearVisibleCards();
            return;
        }

        lastQuery = query.Trim();
        StartSearch(lastQuery);
    }

    void OnKModeChanged(int index)
    {
        string mode = GetKModeLabel();
        Debug.Log($"[VFXSearch] K Mode: {mode}");

        if (!string.IsNullOrWhiteSpace(lastQuery))
            QueueDebouncedSearch(lastQuery);
    }

    void QueueDebouncedSearch(string query)
    {
        if (string.IsNullOrWhiteSpace(query))
            return;

        if (pendingDebounceRoutine != null)
            StopCoroutine(pendingDebounceRoutine);

        pendingDebounceRoutine = StartCoroutine(DebouncedSearchRoutine(query));
    }

    IEnumerator DebouncedSearchRoutine(string query)
    {
        float delay = Mathf.Max(0f, autoSearchDebounceSeconds);
        if (delay > 0f)
            yield return new WaitForSecondsRealtime(delay);

        pendingDebounceRoutine = null;
        StartSearch(query);
    }

    void StartSearch(string query)
    {
        if (string.IsNullOrWhiteSpace(query))
            return;

        CancelSearch();
        libraryPanel?.ClearVisibleCards();
        activeSearchRoutine = StartCoroutine(SearchRoutine(query));
    }

    void OnDisable()
    {
        CancelSearch();
    }

    void CancelSearch()
    {
        if (activeRequest != null)
            activeRequest.Abort();
        if (pendingDebounceRoutine != null)
        {
            StopCoroutine(pendingDebounceRoutine);
            pendingDebounceRoutine = null;
        }

        if (activeSearchRoutine != null)
        {
            StopCoroutine(activeSearchRoutine);
            activeSearchRoutine = null;
        }

        if (activeRequest != null)
        {
            activeRequest.Dispose();
            activeRequest = null;
        }
    }

    IEnumerator SearchRoutine(string query)
    {
        if (string.IsNullOrWhiteSpace(backendSearchUrl))
        {
            Debug.LogError("[VFXSearch] backendSearchUrl is empty.");
            yield break;
        }

        var payload = new SearchRequestPayload
        {
            query = query,
            w_s = SWeight,
            w_k = KWeight,
            top_k = Mathf.Max(1, resultCount),
            k_mode = GetKModeLabel()
        };

        string bodyJson = JsonUtility.ToJson(payload);
        using (var request = new UnityWebRequest(backendSearchUrl, UnityWebRequest.kHttpVerbPOST))
        {
            activeRequest = request;
            request.uploadHandler = new UploadHandlerRaw(Encoding.UTF8.GetBytes(bodyJson));
            request.downloadHandler = new DownloadHandlerBuffer();
            request.timeout = Mathf.Max(0, requestTimeoutSeconds);
            request.SetRequestHeader("Content-Type", "application/json");

            yield return request.SendWebRequest();
            activeRequest = null;

            if (request.result != UnityWebRequest.Result.Success)
            {
                if (!string.IsNullOrEmpty(request.error) &&
                    request.error.IndexOf("timeout", System.StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    Debug.LogError(
                        $"[VFXSearch] Search request timed out after {request.timeout}s. " +
                        "Increase requestTimeoutSeconds or set it to 0 for no timeout."
                    );
                }
                else
                {
                    Debug.LogError($"[VFXSearch] Search request failed: {request.error}");
                }
                activeSearchRoutine = null;
                yield break;
            }

            var response = JsonUtility.FromJson<SearchResponsePayload>(request.downloadHandler.text);

            if (response == null || response.results == null || response.results.Count == 0)
            {
                Debug.LogWarning("[VFXSearch] No results returned.");
                libraryPanel?.ClearVisibleCards();
                activeSearchRoutine = null;
                yield break;
            }

            var topResultIds = new List<string>(response.results.Count);
            foreach (var result in response.results)
            {
                string assetKey = !string.IsNullOrWhiteSpace(result.prefabPath) ? result.prefabPath : result.id;
                if (!string.IsNullOrWhiteSpace(assetKey))
                    topResultIds.Add(assetKey.Trim());
            }

            libraryPanel?.ShowOnlyPrefabs(topResultIds);
            Debug.Log($"[VFXSearch] Search query: {query} | Showing {topResultIds.Count} results.");
        }

        activeSearchRoutine = null;
    }

    string GetKModeLabel()
    {
        if (kModeDropdown == null || kModeDropdown.options == null || kModeDropdown.options.Count == 0)
            return "All";

        int safeIndex = Mathf.Clamp(kModeDropdown.value, 0, kModeDropdown.options.Count - 1);
        return kModeDropdown.options[safeIndex].text;
    }
}
