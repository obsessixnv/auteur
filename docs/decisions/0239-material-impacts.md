# 0239. Directional material impacts and surface stains

Provisional, chosen unattended.

A contact gives an author a point, direction, surface normal and speed.
Keep the choice of material response in the [portable rules](../../authoring/impact/README.md).
The kernel has no knowledge of actors, weapons, damage, guards or anatomy.
The renderer can inspect the actual triangles of a visible wall even when
the collider is a proxy or has been disabled.

## Launch, history and compatibility

The new `w.effect` kinds take a world position and a nonzero, finite initial
velocity in metres per second. They share the eight-launch transaction
limit and [existing launch record](0061-effects.md). The last vector of
the record holds velocity for these four kinds. The first visible picture
is the one after the rule call.

| Kind | Lifetime, ticks at 60 Hz | Response |
| --- | ---: | --- |
| `pigment` | 3600 | Red liquid, wet marks, gravity-fed runs and drying |
| `water` | 120 | Translucent droplets and short-lived wet patches |
| `chips` | 75 | Tumbling fragments with one rebound |
| `hotmetal` | 45 | Incandescent trails with one rebound and cooling |

The [kernel](../../crates/kernel/src/effect.rs) keeps the newest 96
staining launches for their lifetime, extending to a complete tick
(at most 103). A guest's future reliable edits cannot evict older displayed
marks. Prune after commit so a rejected batch can still roll back by
truncating appended records. The same selection feeds the visible hash
and renderer. No particle, mesh or sound changes solver state.

Existing `dust`, `sparks` and [`spray`](0158-spray.md) retain their
encodings, durations and drawing code. The new names change the script
prelude and hence the rules revision checked on loading a progress file.
Preserve the previous executable with its saves. Follow the strict
[`upgrade-save` comparison](0159-save-transfer.md) for identical histories.
Adding a launch changes that tick's visible history. The separate
[`reearn-save` check](0230-reearn-checkpoint.md) covers an explicitly
requested fresh checkpoint comparison. Keep normal load checks intact.

## Drawing contract

[Flights](../../crates/render/src/effects/impact/flight.rs) start with a
seed derived from the recorded tick, point and velocity. The sampler
limits the incoming speed to 0.35–18 m/s and gravity to 40 m/s². Between
contacts it solves linear drag and gravity analytically. It sweeps chords
at 30 Hz and bisects the first contacting chord twice. At 60 Hz each
launch can contribute 84 liquid fragments, 29 water drops, 16 chips or
54 sparks. At overload draw only the newest 64 short material launches in
addition to the staining history. Original effects keep their existing drawing budget.

[Receiver geometry](../../crates/render/src/effects/impact/receivers.rs)
uses static, opaque boxes and rigid models in stable body order. Query the
full mesh in local space through a per-revision bounding volume hierarchy.
Cap the active set at 256 surfaces and one million triangles. Exclude
dynamic, skinned, deforming, masked, additive, unlit and camera-faded
surfaces. For collision-disabled pieces require local spans of at least
1 m and 0.35 m on two axes to avoid many animated props. Animated rigid
scenery outside these exclusions is a limitation. An edit or pose change
rebuilds trajectories against current scenery. Keep receiving surfaces
fixed when historical adhesion matters. The result can be rebuilt from
a cold frame, with no simulation or integration state in the cache.

A [deposit](../../crates/render/src/effects/impact/deposits.rs) covers at
most 32 receiving triangles in one mesh. Clip every polygon to the six sides
of a shallow projection volume. An isolated screen-space decal would not
supply the surface finish. These indexed meshes use a procedural thickness
and normal atlas, orientation from the tangential velocity, and a second UV
channel for continuously varying PBR roughness. Larger drops can run down
steep faces in projected gravity. Coverage stops at the edge of a receiving
mesh, including seams between separate models. At most five material
batches are drawn. Each kind of surface deposit has a 98,304-vertex cap.
Individual beads have no physical mass or effect on other bodies.

