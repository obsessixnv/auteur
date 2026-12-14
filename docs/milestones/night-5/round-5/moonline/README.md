# One line at the lost property counter

[Watch Moonline](../../films/moonline.mp4) · [Earlier Sonnenpass film](../../films/depot.mp4)
· [Rebuild the kit](../../../../../scenes/look/depot/README.md#change-the-style)
· [Picture comparison](report.md)

![All thirty objects on the new counter](finished.jpg)

The previous collection served a mountain station. An observatory
crew inherited the equipment. Keep the shapes and the room. Trade
walnut, cherry and petrol blue for silver birch, mulberry and mint.
Check [the proposed look](../../../../../scenes/look/depot/moon/look.md).
These are the agent's marks. There was no director reference image.

## Could the same props pass on a different shelf?

Yes. The [counter](counter.txt) alone scores 82.38 against 83.00 with
the props. The original 600 occupied and empty pairs differ by at least
6.3368% in each view and all 30 shot groups meet the B4 thresholds.
The [film](film.txt) scored 82.42 on the measurements and 82.00
with the written assessment. The display has no claim on the
director's taste.

Take away the whole counter for the second test. [Show the same
piece](studio.py) in a line of 36 isolated studios, twenty seeded
camera positions each. Use the same positions and the empty sky to
identify occupied pixels. Keep pixels with mean absolute channel
difference over 8 from the sky in **both** styles. At least 2% of the
frame must remain. Count a colour change over 12 on that foreground,
require at least a quarter changed and a mean change of at least 12
across the whole mask. The [comparator](difference.mjs) reads the
lossless frames before video compression.

- [720 of 720](differences.tsv) passed. The smallest occupied area
  was 5.24691%, on the snowshoe. The minimum changed fraction was
  99.73601%, on the moka pot. The smallest mean change was 33.53
  per channel, on the ribbed rubber panel.
- [720 stale pairs and 720 missing subjects](studio.txt) all failed
  the same conditions. All 720 repeated PNGs and the two MP4s matched
  byte for byte. All 720 states matched the headless run and both
  styles. The full counter film matched all 1,800 headless states in
  the two styles. Its 30.9 ms mean includes capture. One frame cost
  4.67 seconds at startup.
- [30/30 original drops](film.txt) still agree with the plain boxes
  through 5,430 states and 1,830 supported ticks. The [earlier
  additional misses](../../round-4/critique/drops.txt) remain open.
  A material change cannot fix the physics.

## A miss the score ignored

In the [first take](display.jpg) a knitted clock showed the time.
I gave 15 hard goods a [separate recipe](../../../../../scenes/look/depot/recipes/ware/finish.recipe).
A local program takes six mean colours from the selected atlas and
generates new timber, lacquer, metal and glaze maps from a seed.
[The first build](maps-before.txt) had the same relief in both
styles. Include the palette in the grain pattern and depth. The
[rebuild](rebuild.txt) now leads all 108 texture bindings to
changed maps. The 36 original binary meshes and original three
station maps [stayed identical](reports.txt).

![Final clock, ticket punch, coffee and cheese](detail.jpg)

The clock and plate are smooth. The espresso still looks like
blue ink. The change to the pictures barely moved the numerical
mark. Read the [assessment](assessment.md) as well.

## What was rebuilt

One saved request per style, [job 1](../../../../../scenes/look/depot/sources/01.recipe)
and [job 2](../../../../../scenes/look/depot/sources/02.recipe).
No service call during compilation. The service supplied neither a
seed nor a price. Reproduction starts at its archived PNG. The local
recipes carry actual seeds. A new arbitrary sentence without a source
is refused. Every model and all six panels in **this kit** were
reissued from their recipes. Older assets outside the kit and the
station walls have their own authors.

[Twenty additional sets](sequence.txt) vary every model's texture
placement seed. Within each set, change only one line. Require all
36 buffers to agree within the pair and differ from the default, and
all six material maps to change. Rebuilding the main set with different
worker counts, then switching back, must reproduce every byte.

Before the fix, `satin nickel` alone selected a whole theme. Of
[480 hostile inputs](selectors.txt), the earlier reader sent 232 on
to compilation and crashed on 26. The [new test](recipes.py) uses
20 seeded controls and requires 24 groups of refusals before any
map compiler starts. The two genuine input images also go through
the actual compiler. The checks cover identification of the local
source and accidental damage. They cannot authenticate the person
who wrote the receipt.

## Reproduce

From the repository root with the usual offline build environment.
Provide a fresh directory under `target`. The two films need a GPU
and FFmpeg. The last line repeats the [B4 gate](regression.txt).

```sh
cargo build --offline --locked --release -p cli --bin eng
export ENG="$PWD/target/release/eng" PYTHONDONTWRITEBYTECODE=1
h=docs/milestones/night-5/round-5/moonline
d=target/moonline-test
bash "$h/rebuild.sh" "$d"
python3 "$h/recipes.py"
python3 "$h/sequence.py"
bash "$h/studio.sh" "$d"
node "$h/difference.mjs" "$d"
bash "$h/film.sh" "$d"
bash "$h/counter.sh" "$d"
"$ENG" look docs/milestones/night-5/films/moonline.mp4 --against scenes/look/depot/moon \
    --review "$h/assessment.md" --out "$d/review"
ENG="$ENG" bash docs/milestones/night-5/depot/verify.sh target/sonnenpass-test
```
