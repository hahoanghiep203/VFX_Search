#include "VFXStudioCameraPawn.h"

#include "Camera/CameraComponent.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Components/SceneComponent.h"
#include "Engine/TextureRenderTarget2D.h"
#include "ShowFlags.h"
#include "TextureResource.h"

AVFXStudioCameraPawn::AVFXStudioCameraPawn()
{
	PrimaryActorTick.bCanEverTick = true;

	RootScene = CreateDefaultSubobject<USceneComponent>(TEXT("RootScene"));
	SetRootComponent(RootScene);

	StudioCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("StudioCamera"));
	StudioCamera->SetupAttachment(RootScene);
	StudioCamera->SetFieldOfView(60.0f);
	StudioCamera->bConstrainAspectRatio = false;
	StudioCamera->PostProcessSettings.bOverride_AutoExposureBias = true;
	StudioCamera->PostProcessSettings.AutoExposureBias = 1.0f;

	LiveSceneCapture = CreateDefaultSubobject<USceneCaptureComponent2D>(TEXT("LiveSceneCapture"));
	LiveSceneCapture->SetupAttachment(StudioCamera);
	LiveSceneCapture->FOVAngle = 60.0f;
	LiveSceneCapture->bCaptureEveryFrame = true;
	LiveSceneCapture->bCaptureOnMovement = false;
	LiveSceneCapture->CaptureSource = ESceneCaptureSource::SCS_FinalColorLDR;
	LiveSceneCapture->PrimitiveRenderMode = ESceneCapturePrimitiveRenderMode::PRM_RenderScenePrimitives;
	LiveSceneCapture->bAlwaysPersistRenderingState = true;
	LiveSceneCapture->ShowFlags.SetPostProcessing(true);
	LiveSceneCapture->ShowFlags.SetBloom(true);
	LiveSceneCapture->ShowFlags.SetTonemapper(true);
	LiveSceneCapture->ShowFlags.SetColorGrading(true);
	LiveSceneCapture->ShowFlags.SetEyeAdaptation(true);
	LiveSceneCapture->ShowFlags.SetParticles(true);
	LiveSceneCapture->ShowFlags.SetLighting(true);
	LiveSceneCapture->ShowFlags.SetTranslucency(true);
	LiveSceneCapture->ShowFlags.SetAntiAliasing(true);
	LiveSceneCapture->ShowFlags.SetTemporalAA(false);
	LiveSceneCapture->PostProcessSettings.bOverride_AutoExposureMethod = true;
	LiveSceneCapture->PostProcessSettings.AutoExposureMethod = EAutoExposureMethod::AEM_Manual;
	LiveSceneCapture->PostProcessSettings.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
	LiveSceneCapture->PostProcessSettings.AutoExposureApplyPhysicalCameraExposure = false;
	LiveSceneCapture->PostProcessSettings.bOverride_AutoExposureBias = true;
	LiveSceneCapture->PostProcessSettings.AutoExposureBias = 1.0f;
	LiveSceneCapture->PostProcessSettings.bOverride_BloomIntensity = true;
	LiveSceneCapture->PostProcessSettings.BloomIntensity = 0.675f;
	LiveSceneCapture->PostProcessSettings.bOverride_BloomThreshold = true;
	LiveSceneCapture->PostProcessSettings.BloomThreshold = -1.0f;
	LiveSceneCapture->PostProcessSettings.bOverride_ColorGain = true;
	LiveSceneCapture->PostProcessSettings.ColorGain = FVector4(1.0f, 1.0f, 1.0f, 1.0f);
}

UTextureRenderTarget2D* AVFXStudioCameraPawn::EnsureLiveRenderTarget()
{
	if (!LiveRenderTarget)
	{
		LiveRenderTarget = NewObject<UTextureRenderTarget2D>(this, TEXT("LivePixelStreamRT"));
		// Non-SRGB PF_B8G8R8A8 + TargetGamma=2.2 avoids ^2.2 double-darkening when PixelCapture reads with bIsSRGB=false.
		LiveRenderTarget->RenderTargetFormat = RTF_RGBA8;
		LiveRenderTarget->TargetGamma = 2.2f;
		LiveRenderTarget->bGPUSharedFlag = true;
		LiveRenderTarget->bAutoGenerateMips = false;
		LiveRenderTarget->ClearColor = FLinearColor(0.01f, 0.015f, 0.03f, 1.0f);
		LiveRenderTarget->InitAutoFormat(1280, 720);
		LiveRenderTarget->UpdateResourceImmediate(true);
	}
	if (LiveSceneCapture && LiveSceneCapture->TextureTarget != LiveRenderTarget)
	{
		LiveSceneCapture->TextureTarget = LiveRenderTarget;
	}
	return LiveRenderTarget;
}

