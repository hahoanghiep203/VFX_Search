#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "VFXSearchSettings.generated.h"

UCLASS(config = EditorPerProjectUserSettings, defaultconfig, meta = (DisplayName = "VFX Search (Niagara)"))
class VFXSEARCHEDITOR_API UVFXSearchSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	UVFXSearchSettings();

	virtual FName GetCategoryName() const override { return TEXT("Plugins"); }

	/** Path to Python executable (leave auto-resolved or point to .venv/Scripts/python.exe). */
	UPROPERTY(EditAnywhere, config, Category = "Backend")
	FString PythonExecutable = TEXT("python");

	/** Path to SearchBE folder relative to project root or absolute. */
	UPROPERTY(EditAnywhere, config, Category = "Backend")
	FString SearchBEPath;

	/** Path to VFXData folder relative to project root or absolute. */
	UPROPERTY(EditAnywhere, config, Category = "Backend")
	FString VFXDataPath;

	/** Default Unreal Content folder to scan for UNiagaraSystem assets. */
	UPROPERTY(EditAnywhere, config, Category = "Capture")
	FString DefaultNiagaraFolder = TEXT("/Game");

	UPROPERTY(EditAnywhere, config, Category = "Capture", meta = (ClampMin = "1.0", ClampMax = "20.0"))
	float SimulationDuration = 5.0f;

	UPROPERTY(EditAnywhere, config, Category = "Capture", meta = (ClampMin = "1", ClampMax = "30"))
	int32 CaptureFrameRate = 8;

	UPROPERTY(EditAnywhere, config, Category = "Capture", meta = (ClampMin = "1", ClampMax = "16"))
	int32 ViewCount = 8;

	UPROPERTY(EditAnywhere, config, Category = "Capture", meta = (ClampMin = "128", ClampMax = "1024"))
	int32 CaptureResolution = 512;

	UPROPERTY(EditAnywhere, config, Category = "Capture", meta = (ClampMin = "50", ClampMax = "100"))
	int32 JpegQuality = 85;

	/** Local HTTP port for Python SearchBE server. */
	UPROPERTY(EditAnywhere, config, Category = "Backend", meta = (ClampMin = "1024", ClampMax = "65535"))
	int32 ServerPort = 8008;

	/** Automatically start search_server.py when opening the VFX Search tab. */
	UPROPERTY(EditAnywhere, config, Category = "Backend")
	bool bAutoStartBackend = true;

	/** Semantic VLM provider passed to convert_be.py ("auto", "ollama", "google_ai_studio"). */
	UPROPERTY(EditAnywhere, config, Category = "AI Models")
	FString VisionProvider = TEXT("ollama");

	UPROPERTY(EditAnywhere, config, Category = "AI Models")
	FString VisionModel = TEXT("gemma4:12b");

	/** Helpers that resolve relative paths against the repository root (parent of VFXSearchHost). */
	FString ResolveSearchBEPath() const;
	FString ResolveVFXDataPath() const;
	FString ResolvePythonExecutable() const;
	FString GetServerBaseUrl() const;
};
