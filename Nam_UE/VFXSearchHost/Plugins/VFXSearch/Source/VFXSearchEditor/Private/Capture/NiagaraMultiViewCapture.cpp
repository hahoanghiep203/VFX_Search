#include "Capture/NiagaraMultiViewCapture.h"

#include "PreviewScene.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "NiagaraSystemInstanceController.h"
#include "NiagaraGpuComputeDispatchInterface.h"
#include "NiagaraWorldManager.h"
#include "NiagaraSimCache.h"
#include "NiagaraEmitterHandle.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "FXSystem.h"
#include "SceneInterface.h"
#include "Commandlets/Commandlet.h"
#include "GameFramework/Actor.h"
#include "IImageWrapper.h"
#include "IImageWrapperModule.h"
#include "Modules/ModuleManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "RenderingThread.h"
#include "ShaderCompiler.h"
#include "Materials/Material.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "TextureResource.h"
#include "ImageUtils.h"

namespace
{
	constexpr float OrbitPitchDeg = 25.0f;
}

FNiagaraMultiViewCapture::FNiagaraMultiViewCapture(int32 InResolution, int32 InViewCount, int32 InJpegQuality)
	: Resolution(FMath::Clamp(InResolution, 128, 1024))
	, ViewCount(FMath::Clamp(InViewCount, 1, 16))
	, JpegQuality(FMath::Clamp(InJpegQuality, 50, 100))
{
	EnsurePreviewSceneInitialized();
}

FNiagaraMultiViewCapture::~FNiagaraMultiViewCapture()
{
	if (RenderTarget)
	{
		RenderTarget->RemoveFromRoot();
		RenderTarget = nullptr;
	}
	if (CaptureComponent)
	{
		CaptureComponent->RemoveFromRoot();
		CaptureComponent = nullptr;
	}
	if (StageFloorComp)
	{
		StageFloorComp->RemoveFromRoot();
		StageFloorComp = nullptr;
	}
	if (BackgroundDomeComp)
	{
		BackgroundDomeComp->RemoveFromRoot();
		BackgroundDomeComp = nullptr;
	}
	if (BackgroundDomeMat)
	{
		BackgroundDomeMat->RemoveFromRoot();
		BackgroundDomeMat = nullptr;
	}
	PreviewScene.Reset();
}

