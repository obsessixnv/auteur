# Art and sources

## Stormbreak

[The storm panorama](stormbreak.png) was generated for this project from text on 17 December 2026. SHA-256 `37f92041980c0a957dece8f7c65e713d7ef6e9245a3e818bce5f4e9872f1b92a`. The unmodified 2172 × 724 sky supplies environmental lighting. The camera, movement, castle and water are separate.

<details>
<summary>Generation prompt</summary>

Produce an original production sky environment texture for a cinematic northern gothic action game. A very wide, 3:1 or wider equirectangular panorama of the SKY ONLY at an Atlantic coastal storm's end, shot on film. The upper half is a towering ceiling of immense, heaving storm clouds, nearly black charcoal and midnight petrol with layered billows, long shredded thin scuds and dark stratus streaks blowing horizontally to the right. In the lower third near x=38% there is a small pale ivory, honey tinted slit of LOW SUN piercing the cold clouds, partially veiled by a ragged rain shaft. It diffuses dim silver-pearl and blue-grey light along the far horizon. A luminous, vaporous horizon stripe spans the entire image at y=69% from top. Below this horizon line, just quiet falling mist and descending fog grading to cold desaturated slate at the bottom, almost featureless. The light is somber and silvery, absolutely photographic, subtle highlight rolloff, muted grays and blue green with a tiny old gold accent at the sun. Soft distant vertical curtains of rain layering through vast scale. Dark edges that will wrap into each other, no silhouetted foreground. Panoramic sky, natural texture detail, no painterly strokes or fantasy symbols, no lightning, no stars, no moon, no planets. Keep a clean clear level low horizon. No land, no ocean waves, no architecture, no objects, no people, no ships, no mountain, no birds, no typography, no watermark, no frame. A seamless large skydome color texture in an ultra wide landscape aspect.

</details>

## Fortress and cast

The [fortress workshop](seawall.py) builds the coast, walls, stairs and ships against the same floor plans the rules use. The [surface notes](seawall_sources.md) give the sources, artists, rights and preparation steps for three CC0 material scans from Poly Haven.

The [diver](cutter.py), [harbour watch](crew.py), [Widow](widow.py), [tideworks](hoist.py) and [water](water.py) have their own geometry and textures. The build writes the individual meshes and materials into the editable project. The movement rules pose them in the game and in every shot of the film.

## Instruments and sound effects

The [score](canticle.py) and [effects](foley.py) were written for Shroudtide. The score starts with a rising semitone and a falling tritone. A missing eighth note returns in the second part of the boss fight. The two endings answer the theme differently. [Resonance](resonance.py) mixes the parts, generates wind, reeds and spray, and adds a stereo room response. [The live sound rules](music.ts) place individual cues and ride the two continuous channels.

The individual instrument and percussion recordings come from the [Versilian Studios Chamber Orchestra Community Edition](https://versilian-studios.com/vsco-community/), released under [CC0 1.0](https://github.com/sgossner/VSCO-2-CE/blob/440300901dfe9275fd84e0b7763af1f8443ae62e/LICENSE). Credit to Sam Gossner and Versilian Studios, Simon Dalzell and Ivy Audio, the recording team, musicians and sample editors. The [sample list](samples/sources.tsv) records the source path, offset and maximum duration in seconds, and SHA-256 digests before and after preparation. Every path is relative to [this revision](https://github.com/sgossner/VSCO-2-CE/tree/440300901dfe9275fd84e0b7763af1f8443ae62e).

The included WAVs are trimmed, downmixed to mono and resampled to 32 kHz, 16-bit PCM. The build works offline. To inspect a source take, use its path at the linked revision. The preparation used the following FFmpeg settings and wrote the resulting signed samples to a mono WAV with Python’s `wave` module.

```sh
ffmpeg -v error -i "$input" -ss "$offset" -t "$seconds" -ac 1 -ar 32000 -f s16le -
```
