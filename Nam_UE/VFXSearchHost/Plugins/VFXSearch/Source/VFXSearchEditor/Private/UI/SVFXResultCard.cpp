#include "UI/SVFXResultCard.h"

#include "AssetRegistry/AssetRegistryModule.h"
#include "ContentBrowserModule.h"
#include "IContentBrowserSingleton.h"
#include "DragAndDrop/AssetDragDropOp.h"
#include "Editor.h"
#include "EditorViewportClient.h"
#include "LevelEditorViewport.h"
#include "NiagaraActor.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"
#include "ScopedTransaction.h"
#include "IImageWrapper.h"
#include "IImageWrapperModule.h"
#include "Modules/ModuleManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Engine/Texture2D.h"
#include "TextureResource.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"
#include "Styling/AppStyle.h"

#define LOCTEXT_NAMESPACE "SVFXResultCard"

namespace
{
	constexpr int32 StripCols = 4;
	constexpr int32 StripRows = 4;
	constexpr int32 StripTiles = StripCols * StripRows;
	constexpr float HoverFrameInterval = 1.0f / 8.0f; // 8 FPS animated flipbook on hover
}

void SVFXResultCard::Construct(const FArguments& InArgs)
{
	Item = InArgs._Item;
	LoadPreviewTexture();

	const float MatchPct = FMath::Clamp((1.0f - Item.Distance) * 100.0f, 0.0f, 100.0f);
	const FString ScoreLine = FString::Printf(
		TEXT("%.0f%%  (S: %.2f | K: %.2f)"),
		MatchPct,
		Item.SemanticDistance,
		Item.KinematicDistance);
	const FString TagsLine = BuildCompactTagsText();

	ChildSlot
	[
		SNew(SBox)
		.WidthOverride(220.0f)
		.Padding(FMargin(4.0f))
		[
			SNew(SBorder)
			.BorderImage(FAppStyle::GetBrush("ToolPanel.GroupBorder"))
			.Padding(FMargin(8.0f))
			.ToolTipText(FText::FromString(FString::Printf(TEXT("%s\n\n%s\n\nAsset: %s\n(Drag card into Level Viewport to place)"),
				*Item.Id, *Item.Summary, *Item.AssetPath)))
			[
				SNew(SVerticalBox)

				// Preview Thumbnail / Hover Flipbook
				+ SVerticalBox::Slot()
				.AutoHeight()
				.HAlign(HAlign_Center)
				.Padding(FMargin(0.0f, 0.0f, 0.0f, 6.0f))
				[
					SNew(SBox)
					.WidthOverride(196.0f)
					.HeightOverride(196.0f)
					[
						SAssignNew(PreviewImage, SImage)
						.Image(PreviewBrush.IsValid() ? PreviewBrush.Get() : FAppStyle::GetBrush("WhiteBrush"))
						.ColorAndOpacity(PreviewBrush.IsValid() ? FLinearColor::White : FLinearColor(0.08f, 0.08f, 0.11f, 1.0f))
					]
				]

				// Effect Name
				+ SVerticalBox::Slot()
				.AutoHeight()
				[
					SNew(STextBlock)
					.Text(FText::FromString(Item.Id))
					.Font(FCoreStyle::GetDefaultFontStyle("Bold", 10))
					.ColorAndOpacity(FLinearColor::White)
					.AutoWrapText(false)
				]

				// Score breakdown
				+ SVerticalBox::Slot()
				.AutoHeight()
				.Padding(FMargin(0.0f, 2.0f, 0.0f, 2.0f))
				[
					SNew(STextBlock)
					.Text(FText::FromString(ScoreLine))
					.Font(FCoreStyle::GetDefaultFontStyle("Regular", 8))
					.ColorAndOpacity(FLinearColor(0.45f, 0.82f, 1.0f, 1.0f))
				]

				// Compact tags
				+ SVerticalBox::Slot()
				.AutoHeight()
				.Padding(FMargin(0.0f, 0.0f, 0.0f, 6.0f))
				[
					SNew(STextBlock)
					.Text(FText::FromString(TagsLine))
					.Font(FCoreStyle::GetDefaultFontStyle("Regular", 8))
					.ColorAndOpacity(FLinearColor(0.70f, 0.72f, 0.78f, 1.0f))
					.AutoWrapText(true)
				]

				// Action buttons: Spawn | Locate
				+ SVerticalBox::Slot()
				.AutoHeight()
				[
					SNew(SHorizontalBox)
					+ SHorizontalBox::Slot()
					.FillWidth(1.0f)
					.Padding(FMargin(0.0f, 0.0f, 4.0f, 0.0f))
					[
						SNew(SButton)
						.HAlign(HAlign_Center)
						.Text(LOCTEXT("SpawnBtn", "Spawn"))
						.OnClicked(this, &SVFXResultCard::OnSpawnClicked)
					]
					+ SHorizontalBox::Slot()
					.FillWidth(1.0f)
					[
						SNew(SButton)
						.HAlign(HAlign_Center)
						.Text(LOCTEXT("LocateBtn", "Locate"))
						.OnClicked(this, &SVFXResultCard::OnLocateClicked)
					]
				]
			]
		]
	];

	UpdatePreviewFrame(0);
}

