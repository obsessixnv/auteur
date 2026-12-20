# 0140 · Art direction per world

Provisional, chosen unattended. Human review is open.

The PBR player and film renderer take the same optional [lighting fields](../game-author.md#lighting-and-motion). World files own lighting and atmosphere. A body can carry a light, scroll its material, glow or ignore lighting. This leaves simulation, contacts and the input log independent of the picture. Existing worlds keep the original rig. Removing an override restores its default even when revisiting a level in the same window.

Screen reflections opt the world into deferred shading. Bevy 0.20 varies its rays using shader frame count. A paused camera then failed to converge. Auteur supplies fixed shader globals in reflective renders, keeping draws reproducible on the tested GPU. This applies to the whole render app when the reflective camera is active. Drive animated materials from the simulation tick, including after a seek. Revisit this choice before adding simultaneous cameras or shaders requiring wall time. Screen edges, occlusion and missing offscreen geometry still limit the result.

The [GPU test](../../crates/render/tests/lighting.rs) checks visible differences for the rig, the lamp and reflections, followed by exact recovery after cuts. Unit tests cover world parsing, writing, direct seeks and the soft dust falloff. The [Rift Courier flight](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/rift/README.md) measures the combined cost of a new rig, extra geometry, effects and a scripted breakup on impact. The flight still uses swept obstacle checks. It cannot establish the cost or stability of rigid-body destruction.
