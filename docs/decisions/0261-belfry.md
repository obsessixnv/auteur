# 0261 · Couple a cast bell to its clapper

Provisional, chosen unattended on 18 December 2026.

A focal object at the top of the chapel stair needs to hold up on approach, at arm's length and in motion. Use the same [architectural construction tools](0237-architecture.md), standard glTF mounts and ordinary world values. Supply a [portable bell module](../../authoring/belfry/README.md) and a [separate studio](../../scenes/belfry/make.py) for close inspection. The host chooses how to trigger the pull and how to light the chapel.

## Form and movement

The bronze section starts under the crown, follows the hollow mould to its rolled striking edge and returns along the waist. The profile closes at the top. An open clevis carries a swivelling iron clapper. A forged key passes through six lifting loops below an oak headstock. Two bearings carry the axle out to a spoked wheel. A three-strand pull rope winds over its groove and finishes in a bound grip. The ring of waves, split-beard mask, crest, enamel details, studs and rivets are physical relief. The casting map follows the arc length on both inside and outside, including chased grooves, punched edges, oxidation and two bright wear patches where the iron hits.

The [mechanism](../../authoring/belfry/dimensions.py) measures the angular stop by solving for tangency between the spherical clapper and the nearest inner profile segment. The ball radius is 0.123 m. Its centre hangs 1.034 m below a pin 0.51 m under the axle. Relative travel reaches approximately ±0.435855 rad. The tangency lies at radius 0.527876 m and Y −1.364949 m relative to the axle in the bell frame. The same contact geometry locates the wear marks and the positional sound.

Integrate the signed frusta in that section to estimate the shell's gravitational moment and inertia about X. Represent the clapper as a shaft plus a solid ball. Use absolute pitches `a` and `b` and a mass matrix with off-diagonal term `coupling × cos(a − b)`. The moving pin couples the two pendulums. Each fixed tick advances eight semi-implicit steps with gravity, axle damping, relative bearing friction and an optional smooth torque pulse. At a stop, apply a relative angular impulse with restitution 0.32. A padded travel limit caps the shell at ±0.54 rad. The pose at impact drives the positional sound even if rebound begins in the same tick.

All live state stays in the world. The [rule](../../authoring/belfry/ringing.ts) drives the relative movement through native [mounts](0153-mounted-models.md). A slide carries the pivot along the shell's arc while the clapper turns independently. The [free end of the rope](0203-span-travel.md) and handle travel together by wheel radius times shell pitch. A rising input initiates a 22-tick powered stroke. The owner can leave the values untouched for a pause and resume on the next active tick.

The sound is a locally synthesized 32 kHz mono PCM strike with fifteen split mode pairs, a short attack, staggered reflections and a 6.8 s tail. Strike speed controls playback gain. Only impacts reaching 0.24 relative radians per second request a sound. A held input permits one stroke until released. Repeated distinct pulls can strike alternate sides.

## Scope of the model

The solver approximates the casting and ironwork as two rigid pendulums. The moving yoke, decorative relief, tail and pulley have visual geometry but contribute no extra inertia. A powered input applies torque directly. The rope span stretches its braid as the grip travels. It has no tension solver or character grip constraint. The sound designer sets the partial frequencies, decay and reflections directly. An anchor with collision disabled keeps the walking and combat surfaces unchanged. Use separate host-side collision if a character can reach the mechanism.

## Verification

Run the following from the repository root with a compatible release engine selected by `AUTEUR_ENGINE`. The Python and TypeScript checks use the repository's existing dependencies. The district build can also come from the [route checks](0247-district.md). Choose new output folders.

```sh
python3 -B -m unittest -q authoring.belfry.test_belfry
python3 -B -m authoring.architecture build scenes/architecture/district.json target/district --jobs 3
python3 -B scenes/belfry/make.py target/chapel --district target/district --jobs 3
python3 -B scenes/belfry/check.py target/chapel target/chapel-check --pictures
```

The [native inspection](../../scenes/belfry/check.py) runs without a window or speakers. Omit `--pictures` for CPU projection alone. It records mounted poses for a single pull and checks an independently rendered soundtrack against the same 481 states. Restore from tick 34, immediately before contact. Compare the next 447 states including the initial restored row. Check the carrier, clapper hinge, line and grip against their predicted transforms to 0.00002 per component or 0.02 mm in space. Require a contact gap below 3 mm in the sound picture, no penetration beyond 10 nm, an unclipped sample peak between 2,000 and 31,000 and less than 5% of the post-stroke energy after eight seconds. Count only the bell's surface IDs in the six native views, including the return swing.

## Findings

The initial mask used full-depth bosses. In the first underside picture a piece of the forehead appeared inside the hollow casting. A vertex at the back of the boss was about 61 mm inside the bore. Turning shallower bosses towards the viewer preserved the frontal relief. The regression check projects each exterior ornament triangle onto a radial axis. It clips its edges at every relevant change in bore slope, then requires at least 1 mm clearance at every resulting vertex. The earlier forehead fails this check. The pin fittings and intentional interior striking reed have independent positions.

The first close view of the handle exposed the flat ends of the winding. Tuck both ends into the ferrules and raise the sample count on the hand loop. Continue the line through the wheel groove. At the clapper, replace the solid peg with a fork and sleeve and reserve the impact band on the ball for bare metal.

The five bounded unit cases cover hollow geometry, a displaced and renumbered assembly, the seeded map set, PCM attack and decay, held input and a train of pulls. The original source and the generated studio can both be inspected without a graphics adapter.

A three-worker chapel export and an independent one-worker library build produced identical `belfry/`, `rules/`, `belfry.fragment` and `report.json`. The object contains 71,006 triangles in 23 batches. Adding it to the original district brings the two drawings to 1,070,888 triangles. Native mount and audio measurements include the same models used in the public fragment.

At 1280 × 720 with native PBR the assembly occupied 7.20–8.32% of sampled pixels on the moving approach. It covered 75.47% in the mask view, 51.32% by the wheel, 68.62% from underneath, 8.06% by the grip and 19.59% in the full three-quarter view. The camera looking up from the landing showed both polished contact spots and an unobstructed bore. The approaching bell moved into shadow during the first impact. Check this part of the arc under the destination world's lighting.

The 481 states matched and all 447 restored states agreed. Input at tick 12 produced one audible impact in picture 38. The nearest post-step gap was 0.730 mm. Peak signed PCM magnitude was 7,388 in the stereo listener mix. Shell pitch ranged from −0.351 to +0.496 rad. The largest measured pose error was 0.00000211, and 2.17% of the post-stroke energy remained at tick 480. The maximum radial reach of the moving bell and clapper, bounded using the local batch extents, was 1.870 m. This leaves 2.968 m over the 2.882 m landing at the chosen 7.72 m axle. The rope and its handle hang to the side.

Engine SHA-256 was `62dc7287e6f358690a75aa9b0d330b914026828ad00846231992215471ccd878`. The fragment hash was `6fe068c9cfbed2645b69e54959f724b286f60091108803c251f9b86cd25e4e73`. The combined district and bell finished the level replay at `8347e5bb3b9a8afb`.
