# Follow a moving subject

This API 2 extension controls one perspective view per call. It can orbit freely,
recenter behind a walker, select a subject, frame a pair of opponents and keep
the camera clear of solid colliders. Supply positions in metres, velocities in
metres per second and headings in radians. A heading of zero looks along −Z,
positive turns toward +X and Y is up. Run on the 60 Hz simulation clock.

## Install

Choose a stage with an existing view. Keep the source project unchanged.

```sh
python3 -B -m authoring.followcam my-project new-project --views 1
```

Use `--stage name` for another stage. To generate a bare world, copy
`followcam.ts` with `followcam.rules(directory / "rules")` and insert
`followcam.declarations([1])` before `world.complete`. View 1 reserves
`fc1_*` state for the controller. `followcam.start(subject, options)` returns
an unobstructed initial frame as a dictionary with `eye`, `target` and `fov`.
Give it the same subject and options as the first tick. The first simulation
step checks the actual colliders.

## Drive the camera

Define a `FollowSubject` for the player and for each selectable subject.
Use distinct positive integer IDs, a stance centre at ground level as `position`
and the standing `height`. Supply world `velocity` to anticipate corners,
`yaw` for spawn and recenter, and `alive: false` to remove a subject from
selection. `followSubject(frame)` adapts a [combat view](../combat/README.md)
when that extension is present. No combat extension is required.

Call `followPlan` before movement and `followCamera` once after finalising
positions. Pass the same player ID to both functions. In this example `before`
and `after` are the subject sets before and after the host's movement step.

```ts
const plan = followPlan(w, 1, before.player, before.others, {
    toggle: input.pressed("focus"),
    cycle: +input.pressed("next") - +input.pressed("previous"),
    orbit: input.value("pan") / 1000,
    pitch: input.value("tilt") / 1000,
    yawDelta: .0024 * input.value("drag_x"),
    pitchDelta: .0018 * input.value("drag_y"),
    recenter: input.pressed("centre")
})
const move = followMove(plan, right, forward)
const after = moveActors(move, plan.target)
const shot = followCamera(w, plan, after.player, after.others)
```

The [native study](../../scenes/followcam/README.md) includes an executable host
and keyboard, stick and mouse bindings. `followMove` accepts fractions with
positive forward, clamps diagonal speed and returns a horizontal world vector.
Free movement uses the current view with a short lead into turns. Under lock,
forward approaches the selected subject and strafe circles it. Read `plan.yaw`,
`plan.forward` and `plan.right` to use that basis independently.

* `toggle` acquires the most central nearby visible subject or releases the
  current one. A failed acquisition recenters. `cycle` selects left or right by
  angular order, including a target behind the player. Supply those on press.
  `lock` selects a visible ID directly and zero releases.
* `orbit` and `pitch` are continuous fractions between −1 and 1. Positive turns
  right or looks down. `yawDelta` and `pitchDelta` add relative mouse travel in
  radians once. `recenter` eases behind the heading sampled at the press.
  `reset` cuts to a new spawn. A change of player or a jump over 6 m also resets.
* `plan.target` is the chosen ID, or zero. `plan.visible` tests the player's
  sightline before movement. A brief interruption retains the last bearing.
  `shot.lock` reports that tick's selection. `shot.visible` tests the target
  after movement, including screen bounds and visibility from the eye. Death
  during a step therefore takes effect on selection at the next step.
* `shot.blocked` indicates clearance adjustments. `followProject(shot, point,
  aspect)` returns UV measured from the top left, depth and an `inside` flag.
  Points behind the 0.1 m near plane return `undefined`.

## Options and limits

| Field | Default | Meaning |
| --- | --- | --- |
| `distance` | 3.47 m for a 1.82 m player | Preferred free boom length, adjusted for height |
| `fov` | 45° | Preferred vertical field of view, 20–85°. Compression can widen it to 76° |
| `aspect` | 16/9 | Width divided by height for framing and projection |
| `initialPitch` | Automatic | Neutral free pitch at spawn, reset and recenter |
| `lockPitch` | Automatic | Preferred pitch while framing the selected subject |
| `framing` | `"full"` | Use `"shoulder"` for deliberate turns in confined spaces |
| `shoulderAngle` | 0.157 | Free camera offset in radians, from −0.42 through 0.42 |
| `range` | 12 m | Acquisition range. An existing lock can stretch to 122% |
| `grace` | 18 ticks | Retain a selected but hidden subject for this duration |
| `autoSwitch` | true | Acquire a visible alternative on loss |
| `ignore` | empty | Body IDs skipped by all camera and visibility rays |
| `occluder` | absent | An optional segment test for additional stationary scenery |

Both pitches are in radians from −0.31 to 1.046, positive down. For example,
`{initialPitch: 0, lockPitch: .14}` starts level and asks for about 8° down
under lock. Supply the same options to `followcam.start` and `followPlan`.
The free pitch follows the current neutral angle plus stick or mouse input.
An upward request leaves at least a tenth of the standing height below the
unobstructed starting eye. Omit either field for its automatic composition.

While locked, a specified pitch favours a side view that separates the
subjects. The arm can shorten to clear a corner. Slopes, obstacles, framing
and easing can all change the resulting angle. Check turns and lock releases
when editing a lens. A change to the visible heading can steer a recorded
input along a different path after release.

Positive shoulder angles put the camera on the right, and negative angles
put it on the left. Zero centres the view. For an opponent approaching on
the left, ease from 0.157 to −0.32 over several dozen ticks to uncover the
windup. The arm and the aim use the same angle. The forward direction can
stay fixed during an unobstructed crossing. Target lock keeps its own
composition and collision checks still take priority.

With shoulder framing, the arm can pull closer to complete a turn. A closer
camera moves to the side to keep a lane open beside the player. Boots can
leave the frame. Use full framing if judging foot placement or movement.
In both modes the visible view still determines the movement basis.

Use collision-off pose bodies or list the player and opponents' solid bodies
in `ignore`. Model the relevant walls, floors, lintels and ceilings with
colliders. To include decorative meshes without collision, provide the
[baked surface test](../clearance/README.md). Camera and selection rays
then see the nearer obstacle. The slope probe still uses physical support.
With that option the lens also checks both sides of the target and limits
its final angular step. In shoulder mode a turn in a tight space can
change shoulders before a lock. Check the viewpoint on entry and exit.
Only the chosen subject and nearest relevant visible companion influence
framing. The player takes priority when the available space cannot fit the
group. No local camera solver guarantees visibility in an enclosed volume,
through an arbitrarily thin gap or across an instantaneous geometry change.
Use `reset` after a teleport or a change of scene.