A visible launch works on its own. For a play window include
`world.particles impacts`, or `world.particles soft impacts` with existing
soft particles, to move the first shader and mesh preparation into the
opening hold. Zero-area triangles request each pipeline. An offscreen
draw at tick zero can do the same preparation. Existing projects keep
their startup path. A cold seek straight to a subsequent picture can
still pay the preparation cost.

## Sound

The portable helper can play author-supplied positional cues. The optional
[offline generator](../../authoring/impact/synthesis.py) makes 27 original
mono clips with seeded noise, decaying modes, droplet transients and
damped reflections. The generated option table and optional step and
swing calls use ordinary `w.soundAt`. Cue selection is deterministic.
A bad name aborts the same transaction. No sound device is needed for
the native mixer checks.

## Checks and measurements

Run from the repository root with the pinned compiler and a built player.

```sh
cargo test --release --locked -p kernel --lib effect::tests
cargo test --release --locked -p store --lib lighting::tests
cargo test --release --locked -p cli --test effects --test impacts
cargo test --release --locked -p render --lib effects
cargo test --release --locked -p render --test impacts -- --nocapture
python3 -B scenes/impact/check.py target/release/eng
target/release/eng profile scenes/impact/rig.world --rules scenes/impact/rules --ticks 300 --frames 150 --size 1280x720 --render pbr
```

On Linux the M1 601-hash trace matched the reference, repeat, restore from
300 and equal fork. The other input fork differed at 301. A 6,000-tick
run reached 6,812 ticks/s. All 206 old effects hashes matched the previous
executable. The new [CLI test](../../crates/cli/tests/impacts.rs) compared
595 displayed ticks and 267 after a late join, with exact restored state
from 300 through 600. The renderer pressure test built 145,025 vertices
from 160 retained launches in 42 ms on a cold CPU-only sample. The test
limits this case to 350,000 vertices and five seconds.

At 640 × 360 the [PBR check](../../crates/render/tests/impacts.rs) found
3,322 changed upper pixels and 2,893 lower pixels after both contacts.
Drying changed 3,091 and 2,887. Cold, reverse and repeated geometry matched,
and expiry returned the exact bare pixels. The sound check verified all
27 clips, 11 spatial onsets, matching complete stereo mixes and removal
of an authored replacement in isolation. A separate 620-tick combined
motion and architecture run produced 68 cues with peak −4.58 dBFS.

A second load test used the stone gate, a fixed camera, 1,280 × 720 PBR
on an RTX 3060 and four CPU cores. Launch one pigment event every other
tick starting at 60, alternating wall and floor trajectories, then finish
at 240. Timing includes 240 `profile` draws with readback. Separate muted
play runs used a private KWin virtual display and `--pacing summary`.

| Launches | Preparation | Profile mean / p95, ms | Opening, s | Worst play, ms | Skipped poses |
| ---: | --- | ---: | ---: | ---: | ---: |
| 0 | on | 7.13 / 8.20 | 9.42 | 21.31 | 1 |
| 1 | on | 7.53 / 8.45 | 1.81 | 21.56 | 1 |
| 16 | on | 9.28 / 11.19 | 1.74 | 20.01 | 1 |
| 64 | on | 13.19 / 20.97 | 1.69 | 19.82 | 2 |
| 1 | off | 7.95 / 7.78 | 3.03 | 398.50 | 8 |

The first run included cold driver work. Opening time varies with cache
state. Without preparation the worst skip was four poses at 61→66.
The virtual display exceeded the 16.67 ms interval budget even for the
control. The 64-launch profile also exceeded it at p95. These runs
establish costs on one machine. They do not establish steady 60 Hz play
on all hardware.

Remove the optional preparation setting, helper and material launches to
return an authored scene to the prior path. Keep executables and
revision-sensitive artifacts paired during any rollback.
