# 0186. Prepare additive surface shaders during window opening

Provisional, chosen unattended.

The first gameplay camera can expose a material whose owner was hidden at the title. Even after all the original opening pipelines finish, the first visible frame can spend several simulation ticks compiling a new one. On Vesper Keep's first road the remaining pipeline was the premultiplied-alpha PBR variant for an additive mesh. Delaying the camera change by thirty ticks delayed the stall by exactly thirty ticks.

## Window preparation

[Sample the opening scene](../../crates/render/src/play/additive.rs) once, including hidden owners. For each additive StandardMaterial and its real mesh layout, request Bevy's normal material specialization with the opening camera key during the existing [opening hold](../../crates/render/src/play.rs). Start after the first opening draw to allow the environment map to bind. Retry while the view or material data is unavailable or the view key changes. Bevy's cache shares equal specializations.

Only the mesh and material identifiers are retained. The renderer submits no extra geometry and does not change transforms, visibility, alpha, lighting or draw order. Opaque emissive surfaces keep their ordinary path. No new wait condition, tick, script call or input sample is added. A project with hidden additive surfaces can pay for an unused shader during opening. A new mesh layout, later chapter, different view key or unavailable asset can still compile on first use. Drop the samples when there are no matches or the opening hold ends. Offscreen renderers do not install this system.

The key composition follows the rigid StandardMaterial path in Bevy 0.20.1. Recheck it when upgrading Bevy. Keep ordinary specialization active even when preparation failed.

## Checks

Run `cargo test --release --locked -p render --lib -- --include-ignored`. The selection test exercises hidden meshes, opaque emission, ordinary blending, repeat extraction and release. It checks the original entity count and visibility in both the presence and absence of an additive surface.

For a live comparison, run the same release player and Vesper Keep data at 1920 × 1080 PBR and balanced quality in a private 120 Hz compositor. Play the arrival recording with accept on tick 1 and again on tick 35. Check every state against the same input without a window. Repeat with the second edge moved to tick 65. Inspect the render pipeline count and the elapsed render schedule time through cleanup around the first camera change. Separately run the six-chapter movement fixture from [0174](0174-prewarm.md) at 60 and 120 Hz. Keep the 250 ms rule deadline active. Measure opening separately from play.

In an instrumented Linux Vulkan run on an RTX 3060, the first camera change added exactly one pipeline at tick 36. A warm repeat took 79.25 ms for that frame, including 67.07 ms between the render marker and cleanup. Moving the change to tick 66 gave 73.83 ms. A direct specialization trial starting on the first opening draw took 16.35 ms on the warm repeat, with 3.23 ms in the same render segment. That trial also prepared a transient variant before the environment map was bound, motivating the one-draw delay. These elapsed host intervals include rendering work. Startup cost and subsequent chapter uploads remain separate concerns.

The final delayed version requested one additive variant during opening. Both builds reached 67 pipelines at the first road cut. On a warm 140-tick PBR pair the same frame fell from 80.85 to 15.94 ms, including 68.30 to 3.29 ms in the render segment. The opening hold rose from 2.190 to 2.400 s. The longest play interval fell from 92.58 to 29.91 ms, with five skipped poses before and none after. In separate pairs the shifted cut fell from 85.23 to 20.33 ms and the balanced cut from 96.90 to 27.93 ms. All 141 states matched on each recording. These timings depend on the driver cache and host load. A first process with a cold cache spent 8.73 s opening. Moving compilation to opening does not guarantee a 16.67 ms frame.

A private diagnostic installed this same opening system in an offscreen PBR renderer. At 1920 × 1080 it reproduced all 42 reference PNG files byte for byte, using seven poses per chapter across six chapters, including all five transitions. Normal offscreen builds keep the system disabled.
