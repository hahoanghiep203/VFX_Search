#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"
#include "Containers/Ticker.h"
#include "VFXSearchTypes.h"

class SEditableTextBox;
class SProgressBar;
class SWrapBox;
class STextBlock;
class SVerticalBox;
class SVFXSceneInspector;

/**
 * Main Dockable Editor Tab UI for Unreal Engine 5 Niagara VFX Search.
 * Provides full natural-language + K-Menu faceted search, S/K weight fusion slider,
 * batch Niagara Capture + VLM Convert orchestration, and drag-and-drop result cards.
 */
class SVFXSearchPanel : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SVFXSearchPanel) {}
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual ~SVFXSearchPanel() override;

private:
	void BindSubsystemEvents();
	void UnbindSubsystemEvents();

	// Search & Filtering
	void TriggerSearch();
	void QueueDebouncedSearch();
	bool HandleDebounceTick(float DeltaTime);

	// UI Callbacks
	void OnQueryCommitted(const FText& NewText, ETextCommit::Type CommitType);
	void OnWeightSliderChanged(float NewValue);
	FReply OnSearchClicked();
	FReply OnInferKClicked();
	FReply OnClearFiltersClicked();
	FReply OnCaptureAndIndexClicked();
	FReply OnCancelCaptureClicked();
	FReply OnReloadDbClicked();
	FReply OnRestartBackendClicked();

	// Backend & Capture Delegates
	void HandleHealthChanged(bool bConnected, int32 RecordCount, const FString& StatusText);
	void HandleKMenuOptionsReceived(bool bSuccess, const FVFXKMenuOptions& Options);
	void HandleKMenuInferred(bool bSuccess, const FVFXKMenuFilter& Inferred);
	void HandleSearchResults(bool bSuccess, const TArray<FVFXSearchResultItem>& Results);
	void HandleCaptureProgress(int32 Processed, int32 Total, const FString& CurrentAsset);
	void HandleCaptureFinished(bool bSuccess, int32 ProcessedCount, const FString& Message);
	void HandleConvertFinished(bool bSuccess, const FString& Message);

	// K-Menu Dynamic Builders
	TSharedRef<SWidget> BuildDropdownRow(const FString& Label, const FString& FieldKey, const TArray<FString>& Choices);
	void RebuildKMenuWidgets(const FVFXKMenuOptions& Options);
	FString GetFieldValue(const FString& FieldKey) const;
	void SetFieldValue(const FString& FieldKey, const FString& Value);
	void ToggleTagValue(const FString& Category, const FString& Value, bool bChecked);
	bool IsTagSelected(const FString& Category, const FString& Value) const;

	TSharedPtr<SEditableTextBox> QueryTextBox;
	TSharedPtr<SEditableTextBox> ContentFolderBox;
	TSharedPtr<STextBlock> BackendStatusText;
	TSharedPtr<STextBlock> PipelineStatusText;
	TSharedPtr<STextBlock> WeightLabelText;
	TSharedPtr<SProgressBar> PipelineProgressBar;
	TSharedPtr<SVerticalBox> KMenuDropdownContainer;
	TSharedPtr<SVerticalBox> KMenuTagsContainer;
	TSharedPtr<SWrapBox> ResultsWrapBox;
	TSharedPtr<SVFXSceneInspector> SceneInspector;

	FVFXKMenuFilter ActiveFilter;
	FVFXKMenuOptions CachedOptions;
	TMap<FString, TSharedPtr<TArray<TSharedPtr<FString>>>> DropdownOptionSources;

	float WeightK = 0.7f; // WeightS = 1.0f - WeightK
	bool bPendingDebouncedSearch = false;
	float DebounceRemaining = 0.0f;
	float CaptureProgressFraction = 0.0f;
	bool bCaptureInProgress = false;
	bool bAutoConvertAfterCapture = false;

	FTSTicker::FDelegateHandle DebounceTickerHandle;

	FDelegateHandle HealthHandle;
	FDelegateHandle KMenuOptHandle;
	FDelegateHandle KMenuInfHandle;
	FDelegateHandle SearchResHandle;
	FDelegateHandle ConvertFinHandle;
	FDelegateHandle CapProgHandle;
	FDelegateHandle CapFinHandle;
};
