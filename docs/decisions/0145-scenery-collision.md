# 0145 · Let static scenery keep its appearance without participating in collisions

Provisional, chosen unattended.

Breakwater places a glowing lamp at (12, 6.6, 5.1). Its model has a 10 mm radius placeholder ball. A cable section can sweep through that point while the crane is moving. A contact list sampled at the end of the picture can be empty even after a continuous collision query has shortened the motion of one link.

## How to author it

Add `24.collision off` to a static body. The kernel omits the collider. The body keeps its ID, shape, pose, light and model. The shape can still supply visible geometry. Moving the body through rules works as before. It has no contact pairs or physical gap measurements. A distance joint can still use its pose as a fixed anchor.

The default is `on`. The canonical writer omits the default. Changing the field in a running world removes or rebuilds the collider from the current shape and wakes sleeping bodies. A transaction that would leave a dynamic body without a collider is rejected. Older engines cannot load the extra field.

## Evidence

During the braking experiment, seed 69 at 18 substeps and an energy height threshold of 7.9 m exceeded the 120 mm joint budget at picture 721. With all props solid the worst separation beyond the allowed range was 124.63 mm. Switching off only lamp 24 reduced that peak to 13.03 mm. Switching off only lamp 22 left the peak at 124.63 mm. The three runs used the same controls, controller, lamp positions, meshes, lights and engine. This isolates an effect of lamp 24 on that drive. It cannot establish the cause of every cable failure.

A separate experiment used the earlier yard and controller at `9f79c3b`. On seed 13 the control and the variant without lamp 24's collider had identical simulation hashes up to picture 574. The first changed state was the same picture that breached the budget, 575. The largest error fell from 130.54 to 16.65 mm. Turning off lamp 22 instead kept all 1,081 states identical to the control.

[The integration tests](../../crates/store/tests/scenery.rs) compare the default serialization, forward and reverse edits, a fast crossing in one tick, a sleeping load released by a live edit, restoring from a snapshot and putting the floor back. Run `cargo test --locked --release -p store --test scenery`.
