<p align="center">
  <img src="docs/showcase/auteur.svg" width="100%" alt="Auteur">
</p>

<h3 align="center">A PC game engine built for coding agents and the people directing them.</h3>

<p align="center">
  <a href="docs/showcase/two-bells-home.mp4"><strong>Watch the 27-second trailer</strong></a> &nbsp;·&nbsp;
  <a href="#quick-start">Quick start</a> &nbsp;·&nbsp;
  <a href="docs/game-author.md">Author guide</a> &nbsp;·&nbsp;
  <a href="https://github.com/obsessixnv/auteur/actions/workflows/ci.yml">Builds &amp; tests</a>
</p>

<p align="center">
  <a href="docs/showcase/two-bells-home.mp4"><img src="docs/showcase/platform.png" width="32%" alt="Red waves from the mountain station in the opening scene"> <img src="docs/showcase/delivery.png" width="32%" alt="Two players balance a parcel on their forearms"> <img src="docs/showcase/tower.png" width="32%" alt="The bell tower signals a gondola with a two-player rhythm game"></a>
</p>

<p align="center"><em>Two Bells Home &nbsp;·&nbsp; A short, playable co-op game made with Auteur and Codex.</em></p>

**Auteur gives your agent a way to play the game it just changed.** Describe a mechanic, edit the TypeScript yourself, or do both. Run a recorded player through two versions, find the first moment they disagree, then watch the result and decide which version feels right.

