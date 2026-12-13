# What the first ten authors had to work out

The original [notes and recordings](first/README.md) remain unchanged.
Across the 103 launches all processes exited normally and the tapes
contain no MCP errors. A successful response could still hide a problem.
These observations came from the authors' notes, previews and play runs.

| Author | What went wrong or needed an experiment | Change before the fresh run |
| --- | --- | --- |
| [01](first/01/NOTES.md) | The last gust pulled the lantern below a pickup. The count stayed at 208 after collection. Static placement was unclear. | Explain bracketing a crossing with single steps and earlier presses. Use the live count. Explain static placement. |
| [02](first/02/NOTES.md) | Text on a raised panel sank into the surface. Moving static trains and switches needed verification. | Give camera-plane clearance and an overlap check for rotated rectangles. Show absolute static rotation. |
| [03](first/03/NOTES.md) | Static artwork moved, but the author needed to test it and check the hull separately. | Explain the collider, the unswept move and how to check the hull against a pier. |
| [04](first/04/NOTES.md) | A button cut off the footer. | Give the exact caption limit. Report clipping through both interfaces. |
| [05](first/05/NOTES.md) | The guide gave no way to light a stone or change its colour. | State the material limits. Describe a prepared bright piece and contrasting surround that move together. |
| [06](first/06/NOTES.md) | The solver had already slowed the lander by the time the rule saw contact. | Record the previous approach speed in a declared value. Explain the sampling limitation. |
| [07](first/07/NOTES.md) | A recovery instruction was truncated. | Give both character advances, a worked example and a status warning. |
| [08](first/08/NOTES.md) | The footer was covered and a thin selection border barely showed. | Give bounds after number substitution and a clearance calculation. Check at game size with a solid highlight. |
| [09](first/09/NOTES.md) | The author had to test whether artwork could hide text and move aside. | Explain depth occlusion and absolute transforms for static pieces. |
| [10](first/10/NOTES.md) | The ball stopped just short. The banner clipped. It was unclear whether another round could replace a result. | Explain changes to press and release times, caption limits and the last report in rule order. Test replacing a loss with a new round. |

Several authors mentioned warmup in one-frame films. The original guide
already explained the 40 ms budget. The revision adds a precise example
for stepping to the frame immediately before a requested picture. Preview
time includes PNG output. It does not measure interactive frame rate.

[Guide](../../game-author.md) · [Decision and tests](../../decisions/0062-live-captions.md)

## Following up on the repeat

The retry had a fixed guide. Additional examples came after all ten
invitations to keep the conditions the same.

* In [Pine Junction](repeat/02/NOTES.md) a caption based on
  `w.outcome` trails the deciding move by one tick. Build that frame
  using the result the rule just calculated. The next frame can use
  the stored outcome.
* In [Six Sunsets](repeat/04/view.png), the three light panels
  (bodies 1097, 1115 and 1133) should line up with the three buttons.
  In [the world](repeat/04/game/game.world) the vertical field of view
  is 21.239311° and the camera looks down the negative Z axis. Dividing
  180 by the tangent of half the angle gives 959.99998 pixels. Projecting
  the three centres gives (120, 237), (320, 237) and (520, 237). Reading
  RGB (36, 105, 118) across row 280 of the actual 640 × 360 picture gave
  runs of 188 pixels starting at 26, 226 and 426. Their centres match.
* Both [the orchard](repeat/04/NOTES.md) and
  [Star Choir](repeat/05/NOTES.md) needed more than clearance along
  the camera ray. The ink is unlit. Its backing can still receive a
  shadow. The left panel below has a box 0.7 m in front and 2 m above.
  The shadow is one metre to the left of the box and falls across the
  middle of the sign. On the right the panel and letters are in front
  of the box. [Source world](clearance.world) and
  [lighting direction](../../../crates/render/src/style.rs).

![A shadow crosses the left sign, with a clear backing on the right](clearance.png)

From this directory, render both examples in a single frame with
`../../../target/debug/eng film clearance.world --out ../../../target/clearance --ticks 1 --size 640x360`.

[The elbow puzzle](repeat/08/NOTES.md) raised the same projection
question. Its outlet also needed to stay visible as the water rose.
The guide now states when a recorded pointer click must be released.
[The sorting game](repeat/09/NOTES.md) exposed the same one-tick
difference between a report and reading it back. A moving parcel
still passes briefly in front of the middle of the instruction in
[the submitted game](repeat/09/view.png). The rule freezes the first
box until the player acts. Check visibility during motion too.

The original 87 launches include two preview errors in
[Chimney Dash](repeat/07/wire.jsonl). [0063](../../decisions/0063-draw-order.md)
fixes the ordering of overlapping faces. [Run both requests again](previews.py)
to see the result. The failed compile in [Tide Tilt](repeat/10/wire.jsonl)
came from assigning to a read-only vector field after a successful
first pair. The guide now shows how to use a new coordinate instead.
The author corrected the code before submission. All of these
original difficulties remain in the tapes.
