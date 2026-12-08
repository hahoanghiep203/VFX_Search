#include "SVFXSceneInspector.h"

#include "Editor.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "LevelEditorViewport.h"
#include "NiagaraActor.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"
#include "NiagaraUserRedirectionParameterStore.h"
#include "ScopedTransaction.h"
#include "Selection.h"
#include "Styling/AppStyle.h"
#include "Styling/CoreStyle.h"
#include "Subsystems/AssetEditorSubsystem.h"
#include "Widgets/Colors/SColorBlock.h"
#include "Widgets/Colors/SColorPicker.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SCheckBox.h"
#include "Widgets/Input/SNumericEntryBox.h"
#include "Widgets/Input/SSlider.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SExpandableArea.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SSeparator.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "SVFXSceneInspector"

namespace VFXSceneInspectorHelpers
{
	template<typename T>
	T ReadLiveParameterValue(const UNiagaraComponent* Comp, const FNiagaraVariable& Var, const T& Fallback)
	{
		if (!Comp)
		{
			return Fallback;
		}
		if (TOptional<T> OverrideVal = Comp->GetOverrideParameters().GetParameterValue<T>(Var))
		{
			return OverrideVal.GetValue();
		}
		if (const UNiagaraSystem* System = Comp->GetAsset())
		{
			if (TOptional<T> DefaultVal = System->GetExposedParameters().GetParameterValue<T>(Var))
			{
				return DefaultVal.GetValue();
			}
		}
		return Fallback;
	}

	FString FormatVarDisplayName(const FNiagaraVariable& Var)
	{
		FString NameStr = Var.GetName().ToString();
		NameStr.RemoveFromStart(TEXT("User."));
		return NameStr;
	}
}

