#include "Extraction/NiagaraTelemetryExtractor.h"
#include "Extraction/VFXAssetExporter.h"

#include "NiagaraSystem.h"
#include "NiagaraEmitter.h"
#include "NiagaraEmitterHandle.h"
#include "NiagaraSimCache.h"
#include "NiagaraRendererProperties.h"
#include "NiagaraSpriteRendererProperties.h"
#include "NiagaraRibbonRendererProperties.h"
#include "NiagaraMeshRendererProperties.h"
#include "NiagaraLightRendererProperties.h"
#include "Engine/StaticMesh.h"
#include "Materials/Material.h"
#include "Materials/MaterialInterface.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/SecureHash.h"

namespace
{
	constexpr float CmToMeters = 0.01f;

	FORCEINLINE double Round3(double Value)
	{
		return FMath::RoundToDouble(Value * 1000.0) / 1000.0;
	}

	TArray<TSharedPtr<FJsonValue>> MakeVec3Array(const FVector& V)
	{
		return {
			MakeShared<FJsonValueNumber>(Round3(V.X)),
			MakeShared<FJsonValueNumber>(Round3(V.Y)),
			MakeShared<FJsonValueNumber>(Round3(V.Z))
		};
	}

	FString BlendModeToString(EBlendMode Mode)
	{
		switch (Mode)
		{
		case BLEND_Opaque: return TEXT("Opaque");
		case BLEND_Masked: return TEXT("Masked");
		case BLEND_Translucent: return TEXT("Translucent");
		case BLEND_Additive: return TEXT("Additive");
		case BLEND_Modulate: return TEXT("Modulate");
		case BLEND_AlphaComposite: return TEXT("AlphaComposite");
		case BLEND_AlphaHoldout: return TEXT("AlphaHoldout");
		default: return TEXT("Unknown");
		}
	}

	void CollectMaterialFlags(UMaterialInterface* Mat, FVFXNiagaraRendererSummary& OutSummary)
	{
		if (!Mat)
		{
			return;
		}
		const EBlendMode BlendMode = Mat->GetBlendMode();
		OutSummary.BlendMode = BlendModeToString(BlendMode);
		if (BlendMode == BLEND_Additive || BlendMode == BLEND_Translucent)
		{
			OutSummary.bHasEmissive = true;
		}
		// BaseMaterial emissive check
		if (const UMaterial* BaseMat = Mat->GetBaseMaterial())
		{
			if (BaseMat->IsPropertyActive(MP_EmissiveColor))
			{
				OutSummary.bHasEmissive = true;
			}
		}
		if (FVFXAssetExporter::IsDistortionMaterial(Mat))
		{
			OutSummary.bUsesDistortion = true;
		}
		if (OutSummary.MaterialAssetId.IsEmpty())
		{
			OutSummary.MaterialAssetId = FVFXAssetExporter::ExportMaterial(Mat);
		}
	}
}

FString FNiagaraTelemetryExtractor::InferEmitterRole(const FString& EmitterName, const TArray<FString>& RendererTypes)
{
	const FString Lower = EmitterName.ToLower();

	bool bHasLight = false;
	bool bHasRibbon = false;
	bool bHasDecal = false;
	bool bHasSpriteOrMesh = false;

	for (const FString& Type : RendererTypes)
	{
		if (Type.Equals(TEXT("Light"), ESearchCase::IgnoreCase)) bHasLight = true;
		else if (Type.Equals(TEXT("Ribbon"), ESearchCase::IgnoreCase)) bHasRibbon = true;
		else if (Type.Equals(TEXT("Decal"), ESearchCase::IgnoreCase)) bHasDecal = true;
		else if (Type.Equals(TEXT("Sprite"), ESearchCase::IgnoreCase) || Type.Equals(TEXT("Mesh"), ESearchCase::IgnoreCase))
		{
			bHasSpriteOrMesh = true;
		}
	}

	if (bHasLight && RendererTypes.Num() == 1)
	{
		return TEXT("flash");
	}
	if (bHasRibbon && !bHasSpriteOrMesh)
	{
		return TEXT("trail");
	}
	if (Lower.Contains(TEXT("spark")) || Lower.Contains(TEXT("ember")) || Lower.Contains(TEXT("debris")) ||
		Lower.Contains(TEXT("shard")) || Lower.Contains(TEXT("chunk")))
	{
		return TEXT("debris");
	}
	if (Lower.Contains(TEXT("trail")) || Lower.Contains(TEXT("wake")) || Lower.Contains(TEXT("tail")) ||
		Lower.Contains(TEXT("ribbon")) || Lower.Contains(TEXT("streak")))
	{
		return TEXT("trail");
	}
	if (Lower.Contains(TEXT("flash")) || Lower.Contains(TEXT("burst")) || Lower.Contains(TEXT("impact")) ||
		Lower.Contains(TEXT("hit")) || Lower.Contains(TEXT("flare")))
	{
		return TEXT("flash");
	}
	if (bHasDecal || Lower.Contains(TEXT("smoke")) || Lower.Contains(TEXT("haze")) || Lower.Contains(TEXT("aura")) ||
		Lower.Contains(TEXT("glow")) || Lower.Contains(TEXT("distort")) || Lower.Contains(TEXT("ring")) ||
		Lower.Contains(TEXT("scorch")))
	{
		return TEXT("aura");
	}
	return TEXT("core");
}

