# Writing a game on this engine

This file is all you need to write a game. You do not need the engine's source.

A game is text files in one directory:

| File | What it holds | Who changes it |
| --- | --- | --- |
| `game.world` | the bodies, joints, values, views, sounds and labels of the world | you |
| `game.director` | intents, anchors, tolerances and values marked as fixed | the director only |
| `rules/*.ts` | the rules of the game, in TypeScript | you |
| `play.keys` | optional keyboard and controller map, replacing the default | you |
| `*.log` | recorded input, including what each player holds and when | you |

You run the game with the `eng` program. The world is simulated at 60 ticks per second. The same files and the same input always give the same world, bit for bit.

## First playable version

Start with the two ways a person can finish. Put the objective,
controls and progress in the game view. Give the player time to
read them. A missed catch should look different from a good catch
before either changes the score. For two seats use `w.player(1)`
and `w.player(2)` with separate input lines and the same key table.
Try the winning sequence without each player's contribution. Then
give one seat a short early turn and leave it idle for the rest
of the game. If the team can still win, look for a later obstacle
that needs a fresh choice from that player. Pair each press with
a release from the same seat. Try moving each player's actions
a few ticks early or late, independently of the other player.
Map one player's directions onto the other player's controls.
If copying the whole sequence wins, try a section where the two
players have different jobs at the same time.

**Write both routes with the first version of the game.** Before
starting the server, save the world, rules, key table and two input
files. For each file work out what a player can see, decide and
do at each turning point. Trace the positions, resources, deadlines
and final tick on paper or with a small calculation. Allow room for
a late press. A log records ordinary keys or pointer actions. The
rules should respond to the choices and measured state. They cannot
read which log you used. Give a mistake its natural consequence.
Never make a shortcut that sets the result.

