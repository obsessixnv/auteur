# 0178. Preserve game errors when a play window closes

Provisional, chosen unattended.

Bevy 0.20.1 gives the runner ownership of the app when `App::run` starts. It replaces the caller's app with an empty one. [Windowed play](../../crates/render/src/play.rs) previously read the final error from that empty world. A failed rule could close the window and print a successful but truncated recording.

Keep the first error in a single cell shared by the caller and the runner's non-send resource. On return, report that message. Also report an unsuccessful runner exit if no more specific message is available. The caller still records the completed input prefix on the ordinary path. The simulation order, [wall-clock guard](0109-alarms.md), event handling and user-initiated quit remain unchanged.

## Checks

Run `cargo test --release --locked -p render --lib play::tests`. Use a windowless Bevy runner to consume the world, publish two errors and request exit. Require the caller to receive the first message. Also exercise standalone runner failure and normal close.

For a native comparison make a single-level campaign named `road`, with one static box and a camera. Run eight ticks with a no-op rule, a rule that throws on local tick three and a rule whose tick three exceeds the existing wall-clock deadline. Place each rule alone in `rules/main.ts` and use the same commands for each case.

```sh
eng run scene.world --levels game.levels --rules rules --ticks 8 --hashes run.states
eng play scene.world --levels game.levels --rules rules --for 8 --record play.log \
  --audio off --pad off --render judge --size 640x360 --hashes play.states
```

The no-op runs must match all nine state hashes. The failures must name the rule, the district and global and local tick three. Require a nonzero engine exit and no success status. Check the engine child separately from the display server. Before this change the two direct runs rejected their bad rules. Both corresponding private window runs reported `ok tick 3` and returned zero.

With error retention enabled, both bad rules failed at tick three in both commands. The private play window reported the thrown message in one case and the 250 ms budget in the other. The guard observed 250.080 ms in that window. All four failed engine processes returned one. The two successful commands matched all nine hashes, ending at `52431a8d80e080d2`.
