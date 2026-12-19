# Grounded motion and melee

Three project-local TypeScript extensions use [Auteur API 2](../../crates/script/api/engine.d.ts).
The [native study](../../scenes/combat/README.md) supplies an input source, two examples
of fitted clothing, equipment and optional surface effects.

| Extension | Requires | Public entry points |
| --- | --- | --- |
| [motion](motion.ts) | API 2 | `motionFrame`, `motionHinge`, `motionSweep`, `motionBox`, `motionImpact`, `motionSlide`, `motionFloor` |
| [combat](combat.ts) | motion 1 | `combatStep`, `combatDeclarations` |
| [humanoid](humanoid.ts) | motion 1 | `humanoidPose`, `humanoidBind`, `humanoidSlots`, `humanoidDeclarations` |

## Add to a project

Run from the checkout with Node and the compiler described in the [build guide](../../BUILD.md).

```sh
python3 -B -m authoring.combat target/duel --ids 100 200
python3 -B -m authoring.combat target/duel-copy --source MY_PROJECT --stage arena --ids 100 200
```

Choose one command and a fresh destination. The first creates an empty project.
The second copies an existing source and leaves it unchanged. Either command
installs all three versioned extensions and declares state for those actor IDs
in the chosen stage. The first stage is the default. Keep IDs distinct, positive
and within JavaScript's safe integer range.

Add bodies and call the rules yourself. A generator using a bare `eng --rules`
directory can call `authoring.combat.rules(folder)` and insert the string from
`authoring.combat.declarations(ids)` before `world.complete`. For an independent
movement tool, take only `motion.ts`. For another character without combat,
combine it with `humanoid.ts` and declare only `humanoidDeclarations(ids)`.

## Add a fighter from an existing rig

For a contiguous rig, `authoring.combat.roster.rules(folder)` adds the
optional TypeScript helper beside `combat.ts`. Call
`combatInstance(keeper, 300, spawn, yaw, 18)` to use the keeper's moves
with a new starting pose. Pass the count of owned pivots as the last
argument. Set the copy's team, health and timings in your own roster.

Generate its opening parts using the same pose function as live play.
Given a fragment with the earlier bodies and combat declarations, append
`roster.instance(fragment, keeper_id, parts)`. This references the same
assets, remaps the joints and adds the [independent hit records](../../docs/decisions/0259-combat-instances.md).
For a further instance include the preceding additions in `fragment`.
Use `roster.place(fragment, parts)` to set the pose of an existing
fighter without allocating another. Both functions take an unfinished
fragment. The host writes the final `world.complete` once.

## Step an exchange

[The example roster](../../scenes/combat/sparring.ts) shows a working loadout.
The host supplies an actor list, a function that converts input or AI into an
intent, and a function that returns all world-space pivots for the pose. Use
one call per simulation tick for the whole roster.

```ts
rule("duel", w => {
    const ground: MotionGround = p => motionFloor(w, p, .32)
    const result = combatStep(w, roster(),
        (self, all) => choose(w, self, all),
        self => humanoidPose(w, self, {
            ground, tip: motionVec(0, 1.08), secondGrip: -.14,
            stroke: self.move?.id === 2 ? "chop" : "cut"
        }),
        {ground, obstacles: [{body: 90, material: "stone"}]})
    for (const contact of result.contacts) respond(w, contact)
})
```

Here `roster`, `choose` and `respond` are project functions. A simpler pose can
return just the pivots of a moving target and a weapon. Each `MotionPart` has
a body ID, position in metres and unit XYZW quaternion. Give each pivot one
owner. Use static bodies with collisions off for kinematic art. The solver
queues their poses and tests the paths from their previous recorded poses.
During hitstop it retains the previous drawing and returns an empty `parts`
array for that actor.

1. Control reads the previous committed state in ascending actor ID order.
   `move` is a world XZ stick of length up to one. `aim` is a world point.
   `guard` is held. Supply `action` once per press. The most recent press
   waits up to six additional unfrozen ticks by default. Set `reset` to
   start this actor afresh, including its foot supports.
2. Movement limits acceleration, braking and facing speed. Tracking stops
   at release. A move can carry the body forward through `advance` metres.
   An evade takes its direction from the stick at launch. Separate incoming
   momentum persists through braking. A sampled floor constrains step height.
   List solid barriers separately from the floor. Body spacing uses
   upright capsules with push shares set by mass.
3. Moves use integer ticks at 60 Hz. Age starts at zero. Windup lasts
   `windup` ticks, followed by `active` ticks and `recovery` ticks. The first
   active sweep starts at the last windup pose. `phase` gives the end of the
   current sample in three consecutive unit intervals. A recovery cancel
   names the eligible next move IDs and a zero-based recovery age.
   Use `kind: "action"` for a committed movement such as drinking a potion
   or reloading. It uses the same timing, stamina, movement and interruption
   rules. It has no attack edge, parry or protection. The project chooses
   the effect. For a single payment at the start of the active window,
   check the returned frame for the move ID, `age === move.windup`, nonempty
   `parts`, positive health and zero stagger. A frozen frame repeats its
   age with empty parts. A hit can stagger the actor on the payment tick.
