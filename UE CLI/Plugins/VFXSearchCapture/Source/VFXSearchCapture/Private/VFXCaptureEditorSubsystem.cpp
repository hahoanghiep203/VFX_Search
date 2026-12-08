#include "VFXCaptureEditorSubsystem.h"

#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetRegistry/AssetRegistryState.h"
#include "Editor.h"
#include "CanvasTypes.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PrimitiveComponent.h"
#include "EngineModule.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "ImageUtils.h"
#include "ImageCore.h"
#include "SceneView.h"
#include "SceneManagement.h"
#include "LegacyScreenPercentageDriver.h"
#include "RendererInterface.h"
#include "Misc/Guid.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "JsonObjectConverter.h"
#include "Misc/App.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Materials/MaterialInterface.h"
#include "NiagaraActor.h"
#include "NiagaraComponent.h"
#include "NiagaraEmitter.h"
#include "NiagaraEmitterHandle.h"
#include "NiagaraRendererProperties.h"
#include "NiagaraEmitterInstance.h"
#include "NiagaraSystemInstanceController.h"
#include "NiagaraSystem.h"
#include "NiagaraTypes.h"
#include "Particles/ParticleSystem.h"
#include "Particles/ParticleSystemComponent.h"
#include "Particles/Emitter.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

namespace VFXCapture
{
    static const FLinearColor SkyBackground(0.018f, 0.018f, 0.018f);
    static TAutoConsoleVariable<int32> BackgroundStudy(TEXT("vfxcapture.BackgroundStudy"), 0,
        TEXT("Write three alternate front-view backgrounds for comparison. Off by default."));
    static constexpr TCHAR FloorMaterialPath[] = TEXT("/Game/VFXCapture/Materials/M_ContinuousGround_50.M_ContinuousGround_50");

    static bool AddCaptureFloor(FPreviewScene& Scene)
    {
        UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
        UMaterialInterface* Material = LoadObject<UMaterialInterface>(nullptr, FloorMaterialPath);
        if (!Mesh || !Material)
        {
            return false;
        }
        // One 4 km plane; the checker uses world units, independent of mesh scale.
        const FVector Scale(4000.0, 4000.0, 1.0);
            UStaticMeshComponent* Floor = NewObject<UStaticMeshComponent>(GetTransientPackage());
            Floor->SetStaticMesh(Mesh);
            Floor->SetMaterial(0, Material);
            Floor->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Floor->SetCastShadow(false);
            Floor->SetTranslucentSortPriority(-100);
            const FVector Position(0.0, 0.0, -1.0);
            Scene.AddComponent(Floor, FTransform(FQuat::Identity, Position, Scale));
        return true;
    }

    static FString ClassName(const FAssetData& Asset) { return Asset.AssetClassPath.GetAssetName().ToString(); }

    static FString SourcePack(const FString& PackageName)
    {
        TArray<FString> Parts;
        PackageName.ParseIntoArray(Parts, TEXT("/"), true);
        return Parts.Num() > 1 ? Parts[1] : FString();
    }

    static FString SafeFilename(FString Value)
    {
        const FString Invalid = TEXT("<>:\"/\\|?*");
        for (const TCHAR Char : Invalid) { Value.ReplaceCharInline(Char, TEXT('_')); }
        return Value;
    }
}

