# 0202. Keep one copy of a shared campaign panel sheet

Provisional, chosen unattended.

The [PNG table](0182-texture-working-set.md) can discard a panel key while loading the meshes between two levels. In Vesper Keep the first world still owned the [screen artwork](0200-panel-resolution.md) when Ward decoded the same sheet again. Both copies stayed in memory for the campaign.

Keep a weak reference to the most recent panel in the [campaign importer](../../crates/store/src/package.rs). Each new world still opens and validates its own files and reports its own inventory. After the world loads successfully, compare its panel revision and then the whole checked sheet. The file name, dimensions, sampling policy and every RGBA byte must agree. Share the previous sheet only if its owner still exists. A digest alone cannot establish a match.

The decoder can still run again after eviction. A temporary copy can exist until the PNG table releases it. This change saves memory in loaded worlds. It does not raise either table limit, retain a PNG key, affect eviction order or skip a draw.

## Checks

Run `cargo test --release --locked -p store --lib --test textures -- --include-ignored`. Force an independent decode in a fresh thread. Check sharing, release of the final owner, identical bytes under a different file name, an alpha edit, a missing file and each world's inventory.

A private CPU probe loaded all six Vesper Keep worlds together. It counted distinct allocations across 15,766 material and sheet references after the import table closed. Four alternating pairs on four logical CPUs used full36f. Four more used its worlds with a synthetic 4,096 × 2,048 panel sheet. The original held two copies of the shared sheet. All eight comparisons kept one after this change.

| Sheet | Retained RGBA before | Retained RGBA after | Median import before | Median import after |
| --- | ---: | ---: | ---: | ---: |
| 3,332 × 1,245 | 484,643,776 bytes | 468,050,416 bytes | 6.42 s | 7.06 s |
| 4,096 × 2,048 | 518,565,920 bytes | 485,011,488 bytes | 7.07 s | 6.93 s |

Other material and sheet buffers accounted for 451,457,056 bytes throughout. These are retained payload sizes, excluding temporary copies, the graphics driver and the renderer. Import times varied under concurrent work. The original sheet was slower in three pairs and the larger one in one pair. This is a memory saving with no demonstrated startup speedup.

An alternative preferred the latest panel key during eviction. That protected the panel but could displace mesh textures. In one full36f trial it saved 16,593,360 panel bytes and cost 18,874,368 other bytes.
