# Five steps

Run from the root of the repository. The test builds the fixture from
[the standing figure](../stand.world), checks the physical rig against
that original and writes the generated world and director file under
`target/walk/`. The rule reads the limb offsets and timing from that world.

```sh
cargo test --workspace --locked --test walk -- --nocapture
cargo build --workspace --locked --bin eng
target/debug/eng play target/walk/walk.world --rules scenes/walk/rules --for 1260
printf 'judge 1260\nquit\n' | target/debug/eng live target/walk/walk.world --rules scenes/walk/rules
target/debug/eng film target/walk/walk.world --rules scenes/walk/rules --ticks 1260 --out target/walk/full
target/debug/eng film target/walk/walk.world --rules scenes/walk/rules --ticks 1260 --view 51 --out target/walk/feet
```

[The film](../../docs/milestones/night-3-films/walk.mp4) puts those two
views side by side. The two foot sliding judges use actual contact and
sole positions. The test also checks both sole heights every tick,
the actual order and distance of the steps, the pose of the torso and
the number of ticks with physical support. See [the gait decision](../../docs/decisions/0034-walking.md).