Use Codex, Claude Code or another coding agent that can run shell commands or speak [MCP](#connect-an-agent). Worlds, rules, inputs and story live in ordinary files. The engine runs locally and makes no calls to an AI service.

## What changes when the engine can replay a decision?

In [Two Bells Home](authoring/bells/PLAY.md), two sisters carry their father's bell to the last gondola. If one player lets go, the pair starts lowering the parcel. During testing, a release lasting just **one sixtieth of a second** spoiled the delivery.

> Can we forgive a one-tick slip and still let both players put the bell down deliberately?

We changed [one grip rule](authoring/bells/grip.ts) and replayed the same inputs through both versions. Here's what Auteur measured.

| Recorded input | Immediate release | One tick of grace | First different state |
| --- | --- | --- | --- |
| Amber loses grip for one tick | Dropped | Delivered | 721 |
| Both players release at the stand | Delivered | Delivered | 1,316 |

The second run is why we compare every tick. Both versions ended with a delivery, but the decision to lower the parcel moved by one tick. [Reproduce the experiment](START.md#replay-the-grip-experiment) with no graphics window or model subscription.

## Quick start

The commands below use the Linux project tools. Start with **Python 3.11+**, **Node.js with npm**, **Rust via rustup** and a C/C++ toolchain. See [platform requirements](#build-the-command-line-program) before the first build.

```sh
git clone https://github.com/obsessixnv/auteur.git
cd auteur
npm ci
cargo build --release --locked --workspace --bin eng

./auteur new projects/two-bells-home
cd projects/two-bells-home
./game demo
```

The demo plays a recorded pair from the opening scene to the final chord. Run **`./game play --fresh`** to take control. Playing alone? Tap **B** in the yard to select solo, then **Space** for the guided walk. [See the controls](authoring/bells/PLAY.md).

Prefer a smaller project? From the repository root, run `./auteur new projects/my-racer --template switchback` to start with a rolling mail capsule, three bridges and a recorded win and loss.

## Direct a change

Open the generated project in your editor. It includes local agent instructions, a typed [game API](crates/script/api/engine.d.ts) and recorded playthroughs. Try a brief like this.

> Give the last bell call to Red alone. Keep the delivery intact. Show me where the old duet stops working, then record a new winning take.

| From the project folder | What you get |
| --- | --- |
| `./game inspect` | Levels, rules, extensions and available test cases |
| `./game save original` | A local source snapshot with file and engine digests |
| `./game extend rhythm` | An editable, versioned TypeScript extension |
| `./game check --case duo` | A headless replay with score, events and measurements |
| `./game compare original --case duo` | Changed files, the first divergent state and nearby input |
| `./game play --fresh --record takes/new.log` | A new take from the beginning. Press **Esc** to finish |
| `./game restore original ../recovered` | A separate copy of the saved project |
| `./game build ../release-1` | A standalone game for your current platform |

Press **F8** during development play to leave a director note with the picture and replay state. Inspect the moment later through a live session. A matching state hash can't tell you how a scene looks or sounds. Use [film and review](docs/game-author.md) for that.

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

The project server exposes `inspect`, `check` and `compare`. For a live world, use `["world-mcp", "--stage", "freight"]` instead. Its tools can step the simulation, inspect bodies, sync edits, capture film and read director notes. Run `./game live --stage freight` for the terminal equivalent. Use trusted local projects.

For a smaller example of the engine API, [replay Topple, film a highlight and review a world edit](docs/cli-walkthrough.md).

## Inside Auteur

| Part | How it works |
| --- | --- |
| [Simulation](crates/kernel/) | Rust, Bevy and Avian run physics at 60 ticks per second, with or without a window. |
| [Gameplay](crates/script/) | TypeScript rules run in V8. State stays in the world so a rule can reload while the game runs. |
| [Authoring](authoring/) | Projects carry their own extensions, dependency versions, assets, controls, expectations and input logs. |
| [Review](crates/mcp/) | Agents can propose changes and submit measurements. The director can inspect films and choose between alternatives. |
| [Delivery](docs/game-author.md#building-a-game-folder) | Native game folders include compiled rules and assets. Players need no development tools or AI account. |

**Status · Early playable engine.** Local co-op, recorded input, cutscenes, audio, progress saves and native packaging work today. Network experiments run on loopback. Sprinting and restarting still show foot sliding in some trials. Internet multiplayer, Steam delivery and a longer commercial-quality game are goals.

Our aim is to let an agent extend the engine as a game grows while keeping earlier creative decisions playable and testable. Read the [project plan](docs/plan.md), [latest engineering report](docs/milestones/night-5-report.md) and [design decisions](docs/decisions/README.md).

## Build the command-line program

Rustup reads the [pinned toolchain](rust-toolchain.toml). CI uses Node 24. A first build downloads the locked packages and the V8 library. Allow space for a full Bevy build. The TypeScript compiler is required for source rules. FFmpeg is optional for MP4 export.

On Ubuntu, install the window and audio development packages first.

```sh
sudo apt install build-essential pkg-config libwayland-dev libxkbcommon-dev libasound2-dev
```

Windows uses the MSVC toolchain. The native CLI is `target/release/eng` on Linux and macOS, or `target\release\eng.exe` on Windows. The project launchers in this guide use a POSIX shell.

### Use a CI build

Download `eng-linux-x86_64` or `eng-windows-x86_64` from a [successful workflow run](https://github.com/obsessixnv/auteur/actions/workflows/ci.yml). Extract the ZIP. On Linux, run `tar -xzf eng-linux-x86_64.tar.gz` to preserve execute permission. For the Linux quick start, place the executable at `target/release/eng` in the matching checkout and run `npm ci`. You can skip the Rust build.

## Make a playable game folder

Use `./game build ../release-1` in a generated project. To build both Linux and Windows versions of a native example, put `eng` and `eng.exe` from the same revision in `target/runners/` and run from the repository root.

```sh
target/runners/eng build games/topple/game.world --rules games/topple/rules --out target/topple
```

Distribute the whole `linux` or `windows` folder. Keep `data` beside `game` or `game.exe`. [Packaging guide](docs/game-author.md#building-a-game-folder)

## Verify the checkout

```sh
cargo test --locked --workspace --no-fail-fast
python3 -B -m unittest -v authoring.test_project
ENG=target/release/eng python3 -B games/spread2.py
```

The authoring tests use the release engine. For more examples, explore [local multiplayer](games/PARTY.md), [a game built from one sentence](docs/milestones/night-4-authors/first/README.md), [offline asset recipes](scenes/recipes/) and the [engineering guide](AGENTS.md).
