# 0068. Reuse picture storage between draws

**provisional, chosen unattended**

A 1080p picture occupies 8,294,400 bytes. A renderer keeps one
GPU staging buffer at its fixed resolution. Unmap before reusing
it. A caller that has finished with a picture may return its CPU
allocation. Keep at most two, enough to compare a pair of successive
draws. Every byte is written on every draw, including at widths that
need row padding. A caller holding on to an earlier picture owns it
exclusively. Film export still waits for consecutive matching draws.

The [renderer test](../../crates/render/tests/render.rs) moves a ball,
poisons the buffers and checks reuse at 353 × 201. The [Jubilee
test](0067-jubilee.md) also checks the unpadded path. Use the existing
ascending order of stable body IDs to check removals by binary search.

Undo by allocating a fresh staging buffer and byte vector per draw
in `render::Renderer`, dropping the recycling calls and restoring
the linear membership check.