void SVFXSceneInspector::Construct(const FArguments& InArgs)
{
	ChildSlot
	[
		SNew(SBorder)
		.BorderImage(FAppStyle::GetBrush("ToolPanel.DarkGroupBorder"))
		.Padding(FMargin(6.0f))
		[
			SNew(SVerticalBox)

			// ─────────────────── Pane Header ───────────────────
			+ SVerticalBox::Slot()
			.AutoHeight()
			.Padding(FMargin(2.0f, 0.0f, 2.0f, 6.0f))
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot()
				.FillWidth(1.0f)
				.VAlign(VAlign_Center)
				[
					SNew(STextBlock)
					.Text(LOCTEXT("InspectorTitle", "Scene VFX & Controls"))
					.Font(FCoreStyle::GetDefaultFontStyle("Bold", 11))
				]
				+ SHorizontalBox::Slot()
				.AutoWidth()
				[
					SNew(SButton)
					.Text(LOCTEXT("RefreshBtn", "Refresh"))
					.ToolTipText(LOCTEXT("RefreshTip", "Rescan Level for Niagara VFX actors"))
					.OnClicked(this, &SVFXSceneInspector::OnRefreshClicked)
				]
			]

			// ─────────────────── Scrollable Inspector Body ───────────────────
			+ SVerticalBox::Slot()
			.FillHeight(1.0f)
			[
				SNew(SScrollBox)

				// 1. Scene VFX Outliner
				+ SScrollBox::Slot()
				.Padding(FMargin(0.0f, 0.0f, 0.0f, 6.0f))
				[
					SNew(SBorder)
					.BorderImage(FAppStyle::GetBrush("ToolPanel.GroupBorder"))
					.Padding(FMargin(6.0f))
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot()
						.AutoHeight()
						.Padding(FMargin(0.0f, 0.0f, 0.0f, 4.0f))
						[
							SNew(STextBlock)
							.Text(LOCTEXT("OutlinerLbl", "Active VFX in Level"))
							.Font(FCoreStyle::GetDefaultFontStyle("Bold", 9))
						]
						+ SVerticalBox::Slot()
						.AutoHeight()
						[
							SNew(SBox)
							.MaxDesiredHeight(180.0f)
							[
								SNew(SScrollBox)
								+ SScrollBox::Slot()
								[
									SAssignNew(SceneActorsContainer, SVerticalBox)
								]
							]
						]
					]
				]

				// Placeholder when nothing is selected
				+ SScrollBox::Slot()
				.Padding(FMargin(0.0f, 4.0f))
				[
					SNew(SBorder)
					.BorderImage(FAppStyle::GetBrush("ToolPanel.GroupBorder"))
					.Padding(FMargin(10.0f))
					.Visibility(this, &SVFXSceneInspector::GetEmptySelectionVisibility)
					[
						SNew(STextBlock)
						.AutoWrapText(true)
						.Text(LOCTEXT("NoActorHint", "Click 'Spawn' on any search result (or pick an effect in the list above / Viewport) to control Play/Pause, Speed, Transform, and User Parameters."))
						.ColorAndOpacity(FLinearColor(0.75f, 0.78f, 0.85f, 1.0f))
					]
				]

				// Selected Actor Controls
				+ SScrollBox::Slot()
				[
					SNew(SVerticalBox)
					.Visibility(this, &SVFXSceneInspector::GetInspectorControlsVisibility)

					// 2. Playback & Visibility Controls
					+ SVerticalBox::Slot()
					.AutoHeight()
					.Padding(FMargin(0.0f, 0.0f, 0.0f, 6.0f))
					[
						SNew(SBorder)
						.BorderImage(FAppStyle::GetBrush("ToolPanel.GroupBorder"))
						.Padding(FMargin(8.0f))
						[
							SNew(SVerticalBox)

							+ SVerticalBox::Slot()
							.AutoHeight()
							[
								SNew(STextBlock)
								.Text(this, &SVFXSceneInspector::GetSelectedHeaderText)
								.Font(FCoreStyle::GetDefaultFontStyle("Bold", 10))
							]
							+ SVerticalBox::Slot()
							.AutoHeight()
							.Padding(FMargin(0.0f, 2.0f, 0.0f, 6.0f))
							[
								SNew(STextBlock)
								.Text(this, &SVFXSceneInspector::GetPlaybackStatusText)
								.Font(FCoreStyle::GetDefaultFontStyle("Regular", 8))
								.ColorAndOpacity(FLinearColor(0.70f, 0.85f, 1.0f, 1.0f))
							]

							// Transport Row
							+ SVerticalBox::Slot()
							.AutoHeight()
							[
								SNew(SHorizontalBox)
								+ SHorizontalBox::Slot()
								.AutoWidth()
								.Padding(FMargin(0.0f, 0.0f, 4.0f, 0.0f))
								[
									SNew(SButton)
									.Text(this, &SVFXSceneInspector::GetPlayPauseButtonLabel)
									.OnClicked(this, &SVFXSceneInspector::OnPlayPauseClicked)
								]
								+ SHorizontalBox::Slot()
								.AutoWidth()
								.Padding(FMargin(0.0f, 0.0f, 4.0f, 0.0f))
								[
									SNew(SButton)
									.Text(LOCTEXT("RestartBtn", "Restart"))
									.OnClicked(this, &SVFXSceneInspector::OnRestartClicked)
								]
								+ SHorizontalBox::Slot()
								.AutoWidth()
								.Padding(FMargin(0.0f, 0.0f, 4.0f, 0.0f))
								[
									SNew(SButton)
									.Text(LOCTEXT("StopBtn", "Stop"))
									.OnClicked(this, &SVFXSceneInspector::OnStopClicked)
								]
								+ SHorizontalBox::Slot()
								.AutoWidth()
								.Padding(FMargin(0.0f, 0.0f, 4.0f, 0.0f))
								[
									SNew(SButton)
									.Text(this, &SVFXSceneInspector::GetSoloButtonLabel)
									.ToolTipText(LOCTEXT("SoloTip", "Force solo simulation mode on this Niagara component"))
									.OnClicked(this, &SVFXSceneInspector::OnSoloToggleClicked)
								]
								+ SHorizontalBox::Slot()
								.FillWidth(1.0f)
								.HAlign(HAlign_Right)
								[
									SNew(SButton)
									.Text(LOCTEXT("EditAssetBtn", "Edit Asset"))
									.ToolTipText(LOCTEXT("EditAssetTip", "Open full Niagara Asset Editor for this system"))
									.OnClicked(this, &SVFXSceneInspector::OnOpenAssetEditorClicked)
								]
							]

							// Speed Slider Row
							+ SVerticalBox::Slot()
							.AutoHeight()
							.Padding(FMargin(0.0f, 8.0f, 0.0f, 0.0f))
							[
								SNew(SHorizontalBox)
								+ SHorizontalBox::Slot()
								.AutoWidth()
								.VAlign(VAlign_Center)
								.Padding(FMargin(0.0f, 0.0f, 6.0f, 0.0f))
								[
									SNew(STextBlock).Text(LOCTEXT("SpeedLbl", "Speed:"))
								]
								+ SHorizontalBox::Slot()
								.FillWidth(1.0f)
								.VAlign(VAlign_Center)
								[
									SNew(SSlider)
									.Value(this, &SVFXSceneInspector::GetSpeedValue)
									.MinValue(0.1f)
									.MaxValue(3.0f)
									.OnValueChanged(this, &SVFXSceneInspector::OnSpeedSliderChanged)
								]
								+ SHorizontalBox::Slot()
								.AutoWidth()
								.VAlign(VAlign_Center)
								.Padding(FMargin(6.0f, 0.0f))
								[
									SNew(STextBlock)
									.Text(this, &SVFXSceneInspector::GetSpeedReadoutText)
									.Font(FCoreStyle::GetDefaultFontStyle("Bold", 9))
								]
								+ SHorizontalBox::Slot()
								.AutoWidth()
								[
									SNew(SButton)
									.Text(LOCTEXT("ResetSpdBtn", "1x"))
									.OnClicked(this, &SVFXSceneInspector::OnResetSpeedClicked)
								]
							]
						]
					]

					// 3. Quick Transform Section
					+ SVerticalBox::Slot()
					.AutoHeight()
					.Padding(FMargin(0.0f, 0.0f, 0.0f, 6.0f))
					[
						SNew(SExpandableArea)
						.AreaTitle(LOCTEXT("TransformAreaTitle", "Quick Transform (Per-Instance, Ctrl+Z)"))
						.InitiallyCollapsed(false)
						.BodyContent()
						[
							SNew(SBorder)
							.BorderImage(FAppStyle::GetBrush("ToolPanel.GroupBorder"))
							.Padding(FMargin(8.0f))
							[
								SNew(SVerticalBox)

								// Quick Placement Buttons
								+ SVerticalBox::Slot()
								.AutoHeight()
								.Padding(FMargin(0.0f, 0.0f, 0.0f, 6.0f))
								[
									SNew(SHorizontalBox)
									+ SHorizontalBox::Slot()
									.AutoWidth()
									.Padding(FMargin(0.0f, 0.0f, 4.0f, 0.0f))
									[
										SNew(SButton)
										.Text(LOCTEXT("MoveToCamBtn", "Bring to Camera"))
										.ToolTipText(LOCTEXT("MoveToCamTip", "Move selected VFX 400 cm in front of the active viewport camera"))
										.OnClicked(this, &SVFXSceneInspector::OnMoveToCameraClicked)
									]
									+ SHorizontalBox::Slot()
									.AutoWidth()
									[
										SNew(SButton)
										.Text(LOCTEXT("ResetRotScaleBtn", "Reset Rot & Scale"))
										.OnClicked(this, &SVFXSceneInspector::OnResetRotationAndScaleClicked)
									]
								]

								// Uniform Scale Slider
								+ SVerticalBox::Slot()
								.AutoHeight()
								.Padding(FMargin(0.0f, 0.0f, 0.0f, 6.0f))
								[
									SNew(SHorizontalBox)
									+ SHorizontalBox::Slot()
									.AutoWidth()
									.VAlign(VAlign_Center)
									.Padding(FMargin(0.0f, 0.0f, 6.0f, 0.0f))
									[
										SNew(STextBlock).Text(LOCTEXT("UniformScaleLbl", "Size:"))
									]
									+ SHorizontalBox::Slot()
									.FillWidth(1.0f)
									.VAlign(VAlign_Center)
									[
										SNew(SSlider)
										.Value(this, &SVFXSceneInspector::GetUniformScaleValue)
										.MinValue(0.1f)
										.MaxValue(5.0f)
										.OnValueChanged(this, &SVFXSceneInspector::OnUniformScaleSliderChanged)
									]
									+ SHorizontalBox::Slot()
									.AutoWidth()
									.VAlign(VAlign_Center)
									.Padding(FMargin(6.0f, 0.0f, 0.0f, 0.0f))
									[
										SNew(STextBlock)
										.Text(this, &SVFXSceneInspector::GetUniformScaleReadoutText)
										.Font(FCoreStyle::GetDefaultFontStyle("Bold", 9))
									]
								]

								// Location XYZ
								+ SVerticalBox::Slot()
								.AutoHeight()
								.Padding(FMargin(0.0f, 2.0f))
								[
									BuildTransformAxisGroup(
										LOCTEXT("LocationLbl", "Location (cm)"),
										[](const ANiagaraActor* Actor) { return Actor->GetActorLocation(); },
										[](ANiagaraActor* Actor, const FVector& V) { Actor->SetActorLocation(V); },
										LOCTEXT("TxLoc", "Edit VFX Location"),
										5.0)
								]

								// Rotation Pitch/Yaw/Roll
								+ SVerticalBox::Slot()
								.AutoHeight()
								.Padding(FMargin(0.0f, 2.0f))
								[
									BuildTransformAxisGroup(
										LOCTEXT("RotationLbl", "Rotation (deg)"),
										[](const ANiagaraActor* Actor)
										{
											const FRotator R = Actor->GetActorRotation();
											return FVector(R.Roll, R.Pitch, R.Yaw);
										},
										[](ANiagaraActor* Actor, const FVector& V)
										{
											Actor->SetActorRotation(FRotator(V.Y, V.Z, V.X));
										},
										LOCTEXT("TxRot", "Edit VFX Rotation"),
										1.0)
								]

								// Scale XYZ
								+ SVerticalBox::Slot()
								.AutoHeight()
								.Padding(FMargin(0.0f, 2.0f))
								[
									BuildTransformAxisGroup(
										LOCTEXT("ScaleLbl", "Scale"),
										[](const ANiagaraActor* Actor) { return Actor->GetActorScale3D(); },
										[](ANiagaraActor* Actor, const FVector& V)
										{
											Actor->SetActorScale3D(FVector(
												FMath::Max(0.01, V.X),
												FMath::Max(0.01, V.Y),
												FMath::Max(0.01, V.Z)));
										},
										LOCTEXT("TxScale", "Edit VFX Scale"),
										0.05)
								]
							]
						]
					]

					// 4. Dynamic Niagara User Parameters
					+ SVerticalBox::Slot()
					.AutoHeight()
					[
						SNew(SExpandableArea)
						.AreaTitle(LOCTEXT("UserParamsTitle", "Niagara User Parameters (Per-Instance)"))
						.InitiallyCollapsed(false)
						.BodyContent()
						[
							SNew(SBorder)
							.BorderImage(FAppStyle::GetBrush("ToolPanel.GroupBorder"))
							.Padding(FMargin(8.0f))
							[
								SNew(SVerticalBox)
								+ SVerticalBox::Slot()
								.AutoHeight()
								.HAlign(HAlign_Right)
								.Padding(FMargin(0.0f, 0.0f, 0.0f, 4.0f))
								[
									SNew(SButton)
									.Text(LOCTEXT("ResetParamsBtn", "Reset Parameter Overrides"))
									.OnClicked(this, &SVFXSceneInspector::OnResetUserParamsClicked)
								]
								+ SVerticalBox::Slot()
								.AutoHeight()
								[
									SAssignNew(UserParamsContainer, SVerticalBox)
								]
							]
						]
					]
				]
			]
		]
	];

	BindEditorEvents();
	RefreshSceneList();
}

