#include "VFXCaptureInventoryCommandlet.h"
#include "VFXCaptureEditorSubsystem.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"

int32 UVFXCaptureInventoryCommandlet::Main(const FString& Params)
{
    auto& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get();
    Registry.SearchAllAssets(true);
    FString Output = FPaths::ProjectSavedDir() / TEXT("VFXInventory");
    FParse::Value(*Params, TEXT("Output="), Output);
    return NewObject<UVFXCaptureEditorSubsystem>()->ExportMetadata(Output, TEXT("/Game")) ? 0 : 1;
}
