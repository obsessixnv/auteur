## Lantern Run

For an extra lamp, **hold G while braking and through the stop**. Release it when the lantern appears. A clean run with four lamps is worth 560. If the wind broke one, this trip can earn it back. Leave G alone for the original six calls.

Amber holds **D** to travel right or **A** to travel left. Red uses **Up / Down** to raise or lower the lantern between the gold tips. After the chime aim for the next opening. If the trolley snags, keep driving and change the height. At the basket hold **E + Enter** together until the delivery registers, then release both keys. Deliver three times, changing direction after each handoff. **B** with both grips released returns to the bells without the bonus.

Watch `./game demo --case lantern-snag` for a recovery or take over at the stop with `./game takeover --case lantern --at 6528 --player all --record ../lantern.log`.

## Practise the long route with four keys

The [player guide](PLAYER.md) uses two grips plus one direction per player. The [scripted recording](four-keys.log) follows this route with both characters starting and stopping each move together. It waits at each turn for 44 ticks, about three quarters of a second. Follow the table for directions. The original prompts sometimes suggest diagonals that use six keys.

From the checkout, choose a new project and a separate practice folder. The import verifies the input log on two replays. The original project stays untouched.

```sh
./auteur new projects/night-run --template lantern-run
./auteur import-recording projects/night-run starters/clocktower/four-keys.log projects/practice --case four-keys --expect won
./auteur demo projects/practice --case four-keys
```

The recording plays the full opening, books the hoist, delivers the lantern three times and rings all six calls. To try the carry yourself, take over as the crew reaches the rack. Choose a new folder for your attempt.

```sh
./auteur takeover projects/practice --case four-keys --at 1619 --player all --capture ../my-carry
```

The guided route uses left at 17 dock steps remaining and right at eight. The counter tracks forward distance. On the roof, turn Amber left and Red right first, then walk both forward to the plates. For the recorded route the tram starts at picture 5,215, the winch at 7,897 and the bells at 10,297. Each picture is a separate place to take control.

### Watch the keys alongside the film

After importing the recording above, publish an offline lesson to a fresh folder.

```sh
python3 starters/clocktower/lesson.py projects/practice ../carry-lesson
```

Open `../carry-lesson/index.html`. Use **Next change** to see how to turn while holding the clock. The eight stops jump to booking the hoist, lifting, each new direction and lowering. A key change at input tick 1,978 first shows on picture 1,979. The film starts at picture 1,619, so that press lights up at frame 360.

The export includes the film, audio and exact stills. Allow roughly 1 GiB for the lesson plus working space. To cut it from an existing 960×540 reel of this project with retained pictures, add `--reuse PATH_TO_REEL`. Keep the published folder together when moving it.

### Practise one move with a recorded partner

Use the imported project from above. Pick a stop and a fresh destination for each attempt.

```sh
python3 starters/clocktower/practice.py projects/practice --seat amber --list
python3 starters/clocktower/practice.py projects/practice --seat amber --stop 7 --capture ../last-stretch
```

This opens the game with eight steps left. Hold **E** and **W** to begin. Red follows the recording. Keep both keys down until the counter reaches zero, then release **W**. Keep **E** down until the prompt to lower the clock. Press **Esc** when finished. Auteur checks the recorded states and writes an editable copy in the new folder.

Use `--seat red` for the other worker or `--seat both` to play both. The eight stops correspond to the eight buttons in the lesson. At stop 1 Red can watch Amber tap **G**. At stop 8 hold your grip until the start prompt clears. Let go on **AT THE DOCK · RELEASE ALL KEYS** and wait for the next scene. If a key does not register after switching windows, release it and press it again. A recorded partner follows the original timing even if you get out of step.

### Pick a player from a film

The same controls work in a reel of another game. To try the last turn, use the imported four-key project and make a short edit.

```sh
cd projects/practice
printf '%s\n' '[{"case":"four-keys","start":3312,"end":3551},{"case":"four-keys","start":3690,"end":3869}]' > ../turn.json
./game reel ../turn.json ../turn --controls
```

Open `../turn/index.html`. At frame **76**, choose **Player 2**, **Wait for these actions** and **Save a verified project**. Copy the takeover command and run it inside the same project. Hold **Enter + Up** to start with Red. Press **Esc** when done. A second attempt needs a new folder name.

### Play a single decision

In the reel at frame 76, select **Player 2**, **Limit live control** and **Wait for these actions**. Choose 60 ticks. Hold **Enter + Up** at the start. After one second the recorded controls resume, even if the player is still holding keys. Use Esc to end the session early.

From the imported four-key project, make Amber miss two ticks of grip and test Red’s response.

~~~sh
./game sweep 1:grab,1:fire --case four-keys --start 3388 --end 3388 --duration 2 --value 0 --goal unfinished --out ../gap
./game import-trial ../gap ../rescue --at 3388 --case slip
cd ../rescue
./game sweep 2:brace --case slip --start 3411 --end 3416 --goal won --min-score 560 --history catches --jobs 3 --out ../timing
~~~

Open `../timing/index.html`. The six responses start one tick apart. The first three catch the bell and win 560 points. The next three let the clock drop. The imported `slip` case expects an unfinished run. A save changes that outcome.

To play Red, start with the guided catch. Hold **Enter + Up + Right Shift**. You supply one tick. Watch the recording take both characters to the gallery. Use a new folder for each attempt.

~~~sh
./game takeover --case slip --player 2 --at 3390 --live-ticks 1 --for 750 --wait-for 2:grab,2:fire,2:forward,2:brace --capture ../guided
~~~

For the timed catch, hold **Enter + Up**, then tap **Right Shift** when Red’s prompt appears. Keep both walking keys down. Starting the brace before Amber slips leaves no fresh press for Red.

~~~sh
./game takeover --case slip --player 2 --at 3390 --live-ticks 24 --for 750 --wait-for 2:grab,2:fire,2:forward --capture ../timed
~~~

The rule allows a response on inputs 3,390 through 3,413. The warning sound begins at picture 3,390 and the words appear at 3,391. That leaves 23 ticks after the first visible instruction. Down catches the bell too, but the pair steps back. Finishing that route requires changing later inputs. The recording continues on the original schedule.
