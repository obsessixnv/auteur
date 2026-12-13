# Ten unseen briefs

Each title opens the author's controls and notes. Times include both cold MCP outcomes on the first playable revision. Ticks show when the submitted recording was checked. The result can appear earlier and persist, as in Glasshouse at tick 1321. [Method and verification](../README.md).

| Game | Seconds | Win tick, score | Loss tick, score | Evidence |
| --- | ---: | ---: | ---: | --- |
| [01 · Mooncrust Bakery](01/NOTES.md) | 291.32 | 930, 1 | 28, 0 | [film](01/win.mp4) · [files](01/game/) · [tape](01/wire.jsonl) · [hashes](01/score.json) |
| [02 · Last Stone](02/NOTES.md) | 287.38 | 514, 59 | 634, -139 | [film](02/win.mp4) · [files](02/game/) · [tape](02/wire.jsonl) · [hashes](02/score.json) |
| [03 · Reef Roll Call](03/NOTES.md) | 168.43 | 351, 3 | 441, 1 | [film](03/win.mp4) · [files](03/game/) · [tape](03/wire.jsonl) · [hashes](03/score.json) |
| [04 · Luna Duo](04/NOTES.md) | 377.86 | 515, 3 | 287, 0 | [film](04/win.mp4) · [files](04/game/) · [tape](04/wire.jsonl) · [hashes](04/score.json) |
| [05 · Pearl Run](05/NOTES.md) | 230.62 | 932, 9 | 1080, 0 | [film](05/win.mp4) · [files](05/game/) · [tape](05/wire.jsonl) · [hashes](05/score.json) |
| [06 · Clover Run](06/NOTES.md) | 340.90 | 624, 335 | 552, 0 | [film](06/win.mp4) · [files](06/game/) · [tape](06/wire.jsonl) · [hashes](06/score.json) |
| [07 · Glasshouse](07/NOTES.md) | 356.27 | 1361, 2 | 595, 0 | [film](07/win.mp4) · [files](07/game/) · [tape](07/wire.jsonl) · [hashes](07/score.json) |
| [08 · Hedge Bets](08/NOTES.md) | 245.84 | 438, 3 | 421, 1 | [film](08/win.mp4) · [files](08/game/) · [tape](08/wire.jsonl) · [hashes](08/score.json) |
| [09 · Reedlight](09/NOTES.md) | 426.60 | 360, 3 | 291, 2 | [film](09/win.mp4) · [files](09/game/) · [tape](09/wire.jsonl) · [hashes](09/score.json) |
| [10 · Last Chime](10/NOTES.md) | 257.35 | 326, 16 | 1235, 0 | [film](10/win.mp4) · [files](10/game/) · [tape](10/wire.jsonl) · [hashes](10/score.json) |

## 01. Mooncrust Bakery

> Sneak a mouse through a moonlit bakery, steal the cheese and get back to the hole without crossing the sweeping beams of two watch lamps.

Time the way out and back around the bread racks. The winning mouse picked up the wedge on tick 447. Checking its body against the two rotated beams at every tick gave minimum gaps of 44.43 and 45.13 cm. Removing the trip home denied the win. An immediate start lost to lamp one and removing the wait at the stars lost to lamp two.

**Authoring notes**

The first launcher invocation had no world file and exited with an error. The first complete route reached the second lamp early. The author added a pause and moved the frames away from the lamps. Single-frame startup went over budget. The independent 961-frame export averaged 15.5 ms per picture.

[![Mooncrust Bakery in play](01/view.png)](01/win.mp4)

## 02. Last Stone

> Make a curling game where the player aims and sets the power for three sliding stones to leave one closer to the centre than a rival stone after they all settle.

W and S adjust aim, A and D set power, C changes curl and Space throws. The last impact pushed the blue stone back. Measured from the four bodies, gold finished 53.68 cm from centre and blue 113.14 cm. The loss finished at 204.82 and 66.19 cm. There was no result before the third throw or during its slide.

**Authoring notes**

The author wrote a planar disc solver with two steps per tick, including rebounds and contact between stones. Three throws use original meshes, recipes and sounds. Short startup previews exceeded 40 ms. The guide covered the required interfaces. The first reported results on ticks 513 and 633 were captured by two-frame film replies ending one tick later.

[![Last Stone in play](02/view.png)](02/win.mp4)

## 03. Reef Roll Call

> Create a word game where the player types a solution for each of three scrambled animal names in a text field before using up five guesses.

Click to focus the field, solve the scrambled animal names in any order and open all three tanks in five guesses. Five copies of the same correct animal lost with one point. A different sequence with a typo corrected by Backspace won on the fifth guess.

**Authoring notes**

The author changed the field name to clear an answer and added a prompt to focus again. The guide lacked an example of clearing and refocusing. One-frame previews exceeded the film budget at startup. The independent scorer also needed to distinguish Enter and Backspace from Unicode characters.

[![Reef Roll Call in play](03/view.png)](03/win.mp4)

