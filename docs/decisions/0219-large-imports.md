# 0219. Load large sets of independent meshes with up to eight readers

The second assembly of The Last Sounding referenced 354 distinct meshes.
Its 63 material maps occupied about 55 MB on disk. Reading every reference
in the campaign required checking 2,683,608,528 encoded bytes across 906
uses. The [shared PNG table](0182-texture-working-set.md) already avoided
repeated decoding. Computing the model revisions still took about three
seconds summed over the four workers.

## Decision

When a world needs at least 128 new, distinct static mesh imports, allow
up to eight workers, subject to available parallelism. Keep the existing
[small import rules](0171-ready.md), per-thread inventory gates, error order
and serial fallback. Reserve the expected number of bytes plus an EOF probe
from the same metadata used for the regular file check. Cap the reservation
by the asset budget. Files can change after the check. Still read the actual
bytes through the existing limit and reject an overrun.

Each use checks the path, sampler and original image bytes and updates the
original model fingerprint. No new cache or state survives the import. A trial
that kept a large reusable allocation on each worker had similar time and
slightly higher memory use. We discarded it.

## Verification

Run the following checks, including on machines with fewer than eight cores.

```sh
cargo test --locked --release -p store -- --include-ignored
cargo test --locked --release -p cli --test levels
```

The [campaign fixture](../../crates/store/tests/textures.rs) compares both
16 and 137 model imports to serial world reads. Each checks both inventories,
sharing, fitted and plain colliders, samplers, a missing dependency and the
first invalid owner over four attempts with faults in separate blocks.

On the Linux test PC with eight cores and 16 hardware threads, alternate
seven fresh release processes per build. Use `eng run` with the same project,
rules, levels, Open inputs, `--ticks 0` and a new hash path each time.
Include TypeScript loading. Use a warm filesystem. Require at least 15% lower
median wall time with under 25% growth in median peak resident memory, plus
an exact state and audio comparison through both endings.

| Measurement | 9452e9e | Eight readers and sized reads |
| --- | ---: | ---: |
| Wall time | 2.820 s | 1.962 s |
| CPU time | 8.263 s | 8.878 s |
| Peak resident memory | 428.6 MiB | 502.6 MiB |

The complete Open and Seal recordings matched all 61,801 states and both
uncompressed soundtracks byte for byte. The startup numbers cover a
headless run. The interactive window still has to upload textures, prepare
the renderer and present its first frame.
