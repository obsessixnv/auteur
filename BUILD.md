# Building with Auteur

**Status · Early playable engine.** Local co-op, recorded input, cutscenes, audio, progress saves and native packaging work today. Network experiments run on loopback. Sprinting and restarting still show foot sliding in some trials. Internet multiplayer, Steam delivery and a longer commercial-quality game are goals.

## Quick start

The commands below use the Linux project tools. See the [walkthrough](START.md) for a complete first session and the [engineering report](docs/milestones/night-5-report.md) for test results. Start with **Python 3.11+**, **Node.js with npm**, **FFmpeg**, **Rust via rustup** and a C/C++ toolchain. See [platform requirements](#build-the-command-line-program) before the first build.

```sh
git clone https://github.com/obsessixnv/auteur.git
cd auteur
npm ci
cargo build --release --locked --workspace --bin eng
./auteur doctor

./auteur new projects/two-bells-home
cd projects/two-bells-home
./game demo
```

The demo plays a recorded pair from the opening scene to the final chord. Run **`./game play --fresh`** to take control. Playing alone? Tap **B** in the yard to select solo, then **Space** for the guided walk. [See the controls](authoring/bells/PLAY.md).

For a longer route, use `./auteur new projects/night-service --template night-service` at the repository root. Run `./game demo --case hoist` inside the new project. [Choose a starter](START.md#create-another-game) for a card race, an audio puzzle or an empty world.

Prefer a smaller project? From the repository root, run `./auteur new projects/my-racer --template switchback` to start with a rolling mail capsule, three bridges and a recorded win and loss.

Run `./auteur doctor` after switching checkouts or prebuilt engines. In a project, `./game doctor` also compares its local rule declarations. A [build report](docs/decisions/0274-runtime-identity.md) shows the selected executable, source comparison and TypeScript installation. Set `AUTEUR_ENGINE` to a release binary built in a separate target directory. Keep an older engine with any recordings that depend on it.

## Direct a change

Open the generated project in your editor. It includes local agent instructions, a typed [game API](crates/script/api/engine.d.ts) and recorded playthroughs. Try a brief like this.

> Give the last bell call to Red alone. Keep the delivery intact. Show me where the old duet stops working, then record a new winning take.

| From the project folder | What you get |
| --- | --- |
| `./game inspect` | Levels, rules, extensions and available test cases |
| `./game find grab` and `./game dependencies action:grab` | Input bindings, source references and rule locations |
| `./game assets --query bell` | Referenced files, provenance and shared uses |
| `./game tools` and `./game tool grip.delivery` | Checks supplied by the game and their measurements |
| `./game save original` | A local source snapshot with file and engine digests |
| `./game versions` | Integrity of each saved tree and its required engine |
| `./game archive-engine ../engines` | A verified copy of the active executable for [later use](authoring/AGENT.md#keep-older-builds-playable) |
| `./game extend rhythm` | An editable, versioned TypeScript extension |
| `./game check --case duo` | A headless replay with score, events and measurements |
| `./game compare original --case duo` | Changed files, the first divergent state and nearby input |
| `./game experiment ../variant` | Independent editable project with a saved base |
| `./game batch --baseline original --cases 'lift-*' --jobs 3` | Six paired replays with state and presentation comparisons |
| `./game trace --case lift-00-slip --at 721 --radius 1` | States and inputs around the first missed grip |
| `./game probe --case lift-00-slip` | Separate trials filling each short input gap |
| `./game dialogue ../script.html --stage wire` | Edit dialogue with observed choice counts and checked text changes |
| `./game alternatives --case midnight --answers 9,10,11` | Rehearse combinations of accepted replies and check each resulting route |
| `./game branches --minimum 100` | Require an accepted answer on every declared dialogue choice across recordings |
| `./game moment --case duo --at 330 --query 3` | Measured body pose and authored source with contacts and camera |
| `./game studio ../replay.html --case duo --at 330` | Read-only 3D replay covering up to 60 pictures either side by default |
| `./game studio ../freight.html --stage freight` | Local top-down scene editor. Add `--view 3d` for imported models and colliders in a browser with WebGL 2 and DecompressionStream |
| `./game storyboard ../shots.html --stage platform` | Editable shot and cue times |
| `./game play --fresh --record takes/new.log` | A new take from the beginning. Press **Esc** to finish |
| `./game restore original ../recovered` | A separate copy of the saved project |
| `./game build ../release-1` | A standalone game for your current platform |

Run `./game verify-build ../release-1/linux/game --cases duo` to compare a relocated package against the source game on Linux. For a second trusted engine binary, use `./game qualify /absolute/path/to/eng --cases duo`. The [project guide](authoring/AGENT.md) explains the limits of each check.

A matching state hash can’t tell you how a scene looks or sounds. Use the [paired film review](START.md#review-a-change) to judge the result.

### Connect an agent

A shell is enough to use every project command above. For an MCP client, start the generated project's **`game`** executable over standard input and output. Replace the path with your own.

```json
{
  "mcpServers": {
    "auteur": {
      "command": "/absolute/path/to/projects/two-bells-home/game",
      "args": ["mcp"]
    }
  }
}
```

The project server offers [source navigation, replay analysis, sound checks and rehearsal](authoring/AGENT.md) alongside [extension checks](docs/extension-tools.md) and game-specific maps. Use MCP `tools/list` for the installed tools and argument schemas. Rehearsals use private copies. Use the CLI to keep a copy, publish edits or undo them.

For a separate playtest, connect a fresh client to `["player-mcp", "../attempt", "--keyboard"]`. Give it a goal and only this server. Each observation contains a rendered picture. [Finish and verify](authoring/AGENT.md#watch-a-fresh-player) before closing the session. A client with other tools or previous context might know the solution already.

For a live world, use `["world-mcp", "--stage", "freight"]` instead. Its tools can step the simulation, inspect bodies, sync edits, capture film and read director notes. Run `./game live --stage freight` for the terminal equivalent. Use trusted local projects.

For a smaller example of the engine API, [replay Topple, film a highlight and review a world edit](docs/cli-walkthrough.md).

## Inside Auteur

| Part | How it works |
| --- | --- |
| [Simulation](crates/kernel/) | Rust, Bevy and Avian run physics at 60 ticks per second, with or without a window. |
| [Gameplay](crates/script/) | TypeScript rules run in V8. State stays in the world so a rule can reload while the game runs. |
| [Authoring](authoring/) | Projects carry their own extensions, dependency versions, assets, controls, expectations and input logs. |
| [Review](crates/mcp/) | Agents can propose changes and submit measurements. The director can inspect films and choose between alternatives. |
| [Delivery](docs/game-author.md#building-a-game-folder) | Native game folders include compiled rules and assets. Players need no development tools or AI account. |

## Build the command-line program

Rustup reads the [pinned toolchain](rust-toolchain.toml). CI uses Node 24. A first build downloads the locked packages and the V8 library. Allow space for a full Bevy build. The TypeScript compiler is required for source rules. The `bells` and `night-service` starters use Node.js and FFmpeg to generate deck textures. MP4 export also requires FFmpeg.

On Ubuntu, install the window and audio development packages and FFmpeg first.

```sh
sudo apt install build-essential pkg-config libwayland-dev libxkbcommon-dev libasound2-dev ffmpeg
```

Windows uses the MSVC toolchain. The native CLI is `target/release/eng` on Linux and macOS, or `target\release\eng.exe` on Windows. The project launchers in this guide use a POSIX shell.

The [release build](docs/decisions/0229-small-release.md) strips symbols before the game description is embedded. Keep the executable that shipped with each game. For a separate release build with symbols on Linux, run `cargo build --config 'profile.release.package.cli.strip="none"' --release --locked --workspace --bin eng --target-dir target/diagnostic`. For line numbers use the development profile. Running a stripping tool on a finished game may discard its embedded description.

### Use a CI build

Download `eng-linux-x86_64` or `eng-windows-x86_64` from a [successful workflow run](https://github.com/obsessixnv/auteur/actions/workflows/ci.yml). Extract the ZIP. On Linux, run `tar -xzf eng-linux-x86_64.tar.gz` to preserve execute permission. For the Linux quick start, place the executable at `target/release/eng` in the matching checkout and run `npm ci`. You can skip the Rust build.

## Make a playable game folder

Use `./game build ../release-1` in a generated project. To build both Linux and Windows versions of a native example, put `eng` and `eng.exe` from the same revision in `target/runners/` and run from the repository root.

```sh
target/runners/eng build fixtures/topple/game.world --rules fixtures/topple/rules --out target/topple
```

Distribute the whole `linux` or `windows` folder. Keep `data` beside `game` or `game.exe`. [Packaging guide](docs/game-author.md#building-a-game-folder)

## Verify the checkout

```sh
cargo test --locked --workspace --no-fail-fast
python3 -B -m authoring.tests
# With graphics support and FFmpeg
python3 -B -m authoring.tests --rendered
ENG=target/release/eng python3 -B fixtures/spread2.py
```

The authoring tests use the release engine. Run both groups at once with `python3 -B -m authoring.tests --all`. To repeat an individual workflow use its full name, for example `python3 -B -m unittest -v authoring.test_layout`. For more examples, explore [local multiplayer](fixtures/PARTY.md), [a game built from one sentence](docs/milestones/night-4-authors/first/README.md), [offline asset recipes](scenes/recipes/) and the [engineering guide](AGENTS.md).

### Running archived workflow tests

The Linux job in [CI](.github/workflows/ci.yml) adds seven legacy
projects from [the last full catalogue](https://github.com/obsessixnv/auteur/tree/9cb816ff79d40639304e5190bb462dd814d4ee7c/games)
to a temporary checkout. The normal local suite runs without fetching
anything from that archive. Use a disposable checkout to reproduce the
additional compatibility coverage. Follow the sparse checkout and move
steps in the workflow before running the same authoring command.
