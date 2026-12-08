#include "VFXBatchCaptureSubsystem.h"

#include "VFXSearchSettings.h"
#include "Extraction/NiagaraTelemetryExtractor.h"
#include "Extraction/VFXAssetExporter.h"
#include "Capture/NiagaraMultiViewCapture.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "NiagaraSystem.h"
#include "NiagaraComponent.h"
#include "NiagaraSimCache.h"
#include "Engine/World.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "HAL/FileManager.h"
#include "RenderingThread.h"

UVFXBatchCaptureSubsystem::UVFXBatchCaptureSubsystem() = default;
UVFXBatchCaptureSubsystem::~UVFXBatchCaptureSubsystem() = default;

void UVFXBatchCaptureSubsystem::Deinitialize()
{
	CancelBatchCapture();
	CaptureRig.Reset();
	Super::Deinitialize();
}

TArray<FAssetData> UVFXBatchCaptureSubsystem::DiscoverNiagaraAssets(const FString& ContentFolder) const
{
	FAssetRegistryModule& AssetRegistryModule = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry"));
	IAssetRegistry& AssetRegistry = AssetRegistryModule.Get();
	AssetRegistry.SearchAllAssets(true);
	if (!ContentFolder.IsEmpty())
	{
		AssetRegistry.ScanPathsSynchronous({ ContentFolder }, true);
	}

	FARFilter Filter;
	Filter.ClassPaths.Add(UNiagaraSystem::StaticClass()->GetClassPathName());
	Filter.bRecursivePaths = true;
	Filter.bRecursiveClasses = true;
	if (!ContentFolder.IsEmpty())
	{
		Filter.PackagePaths.Add(FName(*ContentFolder));
	}

	TArray<FAssetData> Assets;
	AssetRegistry.GetAssets(Filter, Assets);

	const bool bIsBroadScan = ContentFolder.IsEmpty() || ContentFolder.Equals(TEXT("/Game"), ESearchCase::IgnoreCase);
	if (bIsBroadScan)
	{
		Assets.RemoveAll([](const FAssetData& Item)
		{
			const FString Pkg = Item.PackagePath.ToString();
			return Pkg.StartsWith(TEXT("/Game/Developers"))
				|| Pkg.StartsWith(TEXT("/Game/Collections"))
				|| Pkg.Contains(TEXT("/Utilities"))
				|| Pkg.Contains(TEXT("/SpriteGeneration"))
				|| Pkg.Contains(TEXT("/Gallery"));
		});
	}

	// Order /Game/NiagaraExamples first so existing captured IDs always keep clean base names on collision
	Assets.Sort([](const FAssetData& A, const FAssetData& B)
	{
		const bool ABase = A.PackagePath.ToString().StartsWith(TEXT("/Game/NiagaraExamples"));
		const bool BBase = B.PackagePath.ToString().StartsWith(TEXT("/Game/NiagaraExamples"));
		if (ABase != BBase)
		{
			return ABase;
		}
		if (A.AssetName != B.AssetName)
		{
			return A.AssetName.LexicalLess(B.AssetName);
		}
		return A.PackagePath.LexicalLess(B.PackagePath);
	});
	return Assets;
}

TArray<FString> UVFXBatchCaptureSubsystem::BuildUniqueCaptureIds(const TArray<FAssetData>& Assets)
{
	TMap<FString, int32> NameCounts;
	for (const FAssetData& Asset : Assets)
	{
		++NameCounts.FindOrAdd(Asset.AssetName.ToString());
	}

	TSet<FString> UsedIds;
	TArray<FString> CaptureIds;
	CaptureIds.Reserve(Assets.Num());

	for (const FAssetData& Asset : Assets)
	{
		const FString BaseName = Asset.AssetName.ToString();
		FString Candidate = BaseName;

		if (NameCounts.FindRef(BaseName) > 1 && UsedIds.Contains(BaseName))
		{
			TArray<FString> Parts;
			Asset.PackagePath.ToString().ParseIntoArray(Parts, TEXT("/"), true);
			FString PackSlug = (Parts.Num() >= 2 && Parts[0].Equals(TEXT("Game"), ESearchCase::IgnoreCase))
				? Parts[1]
				: TEXT("Pack");
			PackSlug.ReplaceInline(TEXT(" "), TEXT("_"));
			Candidate = FString::Printf(TEXT("%s__%s"), *BaseName, *PackSlug);
		}

		FString FinalId = Candidate;
		int32 Suffix = 2;
		while (UsedIds.Contains(FinalId))
		{
			FinalId = FString::Printf(TEXT("%s_%d"), *Candidate, Suffix++);
		}
		UsedIds.Add(FinalId);
		CaptureIds.Add(FinalId);
	}

	return CaptureIds;
}

