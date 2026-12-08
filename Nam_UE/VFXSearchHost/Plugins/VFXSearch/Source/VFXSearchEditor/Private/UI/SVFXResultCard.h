#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"
#include "VFXSearchTypes.h"

class UTexture2D;
class SImage;
struct FSlateDynamicImageBrush;

/**
 * Result card widget displaying a Niagara VFX match with:
 * - Animated 4x4 JPEG strip preview (plays at 8 FPS on hover)
 * - Total score + Semantic/Kinematic breakdown
 * - Tag chips
 * - Spawn into Level (Ctrl+Z undoable), Locate in Content Browser, and Drag & Drop
 */
class SVFXResultCard : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SVFXResultCard) {}
		SLATE_ARGUMENT(FVFXSearchResultItem, Item)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual ~SVFXResultCard() override;

	virtual void Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime) override;
	virtual void OnMouseEnter(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual void OnMouseLeave(const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnDragDetected(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;

private:
	void LoadPreviewTexture();
	void UpdatePreviewFrame(int32 TileIndex);
	FReply OnSpawnClicked();
	FReply OnLocateClicked();
	struct FAssetData ResolveAssetData() const;
	FString BuildCompactTagsText() const;

	FVFXSearchResultItem Item;
	TStrongObjectPtr<UTexture2D> PreviewTexture;
	TSharedPtr<FSlateBrush> PreviewBrush;
	TSharedPtr<SImage> PreviewImage;

	bool bIsHovered = false;
	float HoverTimer = 0.0f;
	int32 CurrentTileIndex = 0;
};
