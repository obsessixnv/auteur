# 0023. Static glTF looks and capsule dimensions

**provisional, chosen unattended**

A body can have a local `N.model path/name.gltf` with `path/name.recipe`
beside it. The model takes its transform and colour from the body. Removing
the line restores drawing the collider. The shape remains the basis for
contacts, gaps, snapshots and peer prediction. Local windows resolve the
same files beside the host world. The initial local setup carries the
directory. Each window reads the files once.

Bevy 0.20.1's glTF feature is approved, but its loader and the glTF crate
are absent from the offline registry. Downloading them was ruled out.
`store::model` uses JSON via the existing pinned rmcp re-export. Only a
dependency edge to the already approved package was added. This lets
a headless sync validate an asset before accepting any of its changes.
A replacement at the same path changes the revision, including changes
to the recipe or binary buffer. A fixed model refuses those changes.
The renderer caches by revision, shape and colour.

The supported glTF 2.0 subset is one static mesh, one TRIANGLES primitive,
one buffer (a sibling .bin or embedded base64), optional unsigned indices,
float VEC3 positions and normals. Interleaved attributes work. If nodes are
present, use one root, one mesh, positive optional XYZ scale and bake other
transforms into the geometry. The reader rejects animations, skins, morph
targets, sparse attributes, required extensions and remote buffer paths.
No textures or glTF materials are loaded. Keep the look beside the world
or in a subdirectory. Limit the JSON and buffer each to 16 MiB.

| Check | Bound |
| --- | --- |
| Recipe scale and combined multiplier on each axis | 0.01 to 100 |
| Longest side of the actual scaled vertex bounds | 0.01 to 100 m |
| Absolute position on any axis | At most 100 m |
| Connectivity | All triangles reachable by shared vertex positions, including exact seams, no unused vertices |
| Triangle budget | 20,000 at most, the recipe can lower this |
| Normals | One per vertex, squared length within 0.01 of 1, finite |

These are import bounds. A recipe never sets judge tolerances.
`provider`, `prompt` and an unsigned `seed` describe the origin. The test
provider `fixture` identifies the checked-in Python generator. Import does
not execute a provider. The optional fields are `scale` and `triangles`.

Undo by replacing `store::model::gltf` behind the validated mesh, or
adjust its bounds in `store::model` and keep the import tests. Replace
the local setup header to distribute an asset bundle instead of a directory.

A capsule has a positive radius and a positive length along local Y
excluding both hemispheres, the convention shared by Avian and Bevy.
Undo by migrating the shape reader, writer and rule bindings together.
