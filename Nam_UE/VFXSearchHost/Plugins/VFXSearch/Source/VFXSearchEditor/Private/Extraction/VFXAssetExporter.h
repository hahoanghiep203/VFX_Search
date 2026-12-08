#pragma once

#include "CoreMinimal.h"

class UObject;
class UStaticMesh;
class UMaterialInterface;

/**
 * Exports shared, hash-deduplicated render assets for the Web 3D viewer:
 *  - Meshes/<id>.mesh.json   : LOD (<= ~4k tris) positions/normals/uvs/indices in meters (UE Z-up)
 *  - Materials/<id>.mat.json : blend mode, tint, distortion flag + Materials/<id>.png representative texture
 * Assets are written once per unique UObject path across the whole batch.
 */
class FVFXAssetExporter
{
public:
	/** Set the VFXData root (e.g. G:\VFX_Search_UE5_Data). Empty disables writing (ids are still computed). */
	static void SetOutputRoot(const FString& InRoot);
	static const FString& GetOutputRoot();

	/** Deterministic 12-char id derived from the object's full path name. */
	static FString MakeAssetId(const UObject* Obj);

	/** Export LOD geometry of a static mesh. Returns asset id or empty on failure. */
	static FString ExportStaticMesh(UStaticMesh* Mesh);

	/** Export material metadata + representative texture. Returns asset id or empty on failure. */
	static FString ExportMaterial(UMaterialInterface* Material);

	/** True when the base material drives Refraction (distortion / heat-haze style). */
	static bool IsDistortionMaterial(const UMaterialInterface* Material);
};
