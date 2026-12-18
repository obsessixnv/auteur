# 0215. Use optimised shaders for software lighting checks

Provisional trial, chosen unattended.

The [rain test](../../crates/render/tests/ripples.rs) sometimes failed on the
Windows software adapter even with the [serial readback](0208-software-capture.md).
Driver logging in [run 50191302631](https://github.com/obsessixnv/auteur/actions/runs/50191302631)
reported DXGI device removal (0x887A0005) while mapping the readback
buffer. [Run 50193196032](https://github.com/obsessixnv/auteur/actions/runs/50193196032)
instead saw a difference between the dry and wet unlit pictures. Those
are distinct observations. Neither diagnoses the cause of the other.

In the Windows lighting job only, let the DX12 shader compiler optimise
its work. The pinned Bevy 0.20.1 renderer applies the instance flags
from the environment. In wgpu 30.0.2, setting `WGPU_DEBUG=0` clears
the debug flag. The DX12 backend adds the option to skip optimisation
for both FXC and DXC when this flag is set. The validation flag remains
separate. Keep the same Rust profile, renderer, draw sequence, timing
budgets and exact picture comparisons. Keep all other jobs unchanged.

On the Linux RTX 3060, four fresh processes with each setting and GPU
validation enabled passed the entire rain test. Each reported 447 changed
pixels and 995 moving pixels in Balanced, 462 and 1,030 in PBR, and zero
of either in Judge. This only checks the local Vulkan path. Observe
subsequent Windows runs, including the unlit, repeat, seek and cut
assertions, before concluding anything about WARP stability.
