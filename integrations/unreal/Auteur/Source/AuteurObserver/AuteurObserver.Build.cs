using UnrealBuildTool;

public class AuteurObserver : ModuleRules
{
    public AuteurObserver(ReadOnlyTargetRules target) : base(target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateDependencyModuleNames.AddRange(new[] {
            "Core", "CoreUObject", "Engine", "InputCore", "ApplicationCore",
            "RHI", "RenderCore", "AudioMixer", "AudioMixerCore", "SignalProcessing", "NonRealtimeAudioRenderer"
        });
    }
}
