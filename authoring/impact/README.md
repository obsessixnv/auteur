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
Film on moving gear dries in place. A part hidden by a skin or deformation
receives no mark. Other exclusions for unlit, additive, emission-masked
and camera-faded materials still apply.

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
zone and weapon in order. Choose `transfer: "weapon"` for a deformed
costume or `"zone"` for the struck part alone. The helper measures both
local frames at the fractional time of impact. See the [limits and
turning-gear check](../../docs/decisions/0249-receiver-local-stains.md).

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
