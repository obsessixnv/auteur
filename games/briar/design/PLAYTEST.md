# Production log

## 19 December 2026 · Starting point

Clean game source directory. The toolchain check passed with the native
release engine fingerprint `3b6beb21651715df` and TypeScript 7.0.2.
The [art target](graft-stair.png) is a generated concept. Verify gameplay
and captures separately following the [production brief](BRIEF.md).

## 19 December 2026 · The Graft Stair

The first encounter runs in the native player. It includes a lockable
Warden, shears, a physical pavise, two directions of travel on sixteen
stone treads, a fighting camera, gauges, contact audio, impacts and retry.
The rest of the castle is still in production. The recorded time covers a single practiced encounter.

The four `./game check --case NAME` cases below use input logs.
Their checks require the named outcome and material cues where listed.

| Name | Ticks | What to check |
| --- | ---: | --- |
| `smoke` | 60 | Idle pose, no terminal outcome |
| `gate` | 734 | Shield deflection, wound, metal, parry and Warden down |
| `return` | 1,010 | Grafter loses, falls and respawns |
| `stone` | 160 | Strike a column and hear stone chips |

An independent draft build and the full-detail project matched through
all 735 states of the gate recording. After relocating the native Linux
package, `--verify` matched both the full gate trace and all 1,011 states
of the death and retry trace.

The first lighting inspection found the front edges of the treads
covered by mortar. Reorienting the courses exposed the worn edges. A
low wall then hid the finish during a rightward evade. The lens now
rises over the coping calculated from the same coordinates as the
collider. Impact preparation moved into warmup after the first cut stalled
for 548 ms on one RTX 3060 run. Keep testing native frame delivery as
more of the castle opens.

Remaining issues in this pass include the exposed south end of the walk,
the empty space beyond the illuminated arch, clipping during a fall on
the stairs and thin detailing on the higher roofs. The swinging doors
have hinge pivots. They do not yet open onto an accessible return route.

The relocated package also replayed all 735 matching states in a real
1280 × 720 play window on an isolated virtual KWin display, using the
RTX 3060. The first run took 16.34 s to be ready. Of 733 gameplay
intervals the median was 16.67 ms, 95th percentile 19.38 ms and worst
41.56 ms. Seven poses were skipped. These are local results with muted
window audio. The sound cues are included in replay tests and films.

## 19 December 2026 · Court of Names

The passage opens into a second stepped approach, a closed garden and
two empty scales over a grafting bench. The `court` take runs 1,055 ticks
from spawn. It requires the material sounds, the Warden down and a live
traversal to within 52.4 cm of the bench mark. The side wings still end
at their thresholds. The original stair package predates this court.

The opening performance uses the live skeleton, the local camera and
the opening stair. Enter or Start skips to control. The original `smoke`
case now checks the quiet opening. The other cases press Enter on their
first tick. Offline sound captures include a new instrumental score,
directional sounds and separate room ambience.

The Regent, Cutter and their equipment have been built in the costume
workshop. They have not yet entered the player's route. Checking falls
on the stairs exposed the head intersecting the next tread. The pose
now uses the surface under the head and shoulders as well as the feet.
Some boot tips, pouches and cuff spurs still intersect stone at rest.

## 19 December 2026 · A place to return to

A funeral cart and the winch now close the southern landing. The title,
gauge inlays, combat feedback, location strips and inscriptions use
original drawings. Walk to the candle shrine, coffin, fallen Warden,
west door, bench and inner gate for the first interactions.

The `mend` case takes a real hit on the stair. At tick 360 the Grafter
had 73.55 health and three fruit. At tick 442 the Grafter had 100 and
two. The visible hand and steel still run through the combat solver.
The `rest` case runs all the way to the bench, aligns the player and
sets a checkpoint. Test skipping the bench on either side of tick 1,126.
On an unskipped take and skips at inputs 1,061 and 1,140, the checkpoint
activated once per run and the bench sounded once. All three returned
control with the same caption and the same three fruit.

## 19 December 2026 · A third fighter in the mill

The first packaged run to the bench verified all 1,601 states in a new
directory. Its native 720p player took 16.66 ms at the median, 18.97 ms
at the 95th percentile and skipped nine poses. A cold start took 17 s.
This was a recorded run inside a virtual KWin display on an RTX 3060
with audio and the gamepad disabled. Rendering the 1600 × 900 review
film offline took 44.2 ms per frame.

The first version of `press` extends the input log from the same spawn
through the court and into the Winter Press. It takes 2,640 ticks
including an immediate skip of the arrival. Both Cutters fall. The
turning arm hits the Grafter and the remaining Warden. The player pulls
the catch with the Warden still alive, escapes up eight risers and
stops on the bridge with 41 health. A second run without the second
parry let the arm strike the Cutter for 12. The moving lamp is attached
to the beam. The brass rings on the floor tell you how far it reaches.

This pass tested the moving crank and grille. The hand still needs to
operate the crank. A sword briefly crossed the near lens as the player
escaped. The tower ahead is the limit of this pass. Eight cases ran
from staged sources. The initial result reader returned `rested` after
the crossing. Both flags were set and it took the first. Checking
`crossed` first returned the later milestone with the identical final
state, `00a1a28c4fe0c18c`.

## 19 December 2026 · Turning the catch by hand

A late pull made it to the bridge. An early one reached the handle but
the beam took the Grafter off her feet. The crank returned and the gate
stayed shut. Ignoring the arm for lens placement and raising the angle
close to the spindle also removed a view through the player's shoulder.
The weapon and actor collision paths still see the moving bar.

The second version of the crossing is longer because of that physical
action. On its 2,840-tick run the player arrived on the bridge with 24
health. The three project tools below run in the generated directory.
The same limits apply when the case runs from another agent over MCP.

| Run | Evidence |
| --- | --- |
| `./game check --case press` | `orchard.crossing` reads both published poses for all 27 grip samples. Peak offset was 1.674 mm rounded up. Both Cutters fell. The Warden was hit and survived. |
| `./game check --case slip` | `orchard.interruption` requires a partial turn, released grip, return to zero and no unlock or gate sound. |
| `./game check --case shear` | `orchard.deflection` checks both contacts. The case requires the impact on wood heard at picture 1,855. |

