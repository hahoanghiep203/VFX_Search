#include "VFXLiveStudioManager.h"

#include "VFXStudioCameraPawn.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "ContentStreaming.h"
#include "DrawDebugHelpers.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureCube.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "IImageWrapper.h"
#include "IImageWrapperModule.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Modules/ModuleManager.h"
#include "NiagaraActor.h"
#include "NiagaraComponent.h"
#include "NiagaraDataSetAccessor.h"
#include "NiagaraEmitter.h"
#include "NiagaraEmitterInstance.h"
#include "NiagaraSystem.h"
#include "NiagaraSystemInstance.h"
#include "NiagaraSystemInstanceController.h"
#include "NiagaraUserRedirectionParameterStore.h"
#include "NiagaraWorldManager.h"
#include "RenderingThread.h"
#include "ShaderCompiler.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Policies/CondensedJsonPrintPolicy.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

namespace
{
	template<typename T>
	T ReadLiveParam(const UNiagaraComponent* Comp, const FNiagaraVariable& Var, const T& Fallback)
	{
		if (!Comp) return Fallback;
		if (TOptional<T> OverrideVal = Comp->GetOverrideParameters().GetParameterOptionalValue<T>(Var))
		{
			return OverrideVal.GetValue();
		}
		if (const UNiagaraSystem* System = Comp->GetAsset())
		{
			if (TOptional<T> DefaultVal = System->GetExposedParameters().GetParameterOptionalValue<T>(Var))
			{
				return DefaultVal.GetValue();
			}
		}
		return Fallback;
	}

	template<typename T>
	T ReadDefaultParam(const UNiagaraComponent* Comp, const FNiagaraVariable& Var, const T& Fallback)
	{
		if (Comp && Comp->GetAsset())
		{
			if (TOptional<T> DefaultVal = Comp->GetAsset()->GetExposedParameters().GetParameterOptionalValue<T>(Var))
			{
				return DefaultVal.GetValue();
			}
		}
		return Fallback;
	}

	double Round3(double V) { return FMath::RoundToDouble(V * 1000.0) / 1000.0; }

	void SetAnyColorParam(UMaterialInstanceDynamic* MID, const FLinearColor& Color)
	{
		if (!MID) return;
		TArray<FMaterialParameterInfo> ParamInfos;
		TArray<FGuid> ParamIds;
		MID->GetAllVectorParameterInfo(ParamInfos, ParamIds);
		for (const FMaterialParameterInfo& Info : ParamInfos)
		{
			MID->SetVectorParameterValueByInfo(Info, Color);
		}
		MID->SetVectorParameterValue(TEXT("Color"), Color);
		MID->SetVectorParameterValue(TEXT("BaseColor"), Color);
		MID->SetVectorParameterValue(TEXT("EmissiveColor"), Color);
	}

	FString JsonToString(const TSharedRef<FJsonObject>& Obj)
	{
		FString Out;
		const TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> Writer =
			TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Out);
		FJsonSerializer::Serialize(Obj, Writer);
		return Out;
	}

	FVector JsonArrayToVec(const TArray<TSharedPtr<FJsonValue>>& Arr, const FVector& Fallback)
	{
		if (Arr.Num() < 3) return Fallback;
		return FVector(Arr[0]->AsNumber(), Arr[1]->AsNumber(), Arr[2]->AsNumber());
	}

	TArray<TSharedPtr<FJsonValue>> VecToJsonArray(const FVector& V)
	{
		return {
			MakeShared<FJsonValueNumber>(Round3(V.X)),
			MakeShared<FJsonValueNumber>(Round3(V.Y)),
			MakeShared<FJsonValueNumber>(Round3(V.Z))
		};
	}

	float RayToSegmentDistSq(const FVector& RayOrigin, const FVector& RayDir, const FVector& SegA, const FVector& SegB, float& OutAxisParam)
	{
		const FVector u = RayDir;
		const FVector v = SegB - SegA;
		const FVector w = RayOrigin - SegA;
		const double a = FVector::DotProduct(u, u);
		const double b = FVector::DotProduct(u, v);
		const double c = FVector::DotProduct(v, v);
		const double d = FVector::DotProduct(u, w);
		const double e = FVector::DotProduct(v, w);
		const double D = a * c - b * b;

		double sc = 0.0, tc = 0.0;
		if (D < 1e-6)
		{
			tc = (c > 1e-6) ? (e / c) : 0.0;
		}
		else
		{
			sc = (b * e - c * d) / D;
			tc = (a * e - b * d) / D;
		}
		sc = FMath::Max(0.0, sc);
		tc = FMath::Clamp(tc, 0.0, 1.0);
		OutAxisParam = static_cast<float>(tc);
		const FVector Diff = (RayOrigin + u * sc) - (SegA + v * tc);
		return static_cast<float>(Diff.SizeSquared());
	}

	void MeasureRefContrast(const TArray<FColor>& Pixels, int32& OutDiffPixels, float& OutPeakDelta)
	{
		OutDiffPixels = 0;
		OutPeakDelta = 0.0f;
		if (Pixels.Num() == 0) return;

		const FColor Corner = Pixels[0];
		const float CornerLuma = (0.2126f * Corner.R + 0.7152f * Corner.G + 0.0722f * Corner.B) / 255.0f;
		for (const FColor& P : Pixels)
		{
			const int32 MaxChDiff = FMath::Max3(
				FMath::Abs(static_cast<int32>(P.R) - static_cast<int32>(Corner.R)),
				FMath::Abs(static_cast<int32>(P.G) - static_cast<int32>(Corner.G)),
				FMath::Abs(static_cast<int32>(P.B) - static_cast<int32>(Corner.B)));
			if (MaxChDiff > 18)
			{
				++OutDiffPixels;
			}
			const float Luma = (0.2126f * P.R + 0.7152f * P.G + 0.0722f * P.B) / 255.0f;
			OutPeakDelta = FMath::Max(OutPeakDelta, FMath::Abs(Luma - CornerLuma));
		}
	}

	bool SaveRgbaJpg(const FString& FilePath, int32 Width, int32 Height, const TArray<FColor>& Pixels, int32 Quality = 90)
	{
		if (Pixels.Num() != Width * Height) return false;
		IImageWrapperModule& ImgMod = FModuleManager::LoadModuleChecked<IImageWrapperModule>(TEXT("ImageWrapper"));
		TSharedPtr<IImageWrapper> Wrapper = ImgMod.CreateImageWrapper(EImageFormat::JPEG);
		if (!Wrapper.IsValid()) return false;

		TArray<uint8> RawBytes;
		RawBytes.SetNumUninitialized(Pixels.Num() * 4);
		for (int32 i = 0; i < Pixels.Num(); ++i)
		{
			RawBytes[i * 4 + 0] = Pixels[i].R;
			RawBytes[i * 4 + 1] = Pixels[i].G;
			RawBytes[i * 4 + 2] = Pixels[i].B;
			RawBytes[i * 4 + 3] = 255;
		}
		if (!Wrapper->SetRaw(RawBytes.GetData(), RawBytes.Num(), Width, Height, ERGBFormat::RGBA, 8)) return false;
		const TArray64<uint8>& Compressed = Wrapper->GetCompressed(Quality);
		if (Compressed.Num() == 0) return false;
		IFileManager::Get().MakeDirectory(*FPaths::GetPath(FilePath), true);
		return FFileHelper::SaveArrayToFile(Compressed, *FilePath);
	}
}

void AVFXLiveStudioManager::SetCameraPawn(AVFXStudioCameraPawn* InPawn)
{
	CameraPawn = InPawn;
}

AVFXLiveStudioManager::AVFXLiveStudioManager()
{
	PrimaryActorTick.bCanEverTick = true;

	RootScene = CreateDefaultSubobject<USceneComponent>(TEXT("RootScene"));
	SetRootComponent(RootScene);

	KeyLight = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("KeyLight"));
	KeyLight->SetupAttachment(RootScene);
	KeyLight->SetRelativeRotation(FRotator(-40.0f, -67.5f, 0.0f));
	KeyLight->SetIntensity(2.0f);
	KeyLight->LightColor = FColor::White;
	KeyLight->bTransmission = true;
	KeyLight->SetCastShadows(true);

	FillLight = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("FillLight"));
	FillLight->SetupAttachment(RootScene);
	FillLight->SetRelativeRotation(FRotator(-20.0f, 115.0f, 0.0f));
	FillLight->SetIntensity(0.45f);
	FillLight->LightColor = FColor(242, 247, 255);
	FillLight->bTransmission = true;
	FillLight->SetCastShadows(false);

	AmbientSky = CreateDefaultSubobject<USkyLightComponent>(TEXT("AmbientSky"));
	AmbientSky->SetupAttachment(RootScene);
	AmbientSky->SourceType = ESkyLightSourceType::SLS_SpecifiedCubemap;
	AmbientSky->bLowerHemisphereIsBlack = false;
	AmbientSky->LowerHemisphereColor = FLinearColor(0.42f, 0.45f, 0.50f, 1.0f);
	AmbientSky->Intensity = 0.65f;

	SkyDomeMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("SkyDomeMesh"));
	SkyDomeMesh->SetupAttachment(RootScene);
	SkyDomeMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SkyDomeMesh->SetCastShadow(false);

	StageFloorMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("StageFloorMesh"));
	StageFloorMesh->SetupAttachment(RootScene);
	StageFloorMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	StageSphereMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("StageSphereMesh"));
	StageSphereMesh->SetupAttachment(RootScene);
	StageSphereMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	StagePedestalMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("StagePedestalMesh"));
	StagePedestalMesh->SetupAttachment(RootScene);
	StagePedestalMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	StageBackWallMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("StageBackWallMesh"));
	StageBackWallMesh->SetupAttachment(RootScene);
	StageBackWallMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

