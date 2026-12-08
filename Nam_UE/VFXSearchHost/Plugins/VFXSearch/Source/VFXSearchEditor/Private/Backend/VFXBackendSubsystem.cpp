#include "VFXBackendSubsystem.h"

#include "VFXSearchSettings.h"
#include "HttpModule.h"
#include "Interfaces/IHttpRequest.h"
#include "Interfaces/IHttpResponse.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "Misc/Paths.h"

DEFINE_LOG_CATEGORY_STATIC(LogVFXSearchBackend, Log, All);

namespace
{
	TSharedRef<FJsonObject> BuildKMenuJson(const FVFXKMenuFilter& Filter)
	{
		TSharedRef<FJsonObject> MenuObj = MakeShared<FJsonObject>();
		MenuObj->SetStringField(TEXT("shape"), Filter.Shape);
		MenuObj->SetStringField(TEXT("role"), Filter.Role);
		MenuObj->SetStringField(TEXT("duration"), Filter.Duration);
		MenuObj->SetStringField(TEXT("speed"), Filter.Speed);
		MenuObj->SetStringField(TEXT("motion"), Filter.Motion);
		MenuObj->SetStringField(TEXT("color"), Filter.Color);
		MenuObj->SetStringField(TEXT("countCurve"), Filter.CountCurve);
		MenuObj->SetStringField(TEXT("componentCount"), Filter.ComponentCount);

		TSharedRef<FJsonObject> TagsObj = MakeShared<FJsonObject>();
		static const TArray<FString> Categories = { TEXT("type"), TEXT("element"), TEXT("motion"), TEXT("shape"), TEXT("color"), TEXT("speed") };
		for (const FString& Cat : Categories)
		{
			TArray<TSharedPtr<FJsonValue>> Arr;
			if (const TArray<FString>* Found = Filter.Tags.Find(Cat))
			{
				for (const FString& Val : *Found)
				{
					Arr.Add(MakeShared<FJsonValueString>(Val));
				}
			}
			TagsObj->SetArrayField(Cat, Arr);
		}
		MenuObj->SetObjectField(TEXT("tags"), TagsObj);
		return MenuObj;
	}

	void ParseStringArray(const TSharedPtr<FJsonObject>& Obj, const FString& Key, TArray<FString>& OutArr)
	{
		OutArr.Reset();
		const TArray<TSharedPtr<FJsonValue>>* JsonArr = nullptr;
		if (Obj.IsValid() && Obj->TryGetArrayField(Key, JsonArr) && JsonArr)
		{
			for (const TSharedPtr<FJsonValue>& Val : *JsonArr)
			{
				FString Str;
				if (Val.IsValid() && Val->TryGetString(Str) && !Str.IsEmpty())
				{
					OutArr.Add(Str);
				}
			}
		}
	}
}

void UVFXBackendSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);

	MonitorTickerHandle = FTSTicker::GetCoreTicker().AddTicker(
		FTickerDelegate::CreateUObject(this, &UVFXBackendSubsystem::PollChildProcesses),
		0.5f);

	const UVFXSearchSettings* Settings = GetDefault<UVFXSearchSettings>();
	if (Settings && Settings->bAutoStartBackend)
	{
		EnsureBackendRunning();
	}
}

void UVFXBackendSubsystem::Deinitialize()
{
	if (MonitorTickerHandle.IsValid())
	{
		FTSTicker::GetCoreTicker().RemoveTicker(MonitorTickerHandle);
		MonitorTickerHandle.Reset();
	}

	StopBackendProcess();

	if (ConvertProcHandle.IsValid())
	{
		FPlatformProcess::TerminateProc(ConvertProcHandle, true);
		FPlatformProcess::CloseProc(ConvertProcHandle);
	}
	if (ConvertReadPipe || ConvertWritePipe)
	{
		FPlatformProcess::ClosePipe(ConvertReadPipe, ConvertWritePipe);
		ConvertReadPipe = nullptr;
		ConvertWritePipe = nullptr;
	}

	Super::Deinitialize();
}

void UVFXBackendSubsystem::EnsureBackendRunning()
{
	CheckHealthAsync([this](bool bOk)
	{
		if (!bOk)
		{
			LaunchServerProcess();
		}
		else
		{
			FetchKMenuOptionsAsync();
		}
	});
}

