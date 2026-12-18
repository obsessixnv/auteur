# Motion clips

Import one local glTF 2.0 animation as ordinary project rules. Sample it
from a stage, a character controller or a moving prop. The two extensions
are [motion](../combat/motion.ts) and [motionclips](clips.ts), both version
1 on [API 2](../../crates/script/api/engine.d.ts). The source hierarchy
and curves become read-only data. Keep the clock and any persistent
transition state in world values.

## Import

Use Python and Node from the [build guide](../../BUILD.md). Choose a new
destination. For example, take the existing [Signal](../../scenes/body/signal/)
wave into a bare directory of rules or a copy of an editable project.

```sh
file=scenes/body/signal/mara.gltf
python3 -B -m authoring.motionclips "$file" target/wave-rules --animation wave --key wave
python3 -B -m authoring.motionclips "$file" target/wave-project --animation wave --key wave --source MY_PROJECT
```

The first command writes `motion.ts`, `clips.ts` and `clip_wave.ts`.
The second installs the helpers as local extensions in the copy and puts
`clip_wave.ts` in its rules. Neither command changes the source. In a
generator call `motionclips.rules(folder,file,"wave",animation="wave")`.
Repeat with distinct keys for more actions. A key starts with a lower-case
letter and uses up to 41 lower-case letters, digits and underscores.
A clip with a single animation can omit `--animation`.

Name a body 10 in your world and attach an object at the sampled hand.

```ts
rule("hand", w => {
    const pose = clipAt(clip_wave, w.tick, 160)
    const hand = pose.world[clipIndex(pose, "RightHand")]
    const p = hand.position, q = hand.rotation
    const prop = w.body(10)!
    prop.place(p.x, p.y, p.z)
    prop.turn(q.x, q.y, q.z, q.w)
})
```

This example holds the last sample. For an independent clock with elapsed
seconds use `clipSample(clip_wave, seconds)`. For a character driven by
joint motors, use [timeline clips](../../docs/game-author.md#acting-out-animation-clips).

## Pose functions

Positions are metres, quaternions XYZW, time in seconds. Clips retain source
axes. Local poses have their parent's frame as origin. World poses start in
the imported scene. Parent indices precede children, so look up by name when
mapping between files.

| Function | Contract |
| --- | --- |
| `clipAt(clip, picture, count)` | Clamp picture to 0 through count−1. The first and last samples are exactly 0 and the clip duration. |
| `clipSample(clip, seconds)` | Sample STEP, LINEAR or CUBICSPLINE. Hold the nearest endpoint outside each track. |
| `clipBind(rig)` | Read the node defaults without animation. Check them against the desired rest pose when importing. |
| `clipIndex(pose, name)` | Find a node. Also checks a numeric index. |
| `clipPlace(pose, frame)` | Mount all scene roots on one new frame. |
| `clipSocket(parent, offset)` | Place a local frame in world space. `clipRelative(parent, child)` recovers the offset. |
| `clipMount(goal, offset)` | Find the parent frame that places its socket exactly at the desired goal. |
| `clipRetarget(pose, target, basis?)` | Transfer rotations relative to each world bind orientation. The optional quaternion rotates source axes into target axes. |
| `clipBlend(a, b, weight, mask?)` | Blend in local space on matching hierarchies. A mask multiplies the weight independently at each joint. |
| `clipReach(pose, end, goal, guide?, bend?)` | Use the two parent links of `end`. Solve toward a world goal, preserve twist and carry all descendants. The bend guide is a direction. The default minimum bend is 0.03 radians. |
| `clipTravel(clip, node, intervals, axis?)` | Project signed displacement from picture zero onto an axis. Prefer baking this once during import. |

A `ClipTarget` lists its `nodes` in parent-first order. Give each a unique
`name`, `parent` index or −1, local bind `position` and `rotation`. The
default source name matches the destination. Set `source` to rename a joint
or `null` to keep a local bind pose. Translation relative to bind is scaled
by `offsetScale`. It defaults to 1 at roots and 0 elsewhere. Keep the
default on fixed-length links. Use a character height ratio for translated
controls such as a weapon handle. Some editors store the first pose as the
node defaults. The [worked transfer](../../scenes/combat/lunge.ts) shows
how to use those same control axes and scale the translated defaults too.

Reach is bounded. Compare the returned wrist or ankle to the request.
For example, solve a wrist so its attached prop touches a mark.

```ts
function placeTool(pose: ClipPose, desired: MotionFrame, offset: MotionFrame) {
    const wrist = clipMount(desired, offset)
    const solved = clipReach(pose, "RightHand", wrist, motionVec(1, -1, 0))
    const hand = solved.world[clipIndex(solved, "RightHand")]
    const tool = clipSocket(hand, offset)
    return {solved, tool, error: motionLength(motionSub(tool.position, desired.position))}
}
```

## Travel and editing

A performance of 90 intervals has 91 samples, including the starting
pose. Try the [two-handed point](../../scenes/combat/README.md#an-authored-step).

```sh
python3 -B scenes/combat/make.py --draft --lunge Step target/point
python3 -B -m authoring.motionclips target/point/point.gltf target/point-rules \
    --key point --animation Step --root Travel --ticks 90
python3 -B -m authoring.motionclips.bake target/point/point.gltf target/edit.gltf \
    --animation Step --ticks 90
```

The import emits `clip_point` and `travel_point`. The first travel value
is zero. A negative increment means a withdrawal. The default forward
axis is −Z. Override with `--axis X Y Z`. Use `--scale` for a constant
positive multiplier on source metres. Feed the track into a
[move](../combat/README.md) with `travel: travel_point`. Sample its pose at
`clipAt(clip_point, actor.age+1, travel_point.length)`. Set the destination
root translation scale to zero when movement already consumed the track.
An obstacle, input momentum or a strike can still change the actual root.

The last command produces an optional transform-only glTF for an editor.
It samples the same curves on a 60 Hz clock, gives the copy a duration of
`ticks/60` seconds and joins consecutive samples with linear channels.
This preserves the requested pictures up to float32 precision. STEP jumps
and curves between pictures can change. Choose enough samples for a fast
turn. An editor may convert glTF cubic derivatives to different handles
when importing. The sampled copy avoids that conversion.

## Input boundaries

- Use local `.gltf` or GLB 2.0, with embedded base64, GLB binary or relative
  buffers below the source directory. The document and referenced buffers
  each have a 64 MiB budget. No network resources or required glTF extensions.
- Up to 1,024 TRS nodes with distinct names and one parent each, 256 named
  actions and 200,000 keys for the selected action. Unnamed entries acquire
  `node_N` or `animation_N`. Static positive uniform scale folds into offsets
  and translation derivatives. Supply transform nodes without matrices.
- Use dense float32 accessors and strictly increasing nonnegative times
  with bounds. Use translation and unit quaternion rotation channels.
  Constant scale matching the bind is accepted. Export animated stretch,
  shear or shape keys separately. A cubic quaternion whose control polygon
  cannot establish a nonzero interpolant is rejected.
- Meshes, materials, skin weights and camera data stay in the original file.
  A baked copy contains only the hierarchy and the chosen performance.
  Keep a separate source for artwork. Check the original and the exported
  copy at release, contacts and any heel or hand constraint.

```sh
python3 -B -m unittest -v authoring.motionclips.test_clips \
    authoring.motionclips.test_retarget authoring.motionclips.test_support
```

[Decision 0242](../../docs/decisions/0242-motion-clips.md) records the
checks, observed errors and limits.
