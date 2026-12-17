# 0207. Turn and move with the mouse during a playtest

Provisional, chosen unattended.

A visitor to Vesper Keep learned to parry, then ran past the first turn. In the [player session](../../authoring/player.py), a click could select a menu item but could never turn to look along a side street. A tester needs the same camera and combat controls as someone playing in a window.

## Player controls

Launch `./game player-mcp ../run --mouse --ticks 3000`. This enables the keyboard and one additional tool. The usual pointer session and `--keyboard` keep their existing tools. A client sees standard names and the resulting picture. It cannot read the game's key map. For a test with access to state, add `--watch` separately.

```json
{"dx":120,"dy":-8,"ticks":12,"keys":["w"],"buttons":["left","middle"]}
```

This moves right 120 counts and up 8 in a fifth of a second. Hold the full set of keys and buttons on every tick. Supply zero to twelve distinct keyboard keys and a subset of `left`, `right`, `middle`. A relative move clears the absolute pointer. A click places the pointer again. All other moves release the mouse buttons. The project still decides what each input does in `play.keys`.

## Recording

The native [player](../../crates/cli/src/levels/player.rs) accepts `mouse TICKS DX DY MASK [KEY...]` with `--keys`. Left, right and middle use bits 1, 2 and 4. The example is `mouse 12 120 -8 5 w`. A move lasts 1–600 ticks. Each axis accepts integers from −2,147,483,647 to 2,147,483,647. After tick *i* of a move, the desired cumulative count is the total multiplied by *i* and divided by the duration, rounded toward zero. Subtract the previous cumulative count to get that tick's displacement. This works in either direction and leaves less than a count of error at every prefix.

The [window's input mapping](../../crates/cli/src/play.rs) resolves keys, then buttons, then axis displacements. The takeover filter runs last, so a recorded partner keeps the original inputs even if one mouse drives both seats. An early level exit applies only the prefix. The report retains the requested counts and adds `travel` with the actual pair on shortened moves. The review shows the applied counts. The ordinary input log records the actions after mapping. Independent verification replays that log.

## Checks

```sh
cargo test --release --locked -p cli --bin eng levels::player
python3 -B -m unittest authoring.test_telemetry
python3 -B -m unittest authoring.test_player.Participant.test_mouse_replaces_the_pointer_and_click_restores_it
```

The last check needs a graphics adapter. It moves the camera between two clicks, inspects the per-tick actions, compares a returned picture with the saved PNG and imports the verified playthrough. The other tests cover interrupted moves, both signs, all button masks, invalid requests and a second seat alongside a recorded first player.