void UVFXBackendSubsystem::LaunchServerProcess()
{
	if (ServerProcHandle.IsValid() && FPlatformProcess::IsProcRunning(ServerProcHandle))
	{
		return;
	}

	const UVFXSearchSettings* Settings = GetDefault<UVFXSearchSettings>();
	if (!Settings)
	{
		return;
	}

	const FString PythonExe = Settings->ResolvePythonExecutable();
	const FString SearchBEDir = Settings->ResolveSearchBEPath();
	const FString MainPy = FPaths::Combine(SearchBEDir, TEXT("main.py"));
	if (!FPaths::FileExists(MainPy))
	{
		UE_LOG(LogVFXSearchBackend, Error, TEXT("SearchBE main.py not found at %s"), *MainPy);
		OnHealthChanged.Broadcast(false, 0, TEXT("SearchBE/main.py not found"));
		return;
	}

	const FString Args = FString::Printf(
		TEXT("\"%s\" serve --host 127.0.0.1 --port %d"),
		*MainPy,
		Settings->ServerPort);

	FPlatformProcess::CreatePipe(ServerReadPipe, ServerWritePipe);
	uint32 ProcId = 0;
	ServerProcHandle = FPlatformProcess::CreateProc(
		*PythonExe,
		*Args,
		false,
		true,
		true,
		&ProcId,
		0,
		*SearchBEDir,
		ServerWritePipe,
		nullptr);

	if (ServerProcHandle.IsValid())
	{
		bStartingServer = true;
		OnHealthChanged.Broadcast(false, 0, TEXT("Starting SearchBE..."));
		UE_LOG(LogVFXSearchBackend, Display, TEXT("Launched SearchBE server (PID %u): %s %s"), ProcId, *PythonExe, *Args);
	}
	else
	{
		FPlatformProcess::ClosePipe(ServerReadPipe, ServerWritePipe);
		ServerReadPipe = nullptr;
		ServerWritePipe = nullptr;
		OnHealthChanged.Broadcast(false, 0, TEXT("Failed to launch Python SearchBE"));
	}
}

void UVFXBackendSubsystem::StopBackendProcess()
{
	if (ServerProcHandle.IsValid())
	{
		if (FPlatformProcess::IsProcRunning(ServerProcHandle))
		{
			FPlatformProcess::TerminateProc(ServerProcHandle, true);
		}
		FPlatformProcess::CloseProc(ServerProcHandle);
		ServerProcHandle.Reset();
	}

	if (ServerReadPipe || ServerWritePipe)
	{
		FPlatformProcess::ClosePipe(ServerReadPipe, ServerWritePipe);
		ServerReadPipe = nullptr;
		ServerWritePipe = nullptr;
	}

	bIsConnected = false;
	bStartingServer = false;
}

bool UVFXBackendSubsystem::PollChildProcesses(float DeltaTime)
{
	if (ServerReadPipe)
	{
		DrainPipe(ServerReadPipe, TEXT("[SearchBE]"));
	}
	if (ConvertReadPipe)
	{
		DrainPipe(ConvertReadPipe, TEXT("[SearchBE-Convert]"));
	}

	if (bStartingServer)
	{
		CheckHealthAsync([this](bool bOk)
		{
			if (bOk)
			{
				bStartingServer = false;
				FetchKMenuOptionsAsync();
			}
		});
	}

	if (bConvertRunning && ConvertProcHandle.IsValid() && !FPlatformProcess::IsProcRunning(ConvertProcHandle))
	{
		int32 ReturnCode = -1;
		FPlatformProcess::GetProcReturnCode(ConvertProcHandle, &ReturnCode);
		FPlatformProcess::CloseProc(ConvertProcHandle);
		ConvertProcHandle.Reset();
		if (ConvertReadPipe || ConvertWritePipe)
		{
			FPlatformProcess::ClosePipe(ConvertReadPipe, ConvertWritePipe);
			ConvertReadPipe = nullptr;
			ConvertWritePipe = nullptr;
		}
		bConvertRunning = false;

		if (ReturnCode == 0)
		{
			ReloadDatabaseAsync();
			OnConvertFinished.Broadcast(true, TEXT("Index conversion complete. Reloading database..."));
		}
		else
		{
			OnConvertFinished.Broadcast(false, FString::Printf(TEXT("Conversion failed (exit code %d). See Output Log."), ReturnCode));
		}
	}

	return true;
}

