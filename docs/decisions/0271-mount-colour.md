# 0271. Let a mounted part take a colour

Provisional, chosen unattended on 19 December 2026.

An author building a walker from [mounted models](0153-mounted-models.md)
wrote `101.colour .7 .2 .1` and got `101.colour is not a value of a
mount`. A glTF `baseColorFactor` alone is refused because a material
needs its maps and `TEXCOORD_0`. Each flat part ended up with three
embedded 4 × 4 images. No decision excluded the field. The renderer
already drew a mount through the same material path as a body with the
tint fixed at white.

`ID.colour r g b` is now accepted on a mount with the meaning it has on
a body: sRGB red, green and blue, each from 0 to 1. It is kept in the
world's one table of colours by stable ID, written back after the
mount's other records, and may be named by a director `fixed` line.
A model without a material is drawn in that colour. A textured model is
multiplied by it. A mount without the field stays white as before, so
existing worlds, their records and their pictures are unchanged. The
static [bounce bake](0243-irradiance.md) reads the same tint for a selected
mount. Colours are outside the kernel and do not enter a state hash.

## Not changed

- `ID.mount` with a `shape` and no model is still refused with
  `ID.mount needs ID.model`. A primitive part needs a mesh source,
  which is a larger change than a field.
- `roughness` stays a body field. An untextured mount keeps roughness 1.
- A glTF material without texture coordinates is still refused. Leave
  the material out of a flat part and colour it in the world.
- The [3D editor exchange](../../crates/cli/src/geometry.rs) carries no
  tint for parts. Its viewport already approximates materials. Judge a
  rendered frame.

## Rejected

- **A field on the mount record.** It would be a second place for a
  colour and would change four hand-built mounts in renderer tests.
- **Only improving the message.** That fits a deliberate rule. This one
  was an omission.

## Checks

```sh
cargo test --release --locked -p store --test textures -- opacity
cargo test --release --locked -p render --test mount -- --nocapture
```

The store check covers the round trip, a fixed field, a live edit that
names only `2.colour` with the state hash unchanged, equal scenes with
and without the field, and three malformed colours. The render check
requires over 1,000 changed pixels on a red star, at least 95 % of them
keeping red within 2 and losing more than half of green and blue, and
an identical picture again without the field.
