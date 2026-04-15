using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.VFX;

public class Vfxgraphcontroller : MonoBehaviour
{
    void Start()
    {
        PlayAllVFX();
    }

    public void PlayAllVFX()
    {
        // Find all VisualEffect components in this GameObject and all its children
        VisualEffect[] vfxGraphs = GetComponentsInChildren<VisualEffect>(true);

        foreach (var vfx in vfxGraphs)
        {
            if (vfx != null)
            {
                vfx.gameObject.SetActive(true);
                vfx.Play();
                Debug.Log($"[Vfxgraphcontroller] Playing VFX Graph on: {vfx.gameObject.name}");
            }
        }
    }

    public void StopAllVFX()
    {
        // Find all VisualEffect components in this GameObject and all its children
        VisualEffect[] vfxGraphs = GetComponentsInChildren<VisualEffect>(true);

        foreach (var vfx in vfxGraphs)
        {
            if (vfx != null)
            {
                vfx.Stop();
                Debug.Log($"[Vfxgraphcontroller] Stopping VFX Graph on: {vfx.gameObject.name}");
            }
        }
    }

    // Update is called once per frame
    void Update()
    {
        
    }
}
