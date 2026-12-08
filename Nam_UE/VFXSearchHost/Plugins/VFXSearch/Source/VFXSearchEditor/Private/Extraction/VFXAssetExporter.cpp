#include "Extraction/VFXAssetExporter.h"

#include "Engine/StaticMesh.h"
#include "Engine/Texture.h"
#include "Engine/Texture2D.h"
#include "StaticMeshResources.h"
#include "Materials/Material.h"
#include "Materials/MaterialInterface.h"
#include "ImageUtils.h"
#include "ImageCore.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/SecureHash.h"
#include "HAL/FileManager.h"

namespace
{
	FString GVFXAssetOutputRoot;
	TSet<FString> GVFXExportedMeshes;
	TSet<FString> GVFXExportedMaterials;

	constexpr int32 MaxWebTriangles = 4000;
	constexpr int32 HardMaxWebTriangles = 20000;
	constexpr int32 MaxTextureDim = 512;

	double R4(double V) { return FMath::RoundToDouble(V * 10000.0) / 10000.0; }

	FString BlendModeName(EBlendMode Mode)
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

	bool WriteJson(const TSharedRef<FJsonObject>& Obj, const FString& Path)
	{
		FString Out;
		const TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> Writer =
			TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Out);
		if (!FJsonSerializer::Serialize(Obj, Writer))
		{
			return false;
		}
		IFileManager::Get().MakeDirectory(*FPaths::GetPath(Path), true);
		return FFileHelper::SaveStringToFile(Out, *Path, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	}

	int32 ScoreTextureName(const FString& TexLower, const FString& ParamLower)
	{
		if (TexLower.Contains(TEXT("normal")) || TexLower.Contains(TEXT("_n.")) || TexLower.EndsWith(TEXT("_n")) ||
			TexLower.Contains(TEXT("noise")) || TexLower.Contains(TEXT("hermite")) || TexLower.Contains(TEXT("perlin")) ||
			TexLower.Contains(TEXT("simplex")) || TexLower.Contains(TEXT("voronoi")) || TexLower.Contains(TEXT("gradient")) ||
			TexLower.Contains(TEXT("ramp")) || TexLower.Contains(TEXT("lut")) || TexLower.Contains(TEXT("caustic")) ||
			TexLower.Contains(TEXT("distort")) || ParamLower.Contains(TEXT("noise")) || ParamLower.Contains(TEXT("distort")))
		{
			return -100;
		}
		const FString Combined = ParamLower + TEXT(" ") + TexLower;
		int32 Score = 0;
		static const TCHAR* Good[] = { TEXT("flipbook"), TEXT("subuv"), TEXT("sprite"), TEXT("base"), TEXT("diffuse"),
			TEXT("albedo"), TEXT("main"), TEXT("shape"), TEXT("mask"), TEXT("alpha"), TEXT("particle"),
			TEXT("star"), TEXT("splat"), TEXT("flare"), TEXT("smoke"), TEXT("fire"), TEXT("spark"), TEXT("tex") };
		for (const TCHAR* K : Good)
		{
			if (Combined.Contains(K)) { Score += 10; }
		}
		if (ParamLower.Contains(TEXT("erosion")) || ParamLower.Contains(TEXT("dissolve")))
		{
			Score -= 4;
		}
		return Score;
	}

	UTexture2D* PickRepresentativeTexture(UMaterialInterface* Material, FString& OutParamName)
	{
		UTexture2D* Best = nullptr;
		int32 BestScore = TNumericLimits<int32>::Lowest();

		auto Consider = [&](UTexture* Tex, const FString& ParamName)
		{
			UTexture2D* Tex2D = Cast<UTexture2D>(Tex);
			if (!Tex2D || Tex2D->CompressionSettings == TC_Normalmap)
			{
				return;
			}
			int32 Score = ScoreTextureName(Tex2D->GetName().ToLower(), ParamName.ToLower());
			if (Score <= -100)
			{
				return;
			}
			const int32 Dim = FMath::Max(Tex2D->Source.GetSizeX(), Tex2D->Source.GetSizeY());
			Score += FMath::Clamp(FMath::FloorLog2(FMath::Max(1, Dim)), 0, 12);
			if (Score > BestScore)
			{
				BestScore = Score;
				Best = Tex2D;
				OutParamName = ParamName;
			}
		};

		TArray<FMaterialParameterInfo> Infos;
		TArray<FGuid> Ids;
		Material->GetAllTextureParameterInfo(Infos, Ids);
		for (const FMaterialParameterInfo& Info : Infos)
		{
			UTexture* Tex = nullptr;
			if (Material->GetTextureParameterValue(FHashedMaterialParameterInfo(Info), Tex) && Tex)
			{
				Consider(Tex, Info.Name.ToString());
			}
		}

		if (!Best)
		{
			TArray<UTexture*> Used;
			Material->GetUsedTextures(Used);
			for (UTexture* Tex : Used)
			{
				Consider(Tex, TEXT(""));
			}
		}
		return Best;
	}
}

