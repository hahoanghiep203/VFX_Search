#include "VFXLiveStudioSubsystem.h"

#include "VFXLiveStudioManager.h"
#include "VFXStudioCameraPawn.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Async/Async.h"
#include "Containers/StringConv.h"
#include "Dom/JsonObject.h"
#include "HttpPath.h"
#include "HttpServerModule.h"
#include "HttpServerRequest.h"
#include "HttpServerResponse.h"
#include "IHttpRouter.h"
#include "IPixelStreaming2InputHandler.h"
#include "IPixelStreaming2Module.h"
#include "IPixelStreaming2Streamer.h"
#include "Misc/CommandLine.h"
#include "PixelStreaming2Servers.h"
#include "PixelStreaming2VideoProducers.h"
#include "Policies/CondensedJsonPrintPolicy.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "Serialization/MemoryReader.h"

namespace
{
	TUniquePtr<FHttpServerResponse> MakeCorsJsonResponse(const FString& Body, EHttpServerResponseCodes Code = EHttpServerResponseCodes::Ok)
	{
		TUniquePtr<FHttpServerResponse> Resp = FHttpServerResponse::Create(Body, TEXT("application/json; charset=utf-8"));
		Resp->Code = Code;
		Resp->Headers.Add(TEXT("Access-Control-Allow-Origin"), { TEXT("*") });
		Resp->Headers.Add(TEXT("Access-Control-Allow-Methods"), { TEXT("GET, POST, OPTIONS") });
		Resp->Headers.Add(TEXT("Access-Control-Allow-Headers"), { TEXT("Content-Type") });
		return Resp;
	}

	TUniquePtr<FHttpServerResponse> MakeCorsPreflightResponse()
	{
		TUniquePtr<FHttpServerResponse> Resp = FHttpServerResponse::Ok();
		Resp->Code = EHttpServerResponseCodes::NoContent;
		Resp->Headers.Add(TEXT("Access-Control-Allow-Origin"), { TEXT("*") });
		Resp->Headers.Add(TEXT("Access-Control-Allow-Methods"), { TEXT("GET, POST, OPTIONS") });
		Resp->Headers.Add(TEXT("Access-Control-Allow-Headers"), { TEXT("Content-Type") });
		return Resp;
	}

	FString SerializeJsonObj(const TSharedRef<FJsonObject>& Obj)
	{
		FString Out;
		const TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> Writer =
			TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Out);
		FJsonSerializer::Serialize(Obj, Writer);
		return Out;
	}
}

void UVFXLiveStudioSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);

	// Only start live PixelStreaming + HTTP control server in -game runtime or explicit -VFXLiveStudio
	bLiveModeActive = !GIsEditor || FParse::Param(FCommandLine::Get(), TEXT("VFXLiveStudio"));
	if (!bLiveModeActive)
	{
		return;
	}

	StartPixelStreamingAndHttp();
}

void UVFXLiveStudioSubsystem::Deinitialize()
{
	if (StreamerRetryTicker.IsValid())
	{
		FTSTicker::GetCoreTicker().RemoveTicker(StreamerRetryTicker);
		StreamerRetryTicker.Reset();
	}

	if (BroadcastHandle.IsValid() && StudioManager.IsValid())
	{
		StudioManager->OnStudioBroadcast.Remove(BroadcastHandle);
		BroadcastHandle.Reset();
	}

	if (HttpRouter.IsValid())
	{
		for (const FHttpRouteHandle& Handle : RouteHandles)
		{
			HttpRouter->UnbindRoute(Handle);
		}
		RouteHandles.Empty();
	}

	if (SignallingServer.IsValid())
	{
		if (SignallingReadyHandle.IsValid())
		{
			SignallingServer->OnReady.Remove(SignallingReadyHandle);
			SignallingReadyHandle.Reset();
		}
		SignallingServer->Stop();
		SignallingServer.Reset();
	}

	Streamer.Reset();
	Super::Deinitialize();
}