void UVFXBackendSubsystem::DrainPipe(void* PipeRead, const TCHAR* LogPrefix)
{
	const FString Output = FPlatformProcess::ReadPipe(PipeRead);
	if (!Output.IsEmpty())
	{
		TArray<FString> Lines;
		Output.ParseIntoArrayLines(Lines);
		for (const FString& Line : Lines)
		{
			UE_LOG(LogVFXSearchBackend, Display, TEXT("%s %s"), LogPrefix, *Line);
		}
	}
}

void UVFXBackendSubsystem::CheckHealthAsync(TFunction<void(bool bOk)> OnComplete)
{
	const UVFXSearchSettings* Settings = GetDefault<UVFXSearchSettings>();
	if (!Settings)
	{
		if (OnComplete) OnComplete(false);
		return;
	}

	TSharedRef<IHttpRequest, ESPMode::ThreadSafe> Req = FHttpModule::Get().CreateRequest();
	Req->SetURL(Settings->GetServerBaseUrl() + TEXT("/health"));
	Req->SetVerb(TEXT("GET"));
	Req->SetTimeout(3.0f);
	Req->OnProcessRequestComplete().BindLambda(
		[this, OnComplete](FHttpRequestPtr, FHttpResponsePtr Resp, bool bSucceeded)
		{
			bool bOk = false;
			int32 Records = 0;
			FString StatusMsg = TEXT("Offline");

			if (bSucceeded && Resp.IsValid() && Resp->GetResponseCode() == 200)
			{
				TSharedPtr<FJsonObject> JsonObj;
				const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Resp->GetContentAsString());
				if (FJsonSerializer::Deserialize(Reader, JsonObj) && JsonObj.IsValid())
				{
					bOk = JsonObj->GetStringField(TEXT("status")) == TEXT("ok");
					Records = static_cast<int32>(JsonObj->GetNumberField(TEXT("records")));
					StatusMsg = FString::Printf(TEXT("Connected (%d effects)"), Records);
				}
			}

			bIsConnected = bOk;
			CachedRecordCount = Records;
			if (!bStartingServer || bOk)
			{
				OnHealthChanged.Broadcast(bOk, Records, StatusMsg);
			}
			if (OnComplete)
			{
				OnComplete(bOk);
			}
		});
	Req->ProcessRequest();
}

void UVFXBackendSubsystem::FetchKMenuOptionsAsync()
{
	const UVFXSearchSettings* Settings = GetDefault<UVFXSearchSettings>();
	if (!Settings)
	{
		return;
	}

	TSharedRef<IHttpRequest, ESPMode::ThreadSafe> Req = FHttpModule::Get().CreateRequest();
	Req->SetURL(Settings->GetServerBaseUrl() + TEXT("/k-menu-options"));
	Req->SetVerb(TEXT("GET"));
	Req->SetTimeout(5.0f);
	Req->OnProcessRequestComplete().BindLambda(
		[this](FHttpRequestPtr, FHttpResponsePtr Resp, bool bSucceeded)
		{
			FVFXKMenuOptions Options;
			if (!bSucceeded || !Resp.IsValid() || Resp->GetResponseCode() != 200)
			{
				OnKMenuOptions.Broadcast(false, Options);
				return;
			}

			TSharedPtr<FJsonObject> Root;
			const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Resp->GetContentAsString());
			if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
			{
				OnKMenuOptions.Broadcast(false, Options);
				return;
			}

			const TSharedPtr<FJsonObject>* OptObj = nullptr;
			if (Root->TryGetObjectField(TEXT("options"), OptObj) && OptObj && OptObj->IsValid())
			{
				ParseStringArray(*OptObj, TEXT("shape"), Options.Shapes);
				ParseStringArray(*OptObj, TEXT("role"), Options.Roles);
				ParseStringArray(*OptObj, TEXT("duration"), Options.Durations);
				ParseStringArray(*OptObj, TEXT("speed"), Options.Speeds);
				ParseStringArray(*OptObj, TEXT("motion"), Options.Motions);
				ParseStringArray(*OptObj, TEXT("color"), Options.Colors);
				ParseStringArray(*OptObj, TEXT("countCurve"), Options.CountCurves);
				ParseStringArray(*OptObj, TEXT("componentCount"), Options.ComponentCounts);

				const TSharedPtr<FJsonObject>* TagsObj = nullptr;
				if ((*OptObj)->TryGetObjectField(TEXT("tags"), TagsObj) && TagsObj && TagsObj->IsValid())
				{
					for (const auto& Pair : (*TagsObj)->Values)
					{
						const FString KeyStr(*Pair.Key);
						TArray<FString> Vals;
						ParseStringArray(*TagsObj, KeyStr, Vals);
						Options.TagOptions.Add(KeyStr, MoveTemp(Vals));
					}
				}
			}
			OnKMenuOptions.Broadcast(true, Options);
		});
	Req->ProcessRequest();
}

