#include "VFXLiveStudioGameMode.h"

#include "VFXLiveStudioManager.h"
#include "VFXLiveStudioSubsystem.h"
#include "VFXStudioCameraPawn.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"

AVFXLiveStudioGameMode::AVFXLiveStudioGameMode()
{
	DefaultPawnClass = AVFXStudioCameraPawn::StaticClass();
	bUseSeamlessTravel = false;
}

void AVFXLiveStudioGameMode::StartPlay()
{
	Super::StartPlay();

	if (!StudioManager && GetWorld())
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		StudioManager = GetWorld()->SpawnActor<AVFXLiveStudioManager>(FVector::ZeroVector, FRotator::ZeroRotator, Params);
	}

	if (StudioManager)
	{
		if (APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr)
		{
			if (AVFXStudioCameraPawn* CamPawn = Cast<AVFXStudioCameraPawn>(PC->GetPawn()))
			{
				StudioManager->SetCameraPawn(CamPawn);
			}
			PC->SetShowMouseCursor(false);
		}

		if (UGameInstance* GI = GetGameInstance())
		{
			if (UVFXLiveStudioSubsystem* Sub = GI->GetSubsystem<UVFXLiveStudioSubsystem>())
			{
				Sub->RegisterManager(StudioManager);
			}
		}
	}
}

void AVFXLiveStudioGameMode::RestartPlayer(AController* NewPlayer)
{
	Super::RestartPlayer(NewPlayer);
	if (StudioManager && NewPlayer)
	{
		if (AVFXStudioCameraPawn* CamPawn = Cast<AVFXStudioCameraPawn>(NewPlayer->GetPawn()))
		{
			StudioManager->SetCameraPawn(CamPawn);
		}
	}
}
