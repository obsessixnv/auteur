# Material impacts

Copy [impact.ts](impact.ts) into a project's rules directory. It accepts a
single measured contact or a list of contacts in report order. It reads no
project-specific IDs. With the [combat extension](../combat/), call
`emitImpacts(w, result.contacts)` once after resolving that tick.

A rule can also supply its own measurement.

```ts
rule("strike", w => {
  if (!w.player(1).pressed("test")) return;
  emitImpact(w, {
    point: {x: 0, y: 1.3, z: 0},
    normal: {x: 0, y: 0, z: 1},
    direction: {x: 0.6, y: 0.2, z: -1},
    speed: 9,
    material: "flesh",
    kind: "hit",
    damage: 1,
  });
});
```

All vectors are in world space. Give a point in metres, the outward normal
of the struck surface, incoming motion relative to that surface and speed
in m/s. A cut sends liquid along the passing edge. Hard materials scatter
away from the surface. The source moves 6 mm outward to clear the contact.

| Contact | Default response |
| --- | --- |
| Flesh or leather | Directional blood, droplets and persistent red stains |
| Steel, metal, plate or mail | Hot metal sparks and one rebound |
| Stone or wood | Solid chips and one rebound |
| Water | Liquid beads and short-lived wet marks |
| Block or parry | Sparks, or chips if the material is wood |
| Evaded, stationary or unknown | No launch |

For blood, a reported kind must be `"hit"` and reported damage must be
positive. Omit these optional fields for a plain material sample.
`emitImpact` returns whether it launched. `emitImpacts` returns a count
and stops at eight. All calls to `w.effect` share this tick's budget,
including dust, spray and sparks. Set `limit` on a batch to leave room.

```ts
emitImpacts(w, contacts, {
  materials: {brick: "chips", ink: "blood", glass: null},
  sounds: {blood: ["cut_a", "cut_b"], block: "shield", parry: "catch"},
  intensity: 0.85,
  gain: 0.75,
  limit: 6,
});
```

Material overrides can select `blood`, `water`, `chips`, `hotmetal` or
`null` to suppress the contact. Set `intensity` to scale the ejection
speed. Direct launches use `w.effect("pigment", point, velocity)` for the
red liquid, or the other three material names unchanged. The velocity is
in m/s. Each launch first appears on the next picture.

## Flight receivers and preparation

Use a static box or a static rigid glTF model for the landing surface. The
visible mesh takes precedence over its collider. A model can receive marks
with collision off when its two largest local spans are at least 1 m and
0.35 m. Keep these surfaces fixed for the duration of a stain. Changing
one recomputes trajectories against the revised scenery. Dynamic, skinned,
deforming, unlit, additive, emission-masked and camera-faded surfaces are
excluded. Small non-colliding parts, balls and capsules without a model
receive no marks.

Red stains last up to 60 seconds. Heavy use keeps the newest 96 staining
launches with whole ticks preserved. An airborne burst that reaches no
surface leaves no stain. The renderer uses the scene's gravity. A wet mark
darkens and loses its gloss over time. On steep surfaces larger drops can
run downhill.

Include `world.particles impacts` to prepare meshes and material pipelines
during the opening. Use `world.particles soft impacts` if you also want
the existing soft-particle treatment. Preparation costs extra startup
time. The launches work without either line.

## Pigment on moving parts

For a direct strike on a rigid part, use `w.stain`. The point and incoming
velocity are in the part's local axes. For example, on a blade pointing
up its own Y axis, transfer pigment 544 mm up the blade, moving mostly
towards its hilt.

```ts
w.stain(11, {x: -.005, y: .544, z: .014}, {x: 1.6, y: -7.2, z: -4.2});
```

Give an existing body ID, local metres and a nonzero relative velocity in
m/s. A direct mark emits no spray or sound. It shares the eight-effect
budget and the 96-event pigment history. Let the part reach its first
visible picture before removing it. Removing it also retires its stains.

Static, pose-driven and dynamic boxes and rigid models can receive the
mark, even on a tiny part with collision disabled. Keep the point within
9 cm of the intended face. The nearest point on that part receives the
mark. Put a blade contact slightly to the desired side of its centreline.
Film on moving gear dries in place. By default a part hidden by a skin or
deformation receives no mark. Other exclusions for unlit, additive,
emission-masked and camera-faded materials still apply.

With the combat extension, copy [transfer.ts](combat/transfer.ts) beside
`motion.ts`, `combat.ts` and `impact.ts`. After resolving the current pose,
use this single call in place of `emitImpacts`.

```ts
emitCombatImpacts(w, result, {
  transfer: "both",
  materials: {plate: "blood"},
  sounds: {blood: "cut_a"},
});
```

The optional plate mapping allows a damaging strike on a rigid helmet
to transfer pigment. Blocks and parries retain their guard response.
Omit that mapping for the ordinary metal response. The helper allocates
spray and cues first, then spends remaining slots on each blood contact's
zone and weapon in order. Choose `transfer: "weapon"` to mark only the
weapon or `"zone"` for the struck part alone. The helper measures both
local frames at the fractional time of impact. See the [limits and
turning-gear check](../../docs/decisions/0249-receiver-local-stains.md).

## Stains on fixed equipment

