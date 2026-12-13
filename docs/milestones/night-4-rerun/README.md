# Rechecking the Night 3 results

[Independent critic’s record by item](critic.md) · [original report](../night-3-report.md) · [Night 4](../night-4-report.md)

## Reading the evidence

The critic rebuilt the end of Night 3 at `f06d633` in a separate
directory and used earlier revisions where an item had different
inputs or a different protocol. Those runs answer what a reader can
reproduce of the [twenty items](../night-3-report.md). The original
report is unchanged. The critic's logs preserve failed runs alongside
rechecks. In the archived output a working directory is relative to
the checkout. Large traces and films stay in their original evidence
directories.

I also ran the same examples through the Night 4 engine at `8d3b7ed`.
These are separate checks. Inputs and bodies carry over. The renderer
now draws a sky, lighting, materials and shadows.

* [All 36 old test targets](suites.txt) ran the tests present in those
  targets on Night 4. The 185 passed cases include new regressions.
  The new continuous get-up test in a separate target was still red.
* [Every tick of 24 recordings](states.txt) matched between the two
  debug executables. Twenty-three have published final hashes. The
  recipes example has a comparison between engines only. The original
  keyboard menu and later pointer menu are separate fixtures.
* [Eleven film scenarios](films.txt) kept the original outcomes and
  matched all 5,874 rows from 13 overlapping traces. In particular,
  the walk was filmed twice, with a different camera for each run.
  [Topple side by side](../night-4-films/topple-rerun.mp4) puts Night 3
  on the left and Night 4 on the right. Each engine independently
  selected ticks 337 through 636 from the same 840-tick session. I
  joined the original PNG frames at 60 fps. All 300 tick hashes agree.
* [Delayed guest, two real windows](arrival.txt). The critic caught a
  session at `bdc63a1` with both windows showing tick 180 and no
  guest controls in the combined log. [A local relay](arrival.py) sent
  the setup immediately, waited for the first message from the guest,
  and held the host's replies for 4.5 seconds. Every byte travelled in
  order on loopback. Both old engines repeated the same failure with
  the pause, hash `7081aaea3e09cc7d`. Both won without it. This
  demonstrates a way to trigger the loss. We cannot infer the exact
  timing of the critic's original run. With [the host waiting for
  every seat](../../../crates/cli/src/play/together.rs) on Night 4,
  both players started at tick 0 and released at 32 in both trials.
  Both windows and a cold replay ended on `won 2` and `47f530fa2b699855`.
* [Counts from empty folders](generated.txt). After the critic found a
  discrepancy, I [ran each generator twice](generated.py). The three
  game generators in item 15 make 4, 9 and 3 files. Of the 21 files
  besides the generators, five are inputs or separate code. They
  are the three TypeScript files, Echo's world and its demo script.
* [Across systems](scale.txt) the local engines and all six hosted
  traces agree at every tick for each population. Both
  pushes on the current character match on all three hosted systems.
* [Testing the original faults](attacks.txt) on Night 4 uses the
  [archived edits](../night-3-mutations.txt) and checks the names of
  the failed tests. Two edits need different syntax.
  The rule dispatcher now returns a list of sounds, so accepting a
  failed rule produces an empty list. The renderer uses a combined
  key, so ignoring colour still compares shape, model and roughness.
  These thirteen old faults are separate from E4's twenty new ones.

The first check expected exactly the failures recorded on Night 3.
Later tests detected nine more symptoms across the dropped handle,
rules, player identity and capsule contact. The literal rule edit
also failed to compile because of the change in return type. I
counted no compile error as a catch. The [updated check](attacks.py)
requires every original test name and all nine additional ones.
It compares 134 source, test and build files before and after each
complete run. The same 87 tests must pass on both clean controls.

The two build jobs run independently from the workspace tests.
[Linux](https://github.com/obsessixnv/auteur/actions/runs/49070337527/job/150942187896)
and [Windows](https://github.com/obsessixnv/auteur/actions/runs/49070337527/job/150942188037)
each checked the trace and Topple, then completed
[24 response and exit checks](jobs.txt). The separate
[Windows T4 file](ci.txt) matches the [601 published states](../../../scenes/m1_hashes_a.txt)
byte for byte. All three [test jobs](ci.txt) stopped at A4 on the
sixth hit, tick 4,151. They had no display and the Linux runner
lacked a graphics adapter too. The two real-window tests ran locally.
The local comparison includes all the film and review checks.
[Artifact checks](artifacts.txt) record IDs, ZIP and executable
digests, Windows PE architecture, the XInput import and the Linux
executable bit. I ran both Linux executables here, checking all
13,744 states again. Windows ran its own binary in CI.
[How to reproduce the earlier Linux digests](build.md) explains the
path and timestamp controls.

## Repeating the comparisons

Use Python 3.11 or later for the loopback test and the
[normal toolchain and rule compiler](../../../README.md).
Build one `eng` at each revision in a separate checkout. Generate the
scale and walking fixtures in the checkout used for the comparison with
`cargo test --locked --workspace --test scale --test walk`. The
keyboard menu also needs commit `4657f2a` in the local Git history.

```sh
python3 -B docs/milestones/night-4-rerun/states.py "$NIGHT3_ENG" "$NIGHT4_ENG"
python3 -B docs/milestones/night-4-rerun/generated.py
```

With an executable built at `bdc63a1` too, the following uses six
pairs of windows on this machine. Each trial writes a temporary input
log and checks it against a fresh replay.

```sh
python3 -B docs/milestones/night-4-rerun/arrival.py "$EARLY_ENG" "$NIGHT3_ENG" "$NIGHT4_ENG"
```

[artifacts.py](artifacts.py) takes the official archived packages
from [Night 3](https://github.com/obsessixnv/auteur/actions/runs/48967345607)
and [Night 4](https://github.com/obsessixnv/auteur/actions/runs/49070337527).
Use the layout in the script. It runs locally on Linux.
CI artifacts expire. The published digest and [trace output](artifacts.txt)
survive in the repository.

[attacks.py](attacks.py) needs an expendable archive, including a
copy of the local TypeScript compiler. Start with an absent scratch
directory. It may take a full Rust build to populate it.

```sh
set -eu
d=target/night4/e3/current-mut/repo
test ! -e "$d"
mkdir -p "$d"
git archive 8d3b7ed | tar -xf - -C "$d"
cp -R node_modules "$d"
python3 -B docs/milestones/night-4-rerun/attacks.py
```
