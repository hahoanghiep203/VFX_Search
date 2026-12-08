#include "UI/SVFXSearchPanel.h"

#include "UI/SVFXResultCard.h"
#include "UI/SVFXSceneInspector.h"
#include "VFXBackendSubsystem.h"
#include "VFXBatchCaptureSubsystem.h"
#include "VFXSearchSettings.h"
#include "Editor.h"
#include "Styling/AppStyle.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SCheckBox.h"
#include "Widgets/Input/SComboBox.h"
#include "Widgets/Input/SEditableTextBox.h"
#include "Widgets/Input/SSlider.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SExpandableArea.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SSplitter.h"
#include "Widgets/Layout/SWrapBox.h"
#include "Widgets/Notifications/SProgressBar.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "SVFXSearchPanel"

namespace
{
	FVFXKMenuOptions MakeDefaultKMenuOptions()
	{
		FVFXKMenuOptions Opts;
		Opts.Shapes = { TEXT("sphere"), TEXT("circle"), TEXT("cylinder") };
		Opts.Roles = { TEXT("core"), TEXT("aura"), TEXT("debris"), TEXT("flash"), TEXT("trail") };
		Opts.Durations = { TEXT("short"), TEXT("medium"), TEXT("long") };
		Opts.Speeds = { TEXT("slow"), TEXT("medium"), TEXT("fast") };
		Opts.Motions = { TEXT("expand"), TEXT("contract"), TEXT("swirl"), TEXT("trail"), TEXT("pulse"), TEXT("burst"), TEXT("static") };
		Opts.Colors = { TEXT("red"), TEXT("orange"), TEXT("yellow"), TEXT("green"), TEXT("cyan"), TEXT("blue"), TEXT("purple"), TEXT("pink"), TEXT("white") };
		Opts.CountCurves = { TEXT("instant"), TEXT("burst"), TEXT("sustain"), TEXT("fade"), TEXT("pulse") };
		Opts.ComponentCounts = { TEXT("single"), TEXT("few"), TEXT("many") };

		Opts.TagOptions.Add(TEXT("type"), { TEXT("explosion"), TEXT("beam"), TEXT("projectile"), TEXT("aura"), TEXT("shield") });
		Opts.TagOptions.Add(TEXT("element"), { TEXT("fire"), TEXT("ice"), TEXT("electric"), TEXT("poison"), TEXT("water"), TEXT("wind"), TEXT("earth"), TEXT("holy"), TEXT("shadow"), TEXT("arcane") });
		Opts.TagOptions.Add(TEXT("motion"), Opts.Motions);
		Opts.TagOptions.Add(TEXT("shape"), Opts.Shapes);
		Opts.TagOptions.Add(TEXT("color"), Opts.Colors);
		Opts.TagOptions.Add(TEXT("speed"), Opts.Speeds);
		return Opts;
	}
}

