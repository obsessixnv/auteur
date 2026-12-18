# 0247 · Connect the court, crypt and upper walk

Provisional, chosen unattended on 18 December 2026.

The [architecture drawing](../../authoring/architecture/README.md#connect-the-levels) can declare walkable surfaces, obstacles, routes and sightlines. Author the opening, stairs and camera targets in the same metric frame as the stonework. Keep both ends of a shortcut physically present. The [district](../../scenes/architecture/district.json) is a separate example built around the original gatehouse at its existing coordinates. The [gate and observatory controls](0237-architecture.md) remain available for comparison.

## Construction

The warm rose window locates the court from the approach and the gallery. The right arcade leads past a repaired stair to a covered watercourse. Four rectangular groin vaults have continuous arc-length charts, diagonal ribs and engaged piers. The visitor crosses a grating, turns under an occupied building and climbs between old brick and later timber repairs. The chapel landing opens back toward the court. The upper return crosses the entrance at a second level, passes the open bay between two roofs and descends to a quay with a mason's hoist and handcart. The winch carries a replacement carved stone. The dressing uses stable item names and seed 371061.

| Path | Horizontal length | Work represented |
| --- | ---: | --- |
| `procession` | 25.857 m | Court, gate, 11 steps to the crossing and 7 steps to the chapel |
| `ossuary` | 61.547 m | 20 steps down, covered passage at −3.12 m, sloped culvert and 24 steps back to the crossing |
| `choir` | 73.791 m | 21 steps to the 5.10 m gallery, view back across the court and 30 steps to the quay |

There are 27 legs, three shared XYZ junctions and 29 inspection views. The central crossing at `[0,1.728,-19.993]` lets a visitor who has reached the chapel take the short stair home. The gallery branches at `[10.287,1.728,-20.471]`. Shared plan coordinates at different heights stay separate. Review views 18 and 20 at street level, 9 just before the descent, 11 in the crypt, 21 under the culvert, 16 and 22 above the court, 25 by the hoist and 26 beside the cart.

## Checks at build time

* Make a visible rigid body for each slab, pitched ramp, individual tread or unscalable barrier. A single placement drives both glTF and the native box. An existing flat floor can bind to a matching box. Four corners per surface bound the walk. The generated `navigation.ts` selects the nearest supported height within one step. It exposes exact treads and a smoothed pitch separately. Obstacle queries account for footprint, yaw and the actor's current level.
* Validate the named routes as a graph of explicit XYZ waypoints when `connected` is true. At each leg intersect three lines with the oriented surface footprints, each individual tread interval and the permitted height band. Require their union on each line to cover the leg. A centre-only check missed the edge of a narrow ramp. Station checks alone can step over a 4 mm crack.
* Compare the highest visible facet of the assigned supporting assembly in a ±0.1 m vertical probe with the collision height. Sample the centre and both sides no farther than 0.12 m apart. Resolve edges against the exported float32 triangles. Carry paving beds to the edge of a slab to avoid empty joints. The highest facet wins even when a hidden substrate exactly matches the datum.
* Clip all relevant triangles, including non-colliding ornament, against a rectangular corridor following the grade and extending one radius past each endpoint. Its lower edge follows the allowed step. Its top allows the maximum height by which a tread stands above the straight line between landings. Add `r × (√(1 + grade²) − 1)` to clear the rounded crown of a head moving along an incline. The corridor can conservatively reject a locally adequate opening. Test native blocker footprints separately at the stations.
* Project each landmark through the 16∶9 inspection lens. Record the first intersected triangle, source item, body ID, material, distance and normalized frame coordinates. An intended occlusion also requires a second hit on the landmark behind the named obstruction. For example, from view 21 the lid is 5.265 m away, with the fronton behind at 18.766 m. A missing target fails even when the lid is present.

The default district envelope is 0.40 m radius, 2.15 m tall with 0.32 m steps. These checks cover named corridors. Surface edges apply to point queries. A controller still has to test proposed movement, respect the actor radius, avoid obstacles and constrain its own camera. The compiler does not find paths, validate arbitrary off-route crossings or cover a weapon swing. Overhangs used by a physics camera need a native collision shape. The [combat](0238-motion-and-combat.md) and [follow camera](0252-follow-camera.md) studies exercise those additional concerns separately.

## Reproduce the inspection

Use Python 3.11 or later, the local TypeScript compiler and a release engine with `eng survey`. Set `AUTEUR_ENGINE` to select a compatible executable. Each output folder must be new. The small test suite includes a native 24-tread comparison, a pitched ramp, overlapping levels, oriented blockers, a 13 mm beam, an off-centre head clearance failure and an intentionally hidden landmark. The large fixture and renders are opt-in.

```sh
python3 -B -m unittest -q authoring.test_architecture authoring.architecture.test_navigation
python3 -B -m authoring.architecture build scenes/architecture/district.json target/district-low --blockout
python3 -B -m authoring.architecture build scenes/architecture/district.json target/district --jobs 3
python3 -B scenes/architecture/check.py target/district-low target/district-low-check
python3 -B scenes/architecture/check.py target/district target/district-check --pictures
cmp target/district-low/navigation.ts target/district/navigation.ts
"${AUTEUR_ENGINE:-target/release/eng}" profile target/district/scene.world --rules target/district-check/rules --ticks 3600 --frames 3600 --size 1280x720 --render pbr
```

Omit `--pictures` and the last command to run without a graphics adapter. [The inspection](../../scenes/architecture/check.py) runs [a moving first-person lens](../../scenes/architecture/route.ts) twice. At every tick it compares a native downward ray with the exact support callback within 1 cm. The lens travels 1.67 m above smoothed support. Static physics hashes exclude view motion. The inspection therefore checks the actual eye trajectory, return to court, elevation span and model coverage in six projected frames. Each of the ten fixed sights must find the expected first-hit body within one neighbour of the projected sample on a five-pixel grid. The build already tests the continuous ray through the exact item. Inspect `inspection.json`, `walk/tick_*.survey` and the optional PNGs.

## Measurements

On the development host the 21 CPU tests passed. The two builds passed 46 additional opening and support rays each. They shared all 126 support bodies across 19 surfaces, 113 individual treads, 79 obstacle bodies and a byte-identical TypeScript adapter. Both passed 4,149 support samples, 10 native sights and two matching 3,601-state walks. Tick 1 to tick 3,600 closed to 0.055 m. The lowest and highest sampled eye heights were −1.45 m and 6.77 m. The smallest measured fraction of the full district covered by geometry in the six walk frames was 70.7%.

| Build | Triangles | Model batches | Maximum measured height difference | Final native state |
| --- | ---: | ---: | ---: | --- |
| Blockout | 109,514 | 329 | 7.5 mm | `6fc0f6f19eddb248` |
| Detailed | 999,882 | 387 | 8.0 mm | `cae98aa55a970857` |

Two independent detailed builds compared byte for byte, including the geometry reports. The SHA-256 of `navigation.json` was `e46c8c500c097ee49a21748d72d35537ae09029095851cbdabc3f3cc3b6e0b43`. The engine was `62dc7287e6f358690a75aa9b0d330b914026828ad00846231992215471ccd878`.

The full 3,600-frame PBR walk on the RTX 3060, Vulkan driver 610.57.04, used 1280 × 720 offscreen readback. Preparation took 1.208 s for import, 0.671 s for renderer setup and 1.430 s for warm-up. Mean readback was 10.733 ms, median 10.597 ms, p95 14.050 ms, p99 17.077 ms and worst 28.044 ms at tick 469. The profile replays agreed at tick 3,600. These numbers include readback for the isolated moving architecture study. Full player timing with combat, weather and a different resolution requires a separate run.