TArray<FVFXCaptureAsset> UVFXCaptureEditorSubsystem::ScanVFXAssets(const FString& RootPath)
{
    TArray<FVFXCaptureAsset> Result;
    FAssetRegistryModule& Module = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry"));
    IAssetRegistry& Registry = Module.Get();
    Registry.WaitForCompletion();

    FARFilter Filter;
    TArray<FAssetData> PackageAssets;
    Registry.GetAssetsByPackageName(*RootPath, PackageAssets);
    if (PackageAssets.IsEmpty()) { Filter.PackagePaths.Add(*RootPath); }
    else { Filter.PackageNames.Add(*RootPath); }
    Filter.bRecursivePaths = true;
    Filter.ClassPaths = {
        UNiagaraSystem::StaticClass()->GetClassPathName(),
        UNiagaraEmitter::StaticClass()->GetClassPathName(),
        UParticleSystem::StaticClass()->GetClassPathName()
    };
    Filter.bRecursiveClasses = true;

    TArray<FAssetData> Assets;
    Registry.GetAssets(Filter, Assets);
    Assets.Sort([](const FAssetData& A, const FAssetData& B) { return A.PackageName.LexicalLess(B.PackageName); });

    for (const FAssetData& Data : Assets)
    {
        FVFXCaptureAsset Item;
        Item.Name = Data.AssetName.ToString();
        Item.AssetPath = Data.GetObjectPathString();
        Item.PackageName = Data.PackageName.ToString();
        Item.AssetType = VFXCapture::ClassName(Data);
        Item.SourcePack = VFXCapture::SourcePack(Item.PackageName);
        Item.bPlaceable = Item.AssetType == TEXT("NiagaraSystem") || Item.AssetType == TEXT("ParticleSystem");

        TArray<FName> Dependencies;
        Registry.GetDependencies(Data.PackageName, Dependencies, UE::AssetRegistry::EDependencyCategory::Package,
            UE::AssetRegistry::EDependencyQuery::NoRequirements);
        for (const FName Dependency : Dependencies) { Item.Dependencies.Add(Dependency.ToString()); }
        Item.Dependencies.Sort();

        if (UNiagaraSystem* System = Cast<UNiagaraSystem>(Data.GetAsset()))
        {
            for (const FNiagaraEmitterHandle& Handle : System->GetEmitterHandles())
            {
                ++Item.EmitterCount;
                Item.EmitterNames.Add(FString::Printf(TEXT("%s|enabled=%s|mode=%s|needs_compile=%s"),
                    *Handle.GetName().ToString(), Handle.GetIsEnabled() ? TEXT("true") : TEXT("false"),
                    Handle.GetEmitterMode() == ENiagaraEmitterMode::Stateless ? TEXT("stateless") : TEXT("standard"),
                    Handle.NeedsRecompile() ? TEXT("true") : TEXT("false")));
                TSharedRef<FJsonObject> Emitter = MakeShared<FJsonObject>();
                Emitter->SetStringField(TEXT("name"), Handle.GetName().ToString());
                Emitter->SetBoolField(TEXT("enabled"), Handle.GetIsEnabled());
                Emitter->SetBoolField(TEXT("needs_compile"), Handle.NeedsRecompile());
                Emitter->SetBoolField(TEXT("stateless"), Handle.GetEmitterMode() == ENiagaraEmitterMode::Stateless);
                if (const FVersionedNiagaraEmitterData* EmitterData = Handle.GetEmitterData())
                {
                    Emitter->SetStringField(TEXT("simulation_target"), EmitterData->SimTarget == ENiagaraSimTarget::GPUComputeSim ? TEXT("GPU") : TEXT("CPU"));
                }
                TArray<TSharedPtr<FJsonValue>> Renderers;
                Handle.ForEachEnabledRendererWithIndex([&Renderers](const UNiagaraRendererProperties* Renderer, int32)
                {
                    Renderers.Add(MakeShared<FJsonValueString>(Renderer->GetClass()->GetName()));
                });
                Emitter->SetArrayField(TEXT("renderer_types"), Renderers);
                Item.EmitterDetails.Add(MakeShared<FJsonValueObject>(Emitter));
            }
            TArray<FNiagaraVariable> Parameters;
            System->GetExposedParameters().GetUserParameters(Parameters);
            for (const FNiagaraVariable& Parameter : Parameters)
            {
                Item.UserParameters.Add(Parameter.GetName().ToString() + TEXT("|") + Parameter.GetType().GetName());
            }
        }
        Result.Add(MoveTemp(Item));
    }
    return Result;
}

namespace
{
    struct FReviewView
    {
        const TCHAR* Name;
        double Azimuth;
        double Elevation;
        double Coverage;
    };

    constexpr FReviewView ReviewViews[] = {
        {TEXT("Front"),   0,  14, 0.82},
        {TEXT("Close"),   0,  14, 0.93},
        {TEXT("Far"),     0,  14, 0.68},
        {TEXT("Left"),   90,  14, 0.82},
        {TEXT("Right"), -90,  14, 0.82},
        {TEXT("High"),    0,  55, 0.82},
        {TEXT("Low"),     0, -15, 0.82},
        {TEXT("Rear"),  180,  14, 0.82},
    };

    struct FVisibleFrame
    {
        FVector2D Center = FVector2D::ZeroVector;
        double Span = 0.0;
    };

