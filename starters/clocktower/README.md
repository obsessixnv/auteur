# Two Bells Home · Clocktower

Carry a station clock through the depot and onto the lift. The case is wider than in [Counterstep](../switchyard/README.md#counterstep). The clock swings on its own hinge. You can hear it move and see it pull against the handles. Try delivering it without hitting the post.

## Play

After the [local build](../../BUILD.md), run these commands from the repository root in order. Skip any step whose output already exists and is unchanged. Each generation step creates a separate project.

```sh
./auteur new projects/two-bells-home --template bells
python3 -B starters/relay/make.py projects/two-bells-home projects/relay
python3 -B starters/switchyard/make.py projects/relay projects/switchyard
python3 -B starters/switchyard/counterstep.py projects/switchyard projects/counterstep
python3 -B starters/clocktower/make.py projects/counterstep projects/clocktower
cd projects/clocktower
./game play --fresh
```

- Tap **Space** to skip the film. In the yard, choose **B** for solo and tap **Space** to walk to the lift automatically.
- Hold **E** to lift, then add **W**. Keep walking. Add **A** until the left counter reaches zero. After you clear the post, add **D** when prompted to return to the center. Stop at zero and release the grips. **R** retries the lift.
- In duo, Red holds **Enter** and mirrors Amber's directions with the arrow keys. If Amber slips, Red can tap **Down** to step back. Amber must grab again in time. Keep steering together. Some keyboards cannot register six keys together.
- At the tower, follow the prompts with **E**, **Enter** or both, even in solo.

## Rehearse a rescue

From the project directory, watch the late turn and take over from Red ten seconds into the lift. Hold Enter and Up, then tap Down during the warning. Keep holding Enter and Up through the recovery, add Left with Amber, then follow the return cue.

```sh
./game demo --case near-counter
./game takeover --case near-counter --player 2 --at 600 --record ../red.log
```

## Audit the replacement

Run `python3 -B starters/clocktower/check.py projects/clocktower --jobs 3` from the repository root. It tests every route, the camera, physical retreat and contact, two attempts in a single recording and the position and cadence of the sounds. Investigate individual results from the generated project.

```sh
./game visits --case solo --stage freight --body 4 --contact 8181 --values dropped,bump
./game tool bypass.retry
./game tool bypass.arrival
./game sightline --case swerve --at 200 --radius 120 --body 8200
./game emitters --case swerve --body 8200 --sounds tick,tock --tolerance-mm 1
./game checkpoint base --case duo --at 1498
```

The last command deliberately reports incompatibility. An old Counterstep save cannot be loaded directly into Clocktower. The command separately tests reaching the lift again on the same recorded inputs, saving in the new revision and resuming. It leaves player saves alone.

## Act out the opening wave

Try this from the checkout root with a fresh Lantern Run project. Preserve the existing wave in the saved base. The rehearsal contains an editable game and the measured targets in arm.json.

```sh
demo=docs/milestones/arm-capture
python3 -B starters/clocktower/act.py projects/night-run "$demo/tracked.json" projects/rehearsal \
  --size 720x960 --facing right
./auteur review projects/rehearsal/game base ../wave-review --case lantern --at 430 --radius 95 --size 960x540
./auteur check projects/rehearsal/game --case lantern
```

Open the review at picture 401. Compare the elbow after the first lift, then look for the second greeting about a second later. [Make a marker video](../../docs/milestones/arm-capture/README.md), [check the actual arm](../../docs/milestones/arm-capture/measurements.md) or [fit your own clip](../../docs/decisions/0137-arm-capture.md). The example uses a side view of a synthetic figure and assumes the trunk stays upright.

## Record a two-minute performance

After creating Counterstep, use a new project for the longer recording. This take lets the opening finish. It changes the grip release on two additional attempts before using the existing recovery and duet.

```sh
python3 -B starters/clocktower/make.py projects/counterstep projects/long-clock --performance
./auteur check projects/long-clock --case performance
./auteur film projects/long-clock ../clock-film --case performance --size 960x540
```

The check requires delivery at 6,423 and a win at 6,950. Picture zero through 7,199 inclusive give 120 seconds at 60 Hz. Keep about 4 GiB free for the PNG sequence, sound and optional FFmpeg movie at this size. The recording measures one scripted route through the campaign. It does not establish how long a new player will take.

## Follow a new player's route

Use `--hints` to show the keys for the next turn, the time until a direction change, the remaining keys of a chord and confirmation after a hit. It also adds five recordings. You can combine this option with `--performance`. Start in the repository root with the Counterstep project from above.

```sh
python3 -B starters/clocktower/make.py projects/counterstep projects/clocktower-live --hints --performance
python3 -B starters/clocktower/check.py projects/clocktower-live --jobs 3
cd projects/clocktower-live
./game play --fresh
```

In the yard, follow the suggested turn duration, let go and check the next cue. The walker finishes the step already in motion. Aim between the flags, then face the box and release the keys. Space starts an automatic walk. R cancels it. During delivery, keep both grips down. When the crew reaches the dock off-center, let go of forward and finish moving sideways. Stop walking before releasing the grips. At the tower, **WAIT** names the next key. Tap each indicated key once on **GO**. If **TOO EARLY** appears, wait for the next bar. **HIT** means the game heard you. A second press can invalidate that bar. Each missed bar costs one point. The running total remains visible through the next call.

Watch `./game demo --case manual` for one keyboard player's run from the station to the lift. The flags register at picture 1,134 and the lift scene opens at 1,600. This take stops there.

A keyboard player following an earlier prompt kept both grips and still dropped the clock. Compare the original `visitor` recording with `dock`, which adds six input lines. Neither player releases a grip before the dock. The modified take stops during the tower sequence. A separate player reached the ending in `newcomer`.

```sh
./game trace --case visitor --event input --start 2490 --end 3090
./game screens --case visitor 2490,2491,2715,2803,2931,2932 --out ../clock-pictures
./game review-takes visitor dock ../compare-dock --at 2830 --radius 162
./game demo --case newcomer
```

Open ../compare-dock/index.html. The first changed input is at 2,730. The next forward step is booked at 2,759 on the left. Look at the first state, picture and audio differences. Follow the corrected take to the delivery at 3,146 with `./game visits --case dock --stage freight --values dropped,bump`.

To test another player's response at this decision, connect a separate client to `./game player-mcp ../recover --case visitor --at 2490 --ticks 4800 --keyboard`. Give the player the objective and have them call `observe` first. The [participant guide](../../authoring/AGENT.md#test-a-decision-halfway-through-a-game) also covers taking one role while a recorded partner plays the other.

## Explain a missing point

The `handover` route records the player who took over at picture 2,490. The game scored 158 out of 160. To locate both deductions, run the following in a project generated with `--hints`.

```sh
./game check --case handover
./game trace --case handover --event value:errors --values played,errors
./game screens --case handover 2490,3223,3240,3313,3331,3888 --out ../score-review
```

The tower judges the first unanswered call at 3,223. A press on the next attempt lands two ticks early. The second deduction occurs at 3,313. Look at `observation` on these pictures. Both judgments fell between requests. The original player saw neither judgment, but could see the early press. The revised display keeps both deductions visible.

The recordings include the original request times and image hashes. The updated prompts change simulation hashes, so expect `playtest.same_states` to be false. At a shown picture, `same_png` compares the current render with the exact picture originally returned to the player. The [case requirement](../../docs/extension-tools.md#make-a-tool-part-of-a-recordings-verdict) checks six calls, two misses and zero clipped captions. It cannot judge how understandable the text is.

## Take the counterweight gallery

Generate a separate game with `--gallery`. This includes the approach and ringing hints. The flag also works alongside `--performance`. Older projects and the direct route remain available.

```sh
python3 -B starters/clocktower/make.py projects/counterstep projects/clocktower-gallery --gallery
python3 -B starters/clocktower/check_gallery.py projects/clocktower-gallery --jobs 1
cd projects/clocktower-gallery
./game play --fresh
```

At the rack in duo mode, tap **G** before lifting. The invitation changes to **HOIST ON**. Another tap cancels the detour. The choice lasts for this delivery attempt and clears on a switch to solo. Carry the case to the dock as usual.

In the gallery, guide Amber and Red separately onto switches **1** and **2**. Each lower caption suggests one key and an approximate duration. Amber turns in place with **A/D** and walks with **W/S**. Red turns with **Left/Right** and walks with **Up/Down**. Try the suggested turn, release the key, then walk. You can move one person at a time. Stop on the plate and wait for both feet to land. Hold **E** on 1 and **Enter** on 2 until the tower appears. **R** restarts the gallery.

The four boots must touch their assigned plates with both workers upright and nearly still. Holding the grips powers a hinge motor under the 20 kg load. The first rise earns a checkpoint. To latch, the case must stay high and nearly still for 20 consecutive ticks with both grips down. Letting go early lets it fall. Regrip to recover. The delivery still earns 100 points and the six tower calls can bring the total to 160.

### Inspect the ten gallery recordings

```sh
./game demo --case hoist
./game tool bypass.hoist --case hoist-retry
./game demo --case hoist-cues
./game layout --case hoist-cues --at 90
./game motion --case hoist-slip --body 4 --start 780 --end 1320
./game tool bypass.idle --case hoist-wrong
```

- `hoist` enters at 3,044, earns the checkpoint at 3,882 and reaches the tower at 3,998. `hoist-retry` repeats the gallery once. `hoist-cancel` takes the direct route after two G taps.
- `hoist-plates` steers the two workers on different schedules. `hoist-cues` follows the prompted turns and walks. `hoist-late` delays Red's grip by 130 ticks. `hoist-slip` releases Red after the checkpoint and recovers without earning a second checkpoint.
- `hoist-alone`, `hoist-straight` and `hoist-wrong` leave at least one plate unstaffed. The motor stays idle. The seven gallery-only takes report `unfinished` because they omit the tower. Inspect `latched` and the required checks for their results.

The focused check also runs the original two victories and the visitor's failed lift. It measures the fall and recovery of the actual case, compares the four displayed steering suggestions to the recorded keys and checks that controls leave the case center visible. The full `check.py` runs the same checks when this branch is present.

## Cut a trailer

The [eight-shot edit](trailer.json) uses the campaign and a separate release of the counterweight. The sixth shot shows a slip. The seventh returns to the successful route. The final score belongs to that successful recording. From the repository root, use a project generated with `--gallery`.

```sh
./auteur reel projects/clocktower-gallery starters/clocktower/trailer.json ../tower-cut --dry-run
./auteur reel projects/clocktower-gallery starters/clocktower/trailer.json ../tower-cut --size 1280x720
```

Open `../tower-cut/index.html`. Jump to shot six and pause at the slipping lever. Copy the trace command and run it inside the editable project. Change the shot ranges or order and export to a new folder. The original cut contains 1,710 pictures and lasts 28.5 seconds.

## Ride The Night Service

After the [local build](../../BUILD.md), create the whole game from the repository root with `./auteur new projects/night-service --template night-service`. In that folder, run `./game demo --case hoist` to watch or `./game play --fresh` to play. See [the complete controls](NIGHT.md).

To work on each source game separately, use the following steps instead. Generate [Night Crossing](../crossing/README.md) in a separate folder. Give Clocktower that project and the Counterstep project from the first section. This version includes hints and the gallery.

```sh
python3 -B starters/crossing/make.py projects/night-crossing-lantern
python3 -B starters/clocktower/make.py projects/counterstep projects/night-service --night-service projects/night-crossing-lantern --performance
python3 -B starters/clocktower/check.py projects/night-service --jobs 2
cd projects/night-service
./game play --fresh
```

Tap **G** in duo mode before lifting. If you retry the delivery, choose the route again. Follow the [gallery controls](#take-the-counterweight-gallery) and keep both grips down until you board the tram.

- Amber holds **W** to drive. When prompted, switch to **S** and keep braking until the car stops.
- Red leans against the five gusts with **Left** and **Right**. Amber can use **A** and **D** if Red releases the arrows. The car can keep swinging after you change direction.
- **R** retries the ride. Miss the platform or lose all three lamps and the trip ends early.
- At the tower, tap **E**, **Enter** or both once per **GO**. Each lamp adds 100 to the delivery and calls. The long route can earn 460. The direct route still earns up to 160.

From the game folder, take control of both riders at the station or inspect why two deliveries score differently. Choose a new recording filename for each takeover.

```sh
./game takeover --case hoist --at 4000 --player all --record ../tram.log
./game visits --case hoist --values damage,lamps,played
./game visits --case pass-miss --values damage,lamps,played
./game trace --case pass-miss --event value:damage --values damage,tilt
./game tool balance.saved
./game tool balance.perfect
```

The `hoist` recording delivers all three lamps. The first unopposed gust in `pass-miss` costs one lamp. Compare the lamp counts at the station checkpoint (6,528) and after entering the tower (6,618). In `pass-still` all three fall, and in `pass-late` the car passes the platform. Neither reaches the bells.

### Change one lean

In the Night Service project, test what would happen if Red leaned the other way during the first gust. Keep Amber's steering, both players' later actions and the exact timing of the lean.

```sh
./game substitute 2:left 2:right --case hoist --at 4540 --out ../other-way
cd ../other-way
./game review-takes hoist instead-4523 ../wind --at 4575 --radius 100
```

Open `../wind/index.html`. The original hold starts on input 4,523 and lasts 124 ticks. The weight changes on picture 4,524. A different sound plays at 4,575. Red loses a lamp and the car berths eight ticks earlier. The same bell inputs still win. The score falls from 460 to 360, so the alternate fails the original score and timing checks. Run `./game check --case instead-4523` to see which expectations it missed. To try the keys yourself, use `./game takeover --case hoist --at 4450 --player 2 --capture ../my-visit`.

### Add the optional Lantern Run

Generate a separate version with a seventh stage. Keep old saves with their original game. Starting at the tram stop, hold **G** for the lantern route or let the players continue directly to the bells.

```sh
./auteur new projects/night-run --template lantern-run
python3 -B starters/clocktower/check_lantern.py projects/night-run --jobs 2
python3 -B starters/clocktower/check_lamps.py projects/night-run
./auteur demo projects/night-run --case lantern-snag
```

Use the [shared-keyboard guide](PLAYER.md) to play the full trip alone or with a partner. Stay in DUO for the long route. The guide includes a carry path that uses at most four keys at once. To include it in a standalone release, run the following command from the engine checkout.

```sh
./auteur release projects/night-run ../night-run-release --jobs 4 --guide starters/clocktower/PLAYER.md
```

[Carry a lamp through six gates](LANTERN.md) on three trips. One player drives and the other adjusts height. A snag stops the trolley until they line up. Deliveries one and two leave checkpoints. The third adds one lamp to the tower, for a possible 560 points.

For a quick rehearsal, open the winch directly with `./auteur play projects/night-run --stage lantern`. Append `--capture ../winch-visit` to turn your attempt into a test. It starts with three lamps and keeps campaign saves untouched. Use takeover from the tram to keep a particular approach or lamp loss.

## Reproduce the off-center drop

In a new gallery or Night Service build, try the first approach from a keyboard playtest. Both workers held the grips. They arrived at the dock three steps too far left and caught their arms on the stands. The revised cue asks them to walk sideways first, then diagonally.

```sh
./game demo --case off-center
./game layout --case off-center --at 3421
./game sweep 1:forward,2:forward --case off-center --start 3421 --end 3421 --duration 115 --value 0 --then-duration 135 --then-value 1 --goal posted --out ../sidesteps
```

This changes both forward controls together. Every other action stays recorded, including the grips and rightward turn. The original drops at 3,693. The new take enters the gallery at 4,010. The trial reports a goal match and a failed original expectation because the original case expressly requires a drop.

Keep the result as a new recording and watch the same game with different inputs. The first command uses the original project and engine. It creates a separate project with both approaches.

```sh
./game import-trial ../sidesteps ../rescue --case right-first --at 3421
cd ../rescue
./game demo --case right-first
./game review-takes off-center right-first ../dock-review --at 3700 --radius 300 --size 960x540
```

Open `../dock-review/index.html`. Jump to the input change, then step forward to picture 3,448 to see the first changed movement.

## Cut a Night Service trailer

From the repository root, render the [five-shot edit](night-trailer.json) using a Night Service project. It follows a single `hoist` recording through the opening, the carry, the counterweight, a gust and the final climb. All six calls and the two replies from the summit play in sequence.

```sh
./auteur reel projects/night-service starters/clocktower/night-trailer.json ../night-cut --size 1280x720 --dry-run
./auteur reel projects/night-service starters/clocktower/night-trailer.json ../night-cut --size 1280x720
```

Open `../night-cut/index.html`. Jump to the gust in shot four and copy the command to trace that picture in the project. The full edit is 2,100 pictures at 60 Hz. The uncut recording includes the yard approach and the entire crossing.

### Follow a Lantern Run performance

The [six-shot edit](lantern-trailer.json) follows one `lantern` recording through seven stages. Use the same game for both commands. For the tracked wave, replace `projects/night-run` with the game directory produced by the [rehearsal](#act-out-the-opening-wave). A full 1280×720 capture retaining its pictures used about 7.4 GiB locally.

```sh
echo '[{"case":"lantern","start":0,"end":9415}]' > ../lantern-full.json
./auteur reel projects/night-run ../lantern-full.json ../lantern-film --size 1280x720 --keep-frames
./auteur reel projects/night-run starters/clocktower/lantern-trailer.json ../lantern-cut --size 1280x720 --reuse ../lantern-film
./auteur jump projects/night-run ../lantern-cut --frame 99 --request motor:63
./auteur jump projects/night-run ../lantern-film --frame 8625 --request set:lamps
```

The trailer opens on Mara’s line and ends after the bells reply. Its 2,400 pictures run for exactly 40 seconds. Frame 99 maps to picture 401 of the opening. The last handoff occurs outside the cut. In the full film the crew reaches 24 ticks of shared grip on picture 8,625, bringing the lamp count from three to four.

### Check the earned lamps

When the tram departs, the crew already has all three lamps. The ones still lit after the crossing hang beside the tower bells. The same number determines the bonus. Use a Night Service project to check three lamps, two lamps and the direct route with none.

```sh
python3 -B starters/clocktower/check_lamps.py projects/night-service
```

The check loads the original prop through the engine and projects the actual mesh on each active tower picture. It verifies separation at 960×540, keeps unused lamps off camera and checks the score. Inspect the film for occlusion and contrast.
