# Switchback

Roll the red mail capsule across three snow bridges. Pines teaches
the bends. Gorge adds a broken span under the cable cars. Summit
has two gaps and a tight turn between them.

Follow the [setup guide](../../../README.md#build-the-command-line-program)
and build with `cargo build --release --locked --workspace --bin eng`.
From the repository root, play with a local save.

```sh
p=scenes/story/switchback
target/release/eng play "$p/pines.world" --levels "$p/game.levels" --rules "$p/rules" --progress target/switchback.save --render pbr
```

- **Arrows or WASD** roll forward, reverse and steer. Release to brake.
- **Blue flags** mark the post. Roll over the envelope to stamp your
  letter and save a checkpoint. If you jump over it, roll back.
- **Space** jumps. Approach each gap at full speed and jump when the
  capsule reaches the yellow stripes.
- **Green flags** deliver stamped mail for 100 points and save the next
  stop. Each gold bell tile adds 25 points once. Mail and bells carry
  across bridges.
- **Escape** closes the window. After a fall, repeat the command to
  resume at the last save. Use a fresh filename for another player or
  to start over after winning. Cleaning `target/` removes these saves.

To watch a complete run without touching your save, add
`--inputs "$p/win.log" --for 1800` and omit `--progress target/switchback.save`.
[The other run](fail.log) misses the jump in Gorge.

[Rebuild the bridges, models and cues](build.py) with
`python3 -B scenes/story/switchback/build.py`.
[The recorded player](../../../docs/milestones/night-5/round-5/levels/game.py)
reads the same [route map](course.py).
