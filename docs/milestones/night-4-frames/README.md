# Jubilee at 1920 × 1080

[Watch the film](../night-4-films/jubilee.mp4) · [Read the measurement rules](../../decisions/0067-jubilee.md) · [See the code](../../../crates/cli/examples/jubilee.rs)

NVIDIA GeForce RTX 3060, Vulkan 610.57.04, Ryzen 7 PRO 2700. Each
numbered link opens 600 rows. The last three columns are the simulation,
drawing and total costs in whole microseconds. The total includes
verification. The summary uses the original nanosecond samples. The table
uses milliseconds. The pass limits were fixed before testing optimisations.

| Build and changes | FPS | Mean | p50 | p95 | p99 | Worst | Above 1/60 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [1 · dev, original](1.txt) | 72.60 | 13.774 | 14.450 | 16.132 | 18.764 | 23.962 | 22 |
| [2 · dev, reuse buffers](2.txt) | 75.11 | 13.313 | 14.115 | 15.916 | 16.304 | 20.268 | 5 |
| [3 · dev, shared geometry, failed](3.txt) | 76.67 | 13.043 | 13.512 | 16.698 | 16.943 | 19.546 | 35 |
| [4 · release, fixed order](4.txt) | 89.41 | 11.185 | 11.770 | 12.974 | 14.145 | 17.315 | 1 |
| [5 · release, fixed order](5.txt) | 92.48 | 10.813 | 11.668 | 12.811 | 13.573 | 16.974 | 1 |
| [6 · release, fixed order](6.txt) | 91.97 | 10.873 | 11.357 | 12.949 | 13.627 | 17.360 | 1 |
| [7 · release, final palette](7.txt) | 92.45 | 10.816 | 11.440 | 12.845 | 13.871 | 17.136 | 1 |
| [8 · release, final palette](8.txt) | 94.72 | 10.558 | 10.007 | 12.686 | 13.668 | 17.019 | 1 |
| [9 · release, final palette](9.txt) | 95.88 | 10.430 | 9.582 | 12.635 | 13.076 | 24.648 | 2 |
| [10 · release, centre comparison](10.txt) | 91.99 | 10.871 | 11.263 | 12.770 | 13.709 | 17.103 | 1 |
| [11 · release, centre comparison](11.txt) | 96.24 | 10.391 | 9.470 | 12.818 | 13.857 | 17.152 | 1 |
| [12 · release, centre comparison](12.txt) | 92.28 | 10.836 | 11.328 | 12.752 | 12.928 | 17.014 | 1 |

All 600 state hashes agree across all twelve runs. All 600 picture digests
agree within each palette. Rust's default byte hasher
can change between toolchains. The third run also failed the separate
[overlap regression](../../decisions/0069-instances.md). Both the draw
order and build profile changed before run four, so the improvement
cannot be attributed to either change alone.

The first palette failed the silhouette test. At tick 196 only 147
of 540 samples separated the first character from the empty stage.
The requirement was more than 150 per character on every picture.
Change only the four background colours and repeat the entire check.

![Tick 196 before and after the background change](panels.png)

Runs 7 to 9 cover the scene in the repository. Each had a late frame
at tick 600. Its total includes joining the hash worker. Run 9 also
had a 24.648 ms frame at tick 535 including 17.838 ms in simulation.
Setup with the settled initial picture took 1.402 to 1.465 s. This
measures offscreen frames. A desktop compositor, monitor or competing
workload can affect a window's rate.

## A bright foreground can hide every moving piece

The critic placed an opaque white panel between the camera and the
moving bodies. All 500 centres were still bright. [The stronger
check](../../decisions/0074-moving-centres.md) compares the same
pixel with and without the moving pieces. The [covered scene](../../../scenes/body/jubilee_cover.py)
fails at tick 1. Both pixels have RGB (211, 202, 202).

Runs 10 to 12 charge the extra comparison to every timed frame.
The smallest increase in any piece's strongest change was 92 levels
across 300,000 observations in each run. Setup took 1.427 to 1.522 s
including the empty stage. Only the final verifier join took each run
past the budget at tick 600. Every timed state and picture digest
matched run 7. A stand-alone two-frame reference film for the four
figures averaged 166.5 ms including startup.

## Check the result

Run from the root with a working graphics adapter and FFmpeg. Use two
new paths for the films. Keep the two hash files beside them.

```sh
cargo build --locked --release --workspace --example jubilee --bin eng
python3 -B scenes/body/jubilee_cover.py
target/release/examples/jubilee > target/jubilee.txt
for name in first second
do
  target/release/eng film scenes/body/jubilee.world --rules scenes/body/cheer \
    --inputs scenes/body/jubilee.log --size 1920x1080 --ticks 600 \
    --out "target/$name" --hashes "target/$name.hashes"
done
python3 -B scenes/body/jubilee_check.py target/release target/jubilee.txt target/first target/second
```

[The independent check](../../../scenes/body/jubilee_check.py) compares
all PNG bytes across two fresh processes, decodes the first set, checks
every timed picture and state, and renders the empty stage. It checks
the four characters for both visibility and motion in the finished
pictures.
