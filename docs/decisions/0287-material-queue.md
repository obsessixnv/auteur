# 0287. Group meshes with shared images during a large import

Provisional, chosen unattended. Extends [0171](0171-ready.md) and
[0182](0182-texture-working-set.md).

A court consists of hundreds of local batches. Many assemblies use the
same maps for stone, iron and glass. By the time the next chamber needed
the iron, the importer had often evicted the compressed source from its
64 MiB cache. The first chamber still owned the decoded image. A second
decode kept a second copy alive for the lifetime of the scene.

## What changes

For a parallel batch of at least 128 distinct jobs, take a scheduling hint
from a local `.gltf` document of at most 16 KiB. Read via the same bounded
asset and package checks. Group by parent directory and the first image
URI when it is a nonempty string of at most 256 bytes, excluding inline
data. Never follow the URI here. Keep first appearance order among groups
and original order inside a group. Keep smaller imports unchanged.

The hint decides which job a worker takes next. Every asset still passes
through the full importer. Only matching source bytes can share pixels.
Map validation, samplers, fitted origins, revision hashes, inventory and
authored error order use the usual paths. Keep the existing memory budget.
Different directories or URI spellings, embedded maps and long documents
can still miss an opportunity to share. A miss affects cost only.

## Checks

Run `cargo test --release --locked -p store -- --include-ignored`.
The queue test covers different directories, alternate fitted origins,
missing and malformed files, oversized documents and URIs, and inline
images. The campaign test checks complete worlds and inventories, pixel
sharing, individual samplers and first errors with 16 and 137 jobs.

In three alternating pairs of fresh processes on eight logical CPUs,
load the packaged east wing of The Sable Orchard with `store::load`.
Compare the model ID, filename, revision and position count for all 1,251
body and mounted models. Sum the RGBA lengths by backing allocation and
compare with the sum for distinct image contents. Read Linux VmHWM before
the content comparison. All six model lists agreed.

| Import measure | Before | Grouped |
| --- | ---: | ---: |
| Distinct map data | 910 MiB | 910 MiB |
| Retained pixel buffers | 836–861 | 174 |
| Retained pixels | 4,342–4,390 MiB | 910 MiB |
| Median peak resident memory | 5,779 MiB | 2,027 MiB |
| Median import | 16.67 s | 12.32 s |

Other builds were running on this machine. These are local import
observations. They exclude graphics uploads, rendering and simulation.
With the same assembled scene and controls, the new runner reproduced
all 6,785 state hashes of the packaged east route.
