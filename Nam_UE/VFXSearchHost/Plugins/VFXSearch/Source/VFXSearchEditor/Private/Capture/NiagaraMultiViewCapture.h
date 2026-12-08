#pragma once

#include "CoreMinimal.h"

class UWorld;
class UNiagaraSystem;
class UNiagaraComponent;
class USceneCaptureComponent2D;
class UStaticMeshComponent;
class UMaterialInstanceDynamic;
class FPreviewScene;

/**
 * Isolated multi-view offscreen renderer for UNiagaraSystem assets.
 * Pre-computes max bounds in an isolated FPreviewScene and captures 8 orbit views
 * per timestep as JPG (q85) plus a 4x4 animated preview strip for the Editor UI.
 */
class FNiagaraMultiViewCapture
{
public:
	FNiagaraMultiViewCapture(int32 InResolution = 512, int32 InViewCount = 8, int32 InJpegQuality = 85);
	~FNiagaraMultiViewCapture();

	/** Estimate max world-space bounds (cm) by stepping a solo simulation over Duration. */
	FBox EstimateMaxBounds(UNiagaraSystem* NiagaraSystem, float Duration);

	/** Capture all ViewCount orbit views at StepIndex for the currently active NiagaraComponent. */
	bool CaptureStepViews(
		const FString& FrameOutputDir,
		const FString& AssetName,
		int32 StepIndex,
		const FBox& MaxBoundsCm,
		int32* OutMaxDiffPixels = nullptr,
		float* OutMaxDeltaLuma = nullptr);

	/** Set the render target background clear color (dark vs light studio contrast). */
	void SetBackgroundClearColor(const FLinearColor& NewClearColor);

	/** Read current clear color quantized as sRGB FColor for background pixel comparison. */
	FColor GetBackgroundClearColorQuantized() const;

	/** Build a 4x4 (16-frame) preview strip from view 0 frames for smooth hover playback in UE5 UI. */
	bool BuildPreviewStrip(
		const FString& FrameOutputDir,
		const FString& AssetName,
		int32 TotalSteps,
		const FString& OutStripPath,
		int32 TileSize = 160);

	/** Access the isolated preview world used for deterministic simulation & rendering. */
	UWorld* GetPreviewWorld() const;

	/** Spawn and configure a solo UNiagaraComponent inside the isolated preview world. */
	UNiagaraComponent* SpawnIsolatedNiagara(UNiagaraSystem* NiagaraSystem);

	/** Deterministically advance/seek the solo NiagaraComponent and flush compute/render state. */
	void StepNiagaraToTime(UNiagaraComponent* NiagaraComp, float TargetTimeSeconds, float SeekDelta = 1.0f / 30.0f);

	/** Toggle reference Checkerboard Floor + PBR Sphere stage for Distortion / Surface / Light-only VFX. */
	void SetStageMode(bool bEnableDemoStage);

	/** Destroy the spawned component cleanly between assets. */
	void ClearSpawnedNiagara(UNiagaraComponent* NiagaraComp);

private:
	void EnsurePreviewSceneInitialized();
	bool SaveRenderTargetAsJpeg(const FString& OutFilePath, TArray<FColor>& OutPixels);

	int32 Resolution = 512;
	int32 ViewCount = 8;
	int32 JpegQuality = 85;

	TUniquePtr<FPreviewScene> PreviewScene;
	TObjectPtr<USceneCaptureComponent2D> CaptureComponent = nullptr;
	TObjectPtr<UTextureRenderTarget2D> RenderTarget = nullptr;
	TObjectPtr<UStaticMeshComponent> StageFloorComp = nullptr;
	TObjectPtr<UStaticMeshComponent> BackgroundDomeComp = nullptr;
	TObjectPtr<UMaterialInstanceDynamic> BackgroundDomeMat = nullptr;
};