void FVFXAssetExporter::SetOutputRoot(const FString& InRoot)
{
	GVFXAssetOutputRoot = InRoot;
}

const FString& FVFXAssetExporter::GetOutputRoot()
{
	return GVFXAssetOutputRoot;
}

FString FVFXAssetExporter::MakeAssetId(const UObject* Obj)
{
	if (!Obj)
	{
		return FString();
	}
	return FMD5::HashAnsiString(*Obj->GetPathName()).Left(12);
}

bool FVFXAssetExporter::IsDistortionMaterial(const UMaterialInterface* Material)
{
	if (!Material)
	{
		return false;
	}
	const UMaterial* Base = Material->GetMaterial_Concurrent();
	if (!Base)
	{
		return false;
	}
	const EBlendMode Blend = Material->GetBlendMode();
	const bool bTranslucent = Blend == BLEND_Translucent || Blend == BLEND_Additive || Blend == BLEND_AlphaComposite;
	return bTranslucent && Base->IsPropertyConnected(MP_Refraction);
}

FString FVFXAssetExporter::ExportStaticMesh(UStaticMesh* Mesh)
{
	if (!Mesh)
	{
		return FString();
	}
	const FString Id = MakeAssetId(Mesh);
	if (GVFXAssetOutputRoot.IsEmpty() || GVFXExportedMeshes.Contains(Id))
	{
		return Id;
	}
	const FString OutPath = FPaths::Combine(GVFXAssetOutputRoot, TEXT("Meshes"), Id + TEXT(".mesh.json"));
	if (FPaths::FileExists(OutPath))
	{
		GVFXExportedMeshes.Add(Id);
		return Id;
	}

	const FStaticMeshRenderData* RenderData = Mesh->GetRenderData();
	if (!RenderData || RenderData->LODResources.Num() == 0)
	{
		return FString();
	}

	int32 LodIndex = 0;
	for (int32 Idx = 0; Idx < RenderData->LODResources.Num(); ++Idx)
	{
		LodIndex = Idx;
		if (RenderData->LODResources[Idx].GetNumTriangles() <= MaxWebTriangles)
		{
			break;
		}
	}

	const FStaticMeshLODResources& Lod = RenderData->LODResources[LodIndex];
	const FPositionVertexBuffer& PosVB = Lod.VertexBuffers.PositionVertexBuffer;
	const FStaticMeshVertexBuffer& SmVB = Lod.VertexBuffers.StaticMeshVertexBuffer;
	const int32 NumVerts = static_cast<int32>(PosVB.GetNumVertices());
	if (NumVerts == 0 || PosVB.GetVertexData() == nullptr || Lod.GetNumTriangles() > HardMaxWebTriangles)
	{
		UE_LOG(LogTemp, Warning, TEXT("[VFXSearch] Mesh export skipped for %s (verts=%d tris=%d cpu=%d)"),
			*Mesh->GetName(), NumVerts, Lod.GetNumTriangles(), PosVB.GetVertexData() ? 1 : 0);
		return FString();
	}

	TArray<uint32> Indices;
	Lod.IndexBuffer.GetCopy(Indices);
	if (Indices.Num() < 3)
	{
		return FString();
	}

	const bool bHasTangents = SmVB.GetNumVertices() == static_cast<uint32>(NumVerts) && SmVB.GetTangentData() != nullptr;
	const bool bHasUV = bHasTangents && SmVB.GetNumTexCoords() > 0 && SmVB.GetTexCoordData() != nullptr;

	TArray<TSharedPtr<FJsonValue>> Positions;
	TArray<TSharedPtr<FJsonValue>> Normals;
	TArray<TSharedPtr<FJsonValue>> UVs;
	Positions.Reserve(NumVerts * 3);
	FBox Bounds(ForceInit);
	for (int32 V = 0; V < NumVerts; ++V)
	{
		const FVector3f P = PosVB.VertexPosition(V) * 0.01f;
		Bounds += FVector(P);
		Positions.Add(MakeShared<FJsonValueNumber>(R4(P.X)));
		Positions.Add(MakeShared<FJsonValueNumber>(R4(P.Y)));
		Positions.Add(MakeShared<FJsonValueNumber>(R4(P.Z)));
		if (bHasTangents)
		{
			const FVector4f N = SmVB.VertexTangentZ(V);
			Normals.Add(MakeShared<FJsonValueNumber>(FMath::RoundToDouble(N.X * 1000.0) / 1000.0));
			Normals.Add(MakeShared<FJsonValueNumber>(FMath::RoundToDouble(N.Y * 1000.0) / 1000.0));
			Normals.Add(MakeShared<FJsonValueNumber>(FMath::RoundToDouble(N.Z * 1000.0) / 1000.0));
		}
		if (bHasUV)
		{
			const FVector2f UV = SmVB.GetVertexUV(V, 0);
			UVs.Add(MakeShared<FJsonValueNumber>(R4(UV.X)));
			UVs.Add(MakeShared<FJsonValueNumber>(R4(UV.Y)));
		}
	}

	TArray<TSharedPtr<FJsonValue>> IndexArr;
	IndexArr.Reserve(Indices.Num());
	for (uint32 I : Indices)
	{
		IndexArr.Add(MakeShared<FJsonValueNumber>(static_cast<double>(I)));
	}

	TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
	Root->SetStringField(TEXT("schemaVersion"), TEXT("1.0-mesh"));
	Root->SetStringField(TEXT("id"), Id);
	Root->SetStringField(TEXT("assetPath"), Mesh->GetPathName());
	Root->SetStringField(TEXT("coordinateConvention"), TEXT("ue5-z-up-meters"));
	Root->SetNumberField(TEXT("lod"), LodIndex);
	Root->SetNumberField(TEXT("vertexCount"), NumVerts);
	Root->SetNumberField(TEXT("triangleCount"), Indices.Num() / 3);
	Root->SetArrayField(TEXT("positions"), Positions);
	Root->SetArrayField(TEXT("normals"), Normals);
	Root->SetArrayField(TEXT("uvs"), UVs);
	Root->SetArrayField(TEXT("indices"), IndexArr);
	Root->SetArrayField(TEXT("boundsMin"), { MakeShared<FJsonValueNumber>(R4(Bounds.Min.X)), MakeShared<FJsonValueNumber>(R4(Bounds.Min.Y)), MakeShared<FJsonValueNumber>(R4(Bounds.Min.Z)) });
	Root->SetArrayField(TEXT("boundsMax"), { MakeShared<FJsonValueNumber>(R4(Bounds.Max.X)), MakeShared<FJsonValueNumber>(R4(Bounds.Max.Y)), MakeShared<FJsonValueNumber>(R4(Bounds.Max.Z)) });

	if (!WriteJson(Root, OutPath))
	{
		return FString();
	}
	GVFXExportedMeshes.Add(Id);
	return Id;
}

