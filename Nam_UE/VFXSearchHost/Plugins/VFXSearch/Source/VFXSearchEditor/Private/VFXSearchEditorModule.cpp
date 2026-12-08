#include "VFXSearchEditorModule.h"

#include "UI/SVFXSearchPanel.h"
#include "ToolMenus.h"
#include "WorkspaceMenuStructure.h"
#include "WorkspaceMenuStructureModule.h"
#include "Widgets/Docking/SDockTab.h"
#include "Framework/Docking/TabManager.h"

#define LOCTEXT_NAMESPACE "FVFXSearchEditorModule"

const FName FVFXSearchEditorModule::VFXSearchTabName(TEXT("VFXSearchNiagaraTab"));

void FVFXSearchEditorModule::StartupModule()
{
	if (IsRunningCommandlet())
	{
		return;
	}

	FGlobalTabmanager::Get()->RegisterNomadTabSpawner(
		VFXSearchTabName,
		FOnSpawnTab::CreateRaw(this, &FVFXSearchEditorModule::OnSpawnPluginTab))
		.SetDisplayName(LOCTEXT("VFXSearchTabTitle", "VFX Search (Niagara)"))
		.SetTooltipText(LOCTEXT("VFXSearchTabTooltip", "AI-Powered Semantic + Kinematic Search for Niagara VFX"))
		.SetGroup(WorkspaceMenu::GetMenuStructure().GetToolsCategory())
		.SetIcon(FSlateIcon(FAppStyle::GetAppStyleSetName(), "ClassIcon.NiagaraSystem"));

	UToolMenus::RegisterStartupCallback(FSimpleMulticastDelegate::FDelegate::CreateRaw(this, &FVFXSearchEditorModule::RegisterMenus));
}

void FVFXSearchEditorModule::ShutdownModule()
{
	if (!IsRunningCommandlet())
	{
		UToolMenus::UnRegisterStartupCallback(this);
		UToolMenus::UnregisterOwner(this);
		FGlobalTabmanager::Get()->UnregisterNomadTabSpawner(VFXSearchTabName);
	}
}

void FVFXSearchEditorModule::RegisterMenus()
{
	FToolMenuOwnerScoped OwnerScoped(this);
	UToolMenu* ToolsMenu = UToolMenus::Get()->ExtendMenu(TEXT("LevelEditor.MainMenu.Tools"));
	if (!ToolsMenu)
	{
		return;
	}

	FToolMenuSection& Section = ToolsMenu->FindOrAddSection(TEXT("VFXSearch"));
	Section.AddMenuEntry(
		TEXT("OpenVFXSearch"),
		LOCTEXT("OpenVFXSearchMenu", "VFX Search (Niagara)"),
		LOCTEXT("OpenVFXSearchTooltip", "Open the AI-Powered Niagara VFX Retrieval & Capture Window."),
		FSlateIcon(FAppStyle::GetAppStyleSetName(), "ClassIcon.NiagaraSystem"),
		FUIAction(FExecuteAction::CreateLambda([]()
		{
			FGlobalTabmanager::Get()->TryInvokeTab(VFXSearchTabName);
		})));
}

TSharedRef<SDockTab> FVFXSearchEditorModule::OnSpawnPluginTab(const FSpawnTabArgs& SpawnTabArgs)
{
	return SNew(SDockTab)
		.TabRole(ETabRole::NomadTab)
		[
			SNew(SVFXSearchPanel)
		];
}

#undef LOCTEXT_NAMESPACE

IMPLEMENT_MODULE(FVFXSearchEditorModule, VFXSearchEditor)