SVFXSceneInspector::~SVFXSceneInspector()
{
	UnbindEditorEvents();
}

void SVFXSceneInspector::BindEditorEvents()
{
	SelectionChangedHandle = USelection::SelectionChangedEvent.AddSP(
		this, &SVFXSceneInspector::HandleEditorSelectionChanged);

	if (GEngine)
	{
		ActorAddedHandle = GEngine->OnLevelActorAdded().AddSP(
			this, &SVFXSceneInspector::HandleLevelActorAddedOrDeleted);
		ActorDeletedHandle = GEngine->OnLevelActorDeleted().AddSP(
			this, &SVFXSceneInspector::HandleLevelActorAddedOrDeleted);
	}

	MapChangedHandle = FEditorDelegates::MapChange.AddSP(
		this, &SVFXSceneInspector::HandleMapChanged);
}

void SVFXSceneInspector::UnbindEditorEvents()
{
	if (SelectionChangedHandle.IsValid())
	{
		USelection::SelectionChangedEvent.Remove(SelectionChangedHandle);
		SelectionChangedHandle.Reset();
	}
	if (GEngine)
	{
		if (ActorAddedHandle.IsValid())
		{
			GEngine->OnLevelActorAdded().Remove(ActorAddedHandle);
			ActorAddedHandle.Reset();
		}
		if (ActorDeletedHandle.IsValid())
		{
			GEngine->OnLevelActorDeleted().Remove(ActorDeletedHandle);
			ActorDeletedHandle.Reset();
		}
	}
	if (MapChangedHandle.IsValid())
	{
		FEditorDelegates::MapChange.Remove(MapChangedHandle);
		MapChangedHandle.Reset();
	}
}

void SVFXSceneInspector::HandleEditorSelectionChanged(UObject* NewSelection)
{
	SyncSelectedActorFromEditor();
	RebuildActorListWidgets();
	RebuildUserParameterWidgets();
}

void SVFXSceneInspector::HandleLevelActorAddedOrDeleted(AActor* InActor)
{
	if (InActor && InActor->IsA<ANiagaraActor>())
	{
		RefreshSceneList();
	}
}

void SVFXSceneInspector::HandleMapChanged(uint32 MapChangeFlags)
{
	SelectedNiagaraActor.Reset();
	LastBuiltParamsActor.Reset();
	RefreshSceneList();
}

void SVFXSceneInspector::RefreshSceneList()
{
	SyncSelectedActorFromEditor();
	RebuildActorListWidgets();
	RebuildUserParameterWidgets();
}