void FNiagaraMultiViewCapture::EnsurePreviewSceneInitialized()
{
	if (PreviewScene.IsValid())
	{
		return;
	}

	FPreviewScene::ConstructionValues CVS;
	CVS.bDefaultLighting = true;
	CVS.bCreatePhysicsScene = false;
	CVS.bTransactional = false;
	CVS.LightBrightness = 2.0f;
	CVS.SkyBrightness = 0.4f;
	PreviewScene = MakeUnique<FPreviewScene>(CVS);

	if (UWorld* World = PreviewScene->GetWorld())
	{
		// UWorld::CreateFXSystem() skips FXSystem creation during commandlets;
		// force-initialize it here so Niagara CPU/GPU simulations & SimCache run in headless mode.
		if (!World->FXSystem.IsValid() && World->Scene)
		{
			World->FXSystem = FFXSystemInterface::Create(World->GetFeatureLevel(), World->Scene);
			World->Scene->SetFXSystem(World->FXSystem.Get());
		}
	}

	if (IConsoleVariable* StreamCVar = IConsoleManager::Get().FindConsoleVariable(TEXT("r.TextureStreaming")))
	{
		StreamCVar->Set(0, ECVF_SetByCode);
	}
	if (IConsoleVariable* FullLoadCVar = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Streaming.FullyLoadUsedTextures")))
	{
		FullLoadCVar->Set(1, ECVF_SetByCode);
	}

	RenderTarget = NewObject<UTextureRenderTarget2D>(GetTransientPackage());
	RenderTarget->AddToRoot();
	RenderTarget->RenderTargetFormat = RTF_RGBA8_SRGB;
	RenderTarget->ClearColor = FLinearColor(0.008f, 0.010f, 0.018f, 1.0f);
	RenderTarget->InitAutoFormat(Resolution, Resolution);
	RenderTarget->UpdateResourceImmediate(true);

	CaptureComponent = NewObject<USceneCaptureComponent2D>(GetTransientPackage());
	CaptureComponent->AddToRoot();
	CaptureComponent->bTickInEditor = false;
	CaptureComponent->SetComponentTickEnabled(false);
	CaptureComponent->bCaptureEveryFrame = false;
	CaptureComponent->bCaptureOnMovement = false;
	CaptureComponent->CaptureSource = ESceneCaptureSource::SCS_FinalColorLDR;
	CaptureComponent->FOVAngle = 60.0f;
	CaptureComponent->TextureTarget = RenderTarget;
	CaptureComponent->PrimitiveRenderMode = ESceneCapturePrimitiveRenderMode::PRM_RenderScenePrimitives;
	CaptureComponent->bAlwaysPersistRenderingState = true;
	CaptureComponent->ShowFlags.SetPostProcessing(true);
	CaptureComponent->ShowFlags.SetBloom(true);
	CaptureComponent->ShowFlags.SetTonemapper(true);
	CaptureComponent->ShowFlags.SetColorGrading(true);
	CaptureComponent->ShowFlags.SetEyeAdaptation(true);
	CaptureComponent->ShowFlags.SetParticles(true);
	CaptureComponent->ShowFlags.SetGrid(false);
	CaptureComponent->ShowFlags.SetTemporalAA(false);
	CaptureComponent->PostProcessSettings.bOverride_AutoExposureMethod = true;
	CaptureComponent->PostProcessSettings.AutoExposureMethod = EAutoExposureMethod::AEM_Manual;
	CaptureComponent->PostProcessSettings.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
	CaptureComponent->PostProcessSettings.AutoExposureApplyPhysicalCameraExposure = false;
	CaptureComponent->PostProcessSettings.bOverride_AutoExposureBias = true;
	CaptureComponent->PostProcessSettings.AutoExposureBias = 1.0f;
	CaptureComponent->PostProcessSettings.bOverride_BloomIntensity = true;
	CaptureComponent->PostProcessSettings.BloomIntensity = 0.675f;
	CaptureComponent->PostProcessSettings.bOverride_BloomThreshold = true;
	CaptureComponent->PostProcessSettings.BloomThreshold = -1.0f;
	PreviewScene->AddComponent(CaptureComponent, FTransform::Identity);

	UStaticMesh* PlaneMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
	UMaterialInterface* GridMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/EngineMaterials/WorldGridMaterial.WorldGridMaterial"));
	if (PlaneMesh)
	{
		StageFloorComp = NewObject<UStaticMeshComponent>(GetTransientPackage(), NAME_None, RF_Transient);
		StageFloorComp->AddToRoot();
		StageFloorComp->SetStaticMesh(PlaneMesh);
		if (GridMat) StageFloorComp->SetMaterial(0, GridMat);
		StageFloorComp->SetVisibility(false);
		StageFloorComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		PreviewScene->AddComponent(StageFloorComp, FTransform(FRotator::ZeroRotator, FVector(0.0f, 0.0f, -2.0f), FVector(12.0f, 12.0f, 1.0f)));
	}

	UStaticMesh* SphereMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	UMaterialInterface* EmissiveMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/EngineMaterials/EmissiveMeshMaterial.EmissiveMeshMaterial"));
	if (SphereMesh && EmissiveMat)
	{
		BackgroundDomeComp = NewObject<UStaticMeshComponent>(GetTransientPackage(), NAME_None, RF_Transient);
		BackgroundDomeComp->AddToRoot();
		BackgroundDomeComp->SetStaticMesh(SphereMesh);
		BackgroundDomeMat = UMaterialInstanceDynamic::Create(EmissiveMat, GetTransientPackage());
		if (BackgroundDomeMat)
		{
			BackgroundDomeMat->AddToRoot();
			BackgroundDomeMat->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.48f, 0.54f, 0.60f, 1.0f));
			BackgroundDomeMat->SetVectorParameterValue(TEXT("EmissiveColor"), FLinearColor(0.48f, 0.54f, 0.60f, 1.0f));
			BackgroundDomeComp->SetMaterial(0, BackgroundDomeMat);
		}
		BackgroundDomeComp->SetCastShadow(false);
		BackgroundDomeComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		BackgroundDomeComp->SetVisibility(false);
		PreviewScene->AddComponent(BackgroundDomeComp, FTransform(FRotator::ZeroRotator, FVector::ZeroVector, FVector(-120.0f, -120.0f, -120.0f)));
	}
}

