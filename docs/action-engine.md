# A high-detail third-person action game

**Engine programme · 18 December 2026** · [Product plan](plan.md) · [Engineering log](milestones/authoring.md)

The target is a navigable place that rewards close inspection and stays readable at speed. A person should see where a road leads, recognise the craft and history of an object, read the weight of an attack, evade by inches and tell what a blade just struck. The tools that make this possible must work in the next project an agent opens.

The director chose *Bloodborne* and *Dark Souls Remastered* as the quality bar for environments, materials and combat. The work here uses original designs, characters, places, sounds and motion. The references inform the questions we ask.

- Can a landmark teach the player the geography, disappear and reappear from a lower route that actually connects? [Hidetaka Miyazaki on the design of a connected city](https://gigazine.net/gsc_news/en/20150402-bloodborne-miyazaki-hidetaka-interview/) and [Bandai Namco on exploration in the remaster](https://www.bandainamcoent.com/games/dark-souls-remastered) suggest a stronger test than a view down a corridor.
- Can a change of light or construction distinguish districts while they still belong to one place? [Japan Studio's environment and equipment study](https://blog.playstation.com/archive/2014/11/20/new-bloodborne-environments-characters-weapons-unveiled/) places very different threats against warm skies and gives equipment distinct silhouettes.
- Can the player learn the cost of committing to a move from its motion and the opponent's response? [Japan Studio's combat presentation](https://blog.playstation.com/2014/08/13/bloodborne-on-ps4-new-combat-details/) pairs visual detail with decisions about when to attack.

## Baseline and experiment

Freeze the existing Keeper release of *Drowned Noon* on engine `f242c3cf`. Retain its executable, source, recordings and hashes. Use `5fef54b9` as the development control with launch timings. The previous games remain playable and serve as regression cases. Spend development time on the shared engine, public authoring libraries and small repeatable fixtures.

| Observation in Keeper | Question for the engine |
| --- | --- |
| The entrance at tick 906 establishes scale. At 4,278 distant walls repeat and much of the approach blends into mist. | Can an agent check route, backdrop, scale and focal hierarchy at the player's camera before detailing? |
| At 16,274 the mask has recognisable features. The cloth loses shape and the metal and stone show little distinction between open faces and deep recesses. | Can authors reuse real material response across props, fitted skins and weighted cloth? |
| At 16,628 and 18,620 it is hard to infer contact, impact material and weight from a still. | Can a replay locate the weapon, defender, reaction and stain on the same timeline? |

Preserve the location, lens, light and input when testing a single change. Produce separate pairs for design, model, material, light, animation and effects, then run them together. Inspect wide, walking, fighting and close views and the motion between them. Archive ungraded native frames. A beauty render in an external tool cannot stand in for the player.

## Build order and exit tests

The numbers are initial engineering targets. Record failures and costs. Change a target only with a documented reason. A technical pass leaves the art and feel decision with the director.

### 1. Give the agent a way to reason about design

Try the [reproducible brief and offline inspection](decisions/0241-art-direction.md), the [native camera survey](decisions/0240-camera-survey.md) and the [matched picture viewer](decisions/0245-matched-pictures.md).

Write a portable brief linking a place's function, materials, motif, history and traversal to named parts, views and specific observations. Assign a hero, supporting shapes and relatively quiet space per view. Give the agent a report that points back to an object, camera and source field when a promise fails.

- Derive screen occupancy, occlusion, contrast against the immediate background, repeated instances and useful texel density from the actual scene. Include close and moving views. Mark unsupported or obscured evidence explicitly.
- Plant an invisible landmark, an undersampled hero texture, a competing bright patch and a duplicated accent. Identify the responsible subjects in each case and clear the corresponding findings on repair. A missing view or empty sample must fail.
- Review picture pairs at 100% and thumbnail size. A histogram cannot judge taste, architectural logic or the meaning of a story detail. The connected agent interprets the evidence. The engine stays offline.

### 2. Build objects at three distances

Inspect the [chapel bell](decisions/0261-belfry.md) from below and inside. The same bronze profile determines the hollow casting, the clapper stop, the contact marks and the location of the toll. The [bell library](../authoring/belfry/README.md) takes a position and a pull event.

The [construction library](../authoring/architecture/README.md) has two independent [measured examples](decisions/0237-architecture.md). A gate and a mountain observatory share operations for fitted blocks, turned parts, metalwork, weathering and seeded variation. The [connected district](decisions/0247-district.md) links the gate to a lower watercourse, a chapel, a gallery and a return to the quay. Run the same route through both the blockout and the dressed version.

Make reusable metric construction tools for blockout, load-bearing forms and ornament. Preserve the opening, stairs, cover and collision while adding silhouette breaks, structural joints, bevels, fitted stone and timber, fasteners, carving and damage. Let water, handling and load explain where the finish changes. Reserve uniqueness for landmarks. Reuse plain components under a clear material budget.

- Generate two unrelated structures from versioned recipes. Rebuild twice with identical digests. Match the route and openings between blockout and finish to 1 cm. Report triangles, material allocations, bounds, connected parts and UV density.
- Inspect both from the traversal camera, at a turn and within arm's reach. Test the reverse side and shadows. Expose joints, silhouette breaks and wear at the right distances without visible cracks or obvious stamp repetition. Require an alternative layout without editing the generator.

### 3. Let surfaces carry small-scale detail

Follow [a painted glass drawing](decisions/0272-glazing.md) from the rose on the far gate to the image of the bell inside the chapel. At each distance check what the player can recognise and which outlines survive a change of exposure.

Compare [wet paving](decisions/0263-paving.md) under a moving lamp and at a low angle. Traffic changes the polish along the path. Bed the chipped edges in mortar and check the neighbouring drains for sharp points of light.

Use the [material baker](../authoring/swatch/README.md) to compare physical scale, finish and wear under a moving camera. [Eleven measured bakes](decisions/0244-metric-swatches.md) cover stone, two bronze treatments, leather, cloth, a scan and reduced-detail controls. Check the [occlusion path](decisions/0236-baked-occlusion.md) separately from the height channel.

Support authored local occlusion, relief, shared high-resolution textures, controlled wear and consistent scale. Preserve albedo, surface normal, roughness and metalness as distinct physical signals. Keep old projects pixel-compatible by default. Prioritise architectural stone, tarnished metal, worn leather and cloth. Keep one material definition through import, hot edits, packaging, film and play.

- Prove a recessed area loses indirect light while its directly lit neighbour stays legible. Test mark-free controls, recolouring and emission conflicts, moving illumination and oblique views. Preserve simulation hashes. Reject malformed, unused or ambiguous maps.
- Test relief on one flat course from opposite sides, a near profile, a grazing pan and a far view. Document where real silhouette geometry is required. Compare native frames with identical cameras. Check aliasing in motion and measure the extra texture memory and draw time.
- Give authors a way to bring in existing source maps as well as deterministic local recipes. Record physical coverage and changes of finish. Verify seams, channel use, normal validity and mip behaviour.

### 4. Light the geometry and keep the fight readable

Test a [fitted skyline](decisions/0266-skyline.md) with a moving camera. Check the nearest gables, parallax at middle distance and the break in the clouds behind the roofs. Preserve the focal building.

Mark [dry spaces](decisions/0260-weather-shelters.md) under roofs and test rain both ways through a doorway. Compare the dry threshold with an exposed terrace above the same room.

[The first light field](decisions/0243-irradiance.md) brings sky visibility and a diffuse bounce to moving receivers. Use [aimed light](decisions/0250-aimed-light.md) to separate a guard from the arch behind him. Inspect boundaries and thin walls. Compare [coherent screen reflections](decisions/0246-stable-reflections.md) with the sampled lobe on polished bronze and wet paving. Check the cost and visible limits of both during camera turns.

Evaluate directional light, sky and local bounce, practical lamps, contact shadows, fog depth and reflections in one place. Preserve colour in shadow and highlight detail on wet surfaces. Use deliberate foreground, middle distance and skyline values. Show the difference in a fixed exposure test before adding an exposure change. Keep attack silhouettes readable through smoke, bright windows and dark corners.

- Verify material, cast shadow and camera tests on opaque, weighted and moving objects. Compare the same camera at two sun angles, indoors, under a doorway and outside. Replaying a cut must restore the exact image on the same device.
- Include level and camera transitions, thin railings, wet stone and a moving weapon in motion tests. Report the slowest view and retain a cheaper profile. Keep authored atmosphere optional.

### 5. Tie combat to the performance

Test a change of [equipment](../authoring/wardrobe/README.md) on the same recorded encounter. Place the fighters first, then fit them. Compare reach, weapon attachment, exposed joints, silhouettes and the first frame after a spawn. Plain outfits preserve all state hashes. With [moving cloth](decisions/0268-wardrobe-sway.md), compare fight values, contacts and sound against the plain run, then check exact replay within the moving version.

At a corner, test the [shoulder view](decisions/0265-shoulder-camera.md) with a stick turn followed by a lock. [Bake decorative surfaces](decisions/0267-clearance.md) for sight and camera queries. Look at the actual picture for obstructions from the player, weapons and moving props.

Give the [fighters](decisions/0259-combat-instances.md) different [decisions](decisions/0257-opponent-decisions.md). Watch the shield guard commit after a delayed cue and the pursuer check an advance. Change a player's movement behind cover and require the guard's perception and decisions to stay identical until the player becomes visible.

Run the [combat study](../scenes/combat/README.md) or install [motion, combat and humanoid rules](../authoring/combat/README.md) in a project. The [first measurements](decisions/0238-motion-and-combat.md) cover sweeps, grounded motion, response and replay. [Authored motion](decisions/0242-motion-clips.md) supports retargeting and forward travel from glTF. Test [free movement and lock-on](decisions/0252-follow-camera.md) across the crypt stairs with a narrow turn and two nearby opponents. Check the transition between walking and attacking.

Use a portable rules library to define attacks, body volumes, guard, movement and responses. The simulation owns time, poses, resources and outcome. The same sockets that draw a weapon define the part that can hit. Resolve contact in a stable order and report the time within the tick, point, normal, direction, energy, material and outcome. Give authors control of buffering, commitment, stamina, poise, recovery and cancels. Avoid genre assumptions in the kernel.

- Test two weapons with different reach and timing. Require a between-tick hit, a shaft-only miss, a moving target, a wall, a perfectly timed evade, a late evade, a guard break, interruption and simultaneous strikes. Each intended contact lands once. Missing a target by 2 cm must remain a miss.
- Drive acceleration, braking, foot support, reach, grip and recoil from pose data. Measure planted-foot drift and weapon attachment error in metres. Inspect slow motion, normal speed, steep turns and collisions. Test a new attack from data alone.
- Verify identical world and event traces on replay, restore and input forks up to the changed input. Test input latency in play. A successful automated duel does not establish satisfying controls.

### 6. Make the response specific to the surface

See the [contact helper and spatial sound generator](../authoring/impact/README.md), [native measurements](decisions/0239-material-impacts.md) and [local blood settings](decisions/0248-local-blood-display.md). After [faster vertex uploads](decisions/0253-impact-vertex-uploads.md) the 64-launch case met its 720p draw and readback budget. [Surface transfer](decisions/0249-receiver-local-stains.md) follows a moving rigid blade or helmet. [Weighted marks](decisions/0264-deforming-stains.md) follow the same patch of cloth through a bend. In the drill the shoulder camera hides the first mark. Inspect the contact from the player's side as well as a witness camera and keep measuring window timing.

Drive particles, sound, recoil and persistent wet marks from confirmed contact. Separate a cut, an armoured deflection, a stone strike and a miss. Let velocity control the fan, gravity bend the path and the receiving surface determine the deposit. Support a reduced-blood setting and a bounded cost.

- Check the first surface hit, impact orientation, floor and wall adhesion, drying, expiry and pool exhaustion. No spray through the first facing wall. No floating puddles, duplicate deposits on a seek or blood from a blocked blow. Compare live, restored and cold replay at matched ticks.
- Inspect a slow cut and a fast cut from both sides with lighting on. Compare 1, 16 and 64 active contacts. Verify that turning off cosmetic presentation preserves gameplay.

### 7. Integrate and try to break it

Drive the route with [two sticks, triggers and buttons](decisions/0262-player-pad.md) through the same mapping as a window. Switch between instrumented runs and blind playtests. Give the player only the observations appropriate to the test.

Build one recomposable courtyard test with cover, a short stair, a wet threshold, a readable landmark, two contrasting opponents and a challenging camera turn. Use it to expose faults in the engine. A fresh project must be able to use each library independently. Re-run a second recipe and different moves without transferring a game's code or assets.

1. Record a 60-second encounter at 60 simulation ticks per second. Inspect the opening, closest miss, blocked heavy, hit, stagger and recovery. Replay all 3,600 ticks from source and a relocated native package. Restore mid-fight and verify the suffix.
2. On the development RTX 3060, measure a warmed 1920 × 1080 PBR route with p50, p95, p99, worst frame, adapter, peak memory and preparation time. Target 60 fps with p95 at or below 16.7 ms and p99 below 33.3 ms. Measure balanced separately. Report GPU readback and encode outside player timing. Preserve stress failures.
3. Save matched stills, a normal-speed clip and input logs. Inspect the worst view alongside the best. Have a fresh reviewer check route, material identity, visual hierarchy, motion, response and audio together. Record approval only when the director gives it.

## Beyond this test

The production goal adds authored performances and retargeting, multi-material equipment, foliage and hair, distant geometry and streaming, dynamic interiors, crowds, attack selection, spatial sound and level-to-level state. Test these against real bottlenecks in the courtyard and a connected district before expanding the adventure. A full 15–30 minute original game remains a later customer of the engine. Feature count, polygon count and passing tests alone cannot establish parity with the references.