All ten cases passed in a draft assembled from staged sources. A
subsequent traversal through both lantern houses took the 39 risers
from 5.138 m to 11.76 m. This checkpoint has the structure of the high
crossing. The elevated return, west wing and Regent are still ahead.

## A line across the Long Walk

A single climb branches into four ordinary input logs. Each starts at
the foot of the Graft Stair. The Sealer commits at tick 3,257 and the
thorn leaves her pole at 3,281. No health or actors are injected into
the running world. Run `./game check --case` with each case name.

| Case | What the check measures |
| --- | --- |
| `barb` | 24 health on approach, 6 after the hit |
| `shield` | The same shot costs 2 health through a guard |
| `sidestep` | Stepping out of line after the flash keeps all 24 points |
| `parry` | The shot reverses, wounds the Sealer and leaves the Grafter alive at the end of the ensuing duel |

Previously an unlocked approach could keep the entire Sealer behind
the Grafter. The lens now moves to the left when approaching the caster
on this level. In the first combined run, all four physical checks
passed and the runner reported an earlier outcome, crossing the lower
bridge. Giving the later event priority fixed that reporting error.
All 14 cases then passed. A deflection is a new sweep. Even a well
timed parry can miss the sender.

## The wheel above the Press

`graft` continues the parry crossing, evades the shielded keeper's
overhead, counters from the flank and takes the east graft. On the first
run, the collision at the foot of the cup stopped the actor 13 mm short
of the kneeling mark. Moving the stem back left room for the boot. The
cup stays on the hand target from the performance score.

At the catch, picture 4,562, the socket on the published glove was
2.447 mm from the original seat of the fruit, rounded up. The gloved
hand moves the same fruit up to the visor. Its light follows it. The
iron scale travels through 117 updates. The other scale stays down.

Both `./game check --case graft` and `./game check --case skip` require
one graft sound, a living player, no restart, the correct scale and
control after the performance. Only the uninterrupted one expects a
sample of the catch. The outcome flag is the inventory mask at one
graft, since progress through 117 updates is a measurement. All 16
cases passed on the staged draft. The 79-second practiced run to this
point measures the moves in the input log. First-visit timing is still open.

## Down through the tree

`round` descends the 7.898 m shaft, rides back to the roof and walks
clear. Test the deck under both feet. Check all 219 moving samples in
each direction against 1 mm at the soles and 0.05 mm at the body root.
The motor, drum, chains, shutters, car and hanging light share one
travel curve. The camera looks past the rider in the direction of travel.

The first descent revealed a branch entering the car through the
north wall. Its new growth skirts the lift. The pear cage above the
roof also hangs higher now. Inspect this corner from both landings.

`reach` and `salve` take the same route home, rest at the bench and
spend the same graft differently. Check full health, one living scale,
one spent branch and either a longer blade with three charges or the
original blade with four. All 19 cases passed in a draft assembled
from the index. The subsequent branch clearance adjustment affects
scenery only.

## Three offices and the blade at the floor

The Gate Warden, Miller and Last Cantor now carry distinct shields,
surcoats and helmets on the Warden rig. Check the worn wheel in the mill,
the pierced eye above it and the pale pears on the approach. All 19
cases including the return from the chapel passed on this independent
draft with the three equipped.

For the Regent, the workshop moved 10,152 unique weapon vertices through
17,556 poses from 91 trials. During the 313 poses held on stone, the
lowest vertex remained 1 mm above the floor within 0.00004 mm. An
overhead or a wounded scrape emits the sound and sparks once on contact
with the floor. A parry, block, stagger or death before contact cancels
the effect. This measures the separate duel stage. The garden must
repeat the test beside its walls and under its own camera.

## The lamp over the Press

The opening survey caught a second height offset on the slip slates,
leaving them 9.813 m above the roof. The tiled pitch now ends at the
copper gutter. Inspect from the stair, along the catwalk, across the
Long Walk and under the damaged slope. The last suspended cage inside
the mill now hangs through the bore of a copper hood. In the draft and
full mesh tests, none of the twelve cages or their links intersect the
roof. The branch and sprays clear the collar.

## From the bench to the Long Walk and back

The relocated Linux package at 1d2b36f5 played a 6,784-tick recording
at 1280 × 720 with the default PBR settings, audio and live controllers
off. In two runs of the actual player inside virtual KWin on the RTX
3060, every state hash matched the source, including the initial state.
The last hash was `2eae39589a62f3e8`. A separate 1600 × 900 film with
stereo sound covers all 6,785 pictures over 113.08 seconds.

| Scene and load | Ready | Mean | p95 | p99 | Skipped poses |
| --- | ---: | ---: | ---: | ---: | ---: |
| Compiling and recording other tests | 36.55 s | 19.32 ms | 29.15 ms | 73.80 ms | 969 |
| Other builds quiet | 21.47 s | 16.68 ms | 18.74 ms | 20.80 ms | 24 |

Frame interval statistics use the last 3,600 intervals reported by
`--pacing summary`. Skips count the full run. The two measurements
include changed cache and machine load. Even the quieter run misses
a 16.67 ms frame budget at p95. The game took 11.45 s to load and
8.68 s to warm graphics before the quiet run. Recheck these costs
with both wings and the final arena present.

## The two wings

The first test through the west wing heard Lien a second time on the
way back through the door. Remember the first departure from the stair.
The opening line now belongs to that visit. The bolt slides clear before
the leaves turn. Sample both edges and the centre of each leaf against
the moving combat obstacle for 115 ticks. The permitted gap is 0.05 mm.

The Cutter in the wax gallery can chase around a pier and lose sight.
`lien`, `maud` and `rhea` use the same fight and ask different effigies.
Each checks the exact voice, the focus pull, gate position and tears.
Only Lien releases the procession stair. `cellar` takes the stone graft
after cutting both of the ropes with the Grafter's blade. The Reeve and
the Sealer are still alive. `doors` gets back to the bench.

Both full input logs start at the foot of the Graft Stair. The camera
remembers which side it chose to keep the weapon clear. On the way
back from the crypt it chose a different shoulder at the first Cutter.
This affected how much to turn after breaking the lock. The route back
through the press has its own turning, running and parry inputs.

