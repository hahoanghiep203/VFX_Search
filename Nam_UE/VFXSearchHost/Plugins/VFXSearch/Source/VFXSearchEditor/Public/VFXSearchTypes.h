#pragma once

#include "CoreMinimal.h"
#include "VFXSearchTypes.generated.h"

USTRUCT(BlueprintType)
struct FVFXNiagaraRendererSummary
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "VFXSearch")
	FString EmitterName;

	UPROPERTY(BlueprintReadOnly, Category = "VFXSearch")
	FString SimTarget = TEXT("CPUSim");

	UPROPERTY(BlueprintReadOnly, Category = "VFXSearch")
	bool bLocalSpace = false;

	UPROPERTY(BlueprintReadOnly, Category = "VFXSearch")
	TArray<FString> RendererTypes;

	UPROPERTY(BlueprintReadOnly, Category = "VFXSearch")
	FString InferredRole = TEXT("core");

	UPROPERTY(BlueprintReadOnly, Category = "VFXSearch")
	bool bHasEmissive = false;

	UPROPERTY(BlueprintReadOnly, Category = "VFXSearch")
	FString BlendMode = TEXT("Opaque");

	UPROPERTY(BlueprintReadOnly, Category = "VFXSearch")
	bool bUsesDynamicParameter = false;

	/** Shared hashed asset id of the first UStaticMesh used by a Mesh renderer (Meshes/<id>.mesh.json). */
	UPROPERTY(BlueprintReadOnly, Category = "VFXSearch")
	FString MeshAssetId;

	/** Shared hashed asset id of the primary renderer material (Materials/<id>.mat.json). */
	UPROPERTY(BlueprintReadOnly, Category = "VFXSearch")
	FString MaterialAssetId;

	UPROPERTY(BlueprintReadOnly, Category = "VFXSearch")
	FVector2D SubImageSize = FVector2D(1.0, 1.0);

	UPROPERTY(BlueprintReadOnly, Category = "VFXSearch")
	FVector MeshScale = FVector::OneVector;

	UPROPERTY(BlueprintReadOnly, Category = "VFXSearch")
	bool bUsesDistortion = false;

	UPROPERTY(BlueprintReadOnly, Category = "VFXSearch")
	float LightRadiusScale = 1.0f;
};

USTRUCT(BlueprintType)
struct FVFXKMenuFilter
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadWrite, Category = "VFXSearch")
	FString Shape;

	UPROPERTY(BlueprintReadWrite, Category = "VFXSearch")
	FString Role;

	UPROPERTY(BlueprintReadWrite, Category = "VFXSearch")
	FString Duration;

	UPROPERTY(BlueprintReadWrite, Category = "VFXSearch")
	FString Speed;

	UPROPERTY(BlueprintReadWrite, Category = "VFXSearch")
	FString Motion;

	UPROPERTY(BlueprintReadWrite, Category = "VFXSearch")
	FString Color;

	UPROPERTY(BlueprintReadWrite, Category = "VFXSearch")
	FString CountCurve;

	UPROPERTY(BlueprintReadWrite, Category = "VFXSearch")
	FString ComponentCount;

	TMap<FString, TArray<FString>> Tags;

	bool HasAnySelection() const
	{
		if (!Shape.IsEmpty() || !Role.IsEmpty() || !Duration.IsEmpty() ||
			!Speed.IsEmpty() || !Motion.IsEmpty() || !Color.IsEmpty() ||
			!CountCurve.IsEmpty() || !ComponentCount.IsEmpty())
		{
			return true;
		}
		for (const auto& Pair : Tags)
		{
			if (Pair.Value.Num() > 0)
			{
				return true;
			}
		}
		return false;
	}

	void Reset()
	{
		Shape.Empty();
		Role.Empty();
		Duration.Empty();
		Speed.Empty();
		Motion.Empty();
		Color.Empty();
		CountCurve.Empty();
		ComponentCount.Empty();
		Tags.Empty();
	}
};

USTRUCT(BlueprintType)
struct FVFXSearchResultItem
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "VFXSearch")
	FString Id;

	UPROPERTY(BlueprintReadOnly, Category = "VFXSearch")
	FString AssetPath;

	UPROPERTY(BlueprintReadOnly, Category = "VFXSearch")
	FString PreviewStripPath;

	UPROPERTY(BlueprintReadOnly, Category = "VFXSearch")
	float Distance = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "VFXSearch")
	float SemanticDistance = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "VFXSearch")
	float KinematicDistance = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "VFXSearch")
	FString Summary;

	TMap<FString, TArray<FString>> Tags;
};

struct FVFXKMenuOptions
{
	TArray<FString> Shapes;
	TArray<FString> Roles;
	TArray<FString> Durations;
	TArray<FString> Speeds;
	TArray<FString> Motions;
	TArray<FString> Colors;
	TArray<FString> CountCurves;
	TArray<FString> ComponentCounts;
	TMap<FString, TArray<FString>> TagOptions;
};

USTRUCT(BlueprintType)
struct FVFXCaptureConfig
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Capture")
	FString ContentFolder = TEXT("/Game/VFX");

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Capture")
	float SimulationDuration = 5.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Capture")
	int32 FrameRate = 8;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Capture")
	int32 ViewCount = 8;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Capture")
	int32 Resolution = 512;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Capture")
	int32 JpegQuality = 85;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Capture")
	bool bResumeExisting = true;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Capture")
	bool bSimCache3DOnly = false;

	/** Re-export SimCache3D even if present, skipping files that are already schema 2.0-sim3d. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Capture")
	bool bUpgradeV2 = false;

	/** Only re-render systems that need the Demo Stage (distortion / opaque surface / light-only). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Capture")
	bool bStageOnly = false;

	/** Optional random sample count (>0 picks N random active systems instead of all). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Capture")
	int32 RandomSampleCount = 0;

	/** Force disabling stage/backdrop even if heuristic would have enabled it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Capture")
	bool bDisableStage = true;
};
