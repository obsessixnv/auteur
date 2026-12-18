# 0231. Exposure and saturation belong to the recorded picture

A camera looking out of a dark room has a choice. Preserve the carved lintel or the detail in the bright sky. A fixed grade can lose one or the other. A running average of brightness can make a shot depend on where a replay began. Let a rule choose the transition, store the two controls in the simulation's existing values and read their absolute values on each picture.

```text
value.stops 0
value.colour 1
world.grade stops colour
```

The first value offsets exposure in stops, clamped to −4 through +4. One stop doubles the light entering the tone mapper. The second scales saturation after tone mapping from 0 to 2. Zero gives a monochrome picture. A value of 1 keeps the original colour. The default pair is 0 and 1. Removing the binding restores the default immediately, even at a cut. Both names must exist when reading the world.

The existing HDR tone mapper can perform both operations with two uniforms. No new render target, shader variant, per-pixel readback or light source is needed. The grade affects the scene before screen captions and interface artwork. The standard PBR, balanced and ray lighting paths use it. Judge and diagnostic renders with tone mapping disabled ignore it. A grade affects the outgoing picture only. Changing an input value is still a recorded state change. Merely connecting existing values to the camera leaves the simulation unchanged.

Use `./game dependencies value:stops` to find the binding. Record a neutral grade in rooms whose light is already correct. A dark prop next to a blown highlight can need different lighting or material work. A global control cannot fix that contrast by itself.

## Check

Run `cargo test --release --locked -p render --test grade -- --nocapture`, `cargo test --release --locked -p store --lib grade_binds` and `python3 -B -m unittest authoring.test_project.Workflow.test_camera_dependencies`. Require a change of more than five green codes for one stop each way on the centre tile, at most one code of grey error, and byte equality on neutral, seeks, out-of-range clamps and the lower caption band.

On Linux Vulkan the centre in PBR and balanced measured (51, 15, 2), (89, 32, 6), (141, 60, 16) at −1, 0 and +1 stops. At zero saturation the channels were (50, 50, 50). Checks with tone mapping off and in Judge stayed at (122, 64, 23). The reader round trip preserved the binding, rejected all six invalid forms and accepted a director lock.

An additional [Meridian Hall](../../scenes/meridian/README.md) run raised exposure to 1.5 stops while bringing saturation to zero at picture 30, then reversed both changes by picture 60. All 61 state hashes matched a control with the same rule and the binding removed. All 61 control PNGs matched the previous engine byte for byte. The graded images differed on exactly pictures 1–59. The relocated Linux package reproduced every graded PNG and every state.
