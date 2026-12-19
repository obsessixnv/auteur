# 0289 · Light a complete route without changing the shadow budget

19 December 2026. Updates [0250](0250-aimed-light.md).

The new castle filled its 32 stationary cones before the lamp over the stair could catch the character or the gate could spill onto the wet approach. Removing lamps from another wing made those rooms go dark on return. A moving, camera-relative set of lights would change the illumination during a turn.

Allow 64 stationary spotlights in a world. The shadow limit stays at two cones and two point sources. An indirect-light bake still selects up to 64 sources across both kinds. The native clustered path keeps the same lists and sorts the two kinds independently. The uniform fallback at the pinned Bevy revision holds 204 clustered objects in total. A scene using that path must leave room for other object types. A higher world limit does not raise an adapter's capacity.

The new GPU test puts 64 disjoint spots inside one frustum. It checks every centre above 100 in red, removes the upper half by ID, checks both groups separately, turns the remainder off and requires an exact first-frame match on restoration. Both PBR and Balanced returned 64, 32, 0 and the original frame on the RTX 3060. The independent moving shadow test kept 130 of 130 samples in both modes. The store rejects a 65th cone and a third shadow caster.

```sh
cargo test --locked --release -p store --lib
cargo test --locked --release -p render --lib style::bounce
cargo test --locked --release -p render --test lighting -- --nocapture --test-threads=1
```
