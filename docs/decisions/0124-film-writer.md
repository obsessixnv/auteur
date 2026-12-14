# 0124 · Overlap PNG encoding with drawing

Provisional, chosen unattended. Keep picture production, both settling draws, simulation and sound on the original thread. During a campaign capture a single worker can save one picture while the main thread draws the next. Collect its result before submitting the new picture. The writer has a zero-capacity input queue and room for one completion. Closing it joins the worker even if the caller exits early. A successful finish checks the last write before hashes and the movie are published.

Synchronous calls that return a path must still return a readable file. Preserve them for single pictures, live requests and existing API callers. A queue of every picture could use gigabytes in long captures. Dropping pictures, omitting the second draw or changing compression would jeopardize frame identity.

Measure total active wall time across overlapping draw-to-write intervals. Count setup and the final drain. Count each overlapping interval once. Worst time is latency from starting one picture to completing its write. A cold capture and a warm alternating test answer different questions. Neither establishes the live frame rate. Keep the 40 ms budget.