bool UVFXBatchCaptureSubsystem::StartBatchCapture(const FVFXCaptureConfig& Config)
{
	if (bIsRunning)
	{
		return false;
	}

	const UVFXSearchSettings* Settings = GetDefault<UVFXSearchSettings>();
	ActiveVFXDataRoot = Settings ? Settings->ResolveVFXDataPath() : FPaths::Combine(FPaths::ProjectDir(), TEXT(".."), TEXT("VFXData"));
	FVFXAssetExporter::SetOutputRoot(ActiveVFXDataRoot);
	ActiveConfig = Config;
	PendingAssets = DiscoverNiagaraAssets(Config.ContentFolder);
	PendingCaptureIds = BuildUniqueCaptureIds(PendingAssets);
	CurrentAssetIndex = 0;
	SuccessCount = 0;
	bCancelRequested = false;

	if (PendingAssets.Num() == 0)
	{
		OnCaptureFinished.Broadcast(false, 0, FString::Printf(TEXT("No UNiagaraSystem assets found in %s"), *Config.ContentFolder));
		return false;
	}

	CaptureRig = MakeShared<FNiagaraMultiViewCapture>(Config.Resolution, Config.ViewCount, Config.JpegQuality);
	bIsRunning = true;

	TickerHandle = FTSTicker::GetCoreTicker().AddTicker(
		FTickerDelegate::CreateUObject(this, &UVFXBatchCaptureSubsystem::HandleTick),
		0.02f);
	return true;
}

void UVFXBatchCaptureSubsystem::CancelBatchCapture()
{
	if (bIsRunning)
	{
		bCancelRequested = true;
	}
}

bool UVFXBatchCaptureSubsystem::HandleTick(float DeltaTime)
{
	if (!bIsRunning)
	{
		return false;
	}

	if (bCancelRequested)
	{
		FinishBatch(false, FString::Printf(TEXT("Capture cancelled after %d/%d assets."), CurrentAssetIndex, PendingAssets.Num()));
		return false;
	}

	if (CurrentAssetIndex >= PendingAssets.Num())
	{
		FinishBatch(true, FString::Printf(TEXT("Captured %d/%d Niagara systems."), SuccessCount, PendingAssets.Num()));
		return false;
	}

	const FAssetData& AssetData = PendingAssets[CurrentAssetIndex];
	const FString CaptureId = PendingCaptureIds.IsValidIndex(CurrentAssetIndex)
		? PendingCaptureIds[CurrentAssetIndex]
		: AssetData.AssetName.ToString();
	OnCaptureProgress.Broadcast(CurrentAssetIndex, PendingAssets.Num(), CaptureId);

	if (ProcessSingleAsset(AssetData, CaptureId, ActiveConfig, ActiveVFXDataRoot))
	{
		++SuccessCount;
	}

	++CurrentAssetIndex;
	OnCaptureProgress.Broadcast(CurrentAssetIndex, PendingAssets.Num(), CaptureId);

	if (CurrentAssetIndex >= PendingAssets.Num())
	{
		FinishBatch(true, FString::Printf(TEXT("Captured %d/%d Niagara systems."), SuccessCount, PendingAssets.Num()));
		return false;
	}

	return true;
}

void UVFXBatchCaptureSubsystem::FinishBatch(bool bSuccess, const FString& Message)
{
	bIsRunning = false;
	bCancelRequested = false;
	if (TickerHandle.IsValid())
	{
		FTSTicker::GetCoreTicker().RemoveTicker(TickerHandle);
		TickerHandle.Reset();
	}
	CaptureRig.Reset();
	OnCaptureFinished.Broadcast(bSuccess, SuccessCount, Message);
}

