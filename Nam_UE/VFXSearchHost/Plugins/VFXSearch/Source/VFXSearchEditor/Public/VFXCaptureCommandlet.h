#pragma once

#include "CoreMinimal.h"
#include "Commandlets/Commandlet.h"
#include "VFXCaptureCommandlet.generated.h"

/**
 * Headless batch extraction commandlet for large Niagara libraries.
 * Usage: UnrealEditor-Cmd.exe VFXSearchHost.uproject -run=VFXCapture -Path=/Game/VFX
 */
UCLASS()
class VFXSEARCHEDITOR_API UVFXCaptureCommandlet : public UCommandlet
{
	GENERATED_BODY()

public:
	UVFXCaptureCommandlet();
	virtual int32 Main(const FString& Params) override;
};
