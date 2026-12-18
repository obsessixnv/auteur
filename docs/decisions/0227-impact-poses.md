# 0227. Check reach on the picture where health changes

A first-time viewer of *The Last Toll* saw the mace head to the side
when the red hurt flash appeared. The sound and health change agreed.
To understand the hit we needed the poses and the reach of each part.
A state hash alone cannot tell an agent where a weapon was.

## Sampling

Allow `body:ID` in the [selected campaign trace](0223-input-responses.md).
The limit is 24 distinct entries including values. Append a `poses` column
only when requested. It holds each selected body present on that picture
in request order, with world position in metres and rotation as XYZW.
This includes static props, even when they have no collider. A removed
body has no entry. No transform carries over from the previous picture.
An older engine unable to supply these samples cannot run this check.

```sh
eng run scene.world --levels game.levels --rules rules --inputs takes/cut.log \
  --ticks 7238 --trace poses.tsv --hashes states --watch hits,health,body:213
```

## Measurement

```sh
./game impact-check --case cut --rise hits --watch health,ba --body 213 \
  --part shaft=0,0,.413,0,0,-1.859,.524 --part head=0,0,-1.861,0,0,-2.479,.836 \
  --target x,0,z --shape 0,.23,0,0,1.608,0,0 --radius 8
```

A part is a capsule with two endpoints relative to the body and a
radius. Equal endpoints define a sphere. Attach the target to a body
or supply its three world coordinates as values or constants. The
example uses an upright target. The two radii already include the
player's allowance.

Compute the minimum distance between the finite central segments and
subtract both radii. Include interior crossings, endpoint projections,
parallel segments and zero lengths. Report the signed distance on the
chosen picture, the first overlap within the window and the closest
sample with its time offset. The window stays inside one level visit.
Use a rising counter, falling health or a single picture. Each measurement
is independent. The event totals include examples beyond the output
limit. Missing samples are reported separately.

Replays use the same complete clock, held input and hash checks as
[playtime](../../authoring/playtime.py) and [input response](0223-input-responses.md).
A recording needs its original states. A case returns the digest of
the observed state log. Neither the hit rule nor the engine is modified
during measurement.

## The observed hit

In the original cut run, the selected trace matched the packaged game's
7,239 states. All three melee hits landed with the shaft alone.
Measured gaps in metres, rounded to the nearest millimetre, show the difference.

| Picture | Shaft | Head |
| ---: | ---: | ---: |
| 1,141 | −0.167 | 0.493 |
| 1,364 | −0.153 | 0.517 |
| 1,824 | −0.156 | 0.520 |

The ring run lost health at 956 with both parts clear. That damage
came from a wave. Inspecting all health losses as if they were melee
would have produced a misleading report.

The check measures sampled geometry against the author's chosen
envelopes. It cannot infer an attack's active frames, animation intent,
invulnerability, cover, the source of the event or movement between
samples. A rule can use different geometry or an earlier pose. Treat
a discrepancy as a reason to compare the recording, the rule and
the mesh.

```sh
cargo test --locked --release -p cli --test watch
python3 -B -m unittest authoring.test_impact_check authoring.test_playtime
```