void UVFXLiveStudioSubsystem::RegisterManager(AVFXLiveStudioManager* InManager)
{
	if (BroadcastHandle.IsValid() && StudioManager.IsValid())
	{
		StudioManager->OnStudioBroadcast.Remove(BroadcastHandle);
		BroadcastHandle.Reset();
	}
	StudioManager = InManager;
	if (StudioManager.IsValid())
	{
		BroadcastHandle = StudioManager->OnStudioBroadcast.AddUObject(this, &UVFXLiveStudioSubsystem::HandleBroadcastEvent);
	}

	StartOrConnectStreamer();
	if ((!Streamer.IsValid() || !Streamer->IsStreaming()) && !StreamerRetryTicker.IsValid())
	{
		StreamerRetryCount = 0;
		StreamerRetryTicker = FTSTicker::GetCoreTicker().AddTicker(
			FTickerDelegate::CreateWeakLambda(this, [this](float) -> bool
			{
				StartOrConnectStreamer();
				++StreamerRetryCount;
				if ((Streamer.IsValid() && Streamer->IsStreaming()) || StreamerRetryCount >= 20)
				{
					StreamerRetryTicker.Reset();
					return false;
				}
				return true;
			}),
			0.5f);
	}
}

void UVFXLiveStudioSubsystem::StartPixelStreamingAndHttp()
{
	// 1. Launch embedded C++ Pixel Streaming 2 Signalling Server (WebSocket players on 8089, streamer on 8888)
	SignallingServer = UE::PixelStreaming2Servers::MakeSignallingServer();
	if (SignallingServer.IsValid())
	{
		SignallingReadyHandle = SignallingServer->OnReady.AddLambda(
			[this](const UE::PixelStreaming2Servers::FEndpoints&)
			{
				AsyncTask(ENamedThreads::GameThread, [this]()
				{
					StartOrConnectStreamer();
				});
			});

		UE::PixelStreaming2Servers::FLaunchArgs LaunchArgs;
		LaunchArgs.ProcessArgs = TEXT("--HttpPort=8089 --StreamerPort=8888 --ServeHttps=false --EnableIPv6=false");
		LaunchArgs.bPollUntilReady = false;
		SignallingServer->Launch(LaunchArgs);
	}

	// Ensure streamer initializes even if embedded Signalling OnReady fired synchronously
	StartOrConnectStreamer();

	// 2. Bind HTTP Control API on port 8009 (/live/health, /live/state, /live/command)
	HttpRouter = FHttpServerModule::Get().GetHttpRouter(8009);
	if (HttpRouter.IsValid())
	{
		RouteHandles.Add(HttpRouter->BindRoute(
			FHttpPath(TEXT("/live/health")),
			EHttpServerRequestVerbs::VERB_GET | EHttpServerRequestVerbs::VERB_OPTIONS,
			FHttpRequestHandler::CreateLambda([this](const FHttpServerRequest& Req, const FHttpResultCallback& OnComplete) -> bool
			{
				if (Req.Verb == EHttpServerRequestVerbs::VERB_OPTIONS)
				{
					OnComplete(MakeCorsPreflightResponse());
					return true;
				}
				TSharedRef<FJsonObject> Obj = MakeShared<FJsonObject>();
				Obj->SetStringField(TEXT("status"), TEXT("ok"));
				Obj->SetBoolField(TEXT("liveMode"), true);
				Obj->SetBoolField(TEXT("signallingReady"), SignallingServer.IsValid() && SignallingServer->HasLaunched());
				Obj->SetBoolField(TEXT("streamerStreaming"), Streamer.IsValid() && Streamer->IsStreaming());
				Obj->SetNumberField(TEXT("connectedPlayers"), Streamer.IsValid() ? Streamer->GetConnectedPlayers().Num() : 0);
				Obj->SetNumberField(TEXT("framesPushed"), static_cast<double>(FramesPushedCount.Load()));
				OnComplete(MakeCorsJsonResponse(SerializeJsonObj(Obj)));
				return true;
			})));

		RouteHandles.Add(HttpRouter->BindRoute(
			FHttpPath(TEXT("/live/state")),
			EHttpServerRequestVerbs::VERB_GET | EHttpServerRequestVerbs::VERB_OPTIONS,
			FHttpRequestHandler::CreateLambda([this](const FHttpServerRequest& Req, const FHttpResultCallback& OnComplete) -> bool
			{
				if (Req.Verb == EHttpServerRequestVerbs::VERB_OPTIONS)
				{
					OnComplete(MakeCorsPreflightResponse());
					return true;
				}
				TSharedRef<FJsonObject> StateObj = StudioManager.IsValid() ? StudioManager->BuildStateJson() : MakeShared<FJsonObject>();
				OnComplete(MakeCorsJsonResponse(SerializeJsonObj(StateObj)));
				return true;
			})));

		RouteHandles.Add(HttpRouter->BindRoute(
			FHttpPath(TEXT("/live/command")),
			EHttpServerRequestVerbs::VERB_POST | EHttpServerRequestVerbs::VERB_OPTIONS,
			FHttpRequestHandler::CreateLambda([this](const FHttpServerRequest& Req, const FHttpResultCallback& OnComplete) -> bool
			{
				if (Req.Verb == EHttpServerRequestVerbs::VERB_OPTIONS)
				{
					OnComplete(MakeCorsPreflightResponse());
					return true;
				}

				FUTF8ToTCHAR Conv(reinterpret_cast<const ANSICHAR*>(Req.Body.GetData()), Req.Body.Num());
				const FString BodyStr(Conv.Length(), Conv.Get());
				TSharedPtr<FJsonObject> CmdObj;
				const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(BodyStr);
				if (!FJsonSerializer::Deserialize(Reader, CmdObj) || !CmdObj.IsValid())
				{
					OnComplete(MakeCorsJsonResponse(TEXT("{\"ok\":false,\"error\":\"Invalid JSON\"}"), EHttpServerResponseCodes::BadRequest));
					return true;
				}

				TSharedRef<FJsonObject> Resp = StudioManager.IsValid() ? StudioManager->ExecuteCommand(CmdObj) : MakeShared<FJsonObject>();
				OnComplete(MakeCorsJsonResponse(SerializeJsonObj(Resp)));
				return true;
			})));

		RouteHandles.Add(HttpRouter->BindRoute(
			FHttpPath(TEXT("/live/capture_ref")),
			EHttpServerRequestVerbs::VERB_POST | EHttpServerRequestVerbs::VERB_OPTIONS,
			FHttpRequestHandler::CreateLambda([this](const FHttpServerRequest& Req, const FHttpResultCallback& OnComplete) -> bool
			{
				if (Req.Verb == EHttpServerRequestVerbs::VERB_OPTIONS)
				{
					OnComplete(MakeCorsPreflightResponse());
					return true;
				}

				FUTF8ToTCHAR Conv(reinterpret_cast<const ANSICHAR*>(Req.Body.GetData()), Req.Body.Num());
				const FString BodyStr(Conv.Length(), Conv.Get());
				TSharedPtr<FJsonObject> CmdObj;
				const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(BodyStr);
				if (!FJsonSerializer::Deserialize(Reader, CmdObj) || !CmdObj.IsValid())
				{
					OnComplete(MakeCorsJsonResponse(TEXT("{\"ok\":false,\"error\":\"Invalid JSON\"}"), EHttpServerResponseCodes::BadRequest));
					return true;
				}

				CmdObj->SetStringField(TEXT("action"), TEXT("captureRef"));
				TSharedRef<FJsonObject> Resp = StudioManager.IsValid() ? StudioManager->ExecuteCommand(CmdObj) : MakeShared<FJsonObject>();
				OnComplete(MakeCorsJsonResponse(SerializeJsonObj(Resp)));
				return true;
			})));

		FHttpServerModule::Get().StartAllListeners();
	}
}