void AVFXLiveStudioManager::BeginPlay()
{
	Super::BeginPlay();

	UStaticMesh* PlaneMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
	UStaticMesh* SphereMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	UStaticMesh* CylMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	UMaterialInterface* GridMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/EngineMaterials/WorldGridMaterial.WorldGridMaterial"));
	UMaterialInterface* ShapeMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	UMaterialInterface* EmissiveMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/EngineMaterials/EmissiveMeshMaterial.EmissiveMeshMaterial"));
	CheckerFloorMat = GridMat;

	if (AmbientSky)
	{
		AmbientSky->bLowerHemisphereIsBlack = false;
		AmbientSky->SetLowerHemisphereColor(FLinearColor(0.42f, 0.45f, 0.50f, 1.0f));
		AmbientSky->SetLightColor(FLinearColor::White);
		UTextureCube* NeutralCube = LoadObject<UTextureCube>(nullptr, TEXT("/Engine/EngineResources/GrayLightTextureCube.GrayLightTextureCube"));
		if (!NeutralCube)
		{
			NeutralCube = LoadObject<UTextureCube>(nullptr, TEXT("/Engine/EngineResources/GrayTextureCube.GrayTextureCube"));
		}
		if (NeutralCube)
		{
			AmbientSky->SourceType = ESkyLightSourceType::SLS_SpecifiedCubemap;
			AmbientSky->SetCubemap(NeutralCube);
			AmbientSky->RecaptureSky();
		}
		else
		{
			AmbientSky->SetCubemap(nullptr);
		}
	}

	// Inverted backdrop sphere for smooth Dark / Slate / Light background colors
	if (SphereMesh && SkyDomeMesh)
	{
		SkyDomeMesh->SetStaticMesh(SphereMesh);
		SkyDomeMesh->SetRelativeScale3D(FVector(-120.0f, -120.0f, -120.0f));
		if (UMaterialInterface* SkyBase = EmissiveMat ? EmissiveMat : ShapeMat)
		{
			SkyDomeMat = UMaterialInstanceDynamic::Create(SkyBase, this);
			SkyDomeMesh->SetMaterial(0, SkyDomeMat);
		}
	}

	if (PlaneMesh && StageFloorMesh)
	{
		StageFloorMesh->SetStaticMesh(PlaneMesh);
		StageFloorMesh->SetRelativeLocation(FVector(0.0, 0.0, -2.0));
		StageFloorMesh->SetRelativeScale3D(FVector(16.0, 16.0, 1.0));
		if (ShapeMat)
		{
			FloorMat = UMaterialInstanceDynamic::Create(ShapeMat, this);
			SetAnyColorParam(FloorMat, FLinearColor(0.14f, 0.16f, 0.21f, 1.0f));
		}
		if (GridMat) StageFloorMesh->SetMaterial(0, GridMat);
	}
	if (ShapeMat)
	{
		StagePropMat = UMaterialInstanceDynamic::Create(ShapeMat, this);
		SetAnyColorParam(StagePropMat, FLinearColor(0.46f, 0.49f, 0.54f, 1.0f));
	}
	if (SphereMesh && StageSphereMesh)
	{
		StageSphereMesh->SetStaticMesh(SphereMesh);
		// Position on +Y background side so props stay visible for lighting/shadows without occluding (0,0,0)
		StageSphereMesh->SetRelativeLocation(FVector(165.0, 155.0, 45.0));
		StageSphereMesh->SetRelativeScale3D(FVector(0.85, 0.85, 0.85));
		if (StagePropMat) StageSphereMesh->SetMaterial(0, StagePropMat);
	}
	if (CylMesh && StagePedestalMesh)
	{
		StagePedestalMesh->SetStaticMesh(CylMesh);
		StagePedestalMesh->SetRelativeLocation(FVector(-165.0, 155.0, 42.5));
		StagePedestalMesh->SetRelativeScale3D(FVector(0.68, 0.68, 0.85));
		if (StagePropMat) StagePedestalMesh->SetMaterial(0, StagePropMat);
	}
	if (PlaneMesh && StageBackWallMesh)
	{
		StageBackWallMesh->SetStaticMesh(PlaneMesh);
		StageBackWallMesh->SetRelativeLocation(FVector(0.0, 320.0, 210.0));
		StageBackWallMesh->SetRelativeRotation(FRotator(90.0, 90.0, 0.0));
		StageBackWallMesh->SetRelativeScale3D(FVector(10.0, 4.4, 1.0));
		if (GridMat) StageBackWallMesh->SetMaterial(0, GridMat);
	}

	ApplyEnvironmentVisuals();
}

void AVFXLiveStudioManager::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	bool bAnyPreloading = false;
	for (auto& Pair : Instances)
	{
		FVFXLiveInstanceRecord& Rec = Pair.Value;
		if (!Rec.bPendingPreload) continue;
		--Rec.PreloadWaitFrames;
		const bool bShadersBusy = (GShaderCompilingManager != nullptr) && GShaderCompilingManager->IsCompiling();
		if ((Rec.PreloadWaitFrames <= 0 && !bShadersBusy) || Rec.PreloadWaitFrames <= -120)
		{
			Rec.bPendingPreload = false;
		}
		else
		{
			bAnyPreloading = true;
		}
	}

	if (bAnyPreloading)
	{
		SimTimeSeconds = 0.0f;
		for (auto& Pair : Instances)
		{
			if (ANiagaraActor* Actor = Pair.Value.Actor.Get())
			{
				Actor->SetActorHiddenInGame(true);
				if (UNiagaraComponent* Comp = Actor->GetNiagaraComponent())
				{
					Comp->DeactivateImmediate();
				}
			}
		}
		DrawStudioGridAndGizmo();
		return;
	}

	// Check if preload just finished for newly activated instances
	bool bJustFinishedPreload = false;
	for (auto& Pair : Instances)
	{
		FVFXLiveInstanceRecord& Rec = Pair.Value;
		if (ANiagaraActor* Actor = Rec.Actor.Get())
		{
			if (UNiagaraComponent* Comp = Actor->GetNiagaraComponent())
			{
				if (Rec.bVisible && !Rec.bWaitingDelay && Actor->IsHidden())
				{
					bJustFinishedPreload = true;
					Actor->SetActorHiddenInGame(false);
					Comp->ReinitializeSystem();
					Comp->Activate(true);
					ApplyEmitterVisibility(Comp, Rec.HiddenEmitters);
					Rec.LastSeekAge = -1.0f;
				}
			}
		}
	}
	if (bJustFinishedPreload)
	{
		SimTimeSeconds = 0.0f;
		TSharedRef<FJsonObject> Payload = MakeShared<FJsonObject>();
		Payload->SetBoolField(TEXT("ready"), true);
		Payload->SetNumberField(TEXT("simTime"), 0.0);
		OnStudioBroadcast.Broadcast(TEXT("preloadReady"), JsonToString(Payload));
	}

	bool bLoopWrapped = false;
	if (bIsPlaying && Instances.Num() > 0)
	{
		const float PrevSim = SimTimeSeconds;
		const float Dur = FMath::Max(0.5f, MaxDurationSeconds);
		SimTimeSeconds = FMath::Fmod(SimTimeSeconds + DeltaSeconds * GlobalSpeed, Dur);
		bLoopWrapped = SimTimeSeconds < PrevSim;
	}

	for (auto& Pair : Instances)
	{
		FVFXLiveInstanceRecord& Rec = Pair.Value;
		ANiagaraActor* Actor = Rec.Actor.Get();
		if (!Actor) continue;
		UNiagaraComponent* Comp = Actor->GetNiagaraComponent();
		if (!Comp) continue;

		if (!Rec.bVisible)
		{
			Actor->SetActorHiddenInGame(true);
			continue;
		}

		const float EffectiveDilation = FMath::Max(0.05f, GlobalSpeed * Rec.InstSpeed);
		Actor->CustomTimeDilation = EffectiveDilation;
		Comp->SetCustomTimeDilation(EffectiveDilation);

		if (bIsPlaying)
		{
			if (bLoopWrapped)
			{
				Rec.bWaitingDelay = (Rec.DelaySeconds > 0.01f);
				if (!Rec.bWaitingDelay)
				{
					Actor->SetActorHiddenInGame(false);
					Comp->ReinitializeSystem();
					Comp->Activate(true);
					ApplyEmitterVisibility(Comp, Rec.HiddenEmitters);
				}
			}

			if (Rec.DelaySeconds > 0.01f && SimTimeSeconds < Rec.DelaySeconds)
			{
				if (!Rec.bWaitingDelay)
				{
					Rec.bWaitingDelay = true;
					Comp->DeactivateImmediate();
				}
				Actor->SetActorHiddenInGame(true);
				continue;
			}

			if (Rec.bWaitingDelay && SimTimeSeconds >= Rec.DelaySeconds)
			{
				Rec.bWaitingDelay = false;
				Actor->SetActorHiddenInGame(false);
				Comp->ReinitializeSystem();
				Comp->Activate(true);
				ApplyEmitterVisibility(Comp, Rec.HiddenEmitters);
			}
			else
			{
				Actor->SetActorHiddenInGame(false);
			}

			Comp->SetAgeUpdateMode(ENiagaraAgeUpdateMode::TickDeltaTime);
			Rec.LastSeekAge = -1.0f;
		}
		else
		{
			if (Rec.DelaySeconds > 0.01f && SimTimeSeconds < Rec.DelaySeconds)
			{
				Actor->SetActorHiddenInGame(true);
				continue;
			}
			Actor->SetActorHiddenInGame(false);
			const float TargetAge = FMath::Max(0.02f, (SimTimeSeconds - Rec.DelaySeconds) * Rec.InstSpeed);
			if (!Comp->IsActive() || Rec.LastSeekAge < 0.0f || TargetAge < Rec.LastSeekAge - 0.002f)
			{
				Comp->SetAgeUpdateMode(ENiagaraAgeUpdateMode::DesiredAge);
				Comp->SetSeekDelta(1.0f / 30.0f);
				Comp->ReinitializeSystem();
				Comp->Activate(true);
				ApplyEmitterVisibility(Comp, Rec.HiddenEmitters);
			}
			else
			{
				Comp->SetAgeUpdateMode(ENiagaraAgeUpdateMode::DesiredAge);
				Comp->SetSeekDelta(1.0f / 30.0f);
			}
			Comp->SeekToDesiredAge(TargetAge);
			Rec.LastSeekAge = TargetAge;
		}
	}

	DrawStudioGridAndGizmo();
}

FVector AVFXLiveStudioManager::WebMetersToUeCm(const FVector& WebPos)
{
	return FVector(WebPos.X * 100.0, -WebPos.Z * 100.0, WebPos.Y * 100.0);
}

FVector AVFXLiveStudioManager::UeCmToWebMeters(const FVector& UePos)
{
	return FVector(UePos.X * 0.01, UePos.Z * 0.01, -UePos.Y * 0.01);
}

FRotator AVFXLiveStudioManager::WebRotToUeRot(const FVector& WebRotDeg)
{
	return FRotator(-WebRotDeg.Z, WebRotDeg.Y, WebRotDeg.X);
}

FVector AVFXLiveStudioManager::UeRotToWebRot(const FRotator& UeRot)
{
	return FVector(UeRot.Roll, UeRot.Yaw, -UeRot.Pitch);
}

FVector AVFXLiveStudioManager::WebScaleToUeScale(const FVector& WebScale)
{
	return FVector(FMath::Max(0.02, WebScale.X), FMath::Max(0.02, WebScale.Z), FMath::Max(0.02, WebScale.Y));
}

