# Moonwell

An offline deck builder for one player. The game has eleven turns, two free drafts and a choice of three cards on every move. [How to play](PLAY.md)

From the repository root with a release build, use a fresh destination.

```sh
python3 -B fixtures/moonwell/make.py projects/moonwell
cd projects/moonwell
./game play --fresh
./game demo --case orchid
./game batch
./game tool deck.readable
./game tool deck.garden
./game parameters
./game panel deck.flare ../flare.html
./game build ../../dist/Moonwell
./game verify-build ../../dist/Moonwell/linux/game
```

## A balance change

```sh
./game align --case orchid --other slow --event value:decision --values choice,played,turn,dew,sun,blooms
./game align --case orchid --other flood --event value:decision --values choice,played,turn,dew,sun,blooms
./game experiment ../flare
cd ../flare
```

Change `value.yield4 4` to `value.yield4 1` in scene.world to reduce Flare's sun yield. The card caption and resource calculation read the same value.

```sh
./game compare base --case orchid
./game align --case orchid --baseline base --event value:decision --values choice,played,turn,dew,sun,blooms
./game trace --case orchid --at 589 --values choice,played,turn,dew,sun,blooms
```

The world differs immediately because the card definition changed. Decision 11 is the first time the change affects the selected resources. A different choice in the unedited game, drafting Storm instead of Flare, changes decision 10. The slow and mouse routes make identical choices on different inputs. The retry recording resets after two plays, then wins. Wilt and Flood are expected losses.

## Construction

The generator calls the public empty template and extension commands. The draw pile, hand and draft state live in named world values. The deck extension cycles cards and computes their effects. The main rule implements the garden, sound cues, keyboard and pointer input. Static models turn in 3D without any collision-driven gameplay. The print and music recipes use the standard library and the existing glTF writer. Run `python3 -B -m unittest -v games.moonwell.test_game` to regenerate the project and run the balance experiment.

This is a fixed opening deck and a single round. The tests exercise rules, presentation and recovery. Replay variety, difficulty and visual appeal remain player questions.

## Drive the cards from a video

For a repeatable first test, use a synthetic WebM with six colored dots. The generator needs FFmpeg with libvpx-vp9. Use a fresh project and new output paths.

```sh
python3 -B fixtures/moonwell/make.py projects/video-garden
python3 -B fixtures/moonwell/markers.py projects/dots.webm
./auteur annotate projects/video-garden authoring/gestures/moonwell.json --case orchid --out projects/mark-dots
```

Open projects/mark-dots/index.html, choose dots.webm, expand **Track colored markers** and enable **Pick colors**. Type the time in milliseconds and use Go. Select the named joint before clicking the center of each dot.

| Time | Left dot | Right dot |
| --- | --- | --- |
| 800 ms | left_wrist | left_shoulder |
| 1700 ms | left_knee | right_knee |
| 2600 ms | right_shoulder | right_wrist |

Click **Scan**, then **Add samples**. Step through the results and export poses.json. Existing input ticks are protected. Undo removes the batch. To work manually, leave the color picker off and mark each position yourself.

```sh
./auteur gestures projects/video-garden ~/Downloads/poses.json --case orchid --out projects/inspect-dots
```

Open projects/inspect-dots/index.html. On the reference run the 13 presses won with 302 points. Compare with [the input fixture](../../authoring/gestures/moonwell.json). Different decoders can shift a sample. The tracker sees colors, so check that nothing else in the video looks like a marker. Generate a second clip with `--conflict` to try missing markers and a distractor near one second.

### Test the browser workflow

With a release engine, Node, Python, FFmpeg with libvpx-vp9 and a local Chromium executable, run this optional test from the repository root.

```sh
node fixtures/moonwell/check_markers.cjs /path/to/chrome
```

The test creates a temporary project and a private browser profile. It places 78 points manually, picks six colors, scans both synthetic clips and corrects one ambiguous wrist. It compares all 805 ticks of the manual and clean exports against the reference controls and expects a win with 302 points. It also reports whether the lone distractor fools the tracker. Use `PYTHON` and `AUTEUR_ENGINE` to set executable paths if needed.

On the conflict clip, open **Review last scan** after adding samples. The list combines unresolved ambiguous points and the next match immediately following an ambiguity. Look at the left wrist around one second. A second dot remains after the real marker disappears. Select the flagged point and delete it or click to replace it. Undo restores the previous sample. Review unflagged points as well, especially when colors repeat.