| Draft recording | Ticks | Time at 60 Hz | Checks at the bench |
| --- | ---: | ---: | --- |
| `east_first` | 10,660 | 177.67 s | Both grafts, one extended blade, four fruit, both returns open |
| `west_first` | 10,830 | 180.50 s | Same final state of the two scales and both bindings |

Both cases passed again after installing the root growth, the new sockets
for the ropes and the Reeve's armour. Each requires two hand samples
within 6 mm of the fruit, 219 lift samples, six releases, two grafts,
three visits to the bench, no deaths, full health and an open garden.
These are rehearsed inputs. They do not measure a first playthrough.

The opening now rolls the toe around a planted point, and the camera
looks down before a quick step towards the coping. In the 77-tick heavy
stroke test the blade tip was outside the frame for 30 pictures before
the camera change and remained visible throughout the new take. A knee
fold during the Warden ram and shorter hems clear the shield. The first
unwind on an interrupted ram snapped the shin back in one frame. Using
the preceding thigh angle reduced the largest sampled turn from 48 to
11.6 degrees per tick.

## 19 December 2026 · Avel and the living knot

These five cases use the same opening, the iron and stone grafts, the lift
and the passage under the court. They continue north through the actual
grille. Each run has one starting state and one input log. There are no
warps to the boss or checkpoints inserted for the test.

| Check | Ticks | What happened |
| --- | ---: | --- |
| `sever` | 13,726 | Avel fell, the Grafter kept 81 health and severed the cord. |
| `skip_regent` | 13,442 | Skipping the salute and the last scene kept the same result and health. |
| `crown` | 14,345 | The Grafter survived with 2 health. Her hand came within 1.82 mm of the new fruit. |
| `early_crown` | 14,236 | An early skip kept the decision and sound. No contact sample was claimed. |
| `retry` | 12,122 | The Grafter died, rose with both grafts, 100 health and four charges, then locked onto Avel again at 345 health. |

The first skip exposed a timing issue. The rack above the stairs still
occluded the target when the camera requested lock. The camera now gets
one more opportunity after the rack moves. The two versions of the fight
use identical controls timed from the return of control.

The two rehearsed finishes take 3 min 49 s and 3 min 59 s at 60 Hz.
The target of 15–30 minutes for a new player is still unmeasured.

### Checking the concept against the player view

The opening uses the actual follow camera before the first movement. The
approach has broken, rain-worn flags, an iron lamp over carved pear stems,
a memorial with a candle shelf, a succession of arches along the gorge
and a wind-bent pear tree. The sky allocates its 4,096 by 1,024 samples
to the band between the fog and the high clouds. Compare the opening
with the same walk at ticks 24, 52, 98, 152 and 238. Check the visibility
of the Warden, motion of the cloak, water highlights and the silhouette
of the rising parapet. The director's visual review remains open.

## 20 December 2026 · A second walk through Ilex

An index checkout with the new atrium, chapel, bridge, dressed steps,
garden growth, weathering and carriage passed all 31 cases for 159,967
ticks in the draft build. The last seven cases ran separately after the
first process ended. They used the same project and executable. At full
resolution the outer drawing had 4,625,141 triangles across 1,401 batches.
The Crown Garden added 762,620 across 327. These counts exclude the
characters and independently dressed trees.

At first the relaxed walking pose put a boot through the rising lift.
At tick 5,961 the gap reached 251.96 mm. The pelvis had been limited in
world space to the speed of a planted step. Apply those limits in the
frame of the moving deck. Across 438 samples on both rides the worst
observed error fell to 0.0072 mm, rounded up. The original 1 mm limit
stands.

| Case | Last tick | State hash |
| --- | ---: | --- |
| `gate` | 734 | `68af9ebe730388f5` |
| `round` | 6,310 | `d0973fa00489b5a1` |
| `east_first` | 10,660 | `5fe396b951a0d2e8` |
| `west_first` | 10,830 | `973e1f2c7fa35f19` |
| `crown` | 14,345 | `201f0608c578f5d4` |
| `sever` | 13,726 | `65dbd511a81cda84` |
| `retry` | 12,122 | `ed1b03a7a996b6ab` |

For the [concept review](../../../docs/decisions/0297-concept-review.md)
keep the opening at tick zero. Follow the moving camera with ticks
32, 89, 116, 132, 174, 225, 306, 418, 438, 688 and 707. Compare where
the sword leaves the picture, the shape of the moonlit path, the legibility
of the Warden behind the lamps and whether the gate reads from the landing.
The image on the left is the [generated concept](CONCEPT.md). Only the
pictures on the right are game frames.

### Returning below the cloister

Raising the gate lamps opened the sight line to the Warden at the top
of the stair. Root scars, spurs, weathered fruit cages and the fittings
of the Lower Root now share the walk. The tightest tested return corner
left 367 mm to the Grafter's centre on the rehearsed track against a
349 mm radius. The fourteen repeated cases, including both wing orders,
both endings, the lift, retry and all three listening positions, covered
106,326 ticks. All fourteen final state hashes matched the previous draft.

### The gate harness

The Gate Warden's sallet, worn brass pears, inner grips and split plates
use 87,711 triangles on the original three sheets. The other seven
wardrobes reproduced 323 files exactly. The Gate Warden's grip and sword
checks cover 822 poses. The full castle with the new harness still ends
the gate case at `68af9ebe730388f5`. Contact at the shield point during
the fall needs a separate pose pass.

### The dial in winter

Look for the walk worn between the pledge and the knot. Two circles cross
it where the challengers turn. The graduated brass ring continues past two
missing petals and a third left unfinished. The flowering wood along the
wall is trained to the piers. Keep the centre clear so the player can read
the steel edge against the stone as Avel changes direction.

The changed floor batches add static receiving surfaces. Compare the same
inputs, all watched values, event and sound rows on both sides of this
change. All 14,346 rows agreed, with different state hashes as expected.
In a second run with six 1920 × 1080 captures the state hashes and entire
trace matched the new reference. The 31 case checks covered 159,967 ticks,
including the skipped entrance, an early crown attempt, retry, both choices
and both routes through the wings.

Check the glare near the knot at tick 13,893 of the crown take. The light
through the eastern opening can hide the surface in the brightest part of
the reflection. At tick 12,854 also check the long streaks in front of the
camera where the paving crosses the outer ring.

