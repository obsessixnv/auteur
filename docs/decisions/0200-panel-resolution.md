# 0200. Sharper lettering in screen panels

Provisional, chosen unattended.

Vesper Keep packs its title, controls, subtitles, indicators and dialogue into one sheet. Editing just a few hints took the 142 crops past the previous pixel budget. Repacking the sheet bought a little space but left the dialogue rasterised at 720p. A larger source lets the author draw text at the intended resolution without changing the layout or the simulation.

## Contract

Only `world.atlas` accepts a still PNG of up to 8,388,608 pixels. Each side remains bounded at 4,096 pixels and the encoded file at 16 MiB. The decoded RGBA payload is at most 32 MiB. This bound applies per sheet. Memory during a decode also includes the source, transformation and decoder buffers. A game with different sheets in different levels can retain multiple decoded copies.

The [panel format](0155-screen-artwork.md) still measures screen rectangles in a 640 × 360 canvas and crops in source pixels. No change to filters, colour, opacity, controls, recorded state or output dimensions is required. Leave space between unrelated crops.

Projected artwork and decals retain 4,194,304 pixels. They can still share exact transparent pixels with an interface sheet when both uses permit the dimensions. The loader rechecks the caller's limit on cache hits, including when a neighbouring level supplied the pixels. Opaque textures stay in their own cache and retain their previous limits. Compressed source keys share the existing [bounded table](0182-texture-working-set.md).

## Verification

Run `cargo test --locked --release -p store --lib --test textures`. The panel fixture checks a 4,096 × 2,048 image through its last transparent pixel, a crop one pixel too wide, one excess row, both side limits and a truncated file. Projection, decal and panorama imports must reject the large image before and after the screen import. Small transparent sheets still share pixels.
