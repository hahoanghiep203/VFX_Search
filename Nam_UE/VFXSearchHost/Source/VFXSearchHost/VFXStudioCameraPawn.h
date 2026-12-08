#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "VFXStudioCameraPawn.generated.h"

class UCameraComponent;
class USceneCaptureComponent2D;
class USceneComponent;
class UTextureRenderTarget2D;

UCLASS()
class AVFXStudioCameraPawn : public APawn
{
	GENERATED_BODY()

public:
	AVFXStudioCameraPawn();

	virtual void Tick(float DeltaSeconds) override;

	/** Apply orbit yaw/pitch delta in degrees (mouse drag on WebRTC stream). */
	void OrbitDelta(float DeltaYawDeg, float DeltaPitchDeg);

	/** Pan camera target parallel to screen right/up vectors in cm. */
	void PanDelta(float DeltaRightCm, float DeltaUpCm);

	/** Exponential zoom delta (positive zooms out, negative zooms in). */
	void ZoomDelta(float ScrollDelta);

	/** Snap to camera preset: persp | front | top | side | reset. */
	void ApplyPreset(const FString& PresetName);

	/** Frame orbit target on a world-space point & radius (cm). */
	void FocusOnWorldPoint(const FVector& WorldPointCm, float RadiusCm = 220.0f);

	void SetAutoOrbit(bool bInAutoOrbit) { bAutoOrbit = bInAutoOrbit; }
	bool GetAutoOrbit() const { return bAutoOrbit; }

	/** Build world-space ray from normalized viewport UV [0..1, 0..1] (top-left origin). */
	bool ScreenUVToWorldRay(float U, float V, float AspectRatio, FVector& OutOrigin, FVector& OutDir) const;

	FVector GetOrbitTarget() const { return OrbitTarget; }
	float GetYawDeg() const { return YawDeg; }
	float GetPitchDeg() const { return PitchDeg; }
	float GetDistanceCm() const { return DistanceCm; }
	void SetCameraState(const FVector& InTarget, float InYawDeg, float InPitchDeg, float InDistanceCm);
	void SetOrbitAngles(float InYawDeg, float InPitchDeg);

	/** Lazily initializes and returns the 1280x720 GPU RenderTarget captured every frame for PixelStreaming2. */
	UTextureRenderTarget2D* EnsureLiveRenderTarget();

	/** Lazily initializes 512x512 RenderTarget for synchronous Reference Frame capture from LiveSceneCapture. */
	UTextureRenderTarget2D* EnsureRefCaptureRenderTarget();

	/** Captures one 512x512 RGBA frame using the exact LiveSceneCapture camera & PostProcess settings. */
	bool CaptureRefFrame(const FLinearColor& ClearColor, TArray<FColor>& OutPixels);

	/** Updates PostProcess bloom and global color tint on the live SceneCapture. */
	void SetPostProcessLook(const FLinearColor& TintColor, float EmissiveBoost);
	void SetBackgroundClearColor(const FLinearColor& ClearColor);

protected:
	virtual void BeginPlay() override;

private:
	void UpdateCameraTransform();

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USceneComponent> RootScene;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UCameraComponent> StudioCamera;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USceneCaptureComponent2D> LiveSceneCapture;

	UPROPERTY(Transient)
	TObjectPtr<UTextureRenderTarget2D> LiveRenderTarget;

	UPROPERTY(Transient)
	TObjectPtr<UTextureRenderTarget2D> RefCaptureRenderTarget;

	FVector OrbitTarget = FVector(0.0, 0.0, 75.0);
	float YawDeg = -50.0f;
	float PitchDeg = -25.0f;
	float DistanceCm = 380.0f;
	bool bAutoOrbit = false;
};
