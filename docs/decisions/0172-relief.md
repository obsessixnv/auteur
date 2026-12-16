# 0172. Surface relief

Provisional, chosen unattended.

On the bridge, the cobblestone normal map caught highlights, but the pattern on the top of each stone slid at the same rate as the bottom of its joints when the camera moved. [The optional relief field](../../crates/store/src/lighting.rs) lets the material lookup follow the view angle.

```text
42.relief .009
```

The value is depth as a fraction of one UV repeat. A tile covering 3.3 metres with a scale of 0.009 can show just under 3 cm of relief. The allowed range is 0.0001 through 0.05. Omit the line to use the original sampling. Use on flat or gently curved textured bodies and mounts. The silhouette, depth buffer, shadow map, contact points and collision geometry are unchanged. Keep real stair treads in the mesh.

## Data

The red channel of the existing linear metallic-roughness map stores depth. Black is at the surface and white is deepest. Green and blue retain their glTF meanings. A material that uses red for a masked emission cannot also use relief. The loader also rejects unlit and untextured uses. A map with ambient occlusion in red needs repacking first. Keep the original file.

```sh
cargo run --locked --release -p store --example pack_relief -- \
  height.png finish.png depth-roughness-metallic.png
```

The [packer](../../crates/store/examples/pack_relief.rs) inverts a greyscale height map and copies the original finish’s green and blue bytes. Use matching dimensions, a fresh destination and linear data. Reference the new file from the glTF metallic-roughness texture. The world still needs the explicit scale.

[The renderer](../../crates/render/src/surfaces.rs) binds that same uploaded texture to the depth slot of the PBR material. Balanced caps the search at eight layers and full PBR uses the standard sixteen. Different scales select different materials. The fixed judge renderer ignores the opt-in. Extra samples cost time on the GPU at shallow angles. Steep depth changes can produce stair-step edges or shimmer. A fourth external map would add another asset dependency, upload and lifetime to every affected material.

## Checks

At 384 × 216 the [slant-view test](../../crates/render/tests/relief.rs) changes the upper copy while retaining an identical lower one. On Vulkan, the upper copy changed 5,623 pixels under PBR and 5,644 under balanced. The lower copy changed zero, as did both judge copies. Disabling the field restored the first picture exactly. Six 720p bridge views in Vesper Keep differed with a scale of 0.0115. Both versions matched all 601 recorded simulation states.
