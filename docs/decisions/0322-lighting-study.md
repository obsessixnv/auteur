# 0322 · Compare lighting on the same poses in one replay

20 December 2026. See the [author instructions](../../authoring/AGENT.md#compare-lighting-on-a-moving-subject).

## Why

Light from two lamps reached the Grafter, the oak leaves of the west door and a patch of paving. Dimming the pair together hid the source of the wash. Comparing the lamps separately meant importing the castle, generating mip levels and warming the GPU repeatedly.

## Contract

`eng run --levels … --pictures … --relight plan` opens one campaign and one renderer. At each requested tick draw the original and the named takes from the same world, body states, lens, interface and effect clock. The ordinary run path advances the game between selections. No edits go into the solver or the saved game. A plan names a single level so the same ID in a second level cannot silently address another object.

Only existing world light, atmospheric and clarity records, spotlights and local mist volumes can change. Serialize their current records into a small in-memory world. Replace selected values, reuse the normal parser and retain the other lighting data, including the horizon and mounts. The input cannot introduce file names or bodies. This also keeps the two-shadowed-spot limit and target checks in one place. Take names are unique lowercase identifiers with at most 48 characters.

A study writes `tick_NNNNNN.png` and `tick_NNNNNN_NAME.png`. Each row in `relight.tsv` pairs a take with the global and local tick, state hash, camera and two pixel measurements. Compute rounded Rec. 709 luma on the displayed bytes. Count differences of at least eight levels and sum the absolute differences including smaller changes. Two colours can have the same luma.

`./game relight` checks the native rows against every requested pair and campaign hash, checks the PNG containers, rechecks the input files and publishes the comparison in one directory. The operation makes no decision about the best lighting. The game source remains unchanged.

## Verification

A small GPU fixture renders two alternatives at two ticks, then loads each as an independent world. The original and alternative PNGs agree byte for byte with their own controls. Unit checks reject changes to a body, asset paths, missing fields, duplicate names, absent pictures and unexpected changes to a camera or state.

On an RTX 3060, a 1,920 × 1,080 Graft Stair study drew 12 variants and the original at ticks 0, 32 and 89 in 59.5 seconds including project startup. Nine pictures matched three separately loaded versions of the scene byte for byte. Isolating light 8011 reduced the mean luma on the sampled upper boards from 108 to 77 when nearly extinguished. Reducing light 8013 in isolation left that region at 108 and dimmed the cloak. The separate six-picture export with 12 variants on the next costume build matched all 735 original state hashes.