void UVFXBackendSubsystem::SearchAsync(
	const FString& QueryText,
	const FVFXKMenuFilter& KFilter,
	float WeightS,
	float WeightK,
	int32 TopK)
{
	const UVFXSearchSettings* Settings = GetDefault<UVFXSearchSettings>();
	if (!Settings)
	{
		return;
	}

	TSharedRef<FJsonObject> Body = MakeShared<FJsonObject>();
	Body->SetStringField(TEXT("query"), QueryText);
	Body->SetNumberField(TEXT("w_s"), WeightS);
	Body->SetNumberField(TEXT("w_k"), WeightK);
	Body->SetNumberField(TEXT("top_k"), TopK);
	if (KFilter.HasAnySelection())
	{
		Body->SetObjectField(TEXT("query_k_menu"), BuildKMenuJson(KFilter));
	}

	FString BodyStr;
	const TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&BodyStr);
	FJsonSerializer::Serialize(Body, Writer);

	TSharedRef<IHttpRequest, ESPMode::ThreadSafe> Req = FHttpModule::Get().CreateRequest();
	Req->SetURL(Settings->GetServerBaseUrl() + TEXT("/search"));
	Req->SetVerb(TEXT("POST"));
	Req->SetHeader(TEXT("Content-Type"), TEXT("application/json"));
	Req->SetContentAsString(BodyStr);
	Req->SetTimeout(60.0f);
	Req->OnProcessRequestComplete().BindLambda(
		[this](FHttpRequestPtr, FHttpResponsePtr Resp, bool bSucceeded)
		{
			TArray<FVFXSearchResultItem> Items;
			if (!bSucceeded || !Resp.IsValid() || Resp->GetResponseCode() != 200)
			{
				OnSearchResults.Broadcast(false, Items);
				return;
			}

			TSharedPtr<FJsonObject> Root;
			const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Resp->GetContentAsString());
			if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
			{
				OnSearchResults.Broadcast(false, Items);
				return;
			}

			const TArray<TSharedPtr<FJsonValue>>* ResultsArr = nullptr;
			if (Root->TryGetArrayField(TEXT("results"), ResultsArr) && ResultsArr)
			{
				for (const TSharedPtr<FJsonValue>& Val : *ResultsArr)
				{
					const TSharedPtr<FJsonObject>* ItemObj = nullptr;
					if (!Val.IsValid() || !Val->TryGetObject(ItemObj) || !ItemObj || !ItemObj->IsValid())
					{
						continue;
					}

					FVFXSearchResultItem Item;
					(*ItemObj)->TryGetStringField(TEXT("id"), Item.Id);
					(*ItemObj)->TryGetStringField(TEXT("asset_path"), Item.AssetPath);
					(*ItemObj)->TryGetStringField(TEXT("preview_strip_path"), Item.PreviewStripPath);
					(*ItemObj)->TryGetStringField(TEXT("summary"), Item.Summary);
					double D = 0.0, DS = 0.0, DK = 0.0;
					(*ItemObj)->TryGetNumberField(TEXT("distance"), D);
					(*ItemObj)->TryGetNumberField(TEXT("d_sem"), DS);
					(*ItemObj)->TryGetNumberField(TEXT("d_kin"), DK);
					Item.Distance = static_cast<float>(D);
					Item.SemanticDistance = static_cast<float>(DS);
					Item.KinematicDistance = static_cast<float>(DK);

					const TSharedPtr<FJsonObject>* TagsObj = nullptr;
					if ((*ItemObj)->TryGetObjectField(TEXT("tags"), TagsObj) && TagsObj && TagsObj->IsValid())
					{
						for (const auto& Pair : (*TagsObj)->Values)
						{
							const FString KeyStr(*Pair.Key);
							TArray<FString> TagVals;
							ParseStringArray(*TagsObj, KeyStr, TagVals);
							Item.Tags.Add(KeyStr, MoveTemp(TagVals));
						}
					}

					Items.Add(MoveTemp(Item));
				}
			}

			OnSearchResults.Broadcast(true, Items);
		});
	Req->ProcessRequest();
}

