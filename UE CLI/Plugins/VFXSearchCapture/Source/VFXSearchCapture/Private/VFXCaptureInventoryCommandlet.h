#pragma once

#include "Commandlets/Commandlet.h"
#include "VFXCaptureInventoryCommandlet.generated.h"

UCLASS()
class UVFXCaptureInventoryCommandlet : public UCommandlet
{
    GENERATED_BODY()

public:
    virtual int32 Main(const FString& Params) override;
};
