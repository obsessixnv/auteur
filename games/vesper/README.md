# Vesper Keep

Elian has lost her voice. It comes back every time a bell rings. Her father must follow the sound from the funeral road to the last belfry before dawn.

A third-person action game for one player. Cross the viaduct, search the foundry and the chapel, descend into the drowned court and climb to the Cantor. Ten bells open the way. Each has a keeper. The last scene has two endings.

## Play

[Build Auteur](../../BUILD.md#quick-start) first. From the repository root, choose an unused project directory.

```sh
python3 -B games/vesper/make.py projects/vesper-keep
cd projects/vesper-keep
./game play
```

**Enter** starts the opening. Use **WASD** and the mouse, **E** at the blue flame, **F** to focus, **Space** to evade and **J** to strike. Press **P** to pause and see the controls. [Player guide and controller layout](PLAY.md)

## Change a fight

On the bridge, sprint just beyond the first Votary and try to focus. The first version selected an idle hound farther up the road. A playtester using the screen and keyboard caught this. Replaying the same keys after the change brought the first hit forward from tick 523 to 418. The Votary fell at 571 instead of 735.

Run these in the new project. The first check requires the right target and one kill by tick 600. The next checks two checkpoints, the scarf and the first victory. Play the recording to see the camera turn.

```sh
./game check --case overtaken
./game check --case pilgrimage
./game check --case corner
./game demo --case overtaken
```

To test a parry, play the same opening with a different finish. The [recording](takes/reply.log) waits for the Votary to swing, catches the chain and taps quick attack during the pause. The check requires a single parry, one riposte, the right sound at each contact and a win at full health.

```sh
./game check --case reply
./game demo --case reply
```

To measure the timing, have Auteur try twenty different delays after the second silver flash. Each run starts with the same approach. The report compares them with a run where the player keeps the previous controls held. Open `../reply-window/index.html` to see the cue and each result.

```sh
./game react 1:parry --case reply --cue sound:warning --occurrence 2 \
  --expect parries=1 --duration 23 --end 19 --jobs 3 --preview --out ../reply-window
```

In this fight, delays of 8 through 16 ticks catch the chain at picture 510. At 60 Hz that gives about 133 to 267 ms after the cue. A row can pass this timing check and still fail the full recording. Replacing the next 23 ticks of input can also replace the quick attack. [Measure where the weapons meet](ART.md#reading-the-fight).

## Check the camera

The traveller could disappear behind a lamp post even when the camera had a clear path through the physics shapes. Retracting the camera at the corner sometimes pushed the traveller below the picture. [Check both problems](../../docs/decisions/0177-framing.md) during the turn with the same keys.

```sh
./game framing --case overtaken --target body:100@0,.22,0 --only 1000:5999 \
  --when-zero film --reach-mm 6000 --margin-mm 240 --max-step-mm 1000
```

The target is the chest. The ID range selects scenery. Require a clear centre, a visible target and at most one metre of camera travel between consecutive gameplay frames. For a longer run substitute `--recording play.log --hashes play.hashes` for `--case overtaken`.

The [second screen-only playtest](takes/corner.log) caught a different problem. Running beside a coffin or a coach pulled the view almost overhead while the chest stayed visible. The same input now checks that both enemies fall, that the traveller reaches both sides of the street, and that [the view stays playable](../../docs/decisions/0184-lens-angles.md).

```sh
./game framing --case corner --target body:100@0,.22,0 --only 1000:5999 \
  --when-zero film --reach-mm 6000 --margin-mm 240 --max-step-mm 1000 \
  --max-pitch-deg 35 --max-turn-deg 9
```

## Test a missed turn

Look down at the nightingale in the paving. Each wing leads along a street to one of the twin bells. When you ring a bell, the lights along its wing go out. Walk straight through the crossing to hear two notes from the opening, one from each side. The recording checks that both calls sound once when the pilgrim passes their marks.

The [third screen-only playtest](takes/crossroads.log) took the scarf, sprinted past the fork, fought two hounds and tried a heavy rite on the locked gate. It was still following the combat tutorial. The gold needle now points back along the bridge to the turn. Approaching the grille shows the missing condition and a landmark. The test stops at that same spot to check both messages, the compass heading and the two defeated hounds.

```sh
./game check --case crossroads
./game demo --case crossroads
```

Another player [caught the chain on the first attempt](takes/wings.log) and ran past the turn. At picture 1623 the screen still said to turn left or right, even though a wall blocked both directions. The prompts and the needle now use the edges of the walkable cross street. The camera lowers as the player approaches the inlay. Moving the mouse or locking onto an enemy takes priority.

```sh
./game check --case wings
./game demo --case wings
```

The [next 1,100 ticks](takes/west.log) come from an instrumented playtest. Taking over at picture 1622, the player turns with the mouse, runs back through the opening, focuses with the middle button, defeats two guards and rings the west bell. A hound from the bridge follows. The generated `west` recording includes the approach from `wings`.

```sh
./game check --case west
./game demo --case west
./game player-mcp ../visitor --case wings --at 1622 --mouse --ticks 5300
```

The [east court visitor](takes/keeper.log) took control at picture 1380. A hound from the bridge followed all the way to the bell. The other keeper, The Voiceless, was casting from behind the camera. The check replays the same attempt to ring the bell at input 2191. It requires the name at the compass, a chance to face the keeper, focus on The Voiceless and a bell that remains silent while the keeper lives.

```sh
./game check --case keeper
./game demo --case keeper
```

With the new prompt in place, a [fresh visitor](takes/east.log) took over the same approach at picture 2040. This player focused on The Voiceless at picture 2102 and rang the east bell at 3067. The hound still had five health. Run `./game check --case east` to verify the keeper, the surviving hound and the sound of the bell. Use `./game demo --case east` to watch.

## Edit the source

Edit `rules/main.ts` in your project to experiment. To keep a change in future builds, edit the corresponding source here and generate a new project.

| Files | What to change |
| --- | --- |
| [sites.py](sites.py), [stone.py](stone.py), [scenery.py](scenery.py) | Walkable slopes, walls, streets, shrines, bells, guards and exits |
| [movement.ts](movement.ts), [pilgrimage.ts](pilgrimage.ts), [parry.ts](parry.ts), [view.ts](view.ts) | Footwork, focus, stamina, evasion, parries and the camera |
| [choir.ts](choir.ts), [cantor.ts](cantor.ts), [story.ts](story.ts) | Enemy decisions, the last encounter, deaths and the choice |
| [stagecraft.py](stagecraft.py), [overture.ts](overture.ts), [coda.ts](coda.ts) | Character parts, stage cues and camera cuts |
| [music.py](music.py), [organ.rs](organ.rs), [sound.ts](sound.ts) | Score, synthesizer and playback cues |
| [ART.md](ART.md) | Source images, credits and surface preparation |

The builder connects six worlds with `game.levels`. A checkpoint records the district and its game state. At a crossing only the campaign values listed in [make.py](make.py) travel on. A guard’s health, the current target and the open doors belong to one district.

For a short iteration, add `--chapter summit` to the build command with a fresh project name. Other choices are `road`, `ward`, `nave`, `flood` and `stair`. The `--measure` option builds a simulation fixture without staging. Its obstacles and visible actors can differ from the complete game. Use the complete build for timing, collision and presentation review.

## Replay the campaign

The two [journeys](journeys) contain input changes through the final scene. The test player in [rehearse.py](rehearse.py) knows the landmarks and reads state after each move. It steers by sending keys through the native player interface. The timings below describe those runs at 60 ticks per second. A first human playthrough may take longer.

| Recording | Game clock | Active play | Deaths | Final score |
| --- | ---: | ---: | ---: | ---: |
| [Return](journeys/return.log) | 16m 50s | 15m 19s | 0 | 15,687 |
| [Keep](journeys/keep.log) | 18m 15s | 16m 41s | 1 | 15,565 |

To build and test a standalone copy on Linux, run these from the repository root after building the full project.

```sh
python3 -B games/vesper/test_game.py
p=projects/vesper-keep
d=dist/vesper-test
./auteur release "$p" "$d" --size 1600x900 --guide "$p/PLAY.md"
(cd "$d" && sha256sum --check SHA256SUMS && unzip -q source.zip && unzip -q linux.zip)
./auteur verify-build "$d/source" "$d/linux/game" --cases pilgrimage --resume
for take in games/vesper/journeys/*.log
do
  ./auteur verify-journey "$d/source" "$d/linux/game" "$take" --expect won || exit 1
done
```

The long checks compare the extracted project with a relocated copy of the game. Both must win and agree on every state, cue and event. To test your own traversal, run the visitor in an unused directory, then add `--hashes dist/visitor/hashes` to the matching journey check. [How to check a window recording](../../docs/decisions/0167-whole-recordings.md)

```sh
python3 -B games/vesper/rehearse.py projects/vesper-keep dist/visitor \
  --engine "$PWD/target/release/eng" --study --reaction 9
./auteur verify-journey dist/vesper-test/source dist/vesper-test/linux/game \
  dist/visitor/recorded.log --hashes dist/visitor/hashes --expect won
```

To see the submerged lock and the Cantor in the same recording, [cut a short film](../../docs/decisions/0185-journey-reel.md) from the return route. These picture ranges belong to this particular take. The film uses the original camera and stereo mix, including the resonance of earlier sounds.

```sh
./auteur journey-reel projects/vesper-keep --recording games/vesper/journeys/return.log \
  --cuts 32911:33182,53195:53873,54014:54311 --size 1920x1080 --out dist/vesper-shots
```

The recordings cover successful routes. Human reviews of readability, timing, comfort and difficulty are still needed.
