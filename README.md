![Auteur](docs/brand/auteur.svg)

# Auteur · Game development with coding agents

Auteur gives a game team a way to **record a playable moment, explain what matters about it, and check it again after a change**. Unreal runs the game. Blender supplies editable assets. The agents you already use can build, inspect and critique the work through a local CLI and a read-only MCP server.

Consider a boss raising a weapon. A level artist adds a pillar. The attack still does the right damage at the right time, but the player loses sight of the wind-up. In our Unreal trial, a depth check caught **7 obstructed frames out of 54**. After moving the obstruction, the same controls produced **0 out of 54** and the wind-up still lasted 0.9 seconds. The reviewer can scrub both recordings, listen to the mix and judge whether the attack actually reads.

## Start a new game

From the Auteur checkout, create an independent Unreal project alongside it.

```sh
export PATH="$PWD:$PATH"
export UE_ROOT=/mnt/ssd/UE_5.9
auteur new-game ../MyGame --unreal MyGame --idea "Describe the player experience here"
cd ../MyGame
auteur build
```

Already have a full brief? Replace `--idea "Describe the player experience here"` with `--idea-file "/path/to/game brief.md"`. Auteur copies the UTF-8 text file unchanged to `Auteur/brief.md`. Later edits are independent.

This creates a blank UE 5.9 C++ project, the recorder plugin, a brief, a production plan and shared instructions for agents. The [production guide](docs/production.md) walks through the first review.

| Question | Command |
| --- | --- |
| Can we inspect a captured performance before retargeting? | `auteur mocap` and `auteur motion` |
| Which sound wins without source labels or a loudness advantage? | `auteur audition` |
| Which actions have actually occurred in ordinary scripted play? | `auteur coverage` |
| Where did a reviewer see the problem? | `auteur board` and `auteur review` |
| Is the whole take ready to show the director? | `auteur gate` |

## Existing project

Use Python 3.11 or newer. The CLI has no third-party Python dependencies. Keep the game in its own repository. From this checkout, point Auteur at an existing game directory.

```sh
export PATH="$PWD:$PATH"
cd /path/to/Game
auteur init
# Edit Auteur/brief.md with the experience, references and constraints.
auteur context
```

You can also run `./auteur --project /path/to/Game context` from here. All relative arguments then resolve inside the game directory.

### Record a moment

The recorder currently targets **Unreal Engine 5.9 on Linux**, in a C++ project with one .uproject. Install the plugin, then build your game's Development Editor target with the editor closed. For example, for a project named Game, use the following commands. Set UE_ROOT to your local engine installation.

```sh
auteur install
"$UE_ROOT/Engine/Build/BatchFiles/Linux/Build.sh" GameEditor Linux Development -Project="$PWD/Game.uproject"
printf '15 +w\n158 -w\n' > walk.keys
auteur record walk.keys Takes/walk --ticks 300 --frames 120:180 --depth --audio
auteur inspect Takes/walk
```

The recorder starts a standalone play session on the default game map, sends keyboard events at 60 Hz and writes a trace plus selected footage. Video and audio need FFmpeg and ffprobe. Use `--null` without footage for a trace with no rendering. A take supports up to 18,000 ticks and 3,600 captured frames. The frame range excludes its end.

### Keep the design decision

For a project that exposes the relevant tags, attach `Mark.weapon` to the weapon and maintain `Read.phase=lift` during the wind-up. Keep a phase value on every tick. To observe a component, tag its owning actor `ObserveParts`. Use a recording that includes the full action and its end.

```sh
auteur pin windup Takes/attack --intent "Keep the weapon visible through the lift" \
  --rule phase=lift durations 2 --rule weapon@phase=lift clear 65
auteur notes
# After changing the level or camera
auteur check windup Reports/camera-02
```

Open `Reports/camera-02/review/index.html` for the synchronized comparison. The first rule allows two ticks of timing drift. The second requires a solid surface gap of at most 65 cm on every lift frame. Choose a tolerance that accounts for the object's pivot and size. A missing capture fails the visibility check. Depth alone cannot tell you if the silhouette, lighting or animation is convincing.

Use `auteur check windup Reports/camera-03 --against Takes/other` to check a recording offline, or `auteur compare Takes/one Takes/two Reports/pair` for a one-off comparison. Matching inputs allow measured comparisons. Physics and rendering can still vary. A pinned reference is a working baseline. Only the director approves creative decisions.

### Track a Blender asset

```sh
auteur asset Art/bell.blend --blender --delivery Content/Props/Bell.uasset \
  --rights "Modeled in-house, project-owned"
auteur audit
```

For trusted files, Blender runs in the background with automatic script execution disabled. The report lists evaluated meshes, bounding dimensions in meters, triangle counts, materials and missing file images. Register a delivery after exporting and importing it yourself. The audit checks source and delivery hashes and flags drift. WAV sources also get sample format and length metadata.

## How the team works

| Responsibility | Where it lives |
| --- | --- |
| Direction, references, constraints | Game repository, `Auteur/brief.md` |
| Builder and reviewer handoffs | Game repository, `Auteur/Handoffs/`, with evidence fingerprints |
| Asset history and working baselines | Game repository, `Auteur/Assets/` and `Auteur/Direction/` |
| Gameplay, lighting, physics and animation | Unreal project and source assets |
| Recording and mesh inspection | [Unreal](integrations/unreal) and [Blender](integrations/blender) adapters |
| Take validation, rules and offline player | [Review tools](review/keep.py) |
| Project data and agent access | [Core](core), [CLI](cli.py), [MCP](mcp_server.py) |

All operations run locally. Auteur makes no model calls. Agents bring their own reasoning and media capabilities. Keep disposable Takes and Reports out of source control. Pinned references include video and audio when present, so plan storage for those files.

Read the [two-agent workflow](docs/workflow.md), [development plan](docs/plan.md) and [contributor guide](AGENTS.md). Run `python3 -B -m unittest discover -v` for offline tests.
