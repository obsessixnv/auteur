# 0134 · Firefly Junction

Provisional, chosen unattended. Build [a two-player tabletop game](../../starters/signal/README.md) from the public empty template. Use the same CLI and extension API that a game author gets. Keep models, recordings, keyboard bindings, the route and chimes in the project. Build the toys procedurally from local source. No media service or inference is involved.

## How the two roles depend on each other

One player sets the next destination. A bounded motor turns the pointer and the resulting angle and speed determine when the branch is available. The driver releases the throttle early enough to coast onto a striped pad. A wrong turn can be reversed at the fork. An overshoot can be corrected before transferring the light. Check the actual position and velocity at delivery.

This is a guided miniature. A route coordinate determines the target on a pair of curved loops. Impulses carry the carriage to the next position and a rotation aligns the model. The painted rails have no contact model. The mast and pointer must clear the toy. Require zero unexpected carriage contacts, clipped or overlapping buttons and controls over the carriage or pointer centers.

## What to preserve

Keep the successful delivery, the wrong delivery, both single-player attempts, the late operator, a restart and recoveries in the generated game. The recorded visitor gives an additional example of a player finding both recovery moves in one game. The session allowed pausing and discrete holds. Test the real-time braking window with people before judging difficulty. The short game has no authored checkpoint.

## Forecast the driver's release

Provisional. A short prompt can appear and disappear between two observations. At full speed on a settled route, subtract coasting distance from the remaining journey, including the part of the return loop before the fork. Round to the nearest physics tick before displaying seconds. Show the release command as soon as the predicted stop enters the stripes. Preserve the reversal, wrong route and delivery prompts. If a repeat visit requires resetting the switch to its previous side, say so explicitly.
