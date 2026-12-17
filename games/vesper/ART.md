# Vesper Keep art sources

## Sky

The 360° panorama in [eclipse.png](eclipse.png) sits behind the world. The towers, walkable surfaces, skyward gates and characters have their own geometry. The lighting engine uses the sky for diffuse light and reflections. A horizon row of 0.668 puts the centre of the red disc about 19.5° above level.

The original image came from the built-in image generator on 16 December 2026. Its SHA-256 digest is `2827f6f433656f70d6fb14afb11a2bf6908aaf6319c58dd0e67c379b124fcb9f`.

<details>
<summary>Generation prompt</summary>

Use case: photorealistic-natural, production sky texture for a cinematic dark-fantasy video game. Make an extremely wide 3:1 borderless single continuous panoramic colour photograph of THE SKY, as seen from high in the Carpathians above a sea of freezing violet mist on the night of an uncanny red lunar eclipse. This will wrap around a three-dimensional world as a cylindrical skydome, 360 degrees wide. The entire middle of the image is sky. CENTRED EXACTLY HALFWAY ACROSS at x=50%, at y=50% from top, a single, perfectly round, small, RED MOON engulfed in a flesh-red rusty eclipse, old dark-red marbled rock detail on its surface, bright thin imperfect coral rim and halo of scattered light on the clouds. THE MOON DIAMETER IS ONLY FIVE PERCENT OF THE WIDTH OF THE PANORAMA, 15 percent of the height. It is behind very fine ragged horizontal strands of cirrus. Tattered banks of monumental swirling photoreal layered slate thunderclouds and shredded rain curtains lit from the left in indigo, slate blue, charcoal, pewter and silver, opening at the centre around a luminous shaft of red haze, subdued rose gold, streaked diffuse pale ivory gleams in the distant cloud gaps on both sides. A huge ocean of storm clouds in every direction with delicate baroque interplay of light and shadow, texture and wisps, majestic and genuinely unsettling. Upper part richly textured and midnight blue with a few almost invisible pinpoints of stars. At y=70 percent from top the horizontal band of low, cold fog mingles with extremely distant shadowy serrated mountain ridges on left and right; near the centre a lower notch, where the ghostly crimson light filters down from the moon to the distant valley mist. Everything in the bottom fifth is featureless dark, cold grey-violet fog and atmospheric depth. Distant landscape only, never any foreground, vertical trees or buildings. Far left and far right edges share the same cold blue overcast dark clouds, making a seamless wrap behind the viewer. Very high contrast and rich blacks but subtle lighting and controlled highlights of an epic old movie on 65mm film. Absolutely straight level horizon. No people, creatures, wings, statues, settlements, prominent peaks, structures, lights on ground, trees, water, objects, text, title, interface, letterboxing, borders, split-screen, fisheye or lens flare.

</details>

## Street surface