void SVFXSearchPanel::Construct(const FArguments& InArgs)
{
	const UVFXSearchSettings* Settings = GetDefault<UVFXSearchSettings>();
	const FString DefaultFolder = Settings ? Settings->DefaultNiagaraFolder : TEXT("/Game/VFX");
	CachedOptions = MakeDefaultKMenuOptions();

	ChildSlot
	[
		SNew(SVerticalBox)

		// ─────────────────── Top Pipeline & Backend Toolbar ───────────────────
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(FMargin(8.0f, 8.0f, 8.0f, 4.0f))
		[
			SNew(SBorder)
			.BorderImage(FAppStyle::GetBrush("ToolPanel.GroupBorder"))
			.Padding(FMargin(8.0f))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot()
				.AutoHeight()
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot()
					.FillWidth(1.0f)
					.VAlign(VAlign_Center)
					.Padding(FMargin(0.0f, 0.0f, 8.0f, 0.0f))
					[
						SAssignNew(BackendStatusText, STextBlock)
						.Text(LOCTEXT("StatusInit", "Backend: Connecting..."))
						.Font(FCoreStyle::GetDefaultFontStyle("Bold", 9))
					]
					+ SHorizontalBox::Slot()
					.AutoWidth()
					.Padding(FMargin(0.0f, 0.0f, 4.0f, 0.0f))
					[
						SNew(SButton)
						.Text(LOCTEXT("ReloadDbBtn", "Reload DB"))
						.OnClicked(this, &SVFXSearchPanel::OnReloadDbClicked)
					]
					+ SHorizontalBox::Slot()
					.AutoWidth()
					[
						SNew(SButton)
						.Text(LOCTEXT("RestartBeBtn", "Restart Backend"))
						.OnClicked(this, &SVFXSearchPanel::OnRestartBackendClicked)
					]
				]

				+ SVerticalBox::Slot()
				.AutoHeight()
				.Padding(FMargin(0.0f, 4.0f, 0.0f, 0.0f))
				[
					SNew(SExpandableArea)
					.AreaTitle(LOCTEXT("CapturePipelineTitle", "Batch Capture & Indexing Pipeline"))
					.InitiallyCollapsed(true)
					.BodyContent()
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot()
						.AutoHeight()
						.Padding(FMargin(0.0f, 4.0f, 0.0f, 0.0f))
						[
							SNew(SHorizontalBox)
							+ SHorizontalBox::Slot()
							.AutoWidth()
							.VAlign(VAlign_Center)
							.Padding(FMargin(0.0f, 0.0f, 6.0f, 0.0f))
							[
								SNew(STextBlock).Text(LOCTEXT("FolderLbl", "Niagara Folder:"))
							]
							+ SHorizontalBox::Slot()
							.FillWidth(1.0f)
							.Padding(FMargin(0.0f, 0.0f, 6.0f, 0.0f))
							[
								SAssignNew(ContentFolderBox, SEditableTextBox)
								.Text(FText::FromString(DefaultFolder))
							]
							+ SHorizontalBox::Slot()
							.AutoWidth()
							.Padding(FMargin(0.0f, 0.0f, 4.0f, 0.0f))
							[
								SNew(SButton)
								.Text(LOCTEXT("CaptureIndexBtn", "Capture & Update Index"))
								.IsEnabled_Lambda([this]() { return !bCaptureInProgress; })
								.OnClicked(this, &SVFXSearchPanel::OnCaptureAndIndexClicked)
							]
							+ SHorizontalBox::Slot()
							.AutoWidth()
							[
								SNew(SButton)
								.Text(LOCTEXT("CancelCapBtn", "Cancel"))
								.Visibility_Lambda([this]() { return bCaptureInProgress ? EVisibility::Visible : EVisibility::Collapsed; })
								.OnClicked(this, &SVFXSearchPanel::OnCancelCaptureClicked)
							]
						]

						+ SVerticalBox::Slot()
						.AutoHeight()
						.Padding(FMargin(0.0f, 6.0f, 0.0f, 0.0f))
						[
							SNew(SHorizontalBox)
							+ SHorizontalBox::Slot()
							.FillWidth(1.0f)
							.VAlign(VAlign_Center)
							.Padding(FMargin(0.0f, 0.0f, 8.0f, 0.0f))
							[
								SAssignNew(PipelineProgressBar, SProgressBar)
								.Percent_Lambda([this]() { return TOptional<float>(CaptureProgressFraction); })
								.Visibility_Lambda([this]() { return bCaptureInProgress ? EVisibility::Visible : EVisibility::Collapsed; })
							]
							+ SHorizontalBox::Slot()
							.AutoWidth()
							.VAlign(VAlign_Center)
							[
								SAssignNew(PipelineStatusText, STextBlock)
								.Text(FText::GetEmpty())
								.ColorAndOpacity(FLinearColor(0.75f, 0.85f, 1.0f, 1.0f))
							]
						]
					]
				]
			]
		]

		// ─────────────────── Query & S/K Fusion Bar ───────────────────
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(FMargin(8.0f, 4.0f))
		[
			SNew(SBorder)
			.BorderImage(FAppStyle::GetBrush("ToolPanel.GroupBorder"))
			.Padding(FMargin(8.0f))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot()
				.AutoHeight()
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot()
					.FillWidth(1.0f)
					.Padding(FMargin(0.0f, 0.0f, 6.0f, 0.0f))
					[
						SAssignNew(QueryTextBox, SEditableTextBox)
						.HintText(LOCTEXT("QueryHint", "Describe VFX (e.g. 'fast expanding blue electric shockwave' or 'slow rising green healing aura')..."))
						.OnTextCommitted(this, &SVFXSearchPanel::OnQueryCommitted)
					]
					+ SHorizontalBox::Slot()
					.AutoWidth()
					.Padding(FMargin(0.0f, 0.0f, 4.0f, 0.0f))
					[
						SNew(SButton)
						.Text(LOCTEXT("SearchBtn", "Search"))
						.OnClicked(this, &SVFXSearchPanel::OnSearchClicked)
					]
					+ SHorizontalBox::Slot()
					.AutoWidth()
					[
						SNew(SButton)
						.Text(LOCTEXT("InferKBtn", "Suggest K Filters"))
						.ToolTipText(LOCTEXT("InferKTip", "Extract K-Menu filters from the text query"))
						.OnClicked(this, &SVFXSearchPanel::OnInferKClicked)
					]
				]

				+ SVerticalBox::Slot()
				.AutoHeight()
				.Padding(FMargin(0.0f, 6.0f, 0.0f, 0.0f))
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot()
					.AutoWidth()
					.VAlign(VAlign_Center)
					.Padding(FMargin(0.0f, 0.0f, 8.0f, 0.0f))
					[
						SNew(STextBlock).Text(LOCTEXT("SemLbl", "Semantic (S)"))
					]
					+ SHorizontalBox::Slot()
					.FillWidth(1.0f)
					.VAlign(VAlign_Center)
					[
						SNew(SSlider)
						.Value(WeightK)
						.MinValue(0.0f)
						.MaxValue(1.0f)
						.OnValueChanged(this, &SVFXSearchPanel::OnWeightSliderChanged)
					]
					+ SHorizontalBox::Slot()
					.AutoWidth()
					.VAlign(VAlign_Center)
					.Padding(FMargin(8.0f, 0.0f, 12.0f, 0.0f))
					[
						SNew(STextBlock).Text(LOCTEXT("KinLbl", "Kinematic (K)"))
					]
					+ SHorizontalBox::Slot()
					.AutoWidth()
					.VAlign(VAlign_Center)
					[
						SAssignNew(WeightLabelText, STextBlock)
						.Text(FText::FromString(FString::Printf(TEXT("S: %.2f | K: %.2f"), 1.0f - WeightK, WeightK)))
						.Font(FCoreStyle::GetDefaultFontStyle("Bold", 9))
					]
				]
			]
		]

		// ─────────────────── Split Workspace (Search Results Left | Scene Controls Right) ───────────────────
		+ SVerticalBox::Slot()
		.FillHeight(1.0f)
		.Padding(FMargin(8.0f, 4.0f, 8.0f, 8.0f))
		[
			SNew(SSplitter)
			.Orientation(Orient_Horizontal)

			+ SSplitter::Slot()
			.Value(0.62f)
			.MinSize(360.0f)
			[
				SNew(SBorder)
				.BorderImage(FAppStyle::GetBrush("ToolPanel.DarkGroupBorder"))
				.Padding(FMargin(6.0f))
				[
					SNew(SScrollBox)

					+ SScrollBox::Slot()
					.Padding(FMargin(0.0f, 0.0f, 0.0f, 6.0f))
					[
						SNew(SExpandableArea)
						.AreaTitle(LOCTEXT("KMenuTitle", "K-Menu Structured Behavioral Filters"))
						.InitiallyCollapsed(true)
						.BodyContent()
						[
							SNew(SBorder)
							.BorderImage(FAppStyle::GetBrush("ToolPanel.GroupBorder"))
							.Padding(FMargin(8.0f))
							[
								SNew(SVerticalBox)
								+ SVerticalBox::Slot()
								.AutoHeight()
								[
									SAssignNew(KMenuDropdownContainer, SVerticalBox)
								]
								+ SVerticalBox::Slot()
								.AutoHeight()
								.Padding(FMargin(0.0f, 6.0f, 0.0f, 0.0f))
								[
									SAssignNew(KMenuTagsContainer, SVerticalBox)
								]
								+ SVerticalBox::Slot()
								.AutoHeight()
								.HAlign(HAlign_Right)
								.Padding(FMargin(0.0f, 6.0f, 0.0f, 0.0f))
								[
									SNew(SButton)
									.Text(LOCTEXT("ClearFiltersBtn", "Clear K-Menu Filters"))
									.OnClicked(this, &SVFXSearchPanel::OnClearFiltersClicked)
								]
							]
						]
					]

					+ SScrollBox::Slot()
					[
						SAssignNew(ResultsWrapBox, SWrapBox)
						.UseAllottedSize(true)
					]
				]
			]

			+ SSplitter::Slot()
			.Value(0.38f)
			.MinSize(280.0f)
			[
				SAssignNew(SceneInspector, SVFXSceneInspector)
			]
		]
	];

	RebuildKMenuWidgets(CachedOptions);
	BindSubsystemEvents();

	DebounceTickerHandle = FTSTicker::GetCoreTicker().AddTicker(
		FTickerDelegate::CreateSP(this, &SVFXSearchPanel::HandleDebounceTick),
		0.05f);

	if (UVFXBackendSubsystem* Backend = GEditor ? GEditor->GetEditorSubsystem<UVFXBackendSubsystem>() : nullptr)
	{
		Backend->EnsureBackendRunning();
	}
}

