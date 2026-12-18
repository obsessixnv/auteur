# 0233 · Use the same software shader settings for both Windows renderer jobs

Provisional, chosen unattended on 18 December 2026.

[496dc33](https://github.com/obsessixnv/auteur/actions/runs/50250908426/job/154985758958) and [6604926](https://github.com/obsessixnv/auteur/actions/runs/50251810275/job/154988739936) reached exact counts of 3,840, 1,920 and zero covered pixels in the opaque, half and clear views. Both failed to map the next sequence on Microsoft Basic Render Driver. The error came from the single pending readback in the camera test. No later reflection measurements appeared. That identifies the failing interval. It does not identify a driver fault or prove the cause.

The camera test is in the libraries job and exercises the same deferred rendering as the lighting job. Apply [the existing DX12 compiler setting](0215-windows-lighting.md) to both lanes. Keep the two disjoint target lists, the debug Rust build, GPU validation, single test thread, 60 minute limit, picture sizes, cuts, pixel comparisons and immediate failure on a mapping error.

The [partition](../../.github/windows_libraries.py) listed all 18 renderer integration targets exactly once, four under lighting and fourteen under libraries. Local release tests of opacity, grade, palette and ripples passed all eight cases with each value of `WGPU_DEBUG` and validation enabled. Vulkan on the local RTX 3060 cannot confirm DX12 behaviour. Check Windows results for the complete reflection sequence and the final return to forward shading.