void SVFXSceneInspector::SyncSelectedActorFromEditor()
{
	if (!GEditor)
	{
		SelectedNiagaraActor.Reset();
		return;
	}

	USelection* ActorSelection = GEditor->GetSelectedActors();
	if (!ActorSelection)
	{
		SelectedNiagaraActor.Reset();
		return;
	}

	ANiagaraActor* FoundActor = nullptr;
	for (FSelectionIterator It(*ActorSelection); It; ++It)
	{
		if (ANiagaraActor* NiagaraActor = Cast<ANiagaraActor>(*It))
		{
			if (IsValid(NiagaraActor))
			{
				FoundActor = NiagaraActor;
				break;
			}
		}
	}

	SelectedNiagaraActor = FoundActor;
}

ANiagaraActor* SVFXSceneInspector::GetSelectedNiagaraActor() const
{
	ANiagaraActor* Actor = SelectedNiagaraActor.Get();
	return IsValid(Actor) ? Actor : nullptr;
}

UNiagaraComponent* SVFXSceneInspector::GetSelectedNiagaraComponent() const
{
	ANiagaraActor* Actor = GetSelectedNiagaraActor();
	return Actor ? Actor->GetNiagaraComponent() : nullptr;
}

void SVFXSceneInspector::SelectNiagaraActorInEditor(ANiagaraActor* Actor)
{
	if (!GEditor || !IsValid(Actor))
	{
		return;
	}

	GEditor->SelectNone(false, true);
	GEditor->SelectActor(Actor, true, true);
	SelectedNiagaraActor = Actor;
	RebuildActorListWidgets();
	RebuildUserParameterWidgets();
}

void SVFXSceneInspector::RebuildActorListWidgets()
{
	if (!SceneActorsContainer.IsValid())
	{
		return;
	}

	SceneActorsContainer->ClearChildren();

	UWorld* EditorWorld = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;
	if (!EditorWorld)
	{
		return;
	}

	int32 Count = 0;
	ANiagaraActor* ActiveActor = GetSelectedNiagaraActor();

	for (TActorIterator<ANiagaraActor> It(EditorWorld); It; ++It)
	{
		ANiagaraActor* Actor = *It;
		if (!IsValid(Actor))
		{
			continue;
		}
		++Count;

		TWeakObjectPtr<ANiagaraActor> ActorWeak(Actor);
		const bool bIsSelected = (Actor == ActiveActor);
		UNiagaraComponent* Comp = Actor->GetNiagaraComponent();
		const FString SystemName = (Comp && Comp->GetAsset()) ? Comp->GetAsset()->GetName() : TEXT("No System");
		const FString LabelText = FString::Printf(TEXT("%s (%s)"), *Actor->GetActorLabel(), *SystemName);

		const FLinearColor RowTint = bIsSelected
			? FLinearColor(0.18f, 0.36f, 0.65f, 0.90f)
			: FLinearColor(0.12f, 0.12f, 0.14f, 0.70f);

		SceneActorsContainer->AddSlot()
		.AutoHeight()
		.Padding(FMargin(0.0f, 2.0f))
		[
			SNew(SBorder)
			.BorderImage(FAppStyle::GetBrush("WhiteBrush"))
			.BorderBackgroundColor(RowTint)
			.Padding(FMargin(4.0f, 3.0f))
			[
				SNew(SHorizontalBox)

				// Select button (actor label)
				+ SHorizontalBox::Slot()
				.FillWidth(1.0f)
				.VAlign(VAlign_Center)
				.Padding(FMargin(0.0f, 0.0f, 4.0f, 0.0f))
				[
					SNew(SButton)
					.ButtonStyle(FAppStyle::Get(), "HoverHintOnly")
					.OnClicked(this, &SVFXSceneInspector::OnSelectRowClicked, ActorWeak)
					[
						SNew(STextBlock)
						.Text(FText::FromString(LabelText))
						.Font(FCoreStyle::GetDefaultFontStyle(bIsSelected ? "Bold" : "Regular", 9))
					]
				]

				// Visibility toggle
				+ SHorizontalBox::Slot()
				.AutoWidth()
				.Padding(FMargin(0.0f, 0.0f, 2.0f, 0.0f))
				[
					SNew(SButton)
					.Text(this, &SVFXSceneInspector::GetVisibilityButtonLabel, ActorWeak)
					.ToolTipText(LOCTEXT("VisBtnTip", "Show or hide this Niagara actor in Editor"))
					.OnClicked(this, &SVFXSceneInspector::OnToggleActorVisibilityClicked, ActorWeak)
				]

				// Focus camera
				+ SHorizontalBox::Slot()
				.AutoWidth()
				.Padding(FMargin(0.0f, 0.0f, 2.0f, 0.0f))
				[
					SNew(SButton)
					.Text(LOCTEXT("FocusBtn", "Focus"))
					.ToolTipText(LOCTEXT("FocusBtnTip", "Frame viewport camera on this effect"))
					.OnClicked(this, &SVFXSceneInspector::OnFocusActorClicked, ActorWeak)
				]

				// Delete actor
				+ SHorizontalBox::Slot()
				.AutoWidth()
				[
					SNew(SButton)
					.Text(LOCTEXT("DeleteBtn", "X"))
					.ToolTipText(LOCTEXT("DeleteBtnTip", "Remove this Niagara actor from Level (Ctrl+Z undoable)"))
					.OnClicked(this, &SVFXSceneInspector::OnDeleteActorClicked, ActorWeak)
				]
			]
		];
	}

	if (Count == 0)
	{
		SceneActorsContainer->AddSlot()
		.AutoHeight()
		.Padding(FMargin(4.0f))
		[
			SNew(STextBlock)
			.Text(LOCTEXT("EmptySceneLbl", "No Niagara VFX actors placed in the current Level yet."))
			.ColorAndOpacity(FLinearColor(0.65f, 0.65f, 0.70f, 1.0f))
		];
	}
}

