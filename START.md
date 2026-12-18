# Make your first Auteur game

On Linux, follow [Quick start](BUILD.md#quick-start) through `npm ci` and the release engine build. From the repository root, create a game in a new directory. If Quick start already created this project, continue from its directory with `./game demo`.

```sh
./auteur new projects/two-bells-home
cd projects/two-bells-home
./game demo
```

The default template builds its Alpine scenery locally. A first run can take a minute. The demo plays a recorded pair from start to finish without touching your save. [Watch the trailer](docs/showcase/two-bells-home.mp4) for a shorter version.

## Give your agent the project

Open the generated game directory in your coding tool. New projects include a short [editing checklist](authoring/PROJECT.md) in AGENTS.md and a [reference](authoring/AGENT.md) in GUIDE.md. The same commands work by hand. Try this first request in the default project.

> Read PLAY.md and run `./game inspect --view brief`. Compare `./game inspect --case duo` with `./game inspect --case solo`. Which recording includes two retries? Run that case and report the retry ticks and the final score.

## Play Two Bells Home

Run `./game play --fresh` in the generated project. The first window can take a little while to appear. Use **Esc** to quit. For a silent window that closes itself after one second of game time, run `./game play --fresh --audio off --for 60`. Use `./game demo --audio off` to watch a full recording quietly. On a busy PC, try `./game play --fresh --size 640x360`. Add `--render judge` to inspect the simulation with simpler graphics. Both play and demo use PBR by default.

**Playing alone** — After the opening, tap **B** until the label reads SOLO. Tap **Space** in the yard for a guided walk. At the rack hold **E** to lift and add **W** to walk. At zero steps release W, then E. Use **R** to retry. At the tower tap **E**, **Enter**, or both during RING. Listen for the two bells after the score appears.

**Playing together** — Keep DUO selected. Amber can steer through the flags with WASD and hold Q for short steps. Stop beside Red facing the parcel. Red joins at the rack. Hold E and Enter to lift, then W and Up together to walk. Back up with S and Down. Release the directions at zero, then release the grips. Each player takes one bell at the tower. If the keyboard cannot register four keys at once, use solo or the second player's controller.

For a more demanding route, try [Clocktower](games/clocktower/README.md). Carry a swinging clock around a post, rescue a slipping partner and inspect the same attempt through the camera, contact and sound tools.

## Give your agent a bug you just played

Run `./game inspect --view brief` and look under `stage_starts`. In Two Bells Home, use `./game play --stage freight` to practice the lift without changing your campaign save. In [Lantern Run](#create-another-game), use `./game play --stage lantern --capture ../winch` to record a visit from the winch through the bells.

Start a fresh visit with `./game play --fresh --capture ../visit`. Play until the problem occurs and press **Esc**. Wait for Auteur to check the recording. It reports the number of matching states and a new project directory. Keep the original game open for comparison.

Open `../visit/project` in your coding tool and run `./game inspect --view brief` there. Use the name under `imported_case` in place of `visitor` if it was already taken. For example, after dropping the parcel, try this request.

> Check the visitor recording. Find the first input where either player let go during the carry. Show me what each player was holding. Try a fix on this copy, compare it with base on the same inputs, and check the other cases for regressions.

New launchers find the checkout in `projects/NAME`, `projects/NAME/project` and `projects/NAME/game`. For an older launcher or a copy elsewhere, run `export AUTEUR="$PWD/auteur"` at the checkout root before changing directories. Start your coding tool from that shell or set the same absolute path in its environment.

See [recording controls](authoring/AGENT.md#turn-a-window-recording-into-a-test) to start partway through a route or import an existing log.

## Give an agent a question about a film

Create a [Lantern Run trailer](games/clocktower/README.md#follow-a-lantern-run-performance) and open its local index.html. Enter frame **2159**. Choose **Pin a note**, type the question below and save the JSON.

> The tram arrived with three lamps. Where did the fourth come from? Show me the moment we earned it.

From the game directory, use the actual paths to the note and reel. The command works without a model.

```sh
./game notes ../feedback.json --reel ../lantern-cut --history lamps
```

The note points to picture 9166. The count reached four at picture 8625, between two shots. The history shows `in_original_reel: false` for that event. A retained [full film](games/clocktower/README.md#follow-a-lantern-run-performance) lets you cut a reply without rendering the game again.

To show the missing moment, cut a short reply from the original footage. The command includes your question on the local page. Open `../answer/index.html` and choose **Show change**. The frame number there belongs to the reply.

```sh
./game reply ../feedback.json ../answer --reel ../lantern-cut --reuse ../lantern-film --history lamps
```

To let a coding agent investigate, use this command as the local MCP server in your client. Start it in the game directory. The host chooses the note and the reel.

```sh
./game mcp --note ../feedback.json --reel ../lantern-cut
```

Ask the agent to read the note with `director_note`, answer it and say which parts the film actually shows. After editing a copy, add `--against base` if `base` is the saved version that made the film. The [project guide](authoring/AGENT.md#attach-a-comment-to-the-project-server) explains the optional original picture and audio and how to check the revised picture locally.

## Follow a mechanic through the game

From the project directory, find the shared parcel and follow the grip action through the helper, the lowering decision and the missed delivery sound.

```sh
./game find parcel
./game dependencies group:parcel
./game dependencies action:grab
./game dependencies function:letGo
./game dependencies value:lower_at
./game dependencies sound:miss
```

The index reads the active TypeScript symbols, extensions, controls, levels, worlds and timeline cues. It includes possible connections even if a particular playthrough never uses them. To name your own concept, add an optional top-level field like this one inside `auteur.json`. Earlier projects also support source queries without groups.

```json
"groups": {
  "cargo": {
    "description": "Load shared by the two players",
    "members": ["body:freight:4", "action:grab", "value:lower_at"]
  }
}
```

## Replay the grip experiment

Try this in a fresh project. You'll make a copy with a stricter grip, keep the original safe, and replay both on identical inputs. The project already contains the two input logs.

```sh
./game experiment ../strict-grip
cd ../strict-grip
```

In `extensions/grip/grip.ts` replace the function with this version.

```ts
function letGo(p: Player): boolean {
  return !p.held("grab");
}
```

Save the strict version. Then restore the original rule in the working files by copying it from the first project.

```sh
./game save strict
cp ../two-bells-home/extensions/grip/grip.ts extensions/grip/grip.ts
./game compare strict --case lift-00-slip
./game probe --baseline strict --case lift-00-slip
./game compare strict --case lift-00-clean
./game batch --baseline strict --cases 'lift-*' --jobs 3
./game trace --baseline strict --case lift-00-slip --event value:lower_at --radius 1
./game trace --case lift-00-slip --at 721 --radius 1 --values lower_at --body 4
# Optional on a machine with graphics support
./game review strict ../grip-review --case lift-00-slip --at 875 --radius 200
cd ../two-bells-home
```

Look for `preceding_input`, `first_values` and the two results. Amber releases at tick 720 and grabs again at 721. With immediate release the game has already scheduled a lowering motion. With grace it keeps carrying. On the clean route both deliver. Only state 1,316 changes.

Comparisons start at the beginning and check the recorded inputs and engine digest. A changed binary, missing take or modified baseline invalidates the comparison. Use `./game archive-engine ../engines` before rebuilding. See [how to use a saved engine](authoring/AGENT.md#keep-older-builds-playable).

## Review a change

Open `../grip-review/index.html` in a browser after the render. Step to picture 721 and look at the state and image differences separately. Listen to both mixes. Click a detail in the picture, add a note and export the notes file. From the project that rendered the comparison, verify the feedback against both runs.

```sh
cd ../strict-grip
./game notes /path/to/notes.json
# Replay to just before the slip, then control Amber while Red follows the recording.
./game takeover --case lift-00-slip --at 700 --player 1 --record takes/rescue.log
cd ../two-bells-home
```

## Edit a scene or a shot

In Two Bells Home, use `./game studio ../wave.html --case duo --at 401` and open the exported page. Drag to look around or step back one picture. Run `./game moment --case duo --at 401 --query 34` to read the measured pose of the waving forearm. See [replay inspection](authoring/AGENT.md#inspect-a-recorded-scene) or [try a captured wave](docs/milestones/arm-capture/measurements.md#reproduce).

Run `./game studio ../freight.html --stage freight --view 3d` or `./game storyboard ../shots.html --stage platform`. Open the HTML file locally, adjust one position or cue and export the proposal to `../change.json`. Both editors work offline. In 3D, select a model, then drag it to move. Hold Shift to change height. Switch to Colliders to inspect the fitted shapes. Omit `--view 3d` for a small top view. The source stays untouched until you apply the proposal.

```sh
./game save before-edit
./game apply ../change.json --dry-run
./game apply ../change.json
./game compare before-edit --case duo
# To reverse it, substitute the token printed by apply.
./game undo TOKEN
```

Regenerate the HTML after an edit. [Scene moves](authoring/AGENT.md#move-a-prop-or-camera) and [cue changes](authoring/AGENT.md#retime-an-event) use the same files whether proposed by a person or an agent.

## Direct the next change

Open the generated project in your coding agent. Both Codex and Claude have local instructions. For a first experiment try this request.

> Make the last two bell calls a surprise duet. Let Red play the first note alone, then require a chord. Keep the existing opening and delivery intact. Save the original, record a new winning take alongside the old one and show me the first changed moment. Leave me both versions to play.

Run these in the editable project with or without an agent.

```sh
./game inspect
./game save before-duet
# Edit rules/tower.ts here.
./game check --case duo
./game compare before-duet --case duo
./game build ../my-build
./game verify-build ../my-build/linux/game --cases duo
```

An old take can fail after an intentional rule change. Keep it as evidence. Run `./game play --fresh --record takes/my-run.log` and press Esc to finish. Add an entry under `cases` in `auteur.json` with the relative input filename, number of ticks and expected outcome. You can also edit worlds, levels, music, story and TypeScript directly. Read [the project guide](authoring/AGENT.md) for rollback and MCP. Add [your own checks](docs/extension-tools.md) to an extension for future agents.

## Make a playable ZIP

Run `./game release ../first-release` from the editable project. Auteur builds from a fresh extraction of source.zip, then unpacks the game and compares every recorded campaign against that copy. On Linux, open linux.zip and follow the enclosed README. Check report.json for omitted stage tests. Keep source.zip for editing. [Check what goes into each archive](authoring/AGENT.md) before sharing.

To test every save in one campaign, run `./game release ../relay --cases lantern --resume-all` in a Lantern Run project. To check a trusted extracted build, run `./game verify-build ../linux/game --cases lantern --resume-all`. The [restart report](docs/decisions/0131-local-release.md#restart-a-package-at-every-save) lists the exact stops in `reports[0].resume.chain`. A changed checkpoint can appear in `event_difference` even if every state matches.

When only some recordings reach a checkpoint, use `--resume-cases` with either command. For example, `./game release ../handoff --resume --resume-cases sever,bind` checks all Shroudtide campaigns and reopens the first save on each named route. Check [the restart selection](authoring/AGENT.md#verify-a-shipped-game) in `resume_plan`.

### Reopen a game from its source ZIP

Use a trusted copy of report.json. Extract source.zip beside it and inspect the supplied files. From your engine checkout run `./auteur verify-source /path/to/source /path/to/report.json` with your own trusted engine. Review `untested` before editing. The [release guide](authoring/AGENT.md#verify-a-shipped-game) explains which results this checks. With an older release you may see `missing_hashes`. Keep that limitation with your test results.

To keep working from the checkout, run `./auteur inspect /path/to/source --view brief`. To use a trusted extracted launcher directly, set `export AUTEUR="$PWD/auteur"` at the checkout root before entering the source folder.

## Create another game

Finish the [checkout setup](BUILD.md#quick-start) through the engine build. Night Service needs the engine during generation. Choose a starter and a new folder name from the repository root. Each produces a complete editable project. The scripts run locally. The agent can inspect the same rules, levels, media and recorded inputs you can edit by hand.

| Template | Start with | What to try |
| --- | --- | --- |
| `empty` | A camera, a rule and a smoke test | Define your first world and actions |
| `switchback` | A rolling mail capsule | Compare a win and a fall |
| `bells` (default) | Two workers carrying a parcel | Change grip forgiveness |
| `night-service` | [Six connected stages](games/clocktower/NIGHT.md) | Diagnose a [dropped clock](games/clocktower/README.md#reproduce-the-off-center-drop) or drive the last tram |
| `lantern-run` | [Deliver a fourth lamp](games/clocktower/README.md#add-the-optional-lantern-run) | Add an optional winch relay to The Night Service. Drive and hoist together through six gates, finish a handoff, or skip to the bells. |
| `night-crossing` | [A mountain tram](games/crossing/README.md) | Change wind strength and check the last safe braking tick |
| `firefly-junction` | [A tabletop railway](games/signal/README.md) | Set a switch, time the brake and reverse out of a wrong turn |
| `willow-mill` | [A waterwheel at dusk](games/mill/README.md) | Pulse the sluices, brake the axle and carry a firefly to three lanterns |
| `lantern-line` | [Both Firefly chapters](games/mill/LINE.md) | Save the train delivery and retry the wheel after dawn |
| `comet-cafe` | [A rooftop kitchen](games/comet/README.md) | Catch stars and block peppers |
| `fogline` | [A listening puzzle](games/fogline/README.md) | Follow the sound of the harbor |
| `slipstream` | [A card race](games/deck/README.md) | Change a card and replay the race |

For example, to watch the full co-op route and take control at the tram, run these commands in order. The first command generates both source games and their connecting stages. It can take a minute.

```sh
./auteur new projects/night-service --template night-service
cd projects/night-service
./game demo --case hoist
./game takeover --case hoist --at 4000 --player all --record ../ride.log
```

To start from an empty world, use `./auteur new projects/my-original --template empty` at the repository root. Follow **Stop on mint** in the generated PLAY.md to build a timing game with a keyboard or pointer and two replay outcomes. See `./auteur new --help` for the template names available in your checkout.

Projects under `projects/` are ignored by the engine's Git repo. Keep a separate backup or repository for your own game. If you move a project outside this directory, set `AUTEUR` to the absolute path of this checkout's `auteur` executable. Players only need the packaged executable and data directory on a machine with compatible graphics and audio support.

## What this build proves

Two Bells Home combines Auteur's Last Post, First Lift and bell-tower work with a new story, selectable solo assistance, a recorded walking guide, retry paths, grip forgiveness and a musical ending. It is a roughly one-minute scripted route through a local prototype. The approach and carry use separate scenes. The carry follows a straight lane. Manual steering and real-time performance still need player feedback.

For a reproducible check run `python3 -B -m unittest -v authoring.test_project` from the repository root. The [implementation note](docs/decisions/authoring-mvp.md) describes the project boundaries.

## Build an original game from the empty template

[Sunwake](games/sunwake/README.md) is a small co-op game with spring lines, shoals, crosswinds, a solo companion, authored sound, a saved checkpoint and a game-specific check. Press **C** to follow the crew or pull back to the full chart. [Watch both cameras on one crossing](docs/showcase/sunwake.mp4).

```sh
python3 -B games/sunwake/make.py projects/sunwake
cd projects/sunwake
./game play --fresh
```

[Moonwell](games/moonwell/README.md) is a deck game with two design panels. [Line Twelve](games/twelve/README.md) is a branching mystery with a switchboard, two callers and four endings. Both projects start from the same empty template.

```sh
python3 -B games/moonwell/make.py projects/moonwell
python3 -B games/twelve/make.py projects/twelve
./auteur branches projects/twelve --limit 100
./auteur play projects/twelve --fresh
```

## Build a tool inside a game

[Last Ferry](games/ferry/README.md) starts from an empty project. Help four people reach a boat, change the tide and inspect who gets stranded. A project-defined map connects the roads and houses to recorded rules. The player, test writer and agent can inspect the same turn. The example includes a misleading instruction that survives a balance change and a warning that arrives after the road has flooded.