SVFXSearchPanel::~SVFXSearchPanel()
{
	if (DebounceTickerHandle.IsValid())
	{
		FTSTicker::GetCoreTicker().RemoveTicker(DebounceTickerHandle);
		DebounceTickerHandle.Reset();
	}
	UnbindSubsystemEvents();
}

void SVFXSearchPanel::BindSubsystemEvents()
{
	if (!GEditor) return;

	if (UVFXBackendSubsystem* Backend = GEditor->GetEditorSubsystem<UVFXBackendSubsystem>())
	{
		HealthHandle = Backend->OnHealthChanged.AddSP(this, &SVFXSearchPanel::HandleHealthChanged);
		KMenuOptHandle = Backend->OnKMenuOptions.AddSP(this, &SVFXSearchPanel::HandleKMenuOptionsReceived);
		KMenuInfHandle = Backend->OnKMenuInferred.AddSP(this, &SVFXSearchPanel::HandleKMenuInferred);
		SearchResHandle = Backend->OnSearchResults.AddSP(this, &SVFXSearchPanel::HandleSearchResults);
		ConvertFinHandle = Backend->OnConvertFinished.AddSP(this, &SVFXSearchPanel::HandleConvertFinished);
	}

	if (UVFXBatchCaptureSubsystem* Capture = GEditor->GetEditorSubsystem<UVFXBatchCaptureSubsystem>())
	{
		CapProgHandle = Capture->OnCaptureProgress.AddSP(this, &SVFXSearchPanel::HandleCaptureProgress);
		CapFinHandle = Capture->OnCaptureFinished.AddSP(this, &SVFXSearchPanel::HandleCaptureFinished);
	}
}