TArray<FVFXNiagaraRendererSummary> FNiagaraTelemetryExtractor::DiscoverEmitters(UNiagaraSystem* NiagaraSystem)
{
	TArray<FVFXNiagaraRendererSummary> Out;
	if (!NiagaraSystem)
	{
		return Out;
	}

	const TArray<FNiagaraEmitterHandle>& Handles = NiagaraSystem->GetEmitterHandles();
	for (const FNiagaraEmitterHandle& Handle : Handles)
	{
		if (!Handle.GetIsEnabled())
		{
			continue;
		}

		FVFXNiagaraRendererSummary Summary;
		Summary.EmitterName = Handle.GetName().ToString();

		if (Handle.GetEmitterMode() == ENiagaraEmitterMode::Stateless)
		{
			Summary.SimTarget = TEXT("Stateless");
			Summary.bLocalSpace = false;
		}
		else if (const FVersionedNiagaraEmitterData* EmitterData = Handle.GetEmitterData())
		{
			Summary.SimTarget = (EmitterData->SimTarget == ENiagaraSimTarget::GPUComputeSim)
				? TEXT("GPUSim")
				: TEXT("CPUSim");
			Summary.bLocalSpace = EmitterData->bLocalSpace;
		}

		Handle.ForEachEnabledRendererWithIndex([&Summary](const UNiagaraRendererProperties* Renderer, int32)
		{
			if (!Renderer)
			{
				return;
			}

			if (const UNiagaraSpriteRendererProperties* Sprite = Cast<UNiagaraSpriteRendererProperties>(Renderer))
			{
				Summary.RendererTypes.AddUnique(TEXT("Sprite"));
				CollectMaterialFlags(Sprite->Material, Summary);
				if (Sprite->SubImageSize.X > 1.0 || Sprite->SubImageSize.Y > 1.0)
				{
					Summary.SubImageSize = Sprite->SubImageSize;
				}
			}
			else if (const UNiagaraRibbonRendererProperties* Ribbon = Cast<UNiagaraRibbonRendererProperties>(Renderer))
			{
				Summary.RendererTypes.AddUnique(TEXT("Ribbon"));
				CollectMaterialFlags(Ribbon->Material, Summary);
			}
			else if (const UNiagaraMeshRendererProperties* Mesh = Cast<UNiagaraMeshRendererProperties>(Renderer))
			{
				Summary.RendererTypes.AddUnique(TEXT("Mesh"));
				if (Mesh->SubImageSize.X > 1.0 || Mesh->SubImageSize.Y > 1.0)
				{
					Summary.SubImageSize = Mesh->SubImageSize;
				}
				UStaticMesh* PrimaryMesh = (Mesh->Meshes.Num() > 0) ? Mesh->Meshes[0].Mesh.Get() : nullptr;
				if (Mesh->Meshes.Num() > 0)
				{
					Summary.MeshScale = Mesh->Meshes[0].Scale;
				}
				if (PrimaryMesh)
				{
					Summary.MeshAssetId = FVFXAssetExporter::ExportStaticMesh(PrimaryMesh);
				}
				UMaterialInterface* MeshMat = (Mesh->bOverrideMaterials && Mesh->OverrideMaterials.Num() > 0)
					? Mesh->OverrideMaterials[0].ExplicitMat.Get()
					: nullptr;
				if (!MeshMat && PrimaryMesh)
				{
					MeshMat = PrimaryMesh->GetMaterial(0);
				}
				if (MeshMat)
				{
					CollectMaterialFlags(MeshMat, Summary);
				}
			}
			else if (const UNiagaraLightRendererProperties* Light = Cast<UNiagaraLightRendererProperties>(Renderer))
			{
				Summary.RendererTypes.AddUnique(TEXT("Light"));
				Summary.bHasEmissive = true;
				Summary.LightRadiusScale = Light->RadiusScale;
			}
			else if (Renderer->GetClass()->GetName().Contains(TEXT("Decal")))
			{
				Summary.RendererTypes.AddUnique(TEXT("Decal"));
			}
			else
			{
				Summary.RendererTypes.AddUnique(Renderer->GetClass()->GetName());
			}
		});

		Summary.InferredRole = InferEmitterRole(Summary.EmitterName, Summary.RendererTypes);
		Out.Add(MoveTemp(Summary));
	}

	return Out;
}