SVFXResultCard::~SVFXResultCard()
{
	PreviewTexture.Reset();
}

void SVFXResultCard::LoadPreviewTexture()
{
	if (Item.PreviewStripPath.IsEmpty() || !FPaths::FileExists(Item.PreviewStripPath))
	{
		return;
	}

	TArray<uint8> FileData;
	if (!FFileHelper::LoadFileToArray(FileData, *Item.PreviewStripPath))
	{
		return;
	}

	IImageWrapperModule& ImageWrapperModule = FModuleManager::LoadModuleChecked<IImageWrapperModule>(FName("ImageWrapper"));
	TSharedPtr<IImageWrapper> ImageWrapper = ImageWrapperModule.CreateImageWrapper(EImageFormat::JPEG);
	if (!ImageWrapper.IsValid() || !ImageWrapper->SetCompressed(FileData.GetData(), FileData.Num()))
	{
		return;
	}

	TArray<uint8> RawBGRA;
	if (!ImageWrapper->GetRaw(ERGBFormat::BGRA, 8, RawBGRA))
	{
		return;
	}

	const int32 W = ImageWrapper->GetWidth();
	const int32 H = ImageWrapper->GetHeight();
	if (W <= 0 || H <= 0)
	{
		return;
	}

	UTexture2D* Tex = UTexture2D::CreateTransient(W, H, PF_B8G8R8A8);
	if (!Tex)
	{
		return;
	}

	void* MipData = Tex->GetPlatformData()->Mips[0].BulkData.Lock(LOCK_READ_WRITE);
	FMemory::Memcpy(MipData, RawBGRA.GetData(), RawBGRA.Num());
	Tex->GetPlatformData()->Mips[0].BulkData.Unlock();
	Tex->UpdateResource();

	PreviewTexture = TStrongObjectPtr<UTexture2D>(Tex);
	PreviewBrush = MakeShared<FSlateBrush>();
	PreviewBrush->SetResourceObject(Tex);
	PreviewBrush->ImageSize = FVector2D(196.0f, 196.0f);
}

void SVFXResultCard::UpdatePreviewFrame(int32 TileIndex)
{
	if (!PreviewBrush.IsValid())
	{
		return;
	}

	const int32 SafeTile = FMath::Clamp(TileIndex, 0, StripTiles - 1);
	const int32 Col = SafeTile % StripCols;
	const int32 Row = SafeTile / StripCols;
	const float InvCols = 1.0f / static_cast<float>(StripCols);
	const float InvRows = 1.0f / static_cast<float>(StripRows);

	const FVector2f UVMin(Col * InvCols, Row * InvRows);
	const FVector2f UVMax((Col + 1) * InvCols, (Row + 1) * InvRows);
	PreviewBrush->SetUVRegion(FBox2f(UVMin, UVMax));
}

void SVFXResultCard::Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime)
{
	SCompoundWidget::Tick(AllottedGeometry, InCurrentTime, InDeltaTime);

	if (bIsHovered && PreviewBrush.IsValid())
	{
		HoverTimer += InDeltaTime;
		if (HoverTimer >= HoverFrameInterval)
		{
			HoverTimer = 0.0f;
			CurrentTileIndex = (CurrentTileIndex + 1) % StripTiles;
			UpdatePreviewFrame(CurrentTileIndex);
		}
	}
}

void SVFXResultCard::OnMouseEnter(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	SCompoundWidget::OnMouseEnter(MyGeometry, MouseEvent);
	bIsHovered = true;
	HoverTimer = 0.0f;
}