A joint can carry a rigid model while a skin or cloth binding hides
the joint itself. To send direct marks to that model, name the mount
on its parent. In this example body 11 carries a blade mounted 6 cm
above the pivot.

```text
11.stains mount 31
31.mount 11
31.model art/blade.gltf
31.position 0 .06 0
```

Use the **parent body** in `w.stain(11, point, velocity)`. Keep both
vectors in the parent's frame. A point 544 mm up the blade now has
local Y of 0.604 m. The combat helper already supplies a parent-local
point when its contact zone uses that body.

Choose one receiver per parent. You can put `.stains bind` on a cloth
root and `.stains mount 31` on a different joint. Explicit routing wins
for contacts addressed to that joint. Its pose still affects the cloth.
Regenerate the binding table after adding or removing a route.
The mount must be
fixed to that joint, opaque and lit, with at most 65,536 triangles.
Constant offsets are supported. Driven rotation or displacement,
spans, visibility or opacity controls on the mount, additive finish
and masked emission are excluded. Camera opacity on the joint's proxy
is independent. Other mounts, unselected bodies and airborne droplets
retain their usual behaviour. See [fixed receivers](../../docs/decisions/0312-mounted-stains.md).

## Stains on weighted cloth or skin

On the body that owns `.deform` or `.skin`, add `10.stains bind` with
that body's ID. This selects the whole surface, including the other
joints without an explicit route. Generate contact data from the same world into a fresh file.
Regenerate after editing the mesh, rig or body assignments. Keep a
single copy of [motion.ts](../combat/motion.ts) in the rules directory.

```sh
cargo run --release --locked -p store --example stain_bindings -- \
  my_project/scene.world my_project/rules/table.ts
cp authoring/impact/combat/bind.ts my_project/rules/
```

For a new project without combat, copy `authoring/combat/motion.ts` too.
For combat, give the [transfer helper](combat/transfer.ts) this option.

```ts
emitCombatImpacts(w, result, {
  bind: (w,id,p,n,v,pose) => bindImpact(w,impactBindings,id,p,n,v,pose),
});
```

For a custom contact, call
`bindImpact(w, impactBindings, id, point, normal, velocity)` on its own.
Supply one joint's body ID, the world point in metres, outward normal
and incoming relative velocity in m/s. This defaults to the current
`w.body` poses. For a strike between ticks, pass a function returning
each joint's pose at the contact time. The return value is `true` for
an emitted contact, `false` on a miss or `undefined` for a part outside
the table. The combat helper gives that last case its usual rigid response.

The projection tests up to 9 cm on each side of the contact along the
normal. To constrain it further, pass a positive reach in metres after
the pose function. Only the first exposed face accepts a mark. A deposit
follows the same triangles across a bend, replay or save. A contact can
still be hidden by a shield, a second layer of clothing or the camera.
Compare the [four combat views](../../docs/decisions/0264-deforming-stains.md#what-survives-the-players-view).

If you already know the material point, you can skip the table and
[projection](combat/bind.ts). For a selected surface, `w.stain` takes
the point in bind-pose metres minus the named joint's bind centre, and
the incoming velocity in the same bind axes. For the [ribbon](../../scenes/pennant/ribbon.world),
adding `10.stains bind` lets joint 10 at X = −1 address the centre
of the cloth with `w.stain(10, {x: 1, y: 0, z: 0}, {x: 3, y: 1, z: -9})`.
Keep the point within 0.15 mm of the front surface. See the
[moving silk study and limits](../../docs/decisions/0264-deforming-stains.md).

## Player choice

Pass `--blood reduced` or `--blood off` to a game executable or to
`eng play`, `host` or `join`. The default is `--blood full`. Reduced keeps
eight small airborne beads and up to two brief spots per pigment launch.
Each direct transfer becomes one small spot for up to two seconds.
Off hides the entire pigment response. Both settings leave water, sparks,
other particles, authored artwork and sound cues intact.

The setting belongs to the local window. Peers can choose independently.
Recordings and saves preserve the launch, so a replay can use another
choice. The same option works for `film`, `highlight`, `run --pictures`,
`run --cuts --stream rgba`, PBR `player`, rendered surveys and profiles.
No rule or world edit is needed.

## Positional sound

With no sound options, launches are silent. Supply your own declared cue
names or generate an optional bank once while building a fresh project
from the engine repository.

```python
from pathlib import Path
from authoring import impact

rows = impact.sounds(Path("my_project"))
```

Insert the returned rows before `world.complete`. This writes 27 original
mono 48 kHz WAV files under `impacts/` and a matching
`rules/impact_sounds.ts`. It refuses to overwrite an existing bank.
Keep `impact.ts` alongside the generated rules. No synthesizer runs in
the game.

```ts
emitImpacts(w, contacts, impactSounds());
impactSteps(w, leftLanding, rightLanding, swingStart);
```

Supply each optional step or swing position only at onset. An absent
event is `undefined`. The bank includes three variants per sound. The
contact helper checks for an explicit block or parry cue, then a material
cue, then a response cue. It picks a variant by tick and position and
scales gain with speed. The engine's `soundAt` handles distance and pan.

See the [finite-wall fixture](../../scenes/impact/rig.world), the
[headless audio check](../../scenes/impact/check.py) and the
[implementation limits](../../docs/decisions/0239-material-impacts.md).