bool FNiagaraTelemetryExtractor::NeedsDemoStage(UNiagaraSystem* NiagaraSystem)
{
	if (!NiagaraSystem)
	{
		return false;
	}
	const FString SysLower = NiagaraSystem->GetPathName().ToLower();
	if (SysLower.Contains(TEXT("distort")) || SysLower.Contains(TEXT("refract")) ||
		SysLower.Contains(TEXT("linear_wipe")) || SysLower.Contains(TEXT("bubbles")) ||
		SysLower.Contains(TEXT("invisible")) || SysLower.Contains(TEXT("vertex_collapse")) ||
		SysLower.Contains(TEXT("blood_splat")) || SysLower.Contains(TEXT("poo_splat")) ||
		SysLower.Contains(TEXT("_floor")) || SysLower.Contains(TEXT("footstep")))
	{
		return true;
	}

	const TArray<FVFXNiagaraRendererSummary> Summaries = DiscoverEmitters(NiagaraSystem);
	int32 RenderableCount = 0;
	int32 LightOnlyCount = 0;
	int32 OpaqueNonEmissiveCount = 0;

	for (const FVFXNiagaraRendererSummary& S : Summaries)
	{
		if (S.bUsesDistortion)
		{
			return true;
		}
		bool bHasStandardRenderer = false;
		bool bOnlyLight = true;
		for (const FString& RT : S.RendererTypes)
		{
			if (RT == TEXT("Sprite") || RT == TEXT("Mesh") || RT == TEXT("Ribbon") || RT == TEXT("Decal") || RT == TEXT("Light"))
			{
				bHasStandardRenderer = true;
			}
			if (RT != TEXT("Light"))
			{
				bOnlyLight = false;
			}
		}
		if (!bHasStandardRenderer)
		{
			continue;
		}
		++RenderableCount;
		if (bOnlyLight)
		{
			++LightOnlyCount;
		}
		if ((S.BlendMode == TEXT("Opaque") || S.BlendMode == TEXT("Masked")) && !S.bHasEmissive)
		{
			++OpaqueNonEmissiveCount;
		}
	}

	return RenderableCount > 0 && (LightOnlyCount == RenderableCount || OpaqueNonEmissiveCount == RenderableCount);
}