void SVFXSearchPanel::UnbindSubsystemEvents()
{
	if (!GEditor) return;

	if (UVFXBackendSubsystem* Backend = GEditor->GetEditorSubsystem<UVFXBackendSubsystem>())
	{
		Backend->OnHealthChanged.Remove(HealthHandle);
		Backend->OnKMenuOptions.Remove(KMenuOptHandle);
		Backend->OnKMenuInferred.Remove(KMenuInfHandle);
		Backend->OnSearchResults.Remove(SearchResHandle);
		Backend->OnConvertFinished.Remove(ConvertFinHandle);
	}

	if (UVFXBatchCaptureSubsystem* Capture = GEditor->GetEditorSubsystem<UVFXBatchCaptureSubsystem>())
	{
		Capture->OnCaptureProgress.Remove(CapProgHandle);
		Capture->OnCaptureFinished.Remove(CapFinHandle);
	}
}

void SVFXSearchPanel::TriggerSearch()
{
	bPendingDebouncedSearch = false;
	const FString QueryStr = QueryTextBox.IsValid() ? QueryTextBox->GetText().ToString().TrimStartAndEnd() : FString();
	if (QueryStr.IsEmpty() && !ActiveFilter.HasAnySelection())
	{
		return;
	}

	if (UVFXBackendSubsystem* Backend = GEditor ? GEditor->GetEditorSubsystem<UVFXBackendSubsystem>() : nullptr)
	{
		if (PipelineStatusText.IsValid())
		{
			PipelineStatusText->SetText(LOCTEXT("SearchingMsg", "Searching..."));
		}
		Backend->SearchAsync(QueryStr, ActiveFilter, 1.0f - WeightK, WeightK, 24);
	}
}

void SVFXSearchPanel::QueueDebouncedSearch()
{
	bPendingDebouncedSearch = true;
	DebounceRemaining = 0.35f;
}

bool SVFXSearchPanel::HandleDebounceTick(float DeltaTime)
{
	if (bPendingDebouncedSearch)
	{
		DebounceRemaining -= DeltaTime;
		if (DebounceRemaining <= 0.0f)
		{
			TriggerSearch();
		}
	}
	return true;
}

