# 0183. Share identical colour sheets across editor meshes

Provisional, chosen unattended.

A character assembled from many moving pieces can have one colour image for every piece combined. An offline preview of 36 distinct models sharing a single 2048 × 2048 sheet exceeded the editor's 128 MiB exchange limit. Four of those models alone cost 69,305,516 bytes. Separate body colours, positions, collision choices and UVs are essential. Repeating the sheet is unnecessary.

## Exchange

The [geometry writer](../../crates/cli/src/geometry.rs) compares decoded width, height and all RGBA bytes, including alpha. The first mesh in stable export order owns the pixels. When a later mesh uses them, the file starts with `AUT3D003` and includes the mount count even if zero. The mesh header uses width zero and a positive height field to refer to the earlier owner by its one-based mesh number. The payload retains all vertices, normals, texture coordinates and indices. A pair of zeroes still means untextured. With no references the writer emits the same version 1 or 2 stream as before.

The [reader](../../authoring/geometry.py) rejects missing, future, self-referential, untextured and indirect owners. This includes reads in which the caller only wants the colliders. An offline page embeds the first owner's bytes and the reference numbers. [WebGL](../../authoring/viewport.js) reuses the owner's texture and mipmaps. Models and mounts remain separately editable. The exchange and its 128 MiB upper bound apply to a local editor export. A previously exported page still contains its own reader.

## Checks

```sh
cargo test --release --locked -p cli --bin eng geometry::tests
python3 -B -m unittest authoring.test_project.Workflow.test_shared_editor_images \
  authoring.test_project.Workflow.test_editor_geometry \
  authoring.test_project.Workflow.test_mounted_preview_and_replay \
  authoring.test_project.Workflow.test_span_preview_dependencies_and_measured_length
```

Compare duplicate and unequal images, including one changed alpha byte and swapped dimensions. Require exactly one inline payload for each equivalence class, stable owner numbers, unchanged per-body tint and rejection of malformed references. Keep old projects readable with and without art.

| Scene | Models | Colour uploads | Previous raw bytes | Shared raw bytes |
| --- | ---: | ---: | ---: | ---: |
| North Reach | 37 | 9 | 107,459,392 | 37,577,536 |
| Saltline | 95 | 8 | 146,905,100 estimated | 22,331,404 |
| Cantor, isolated | 36 | 1 | exceeded limit | 23,417,336 |

The Saltline estimate sums the headers and payloads of its models measured in batches. For North Reach and Saltline, compare every geometry and colour digest against the original batch exports. All 132 matched. North Reach also matched the original full body and mount bytes after the header. Its static page shrank from 46,069,704 to 15,503,742 bytes.

In headless Chrome with the page offline and WebGL 2 on SwiftShader, count uploads larger than 1 × 1. North Reach went from 37 to 9, with identical RGBA buffers in model and collider modes, on picture 900 and after seeking to 908. The old Saltline export failed to fit. The new one uploaded eight images, drew the 30 spans at frame 3117 and reproduced the original view after seeking to 3125 and back. Picking, dragging a selected object and undoing the edit restored the coordinates in both static scenes.
