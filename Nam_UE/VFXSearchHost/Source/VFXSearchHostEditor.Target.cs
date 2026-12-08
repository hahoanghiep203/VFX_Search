using UnrealBuildTool;
using System.Collections.Generic;

public class VFXSearchHostEditorTarget : TargetRules
{
	public VFXSearchHostEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.V7;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_8;
		ExtraModuleNames.Add("VFXSearchHost");
	}
}