TArray<FVFXExtractedEmitterRecord> FNiagaraTelemetryExtractor::ExtractFromSimCache(
	UNiagaraSystem* NiagaraSystem,
	UNiagaraSimCache* SimCache,
	const TArray<float>& SampleTimes)
{
	TArray<FVFXExtractedEmitterRecord> Records;
	if (!NiagaraSystem || !SimCache || !SimCache->IsCacheValid())
	{
		return Records;
	}

	const TArray<FVFXNiagaraRendererSummary> Summaries = DiscoverEmitters(NiagaraSystem);
	const int32 NumCacheFrames = SimCache->GetNumFrames();
	const int32 NumSteps = FMath::Min(NumCacheFrames, SampleTimes.Num());

	for (const FVFXNiagaraRendererSummary& Summary : Summaries)
	{
		FVFXExtractedEmitterRecord Record;
		Record.Summary = Summary;
		const FName EmitterFName(*Summary.EmitterName);

		for (int32 FrameIdx = 0; FrameIdx < NumSteps; ++FrameIdx)
		{
			FVFXExtractedFrameSample Sample;
			Sample.Time = SampleTimes[FrameIdx];

			TArray<FVector> Positions;
			TArray<FVector> Velocities;
			TArray<FLinearColor> Colors;
			TArray<FVector> Scales3D;
			TArray<FVector2D> SpriteSizes;

			SimCache->ReadPositionAttribute(Positions, FName(TEXT("Position")), EmitterFName, true, FrameIdx);
			if (Positions.Num() == 0)
			{
				SimCache->ReadPositionAttribute(Positions, FName(TEXT("Particles.Position")), EmitterFName, true, FrameIdx);
			}

			SimCache->ReadVectorAttribute(Velocities, FName(TEXT("Velocity")), EmitterFName, FrameIdx);
			if (Velocities.Num() == 0)
			{
				SimCache->ReadVectorAttribute(Velocities, FName(TEXT("Particles.Velocity")), EmitterFName, FrameIdx);
			}

			SimCache->ReadColorAttribute(Colors, FName(TEXT("Color")), EmitterFName, FrameIdx);
			if (Colors.Num() == 0)
			{
				SimCache->ReadColorAttribute(Colors, FName(TEXT("Particles.Color")), EmitterFName, FrameIdx);
			}

			SimCache->ReadVectorAttribute(Scales3D, FName(TEXT("Scale")), EmitterFName, FrameIdx);
			if (Scales3D.Num() == 0)
			{
				SimCache->ReadVectorAttribute(Scales3D, FName(TEXT("Particles.Scale")), EmitterFName, FrameIdx);
			}
			SimCache->ReadVector2Attribute(SpriteSizes, FName(TEXT("SpriteSize")), EmitterFName, FrameIdx);

			TArray<FQuat> MeshOrientations;
			TArray<float> SpriteRotations;
			TArray<float> SubImageIndices;
			TArray<float> RibbonWidths;
			TArray<float> RibbonLinkOrders;
			TArray<int32> RibbonIDs;

			const bool bIsMeshEmitter = Summary.RendererTypes.Contains(TEXT("Mesh"));
			const bool bIsRibbonEmitter = Summary.RendererTypes.Contains(TEXT("Ribbon"));
			if (bIsMeshEmitter)
			{
				SimCache->ReadQuatAttribute(MeshOrientations, FName(TEXT("MeshOrientation")), EmitterFName, true, FrameIdx);
				if (MeshOrientations.Num() == 0)
				{
					SimCache->ReadQuatAttribute(MeshOrientations, FName(TEXT("Particles.MeshOrientation")), EmitterFName, true, FrameIdx);
				}
			}
			if (Summary.RendererTypes.Contains(TEXT("Sprite")))
			{
				SimCache->ReadFloatAttribute(SpriteRotations, FName(TEXT("SpriteRotation")), EmitterFName, FrameIdx);
			}
			if (Summary.SubImageSize.X > 1.0 || Summary.SubImageSize.Y > 1.0)
			{
				SimCache->ReadFloatAttribute(SubImageIndices, FName(TEXT("SubImageIndex")), EmitterFName, FrameIdx);
			}
			if (bIsRibbonEmitter)
			{
				SimCache->ReadFloatAttribute(RibbonWidths, FName(TEXT("RibbonWidth")), EmitterFName, FrameIdx);
				SimCache->ReadFloatAttribute(RibbonLinkOrders, FName(TEXT("RibbonLinkOrder")), EmitterFName, FrameIdx);
				SimCache->ReadIntAttribute(RibbonIDs, FName(TEXT("RibbonID")), EmitterFName, FrameIdx);
			}

			// Stationary emitters (e.g. Stateless Decal/Light without a bound Position attribute) sit at origin
			if (Positions.Num() == 0)
			{
				const int32 NonPosCount = FMath::Max3(Colors.Num(), Scales3D.Num(), SpriteSizes.Num());
				if (NonPosCount > 0)
				{
					Positions.Init(FVector::ZeroVector, NonPosCount);
				}
			}

			const int32 Count = Positions.Num();
			Sample.ParticleCount = Count;

			if (Count > 0)
			{
				FBox BoundsCm(ForceInit);
				FVector CentroidCm = FVector::ZeroVector;
				for (const FVector& P : Positions)
				{
					BoundsCm += P;
					CentroidCm += P;
				}
				CentroidCm /= static_cast<double>(Count);

				Sample.bHasBounds = true;
				Sample.BoundsMeters = FBox(BoundsCm.Min * CmToMeters, BoundsCm.Max * CmToMeters);
				Sample.CentroidMeters = CentroidCm * CmToMeters;

				// Compute cylindrical velocity [v_radial, v_axial (Z), v_angular] in m/s around CentroidCm
				if (Velocities.Num() == Count)
				{
					double SumRadial = 0.0;
					double SumAxial = 0.0;
					double SumAngular = 0.0;
					double SumSpeed = 0.0;

					for (int32 i = 0; i < Count; ++i)
					{
						const FVector VelMeters = Velocities[i] * CmToMeters;
						SumSpeed += VelMeters.Size();
						SumAxial += VelMeters.Z;

						const FVector OffsetXY(Positions[i].X - CentroidCm.X, Positions[i].Y - CentroidCm.Y, 0.0);
						const double RadialDist = OffsetXY.Size();
						if (RadialDist > 1.0) // > 1 cm from axis
						{
							const FVector RadialDir = OffsetXY / RadialDist;
							const FVector TangentDir(-RadialDir.Y, RadialDir.X, 0.0);
							SumRadial += FVector::DotProduct(VelMeters, RadialDir);
							SumAngular += FVector::DotProduct(VelMeters, TangentDir);
						}
						else
						{
							// Fallback 3D radial from origin when particle sits near the Z axis
							const FVector Offset3D = Positions[i] - CentroidCm;
							const double Dist3D = Offset3D.Size();
							if (Dist3D > 1.0)
							{
								SumRadial += FVector::DotProduct(VelMeters, Offset3D / Dist3D);
							}
						}
					}

					const double InvN = 1.0 / static_cast<double>(Count);
					Sample.CylindricalVelocity = FVector(SumRadial * InvN, SumAxial * InvN, SumAngular * InvN);
					Sample.MeanSpeed = static_cast<float>(SumSpeed * InvN);
				}
			}

			if (Colors.Num() > 0)
			{
				FLinearColor SumColor = FLinearColor::Black;
				SumColor.A = 0.0f;
				for (const FLinearColor& C : Colors)
				{
					// Tone-compress HDR emissive values gracefully into [0..1] while preserving hue
					const float MaxChan = FMath::Max3(C.R, C.G, C.B);
					const float Scale = MaxChan > 1.0f ? (1.0f / MaxChan) : 1.0f;
					SumColor.R += FMath::Clamp(C.R * Scale, 0.0f, 1.0f);
					SumColor.G += FMath::Clamp(C.G * Scale, 0.0f, 1.0f);
					SumColor.B += FMath::Clamp(C.B * Scale, 0.0f, 1.0f);
					SumColor.A += FMath::Clamp(C.A, 0.0f, 1.0f);
				}
				const float InvC = 1.0f / static_cast<float>(Colors.Num());
				Sample.AvgEmissive = FLinearColor(SumColor.R * InvC, SumColor.G * InvC, SumColor.B * InvC, 1.0f);
				Sample.AvgAlpha = SumColor.A * InvC;
			}
			else if (Count > 0)
			{
				Sample.AvgAlpha = 1.0f;
			}

			// Average particle scale (in meters)
			if (Scales3D.Num() > 0)
			{
				double SumScale = 0.0;
				for (const FVector& S : Scales3D)
				{
					SumScale += S.GetAbsMax();
				}
				Sample.AvgScale = static_cast<float>(SumScale / static_cast<double>(Scales3D.Num()));
			}
			else if (SpriteSizes.Num() > 0)
			{
				double SumSize = 0.0;
				for (const FVector2D& Sz : SpriteSizes)
				{
					SumSize += FMath::Max(FMath::Abs(Sz.X), FMath::Abs(Sz.Y)) * CmToMeters;
				}
				Sample.AvgScale = static_cast<float>(SumSize / static_cast<double>(SpriteSizes.Num()));
			}

			// Capture compact 3D particle subset (up to 512 particles/emitter/frame) for Web Three.js playback
			if (Count > 0)
			{
				constexpr int32 MaxWebParticlesPerFrame = 512;
				const int32 Stride = FMath::Max(1, FMath::DivideAndRoundUp(Count, MaxWebParticlesPerFrame));
				Sample.Particles3D.Reserve(FMath::Min(Count, MaxWebParticlesPerFrame));

				for (int32 i = 0; i < Count; i += Stride)
				{
					FVFXParticleSample3D P3D;
					P3D.PosMeters = FVector3f(Positions[i] * CmToMeters);

					if (Colors.IsValidIndex(i))
					{
						const FLinearColor& C = Colors[i];
						const float MaxChan = FMath::Max3(C.R, C.G, C.B);
						const float NormScale = MaxChan > 1.0f ? (1.0f / MaxChan) : 1.0f;
						const FLinearColor ToneMapped(
							FMath::Clamp(C.R * NormScale, 0.0f, 1.0f),
							FMath::Clamp(C.G * NormScale, 0.0f, 1.0f),
							FMath::Clamp(C.B * NormScale, 0.0f, 1.0f),
							FMath::Clamp(C.A, 0.0f, 1.0f));
						P3D.Color = ToneMapped.ToFColor(true);
					}
					else
					{
						P3D.Color = FColor(200, 230, 255, 220);
					}

					float SizeM = 0.12f;
					if (SpriteSizes.IsValidIndex(i))
					{
						SizeM = static_cast<float>(FMath::Max(FMath::Abs(SpriteSizes[i].X), FMath::Abs(SpriteSizes[i].Y)) * CmToMeters);
					}
					else if (Scales3D.IsValidIndex(i))
					{
						SizeM = static_cast<float>(Scales3D[i].GetAbsMax()) * 0.18f;
					}
					P3D.SizeMeters = FMath::Clamp(SizeM, 0.03f, 2.5f);

					if (MeshOrientations.IsValidIndex(i))
					{
						P3D.Orientation = FQuat4f(MeshOrientations[i]);
					}
					if (Scales3D.IsValidIndex(i))
					{
						P3D.Scale3D = FVector3f(Scales3D[i]);
					}
					if (SpriteRotations.IsValidIndex(i))
					{
						P3D.SpriteRotationDeg = SpriteRotations[i];
					}
					if (SubImageIndices.IsValidIndex(i))
					{
						P3D.SubImageIndex = SubImageIndices[i];
					}
					if (RibbonIDs.IsValidIndex(i))
					{
						P3D.RibbonId = RibbonIDs[i];
					}
					P3D.RibbonLinkOrder = RibbonLinkOrders.IsValidIndex(i) ? RibbonLinkOrders[i] : static_cast<float>(i);
					if (RibbonWidths.IsValidIndex(i))
					{
						P3D.RibbonWidthMeters = FMath::Clamp(FMath::Abs(RibbonWidths[i]) * CmToMeters, 0.01f, 3.0f);
					}
					else
					{
						P3D.RibbonWidthMeters = P3D.SizeMeters;
					}

					Sample.Particles3D.Add(P3D);
				}
			}

			Record.Frames.Add(MoveTemp(Sample));
		}

		Records.Add(MoveTemp(Record));
	}

	return Records;
}

