using UnrealBuildTool;

public class VFXSearchCapture : ModuleRules
{
    public VFXSearchCapture(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine" });
        PrivateDependencyModuleNames.AddRange(new[]
        {
            "AssetRegistry", "ImageCore", "Json", "JsonUtilities", "Niagara", "Projects",
            "UnrealEd", "EditorSubsystem", "LevelEditor", "Slate", "SlateCore", "Renderer", "RenderCore", "RHI"
        });
    }
}
