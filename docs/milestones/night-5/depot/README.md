# B4 · Lost property

[Watch the catalogue](../films/depot.mp4) · [Use an object](../../../../scenes/look/depot/README.md)
· [Measurements and visual review](report.md) · [Decision 0106](../../../decisions/0106-depot.md)

![All thirty props from the measured film](display.jpg)

**Sceptic's objection.** A repeated object on a handsome shelf could
earn a high score with no other art. In the [600 paired views](counter.txt)
the empty counter scored 83.93 and the occupied one 84.45. In
[eight of the 30 groups](coverage.tsv) the empty counter had the
higher mean. Measure what the object itself changes.

- The [36 imported models](inventory.txt) include 30 props with
  [107,100 triangles](issue.txt) and six surface panels. Ignoring
  colour, position, vertex order and scale on each axis gives 30
  different prop meshes. The [compiler](../../../../scenes/look/depot/join.py)
  splits real intersections. A detached camera lens was caught.
  A thin triangle at a seam on the scale gave an invalid tangent.
  Reject ill-conditioned splits before export. [30/30 handles joined
  and 30/30 floating ones failed](comparison.txt).
- Seed 60401 through 61000 picks 20 independent views per prop.
  Render each view with and without the object. Reduce the absolute
  RGB differences by area to 320×180. At least 2% of pixels must
  change by more than eight levels on average over the channels.
  [Every view held](coverage.tsv), minimum 6.2396%. This includes
  cast shadows. Inspect the sheet and the [written review](assessment.md)
  for identity and actual material quality.
- The [film](film.txt) scores 83.77/100 measured against the
  [shared proposal](../../../../scenes/look/depot/brief/look.md)
  and 82.64/100 with the written comparison. Each of the 30 shots
  averaged at least 78.17, above the 60 minimum. All 1,800 states
  matched windowless play. The average including capture was 31.6 ms
  at 1280×720. The first draw took over six seconds. The film runs
  at 60 fps. Live throughput needs a separate measurement.
- [Every object](drops.txt) fell from a different seeded position
  and rotation. An independently computed box gave the same 5,430
  hashes. The maximum absolute error at rest was 0.11536 mm against
  1 mm. The [first trial](rounded.txt) missed five after writing a
  halfway size in short decimal form. The [test](fit.py) writes
  the exact size in decimal so the engine rounds it once. The fit
  covers the entire bounding box. Hands cannot pass through an open
  handle using this collider.

The first film records the original surfaces at `7a34097`. The
[next collection](../round-5/moonline/) gave 15 hard goods their
own maps in both styles. Its [regression run](../round-5/moonline/regression.txt)
checks the current set with the original thresholds and the
archived film.

### Repeat

[The repeat run](repeat.txt) also reproduced both 600-frame MP4s and
the entire coverage table byte for byte.

From the repository root with Python 3, Node, FFmpeg and FFprobe,
build `eng`. Use a fresh folder under `target`. This checks the
rebuild against the committed kit, drops all objects, draws 1,200
pictures, compares headless and film hashes and checks the written
review against the exact MP4 kept here. Use the
[separate film command](../../../../scenes/look/depot/README.md#build-and-film-the-collection)
to record the long camera moves again.

```sh
ENG=target/release/eng bash docs/milestones/night-5/depot/verify.sh target/repeat-counter
```

One generation job, no new library. [Recipe](../../../../scenes/look/depot/sources/01.recipe)
records the service's missing seed and cost. A direct rebuild uses
the archived image. These scores are the agent's comparison with
its own brief while the director's reference folder has no pictures.
