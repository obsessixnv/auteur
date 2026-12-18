# 0262. Let a player session use both sticks

Provisional, chosen unattended on 18 December 2026.

The first gamepad trip through the district showed a problem that the
scripted camera tour missed. At the bottom of the stairs, the camera
kept its old direction during a sustained turn. A player needs to be
able to attempt the turn, notice the missed lock and try again. The
agent and the person playing the game need the same mapping from
physical controls to actions.

## Driving a playtest

Enable `./game player-mcp ../trip --pad --ticks 3600`. Use the usual
observation, handoff, recording, [audio](../../authoring/player.py)
and review tools. Add `--watch` only for an instrumented test. The
player sees the names of the physical controls. The game decides their
meaning in `play.keys`.

```json
{"lx":0,"ly":-680,"rx":310,"ry":0,"l2":0,"r2":501,"buttons":["pad_l1","pad_rs"],"ticks":12}
```

The [native command](../../crates/cli/src/levels/player.rs) for this
sample is `pad 12 0 -680 310 0 0 501 pad_l1 pad_rs` with `--keys`.
It holds that state for one fifth of a second. Each command replaces
the previous controls. A second identical command continues holding
them. Release before a second press. An absolute pointer stays where a
click left it, with its button released. The next mouse stroke clears it.
All moves respect the remaining tick budget and the 600-tick move limit.

| Control | Range |
| --- | --- |
| Left and right sticks | −1000 to 1000 per axis. Positive X points right and positive Y points down. |
| Left and right triggers | 0 to 1000. Zero releases. Positive pressure rounds to one of 225 live levels. |
| Directional pad | `pad_left`, `pad_right`, `pad_up`, `pad_down`. At most one per axis. |
| Buttons | `pad_south`, `pad_east`, `pad_west`, `pad_north`, `pad_l1`, `pad_r1`, `pad_ls`, `pad_rs`, `pad_back`, `pad_start` |

## Consistency

The [virtual device](../../crates/cli/src/play/controller/sample.rs)
chooses a raw stick deflection and trigger byte for each request.
[Window mapping](../../crates/cli/src/play/controller.rs) then applies
the normal dead zones, digital fallback, signed axes, seat selection
and conflict order. This prevents a test from issuing pressure values
the game could never receive from hardware. An unbound physical button
can be pressed, just as on a controller. Made-up button names fail.
Takeover filters the result by seat before stepping.

The participant report retains the original request, including requested
pressure 501 in the example. The input log contains the mapped pressure
502 when bound positively. The level may interrupt the hold at any tick.
An imported project keeps action types, times and media digests alongside
the ordinary recording. Full requests and images stay with the participant.

## Checks

```sh
cargo test --release --locked -p cli --bin eng -- play::controller levels::player
python3 -B -m unittest authoring.test_telemetry
python3 -B -m unittest authoring.test_player.Participant.test_gamepad_returns_pictures_and_imports_the_actual_rounded_trigger
```

Check all 2,001 positions on each stick axis, all 256 hardware pressure
bytes in both directions, every face and auxiliary button, an interrupted
hold, input errors before time advances and takeover beside an unchanged
first player. The last test needs a graphics adapter. It checks the
returned PNG and WAV, mapped actions, release and independent import.
A physical device, the window's poll rate, latency and the feel of the
controls still need a separate playtest.