void FNiagaraMultiViewCapture::SetStageMode(bool bEnableDemoStage)
{
	EnsurePreviewSceneInitialized();
	if (StageFloorComp)
	{
		StageFloorComp->SetVisibility(bEnableDemoStage);
	}
}

UWorld* FNiagaraMultiViewCapture::GetPreviewWorld() const
{
	return PreviewScene.IsValid() ? PreviewScene->GetWorld() : nullptr;
}

UNiagaraComponent* FNiagaraMultiViewCapture::SpawnIsolatedNiagara(UNiagaraSystem* NiagaraSystem)
{
	EnsurePreviewSceneInitialized();
	UWorld* World = PreviewScene->GetWorld();
	if (!World || !NiagaraSystem)
	{
		return nullptr;
	}

	UNiagaraComponent* Comp = NewObject<UNiagaraComponent>(GetTransientPackage(), NAME_None, RF_Transient);
	Comp->bAutoActivate = false;
	Comp->bWaitForCompilationOnActivate = true;
	Comp->CastShadow = 1;
	Comp->bCastDynamicShadow = 1;
	Comp->SetAllowScalability(false);
	Comp->SetAsset(NiagaraSystem);
	Comp->SetForceSolo(true);
	Comp->SetAgeUpdateMode(ENiagaraAgeUpdateMode::DesiredAge);
	Comp->SetCanRenderWhileSeeking(true);
	Comp->SetMaxSimTime(0.0f);

	// Register into the preview world BEFORE activating; UNiagaraComponent::ActivateInternal
	// exits early if !IsRegistered() or World is null.
	PreviewScene->AddComponent(Comp, FTransform::Identity);
	Comp->Activate(true);

	FNiagaraSystemInstanceControllerConstPtr Controller = Comp->GetSystemInstanceController();
	if (!Controller.IsValid() || !Comp->IsActive())
	{
		Comp->TickComponent(1.0f / 60.0f, ELevelTick::LEVELTICK_All, nullptr);
		Controller = Comp->GetSystemInstanceController();
	}

	if (!Controller.IsValid() || !Comp->IsActive())
	{
		UE_LOG(LogTemp, Warning,
			TEXT("[VFXSearch] SpawnIsolatedNiagara failed sim init for %s (Reg=%d Active=%d Ready=%d GpuDispatch=%d HasCtrl=%d)"),
			*NiagaraSystem->GetName(),
			Comp->IsRegistered() ? 1 : 0,
			Comp->IsActive() ? 1 : 0,
			NiagaraSystem->IsReadyToRun() ? 1 : 0,
			(FNiagaraGpuComputeDispatchInterface::Get(World) != nullptr) ? 1 : 0,
			Controller.IsValid() ? 1 : 0);
	}

	if (GShaderCompilingManager)
	{
		GShaderCompilingManager->FinishAllCompilation();
	}
	if (UMaterialInterface* DefaultMat = UMaterial::GetDefaultMaterial(MD_Surface))
	{
		DefaultMat->EnsureIsComplete();
	}
	TArray<UMaterialInterface*> UsedMaterials;
	Comp->GetUsedMaterials(UsedMaterials, true);
	for (UMaterialInterface* Mat : UsedMaterials)
	{
		if (Mat)
		{
			Mat->EnsureIsComplete();
		}
	}
	if (GShaderCompilingManager)
	{
		GShaderCompilingManager->FinishAllCompilation();
	}
	return Comp;
}

void FNiagaraMultiViewCapture::StepNiagaraToTime(UNiagaraComponent* NiagaraComp, float TargetTimeSeconds, float SeekDelta)
{
	if (!NiagaraComp)
	{
		return;
	}

	if (!NiagaraComp->IsActive() && (TargetTimeSeconds < NiagaraComp->GetDesiredAge()))
	{
		NiagaraComp->ReinitializeSystem();
	}

	NiagaraComp->SetSeekDelta(SeekDelta);
	NiagaraComp->SeekToDesiredAge(TargetTimeSeconds);

	UWorld* World = NiagaraComp->GetWorld();
	if (World)
	{
		World->TimeSeconds = TargetTimeSeconds;
		World->UnpausedTimeSeconds = TargetTimeSeconds;
		World->RealTimeSeconds = TargetTimeSeconds;
		World->DeltaRealTimeSeconds = SeekDelta;
		World->DeltaTimeSeconds = SeekDelta;
		World->Tick(ELevelTick::LEVELTICK_PauseTick, 0.0f);
	}

	if (GShaderCompilingManager)
	{
		GShaderCompilingManager->ProcessAsyncResults(0.0f, false);
	}
	NiagaraComp->TickComponent(SeekDelta, ELevelTick::LEVELTICK_All, nullptr);

	if (World)
	{
		World->SendAllEndOfFrameUpdates();
		if (FNiagaraWorldManager* WorldManager = FNiagaraWorldManager::Get(World))
		{
			WorldManager->FlushComputeAndDeferredQueues(false);
		}
	}
	FlushRenderingCommands();
}

