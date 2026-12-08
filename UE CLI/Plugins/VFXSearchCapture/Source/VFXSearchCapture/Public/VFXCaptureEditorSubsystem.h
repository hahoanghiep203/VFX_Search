#pragma once

#include "CoreMinimal.h"
#include "EditorSubsystem.h"
#include "PreviewScene.h"
#include "VFXCaptureEditorSubsystem.generated.h"

USTRUCT(BlueprintType)
struct FVFXCaptureAsset
{
    GENERATED_BODY()

    UPROPERTY(BlueprintReadOnly, Category="VFX Search") FString Name;
    UPROPERTY(BlueprintReadOnly, Category="VFX Search") FString AssetPath;
    UPROPERTY(BlueprintReadOnly, Category="VFX Search") FString PackageName;
    UPROPERTY(BlueprintReadOnly, Category="VFX Search") FString AssetType;
    UPROPERTY(BlueprintReadOnly, Category="VFX Search") FString SourcePack;
    UPROPERTY(BlueprintReadOnly, Category="VFX Search") bool bPlaceable = false;
    UPROPERTY(BlueprintReadOnly, Category="VFX Search") int32 EmitterCount = 0;
    UPROPERTY(BlueprintReadOnly, Category="VFX Search") TArray<FString> EmitterNames;
    UPROPERTY(BlueprintReadOnly, Category="VFX Search") TArray<FString> UserParameters;
    UPROPERTY(BlueprintReadOnly, Category="VFX Search") TArray<FString> Dependencies;
    TArray<TSharedPtr<class FJsonValue>> EmitterDetails;
};

USTRUCT(BlueprintType)
struct FVFXCaptureProgress
{
    GENERATED_BODY()

    UPROPERTY(BlueprintReadOnly, Category="VFX Search") bool bRunning = false;
    UPROPERTY(BlueprintReadOnly, Category="VFX Search") int32 Completed = 0;
    UPROPERTY(BlueprintReadOnly, Category="VFX Search") int32 Total = 0;
    UPROPERTY(BlueprintReadOnly, Category="VFX Search") FString CurrentAsset;
    UPROPERTY(BlueprintReadOnly, Category="VFX Search") FString LastError;
    UPROPERTY(BlueprintReadOnly, Category="VFX Search") FString OutputDirectory;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FVFXCaptureProgressEvent, FVFXCaptureProgress, Progress);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FVFXCaptureFinishedEvent, bool, bCancelled);

UCLASS(BlueprintType)
class VFXSEARCHCAPTURE_API UVFXCaptureEditorSubsystem final : public UEditorSubsystem
{
    GENERATED_BODY()

public:
    UPROPERTY(BlueprintAssignable, Category="VFX Search") FVFXCaptureProgressEvent OnCaptureProgress;
    UPROPERTY(BlueprintAssignable, Category="VFX Search") FVFXCaptureFinishedEvent OnCaptureFinished;

    UFUNCTION(BlueprintCallable, Category="VFX Search")
    TArray<FVFXCaptureAsset> ScanVFXAssets(const FString& RootPath = TEXT("/Game"));

    UFUNCTION(BlueprintCallable, Category="VFX Search")
    bool ExportMetadata(const FString& OutputDirectory, const FString& RootPath = TEXT("/Game"));

    UFUNCTION(BlueprintCallable, Category="VFX Search")
    bool StartCapture(const FString& OutputDirectory, const FString& RootPath = TEXT("/Game"), int32 Resolution = 512, float WarmupSeconds = 0.0f, int32 ViewCount = 8, int32 FrameCount = 40, float FramesPerSecond = 8.0f, bool bReviewViews = false);

    UFUNCTION(BlueprintCallable, Category="VFX Search")
    bool StartStationaryCapture(const FString& OutputDirectory, const FString& AssetPackage, FVector AimPoint, float CameraDistance, FVector2D LensShift, float OpticalZoom, int32 Resolution = 384, int32 FrameCount = 40, float FramesPerSecond = 8.0f);
    UFUNCTION(BlueprintCallable, Category="VFX Search") void CancelCapture();
    UFUNCTION(BlueprintPure, Category="VFX Search") FVFXCaptureProgress GetCaptureProgress() const { return Progress; }

    virtual void Deinitialize() override;

private:
    bool TickCapture(float DeltaSeconds);
    bool SpawnCurrentAsset();
    bool CaptureFrame();
    void FinishCapture(bool bCancelled);
    void DestroyPreviewActor();
    bool WriteManifest(const FString& OutputDirectory, const TArray<FVFXCaptureAsset>& Assets, const TMap<FString, FString>& ImagePaths) const;

    TArray<FVFXCaptureAsset> CaptureAssets;
    TMap<FString, FString> CapturedImages;
    FVFXCaptureProgress Progress;
    FTSTicker::FDelegateHandle TickHandle;
    TWeakObjectPtr<AActor> PreviewActor;
    TUniquePtr<FPreviewScene> Stage;
    UPROPERTY(Transient) TObjectPtr<class UTextureRenderTarget2D> Target;
    TMap<FString, TArray<TSharedPtr<class FJsonValue>>> Samples;
    TMap<FString, FString> CaptureIssues;
    int32 CaptureIndex = INDEX_NONE;
    int32 CaptureResolution = 512;
    float CaptureWarmup = 1.0f;
    float SampleRate = 8.0f;
    int32 Views = 8;
    bool bUseReviewViews = false;
    bool bExplicitShot = false;
    FVector ShotAim = FVector::ZeroVector;
    FVector2D ShotShift = FVector2D::ZeroVector;
    double ShotDistance = 100.0;
    double ShotZoom = 1.0;
    int32 Frames = 40;
    int32 FrameIndex = 0;
    FVector FrameCenter = FVector::ZeroVector;
    double FrameRadius = 50.0;
};