void SVFXSearchPanel::OnQueryCommitted(const FText& NewText, ETextCommit::Type CommitType)
{
	if (CommitType == ETextCommit::OnEnter)
	{
		TriggerSearch();
	}
}

void SVFXSearchPanel::OnWeightSliderChanged(float NewValue)
{
	WeightK = FMath::Clamp(NewValue, 0.0f, 1.0f);
	if (WeightLabelText.IsValid())
	{
		WeightLabelText->SetText(FText::FromString(FString::Printf(TEXT("S: %.2f | K: %.2f"), 1.0f - WeightK, WeightK)));
	}
	QueueDebouncedSearch();
}

FReply SVFXSearchPanel::OnSearchClicked()
{
	TriggerSearch();
	return FReply::Handled();
}

FReply SVFXSearchPanel::OnInferKClicked()
{
	const FString QueryStr = QueryTextBox.IsValid() ? QueryTextBox->GetText().ToString().TrimStartAndEnd() : FString();
	if (!QueryStr.IsEmpty())
	{
		if (UVFXBackendSubsystem* Backend = GEditor ? GEditor->GetEditorSubsystem<UVFXBackendSubsystem>() : nullptr)
		{
			Backend->InferKMenuAsync(QueryStr, false);
		}
	}
	return FReply::Handled();
}

FReply SVFXSearchPanel::OnClearFiltersClicked()
{
	ActiveFilter.Reset();
	RebuildKMenuWidgets(CachedOptions);
	TriggerSearch();
	return FReply::Handled();
}

FReply SVFXSearchPanel::OnCaptureAndIndexClicked()
{
	UVFXBatchCaptureSubsystem* Capture = GEditor ? GEditor->GetEditorSubsystem<UVFXBatchCaptureSubsystem>() : nullptr;
	if (!Capture || Capture->IsCaptureRunning())
	{
		return FReply::Handled();
	}

	const UVFXSearchSettings* Settings = GetDefault<UVFXSearchSettings>();
	FVFXCaptureConfig Config;
	Config.ContentFolder = ContentFolderBox.IsValid() ? ContentFolderBox->GetText().ToString().TrimStartAndEnd() : TEXT("/Game/VFX");
	if (Settings)
	{
		Config.SimulationDuration = Settings->SimulationDuration;
		Config.FrameRate = Settings->CaptureFrameRate;
		Config.ViewCount = Settings->ViewCount;
		Config.Resolution = Settings->CaptureResolution;
		Config.JpegQuality = Settings->JpegQuality;
	}
	Config.bResumeExisting = true;

	bAutoConvertAfterCapture = true;
	bCaptureInProgress = Capture->StartBatchCapture(Config);
	CaptureProgressFraction = 0.0f;
	if (!bCaptureInProgress && PipelineStatusText.IsValid())
	{
		PipelineStatusText->SetText(LOCTEXT("CaptureNoneMsg", "No Niagara assets found in folder."));
	}
	return FReply::Handled();
}

FReply SVFXSearchPanel::OnCancelCaptureClicked()
{
	if (UVFXBatchCaptureSubsystem* Capture = GEditor ? GEditor->GetEditorSubsystem<UVFXBatchCaptureSubsystem>() : nullptr)
	{
		bAutoConvertAfterCapture = false;
		Capture->CancelBatchCapture();
	}
	return FReply::Handled();
}

FReply SVFXSearchPanel::OnReloadDbClicked()
{
	if (UVFXBackendSubsystem* Backend = GEditor ? GEditor->GetEditorSubsystem<UVFXBackendSubsystem>() : nullptr)
	{
		Backend->ReloadDatabaseAsync();
	}
	return FReply::Handled();
}

FReply SVFXSearchPanel::OnRestartBackendClicked()
{
	if (UVFXBackendSubsystem* Backend = GEditor ? GEditor->GetEditorSubsystem<UVFXBackendSubsystem>() : nullptr)
	{
		Backend->StopBackendProcess();
		Backend->EnsureBackendRunning();
	}
	return FReply::Handled();
}

void SVFXSearchPanel::HandleHealthChanged(bool bConnected, int32 RecordCount, const FString& StatusText)
{
	if (BackendStatusText.IsValid())
	{
		BackendStatusText->SetText(FText::FromString(TEXT("Backend: ") + StatusText));
		BackendStatusText->SetColorAndOpacity(bConnected ? FLinearColor(0.35f, 0.90f, 0.50f, 1.0f) : FLinearColor(0.95f, 0.45f, 0.35f, 1.0f));
	}
}