FString FVFXAssetExporter::ExportMaterial(UMaterialInterface* Material)
{
	if (!Material)
	{
		return FString();
	}
	const FString Id = MakeAssetId(Material);
	if (GVFXAssetOutputRoot.IsEmpty() || GVFXExportedMaterials.Contains(Id))
	{
		return Id;
	}
	const FString MatDir = FPaths::Combine(GVFXAssetOutputRoot, TEXT("Materials"));
	const FString JsonPath = FPaths::Combine(MatDir, Id + TEXT(".mat.json"));
	// Always allow re-exporting materials cleanly during -UpgradeV2 / texture filter improvements
	TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
	Root->SetStringField(TEXT("schemaVersion"), TEXT("1.0-mat"));
	Root->SetStringField(TEXT("id"), Id);
	Root->SetStringField(TEXT("assetPath"), Material->GetPathName());
	Root->SetStringField(TEXT("blendMode"), BlendModeName(Material->GetBlendMode()));
	Root->SetBoolField(TEXT("twoSided"), Material->IsTwoSided());
	Root->SetBoolField(TEXT("isDistortion"), IsDistortionMaterial(Material));

	// Tint & emissive scale from well-known parameter names
	FLinearColor Tint = FLinearColor::White;
	float EmissiveScale = 1.0f;
	{
		TArray<FMaterialParameterInfo> Infos;
		TArray<FGuid> Ids;
		Material->GetAllVectorParameterInfo(Infos, Ids);
		for (const FMaterialParameterInfo& Info : Infos)
		{
			const FString Lower = Info.Name.ToString().ToLower();
			if (Lower.Contains(TEXT("color")) || Lower.Contains(TEXT("tint")) || Lower.Contains(TEXT("emissive")))
			{
				FLinearColor Value;
				if (Material->GetVectorParameterValue(FHashedMaterialParameterInfo(Info), Value))
				{
					const float MaxC = FMath::Max3(Value.R, Value.G, Value.B);
					if (MaxC > 1.0f)
					{
						EmissiveScale = FMath::Max(EmissiveScale, FMath::Min(MaxC, 50.0f));
						Value = Value / MaxC;
					}
					if (MaxC > 0.02f && (!FMath::IsNearlyEqual(Value.R, 1.0f, 0.02f) || !FMath::IsNearlyEqual(Value.G, 1.0f, 0.02f) || !FMath::IsNearlyEqual(Value.B, 1.0f, 0.02f)))
					{
						Tint = FLinearColor(Value.R, Value.G, Value.B, 1.0f);
						break;
					}
				}
			}
		}

		Infos.Reset();
		Ids.Reset();
		Material->GetAllScalarParameterInfo(Infos, Ids);
		for (const FMaterialParameterInfo& Info : Infos)
		{
			const FString Lower = Info.Name.ToString().ToLower();
			if (Lower.Contains(TEXT("emissive")) || Lower.Contains(TEXT("intensity")) || Lower.Contains(TEXT("glow")) || Lower.Contains(TEXT("brightness")))
			{
				float Value = 0.0f;
				if (Material->GetScalarParameterValue(FHashedMaterialParameterInfo(Info), Value) && Value > 0.0f)
				{
					EmissiveScale = FMath::Max(EmissiveScale, FMath::Min(Value, 50.0f));
				}
			}
		}
	}
	Root->SetArrayField(TEXT("tint"), { MakeShared<FJsonValueNumber>(R4(Tint.R)), MakeShared<FJsonValueNumber>(R4(Tint.G)), MakeShared<FJsonValueNumber>(R4(Tint.B)) });
	Root->SetNumberField(TEXT("emissiveScale"), R4(EmissiveScale));

	// Representative texture -> PNG (<= 512px)
	FString ParamName;
	UTexture2D* Tex = PickRepresentativeTexture(Material, ParamName);
	bool bWroteTexture = false;
	bool bAlphaFromLuma = true;
	if (Tex)
	{
		FImage Source;
		if (FImageUtils::GetTexture2DSourceImage(Tex, Source) && Source.SizeX > 0 && Source.SizeY > 0)
		{
			const int32 MaxDim = FMath::Max(Source.SizeX, Source.SizeY);
			const float Scale = MaxDim > MaxTextureDim ? static_cast<float>(MaxTextureDim) / MaxDim : 1.0f;
			const int32 W = FMath::Max(1, FMath::RoundToInt(Source.SizeX * Scale));
			const int32 H = FMath::Max(1, FMath::RoundToInt(Source.SizeY * Scale));

			FImage Dest;
			FImageCore::ResizeImageAllocDest(Source, Dest, W, H, ERawImageFormat::BGRA8, EGammaSpace::sRGB);

			const TArrayView64<FColor> Pixels = Dest.AsBGRA8();
			for (const FColor& C : Pixels)
			{
				if (C.A < 250)
				{
					bAlphaFromLuma = false;
					break;
				}
			}

			const FString PngPath = FPaths::Combine(MatDir, Id + TEXT(".png"));
			IFileManager::Get().MakeDirectory(*MatDir, true);
			bWroteTexture = FImageUtils::SaveImageByExtension(*PngPath, Dest);
			if (bWroteTexture)
			{
				Root->SetStringField(TEXT("texture"), FString::Printf(TEXT("Materials/%s.png"), *Id));
				Root->SetStringField(TEXT("textureAsset"), Tex->GetPathName());
				Root->SetStringField(TEXT("textureParam"), ParamName);
				Root->SetNumberField(TEXT("textureWidth"), W);
				Root->SetNumberField(TEXT("textureHeight"), H);
			}
		}
	}
	if (!bWroteTexture)
	{
		Root->SetField(TEXT("texture"), MakeShared<FJsonValueNull>());
	}
	Root->SetBoolField(TEXT("alphaFromLuma"), bAlphaFromLuma);

	if (!WriteJson(Root, JsonPath))
	{
		return FString();
	}
	GVFXExportedMaterials.Add(Id);
	return Id;
}
