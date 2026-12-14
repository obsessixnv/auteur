# Auteur

[Start a game with the local authoring MVP](START.md)

Auteur is a small Rust game engine for people who want to build games
with a coding agent. A game is a text world, TypeScript rules and input
recordings. The agent can change a value, run the game and measure what
happened. The human reviewer, called the director, sets the checks and
chooses which changes to accept.

[![Six blocks tumbling off the table in Topple](docs/milestones/night-3-films/topple-395.png)](docs/milestones/night-3-films/topple-highlight.mp4)

[Watch the five-second Topple replay](docs/milestones/night-3-films/topple-highlight.mp4)
or [look through the twelve games](games/). Everything in the examples
runs locally. The engine makes no calls to an AI service.

[Read the project plan](docs/plan.md) for the director's assessment,
the five current missions and the gaps that remain.

For a two-to-four-player session, see the [three co-op prototypes](games/PARTY.md)
and their [four-window instructions](games/PARTY.md#four-linked-windows).

## Build the command-line program

Start in the root of this checkout. Install Rust with rustup, a system C/C++
toolchain and Node.js with npm. The Rust toolchain file selects Rust 1.100.1.
CI uses Node 24. Node and the local TypeScript package are needed when
`eng` compiles source rules. A first build fetches the locked packages and the V8
library. Allow space for a full Bevy build.

On Ubuntu, the window and audio backends also need the development
packages `libwayland-dev`, `libxkbcommon-dev` and `libasound2-dev` with
`pkg-config`. Windows builds use the MSVC toolchain. Python 3 runs the
game checks and asset examples. FFmpeg is optional for MP4 output.

```sh
npm ci
cargo build --locked --workspace --bin eng
```

The program is `target/debug/eng` on Linux and macOS, or
`target\debug\eng.exe` on Windows. The commands below use the Linux
path. Run them from the repository root so the rule compiler can find
`node_modules`.

### Use a CI build

Open the matching CI run and download `eng-linux-x86_64` or
`eng-windows-x86_64` from its artifacts. Unzip the download. On
Linux, also run `tar -xzf eng-linux-x86_64.tar.gz` to extract `eng`
with execute permission. The Windows ZIP contains `eng.exe`.

The artifact contains the program alone. For the examples below, use
the same checkout as the build, run `npm ci` in its root and replace
`target/debug/eng` with the path to the downloaded program. The
[artifact checks](docs/decisions/0036-ci-artifacts.md) run on each
platform before upload.

## Make a playable game folder

Use the two [CI builds](#use-a-ci-build) from one revision. Put the
unpacked `eng` and `eng.exe` together in `target/runners/`. With the
author tools installed, run in the checkout on Linux or Windows.

```sh
target/runners/eng build games/topple/game.world --rules games/topple/rules --out target/topple
```

Take the whole `target/topple/linux` or `target/topple/windows` folder
to the player's machine. Open `game` or `game.exe` there. Space fires
a strong shot, 1 fires a weak shot, Escape closes the game. Keep
`data` beside the program. Players need system graphics and audio
support. They can play without a checkout, Rust, Node or a network.

For a quick test with a single local build, add `--target native`.
See [game packaging](docs/game-author.md#building-a-game-folder)
for assets, cutscenes, recordings and checks.

## Replay a game without a display

```sh
target/debug/eng live games/topple/game.world --rules games/topple/rules --inputs games/topple/strong.log
```

Enter these three lines, pressing Return after each.

```text
step 400
status
quit
```

You should see `outcome won 3` and `ok tick 400 hash 108ea1b9793880f0`.
Three boxes fell off the table. The engine takes 60 simulation steps per
second of game time. A tick hash lets you compare the same point in two
runs. The inputs describe what the players did, so the same starting
world and rules matter too.

To make the clip above from a longer play recording, run this command.

```sh
target/debug/eng highlight games/topple/game.world --rules games/topple/rules --inputs games/topple/session.log --out target/highlight
```

A graphics adapter is required for pictures. Look in `target/highlight`
for the selected tick range, 300 PNGs and, with FFmpeg, `film.mp4`.
This recording includes five quiet seconds at the start. The clip
covers ticks 337 through 636.

## Play in a window

```sh
target/debug/eng play games/menu/game.world --rules games/menu/rules --record target/menu.log
```

Click a switch, type a profile name and click Done. Escape closes the
window. The recording includes typed game data. Use `--inputs target/menu.log`
with `live` to replay it. For a puzzle, try [Crossfade](games/crossfade/).
For an audio game, [Echo](games/echo/) asks you to distinguish high and low notes.

Two players can run separate windows on the same machine. Start the
host in one terminal and the guest in a second.

```sh
target/debug/eng host games/hoist/game.world --rules games/hoist/rules --record target/hoist.log
target/debug/eng join
```

The host uses the arrow keys and Space. The guest can use controller
0 with the stick and south button. The host moves the crate horizontally
and the guest vertically. Both have to hold it. The socket listens only on
`127.0.0.1`, port 43179 by default. For two people sharing one keyboard,
use [the single-window controls](games/SPREAD.md).

## Change a world and review it

1. Read [Writing a game](docs/game-author.md). Copy a game to a working
   directory in this checkout. A world ends with `world.complete`. Leave
   any `.director` file with the director.
2. Open the copy in `eng live` or connect an MCP client to the same
   command with `mcp` in place of `live`. The MCP server uses standard
   input and output. It does not need a port.
3. Edit a value in the world. Run `sync` and `step 60`. Invalid files
   leave the running world intact. Use `judge 120` to measure constraints,
   or `film 120` to see the next two seconds.
4. Use `review 120` to compare the opening world with the file on disk.
   Both use the current rules. Open the returned loopback URL while the
   session is running. An approval or rejection creates a file in
   `review/records/`. A decision records what the director saw. It never
   edits a world, commits or publishes anything.

When two changes both pass, the agent can [file both options](docs/decisions/0027-decision-queue.md)
with measurements in `review/queue/`. The director's choice goes in
`review/choices/`. Use the tools with a trusted local project. The rule
checks help catch authoring errors and do not provide isolation for
untrusted programs.

## Verify the checkout

```sh
cargo test --locked --workspace --no-fail-fast
python3 games/spread2.py
```

The [current test report](docs/milestones/night-4-report.md) lists
passes, failures and work still to reach. The three-client test that
failed [on night 3](docs/milestones/night-3-report.md) now records all
four contacts after [a change to input handling](docs/decisions/0047-join-history.md).
The director's M5 film approval is still open. The [large-world traces](https://github.com/obsessixnv/auteur/actions/runs/48965784158/job/150609442914)
matched across Linux, Windows and macOS.

| To explore | Start here |
| --- | --- |
| Write or change a game | [Author guide](docs/game-author.md) and [TypeScript API](crates/script/api/engine.d.ts) |
| Try more recordings | [Four games and controls](games/SPREAD.md) and [Skywire](games/skywire/) |
| See what an agent built from one sentence | [First ten games](docs/milestones/night-4-authors/first/README.md) and [the same briefs with a revised guide](docs/milestones/night-4-authors/repeat/README.md) |
| Check a physical constraint | [Standing](scenes/stand.director) and [five steps](scenes/walk/) |
| Rebuild a model offline | [Local recipes](scenes/recipes/) and [shape provider](docs/decisions/0035-shapes.md) |
| Understand the engine | [Repository guide](AGENTS.md) and [decision index](docs/decisions/README.md) |
| See measurements and limitations | [Milestones](docs/milestones/) and [performance tables](docs/milestones/night-3-performance.txt) |
