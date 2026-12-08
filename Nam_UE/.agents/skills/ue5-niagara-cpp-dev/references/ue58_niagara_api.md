# Verified UE 5.8.4 Niagara & UBT C++ Reference

Extracted directly from `C:\Program Files\Epic Games\UE_5.8` headers.

## 1. TargetRules & Compiler Requirements (`TargetRules.cs` & `Windows_SDK.json`)
- `BuildSettingsVersion.V7` (default for UE 5.8; enables `ReturnTypeWarningLevel = Error`, `DanglingWarningLevel = Error`, `UnreachableCodeWarningLevel = Error`).
- `EngineIncludeOrderVersion.Unreal5_8` (older `Unreal5_5` and below are obsolete/unsupported).
- **Bundled .NET 10**: `UnrealBuildTool.dll` requires .NET 10.0 bundled at `C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\ThirdParty\DotNet\10.0\win-x64`.
- **MSVC Toolchain**: UE 5.8.4 explicitly bans `14.44.0 - 14.44.35210` (VS 2022 17.14.0–17.14.3); requires **MSVC `14.44.35211+`** (VS 2022 **17.14.4+** or VS 2026 `14.50.35723+`).

## 2. Emitter Discovery (`NiagaraEmitterHandle.h` & `NiagaraCommon.h`)
- `enum class ENiagaraEmitterMode : uint8 { Standard, Stateless };`
- `enum class ENiagaraSimTarget : uint8 { CPUSim, GPUComputeSim };`
- `FNiagaraEmitterHandle`:
  - `bool GetIsEnabled() const;`
  - `FName GetName() const;`
  - `ENiagaraEmitterMode GetEmitterMode() const;`
  - `FVersionedNiagaraEmitterData* GetEmitterData() const;` (nullptr for `Stateless`!)
  - `UNiagaraStatelessEmitter* GetStatelessEmitter() const;`
  - `void ForEachEnabledRendererWithIndex(TFunction<void(const UNiagaraRendererProperties*, int32)> Delegate) const;` (safe for both Standard and Stateless)

## 3. SimCache Recording & Readback (`NiagaraSimCache.h`)
- Capture parameters struct: `FNiagaraSimCacheCreateParameters`
  - `AttributeCaptureMode = ENiagaraSimCacheAttributeCaptureMode::All;` (or `RenderingOnly`, `ExplicitAttributes`)
  - `bAllowRebasing` (bitfield), `bAllowDataInterfaceCaching`, `bAllowInterpolation`, `bInterpolateAllTypes`, `bAllowVelocityExtrapolation`, `bAllowSerializeLargeCache`, `bIncludeDebugData`
- Write lifecycle on `UNiagaraSimCache`:
  - `bool BeginWrite(FNiagaraSimCacheCreateParameters InCreateParameters, UNiagaraComponent* NiagaraComponent, FNiagaraSimCacheFeedbackContext& FeedbackContext);`
  - `bool WriteFrame(UNiagaraComponent* NiagaraComponent, FNiagaraSimCacheFeedbackContext& FeedbackContext);`
  - `bool EndWrite(bool bAllowAnalytics = false);`
- Attribute readers on `UNiagaraSimCache` (note parameter order!):
  - `TArray<FName> GetEmitterNames() const;`
  - `void ReadPositionAttribute(TArray<FVector>& OutValues, FName AttributeName = FName("Position"), FName EmitterName = NAME_None, bool bLocalSpaceToWorld = true, int FrameIndex = 0) const;`
  - `void ReadVectorAttribute(TArray<FVector>& OutValues, FName AttributeName, FName EmitterName, int FrameIndex = 0) const;`
  - `void ReadVector2Attribute(TArray<FVector2D>& OutValues, FName AttributeName, FName EmitterName, int FrameIndex = 0) const;`
  - `void ReadColorAttribute(TArray<FLinearColor>& OutValues, FName AttributeName = FName("Color"), FName EmitterName = NAME_None, int FrameIndex = 0) const;`
  - `void ReadFloatAttribute(TArray<float>& OutValues, FName AttributeName, FName EmitterName, int FrameIndex = 0) const;`