void SVFXSceneInspector::RebuildUserParameterWidgets()
{
	if (!UserParamsContainer.IsValid())
	{
		return;
	}

	ANiagaraActor* Actor = GetSelectedNiagaraActor();
	LastBuiltParamsActor = Actor;
	UserParamsContainer->ClearChildren();

	UNiagaraComponent* Comp = GetSelectedNiagaraComponent();
	if (!Comp)
	{
		return;
	}

	TArray<FNiagaraVariable> UserParams;
	if (UNiagaraSystem* System = Comp->GetAsset())
	{
		System->GetExposedParameters().GetUserParameters(UserParams);
	}
	if (UserParams.Num() == 0)
	{
		Comp->GetOverrideParameters().GetUserParameters(UserParams);
	}

	if (UserParams.Num() == 0)
	{
		UserParamsContainer->AddSlot()
		.AutoHeight()
		[
			SNew(STextBlock)
			.AutoWrapText(true)
			.Text(LOCTEXT("NoUserParamsLbl", "This Niagara System does not expose User Parameters. Use Playback, Size/Transform above, or click 'Edit Asset'."))
			.ColorAndOpacity(FLinearColor(0.70f, 0.70f, 0.75f, 1.0f))
		];
		return;
	}

	UserParams.Sort([](const FNiagaraVariable& A, const FNiagaraVariable& B)
	{
		return A.GetName().FastLess(B.GetName());
	});

	for (const FNiagaraVariable& Var : UserParams)
	{
		UserParamsContainer->AddSlot()
		.AutoHeight()
		.Padding(FMargin(0.0f, 3.0f))
		[
			BuildUserParamRow(Var)
		];
	}
}