    FVisibleFrame FindVisibleFrame(const FImage& Effect, const FImage& Background)
    {
        if (Effect.Format != ERawImageFormat::BGRA8 || Background.Format != Effect.Format
            || Background.SizeX != Effect.SizeX || Background.SizeY != Effect.SizeY)
        {
            return {};
        }
        const auto Pixels = Effect.AsBGRA8();
        const auto Empty = Background.AsBGRA8();
        const int32 Width = Effect.SizeX;
        const int32 Height = Effect.SizeY;
        FIntPoint Min(Width, Height), Max(-1, -1);
        int32 VisiblePixels = 0;
        for (int32 Y = 0; Y < Height; ++Y)
        {
            for (int32 X = 0; X < Width; ++X)
            {
                const FColor& A = Pixels[int64(Y) * Width + X];
                const FColor& B = Empty[int64(Y) * Width + X];
                const int32 Delta = FMath::Abs(int32(A.R) - B.R) + FMath::Abs(int32(A.G) - B.G)
                    + FMath::Abs(int32(A.B) - B.B);
                if (Delta < 12) { continue; }
                Min = FIntPoint(FMath::Min(Min.X, X), FMath::Min(Min.Y, Y));
                Max = FIntPoint(FMath::Max(Max.X, X), FMath::Max(Max.Y, Y));
                ++VisiblePixels;
            }
        }
        if (VisiblePixels < 8) { return {}; }
        // A full-screen or already clipped effect should not be pushed closer.
        if (Min.X < 2 || Min.Y < 2 || Max.X >= Width - 2 || Max.Y >= Height - 2)
        {
            return {FVector2D::ZeroVector, 1.0};
        }
        return {
            FVector2D(double(Min.X + Max.X + 1) / Width - 1.0, 1.0 - double(Min.Y + Max.Y + 1) / Height),
            FMath::Max(double(Max.X - Min.X + 5) / Width, double(Max.Y - Min.Y + 5) / Height)
        };
    }
}

