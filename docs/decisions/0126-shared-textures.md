# 0126 · Share campaign textures

Provisional, chosen unattended. A campaign keeps the world that the package importer has already checked. Previously the manifest discarded that world and opened the same source and every referenced asset again. Preserve the files-only API for callers that only need the list.

During one synchronous manifest load, reuse immutable RGBA pixels for byte-identical encoded PNG sources. Always read and validate the reference, revision, sampler and normal map constraints. Check exact bytes rather than relying on a short digest or a path. Keep at most 4,096 PNG keys with a combined 64 MiB of encoded data. Additional images load normally. The scope ends on return or unwind. Separate imports can replace, delete or corrupt an image and must observe the new bytes.

Within one render batch, identical pixel arrays with the same dimensions, role and mip policy can share a GPU handle across different models. Colour, finish and normal data have different filtering and colour rules. Preserve per-instance paint and the separate masked coat path. Drop the lookup after the batch. No renderer or model data enters the simulation.

The Rust storage field `Texture.rgba` now holds `Arc<[u8]>`. Read through the slice or explicitly copy on write with `Arc::make_mut`. Game files, script signatures, replay inputs, package format and model revision algorithms are unchanged. Author tests must preserve the same PNGs, soundtrack, movie and simulation hashes for the same recording and hardware. Keep the 40 ms frame budget and include startup in capture reports.