void SVFXSearchPanel::HandleKMenuOptionsReceived(bool bSuccess, const FVFXKMenuOptions& Options)
{
	if (!bSuccess)
	{
		return;
	}

	auto Merge = [](const TArray<FString>& A, const TArray<FString>& B)
	{
		TArray<FString> Out = A;
		for (const FString& Item : B)
		{
			Out.AddUnique(Item);
		}
		return Out;
	};

	FVFXKMenuOptions Defaults = MakeDefaultKMenuOptions();
	CachedOptions.Shapes = Merge(Defaults.Shapes, Options.Shapes);
	CachedOptions.Roles = Merge(Defaults.Roles, Options.Roles);
	CachedOptions.Durations = Merge(Defaults.Durations, Options.Durations);
	CachedOptions.Speeds = Merge(Defaults.Speeds, Options.Speeds);
	CachedOptions.Motions = Merge(Defaults.Motions, Options.Motions);
	CachedOptions.Colors = Merge(Defaults.Colors, Options.Colors);
	CachedOptions.CountCurves = Merge(Defaults.CountCurves, Options.CountCurves);
	CachedOptions.ComponentCounts = Merge(Defaults.ComponentCounts, Options.ComponentCounts);

	for (const auto& Pair : Options.TagOptions)
	{
		TArray<FString>& Target = CachedOptions.TagOptions.FindOrAdd(Pair.Key);
		for (const FString& Val : Pair.Value)
		{
			Target.AddUnique(Val);
		}
	}

	RebuildKMenuWidgets(CachedOptions);
}

void SVFXSearchPanel::HandleKMenuInferred(bool bSuccess, const FVFXKMenuFilter& Inferred)
{
	if (!bSuccess)
	{
		return;
	}
	ActiveFilter = Inferred;
	RebuildKMenuWidgets(CachedOptions);
	TriggerSearch();
}

void SVFXSearchPanel::HandleSearchResults(bool bSuccess, const TArray<FVFXSearchResultItem>& Results)
{
	if (!ResultsWrapBox.IsValid())
	{
		return;
	}

	ResultsWrapBox->ClearChildren();
	if (!bSuccess)
	{
		if (PipelineStatusText.IsValid())
		{
			PipelineStatusText->SetText(LOCTEXT("SearchErr", "Search request failed. Check Backend status."));
		}
		return;
	}

	if (PipelineStatusText.IsValid())
	{
		PipelineStatusText->SetText(FText::FromString(FString::Printf(TEXT("Showing %d matching Niagara systems"), Results.Num())));
	}

	for (const FVFXSearchResultItem& Item : Results)
	{
		ResultsWrapBox->AddSlot()
		[
			SNew(SVFXResultCard).Item(Item)
		];
	}
}

void SVFXSearchPanel::HandleCaptureProgress(int32 Processed, int32 Total, const FString& CurrentAsset)
{
	CaptureProgressFraction = Total > 0 ? static_cast<float>(Processed) / static_cast<float>(Total) : 0.0f;
	if (PipelineStatusText.IsValid())
	{
		PipelineStatusText->SetText(FText::FromString(FString::Printf(TEXT("Capturing [%d/%d]: %s"), Processed, Total, *CurrentAsset)));
	}
}

void SVFXSearchPanel::HandleCaptureFinished(bool bSuccess, int32 ProcessedCount, const FString& Message)
{
	bCaptureInProgress = false;
	CaptureProgressFraction = bSuccess ? 1.0f : 0.0f;
	if (PipelineStatusText.IsValid())
	{
		PipelineStatusText->SetText(FText::FromString(Message));
	}

	if (bSuccess && bAutoConvertAfterCapture)
	{
		bAutoConvertAfterCapture = false;
		if (UVFXBackendSubsystem* Backend = GEditor ? GEditor->GetEditorSubsystem<UVFXBackendSubsystem>() : nullptr)
		{
			if (Backend->RunDatabaseConvertAsync() && PipelineStatusText.IsValid())
			{
				PipelineStatusText->SetText(LOCTEXT("ConvertingMsg", "Generating VLM semantic descriptions & embeddings in SearchBE..."));
			}
		}
	}
}

void SVFXSearchPanel::HandleConvertFinished(bool bSuccess, const FString& Message)
{
	if (PipelineStatusText.IsValid())
	{
		PipelineStatusText->SetText(FText::FromString(Message));
	}
}