ANiagaraActor* AVFXLiveStudioManager::SpawnNiagaraInstance(
	const FString& InstanceId,
	const FString& EffectId,
	const FString& AssetPath,
	const FVector& WebPosM,
	const FVector& WebRotDeg,
	const FVector& WebScale,
	bool bIsCompareSlot)
{
	if (FVFXLiveInstanceRecord* Existing = Instances.Find(InstanceId))
	{
		if (Existing->EffectId == EffectId && Existing->AssetPath == AssetPath)
		{
			if (ANiagaraActor* Actor = Existing->Actor.Get())
			{
				Existing->WebPosM = WebPosM;
				Existing->WebRotDeg = WebRotDeg;
				Existing->WebScale = WebScale;
				Actor->SetActorLocationAndRotation(WebMetersToUeCm(WebPosM), WebRotToUeRot(WebRotDeg));
				Actor->SetActorScale3D(WebScaleToUeScale(WebScale));
				return Actor;
			}
		}
		DestroyInstance(InstanceId);
	}

	UNiagaraSystem* System = LoadObject<UNiagaraSystem>(nullptr, *AssetPath);
	if (!System || !GetWorld())
	{
		UE_LOG(LogTemp, Warning, TEXT("[VFXLiveStudio] Failed to load NiagaraSystem %s"), *AssetPath);
		return nullptr;
	}
	System->WaitForCompilationComplete(true, false);
	IStreamingManager::Get().StreamAllResources(0.35f);

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ANiagaraActor* NewActor = GetWorld()->SpawnActor<ANiagaraActor>(
		WebMetersToUeCm(WebPosM),
		WebRotToUeRot(WebRotDeg),
		Params);
	if (!NewActor) return nullptr;

	NewActor->SetActorScale3D(WebScaleToUeScale(WebScale));
	NewActor->SetActorHiddenInGame(true);
	if (UNiagaraComponent* Comp = NewActor->GetNiagaraComponent())
	{
		Comp->SetAllowScalability(false);
		Comp->SetAsset(System);
		Comp->SetForceSolo(true);
		Comp->DeactivateImmediate();
	}

	FVFXLiveInstanceRecord Rec;
	Rec.InstanceId = InstanceId;
	Rec.EffectId = EffectId;
	Rec.AssetPath = AssetPath;
	Rec.Actor = NewActor;
	Rec.WebPosM = WebPosM;
	Rec.WebRotDeg = WebRotDeg;
	Rec.WebScale = WebScale;
	Rec.bIsCompareSlot = bIsCompareSlot;
	Rec.bPendingPreload = true;
	Rec.PreloadWaitFrames = 3;
	Instances.Add(InstanceId, Rec);
	return NewActor;
}

void AVFXLiveStudioManager::DestroyInstance(const FString& InstanceId)
{
	if (FVFXLiveInstanceRecord* Found = Instances.Find(InstanceId))
	{
		if (ANiagaraActor* Actor = Found->Actor.Get())
		{
			Actor->Destroy();
		}
		Instances.Remove(InstanceId);
	}
	if (SelectedInstanceId == InstanceId)
	{
		SelectedInstanceId.Empty();
	}
}

void AVFXLiveStudioManager::ClearAllInstances(bool bIncludeCompare)
{
	TArray<FString> ToRemove;
	for (const auto& Pair : Instances)
	{
		if (bIncludeCompare || !Pair.Value.bIsCompareSlot)
		{
			ToRemove.Add(Pair.Key);
		}
	}
	for (const FString& Id : ToRemove)
	{
		DestroyInstance(Id);
	}
}

TArray<TSharedPtr<FJsonValue>> AVFXLiveStudioManager::ExtractUserParamsJson(const UNiagaraComponent* Comp) const
{
	TArray<TSharedPtr<FJsonValue>> Out;
	if (!Comp) return Out;

	TArray<FNiagaraVariable> Vars;
	if (const UNiagaraSystem* Sys = Comp->GetAsset())
	{
		Sys->GetExposedParameters().GetUserParameters(Vars);
	}
	if (Vars.Num() == 0)
	{
		Comp->GetOverrideParameters().GetParameters(Vars);
	}

	Vars.Sort([](const FNiagaraVariable& A, const FNiagaraVariable& B) { return A.GetName().FastLess(B.GetName()); });

	for (const FNiagaraVariable& Var : Vars)
	{
		const FNiagaraTypeDefinition TypeDef = Var.GetType();
		const FString RawName = Var.GetName().ToString();
		FString DisplayName = RawName;
		DisplayName.RemoveFromStart(TEXT("User."));

		TSharedRef<FJsonObject> Item = MakeShared<FJsonObject>();
		Item->SetStringField(TEXT("name"), RawName);
		Item->SetStringField(TEXT("displayName"), DisplayName);

		if (TypeDef == FNiagaraTypeDefinition::GetFloatDef())
		{
			Item->SetStringField(TEXT("type"), TEXT("float"));
			Item->SetNumberField(TEXT("value"), Round3(ReadLiveParam<float>(Comp, Var, 0.0f)));
			Item->SetNumberField(TEXT("defaultValue"), Round3(ReadDefaultParam<float>(Comp, Var, 0.0f)));
			Out.Add(MakeShared<FJsonValueObject>(Item));
		}
		else if (TypeDef == FNiagaraTypeDefinition::GetIntDef())
		{
			Item->SetStringField(TEXT("type"), TEXT("int"));
			Item->SetNumberField(TEXT("value"), ReadLiveParam<int32>(Comp, Var, 0));
			Item->SetNumberField(TEXT("defaultValue"), ReadDefaultParam<int32>(Comp, Var, 0));
			Out.Add(MakeShared<FJsonValueObject>(Item));
		}
		else if (TypeDef == FNiagaraTypeDefinition::GetBoolDef())
		{
			Item->SetStringField(TEXT("type"), TEXT("bool"));
			Item->SetBoolField(TEXT("value"), ReadLiveParam<FNiagaraBool>(Comp, Var, FNiagaraBool(false)).GetValue());
			Item->SetBoolField(TEXT("defaultValue"), ReadDefaultParam<FNiagaraBool>(Comp, Var, FNiagaraBool(false)).GetValue());
			Out.Add(MakeShared<FJsonValueObject>(Item));
		}
		else if (TypeDef == FNiagaraTypeDefinition::GetVec3Def() || TypeDef == FNiagaraTypeDefinition::GetPositionDef())
		{
			const bool bIsPos = (TypeDef == FNiagaraTypeDefinition::GetPositionDef());
			Item->SetStringField(TEXT("type"), bIsPos ? TEXT("position") : TEXT("vec3"));
			const FVector3f Val = bIsPos
				? FVector3f(ReadLiveParam<FNiagaraPosition>(Comp, Var, FNiagaraPosition()))
				: ReadLiveParam<FVector3f>(Comp, Var, FVector3f::ZeroVector);
			const FVector3f DefVal = bIsPos
				? FVector3f(ReadDefaultParam<FNiagaraPosition>(Comp, Var, FNiagaraPosition()))
				: ReadDefaultParam<FVector3f>(Comp, Var, FVector3f::ZeroVector);
			Item->SetArrayField(TEXT("value"), VecToJsonArray(FVector(Val)));
			Item->SetArrayField(TEXT("defaultValue"), VecToJsonArray(FVector(DefVal)));
			Out.Add(MakeShared<FJsonValueObject>(Item));
		}
		else if (TypeDef == FNiagaraTypeDefinition::GetColorDef())
		{
			Item->SetStringField(TEXT("type"), TEXT("color"));
			const FLinearColor C = ReadLiveParam<FLinearColor>(Comp, Var, FLinearColor::White);
			const FLinearColor DefC = ReadDefaultParam<FLinearColor>(Comp, Var, FLinearColor::White);
			Item->SetArrayField(TEXT("value"), {
				MakeShared<FJsonValueNumber>(Round3(C.R)),
				MakeShared<FJsonValueNumber>(Round3(C.G)),
				MakeShared<FJsonValueNumber>(Round3(C.B)),
				MakeShared<FJsonValueNumber>(Round3(C.A))
			});
			Item->SetArrayField(TEXT("defaultValue"), {
				MakeShared<FJsonValueNumber>(Round3(DefC.R)),
				MakeShared<FJsonValueNumber>(Round3(DefC.G)),
				MakeShared<FJsonValueNumber>(Round3(DefC.B)),
				MakeShared<FJsonValueNumber>(Round3(DefC.A))
			});
			Out.Add(MakeShared<FJsonValueObject>(Item));
		}
	}
	return Out;
}

bool AVFXLiveStudioManager::ApplyUserParam(UNiagaraComponent* Comp, const FString& ParamName, const FString& ParamType, const TSharedPtr<FJsonValue>& Val)
{
	if (!Comp || !Val.IsValid()) return false;
	const FName VarName(*ParamName);

	if (ParamType == TEXT("float"))
	{
		Comp->SetVariableFloat(VarName, static_cast<float>(Val->AsNumber()));
		return true;
	}
	if (ParamType == TEXT("int"))
	{
		Comp->SetVariableInt(VarName, static_cast<int32>(Val->AsNumber()));
		return true;
	}
	if (ParamType == TEXT("bool"))
	{
		Comp->SetVariableBool(VarName, Val->AsBool());
		return true;
	}
	if (ParamType == TEXT("vec3") || ParamType == TEXT("position"))
	{
		const FVector V = JsonArrayToVec(Val->AsArray(), FVector::ZeroVector);
		if (ParamType == TEXT("position")) Comp->SetVariablePosition(VarName, V);
		else Comp->SetVariableVec3(VarName, V);
		return true;
	}
	if (ParamType == TEXT("color"))
	{
		const TArray<TSharedPtr<FJsonValue>>& Arr = Val->AsArray();
		if (Arr.Num() >= 3)
		{
			const FLinearColor C(
				static_cast<float>(Arr[0]->AsNumber()),
				static_cast<float>(Arr[1]->AsNumber()),
				static_cast<float>(Arr[2]->AsNumber()),
				Arr.Num() >= 4 ? static_cast<float>(Arr[3]->AsNumber()) : 1.0f);
			Comp->SetVariableLinearColor(VarName, C);
			return true;
		}
	}
	return false;
}

void AVFXLiveStudioManager::ResetUserParams(UNiagaraComponent* Comp)
{
	if (!Comp || !Comp->GetAsset()) return;
	TArray<FNiagaraVariable> Vars;
	Comp->GetAsset()->GetExposedParameters().GetUserParameters(Vars);
	for (const FNiagaraVariable& Var : Vars)
	{
		const FNiagaraTypeDefinition TypeDef = Var.GetType();
		const FName VarName = Var.GetName();
		if (TypeDef == FNiagaraTypeDefinition::GetFloatDef())
		{
			Comp->SetVariableFloat(VarName, ReadDefaultParam<float>(Comp, Var, 0.0f));
		}
		else if (TypeDef == FNiagaraTypeDefinition::GetIntDef())
		{
			Comp->SetVariableInt(VarName, ReadDefaultParam<int32>(Comp, Var, 0));
		}
		else if (TypeDef == FNiagaraTypeDefinition::GetBoolDef())
		{
			Comp->SetVariableBool(VarName, ReadDefaultParam<FNiagaraBool>(Comp, Var, FNiagaraBool(false)).GetValue());
		}
		else if (TypeDef == FNiagaraTypeDefinition::GetVec3Def())
		{
			Comp->SetVariableVec3(VarName, FVector(ReadDefaultParam<FVector3f>(Comp, Var, FVector3f::ZeroVector)));
		}
		else if (TypeDef == FNiagaraTypeDefinition::GetPositionDef())
		{
			Comp->SetVariablePosition(VarName, FVector(ReadDefaultParam<FNiagaraPosition>(Comp, Var, FNiagaraPosition())));
		}
		else if (TypeDef == FNiagaraTypeDefinition::GetColorDef())
		{
			Comp->SetVariableLinearColor(VarName, ReadDefaultParam<FLinearColor>(Comp, Var, FLinearColor::White));
		}
	}
}

