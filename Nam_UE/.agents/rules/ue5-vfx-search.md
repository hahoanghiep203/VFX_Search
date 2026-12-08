---
trigger: always_on
description: Core architectural rules, UE 5.8.4 paths, and NiagaraK v2 coordinate conventions for F:\Docs\VFX_Search_UE5.
---

# UE5 Niagara VFX Search Project Rules

1. **Primary Workspace**: All active development happens in `F:\Docs\VFX_Search_UE5\`. Never modify the legacy Unity repo (`F:\Docs\Unity projects\VFX_Search\`).
2. **Unreal Engine Version**: Target **Unreal Engine 5.8.4** installed at `C:\Program Files\Epic Games\UE_5.8`.
   - Use `BuildSettingsVersion.V7` and `EngineIncludeOrderVersion.Unreal5_8` in `.Target.cs` files.
   - Support both `ENiagaraEmitterMode::Standard` (`CPUSim` / `GPUComputeSim`) and `ENiagaraEmitterMode::Stateless` when inspecting `FNiagaraEmitterHandle`.
3. **NiagaraK v2 (`2.0-niagara`) Coordinate & Unit Contract**:
   - UE5 world coordinates are **Z-up in centimeters**; exported `NiagaraK` JSON is normalized to **meters (`* 0.01f`) with Z-axial up**.
   - `cylindricalVelocity` in JSON and `trail` in Stage 2 K-descriptors ALWAYS follow `[v_radial, v_axial, v_angular]` in **m/s** so symmetric radial bursts and vortices never cancel out to zero.
4. **Local Python Environment**: Always use `F:\Docs\VFX_Search_UE5\.venv\Scripts\python.exe` for `SearchBE` commands and automated tests.
5. **Skill Usage**: Activate the specialized workspace skills in `.agents/skills/` (`ue5-niagara-cpp-dev`, `niagarak-pipeline-ops`, `vfx-retrieval-benchmark`) whenever modifying C++ plugin code, running capture/convert/serve pipelines, or evaluating retrieval quality.