TSharedRef<SWidget> SVFXSceneInspector::BuildUserParamRow(const FNiagaraVariable& Variable)
{
	const FString DisplayName = VFXSceneInspectorHelpers::FormatVarDisplayName(Variable);
	const FNiagaraTypeDefinition TypeDef = Variable.GetType();
	const FName VarName = Variable.GetName();

	TSharedRef<SWidget> ControlWidget = SNew(STextBlock)
		.Text(FText::FromString(FString::Printf(TEXT("[%s] (use Edit Asset)"), *TypeDef.GetName())))
		.ColorAndOpacity(FLinearColor(0.65f, 0.65f, 0.70f, 1.0f));

	if (TypeDef == FNiagaraTypeDefinition::GetFloatDef())
	{
		ControlWidget = SNew(SNumericEntryBox<float>)
			.AllowSpin(true)
			.Delta(0.05f)
			.MinDesiredValueWidth(70.0f)
			.Value_Lambda([this, Variable]() -> TOptional<float>
			{
				return VFXSceneInspectorHelpers::ReadLiveParameterValue<float>(GetSelectedNiagaraComponent(), Variable, 0.0f);
			})
			.OnValueChanged_Lambda([this, VarName](float NewValue)
			{
				if (UNiagaraComponent* Comp = GetSelectedNiagaraComponent())
				{
					Comp->SetVariableFloat(VarName, NewValue);
				}
			})
			.OnValueCommitted_Lambda([this, VarName](float NewValue, ETextCommit::Type)
			{
				if (UNiagaraComponent* Comp = GetSelectedNiagaraComponent())
				{
					const FScopedTransaction Tx(LOCTEXT("TxParamFloat", "Edit Niagara Float Parameter"));
					Comp->Modify();
					Comp->SetVariableFloat(VarName, NewValue);
				}
			});
	}
	else if (TypeDef == FNiagaraTypeDefinition::GetIntDef())
	{
		ControlWidget = SNew(SNumericEntryBox<int32>)
			.AllowSpin(true)
			.Delta(1)
			.MinDesiredValueWidth(70.0f)
			.Value_Lambda([this, Variable]() -> TOptional<int32>
			{
				return VFXSceneInspectorHelpers::ReadLiveParameterValue<int32>(GetSelectedNiagaraComponent(), Variable, 0);
			})
			.OnValueChanged_Lambda([this, VarName](int32 NewValue)
			{
				if (UNiagaraComponent* Comp = GetSelectedNiagaraComponent())
				{
					Comp->SetVariableInt(VarName, NewValue);
				}
			})
			.OnValueCommitted_Lambda([this, VarName](int32 NewValue, ETextCommit::Type)
			{
				if (UNiagaraComponent* Comp = GetSelectedNiagaraComponent())
				{
					const FScopedTransaction Tx(LOCTEXT("TxParamInt", "Edit Niagara Int Parameter"));
					Comp->Modify();
					Comp->SetVariableInt(VarName, NewValue);
				}
			});
	}
	else if (TypeDef == FNiagaraTypeDefinition::GetBoolDef())
	{
		ControlWidget = SNew(SCheckBox)
			.IsChecked_Lambda([this, Variable]()
			{
				const FNiagaraBool Val = VFXSceneInspectorHelpers::ReadLiveParameterValue<FNiagaraBool>(
					GetSelectedNiagaraComponent(), Variable, FNiagaraBool(false));
				return Val.GetValue() ? ECheckBoxState::Checked : ECheckBoxState::Unchecked;
			})
			.OnCheckStateChanged_Lambda([this, VarName](ECheckBoxState NewState)
			{
				if (UNiagaraComponent* Comp = GetSelectedNiagaraComponent())
				{
					const FScopedTransaction Tx(LOCTEXT("TxParamBool", "Edit Niagara Bool Parameter"));
					Comp->Modify();
					Comp->SetVariableBool(VarName, NewState == ECheckBoxState::Checked);
				}
			});
	}
	else if (TypeDef == FNiagaraTypeDefinition::GetVec3Def() || TypeDef == FNiagaraTypeDefinition::GetPositionDef())
	{
		const bool bIsPosition = (TypeDef == FNiagaraTypeDefinition::GetPositionDef());

		auto MakeVecAxis = [this, Variable, VarName, bIsPosition](int32 AxisIndex, const FText& AxisName) -> TSharedRef<SWidget>
		{
			return SNew(SNumericEntryBox<float>)
				.AllowSpin(true)
				.Delta(bIsPosition ? 1.0f : 0.1f)
				.MinDesiredValueWidth(45.0f)
				.Label()
				[
					SNew(STextBlock).Text(AxisName)
				]
				.Value_Lambda([this, Variable, bIsPosition, AxisIndex]() -> TOptional<float>
				{
					const FVector3f Vec = bIsPosition
						? FVector3f(VFXSceneInspectorHelpers::ReadLiveParameterValue<FNiagaraPosition>(
							GetSelectedNiagaraComponent(), Variable, FNiagaraPosition()))
						: VFXSceneInspectorHelpers::ReadLiveParameterValue<FVector3f>(
							GetSelectedNiagaraComponent(), Variable, FVector3f::ZeroVector);
					return Vec[AxisIndex];
				})
				.OnValueChanged_Lambda([this, Variable, VarName, bIsPosition, AxisIndex](float NewCompVal)
				{
					if (UNiagaraComponent* Comp = GetSelectedNiagaraComponent())
					{
						FVector3f Vec = bIsPosition
							? FVector3f(VFXSceneInspectorHelpers::ReadLiveParameterValue<FNiagaraPosition>(
								Comp, Variable, FNiagaraPosition()))
							: VFXSceneInspectorHelpers::ReadLiveParameterValue<FVector3f>(
								Comp, Variable, FVector3f::ZeroVector);
						Vec[AxisIndex] = NewCompVal;
						if (bIsPosition)
						{
							Comp->SetVariablePosition(VarName, FVector(Vec));
						}
						else
						{
							Comp->SetVariableVec3(VarName, FVector(Vec));
						}
					}
				})
				.OnValueCommitted_Lambda([this, Variable, VarName, bIsPosition, AxisIndex](float NewCompVal, ETextCommit::Type)
				{
					if (UNiagaraComponent* Comp = GetSelectedNiagaraComponent())
					{
						const FScopedTransaction Tx(LOCTEXT("TxParamVec3", "Edit Niagara Vector Parameter"));
						Comp->Modify();
						FVector3f Vec = bIsPosition
							? FVector3f(VFXSceneInspectorHelpers::ReadLiveParameterValue<FNiagaraPosition>(
								Comp, Variable, FNiagaraPosition()))
							: VFXSceneInspectorHelpers::ReadLiveParameterValue<FVector3f>(
								Comp, Variable, FVector3f::ZeroVector);
						Vec[AxisIndex] = NewCompVal;
						if (bIsPosition)
						{
							Comp->SetVariablePosition(VarName, FVector(Vec));
						}
						else
						{
							Comp->SetVariableVec3(VarName, FVector(Vec));
						}
					}
				});
		};

		ControlWidget = SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1.0f).Padding(FMargin(0.0f, 0.0f, 2.0f, 0.0f))[ MakeVecAxis(0, LOCTEXT("AxisX", "X")) ]
			+ SHorizontalBox::Slot().FillWidth(1.0f).Padding(FMargin(0.0f, 0.0f, 2.0f, 0.0f))[ MakeVecAxis(1, LOCTEXT("AxisY", "Y")) ]
			+ SHorizontalBox::Slot().FillWidth(1.0f)[ MakeVecAxis(2, LOCTEXT("AxisZ", "Z")) ];
	}
	else if (TypeDef == FNiagaraTypeDefinition::GetColorDef())
	{
		ControlWidget = SNew(SColorBlock)
			.Size(FVector2D(64.0f, 18.0f))
			.AlphaDisplayMode(EColorBlockAlphaDisplayMode::Separate)
			.Color_Lambda([this, Variable]()
			{
				return VFXSceneInspectorHelpers::ReadLiveParameterValue<FLinearColor>(
					GetSelectedNiagaraComponent(), Variable, FLinearColor::White);
			})
			.OnMouseButtonDown_Lambda([this, Variable, VarName](const FGeometry&, const FPointerEvent& MouseEvent) -> FReply
			{
				if (MouseEvent.GetEffectingButton() != EKeys::LeftMouseButton)
				{
					return FReply::Unhandled();
				}

				const FLinearColor StartColor = VFXSceneInspectorHelpers::ReadLiveParameterValue<FLinearColor>(
					GetSelectedNiagaraComponent(), Variable, FLinearColor::White);

				FColorPickerArgs PickerArgs;
				PickerArgs.bIsModal = false;
				PickerArgs.bUseAlpha = true;
				PickerArgs.InitialColor = StartColor;
				PickerArgs.ParentWidget = SharedThis(this);
				PickerArgs.OnColorCommitted = FOnLinearColorValueChanged::CreateLambda([this, VarName](FLinearColor NewColor)
				{
					if (UNiagaraComponent* Comp = GetSelectedNiagaraComponent())
					{
						Comp->SetVariableLinearColor(VarName, NewColor);
					}
				});
				PickerArgs.OnColorPickerCancelled = FOnColorPickerCancelled::CreateLambda([this, VarName, StartColor](FLinearColor)
				{
					if (UNiagaraComponent* Comp = GetSelectedNiagaraComponent())
					{
						Comp->SetVariableLinearColor(VarName, StartColor);
					}
				});

				OpenColorPicker(PickerArgs);
				return FReply::Handled();
			});
	}

	return SNew(SHorizontalBox)
		+ SHorizontalBox::Slot()
		.AutoWidth()
		.VAlign(VAlign_Center)
		.Padding(FMargin(0.0f, 0.0f, 8.0f, 0.0f))
		[
			SNew(SBox)
			.MinDesiredWidth(110.0f)
			[
				SNew(STextBlock)
				.Text(FText::FromString(DisplayName))
				.ToolTipText(FText::FromString(Variable.GetName().ToString()))
			]
		]
		+ SHorizontalBox::Slot()
		.FillWidth(1.0f)
		.VAlign(VAlign_Center)
		[
			ControlWidget
		];
}