void UVFXLiveStudioSubsystem::StartOrConnectStreamer()
{
	if (!IPixelStreaming2Module::IsAvailable())
	{
		return;
	}
	if (bStreamerStarted && Streamer.IsValid() && bInputHandlerRegistered && bRenderTargetBound)
	{
		return;
	}

	IPixelStreaming2Module& PSModule = IPixelStreaming2Module::Get();
	const FString DefaultId = PSModule.GetDefaultStreamerID();
	Streamer = PSModule.FindStreamer(DefaultId);
	if (!Streamer.IsValid())
	{
		return;
	}

	if (!bRenderTargetBound && StudioManager.IsValid())
	{
		if (AVFXStudioCameraPawn* CamPawn = StudioManager->GetCameraPawn())
		{
			if (UTextureRenderTarget2D* RT = CamPawn->EnsureLiveRenderTarget())
			{
				TSharedPtr<IPixelStreaming2VideoProducer> RtProducer = UE::PixelStreaming2::CreateVideoProducerRenderTarget(RT);
				if (RtProducer.IsValid())
				{
					RtProducer->OnFramePushed.AddLambda([this](const IPixelCaptureInputFrame&)
					{
						++FramesPushedCount;
					});
					Streamer->SetVideoProducer(RtProducer);
					bRenderTargetBound = true;
					UE_LOG(LogTemp, Display, TEXT("[VFXLiveStudio] Bound 1280x720 SceneCapture RenderTarget VideoProducer to '%s'"), *DefaultId);
				}
			}
		}
	}

	if (!bStreamerStarted)
	{
		if (Streamer->GetConnectionURL().IsEmpty())
		{
			Streamer->SetConnectionURL(TEXT("ws://127.0.0.1:8888"));
		}
		Streamer->SetStreamFPS(60);
		Streamer->SetCoupleFramerate(false);
		if (!Streamer->IsStreaming())
		{
			Streamer->StartStreaming();
		}
		bStreamerStarted = true;
		UE_LOG(LogTemp, Display, TEXT("[VFXLiveStudio] Streamer '%s' configured -> %s (IsStreaming=%d)"),
			*DefaultId, *Streamer->GetConnectionURL(), Streamer->IsStreaming() ? 1 : 0);
	}

	if (!bInputHandlerRegistered)
	{
		if (TSharedPtr<IPixelStreaming2InputHandler> InputHandler = Streamer->GetInputHandler().Pin())
		{
			bInputHandlerRegistered = true;
		InputHandler->RegisterMessageHandler(TEXT("UIInteraction"), [this](FString, FMemoryReader Ar)
		{
			uint16 ByteCount = 0;
			if (Ar.TotalSize() >= 2)
			{
				Ar << ByteCount;
				const int64 Remaining = Ar.TotalSize() - Ar.Tell();
				if (ByteCount > 0 && ByteCount <= Remaining && (ByteCount % 2 == 0))
				{
					TArray<uint8> Bytes;
					Bytes.SetNumUninitialized(ByteCount);
					Ar.Serialize(Bytes.GetData(), ByteCount);
					const int32 CharCount = ByteCount / 2;
					FString Msg;
					Msg.GetCharArray().SetNumUninitialized(CharCount + 1);
					FMemory::Memcpy(Msg.GetCharArray().GetData(), Bytes.GetData(), ByteCount);
					Msg.GetCharArray()[CharCount] = 0;

					TSharedPtr<FJsonObject> CmdObj;
					const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Msg);
					if (FJsonSerializer::Deserialize(Reader, CmdObj) && CmdObj.IsValid() && StudioManager.IsValid())
					{
						StudioManager->ExecuteCommand(CmdObj);
					}
				}
			}
		});
		}
	}
}

void UVFXLiveStudioSubsystem::HandleBroadcastEvent(const FString& EventType, const FString& JsonPayload)
{
	if (Streamer.IsValid() && Streamer->IsStreaming())
	{
		const FString Envelope = FString::Printf(TEXT("{\"event\":\"%s\",\"data\":%s}"), *EventType, *JsonPayload);
		Streamer->SendAllPlayersMessage(TEXT("Response"), Envelope);
	}
}