void AVFXStudioCameraPawn::SetPostProcessLook(const FLinearColor& TintColor, float EmissiveBoost)
{
	if (!LiveSceneCapture) return;
	const float SafeBoost = FMath::Clamp(EmissiveBoost, 0.25f, 3.0f);
	const float BloomScale = (SafeBoost > 1.0f) ? FMath::Pow(SafeBoost, 2.20f) : (SafeBoost * SafeBoost);
	const float GainScale = (SafeBoost < 1.0f)
		? FMath::Lerp(0.45f, 1.0f, (SafeBoost - 0.25f) / 0.75f)
		: FMath::Lerp(1.0f, 1.22f, FMath::Min(SafeBoost - 1.0f, 1.5f) / 1.5f);

	LiveSceneCapture->PostProcessSettings.bOverride_AutoExposureMethod = true;
	LiveSceneCapture->PostProcessSettings.AutoExposureMethod = EAutoExposureMethod::AEM_Manual;
	LiveSceneCapture->PostProcessSettings.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
	LiveSceneCapture->PostProcessSettings.AutoExposureApplyPhysicalCameraExposure = false;
	LiveSceneCapture->PostProcessSettings.bOverride_AutoExposureBias = true;
	LiveSceneCapture->PostProcessSettings.AutoExposureBias = (SafeBoost > 1.0f)
		? FMath::Clamp(1.0f + FMath::Log2(SafeBoost) * 0.42f, 1.0f, 1.75f)
		: FMath::Clamp(1.0f + FMath::Log2(SafeBoost) * 0.85f, -0.8f, 1.0f);
	LiveSceneCapture->PostProcessSettings.bOverride_BloomIntensity = true;
	LiveSceneCapture->PostProcessSettings.BloomIntensity = FMath::Clamp(0.675f * BloomScale, 0.05f, 8.0f);
	LiveSceneCapture->PostProcessSettings.bOverride_BloomThreshold = true;
	// Above 1.0x boost, threshold highlights (>= 0.85) so emissive cores bloom without blowing out matte stage floors
	LiveSceneCapture->PostProcessSettings.BloomThreshold = (SafeBoost > 1.05f) ? 0.85f : -1.0f;
	LiveSceneCapture->PostProcessSettings.bOverride_ColorGain = true;
	LiveSceneCapture->PostProcessSettings.ColorGain = FVector4(
		FMath::Clamp(TintColor.R * GainScale, 0.05f, 2.5f),
		FMath::Clamp(TintColor.G * GainScale, 0.05f, 2.5f),
		FMath::Clamp(TintColor.B * GainScale, 0.05f, 2.5f),
		1.0f);
}

void AVFXStudioCameraPawn::SetBackgroundClearColor(const FLinearColor& ClearColor)
{
	if (LiveRenderTarget)
	{
		LiveRenderTarget->ClearColor = ClearColor;
	}
}

void AVFXStudioCameraPawn::SetCameraState(const FVector& InTarget, float InYawDeg, float InPitchDeg, float InDistanceCm)
{
	OrbitTarget = InTarget;
	YawDeg = InYawDeg;
	PitchDeg = InPitchDeg;
	DistanceCm = InDistanceCm;
	UpdateCameraTransform();
}

void AVFXStudioCameraPawn::SetOrbitAngles(float InYawDeg, float InPitchDeg)
{
	YawDeg = InYawDeg;
	PitchDeg = FMath::Clamp(InPitchDeg, -85.0f, 85.0f);
	UpdateCameraTransform();
}

UTextureRenderTarget2D* AVFXStudioCameraPawn::EnsureRefCaptureRenderTarget()
{
	if (!RefCaptureRenderTarget)
	{
		RefCaptureRenderTarget = NewObject<UTextureRenderTarget2D>(this, TEXT("LiveRefCaptureRT"));
		RefCaptureRenderTarget->RenderTargetFormat = RTF_RGBA8;
		RefCaptureRenderTarget->TargetGamma = 2.2f;
		RefCaptureRenderTarget->bAutoGenerateMips = false;
		RefCaptureRenderTarget->ClearColor = FLinearColor(0.004f, 0.005f, 0.009f, 1.0f);
		RefCaptureRenderTarget->InitAutoFormat(512, 512);
		RefCaptureRenderTarget->UpdateResourceImmediate(true);
	}
	return RefCaptureRenderTarget;
}

bool AVFXStudioCameraPawn::CaptureRefFrame(const FLinearColor& ClearColor, TArray<FColor>& OutPixels)
{
	UTextureRenderTarget2D* RefRT = EnsureRefCaptureRenderTarget();
	if (!LiveSceneCapture || !RefRT) return false;

	UTextureRenderTarget2D* PrevRT = LiveSceneCapture->TextureTarget;
	const bool PrevEveryFrame = LiveSceneCapture->bCaptureEveryFrame;

	RefRT->ClearColor = ClearColor;
	LiveSceneCapture->bCaptureEveryFrame = false;
	LiveSceneCapture->TextureTarget = RefRT;
	LiveSceneCapture->CaptureScene();

	bool bReadOk = false;
	if (FTextureRenderTargetResource* Res = RefRT->GameThread_GetRenderTargetResource())
	{
		OutPixels.Reset();
		bReadOk = Res->ReadPixels(OutPixels, FReadSurfaceDataFlags(RCM_UNorm));
	}

	LiveSceneCapture->TextureTarget = PrevRT ? PrevRT : EnsureLiveRenderTarget();
	LiveSceneCapture->bCaptureEveryFrame = PrevEveryFrame;
	return bReadOk && OutPixels.Num() == 512 * 512;
}

