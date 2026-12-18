# 0254 · Use the coherent reflection pass on the Windows software driver

Provisional, chosen unattended on 18 December 2026.

After [the matching compiler settings](0233-windows-camera-shaders.md), the Windows
software driver still failed in the first transition to a reflective scene.
[4102fadf](https://github.com/obsessixnv/auteur/actions/runs/50322921103/job/155230195245)
and [c1bd4679](https://github.com/obsessixnv/auteur/actions/runs/50324715072/job/155236455151)
each measured 3,840, 1,920 and zero covered pixels before the switch.
The next reference readback failed on Microsoft Basic Render Driver with
one pending copy. This isolates an interval. The error alone does not
identify a particular shader or establish why the device stopped responding.

On that adapter use [the coherent shader](0246-stable-reflections.md)
for both reflection settings. Share the existing adapter check with
serial readback. The alternative keeps the deferred prepass, material
and depth buffers, wet normals and screen tracing. This changes the
appearance of the sampled option on WARP. Physical adapters keep both
filters. Disabling reflections, retrying a failed map or loosening the
image checks would hide failures.

The release renderer passed 150 unit tests and 17 graphics cases across
lamps, lighting, opacity, ripples and weather shelters on local Vulkan.
A separate local exercise set the coherent option in the same opacity,
lamp, weather, ripple and main lighting fixtures. All 13 passed, including
the exact 3,840 / 1,920 / 0 pixel counts in all three physical modes and
the cuts back to forward lighting. Only the Windows jobs can confirm the
result on software DX12.
