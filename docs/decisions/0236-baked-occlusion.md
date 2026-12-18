# 0236 · Shade recesses through a glTF occlusion map

Provisional, chosen unattended on 18 December 2026.

Deep grooves in stone and seams in cloth can be much smaller than the camera's depth buffer can resolve. A tint darkens them even in sunlight. Keep the albedo independent and let an author specify how much diffuse indirect illumination reaches each texel.

## Material contract

Use the [glTF 2.0 occlusion convention](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#additional-textures). The red channel is linear visibility. Zero means closed and one means open. At import, interpolate from white towards that channel by `strength`, default 1, in the range 0–1. Round to eight bits before mip generation. A packed stone, using the existing finish texture at index 2, takes this form.

```json
{
  "pbrMetallicRoughness": {
    "baseColorTexture": {"index": 0},
    "metallicRoughnessTexture": {"index": 2}
  },
  "normalTexture": {"index": 1},
  "occlusionTexture": {"index": 2, "strength": 0.8}
}
```

If depth, masked emission or rig dye already needs finish red, supply a fourth texture with its own image. For example, give `occlusionTexture` index 3, add `{"source":3}` to a three-entry texture list and add `{"uri":"cavity.png"}` to a three-entry image list. A grayscale PNG suffices. UVs must be the same untransformed first set. Image dimensions and samplers can differ. Use one texture index when both properties refer to the same finish image. The importer refuses a second interpretation of that channel even at zero strength.

The [reader](../../crates/store/src/model/surface.rs) validates separate sources like the original PNGs, tracks their revisions, and reuses the latest adjusted image while its pixels remain live. A change to strength never changes the original decode. [Upload](../../crates/render/src/surfaces.rs) a packed finish once and bind the same linear image twice. A separate map goes through the same mip preparation, stream and cache as finish red. Fitted clothing shares it across dyes. Weighted meshes count it among their referenced resources. Both native physical profiles use it. Judge keeps its old lighting. Without the glTF field, red keeps its previous meaning.

The pinned Bevy shader applies the map to diffuse indirect light. Where screen-space occlusion also runs it uses the darker of the two diffuse values. The map does not cast a shadow, cut a silhouette, obstruct a collision or directly mask a mirror reflection. Use a bevel, a real opening or an independent [relief field](0172-relief.md) as appropriate.

## Evidence

Run the import, upload and [native pixel checks](../../crates/render/tests/relief.rs).

```sh
cargo test --locked --release -p store --lib --test textures
cargo test --locked --release -p render --lib --test relief -- --nocapture
```

- A packed and a separate map with the same red values must give identical pictures. At a covered texel, require a decrease of more than 25 green levels with ambient light and at most one level of change in the open region. The whole direct-light image must remain byte-identical. Return to the unbound material and require exact restoration. Missing graphics coverage leaves the case unverified.
- On the development RTX 3060 the covered pixel changed from 115 to 9 in PBR and from 110 to 9 in balanced. The open control changed by zero. Under direct light green stayed at 154. Judge stayed at 139. The tests also check package discovery, live replacement, invalid masks, moving garments, shared images and rejection of an unsupported UV set. The earlier flask refusal now explicitly verifies the packed binding survives simplification and rejects UV set 1.
- Replayed Keeper's unchanged city recording through tick 18,620 on `5fef54b9` and the material build. The 18,621 state rows matched, ending in `77afd4c6d5092fbb`. The PBR PNGs at 906, 4,278, 16,274, 16,628 and 18,620 matched byte for byte at 1280 × 720. This is a compatibility check on an existing game with no authored occlusion maps.
