# 0179. Sum point lights in a stable order

Provisional, chosen unattended.

A frame can change even after the simulation, camera and meshes have stopped. Bevy 0.20.1 counts visible lights, allocates a disjoint range per cluster, then appends each visible light using an atomic increment in `cluster_raster.wesl`. Those increments can finish in different orders. Adding floating-point colours in different orders can change a channel by the time the lens and tone mapping finish. Two matching frames during shader warmup do not guarantee that the next one will match.

Keep the GPU culling results. Between the 3D prepass and main pass, run one compute invocation per cluster. Sort only its point-light indices by the full stable ID of the body or mount carrying each lamp. The count, membership, light data, other ranges and shading equations stay untouched. When extracted light slots change owners, regenerate compact 32-bit ranks from the full IDs and upload just that table. Shell sort uses constant scratch space per cluster. There is no readback. The comparison renderer and CPU clustering skip this pass, as does a scene with fewer than two clustered lights.

This reads the pinned Bevy layout through `ViewClusterBindings`. One storage header per cluster contains two `vec4<u32>` values. The first two words give the offset and point-light count. Recheck that layout, the dense light slots and the prepass scheduling when upgrading Bevy.

## Rejected alternatives

Switching to CPU clustering stabilized repeated frames. It also changed 1,968,006 pixels of the nave at 1920 × 1080, with a maximum channel change of 172 codes. Sorting by light-buffer index survived 24 consecutive draws but failed after removing and restoring alternate lamps. Renderer entities can get new slots when a material changes.

## Checks

`cargo test --release --locked -p render --test lighting -- --test-threads 1 --nocapture` draws a wall lit by 96 overlapping colours. Several lamps share the low half of their stable IDs. Require byte equality on 24 consecutive single draws, a visible difference when every second lamp goes dark and exact restoration after relighting. A skipped graphics adapter leaves the check unverified.

On a GeForce RTX 3060 with Vulkan at 1920 × 1080, the stock renderer gave different bytes on 74 of 128 single draws of one stationary Vesper Keep nave view and 63 of 128 in another. The largest channel change was three codes. The ordered renderer repeated all 896 single draws exactly across four game views and three synthetic light volumes. Two separate six-district player runs agreed on all 36 captured images and 361 state hashes. The 36 images also matched the original run. In a separate set of six views each with PBR and Balanced, the two ordered runs agreed on every image. One channel in one view per mode changed by one code from the original. Summing in one order can legitimately differ from a previous arbitrary order.

Single-draw wall time including readback at p95 went from 8.82 to 9.04 ms with 24 overlapping lamps and from 15.16 to 16.93 ms with 96. Dense light volumes remain costly. In two pairs of 1,080-tick game runs across six districts with 120 Hz headless presentation, the median p95 interval was 12.70 ms before and 12.73 ms after ordering. Every completed run matched all 1,081 recorded state hashes. One earlier baseline attempt hit the existing rule deadline during the first district. It failed visibly and was excluded from these timings. This pass does not change that deadline.