bool FNiagaraTelemetryExtractor::WriteNiagaraKJson(
	const FString& OutputJsonPath,
	const UNiagaraSystem* NiagaraSystem,
	float SimulationDuration,
	int32 FrameCount,
	const FString& RenderedFrameDir,
	const FString& PreviewStripPath,
	const TArray<FVFXExtractedEmitterRecord>& EmitterRecords)
{
	if (!NiagaraSystem)
	{
		return false;
	}

	TSharedRef<FJsonObject> RootObj = MakeShared<FJsonObject>();
	RootObj->SetStringField(TEXT("schemaVersion"), TEXT("2.0-niagara"));
	RootObj->SetStringField(TEXT("assetName"), NiagaraSystem->GetName());
	RootObj->SetStringField(TEXT("assetPath"), NiagaraSystem->GetPathName());
	RootObj->SetStringField(TEXT("coordinateConvention"), TEXT("cylindrical-meters-z-axial"));
	RootObj->SetNumberField(TEXT("simulationDuration"), Round3(SimulationDuration));
	RootObj->SetNumberField(TEXT("captureFrameCount"), FrameCount);
	RootObj->SetNumberField(TEXT("captureFrameRate"), Round3(FrameCount / FMath::Max(0.001f, SimulationDuration)));
	RootObj->SetStringField(TEXT("timestamp"), FDateTime::UtcNow().ToIso8601());
	RootObj->SetStringField(TEXT("renderedFrameDir"), RenderedFrameDir);
	RootObj->SetStringField(TEXT("previewStripPath"), PreviewStripPath);

	FString FingerprintSeed;
	TArray<TSharedPtr<FJsonValue>> ComponentsArr;

	for (const FVFXExtractedEmitterRecord& Rec : EmitterRecords)
	{
		FingerprintSeed += Rec.Summary.EmitterName + TEXT("|") + Rec.Summary.SimTarget + TEXT(";");

		TSharedRef<FJsonObject> CompObj = MakeShared<FJsonObject>();
		CompObj->SetStringField(TEXT("id"), Rec.Summary.EmitterName);
		CompObj->SetStringField(TEXT("type"), TEXT("niagaraEmitter"));
		CompObj->SetStringField(TEXT("simTarget"), Rec.Summary.SimTarget);
		CompObj->SetStringField(TEXT("role"), Rec.Summary.InferredRole);

		TArray<TSharedPtr<FJsonValue>> RendererArr;
		for (const FString& RType : Rec.Summary.RendererTypes)
		{
			RendererArr.Add(MakeShared<FJsonValueString>(RType));
		}
		CompObj->SetArrayField(TEXT("rendererTypes"), RendererArr);

		TSharedRef<FJsonObject> StaticObj = MakeShared<FJsonObject>();
		StaticObj->SetBoolField(TEXT("localSpace"), Rec.Summary.bLocalSpace);
		TSharedRef<FJsonObject> MatFlagsObj = MakeShared<FJsonObject>();
		MatFlagsObj->SetBoolField(TEXT("hasEmissive"), Rec.Summary.bHasEmissive);
		MatFlagsObj->SetStringField(TEXT("blendMode"), Rec.Summary.BlendMode);
		MatFlagsObj->SetBoolField(TEXT("usesDynamicParameter"), Rec.Summary.bUsesDynamicParameter);
		MatFlagsObj->SetBoolField(TEXT("isDistortion"), Rec.Summary.bUsesDistortion);
		if (!Rec.Summary.MeshAssetId.IsEmpty())
		{
			MatFlagsObj->SetStringField(TEXT("meshAssetId"), Rec.Summary.MeshAssetId);
		}
		if (!Rec.Summary.MaterialAssetId.IsEmpty())
		{
			MatFlagsObj->SetStringField(TEXT("materialAssetId"), Rec.Summary.MaterialAssetId);
		}
		if (Rec.Summary.SubImageSize.X > 1.0 || Rec.Summary.SubImageSize.Y > 1.0)
		{
			MatFlagsObj->SetArrayField(TEXT("subImageSize"), {
				MakeShared<FJsonValueNumber>(FMath::RoundToInt(Rec.Summary.SubImageSize.X)),
				MakeShared<FJsonValueNumber>(FMath::RoundToInt(Rec.Summary.SubImageSize.Y))
			});
		}
		StaticObj->SetObjectField(TEXT("materialFlags"), MatFlagsObj);
		CompObj->SetObjectField(TEXT("static"), StaticObj);

		TArray<TSharedPtr<FJsonValue>> FramesArr;
		for (const FVFXExtractedFrameSample& S : Rec.Frames)
		{
			TSharedRef<FJsonObject> FrameObj = MakeShared<FJsonObject>();
			FrameObj->SetNumberField(TEXT("t"), Round3(S.Time));
			FrameObj->SetArrayField(TEXT("centroid"), MakeVec3Array(S.CentroidMeters));

			if (S.bHasBounds)
			{
				TSharedRef<FJsonObject> AabbObj = MakeShared<FJsonObject>();
				AabbObj->SetArrayField(TEXT("min"), MakeVec3Array(S.BoundsMeters.Min));
				AabbObj->SetArrayField(TEXT("max"), MakeVec3Array(S.BoundsMeters.Max));
				FrameObj->SetObjectField(TEXT("aabb"), AabbObj);
			}
			else
			{
				FrameObj->SetField(TEXT("aabb"), MakeShared<FJsonValueNull>());
			}

			TSharedRef<FJsonObject> EmissiveObj = MakeShared<FJsonObject>();
			EmissiveObj->SetNumberField(TEXT("r"), Round3(S.AvgEmissive.R));
			EmissiveObj->SetNumberField(TEXT("g"), Round3(S.AvgEmissive.G));
			EmissiveObj->SetNumberField(TEXT("b"), Round3(S.AvgEmissive.B));
			FrameObj->SetObjectField(TEXT("emissive"), EmissiveObj);

			FrameObj->SetNumberField(TEXT("alpha"), Round3(S.AvgAlpha));
			FrameObj->SetNumberField(TEXT("count"), S.ParticleCount);
			FrameObj->SetArrayField(TEXT("cylindricalVelocity"), MakeVec3Array(S.CylindricalVelocity));
			FrameObj->SetNumberField(TEXT("meanSpeed"), Round3(S.MeanSpeed));
			FrameObj->SetNumberField(TEXT("avgScale"), Round3(S.AvgScale));

			FramesArr.Add(MakeShared<FJsonValueObject>(FrameObj));
		}
		CompObj->SetArrayField(TEXT("frames"), FramesArr);
		ComponentsArr.Add(MakeShared<FJsonValueObject>(CompObj));
	}

	RootObj->SetStringField(TEXT("systemFingerprint"), FMD5::HashAnsiString(*FingerprintSeed).Left(8));
	RootObj->SetArrayField(TEXT("components"), ComponentsArr);

	FString OutputJson;
	const TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&OutputJson);
	if (!FJsonSerializer::Serialize(RootObj, Writer))
	{
		return false;
	}

	IFileManager::Get().MakeDirectory(*FPaths::GetPath(OutputJsonPath), true);
	return FFileHelper::SaveStringToFile(OutputJson, *OutputJsonPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
}

