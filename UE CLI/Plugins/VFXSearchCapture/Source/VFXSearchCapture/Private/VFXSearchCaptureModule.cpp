#include "VFXSearchCaptureModule.h"
#include "Algo/Count.h"
#include "VFXCaptureEditorSubsystem.h"
#include "Editor.h"
#include "Framework/Docking/TabManager.h"
#include "Misc/Paths.h"
#include "Widgets/Docking/SDockTab.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SEditableTextBox.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Notifications/SProgressBar.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

#define LOCTEXT_NAMESPACE "FVFXSearchCaptureModule"

namespace
{
    const FName CaptureTab(TEXT("VFXSearchCapture"));

    class SCapturePanel : public SCompoundWidget
    {
    public:
        SLATE_BEGIN_ARGS(SCapturePanel) {}
        SLATE_END_ARGS()

        void Construct(const FArguments&)
        {
            ChildSlot
            [
                SNew(SBorder).Padding(12)
                [
                    SNew(SVerticalBox)
                    + SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 4)
                    [ SNew(STextBlock).Text(LOCTEXT("AssetPath", "Content folder or exact asset package")) ]
                    + SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 8)
                    [ SAssignNew(Root, SEditableTextBox).Text(FText::FromString(TEXT("/Game"))).IsEnabled(this, &SCapturePanel::IsIdle) ]
                    + SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 4)
                    [ SNew(STextBlock).Text(LOCTEXT("Output", "Output folder")) ]
                    + SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 8)
                    [ SAssignNew(Output, SEditableTextBox).Text(FText::FromString(FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("VFXCapture")))).IsEnabled(this, &SCapturePanel::IsIdle) ]
                    + SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 8)
                    [
                        SNew(SHorizontalBox)
                        + SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 4, 0)
                        [ SNew(SButton).Text(LOCTEXT("Scan", "Scan")).IsEnabled(this, &SCapturePanel::IsIdle).OnClicked(this, &SCapturePanel::Scan) ]
                        + SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 4, 0)
                        [ SNew(SButton).Text(LOCTEXT("Export", "Export metadata")).IsEnabled(this, &SCapturePanel::IsIdle).OnClicked(this, &SCapturePanel::Export) ]
                        + SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 4, 0)
                        [ SNew(SButton).Text(LOCTEXT("Sample", "Quick capture")).IsEnabled(this, &SCapturePanel::IsIdle).OnClicked(this, &SCapturePanel::Capture, true) ]
                        + SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 4, 0)
                        [ SNew(SButton).Text(LOCTEXT("Batch", "Full capture")).IsEnabled(this, &SCapturePanel::IsIdle).OnClicked(this, &SCapturePanel::Capture, false) ]
                        + SHorizontalBox::Slot().AutoWidth().Padding(0, 0, 4, 0)
                        [ SNew(SButton).Text(LOCTEXT("ReviewViews", "Review views")).IsEnabled(this, &SCapturePanel::IsIdle).OnClicked(this, &SCapturePanel::CaptureReview) ]
                        + SHorizontalBox::Slot().AutoWidth()
                        [ SNew(SButton).Text(LOCTEXT("Cancel", "Cancel")).OnClicked(this, &SCapturePanel::Cancel) ]
                    ]
                    + SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 8)
                    [ SNew(SProgressBar).Percent(this, &SCapturePanel::Percent) ]
                    + SVerticalBox::Slot().AutoHeight()
                    [ SNew(STextBlock).Text(this, &SCapturePanel::Status).AutoWrapText(true) ]
                ]
            ];
        }

    private:
        static UVFXCaptureEditorSubsystem* Backend() { return GEditor ? GEditor->GetEditorSubsystem<UVFXCaptureEditorSubsystem>() : nullptr; }
        FVFXCaptureProgress Progress() const { return Backend() ? Backend()->GetCaptureProgress() : FVFXCaptureProgress{}; }
        bool IsIdle() const { return Backend() && !Progress().bRunning && !GEditor->PlayWorld; }
        TOptional<float> Percent() const
        {
            const auto P = Progress();
            return P.Total ? static_cast<float>(P.Completed) / P.Total : 0.0f;
        }
        FText Status() const
        {
            const auto P = Progress();
            if (!Message.IsEmpty()) { return FText::FromString(Message); }
            return FText::FromString(FString::Printf(TEXT("%d / %d  %s\n%s\n%s"), P.Completed, P.Total, *P.CurrentAsset,
                *P.OutputDirectory, *P.LastError));
        }
        FReply Scan()
        {
            const auto Assets = Backend()->ScanVFXAssets(Root->GetText().ToString().TrimStartAndEnd());
            const int32 Placeable = Algo::CountIf(Assets, [](const FVFXCaptureAsset& Asset) { return Asset.bPlaceable; });
            Message = FString::Printf(TEXT("%d effects, %d placeable"), Assets.Num(), Placeable);
            return FReply::Handled();
        }
        FReply Export()
        {
            Message = Backend()->ExportMetadata(Output->GetText().ToString(), Root->GetText().ToString().TrimStartAndEnd())
                ? TEXT("Wrote manifest.json") : TEXT("Could not export metadata.");
            return FReply::Handled();
        }
        FReply Capture(bool bQuick)
        {
            Message.Reset();
            Backend()->StartCapture(Output->GetText().ToString(), Root->GetText().ToString().TrimStartAndEnd(),
                bQuick ? 256 : 512, 0.0f, bQuick ? 2 : 8, bQuick ? 8 : 40, 8.0f);
            return FReply::Handled();
        }
        FReply CaptureReview()
        {
            Message.Reset();
            Backend()->StartCapture(Output->GetText().ToString(), Root->GetText().ToString().TrimStartAndEnd(),
                384, 0.0f, 8, 12, 4.0f, true);
            return FReply::Handled();
        }
        FReply Cancel()
        {
            if (auto* Subsystem = Backend()) { Subsystem->CancelCapture(); }
            return FReply::Handled();
        }
        TSharedPtr<SEditableTextBox> Root;
        TSharedPtr<SEditableTextBox> Output;
        FString Message;
    };
}

void FVFXSearchCaptureModule::StartupModule()
{
    if (IsRunningCommandlet()) { return; }
    FGlobalTabmanager::Get()->RegisterNomadTabSpawner(CaptureTab, FOnSpawnTab::CreateLambda([](const FSpawnTabArgs&)
    {
        return SNew(SDockTab).TabRole(NomadTab)[SNew(SCapturePanel)];
    })).SetDisplayName(LOCTEXT("Title", "VFX Search Capture"));
}

void FVFXSearchCaptureModule::ShutdownModule()
{
    if (!IsRunningCommandlet()) { FGlobalTabmanager::Get()->UnregisterNomadTabSpawner(CaptureTab); }
}

#undef LOCTEXT_NAMESPACE
IMPLEMENT_MODULE(FVFXSearchCaptureModule, VFXSearchCapture)
