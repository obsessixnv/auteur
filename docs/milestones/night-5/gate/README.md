# B1 · From the recipe to contacts and pixels

[Watch the film](../films/enamel.mp4) · [Recipe](../../../../scenes/enamel/flask.recipe) · [World](../../../../scenes/enamel/show.world) · [Author instructions](../../../game-author.md#textured-props-and-fitted-boxes)

![Green enamel flask with a mountain print on a stand](show.png)

The local `enamel` provider spins a section into a mesh and paints
the enamel, the ribbed grip, rolled metal edges, mountain print,
wear and compass inlay. The 32 cm example takes an explicit
[rebuild](build.txt). Ordinary loading calls no provider. The
original has 3,456 triangles. Its accepted version has 1,800.
The fitted box measures 0.108 × 0.320 × 0.108 m. The 768 × 1024
maps are embedded in the glTF. The [bench](../../../../scenes/enamel/bench.py)
and [camera](../../../../scenes/enamel/rules/orbit.ts) live outside core.

## Sceptic's objection

*You could have drawn a picture on a cylinder, ignored two of the
maps, thrown away the back faces or used a guessed collider.*

1. [Twenty different sizes, poses, prints and budgets](suite.txt)
   all rebuilt byte for byte from the recorded prompts and seeds.
   The 0.216–0.405 m props retained every coordinate extreme,
   had each directed edge paired with its reverse and stayed
   within 1% of both surface area and enclosed volume. The largest
   volume difference was 0.928%. A second set of 24 curved sheets
   and an 80,000 to 20,000 face reduction exercise other geometry.
2. [Reconstruct the original surface](projection.txt) at every
   original texture coordinate, including vertices removed to
   make budget. The first calibration tilted some normals by
   26.6°. Check how well each edge collapse can reproduce the
   surface before accepting it. The [independent calibration](reconstruction.txt)
   put peak drift at 1.168 mm and 0.948° or less. The automated test
   requires less than 1.5 mm and 1°. A fold in a mirrored UV test
   drew each texel twice. The area oracle now counts both surfaces
   at its original tolerance.
3. Drop the fitted body onto a floor. A separate world declares an
   ordinary box and omits the model. All 3,620 states matched, the
   floor supported each prop for the last 61 ticks and the largest
   resting-height error was 0.014 mm. Replacing the art alone
   preserves simulation state. A file-only resize is refused when
   the director fixes the shape. Bad imports and refused syncs
   have individual messages in the [suite log](suite.txt).
4. [The GPU probe](gpu.txt) passed 20/20 on the RTX 3060. Compare
   each view with the unchanged floor to measure coverage.
   At least 16,000 pixels must differ by eight channel levels or
   more. Over the union of both silhouettes and their shadows,
   require at least 96% intersection and mean RGB error at most
   7/255. Worst values were 99.299% and 1.991/255 or less.
   Hold pose and geometry fixed. Replace one map at a time
   counting pixels that change by at least two levels. Colour,
   relief and roughness must affect at least 50%, 0.5% and 1%
   respectively. Minimum counts were 35,504, 8,454 and 30,726.
   Restoring the maps restored the original bytes every time.

| Seed 50502 | Source | Reduced | Flat colour | Flat normal | Roughness set to one |
| --- | --- | --- | --- | --- | --- |
| Same view | [Full](50502/source.png) | [Accepted](50502/accepted.png) | [Grey](50502/flat-paint.png) | [Flat](50502/flat-relief.png) | [Matte](50502/flat-polish.png) |

[Numeric summary](summary.txt) · [Film timings](film.txt) · [Trace and rebuild](direct.txt).
All 511 frames and the two MP4s matched. The moving view goes
above the cap to check the inlay. Mean time to draw and save a
1280×720 picture was 37.0 and 35.5 ms, including warmup.
The windowless simulation gave the same trace as both films.

## Limits

The collision proxy is a box. A hand approaching from a diagonal
can meet an empty corner. The surface reader supports one opaque
material, repeat wrapping, bilinear filtering without mipmaps and
the specified PNG subset. The reducer can refuse a tight budget
to protect the surface. The bench's paper trees and timber planks
still show jagged edges. No service generation, purchase or account
was used. The local rebuilds are deterministic compiler tests.
[Workspace Clippy](lints.txt) reports ten warnings in earlier,
unchanged files. A strict warnings-as-errors build still fails
there. There are no warnings on the paths changed this night.

[Decision 0093](../../../decisions/0093-textured-models.md) is
provisional, chosen unattended. To undo, use an explicit box
and an untextured mesh with its original recipe. The two direct
dependency edges are `png 0.18.1` (MIT OR Apache-2.0) and
`bevy_mikktspace 1.0.0` (Zlib AND (MIT OR Apache-2.0)).
Both were locked under Bevy already. Nothing awaits the director for B1.

## Reproduce from the repository root

```sh
cargo build --locked --workspace --bin eng
s=scenes/enamel
h=docs/milestones/night-5/gate
d=target/checked-prop
mkdir -p "$d"
target/debug/eng rebuild "$s/flask.recipe"
python3 -B "$s/bench.py"
cargo test --locked --workspace --lib --test models --test recipes --test store --test skins --test textures --test flask --test render --test sky -- --test-threads=1 --nocapture > "$d/suite.txt" 2>&1
cargo run --locked -p cli --example compare_materials > "$d/gpu.txt" 2>&1
python3 -B "$h/summary.py" "$d"
target/debug/eng run "$s/show.world" --rules "$s/rules" --ticks 510 --hashes "$d/direct"
for name in first second
do
  target/debug/eng film "$s/show.world" --rules "$s/rules" --ticks 510 --size 1280x720 --out "$d/$name" --hashes "$d/$name.hashes"
  cmp "$d/direct" "$d/$name.hashes"
done
diff -qr "$d/first" "$d/second"
```

## After independent review

The critic reversed groups of faces. The first importer accepted
17/20 damaged examples, including visible holes. Reversing all
3,456 faces let us see the back of the label through the front.

| Original | Turned inside out |
| --- | --- |
| ![Flask with a painted label](../round-1/flask.png) | ![The label appears backwards and the base is hollow](../round-1/reversed.png) |

Run `python3 -B docs/milestones/night-5/round-1/winding.py` from
the repository root. The [same 20 groups](../round-1/winding.txt)
and the fully flipped flask are now rejected at the first incorrect
face. All 301 existing models loaded with an unchanged combined
snapshot. [Independent Rust tests](../round-1/imports.txt) turn 20
more patches, reverse 20 vertex normals and try unsupported features
such as an emissive factor. [GPU tests](../round-1/gpu.txt) still
accept all 20 textured poses and measure all three maps separately.