FString SVFXSearchPanel::GetFieldValue(const FString& FieldKey) const
{
	if (FieldKey == TEXT("shape")) return ActiveFilter.Shape;
	if (FieldKey == TEXT("role")) return ActiveFilter.Role;
	if (FieldKey == TEXT("duration")) return ActiveFilter.Duration;
	if (FieldKey == TEXT("speed")) return ActiveFilter.Speed;
	if (FieldKey == TEXT("motion")) return ActiveFilter.Motion;
	if (FieldKey == TEXT("color")) return ActiveFilter.Color;
	if (FieldKey == TEXT("countCurve")) return ActiveFilter.CountCurve;
	if (FieldKey == TEXT("componentCount")) return ActiveFilter.ComponentCount;
	return FString();
}

void SVFXSearchPanel::SetFieldValue(const FString& FieldKey, const FString& Value)
{
	const FString Clean = (Value == TEXT("<Any>")) ? FString() : Value;
	if (FieldKey == TEXT("shape")) ActiveFilter.Shape = Clean;
	else if (FieldKey == TEXT("role")) ActiveFilter.Role = Clean;
	else if (FieldKey == TEXT("duration")) ActiveFilter.Duration = Clean;
	else if (FieldKey == TEXT("speed")) ActiveFilter.Speed = Clean;
	else if (FieldKey == TEXT("motion")) ActiveFilter.Motion = Clean;
	else if (FieldKey == TEXT("color")) ActiveFilter.Color = Clean;
	else if (FieldKey == TEXT("countCurve")) ActiveFilter.CountCurve = Clean;
	else if (FieldKey == TEXT("componentCount")) ActiveFilter.ComponentCount = Clean;
}

void SVFXSearchPanel::ToggleTagValue(const FString& Category, const FString& Value, bool bChecked)
{
	TArray<FString>& List = ActiveFilter.Tags.FindOrAdd(Category);
	if (bChecked)
	{
		List.AddUnique(Value);
	}
	else
	{
		List.Remove(Value);
	}
	QueueDebouncedSearch();
}

bool SVFXSearchPanel::IsTagSelected(const FString& Category, const FString& Value) const
{
	if (const TArray<FString>* List = ActiveFilter.Tags.Find(Category))
	{
		return List->Contains(Value);
	}
	return false;
}

TSharedRef<SWidget> SVFXSearchPanel::BuildDropdownRow(const FString& Label, const FString& FieldKey, const TArray<FString>& Choices)
{
	TSharedPtr<TArray<TSharedPtr<FString>>>& SourcePtr = DropdownOptionSources.FindOrAdd(FieldKey);
	if (!SourcePtr.IsValid())
	{
		SourcePtr = MakeShared<TArray<TSharedPtr<FString>>>();
	}
	TArray<TSharedPtr<FString>>& Source = *SourcePtr;
	Source.Reset();
	Source.Add(MakeShared<FString>(TEXT("<Any>")));

	TSharedPtr<FString> InitiallySelected = Source[0];
	const FString Current = GetFieldValue(FieldKey);
	for (const FString& Choice : Choices)
	{
		TSharedPtr<FString> Opt = MakeShared<FString>(Choice);
		Source.Add(Opt);
		if (!Current.IsEmpty() && Choice.Equals(Current, ESearchCase::IgnoreCase))
		{
			InitiallySelected = Opt;
		}
	}

	return SNew(SBox)
		.MinDesiredWidth(160.0f)
		.Padding(FMargin(0.0f, 2.0f, 10.0f, 2.0f))
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot()
			.AutoWidth()
			.VAlign(VAlign_Center)
			.Padding(FMargin(0.0f, 0.0f, 4.0f, 0.0f))
			[
				SNew(STextBlock)
				.Text(FText::FromString(Label + TEXT(":")))
				.Font(FCoreStyle::GetDefaultFontStyle("Regular", 8))
			]
			+ SHorizontalBox::Slot()
			.FillWidth(1.0f)
			[
				SNew(SComboBox<TSharedPtr<FString>>)
				.OptionsSource(SourcePtr.Get())
				.InitiallySelectedItem(InitiallySelected)
				.OnGenerateWidget_Lambda([](TSharedPtr<FString> Item)
				{
					return SNew(STextBlock).Text(FText::FromString(Item.IsValid() ? *Item : TEXT("<Any>")));
				})
				.OnSelectionChanged_Lambda([this, FieldKey](TSharedPtr<FString> NewItem, ESelectInfo::Type SelectType)
				{
					if (NewItem.IsValid() && SelectType != ESelectInfo::Direct)
					{
						SetFieldValue(FieldKey, *NewItem);
						QueueDebouncedSearch();
					}
				})
				[
					SNew(STextBlock)
					.Text_Lambda([this, FieldKey]()
					{
						const FString Val = GetFieldValue(FieldKey);
						return FText::FromString(Val.IsEmpty() ? TEXT("<Any>") : Val);
					})
				]
			]
		];
}

