# 0243 · Carry indirect light through a moving shot

Provisional, chosen unattended on 18 December 2026.

An open arch, its roof and a red floor should produce different light on a moving sleeve. One diffuse sky cannot express those differences. UV lightmaps would cover fixed masonry but leave the sleeve to a second system. Keep per-surface [material occlusion](0236-baked-occlusion.md) for creases. Use a scene-wide field for the larger shapes. A regular grid trades some light leaking through thin walls for one compact asset and constant shading cost per fragment.

## What the bake measures

`eng bounce` selects stationary bodies and mounts by stable ID. A prop can contribute even with collision off. Use the triangles, transforms and UVs of the visible mesh, including a generated mesh for each primitive. Ignore additive graphics. Trace the first opaque hit using a binned surface-area hierarchy. Tie breaks follow authored order. Use the geometric normal and a millimetre offset for secondary rays.

Each sample sees the local sky, a visible emitter or one diffuse reflection. Convert colour and tint from sRGB. Reduce the diffuse share by the metallic channel. At a hit, test the path to the sun, the chosen lights and one cosine-weighted sky direction. Exclude direct punctual and solar light at the receiver because the renderer evaluates these live. Treat luminous surfaces with their own punctual source as one lamp. Unlit graphics occlude but supply no light.

Accumulate a normalized cosine integral about each of six signed axes at every cell centre. A majority of back-facing hits suggests a probe inside geometry. Use only its immediate valid neighbours for a repair. Leave a fully enclosed interior black, report both counts, and refuse a bake with no valid probes. A job that claims a block always evaluates its samples in the same order. Worker count has no bearing on the result on the same machine.

## Delivery and controls

Store the bounds, resolution, quality, ID ranges and input fingerprint in a checksummed little-endian `AUTIRR01` file. Validate ranges, size, data length, finite non-negative energies and half precision limits before use. Source changes during baking abort publication. The command with no options checks the linked source. Builds check every staged level. A normal edit can preview an old bake while the artist tries a change. The fingerprint includes the stationary set, poses, meshes, tint, emission, relevant lighting and horizon. Camera, fog, field strength, other bodies and ambient edits leave the bake valid.

Pack the six lobes as one linearly filtered RGBA16F volume for PBR and balanced. The [Bevy irradiance volume](https://docs.rs/bevy/0.20.1/bevy/pbr/irradiance_volume/index.html) shader at this pin selects the second half of a Y slice for a negative normal. Check with an asymmetric 2 × 3 × 4 test and compare a reversed camera in the renderer. The field supplies diffuse sky light across the level. Retain the sky for reflections, direct lights and the separate ambient term. The hardware ray path computes its own indirect contribution. Judge ignores the field.

Cover **all visible receivers**, with a margin beyond the playable area. Anything outside the box loses this diffuse term. Test the transition around doors. Thin partitions can leak between cells. Interior light is stationary even if a rule moves a selected static body. Leave doors, bodies driven by actions, view-dependent cutaways and moving lights out of the selection. The bake approximates opaque geometry and one diffuse interaction. It does not simulate transparent windows, normal maps, parallax, interreflection between glossy surfaces or dynamic indirect shadows. Keep direct shadow tests for those moving contacts.

## Reproduction

```sh
cargo test --release --locked -p store --lib irradiance
cargo test --release --locked -p render --lib style::bounce
cargo test --release --locked -p render --lib style::volume
cargo test --release --locked -p render --test lighting irradiance:: -- --nocapture
cargo test --release --locked -p cli --test framing the_irradiance
python3 -B -m unittest authoring.test_project.Workflow.test_irradiance_dependencies
```

- A floor under 2,400 lux produced 763.905 in the red channel against a Lambertian expectation of 763.906. The roof blocked the sun. The same source yielded identical files with one and six workers.
- Moving a neutral target between cells gave centre RGB values (154, 0, 4) and (0, 0, 155) on an RTX 3060. The reverse side gave (0, 161, 0). The midpoint agreed with a separately authored uniform field to within two codes. Gain, replacement, removal, forward and deferred shading, and a return cut passed. Judge stayed unchanged.
- The combined court had 485,028 selected triangles, seven lamps and 38,532 probes. At 192 samples per probe on eight CPU workers it took 5.72 seconds to emit a 2,774,388-byte file. Of 3,831 embedded probes, 3,347 received a neighbour estimate. No channels clipped. All 621 states matched between the lit and unlit-field variants and a relocated Linux build. The five 1280 × 720 Keeper controls with no field were byte-identical to the earlier engine, along with all 18,621 states.

Remove `world.irradiance` to restore global sky diffuse. Keep the source world and the selection used for the bake alongside the release evidence.
