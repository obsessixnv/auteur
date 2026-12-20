# A tour of the native engine

Start in the root of a [built checkout](../BUILD.md#build-the-command-line-program). These examples use the native release binary directly. The [project tools](../START.md) wrap the same engine for generated projects.

[Watch Topple](milestones/night-3-films/topple-highlight.mp4) · [Local multiplayer](../fixtures/PARTY.md) · [Switchback](../scenes/story/switchback/README.md)

## Replay a game without a display

```sh
target/release/eng live games/topple/game.world --rules games/topple/rules --inputs games/topple/strong.log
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

To make a short clip from a longer play recording, run this command.

```sh
target/release/eng highlight games/topple/game.world --rules games/topple/rules --inputs games/topple/session.log --out target/highlight
```

A graphics adapter is required for pictures. Look in `target/highlight`
for the selected tick range, 300 PNGs and, with FFmpeg, `film.mp4`.
This recording includes five quiet seconds at the start. The clip
covers ticks 337 through 636.

## Play in a window

```sh
target/release/eng play games/menu/game.world --rules games/menu/rules --record target/menu.log
```

Click a switch, type a profile name and click Done. Escape closes the
window. The recording includes typed game data. Use `--inputs target/menu.log`
with `live` to replay it. For a puzzle, try [Crossfade](../fixtures/crossfade/).
For an audio game, [Echo](../fixtures/echo/) asks you to distinguish high and low notes.

Two players can run separate windows on the same machine. Start the
host in one terminal and the guest in a second.

```sh
target/release/eng host games/hoist/game.world --rules games/hoist/rules --record target/hoist.log
target/release/eng join
```

The host uses the arrow keys and Space. The guest can use controller
0 with the stick and south button. The host moves the crate horizontally
and the guest vertically. Both have to hold it. The socket listens only on
`127.0.0.1`, port 43179 by default. For two people sharing one keyboard,
use [the single-window controls](../fixtures/SPREAD.md).

## Change a world and review it

1. Read [Writing a game](game-author.md). Copy a game to a working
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

When two changes both pass, the agent can [file both options](decisions/0027-decision-queue.md)
with measurements in `review/queue/`. The director's choice goes in
`review/choices/`. Use the tools with a trusted local project. The rule
checks help catch authoring errors and do not provide isolation for
untrusted programs.
