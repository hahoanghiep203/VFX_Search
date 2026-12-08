#pragma once

#include "CoreMinimal.h"
#include "Containers/Ticker.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "HttpRouteHandle.h"
#include "VFXLiveStudioSubsystem.generated.h"

class AVFXLiveStudioManager;
class IPixelStreaming2Streamer;
class IHttpRouter;
namespace UE::PixelStreaming2Servers { class IServer; }

UCLASS()
class UVFXLiveStudioSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	void RegisterManager(AVFXLiveStudioManager* InManager);

private:
	void StartPixelStreamingAndHttp();
	void StartOrConnectStreamer();
	void HandleBroadcastEvent(const FString& EventType, const FString& JsonPayload);

	TWeakObjectPtr<AVFXLiveStudioManager> StudioManager;
	TSharedPtr<UE::PixelStreaming2Servers::IServer> SignallingServer;
	TSharedPtr<IPixelStreaming2Streamer> Streamer;
	FDelegateHandle SignallingReadyHandle;
	FDelegateHandle BroadcastHandle;
	FTSTicker::FDelegateHandle StreamerRetryTicker;
	int32 StreamerRetryCount = 0;

	TSharedPtr<IHttpRouter> HttpRouter;
	TArray<FHttpRouteHandle> RouteHandles;
	bool bLiveModeActive = false;
	bool bStreamerStarted = false;
	bool bInputHandlerRegistered = false;
	bool bRenderTargetBound = false;
	TAtomic<int64> FramesPushedCount{0};
};