### Through the oak gate

Follow the left-hand corner into the arch, then stand behind it as the
door swings. The pointed leaf, its straps, latch, corbels and surrounding
stone are separate pieces. In the hinge sweep the closest reverse strap
came within 2.5 mm of the 349 mm player radius. Try walking into the edge
while turning. A clear path on the recorded line says little about a
player taking a tighter corner.

At the killing blow watch how the Warden comes down on the raised tread.
The shield should end on the stone. The blade and harness should carry
the fall's momentum. On this route the shield ends within 5 mm of its
support. The first 679 gate states up to the blow matched the standing
version. Across the new entrance and fall, all 31 case checks passed.

The Grafter can now roll a poised foot clear of a riser during a committed
strike. In 791 samples of the gate exchange this moved 14 of 1,582 boot
poses, at most 21.4 mm, clearing ten intersections without moving the
weapon, camera or contacts. The subsequent 15 case checks covered 119,129
ticks with both endings, both wing orders, the skip, retry and lift round
trip. The recorded gate finishes at tick 734 with `40344461b8a0d2d6`.

### Thaw

Check the sunlit coping on the right, the roots behind the glass and the
gallery below the oratory. Turn around at the garden stairs. Look for air
between the pale arcade and the cliff. The shaft should sit on its three
recessed bays even with the Mother behind the camera.

The brighter porch and darker flags bring the opening closer to the
[Graft Stair plate](CONCEPT.md). At 1920 × 1080 compare the new lamp falloff
across the fruit capitals, the pooled water and the colour of the distant
ridge. The highest sunlit edges can still blow out. The band on the
garden floor at tick 13,893 remains especially bright.

The outer drawing has 29,183 parts, 1,438 batches and 4,134,961 triangles
before the extra plants, mountains, cloth, effigies and moving actors.
The separate garden drawing has 765,532 triangles. The full route through
the revised foundation and mountain pass matched the previous run's
watched fields, events and all 4,207 audio cues. The new state sequence
ends at `75d8186b53f211c5` on tick 14,345. All 31 case checks passed over
159,967 ticks, including both answers and the death below the tree.

### The seed wheel

From the Graft Stair, look up to the lantern tower on the left of the
Mother. Follow the twisted spur past the lancets. At the top, circle the
pear ornaments hanging above the Warden. A new [contact check](../../../docs/decisions/0303-architecture-attachments.md)
found 27 separate groups around the old entrance. The revised stonework
connects all 1,292 sources. In the Crown Garden it connects all 145
sources across the new seed wheel and its two flanking piers. Both checks
run on the actual triangles at 0.15 mm tolerance in a full build.

Watch the reflection on the garden slate as the Grafter turns towards the
throne. A softer directional light and a rougher garden finish leave the
metalwork readable at grazing angles. At 1920 × 1080 count pixels with
luma at least 239 of 255 in the lower middle of the frame (11–93% of
width and 53–93% of height, origin at top left). Tick 13,893 goes from
57,931 to 2,222 and tick 11,242 from 24,382 to 3,970. These counts
measure a bright band in two particular views. Check the relief and
the light on the armour by eye as well.

The exterior drawing now has 29,547 parts, 1,439 batches and 4,169,713
triangles, and the garden has 774,796 triangles. All 31 cases passed over
159,967 ticks. At full detail, the approach replay matched all 735 states
and 323 cues from Thaw. The longer route matched all 14,346 states,
the watched values, events and all 4,207 cues through the crown ending.

### Rebuilding with multiple workers

`--jobs` also limits the number of independent prop collections baked
at once. Finish the main grove before planting the upper garden. The
garden uses the materials exported by the grove. Assemble the resulting
fragments in declaration order every time. The banners and the
living pear both write to the rules directory, each to its own file.

With a warm architecture cache, rebuilding the seed wheel drawing at
2048 pixels took 172.8 s with one worker and 81.5 s with seven. Each
directory matched all 6,783 files from the original serial build byte for
byte. These are local timings with other work running. They exclude
character outfits, final assembly, validation and play.

### The Grafter and the salute

In the court and the tunnel, 72 copper leaves carry individual wire
initials. The gable meets the slates above the oak doors. The closest new
fitting clears the moving oak by 81 mm. A pale secondary arm curls behind
the old orchard bough and its scion bends back into the wound. In the
detailed exterior there are 30,939 parts, 1,447 batches and 4,276,317
triangles.

The Grafter has a chain, a pouch, layered skirts and articulated thigh
plates. The outfit now uses 137,923 triangles. Check the lowest plate when
he steps up, especially at tick 406. In 1,370 sampled poses covering the
walk, sprint, evade and combat, the narrowest measured gap to a stair edge
was 0.129 mm. This is a check of the sampled poses. Other movement and
the backs of the knees still need scrutiny.

