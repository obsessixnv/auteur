# 0032. Five-second highlights

**provisional, chosen unattended**

Scan the input recording with the original world and rules. Count a pair
of bodies once on the tick the contact begins. If the pair separates
and meets again, count a new event. For motion, use the fastest centre
displacement in each tick, expressed as mm/s. This includes rule-driven
movement. For a newly added body, use its linear velocity until a previous
position exists. Turning in place contributes no centre displacement.

Slide a 300-tick window one tick at a time. Divide each window's contact
count by the best count anywhere and its sum of speeds by the best sum.
A quantity that stays zero contributes zero. Give the two terms equal
weight, using integer cross products to compare totals without floating
point ties. Take the earliest window on a tie. A log shorter than five
seconds gets a length error. An input log without a duration needs
`--ticks` because its last action can be well before the end of play.

Replay from tick zero with the same input and loaded rules, checking
the hash at each tick. Use the normal film renderer, including moving
views, labels and control state. Save the original tick numbers, exactly
300 pictures, the selection and optional hashes. The analysis holds
scalar samples and hashes plus two frames of bodies. It stores no images
of the discarded time. Sound events are listed for the excerpt only.

Undo the selection policy by replacing `best` in
`crates/cli/src/highlight.rs`. Existing recordings and films stay usable.