**Use your first two launches to play both routes through.** See
[the input format](#3-input) and [the MCP exchange](#connecting-an-agent).
For a room with a `../server` launcher, work inside `game/`.

1. Open `../server win.log` with the intended winning input. Request
   `tools/list` and `status` in this same process. Use `film` for one
   tick to inspect the opening picture, then continue. For a route
   lasting 600 ticks, step 598 more and film one to see tick 600.
   Read the result, score, tick and hash. Close standard input and
   check that the server exits successfully.
2. Start a fresh `../server lose.log` on the same files with an input
   that makes a plausible mistake. Run through the consequence and
   check the result again. You can play the losing route first.
3. If either route missed, examine the last good state, fix the
   problem and keep a record of what failed. If you edit the game,
   verify **both** routes again from tick zero. Inspect the opening,
   action and endings. Try a different route and give every control
   a visible effect.

A `film` call advances time. The rule sees tick 0 on the first step.
A press at 25 is visible to the rule when you go from 25 to 26.
A preview with no input is a separate playthrough. There is no need
to open one just to list the tools. The launcher loads `game.world`
on startup. Check your working directory and keep separate number
ranges for scenery, pieces, views, labels and controls when generating
files. Two declarations of `50.body` will reject the whole world.

For a generated world, check the text **after** joining all the parts.
Two loops can issue the same ID even when each looks right on its own.
Run this small Python check in the game directory before launching.
It catches repeated keys and a missing final marker. The loader still
checks the actual values and assets.

```python
from pathlib import Path

lines = Path("game.world").read_text().rstrip().splitlines()
if not lines or lines[-1].strip() != "world.complete":
    raise ValueError("finish the file with world.complete")
seen = {}
for line, raw in enumerate(lines, 1):
    fields = raw.split("#", 1)[0].split()
    if not fields:
        continue
    key = fields[0]
    if key in seen:
        raise ValueError(f"{key} on lines {seen[key]} and {line}")
    seen[key] = line
```

If you generate your own models, check [the model scale](#model-scale)
before saving. Close both servers before making any more files in the
game directory. This includes extra test recordings. A recorder watching
the folder can see those as edits during the proof.

## 1. The world file

One value per line: `owner.field value`. The owner is `world`, `value`, `sound` or a stable ID (a whole number you choose; it never changes). End every world with a line containing only `world.complete`. The engine refuses a file missing that line, even when every earlier line is valid. Add new values above the marker in any order. `#` starts a comment. Lengths are in metres, angles in radians, +Y is up.

```text
world.gravity 0 -9.81 0        # optional; this is the default

1.body static                  # static or dynamic
1.shape box 20 1 20            # box: full size along x y z.  ball: radius
1.position 0 -0.5 0            # centre of the body

10.body dynamic
10.shape ball 0.4
10.position 0 0.4 0
10.rotation 0 0 0 1            # optional: unit quaternion x y z w
10.velocity 0 0 0              # optional, metres per second
10.angular_velocity 0 0 0      # optional, radians per second
10.colour 0.9 0.2 0.1          # optional: red green blue, each 0 to 1. Without it the ID picks a colour.
10.roughness 0.25              # optional, 0 glossy to 1 matte, default 0.8

50.view 45                     # a place the world is seen from: vertical field of view in degrees
50.position 3 11 12            # where the eye is
50.target 4 0 0                # the point it looks at
world.complete
```

Light from above and to the side casts shadows on other bodies. Colour and roughness apply to primitives and imported models. They affect the picture only. A shiny surface does not slide any further. See [the same colour in three finishes](../scenes/materials.world).

#### Static scenery

Use `24.collision off` on a static body to make a decorative light, background or instrument visible without blocking moving bodies. Keep its shape, position and any model. The body still has a pose and can hold a joint anchor. It has no contact pairs or physical gap measurements. Remove the line or set `24.collision on` to use the current shape for collisions again. Only static bodies support `off`. See [the lamp experiment](decisions/0145-scenery-collision.md).

#### Moving parts on a physical body

Give each part a stable ID of its own. This front wheel follows body 2 and uses three values that a rule can change during play.

```text
value.lift 0
value.steer 0
value.spin 0
10.mount 2
10.model models/wheel.gltf
10.position -.98 -.61 -1.63
10.slide y lift
10.rotate -y steer x spin
```

The renderer uses the parent's pose for the current picture, including the result of a landing or collision. `position` is local to the parent, in metres, and defaults to its centre. Optional `slide` adds offsets along the parent axes. Optional `rotate` turns around successive local axes in the listed order, in radians. Each line takes one to three axis and value pairs. Choose `x`, `y`, `z` or a negative axis. All values must be declared. Optional `10.show powered` hides the mesh and its light while `value.powered` is zero. Removing the parent hides its parts.

A mount requires a model. A `shape` alone is refused. It has no body, mass or contacts. Use the parent for forces and queries. The part can have its own `light`, `emission`, `flow` or `unlit` settings under the usual rules. [`10.colour .8 .1 .1`](decisions/0271-mount-colour.md) paints the part as it would a body, with sRGB red, green and blue from 0 to 1. A model without a material, with only `POSITION` and `NORMAL`, takes that flat colour and is white without one. A textured model is multiplied by it. A glTF material still needs its texture maps and `TEXCOORD_0`, so leave the material out of a flat-coloured part. `roughness` remains a body field. The 3D editor selects the parent when you click a part. Inspect a frame with `./game moment --case rescue --at 510 --query 10`. Visible parts appear under `mounts`, separate from `bodies`. Read [mounted model checks](decisions/0153-mounted-models.md) for replay and dependency examples.

For a cable, hose or strut, model one metre from the origin to local −Z. `span` points the mesh at a second body and scales its length to fit. Give both offsets in the respective body's local frame. Omit `rotate`. A missing end or coincident anchors hide the model.

```text
20.mount 2
20.position 0 -.056 -2.53
20.span 3 0 .022 -2.31
20.model models/towline.gltf
20.show hooked
value.hooked 1
```

To draw slack, repeat the mount under different IDs with adjacent `section` intervals such as `0 .5` and `.5 1`. Add `sag slack` to each and declare `value.slack .3` for a 30 cm drop at the middle. One straight section only uses the two ends. Supply any tension and collision rules separately. [Span checks](decisions/0154-visual-spans.md) cover the geometry and measurements.

Use [`end_slide`](decisions/0203-span-travel.md) when the second anchor also moves on its support. In the example above, `20.end_slide -z boom` and `value.boom .4` extend the far end another 40 cm along body 3’s local negative Z axis. The near end can still have its own `slide` along the axes of body 2. Each accepts up to three axis and value pairs. To draw a light trail, record past points in game values and use the same point as the end of one section and the start of the next. Hide or collapse the links after a teleport.

#### Lighting and motion

The PBR player and film renderer share these optional fields. Omit a field to restore its default. Each body example assumes the corresponding body exists. Use separate bodies for the display, lamp and moving surface. To [compare lights on the same poses](../authoring/AGENT.md#compare-lighting-on-a-moving-subject), use `./game relight` with a campaign recording and a lighting plan.

```text
world.sun .2 .29 -1 1 .56 .26 5550
world.ambient .61 .82 1 270
world.skylight .43
world.fog .68 .36 .235 .029
world.mist .35 .39 .47 .032 -2.72 1.38 .48 -.16
77.mist_volume 1 .57 .29 .28 1.3 5.4 2.4 4
77.position 0 0 -7.5
world.halos 1.22
world.projections models/windows.png
world.decals models/seals.png
26.decal 1.24 .62 .38 2.8 .92 0 0 512 256
world.reflections on
world.ripples 1.2 .34
value.rack 2.1
value.iris 0
world.focus rack iris
value.stops 0
value.chroma 1
world.grade stops chroma
world.clarity .9 .58
world.particles soft
world.weather rain .56 2.4 -.8
20.unlit on
21.emission 4 2 .3 mask
21.light 1 .42 .16 13800 4
22.flow 0 -.034
23.relief .009
24.capsule_shadow .081 .91 0 -.017 .014 0 -.042 -.157
25.emission 4 .65 .08 mask
25.additive on
25.fade flare
value.flare .625
26.projector 4 3 10 2 .018 0 0 448 336
27.opacity column
value.column 1
```

* [Clarity](decisions/0301-lens-clarity.md) takes two numbers from 0 to 1. The first increases fine local contrast, the second separates dark and light tones across the frame. Omit the line or use `0 0` to disable both. Try `world.clarity .35 0` on a moving camera before pushing the detail higher. Watch fine railings and distant foliage for shimmer. Judge, untonemapped views and captions ignore both controls.
* [Camera grade](decisions/0231-camera-grade.md) reads two values every picture. The first shifts exposure by −4 to +4 stops before tone mapping. The second sets saturation from 0 (monochrome) to 2 after tone mapping. The neutral pair is 0 and 1. Try a short transition to +0.7 stops after entering a dark room. Captions keep their own colours. Judge and renders with tone mapping turned off ignore the grade.
* [Projectors](decisions/0181-projectors.md) cast a coloured pattern along local −Z. Give the aperture width and height in metres, reach in metres, surface gain and scattering per metre. The optional final four integers select a pixel rectangle in the PNG, measured from the top left. The light follows the body. The camera's depth buffer limits the visible shaft. Choose the reach to end inside the intended room because other objects do not cast new shadows from this light. Up to 16 projectors share one sheet.
* [Contact shadows](decisions/0173-capsule-shadows.md) follow a body's pose. Specify a radius, peak opacity and two local XYZ positions in metres. Fit the segment inside a boot or a wheel. Check the shadow fades as the part leaves the ground. PBR and balanced use up to 64 nearby capsules when occlusion is enabled.
* Sun takes a nonzero direction **toward** the source (each component from −1 to 1), sRGB colour and lux. Ambient takes sRGB and brightness. Skylight scales the environment map from 0 to 10. Fog takes sRGB and exponential-squared density from 0 to 10. Colour channels run from 0 to 1. Brightness, lux and lumens run from 0 to 200,000.
* [Ground fog](decisions/0314-ground-fog.md) creates a still layer with a clear upper boundary. Give `world.ground_fog` sRGB (0–1), density per metre (0.0001–0.5), base elevation (−10,000 to 10,000 m) and taper thickness (0.1–1,000 m). For example, `world.ground_fog .7 .76 .86 .01 2 8` is full below 2 m and clears at 10 m. Combine it with a lighter `world.fog` to keep the horizon visible over a foggy valley. The renderer measures the path through the layer, so a clear slope above it can still be veiled from the valley floor.
* Mist collects near the ground and thins as you climb. Give sRGB, density per metre (0.0001 to 0.5), the base elevation (−10,000 to 10,000 m), the height over which density drops by a factor of e (0.1 to 120 m) and the wind along X and Z (−20 to 20 m/s each). Keep the base below a character’s eyes. Use ordinary fog for the distant skyline. The layer samples the nearest 96 m of the view.
* Use a [mist volume](decisions/0292-local-mist.md) to set a patch of air apart, for example warm dust in a doorway. Give it a free ID, sRGB (0–1), peak density per metre (0.0001–8), radiance multiplier in linear light (0–16) and full width, height and depth along the world axes (0.02–240 m each). Position its centre in metres. The ellipsoid fades to clear at its edge. The camera can pass through it. Opaque surfaces cut the view short, so a blade in front stays sharp. This effect applies colour to the air alone. Light the stone separately. Use at most [32 in the assembled world](decisions/0321-combined-mist.md). Higher IDs blend last. Avoid strongly coloured overlaps if you intend to walk around them. The fog switch controls the still layer, moving mist, local volumes and halos.
* Halos show light scattered around local sources. The strength ranges from 0.01 to 4. Mist and halos can be used separately. Both stop at opaque surfaces and run before transparent effects and the interface. Check a lamp behind a door and from a camera close to the source. A lamp just behind a thin door can still have part of its volume on the near side.
* Light follows the body centre. Give sRGB, lumens and range in metres (0.01 to 1,000). To [cast shadows](decisions/0190-point-shadows.md), append a near distance as in `21.light 1 .42 .16 13800 4 shadow .12`. Keep it outside the bulb, at least 0.01 m and below the light's range. At most two point lights in a world may cast shadows, including lights on mounts. Emission only changes the surface. Its three linear multipliers run from 0 to 65,504. Append `mask` to multiply the colour texture by the finish texture's red channel. Both textures must have the same dimensions. Unlit bypasses surface lighting and distance fog, casts no shadows and excludes emission. Mist still fills the air in front of an unlit object.
* Flow translates UVs on textured models in wraps per second (−100 to 100 per axis). The local tick sets the offset even on a backward seek. Soft particles add fading dust, tapered sparks and translucent sheets of spray.
* [Relief](decisions/0172-relief.md) gives shallow grooves and paving a visible change of depth as the camera moves. Pack linear depth into the red channel of the metallic-roughness map, black at the surface and white at the bottom. Set the depth as a fraction of a tile from 0.0001 to 0.05. Use on lit textured bodies or mounts without masked emission. The silhouette and collider stay the same.
* [Additive emission](decisions/0175-additive.md) draws a luminous surface over the colour behind it. Opaque geometry in front still hides it. Use this for sparks or a ribbon of light in PBR or balanced. Keep `unlit` and `relief` off on additive surfaces. This surface casts no shadow and emits no point light.
* [Fade](decisions/0187-solid-emission.md) controls emission on a solid or additive body or mount. Bind it to an existing value with `25.fade flare`. Zero turns the glow off and one restores full brightness. Values beyond those endpoints are clamped for display. On solid geometry the albedo, mask and depth remain intact. A point light on the same body keeps its own brightness.
* [Camera opacity](decisions/0228-camera-opacity.md) lets a rule reveal the player through one solid body or rigid mount. Start with `27.opacity column` and `value.column 1`. Set `w.set("column", 0)` for a clear view and restore one when the camera passes the column. PBR, balanced and rays clamp to 0–1 and round to sixteenths. At half, a fixed 4×4 pattern opens half the pixels. Other instances keep their finish. Collisions, shadows, lamps and projected marks continue. Use `fade` for emission or decal strength and `show` to hide a mount and its lamp. Skins and additive surfaces cannot take this field. Judge draws the solid.
* Weather draws fine slanted rain or drifting ash with occasional glowing motes. Give the kind (`rain` or `ash`), intensity above 0 through 1, then wind along X and Z in metres per second (−20 through 20 each). For slow embers try `world.weather ash .56 .45 -.23`. Omit the line for clear air. Weather follows the local tick, works independently of soft particles and has no collision or game-state cost. Opaque geometry hides the particles behind it. The field extends indoors, so leave it off in covered levels.
* Reflections switch to a more expensive deferred pass. Use `world.reflections on` for the sampled reflection or [`world.reflections stable`](decisions/0246-stable-reflections.md) for a coherent reflection of polished metal or wet paving. The [Windows software driver](decisions/0254-software-reflections.md) uses the coherent shader for both settings. In stable mode, roughness above 0.18 progressively reduces the contribution to zero at 0.42. Only visible geometry can appear in the screen trace. Check the moving camera and profile the result at your target resolution. Character skins use their own materials.
* [Focus](decisions/0191-focus.md) binds two numeric values. Give the distance from the camera along its forward direction in metres and the pupil diameter in millimetres. Try 12–32 mm for a portrait. Restore zero diameter for play and when skipping the shot. Captions remain sharp.
* [Rain impacts](decisions/0189-ripples.md) change the reflected light on smooth upward-facing surfaces. Enable either reflection mode and give the wave strength (0.001 to 2) and the upper perceptual roughness (0.05 to 1). Omit the line for a dry surface. Check polished floors under cover, since this effect has no roof test. Rain in the air is independent.

* [Decals](decisions/0195-decals.md) paint visible stone, steps or walls. Give a body the width, length and thickness of its printing volume in metres, then the colour intensity and opacity. An optional pixel crop selects a patch on the sheet. The body’s local +Y faces out and the top of the mark points towards local −Z. Drive opacity with `fade` for footprints or combat warnings.

#### Aiming light through a window

Give a [spotlight](decisions/0250-aimed-light.md) a free ID, a position and a point it faces. It has no body or collision. The beam below has a peak of 72,000 candela and reaches nine metres. Its full-strength region extends 12 degrees from the axis. It fades to zero by 31 degrees. The last two distances are a 9 cm source radius and the 12 cm near plane for shadows.

```text
740.spot 1 .61 .29 72000 9 12 31 .09 shadow .12
740.position 3.6 3.75 -3.4
740.target 0 1 -.5
```

Give colours in sRGB. Use 0–200,000 candela, range 0.01–1,000 m, outer angle 1–89 degrees and an inner angle from zero to strictly below the outer angle. Radius must be nonnegative and below range. Omit `shadow .12` to skip the shadow map. A shadow near plane must be at least 0.01 m and below range. A world can have [64 spotlights](decisions/0289-spotlight-budget.md), including two with shadows, in addition to the point lights. Keep the sum of spots and point sources selected for one indirect bake at or below 64. Keep a light away from the back of the window frame that would block it. Check the result from both sides in PBR or Balanced.

#### Baked light on moving subjects

A roof can keep the sky off a helmet while a sunlit wall puts colour back onto the coat below it. Choose stationary bodies, mounts and spotlights by ID. Include visible models, lamps and blockers. Omit animated props and people. In the directory containing the world, give XYZ bounds in metres and the number of cells along each axis.

```sh
eng bounce court.world --include 10000:19999 --min -18,-0.5,-32 --max 18,17,14 \
  --grid 39,19,52 --samples 192 --jobs 8 --out court.irr
```

Add `world.irradiance court.irr 1` before `world.complete`. The gain is greater than zero and at most eight. Run `eng bounce court.world` after edits to check the link. A stale selection needs a new output file and an updated link before packaging. The [lighting notes](decisions/0243-irradiance.md) describe the checks.

The box replaces diffuse sky light in PBR and balanced. Put the outer faces beyond visible receivers. Outside, only the other light sources and sky reflections remain. Try cells narrower than a wall near a dark room. Inspect both sides in motion. Look for large numbers of embedded samples, especially if the mesh has inward-facing triangles. A grid with 1–192 cells per axis can have up to 196,608 cells. Choose 32–4,096 samples per cell with at most 134,217,728 in total. CPU workers range from 1 to 32. Judge and hardware rays use their own lighting.

#### Distant landscape and reflected light

For long surfaces like lanes and roofs, PBR uses [anisotropic filtering](decisions/0176-sampling.md) on textures with mip levels. The balanced profile keeps ordinary linear sampling. A material that explicitly requests only the base level keeps that setting.

Put a still PNG beside the scene or in a subdirectory. A single line supplies both the PBR sky and the image used to light diffuse and glossy surfaces.

```text
world.horizon models/dawn.png 180 .821 0
```

Use `360` for an equirectangular image whose horizontal edges join. Use `180` for a half turn with the rear view mirrored. The next number places eye level as a fraction from the top, from 0 to 1. The last number turns the centre of the image in degrees, from −360 to 360. Zero faces −Z and 90 faces +X. Use the same angle per pixel horizontally and vertically. A complete sphere is twice as wide as it is high. A cropped strip fades into a solid colour above and below the picture.

Look behind the starting camera. If the two ends of a full sky have slightly different cloud cover, try `world.horizon models/dawn.png 360 .668 0 blend 8`. The renderer [overlaps the edges](decisions/0169-panorama-overlap.md) by eight degrees on each side. Use a width greater than zero and at most 30 degrees. Omit the option for a seamless source or a half turn.

For a small distant object, [add a patch of finer detail](decisions/0324-sky-detail.md) to the same sky.

```text
world.horizon models/dawn.png 360 .668 0 blend 8 detail models/moon.png 38 23 12
```

This centres the second PNG 38 degrees to the right of the panorama centre and 23 degrees above the horizon. Its horizontal field of view is 12 degrees. Draw it as a normal perspective view. Leave the edges transparent for an irregular outline. Use any heading from −360 to 360, elevation from −90 to 90 and width from 1 to 120 degrees. The patch appears once even on a half turn. It turns with the sky and contributes to reflections. Use a single RGB or RGBA PNG up to 16 MiB, 4,096 pixels on either side and 4,194,304 pixels total.

Choose `world.sun` separately to line up the shadows with the light in the image. `world.skylight` changes how strongly the sky lights objects. The horizon has no depth or collider. Use geometry for nearby ground and water. The fixed `judge` renderer keeps its original sky. See [the projection and lighting checks](decisions/0151-panorama.md).


A **static** body stays where it is until a rule or file edit moves
it. Both `place(x,y,z)` and `turn(x,y,z,w)` work on static bodies.
They change the collider too. These are absolute transforms, with no
swept path or inferred velocity. To turn around Z by angle `a`, use
`body.turn(0,0,Math.sin(a/2),Math.cos(a/2))`. Keep your own angle or
route progress in a world value. A dynamic body also responds to
gravity, contacts, `push` and `spin`.

For a board with rule-positioned static pieces, test the intended
positions in the rule. Static pieces can pass through each other.
For two rotated rectangles in the board plane, project their four
corners onto each rectangle's two edge directions. If the intervals
separate on any axis the rectangles are apart. When crossing a thin
line matters, check the swept segment between old and new centres.
Allow for the piece's radius or half-width. A body can cross a line
entirely between consecutive samples.

There is no emissive material or rule command to change colour.
For a flash, prepare a bright static piece and a contrasting surround.
Move them into view for the lit interval, then park them outside the
view and away from moving bodies. Avoid coplanar faces. A solid
highlight remains legible at small sizes where a thin border vanishes.

When a chain of joints jitters on the ground, `world.substeps 24` gives the physics solver more steps inside each 60 Hz tick. The default is 6. The accepted range is 1–48. Measure the extra work with `eng profile game.world --ticks 600 --frames 60 --rules rules`.

For a chain of slender capsules, try `world.joint_inertia axial` on a copy. Place each distance anchor on its capsule’s local Y axis, for example `50.anchor2 0 1.125 0`. One off-axis anchor, hinge or spherical joint on the capsule keeps its full tensor. All other shapes use the normal solver. The default is `standard`. Check repeated reversals and replay the original recordings. A [stable swing](decisions/0142-axial-links.md) can still change which player wins. The director can lock the choice with `80.fixed world.joint_inertia`.

If a heavily loaded part sinks through a support as it turns, try `world.contacts fresh`. The solver then recomputes contact points on each tick. The default `cached` lets it reuse nearby points. This changes motion and can cost more time. Keep the same setting when replaying a session. The [two-person carry](../scenes/body/tandem.world) uses fresh contacts. The director can lock the choice with `80.fixed world.contacts`.

If part of a falling character stops short of an impact and pulls
on its neighbour, try `world.impacts rotating`. This asks the contact
solver to anticipate the arc of turning parts as they approach a
static surface. The default `linear` preserves earlier landings. Check
any jumps again after changing it. Lock the choice with
`80.fixed world.impacts`.

For a fast rolling or thrown load approaching a thin door, try
`world.impacts loose`. It asks for contacts along a free body's next
translation when it can cover the normal search distance in one tick.
It leaves jointed characters on the linear policy. The three
`world.impacts` settings are alternatives. Test near misses and replay
with the same setting. See the [freight yard](../scenes/look/yard/README.md).

A capsule runs along local Y. Use `10.shape capsule 0.25 1` for a radius of 0.25 m and a straight section 1 m long. The two hemispheres bring its full height to 1.5 m. Both numbers must be positive.

To draw a model, keep the body's shape for contacts and add `10.model models/star.gltf`. Put `models/star.recipe` next to it. Paths start beside the world file. The engine reads local files only. A bad model or recipe refuses the entire change.

```text
provider fixture
prompt Five point star with two raised centres
seed 0
scale 1
triangles 20
```

Use one static glTF 2.0 triangle mesh with normals. Bake rotation and translation into the vertices. Use a single embedded data buffer or a sibling `.bin` file. Untextured meshes use the body colour. Scale and the longest side in metres must each be between 0.01 and 100. A recipe may lower the 20,000 triangle limit. See [the full import checks](decisions/0023-models.md) and [the sample world](../scenes/models.world).

By default all triangles must be connected. For a rigid assembly such as a vehicle body with mirrors, add `parts 3` to its recipe for exactly three connected pieces. Vertices at identical positions count as joined. All parts move together and share the same collider. Keep any independently moving pieces separate. See [rigid parts](decisions/0150-rigid-parts.md).

#### Model scale

Recipe `scale` multiplies each vertex coordinate. Use **`scale 1`**
when you already wrote the vertices in metres. A wheel spanning
0.09 m with `scale 0.09` becomes just 0.0081 m across and fails to
load. A unit wheel spanning 1 m with the same scale becomes 0.09 m.
An explicit collision shape keeps the dimensions in the world file.

If the glTF node also has a scale, multiply it by the recipe scale on
each axis. The recipe scale, each combined factor and the longest side
of the final bounding box must all lie in 0.01 to 100 inclusive. No
scaled coordinate can be more than 100 m from zero. For each axis
subtract the smallest vertex coordinate from the largest and multiply
by the combined factor. The largest of those three lengths is the
one to check. A very thin detail is fine if another side is long enough.

For a custom profile, see `mesh` in the [Glasshouse generator](milestones/night-4-authors/new/07/make.py).
It joins neighbouring rings with triangles, packs positions, normals
and indices in three buffer views and embeds the bytes with
`"data:application/octet-stream;base64," + base64.b64encode(data).decode()`.
Run generators only in your own model directory. This one also writes
the example world and sound files.

To **generate** a model from scratch, put this in `models/medal.recipe` and run `eng rebuild models/medal.recipe` from the directory of the world.

```text
provider shapes
prompt star 7
seed 41
scale 1.17
triangles 28
```

The program builds and checks `models/medal.gltf` beside the recipe. Use `10.model models/medal.gltf` to show it on body 10. Run `rebuild` after changing the recipe. An ordinary load or reload never executes a generator. An import can describe other origins, such as the `fixture` above. The two local providers are `shapes` and `enamel`. They use no account. The table covers `shapes`.

| Prompt | Geometry | Faces |
| --- | --- | ---: |
| `star N` | star with N rays and two raised centres | 4 × N |
| `crystal N` | two peaks on a belt of N vertices | 2 × N |
| `prism N` | solid prism with N sides | 4 × N |

N is a whole number from 3 to 64. Use an unsigned 64-bit seed. The seed varies proportions. Repeating the same prompt and seed gives identical geometry. Optional `scale` is applied once at import. Optional `triangles` lowers the import budget. If the build fails, the previous glTF stays as it was. A live session still needs a valid recipe to accept a change. Try [the three example recipes](../scenes/recipes/) and their [world](../scenes/recipes.world).

#### Textured props and fitted boxes

For a working example, run `eng rebuild scenes/enamel/flask.recipe`
from the repository root. Inspect [the whole world](../scenes/enamel/show.world)
or try the two lines below on an existing body in that same directory.

```text
10.shape fit
10.model flask.gltf
```

This centres the mesh on its local bounding box. Contacts use the
full box dimensions. The box rotates with the body. A bottle can
stand on the bench, though contact near a curved edge will be early.
Use an explicit shape to keep a custom collider and the mesh's
original origin. A fit needs at least 0.1 mm of thickness on all
three axes. Lock `10.shape` to prevent a resize or `10.model` to
protect the source files, including pixels in separate PNGs.

```text
provider enamel
prompt flask juniper
seed 50501
longest 0.32
triangles 1800
simplify yes
cost 0
```

`longest` sets the longest side in metres while preserving proportions.
Choose either `longest` or `scale`. The unscaled source after node
scaling must already be in the allowed range. Keep a mesh at or below
its budget or request `simplify yes`. This checks the source, removes
edges where the surface and UV layout permit it, then checks the
reduced mesh. The source can reach 80,000 triangles with this option.
The result must meet both the requested budget and the 20,000
triangle ceiling. The original source glTF retains its fine detail.
An impossible budget fails the import.

For a rigid model with fine detail, add `lod 6000 88` on its own
recipe line. This makes a second mesh with at most 6,000 triangles.
Set the first number below the triangle count of the accepted model.
The second is a size in pixels from 1 to 4096. When the projected
bounding box is smaller than this in both directions, the renderer
switches to the smaller mesh. Two instances may use different levels
in one picture. Both keep the same material, orientation and collider.
Import fails if the reducer cannot keep the bounds or the surface
checks. See [the balloon fleet](../scenes/look/regatta/build.py)
and [the projection test](decisions/0107-detail.md).

For local variations over a shared texture, supply an optional glTF
`COLOR_0` attribute. Give each position one `VEC3` of three 32-bit
floats. Each component from 0 to 1 multiplies the base colour in
linear light. White keeps the original surface. Split the vertices
to paint different colours on the two sides of an edge. Both levels
of detail keep the colours at the surviving corners. Byte colours,
a fourth channel and sparse accessors are unsupported. For a building,
[paint an assembly](../authoring/architecture/README.md#paint-a-wash)
or [stain the joints](../authoring/architecture/README.md#stain-sheltered-joints)
where neighbouring pieces meet.

Use one opaque single-sided glTF material with float `TEXCOORD_0`.
Supply the three required PNGs and any optional occlusion map as sibling filenames, embedded PNG data URIs or
buffer views. Each must fit in 4096 pixels per side and 4,194,304 pixels
total. Use the default sampler or linear filtering and repeat wrapping.
With the default sampler, `--render pbr` blends progressively smaller
versions of each map in the distance. Set glTF `minFilter` to 9729
(LINEAR) for a texture that must use only the original pixels.
The judge renderer always samples the full texture.

| glTF property | Meaning |
| --- | --- |
| `pbrMetallicRoughness.baseColorTexture` | Colour in sRGB. Optional body colour tints it. |
| `normalTexture` | Linear tangent-space normals, positive Z, scale 1. The engine rebuilds tangents on the reduced surface. |
| `pbrMetallicRoughness.metallicRoughnessTexture` | Linear green roughness, blue metalness. Optional body roughness multiplies green. |
| `occlusionTexture` | Optional linear red visibility to diffuse indirect light. White is open. Strength ranges from 0 to 1 and defaults to 1. |

Use the finish texture index for packed occlusion, roughness and metalness.
If you also need depth for `.relief`, an emission mask or a rig dye mask,
give occlusion its own image and texture index. A grayscale PNG works.
Keep both on `TEXCOORD_0`. The [material example](decisions/0236-baked-occlusion.md)
shows both layouts and the exact lighting test.

The default tint is white and the default roughness multiplier is one.
The [gate decision](decisions/0093-textured-models.md) covers the bounds
and the [film](milestones/night-5/films/enamel.mp4) shows the imported
flask. Use `flask ember` or `flask lagoon` for two other finishes. A
recipe's `cost` field is a record only.

A scanned normal map can contain short vectors after filtering. Prepare its
linear RGB data offline before assigning `normalTexture`.

```sh
cargo run --release --locked -p store --example tangent_field -- scan_nor_gl.png unit.png 0.82
```

The last argument multiplies the X and Y components before normalizing
each vector. Use 1 for the original slope. The tool accepts values from
0.01 to 4, requires positive Z and rejects unreliable near-zero vectors.
It writes a new RGB PNG and refuses to overwrite an existing path. Keep
the glTF normal scale at 1. The usual import checks still apply.

A world needs a view only if you want pictures of it. A rule can move a view (section 2).

**Values** are numbers with a name: the state of your game that is not a body. A score, whose turn it is, a setting, how many shots are left. Rules read and set them. Value names, action names and result words match `[a-z_][a-z0-9_]*`.

```text
value.turns 0
value.cell 1                   # a value that never changes is a constant your rules read
```

**Labels** are lines of text drawn in the world. `{name}` in the text shows the value of that name, so a label follows the game by itself. A label faces the view. Letters are drawn as dark capitals, with no background of their own. The sky and shaded faces can change the contrast. Give the letters a light backing and leave a clear line of sight. The alphabet covers A–Z, digits, spaces and ` :.,-+=/!%()<>`. Other characters appear as question marks.

```text
60.label TURNS: {turns}
60.position 2 0.3 -1.2         # the middle of the text
60.size 0.4                    # optional: the height of a letter in metres (0.3)
```

The words in a world label are fixed. Substitution displays numbers.
For changing words, keep the letters as numbers in world values and
convert them to text inside the rule each tick. For instance, if
`letter` runs from 0 to 5 then `"ABCDEF"[w.value("letter")]` gives
the letter to put in a [button caption](#pointer-buttons-and-text).
Make the button do something when pressed, such as selecting that
letter. For a permanent display with no click action you can move
small bars into letter shapes. See [the guess history in Vault 9](milestones/night-4-authors/strict/09/game/rules/midas.ts).

The centre of the text is the label's position. For `n` displayed
characters of height `h`, allow a rectangle of height `h` and width
`max(0, 6*n - 1) * h / 7` metres. The font has five dots per letter
plus one between letters. Count spaces. Values display up to two
decimals with trailing zeros removed. Size the backing for the
longest substituted value.

Labels face the camera plane and obey depth. The bottom of a tilted
label can sink through the top of a box. Start with the label centre
more than half a letter height above a horizontal surface. For a
vertical sign move the centre out from the face towards the camera.
For an oblique angle check all four corners. A guaranteed clearance
from a plane is half the label width times the absolute projection of
camera right onto the plane normal, plus half the height times the
absolute projection of camera up, plus a small gap. Use unit vectors.
Check a PNG at 640 × 360 for visibility, contrast and obstructions.
For interactive screen text, use a control in section 2.

### Screen artwork

Use panels for a title, map, gauges, icons and custom lettering. Provide one still PNG per level. Author the font and graphics in the PNG. The player keeps transparency and draws panels from low ID to high behind ordinary controls. Panels work in pictures, films and the game window. They have no bodies or hit areas.

```text
world.atlas models/dash.png
value.driving 1
value.speed 37
value.charge .62
810.panel 20 307 60 24
810.crop 0 0 40 48
810.digits speed 3
810.show driving
811.panel 20 335 92 5
811.crop 0 52 184 10
811.fill charge x
811.show driving
```

`panel` is left, top, width, height on the 640 × 360 screen. Fractions are allowed. `crop` is the same rectangle in integer source pixels, measured from the PNG's top left. The example expects a horizontal strip of ten 40 × 48 digits in order from zero through nine and a 184 × 10 gauge below it. Provide a small transparent gutter around unrelated images to avoid filtering across their edges.

For sharp lettering, choose the [sheet resolution](decisions/0200-panel-resolution.md) for the intended picture. At 1920 × 1080 a 100 × 12 panel covers 300 × 36 pixels. Draw the lettering at 300 × 36 or larger and keep the panel size unchanged. `world.atlas` accepts up to 8,388,608 pixels, 4096 per side and 16 MiB on disk. A sheet shared with decals or projections must fit their smaller 4,194,304 pixel budget.

When scaling a panel, the renderer [keeps filtering inside its tile](decisions/0216-panel-edges.md).
You can stretch one solid pixel into a full-width strip. Consecutive animation
frames and digits can touch. A fill reveals part of the original gradient.

Without a modifier, a panel draws one crop. Choose at most one of the following modifiers.

| Record | Display |
| --- | --- |
| `810.digits speed 3` | Round to the nearest integer, clamp to 0–999 and show three digits including leading zeros. Each digit takes one third of the destination width. Choose 1–9 digits. |
| `810.digits speed 3 right` | The same cells [without leading zeros](decisions/0270-trimmed-digits.md). 7 shows one digit in the right-hand third and leaves the other two thirds empty, so the number is right aligned in the panel. Zero shows a single `0`. `right` is the only alignment. |
| `810.frame gear 5` | Select a zero-based frame in a horizontal strip of five equal crops. Round down and clamp to 0–4. |
| `811.fill charge x` | Reveal the left fraction of both rectangles. Use `y` to fill from the bottom. Clamp the value to 0–1. |

Use `810.show driving` for nonzero or `810.show gear 2` for an exact match, plus `810.opacity fade` for opacity from zero through one. Declare every named value. `./game dependencies panel:coast:810` traces artwork and inputs. `./game moment --case rescue --at 500 --query 810` reports the visible rectangles. In a recorded 3D view, follow the camera and use **HUD** to inspect what was under the graphics.

Use [`810.offset dx dy`](decisions/0258-panel-offset.md) to move a gauge or mark by two world values measured in logical pixels, right and down. Its original rectangle stays inside 640 × 360. The new one can move past the edges and gets clipped along with its source. For a centred marker on a projected opponent, set the two values to `640 * p.u - 320` and `360 * p.v - 180` using [the current camera](../authoring/followcam/README.md). Hide it when the sightline is blocked.

To line up a world object with a button, start with a view at
`0 0 24` looking at `0 0 0` with a vertical field of view of
`21.239311` degrees. At world coordinate `z < 24` one screen pixel
in a 640 × 360 view spans about `(24 - z) / 960` metres. Call this
distance `s`. A point at `(x, y, z)` appears at
`(320 + x / s, 180 - y / s)`. For example, a crate panel centred
at `-4.525 -1.289625 2.28` appears at pixel `(120, 237)`. Put the
button at `x: 26` with `width: 188` for the same horizontal centre.
For another field of view on this axis, use
`s = 2 * (24 - z) * Math.tan(fov * Math.PI / 360) / 360`.
Recalculate when the camera or its field of view changes. Use each
part's final depth for both size and position. A label 12 pixels high
needs a height of `12 * s` at its own depth, even if its backing is
farther away. For a layered game, check the nearest silhouette first.
For instance, [Reedlight](milestones/night-4-authors/new/09/game/rules/album.ts)
uses the same points for drawing the bank and testing the pointer
against each segment. It checks reeds and birds in the pose that was
on screen when the player clicked, before advancing the flight.

A shadow can cross a sign even with a clear line of sight. The ink
stays dark, but the backing can lose contrast. The current light
comes from the direction `(0.5, 1, 0.35)`. In this front view an
object 0.7 m in front of a panel casts a shadow about 1 m left and
2 m down from the object on the panel. Allow for the object's
whole width and depth. Move both the panel and the letters towards
the camera past the front face of the caster, then recheck the
screen coordinates. Check the brightest and darkest frames and the
middle of any movement that could briefly cover an instruction. A
fixed button keeps its contrast through a change of view.

Give overlapping panels different front depths. Two boxes with
different centres can still have equal front depths. A box centred
at Z = 0.5 with depth 0.2 and one at Z = 0.4 with depth 0.4 both
end at 0.6. For a fixed layer order, move one face clear of the
other and check the smallest gap during movement. If a film
reports that the renderer did not settle, keep the exact world,
inputs, view and tick. Compare overlapping surfaces there and note
the failure in your results even if a fresh run happens to work.

**A body the input drives without a rule**: `driven s` adds `s` metres per second to the body's velocity each tick, times the actions `x`, `y` and `z` of a player (section 3). The player is 1 unless `player` says otherwise.

```text
10.driven 0.05
10.player 2
```

Joints tie two bodies together. Anchors are points in each body's own frame.

```text
20.joint revolute 2 3          # a hinge between bodies 2 and 3
20.anchor1 0.3 0.3 0
20.anchor2 0 0 -0.3
20.axis 1 0 0                  # in the frame of the first body
20.limits -2 0.1               # least and greatest angle

21.joint spherical 3 4         # a ball joint
21.anchor1 0 0 0.3
21.anchor2 0 0 -0.075
21.swing -1.2 1.2
21.twist -0.5 0.5

22.joint distance 4 5          # keeps two points between two distances
22.anchor1 0 -0.05 0
22.anchor2 0 0.03 0
22.limits 0 0.005
```

For a force-limited hinge, give the moving bodies real masses and the hinge a motor.

```text
2.mass 7.4                   # kilograms, scales the inertia with the shape
3.mass 3.4
20.motor 80 350 10 0 0       # torque cap, stiffness, damping, target angle, target speed
```

A rule can call `w.motor(20, -0.5)` to ask the hinge to bend. The target persists. The optional third argument is the target relative speed in radians per second, default 0. The angle must be inside the hinge limits. The cap in N·m must be positive. Stiffness in N·m/rad and damping in N·m·s/rad must be nonnegative. The motor applies equal and opposite torques. It can stall under load.

For a spherical joint use `21.ball_motor 140 4400 23 0 0 0 1 0 0 0`.
After the three motor parameters come a unit quaternion (x y z w)
and three angular rates in radians per second. These describe the
second body in the frame of the first. The three axes share one
torque cap. Call `w.ballMotor(21, {x:0,y:0,z:0,w:1})` for the neutral
rotation at zero target rate.

The bundled glTF character fits the articulated hiker. For example,
`10.skin hiker 11 12 20 21 22 23 24 30 31 32 33 34` puts it on
chest 10. List the head and pelvis, then thigh, shin, foot, upper
arm and forearm on the negative X side, then those five on positive X.
All thirteen must be distinct dynamic bodies without separate models.
Use the [hiker's joint directions and anchor spacing](../scenes/body/trail.world).
This binding only fits that skeleton. The loader names the first
missing or incorrectly spaced joint.

To size the physics from an artist's skeleton, follow
[the porter](../scenes/body/porter/game.world). Substitute the glTF
file for `hiker` in the same list. Keep the IDs, masses, limits, motors
and joint axes in the world. The following lines show the binding and
one of the thirteen bodies.

```text
10.skin mara.gltf 11 12 20 21 22 23 24 30 31 32 33 34
10.body dynamic
10.shape bone
10.mass 22
```

All thirteen shapes must say `bone`. Leave out the twelve pairs of
joint anchors. Only the pelvis accepts a starting position and
heading. To place the figure elsewhere, use a line such as
`12.position 4 0.985 -1`. Its height is measured to the centre of
the hips. Omitting that line lets the model set its own height.
Use `12.rotation 0 1 0 0` to face the opposite way. A unit yaw
quaternion `0 y 0 w` turns the whole figure around the hips.
Match any world-space controller targets to the new heading.
A change to the skeleton can change the physics on reload.
Fixed shapes, positions, anchors and skins still apply.

Use the [named standing rig](../scenes/body/porter/loom.py) and the
[recipe](../scenes/body/porter/mara.recipe) as export templates. The
importer expects a single closed skinned mesh with a textured material,
13 joints, five endpoints, inverse bind matrices and an embedded buffer.
The bind pose stands facing +Z with +Y up, with translation-only nodes.
Use `scale` and meet the triangle limit before exporting. A rig needs
its original skin weights. The static simplifier cannot preserve them.
For each joint, the vertices carrying any of its weight must form one
connected region. The same applies to the vertices carrying at least
half their weight from that joint. The importer joins matching seam
vertices first. Inspect the skin in motion, especially the gloves.
Mara marks the coat in the red channel of the roughness map with
`asset.extras.auteurTint` set to `roughness.r`. Set `10.colour` for
a different coat per player. Leave it out to keep the painted colour.
[Check a modified character](milestones/night-5/porter/README.md)
before reusing its movement rules.

For equipment, cloth, animals and figures with your own joints, use a
deforming mesh. Here is a strip supported by two pivots.

```text
10.body static
10.shape ball .2
10.position -1 0 0
10.collision off
10.deform ribbon.gltf 11
11.body static
11.shape ball .2
11.position 1 0 0
11.collision off
```

The first entry of `skin.joints` follows body 10 in world space. The
second follows 11. List up to 63 more bodies after the filename for a
total of 2 to 64. Use each body once. Put tint and roughness on 10,
and give rigid accessories their own mount. Leave the shapes in place
for physics. Only the mesh appears in the picture. Move the bodies with
rules or let physics supply the pose. Even child joints need world-space
poses. The glTF hierarchy describes the bind pose.

Use the [strip](../scenes/pennant/ribbon.world) to test your exporter.
Supply one translation-only skeleton, inverse bind matrices, four joint
indices and four weights per vertex, plus the same three maps as a
textured prop. Use `scale`, keep the original weights and stay within
20,000 triangles. Open sheets work. Paint a reverse side explicitly
if both faces must show. See the [exact file format](decisions/0232-deforming-mesh.md)
and the [wind test](../scenes/pennant/README.md) with 48 pivots.

To test a push, give a dynamic body `2.load 3`. Input stream 3 can then supply `force_x`, `force_y` and `force_z` in whole newtons at the centre of mass. Hold the input for the required ticks and release it. A 100 N load for 15 ticks supplies 25 N·s. See [the standing trial](../scenes/body/brace.world) and [input](../scenes/body/push.log). For chains with explicit masses the engine also resolves contact after the joints load the surface. Increasing substeps stiffens those contacts.

A joint cannot join two static bodies. Every number must be finite, a size must be greater than 0, and a key may be given once. A file with any error is rejected whole and the running world stays as it was.

Intents say what should be true of the world. Judges measure them (section 5). These lines belong exclusively to the director in `game.director`. The two bodies must be different. The anchors of ordinary joints stay in `game.world`. A director may add `30.drive 26` to hold 30 to make joint 26 keep the two approved anchors together. That joint and its anchors must stay out of the world file. See [the standing figure](../scenes/stand.director).

```text
30.intent hold 4 5             # a point of body 4 stays on a point of body 5
30.anchor1 0 -0.05 0
30.anchor2 0 0.03 0
31.intent touch 4 5            # the surfaces of 4 and 5 meet with no gap
32.intent plant 6 1            # a point of 6 does not slide on 1 while they touch
32.anchor1 0 -0.04 0
30.tolerance 0.02
31.tolerance 0.01
32.tolerance 0.05
```

## 2. Rules

A rule is a function of the world. Every rule runs once per tick, before the tick is simulated. It reads the world as it is and asks for changes. Put `.ts` files in one directory. They are plain scripts that share one scope: no `import`, no `export`. This is the whole API:

```ts
interface Vec3 { readonly x: number; readonly y: number; readonly z: number }
interface Quat { readonly x: number; readonly y: number; readonly z: number; readonly w: number }

type Shape =
  | { readonly kind: "box"; readonly size: Vec3 }      // full size along x, y, z
  | { readonly kind: "ball"; readonly radius: number }
  | { readonly kind: "capsule"; readonly radius: number; readonly length: number };

interface Body {
  readonly id: number;               // the stable ID
  readonly position: Vec3;           // metres
  readonly rotation: Quat;
  readonly velocity: Vec3;           // metres per second
  readonly angularVelocity: Vec3;    // radians per second
  readonly shape: Shape;
  readonly moves: boolean;           // false for a static body
  readonly touching: readonly number[];          // IDs of the bodies that touch this one
  push(x: number, y: number, z: number): void;   // adds to linear velocity
  spin(x: number, y: number, z: number): void;   // adds radians/s around world axes
  place(x: number, y: number, z: number): void;  // puts the body there; its velocity stays
  turn(x: number, y: number, z: number, w: number): void;  // gives it this rotation
  stop(): void;                      // both velocities to zero; pushes of this tick are added after
}

interface NewBody {
  readonly id: number;               // must not be in use
  readonly shape: Shape;
  readonly moves: boolean;
  readonly position: Vec3;
  readonly rotation?: Quat;
  readonly velocity?: Vec3;
  readonly angularVelocity?: Vec3;
}

interface View {
  readonly id: number;
  readonly fov: number;              // degrees
  readonly position: Vec3;
  readonly target: Vec3;
  look(from: Vec3, at: Vec3, fov?: number): void;
}

interface Outcome { readonly result: string; readonly score: number }

interface Player {
  readonly number: number;
  held(action: string): boolean;     // true while the action is held
  value(action: string): number;     // what it is held with: 1 unless the input says more; 0 if not held
  pressed(action: string): boolean;  // true in the first tick it is held
  released(action: string): boolean; // true in the first tick it is no longer held
  readonly actions: readonly string[];
}

interface Bounds { x: number; y: number; width: number; height: number }
interface TextField { text: string; changed: boolean; focused: boolean; submitted: boolean }

interface World {
  readonly tick: number;             // ticks simulated so far; 60 in a second
  player(number: number): Player;    // players are numbered from 1
  readonly input: Vec3;              // the actions `x`, `y`, `z` of player 1, as numbers
  readonly players: readonly number[];
  body(id: number): Body | undefined;
  readonly bodies: readonly Body[];  // every body, static ones too, in ID order
  touching(a: number, b: number): boolean;
  value(name: string): number;       // a value of the world file; throws if there is none of that name
  set(name: string, value: number): void;
  add(body: NewBody): void;
  remove(id: number): void;
  view(id: number): View | undefined;
  readonly outcome: Outcome | undefined;
  button(name: string, label: string, bounds: Bounds, player?: number): boolean;
  textField(name: string, prompt: string, bounds: Bounds, player?: number): TextField;
  motor(joint: number, angle: number, speed?: number): void; // hinge target
  ballMotor(joint: number, target: Quat, rate?: Vec3): void;
  effect(kind: "dust" | "sparks" | "spray", position: Vec3, normal?: Vec3): void;
  sound(name: string): void;         // play once if this tick succeeds
  soundAt(name: string, position: Vec3, gain?: number): void;
  music(name: string | null, gain?: number): void;
  ambience(name: string | null, gain?: number): void;
  report(result: string, score?: number): void;  // "won", "lost", any lower-case word
}

declare function rule(name: string, run: (world: World) => void): void;
```

Example: a ball that player 1 steers, and a game that is won when it touches body 30.

```ts
// rules/steer.ts
const BALL = 10;
const GOAL = 30;

rule("steer", (world) => {
  const ball = world.body(BALL);
  if (!ball || world.outcome) return;
  if (world.touching(BALL, GOAL)) return world.report("won", world.tick);
  const me = world.player(1);
  const x = me.value("right") - me.value("left");
  const z = me.value("back") - me.value("forward");
  // gain 0.25 m/s per tick while a direction is held, and lose 5% of the speed per tick
  ball.push(x * 0.25 - ball.velocity.x * 0.05, 0, z * 0.25 - ball.velocity.z * 0.05);
});
```

What you must know:

- **A rule keeps no state.** The loader accepts direct `rule("name", callback)` registrations, synchronous helpers and `const` literal data at file scope. Give every rule a distinct nonempty name. Constants are frozen. Put `let` and scratch arrays inside a function. Use `world.value` and `world.set` for anything the game must remember between ticks.
- A local variable or parameter may share a name with a helper in another file. For example, a local angle called `turn` can change during a pose calculation even if your movement library defines `function turn(...)`. Storing a reference to shared data in a local variable still leaves that data frozen.
- Each rule has 250 ms to return. A timeout names the rule and discards all commands for that tick.
- **Commands take effect together, after the last rule of the tick**, in this order whatever order you made them in: remove, add, place and turn, stop, push and spin, set, look, report. A rule does not see what any rule asked for in the same tick: after `world.set("turns", 3)`, `world.value("turns")` is still the old number until the next tick. Rules run in the order of their names; if two rules set one value, the later one stands.
- **Say how the game ends.** `world.report("won", score)` sets the outcome. Omit the score for zero. Physics continues. The most recent report persists until another replaces it. With several reports in a tick the last call in rule order wins. For a single round, draw the end screen and return if `world.outcome` exists. In a single world, a replay button can reset the pieces and values and call `world.report("playing")`. [Games with `--levels`](#connecting-levels-and-saving-progress) keep a win or loss final. Test for `won` or `lost` explicitly when deciding to stop. A fresh process starts with no outcome.
- **Show the result on the same tick.** Controls drawn on the reporting tick stay on that frame. Reporting a win or loss does not clear them. A caption built from `w.outcome` sees a new report one tick later. Use the local variable that decided the result to draw its first caption, then use the saved outcome on following ticks. Check the first winning tick and the next one.
- **Use a new number to change a coordinate.** `Vec3` and `Quat` have read-only fields even when a helper returns the vector. A statement such as `p.y -= 1` fails the type check. If `p` is the current position of a piece of static artwork, `piece.place(p.x, p.y - 1, p.z)` requests a new position. For a local calculation use `let y = p.y` and change `y`.
- **Do not write a size twice.** A rule can read `body.shape`, so a radius or the size of a plate is in the world file only. A number your rules need that is not a size is a value in the world file (`value.cell 1`).
- **`touching` is what the physics found in the tick before.** Before the first tick nothing touches, and a rule sees that two bodies touch one tick after they first do.
- **`world.raycast(from, to, ignore)` reads solid shapes at the start of this tick.** For example, `const p = car.position; const road = world.raycast(p, {...p, y: p.y - 2}, [car.id])` looks two metres down, excluding the car. A hit gives `id`, `distance` in metres, `point` and `normal` in world space. The ends count. Starting inside a solid gives zero distance and a zero normal. A miss returns `undefined`. Scenery with collision off is transparent. The lower ID wins ties. Supply distinct finite endpoints. See [surface queries](decisions/0148-surface-queries.md) for costs and saved game compatibility.
- **`eng clearance` prepares stationary art for scripted sight tests.** [The mask](../authoring/clearance/README.md) includes fixed scenery even with collision off. Use it with [the following camera](../authoring/followcam/README.md), check the bake after edits and inspect critical shots in `eng survey`.
- **Measure approach speed before contact.** The collision may have slowed a body by the time you see `touching`. Save the previous downward speed each free tick with `w.set("approach", Math.max(0, -body.velocity.y))` using a declared `value.approach 0`. On the first tick of contact read `w.value("approach")`. This is the last sample before impact. Account for thrust, gravity or a moving platform if your scoring requires it.
- A body added with `world.add` is there from the next tick. Give it its velocity in `add`; a `push` on it in the same tick is an error. You cannot remove a body while a joint refers to it.
- `set` on a value the world file does not declare is an error, so a slip in a name does not make a new value.
- No clock and no chance: `Date` is not there and `Math.random` throws. Use `world.tick`. `Math` functions give the same bits on every machine.
- Numbers must be finite. `world.body(id)` and `world.view(id)` are `undefined` for an ID that is not there: check them.
- If a rule throws, or a command is not valid, nothing of that tick is applied, the tick does not run and the command gives an error. Fix the file and run the command again.
- The files are checked with TypeScript in strict mode. A type error rejects all rule files and the rules that were running stay.

### Change a lens during play

The third argument to `look` sets the vertical field of view in degrees.
It must be finite and strictly between 0 and 180 at camera precision.
Use a smaller angle to fill the screen with a gesture while keeping
the eye clear of nearby props. For example, with a value named `close`,

```ts
rule("lens", w => {
  const view = w.view(1)!
  view.look(view.position, view.target, w.value("close") ? 31 : 53)
})
```

Calling `look(from, at)` keeps the angle at the start of this tick.
A cut to 31° lasts until you change it. Restore the gameplay angle on
every exit, including a skip. If several rules write the same camera in
one tick, the last complete view wins. Lens changes enter the state
hash and [framing checks](#checking-camera-framing).

### When a route almost works

Run the same input up to just before the missed target. Check the
body, its velocity and the next required action. Step one tick at a
time through the crossing. Compare an earlier press, a longer hold
and a later release in separate cold sessions. A gust can change how
far a piece travels after release. To inspect tick 120 in a new
session, step 119 ticks and film one. A film advances the world.
Use another process with the original files and a different log to
check the other ending.

### Pointer, buttons and text

Use the same 640 × 360 coordinate system in every window size. The top left is (0, 0), x increases rightward and y increases downward. Read `pointer_x` and `pointer_y` with `player.value`. Check `held("pointer_inside")` to distinguish the origin from a pointer outside the window. `pointer_down` is held with the primary button. In a window `held("pointer_click")` lasts one tick per press, even for consecutive clicks. A hand-written log holds an action until its release. On the tick after a single click, write `-pointer_click` or the rule will see more clicks. The view example in section 1 shows how to line a button up with a 3D object.

```ts
rule("setup", w => {
  const pilot = w.textField("pilot", "Name", { x: 20, y: 30, width: 220, height: 36 });
  const ready = w.button("ready", "Ready", { x: 250, y: 30, width: 90, height: 36 });
  if ((pilot.submitted || ready) && pilot.text.length > 0) w.report("ready");
});
```

Call each control once per tick with a unique action-style name. The last argument identifies the player, defaulting to 1. Use integer bounds inside the screen, including the left and top edges and excluding the right and bottom. Buttons return true on a press inside. Omitting a control removes it and its state. Click to focus a field, type or Backspace to change it, press Enter to submit or click elsewhere to blur. The rule reads the resulting text immediately. `changed` reports a change this tick. Player shortcuts stay muted while typing. The field stores up to 64 Unicode characters on one line. The small display font shows capitals, digits and some punctuation, with a question mark for unsupported characters.

For a fresh answer after submission, increment an integer world value
`attempt` and name the field `"answer" + w.value("attempt")`. On the
next tick the old field disappears. Prompt the player to click the new
empty field to focus it, as in [Reef Roll Call](milestones/night-4-authors/new/03/game/rules/reef.ts).

If a click ends the game, decide which controls to draw before calling
`w.button`. For example, inside a rule with a button rectangle `box`, use the same bounds as the button.

```ts
const p = w.player(1);
const x = p.value("pointer_x"), y = p.value("pointer_y");
const clicked = p.held("pointer_inside") && p.held("pointer_click") &&
  x >= box.x && x < box.x + box.width &&
  y >= box.y && y < box.y + box.height;
```

Use the same rectangle for drawing and testing. If the move wins,
draw just the result controls on that tick. A button you already
called stays visible for that frame. [Last Chime](milestones/night-4-authors/new/10/game/rules/chime.ts)
handles keyboard and pointer moves before drawing either set.

The same actions work in the input log. Use consecutive `text_0` through `text_15` for Unicode scalar values, −1 for Backspace and −2 for Enter. Release pulses on the following tick. Only type game data you intend to keep in input logs and snapshots.

```text
1 1 +pointer_inside +pointer_x=60 +pointer_y=46 +pointer_click
2 1 -pointer_click +text_0=65 +text_1=100 +text_2=97
3 1 -text_0 -text_1 -text_2
4 1 +text_0=-2
5 1 -text_0
```

**Caption width.** Use a height of at least 20 logical pixels for
double-size letters. The following limits include spaces.

| Control height | Character advance | Minimum width for n characters |
| --- | ---: | ---: |
| 10–19 | 6 | 8 + 6 × n |
| 20 or more | 12 | 8 + 12 × n |

Both dimensions must reach 10 to show text. The maximum stored
caption is 64 characters. A button shows the beginning that fits.
A field shows the end, reserving one slot for the caret while focused.
An empty, unfocused field shows its prompt. For example, 12 letters
at height 26 require width 152. Width 140 fits 11. After the tick,
`status` includes `clipped hint length 12 fits 11` if a control named
`hint` is that narrow. It still shows the full stored text. Check the
longest score and both endings as well as the opening screen.

Leave a visible gap between neighbouring controls. Two pixels at the
640 × 360 view separate two buttons of the same colour. A caption
can fit its button and still hide the ball or a score beneath it.
Inspect the exact frame that first shows a win or loss. Keep the
last action and its consequence visible together.

See the [menu game](../fixtures/menu/rules/menu.ts) and its [pointer recording](../fixtures/menu/pointer.log).

### Sound

Before combining two editable projects, run `./game assets --against ../other` from the first project. Look under `conflicts` for different WAV revisions using the same sound name. The report lists each definition by stage, world and line. Rename a conflicting sound in its declaration and its callers. Return codes are 0 for compatible sound names, 1 for conflicts and 2 for invalid arguments or unreadable inputs. This local CLI check covers sound names only. Check the combined game with the native loader.

Put `sound.bell bell.wav` in the world and put the WAV beside the file. Use a local 16-bit PCM WAV, mono or stereo, 8,000 to 96,000 Hz, up to 16 MiB. Names use the same alphabet as actions. To play a bell on a press, use a rule like this.

```ts
rule("bell", w => {
  if (w.player(1).pressed("ok")) w.sound("bell");
});
```

For stereo music and ambience, declare two more recordings, such
as `sound.waltz waltz.wav` and `sound.valley valley.wav`. A sound
placed at an object's location stays at the position of the strike.

```ts
rule("tower", w => {
  if (w.tick === 0) {
    w.music("waltz", 0.8);
    w.ambience("valley", 0.5);
  }
  const bell = w.body(10);
  if (bell && w.player(1).pressed("fire")) w.soundAt("bell", bell.position);
  if (w.outcome) w.music(null);
});
```

| Request | What the listener hears |
| --- | --- |
| `sound(name)` | A single play, preserving the original stereo channels. Calls can overlap. |
| `soundAt(name, position, gain?)` | A single play from a point in metres. The selected camera hears a mono source split between the speakers by direction. Amplitude falls to about 71% at 6 m and 45% at 12 m. Moving the view changes a note still sounding. |
| `music(name, gain?)` and `ambience(name, gain?)` | One stereo loop on each independent channel. The same name changes its level without restarting. Another starts at the beginning. Pass `null` to stop. |

Gain defaults to 1. Use 0 through 1. Zero gain leaves a loop running
silently. Positions round to signed 32-bit millimetres and levels to
thousandths. An unknown name, bad gain or invalid point fails the
tick. Only a successful tick can emit cues. Sound never changes the
simulation hash.

Local host and guests play the shared view's mix independently. If
you use one set of speakers, keep one window audible and start the
others with `--audio off`. A guest reads the same local files and
checks the recording revisions at join. Only the host runs rules.
For a playable example see [Sonnenpass](../scenes/echo/README.md).

`eng run` lists requests in rule order. For example, `sound 15 bell`
plays a plain bell and `sound 15 bell at -3000 0 -500 750` places it
at (−3, 0, −0.5) metres with gain 0.75. Both run on input tick 15
and start with picture 16. A stop prints `sound 15 - music 0`.
A timeline lists cues by picture tick instead. A film with cues
includes a stereo `timeline.wav`. A highlight with audible samples
includes `soundtrack.wav`. Both embed the track in the MP4 when
FFmpeg is available. See [the two-note example](../scenes/sound/)
and [its generator](../scenes/sound/make.py).

In `eng live` or MCP, `film` also returns a stereo WAV for a world
with sound files. A film starts on the next picture. Sounds begun
during `step` or `judge` continue at the correct time. A cold fork
or a successful rule or sound change clears playing sounds. A rejected
edit leaves the old mix in place.

### Dust and sparks

Use `w.effect("dust", point)` or `w.effect("sparks", point, normal)`
inside a rule. The point is in metres. The optional direction points
away from the surface and defaults to up. A wall on the right could
use `{x:-1, y:0, z:0}`. Each call starts a burst on the next frame.
Dust lasts up to 42 ticks and sparks up to 27. No particle can push
a body. More than eight calls across all rules in one tick or a zero
direction fails that tick.

Use `w.effect("spray", point, {x:0, y:1.2, z:.5})` for a splash.
Its direction also sets the strength. The engine clamps the length
to 0.125–2 and keeps the burst for 42 ticks. Add `world.particles soft`
to see mist and droplets. Otherwise the droplets are solid facets.
The [Saltline suspension](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/saltline/chassis.ts) uses wheel
contact speeds and the height of the water to choose where and when
to launch spray. The water and tyres belong to the game.

For [material impacts](decisions/0239-material-impacts.md), give the measured contact point and the launch velocity in metres per second. The new kinds are `pigment`, `water`, `chips` and `hotmetal`. For example, `w.effect("pigment", point, {x:2, y:1.6, z:-3})` sends liquid toward the first eligible static receiver. The [portable helper](../authoring/impact/README.md) can choose the response and play a positional sound. Add `world.particles impacts` to prepare those shaders during startup or `world.particles soft impacts` when you also use soft particles. Launches share the existing budget of eight per tick and count in the visible replay history. Preserve the executable with any revision-sensitive saves.

For a mark that turns with a [rigid part](decisions/0249-receiver-local-stains.md), call `w.stain(bodyId, localPoint, localVelocity)`. Give the contact in metres and the incoming velocity in metres per second, both expressed in the body's frame at impact. This uses one of the eight launch slots. The body must survive that tick. Removing the body later clears its marks. The [combat bridge](../authoring/impact/combat/transfer.ts) can apply this to the blade and the struck part.

For a [weighted sleeve](decisions/0264-deforming-stains.md) add `ID.stains bind` on its `skin` or `deform` owner. The point and incoming velocity then use the joint's bind frame. Follow the [surface export and hit projection instructions](../authoring/impact/README.md#stains-on-weighted-cloth-or-skin) to convert a world-space strike. Rebuild the table after editing the mesh or rig. Check the mark from both sides of the garment through the next pose.

Use [`--blood reduced` or `--blood off`](decisions/0248-local-blood-display.md) in a window or recording to limit or hide the pigment and its stains. The default is `--blood full`. Each player can choose independently. All choices preserve the recorded launches, other particles and sound cues. Blood painted into artwork remains visible.

A resting body stays in contact for many ticks. Save the previous
contact in a world value such as `value.down 0` so one landing
produces one burst. For a ball numbered 10 on floor 4 at height zero,
use the following rule.

```ts
rule("land", w => {
  const down = w.touching(10,4);
  if (down && !w.value("down")) {
    const {x,z} = w.body(10)!.position;
    w.effect("dust", {x,y:0,z});
  }
  w.set("down", Number(down));
});
```

`status` lists each active burst with its starting tick, kind, point
and direction. See [both drops](../scenes/effects/rules/drop.ts).

**Sharing code between games.** Every file of the rules directory sees the top-level names of the others. To use a file from outside the directory, name it in the first lines of a rule file:

```ts
/// <reference path="../../shared/boxes.ts" />
```

The file is loaded once, before the files that name it. Two files may not have the same name.

## 3. Input

Input is what each player holds: named actions. You choose the names; the engine gives them no meaning. A line of the log says what changes at a tick. What is held stays held until it is let go.

```text
# tick player changes
0 1 +right                     # player 1 begins to hold `right`
30 1 -right +jump              # lets go of `right`, begins `jump`
31 1 -jump
31 2 +aim=110                  # player 2 holds `aim` with the value 110
```

A held value is a signed 32-bit whole number other than 0. It defaults to 1. Change its strength with another `+aim=90` without triggering a new press. Release with `-aim`. Ticks start at 0 and must never go backwards. Several lines may share a tick. The rules see the final state for that tick. A press is two lines: `+fire` at one tick and `-fire` at the next; in the first of those ticks `player.pressed("fire")` is true.

`world.players` lists player numbers in ascending order for players with held or newly released actions. It can be empty. You can always ask for `world.player(2)`. Its `actions` lists held names, and a missing action has value 0.

The older form `tick x y z` (four whole numbers, strictly increasing ticks) is still read. It gives player 1 the actions `x`, `y` and `z` with those values for that one tick.

## 4. Running a game

`eng` is at `target/debug/eng` in the repository (build it with `cargo build`). Loading rules needs Node on the path and the TypeScript that `npm ci` put in the repository's `node_modules`, which `eng` looks for in the rules directory and the directories above it. So keep the game's directory inside the repository, or set `ENG_TSC` to the path of the `tsc` program.

Create a valid world and the rules directory before starting the process. The directory can be empty. Leave out `--inputs play.log` until the recording exists. The engine reads the input log once at startup. Restart to change the log or to replay from tick 0. A fork keeps the current tick.

Keep one world running and talk to it, one command per line.

```sh
eng live game.world --rules rules --inputs play.log
```

| Command | What it does |
| --- | --- |
| `status` | current body and joint counts after rule additions and removals, a separate `loaded bodies N joints M` line when the file counts differ, files, tick, rules, director values, named values, controls, clipped captions, active effects and the latest outcome |
| `step N` | applies what changed in the world file and rule files, then runs N ticks; prints `outcome word score` if the rules have reported one |
| `sync` | applies what changed without running a tick; lists each changed value |
| `body ID` | position, rotation, velocity and angular velocity of one body now |
| `judge N` | runs N ticks while the judges measure; one line per measured thing, pass or FAIL |
| `notes` | lists [saved observations](#leaving-a-note-in-play) for this world, in tick order |
| `note ID` | gives the observation, its tick, hash and evidence paths. MCP also returns the PNG |
| `queue JSON` | files two to eight passing alternatives for the director without changing the world or tick |
| `review N` | compares the session's opening world with the edited file for 1 to 600 ticks and returns the director's local page, without advancing or syncing the running game |
| `film N` | advances 1 to 600 ticks and returns local paths to 640 × 360 PNGs from the first view and an MP4 if ffmpeg is available |
| `fork` | rebuilds the world from the bodies as they are now, as a new timeline |
| `snapshot FILE` | writes the world to a file; `eng resume FILE` goes on from it |
| `quit` | ends |

Every answer ends with a line that starts with `ok tick T hash H` or `error ...`. The hash covers body motion, values, controls, active effect launches and outcome. The tick itself is separate, so a motionless game can keep the same hash as time passes. You change the game by editing its files with your own tools while `eng live` runs; the next `step`, `sync`, `judge` or `film` takes the changes in.

### Connecting an agent

Use `eng mcp game.world --rules rules --inputs play.log` over standard input and output. A client sends one JSON-RPC message per line. Wait for the initialize reply before sending the notification. Send a request, read the matching reply, then continue.

```jsonl
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"author","version":"1"}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"step","arguments":{"ticks":60}}}
```

Look at `result.content[0].text` and `result.isError`. A tool error can say `error at tick 0: ...`. A successful judge call can still show failing judges. Read the counts. Use `{}` for status, sync and fork, `{"id":10}` for body, `{"file":"save.txt"}` for snapshot and `{"ticks":60}` for step, judge, review or film. Close stdin to leave MCP. Only live accepts `quit`.

Open the returned picture paths locally. The film report compares the mean time to draw and save a PNG with a 40 ms budget. The first frame includes warmup work, so even a successful one-frame preview can show `OVER BUDGET`. Use a longer film to measure speed. Review compares both versions from tick 0 without advancing this session. Leave the director's decision to the director.

When more than one fix passes, keep the world synced and file them together. Use a short name and a map of world keys to one-line replacement values. Use `null` to remove a key. The server runs the baseline and each option from the same current snapshot for 1 to 600 ticks. Give physical edits enough ticks for the normal settling rule and measurements. An option that fails or loses a judge refuses the whole filing.

```text
queue {"ticks":300,"options":[{"name":"Raise the handle 22 cm","set":{"5.position":"0.3 1.72 0.6"}},{"name":"Let the shoulder bend to 0.5 rad","set":{"20.limits":"-2 0.5"}}]}
```

MCP accepts the same JSON object as the `proposal` argument to `queue`. Each option must change different values or give them different settings. The review page lists the queue and saves the director's choice separately from film approval. A choice records the preference only. The [reach script](milestones/night-3-reach.py) files the example on `scenes/m4_reach.world`.

Other commands:

```sh
eng film game.world --ticks 240 --rules rules --inputs play.log --out film/   # one PNG per tick, and film.mp4 if ffmpeg is there
eng run game.world --ticks 600 --rules rules --inputs play.log --hashes h.txt # one state hash per tick
eng diff old.world new.world                                                  # the values that differ
```

To check a game, play it with a recorded input log and read its outcome and values:

```sh
printf 'step 400\nstatus\nquit\n' | eng live game.world --rules rules --inputs play.log
```

### Lighting a film or game

The default `--render judge` preserves the earlier fixed light.
For a softer image with sky reflections, contact shadows, depth haze,
bloom and smoother edges, pass `--render pbr`. The PBR camera maps
the highlights of its HDR image to the display with an ACES curve.
The same camera works with the [textured model gate](#textured-props-and-fitted-boxes).
The light and the materials never enter the simulation trace.

```sh
p=scenes/look/realistic
eng film "$p/show.world" --rules "$p/rules" --ticks 240 --out target/first-ascent --size 1280x720 --render pbr
eng play "$p/show.world" --rules "$p/rules" --render pbr
eng profile "$p/show.world" --rules "$p/rules" --ticks 240 --frames 60 --size 1280x720 --render pbr
```

The profiler reads the world and input log and compiles the rules once.
Each timing pass starts its own simulation and script context at tick zero.
Use `setup import_ms` to see the cost of preparing the shared inputs. With
rendering enabled, `renderer_ms` covers device and renderer creation and
`warmup_ms` covers the first picture. Both sit outside the sampled frame
times. Use `--frames 0` to omit graphics entirely. Run the command again
after an edit to measure the new revision.

On an adapter with experimental ray queries, `--render rays`
uses the same PBR camera and traces nearby diffuse light instead
of estimating occlusion from the screen. A bright wall behind the
camera can tint a character. A roof can put the wall in shade and
reduce that tint. The trace uses opaque triangle meshes including
skinned clothing. The secondary hit uses the object's average diffuse
colour multiplied by the mean vertex paint on the triangle it hits.
Visible surfaces interpolate paint between corners.
It does not trace a sharp reflection in glass or polished metal.
The bounce fades out at four metres. If this mode reports missing
hardware, choose `--render pbr` or `--render judge`. See the
[paired films and device test](milestones/night-5/rays/README.md).

Use a fresh output directory for each film. All three modes check
consecutive renders of each frame for exact agreement on this
machine. The profile clock measures one draw and readback after
warmup. The film clock also includes warmup, settling and PNG
writing. They answer different questions.

The option also works with `highlight`, `review`, `host`, `join`,
`mcp` and `live`. Choose it when opening the session. A host and
guest may use different lighting. Each film or review from that
agent session uses its chosen camera settings. On a device that
cannot run ambient occlusion, use judge mode. The reflection map
contains the sky only. A passing actor does not appear in a mirror.

### Directing a scene from a text file

Put your shots, acting instructions, sounds and subtitle keys in
`intro.timeline`. The [First Lift scene](../scenes/body/post/) is playable.
The same timeline runs in a window, in a film and without drawing.

```sh
p=scenes/body/post
eng play "$p/game.world" --rules "$p/rules" --timeline "$p/intro.timeline" --for 660
eng film "$p/game.world" --rules "$p/rules" --timeline "$p/intro.timeline" --from 400 --ticks 180 --size 1280x720 --out target/post-cut
eng run "$p/game.world" --rules "$p/rules" --timeline "$p/intro.timeline" --from 400 --ticks 180 --trace target/post.tsv --hashes target/post.hashes
```

Time is in absolute ticks, 60 per second. These last two commands start at
picture 400 and end at 580 inclusive. A seek quietly replays the earlier
input and rules from the start. Give it the same `--inputs` as the original.
The cost grows with the length of the prefix. A window recording includes
that prefix and the applied actor actions. For the same shots and sound,
supply the timeline again at replay. In a timeline run the cue tick is
the first picture with the sound. A sound emitted by a rule on step 12
is first heard on picture 13. The film folder has the exact 48 kHz stereo
`timeline.wav` alongside the pictures and the MP4.

Here is a short take for the same world. Save it as `short.timeline`.

```text
timeline 1
move 0 147 91 92
sound 0 air
walk_to 0 330 1 0.24 1.25
cut 147 93
subtitle 156 275 question
look_at 282 562 1 1.08 3.38 5.65
cut 310 96
gesture 348 510 1 wave
sound 515 bell
release 600
timeline.complete
```

Beside it, `short.strings` holds one entry per line. This version supports
printable ASCII, up to 88 characters per subtitle. Lines starting with
`#` in either file are comments.

```text
question Then who do you wave to?
```

| Instruction | What happens |
| --- | --- |
| `cut T VIEW` | Select a numbered world view immediately. |
| `move START END A B` | Begin on view A and ease the eye, aim and field of view to B. Stay on B. Both views can be moved by rules. |
| `release T` | Return to the game's normal view or the one named by `--view`. |
| `sound T NAME` | Start a sound declared in the world. Earlier notes still playing at a seek continue from their offset. |
| `subtitle START END KEY` | Display the string on the screen. The end tick is the first frame without it. |
| `walk_to START END PLAYER X Z` | Supply a destination in metres. The game decides how to walk. |
| `look_at START END PLAYER X Y Z` | Supply a point in metres to look at. |
| `gesture START END PLAYER NAME` | Ask the game to perform a named gesture. |
| `clip START END PLAYER CHEST NAME` | Sample an [animation on the character](#acting-out-animation-clips) as joint requests. |

A span begins at START and excludes END. A move already selects its
opening view. Do not cut at the same tick. A player can walk, look and
gesture together, with one active instruction of each kind. The timeline
owns the `stage_` actions for these players, including the gaps. Other
actions, including controls for the same player, remain available.

Read `w.player(1).held("stage_walk")` and `.value("stage_walk_x")`,
`.value("stage_walk_z")` for the destination in **millimetres**. Gaze
uses `stage_look` and `stage_look_x`, `stage_look_y`, `stage_look_z`.
A wave sets `stage_gesture_wave` and `stage_gesture_age`, starting at
zero. A missing coordinate reads as zero. Check the active flag first.
The [actor rule](../scenes/body/post/rules/) shows how to follow a mark
and blend a greeting into the walk. The timeline cannot move a limb.
An unhandled gesture has no physical effect.

The optional `--trace` file records each visible tick, hash, camera,
subtitle, onsets, input that produced that frame and dynamic bodies.
A view is its ID, eye XYZ, aim XYZ and vertical field of view in degrees.
Each body is an ID, position XYZ and rotation quaternion XYZW. Use these
readings to check that the actor really moved. For a mid-scene window
the trace starts at the seek point, while `--record` starts at zero.

### Acting out animation clips

Use the [Signal example](../scenes/body/signal/) for authored motion.
Each glTF track gives a joint a desired rotation. The motor can miss
it. A hand stops against a wall and a character misses a seat if it
is too far back. The skinned costume follows the simulated bones.

```sh
p=scenes/body/signal
eng play "$p/game.world" --rules "$p/rules" --timeline "$p/show.timeline" --for 755 --render pbr
```

```text
timeline 1
cut 0 90
clip 85 245 1 10 wave
clip 265 408 1 10 point
clip 434 755 1 10 sit
timeline.complete
```

Here, player 1 controls the character with the skin on body 10.
Schedule at most one clip at once per player and per skeleton. Leave
at least two ticks. The first request comes at START, the last at END
minus one. Playback stretches the clip from time zero to its last
key. A track holds its endpoints before or after its own keys.

Export each named animation on the same [measured glTF
rig](../scenes/body/signal/build.py). Use a lower-case action name
of at most 64 characters. Reserve `age`. Each channel targets a single
non-root joint's local rotation. Use packed float seconds with
matching minimum and maximum, then unit XYZW quaternions. Use LINEAR
for a constant angular speed between keys or STEP to hold a pose
request until the next key. Times increase strictly. Keep translations,
scales, endpoints and the root out of the tracks. A hinge turns only
about its own axis. Add an intermediate key for a turn over 180 degrees.

A rule can mix the requests with its own steering and balance. See
[the rule](../scenes/body/signal/rules/perform.ts) and its [helpers](../scenes/body/clips.ts).
Read `stage_clip`, `stage_clip_wave` and `stage_clip_age` for presence,
name and age in ticks. Read `stage_motor_63` for joint 63. A value
of 1 supplies `stage_motor_63_angle` in millionths of a radian. A value
of 2 supplies `_x`, `_y`, `_z`, `_w` in millionths. Normalise the
quaternion after conversion. A missing motor request reads as zero.
Call `w.motor` or `w.ballMotor` to act on a request. Keep the existing
goals for joints you control separately.

Plan the handoff at END. Run the Signal command with `--for 995`
to watch the four seconds after the last key. The clip has stopped.
The game remembers its seated requests while both thighs are on
the bench. Later arm or head tracks replace their own requests
temporarily. A new leg track replaces the seated instruction.
Start it from the previous goals. Switching straight to standing
can launch the actor backwards.

Author seated gestures from the seated hand positions when possible.
Signal also adapts the two standing clips named `wave` and `point`
around the saved arm angles. Other tracks keep their own targets.
Reusing the standing wave can briefly unload a boot even while it
looks planted. See [the seated example](decisions/0108-seated.md).

### Letting a player answer

A conversation can change the world. Put the names and links in
`ride.dialogue`, with a sibling `ride.strings` for the words. A world
for this example needs a view and `value.route 0`.

```text
dialogue 1
start 30 1 tickets
node tickets inspector question
choice hill book route 1
choice lake book route 2
node book inspector confirm
choice yes end
choice again tickets route 0
dialogue.complete
```

```text
inspector Ticket inspector
question Where are you going?
hill Up to the hut
lake Down to the ferry
confirm Print the ticket?
yes Yes, please
again Change destination
```

Run `eng play level.world --dialogue ride.dialogue --record trip.log`.
To translate, keep the keys and add `--strings cs.strings`. Repeat
`--dialogue ride.dialogue --inputs trip.log` when you replay with
`run` or `film`. The words can change at replay. The order of nodes
and answers matters. Keep the same graph, rules and world.

- `start TICK PLAYER NAME` opens that node on picture TICK for the
  given player. A held key carried across that boundary cannot answer.
- `node NAME SPEAKER LINE` looks up two keys in the strings file.
  Write one to three `choice TEXT NEXT` rows immediately below it.
  `TEXT` is also a key. `NEXT` is another node or `end` to close.
  A loop must have an exit. Every node and translation is checked
  before the first tick.
- Append zero or more pairs of value name and finite number to a
  choice. They take effect together before the rule on the answering
  tick. Here a rule can read `w.value("route")` that same tick. The
  next picture shows the chosen branch. The scene exposes
  `dialogue_node` (declaration number from 1, −1 before opening, 0
  after closing) and `dialogue_focus` (row from 1, 0 outside). Leave
  those two names for the engine. A rule can read them.
- Use Up, Down and Enter with the standard key table, or map the
  actions `up`, `down` and `ok` in your own table. The pointer
  highlights a row when it moves. Press inside to answer. In a log,
  pair each press with a release and use one command at a time.
  Rows occupy logical x from 66 to 574, excluding the right edge.
  For N answers the first top is 336 − 28 × N. Rows have height 25
  and spacing 28, with a three-pixel gap.
- During the conversation that player's ordinary game actions are
  captured until released. Other players, physics, the timeline and
  `stage_` actions continue. The panel covers the bottom of the view
  and replaces a timed subtitle for as long as it is visible. Keep
  your important action in the top third of the picture.
- A line starting with `#` is a comment. Give each string a simple
  name and the text on one line. Keep the speaker within 22
  characters, the line within 80 and each distinct reply within 38.
  The font covers printable ASCII, Czech and [these precomposed
  letters](../crates/store/src/dialogue.rs). Unknown glyphs and
  incomplete translations cause a load error.
- `--from` and `--trace` work as for a timeline. A dialogue trace
  adds the node name, the selected row and every world value.
  Captured actions have the prefix `_dialogue_` in the trace and
  snapshot. The recording uses the original action names.
- For `review`, `live` and `mcp`, supply the same `--dialogue` and
  optional `--strings` at startup. Both sides of a comparison use that
  conversation. Reopen a session after changing either file. A world
  edit that breaks a choice assignment is refused. A command that
  advances the dialogue and then fails rolls back to its starting tick.
  The original settling interval for judges still applies.
- For a comparison with an authored camera move, use `film` with
  `--timeline`. Agent reviews use the world's first camera. The
  picture saved with a [director note](#leaving-a-note-in-play)
  preserves the view chosen during play.

Try [Last train to the pasture](../scenes/look/crossing/dispatch/README.md).
The porters can sell the cheese a ticket or serve it for lunch. Follow
[the answer](../scenes/look/crossing/dispatch/dispatch.dialogue)
into [the rule](../scenes/look/crossing/dispatch/rules/station.ts)
to see how one number tips a rack in either direction.

### Connecting levels and saving progress

In [Switchback](../scenes/story/switchback/README.md) you stamp a
letter and roll to the next post office. Losing a jump after a stamp
preserves the checkpoint. Try the following from the repository root.
Use the same save file to resume after closing the window.

```sh
p=scenes/story/switchback
eng play "$p/pines.world" --levels "$p/game.levels" --rules "$p/rules" --progress target/letters.save --render pbr
eng run "$p/pines.world" --levels "$p/game.levels" --rules "$p/rules" --inputs "$p/win.log" --ticks 1799 --hashes target/post.hash --trace target/post.tsv
eng build "$p/pines.world" --levels "$p/game.levels" --rules "$p/rules" --out target/post-game --target native
```

The [level list](../scenes/story/switchback/game.levels) and first
world live together. A smaller two-level example would read

```text
levels 1
level pines pines.world
level gorge gorge.world
carry mail
exit pines delivered gorge
checkpoint pines stamped
checkpoint gorge stamped
levels.complete
```

- Declare every level first. Use lower snake_case names and local,
  slash-separated paths. Keep all worlds, models, sounds and story files
  in this directory or its subdirectories. The loader checks the entire
  graph before the first tick. It permits branches, returns and several
  names for a single world. Every level needs a view and a path from
  the first level. One sound name must mean the same clip everywhere.
- All levels use one rule directory. Define `value.stage` in each
  world if the rules need to tell them apart. Set `value.mail` in all
  worlds. Only values named in `carry` follow you through an exit.
  The next world starts at its tick zero, with its own bodies, inputs,
  story and uncarried values. The recorded controls keep their timing.
- A flag such as `value.stamped 0` must start at zero in its world.
  A rule calls `w.set("stamped", 1)` to checkpoint or
  `w.set("delivered", 1)` to take the exit above. A flag fires on
  crossing from zero or below to positive. Lower it before reusing it.
  A flag cannot be carried. Raise only one flag in a tick. Report
  `won` or `lost` separately from any flag. Only the win, a checkpoint
  and entry to a new level write a save. A loss leaves it intact.
- With `--levels`, you can report `playing` until the first `won` or
  `lost`. That result and its score are final. Physics can continue
  and a rule can repeat the same result and score. Later flags have
  no effect. Changing the result or score stops the run with an error.
  After a loss, reopen the same progress file to retry from the last
  checkpoint. Use a fresh file to start over.
- Add `view gorge 2`, `timeline gorge opening.timeline` or
  `dialogue gorge ticket.dialogue` after the level declarations to
  choose the view or scripts for a level. Keep text in the corresponding
  sibling `.strings` files. Omit the separate command-line story options.
  The soundtrack continues across the cut. Stop a loop explicitly.
- `play`, `run` and `film` can take `--progress FILE`. Choose an
  existing writable directory away from data, logs and film output.
  Supply the file name without a trailing slash or `/.`.
  A missing file starts fresh. A completed game reopens at its win.
  Use another file for a new run. Standalone games default to
  `progress.save` beside the executable for normal play. Verification,
  seeking and filming use the original start unless given a save.
- During window play, [one background writer](decisions/0156-window-checkpoints.md)
  saves the inputs earned at the checkpoint. The next checkpoint and
  normal exit wait for that write. If the process is killed mid-write,
  the last completed save may be the one that loads. A file error
  stops play. Headless runs and films write each checkpoint inline.
- The save stores the input history. The engine replays it and checks
  the game files, program, hashes and checkpoint before resuming.
  Loading time grows with play time. After changing the game, you can
  [test whether the old inputs earn an equivalent save](../authoring/AGENT.md#recover-a-players-own-checkpoint).
  A new `--inputs` file starts **at the restored tick**.
  Press any still-held controls at tick zero of this new file.
  A window's `--record` includes the old history. Replay the complete
  recording without `--progress`. To inspect a recording from an
  absolute tick, use `--from` alone. A level trace gives the overall
  `tick` and `hash`, the `level`, its `local` tick and kernel `state`
  hash, the save `event` and `raw` controls before story instructions.
  Director notes use the current world's local tick.

### Comparing a film with a look

With FFmpeg on the path, run `eng look film/ --out comparison`. Give it a
directory of consecutive `tick_000000.png` pictures, a local MP4, or one
PNG or JPEG. For an MP4, install FFprobe alongside FFmpeg and provide
one video track. Cover art is excluded and alternate cuts are refused.
Composite transparent images on their intended background first.
For a retake, use a fresh directory. The film writer protects previous
pictures, video, audio and highlight notes from accidental reuse.

The default reference folder is [docs/look](look/look.md).
Use `--against` to name another folder with `look.md` and reference pictures.
Keep textures out of that folder. Each frame is compared with each reference.
One whole reference wins for that frame. Without pictures a folder needs a
[written proposal with numeric bands](../scenes/look/stylised/brief/look.md).

```sh
eng look film/film.mp4 --against scenes/look/stylised/brief --out comparison
```

Open `comparison/report.md` for the weakest frame and the reasons for the
score. The palette, exposure, contrast, detail and best reference of every
frame are in `frames.tsv`. MP4 indices start at zero. PNGs keep the tick on
the filename. Compression can change the measurements. If a reflection
fits the reference or both neighbours much better, the report flags the
suspect picture and adds an `orientation` column. Check those frames
before using the score. The four measurements can miss a flipped image.

Look at the film and compare it with the brief. Check composition, motion
and readability at game size, especially in the weakest frames. A blank
wall in the right colours can earn points. Write an assessment in a separate
file such as `review.md`. Copy the fingerprint printed after `look` into
the first line. Rate the resemblance from 0 to 10 on the second line.
Give reasons that refer to visible details. The checker requires at
least three distinct words of two or more letters. It cannot verify
that the reviewer has actually looked at the pictures.

```text
for 0123456789abcdef
rating 6.5

The dark firs separate the gondola from the snow. The blurred cable at
the end of the move makes it hard to see how the car hangs.
```

Repeat the command with `--review review.md`. The report now combines
70% measured resemblance with 30% written assessment. A changed brief,
picture, film or decode requires a fresh inspection. The fingerprint
helps catch stale reviews. It cannot authenticate the writer. See
[decision 0094](decisions/0094-reference-judge.md) for the calculation.
The director approves work separately.

### Playing it yourself

```sh
eng play game.world --rules rules
```

opens a window and runs the world at 60 ticks a second. The keyboard gives named actions to player 1:

| Keys | Actions |
| --- | --- |
| left, A | `left`, `x=-1` |
| right, D | `right`, `x=1` |
| up, W | `up`, `forward`, `z=-1` |
| down, S | `down`, `back`, `z=1` |
| space | `jump`, `fire` |
| enter | `ok` |
| E, Q | `on`, `off` |

A large game can show an illustration while the world loads. In
`auteur.json`, set `"cover": "frontispiece.png"` beside your single-line
`"title"`. Keep the PNG in the project. Give the artwork its own lettering
if you want the title visible on the picture. The window uses the title
as its caption. The native equivalents are `--cover frontispiece.png`
and `--title "The Frost Fair"` on `eng play` and `eng build`. They can
also be used separately. The picture fits inside the window with black
margins and disappears when play begins. A standalone build carries its
own copy. Movies and replays begin at the same game tick as before.

Use `--pacing summary` to check a recording in the window. Local play holds the opening pose while shaders prepare. The `pacing intervals` line covers the latest 3,600 intervals. The next line keeps the opening time and worst gameplay interval over the entire run. The `play_submissions` line counts gameplay submissions and skipped poses across the run. The startup line gives the actual graphics adapter and `ready_ms`, including package verification, content loading, checkpoint replay and graphics preparation. See the [timing guide](../authoring/AGENT.md#measure-the-window) for the measurement boundaries.

If your game names its actions differently or needs values, put a file `play.keys` beside the world file, one `key action` or `key action=value` per line (`space power=110`). A key's name is `a` to `z`, `0` to `9`, `left`, `right`, `up`, `down`, `space`, `enter`, `shift_left` and so on. Escape ends the game. Your table replaces the whole built-in table. Repeat a key on several lines to give it more than one action. `--keys other.keys` selects a different table.

For two people at one window, add a third column giving a player
number from 1 to 4. Without it, the player is 1. For example, the
table below lets one person press E and W while a friend holds Enter
and Up or uses the selected controller.

```text
e grab
w forward
enter grab 2
up forward 2
pad_south grab 2
pad_up forward 2
```

This works in `eng play` and standalone games. With a shared table,
bind each controller input explicitly. Unbound buttons stay silent.
The pointer and text input still belong to player 1. The host and
each joining window have one seat apiece, so give each a separate
single-player table. Read [0113](decisions/0113-two-players.md)
for how the key table and the game build agree.

A recording feeds named actions directly. A successful MCP replay
cannot tell you whether `play.keys` can produce every combination.
Try the controls in a window and check the recorded actions. Keep
private choices such as bids off the shared screen until both players
are ready. Stored values, operator status and recordings can still
reveal them.

For two players on one keyboard, give the second set of keys different action names and read both sets from player 1. For separate players, use two terminals on the same machine.

```sh
eng host game.world --rules rules --record together.log
eng join
```

The host waits for one guest by default. For three or four seats,
add `--players 3` or `--players 4` to the host command and launch one
join command per guest. Connections stay on loopback. Each player gets
a window and the same key table. The host is player 1. Guests take
seats from 2 in connection order. Read the size with
`w.player(1).value("session_players")`. Use `--port N` on all commands
to change the port from 43179. The host records every player. For a fixed length, add `--for 600` to play or host. The `--inputs` option replays a log in the window.

On Linux and Windows, `--pad 0` to `--pad 3` choose a controller. Play uses pad 0 by default. Guests default to pads 0, 1 and 2 in order. Host defaults to `--pad off`. The stick and D-pad map to the arrows. South, east, west, north and start use Space, Q, E, 1 and Enter. Override individual mappings with `pad_left`, `pad_right`, `pad_up`, `pad_down`, `pad_south`, `pad_east`, `pad_west`, `pad_north` or `pad_start` in the key table.

For a free camera, bind one or both relative mouse axes in `play.keys`. This hides the cursor while focused and replaces the automatic absolute pointer controls. A game with only button bindings keeps its ordinary cursor.

```text
mouse_dx turn
mouse_dy look
mouse_left use
mouse_right examine
mouse_middle focus
pad_view_x pan
pad_view_y tilt
pad_rs focus
```

Read `w.player(1).value("turn")` as a signed displacement since the previous tick. Positive is right or down. Apply sensitivity once per sample. The right stick gives signed thousandths every tick and centres in a dead zone. Give it a separate name and apply a turn rate, for example `.002 * p.value("turn") + .00004 * p.value("pan")` radians per tick. The sign of a numeric binding can invert either axis. Relative input works with a player number and follows the ordinary input log. See [the input decision](decisions/0165-look.md) for focus, recording and platform details.

Use `./game player-mcp ../survey --mouse --ticks 3600` to let a [playtester](../authoring/AGENT.md#watch-a-fresh-player) use the same keyboard, mouse buttons and axes. The [mouse command](decisions/0207-player-mouse.md) spreads a signed displacement across the requested ticks. The playtester sees only the picture unless you enable sound or choose a measurement run.

The other optional buttons are `pad_l1` and `pad_r1` for the shoulders, `pad_ls` and `pad_rs` for stick clicks and `pad_back` for Back. These and the right stick have no keyboard fallback. Linux uses Xbox-style joystick axes 3 and 4 and buttons 4, 5, 6, 9 and 10. Windows uses XInput.

Bind `pad_l2 ward` and `pad_r2 draw` for [independent trigger pressure](decisions/0198-triggers.md). Read `w.player(1).value("ward")` for a value from 0 to 1000 after the dead zone. Use a negative binding such as `pad_r2 brake=-1` to reverse the sign. Linux assumes separate axes 2 and 5, released at their negative endpoints. Leave these unbound for devices with a different layout.

For a continuous left stick, add either or both bindings to `play.keys`.

```text
pad_axis_x steer
pad_axis_y throttle
```

Read `w.player(1).value("steer") / 1000` for left (−1) to right (+1).
Forward is negative on the vertical axis. Use `pad_axis_y throttle=-1`
to reverse it. The sign of a binding sets polarity. The deflection sets
its magnitude after a dead zone. That stick axis stops emitting arrows.
The D-pad and keyboard still give their own actions. Give axes separate
names if a rule needs to combine these sources. The
[walking example](../scenes/body/helm/play.keys) uses Shift or the west
button for smaller steps.

`--record played.log` writes what you pressed as an input log. `eng live game.world --rules rules --inputs played.log` is then the same game, tick for tick: a session you played is a test you can keep.

To cut five seconds from a recorded session, run the following command with the original world and rules.

```sh
eng highlight game.world --rules rules --inputs played.log --out highlight
```

Play and host recordings include their duration. You can shorten a recording with `--ticks N`. Extending it fails. For older logs or a hand-written one, add `--ticks N` with the total number of ticks, at least 300. The engine considers every five-second window, giving equal weight to new contacts and the fastest motion. It replays the winning window using the world's first view or `--view ID`. The output contains `highlight.txt`, 300 PNGs with original tick numbers, and `film.mp4` if ffmpeg is available. Use `--hashes cut.txt` for the excerpt hashes. The [Topple recording](../fixtures/topple/session.log) gives [this clip](milestones/night-3-films/topple-highlight.mp4).

To show how a match ends, add `--seconds 30 --include result` to
the highlight command. This requires at least 1,800 source ticks, a
`won` or `lost` frame and 60 further ticks with the same result and
score. A restart during that second invalidates the cut.
The engine searches eligible windows using the same scoring rule.
Use a fresh output folder for each clip to keep its pictures separate.
A silent cut removes a recognised WAV left by the previous highlight.
Audible cues are mixed into `soundtrack.wav` and the MP4. A note
played at input tick 120 sounds with picture 121. A note already
ringing at the start of the cut continues from that point. See the
[three linked recordings](../fixtures/PARTY.md#record-and-cut-the-finals).

### Leaving a note in play

Press **F8** in `eng play`. The current tick freezes. Type one line
of up to 160 characters. Use Backspace to correct it, Enter to save
a nonblank line or Escape to cancel. F8 again also cancels. The
window title reports the save or any error. The first save starts a
renderer and can take several seconds. The game clock excludes the
pause. A character absent from the game font can still be saved
verbatim and read on the review page. This is a local play control.
It does not pause a host or a guest.

Start play, review and the agent from inside the same project.
The nearest enclosing folder with `.git` is the project root.
Outside a checkout use the current directory. Open a regular world
file inside it. Each save produces `review/notes/ID/` with four files.

| File | What to use it for |
| --- | --- |
| `note.json` | Read the words, tick, world, view, lighting and state hash. |
| `picture.png` | Inspect that moment at the requested play size, including game text and excluding the editor. It is rendered from the paused game. A resized window may look different. |
| `state.snapshot` | Restore the simulation at the tick of the note. |
| `inputs.log` | Replay the game inputs up to that moment with the original files. The prefix can include typed game data. |

Keep the small file `review/note-worlds/ID` alongside the observation.
It helps the engine tell which game a damaged note belongs to.
An unreadable note for this game stops the request and identifies
the note. A damaged manifest without a valid hint does the same.
A damaged note known to belong to another game produces a warning.

Run `review` again to see the notes for both world paths. Select a
picture to enlarge it. A jump goes to the closest comparison frame
when the tick is in range. The saved picture always shows the old
observation, even if a later edit has changed the outcome. A note
cannot approve a revision.

In MCP use `notes` with `{}`, then `note` with the returned ID as a
string, for example `{"id":"27e67a1c49b63689"}`. Read the PNG from
`result.content[1]`. In `eng live` type `notes`, then `note ID`.
Each line beginning with `note ` contains a JSON object with paths
relative to the project root. Compare the saved state hash to the
hash produced by this command, replacing ID with the note's ID.

```sh
eng resume review/notes/ID/state.snapshot --ticks 0 --hashes restored.txt
```

For a story, replay from the original world with its rules,
timeline, dialogue, strings and the saved input prefix to reconstruct
the presentation. The snapshot by itself restores physics and game
state. It does not carry the original scripts, sound or dialogue files.

For a repeatable [rehearsal](milestones/night-5/notes/README.md),
give `eng play` a separate `--rehearse-notes FILE` with lines such
as `100 save I lose the wheel spokes here.` or `120 cancel Try again`.
Use increasing or equal absolute ticks. Add `--note-frames DIR` with
a new directory to save each pause frame. The page and the agent
label these observations as rehearsals. Game inputs alone cannot
create director notes.

### Building a game folder

Run the builder once on a Linux or Windows x86-64 author machine.
Start in the checkout with the usual rule compiler installed. For
both targets, put the two [native engines from one CI run](../BUILD.md#use-a-ci-build)
in the same directory. Run that copy of `eng`, or supply their paths
with `--linux path/to/eng --windows path/to/eng.exe`. The engine
checks the target and game format. Get both runners from a trusted
source and the same revision. The check cannot prove their origin.

```sh
eng build fixtures/topple/game.world --rules fixtures/topple/rules --out target/topple
eng build scenes/look/crossing/dispatch.world --rules scenes/look/crossing/dispatch/rules --dialogue scenes/look/crossing/dispatch/dispatch.dialogue --strings scenes/look/crossing/dispatch/cs.strings --render pbr --size 1280x720 --out target/rack
eng build scenes/body/post/game.world --rules scenes/body/post/rules --timeline scenes/body/post/intro.timeline --render pbr --out target/lift
```

- Give each build a fresh output directory. You get `linux/game`
  and `windows/game.exe`, each beside its own `data` directory.
  Use `--target native` to build just the local game. On Linux, if
  the copy lost its execute bit, run `chmod +x linux/game` in the
  output directory.
- The builder runs the normal type and rule checks, embeds the
  compiled code and its bindings, and validates the copied game.
  It uses the world, its director if present, the assets opened
  by the importer and the optional story files. Include all your
  rule files with `--rules`. Omit that option for a world without
  rules. Unused source files stay behind.
- The default controls come from `play.keys` beside the world or
  the normal built-in table. Override with `--keys`. Set the
  default picture with `--view`, `--size` and `--render`.
  The timeline takes its subtitles from the sibling strings file.
  A dialogue takes its strings from its own sibling or `--strings`.
- Use ordinary files and relative asset names with forward slashes.
  Avoid links, Windows device names and paths differing only by case.
  Build again after changes. Modified, extra or missing files inside
  `data` stop the game at startup. Checksums catch copying errors.
  They offer no protection from someone who replaces the executable.

Move either complete folder. Start the game from any working
directory with no arguments to play. Keep recordings and progress
outside `data`. For example, from the checkout on Linux, compare
a known recording with the original Topple run.

```sh
target/topple/linux/game --verify 400 --inputs fixtures/topple/strong.log --hashes target/shipped.hashes
eng run fixtures/topple/game.world --rules fixtures/topple/rules --inputs fixtures/topple/strong.log --ticks 400 --hashes target/source.hashes
cmp target/source.hashes target/shipped.hashes
```

Topple is a single world. For a game with a level list, pass it to the
source run as well, as the launcher and the build do.

```sh
eng run scene.world --levels game.levels --rules rules --inputs take.log --ticks 485 --hashes target/source.hashes
```

Without `--levels game.levels` the engine runs the bare world and its
state hashes differ from the package from tick zero.

For Topple, expect 401 matching states including tick zero and `outcome won 3`
in the game. A game window also accepts `--inputs`, `--for`,
`--record`, `--pad`, `--audio`, `--render` and `--size`.
With a story, `--from` and `--trace` work as in the original.
For a film, run `game --film 600 --out shots` with FFmpeg on the
path. Ordinary play and verification need no FFmpeg, TypeScript,
Rust, author files or server. This build opens a single local window.

### Finding the timing of an action

Start with a recording in which a player can see or hear a cue. In
[Vesper Keep](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/vesper/README.md#change-a-fight), the second
warning comes just before a chain strikes the player. Run this in the
generated project to test twenty response delays.

```sh
./game react 1:parry --case reply --cue sound:warning --occurrence 2 \
  --expect parries=1 --duration 23 --end 19 --jobs 3 --out ../timing
```

Open `../timing/index.html`. At each delay the tool substitutes the
response for that player's controls. It compares the result with
keeping the previous input held. Other players keep their recorded
controls. The response target and the requirements for the whole
recording have separate verdicts. Add `--preview` and choose a new
output folder to render both pictures for each delay.

Use `./game sweep --help` to vary the starting tick or duration without
a cue. Both tools can [load the game once](decisions/0205-shared-trials.md)
and replay the edited takes in fresh worlds using one to four workers.

### Checking a whole playthrough

Start a new game with a fresh progress path. Record from the first
screen through an ending. These commands use the Linux paths of a
local release and a separate editable project.

```sh
dist/my-game/linux/game --record my-route.log --hashes my-route.hashes --progress my-route.save
./auteur verify-journey projects/my-game dist/my-game/linux/game my-route.log \
  --expect won --hashes my-route.hashes
```

Use only a trusted local executable. Auteur checks the controls against
fresh copies of the game and project. The JSON report includes the first
divergent tick and both final results. Without `--hashes` it compares only
the two new replays. Use `--jobs 2` to run them together. A one-hour
recording can include 216,001 states counting tick zero. The [verification
limits](decisions/0167-whole-recordings.md) leave project cases and their
physics checks unchanged.

### Find what happened after a button press

Suppose a player says the healing button sometimes does nothing. If
`heals` counts completed drinks, use a window slightly longer than it
takes to drink. Track available bottles and damage at the same time.

```sh
./auteur input-check projects/my-game --recording my-route.log --hashes my-route.hashes \
  --button heal --expect heals --within 85 --watch bottles,pain
```

Read `examples.other` and check those pictures in the game. If an action
has a wind-up, repeat the check with the value for its start, such as
`--expect drinking=1`. A press can start a drink and a later hit can
cancel it. The [input checks](../authoring/AGENT.md#investigate-a-missed-button-press)
report what changed after a press. They cannot establish the cause alone.

For your own analysis, add `--watch bottles,pain` to an `eng run` with
`--levels` and `--trace FILE`. Each row contains the tick, hash, level,
local clock, raw controls and values present in that level, in request
order. Use `--watch -` to omit the values. The native engine simulates
every tick and [writes fewer columns](decisions/0223-input-responses.md).

Add `--details checks` to watch up to 64 values with ordered events
and sounds, subtitles, contacts, outcomes, control names and clipped
captions. Use this mode for a [small report](decisions/0313-check-traces.md).
For body poses keep the ordinary watch mode. `./game check` chooses
the columns automatically and retains a full trace when a required
check needs spatial data.

### Listen during a long playtest

Start a visual MCP session with an audio-capable client. This example allows 30 minutes at 60 ticks per second and 1,800 moves.

```sh
./auteur player-mcp projects/my-game ../survey --journey --stream-audio \
  --mouse --ticks 108000 --moves 1800
```

The client hears each move from the end of the last clip through the new picture. Call `finish` to check the controls, hashes and every sample against a separate [campaign replay](decisions/0218-journey-audio.md). The limit is one simulated hour. The published take includes the individual WAV files. Allow space for three copies of the sound during verification, about 2.1 GB per hour, plus pictures and the project. Use `--audio` for a standard session of up to 35,999 ticks.

### Film highlights from a long campaign

For [a saved campaign case](decisions/0217-case-reel.md), read the input and duration directly from `auteur.json`. This includes the time after the last button release.

```sh
./auteur journey-reel projects/my-game --case win --cuts 0:59,140:209 --out dist/win
```

For a window recording, substitute `--recording` for `--case`. Choose absolute picture numbers. Each pair includes both endpoints. This example takes two seconds from the opening and four seconds from minute thirteen.

```sh
./auteur journey-reel projects/my-game --recording my-route.log \
  --hashes my-route.hashes --cuts 0:119,46800:47039 \
  --size 1920x1080 --render pbr --out dist/journey-highlights
```

Use 1–64 ascending, disjoint ranges with at most 36,000 pictures in total. Both passes run to the end of the recording, even if the last shot ends earlier. Supply `--hashes` to check the original playthrough before drawing. Without that file Auteur compares the two new runs. `--render` accepts `pbr`, `balanced` or `judge`. FFmpeg and ffprobe must be on the path.

The [campaign reel](decisions/0185-journey-reel.md) writes `film.mp4`, `timeline.wav`, `frames.tsv` and `journey-reel.json` into a new folder. Each row points back to the original input tick, level, local clock, camera and state. A bell that rang in the trimmed gap can still be heard in the next shot. Sound cuts directly between the original sample blocks. The picture and sample hashes identify the uncompressed source. Use `reel` for repeated shots, different takes or retained frames.

For a named case, compare `expected` with [`case_result`](decisions/0319-filmed-result.md).
Check `outcome_source` to see whether the game reported an outcome or set
a final world value. A game can keep running after a choice and still
show `unfinished` in the raw `end` record. Run `check` for the full set
of gameplay requirements.

### Checking camera framing

To check a close-up, point `--target` at the eye or prop you want sharp. [Focus measurements](decisions/0196-focal-plane.md) use the signed depth along the lens axis. Set `--lens-height 900` for a 1600 × 900 film. Add `--max-blur-px 1` to fail a shot if the nominal blur radius at the target ever exceeds one pixel. Without a height, this limit uses 1080 pixels tall. The report lists the worst frame, the first failure and how many samples had an open iris.

Use `framing` when a prop hides the player or a tight turn pushes them off screen. A lamp post can have visible detail outside its collision shape. This check traces the selected drawing meshes at each tick of a recording. A model with zero camera coverage clears the ray. Partial coverage counts as an obstruction until the final step.

The check also follows [deforming meshes](decisions/0234-posed-sightlines.md). For `10.deform ribbon.gltf 11`, use `--only 10:10` to test the whole ribbon. A crossing names owner 10 even at the moving end. A subject on body 10 or 11 excludes its own ribbon. A separate mount can still obstruct that subject. For a character's cape, use a separate set of pivots to test whether it hides the character.

A clear sightline can still be uncomfortable to play through. Set `--max-pitch-deg` to limit how far the lens points above or below horizontal and `--max-turn-deg` to limit the change of direction between adjacent pictures. For instance, a shoulder camera can use 35 degrees for pitch and 9 degrees per tick for turns. A free camera that lets the player look straight up needs a different budget. Look at `steepest_pitch` and `largest_turn` before choosing the limits. Downward pitch is negative. The report includes the first breach and number of pictures over each specified limit. A skipped picture, camera change or level transition breaks the sequence used for steps and turns.

In a generated [Vesper Keep](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/vesper/README.md) project, check a point 22 cm above the coat origin. Include scenery with mesh IDs 1000 through 5999 and skip the authored cutscenes.

```sh
./game framing --case overtaken --target body:100@0,.22,0 --only 1000:5999 \
  --when-zero film --reach-mm 6000 --margin-mm 240 --max-step-mm 1000
```

By default the target is `look`, the centre of the view. A single obstructed centre or off-screen target fails the check. Set `--max-blocked` and `--max-outside` to allow a specific number of frames. The optional step budget measures the distance between adjacent eye positions in the same shot. The report includes the first obstruction, its level and tick, the most frequent obstacles and the largest step. Inspect the picture at that tick. Transparent holes in a texture, backface culling, reduced meshes, the fitted thirteen-body `.skin` and overlays can all change what the player sees.

In a duel, [check both fighters](decisions/0199-framing-group.md) together. Add `--also "body:10501 body:10500"` to measure the Votary's head and torso alongside the coat during a Funeral Road fight. Choose `--start` and `--end` while that opponent is in the shot. Use `--reach-mm 12000` to include obstructions beyond the player. Up to five extra points can share a replay. Inspect `primary_passed` and the ordered `also` list for individual results. The overall `passed` requires all subjects and the shared camera motion to pass.

To leave [room around each subject](decisions/0305-framing-clearance.md), add `--min-clear-rays 15`. Every point in the five by three grid must stay on screen and clear of the selected meshes in every measured frame. Use a smaller integer down to 1 to allow some obstructions at the edges. The centre limits still apply. The report gives the number of frames below the limit in `clearance.under` and the earliest frame with the fewest clear rays in `clearance.worst`. Check the first shortfall at `first.clearance`.

For cases, the CLI and the `framing` MCP tool compare the camera and state against a verified trace. Use `--start`, `--end` or `--baseline` to narrow the investigation. In MCP use underscore names such as `max_step_mm`. See [measurements and limitations](decisions/0177-framing.md).

For a long playthrough, use `--recording play.log --hashes play.hashes` in place of `--case` on the CLI. You can [measure one shot](decisions/0197-framing-window.md) with `--start` and `--end`. Both ends are inclusive and use ticks since the beginning of the playthrough. The subject and any `--when-zero` value need to exist only during the shot. Auteur still checks every recorded state, including those after the shot. The report's `matched` count covers the recording and `frames` counts the measured pictures.

## 5. Judges and the director's file

`judge N` measures every intent and every joint for N ticks and compares the worst number with a tolerance:

| Judge | Measures | Unit |
| --- | --- | --- |
| `contact_distance` | each `hold` intent: the distance between the two anchor points | m |
| `mesh_gaps` | each `touch` intent: the distance between the two surfaces | m |
| `foot_sliding` | each `plant` intent: how fast the anchor moves over the other body while they touch | m/s |
| `joint_limits` | each joint: how far it is past its limits | rad or m |

Sliding needs two consecutive ticks of contact. A single observation with `judge 0` always lacks that evidence. A judge with no measured tick says `no evidence`, and that is a fail. For 30 ticks after a change to the world file or a `fork`, the judges take no numbers, because a changed value jolts the world.

`game.director`, beside `game.world`, belongs to the director. It holds the intents, their anchors, the tolerances (`30.tolerance 0.02`, `world.joint_tolerance 0.01`) and marks values that must not change (`90.fixed 30 5.position`). Do not edit it: a session uses the values it had when it started, reports any difference as a FAIL, and refuses a change to a fixed value. A world with no intents needs no director's file.

## 6. A whole small game

`game.world`:

```text
1.body static
1.shape box 30 1 12
1.position 6 -0.5 0

# the table
2.body static
2.shape box 1.6 0.6 1.6
2.position 7 0.3 0

# the tee: a ball starts on top of it
3.body static
3.shape box 0.5 0.05 0.5
3.position 0 0.025 0

100.body dynamic
100.shape box 0.4 0.4 0.4
100.position 7 0.8 0

value.shots 2
value.taken 0
value.radius 0.3

50.view 40
50.position 3 3.5 9
50.target 5 1.2 0

60.label SHOTS: {taken} OF {shots}
60.position 5 3.5 0
world.complete
```

`rules/shot.ts`: each press of `fire` is a new ball from the tee, and the game is won when the box is lower than the table's top.

```ts
const TABLE = 2;
const TEE = 3;
const BOX = 100;

rule("shot", (world) => {
  const tee = world.body(TEE);
  const me = world.player(1);
  const taken = world.value("taken");
  const radius = world.value("radius");
  if (!tee || world.outcome || !me.pressed("fire") || taken >= world.value("shots")) return;
  const top = tee.shape.kind === "box" ? tee.position.y + tee.shape.size.y / 2 : tee.position.y;
  world.add({
    id: 200 + taken,
    shape: { kind: "ball", radius },
    moves: true,
    position: { x: tee.position.x, y: top + radius, z: tee.position.z },
    velocity: { x: me.value("power") / 10, y: me.value("lift") / 10, z: 0 },
  });
  world.set("taken", taken + 1);
});

rule("won", (world) => {
  const table = world.body(TABLE);
  const box = world.body(BOX);
  if (!table || !box || world.outcome || table.shape.kind !== "box") return;
  if (box.position.y < table.position.y + table.shape.size.y / 2) world.report("won", world.value("taken"));
});
```

`shot.log`:

```text
30 1 +power=110 +lift=40 +fire
31 1 -fire
```

Play it and read how it ended:

```sh
printf 'step 400\nstatus\nquit\n' | eng live game.world --rules rules --inputs shot.log
```

The answer holds `value taken 1` and `outcome won 1`.
