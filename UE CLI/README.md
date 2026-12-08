# Unreal VFX Client

Open `MyProject.uproject` with Unreal Engine 5.7.4. This project includes its
original `Config/` and `Content/`, the VFX Search Capture and Unreal MCPython
plugins, and the companion MCP server source.

Imported VFX asset packs are stored outside Git in Google Drive to keep the repository lightweight:

- **Google Drive folder (`VFX_Search_UE_Assets`)**: https://drive.google.com/drive/folders/10G9yaWChu2xWwrAZAMWy7c6avrSar8nB
- **Archive**: `UE_CLI_5.7_VFX_Content_Packs.zip` (11 UE 5.7 VFX packs: `3D_Games_VFX`, `AbsorbtionFX`, `Fire_EXP_Vol01_Free`, `FreeNiagaraPack`, `MeleeWeaponAura_VFX`, `NSMayanGlyphsFree`, `NiagaraExamples`, `StarterContent`, `SwordTrailVFX`, `VFX`, `Vefects`)
- **Setup**: Download `UE_CLI_5.7_VFX_Content_Packs.zip` and extract its contents directly into `UE CLI/Content/`.

`Content/VFXCapture/` remains tracked in Git. Save new captures under `CaptureData/UnrealCpp/`.

See the [capture plugin guide](Plugins/VFXSearchCapture/README.md) for the
Blueprint workflow and the [capture pipeline guide](../docs/CAPTURE_PIPELINE.md)
for index-building commands.