bool UVFXCaptureEditorSubsystem::WriteManifest(const FString& OutputDirectory, const TArray<FVFXCaptureAsset>& Assets, const TMap<FString, FString>& ImagePaths) const
{
    TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
    Root->SetStringField(TEXT("schema_version"), TEXT("1.0"));
    Root->SetStringField(TEXT("engine"), TEXT("unreal"));
    Root->SetStringField(TEXT("engine_version"), FEngineVersion::Current().ToString());
    Root->SetStringField(TEXT("generated_at"), FDateTime::UtcNow().ToIso8601());
    if (Progress.bRunning)
    {
        Root->SetStringField(TEXT("capture_background"), TEXT("charcoal_sky_charcoal_checkerboard_floor"));
        Root->SetNumberField(TEXT("floor_opacity"), 0.5);
        Root->SetStringField(TEXT("camera_mode"), bUseReviewViews ? TEXT("adaptive_review") : TEXT("stationary"));
        if (bUseReviewViews)
        {
            Root->SetStringField(TEXT("review_framing"), TEXT("visible_effect_adaptive_projection"));
            TArray<TSharedPtr<FJsonValue>> CameraViews;
            for (const FReviewView& Preset : ReviewViews)
            {
                auto View = MakeShared<FJsonObject>();
                View->SetStringField(TEXT("name"), Preset.Name);
                View->SetNumberField(TEXT("azimuth_degrees"), Preset.Azimuth);
                View->SetNumberField(TEXT("elevation_degrees"), Preset.Elevation);
                View->SetNumberField(TEXT("target_screen_coverage"), Preset.Coverage);
                CameraViews.Add(MakeShared<FJsonValueObject>(View));
            }
            Root->SetArrayField(TEXT("camera_views"), CameraViews);
        }
    }

    TArray<TSharedPtr<FJsonValue>> Records;
    for (const FVFXCaptureAsset& Asset : Assets)
    {
        TSharedRef<FJsonObject> Record = MakeShared<FJsonObject>();
        Record->SetStringField(TEXT("name"), Asset.Name);
        Record->SetStringField(TEXT("asset_path"), Asset.AssetPath);
        Record->SetStringField(TEXT("package_name"), Asset.PackageName);
        Record->SetStringField(TEXT("asset_type"), Asset.AssetType);
        Record->SetStringField(TEXT("source_pack"), Asset.SourcePack);
        Record->SetBoolField(TEXT("placeable"), Asset.bPlaceable);
        Record->SetNumberField(TEXT("emitter_count"), Asset.EmitterCount);
        Record->SetStringField(TEXT("image_path"), ImagePaths.FindRef(Asset.AssetPath));
        Record->SetArrayField(TEXT("niagara_emitters"), Asset.EmitterDetails);
        if (!ImagePaths.IsEmpty() || Progress.bRunning)
        {
            const auto* FramesForAsset = Samples.Find(Asset.AssetPath);
            if (FramesForAsset)
            {
                Record->SetArrayField(TEXT("frames"), *FramesForAsset);
                Record->SetNumberField(TEXT("captureFrameCount"), FramesForAsset->Num());
                Record->SetNumberField(TEXT("captureFrameRate"), SampleRate);
                Record->SetNumberField(TEXT("simulationDuration"), CaptureWarmup + FramesForAsset->Num() / SampleRate);
                Record->SetNumberField(TEXT("view_count"), Views);
                Record->SetNumberField(TEXT("resolution"), CaptureResolution);
                Record->SetStringField(TEXT("bounds_units"), TEXT("cm"));
            }
            if (const FString* Issue = CaptureIssues.Find(Asset.AssetPath))
            {
                Record->SetStringField(TEXT("capture_error"), *Issue);
            }
        }

        auto AddStrings = [&Record](const TCHAR* Key, const TArray<FString>& Values)
        {
            TArray<TSharedPtr<FJsonValue>> JsonValues;
            for (const FString& Value : Values) { JsonValues.Add(MakeShared<FJsonValueString>(Value)); }
            Record->SetArrayField(Key, JsonValues);
        };
        AddStrings(TEXT("emitters"), Asset.EmitterNames);
        AddStrings(TEXT("user_parameters"), Asset.UserParameters);
        AddStrings(TEXT("dependencies"), Asset.Dependencies);
        Records.Add(MakeShared<FJsonValueObject>(Record));
    }
    Root->SetArrayField(TEXT("records"), Records);
    Root->SetNumberField(TEXT("count"), Records.Num());

    FString Json;
    const TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&Json);
    FJsonSerializer::Serialize(Root, Writer);
    IFileManager::Get().MakeDirectory(*OutputDirectory, true);
    return FFileHelper::SaveStringToFile(Json, *FPaths::Combine(OutputDirectory, TEXT("manifest.json")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
}

bool UVFXCaptureEditorSubsystem::ExportMetadata(const FString& OutputDirectory, const FString& RootPath)
{
    if (Progress.bRunning || OutputDirectory.TrimStartAndEnd().IsEmpty()) { return false; }
    const FString Absolute = FPaths::ConvertRelativePathToFull(OutputDirectory);
    return WriteManifest(Absolute, ScanVFXAssets(RootPath), {});
}

bool UVFXCaptureEditorSubsystem::StartCapture(const FString& OutputDirectory, const FString& RootPath, int32 Resolution, float WarmupSeconds, int32 ViewCount, int32 FrameCount, float FramesPerSecond, bool bReviewViews)
{
    if (Progress.bRunning) { return false; }
    Progress = {};
    if (!FApp::CanEverRender() || OutputDirectory.TrimStartAndEnd().IsEmpty())
    {
        Progress.LastError = TEXT("Capture requires a rendered editor and an output directory.");
        return false;
    }
    CaptureAssets = ScanVFXAssets(RootPath);
    if (CaptureAssets.IsEmpty())
    {
        Progress.LastError = TEXT("No effects matched the asset path.");
        return false;
    }
    CapturedImages.Reset();
    Samples.Reset();
    CaptureIssues.Reset();
    Progress.Total = CaptureAssets.Num();
    Progress.OutputDirectory = FPaths::ConvertRelativePathToFull(FPaths::Combine(OutputDirectory,
        FDateTime::UtcNow().ToString(TEXT("%Y%m%d-%H%M%S")) + TEXT("-") + FGuid::NewGuid().ToString(EGuidFormats::Digits).Left(8)));
    CaptureIndex = INDEX_NONE;
    CaptureResolution = FMath::Clamp(Resolution, 128, 2048);
    CaptureWarmup = FMath::Clamp(WarmupSeconds, 0.0f, 10.0f);
    bUseReviewViews = bReviewViews;
    bExplicitShot = false;
    Views = bUseReviewViews ? UE_ARRAY_COUNT(ReviewViews) : FMath::Clamp(ViewCount, 1, 8);
    Frames = FMath::Clamp(FrameCount, 1, 120);
    SampleRate = FMath::Clamp(FramesPerSecond, 1.0f, 60.0f);

    Stage = MakeUnique<FPreviewScene>(FPreviewScene::ConstructionValues().SetTransactional(false));
    if (!VFXCapture::AddCaptureFloor(*Stage))
    {
        Stage.Reset();
        Progress.LastError = TEXT("Could not load the Starter Content floor or its translucent capture material.");
        return false;
    }
    Target = NewObject<UTextureRenderTarget2D>(this);
    Target->ClearColor = VFXCapture::SkyBackground;
    Target->InitCustomFormat(CaptureResolution, CaptureResolution, PF_B8G8R8A8, false);
    Target->UpdateResourceImmediate(true);
    Progress.bRunning = true;
    TickHandle = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateUObject(this, &UVFXCaptureEditorSubsystem::TickCapture));
    OnCaptureProgress.Broadcast(Progress);
    return true;
}

