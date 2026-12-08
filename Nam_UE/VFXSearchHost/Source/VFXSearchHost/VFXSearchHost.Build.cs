using UnrealBuildTool;

public class VFXSearchHost : ModuleRules
{
	public VFXSearchHost(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core",
			"CoreUObject",
			"Engine",
			"InputCore",
			"Niagara",
			"NiagaraCore",
			"PixelStreaming2",
			"PixelStreaming2Core",
			"PixelStreaming2Servers",
			"PixelStreaming2Input",
			"HTTPServer",
			"Json",
			"JsonUtilities",
			"RenderCore",
			"RHI",
			"ImageWrapper"
		});
	}
}