void SVFXSearchPanel::RebuildKMenuWidgets(const FVFXKMenuOptions& Options)
{
	if (!KMenuDropdownContainer.IsValid() || !KMenuTagsContainer.IsValid())
	{
		return;
	}

	KMenuDropdownContainer->ClearChildren();
	KMenuTagsContainer->ClearChildren();
	DropdownOptionSources.Empty();

	TSharedRef<SWrapBox> DropdownWrap = SNew(SWrapBox).UseAllottedSize(true);
	DropdownWrap->AddSlot()[ BuildDropdownRow(TEXT("Shape"), TEXT("shape"), Options.Shapes) ];
	DropdownWrap->AddSlot()[ BuildDropdownRow(TEXT("Role"), TEXT("role"), Options.Roles) ];
	DropdownWrap->AddSlot()[ BuildDropdownRow(TEXT("Motion"), TEXT("motion"), Options.Motions) ];
	DropdownWrap->AddSlot()[ BuildDropdownRow(TEXT("Color"), TEXT("color"), Options.Colors) ];
	DropdownWrap->AddSlot()[ BuildDropdownRow(TEXT("Speed"), TEXT("speed"), Options.Speeds) ];
	DropdownWrap->AddSlot()[ BuildDropdownRow(TEXT("Duration"), TEXT("duration"), Options.Durations) ];
	DropdownWrap->AddSlot()[ BuildDropdownRow(TEXT("CountCurve"), TEXT("countCurve"), Options.CountCurves) ];
	DropdownWrap->AddSlot()[ BuildDropdownRow(TEXT("Emitters"), TEXT("componentCount"), Options.ComponentCounts) ];
	KMenuDropdownContainer->AddSlot().AutoHeight()[ DropdownWrap ];

	static const TArray<FString> TagOrder = { TEXT("type"), TEXT("element"), TEXT("motion"), TEXT("color") };
	for (const FString& Cat : TagOrder)
	{
		const TArray<FString>* Vals = Options.TagOptions.Find(Cat);
		if (!Vals || Vals->Num() == 0)
		{
			continue;
		}

		TSharedRef<SWrapBox> TagWrap = SNew(SWrapBox).UseAllottedSize(true);
		for (const FString& Val : *Vals)
		{
			TagWrap->AddSlot()
			.Padding(FMargin(2.0f))
			[
				SNew(SCheckBox)
				.Style(FAppStyle::Get(), "ToggleButtonCheckbox")
				.IsChecked_Lambda([this, Cat, Val]()
				{
					return IsTagSelected(Cat, Val) ? ECheckBoxState::Checked : ECheckBoxState::Unchecked;
				})
				.OnCheckStateChanged_Lambda([this, Cat, Val](ECheckBoxState NewState)
				{
					ToggleTagValue(Cat, Val, NewState == ECheckBoxState::Checked);
				})
				[
					SNew(STextBlock)
					.Text(FText::FromString(Val))
					.Font(FCoreStyle::GetDefaultFontStyle("Regular", 8))
					.Margin(FMargin(4.0f, 1.0f))
				]
			];
		}

		KMenuTagsContainer->AddSlot()
		.AutoHeight()
		.Padding(FMargin(0.0f, 2.0f))
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot()
			.AutoWidth()
			.VAlign(VAlign_Center)
			.Padding(FMargin(0.0f, 0.0f, 6.0f, 0.0f))
			[
				SNew(SBox).WidthOverride(58.0f)
				[
					SNew(STextBlock)
					.Text(FText::FromString(Cat + TEXT(":")))
					.Font(FCoreStyle::GetDefaultFontStyle("Bold", 8))
				]
			]
			+ SHorizontalBox::Slot()
			.FillWidth(1.0f)
			[
				TagWrap
			]
		];
	}
}

#undef LOCTEXT_NAMESPACE