void AVFXLiveStudioManager::ApplyEnvironmentVisuals()
{
	// Stage/Backdrop objects removed per clean 3D studio spec; only optional 3D-only refraction sphere
	if (StageFloorMesh) StageFloorMesh->SetVisibility(false);
	if (StagePedestalMesh) StagePedestalMesh->SetVisibility(false);
	if (StageBackWallMesh) StageBackWallMesh->SetVisibility(false);
	if (StageSphereMesh)
	{
		StageSphereMesh->SetVisibility(bShowRefractionProp);
		if (bShowRefractionProp)
		{
			StageSphereMesh->SetRelativeLocation(FVector(-65.0, 65.0, 45.0));
			StageSphereMesh->SetRelativeScale3D(FVector(0.65, 0.65, 0.65));
			StageSphereMesh->SetMaterial(0, CheckerFloorMat.Get() ? CheckerFloorMat.Get() : static_cast<UMaterialInterface*>(StagePropMat.Get()));
		}
	}

	FLinearColor BgCol(0.008f, 0.012f, 0.025f, 1.0f);
	if (ThemeMode == TEXT("slate")) BgCol = FLinearColor(0.09f, 0.12f, 0.17f, 1.0f);
	else if (ThemeMode == TEXT("light")) BgCol = FLinearColor(0.46f, 0.54f, 0.66f, 1.0f);

	if (SkyDomeMesh)
	{
		SkyDomeMesh->SetVisibility(ThemeMode != TEXT("dark"));
		if (SkyDomeMat)
		{
			SetAnyColorParam(SkyDomeMat, BgCol);
		}
	}
	if (CameraPawn.IsValid())
	{
		CameraPawn->SetBackgroundClearColor(BgCol);
	}
	if (KeyLight)
	{
		KeyLight->SetIntensity(ThemeMode == TEXT("light") ? 2.8f : 2.0f);
	}
	if (FillLight)
	{
		FillLight->SetIntensity(ThemeMode == TEXT("light") ? 0.7f : 0.45f);
	}
	if (AmbientSky)
	{
		AmbientSky->SetIntensity(ThemeMode == TEXT("light") ? 0.95f : 0.65f);
	}
}

void AVFXLiveStudioManager::ApplyEmitterVisibility(UNiagaraComponent* Comp, const TSet<FString>& HiddenEmitters) const
{
	if (!Comp) return;
	const UNiagaraSystem* Sys = Comp->GetAsset();
	if (!Sys) return;
	for (const FNiagaraEmitterHandle& Handle : Sys->GetEmitterHandles())
	{
		const FName EmName = Handle.GetName();
		const FString EmStr = EmName.ToString();
		const bool bEnable = Handle.GetIsEnabled() && !HiddenEmitters.Contains(EmStr);
		Comp->SetEmitterEnable(EmName, bEnable);
	}
}

void AVFXLiveStudioManager::ApplyInstanceProps(FVFXLiveInstanceRecord& Rec, const TSharedPtr<FJsonObject>& Obj)
{
	if (!Obj.IsValid()) return;
	double NumVal = 0.0;
	bool BoolVal = true;
	if (Obj->TryGetNumberField(TEXT("speed"), NumVal)) Rec.InstSpeed = FMath::Max(0.05f, static_cast<float>(NumVal));
	if (Obj->TryGetNumberField(TEXT("delaySeconds"), NumVal)) Rec.DelaySeconds = FMath::Clamp(static_cast<float>(NumVal), 0.0f, 10.0f);
	if (Obj->TryGetBoolField(TEXT("visible"), BoolVal)) Rec.bVisible = BoolVal;
	if (Obj->TryGetNumberField(TEXT("emissiveBoost"), NumVal)) Rec.EmissiveBoost = FMath::Clamp(static_cast<float>(NumVal), 0.1f, 5.0f);

	FString HexStr;
	if (Obj->TryGetStringField(TEXT("tintColor"), HexStr) && !HexStr.IsEmpty())
	{
		Rec.TintColor = FColor::FromHex(HexStr).ReinterpretAsLinear();
	}

	const TArray<TSharedPtr<FJsonValue>>* HiddenArr = nullptr;
	if (Obj->TryGetArrayField(TEXT("hiddenEmitterIds"), HiddenArr))
	{
		Rec.HiddenEmitters.Empty();
		for (const TSharedPtr<FJsonValue>& H : *HiddenArr)
		{
			FString IdStr;
			if (H->TryGetString(IdStr) && !IdStr.IsEmpty())
			{
				Rec.HiddenEmitters.Add(IdStr);
			}
		}
		if (ANiagaraActor* Actor = Rec.Actor.Get())
		{
			ApplyEmitterVisibility(Actor->GetNiagaraComponent(), Rec.HiddenEmitters);
		}
	}
}

void AVFXLiveStudioManager::UpdateSelectedPostProcessLook()
{
	if (!CameraPawn.IsValid()) return;
	const FVFXLiveInstanceRecord* Rec = Instances.Find(SelectedInstanceId);
	if (!Rec)
	{
		for (const auto& Pair : Instances)
		{
			if (!Pair.Value.bIsCompareSlot)
			{
				Rec = &Pair.Value;
				break;
			}
		}
	}
	if (Rec)
	{
		CameraPawn->SetPostProcessLook(Rec->TintColor, Rec->EmissiveBoost);
	}
	else
	{
		CameraPawn->SetPostProcessLook(FLinearColor::White, 1.0f);
	}
}

void AVFXLiveStudioManager::DrawStudioGridAndGizmo()
{
	UWorld* World = GetWorld();
	if (!World) return;

	if (bShowGrid)
	{
		const FColor MinorCol = ThemeMode == TEXT("light") ? FColor(120, 134, 150) : FColor(30, 41, 59);
		const FColor MajorCol = ThemeMode == TEXT("light") ? FColor(71, 85, 105) : FColor(45, 95, 130);
		for (int32 i = -6; i <= 6; ++i)
		{
			const float Coord = static_cast<float>(i) * 100.0f;
			const FColor Col = (i == 0) ? MajorCol : MinorCol;
			const float Thickness = (i == 0) ? 0.75f : 0.40f;
			DrawDebugLine(World, FVector(-600.0f, Coord, 0.0f), FVector(600.0f, Coord, 0.0f), Col, false, -1.0f, 0, Thickness);
			DrawDebugLine(World, FVector(Coord, -600.0f, 0.0f), FVector(Coord, 600.0f, 0.0f), Col, false, -1.0f, 0, Thickness);
		}
	}

	if (bShowHitbox)
	{
		for (const auto& Pair : Instances)
		{
			const FVFXLiveInstanceRecord& Rec = Pair.Value;
			if (!Rec.bVisible || Rec.bIsCompareSlot) continue;
			if (const ANiagaraActor* Actor = Rec.Actor.Get())
			{
				const UNiagaraComponent* Comp = Actor->GetNiagaraComponent();
				bool bDrewParticles = false;
				if (Comp)
				{
					FNiagaraSystemInstanceControllerConstPtr Controller = Comp->GetSystemInstanceController();
					if (const FNiagaraSystemInstance* SysInst = Controller.IsValid() ? Controller->GetSystemInstance_Unsafe() : nullptr)
					{
						const FTransform ActorTf = Actor->GetActorTransform();
						for (const FNiagaraEmitterInstanceRef& EmitInst : SysInst->GetEmitters())
						{
							if (EmitInst->IsDisabled()) continue;
							const FNiagaraDataSet& DS = EmitInst->GetParticleData();
							if (DS.GetSimTarget() != ENiagaraSimTarget::CPUSim) continue;
							const FNiagaraDataBuffer* Buf = DS.GetCurrentData();
							if (!Buf || Buf->GetFloatBuffer().Num() == 0) continue;
							const int32 NumP = static_cast<int32>(Buf->GetNumInstances());
							if (NumP <= 0) continue;

							const auto PosReader = FNiagaraDataSetAccessor<FNiagaraPosition>::CreateReader(DS, FName(TEXT("Position")));
							const auto SizeReader = FNiagaraDataSetAccessor<FVector2f>::CreateReader(DS, FName(TEXT("SpriteSize")));
							if (!PosReader.IsValid()) continue;

							const FVersionedNiagaraEmitterData* EmitData = EmitInst->GetCachedEmitterData();
							const bool bLocal = EmitData ? EmitData->bLocalSpace : false;
							const int32 Step = FMath::Max(1, NumP / 128);
							for (int32 i = 0; i < NumP; i += Step)
							{
								const FNiagaraPosition RawPos = PosReader.GetSafe(i, FNiagaraPosition(ForceInit));
								FVector WorldPos(RawPos.X, RawPos.Y, RawPos.Z);
								if (bLocal) WorldPos = ActorTf.TransformPosition(WorldPos);
								const FVector2f Sz = SizeReader.IsValid() ? SizeReader.GetSafe(i, FVector2f(16.0f, 16.0f)) : FVector2f(16.0f, 16.0f);
								const float Half = FMath::Clamp(FMath::Max(FMath::Abs(Sz.X), FMath::Abs(Sz.Y)) * 0.5f, 4.5f, 40.0f);
								DrawDebugBox(World, WorldPos, FVector(Half), FColor(56, 189, 248), false, -1.0f, 0, 1.2f);
								bDrewParticles = true;
							}
						}
					}
				}
				if (!bDrewParticles && Comp)
				{
					const FBox Box = Comp->Bounds.GetBox();
					if (Box.IsValid && Box.GetExtent().SizeSquared() > 1.0)
					{
						DrawDebugBox(World, Box.GetCenter(), Box.GetExtent(), FColor(56, 189, 248), false, -1.0f, 0, 1.5f);
					}
				}
			}
		}
	}

	if (GizmoMode != TEXT("off") && !SelectedInstanceId.IsEmpty())
	{
		if (const FVFXLiveInstanceRecord* Rec = Instances.Find(SelectedInstanceId))
		{
			if (const ANiagaraActor* Actor = Rec->Actor.Get())
			{
				const FVector Pos = Actor->GetActorLocation();
				const float AxisLen = 95.0f;
				const FColor ColX = (DragAxis == 0) ? FColor::Yellow : FColor(248, 113, 113);
				const FColor ColZ = (DragAxis == 1) ? FColor::Yellow : FColor(74, 222, 128); // Web Y = UE Z
				const FColor ColY = (DragAxis == 2) ? FColor::Yellow : FColor(96, 165, 250); // Web Z = -UE Y

				DrawDebugDirectionalArrow(World, Pos, Pos + FVector(AxisLen, 0.0f, 0.0f), 14.0f, ColX, false, -1.0f, 0, 3.0f);
				DrawDebugDirectionalArrow(World, Pos, Pos + FVector(0.0f, 0.0f, AxisLen), 14.0f, ColZ, false, -1.0f, 0, 3.0f);
				DrawDebugDirectionalArrow(World, Pos, Pos + FVector(0.0f, -AxisLen, 0.0f), 14.0f, ColY, false, -1.0f, 0, 3.0f);
				DrawDebugSphere(World, Pos, 3.5f, 8, FColor::White, false, -1.0f, 0, 1.0f);
			}
		}
	}
}

