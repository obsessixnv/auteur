"""Generate a blank UE 5.9 C++ project with the editor recorder preinstalled."""

import json
import re
import shutil
import subprocess

from core.jobs import lock

from . import SOURCE, host, take


def generate(root, name):
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]{0,19}", name) or name.lower() in {
        "engine",
        "core",
        "game",
        "editor",
        "unreal",
        "auteur",
        "auteurobserver",
    }:
        raise ValueError(
            "Choose a unique Unreal module name with 1–20 letters and digits, starting with a letter"
        )
    module = root / "Source" / name
    module.mkdir(parents=True)
    (root / "Content").mkdir()
    (root / "Config").mkdir()
    settings = {
        "FileVersion": 3,
        "EngineAssociation": "5.9",
        "Modules": [{"Name": name, "Type": "Runtime", "LoadingPhase": "Default"}],
        "Plugins": [{"Name": "Auteur", "Enabled": True, "TargetAllowList": ["Editor"]}],
    }
    (root / f"{name}.uproject").write_text(json.dumps(settings, indent=2) + "\n")
    (root / "Config/DefaultEngine.ini").write_text("""[/Script/EngineSettings.GameMapsSettings]
GameDefaultMap=/Engine/Maps/Entry
EditorStartupMap=/Engine/Maps/Entry
""")
    for kind in ("Game", "Editor"):
        target = name if kind == "Game" else name + "Editor"
        (module.parent / f"{target}.Target.cs").write_text(f"""using UnrealBuildTool;

public class {target}Target : TargetRules
{{
    public {target}Target(TargetInfo target) : base(target)
    {{
        Type = TargetType.{kind};
        DefaultBuildSettings = BuildSettingsVersion.V8;
        IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_9;
        ExtraModuleNames.Add("{name}");
    }}
}}
""")
    (module / f"{name}.Build.cs").write_text(f"""using UnrealBuildTool;

public class {name} : ModuleRules
{{
    public {name}(ReadOnlyTargetRules target) : base(target)
    {{
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] {{ "Core", "CoreUObject", "Engine", "InputCore" }});
    }}
}}
""")
    (module / f"{name}.cpp").write_text(f'''#include "CoreMinimal.h"
#include "Modules/ModuleManager.h"

IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, {name}, "{name}");
''')
    shutil.copytree(
        SOURCE,
        root / "Plugins/Auteur",
        ignore=shutil.ignore_patterns("Intermediate", "Binaries", "__pycache__"),
    )


def build():
    project = host()
    launcher = take.editor().parents[2] / "Build/BatchFiles/Linux/Build.sh"
    with lock("build"):
        subprocess.run(
            [
                str(launcher),
                project.stem + "Editor",
                "Linux",
                "Development",
                f"-Project={project}",
                "-NoHotReloadFromIDE",
            ],
            check=True,
        )
