# 0067. Measure the complete path from input to a 1080p picture

**provisional, chosen unattended**

Run [Jubilee](../../crates/cli/examples/jubilee.rs) from the root on
the target machine. A pass needs both mean and 95th percentile at
or below 1/60 s for 600 consecutive ticks at 1920 × 1080. Report
the slowest frame, the 99th percentile and the number of misses too.
The normal three shadow cascades, materials, sky and four animated
hiker skins are on. Allow setup and one settled frame at tick zero
before starting the clock. Report setup separately.

Include input lookup, the TypeScript rule, physics, the stage update,
drawing, GPU completion, the whole 8,294,400-byte readback and the
checks. A single worker hashes the pictures with one waiting slot.
Charge its last completion to frame 600. This measures a completed
offscreen frame, with no display refresh limit, PNG compression,
disk writes or movie encoding. Keep the existing film budget separate.

[Jubilee's scene generator](../../scenes/body/jubilee.py) adds 500
dynamic, collidable objects to four 13-part characters. An oscillating
load on each column pair moves its members under gravity. Check every
object's centre for motion above 1 mm and a coloured pixel at its
projected position on every tick. All 75 opposing pairs of balls must
meet. Every character must stay upright with both hands reaching
above the chest at some point. The rule can issue motor commands only.

Two cold films must reproduce all 601 PNGs including tick zero. To
guard against a stale frame, compare every timed frame and state hash
to a separate film using the same Rust build for both digest passes.

```sh
cargo build --locked --workspace --example jubilee
target/debug/examples/jubilee > target/jubilee.txt
target/debug/eng film scenes/body/jubilee.world --rules scenes/body/cheer \
  --inputs scenes/body/jubilee.log --size 1920x1080 --ticks 600 \
  --out target/jubilee-film --hashes target/jubilee-film.hashes
ffmpeg -v error -start_number 1 -i target/jubilee-film/tick_%06d.png \
  -f rawvideo -pix_fmt rgba - | target/debug/examples/jubilee \
  --compare target/jubilee.txt target/jubilee-film.hashes
```

Undo by removing the Jubilee example, generator, world, recording and
cheer rule. No world format or game code depends on this workload.