int32 UVFXBatchCaptureSubsystem::RunBatchCaptureSync(const FVFXCaptureConfig& Config)
{
	const UVFXSearchSettings* Settings = GetDefault<UVFXSearchSettings>();
	const FString VFXDataRoot = Settings ? Settings->ResolveVFXDataPath() : FPaths::Combine(FPaths::ProjectDir(), TEXT(".."), TEXT("VFXData"));
	FVFXAssetExporter::SetOutputRoot(VFXDataRoot);
	const TArray<FAssetData> Assets = DiscoverNiagaraAssets(Config.ContentFolder);
	if (Assets.Num() == 0)
	{
		return 0;
	}
	const TArray<FString> CaptureIds = BuildUniqueCaptureIds(Assets);

	TArray<FAssetData> SelectedAssets = Assets;
	TArray<FString> SelectedIds = CaptureIds;
	if (Config.RandomSampleCount > 0 && Config.RandomSampleCount < Assets.Num())
	{
		TArray<int32> ActiveIndices;
		ActiveIndices.Reserve(Assets.Num());
		for (int32 i = 0; i < Assets.Num(); ++i)
		{
			const FString NKPath = FPaths::Combine(VFXDataRoot, TEXT("NiagaraK"), CaptureIds[i] + TEXT(".json"));
			if (FPaths::FileExists(NKPath))
			{
				ActiveIndices.Add(i);
			}
		}
		if (ActiveIndices.Num() == 0)
		{
			for (int32 i = 0; i < Assets.Num(); ++i) ActiveIndices.Add(i);
		}
		FRandomStream Rng(static_cast<int32>(FDateTime::UtcNow().GetTicks() & 0x7fffffff));
		for (int32 i = ActiveIndices.Num() - 1; i > 0; --i)
		{
			const int32 J = Rng.RandRange(0, i);
			ActiveIndices.Swap(i, J);
		}
		const int32 TakeCount = FMath::Min(Config.RandomSampleCount, ActiveIndices.Num());
		SelectedAssets.Reset();
		SelectedIds.Reset();
		FString PickedList;
		for (int32 i = 0; i < TakeCount; ++i)
		{
			const int32 SrcIdx = ActiveIndices[i];
			SelectedAssets.Add(Assets[SrcIdx]);
			SelectedIds.Add(CaptureIds[SrcIdx]);
			if (i > 0) PickedList += TEXT(", ");
			PickedList += CaptureIds[SrcIdx];
		}
		UE_LOG(LogTemp, Display, TEXT("[VFXSearch] RandomSample=%d picked: %s"), TakeCount, *PickedList);
	}

	CaptureRig = MakeShared<FNiagaraMultiViewCapture>(Config.Resolution, Config.ViewCount, Config.JpegQuality);
	int32 Processed = 0;
	for (int32 Idx = 0; Idx < SelectedAssets.Num(); ++Idx)
	{
		if (ProcessSingleAsset(SelectedAssets[Idx], SelectedIds[Idx], Config, VFXDataRoot))
		{
			++Processed;
		}
	}
	CaptureRig.Reset();
	return Processed;
}

