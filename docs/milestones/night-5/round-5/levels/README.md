# D4 · Switchback

[Play](../../../../../scenes/story/switchback/README.md) ·
[30 seconds of all three levels](../../films/switchback.mp4) ·
[Author format](../../../../game-author.md#connecting-levels-and-saving-progress) ·
[Decision 0112](../../../../decisions/0112-levels.md)

**Passed.** Roll mail over a blue envelope, touch the green receiving
apron, then deliver again in a new landscape. The first course has
bends, the second loses a bridge span, the last has two gaps. Stamping
saves the actual moving ball. Entry to a new course resets stamps and
pickups while keeping mail and bells. The last delivery wins.

### The sceptic's test

*You could save the course number, teleport to a marker and copy the
score. A prerecorded movie could hide the reset.*

- [Twenty independent routes](restart.txt) vary throttle onset, lane,
  turn timing, jump lead, release and optional pickups. Each made all
  three stamps, two exits and a win. Quit several ticks **after** each
  of those six events. Start a fresh process for each continuation.
  All 120 resumed at the earned tick. Compare every trace field with
  the continuous playthrough. Hash, position, orientation, values,
  controls, camera, sound and event must all agree. Each second stamp
  occurred at more than 3 m/s along the track.
- Omit the jump after that stamp. All 20 fell below the bridge and
  lost. The save stayed byte-identical to the one earned before the
  fall. From there all 20 recovered by changing the future, won with
  the correct scores (325 to 425), and finished with the same save
  as a first-try win. The comparisons above cover **57,424 rows**.
- [Force the issue physically](native.txt). Across three maps and
  20 seeds, 60 players jumped over the stamp and reached the exit
  without permission to leave. All 60 could reverse, stamp the letter
  and deliver. All 60 survived a two-second stop. All 40 who ignored a
  gap fell. With the three straight and three idle controls there were
  286 checks. Three exploratory reverse players missed 3, 19 and 1 of
  60 attempts. Steering into the Summit gate and allowing for speed lost
  on a post fixed the **player**. The rule and collision tests stayed put.
- [20 muted Linux windows](windows.txt) loaded the second stamp.
  All 910 resumed rows matched. Replaying the whole recording, including
  the part before the save, matched all 16,722 rows. Two offscreen
  renderers compared [690 PNGs and 552,000 stereo frames](pictures.txt)
  across those same 20 restores. The first picture includes the stamp
  burst and the sound starts at its correct phase.
- A [second game](forks.py) branches into two different visits to a
  shared world with its own dialogue and camera. [24/24](forks.txt)
  chose their reward and reproduced all 3,095 states. A `playing`
  status initially looked like an ending in code review. Only `won`
  and `lost` end navigation now. All 48 attempts to make simultaneous
  transitions or claim a stamp and a victory together failed.
- [200/200 invalid attempts](tamper.txt) kept the original bytes intact.
  Twenty supplied a genuine input history, correct state hash, rolling
  witnesses and recomputed checksum **one tick before** a real stamp.
  None could manufacture an event. Changing the score rule or a later
  map invalidated earlier progress. [4,160 shorter files](tests.txt)
  were refused. Anyone can record a new legal sequence of inputs.

### What the player sees

The [film](film.txt) is the PBR run with seed zero. A bell sounds on the
first lane. Pines gives way to cable cars at tick 508, then the red summit
hut at 1061. The ball scores 400 at tick 1706. All 1,800 states, including
the views, sounds and local clock in the trace, agree with a headless
run and a [native standalone build](native.txt). 1280 × 720 capture took
26.2 ms per picture on average, with a 1,027.7 ms worst picture. The
finished file runs at 60 fps. The first frame of a level is its initial
world. The rule draws its interface on the next tick. No human has
judged the controls.

### Portable games

The [integration test](../../../../../crates/cli/tests/level_build.rs)
moves a Linux game folder and removes its author files. All 20 cases
passed, 10 wins and 10 losses, with 1,718 complete and 846 resumed
states and 20 identical saves. [Four more window launches](package.txt)
checked the default save beside the game, another profile, the lost
attempt and a seek. [Build controls](damage.txt) include bad links and
a damaged later world. The [older runners](old-before.txt) originally
made folders that could not read the levels setting. A second loadable
marker now [rejects each older runner](old-after.txt) for a level game
and still allows the previous single-world format. All [22 Topple
runs](single.txt) and [damage checks](single-damage.txt) held. This is
Linux execution and Windows format checking. It does not claim a new
Windows execution result.

### Repeat from the repository root

Use fresh output directories. Each window takes focus. Film and
window commands need a working GPU. The inputs have no human timing
dependency. The published film log omits the 1,800 individual PNG paths.

```sh
cargo test --locked -p cli --bin eng -- --include-ignored --nocapture
cargo test --locked --release -p cli --test level_build -- --nocapture
cargo build --locked --release -p cli --bin eng
export ENG="$PWD/target/release/eng"
d=docs/milestones/night-5/round-5/levels
p=scenes/story/switchback
q=target/post-trials
python3 -B "$d/restart.py" "$q" --jobs 6
python3 -B "$d/restart.py" "$q" --windows
python3 -B "$d/pictures.py" "$q"
python3 -B "$d/tamper.py" "$q"
python3 -B "$d/forks.py" target/post-forks
python3 -B "$d/game_checks.py" target/post-controls --jobs 5
"$ENG" film "$p/pines.world" --levels "$p/game.levels" --rules "$p/rules" --inputs "$p/win.log" --size 1280x720 --render pbr --ticks 1799 --out target/post-film --trace target/post-film.tsv
"$ENG" build "$p/pines.world" --levels "$p/game.levels" --rules "$p/rules" --render pbr --target native --out target/post-native
target/post-native/linux/game --verify 1799 --inputs "$p/win.log" --hashes target/post-native.hash --trace target/post-native.tsv
cmp target/post-film.tsv target/post-native.tsv
cmp target/post-native.tsv "$q/00/full.tsv"
```