bool UVFXCaptureEditorSubsystem::StartStationaryCapture(const FString& OutputDirectory, const FString& AssetPackage, FVector AimPoint, float CameraDistance, FVector2D LensShift, float OpticalZoom, int32 Resolution, int32 FrameCount, float FramesPerSecond)
{
    if (AimPoint.ContainsNaN() || LensShift.ContainsNaN() || !FMath::IsFinite(CameraDistance) || CameraDistance <= 0
        || !FMath::IsFinite(OpticalZoom) || OpticalZoom <= 0) { return false; }
    if (!StartCapture(OutputDirectory, AssetPackage, Resolution, 0.f, 1, FrameCount, FramesPerSecond, false)) { return false; }
    ShotAim = AimPoint;
    ShotDistance = CameraDistance;
    ShotShift = LensShift;
    ShotZoom = OpticalZoom;
    bExplicitShot = true;
    return true;
}

bool UVFXCaptureEditorSubsystem::SpawnCurrentAsset()
{
    if (!CaptureAssets.IsValidIndex(CaptureIndex) || !GEditor) { return false; }
    FVFXCaptureAsset& Item = CaptureAssets[CaptureIndex];
    if (!Item.bPlaceable) { return false; }
    UWorld* World = Stage->GetWorld();
    UObject* Asset = FSoftObjectPath(Item.AssetPath).TryLoad();
    if (!World || !Asset) { Progress.LastError = TEXT("Could not load asset or editor world: ") + Item.AssetPath; return false; }

    FActorSpawnParameters Spawn;
    Spawn.ObjectFlags |= RF_Transient;
    Spawn.bHideFromSceneOutliner = true;
    if (UNiagaraSystem* NiagaraSystemAsset = Cast<UNiagaraSystem>(Asset))
    {
        NiagaraSystemAsset->WaitForCompilationComplete(true, false);
        ANiagaraActor* Actor = World->SpawnActor<ANiagaraActor>(FVector::ZeroVector, FRotator::ZeroRotator, Spawn);
        if (Actor && Actor->GetNiagaraComponent())
        {
            Actor->GetNiagaraComponent()->SetAsset(NiagaraSystemAsset);
            Actor->GetNiagaraComponent()->SetForceSolo(true);
            Actor->GetNiagaraComponent()->ReinitializeSystem();
            PreviewActor = Actor;
        }
    }
    else if (UParticleSystem* ParticleSystemAsset = Cast<UParticleSystem>(Asset))
    {
        AEmitter* Actor = World->SpawnActor<AEmitter>(FVector::ZeroVector, FRotator::ZeroRotator, Spawn);
        if (Actor && Actor->GetParticleSystemComponent())
        {
            Actor->GetParticleSystemComponent()->SetTemplate(ParticleSystemAsset);
            Actor->GetParticleSystemComponent()->ActivateSystem(true);
            PreviewActor = Actor;
        }
    }
    FrameIndex = 0;
    FrameCenter = FVector::ZeroVector;
    FrameRadius = 50.0;
    if (PreviewActor.IsValid())
    {
        for (float Remaining = CaptureWarmup; Remaining > KINDA_SMALL_NUMBER;)
        {
            const float Step = FMath::Min(Remaining, 1.0f / 60.0f);
            World->Tick(LEVELTICK_All, Step);
            Remaining -= Step;
        }
    }
    return PreviewActor.IsValid();
}

