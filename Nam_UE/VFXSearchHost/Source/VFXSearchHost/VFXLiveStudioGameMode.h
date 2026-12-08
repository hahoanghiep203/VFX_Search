#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "VFXLiveStudioGameMode.generated.h"

class AVFXLiveStudioManager;

UCLASS()
class AVFXLiveStudioGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AVFXLiveStudioGameMode();

	virtual void StartPlay() override;
	virtual void RestartPlayer(AController* NewPlayer) override;

private:
	UPROPERTY()
	TObjectPtr<AVFXLiveStudioManager> StudioManager;
};