At the [salute](GARDEN.md#approach), the previous track crossed a pier
while the rules and combat poses carried on unchanged. In a 73-picture
window the old view had 125 hits around the Grafter and 122 around Avel.
It lost the centres for 14 and eight pictures respectively. After cutting
behind the Grafter, all 2,190 samples cleared the selected garden meshes.
Compare the same recording with the fog raised and thinned.

All 31 draft cases passed over 159,967 ticks before the final mist
adjustment. With that adjustment at full detail, the approach matched
735 states and 323 sound cues. The full route matched 14,346 states,
the watched values, events and all 4,207 cues through the crown ending.

### The comb and the frost

Watch the memorial grille while it descends. Its teeth used to cut into
the plinth by 43 mm. There are now channels in the stone, seats for the
bell bearings and a loop at each hanging lamp. Across 81 positions the
moving iron had at least 12.5 mm of guide clearance. In the 73 pictures
of the salute, all 2,190 rays still cleared the garden. The same test
across the longer transition would be wrong here. The descending iron
deliberately passes in front of Avel before the salute.

On the way up the stairs look for the windward edges of the leaves and
low weeds. Ice lies flat at the sill so the doors can turn above it.
The closest measured gap to a leaf of the door was 6.72 mm. The detailed
garden grew by 95,264 triangles in 12 batches. Frost on the approach
costs a further 44,304 triangles in four batches.

The 31 cases passed over 159,967 draft ticks. Against the previous
detailed build the approach matched all 735 states and 323 sound cues.
The crown route matched all 14,346 states and 4,207 cues. Both recordings
also matched the watched values and events.

### The frontispiece

The gold lettering, thorn and cut pear are drawn by the same press as
the inscriptions. Two independent full builds printed the same
1,920 × 1,080 PNG. Adding the cover left the in-game sheet, scene and
rules byte-identical with matching costumes. In a private window the
picture was visible in a capture completed within 2.9 seconds. All 735
states on the approach matched the uncovered game. Try a tall window
as well as a wide one. The pear and all of the title should stay in
frame. The opening art belongs to the window and stays out of the film.

### Two free corners

Follow the back of the right heel at tick 119 on the approach and the
left skirt apron at walk 367. The old train cut through the heel on 15
sprint frames. The new train missed the sole by at least 9.187 mm and
the apron by 2.842 mm. Across 2,186 recorded poses, 26 selected pairs
of cloth, equipment and body groups per pose had no intersections.
The average share of mantle edges stretching by more than a fifth fell
from 4.29% to 0.87%. Some short edges still pull at a deep crouch.

The Grafter costs 137,887 triangles. Two more cloth pivots change the
world hash from tick zero. Replay the original inputs and compare the
watched fields and sound cues before accepting a new track. All watched
fields, events and cues matched on the 735-state approach and 14,346-state
crown route. All 2,190 sight lines in the salute stayed open. The pale
tree also gained 25,798 triangles on three mounts. Look up for the
spiral scars and the broken limb above the lead lantern.

All 31 draft cases passed over 159,967 ticks. The relocated Linux game
matched all 14,346 new hashes through `279802fed30f6a18`. Two window
runs matched the 735 approach states through `ef3cbf103c7369f9`. On an
RTX 3060 at 1,280 × 720, a run with screen captures took 29.91 s to
play. A run without captures took 27.92 s, with a median gameplay
interval of 16.74 ms, a 95th percentile of 19.30 ms and two skipped
poses. These runs used Vulkan and sound output off.

Mixing an older wardrobe and a newer drape rule during assembly had
caused the opening pose to fail. The assembler now reads that rule once.
It refused the old wardrobe and mismatched joint order, count and rest
positions in isolation. Changing the source file during a separate build
left the scene, rule set and cover byte-identical to the matching build.

### Rain at the threshold

Start on the landing. Look for pale edges around darker, wet flagstones
and follow the joints across the walk. The chipped edges leave the
walking plane intact. At the gate look up for two courses of slate, the
covered red lancet and the drain under the iron hood. Ride the lift and
look back under the eaves. The drum clears the new work by 30 mm.

The roof and gate cost 64,195 triangles across seven batches. Recutting
the eight batches of paving saved 6,516 triangles. The full exterior now
uses 4,333,996 triangles. All 2,478 parts in the arch attachment check
join within 0.15 mm. Across the 735 approach poses, all 11,025 hero
samples and 2,205 central Warden samples stayed clear. The roof caught
nine more peripheral samples on the right, at least 231 pixels off
centre at 1,920 × 1,080. The worst frame still had 11 of 15 clear.

All 31 draft reports matched across 159,967 ticks, excluding elapsed
time. The full approach and crown playbacks matched all 735 and 14,346
states, all watched values and events, and all 323 and 4,207 cues.

### The espalier

Stop at the candle shrine before climbing. Look through the tree on
both sides of the iron frame. Ten wires bind the arms to the rails.
Five winter pears hang from short spurs. One old binding had been
suspended about 40 cm above the wood.

The new planting adds 31,743 triangles at full detail and 6,462 in
the draft with no further mounts. Checks found no tree against iron,
wire against wire or pear against trunk. The closest spur cleared the
hand envelope by 40 mm and the shrine buffer by 233 mm.

Rebuilding the whole planting first exposed a missing import on a
second, thorned arch. With that restored, all 31 draft reports matched
over 159,967 ticks excluding elapsed time. The 735-state gate fight
and 14,346-state crown route matched the preceding hashes, watched
values, events and all 323 and 4,207 cues respectively. The salute
kept all 2,190 sight lines open.

### Footwork and windfalls

Walk up the Graft Stair, back off after the first cut and watch the
leaves on the return. The first three catch the wind before the player
reaches them. Seven more move with the approach. The four release
times survive a reversal. The bake reads the top of the actual paving
under each leaf. Ten fixtures reuse two materials and add 2,680
triangles. Across 532 sampled poses there were no intersections with
the paving and the closest contacts were within 0.79 mm. The nearest
leaf kept 20 cm clear of the player on the gate route.

The Grafter turns over the planted shoe and carries the shoulders
higher on the climb. On the isolated walk, mean chest pitch fell
from 18.7° to 10.2° and peak waist rise per tick from 70.6 to 34 mm.
Avel's six tested retreats lost eight frames of crossed boots across
277 poses. The short hook needs a separate look. During the Grafter's
last cut the heels still meet at ticks 701–704.

The 31 cases matched the previous outcomes, ticks, events and peaks
over 159,967 ticks. All hashes changed with the added bodies. The
735 states of the gate fight matched the previous watched values
and all 323 sounds. The complete crown route reached the same ending
in 14,346 states. Only the player's horizontal coordinates changed
in the watched values, by less than a tenth of a nanometre. All 2,964
sounds other than steps matched. One footfall moved from 13,054 to
13,057 at the same spot. At 13,455 the two simultaneous cues at one
position became one. Some footstep variants also changed. The 2,190
salute rays stayed clear.

### Rain at the porch

The damp line follows the door around its hinge. Look for higher
runnels under the flutes and a shorter band below the parapet. The
first pass darkened the whole doorway too much. A weaker wash with
cool spill from the wet flags keeps the lower boards visible. The
bake changed 98,517 corners in 19 batches. All 1,454 exterior batches
kept their geometry and texture charts. The colour arrays added
5,891,400 bytes.

The high cloud bank crosses the moon and the tower finials. Check
the wrap behind the camera and look up past the braces. The sky
remains 4,096 × 1,024 at full detail. In six paired static views
the gain in cloud contrast moved the average foreground brightness
by less than one level out of 255 in the stair, bridge and return
views.

All 31 draft reports matched across 159,967 ticks excluding elapsed
time. Both full-detail routes matched the preceding build exactly,
including all 735 and 14,346 states and all 323 and 4,206 sounds.

### The Warden at his post

Run straight at the pavise. At a distance the Warden rests the blade
and looks downhill. He follows the approach before he brings the
shield up. In the trial at tick 174, the visible fraction of the
helmet past the rim rose from 5.5% to about 40%. His stance closes
for the thrust. The first 183 states carry the new preparation.

On the last cut the Grafter turns the left shoe about the ankle.
At ticks 701–704 this removed the heel intersections without moving
the shins. The shoe checks the next riser before turning. The first
change on the gate route occurs at tick 694.

The two changes were first played alone, then together. The combined
735 states reproduced the Warden trial up to tick 182, the preceding
build from 183 to 693, and the heel trial from 694 to the end. All
watched fields and 323 sounds matched the preceding build. Only
`gate`, `return`, `smoke` and `stone` changed their final hashes.
The 31 cases matched all outcomes, events and peaks over 159,967
ticks. The full-detail and packaged crown routes each matched all
14,346 states on the same input.

Two heavily concurrent captures timed out near the same point in
the Regent fight. A separate instrumented draft run stalled at tick
1,862 with a major page fault, 348 ms elapsed and about 3 ms of
thread CPU time. In a full-detail run with concurrent rendering
held back, the script took 1.17 and 1.16 ms at 12,516 and 12,517.
The first failures have no per-thread counters. No timeout or input
was changed.

### Under the west doors

Follow the grain up through the straps on each half of the door. The
older timber is now split and bleached at the ends. Two riveted plates
protect the lower boards on each leaf. Three courses of worn slabs
replace the smooth block below them. The castle gained 5,742 triangles
in the existing batches. Inspect from the porch, then return through
the drawbar passage to watch the turn.

The highest point on the new stones stands 3.48 mm above the floor.
The lowest corner on the moving model clears it by 15.02 mm and
the added ironwork by 22.02 mm. Both plates on each leaf fit within
the moving box throughout the 115 hinge poses. All five wood maps in
the full bake matched the 1,024-pixel test cut.

All 31 draft reports matched across 159,967 ticks apart from elapsed
time. The full-detail gate and crown routes matched all 735 and
14,346 states, watched fields and 323 and 4,206 sounds respectively.

### Rimefall

Look through the bridge from beside the votive. A pale ring follows
the climb above the arch. The inner soffit stays dark. The gallery
returns to a stone corbel on the last flying brace. A lower shelf
breaks the cliff into two silhouettes. The tower group gained 2,674
triangles and the cliffs gained 7,140 at full detail. Looking back toward the lift, the raised
lantern spire can still pass behind the hanging pear.

Under the west doors, 42 leaves and strips of dirty frost gather
around the jambs. The highest tip is 12.99 mm above the floor,
leaving 5.51 mm under the doors. The middle of the sill stays clear.

The Grafter has a recut collar, clasp and shoulder stays. The old
clasp crossed the left sleeve at 112 gate ticks and the right at four.
The new metal cleared both sleeves in 2,897 sampled poses across five
takes. The closest left-arm gap was 2.04 mm in practice. The waist
bridge came within 1.48 mm of the right tether during the gate fight.
The outfit uses 141,640 visible triangles in the existing 18 models.

Two draft runs hit the script deadline during concurrent tests,
`retry` and `sever`. Both passed in isolation with the same build,
inputs and deadline. All 31 reports across 159,967 ticks matched
the previous run apart from elapsed time. The full-detail gate and
crown routes matched all states, watched fields and sound cues.

### Castle assembly

A fresh build moves the stage it created under the destination's
parent directory. Only the stage metadata needs to stay in the
temporary directory while the windfall tracks sample the finished
paving. A supplied `--stage` keeps its own copy of every asset.

Both draft builds produced 7,394 identical files including the
generated tracks and the gate case matched through tick 734.
Moving the twelve entries avoided writing a second 477,470,034
bytes in that draft. In a separate fixture with a nested file in
each asset tree, editing every installed file left the supplied
stage intact. In temporary mode the same files kept their inodes.

### The wet edge

On the stair, watch for the instant a cutting edge catches the light.
The bright point follows the sub-tick contact. A damaging hit above
3 m/s can leave a mark on the armour and both sides of the Grafter's
blade. Stowing an extension also stows its marks. A block, a parry
and a pommel strike leave the edge clean.

There are 168 rigid receivers on the cast and two on the grafts.
Only active receivers count against the local triangle budget. A
synthetic case filled the limit with 30 copies of an 8,727-triangle
chest. The next two stayed clean until the oldest marks retired.

Thorns and melee share eight launches per tick. The game reads
the blood switch before either can land. The counter hit eight
in 988 of 20,736 test combinations and never exceeded it. Across
six captures of 381 frames, switching off new blood before the first
hit matched the renderer's off mode. Switching on the impact tick
suppressed that hit and let previous marks dry.

Watch Avel's brass sabatons during her short hook. Seven footstep
positions moved by up to 468 mm and four changed sound variant.
On the crown recording all 244 active attack samples and 18 contact
samples kept their measured hit zones. During the passing motion
a shin zone can move by up to 420 mm. The route ended with two
health points. The timings and watched values matched at all 14,346
states. The gate recording kept all 323 sounds.

The first concurrent `retry` run timed out at tick 3,904. It passed
alone under the same deadline. Across the 31 cases all results,
events, peaks and required checks matched the previous game over
159,967 ticks. State hashes changed with the poses and effects.

### Lanthorn

Stand under the amber lantern and look past the Warden. The mist
now catches the light farther down the hall. Look for the ribbed
vault above the chain, the cold edge of the shield and the glint
on the Grafter's right shoulder. The hall and walk use three new
unshadowed spotlights.

The old pear has a lip of stripped bark inside the hollow. A fork
grows back into the mortar either side of the eastern lancet. None
of the changed faces cuts the glass or the ironwork. All thirteen
hanging fruit cages clasp their branches with two bands. The
862 pieces of the full cage assemblies passed a triangle contact
test. The tree alone grew from 397,537 to 422,745 triangles.
The grove kept its 30 full mounts and 23 draft mounts. Some old
branches still intersect the shuttered dormer above the mill.

A vent under the Grafter's purse now opens with the leg. The new
leather pieces cleared the armour and the moving cloth in 2,897
recorded poses. The pre-existing deep left dodge still folds the
knee far enough to intersect the shin and thigh plates.

The full opening matched all 735 state hashes and 323 sound cues
from the wet edge. The complete crown route matched all 14,346
hashes and 4,206 cues. All 31 draft case reports matched across
159,967 ticks after excluding runtime.

### Silverthorn

The sloping stair parapet has nine dressed capstones, iron cramps and
vertical masonry below. Four pitched caps meet four pitched wall volumes.
Across its 6.8 m length a sample every millimetre found continuous cover
at the tested depths from 14 mm to 1.93 m under the crest. The upper
13 mm include the contact allowance. The guard assembly went from
29,314 triangles to 36,462. Look for the cold return on the split in
the pear tree and the low fog beneath the bridge.

Try a lateral evade near the outer rail, then parry at the top. The
deep left dodge now bends the knee through 89.79 degrees at the tested
extreme, down from 155.89. The motion kept all 711 sampled boot and
sword transforms. At some other launch angles the lead heel can float
10–27 mm on an interrupted walk. The Warden yields to a successful
parry over the first 31 active ticks. Peak blade speed on the first
recoil fell from 24.77 to 16.41 m/s. The two parries changed 62 of
735 states in the isolated comparison. Fractional-tick pommel grazes
and abrupt late interruptions still need work.

The camera now projects both pairs of boots against the sloping top,
leading each fighter by 37 ms. Over ticks 0–660 the previous approach
hid 137 of the 2,644 boot centres behind the parapet. The new one hid
none. Both chests, the four toe samples and both Grafter heels were
also clear. The stricter grid requiring every surrounding ray to clear
still fails. One of 15 rays touches the parapet on six Grafter frames
and 136 Warden frames. This includes the intended foreground in the
opening view. The fastest turn fell from 4.12 to 4.01 degrees per tick.

The camera stays on one side of the line in the garden. Watch the
sickle against the sky, then the Grafter's hand and the answering bow.
The revisions affect ages 51–169 of the meeting. In the full playthrough
they preserve all 4,206 cue records and the watched gameplay fields at
14,346 frames. Both installed window runs reproduced all 735 opening
states. The separate replay from the installed game matched all 14,346.

The 31 cases passed over 159,967 ticks. Apart from runtime and state
hashes, only the maximum camera lift changed, from 1.216 to 1.495 m in
22 cases.

### The oath

Watch Avel turn her cracked porcelain cheek into the light. The staples
follow the fracture. The first fit added seven contacts with the
shoulder in 2,746 court poses. Setting the low staple 6 mm further down
removed those seven. Older contacts between mask and armour remain.

In the garden the Grafter answers the bow. At ticks 11,035–11,098 the
thumb and fingers open in sequence. Seven wrist-relative pieces replace
the rigid glove. All 42 parts stayed connected through the gesture.
The hand closes on the original grip. Two independent bakes reproduced
all 45 files for this costume, including the occlusion under the fingers.

The upper crown lost some of its red. On the same opening crop, red
fell from 7.57% to 5.12% against 5.24% on the design sheet. Bright red
fell from 4,234 pixels to 587 against 584. In the full drawing, 5,204
leaf components and 862 cage components passed the support check. The
middle of all sixteen steps is worn down by up to 7.52 mm. Three fallen
leaves follow the new slope.

The opening and full playthrough preserved all watched gameplay values
and all 323 and 4,206 cue records over 735 and 14,346 frames respectively.
All 31 cases passed over 159,967 ticks. State hashes and runtimes changed.
Every other recorded case result matched the previous run.

### Trefoil

Three backlit leaves replace five rounds above the door. Walk through
and look back. There is a second face on the leadwork and a pair of
rods through the centre. Both hanging lamps now clear the centreline.
All 2,492 checked sources in the gate form a single connected piece at
0.15 mm tolerance.

The gallery and the nave cross at 45 degrees. The last three metres
of the rear slope used to cut through the vault. The exterior camera
and a low camera under the crossing both picked triangle 231 in the
slate. Trimming the lower 25.1% of the slope over the last 3.269 m
kept the ridge and cleared the vault. At 1280 × 720, stride three,
four ray checks against the exported glTF files agreed with
`eng survey --faces on` on body, material and triangle. The feature
is now `entrance/item_0/inner_bay`. At (895, 485) the cell samples
(895, 484), which catches a calcite rib one pixel above the stone.

Avel's throat plate curves under her chin. Across 2,746 court poses
the exposed mask, the crown and the shears cleared the chest and both
upper arm plates by at least 2.5 mm. This covers the tested surface
pairs on that path. The separately triggered fourth move still needs
its own animation test. All 370 files from the complete costume bake
matched their references.

The exterior drawing has 4,344,675 triangles across 1,456 models. The
garden has 870,060 across 346. All 31 cases passed over 159,967 ticks.
The full-size opening and crown replays matched the previous 735 and
14,346 state hashes, watched values and 323 and 4,206 cue records.


### Spire

Look through the two high arches behind the white pear. The new
lanterns sit between piers and the return stair ends in a narrower
watch box. The two roof changes remove 7,168 triangles. In the
clearance pass, 664 groups of gallery trim and 306 groups of roof
trim met their supports. The outer castle now has 4,337,507 triangles
in the same 1,456 models.

Start walking, reverse, then try holding guard as the game opens.
The Grafter leaves each heel in its own place until that foot lifts.
The shieldless guard works on the first input. In the opening test
the sword tip moved 290 mm in the first tick of the raise, down
from 2,710 mm. The fastest tick during the blend still covered 623 mm.
A start to the right had 0.08 mm of drift under the planted boot.
Some rapid reversals can still bring the boots through one another.

The initial pose adds `bearing100` to the recorded state. Expect new
hashes from tick zero. The 31 case reports agreed over 159,967 ticks
apart from runtime and hashes. The 735-tick gate and 14,346-tick crown
runs at full detail retained every watched gameplay value and all
323 and 4,206 cue records respectively.


### Harvest

The Grafter’s right pauldron wraps around the mail. Look for the two
returned edges as the arm comes forward. The adjusted left stop
clears the back of the helmet by at least 5 mm in a search of 19,510
sampled poses. Each shoulder clears its rosette by at least 3.6 mm.
The cloth still crosses the sleeve in some high poses. The 18 visible
meshes gained 2,310 triangles. The full bake matched all 370 expected
files across eight costumes.

The new `harvest` case takes the crown route into Avel’s second phase.
Evade diagonally under the reaping turn, then commit to the heavy
counter. At tick 12,989 the Grafter has 2 health left. The blow takes
47 from Avel, leaving her at 106. The case ends while both fighters are alive.

Avel now turns over the shoulder through that recovery. Of 945 paired
combat trials, nine lateral attacks now register the breastplate
instead of the head. All hits and misses agreed, with one contact a
tick later. In the closer of these experiments the attacking glove
can enter the folds of Avel’s outer robe. The crown and mask clear
the chest across 4,133 distinct post-hit samples.

A seventeenth bank of lit air separates the high crossing from the
return walk. The 31 previous case reports still agreed except for
runtime and hashes. All 32 cases passed over 172,957 ticks.
The full-size opening and crown replays matched the previous 735
and 14,346 states and the 323 and 4,206 cue records.

### Leaflight

In the first bay, look along the oak door towards the hanging lantern.
The edge of its beam stops on the stone carving, leaving the ironwork
legible against much darker wood. A little reflected light reaches the
feet of the columns, the inside of the parapet and the middle steps.
Pass under the bridge on the way back. The narrowed bank of lit air
now leaves the upper lintel in shade.

The Grafter’s cloak gathers under the two pins, then opens into a
pleat just beneath the embroidered fork. The upper fold moved by up
to 69.43 mm in the bind pose. The cloth below 1.078 m retained its
shape. The 144,362 triangles, tear pattern, weights and cloth UVs
are unchanged. Both upper arms and both cuffs cleared the cloth in
19,510 sample instances, including repeated movements across cases.
The earlier garment had seven contacts on the right arm, 126 on the
left and 23 on the left cuff. This check covers the cloth. The sword
can still cross the right arm when raising guard.

Both full-detail replays retained all 735 and 14,346 states and the
323 and 4,206 cue records. The eight costumes matched all 370 files
from their individual bakes. All 32 cases passed over 172,957 ticks.

### Russet

Look under the hinges on the oak doors. The stain sits on each leaf
and follows it as the doors open. At the threshold the light skims the
flutes above the plinth. The stone directly beneath the lantern stays
pale. In the shrine and behind the carving there is a deeper trace of
soot. The nine assemblies use a reach between 35 and 128 mm.
Of 980,016 corners in the 103 receiving batches, 779,662 showed some
shelter. The washes added 5,528,859 bytes including glTF metadata.
The 808,430 triangles and the layout of all 1,456 batches stayed fixed.

On the silver pear, follow the grain around an old bud. The thin fibres
curl, then break at the drying cracks. The four grain maps changed.
The wood keeps the lighter worn ridges. Repeated bakes agreed at both
resolutions, including the wrap around the stem.

The approach and the full route through the crown kept all 735 and
14,346 states and all 323 and 4,206 cue records. The 32 draft playtests
reproduced the previous results through 172,957 simulated ticks.

### Vellum

Sprint with the sword low and then raise guard. The point now comes
round the outside of the elbow. The blade crossed the wearer in
645 of 1,416 starts with the old pose and in none with this one. The measurement excludes the
gripping hand and the first 40 mm of blade at the cuff. Interrupting
the block with a cut, thrust, heavy attack or parry gave the same input
timing, health and stamina in 1,620 trials. All 15,390 active strike
samples kept their tip and previous sweep point.

Walk slowly across the first stair, then sprint. The foot rolls over
the rounded end of the boot. The free elbow keeps at least 31.4 degrees
of bend on level ground. The pelvis moves 55.5 mm vertically over the
sprint cycle. In the 735 state gate recording the new poses change
397 hashes. Five footstep origins moved by up to 43 mm. In the 14,346
state crown route 13,410 hashes changed and 29 footstep origins moved.
The timing of all 323 and 4,206 cue records stayed fixed, including
the steps. Three steps on the short
route and 23 on the longer one select a different sample.
Every watched value, event and both final hashes still agree.

At the foot of the stairs, look at the open hollow on the mother tree.
The lip of new wood folds over the old split and a young ridge grows
into the branch. All 13 cages retain their mounts. The full tree gains
5,743 triangles. The small second sky image places the moon behind
the moving view of the bough. Both resolutions reproduced their two
sky files exactly on a second bake.

### Spindrift

On the bridge side of the approach a broken course exposes the ends
of the through stones. Follow one from its face over the lip and down
into the joint. The chipped profile should continue around the corner.
Look under the spout for layers of detached stone and traces of frost.
The chalk finish, narrower moss patches and light from the arcade
leave the wet joints visible. The castle has 32,109 parts in 1,456
batches and 4,363,879 triangles. The opening planting cell keeps
35 mounts at 345,578 triangles.

The spur against the moon now covers 1.52 percent of the disk in the
opening view, down from 3.79 percent. All 13 fruit cages stay in place.
The joined trunk and spur save 1,866 triangles on the full tree.

Follow the Grafter’s knees and ankles from behind during a climb.
Seven overlapping plates open around each calf. The new iron shells
end above a buff strap and a cupped heel. All 2,039 protected vertices
on each shoe keep their positions. The Grafter has 144,302 triangles.
On the separate 35,321 pose wardrobe test, lower plates touch the rear
greave in 8 left and 16 right samples, down from 4,739 and 5,141.
None occurred in the gate or ordinary gait subset. The earlier full
campaign wardrobe test still found 7 left and 11 right in deep folds.
Those tests used the motion before Vellum.

In the combined build all 370 costume files match the isolated bakes.
The 735 opening and 14,346 crown state hashes, watched values and events
match Vellum exactly. So do the 323 and 4,206 cue records, in order.
All 32 cases pass over 172,957 examined ticks.