bool UVFXCaptureEditorSubsystem::CaptureFrame()
{
    const FVFXCaptureAsset& Asset = CaptureAssets[CaptureIndex];
    UWorld* World = Stage->GetWorld();
    const float Interval = 1.0f / SampleRate;
    const int32 Steps = FMath::CeilToInt(Interval * 60.0f);
    for (int32 Step = 0; Step < Steps; ++Step)
    {
        World->Tick(LEVELTICK_All, Interval / Steps);
    }

    FVector Origin, Extent;
    PreviewActor->GetActorBounds(false, Origin, Extent, true);
    if (Extent.SizeSquared() > 1.0)
    {
        if (FrameIndex == 0 || (bUseReviewViews && Extent.Size() > FrameRadius))
        {
            FrameCenter = Origin;
            FrameRadius = FMath::Max(50.0, Extent.Size());
        }
    }

    const FString Folder = FPaths::Combine(Progress.OutputDirectory, TEXT("Frames"),
        VFXCapture::SafeFilename(Asset.Name) + TEXT("_") + FString::Printf(TEXT("%08x"), FCrc::StrCrc32(*Asset.AssetPath)));
    if (!IFileManager::Get().MakeDirectory(*Folder, true))
    {
        return false;
    }

    TSet<FPrimitiveComponentId> EffectPrimitives;
    if (bUseReviewViews)
    {
        TInlineComponentArray<UPrimitiveComponent*> Primitives(PreviewActor.Get());
        for (const UPrimitiveComponent* Primitive : Primitives)
        {
            EffectPrimitives.Add(Primitive->GetPrimitiveSceneId());
        }
    }
    World->SendAllEndOfFrameUpdates();
    FLinearColor RenderBackground = VFXCapture::SkyBackground;
    const auto Render = [&](const FVector& Offset, const FVector2D& Center, double Zoom,
                            bool bBackgroundOnly, FImage& Image)
    {
        const FRotator Rotation = (-Offset).Rotation();
        FTextureRenderTargetResource* Resource = Target->GameThread_GetRenderTargetResource();
        FEngineShowFlags Flags(ESFIM_Game);
        Flags.SetEyeAdaptation(false);
        Flags.SetMotionBlur(false);
        Flags.SetAntiAliasing(false);
        FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(Resource, Stage->GetScene(), Flags)
            .SetTime(World->GetTime()).SetRealtimeUpdate(true));
        FSceneViewInitOptions Options;
        Options.ViewFamily = &Family;
        Options.SetViewRectangle(FIntRect(0, 0, CaptureResolution, CaptureResolution));
        Options.ViewOrigin = FrameCenter + Offset;
        Options.ViewRotationMatrix = FInverseRotationMatrix(Rotation) * FMatrix(
            FPlane(0, 0, 1, 0), FPlane(1, 0, 0, 0), FPlane(0, 1, 0, 0), FPlane(0, 0, 0, 1));
        Options.ProjectionMatrix = FReversedZPerspectiveMatrix(UE_PI / 8.0, 1.0, 1.0, GNearClippingPlane);
        Options.ProjectionMatrix.M[0][0] *= Zoom;
        Options.ProjectionMatrix.M[1][1] *= Zoom;
        Options.ProjectionMatrix.M[2][0] -= Center.X * Zoom;
        Options.ProjectionMatrix.M[2][1] -= Center.Y * Zoom;
        if (bBackgroundOnly) { Options.HiddenPrimitives = EffectPrimitives; }
        Options.BackgroundColor = RenderBackground;
        FSceneView* CaptureView = new FSceneView(Options);
        CaptureView->StartFinalPostprocessSettings(Options.ViewOrigin);
        CaptureView->EndFinalPostprocessSettings(Options);
        Family.Views.Add(CaptureView);
        Family.EngineShowFlags.SetScreenPercentage(false);
        Family.SetScreenPercentageInterface(new FLegacyScreenPercentageDriver(Family, 1.0f));
        FCanvas Canvas(Resource, nullptr, World, World->GetFeatureLevel());
        GetRendererModule().BeginRenderingViewFamily(&Canvas, &Family);
        return FImageUtils::GetRenderTargetImage(Target, Image);
    };

    TArray<TSharedPtr<FJsonValue>> Images;
    TArray<TSharedPtr<FJsonValue>> Framing;
    FVisibleFrame FrontFit;
    for (int32 View = 0; View < Views; ++View)
    {
        const double Yaw = -2.0 * UE_PI * View / Views;
        FVector Offset = FVector(FMath::Cos(Yaw), FMath::Sin(Yaw), 0.25) * FrameRadius * 3.4;
        FVector2D Center = FVector2D::ZeroVector;
        double Zoom = 1.0;
        if (bUseReviewViews)
        {
            const FReviewView& Preset = ReviewViews[View];
            const double Azimuth = FMath::DegreesToRadians(Preset.Azimuth);
            const double Elevation = FMath::DegreesToRadians(Preset.Elevation);
            const double Horizontal = FMath::Cos(Elevation);
            // Probe with a wide camera so an oversized asset bound cannot determine the output's crop.
            Offset = FrameRadius * 3.4 * FVector(
                FMath::Cos(Azimuth) * Horizontal, FMath::Sin(Azimuth) * Horizontal, FMath::Sin(Elevation));
            FVisibleFrame Fit = FrontFit;
            if (View == 0 || View > 2)
            {
                FImage Probe, Background;
                if (!Render(Offset, FVector2D::ZeroVector, 1.0, false, Probe)
                    || !Render(Offset, FVector2D::ZeroVector, 1.0, true, Background))
                {
                    return false;
                }
                Fit = FindVisibleFrame(Probe, Background);
                if (View == 0) { FrontFit = Fit; }
            }
            if (Fit.Span > 0.0 && Fit.Span < 1.0)
            {
                Center = Fit.Center;
                Zoom = FMath::Clamp(Preset.Coverage / Fit.Span, 0.85, 32.0);
            }
            auto Camera = MakeShared<FJsonObject>();
            Camera->SetNumberField(TEXT("projection_zoom"), Zoom);
            Camera->SetNumberField(TEXT("center_x"), Center.X);
            Camera->SetNumberField(TEXT("center_y"), Center.Y);
            Camera->SetNumberField(TEXT("probe_coverage"), Fit.Span);
            Framing.Add(MakeShared<FJsonValueObject>(Camera));
        }
        if (!bUseReviewViews)
        {
            if (bExplicitShot)
            {
                FrameCenter = ShotAim;
                Offset = FRotator(14.0, 0.0, 0.0).Vector() * ShotDistance;
                Center = ShotShift;
                Zoom = ShotZoom;
            }
            auto Camera = MakeShared<FJsonObject>();
            const FVector Position = FrameCenter + Offset;
            const FRotator Rotation = (-Offset).Rotation();
            Camera->SetStringField(TEXT("position_cm"), Position.ToString());
            Camera->SetStringField(TEXT("rotation_deg"), Rotation.ToString());
            Camera->SetNumberField(TEXT("projection_zoom"), Zoom);
            Camera->SetNumberField(TEXT("center_x"), Center.X);
            Camera->SetNumberField(TEXT("center_y"), Center.Y);
            Framing.Add(MakeShared<FJsonValueObject>(Camera));
        }
        FImage Image;
        if (!Render(Offset, Center, Zoom, false, Image))
        {
            return false;
        }
        // The capture includes a rendered background. The scene's alpha is not
        // an opacity mask and can be zero even where the RGB pixels are visible.
        FImageCore::SetAlphaOpaque(Image);
        TArray64<uint8> Png;
        const FString ImagePath = FPaths::Combine(Folder, FString::Printf(TEXT("view_%02d_frame_%04d.png"), View + 1, FrameIndex + 1));
        if (!FImageUtils::CompressImage(Png, TEXT("png"), Image) || !FFileHelper::SaveArrayToFile(Png, *ImagePath))
        {
            return false;
        }
        Images.Add(MakeShared<FJsonValueString>(ImagePath));
        if (View == 0 && VFXCapture::BackgroundStudy.GetValueOnGameThread() != 0)
        {
            struct FBackdrop { const TCHAR* Name; FLinearColor Color; };
            const FBackdrop Choices[] = {
                {TEXT("gray"), FLinearColor(0.10f, 0.10f, 0.10f)},
                {TEXT("pale_sky"), FLinearColor(0.44f, 0.65f, 0.75f)},
                {TEXT("navy"), FLinearColor(0.009f, 0.020f, 0.047f)}
            };
            for (const FBackdrop& Choice : Choices)
            {
                RenderBackground = Choice.Color;
                FImage Alternate;
                if (!Render(Offset, Center, Zoom, false, Alternate)) { return false; }
                FImageCore::SetAlphaOpaque(Alternate);
                Png.Reset();
                const FString Path = Folder / FString::Printf(TEXT("%s_frame_%04d.png"), Choice.Name, FrameIndex + 1);
                if (!FImageUtils::CompressImage(Png, TEXT("png"), Alternate) || !FFileHelper::SaveArrayToFile(Png, *Path)) { return false; }
            }
            RenderBackground = VFXCapture::SkyBackground;
        }
        if (!CapturedImages.Contains(Asset.AssetPath)) { CapturedImages.Add(Asset.AssetPath, ImagePath); }
    }

    TSharedRef<FJsonObject> Frame = MakeShared<FJsonObject>();
    Frame->SetNumberField(TEXT("t"), CaptureWarmup + (FrameIndex + 1) / SampleRate);
    Frame->SetArrayField(TEXT("images"), Images);
    Frame->SetArrayField(TEXT("camera_framing"), Framing);
    const auto VectorJson = [](const FVector& V) -> TArray<TSharedPtr<FJsonValue>>
    {
        return { MakeShared<FJsonValueNumber>(V.X), MakeShared<FJsonValueNumber>(V.Y), MakeShared<FJsonValueNumber>(V.Z) };
    };
    Frame->SetArrayField(TEXT("bounds_center"), VectorJson(Origin));
    Frame->SetArrayField(TEXT("bounds_extent"), VectorJson(Extent));
    if (AEmitter* Cascade = Cast<AEmitter>(PreviewActor.Get()))
    {
        Frame->SetNumberField(TEXT("count"), Cascade->GetParticleSystemComponent()->GetNumActiveParticles());
    }
    else if (ANiagaraActor* Niagara = Cast<ANiagaraActor>(PreviewActor.Get()))
    {
        const auto Controller = Niagara->GetNiagaraComponent()->GetSystemInstanceController();
        if (Controller && Controller->IsValid())
        {
            if (const FNiagaraSystemInstance* Instance = Controller->GetSoloSystemInstance())
            {
                TArray<TSharedPtr<FJsonValue>> Counts;
                for (const auto& Emitter : Instance->GetEmitters())
                {
                    Counts.Add(MakeShared<FJsonValueNumber>(Emitter->GetNumParticles()));
                }
                Frame->SetArrayField(TEXT("niagara_reported_emitter_counts"), Counts);
            }
        }
    }
    Samples.FindOrAdd(Asset.AssetPath).Add(MakeShared<FJsonValueObject>(Frame));
    return true;
}

