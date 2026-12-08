---
name: ue5-niagara-cpp-dev
description: >-
  Develop, debug, and build the Unreal Engine 5.8.4 C++ Host Project (VFXSearchHost) and
  VFXSearch Editor Plugin (UNiagaraSimCache extraction, multi-view capture, Slate UI, and
  Python backend process management). Use when editing C++ files, Build.cs, Target.cs,
  or diagnosing UnrealBuildTool compile errors.
---

# UE 5.8.4 Niagara C++ Plugin Development

Use this skill for all Unreal Engine 5.8.4 C++ implementation and build tasks in `VFXSearchHost/` and `Plugins/VFXSearch/`.

## Key Paths

- Engine root: `C:\Program Files\Epic Games\UE_5.8`
- Build script: [build_ue58.ps1](./scripts/build_ue58.ps1)
- Verified UE 5.8.4 Niagara C++ API reference: [ue58_niagara_api.md](./references/ue58_niagara_api.md)

## Workflow

1. **Verify API signatures before editing**: Check [ue58_niagara_api.md](./references/ue58_niagara_api.md) or search headers directly under `C:\Program Files\Epic Games\UE_5.8\Engine\Plugins\FX\Niagara\Source\` rather than guessing UE4/UE5.3 names.
2. **Maintain strict UE 5.8.4 include order & build rules**:
   - `.Target.cs` must use `BuildSettingsVersion.V7` and `IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_8`.
   - Always include explicit headers (no reliance on transitive includes) and satisfy `ReturnTypeWarningLevel = Error` / `UnreachableCodeWarningLevel = Error`.
3. **Handle all Niagara Emitter Modes uniformly**:
   - Iterate `UNiagaraSystem::GetEmitterHandles()` and skip disabled handles (`!Handle.GetIsEnabled()`).
   - Branch safely on `Handle.GetEmitterMode() == ENiagaraEmitterMode::Stateless` vs `Standard` (`Handle.GetEmitterData()` can be `nullptr` for Stateless).
   - Use `Handle.ForEachEnabledRendererWithIndex(...)` to read Sprite, Ribbon, Mesh, Light, and Decal renderers identically across both modes.
4. **Build and validate**:
   - Run [build_ue58.ps1](./scripts/build_ue58.ps1) to compile `VFXSearchHostEditor Win64 Development`.
   - Pass `-GenerateProjectFiles` if you added or moved `.h`/`.cpp` files and want Visual Studio `.sln` refreshed.
   - Verify exit code `0` and confirm `Plugins/VFXSearch/Binaries/Win64/UnrealEditor-VFXSearchEditor.dll` is updated.
