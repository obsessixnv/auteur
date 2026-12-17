# 0182. Keep the current level’s textures in the decode table

Provisional, chosen unattended.

The [bounded PNG table](0126-shared-textures.md) kept the first 64 MiB of compressed sources until the campaign finished loading. When a later district had 100 meshes using the same new surface, all 100 could decode it independently. These copies stayed resident in the loaded models. One six-district campaign used 88.3 MiB of distinct model PNGs. Its 55 images occupied 323 RGBA allocations, or 1,187.59 MiB.

Keep the same limits of 64 MiB of compressed keys and 4,096 entries across opaque and transparent images combined. Admit later sources by evicting the least recently used idle entries. A decoder and any readers waiting on it keep their slot. If every possible victim is busy or the source would be too large, decode directly. The table still belongs to one import. Eviction releases its own references, and a model already using the pixels keeps them.

Compare the complete encoded bytes. Read the original file, check the reference and sampler, validate normals and hash the same source bytes as before. A failed decode publishes no image. A change to scheduling can affect which allocation a texture uses. It cannot change the image or model revision.

## Checks

Run `cargo test --release --locked -p store -- --include-ignored`. In addition to the file, sampler and normal validation cases, exercise a six-byte budget, a busy table, opaque and transparent uses of the same bytes and exactly 4,096 keys. Verify that an evicted image remains valid, a later decode can be shared and a truncated PNG is rejected.

In three paired fresh processes on four logical CPUs, importing all six Vesper Keep districts took a median 5.73 s before and 4.79 s after. Peak resident memory for the importer fell from 1,660 to 793 MiB. PNG decode calls including the sky and interface fell from 325 to 74, and models held 70 separate RGBA allocations totalling 280.99 MiB. An older campaign below the limit kept 41 decodes and 101.64 MiB of model pixels. The two engines matched all 976 state hashes for the new arrival recording and all 1,081 hashes for an older six-district traversal.

The measurements exclude presentation and driver work. Preferring the most frequently used sources across all previous levels kept old scenery hot and took 134–151 decodes in the newer campaign. A displaced source can still need another decode if it returns later.