TSharedRef<SWidget> SVFXSceneInspector::BuildTransformAxisGroup(
	const FText& AxisLabel,
	TFunction<FVector(const ANiagaraActor*)> Getter,
	TFunction<void(ANiagaraActor*, const FVector&)> Setter,
	const FText& UndoText,
	double SliderDelta)
{
	auto MakeAxisBox = [this, Getter, Setter, UndoText, SliderDelta](int32 AxisIndex, const FText& LabelText) -> TSharedRef<SWidget>
	{
		return SNew(SNumericEntryBox<double>)
			.AllowSpin(true)
			.Delta(SliderDelta)
			.MinDesiredValueWidth(45.0f)
			.Label()
			[
				SNew(STextBlock).Text(LabelText)
			]
			.Value_Lambda([this, Getter, AxisIndex]() -> TOptional<double>
			{
				if (const ANiagaraActor* Actor = GetSelectedNiagaraActor())
				{
					return Getter(Actor)[AxisIndex];
				}
				return 0.0;
			})
			.OnValueChanged_Lambda([this, Getter, Setter, AxisIndex](double NewVal)
			{
				if (ANiagaraActor* Actor = GetSelectedNiagaraActor())
				{
					FVector Current = Getter(Actor);
					Current[AxisIndex] = NewVal;
					Setter(Actor, Current);
				}
			})
			.OnValueCommitted_Lambda([this, Getter, Setter, UndoText, AxisIndex](double NewVal, ETextCommit::Type)
			{
				if (ANiagaraActor* Actor = GetSelectedNiagaraActor())
				{
					const FScopedTransaction Tx(UndoText);
					Actor->Modify();
					FVector Current = Getter(Actor);
					Current[AxisIndex] = NewVal;
					Setter(Actor, Current);
				}
			});
	};

	return SNew(SVerticalBox)
		+ SVerticalBox::Slot()
		.AutoHeight()
		.Padding(FMargin(0.0f, 2.0f, 0.0f, 1.0f))
		[
			SNew(STextBlock)
			.Text(AxisLabel)
			.Font(FCoreStyle::GetDefaultFontStyle("Regular", 8))
			.ColorAndOpacity(FLinearColor(0.80f, 0.80f, 0.85f, 1.0f))
		]
		+ SVerticalBox::Slot()
		.AutoHeight()
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().FillWidth(1.0f).Padding(FMargin(0.0f, 0.0f, 2.0f, 0.0f))[ MakeAxisBox(0, LOCTEXT("AxisX", "X")) ]
			+ SHorizontalBox::Slot().FillWidth(1.0f).Padding(FMargin(0.0f, 0.0f, 2.0f, 0.0f))[ MakeAxisBox(1, LOCTEXT("AxisY", "Y")) ]
			+ SHorizontalBox::Slot().FillWidth(1.0f)[ MakeAxisBox(2, LOCTEXT("AxisZ", "Z")) ]
		];
}

FReply SVFXSceneInspector::OnRefreshClicked()
{
	RefreshSceneList();
	return FReply::Handled();
}

FReply SVFXSceneInspector::OnSelectRowClicked(TWeakObjectPtr<ANiagaraActor> ActorPtr)
{
	if (ANiagaraActor* Actor = ActorPtr.Get())
	{
		SelectNiagaraActorInEditor(Actor);
	}
	else
	{
		RefreshSceneList();
	}
	return FReply::Handled();
}

FReply SVFXSceneInspector::OnToggleActorVisibilityClicked(TWeakObjectPtr<ANiagaraActor> ActorPtr)
{
	if (ANiagaraActor* Actor = ActorPtr.Get())
	{
		const FScopedTransaction Tx(LOCTEXT("TxToggleVis", "Toggle Niagara VFX Visibility"));
		Actor->Modify();
		const bool bNextHidden = !Actor->IsTemporarilyHiddenInEditor();
		Actor->SetIsTemporarilyHiddenInEditor(bNextHidden);
		if (UNiagaraComponent* Comp = Actor->GetNiagaraComponent())
		{
			Comp->SetVisibility(!bNextHidden, true);
		}
	}
	return FReply::Handled();
}

FReply SVFXSceneInspector::OnFocusActorClicked(TWeakObjectPtr<ANiagaraActor> ActorPtr)
{
	if (GEditor)
	{
		if (ANiagaraActor* Actor = ActorPtr.Get())
		{
			SelectNiagaraActorInEditor(Actor);
			GEditor->MoveViewportCamerasToActor(*Actor, false);
		}
	}
	return FReply::Handled();
}

FReply SVFXSceneInspector::OnDeleteActorClicked(TWeakObjectPtr<ANiagaraActor> ActorPtr)
{
	ANiagaraActor* Actor = ActorPtr.Get();
	UWorld* World = Actor ? Actor->GetWorld() : nullptr;
	if (Actor && World)
	{
		const FScopedTransaction Tx(LOCTEXT("TxDeleteVFX", "Delete Niagara VFX Actor"));
		if (SelectedNiagaraActor.Get() == Actor)
		{
			SelectedNiagaraActor.Reset();
		}
		World->EditorDestroyActor(Actor, true);
		RefreshSceneList();
	}
	return FReply::Handled();
}

FReply SVFXSceneInspector::OnPlayPauseClicked()
{
	if (UNiagaraComponent* Comp = GetSelectedNiagaraComponent())
	{
		if (!Comp->IsActive())
		{
			Comp->SetPaused(false);
			Comp->Activate(true);
		}
		else
		{
			Comp->SetPaused(!Comp->IsPaused());
		}
	}
	return FReply::Handled();
}

FReply SVFXSceneInspector::OnRestartClicked()
{
	if (UNiagaraComponent* Comp = GetSelectedNiagaraComponent())
	{
		Comp->ReinitializeSystem();
		Comp->SetPaused(false);
		Comp->Activate(true);
	}
	return FReply::Handled();
}

FReply SVFXSceneInspector::OnStopClicked()
{
	if (UNiagaraComponent* Comp = GetSelectedNiagaraComponent())
	{
		Comp->DeactivateImmediate();
	}
	return FReply::Handled();
}

FReply SVFXSceneInspector::OnSoloToggleClicked()
{
	if (UNiagaraComponent* Comp = GetSelectedNiagaraComponent())
	{
		Comp->SetForceSolo(!Comp->GetForceSolo());
	}
	return FReply::Handled();
}

FReply SVFXSceneInspector::OnOpenAssetEditorClicked()
{
	if (UNiagaraComponent* Comp = GetSelectedNiagaraComponent())
	{
		if (UNiagaraSystem* System = Comp->GetAsset())
		{
			if (UAssetEditorSubsystem* AssetEditorSubsystem = GEditor ? GEditor->GetEditorSubsystem<UAssetEditorSubsystem>() : nullptr)
			{
				AssetEditorSubsystem->OpenEditorForAsset(System);
			}
		}
	}
	return FReply::Handled();
}

void SVFXSceneInspector::OnSpeedSliderChanged(float NewSpeed)
{
	if (UNiagaraComponent* Comp = GetSelectedNiagaraComponent())
	{
		Comp->SetCustomTimeDilation(FMath::Clamp(NewSpeed, 0.05f, 5.0f));
	}
}