bool UVFXBatchCaptureSubsystem::ProcessSingleAsset(
	const FAssetData& AssetData,
	const FString& CaptureId,
	const FVFXCaptureConfig& Config,
	const FString& VFXDataRoot)
{
	const FString NiagaraKPath = FPaths::Combine(VFXDataRoot, TEXT("NiagaraK"), CaptureId + TEXT(".json"));
	const FString SimCache3DPath = FPaths::Combine(VFXDataRoot, TEXT("SimCache3D"), CaptureId + TEXT(".sim3d.json"));
	const FString FrameDir = FPaths::Combine(VFXDataRoot, TEXT("Frames"), CaptureId);
	const FString PreviewStripAbs = FPaths::Combine(VFXDataRoot, TEXT("Previews"), CaptureId + TEXT("_strip.jpg"));

	const bool bHasBaseArtifacts = FPaths::FileExists(NiagaraKPath) && FPaths::FileExists(PreviewStripAbs);
	const bool bHasSimCache3D = FPaths::FileExists(SimCache3DPath);

	if ((Config.bSimCache3DOnly || Config.bStageOnly) && !bHasBaseArtifacts)
	{
		// Skip cleaned/excluded systems that are not in the active NiagaraK database
		return true;
	}

	if (Config.bUpgradeV2 && bHasSimCache3D && !Config.bStageOnly)
	{
		FString HeaderPrefix;
		if (FFileHelper::LoadFileToString(HeaderPrefix, *SimCache3DPath) && HeaderPrefix.Left(128).Contains(TEXT("2.0-sim3d")))
		{
			return true;
		}
	}
	else if (!Config.bUpgradeV2 && !Config.bStageOnly && Config.bResumeExisting && bHasBaseArtifacts && bHasSimCache3D)
	{
		return true;
	}

	UNiagaraSystem* NiagaraSystem = Cast<UNiagaraSystem>(AssetData.GetAsset());
	if (!NiagaraSystem || !CaptureRig.IsValid())
	{
		return false;
	}

	const bool bNeedsStage = !Config.bDisableStage && FNiagaraTelemetryExtractor::NeedsDemoStage(NiagaraSystem);
	if (Config.bStageOnly && !bNeedsStage)
	{
		return true;
	}

	const bool bRenderViews = Config.bStageOnly || !(Config.bSimCache3DOnly || (Config.bResumeExisting && bHasBaseArtifacts));
	CaptureRig->SetStageMode(bRenderViews && bNeedsStage);
	CaptureRig->SetBackgroundClearColor(FLinearColor(0.008f, 0.010f, 0.018f, 1.0f));

	NiagaraSystem->WaitForCompilationComplete(/*bIncludingGPUShaders=*/true, /*bShowProgress=*/false);

	const float Duration = FMath::Max(0.5f, Config.SimulationDuration);
	const int32 FrameCount = FMath::Max(1, FMath::RoundToInt(Duration * Config.FrameRate));
	const float StepDt = Duration / static_cast<float>(FrameCount);

	// 1. Pre-pass max bounds for stable framing across the whole effect lifetime
	const FBox MaxBoundsCm = CaptureRig->EstimateMaxBounds(NiagaraSystem, Duration);

	// 2. Spawn isolated solo Niagara component in PreviewWorld
	UNiagaraComponent* NiagaraComp = CaptureRig->SpawnIsolatedNiagara(NiagaraSystem);
	if (!NiagaraComp)
	{
		return false;
	}

	// Step once before BeginWrite so SystemSimulation & initial particles are initialized
	constexpr float SeekDelta = 1.0f / 30.0f;
	CaptureRig->StepNiagaraToTime(NiagaraComp, SeekDelta, SeekDelta);

	UNiagaraSimCache* SimCache = NewObject<UNiagaraSimCache>(GetTransientPackage());

	FNiagaraSimCacheCreateParameters CreateParams;
	CreateParams.AttributeCaptureMode = ENiagaraSimCacheAttributeCaptureMode::All;
	CreateParams.bAllowInterpolation = true;
	CreateParams.bAllowRebasing = false;
	CreateParams.bIncludeDebugData = true;

	FNiagaraSimCacheFeedbackContext FeedbackContext;
	const bool bStartedWrite = SimCache->BeginWrite(CreateParams, NiagaraComp, FeedbackContext);

	TArray<float> SampleTimes;
	SampleTimes.Reserve(FrameCount);
	int32 MaxDiffPixelsDark = 0;
	float PeakDeltaLumaDark = 0.0f;

	for (int32 StepIdx = 0; StepIdx < FrameCount; ++StepIdx)
	{
		const float TargetT = FMath::Max(SeekDelta, StepDt * static_cast<float>(StepIdx));
		SampleTimes.Add(StepDt * static_cast<float>(StepIdx));

		if (StepIdx > 0)
		{
			CaptureRig->StepNiagaraToTime(NiagaraComp, TargetT, SeekDelta);
		}

		if (bStartedWrite)
		{
			SimCache->WriteFrame(NiagaraComp, FeedbackContext);
		}
		if (bRenderViews)
		{
			CaptureRig->CaptureStepViews(FrameDir, CaptureId, StepIdx, MaxBoundsCm, &MaxDiffPixelsDark, &PeakDeltaLumaDark);
		}
	}

	if (bStartedWrite)
	{
		SimCache->EndWrite(false);
	}

	CaptureRig->ClearSpawnedNiagara(NiagaraComp);

	FString UsedBackground = TEXT("dark");
	bool bEmptyOnBoth = false;
	if (bRenderViews && (MaxDiffPixelsDark < 250 || PeakDeltaLumaDark < 0.08f))
	{
		// Pass 2: Re-capture on Light Slate background (#B8C2CC) for dark/black/shadow effects
		UsedBackground = TEXT("light");
		CaptureRig->SetBackgroundClearColor(FLinearColor(0.48f, 0.54f, 0.60f, 1.0f));
		UNiagaraComponent* LightComp = CaptureRig->SpawnIsolatedNiagara(NiagaraSystem);
		if (LightComp)
		{
			CaptureRig->StepNiagaraToTime(LightComp, SeekDelta, SeekDelta);
			int32 MaxDiffPixelsLight = 0;
			float PeakDeltaLumaLight = 0.0f;
			for (int32 StepIdx = 0; StepIdx < FrameCount; ++StepIdx)
			{
				const float TargetT = FMath::Max(SeekDelta, StepDt * static_cast<float>(StepIdx));
				if (StepIdx > 0)
				{
					CaptureRig->StepNiagaraToTime(LightComp, TargetT, SeekDelta);
				}
				CaptureRig->CaptureStepViews(FrameDir, CaptureId, StepIdx, MaxBoundsCm, &MaxDiffPixelsLight, &PeakDeltaLumaLight);
			}
			CaptureRig->ClearSpawnedNiagara(LightComp);
			bEmptyOnBoth = (MaxDiffPixelsLight < 60 && MaxDiffPixelsDark < 60);
			UE_LOG(LogTemp, Display, TEXT("[VFXSearch] AutoContrast %s -> LIGHT bg (darkDiff=%d darkDelta=%.3f | lightDiff=%d lightDelta=%.3f emptyBoth=%d)"),
				*CaptureId, MaxDiffPixelsDark, PeakDeltaLumaDark, MaxDiffPixelsLight, PeakDeltaLumaLight, bEmptyOnBoth ? 1 : 0);
		}
		CaptureRig->SetBackgroundClearColor(FLinearColor(0.008f, 0.010f, 0.018f, 1.0f));
	}
	else if (bRenderViews)
	{
		UE_LOG(LogTemp, Display, TEXT("[VFXSearch] AutoContrast %s -> DARK bg (diff=%d peakDelta=%.3f)"),
			*CaptureId, MaxDiffPixelsDark, PeakDeltaLumaDark);
	}

	if (!bStartedWrite || !SimCache->IsCacheValid())
	{
		UE_LOG(LogTemp, Warning, TEXT("[VFXSearch] Skipping output write for %s because SimCache is invalid."), *CaptureId);
		return false;
	}

	// 3. Extract unified CPU+GPU telemetry from SimCache
	const TArray<FVFXExtractedEmitterRecord> EmitterRecords =
		FNiagaraTelemetryExtractor::ExtractFromSimCache(NiagaraSystem, SimCache, SampleTimes);

	const bool bWroteSim3D = FNiagaraTelemetryExtractor::WriteSimCache3DJson(
		SimCache3DPath,
		NiagaraSystem,
		Duration,
		FrameCount,
		EmitterRecords);

	const FString RelFrameDir = FPaths::Combine(TEXT("Frames"), CaptureId);
	const FString RelPreviewStrip = FPaths::Combine(TEXT("Previews"), CaptureId + TEXT("_strip.jpg"));

	if (bRenderViews)
	{
		CaptureRig->BuildPreviewStrip(FrameDir, CaptureId, FrameCount, PreviewStripAbs);
	}

	return FNiagaraTelemetryExtractor::WriteNiagaraKJson(
		NiagaraKPath,
		NiagaraSystem,
		Duration,
		FrameCount,
		RelFrameDir,
		RelPreviewStrip,
		EmitterRecords) && bWroteSim3D;
}
