using UnrealBuildTool;

public class VFXSearchEditor : ModuleRules
{
	public VFXSearchEditor(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core",
			"CoreUObject",
			"Engine",
			"Niagara",
			"NiagaraCore",
			"EditorSubsystem"
		});

		PrivateDependencyModuleNames.AddRange(new string[]
		{
			"UnrealEd",
			"LevelEditor",
			"ToolMenus",
			"WorkspaceMenuStructure",
			"AssetRegistry",
			"ContentBrowser",
			"NiagaraEditor",
			"RenderCore",
			"RHI",
			"ImageWrapper",
			"ImageCore",
			"HTTP",
			"Json",
			"JsonUtilities",
			"Slate",
			"SlateCore",
			"InputCore",
			"AppFramework",
			"DeveloperSettings",
			"Projects"
		});
	}
}
