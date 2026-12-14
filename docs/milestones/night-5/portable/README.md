# A game you can move

[Build a game](../../../game-author.md#building-a-game-folder) ·
[Launch Topple](../../../../README.md#make-a-playable-game-folder) ·
[Decision 0105](../../../decisions/0105-build.md)

## Does this ship all the tools along with it?

No. Each platform gets one native program and its own copy of game
data. The author needs both native engines for a two-platform build.
One invocation runs the normal script checks and writes the same
compiled rules, binding list and data manifest inside both executables.
The [game entry point](../../../../crates/cli/src/build.rs) loads the
data directory relative to the running program. A player can move the
complete directory, open the program and play offline. The operating
system, display, graphics driver and normal platform libraries are
still required. The optional movie export uses FFmpeg.

The executable itself is trusted. The hashes detect ordinary copying errors.
They cannot verify who made a build. Get the two engines from the same
trusted revision. The loader checks the architecture and format marker.
It cannot distinguish source revisions just from that marker.

## What breaks if the authoring machine goes away?

- [Linux native run](linux.txt) · [Test](../../../../crates/cli/tests/portable.py).
  22/22 Topple sessions, all 8,822 states including tick zero,
  12 wins and 10 losses. Two pinned recordings plus seeds 50001–50020
  with different timing, launch speed and lift. Every final state was
  distinct. Each run compared the whole hash stream and the game's own
  outcome against the author commands. The relocated game had an empty
  working directory, home and search path. The source program ran in
  a separate process with its normal tools.
  [Native Linux CI](https://github.com/obsessixnv/auteur/actions/runs/49208509557/job/151382453733)
  independently reported [the same results](ci-linux.txt).
  [Native Windows CI](https://github.com/obsessixnv/auteur/actions/runs/49208509557/job/151382454092)
  also [matched every replay](ci-windows.txt) and repeated it
  [after the test fix](../round-4/portable/recheck.txt).
  Both native tests were headless. See the [two-platform proof](../round-4/portable/README.md)
  for what was compared between machines.
- [Catalog](catalog-linux.txt) · [Test](catalog.py). Recorded
  inputs through all 12 games plus eight other worlds. 20/20 Linux
  builds and 14,597/14,597 states matched source. The seeds vary
  the time just beyond each performance. They supplement the 20
  different Topple inputs. Every game reported an outcome including
  the menu's `done 2` and the three four-player finals.
- [Import checks](imports.txt). The builder observes files opened
  by the same loader used in play. 20/20 seeded worlds reopened with
  identical content. The test included concurrent builds, a failed
  load, nested materials, animation, external buffers and sounds.
  If world loading moves to workers, the collector must travel with
  those jobs.
- [Rule tests](rules.txt). In an independent test, after deleting
  sources and compiler outputs from the fixture, a copied executable
  ran 20/20 sessions. A separate set recovered 20/20 programs.
  All 20,497 byte changes were rejected. Of 20,497 truncations, 640
  produced an explicit error. The other 19,857 looked like bare
  engines. [None loaded a partial game](../round-3/critique/torn.txt).
- [Bad builds and edits](refusals.txt) · [Test](refusals.py).
  20/20 syntactically valid edits to the world, controls, timeline
  and subtitle strings stopped launch before tick zero. Six further
  bad launches and 11 bad builds were refused. These included a
  damaged program, bad architecture, forbidden rules, links and
  an occupied destination. Existing data stayed intact. The clean
  controls before and after each reached `won 3` and matched all
  401 states and the full story trace.

## What about a real window?

[60 launches](windows-linux.txt) · [Test driver](sessions.py).
Seeds 85420–85479 used the same relocated games with no TypeScript
compiler on the search path and a fresh home and working directory
for each start. The script played in real 640 × 360 PBR windows and
then replayed the recorded inputs from source. All 9,111 observed states
matched the corresponding sections of 30,316 source states. Each take
had a distinct trace digest. The scripted inputs do not exercise a
person's keyboard, gamepad or speakers.

| Scene | Held | Window states | What the test checked |
| --- | ---: | ---: | --- |
| [Dispatch](../dialogue/README.md) | 20/20 | 6,202 | Czech answers, timed input, correct wheel motion and five of each ending. |
| [Signal](../signal/README.md) | 20/20 | 1,460 | Start at different stages of the character's performance. Silent. |
| [First Lift](../timeline/README.md) | 20/20 | 1,449 | Start at different cuts and during speech or a musical cue. |

All 40 sounding sessions produced samples on the ALSA file device.
The measured peaks were 0.616–0.654 for Dispatch and 0.030–0.381
for First Lift. All 20 silent sessions delivered no samples. This
checks the packaged playback path. The earlier [audio tests](../sound/README.md)
check which voice reaches which ear.

## Does the packaged scene look the same?

[Watch Signal](../films/signal.mp4) · [Output and SHA-256](capture.txt).
The 1,280 × 720 PBR film of the porter waving, pointing and sitting
was produced again from the relocated Linux release game. The 756
PNG files and the final MP4 match the earlier author export byte for
byte. All 756 states and every trace row also matched. The capture
averaged 30.2 ms per frame with a 3.26 second worst frame. This
includes startup and file output. It does not measure continuous play.

## Reproduce the local checks

Run in the checkout from a Linux terminal with a display. The programs
below take fresh destinations under `target`. The window
check uses local files and a paced audio sink. No speakers are needed.

```sh
cargo build --locked --release -p cli --bin eng
cargo test --locked -p store --test package -- --nocapture
cargo test --locked -p script -- --include-ignored --nocapture
e=target/release/eng
p=docs/milestones/night-5/portable
d=target/try-portable
python3 -B crates/cli/tests/portable.py "$e" "$d/topple"
python3 -B "$p/refusals.py" "$e" "$d/damage"
python3 -B "$p/catalog.py" "$e" "$d/catalog" --native
python3 -B "$p/sessions.py" "$e" "$d/windows"
```

For the film, follow the [Signal directions](../signal/README.md)
to create a dressed platform and render once from source. Use the same
platform folder at `$set` here. Compare the hashes, trace, individual
PNGs and MP4 with the original.

```sh
"$e" build "$set/game.world" --timeline "$set/show.timeline" --rules scenes/body/signal/rules --render pbr --size 1280x720 --target native --out "$d/onstage"
mv "$d/onstage/linux" "$d/Signal House"
"$d/Signal House/game" --film 755 --out "$d/film" --hashes "$d/drawn" --trace "$d/take.tsv"
```