void AVFXStudioCameraPawn::BeginPlay()
{
	Super::BeginPlay();
	EnsureLiveRenderTarget();
	UpdateCameraTransform();
}

void AVFXStudioCameraPawn::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bAutoOrbit)
	{
		YawDeg = FMath::UnwindDegrees(YawDeg + DeltaSeconds * 22.0f);
		UpdateCameraTransform();
	}
}

void AVFXStudioCameraPawn::OrbitDelta(float DeltaYawDeg, float DeltaPitchDeg)
{
	YawDeg = FMath::UnwindDegrees(YawDeg + DeltaYawDeg);
	PitchDeg = FMath::Clamp(PitchDeg + DeltaPitchDeg, -85.0f, 85.0f);
	UpdateCameraTransform();
}

void AVFXStudioCameraPawn::PanDelta(float DeltaRightCm, float DeltaUpCm)
{
	const FRotator CamRot(PitchDeg, YawDeg, 0.0f);
	const FVector RightVec = CamRot.RotateVector(FVector::RightVector);
	const FVector UpVec = CamRot.RotateVector(FVector::UpVector);
	const float Scale = FMath::Max(0.25f, DistanceCm * 0.0018f);
	OrbitTarget += (RightVec * DeltaRightCm + UpVec * DeltaUpCm) * Scale;
	UpdateCameraTransform();
}

void AVFXStudioCameraPawn::ZoomDelta(float ScrollDelta)
{
	const float Factor = FMath::Exp(ScrollDelta * 0.12f);
	DistanceCm = FMath::Clamp(DistanceCm * Factor, 80.0f, 7500.0f);
	UpdateCameraTransform();
}

void AVFXStudioCameraPawn::ApplyPreset(const FString& PresetName)
{
	const FString Lower = PresetName.ToLower();
	if (Lower == TEXT("reset"))
	{
		OrbitTarget = FVector(0.0, 0.0, 75.0);
		YawDeg = -50.0f;
		PitchDeg = -25.0f;
		DistanceCm = 380.0f;
	}
	else if (Lower == TEXT("front"))
	{
		YawDeg = -90.0f;
		PitchDeg = -10.0f;
	}
	else if (Lower == TEXT("top"))
	{
		YawDeg = -90.0f;
		PitchDeg = -84.0f;
	}
	else if (Lower == TEXT("side"))
	{
		YawDeg = 0.0f;
		PitchDeg = -10.0f;
	}
	else
	{
		YawDeg = -50.0f;
		PitchDeg = -25.0f;
	}
	UpdateCameraTransform();
}

void AVFXStudioCameraPawn::FocusOnWorldPoint(const FVector& WorldPointCm, float RadiusCm)
{
	const double ClampedRadius = FMath::Clamp(static_cast<double>(RadiusCm), 22.0, 2800.0);
	OrbitTarget = FVector(WorldPointCm.X, WorldPointCm.Y, FMath::Max(WorldPointCm.Z, FMath::Min(ClampedRadius * 0.35, 52.0)));
	const float HalfFovRad = FMath::DegreesToRadians(30.0f);
	const float ScaleFactor = (ClampedRadius < 65.0) ? 0.82f : 1.06f;
	const float FitDist = (static_cast<float>(ClampedRadius) * ScaleFactor) / FMath::Sin(HalfFovRad);
	DistanceCm = FMath::Clamp(FitDist, 52.0f, 7500.0f);
	UpdateCameraTransform();
}

void AVFXStudioCameraPawn::UpdateCameraTransform()
{
	if (!StudioCamera)
	{
		return;
	}
	const FRotator LookRot(PitchDeg, YawDeg, 0.0f);
	const FVector Forward = LookRot.Vector();
	const FVector CamPos = OrbitTarget - Forward * DistanceCm;
	SetActorLocationAndRotation(CamPos, LookRot);
}

bool AVFXStudioCameraPawn::ScreenUVToWorldRay(float U, float V, float AspectRatio, FVector& OutOrigin, FVector& OutDir) const
{
	if (!StudioCamera)
	{
		return false;
	}
	const FTransform CamTf = StudioCamera->GetComponentTransform();
	OutOrigin = CamTf.GetLocation();

	const float SafeAspect = FMath::Max(0.2f, AspectRatio);
	const float TanHalfFovX = FMath::Tan(FMath::DegreesToRadians(StudioCamera->FieldOfView * 0.5f));
	const float TanHalfFovY = TanHalfFovX / SafeAspect;

	const float NdcX = (U * 2.0f) - 1.0f;
	const float NdcY = 1.0f - (V * 2.0f);

	const FVector LocalDir(1.0f, NdcX * TanHalfFovX, NdcY * TanHalfFovY);
	OutDir = CamTf.TransformVectorNoScale(LocalDir).GetSafeNormal();
	return true;
}
