#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"
#include "NiagaraTypes.h"
#include "UObject/WeakObjectPtr.h"
#include "UObject/WeakObjectPtrTemplates.h"

class AActor;
class ANiagaraActor;
class SVerticalBox;
class UObject;
class UNiagaraComponent;

/**
 * In-editor Scene VFX Outliner, Playback Transport, Quick Transform, and Per-Instance
 * Niagara User Parameter inspector hosted inside the right-hand pane of SVFXSearchPanel.
 *
 * All edits target only the selected ANiagaraActor / UNiagaraComponent in the active Editor World
 * using FScopedTransaction for Ctrl+Z Undo support, never modifying the source UNiagaraSystem asset.
 */
class SVFXSceneInspector : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SVFXSceneInspector) {}
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual ~SVFXSceneInspector() override;

	/** Rescans the active Editor World for ANiagaraActors and syncs selection + parameter UI. */
	void RefreshSceneList();

private:
	void BindEditorEvents();
	void UnbindEditorEvents();

	// Editor Event Handlers
	void HandleEditorSelectionChanged(UObject* NewSelection);
	void HandleLevelActorAddedOrDeleted(AActor* InActor);
	void HandleMapChanged(uint32 MapChangeFlags);

	// Selection & World Helpers
	ANiagaraActor* GetSelectedNiagaraActor() const;
	UNiagaraComponent* GetSelectedNiagaraComponent() const;
	void SyncSelectedActorFromEditor();
	void SelectNiagaraActorInEditor(ANiagaraActor* Actor);
	void RebuildActorListWidgets();
	void RebuildUserParameterWidgets();

	// Scene Actions (Undo-wrapped)
	FReply OnRefreshClicked();
	FReply OnSelectRowClicked(TWeakObjectPtr<ANiagaraActor> ActorPtr);
	FReply OnToggleActorVisibilityClicked(TWeakObjectPtr<ANiagaraActor> ActorPtr);
	FReply OnFocusActorClicked(TWeakObjectPtr<ANiagaraActor> ActorPtr);
	FReply OnDeleteActorClicked(TWeakObjectPtr<ANiagaraActor> ActorPtr);

	// Playback Actions
	FReply OnPlayPauseClicked();
	FReply OnRestartClicked();
	FReply OnStopClicked();
	FReply OnSoloToggleClicked();
	FReply OnOpenAssetEditorClicked();
	void OnSpeedSliderChanged(float NewSpeed);
	FReply OnResetSpeedClicked();

	// Transform Helpers
	TSharedRef<SWidget> BuildTransformAxisGroup(
		const FText& AxisLabel,
		TFunction<FVector(const ANiagaraActor*)> Getter,
		TFunction<void(ANiagaraActor*, const FVector&)> Setter,
		const FText& UndoText,
		double SliderDelta = 1.0);
	FReply OnMoveToCameraClicked();
	FReply OnResetRotationAndScaleClicked();
	void OnUniformScaleSliderChanged(float NewScale);

	// User Parameter Helpers
	TSharedRef<SWidget> BuildUserParamRow(const FNiagaraVariable& Variable);
	FReply OnResetUserParamsClicked();

	// Dynamic Readouts
	FText GetSelectedHeaderText() const;
	FText GetPlaybackStatusText() const;
	FText GetPlayPauseButtonLabel() const;
	FText GetSoloButtonLabel() const;
	FText GetVisibilityButtonLabel(TWeakObjectPtr<ANiagaraActor> ActorPtr) const;
	float GetSpeedValue() const;
	FText GetSpeedReadoutText() const;
	float GetUniformScaleValue() const;
	FText GetUniformScaleReadoutText() const;
	EVisibility GetInspectorControlsVisibility() const;
	EVisibility GetEmptySelectionVisibility() const;

	TSharedPtr<SVerticalBox> SceneActorsContainer;
	TSharedPtr<SVerticalBox> UserParamsContainer;

	TWeakObjectPtr<ANiagaraActor> SelectedNiagaraActor;
	TWeakObjectPtr<ANiagaraActor> LastBuiltParamsActor;

	FDelegateHandle SelectionChangedHandle;
	FDelegateHandle ActorAddedHandle;
	FDelegateHandle ActorDeletedHandle;
	FDelegateHandle MapChangedHandle;
};
