---
name: niagarak-pipeline-ops
description: >-
  Run, inspect, and debug the end-to-end UE5 Niagara VFX Retrieval pipeline:
  headless VFXCapture commandlet -> NiagaraK v2 JSON + JPG frames -> Gemma 4 VLM &
  Qwen3-Embedding conversion -> SearchBE HTTP server -> automated pipeline tests.
  Use when capturing assets, rebuilding database.niagara.json, or troubleshooting search results.
---

# NiagaraK v2 Pipeline Operations

Use this skill to execute or troubleshoot the offline indexing and online search pipeline in `F:\Docs\VFX_Search_UE5`.

## Pipeline Stages

1. **Capture (`UE 5.8.4` → `VFXData/NiagaraK/`, `VFXData/Frames/`, `VFXData/Previews/`)**:
   - Headless: `UnrealEditor-Cmd.exe VFXSearchHost.uproject -run=VFXCapture -Path=/Game/VFX -unattended -nop4 -nosplash` (add `-Force` to overwrite existing captures).
   - Interactive: Open `Tools -> VFX Search (Niagara)` inside Unreal Editor and click **Capture & Update Index**.
2. **Convert (`SearchBE/convert_be.py` → `VFXData/Database/database.niagara.json`)**:
   - Generates VLM descriptions from contact sheets (`gemma4:12b-it-qat` via Ollama or `gemma-4-31b-it` via Google AI Studio).
   - Normalizes cylindrical velocities (`[v_radial, v_axial, v_angular]`), Scale/AABB expansion fallback, HSVA color trails, count curves, and multi-source tags.
3. **Serve & Reload (`SearchBE/search_server.py`)**:
   - Listens on `http://127.0.0.1:8008` with `/health`, `/k-menu-options`, `/search`, `/infer-k`, `/reload-db`.

## Automation Helper

Run the full automated pipeline or individual stages with [run_pipeline.ps1](./scripts/run_pipeline.ps1):

- Run unit tests only: `.\.agents\skills\niagarak-pipeline-ops\scripts\run_pipeline.ps1 -Step test`
- Run Capture + Convert + Test: `.\.agents\skills\niagarak-pipeline-ops\scripts\run_pipeline.ps1 -Step all`

## Troubleshooting Checklist

- **Empty `count` or zero velocity**: Verify `UNiagaraSimCache` captured emitter names matching `SimCache->GetEmitterNames()`, and confirm `bAllowInterpolation`/`All` attributes are enabled.
- **Mesh shockwave tagged `static`**: Check `aabb` and `avgScale` across consecutive frames in `VFXData/NiagaraK/<Asset>.json`; `convert_be.py` computes radial growth `dr/dt` when particle translational velocity is `< 0.02`.
- **Speed tag overridden to `medium`**: Ensure `_extract_text_tags(..., include_default_speed=False)` is used inside `_infer_k_tags*` so telemetry `meanSpeed` takes priority.
