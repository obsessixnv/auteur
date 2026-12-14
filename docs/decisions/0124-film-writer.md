# 0124 · Overlap PNG encoding with drawing

Provisional, chosen unattended. Keep picture production, both settling draws, simulation and sound on the original thread. During a campaign capture a single worker can save one picture while the main thread draws the next. Collect its result before submitting the new picture. The writer has a zero-capacity input queue and room for one completion. Closing it joins the worker even if the caller exits early. A successful finish checks the last write before hashes and the movie are published.

Synchronous calls that return a path must still return a readable file. Preserve them for single pictures, live requests and existing API callers. A queue of every picture could use gigabytes in long captures. Dropping pictures, omitting the second draw or changing compression would jeopardize frame identity.

Measure total active wall time across overlapping draw-to-write intervals. Count setup and the final drain. Count each overlapping interval once. Worst time is latency from starting one picture to completing its write. A cold capture and a warm alternating test answer different questions. Neither establishes the live frame rate. Keep the 40 ms budget.

## Overlap the two required readbacks

Provisional, chosen unattended. A settled picture requires two consecutive identical draws after the renderer's pipelines finish loading. Submit each draw and its ordered texture copy before submitting the next draw. Use two readback slots so the second draw cannot overwrite the first copy. Map both and poll the device once. If they differ, continue one draw at a time with the original limit. A single-frame request still uses one draw. Keep the existing comparison and shader checks.

The second slot adds about 1.98 MiB at 960×540, with padded rows at unaligned widths. Polling, mapping and mapped-range errors must propagate. Keep mappings out of the renderer's reusable slots until both have succeeded. On failure discard the batch so an idle or failed mapping is never explicitly unmapped. A later draw may allocate replacement buffers.

Use the renderer suite, repeated odd-width and aligned pictures, and a full campaign film compared byte for byte. Check single-frame captures and error propagation separately. Keep mean time, worst time and end-to-end video time distinct.