The streets use [Cobblestone Floor 001](https://polyhaven.com/a/cobblestone_floor_001) from Poly Haven, available under [CC0](https://polyhaven.com/en/license). The [materials](materials) directory contains the original 1K PNGs for colour, ambient occlusion / roughness / metalness, displacement and OpenGL normals. The original normal is a preparation input. Filtered pixels can fall outside the engine’s unit-vector tolerance.

Rebuild both runtime maps from the repository root. The finish map uses its red channel for depth below the stone surface. The green and blue channels keep the original roughness and metalness.

```sh
mat=games/vesper/materials
out=$(mktemp -d)
cargo run --locked --release -p store --example tangent_field -- \
  "$mat/cobblestone_floor_001_nor_gl_1k.png" "$out/unit.png" 0.82
cargo run --locked --release -p store --example pack_relief -- \
  "$mat/cobblestone_floor_001_disp_1k.png" "$mat/cobblestone_floor_001_arm_1k.png" "$out/finish.png"
cmp "$mat/pave_unit.png" "$out/unit.png"
cmp "$mat/pave_relief.png" "$out/finish.png"
```

The pavement meshes, worn wheel paths and cast iron details are built by [stone.py](stone.py), [keep_paving.py](keep_paving.py) and [causeway.py](causeway.py). Raised and recessed markings share the same texture coordinates as their surrounding stones.

## Costume and architecture

The pilgrim wears a stamped mask, chased metal cuffs and a frayed travelling coat. [The cloth generator](pilgrim_weave.py) paints the original colour, relief and finish maps. [The costume](pilgrim_coat.py) and [the mask](pilgrim_mask.py) build the shapes and place the seams and fittings. [The pose rules](pilgrim.ts) drive them from the stride, the slope, the wind and the character’s actions.

[Cut masonry](keep_march_stone.py) gives the approach walls their courses. [Patina](keep_march_patina.py) gives the metalwork its oxidation and scars. [The road assembly](keep_march.py) places the architecture.

At the gate, look for the gilt wings of the nightingale on the [chapel grilles](keep_march_grille.py) and a tiny model of the sanctuary in the [mourners’ hands](keep_march_clock.py). The [stone and metal sheet](keep_march_course.py) supplies dressed stone, mortar, rain stains and hammered copper to the [gate](keep_march_porch.py), [street houses](keep_march_eaves.py) and [parapets](keep_march_iron.py). The [stone cutter](keep_march_quarry.py) lays out joints in metres and bevels the individual blocks.

The [funeral procession](road.py) stopped between the [toll galleries](keep_march_toll.py). Follow the [fallen petals and torn silk](keep_march_posies.py) to the [two stopped biers](keep_march_biers.py). The tapers have burnt down farther on the smaller one. The [memorial register](keep_march_offerings.py) holds copies of the papers on the road. Beyond it, one [quay crane](keep_march_hoist.py) still holds an empty cradle.

The [cloth and cable tools](keep_march_wake.py) fit the work to the slope and the stone piers. The [guild sheet](keep_march_loom.py) paints the folded bird, brocade, damp paper, timber and flowers, along with their relief and wet finish.

Each [rest lamp](reliquary_vigil.py) holds three twisting strands of blue glass under the wings of a clock. One wick among the candles has gone dark. The [bell stands and altars](reliquary_chime.py) share a ten-petalled rose for the ten voices. Look for its unlit twin in the hollow left after taking a keepsake. The [metalwork](reliquary_metal.py) uses a single [sheet of brass, enamel and glass](reliquary_gilt.py). The [moving bell](reliquaries.py) retains its shape so the final band still fits as it swings.

Ordinary project builds copy the baked PNGs here. To edit a material, run its generator from the repository root in a clean checkout. Each command replaces that set of three PNGs. Rebuild the project to use the result.

```sh
export PYTHONPATH="$PWD:$PWD/scenes:$PWD/games/saltline:$PWD/games/vesper"
python3 -B games/vesper/keep_march_stone.py
python3 -B games/vesper/keep_march_patina.py
python3 -B games/vesper/keep_march_course.py
python3 -B games/vesper/keep_march_loom.py
python3 -B games/vesper/reliquary_gilt.py
python3 -B games/vesper/pilgrim_weave.py
```

### The pilgrim’s reeds

Each wrist carries a [sliding fork](pilgrim_reed.py) with two unequal tines. The three sections run along the outside of the forearm. A quick strike opens one fork. A heavy strike opens both. The light continues past the steel to the outer reach of the rite. The [attack rules](pilgrimage.ts) determine damage, so the visual mechanism can change without altering reach or timing.

The [wrist solver](pilgrim.ts) keeps the fingertips and lantern clear of the brass housing. It uses the outermost points of both gloves to set a limit on the direction of the fingers while leaving the palm free to roll. On interruption the slides retract over several ticks.

Set `game` to an exported directory. The [mechanism check](check_reeds.py) reads its actual glove, lantern and runner meshes. It measures the stroke and wrist attachment at every replay tick and checks full extension on the left, right and heavy blows. It covers the mechanism on each arm. Contacts with the scenery or the other arm need separate checks.

```sh
eng run "$game/scene.world" --levels "$game/game.levels" --rules "$game/rules" \
  --inputs games/vesper/takes/crossroads.log --ticks 2410 --details spatial \
  --trace reeds.tsv --hashes reeds.hashes
python3 -B games/vesper/check_reeds.py "$game" reeds.tsv
```

In the [last exchange](coda_cast.ts), both hands turn palm up to catch the
nightingale. The contact stays fixed while the elbows and wrist guards
turn. For a complete journey, pass `--ending` and its final tick to
`check_reeds.py`. Use `--end 65673` for `journeys/keep.log` and
`--end 60577` for `journeys/return.log`. Both palms must come within
0.5 mm of the vessel’s centre at their authored support points throughout
the landing. The right hand keeps that support as the left opens.

The [light trailing each blade](rites.ts) follows six intervals of the
long tine’s movement. Each interval has two [filament meshes](rite_light.py).
Their [sliding ends](../../docs/decisions/0203-span-travel.md) meet halfway
along the curve. A hit can freeze the swing, so the history advances only
when the attack does. The wider arc is the sound wave released at impact.

To check the visible ends of the strands, use `--details mounted` in the
crossroads command above. Run `python3 -B games/vesper/check_wake.py reeds.tsv`
on the trace. Each pair of spans must meet the earlier blade tip within
0.25 mm and disappear when the strike ends.

### The Widow’s Ward

The [foundry](keep_foundry.py) frames a cracked [bronze bell](keep_ward_bronze.py). Chains and flues in [the hearth](keep_ward_hearth.py) show how the bell was made. [Storefronts and roof joints](keep_ward_timber.py) come from the same material sheet. The chapter camera follows the eclipse over the bell, cuts to the round window over the gate, then descends behind the pilgrim at the fork. Use the same `PYTHONPATH` as above and run `python3 -B games/vesper/keep_ward_finish.py` to rebuild the three [lacquer maps](keep_ward_finish.py).

Elian's [scarf](scarf.py) hangs above the first roadside plinth. The pleats, torn hem and brooch belong to one mesh. [The presentation rules](present.ts) move it within reach of a passing player, then draw it towards the hands when taken. The health increase on the message comes from the same value the builder writes into the rules.

### The Drowned Court

Two fish chasing a pearl recur in the paving and the torn lantern silk. The bronze face above the grille belongs to the [Ferryman](inundation_mask.py). The missing canopy, exposed lifting wheel and remains of his shoulders trace the old water line. The film begins under his crown, follows the tear channels to the grille and cuts back along the same axis to the wharf. The player can walk to both sides of that lock.

The [court](inundation.py) shares the approach stone and patina. Its extra maps supply submerged flags, copper relief and the worn mosaic. Rebuild them with the same environment as above.

```sh
python3 -B games/vesper/inundation_swell.py
python3 -B games/vesper/inundation_copper.py
python3 -B games/vesper/inundation_mosaic.py
```

### The four keepers

The [Votary](host_votary.py) wears a fan of eleven broken pitch pipes. The square notes embroidered into its [vestments](host_choir.py) end where the left sleeve tears away. One hand shields a spare face. The other throws a [pierced censer](host_thurible.py) on sixteen chain links. Four moving sections carry the swing from the wrist to the burning basket. Use the same `PYTHONPATH` as above and run `python3 -B games/vesper/host_vestment.py` to rebuild the three 1536 × 1536 maps.

The Singer, **The Voiceless**, carries a [pair of hinged psalteries](host_psaltery.py) behind her [porcelain face](host_singer.py). Watch their brass shutters. The instant they reach sixty degrees, the point of impact stays fixed and the traveller can leave the circle. Her palms rise, then drop together as the spell lands. The [long veils](host_veil.py) fold over the steps as she falls.

Use the complete east court input log in the exported game. The [check](check_singer.py) measures both calls from the meshes, follows all 25 parts through every hit stop and verifies the final rest. It checks 501 poses for joint gaps under half a millimetre and ground penetration up to 8 mm.

```sh
eng run "$game/scene.world" --levels "$game/game.levels" --rules "$game/rules" \
  --inputs "$game/takes/east.log" --ticks 3125 --details spatial \
  --trace singer.tsv --hashes singer.hashes
python3 -B games/vesper/check_singer.py "$game" singer.tsv
```

The [Iron Beadle](host_beadle.py) carries a [carillon](host_belfry.py) above each shoulder. As the hammers strike, the two halves of its [breastplate](host_cuirass.py) swing apart to reveal a small burning bell. Hitting a closed plate from the front deals less damage. The [Singer](host.py) opens a cage of reeds during its call. Both use [painted surfaces](host_loom.py) for the cloth, metal, porcelain and areas that glow. Run `python3 -B games/vesper/host_loom.py` to rebuild those three maps.

The [Beadle check](check_beadle.py) measures the closure, the hammer strikes and the articulated joints. In the [recorded duel](takes/seam.log), two frontal hits deal 32 damage while the bell is exposed and 5 after the plates meet. Set `game` to the exported directory and run these from the repository root.

```sh
eng run "$game/scene.world" --levels "$game/game.levels" --rules "$game/rules" \
  --inputs games/vesper/takes/seam.log --ticks 2730 --details spatial \
  --trace "$game/seam.tsv" --hashes "$game/seam.hashes"
python3 -B games/vesper/check_beadle.py "$game" "$game/seam.tsv" --story
```

The [hound](host_hound.py) wears a collar around a fan of quills. Its [jaw](host_hound_muzzle.py), [wrists, hocks](host_hound_limb.py), ribs and two tail links move independently. Repaint its three separate maps with `python3 -B games/vesper/host_hound_skin.py`. A normal game export uses the supplied maps.

To check the hound after an export, set `game` to the exported directory and run these commands from the repository root. The [check](check_hound.py) follows every mesh vertex against the Road's ground table, including stair treads. A trial requires an active animal, at least one landing within 11 mm of the floor, no overlap deeper than 14 mm and less than 0.5 mm of error in each leg link. The ground table omits decorative relief. Flight between footfalls is expected.

```sh
eng run "$game/scene.world" --levels "$game/game.levels" --rules "$game/rules" \
  --inputs games/vesper/takes/crossroads.log --ticks 1421 --details spatial \
  --trace pursuit.tsv --hashes pursuit.hashes
python3 -B games/vesper/check_hound.py "$game" pursuit.tsv 7 1150 1239
python3 -B games/vesper/check_hound.py "$game" pursuit.tsv 8 1381 1421
```

The [Votary check](check_votary.py) follows two attacks, the interrupted recovery and the fall. It verifies the angle and height of each strike, the gaps between the chain eyelets and the stillness of the last pose. Both checks use the same [rigid poses and ground measurements](check_pose.py) from a native replay.

```sh
python3 -B games/vesper/host_contact.py "$game/models"
eng run "$game/scene.world" --levels "$game/game.levels" --rules "$game/rules" \
  --inputs games/vesper/takes/corner.log --ticks 993 --details spatial \
  --trace votary.tsv --hashes votary.hashes
python3 -B games/vesper/check_votary.py "$game" votary.tsv
```

[Pose rules](host.ts) calculate joint positions from foot support, the district ground table, movement and attack progress. [The mesh builder](host.py) works with the same dimensions. Cloth panels and cuffs have a limited number of rigid links. Check the soles, hems and forearms in motion before changing their lengths.

On the last strike, each keeper catches its weight on its limbs, then its torso and head settle against the local paving or stair tread. The pose follows the incoming blow. These are authored reactions with ground contact. They do not add free bodies to combat. The [support sampler](host_contact.py) derives the landmarks in the pose rules from the generated meshes. After a rebuild, run `python3 -B games/vesper/host_contact.py PATH/TO/GAME/models` to check the landmarks. Append `--write` after a deliberate mesh change, then rebuild the rules and inspect the falls on flat paving and stairs.

### Choir and belfry

The [glazier](keep_glazier.py) paints the windows from paths for figures, birds, bells and roses. [The wall assembly](keep_lancet.py) places each pane behind its stone frame. The banners and runners use [a separate woven pattern](keep_vesture.py). The summit has [an outer ring of buildings](oculus_abbey.py), [frames for the dials](oculus_frames.py) and [mechanical instruments](oculus_instruments.py) around the last bell.

Regenerate the nine surface maps with the same `PYTHONPATH`.

```sh
python3 -B games/vesper/keep_glazier.py
python3 -B games/vesper/keep_vesture.py
python3 -B games/vesper/oculus_surface.py
```

Six of the windows send light across the crossing. [The transmission sheet](keep_prism.py) uses the same nine combinations of story and frame as the glass. Its clear pixels follow each aperture. The shaft travels down at 25.5 degrees and crosses the player, carpet and candle stands. Changing an opening or its stained glass calls for rebuilding the checked-in sheet as well.

```sh
python3 -B games/vesper/keep_prism.py
```

### Reading the fight

The Votary's chain falls across the left fork on a successful [parry](parry.ts). During the brief pause both weapons hold their pose. The silver burst and the sound come from the contact. From the repository root, record that moment using the full project and a built engine.

```sh
p=projects/vesper-keep
target/release/eng run "$p/scene.world" --levels "$p/game.levels" --rules "$p/rules" \
  --inputs "$p/takes/reply.log" --ticks 675 --hashes reply.hashes --details mounted --trace reply.tsv
python3 -B games/vesper/check_parry.py reply.tsv
```

The [check](check_parry.py) measures the fork against every chain segment, with a 2 mm limit. It also checks the seams, light, sound and stillness through the pause, then follows the counterattack and the killing blow.

The [seals](rite_seals.png) on the ground are original engravings. The thorn curves along the outer limit of a strike, the quills point down its sides and a rose sits inside a marked circle. The [body positions](rites.ts) still come from the attack clock and the floor slope. Each body carries both the [surface print](../../docs/decisions/0195-decals.md) and a few hot cinders above it. Regenerate the sheet with `python3 -B games/vesper/rite_seals.py` and `rsvg-convert` on the path.

The [interface source](illuminations.py) draws engraved gauges, emblems and lettering on one sheet. The game positions each crop independently. Advice for the last fight shares the objective corner so that the middle of the screen stays open for the Cantor's hands. The regular build uses the checked-in sheet.

To change it, install `rsvg-convert` and the P052 and Nimbus Sans fonts from URW Base 35. The second command uses FFmpeg to check the sheet's bounds, gutters and alpha at the edge of each tile.

```sh
python3 -B games/vesper/illuminations.py
python3 -B games/vesper/check_panels.py
```

### The Cantor

Fired porcelain covers the front of a black instrument. Two uneven brass eyelids hold small flames. When the [mask](cantor_visage.py) parts, two banks of ivory keys pull apart. Each [hand](cantor_hands.py) has five strings of bone links with a silver leaf on the nail and a red stone on the pad. The [brocade](cantor_cloth.py) carries rows of gold organ arches around the folds.

[The builder](cantor.py) places 100 visible parts from 36 models. [The poses](cantor.ts) keep a sole on the stone while the other recovers. Suspended bells and split cuffs trail the wrists. The cloth is posed, and folds can intersect in quick gestures. The cutscenes use the same parts as the fight.

The project reads the checked-in colour, relief and finish maps. This command runs the original [surface painter](cantor_glaze.py) and replaces all three `can_enamel` maps.

```sh
PYTHONPATH="$PWD:$PWD/scenes:$PWD/games/saltline" python3 -B games/vesper/cantor_glaze.py
```