void AVFXLiveStudioManager::HandleGizmoPointer(const FString& Phase, float U, float V, float Aspect, float Dx, float Dy)
{
	AVFXStudioCameraPawn* Cam = CameraPawn.Get();
	if (!Cam) return;

	FVector RayOrigin, RayDir;
	if (!Cam->ScreenUVToWorldRay(U, V, Aspect, RayOrigin, RayDir)) return;

	if (Phase == TEXT("down"))
	{
		DragAxis = -1;
		// 1. Test Gizmo axis handles on selected instance
		if (GizmoMode != TEXT("off") && !SelectedInstanceId.IsEmpty())
		{
			if (const FVFXLiveInstanceRecord* Rec = Instances.Find(SelectedInstanceId))
			{
				if (const ANiagaraActor* Actor = Rec->Actor.Get())
				{
					const FVector Pos = Actor->GetActorLocation();
					const FVector AxisDirs[3] = { FVector(1, 0, 0), FVector(0, 0, 1), FVector(0, -1, 0) };
					float BestDistSq = 28.0f * 28.0f;
					int32 BestAxis = -1;
					for (int32 Ax = 0; Ax < 3; ++Ax)
					{
						float Param = 0.0f;
						const float DistSq = RayToSegmentDistSq(RayOrigin, RayDir, Pos, Pos + AxisDirs[Ax] * 95.0f, Param);
						if (DistSq < BestDistSq && Param > 0.12f)
						{
							BestDistSq = DistSq;
							BestAxis = Ax;
						}
					}
					if (BestAxis >= 0)
					{
						DragAxis = BestAxis;
						DragOriginWorld = Pos;
						DragInitialWebPos = Rec->WebPosM;
						DragInitialWebRot = Rec->WebRotDeg;
						DragInitialWebScale = Rec->WebScale;
						const FVector CamDir = Cam->GetActorForwardVector();
						const FVector AxisDir = AxisDirs[BestAxis];
						DragPlaneNormal = FVector::CrossProduct(AxisDir, FVector::CrossProduct(CamDir, AxisDir)).GetSafeNormal();
						if (DragPlaneNormal.IsNearlyZero()) DragPlaneNormal = FVector::UpVector;
						const float Denom = FVector::DotProduct(RayDir, DragPlaneNormal);
						if (FMath::Abs(Denom) > 1e-4f)
						{
							const float T = FVector::DotProduct(DragOriginWorld - RayOrigin, DragPlaneNormal) / Denom;
							DragInitialHit = RayOrigin + RayDir * T;
						}
						return;
					}
				}
			}
		}

		// 2. Otherwise hit-test actors for selection
		float BestT = MAX_flt;
		FString PickedId;
		for (const auto& Pair : Instances)
		{
			if (Pair.Value.bIsCompareSlot || !Pair.Value.bVisible) continue;
			const ANiagaraActor* Actor = Pair.Value.Actor.Get();
			if (!Actor) continue;
			const FVector Center = Actor->GetActorLocation();
			const float T = FVector::DotProduct(Center - RayOrigin, RayDir);
			if (T > 0.0f)
			{
				const FVector Closest = RayOrigin + RayDir * T;
				if ((Closest - Center).SizeSquared() < 80.0f * 80.0f && T < BestT)
				{
					BestT = T;
					PickedId = Pair.Key;
				}
			}
		}
		if (!PickedId.IsEmpty() && PickedId != SelectedInstanceId)
		{
			SelectedInstanceId = PickedId;
			BroadcastSelectionChanged(PickedId);
		}
	}
	else if (Phase == TEXT("move") && DragAxis >= 0)
	{
		FVFXLiveInstanceRecord* Rec = Instances.Find(SelectedInstanceId);
		if (!Rec) return;
		ANiagaraActor* Actor = Rec->Actor.Get();
		if (!Actor) return;

		const float Denom = FVector::DotProduct(RayDir, DragPlaneNormal);
		if (FMath::Abs(Denom) < 1e-4f) return;
		const float T = FVector::DotProduct(DragOriginWorld - RayOrigin, DragPlaneNormal) / Denom;
		const FVector CurHit = RayOrigin + RayDir * T;
		const FVector AxisDirs[3] = { FVector(1, 0, 0), FVector(0, 0, 1), FVector(0, -1, 0) };
		const float DeltaCm = static_cast<float>(FVector::DotProduct(CurHit - DragInitialHit, AxisDirs[DragAxis]));

		if (GizmoMode == TEXT("translate"))
		{
			const FVector NewUePos = DragOriginWorld + AxisDirs[DragAxis] * DeltaCm;
			Rec->WebPosM = UeCmToWebMeters(NewUePos);
			Actor->SetActorLocation(NewUePos);
		}
		else if (GizmoMode == TEXT("rotate"))
		{
			FVector NewRot = DragInitialWebRot;
			NewRot[DragAxis] += DeltaCm * 0.65;
			Rec->WebRotDeg = NewRot;
			Actor->SetActorRotation(WebRotToUeRot(NewRot));
		}
		else if (GizmoMode == TEXT("scale"))
		{
			FVector NewScale = DragInitialWebScale;
			NewScale[DragAxis] = FMath::Max(0.05, DragInitialWebScale[DragAxis] + DeltaCm * 0.01);
			Rec->WebScale = NewScale;
			Actor->SetActorScale3D(WebScaleToUeScale(NewScale));
		}
		BroadcastTransformUpdate(*Rec, false);
	}
	else if (Phase == TEXT("move") && DragAxis < 0)
	{
		Cam->OrbitDelta(Dx, Dy);
	}
	else if (Phase == TEXT("up") && DragAxis >= 0)
	{
		DragAxis = -1;
		if (const FVFXLiveInstanceRecord* Rec = Instances.Find(SelectedInstanceId))
		{
			BroadcastTransformUpdate(*Rec, true);
		}
	}
}

void AVFXLiveStudioManager::BroadcastTransformUpdate(const FVFXLiveInstanceRecord& Rec, bool bCommitted)
{
	TSharedRef<FJsonObject> Payload = MakeShared<FJsonObject>();
	Payload->SetStringField(TEXT("instanceId"), Rec.InstanceId);
	Payload->SetArrayField(TEXT("position"), VecToJsonArray(Rec.WebPosM));
	Payload->SetArrayField(TEXT("rotationDeg"), VecToJsonArray(Rec.WebRotDeg));
	Payload->SetArrayField(TEXT("scale"), VecToJsonArray(Rec.WebScale));
	Payload->SetBoolField(TEXT("committed"), bCommitted);
	OnStudioBroadcast.Broadcast(TEXT("transformUpdated"), JsonToString(Payload));
}

void AVFXLiveStudioManager::BroadcastSelectionChanged(const FString& InstanceId)
{
	TSharedRef<FJsonObject> Payload = MakeShared<FJsonObject>();
	Payload->SetStringField(TEXT("selectedInstanceId"), InstanceId);
	OnStudioBroadcast.Broadcast(TEXT("selectionChanged"), JsonToString(Payload));
}

TSharedRef<FJsonObject> AVFXLiveStudioManager::BuildStateJson() const
{
	TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
	Root->SetStringField(TEXT("selectedInstanceId"), SelectedInstanceId);
	Root->SetStringField(TEXT("gizmoMode"), GizmoMode);
	Root->SetStringField(TEXT("theme"), ThemeMode);
	Root->SetStringField(TEXT("stageMode"), StageMode);
	Root->SetBoolField(TEXT("showGrid"), bShowGrid);
	Root->SetBoolField(TEXT("isPlaying"), bIsPlaying);
	bool bPreloading = false;
	for (const auto& Pair : Instances)
	{
		if (Pair.Value.bPendingPreload) { bPreloading = true; break; }
	}
	Root->SetBoolField(TEXT("preloading"), bPreloading);
	Root->SetNumberField(TEXT("speed"), GlobalSpeed);
	Root->SetNumberField(TEXT("simTime"), Round3(SimTimeSeconds));

	TArray<TSharedPtr<FJsonValue>> Arr;
	for (const auto& Pair : Instances)
	{
		if (Pair.Value.bIsCompareSlot) continue;
		const FVFXLiveInstanceRecord& Rec = Pair.Value;
		TSharedRef<FJsonObject> Item = MakeShared<FJsonObject>();
		Item->SetStringField(TEXT("instanceId"), Rec.InstanceId);
		Item->SetStringField(TEXT("effectId"), Rec.EffectId);
		Item->SetArrayField(TEXT("position"), VecToJsonArray(Rec.WebPosM));
		Item->SetArrayField(TEXT("rotationDeg"), VecToJsonArray(Rec.WebRotDeg));
		Item->SetArrayField(TEXT("scale"), VecToJsonArray(Rec.WebScale));
		Item->SetBoolField(TEXT("visible"), Rec.bVisible);
		if (const ANiagaraActor* Actor = Rec.Actor.Get())
		{
			Item->SetArrayField(TEXT("userParams"), ExtractUserParamsJson(Actor->GetNiagaraComponent()));
		}
		Arr.Add(MakeShared<FJsonValueObject>(Item));
	}
	Root->SetArrayField(TEXT("instances"), Arr);
	return Root;
}