bool UVFXCaptureEditorSubsystem::TickCapture(float DeltaSeconds)
{
    if (!Progress.bRunning) { return false; }
    if (PreviewActor.IsValid())
    {
        if (!CaptureFrame())
        {
            Progress.LastError = TEXT("Could not export a frame for ") + Progress.CurrentAsset;
            CaptureIssues.Add(Progress.CurrentAsset, Progress.LastError);
        }
        else if (++FrameIndex < Frames)
        {
            return true;
        }
        DestroyPreviewActor();
        ++Progress.Completed;
        OnCaptureProgress.Broadcast(Progress);
        return Progress.bRunning;
    }
    ++CaptureIndex;
    while (CaptureAssets.IsValidIndex(CaptureIndex))
    {
        Progress.CurrentAsset = CaptureAssets[CaptureIndex].AssetPath;
        if (SpawnCurrentAsset()) { OnCaptureProgress.Broadcast(Progress); return Progress.bRunning; }
        if (CaptureAssets[CaptureIndex].bPlaceable)
        {
            CaptureIssues.Add(Progress.CurrentAsset, TEXT("Could not spawn the effect."));
        }
        ++Progress.Completed;
        ++CaptureIndex;
    }
    FinishCapture(false);
    return false;
}

void UVFXCaptureEditorSubsystem::DestroyPreviewActor()
{
    if (PreviewActor.IsValid()) { PreviewActor->Destroy(); }
    PreviewActor.Reset();
}

void UVFXCaptureEditorSubsystem::FinishCapture(bool bCancelled)
{
    DestroyPreviewActor();
    if (TickHandle.IsValid()) { FTSTicker::GetCoreTicker().RemoveTicker(TickHandle); TickHandle.Reset(); }
    Stage.Reset();
    Target = nullptr;
    if (!WriteManifest(Progress.OutputDirectory, CaptureAssets, CapturedImages))
    {
        Progress.LastError = TEXT("Could not write manifest.json.");
    }
    Progress.bRunning = false;
    Progress.CurrentAsset.Reset();
    OnCaptureProgress.Broadcast(Progress);
    OnCaptureFinished.Broadcast(bCancelled);
}

void UVFXCaptureEditorSubsystem::CancelCapture()
{
    if (Progress.bRunning) { FinishCapture(true); }
}

void UVFXCaptureEditorSubsystem::Deinitialize()
{
    if (Progress.bRunning) { FinishCapture(true); }
    Super::Deinitialize();
}
