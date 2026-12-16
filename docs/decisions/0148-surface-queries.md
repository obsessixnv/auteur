# 0148 · Let rules measure the nearest solid surface

Provisional, chosen unattended.

A suspension spring needs the distance to the road before the chassis touches it. A following camera needs to find a wall between its subject and its desired position. Previously the game had to reproduce the collision geometry in its rules or wait for contact.

## What the rule observes

`world.raycast(from, to, ignore)` asks for the first solid along a closed segment in metres. The result gives the stable body ID, distance from the start, point and outward normal in world space. A start inside the shape returns that body at zero distance with a zero normal. Ties use the smaller stable ID. A miss returns `undefined`. Invalid endpoints, including two points that become identical at physics precision, fail the rule.

Each call sees the same start-of-tick body poses as `world.body`. The rule can exclude itself and other parts by ID. Bodies with [collision off](0145-scenery-collision.md) are never candidates. The game decides what to do with the measurement. Reading one has no effect on motion, solver state or the hash.

## Implementation and cost

The kernel pairs the existing ordered poses with collision shapes. A conservative bounds check skips distant bodies. Avian casts against the remaining spheres, boxes and capsules using the same shape construction as simulation. The dynamic body poses come from physics. Reading their starting world file positions would be wrong after the first step. Each V8 callback can read only the current immutable frame. Returning from the tick removes access even if a rule threw.

On the reference Ryzen 7 PRO 2700, a 64 by 64 grid of 1.2 × 1 × 1.2 m static boxes at 1.25 m spacing ran 500 ticks per trial. Eight vertical rays ran from 2 m above each of the first eight boxes to 1 m below its top. The rule checked every ID, distance and normal. The local target was under 2 ms per simulation tick including rules. Two runs in reverse order measured the following time in milliseconds per tick, with other tests running.

| Version | First | Second |
| --- | ---: | ---: |
| Earlier build, no queries | 0.734 | 0.718 |
| New build, no queries | 0.868 | 0.818 |
| Eight queries, build all shapes at first use | 2.282 | 2.316 |
| Eight queries, build only nearby shapes | 0.938 | 1.016 |

This still scans the pose list once per ray and allocates shape information for games without probes. A large number of rays or many oversized colliders may justify a spatial index. The test measures simulation only.

## Inspect a recorded picture

The project CLI and MCP tool `raycast` open the chosen case and apply the original inputs to a fresh engine. They compare the native picture number and hash with the recorded trace. A saved baseline must also match its pinned engine and source bytes. This matters when an ID remains unchanged but an edit disables its collider. A pose hash alone can still match in that case.

Use `camera` and `look` for the active view and its aim, `x,y,z` for metres in the world, `body:ID` for a centre, or `body:ID@x,y,z` for a local point that rotates and moves with the body. The latter makes it possible to measure a particular wheel from a recording without reconstructing the vehicle rotation in a separate script. `--ignore` accepts a comma-separated list. A body at the start is included unless excluded explicitly.

For example, after generating the [crane incident](0146-collision-trials.md#reproduce-the-crane-incident), run these measurements from the repository root.

```sh
./auteur raycast "$lab/incident" --case rough13 --at 574 --origin body:3 --target body:24 --ignore 3
./auteur raycast "$lab/incident" --case rough13 --at 574 --origin body:3 --target body:24 --ignore 3,42
```

The first segment met cable link 42 at 1.2814 m. Looking past that link found lamp 24 at 1.5060 m. The hit pointed to its 0.01 m sphere in `scene.world`. After switching only the lamp's collision off on a copy, the same segment missed. Both pictures still had hash `e913e1c66d0d9260` at 574. The [controlled trials](0146-collision-trials.md) establish which edit changed motion at 575.

`hit.authored` is a location in the original stage file, if available. A shape and its dimensions come from the active simulation even when rules added or replaced a body. The command measures solid geometry only. For a potential framing problem use `sightline` over a range, then inspect the rendered picture.

Run `cargo test --locked --release -p cli --test raycast` and `python3 -B -m unittest authoring.test_raycast`. These checks cover a scene without a camera, local offsets on a moving body, a rule-controlled camera, creation and removal, a saved take, a stage-only case and a deliberately wrong reference hash.

## Verification and compatibility

`cargo test --locked --release -p kernel -p script --lib --test surfaces --test raycast` covers 1,105 segments against the live Avian colliders, exact ties, endpoint hits, rotated shapes, edited and restored worlds, interleaved rules and rollback. A strict TypeScript rule holds a falling box on four springs. Measuring the vertical velocity at the end of each tick left an 11 mm bias because gravity acts over six substeps after the single push. Damping the measured change in height instead brought the settled height within 5 mm of 1.2019 m. Both runs matched at all 181 states.

All seven Breakwater input logs matched the previous player at all 6,357 states. For Switchback, both builds reached Gorge at picture 508 with identical states through 515. A saved campaign includes the rule runtime revision. Adding this binding changes that revision. The new build refused the earlier slot without changing its bytes. The original build still resumed it at picture 508. Keep the player that created each existing save and use a separate slot for the new build.