void FNiagaraMultiViewCapture::ClearSpawnedNiagara(UNiagaraComponent* NiagaraComp)
{
	if (NiagaraComp)
	{
		NiagaraComp->DeactivateImmediate();
		if (PreviewScene.IsValid())
		{
			PreviewScene->RemoveComponent(NiagaraComp);
		}
		NiagaraComp->DestroyComponent();
	}
}

FBox FNiagaraMultiViewCapture::EstimateMaxBounds(UNiagaraSystem* NiagaraSystem, float Duration)
{
	const bool bPrevFloorVis = StageFloorComp && StageFloorComp->IsVisible();
	if (StageFloorComp)
	{
		StageFloorComp->SetVisibility(false);
	}

	FBox CompBoundsBox(ForceInit);
	bool bHasCompBounds = false;

	UNiagaraComponent* TempComp = SpawnIsolatedNiagara(NiagaraSystem);
	if (!TempComp)
	{
		if (StageFloorComp) StageFloorComp->SetVisibility(bPrevFloorVis);
		return FBox(FVector(-120.0f, -120.0f, 0.0f), FVector(120.0f, 120.0f, 180.0f));
	}

	UNiagaraSimCache* TempCache = NewObject<UNiagaraSimCache>(GetTransientPackage());
	FNiagaraSimCacheCreateParameters CreateParams;
	CreateParams.AttributeCaptureMode = ENiagaraSimCacheAttributeCaptureMode::All;
	CreateParams.bAllowInterpolation = false;
	CreateParams.bAllowRebasing = false;
	CreateParams.bIncludeDebugData = false;
	FNiagaraSimCacheFeedbackContext FeedbackContext;

	constexpr float SeekDelta = 1.0f / 30.0f;
	StepNiagaraToTime(TempComp, SeekDelta, SeekDelta);
	const bool bCacheStarted = TempCache->BeginWrite(CreateParams, TempComp, FeedbackContext);

	const int32 Steps = 16;
	const float StepDt = FMath::Max(0.05f, Duration / static_cast<float>(Steps));
	for (int32 i = 0; i <= Steps; ++i)
	{
		const float TargetAge = FMath::Max(SeekDelta, i * StepDt);
		if (i > 0)
		{
			StepNiagaraToTime(TempComp, TargetAge, SeekDelta);
		}
		if (bCacheStarted)
		{
			TempCache->WriteFrame(TempComp, FeedbackContext);
		}
		TempComp->UpdateBounds();
		const FBoxSphereBounds& Bounds = TempComp->Bounds;
		if (Bounds.BoxExtent.SizeSquared() > 1.0f)
		{
			const FBox Box = Bounds.GetBox();
			if (!bHasCompBounds)
			{
				CompBoundsBox = Box;
				bHasCompBounds = true;
			}
			else
			{
				CompBoundsBox += Box;
			}
		}
	}

	if (bCacheStarted)
	{
		TempCache->EndWrite(false);
	}
	ClearSpawnedNiagara(TempComp);

	if (StageFloorComp)
	{
		StageFloorComp->SetVisibility(bPrevFloorVis);
	}

	// Collect actual particle coordinates across all emitters and frames for tight core framing
	TArray<double> Xs, Ys, Zs;
	double MaxParticleRadiusCm = 25.0;
	if (bCacheStarted && TempCache->IsCacheValid() && NiagaraSystem)
	{
		const int32 NumCacheFrames = TempCache->GetNumFrames();
		for (const FNiagaraEmitterHandle& Handle : NiagaraSystem->GetEmitterHandles())
		{
			if (!Handle.GetIsEnabled()) continue;
			const FName EmName(*Handle.GetName().ToString());
			for (int32 Fr = 0; Fr < NumCacheFrames; ++Fr)
			{
				TArray<FVector> Positions;
				TempCache->ReadPositionAttribute(Positions, FName(TEXT("Position")), EmName, true, Fr);
				if (Positions.Num() == 0)
				{
					TempCache->ReadPositionAttribute(Positions, FName(TEXT("Particles.Position")), EmName, true, Fr);
				}
				if (Positions.Num() == 0) continue;

				TArray<FVector2D> SpriteSizes;
				TArray<FVector> Scales;
				TempCache->ReadVector2Attribute(SpriteSizes, FName(TEXT("SpriteSize")), EmName, Fr);
				TempCache->ReadVectorAttribute(Scales, FName(TEXT("Scale")), EmName, Fr);
				for (const FVector2D& Sz : SpriteSizes)
				{
					MaxParticleRadiusCm = FMath::Max(MaxParticleRadiusCm, 0.5 * FMath::Clamp(FMath::Max(FMath::Abs(Sz.X), FMath::Abs(Sz.Y)), 0.0, 400.0));
				}
				for (const FVector& Sc : Scales)
				{
					MaxParticleRadiusCm = FMath::Max(MaxParticleRadiusCm, 35.0 * FMath::Clamp(Sc.GetAbsMax(), 0.0, 8.0));
				}

				const int32 Stride = FMath::Max(1, Positions.Num() / 64);
				for (int32 idx = 0; idx < Positions.Num(); idx += Stride)
				{
					const FVector& P = Positions[idx];
					if (FMath::IsFinite(P.X) && FMath::IsFinite(P.Y) && FMath::IsFinite(P.Z) && P.Size() < 5000.0)
					{
						Xs.Add(P.X);
						Ys.Add(P.Y);
						Zs.Add(P.Z);
					}
				}
			}
		}
	}

	if (Xs.Num() >= 2)
	{
		Xs.Sort();
		Ys.Sort();
		Zs.Sort();
		const int32 LowIdx = FMath::Clamp(FMath::FloorToInt(Xs.Num() * 0.03f), 0, Xs.Num() - 1);
		const int32 HighIdx = FMath::Clamp(FMath::CeilToInt(Xs.Num() * 0.96f), 0, Xs.Num() - 1);

		FVector CoreMin(Xs[LowIdx] - MaxParticleRadiusCm, Ys[LowIdx] - MaxParticleRadiusCm, Zs[LowIdx] - MaxParticleRadiusCm);
		FVector CoreMax(Xs[HighIdx] + MaxParticleRadiusCm, Ys[HighIdx] + MaxParticleRadiusCm, Zs[HighIdx] + MaxParticleRadiusCm);
		FBox CoreBox(CoreMin, CoreMax);

		// Expand minimally so single tiny dots still frame cleanly without extreme macro zoom
		const FVector Ext = CoreBox.GetExtent();
		const FVector Center = CoreBox.GetCenter();
		const FVector ClampedExt(
			FMath::Clamp(Ext.X, 55.0, 420.0),
			FMath::Clamp(Ext.Y, 55.0, 420.0),
			FMath::Clamp(Ext.Z, 55.0, 420.0));
		return FBox(Center - ClampedExt, Center + ClampedExt);
	}

	if (!bHasCompBounds)
	{
		return FBox(FVector(-120.0f, -120.0f, 0.0f), FVector(120.0f, 120.0f, 180.0f));
	}
	const FVector Ext = CompBoundsBox.GetExtent();
	const FVector Center = CompBoundsBox.GetCenter();
	const FVector ClampedExt(
		FMath::Clamp(Ext.X, 65.0, 420.0),
		FMath::Clamp(Ext.Y, 65.0, 420.0),
		FMath::Clamp(Ext.Z, 65.0, 420.0));
	return FBox(Center - ClampedExt, Center + ClampedExt);
}