FReply SVFXSceneInspector::OnResetSpeedClicked()
{
	if (UNiagaraComponent* Comp = GetSelectedNiagaraComponent())
	{
		Comp->SetCustomTimeDilation(1.0f);
	}
	return FReply::Handled();
}

FReply SVFXSceneInspector::OnMoveToCameraClicked()
{
	if (ANiagaraActor* Actor = GetSelectedNiagaraActor())
	{
		if (GCurrentLevelEditingViewportClient)
		{
			const FVector CamPos = GCurrentLevelEditingViewportClient->GetViewLocation();
			const FVector CamDir = GCurrentLevelEditingViewportClient->GetViewRotation().Vector();
			const FScopedTransaction Tx(LOCTEXT("TxMoveCam", "Bring VFX to Camera"));
			Actor->Modify();
			Actor->SetActorLocation(CamPos + CamDir * 400.0f);
		}
	}
	return FReply::Handled();
}

FReply SVFXSceneInspector::OnResetRotationAndScaleClicked()
{
	if (ANiagaraActor* Actor = GetSelectedNiagaraActor())
	{
		const FScopedTransaction Tx(LOCTEXT("TxResetTransform", "Reset VFX Rotation & Scale"));
		Actor->Modify();
		Actor->SetActorRotation(FRotator::ZeroRotator);
		Actor->SetActorScale3D(FVector::OneVector);
	}
	return FReply::Handled();
}

void SVFXSceneInspector::OnUniformScaleSliderChanged(float NewScale)
{
	if (ANiagaraActor* Actor = GetSelectedNiagaraActor())
	{
		const double SafeScale = FMath::Max(0.05, static_cast<double>(NewScale));
		Actor->SetActorScale3D(FVector(SafeScale));
	}
}

FReply SVFXSceneInspector::OnResetUserParamsClicked()
{
	if (UNiagaraComponent* Comp = GetSelectedNiagaraComponent())
	{
		if (UNiagaraSystem* System = Comp->GetAsset())
		{
			const FScopedTransaction Tx(LOCTEXT("TxResetUserParams", "Reset Niagara User Parameters"));
			Comp->Modify();
			Comp->GetOverrideParameters().InitFromSource(&System->GetExposedParameters(), true);
			Comp->ReinitializeSystem();
			RebuildUserParameterWidgets();
		}
	}
	return FReply::Handled();
}

FText SVFXSceneInspector::GetSelectedHeaderText() const
{
	if (const ANiagaraActor* Actor = GetSelectedNiagaraActor())
	{
		const UNiagaraComponent* Comp = Actor->GetNiagaraComponent();
		const FString AssetName = (Comp && Comp->GetAsset()) ? Comp->GetAsset()->GetName() : TEXT("None");
		return FText::FromString(FString::Printf(TEXT("%s  [%s]"), *Actor->GetActorLabel(), *AssetName));
	}
	return LOCTEXT("NoSelectionHdr", "No VFX Selected");
}

FText SVFXSceneInspector::GetPlaybackStatusText() const
{
	if (const UNiagaraComponent* Comp = GetSelectedNiagaraComponent())
	{
		const FString State = !Comp->IsActive()
			? TEXT("Stopped")
			: (Comp->IsPaused() ? TEXT("Paused") : TEXT("Playing"));
		return FText::FromString(FString::Printf(
			TEXT("State: %s | Age: %.2fs | Solo: %s"),
			*State,
			Comp->GetDesiredAge(),
			Comp->GetForceSolo() ? TEXT("ON") : TEXT("OFF")));
	}
	return FText::GetEmpty();
}

FText SVFXSceneInspector::GetPlayPauseButtonLabel() const
{
	if (const UNiagaraComponent* Comp = GetSelectedNiagaraComponent())
	{
		if (Comp->IsActive() && !Comp->IsPaused())
		{
			return LOCTEXT("PauseLbl", "Pause");
		}
	}
	return LOCTEXT("PlayLbl", "Play");
}

FText SVFXSceneInspector::GetSoloButtonLabel() const
{
	if (const UNiagaraComponent* Comp = GetSelectedNiagaraComponent())
	{
		return Comp->GetForceSolo() ? LOCTEXT("SoloOnLbl", "Solo: ON") : LOCTEXT("SoloOffLbl", "Solo: OFF");
	}
	return LOCTEXT("SoloDefaultLbl", "Solo");
}

FText SVFXSceneInspector::GetVisibilityButtonLabel(TWeakObjectPtr<ANiagaraActor> ActorPtr) const
{
	if (const ANiagaraActor* Actor = ActorPtr.Get())
	{
		return Actor->IsTemporarilyHiddenInEditor() ? LOCTEXT("ShowLbl", "Show") : LOCTEXT("HideLbl", "Hide");
	}
	return LOCTEXT("HideFallbackLbl", "Hide");
}

float SVFXSceneInspector::GetSpeedValue() const
{
	if (const UNiagaraComponent* Comp = GetSelectedNiagaraComponent())
	{
		return FMath::Clamp(Comp->GetCustomTimeDilation(), 0.1f, 3.0f);
	}
	return 1.0f;
}

FText SVFXSceneInspector::GetSpeedReadoutText() const
{
	return FText::FromString(FString::Printf(TEXT("%.2fx"), GetSpeedValue()));
}

float SVFXSceneInspector::GetUniformScaleValue() const
{
	if (const ANiagaraActor* Actor = GetSelectedNiagaraActor())
	{
		const FVector S = Actor->GetActorScale3D();
		return static_cast<float>(FMath::Clamp((S.X + S.Y + S.Z) / 3.0, 0.1, 5.0));
	}
	return 1.0f;
}

FText SVFXSceneInspector::GetUniformScaleReadoutText() const
{
	return FText::FromString(FString::Printf(TEXT("%.2fx"), GetUniformScaleValue()));
}

EVisibility SVFXSceneInspector::GetInspectorControlsVisibility() const
{
	return GetSelectedNiagaraActor() ? EVisibility::Visible : EVisibility::Collapsed;
}

EVisibility SVFXSceneInspector::GetEmptySelectionVisibility() const
{
	return GetSelectedNiagaraActor() ? EVisibility::Collapsed : EVisibility::Visible;
}

#undef LOCTEXT_NAMESPACE
