#pragma once

#include "CoreMinimal.h"
#include "VFXSearchTypes.h"

class UNiagaraSystem;
class UNiagaraComponent;
class UNiagaraSimCache;
class FJsonObject;

struct FVFXParticleSample3D
{
	FVector3f PosMeters = FVector3f::ZeroVector;
	FColor Color = FColor(220, 235, 255, 255);
	float SizeMeters = 0.12f;
	FQuat4f Orientation = FQuat4f::Identity;
	FVector3f Scale3D = FVector3f::OneVector;
	float SpriteRotationDeg = 0.0f;
	float SubImageIndex = 0.0f;
	int32 RibbonId = 0;
	float RibbonLinkOrder = 0.0f;
	float RibbonWidthMeters = 0.12f;
};

struct FVFXExtractedFrameSample
{
	float Time = 0.0f;
	bool bHasBounds = false;
	FBox BoundsMeters = FBox(ForceInit);
	FVector CentroidMeters = FVector::ZeroVector;
	FLinearColor AvgEmissive = FLinearColor::Black;
	float AvgAlpha = 0.0f;
	int32 ParticleCount = 0;
	FVector CylindricalVelocity = FVector::ZeroVector; // [v_radial, v_axial, v_angular] in m/s
	float MeanSpeed = 0.0f;
	float AvgScale = 1.0f;
	TArray<FVFXParticleSample3D> Particles3D;
};

struct FVFXExtractedEmitterRecord
{
	FVFXNiagaraRendererSummary Summary;
	TArray<FVFXExtractedFrameSample> Frames;
};

/**
 * Extracts unified per-emitter telemetry from UNiagaraSystem via UNiagaraSimCache.
 * Works identically for CPU and GPU emitters without parsing internal Niagara graphs.
 */
class FNiagaraTelemetryExtractor
{
public:
	/** Inspect static emitter handles and renderer properties on a UNiagaraSystem. */
	static TArray<FVFXNiagaraRendererSummary> DiscoverEmitters(UNiagaraSystem* NiagaraSystem);

	/** True if this system benefits from a reference Demo Stage (distortion / surface / light-only / dark opaque). */
	static bool NeedsDemoStage(UNiagaraSystem* NiagaraSystem);

	/** Infer functional role ("core", "debris", "aura", "flash", "trail") from emitter name & renderers. */
	static FString InferEmitterRole(const FString& EmitterName, const TArray<FString>& RendererTypes);

	/**
	 * Read all recorded frames from a populated UNiagaraSimCache and convert them into
	 * cylindrical-coordinate NiagaraK v2 telemetry (meters, Z-axial).
	 */
	static TArray<FVFXExtractedEmitterRecord> ExtractFromSimCache(
		UNiagaraSystem* NiagaraSystem,
		UNiagaraSimCache* SimCache,
		const TArray<float>& SampleTimes);

	/** Serialize extracted telemetry to a schema 2.0-niagara JSON file on disk. */
	static bool WriteNiagaraKJson(
		const FString& OutputJsonPath,
		const UNiagaraSystem* NiagaraSystem,
		float SimulationDuration,
		int32 FrameCount,
		const FString& RenderedFrameDir,
		const FString& PreviewStripPath,
		const TArray<FVFXExtractedEmitterRecord>& EmitterRecords);

	/** Serialize compact per-particle 3D samples to SimCache3D JSON for Web Three.js playback. */
	static bool WriteSimCache3DJson(
		const FString& OutputJsonPath,
		const UNiagaraSystem* NiagaraSystem,
		float SimulationDuration,
		int32 FrameCount,
		const TArray<FVFXExtractedEmitterRecord>& EmitterRecords);
};