void SVFXResultCard::OnMouseLeave(const FPointerEvent& MouseEvent)
{
	SCompoundWidget::OnMouseLeave(MouseEvent);
	bIsHovered = false;
	HoverTimer = 0.0f;
	CurrentTileIndex = 0;
	UpdatePreviewFrame(0);
}

FReply SVFXResultCard::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	if (MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		return FReply::Handled().DetectDrag(SharedThis(this), EKeys::LeftMouseButton);
	}
	return FReply::Unhandled();
}

FReply SVFXResultCard::OnDragDetected(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const FAssetData AssetData = ResolveAssetData();
	if (AssetData.IsValid())
	{
		return FReply::Handled().BeginDragDrop(FAssetDragDropOp::New(AssetData));
	}
	return FReply::Unhandled();
}

FAssetData SVFXResultCard::ResolveAssetData() const
{
	FAssetRegistryModule& AssetRegistryModule = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry"));
	IAssetRegistry& AssetRegistry = AssetRegistryModule.Get();

	if (!Item.AssetPath.IsEmpty())
	{
		FAssetData Found = AssetRegistry.GetAssetByObjectPath(FSoftObjectPath(Item.AssetPath));
		if (Found.IsValid())
		{
			return Found;
		}
	}

	FARFilter Filter;
	Filter.ClassPaths.Add(UNiagaraSystem::StaticClass()->GetClassPathName());
	TArray<FAssetData> AllNiagara;
	AssetRegistry.GetAssets(Filter, AllNiagara);
	for (const FAssetData& Data : AllNiagara)
	{
		if (Data.AssetName.ToString().Equals(Item.Id, ESearchCase::IgnoreCase))
		{
			return Data;
		}
	}
	return FAssetData();
}

FReply SVFXResultCard::OnSpawnClicked()
{
	const FAssetData AssetData = ResolveAssetData();
	UNiagaraSystem* NiagaraSystem = Cast<UNiagaraSystem>(AssetData.GetAsset());
	UWorld* EditorWorld = GEditor ? GEditor->GetEditorWorldContext().World() : nullptr;

	if (!NiagaraSystem || !EditorWorld)
	{
		return FReply::Handled();
	}

	FVector SpawnLoc = FVector::ZeroVector;
	if (GCurrentLevelEditingViewportClient)
	{
		const FVector CamPos = GCurrentLevelEditingViewportClient->GetViewLocation();
		const FVector CamDir = GCurrentLevelEditingViewportClient->GetViewRotation().Vector();
		SpawnLoc = CamPos + CamDir * 400.0f;
	}

	const FScopedTransaction Transaction(LOCTEXT("SpawnNiagaraVFXTx", "Spawn Niagara VFX"));
	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

	ANiagaraActor* SpawnedActor = EditorWorld->SpawnActor<ANiagaraActor>(ANiagaraActor::StaticClass(), SpawnLoc, FRotator::ZeroRotator, SpawnParams);
	if (SpawnedActor)
	{
		SpawnedActor->SetActorLabel(NiagaraSystem->GetName());
		if (UNiagaraComponent* Comp = SpawnedActor->GetNiagaraComponent())
		{
			Comp->SetAsset(NiagaraSystem);
			Comp->Activate(true);
		}
		GEditor->SelectNone(false, true);
		GEditor->SelectActor(SpawnedActor, true, true);
	}
	return FReply::Handled();
}

FReply SVFXResultCard::OnLocateClicked()
{
	const FAssetData AssetData = ResolveAssetData();
	if (AssetData.IsValid() && GEditor)
	{
		TArray<FAssetData> ToSync = { AssetData };
		GEditor->SyncBrowserToObjects(ToSync);
	}
	return FReply::Handled();
}

FString SVFXResultCard::BuildCompactTagsText() const
{
	TArray<FString> Chips;
	static const TArray<FString> Order = { TEXT("type"), TEXT("element"), TEXT("motion"), TEXT("color"), TEXT("speed") };
	for (const FString& Cat : Order)
	{
		if (const TArray<FString>* Vals = Item.Tags.Find(Cat))
		{
			for (const FString& V : *Vals)
			{
				if (Chips.Num() < 5 && V != TEXT("generic"))
				{
					Chips.AddUnique(V);
				}
			}
		}
	}
	return Chips.Num() > 0 ? FString::Join(Chips, TEXT(" · ")) : TEXT("niagara");
}

#undef LOCTEXT_NAMESPACE
