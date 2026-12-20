# 0321 · Leave room for mist when loading adjacent drawings

20 December 2026. Extends [the local atmosphere pass](0292-local-mist.md).

In Castle Ilex all 16 banks were occupied before adding the cold layer visible through a far viaduct. Removing the light around a votive shrine changed the close approach. Brightening the general fog flattened the silhouettes on the way up the stairs.

## Capacity

An assembled world accepts 32 local mist volumes. Preserve the existing limit of 16 for a single architecture drawing or call to `architecture.mist_volumes`. A castle can combine the local work of a lighting artist on the gate, the garden and the far ridge. Give each placement its own stable ID across all drawings. The native parser checks the combined count after loading the fragments. Increasing IDs still blend last.

Three uniform arrays each gain 16 four-component vectors. The field grows by 768 bytes to 5,776 bytes. Only populated slots issue instances. The bounding geometry, optical density integral, depth clipping and fog switch are unchanged. More overlapping banks can still increase the number of shaded pixels, particularly with the camera inside several banks.

## Verification

Keep the original 16 centre samples and extend the fixture by two columns on either side. The GPU test must see all 32 centres, each at least 36 levels brighter in red than the dry wall. With fog disabled, the complete image must equal the dry view. The store must round-trip a full world and reject a 33rd entry. The drawing test continues to reject a 17th entry in one group.

The RTX 3060 showed all 32 centres. The architecture integration test loaded two complete groups in a world and rejected one more volume in a third group.