## 04. Luna Duo

> Build a two-player trapeze act where one player releases a swinging acrobat and the other moves the catcher to complete three catches before the second fall.

Space times each release. The other player slides the catcher with the arrows. Three catches without a miss won. Two misses lost. Separate windows and a replay matched both results and every held action. Combining the controls worked at one keyboard. The host could not take the guest’s role in network play.

**Authoring notes**

The author animated static pieces and interpolated the bar crossing between ticks. A backwards release could send the flyer out of view. Bouncing off the curtains kept it visible. No guide gap blocked the game. A 120-frame preview averaged 22.8 ms per picture.

[![Luna Duo in play](04/view.png)](04/win.mp4)

## 05. Pearl Run

> Make a push-your-luck diving game where the player chooses how far to descend for pearls and must bring enough treasure back to the boat before the air runs out.

Each pearl slows the ascent. Both routes collect nine at the bottom. The direct return brings all nine aboard with 148 ticks of air left. A detour collects 14 and loses. Denying the ascent lost with nine pearls and coming straight home without reaching the quota gave no win.

**Authoring notes**

A panel shadow crossed the HOME estimate. The author moved the air meter closer to its backing and noted that signs need sizing at their visible depth. Single-frame warmup exceeded budget. The 963-picture film averaged 16.1 ms per picture.

[![Pearl Run in play](05/view.png)](05/win.mp4)

## 06. Clover Run

> Guide a sheepdog around a meadow to herd three wandering sheep into a pen before sunset without letting any escape through a broken fence.

Use the collie, a bark and a slower approach to steer the flock. In 89 idle ticks the sheep wandered 0.62, 0.20 and 0.36 metres. On the winning route all three crossed the gateway into separate stalls with 35 seconds left. The loss put a sheep beyond the broken fence. Guarding the gap without rounding up the flock lost at sunset.

**Authoring notes**

A flag obscured the GAP sign until the author moved the sign. The author also pointed out that MCP alone cannot test a physical keyboard. The extra check reconstructed the sets of keys and replayed the actions in windows. Short previews went over budget at startup. All 655 pictures in the independent film were distinct.

[![Clover Run in play](06/view.png)](06/win.mp4)

## 07. Glasshouse

> Build a glassblowing game where the player alternates heating, blowing and cooling to make two different requested vase shapes before cracking a second piece.

Heat a blank and blow the neck and belly separately. The visible parts of the cooled Pear measured two and six marks. The Tulip used six and three. Removing the heat, both blowing controls or the cooling stage denied both orders. The first crack left the game playable and the second ended it.

**Authoring notes**

The author moved the pipe and reduced gaps between layers to keep shadows off the gauges. A 54-frame preview averaged 44.8 ms and 120 frames averaged 25.4 ms. They requested an example of a mesh with an embedded buffer.

[![Glasshouse in play](07/view.png)](07/win.mp4)

## 08. Hedge Bets

> Make a two-player territory game where neighbours secretly bid from a limited supply of seeds for garden plots and the first player must end with the larger connected patch.

Two neighbours bid up to three seeds each on nine plots. A linked pair beat a disconnected diagonal of three, even after swapping both gardens. An all-wild tie denied player one. Bids of one and three produced byte-identical pictures on all 25 frames before the other bid, then assigned the plot to different owners. The two local windows agreed on both games.

**Authoring notes**

The author moved the tie caption and adjusted the key masks to keep text readable under shadows. A sealed bid is hidden in the play view. Operator status, world state and input logs expose it. Players on one keyboard can also see each other’s hands.

[![Hedge Bets in play](08/view.png)](08/win.mp4)

## 09. Reedlight

> Create a wildlife photography game in which the player clicks on three different moving birds when they emerge from behind the reeds, with only five exposures to fill the album.

Photograph three different birds. At tick 119 the reed blocked the goldfinch at (419, 194). A shot five pixels to the right caught the bird. Five exposures of one cardinal lost. Two open-sky misses followed by three different birds won on the last exposure.

**Authoring notes**

The author drew the bank and checked the pointer against the same outline. They wanted an example of occlusion by an irregular silhouette. Narrower sky layers reduced unwanted shadows. A 90-frame preview averaged 29 ms.

[![Reedlight in play](09/view.png)](09/win.mp4)

## 10. Last Chime

> Make a balance puzzle where the player arranges unequal weights along a rocking beam to keep it level for two seconds before the bell rings.

Slide unequal weights along a rocking beam. I recovered all four slots from the visible weights and measured the angle of the beam. The opposing moments balanced for the final 120 ticks with at most 0.003799 radians of tilt. Moving a weight after 119 ticks broke the hold. A 16 to 13 near miss lost on time.

**Authoring notes**

The author corrected a duplicate ID, a repeating cue and overlapping controls on the reporting frame. They wanted an example that reads button bounds before choosing which controls to draw. The 20-second timer starts on the first move.

[![Last Chime in play](10/view.png)](10/win.mp4)
