# Sonnenpass freight yard

A four-person steering course at a mountain cable station. The west
stairs and east ramp reach the same landing. A hinged door separates
the landing from a goods room. Two shipments of ten loose items sit
either side of the walking lane. Every body starts in the same place
for a given seed across all three looks.

Build in a fresh directory from the repository root. This uses
Python 3, Node, FFmpeg and the checked-in models and maps. Nothing
contacts a generator. One edition takes about 35 MB or less before
filming.

```sh
cargo build --release --locked -p cli --bin eng
s=scenes/look/yard
d=target/yard
python3 -B "$s/build.py" --out "$d" --style stylised --seed 51001
target/release/eng play "$d/yard.world" --rules "$s/rules" --keys "$d/play.keys" --view 9001 --render pbr
```

Walk with WASD, arrows or the left stick. Hold Shift or the west
face button to slow down. The local player controls yellow. To see the
full crew, run the four input streams and the four camera moves.

```sh
target/release/eng film "$d/yard.world" --rules "$s/rules" --inputs "$d/play.log" \
  --timeline "$d/show.timeline" --ticks 600 --size 1280x720 --render pbr --out "$d/film"
```

The exercise covers ordinary walking and turning on the flat deck.
The crew have no grab action here. The physics checks use rolling
loads on the ramp, stairs and door. They cannot establish that the
walkers can negotiate those routes.

Choose `semi-realistic` or `realistic` for the other finishes. Omit
`--style` to build all three under the destination, each in its own
directory. Each build copies the matching rig, receipts and models next
to the world. The TypeScript rule stays in [rules](rules/).

[Three films and the tests](../../../docs/milestones/night-5/round-5/yard/README.md)