bool FNiagaraTelemetryExtractor::WriteSimCache3DJson(
	const FString& OutputJsonPath,
	const UNiagaraSystem* NiagaraSystem,
	float SimulationDuration,
	int32 FrameCount,
	const TArray<FVFXExtractedEmitterRecord>& EmitterRecords)
{
	if (!NiagaraSystem)
	{
		return false;
	}

	TSharedRef<FJsonObject> RootObj = MakeShared<FJsonObject>();
	RootObj->SetStringField(TEXT("schemaVersion"), TEXT("2.0-sim3d"));
	RootObj->SetStringField(TEXT("assetName"), NiagaraSystem->GetName());
	RootObj->SetStringField(TEXT("assetPath"), NiagaraSystem->GetPathName());
	RootObj->SetStringField(TEXT("coordinateConvention"), TEXT("ue5-z-up-meters"));
	RootObj->SetNumberField(TEXT("simulationDuration"), Round3(SimulationDuration));
	RootObj->SetNumberField(TEXT("frameCount"), FrameCount);
	RootObj->SetNumberField(TEXT("frameRate"), Round3(FrameCount / FMath::Max(0.001f, SimulationDuration)));

	TArray<TSharedPtr<FJsonValue>> EmittersArr;
	for (const FVFXExtractedEmitterRecord& Rec : EmitterRecords)
	{
		TSharedRef<FJsonObject> EmitterObj = MakeShared<FJsonObject>();
		EmitterObj->SetStringField(TEXT("id"), Rec.Summary.EmitterName);
		EmitterObj->SetStringField(TEXT("role"), Rec.Summary.InferredRole);
		EmitterObj->SetStringField(TEXT("simTarget"), Rec.Summary.SimTarget);
		EmitterObj->SetStringField(TEXT("blendMode"), Rec.Summary.BlendMode);
		EmitterObj->SetBoolField(TEXT("hasEmissive"), Rec.Summary.bHasEmissive);
		EmitterObj->SetBoolField(TEXT("isDistortion"), Rec.Summary.bUsesDistortion);
		if (!Rec.Summary.MeshAssetId.IsEmpty())
		{
			EmitterObj->SetStringField(TEXT("meshAssetId"), Rec.Summary.MeshAssetId);
			EmitterObj->SetArrayField(TEXT("meshScale"), MakeVec3Array(Rec.Summary.MeshScale));
		}
		if (!Rec.Summary.MaterialAssetId.IsEmpty())
		{
			EmitterObj->SetStringField(TEXT("materialAssetId"), Rec.Summary.MaterialAssetId);
		}
		if (Rec.Summary.SubImageSize.X > 1.0 || Rec.Summary.SubImageSize.Y > 1.0)
		{
			EmitterObj->SetArrayField(TEXT("subImageSize"), {
				MakeShared<FJsonValueNumber>(FMath::RoundToInt(Rec.Summary.SubImageSize.X)),
				MakeShared<FJsonValueNumber>(FMath::RoundToInt(Rec.Summary.SubImageSize.Y))
			});
		}
		if (Rec.Summary.RendererTypes.Contains(TEXT("Light")))
		{
			EmitterObj->SetNumberField(TEXT("lightRadiusScale"), Round3(Rec.Summary.LightRadiusScale));
		}

		TArray<TSharedPtr<FJsonValue>> RendererArr;
		for (const FString& RType : Rec.Summary.RendererTypes)
		{
			RendererArr.Add(MakeShared<FJsonValueString>(RType));
		}
		EmitterObj->SetArrayField(TEXT("rendererTypes"), RendererArr);

		const bool bHasMesh = !Rec.Summary.MeshAssetId.IsEmpty() || Rec.Summary.RendererTypes.Contains(TEXT("Mesh"));
		const bool bHasRibbon = Rec.Summary.RendererTypes.Contains(TEXT("Ribbon"));
		const bool bHasSubUV = Rec.Summary.SubImageSize.X > 1.0 || Rec.Summary.SubImageSize.Y > 1.0;

		TArray<TSharedPtr<FJsonValue>> FramesArr;
		for (const FVFXExtractedFrameSample& S : Rec.Frames)
		{
			TSharedRef<FJsonObject> FrameObj = MakeShared<FJsonObject>();
			FrameObj->SetNumberField(TEXT("t"), Round3(S.Time));
			FrameObj->SetNumberField(TEXT("count"), S.ParticleCount);

			// Packed flat array per frame: [x, y, z, r, g, b, a, size, ...]
			TArray<TSharedPtr<FJsonValue>> PackedParticles;
			PackedParticles.Reserve(S.Particles3D.Num() * 8);

			TArray<TSharedPtr<FJsonValue>> Orientations;
			TArray<TSharedPtr<FJsonValue>> Scales3D;
			TArray<TSharedPtr<FJsonValue>> Rotations;
			TArray<TSharedPtr<FJsonValue>> SubImages;
			TArray<TSharedPtr<FJsonValue>> RibbonOrder;
			bool bAnyRotation = false;

			if (bHasMesh)
			{
				Orientations.Reserve(S.Particles3D.Num() * 4);
				Scales3D.Reserve(S.Particles3D.Num() * 3);
			}
			if (bHasSubUV)
			{
				SubImages.Reserve(S.Particles3D.Num());
			}
			if (bHasRibbon)
			{
				RibbonOrder.Reserve(S.Particles3D.Num() * 3);
			}

			for (const FVFXParticleSample3D& P : S.Particles3D)
			{
				PackedParticles.Add(MakeShared<FJsonValueNumber>(Round3(P.PosMeters.X)));
				PackedParticles.Add(MakeShared<FJsonValueNumber>(Round3(P.PosMeters.Y)));
				PackedParticles.Add(MakeShared<FJsonValueNumber>(Round3(P.PosMeters.Z)));
				PackedParticles.Add(MakeShared<FJsonValueNumber>(P.Color.R));
				PackedParticles.Add(MakeShared<FJsonValueNumber>(P.Color.G));
				PackedParticles.Add(MakeShared<FJsonValueNumber>(P.Color.B));
				PackedParticles.Add(MakeShared<FJsonValueNumber>(P.Color.A));
				PackedParticles.Add(MakeShared<FJsonValueNumber>(Round3(P.SizeMeters)));

				if (bHasMesh)
				{
					Orientations.Add(MakeShared<FJsonValueNumber>(Round3(P.Orientation.X)));
					Orientations.Add(MakeShared<FJsonValueNumber>(Round3(P.Orientation.Y)));
					Orientations.Add(MakeShared<FJsonValueNumber>(Round3(P.Orientation.Z)));
					Orientations.Add(MakeShared<FJsonValueNumber>(Round3(P.Orientation.W)));
					Scales3D.Add(MakeShared<FJsonValueNumber>(Round3(P.Scale3D.X)));
					Scales3D.Add(MakeShared<FJsonValueNumber>(Round3(P.Scale3D.Y)));
					Scales3D.Add(MakeShared<FJsonValueNumber>(Round3(P.Scale3D.Z)));
				}
				if (!FMath::IsNearlyZero(P.SpriteRotationDeg, 0.1f))
				{
					bAnyRotation = true;
				}
				Rotations.Add(MakeShared<FJsonValueNumber>(FMath::RoundToDouble(P.SpriteRotationDeg * 10.0) / 10.0));
				if (bHasSubUV)
				{
					SubImages.Add(MakeShared<FJsonValueNumber>(Round3(P.SubImageIndex)));
				}
				if (bHasRibbon)
				{
					RibbonOrder.Add(MakeShared<FJsonValueNumber>(P.RibbonId));
					RibbonOrder.Add(MakeShared<FJsonValueNumber>(Round3(P.RibbonLinkOrder)));
					RibbonOrder.Add(MakeShared<FJsonValueNumber>(Round3(P.RibbonWidthMeters)));
				}
			}
			FrameObj->SetArrayField(TEXT("particles"), PackedParticles);
			if (bHasMesh && Orientations.Num() > 0)
			{
				FrameObj->SetArrayField(TEXT("orientations"), Orientations);
				FrameObj->SetArrayField(TEXT("scales3d"), Scales3D);
			}
			if (bAnyRotation && Rotations.Num() > 0)
			{
				FrameObj->SetArrayField(TEXT("rotations"), Rotations);
			}
			if (bHasSubUV && SubImages.Num() > 0)
			{
				FrameObj->SetArrayField(TEXT("subImages"), SubImages);
			}
			if (bHasRibbon && RibbonOrder.Num() > 0)
			{
				FrameObj->SetArrayField(TEXT("ribbonOrder"), RibbonOrder);
			}
			FramesArr.Add(MakeShared<FJsonValueObject>(FrameObj));
		}

		EmitterObj->SetArrayField(TEXT("frames"), FramesArr);
		EmittersArr.Add(MakeShared<FJsonValueObject>(EmitterObj));
	}

	RootObj->SetArrayField(TEXT("emitters"), EmittersArr);

	FString OutputJson;
	const TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> Writer =
		TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&OutputJson);
	if (!FJsonSerializer::Serialize(RootObj, Writer))
	{
		return false;
	}

	IFileManager::Get().MakeDirectory(*FPaths::GetPath(OutputJsonPath), true);
	return FFileHelper::SaveStringToFile(OutputJson, *OutputJsonPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
}
