#pragma once

#include "CoreMinimal.h"
#include "EditorSubsystem.h"
#include "Containers/Ticker.h"
#include "VFXSearchTypes.h"
#include "VFXBatchCaptureSubsystem.generated.h"

class UNiagaraSystem;
class FNiagaraMultiViewCapture;

DECLARE_MULTICAST_DELEGATE_ThreeParams(FOnVFXCaptureProgress, int32 /*Processed*/, int32 /*Total*/, const FString& /*CurrentAsset*/);
DECLARE_MULTICAST_DELEGATE_ThreeParams(FOnVFXCaptureFinished, bool /*bSuccess*/, int32 /*ProcessedCount*/, const FString& /*Message*/);

/**
 * Editor subsystem orchestrating batch UNiagaraSystem capture & NiagaraK v2 export.
 * Supports non-blocking editor ticker execution as well as synchronous commandlet runs.
 */
UCLASS()
class VFXSEARCHEDITOR_API UVFXBatchCaptureSubsystem : public UEditorSubsystem
{
	GENERATED_BODY()

public:
	UVFXBatchCaptureSubsystem();
	virtual ~UVFXBatchCaptureSubsystem() override;

	virtual void Deinitialize() override;

	/** Discover all UNiagaraSystem asset paths under ContentFolder (e.g. /Game). */
	TArray<FAssetData> DiscoverNiagaraAssets(const FString& ContentFolder) const;

	/** Resolve collision-safe unique CaptureIds across multiple content packs. */
	static TArray<FString> BuildUniqueCaptureIds(const TArray<FAssetData>& Assets);

	/** Start asynchronous batch capture inside the Editor without blocking the UI. */
	bool StartBatchCapture(const FVFXCaptureConfig& Config);

	/** Cancel an in-progress batch capture. */
	void CancelBatchCapture();

	bool IsCaptureRunning() const { return bIsRunning; }

	/** Synchronous capture entry point for headless commandlet execution. */
	int32 RunBatchCaptureSync(const FVFXCaptureConfig& Config);

	FOnVFXCaptureProgress OnCaptureProgress;
	FOnVFXCaptureFinished OnCaptureFinished;

private:
	bool ProcessSingleAsset(
		const FAssetData& AssetData,
		const FString& CaptureId,
		const FVFXCaptureConfig& Config,
		const FString& VFXDataRoot);
	bool HandleTick(float DeltaTime);
	void FinishBatch(bool bSuccess, const FString& Message);

	bool bIsRunning = false;
	bool bCancelRequested = false;
	FVFXCaptureConfig ActiveConfig;
	FString ActiveVFXDataRoot;
	TArray<FAssetData> PendingAssets;
	TArray<FString> PendingCaptureIds;
	int32 CurrentAssetIndex = 0;
	int32 SuccessCount = 0;
	TSharedPtr<FNiagaraMultiViewCapture> CaptureRig;
	FTSTicker::FDelegateHandle TickerHandle;
};
