# Mara at First Lift

[![Mara lifts a mitten towards a cable car](mara.png)](../films/mara.mp4)

[Watch 11 seconds with sound](../films/mara.mp4). Look for a scuffed
boot during the turn, the knitted brim in the close-up and the sleeve
folding as the glove rises. The rail and the cable car are behind her
in the wide shot. Her face has a painted expression. Her shoulders
still look square in the close-up and both thumbs are inside mittens.
The gesture in this scene comes from the existing First Lift motors.

From the repository root, build and steer the same character on an
empty pad with the arrow keys, WASD or the left stick.

```sh
cargo build --locked -p cli --bin eng --example summit
p=scenes/body/porter
target/debug/eng play "$p/game.world" --rules "$p/rules" --keys "$p/play.keys" --render pbr
```

## Does the model decide the size?

[The world](../../../../scenes/body/porter/game.world) gives 13 bodies
a mass and a `bone` shape. It leaves out all their positions and the
joint anchors. [The glTF](../../../../scenes/body/porter/mara.gltf)
contains the upright skeleton including the crown, soles and hand
endpoints. The importer fits the solid parts and the attachment points.
The resulting body matches the hand-measured walker exactly. Other
rigs can use other proportions within this named standing hierarchy.
The controller has only been tested for movement at Mara's proportions.

```sh
cargo test --locked -p store --tests -- --include-ignored --nocapture
cargo test --locked -p render --lib -- --include-ignored --nocapture
p=docs/milestones/night-5/porter
python3 -B "$p/lengths.py"
python3 -B "$p/motion.py"
```

- [20 independent pairs of knee and elbow changes](lengths.tsv) moved
  1,846 vertices each. Neither the text world nor overall leg length
  changed. [The check](lengths.py) reads all 13 centres from the running
  engine, and 8 changed shapes and 14 changed anchors from the diff.
  Each case produced a distinct initial hash. Largest dimension or
  anchor error was 0.5122 µm against a 1 µm bound.
- [Import and live edits](store.txt) cover 20 sizes and placements,
  260 solids, 240 anchor pairs and 20 resizes with the hips fixed at
  the former default. All 21 changes to director-locked values and 20
  truncated models were rejected. A second keyword hidden in a number
  list formerly overwrote fitted values. All 60 variants now fail
  before the running world changes. [Import controls](reader.txt)
  include 23 malformed fields, 25 limb swaps and 20 each with a hole,
  bad inverse, bad weight, joint index or inconsistent seam.
- [Motor replay](motion.txt) compares all 36,915 states for 20 runs
  and 20 jump-and-climb courses with those from the original explicit
  dimensions. [The runner](motion.py) also checks an independent
  physics trace and the same motion judges as A2.
- [The actual drawn mesh](drawing.txt) stayed within 0.407 µm of the
  expected weighted positions over 80 motor poses on four bodies.
  The tests cover the original hiker spelling, UV splits and four
  coats sharing an atlas. Replacing one binding 20 times left three
  neighbours intact.

## Rebuild the model and film

[The recipe](../../../../scenes/body/porter/mara.recipe) supplies the
paint seed. [The tailor](../../../../scenes/body/porter/tailor.py)
defines the cut. It uses only Python's standard library. The first
scratch copy omitted the recipe and stopped with a missing-file error.
With the recipe beside the scripts [every byte matched](rebuild.txt).
The 6,856 triangles share 3,430 welded vertices. UV and tangent splits
bring this to 5,918 vertices in the renderer.

```sh
python3 -B scenes/body/porter/tailor.py
python3 -B scenes/body/porter/platform_take.py
s=scenes/body/post
d=target/porter-platform
for name in game control
do
  target/debug/eng run "$d/$name.world" --rules "$s/rules" --timeline "$s/intro.timeline" --ticks 660 --hashes "$d/$name.hashes" --trace "$d/$name.tsv"
done
cmp "$d/game.hashes" "$d/control.hashes"
cmp "$d/game.tsv" "$d/control.tsv"
for mode in pbr judge judge
do
  size=960x540
  if test "$mode" = pbr
  then
    size=1280x720
  fi
  out=$(mktemp -d "$d/$mode.XXXXXX")
  target/debug/eng film "$d/game.world" --rules "$s/rules" --timeline "$s/intro.timeline" --ticks 660 --size "$size" --render "$mode" --out "$out" --hashes "$out.hashes" --trace "$out.tsv"
  cmp "$d/game.hashes" "$out.hashes"
  cmp "$d/game.tsv" "$out.tsv"
  python3 -B "$s/framing.py" "$out.tsv"
done
set -- "$d"/judge.??????
diff -qr "$1" "$2"
```

On an RTX 3060, [PBR capture](film.txt) took **50.3 ms** per
picture, over the film budget of 40 ms. [Judge mode](judge.txt)
took 27.9 and 27.6 ms. These include image capture. The unskinned
control, fitted game and films gave identical hashes and traces.
All 661 judge PNGs and both MP4 files matched byte for byte.
[A third capture](repeat.txt) with the parser repairs matched too.
The pose and playback comparison is stronger evidence than a single
matching frame. It says nothing about budgets for a larger yard.