void UVFXBackendSubsystem::InferKMenuAsync(const FString& QueryText, bool bUseLlm)
{
	const UVFXSearchSettings* Settings = GetDefault<UVFXSearchSettings>();
	if (!Settings)
	{
		return;
	}

	TSharedRef<FJsonObject> Body = MakeShared<FJsonObject>();
	Body->SetStringField(TEXT("query"), QueryText);
	Body->SetStringField(TEXT("mode"), bUseLlm ? TEXT("llm") : TEXT("heuristic"));

	FString BodyStr;
	const TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&BodyStr);
	FJsonSerializer::Serialize(Body, Writer);

	TSharedRef<IHttpRequest, ESPMode::ThreadSafe> Req = FHttpModule::Get().CreateRequest();
	Req->SetURL(Settings->GetServerBaseUrl() + TEXT("/infer-k"));
	Req->SetVerb(TEXT("POST"));
	Req->SetHeader(TEXT("Content-Type"), TEXT("application/json"));
	Req->SetContentAsString(BodyStr);
	Req->SetTimeout(30.0f);
	Req->OnProcessRequestComplete().BindLambda(
		[this](FHttpRequestPtr, FHttpResponsePtr Resp, bool bSucceeded)
		{
			FVFXKMenuFilter OutFilter;
			if (!bSucceeded || !Resp.IsValid() || Resp->GetResponseCode() != 200)
			{
				OnKMenuInferred.Broadcast(false, OutFilter);
				return;
			}

			TSharedPtr<FJsonObject> Root;
			const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Resp->GetContentAsString());
			if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
			{
				OnKMenuInferred.Broadcast(false, OutFilter);
				return;
			}

			const TSharedPtr<FJsonObject>* MenuObj = nullptr;
			if (Root->TryGetObjectField(TEXT("k_menu"), MenuObj) && MenuObj && MenuObj->IsValid())
			{
				(*MenuObj)->TryGetStringField(TEXT("shape"), OutFilter.Shape);
				(*MenuObj)->TryGetStringField(TEXT("role"), OutFilter.Role);
				(*MenuObj)->TryGetStringField(TEXT("duration"), OutFilter.Duration);
				(*MenuObj)->TryGetStringField(TEXT("speed"), OutFilter.Speed);
				(*MenuObj)->TryGetStringField(TEXT("motion"), OutFilter.Motion);
				(*MenuObj)->TryGetStringField(TEXT("color"), OutFilter.Color);
				(*MenuObj)->TryGetStringField(TEXT("countCurve"), OutFilter.CountCurve);
				(*MenuObj)->TryGetStringField(TEXT("componentCount"), OutFilter.ComponentCount);

				const TSharedPtr<FJsonObject>* TagsObj = nullptr;
				if ((*MenuObj)->TryGetObjectField(TEXT("tags"), TagsObj) && TagsObj && TagsObj->IsValid())
				{
					for (const auto& Pair : (*TagsObj)->Values)
					{
						const FString KeyStr(*Pair.Key);
						TArray<FString> Vals;
						ParseStringArray(*TagsObj, KeyStr, Vals);
						OutFilter.Tags.Add(KeyStr, MoveTemp(Vals));
					}
				}
			}

			OnKMenuInferred.Broadcast(true, OutFilter);
		});
	Req->ProcessRequest();
}