TSharedRef<FJsonObject> AVFXLiveStudioManager::ExecuteCommand(const TSharedPtr<FJsonObject>& CmdObj)
{
	TSharedRef<FJsonObject> Resp = MakeShared<FJsonObject>();
	if (!CmdObj.IsValid())
	{
		Resp->SetBoolField(TEXT("ok"), false);
		return Resp;
	}

	FString Action;
	CmdObj->TryGetStringField(TEXT("action"), Action);

	if (Action == TEXT("spawn") || Action == TEXT("updateInstance"))
	{
		FString InstanceId, EffectId, AssetPath;
		CmdObj->TryGetStringField(TEXT("instanceId"), InstanceId);
		CmdObj->TryGetStringField(TEXT("effectId"), EffectId);
		CmdObj->TryGetStringField(TEXT("assetPath"), AssetPath);

		FVector Pos = FVector::ZeroVector;
		FVector Rot = FVector::ZeroVector;
		FVector Scale = FVector::OneVector;
		const TArray<TSharedPtr<FJsonValue>>* ArrPtr = nullptr;
		if (CmdObj->TryGetArrayField(TEXT("position"), ArrPtr)) Pos = JsonArrayToVec(*ArrPtr, Pos);
		if (CmdObj->TryGetArrayField(TEXT("rotationDeg"), ArrPtr)) Rot = JsonArrayToVec(*ArrPtr, Rot);
		if (CmdObj->TryGetArrayField(TEXT("scale"), ArrPtr)) Scale = JsonArrayToVec(*ArrPtr, Scale);

		if (ANiagaraActor* Actor = SpawnNiagaraInstance(InstanceId, EffectId, AssetPath, Pos, Rot, Scale))
		{
			if (FVFXLiveInstanceRecord* Rec = Instances.Find(InstanceId))
			{
				ApplyInstanceProps(*Rec, CmdObj);
			}
			SelectedInstanceId = InstanceId;
			UpdateSelectedPostProcessLook();
			Resp->SetArrayField(TEXT("userParams"), ExtractUserParamsJson(Actor->GetNiagaraComponent()));
		}
	}
	else if (Action == TEXT("syncScene"))
	{
		const TArray<TSharedPtr<FJsonValue>>* InstArr = nullptr;
		TSet<FString> WantedIds;
		FString PrimaryEffectId;

		// Pre-collect wanted IDs & remove stale actors FIRST so deleted/replaced effects vanish immediately
		if (CmdObj->TryGetArrayField(TEXT("instances"), InstArr))
		{
			for (const TSharedPtr<FJsonValue>& V : *InstArr)
			{
				const TSharedPtr<FJsonObject> Obj = V->AsObject();
				if (!Obj.IsValid()) continue;
				FString InstanceId, EffectId, AssetPath;
				Obj->TryGetStringField(TEXT("instanceId"), InstanceId);
				Obj->TryGetStringField(TEXT("effectId"), EffectId);
				Obj->TryGetStringField(TEXT("assetPath"), AssetPath);
				if (InstanceId.IsEmpty() || AssetPath.IsEmpty()) continue;
				WantedIds.Add(InstanceId);
				if (PrimaryEffectId.IsEmpty()) PrimaryEffectId = EffectId;
			}
		}

		TArray<FString> ToDelete;
		for (const auto& Pair : Instances)
		{
			if (!Pair.Value.bIsCompareSlot && !WantedIds.Contains(Pair.Key))
			{
				ToDelete.Add(Pair.Key);
			}
		}
		for (const FString& Id : ToDelete) DestroyInstance(Id);

		const bool bPrimaryChanged = !PrimaryEffectId.IsEmpty() && PrimaryEffectId != LastAutoFramedEffectId;
		if (bPrimaryChanged)
		{
			SimTimeSeconds = 0.0f;
		}

		if (InstArr)
		{
			for (const TSharedPtr<FJsonValue>& V : *InstArr)
			{
				const TSharedPtr<FJsonObject> Obj = V->AsObject();
				if (!Obj.IsValid()) continue;
				FString InstanceId, EffectId, AssetPath;
				Obj->TryGetStringField(TEXT("instanceId"), InstanceId);
				Obj->TryGetStringField(TEXT("effectId"), EffectId);
				Obj->TryGetStringField(TEXT("assetPath"), AssetPath);
				if (InstanceId.IsEmpty() || AssetPath.IsEmpty()) continue;

				FVector Pos = FVector::ZeroVector, Rot = FVector::ZeroVector, Scale = FVector::OneVector;
				const TArray<TSharedPtr<FJsonValue>>* ArrPtr = nullptr;
				if (Obj->TryGetArrayField(TEXT("position"), ArrPtr)) Pos = JsonArrayToVec(*ArrPtr, Pos);
				if (Obj->TryGetArrayField(TEXT("rotationDeg"), ArrPtr)) Rot = JsonArrayToVec(*ArrPtr, Rot);
				if (Obj->TryGetArrayField(TEXT("scale"), ArrPtr)) Scale = JsonArrayToVec(*ArrPtr, Scale);

				if (ANiagaraActor* Actor = SpawnNiagaraInstance(InstanceId, EffectId, AssetPath, Pos, Rot, Scale))
				{
					if (FVFXLiveInstanceRecord* Rec = Instances.Find(InstanceId))
					{
						ApplyInstanceProps(*Rec, Obj);
					}
					if (UNiagaraComponent* Comp = Actor->GetNiagaraComponent())
					{
						const TArray<TSharedPtr<FJsonValue>>* ParamsArr = nullptr;
						if (Obj->TryGetArrayField(TEXT("userParams"), ParamsArr))
						{
							for (const TSharedPtr<FJsonValue>& PVal : *ParamsArr)
							{
								const TSharedPtr<FJsonObject> PObj = PVal->AsObject();
								if (!PObj.IsValid()) continue;
								FString PName, PType;
								if (PObj->TryGetStringField(TEXT("name"), PName) && PObj->TryGetStringField(TEXT("type"), PType))
								{
									ApplyUserParam(Comp, PName, PType, PObj->TryGetField(TEXT("value")));
								}
							}
						}
					}
				}
			}
		}

		FString SelId, Giz;
		if (CmdObj->TryGetStringField(TEXT("selectedInstanceId"), SelId)) SelectedInstanceId = SelId;
		if (CmdObj->TryGetStringField(TEXT("gizmoMode"), Giz)) GizmoMode = Giz;
		UpdateSelectedPostProcessLook();

		if (bPrimaryChanged && CameraPawn.IsValid())
		{
			LastAutoFramedEffectId = PrimaryEffectId;
			const TSharedPtr<FJsonObject>* FocusObj = nullptr;
			if (CmdObj->TryGetObjectField(TEXT("focusBounds"), FocusObj) && FocusObj && (*FocusObj).IsValid())
			{
				const TArray<TSharedPtr<FJsonValue>>* MinArr = nullptr;
				const TArray<TSharedPtr<FJsonValue>>* MaxArr = nullptr;
				if ((*FocusObj)->TryGetArrayField(TEXT("min"), MinArr) && (*FocusObj)->TryGetArrayField(TEXT("max"), MaxArr))
				{
					const FVector UeA = WebMetersToUeCm(JsonArrayToVec(*MinArr, FVector(-1.0, 0.0, -1.0)));
					const FVector UeB = WebMetersToUeCm(JsonArrayToVec(*MaxArr, FVector(1.0, 1.5, 1.0)));
					const FVector MinPt(FMath::Min(UeA.X, UeB.X), FMath::Min(UeA.Y, UeB.Y), FMath::Min(UeA.Z, UeB.Z));
					const FVector MaxPt(FMath::Max(UeA.X, UeB.X), FMath::Max(UeA.Y, UeB.Y), FMath::Max(UeA.Z, UeB.Z));
					const FBox Box(MinPt, MaxPt);
					const float RadiusCm = static_cast<float>(Box.GetExtent().Size());
					if (StageFloorMesh)
					{
						const float FloorScale = FMath::Clamp(RadiusCm / 48.0f, 6.0f, 18.0f);
						StageFloorMesh->SetRelativeScale3D(FVector(FloorScale, FloorScale, 1.0));
					}
					CameraPawn->FocusOnWorldPoint(Box.GetCenter(), RadiusCm);
				}
			}
		}
	}
	else if (Action == TEXT("removeInstance"))
	{
		FString InstanceId;
		if (CmdObj->TryGetStringField(TEXT("instanceId"), InstanceId)) DestroyInstance(InstanceId);
	}
	else if (Action == TEXT("clearScene"))
	{
		ClearAllInstances(true);
		LastAutoFramedEffectId.Empty();
	}
	else if (Action == TEXT("setUserParam"))
	{
		FString InstanceId, Name, Type;
		if (CmdObj->TryGetStringField(TEXT("instanceId"), InstanceId) &&
			CmdObj->TryGetStringField(TEXT("name"), Name) &&
			CmdObj->TryGetStringField(TEXT("type"), Type))
		{
			if (const FVFXLiveInstanceRecord* Rec = Instances.Find(InstanceId))
			{
				if (ANiagaraActor* Actor = Rec->Actor.Get())
				{
					ApplyUserParam(Actor->GetNiagaraComponent(), Name, Type, CmdObj->TryGetField(TEXT("value")));
				}
			}
		}
	}
	else if (Action == TEXT("resetUserParams"))
	{
		FString InstanceId;
		if (CmdObj->TryGetStringField(TEXT("instanceId"), InstanceId))
		{
			if (const FVFXLiveInstanceRecord* Rec = Instances.Find(InstanceId))
			{
				if (ANiagaraActor* Actor = Rec->Actor.Get())
				{
					ResetUserParams(Actor->GetNiagaraComponent());
					Resp->SetArrayField(TEXT("userParams"), ExtractUserParamsJson(Actor->GetNiagaraComponent()));
				}
			}
		}
	}
	else if (Action == TEXT("setPlayback"))
	{
		const bool bWasPlaying = bIsPlaying;
		bool bPlay = bIsPlaying;
		double Spd = GlobalSpeed;
		double SeekT = 0.0;
		bool bRestart = false;
		if (CmdObj->TryGetBoolField(TEXT("isPlaying"), bPlay)) bIsPlaying = bPlay;
		if (CmdObj->TryGetNumberField(TEXT("speed"), Spd)) GlobalSpeed = FMath::Max(0.05f, static_cast<float>(Spd));
		if (CmdObj->TryGetNumberField(TEXT("maxDuration"), Spd)) MaxDurationSeconds = FMath::Max(0.5f, static_cast<float>(Spd));
		if (CmdObj->TryGetBoolField(TEXT("restart"), bRestart) && bRestart)
		{
			SimTimeSeconds = 0.0f;
			for (auto& Pair : Instances)
			{
				FVFXLiveInstanceRecord& Rec = Pair.Value;
				Rec.bWaitingDelay = (Rec.DelaySeconds > 0.01f);
				Rec.LastSeekAge = -1.0f;
				if (ANiagaraActor* Actor = Rec.Actor.Get())
				{
					UNiagaraComponent* Comp = Actor->GetNiagaraComponent();
					if (Rec.bWaitingDelay)
					{
						Actor->SetActorHiddenInGame(true);
						if (Comp) Comp->DeactivateImmediate();
					}
					else
					{
						Actor->SetActorHiddenInGame(!Rec.bVisible);
						if (Comp && Rec.bVisible)
						{
							Comp->SetAgeUpdateMode(bIsPlaying ? ENiagaraAgeUpdateMode::TickDeltaTime : ENiagaraAgeUpdateMode::DesiredAge);
							Comp->ReinitializeSystem();
							Comp->Activate(true);
							ApplyEmitterVisibility(Comp, Rec.HiddenEmitters);
						}
					}
				}
			}
		}
		else if (CmdObj->TryGetNumberField(TEXT("seekTime"), SeekT))
		{
			SimTimeSeconds = static_cast<float>(SeekT);
		}
		else if (!bWasPlaying && bIsPlaying)
		{
			for (auto& Pair : Instances)
			{
				FVFXLiveInstanceRecord& Rec = Pair.Value;
				Rec.LastSeekAge = -1.0f;
				if (ANiagaraActor* Actor = Rec.Actor.Get())
				{
					if (UNiagaraComponent* Comp = Actor->GetNiagaraComponent())
					{
						if (Rec.bVisible && !Comp->IsActive())
						{
							Comp->SetAgeUpdateMode(ENiagaraAgeUpdateMode::TickDeltaTime);
							Comp->ReinitializeSystem();
							Comp->Activate(true);
							ApplyEmitterVisibility(Comp, Rec.HiddenEmitters);
						}
					}
				}
			}
		}
	}
	else if (Action == TEXT("setEnvironment"))
	{
		FString Str;
		bool B = true;
		if (CmdObj->TryGetStringField(TEXT("theme"), Str)) ThemeMode = Str;
		if (CmdObj->TryGetStringField(TEXT("stageMode"), Str)) StageMode = Str;
		if (CmdObj->TryGetBoolField(TEXT("showGrid"), B)) bShowGrid = B;
		if (CmdObj->TryGetBoolField(TEXT("showHitbox"), B)) bShowHitbox = B;
		if (CmdObj->TryGetBoolField(TEXT("showRefractionProp"), B)) bShowRefractionProp = B;
		if (CmdObj->TryGetStringField(TEXT("gizmoMode"), Str)) GizmoMode = Str;
		if (CmdObj->TryGetStringField(TEXT("selectedInstanceId"), Str)) SelectedInstanceId = Str;
		if (CameraPawn.IsValid() && CmdObj->TryGetBoolField(TEXT("autoOrbit"), B)) CameraPawn->SetAutoOrbit(B);
		ApplyEnvironmentVisuals();
		UpdateSelectedPostProcessLook();
	}
	else if (Action == TEXT("cameraPreset") && CameraPawn.IsValid())
	{
		FString Preset, FocusId;
		if (CmdObj->TryGetStringField(TEXT("focusInstanceId"), FocusId))
		{
			if (const FVFXLiveInstanceRecord* Rec = Instances.Find(FocusId))
			{
				if (const ANiagaraActor* Actor = Rec->Actor.Get())
				{
					CameraPawn->FocusOnWorldPoint(Actor->GetActorLocation(), 220.0f);
				}
			}
		}
		else if (CmdObj->TryGetStringField(TEXT("preset"), Preset))
		{
			CameraPawn->ApplyPreset(Preset);
		}
	}
	else if (Action == TEXT("orbitDrag") && CameraPawn.IsValid())
	{
		FString Mode;
		double Dx = 0.0, Dy = 0.0, Wheel = 0.0;
		CmdObj->TryGetStringField(TEXT("mode"), Mode);
		CmdObj->TryGetNumberField(TEXT("dx"), Dx);
		CmdObj->TryGetNumberField(TEXT("dy"), Dy);
		CmdObj->TryGetNumberField(TEXT("wheel"), Wheel);
		if (Mode == TEXT("orbit")) CameraPawn->OrbitDelta(static_cast<float>(Dx), static_cast<float>(Dy));
		else if (Mode == TEXT("pan")) CameraPawn->PanDelta(static_cast<float>(Dx), static_cast<float>(Dy));
		else if (Mode == TEXT("zoom")) CameraPawn->ZoomDelta(static_cast<float>(Wheel));
	}
	else if (Action == TEXT("gizmoPointer"))
	{
		FString Phase;
		double U = 0.5, V = 0.5, Aspect = 1.6, Dx = 0.0, Dy = 0.0;
		CmdObj->TryGetStringField(TEXT("phase"), Phase);
		CmdObj->TryGetNumberField(TEXT("u"), U);
		CmdObj->TryGetNumberField(TEXT("v"), V);
		CmdObj->TryGetNumberField(TEXT("aspect"), Aspect);
		CmdObj->TryGetNumberField(TEXT("dx"), Dx);
		CmdObj->TryGetNumberField(TEXT("dy"), Dy);
		HandleGizmoPointer(Phase, static_cast<float>(U), static_cast<float>(V), static_cast<float>(Aspect), static_cast<float>(Dx), static_cast<float>(Dy));
	}
	else if (Action == TEXT("captureRef"))
	{
		return CaptureLiveRef(CmdObj);
	}
	else if (Action == TEXT("setCompare"))
	{
		FString CompareId, ComparePath;
		CmdObj->TryGetStringField(TEXT("effectId"), CompareId);
		CmdObj->TryGetStringField(TEXT("assetPath"), ComparePath);
		DestroyInstance(TEXT("__compare_slot__"));
		CompareAssetPath = ComparePath;
		if (!ComparePath.IsEmpty())
		{
			SpawnNiagaraInstance(TEXT("__compare_slot__"), CompareId, ComparePath, FVector(1.8, 0.0, 0.0), FVector::ZeroVector, FVector::OneVector, true);
			if (CameraPawn.IsValid())
			{
				CameraPawn->FocusOnWorldPoint(FVector(90.0, 0.0, 90.0), 320.0f);
			}
		}
	}

	Resp->SetBoolField(TEXT("ok"), true);
	Resp->SetObjectField(TEXT("state"), BuildStateJson());
	return Resp;
}