void FNiagaraMultiViewCapture::SetBackgroundClearColor(const FLinearColor& NewClearColor)
{
	EnsurePreviewSceneInitialized();
	if (RenderTarget)
	{
		RenderTarget->ClearColor = NewClearColor;
	}
	const bool bLightBg = (NewClearColor.GetLuminance() > 0.15f);
	if (BackgroundDomeComp)
	{
		BackgroundDomeComp->SetVisibility(bLightBg);
	}
	if (BackgroundDomeMat && bLightBg)
	{
		BackgroundDomeMat->SetVectorParameterValue(TEXT("Color"), NewClearColor);
		BackgroundDomeMat->SetVectorParameterValue(TEXT("EmissiveColor"), NewClearColor);
	}
}

FColor FNiagaraMultiViewCapture::GetBackgroundClearColorQuantized() const
{
	if (!RenderTarget)
	{
		return FColor(10, 12, 18, 255);
	}
	return RenderTarget->ClearColor.ToFColor(true);
}

bool FNiagaraMultiViewCapture::CaptureStepViews(
	const FString& FrameOutputDir,
	const FString& AssetName,
	int32 StepIndex,
	const FBox& MaxBoundsCm,
	int32* OutMaxDiffPixels,
	float* OutMaxDeltaLuma)
{
	if (!CaptureComponent || !RenderTarget)
	{
		return false;
	}

	IFileManager::Get().MakeDirectory(*FrameOutputDir, true);

	const FVector Center = MaxBoundsCm.GetCenter();
	const FVector Extents = MaxBoundsCm.GetExtent();
	const float DiagRadius = FMath::Clamp(static_cast<float>(Extents.Size()), 65.0f, 650.0f) * 1.12f;

	const float HalfFovRad = FMath::DegreesToRadians(CaptureComponent->FOVAngle * 0.5f);
	const float Radius = FMath::Clamp(DiagRadius / FMath::Sin(HalfFovRad), 150.0f, 920.0f);

	if (StageFloorComp && StageFloorComp->IsVisible())
	{
		const float FloorScale = FMath::Clamp(Radius / 55.0f, 6.0f, 24.0f);
		StageFloorComp->SetWorldScale3D(FVector(FloorScale, FloorScale, 1.0f));
	}

	const float PitchRad = FMath::DegreesToRadians(OrbitPitchDeg);
	const float OrbitHeight = Center.Z + FMath::Sin(PitchRad) * Radius;
	const float OrbitRadius = FMath::Cos(PitchRad) * Radius;

	bool bAllSaved = true;
	TArray<FColor> Pixels;

	for (int32 ViewIdx = 0; ViewIdx < ViewCount; ++ViewIdx)
	{
		const float YawRad = FMath::DegreesToRadians(360.0f * ViewIdx / ViewCount);
		const FVector CamPos(
			Center.X + FMath::Sin(YawRad) * OrbitRadius,
			Center.Y - FMath::Cos(YawRad) * OrbitRadius,
			OrbitHeight);

		const FRotator LookAtRot = (Center - CamPos).Rotation();
		CaptureComponent->SetWorldLocationAndRotation(CamPos, LookAtRot);

		static bool bLoggedCaptureDiag = false;
		if (!bLoggedCaptureDiag)
		{
			bLoggedCaptureDiag = true;
			UWorld* CapWorld = CaptureComponent->GetWorld();
			UE_LOG(LogTemp, Warning,
				TEXT("[VFXSearch] CaptureDiag: Reg=%d Vis=%d DetailMode=%d World=%p Scene=%p CanRender=%d ShowRen=%d ShowPart=%d ShowNiag=%d MainRen=%d RT=%p BoundsMin=(%.1f,%.1f,%.1f) BoundsMax=(%.1f,%.1f,%.1f) Radius=%.1f"),
				CaptureComponent->IsRegistered() ? 1 : 0,
				CaptureComponent->IsVisible() ? 1 : 0,
				static_cast<int32>(CaptureComponent->DetailMode),
				CapWorld,
				CapWorld ? CapWorld->Scene : nullptr,
				FApp::CanEverRender() ? 1 : 0,
				CaptureComponent->ShowFlags.Rendering ? 1 : 0,
				CaptureComponent->ShowFlags.Particles ? 1 : 0,
				CaptureComponent->ShowFlags.Niagara ? 1 : 0,
				CaptureComponent->ShouldRenderInMainRenderer() ? 1 : 0,
				RenderTarget ? RenderTarget->GameThread_GetRenderTargetResource() : nullptr,
				MaxBoundsCm.Min.X, MaxBoundsCm.Min.Y, MaxBoundsCm.Min.Z,
				MaxBoundsCm.Max.X, MaxBoundsCm.Max.Y, MaxBoundsCm.Max.Z,
				Radius);
			if (GLog)
			{
				GLog->Flush();
			}
		}

		CaptureComponent->ShowFlags.SetRendering(true);
		CaptureComponent->ShowFlags.SetParticles(true);
		CaptureComponent->ShowFlags.SetNiagara(true);
		CaptureComponent->CaptureScene();
		FlushRenderingCommands();

		const FString FilePath = FPaths::Combine(FrameOutputDir, FString::Printf(TEXT("%s_%d_%d.jpg"), *AssetName, StepIndex, ViewIdx));
		if (!SaveRenderTargetAsJpeg(FilePath, Pixels))
		{
			bAllSaved = false;
		}
		else
		{
			const FColor BgCol = Pixels.Num() > 0 ? Pixels[0] : FColor(0, 0, 0, 255);
			int32 DiffCount = 0;
			float PeakDelta = 0.0f;
			uint8 MaxChan = 0;
			const float BgLuma = (0.2126f * BgCol.R + 0.7152f * BgCol.G + 0.0722f * BgCol.B) / 255.0f;
			for (const FColor& C : Pixels)
			{
				MaxChan = FMath::Max(MaxChan, FMath::Max3(C.R, C.G, C.B));
				const int32 MaxDiff = FMath::Max3(
					FMath::Abs(static_cast<int32>(C.R) - static_cast<int32>(BgCol.R)),
					FMath::Abs(static_cast<int32>(C.G) - static_cast<int32>(BgCol.G)),
					FMath::Abs(static_cast<int32>(C.B) - static_cast<int32>(BgCol.B)));
				if (MaxDiff > 18)
				{
					++DiffCount;
				}
				const float PxLuma = (0.2126f * C.R + 0.7152f * C.G + 0.0722f * C.B) / 255.0f;
				PeakDelta = FMath::Max(PeakDelta, FMath::Abs(PxLuma - BgLuma));
			}
			if (OutMaxDiffPixels) *OutMaxDiffPixels = FMath::Max(*OutMaxDiffPixels, DiffCount);
			if (OutMaxDeltaLuma) *OutMaxDeltaLuma = FMath::Max(*OutMaxDeltaLuma, PeakDelta);

			if (StepIndex == 2 && ViewIdx == 0)
			{
				UE_LOG(LogTemp, Display, TEXT("[VFXSearch] FrameStats %s step=2 view=0 Corner=(%d,%d,%d) MaxRGB=%d DiffPx=%d PeakDelta=%.3f"),
					*AssetName, BgCol.R, BgCol.G, BgCol.B, static_cast<int32>(MaxChan), DiffCount, PeakDelta);
			}
		}
	}

	return bAllSaved;
}

