#pragma once

#include "CoreMinimal.h"
#include "EditorSubsystem.h"
#include "HAL/PlatformProcess.h"
#include "Containers/Ticker.h"
#include "VFXSearchTypes.h"
#include "VFXBackendSubsystem.generated.h"

DECLARE_MULTICAST_DELEGATE_ThreeParams(FOnVFXBackendHealthChanged, bool /*bConnected*/, int32 /*RecordCount*/, const FString& /*StatusText*/);
DECLARE_MULTICAST_DELEGATE_TwoParams(FOnVFXSearchResultsReceived, bool /*bSuccess*/, const TArray<FVFXSearchResultItem>& /*Results*/);
DECLARE_MULTICAST_DELEGATE_TwoParams(FOnVFXKMenuOptionsReceived, bool /*bSuccess*/, const FVFXKMenuOptions& /*Options*/);
DECLARE_MULTICAST_DELEGATE_TwoParams(FOnVFXKMenuInferred, bool /*bSuccess*/, const FVFXKMenuFilter& /*InferredFilter*/);
DECLARE_MULTICAST_DELEGATE_TwoParams(FOnVFXConvertFinished, bool /*bSuccess*/, const FString& /*Message*/);

/**
 * Manages the Python SearchBE server process lifecycle and asynchronous HTTP REST API
 * communication (/health, /k-menu-options, /search, /infer-k, /reload-db) for the UE5 Plugin.
 */
UCLASS()
class VFXSEARCHEDITOR_API UVFXBackendSubsystem : public UEditorSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	/** Ensure SearchBE server is running (starts python main.py serve if not reachable). */
	void EnsureBackendRunning();

	/** Stop managed SearchBE server process if launched by this subsystem. */
	void StopBackendProcess();

	/** Query GET /health. */
	void CheckHealthAsync(TFunction<void(bool bOk)> OnComplete = nullptr);

	/** Fetch K-Menu dropdown & tag options via GET /k-menu-options. */
	void FetchKMenuOptionsAsync();

	/** Execute hybrid S+K search via POST /search. */
	void SearchAsync(
		const FString& QueryText,
		const FVFXKMenuFilter& KFilter,
		float WeightS,
		float WeightK,
		int32 TopK = 24);

	/** Infer K-Menu filter facets from natural-language text via POST /infer-k. */
	void InferKMenuAsync(const FString& QueryText, bool bUseLlm = false);

	/** Trigger POST /reload-db after indexing completes. */
	void ReloadDatabaseAsync();

	/** Launch python main.py convert asynchronously and reload DB on success. */
	bool RunDatabaseConvertAsync();

	bool IsBackendConnected() const { return bIsConnected; }
	int32 GetRecordCount() const { return CachedRecordCount; }
	bool IsConvertRunning() const { return bConvertRunning; }

	FOnVFXBackendHealthChanged OnHealthChanged;
	FOnVFXSearchResultsReceived OnSearchResults;
	FOnVFXKMenuOptionsReceived OnKMenuOptions;
	FOnVFXKMenuInferred OnKMenuInferred;
	FOnVFXConvertFinished OnConvertFinished;

private:
	void LaunchServerProcess();
	void LaunchConvertProcess();
	bool PollChildProcesses(float DeltaTime);
	void DrainPipe(void* PipeRead, const TCHAR* LogPrefix);

	FProcHandle ServerProcHandle;
	void* ServerReadPipe = nullptr;
	void* ServerWritePipe = nullptr;

	FProcHandle ConvertProcHandle;
	void* ConvertReadPipe = nullptr;
	void* ConvertWritePipe = nullptr;

	FTSTicker::FDelegateHandle MonitorTickerHandle;

	bool bIsConnected = false;
	bool bStartingServer = false;
	bool bConvertRunning = false;
	int32 CachedRecordCount = 0;
};