4. An action spends stamina once. Holding guard slows regeneration. A block
   spends stamina and can pass chip damage. Exhausting it breaks the guard.
   A held guard stops the attack for its recovery budget. A strike drains
   poise and exhausts it into stagger. Parry and evade apply only during
   active samples. Give a guard physical `surfaces` to require an actual
   interception in its facing arc. Without surfaces, the arc applies to a
   body contact.
5. The first valid edge hit for each target wins for that move. A wall,
   intact guard or parry stops the sweep. Earlier interruptions cancel later
   attacks. Contacts within 0.0001 of a tick permit trades. Ties use kind,
   actor and body IDs, with a solid barrier before a parry, guard or wound.
   Actors on the same defined team are skipped.

### Swing a barrier

For a fixed wall use `{body, material}`. For a door, trap or mechanical
arm, put the next pose of the **centre** in `to`. Use a static body.
The solver reads the old pose, sweeps the barrier against people and
weapons, then publishes the new pose. Give the barrier just one owner.

```ts
const offset = motionVec(1.6,0,0) // From the pivot to the box centre, local metres.
const rotation = motionAxis(motionVec(0,1),angle)
const centre = motionAdd(pivot,motionRotate(rotation,offset))
const arm = {body:80,material:"wood",to:motionFrame(centre,rotation),offset}
const result = combatStep(w,roster,choose,pose,{
    obstacles:[arm,...walls],
    environment:(actors,pushes)=>pushes
        .filter(p=>p.body===80 && motionDot(p.velocity,p.normal)>1)
        .map(p=>({target:p.target,point:p.point,impulse:motionMul(p.normal,64),
                  damage:5,poise:9,stagger:12}))
})
```

The offset is optional for boxes. It keeps an eccentric swing on its
arc by interpolating the pivot. Spheres and capsules travel about their
centres. For a direct query pass `motionBox(half,from,to,offset)` as the
second argument to `motionImpact`. Dimensions here are **half extents**.

The optional environment callback runs after ordinary contacts. It sees
the resolved resources and the first sliding contact with each moving
barrier per fighter in this tick. Velocity belongs to the touched surface.
Speed and direction describe relative motion. Frozen and fallen bodies do
not slide. A frozen pose has no new parts. Decide whether to deal damage,
apply guard or dodge rules, and record a delay if a sustained push should
hurt only once. The sample charges each pushing tick. Return an empty list
to allow motion alone. Each returned hit applies positive damage and poise
loss or zero, optional stamina expenditure and an impulse in N·s. Death,
exhausted poise or spent guard interrupts with the specified positive
stagger duration. Weapon contacts remain a separate result.

Use the sliding response for lateral pushes. A moving floor or ceiling
needs separate support logic. Check corners where two solids could trap a
fighter. The response has a bounded number of passes.

### Cast a projectile against this tick's poses

The third argument of `environment(actors,pushes,cast)` tests a capsule
over the same tick interval as the melee solver. The following example
uses the centres of a ball at two successive pictures.

```ts
const ball = {a:motionVec(), b:motionVec(), radius:.032}
const travel = motionSweep(ball,motionFrame(start),motionFrame(end))
const hit = cast(travel,[shooterId])
if (hit?.kind==="hit") return [{
    target:hit.target, point:hit.point, damage:12*hit.multiplier, poise:9,
    impulse:motionMul(hit.direction,37), stagger:13
}]
return []
```

The optional second argument lists actor IDs to skip. Include allies to
let a shot pass through them. A hit returns the earliest surface, actor
ID (zero for a wall), material, zone, damage scale, time, point, normal,
relative speed and direction. An uncovered arm can take a hit beside a
shield. The relative arrival direction decides whether a guard faces the
shot. Handle `parry`, `block`, `evade` and `wall` in the project. An evade
is a reported contact. To continue the flight, repeat the query with the
evading actor added to the exclusions.

Use the callback's `cast` only during that callback. It sees live actors
and supplied obstacles. Include scenery near the flight path even if
the camera or shooter has moved on. A ground sampler supplies no volume.
The project advances the projectile, applies its hit policy and presents
the result. This query alone has no side effects.

### Read a contact

Define `edges` only over the working length of a weapon. A haft has no effect
unless it has an edge. Hurt and guard zones are local capsules. Spheres use
coincident endpoints. Enter a material name per zone and optional damage
scale per hurt zone.