void UVFXBackendSubsystem::ReloadDatabaseAsync()
{
	const UVFXSearchSettings* Settings = GetDefault<UVFXSearchSettings>();
	if (!Settings)
	{
		return;
	}

	TSharedRef<FJsonObject> Body = MakeShared<FJsonObject>();
	const FString DbPath = FPaths::Combine(Settings->ResolveVFXDataPath(), TEXT("Database"), TEXT("database.niagara.json"));
	if (FPaths::FileExists(DbPath))
	{
		Body->SetStringField(TEXT("database_path"), DbPath);
	}

	FString BodyStr;
	const TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&BodyStr);
	FJsonSerializer::Serialize(Body, Writer);

	TSharedRef<IHttpRequest, ESPMode::ThreadSafe> Req = FHttpModule::Get().CreateRequest();
	Req->SetURL(Settings->GetServerBaseUrl() + TEXT("/reload-db"));
	Req->SetVerb(TEXT("POST"));
	Req->SetHeader(TEXT("Content-Type"), TEXT("application/json"));
	Req->SetContentAsString(BodyStr);
	Req->SetTimeout(15.0f);
	Req->OnProcessRequestComplete().BindLambda(
		[this](FHttpRequestPtr, FHttpResponsePtr Resp, bool bSucceeded)
		{
			if (bSucceeded && Resp.IsValid() && Resp->GetResponseCode() == 200)
			{
				CheckHealthAsync([this](bool bOk)
				{
					if (bOk)
					{
						FetchKMenuOptionsAsync();
					}
				});
			}
		});
	Req->ProcessRequest();
}

bool UVFXBackendSubsystem::RunDatabaseConvertAsync()
{
	if (bConvertRunning)
	{
		return false;
	}
	LaunchConvertProcess();
	return bConvertRunning;
}

void UVFXBackendSubsystem::LaunchConvertProcess()
{
	const UVFXSearchSettings* Settings = GetDefault<UVFXSearchSettings>();
	if (!Settings)
	{
		return;
	}

	const FString PythonExe = Settings->ResolvePythonExecutable();
	const FString SearchBEDir = Settings->ResolveSearchBEPath();
	const FString MainPy = FPaths::Combine(SearchBEDir, TEXT("main.py"));
	const FString DataDir = Settings->ResolveVFXDataPath();

	const FString NiagaraKDir = FPaths::Combine(DataDir, TEXT("NiagaraK"));
	const FString FramesDir = FPaths::Combine(DataDir, TEXT("Frames"));
	const FString OutDb = FPaths::Combine(DataDir, TEXT("Database"), TEXT("database.niagara.json"));
	const FString PerEffectDir = FPaths::Combine(DataDir, TEXT("Database"), TEXT("PerEffect"));

	const FString Args = FString::Printf(
		TEXT("\"%s\" convert --multik-dir \"%s\" --frames-dir \"%s\" --output \"%s\" --output-per-effect-dir \"%s\" --provider %s --model \"%s\" --frame-input-mode contact-sheet --max-frames 0 --resume-existing"),
		*MainPy,
		*NiagaraKDir,
		*FramesDir,
		*OutDb,
		*PerEffectDir,
		*Settings->VisionProvider,
		*Settings->VisionModel);

	FPlatformProcess::CreatePipe(ConvertReadPipe, ConvertWritePipe);
	uint32 ProcId = 0;
	ConvertProcHandle = FPlatformProcess::CreateProc(
		*PythonExe,
		*Args,
		false,
		true,
		true,
		&ProcId,
		0,
		*SearchBEDir,
		ConvertWritePipe,
		nullptr);

	if (ConvertProcHandle.IsValid())
	{
		bConvertRunning = true;
		UE_LOG(LogVFXSearchBackend, Display, TEXT("Launched SearchBE convert (PID %u): %s"), ProcId, *Args);
	}
	else
	{
		FPlatformProcess::ClosePipe(ConvertReadPipe, ConvertWritePipe);
		ConvertReadPipe = nullptr;
		ConvertWritePipe = nullptr;
		OnConvertFinished.Broadcast(false, TEXT("Failed to start Python conversion process."));
	}
}
