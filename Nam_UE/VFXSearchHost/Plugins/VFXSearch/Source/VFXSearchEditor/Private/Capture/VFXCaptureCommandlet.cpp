#include "VFXCaptureCommandlet.h"

#include "VFXBatchCaptureSubsystem.h"
#include "VFXSearchSettings.h"
#include "Editor.h"
#include "UObject/StrongObjectPtr.h"

UVFXCaptureCommandlet::UVFXCaptureCommandlet()
{
	IsClient = true;
	IsEditor = true;
	IsServer = false;
	LogToConsole = true;
}

int32 UVFXCaptureCommandlet::Main(const FString& Params)
{
	const UVFXSearchSettings* Settings = GetDefault<UVFXSearchSettings>();
	FVFXCaptureConfig Config;
	Config.ContentFolder = Settings ? Settings->DefaultNiagaraFolder : TEXT("/Game/VFX");
	Config.SimulationDuration = Settings ? Settings->SimulationDuration : 5.0f;
	Config.FrameRate = Settings ? Settings->CaptureFrameRate : 8;
	Config.ViewCount = Settings ? Settings->ViewCount : 8;
	Config.Resolution = Settings ? Settings->CaptureResolution : 512;
	Config.JpegQuality = Settings ? Settings->JpegQuality : 85;
	Config.bResumeExisting = !FParse::Param(*Params, TEXT("Force"));
	Config.bSimCache3DOnly = FParse::Param(*Params, TEXT("SimCache3DOnly"));
	Config.bUpgradeV2 = FParse::Param(*Params, TEXT("UpgradeV2"));
	Config.bStageOnly = FParse::Param(*Params, TEXT("StageOnly"));

	FString PathOverride;
	if (FParse::Value(*Params, TEXT("Path="), PathOverride) && !PathOverride.IsEmpty())
	{
		Config.ContentFolder = PathOverride;
	}

	int32 RandomSample = 0;
	if (FParse::Value(*Params, TEXT("RandomSample="), RandomSample) && RandomSample > 0)
	{
		Config.RandomSampleCount = RandomSample;
	}
	Config.bDisableStage = !FParse::Param(*Params, TEXT("AllowStage"));

	TStrongObjectPtr<UVFXBatchCaptureSubsystem> OwnedSubsystem;
	UVFXBatchCaptureSubsystem* Subsystem = GEditor ? GEditor->GetEditorSubsystem<UVFXBatchCaptureSubsystem>() : nullptr;
	if (!Subsystem)
	{
		OwnedSubsystem.Reset(NewObject<UVFXBatchCaptureSubsystem>(GetTransientPackage()));
		Subsystem = OwnedSubsystem.Get();
	}
	if (!Subsystem)
	{
		UE_LOG(LogTemp, Error, TEXT("[VFXCaptureCommandlet] UVFXBatchCaptureSubsystem unavailable."));
		return 1;
	}

	const int32 Processed = Subsystem->RunBatchCaptureSync(Config);
	UE_LOG(LogTemp, Display, TEXT("[VFXCaptureCommandlet] Completed batch extraction for %d Niagara systems."), Processed);
	return 0;
}
