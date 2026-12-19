# 0273 · Bind the camera sky and materials directly on software DX12

Provisional, chosen unattended on 19 December 2026.

## What failed

Of 20 Windows library logs from 18 December, 17 reported a failed picture
mapping in the camera opacity test. Two failed the exact
[clamped](https://github.com/obsessixnv/auteur/actions/runs/50281055773/job/155087209960)
or [repeated](https://github.com/obsessixnv/auteur/actions/runs/50264512589/job/155031071826)
opacity comparisons. [One](https://github.com/obsessixnv/auteur/actions/runs/50287798189/job/155110043453)
passed all nine coverage checks.

After [the coherent shader change](0254-software-reflections.md),
[19ff2b0b](https://github.com/obsessixnv/auteur/actions/runs/50336353524/job/155277054903)
failed inside `single_frame` after the reflective reference and opaque
images had settled and matched. The [lighting job](https://github.com/obsessixnv/auteur/actions/runs/50336353524/job/155277055829)
on the same revision measured 2,304 reflected pixels out of 2,304 and
zero jumps in each physical mode. The map error leaves the cause open.

## Device choice

The half mask puts lit pillar pixels beside unlit wall pixels. Bevy
0.20.1 branches on that flag in deferred lighting. Its array path can
index cubemaps and query their mip counts in the lit branch even with a
single sky. Test the simpler path with fixed texture bindings and a
uniform mip limit. Auteur uses one camera sky and at most one irradiance
volume, both supported on this path. Screen reflections remain active.

Bevy selects adapter and device together. When an offscreen Microsoft
Basic Render Driver device enables `TEXTURE_BINDING_ARRAY`, release it
before adding passes and open a fresh device with that feature disabled.
This costs a second device initialisation on those drivers. Fail if the
replacement loses WARP or still enables arrays. Keep hardware and window
device selection, [serial readback](0208-software-capture.md), both
settling draws and immediate failure on a bad map.

## Windows checks

The [first timeout](https://github.com/obsessixnv/auteur/actions/runs/50254436756/job/154997397385)
reached opacity after 51.3 minutes and the
[second](https://github.com/obsessixnv/auteur/actions/runs/50258150727/job/155009807779)
after 50.9. Give camera tests their own job within the same 60-minute
limit. Move the `render` target there too. It occupied 4 minutes 26
seconds of the latest 56-minute lighting job.
Keep the debug profile, validation, [compiler settings](0233-windows-camera-shaders.md)
and one test thread. The [planner](../../.github/windows_libraries.py)
assigned all 21 integration targets once, with 11 in libraries, seven
in camera and three in lighting. New targets join libraries. Missing
or repeated selections, failed tests and skipped graphics all fail CI.

On RTX 3060 Vulkan, 29 release cases across decals, lamps, lighting,
opacity, render, ripples and shelters passed on the hardware path and
in a separate build forcing the WARP policy. An isolated comparison
kept serial copies and coherent reflections fixed while toggling texture
arrays. All 195 camera readbacks including warm-up draws were identical
byte for byte. Only Windows can verify WARP. Require all nine sequences
of 3,840 / 1,920 / 0 covered pixels, every sixteenth-step count and
all exact image comparisons through the return to forward shading.
