#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "NiagaraTypes.h"
#include "VFXLiveStudioManager.generated.h"

class ANiagaraActor;
class UNiagaraComponent;
class UDirectionalLightComponent;
class USkyLightComponent;
class UStaticMeshComponent;
class UMaterialInstanceDynamic;
class AVFXStudioCameraPawn;
class FJsonObject;

struct FVFXLiveInstanceRecord
{
	FString InstanceId;
	FString EffectId;
	FString AssetPath;
	TWeakObjectPtr<ANiagaraActor> Actor;
	FVector WebPosM = FVector::ZeroVector;
	FVector WebRotDeg = FVector::ZeroVector;
	FVector WebScale = FVector::OneVector;
	float InstSpeed = 1.0f;
	float DelaySeconds = 0.0f;
	bool bVisible = true;
	bool bIsCompareSlot = false;
	bool bWaitingDelay = false;
	bool bPendingPreload = false;
	int32 PreloadWaitFrames = 0;
	float LastSeekAge = -1.0f;
	FLinearColor TintColor = FLinearColor::White;
	float EmissiveBoost = 1.0f;
	TSet<FString> HiddenEmitters;
};

DECLARE_MULTICAST_DELEGATE_TwoParams(FOnStudioBroadcastEvent, const FString& /*EventType*/, const FString& /*JsonPayload*/);

UCLASS()
class AVFXLiveStudioManager : public AActor
{
	GENERATED_BODY()

public:
	AVFXLiveStudioManager();

	virtual void Tick(float DeltaSeconds) override;

	void SetCameraPawn(AVFXStudioCameraPawn* InPawn);
	AVFXStudioCameraPawn* GetCameraPawn() const { return CameraPawn.Get(); }

	/** Process a structured JSON command from WebFE (DataChannel or HTTP /live/command). */
	TSharedRef<FJsonObject> ExecuteCommand(const TSharedPtr<FJsonObject>& CmdObj);

	/** Build full runtime studio state + live User Parameters for all active instances. */
	TSharedRef<FJsonObject> BuildStateJson() const;

	FOnStudioBroadcastEvent OnStudioBroadcast;

protected:
	virtual void BeginPlay() override;

private:
	ANiagaraActor* SpawnNiagaraInstance(
		const FString& InstanceId,
		const FString& EffectId,
		const FString& AssetPath,
		const FVector& WebPosM,
		const FVector& WebRotDeg,
		const FVector& WebScale,
		bool bIsCompareSlot = false);
	void DestroyInstance(const FString& InstanceId);
	void ClearAllInstances(bool bIncludeCompare = true);

	TArray<TSharedPtr<class FJsonValue>> ExtractUserParamsJson(const UNiagaraComponent* Comp) const;
	bool ApplyUserParam(UNiagaraComponent* Comp, const FString& ParamName, const FString& ParamType, const TSharedPtr<FJsonValue>& Val);
	void ResetUserParams(UNiagaraComponent* Comp);

	void ApplyEnvironmentVisuals();
	void ApplyInstanceProps(FVFXLiveInstanceRecord& Rec, const TSharedPtr<FJsonObject>& Obj);
	void ApplyEmitterVisibility(UNiagaraComponent* Comp, const TSet<FString>& HiddenEmitters) const;
	void UpdateSelectedPostProcessLook();
	void DrawStudioGridAndGizmo();
	void HandleGizmoPointer(const FString& Phase, float U, float V, float Aspect, float Dx = 0.0f, float Dy = 0.0f);
	void BroadcastTransformUpdate(const FVFXLiveInstanceRecord& Rec, bool bCommitted);
	void BroadcastSelectionChanged(const FString& InstanceId);
	/** Captures 40x8 multi-view reference frames & 4x4 strip directly from the live studio camera. */
	TSharedRef<FJsonObject> CaptureLiveRef(const TSharedPtr<FJsonObject>& CmdObj);

	static FVector WebMetersToUeCm(const FVector& WebPos);
	static FVector UeCmToWebMeters(const FVector& UePos);
	static FRotator WebRotToUeRot(const FVector& WebRotDeg);
	static FVector UeRotToWebRot(const FRotator& UeRot);
	static FVector WebScaleToUeScale(const FVector& WebScale);

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USceneComponent> RootScene;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UDirectionalLightComponent> KeyLight;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UDirectionalLightComponent> FillLight;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<USkyLightComponent> AmbientSky;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UStaticMeshComponent> SkyDomeMesh;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UStaticMeshComponent> StageFloorMesh;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UStaticMeshComponent> StageSphereMesh;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UStaticMeshComponent> StagePedestalMesh;

	UPROPERTY(VisibleAnywhere)
	TObjectPtr<UStaticMeshComponent> StageBackWallMesh;

	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> SkyDomeMat;

	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> FloorMat;

	UPROPERTY()
	TObjectPtr<UMaterialInstanceDynamic> StagePropMat;

	UPROPERTY()
	TObjectPtr<UMaterialInterface> CheckerFloorMat;

	TWeakObjectPtr<AVFXStudioCameraPawn> CameraPawn;
	TMap<FString, FVFXLiveInstanceRecord> Instances;
	FString LastAutoFramedEffectId;

	FString SelectedInstanceId;
	FString GizmoMode = TEXT("off");        // off | translate | rotate | scale
	FString ThemeMode = TEXT("dark");       // dark | slate | light
	FString StageMode = TEXT("off");        // off | pbr | checker
	bool bShowGrid = true;
	bool bShowHitbox = false;
	bool bShowRefractionProp = false;
	bool bIsPlaying = true;
	float GlobalSpeed = 1.0f;
	float SimTimeSeconds = 0.0f;
	float MaxDurationSeconds = 5.0f;
	FString CompareAssetPath;

	// Gizmo Drag State
	int32 DragAxis = -1; // -1 none, 0 X, 1 Y, 2 Z
	FVector DragPlaneNormal = FVector::UpVector;
	FVector DragOriginWorld = FVector::ZeroVector;
	FVector DragInitialHit = FVector::ZeroVector;
	FVector DragInitialWebPos = FVector::ZeroVector;
	FVector DragInitialWebRot = FVector::ZeroVector;
	FVector DragInitialWebScale = FVector::OneVector;
};
