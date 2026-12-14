# What the third critic broke

An independent process reviewed `d3cd5a9..c55b3cb` with the local
engine at the tip of that range. It ran new inputs, edited assets and
examined both the tests and the results. It ranked Signal last.

## D3 · What happens two seconds after the film?

[Watch past the cut](../../films/missed-cut.mp4) · [Capture result](unsupported-film.txt)
· [The critic's first 20](before-signal.txt)
· [All 40 with the physical measurements](unsupported.txt).

In all 20 original performances the final frame showed a well seated
actor. When the clip stopped, the standing controller demanded straight
legs at once. The actor launched backwards. Within 44–51 ticks the
chest fell below half a metre. The recorded ending hid the failure.
The extra three seconds failed in all 40 performances including
the other set of starting conditions. The movie here begins at tick
695. The command ended at 755. The camera keeps rolling to 935.

The [extra check](after.py) keeps all cues exactly as authored and
leaves the bench in place. Keep the final seated pose under active
muscle control until there is a new intent. Support must still meet
all the original seated checks on every extra tick and in each
rolling second. The uninterrupted and seek runs must still match.
This is additional to the original six controls for each start.
At revision `c55b3cb` it exits nonzero.

```sh
cargo build --locked -p cli --bin eng --example gesture
p=docs/milestones/night-5/round-3/critique
python3 -B "$p/after.py" target/seat-end
s=scenes/body/signal
target/debug/eng film "$s/game.world" --rules "$s/rules" --timeline "$s/show.timeline" --from 695 --ticks 240 --size 960x540 --render pbr --out target/after-the-cut
```

## B3 · A mitten controlled by the shoe

![A triangle stretched from the raised hand toward the right boot](tear.png)

A [weight edit](gloves-before.txt) changed a region at the tip
of Mara's right mitten. The joint number remained legal, the
weights still summed to one, and the halves of every seam agreed.
All 20 edits got past the importer. At tick 149, edges of 17–38 mm
were 0.93–1.10 m long. All 150 hashes per edit matched the good
model. A picture is essential for judging a new skin.

The [gate](../../../../../crates/store/src/model/gltf/rig/binding/regions.rs)
now joins exact copies of a vertex across texture cuts. For each
joint both the positive weights and the weights at least 0.5 must
each form one connected region on this surface. It caught the same
[20 files](gloves-after.txt) by content digest. An [independent test](skin-failure.txt)
first reproduced the acceptance. The [rerun](skin.txt) refused 20/20
further regions on both sides at full weight and 20/20 at quarter
weight. The whole store suite passed 96 cases with no failures or
ignored tests. Connected weights can still be wrong. Keep checking
the moving skin.

```sh
cargo test --locked -p store --no-fail-fast -- --include-ignored --nocapture
cargo build --locked -p cli --bin eng
python3 -B docs/milestones/night-5/round-3/critique/gloves.py target/debug/eng
```

## C3 · What the lighting measurements show

The [hidden floor and awning tests](../../rays/README.md) support a
real diffuse bounce in each of 20 variants. The window comparison
samples 20 different moments from a single camera sequence. That
check is narrower. It does not show general aesthetic improvement.
Shadows lost detail and the agent's score went down from 78.45 to
76.64 against the same provisional brief. Keep both options. No
director verdict is implied.

## E3 · Two kinds of damage

The embedded game test cut a copy at each of 20,497 byte positions.
Zero shortened copies loaded a partial game. The original summary
overstated this. The reader gave [640 damage errors](torn.txt) and
19,857 plain engine results. A missing trailer can look like an
unpackaged author program. These results concern the appended payload.

Separately, every one of 20 cuts to the native Linux program left
enough of the original engine marker for the builder to treat it
as runnable, even with its executable segment gone. The critic
examined the files without running any damaged code.

The [reproduction](cuts-before.txt) supplied a shortened copy of the
actual debug build. [The repaired gate](short.txt) rejects 20/20 of
those cases. It checks executable segment bounds, entry and placement
of the format marker. [Header tests](segments.txt) cover 20 other
cuts and 20 broken entry points in each of ELF and PE. No damaged
program was executed.

[Both CI engines](runners.txt) came from [one revision](https://github.com/obsessixnv/auteur/actions/runs/49208509557).
The ZIP digests were checked against this repository's artifact records
before extracting either runner. The [paired build](pairs.txt) used
the release command once per game with both engines side by side.
The test read back every native byte, the appended program and
manifest, and each directory of game files. All 20 matched the
expected engine and each other's data. Both copies of Topple from
the repaired builder matched the outputs of the original engine
on valid input. The Linux replays matched 14,597/14,597 source
states. An identical program trailer does not prove a Windows run.

```sh
cargo test --locked -p cli --bin eng build:: -- --nocapture
cargo test --locked -p script --lib package:: -- --nocapture
p=docs/milestones/night-5/round-3/critique
python3 -B "$p/short.py" target/debug/eng target/debug/eng
python3 -B docs/milestones/night-5/portable/catalog.py target/runners/eng target/games-both
```

The first Python test expects a debug runner with its marker before
the first cut. The second uses a trusted pair from a matching CI run.
The [ordinary tests](../../portable/README.md) include controls that
restore the clean game after each class of failures.

## A2 · Losing balance on a restart

[The extra test](interruptions.py) retains the critic's original
inputs. The physical observer reads support each tick, measures both
hips and chest and checks the named judges. Compare every state with
a separate run of the engine. The additional `--fresh` uses new seeds.
Keep the [original movement trials](../exam/README.md) in full.

| Control stream | Before correction |
| --- | ---: |
| Hold a turn | 20/20 |
| Part of the stick range | 19/20 |
| Interrupt a sprint, then run again | 18/20 |
| Interrupt an ascent, then climb again | 16/20 |

In the [first measurements](pauses-before.txt), 91785 fell during
a second sprint. In 91788 the runner stayed up but drifted 65 mm,
past the 50 mm limit. In 93221 the climber stepped off the side of
the ramp and kept falling. The cause was visible only after a release
and restart, even though the earlier continuous climbs had passed.

```sh
cargo build --locked -p cli --bin eng --example summit
p=docs/milestones/night-5/round-3/critique
python3 -B "$p/interruptions.py" --jobs 3
python3 -B "$p/interruptions.py" --jobs 3 --fresh
```
