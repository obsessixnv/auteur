# From an idea to the first review

Use Python 3.11+, Unreal 5.9 on Linux and FFmpeg with ffprobe. Blender is optional for motion import. Run these commands from a directory for your games. Adjust the tool paths to your installation.

```sh
export PATH="$HOME/work/personal/auteur:$PATH"
export UE_ROOT=/mnt/ssd/UE_5.9
auteur new-game FirstLight --unreal FirstLight --idea "Pilot a rescue boat through the storm before the tide turns."
cd FirstLight
git init -b main
auteur build
```

The generated project starts on Unreal's empty Entry map. Create a level under Content, set the game and editor startup maps in Config/DefaultEngine.ini and add gameplay in Source. Omit `--unreal` for documents only. The command refuses existing paths. For an existing UE project, run `auteur init` and `auteur install`. If an installed plugin differs, review the source changes and update your game copy before rebuilding. No build products belong in Git.

## Brief both agents

Start separate builder and reviewer sessions in the game folder. Give both the following instruction.

> Read AGENTS.md, Auteur/brief.md and Auteur/plan.json. Agree on the first playable interaction and assign files in Design/Owners.md. The builder owns implementation. The reviewer first watches the full take at normal speed with the sound off, then listens with the picture and checks the player experience. Review recovery and transitions as carefully as contacts. Record a separate verdict for motion, sound and play. Keep the first milestone small until the director has played it.

Use `auteur context` for current direction and recent records. Use `auteur handoff motion lead "Check the recovery at tick 184" --evidence Art/recovery/performance.json` for a handoff. No command starts agents, spends credits, creates a remote or uploads media.

## Tell Auteur what success looks like

Replace the empty actions in Auteur/plan.json with project-specific tests. This example expects the game to change a continuous actor tag from `Read.engine=off` to `Read.engine=running` shortly after E is pressed. The second test observes retry after a loss. The game must maintain all measured state tags on every tick, even when inactive.

```json
{
  "min_seconds": 30,
  "actions": {
    "start": {"key": "E", "event": "engine=running", "within_ticks": 45},
    "retry": {"key": "Enter", "event": "state=playing", "within_ticks": 30}
  },
  "required_marks": ["helm"],
  "max_jump_cm": {"helm": 12},
  "scenarios": {"storm": {"AUTEUR_GAME_WEATHER": "storm"}}
}
```

Use Unreal key names from the recorded trace, for example SpaceBar and LeftShift. A key press must be followed by a transition into the requested state, including the same tick. The check needs a previous sample. This establishes timing, not causation. `Mark.helm` tracks an actor in world centimeters. To track a joint, attach a component to its socket, give the component that mark, and tag the actor `ObserveParts`. Only choose motion limits after measuring good performances. Deliberate cuts or resets can exceed a limit.

Use `--scenario storm` only for a staged test. The game reads the configured environment variables. Reserve AUTEUR_GAME_* for nonsecret test overrides. Ordinary captures clear that prefix. Other environment variables and hardcoded cheats are outside this check. Receipts store the named scenario and settings, project and binary hashes, Git head and changed paths if available, initial map and scalability values, and material usage warnings. Treat receipts as local project data. Pin replay refuses changed scenario settings. Replays use the current build.

## Record and review

```sh
printf '90 e\n1260 enter\n' > Auteur/Cases/intro.keys
auteur record Auteur/Cases/intro.keys Takes/intro --by lead --ticks 1800 --frames 0:1800 --audio --timeout 720
auteur coverage
auteur board Reports/first.html
auteur gate Takes/intro
```

An initial gate should report missing reviews. Coverage scans immediate take folders and lists actions observed across ordinary runs. A gate requires all configured actions in the **same** ordinary run, a continuous 60 Hz recording for the entire take, a recorded mix, the configured motion checks and independent reviews. A named scenario or a legacy recording cannot satisfy it. A tape is scripted evidence. Schedule separate human, gamepad and latency tests.

The board is an offline HTML snapshot that references the clips in place. Open it locally. Search for a take, mute it, step through motion and jump to a marked action or verdict. Generate a fresh filename after changes. Keep diagnostic clips even when they fail. An example of recording a finding follows.

```sh
auteur review Takes/intro motion fail --tick 184 --by reviewer --note "The wrist snaps to neutral while the wheel is still turning."
auteur gate Takes/intro
```

Use the **simulation tick** on the board. Review each of `motion`, `sound` and `play` with `pass` or `fail` after inspecting it. The latest verdict per area is bound to the exact receipt and plan hashes. Changing either requires fresh reviews. Builder and reviewer names must differ. These names are self-reported. The command cannot prove that someone watched or listened. Only the director accepts the result.

## Motion and sound

```sh
auteur mocap Art/recovery.bvh Art/recovery --scale 0.01 --rights "Our performer, studio session 12"
auteur motion Art/recovery Hips --start 30 --stop 48
auteur motion Takes/intro helm --start 180 --stop 190
auteur audition Reports/engine-test Art/motor-a.wav Art/motor-b.wav Art/motor-c.wav
```

Import trusted FBX or BVH files with one animated armature. Use 0.01 for BVH coordinates in centimeters and 1 for meters. Check the source scale. Blender saves the source rig and active action in performance.blend. Joint heads are sampled at 60 Hz into joints.jsonl in world centimeters. The active action and bone names are in performance.json. Bind or retarget to the game skeleton separately. The importer registers the source, rights and Blender delivery. Use `auteur audit` to detect source or delivery drift. The motion window excludes the stop tick. For foot slide, isolate a known planted interval before interpreting horizontal drift.

The audition command randomizes two to eight local sources, strips source labels and applies constant gain to copies. FFmpeg measures integrated loudness with a half-second silent tail only during measurement. Candidates must be within 0.5 LU of the common target and below clipping. Very quiet or short sounds can be unmeasurable. Open index.html, choose before revealing the key and retest the winner in a live mix. Keep reveal.json and the original files. No audio generation is bundled.

## Shared resources

On Linux, build and capture each take a per-user lock, shared across projects. Run external work with `auteur lock gpu -- blender ...` or `auteur lock build -- COMMAND`. Do not wrap Auteur's own build or record command again. Locks exclude cooperating jobs only. They do not monitor memory or stop unrelated applications. A minute of raw frames requires approximately 7.5 GB at 960×540, 13.3 GB at 720p or 29.9 GB at 1080p before compression. Allow additional room for depth and output.