bool FNiagaraMultiViewCapture::SaveRenderTargetAsJpeg(const FString& OutFilePath, TArray<FColor>& OutPixels)
{
	FTextureRenderTargetResource* RTResource = RenderTarget->GameThread_GetRenderTargetResource();
	if (!RTResource)
	{
		return false;
	}

	OutPixels.Reset();
	if (!RTResource->ReadPixels(OutPixels))
	{
		return false;
	}

	IImageWrapperModule& ImageWrapperModule = FModuleManager::LoadModuleChecked<IImageWrapperModule>(FName("ImageWrapper"));
	TSharedPtr<IImageWrapper> ImageWrapper = ImageWrapperModule.CreateImageWrapper(EImageFormat::JPEG);
	if (!ImageWrapper.IsValid())
	{
		return false;
	}

	if (!ImageWrapper->SetRaw(OutPixels.GetData(), OutPixels.Num() * sizeof(FColor), Resolution, Resolution, ERGBFormat::BGRA, 8))
	{
		return false;
	}

	const TArray64<uint8>& CompressedData = ImageWrapper->GetCompressed(JpegQuality);
	return FFileHelper::SaveArrayToFile(CompressedData, *OutFilePath);
}

bool FNiagaraMultiViewCapture::BuildPreviewStrip(
	const FString& FrameOutputDir,
	const FString& AssetName,
	int32 TotalSteps,
	const FString& OutStripPath,
	int32 TileSize)
{
	if (TotalSteps <= 0)
	{
		return false;
	}

	constexpr int32 GridCols = 4;
	constexpr int32 GridRows = 4;
	constexpr int32 TotalTiles = GridCols * GridRows;

	const int32 StripW = GridCols * TileSize;
	const int32 StripH = GridRows * TileSize;
	TArray<FColor> StripPixels;
	StripPixels.Init(FColor(15, 15, 20, 255), StripW * StripH);

	IImageWrapperModule& ImageWrapperModule = FModuleManager::LoadModuleChecked<IImageWrapperModule>(FName("ImageWrapper"));

	for (int32 TileIdx = 0; TileIdx < TotalTiles; ++TileIdx)
	{
		const int32 StepIdx = FMath::Clamp(
			FMath::RoundToInt(static_cast<float>(TileIdx) * (TotalSteps - 1) / FMath::Max(1, TotalTiles - 1)),
			0, TotalSteps - 1);

		auto DecodeFrameMaxRGB = [&](const FString& Path, int32& OutW, int32& OutH, TArray<uint8>& OutBGRA) -> uint8
		{
			TArray<uint8> FileData;
			if (!FFileHelper::LoadFileToArray(FileData, *Path))
			{
				return 0;
			}
			TSharedPtr<IImageWrapper> Decoder = ImageWrapperModule.CreateImageWrapper(EImageFormat::JPEG);
			if (!Decoder.IsValid() || !Decoder->SetCompressed(FileData.GetData(), FileData.Num()))
			{
				return 0;
			}
			if (!Decoder->GetRaw(ERGBFormat::BGRA, 8, OutBGRA))
			{
				return 0;
			}
			OutW = Decoder->GetWidth();
			OutH = Decoder->GetHeight();
			const FColor* CPtr = reinterpret_cast<const FColor*>(OutBGRA.GetData());
			const int32 NumPx = OutW * OutH;
			uint8 Peak = 0;
			for (int32 P = 0; P < NumPx; P += 4)
			{
				Peak = FMath::Max(Peak, FMath::Max3(CPtr[P].R, CPtr[P].G, CPtr[P].B));
			}
			return Peak;
		};

		int32 SrcW = 0, SrcH = 0;
		TArray<uint8> RawBGRA;
		const FString View0Path = FPaths::Combine(FrameOutputDir, FString::Printf(TEXT("%s_%d_0.jpg"), *AssetName, StepIdx));
		uint8 BestPeak = DecodeFrameMaxRGB(View0Path, SrcW, SrcH, RawBGRA);

		// If View 0 misses directional/off-axis projectiles, check alternate camera views
		if (BestPeak <= 24 && ViewCount > 1)
		{
			for (int32 AltView = 1; AltView < ViewCount; ++AltView)
			{
				const FString AltPath = FPaths::Combine(FrameOutputDir, FString::Printf(TEXT("%s_%d_%d.jpg"), *AssetName, StepIdx, AltView));
				int32 AltW = 0, AltH = 0;
				TArray<uint8> AltBGRA;
				const uint8 AltPeak = DecodeFrameMaxRGB(AltPath, AltW, AltH, AltBGRA);
				if (AltPeak > BestPeak && AltW > 0 && AltH > 0)
				{
					BestPeak = AltPeak;
					SrcW = AltW;
					SrcH = AltH;
					RawBGRA = MoveTemp(AltBGRA);
					if (BestPeak >= 120)
					{
						break;
					}
				}
			}
		}

		if (SrcW <= 0 || SrcH <= 0 || RawBGRA.Num() == 0)
		{
			continue;
		}
		const FColor* SrcColors = reinterpret_cast<const FColor*>(RawBGRA.GetData());

		const int32 DestX0 = (TileIdx % GridCols) * TileSize;
		const int32 DestY0 = (TileIdx / GridCols) * TileSize;

		for (int32 Y = 0; Y < TileSize; ++Y)
		{
			const int32 SrcY = FMath::Clamp(Y * SrcH / TileSize, 0, SrcH - 1);
			for (int32 X = 0; X < TileSize; ++X)
			{
				const int32 SrcX = FMath::Clamp(X * SrcW / TileSize, 0, SrcW - 1);
				StripPixels[(DestY0 + Y) * StripW + (DestX0 + X)] = SrcColors[SrcY * SrcW + SrcX];
			}
		}
	}

	TSharedPtr<IImageWrapper> Encoder = ImageWrapperModule.CreateImageWrapper(EImageFormat::JPEG);
	if (!Encoder.IsValid() || !Encoder->SetRaw(StripPixels.GetData(), StripPixels.Num() * sizeof(FColor), StripW, StripH, ERGBFormat::BGRA, 8))
	{
		return false;
	}

	IFileManager::Get().MakeDirectory(*FPaths::GetPath(OutStripPath), true);
	return FFileHelper::SaveArrayToFile(Encoder->GetCompressed(85), *OutStripPath);
}