TSharedRef<FJsonObject> AVFXLiveStudioManager::CaptureLiveRef(const TSharedPtr<FJsonObject>& CmdObj)
{
	TSharedRef<FJsonObject> Resp = MakeShared<FJsonObject>();
	FString EffectId, AssetPath, FramesDir, StripPath;
	CmdObj->TryGetStringField(TEXT("effectId"), EffectId);
	CmdObj->TryGetStringField(TEXT("assetPath"), AssetPath);
	CmdObj->TryGetStringField(TEXT("framesDir"), FramesDir);
	CmdObj->TryGetStringField(TEXT("stripPath"), StripPath);

	double MaxDur = 5.0;
	int32 NumFrames = 40;
	int32 NumViews = 8;
	CmdObj->TryGetNumberField(TEXT("maxDuration"), MaxDur);
	CmdObj->TryGetNumberField(TEXT("numFrames"), NumFrames);
	CmdObj->TryGetNumberField(TEXT("numViews"), NumViews);
	MaxDur = FMath::Max(0.5, MaxDur);
	NumFrames = FMath::Clamp(NumFrames, 1, 60);
	NumViews = FMath::Clamp(NumViews, 1, 8);

	if (EffectId.IsEmpty() || AssetPath.IsEmpty() || FramesDir.IsEmpty() || !CameraPawn.IsValid() || !GetWorld())
	{
		Resp->SetBoolField(TEXT("ok"), false);
		Resp->SetStringField(TEXT("error"), TEXT("Missing required captureRef parameters or CameraPawn"));
		return Resp;
	}

	// Save current studio state
	const bool PrevGrid = bShowGrid;
	const bool PrevHitbox = bShowHitbox;
	const bool PrevRefractionProp = bShowRefractionProp;
	const FString PrevGizmo = GizmoMode;
	const FString PrevTheme = ThemeMode;
	const FString PrevStage = StageMode;
	const bool PrevPlaying = bIsPlaying;
	const float PrevSimTime = SimTimeSeconds;
	const FVector PrevTarget = CameraPawn->GetOrbitTarget();
	const float PrevYaw = CameraPawn->GetYawDeg();
	const float PrevPitch = CameraPawn->GetPitchDeg();
	const float PrevDist = CameraPawn->GetDistanceCm();
	const bool PrevAutoOrbit = CameraPawn->GetAutoOrbit();

	ClearAllInstances(true);
	LastAutoFramedEffectId.Empty();
	bShowGrid = false;
	bShowHitbox = false;
	bShowRefractionProp = false;
	GizmoMode = TEXT("off");
	StageMode = TEXT("off");
	ThemeMode = TEXT("dark");
	bIsPlaying = false;
	ApplyEnvironmentVisuals();
	if (SkyDomeMesh) SkyDomeMesh->SetVisibility(false);
	CameraPawn->SetAutoOrbit(false);
	CameraPawn->SetPostProcessLook(FLinearColor::White, 1.0f);

	UNiagaraSystem* System = LoadObject<UNiagaraSystem>(nullptr, *AssetPath);
	if (!System)
	{
		Resp->SetBoolField(TEXT("ok"), false);
		Resp->SetStringField(TEXT("error"), FString::Printf(TEXT("Failed to load %s"), *AssetPath));
		bShowGrid = PrevGrid;
		GizmoMode = PrevGizmo;
		ThemeMode = PrevTheme;
		StageMode = PrevStage;
		bIsPlaying = PrevPlaying;
		SimTimeSeconds = PrevSimTime;
		CameraPawn->SetCameraState(PrevTarget, PrevYaw, PrevPitch, PrevDist);
		CameraPawn->SetAutoOrbit(PrevAutoOrbit);
		ApplyEnvironmentVisuals();
		return Resp;
	}

	System->WaitForCompilationComplete(true, false);
	IStreamingManager::Get().StreamAllResources(1.5f);

	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ANiagaraActor* RefActor = GetWorld()->SpawnActor<ANiagaraActor>(FVector::ZeroVector, FRotator::ZeroRotator, SpawnParams);
	UNiagaraComponent* Comp = RefActor ? RefActor->GetNiagaraComponent() : nullptr;
	if (!RefActor || !Comp)
	{
		if (RefActor) RefActor->Destroy();
		Resp->SetBoolField(TEXT("ok"), false);
		Resp->SetStringField(TEXT("error"), TEXT("Failed to spawn NiagaraActor"));
		return Resp;
	}

	Comp->SetAllowScalability(false);
	Comp->SetAsset(System);
	Comp->SetForceSolo(true);
	Comp->SetAgeUpdateMode(ENiagaraAgeUpdateMode::DesiredAge);
	Comp->SetSeekDelta(1.0f / 30.0f);
	Comp->ReinitializeSystem();
	Comp->Activate(true);

	// Ensure all Niagara emitter materials & shaders are compiled before capturing frames
	TArray<UMaterialInterface*> UsedMaterials;
	Comp->GetUsedMaterials(UsedMaterials, true);
	for (UMaterialInterface* Mat : UsedMaterials)
	{
		if (Mat) Mat->EnsureIsComplete();
	}
	if (GShaderCompilingManager)
	{
		GShaderCompilingManager->FinishAllCompilation();
	}

	// Match exact 3D View framing
	CameraPawn->ApplyPreset(TEXT("persp"));
	bool bFocused = false;
	const TSharedPtr<FJsonObject>* FocusObj = nullptr;
	if (CmdObj->TryGetObjectField(TEXT("focusBounds"), FocusObj) && FocusObj && (*FocusObj).IsValid())
	{
		const TArray<TSharedPtr<FJsonValue>>* MinArr = nullptr;
		const TArray<TSharedPtr<FJsonValue>>* MaxArr = nullptr;
		if ((*FocusObj)->TryGetArrayField(TEXT("min"), MinArr) && (*FocusObj)->TryGetArrayField(TEXT("max"), MaxArr))
		{
			const FVector UeA = WebMetersToUeCm(JsonArrayToVec(*MinArr, FVector(-1.0, 0.0, -1.0)));
			const FVector UeB = WebMetersToUeCm(JsonArrayToVec(*MaxArr, FVector(1.0, 1.5, 1.0)));
			const FVector MinPt(FMath::Min(UeA.X, UeB.X), FMath::Min(UeA.Y, UeB.Y), FMath::Min(UeA.Z, UeB.Z));
			const FVector MaxPt(FMath::Max(UeA.X, UeB.X), FMath::Max(UeA.Y, UeB.Y), FMath::Max(UeA.Z, UeB.Z));
			const FBox Box(MinPt, MaxPt);
			CameraPawn->FocusOnWorldPoint(Box.GetCenter(), static_cast<float>(Box.GetExtent().Size()));
			bFocused = true;
		}
	}
	if (!bFocused)
	{
		CameraPawn->FocusOnWorldPoint(FVector(0.0, 0.0, 40.0), 140.0f);
	}

	const FLinearColor DarkClear(0.004f, 0.005f, 0.009f, 1.0f);
	const FLinearColor LightClear(0.48f, 0.54f, 0.60f, 1.0f);

	UWorld* CapWorld = GetWorld();
	const double PrevTimeSec = CapWorld ? CapWorld->TimeSeconds : 0.0;
	const double PrevUnpausedSec = CapWorld ? CapWorld->UnpausedTimeSeconds : 0.0;
	const double PrevRealSec = CapWorld ? CapWorld->RealTimeSeconds : 0.0;
	const float PrevDeltaSec = CapWorld ? CapWorld->DeltaTimeSeconds : 0.016f;
	const float PrevDeltaRealSec = CapWorld ? CapWorld->DeltaRealTimeSeconds : 0.016f;

	int32 LastSteppedFrame = -1;
	auto SampleFrameAt = [&](int32 FrameIdx, int32 ViewIdx, const FLinearColor& ClearCol, TArray<FColor>& OutPixels) -> bool
	{
		const float Yaw = -50.0f + static_cast<float>(ViewIdx) * 45.0f;
		const float Pitch = (ViewIdx == 0 || (ViewIdx % 2) == 0) ? -25.0f : -15.0f;
		CameraPawn->SetOrbitAngles(Yaw, Pitch);

		if (FrameIdx != LastSteppedFrame)
		{
			constexpr float SeekDelta = 1.0f / 30.0f;
			const float T = (NumFrames > 1)
				? (static_cast<float>(FrameIdx) / static_cast<float>(NumFrames - 1)) * static_cast<float>(MaxDur)
				: 0.0f;
			const float TargetT = FMath::Max(0.025f, T);
			if (CapWorld)
			{
				CapWorld->TimeSeconds = TargetT;
				CapWorld->UnpausedTimeSeconds = TargetT;
				CapWorld->RealTimeSeconds = TargetT;
				CapWorld->DeltaTimeSeconds = SeekDelta;
				CapWorld->DeltaRealTimeSeconds = SeekDelta;
			}
			if (!Comp->IsActive() || T < Comp->GetDesiredAge() || LastSteppedFrame < 0)
			{
				Comp->ReinitializeSystem();
				Comp->Activate(true);
			}
			Comp->SetSeekDelta(SeekDelta);
			Comp->SeekToDesiredAge(TargetT);
			if (GShaderCompilingManager)
			{
				GShaderCompilingManager->ProcessAsyncResults(0.0f, false);
			}
			Comp->TickComponent(SeekDelta, ELevelTick::LEVELTICK_All, nullptr);
			if (CapWorld)
			{
				CapWorld->SendAllEndOfFrameUpdates();
				if (FNiagaraWorldManager* WorldManager = FNiagaraWorldManager::Get(CapWorld))
				{
					WorldManager->FlushComputeAndDeferredQueues(false);
				}
			}
			FlushRenderingCommands();
			LastSteppedFrame = FrameIdx;
		}
		return CameraPawn->CaptureRefFrame(ClearCol, OutPixels);
	};

	// Pass 1: DARK Auto-Contrast probe across 8 keyframes including early bursts (F0..F32) on V0
	const int32 ProbeIndices[8] = { 0, 1, 2, 4, 8, 14, 22, 32 };
	int32 DarkMaxDiff = 0;
	float DarkPeakDelta = 0.0f;
	TArray<FColor> ProbePixels;
	for (int32 k = 0; k < 8; ++k)
	{
		const int32 FIdx = FMath::Clamp(ProbeIndices[k], 0, NumFrames - 1);
		if (SampleFrameAt(FIdx, 0, DarkClear, ProbePixels))
		{
			int32 Diff = 0;
			float Peak = 0.0f;
			MeasureRefContrast(ProbePixels, Diff, Peak);
			DarkMaxDiff = FMath::Max(DarkMaxDiff, Diff);
			DarkPeakDelta = FMath::Max(DarkPeakDelta, Peak);
		}
	}

	const bool bUseLightBg = (DarkMaxDiff < 250 || DarkPeakDelta < 0.08f);
	int32 LightMaxDiff = 0;
	float LightPeakDelta = 0.0f;
	if (bUseLightBg)
	{
		for (int32 k = 0; k < 8; ++k)
		{
			const int32 FIdx = FMath::Clamp(FMath::RoundToInt((static_cast<float>(k) / 7.0f) * static_cast<float>(NumFrames - 1)), 0, NumFrames - 1);
			if (SampleFrameAt(FIdx, 0, LightClear, ProbePixels))
			{
				int32 Diff = 0;
				float Peak = 0.0f;
				MeasureRefContrast(ProbePixels, Diff, Peak);
				LightMaxDiff = FMath::Max(LightMaxDiff, Diff);
				LightPeakDelta = FMath::Max(LightPeakDelta, Peak);
			}
		}
	}

	const bool bEmptyOnBoth = bUseLightBg && (LightMaxDiff < 150 || LightPeakDelta < 0.06f);
	const FLinearColor ChosenClear = bUseLightBg ? LightClear : DarkClear;

	// Clean old frames in FramesDir
	IFileManager::Get().MakeDirectory(*FramesDir, true);

	// Prepare 16 evenly-spaced strip indices for 640x640 (4x4 of 160x160)
	TArray<int32> StripFrameIndices;
	for (int32 k = 0; k < 16; ++k)
	{
		StripFrameIndices.Add(FMath::Clamp(FMath::RoundToInt((static_cast<float>(k) / 15.0f) * static_cast<float>(NumFrames - 1)), 0, NumFrames - 1));
	}
	TArray<FColor> StripPixels;
	StripPixels.SetNumZeroed(640 * 640);

	int32 FramesSaved = 0;
	TArray<FColor> FramePixels;
	LastSteppedFrame = -1;
	for (int32 f = 0; f < NumFrames; ++f)
	{
		for (int32 v = 0; v < NumViews; ++v)
		{
			if (SampleFrameAt(f, v, ChosenClear, FramePixels))
			{
				const FString OutPath = FPaths::Combine(FramesDir, FString::Printf(TEXT("%s_%d_%d.jpg"), *EffectId, f, v));
				if (SaveRgbaJpg(OutPath, 512, 512, FramePixels, 90))
				{
					++FramesSaved;
				}
				if (v == 0)
				{
					for (int32 TileIdx = 0; TileIdx < StripFrameIndices.Num(); ++TileIdx)
					{
						if (StripFrameIndices[TileIdx] == f)
						{
							const int32 TileX = (TileIdx % 4) * 160;
							const int32 TileY = (TileIdx / 4) * 160;
							// Downsample 512 -> 160
							for (int32 ty = 0; ty < 160; ++ty)
							{
								const int32 sy = (ty * 512) / 160;
								for (int32 tx = 0; tx < 160; ++tx)
								{
									const int32 sx = (tx * 512) / 160;
									StripPixels[(TileY + ty) * 640 + (TileX + tx)] = FramePixels[sy * 512 + sx];
								}
							}
						}
					}
				}
			}
		}
	}

	if (!StripPath.IsEmpty())
	{
		SaveRgbaJpg(StripPath, 640, 640, StripPixels, 90);
	}

	RefActor->Destroy();

	if (CapWorld)
	{
		CapWorld->TimeSeconds = PrevTimeSec;
		CapWorld->UnpausedTimeSeconds = PrevUnpausedSec;
		CapWorld->RealTimeSeconds = PrevRealSec;
		CapWorld->DeltaTimeSeconds = PrevDeltaSec;
		CapWorld->DeltaRealTimeSeconds = PrevDeltaRealSec;
	}

	// Restore studio state
	bShowGrid = PrevGrid;
	bShowHitbox = PrevHitbox;
	bShowRefractionProp = PrevRefractionProp;
	GizmoMode = PrevGizmo;
	ThemeMode = PrevTheme;
	StageMode = PrevStage;
	bIsPlaying = PrevPlaying;
	SimTimeSeconds = PrevSimTime;
	CameraPawn->SetCameraState(PrevTarget, PrevYaw, PrevPitch, PrevDist);
	CameraPawn->SetAutoOrbit(PrevAutoOrbit);
	ApplyEnvironmentVisuals();

	Resp->SetBoolField(TEXT("ok"), true);
	Resp->SetStringField(TEXT("effectId"), EffectId);
	Resp->SetStringField(TEXT("background"), bUseLightBg ? TEXT("light") : TEXT("dark"));
	Resp->SetBoolField(TEXT("empty"), bEmptyOnBoth);
	Resp->SetNumberField(TEXT("darkDiff"), DarkMaxDiff);
	Resp->SetNumberField(TEXT("darkPeak"), Round3(DarkPeakDelta));
	Resp->SetNumberField(TEXT("lightDiff"), LightMaxDiff);
	Resp->SetNumberField(TEXT("lightPeak"), Round3(LightPeakDelta));
	Resp->SetNumberField(TEXT("framesSaved"), FramesSaved);
	return Resp;
}
