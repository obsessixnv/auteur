# 0015: Play mode: `eng play`

Status: **built** (item 5 of the director's second list). Date: 2026-12-11.

The director's line was `5. Play mode: eng play` and no more; the message ended there. What it was taken to mean is written here, so that it can be corrected: **a person plays a world in a window, with the keyboard, in real time.** Nothing else was added.

## What it does

`eng play <world> [--rules <dir>]` opens a window, draws the world from a view of the world file, and runs it at 60 ticks a second. Keys give named actions to player 1 (decision 0013). The rules run as they do everywhere else. Escape, or closing the window, ends it. The bar of the window shows the tick and, once the rules have reported one, the outcome.

| Option | Meaning |
| --- | --- |
| `--keys <file>` | a key table (below) in place of the built-in one |
| `--record <log>` | writes the input of every tick as an input log |
| `--inputs <log>` | plays a log together with the keys (a second player, or a session played back) |
| `--for N` | ends after N ticks; this is how it is tested |
| `--view ID`, `--size WxH` | as for `eng film` |

## The invariants

- **The simulation does not read the clock.** Play mode reads the machine's clock for one thing: how many ticks are due. A tick is the same tick as in `eng run`. So a recorded session, run again with `--inputs`, gives the same world tick for tick; the test compares the hashes.
- **A slow machine plays slower.** At most 5 ticks are run per frame of the window; ticks that could not be run are dropped from the count, not skipped in the world.
- **One source of truth.** The window draws the kernel's bodies with the same code that draws pictures (`render::Stage`). It holds no state of the game.
- **No Bevy types outside the render crate.** `render::play` gives the game the names of the held keys as text and takes back what to draw. The command line knows keys only as words.
- **Core knows no game.** The built-in key table names actions the four spread games happen to use; it is data in the command-line crate, and a game replaces it with a file.

## Keys

A key's name is Bevy's `KeyCode` in lower case with `_` between words, without `Key`, `Arrow` or `Digit` in front: `a`, `left`, `1`, `space`, `enter`, `shift_left`. A table is lines of `key action` or `key action=value`. One key may give several actions.

Order of choice: `--keys <file>`, else `play.keys` beside the world file, else the built-in table:

| Keys | Actions |
| --- | --- |
| left, A | `left`, `x=-1` |
| right, D | `right`, `x=1` |
| up, W | `up`, `forward`, `z=-1` |
| down, S | `down`, `back`, `z=1` |
| space | `jump`, `fire` |
| enter | `ok` |
| E, Q | `on`, `off` |

`x` and `z` are there so that a `driven` body moves with no rule. `topple` has a `play.keys` of its own, because its shot needs values (`power=110`).

## Dependencies

Bevy's windowing features, which the director approved: `bevy_winit`, `x11`, `wayland`, on the render crate only. Pictures (`eng film`, `eng review`) switch the window plugin off and need no display, as before. On Linux the build now needs the Wayland development files (`libwayland-dev`, `libxkbcommon-dev` on Ubuntu); CI installs them.

## Tested

`crates/cli/tests/play.rs`: on a machine with a display, `chase` is played for 200 ticks with a log; it must end within 30 s (it takes about 4), report `won 153`, and its record run through `eng live` must give the same hash as the window did. Without a display the test says SKIPPED, and a second test checks that `eng play` then fails with one clear line. Unit tests cover the key table and that a record reads back as the same inputs.

Not tested by a machine: real key presses. The path from Bevy's keyboard state to the key names was run by hand only in so far as the window opened and the log played; the director should press keys once.

## Rejected

- **Mouse and gamepad.** Not asked for. A pointer would be two actions with values (0013).
- **Several players on one keyboard.** The table gives player 1 only. A second player can come from `--inputs`.
- **Play over the network.** The host and client of 0014 are a library and a test; joining them to the window is the next step and was not in the list.
- **Drawing interpolated between ticks.** The window draws the last tick. At 60 ticks a second on a 60 Hz screen it is one tick per frame.
- **Sound.** There is none in the engine.
