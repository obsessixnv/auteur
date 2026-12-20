# 0307 · Check the easy joints first

20 December 2026. A glazed wall, its tracery and a projecting roof may
share a large bounding box. Ruling out direct contact between the wall
and roof can consume the whole [attachment budget](0303-architecture-attachments.md)
even when a small bracket demonstrably joins them.

## Decision

Keep the sweep, overlap ordering and exact triangle predicate. Give each
candidate pair up to 256 bounding tree comparisons on its first visit.
Save unvisited branches of the search in order. A positive contact joins
two components immediately. After all pairs have had a turn, resume each
unfinished search whose two sources are still disconnected. Skip a pair
only if a path of confirmed contacts already joins them.

Retain the two million comparison ceiling across the entire check.
Every sweep and tree comparison still counts. This procedure can spend
time starting an expensive search which a later connection makes
redundant. It bounds the first visit and never charges a second time for
work already done. Passing still means that all selected sources form
one component at the authored pose.

## Evidence

In the detailed entrance at Castle Ilex the revised check connected
2,478 sources covering 271,612 triangles in 1,261,602 comparisons at
0.15 mm tolerance. The deeper ornament had exceeded the existing ceiling
in depth-first order. The check for moving parts remains separate.

The [tests](../../authoring/architecture/test_attachments.py) distinguish
a late contact from a missing brace, verify that a detached third part
still fails and force 256 distinct leaf pairs through a resumed search.
The same example reaches the exact ceiling and fails with one fewer
comparison available.