| Fields | Meaning |
| --- | --- |
| `tick`, `time` | Picture after the tick, plus the first contact fraction along the preceding interval. Continuous sample time is `tick - 1 + time`. |
| `point`, `normal` | World point on the target and its outward normal. |
| `direction`, `speed`, `energy` | Relative contact direction, m/s and available kinetic energy in joules. Effective edge mass defaults to one kilogram. |
| `attacker`, `target`, `weapon`, `zone`, `move` | Stable actors, bodies and move. Scenery uses target zero. |
| `edgeName`, `zoneName`, `material`, `kind` | Labels and `hit`, `evade`, `block`, `parry` or `wall`. |
| `damage`, `poise`, `stamina` | Actual losses after clamping. The attacker's cost was charged at launch. |
| `impulse`, `stagger`, `broken`, `lethal` | Target impulse in N·s, interruption ticks, guard failure and death flags. An intact block, parry or wall interrupts the attacker. |
| `separation` | Surface gap in metres. Starting in overlap can produce a negative value. |

The result retains the action used for this picture and the resources after
resolution. A zero-damage evade is useful for a near-miss cue. The
[optional effect bridge](../../scenes/combat/responses.ts) sends only the
recorded contact data and the exact positions of a step or blade release.

## Fit a body

Build in metres with +Y up, forward along −Z and positive yaw to the right.
`humanoidBind(height)` returns joint centres in slot order for a straight
standing body. Its default height is 1.84 m. `humanoidPose` fits the same
proportions at the actor's height. Pivots start at `style.base` or the actor ID.
Leave 18 consecutive body IDs for each pose.

| Offsets | Use |
| --- | --- |
| 0–3 | Pelvis, waist, chest, head |
| 4–6, 7–9 | Left then right shoulder, elbow and palm |
| 10–12, 13–15 | Left then right thigh, knee and sole |
| 16, 17 | Weapon and off-hand attachment |

Use `humanoidSlots` to refer to these offsets. In the neutral limb frame +Y
points toward the parent. A weapon grows along local +Y. The origin is the
dominant palm. Keep `tip` and `secondGrip` in the weapon's actual metres.
A negative grip is toward the pommel. The same floor sampler should serve
the feet and the root. Place loose cloth on weighted pivots with
[deforming meshes](../../docs/decisions/0232-deforming-mesh.md).

The pose accepts any structural `HumanoidDrive`. Supply elapsed unfrozen
steps, root velocity, yaw, world-space reaction and optional move timing.
The extension plans foot support, ankle roll and knee bend before solving
the hands. It uses world values prefixed `hm<ID>_`. Combat uses `cb<ID>_`
including a per-target hit registry. Regenerate declarations when changing
the roster or extension schema.

## Use an authored performance

For a fixed action choose either a single signed distance in `advance` or
a `travel` array of cumulative forward metres, including the initial zero
and one endpoint per tick of windup, active time and recovery. The travel
array must have `1 + windup + active + recovery` finite entries. The solver
consumes successive signed differences. An interrupted or frozen action
cannot accumulate unseen displacement. Use `motionTravel(move, picture)`
for a prediction at a fractional picture, clamped to the track endpoints.

The optional `style.layer` supplies pelvis, chest, head, weapon and off-hand
controls in the facing frame. Supply only the controls you need. Positions
are metres at the current character size. A scalar `weight` blends them over
the existing gesture. Two-handed reach, grip, reaction, ground clearance
and interrupted transitions are still solved. Define `gripClearance` for the
costume and use `lift` from 0 to 1 to raise the shoulders.

For a move with specific foot timing, pass `style.plants`. Each entry gives
`side` (−1 left, +1 right), the last supported picture `lift`, first new
contact picture `land`, local `x` and `z` metres at landing and relative `yaw`
in radians. Leave at least three intervals between lift and land. Order
events per foot without overlap. Picture 0 precedes the move. The planner
predicts remaining travel and reduces steering as the foot descends. A
late interruption or blocked root can change the mark. An empty list
requests both feet stay down. Omit the list for the default steps.

On a translating platform, pass `style.supportDelta` in world metres
since this actor's last pose. The root must already ride the support.
Use velocity relative to it for stride. The solver carries both feet
and their landing goals before stepping. A fresh spawn on a moving
deck starts at the current marks. Omit the field for fixed terrain.
The [platform test](test_support.py) measures a descent, restart and
return against the rendered joints in deck space. Rotation and separate
supports beneath the two feet require their own contact model.

The independent [glTF importer](../motionclips/README.md) supplies these
controls in the [keyed point](../../scenes/combat/lunge.ts). Both bare
rules and generated projects can share the same motion extension.

## Boundaries and checks

This is kinematic animation. Mass and angular recoil inform the authored
response. Use [motor clips](../../docs/decisions/0103-clips.md) for bodies
that must be driven through physical joints. The solver assumes the actor
can stand at spawn, the floor is locally walkable, gear fits the anatomy,
and a rotation travels at most half a turn per tick. Test stairs, extreme
reaches and crowded corners against your own art. Frame endpoints can sit
past the exact contact. Use the reported point for surface responses.

```sh
python3 -B -m unittest -v authoring.combat.test_motion authoring.combat.test_combat authoring.combat.test_humanoid authoring.combat.test_mechanism authoring.combat.test_cast
python3 -B scenes/combat/check.py --package target/duel-evidence
```

The [decision record](../../docs/decisions/0238-motion-and-combat.md)
documents tolerances and the evidence boundary.
