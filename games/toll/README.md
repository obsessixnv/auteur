# The Last Toll

Two agents had the [same brief](BRIEF.md) and 105 minutes each. Cross
a cloister at dusk, fight the bell keeper and decide whether to bring
back the sun. Both named their game after the brief. Copper and Silver
are labels for the two submissions.

[![The bridge at dusk in Copper and Silver](../../docs/showcase/toll.jpg)](../../docs/showcase/toll.mp4)

[Watch 41 seconds of gameplay](../../docs/showcase/toll.mp4) · [Read the comparison](STUDY.md) · [Reviewer's notes with spoilers](SCREENING.md)

After both games were frozen, each agent had 45 minutes for
[one change](FOLLOWUP.md). A bronze prayer bell now hangs in the arena.
Cut it during the keeper's wind-up to cancel the next wave. Cut it too
late and the wave keeps coming. You get one chance per attempt.

## Build and play on Linux

Both games run offline. Start in the repository root. Give each game
a fresh, writable destination. Their controls, cameras and saves differ.

### Silver

[Build Auteur](../../BUILD.md#quick-start) first. Use Python 3, NumPy and
Pillow for the character, level, textures, sound and score. This run used
Python 3.14.7, NumPy 2.5.3, Pillow 13.0.0 and Node 26.8.2.

```sh
python3 -B games/toll/make.py target/silver --verify
target/silver/play
```

The [builder](make.py) starts an empty project at `target/silver/vigil`,
copies the submitted rules, regenerates the art and sound, bakes the first
pose and makes a native player. It runs the submitted verification in two
processes per checkpoint plus the uninterrupted run. Keep `playable/linux/`
together. Use `target/silver/play --demo cut` for defeat, retry and the
second ending.

Move with WASD. Look with the mouse. Hit each seal with the left button.
Dodge with Space and toggle lock with Tab. E and Q choose the ending.
Read the [field guide](silver/vigil/PLAY.md). The [duel](silver/vigil/rules/main.ts)
and [art generators](silver/vigil/make/) are editable.

Try `target/silver/play --duel` to practise at the gate. Step left for
half a second, listen for a chime and strike. Compare `--demo early`
and `--demo late` to see the last possible interruption. The practice
shortcut checks the original gate hash. If you change the crossing,
play with a fresh slot until you have checked it again.

After the study we changed the camera on a separate copy. [Through the court](after/README.md) shows four matching views and explains how to replay all five fights with solid and fading columns.

### Copper

The second agent wrote a C++20 game with SDL2, OpenGL, EGL, libepoxy and
libpng. This separate example has no effect on the Auteur build.
Install the development headers and use Make, a C++20 compiler and
`pkg-config` for `sdl2 epoxy egl libpng`. The experiment used GCC 16.2.1.

```sh
mkdir -p target
cp -R games/toll/copper target/copper
cd target/copper
make toll
./verify --mix
./play
```

Left click breaks the bridge seal. Hold E at each censer. Move with
WASD, look with the mouse, dodge with Space, lock with Q and retry with R.
E takes the rope. E rings it and F cuts it. Use `./play --replay evidence/cut.keys`
to watch a defeat, retry and the second ending. Keep the executable beside
`shaders/`. Start with [game.hpp](copper/game.hpp) for the fight,
[render.hpp](copper/render.hpp) for the picture and [music.hpp](copper/music.hpp)
for the sound.

Move diagonally left towards the prayer bell. Strike the cord on blue.
`./verify --window` runs 198 timing and approach trials. Try the two
outcomes with `./play --replay evidence/early.keys` and
`./play --replay evidence/late.keys`.

## What this checkout contains

These are the revised games, recorded controls, generation tools and the
checks needed for the commands above. Get the [first submissions](https://github.com/obsessixnv/auteur/tree/1827ed8db17eb37a78a99324e923249dcd9bf961/games/toll)
from revision `1827ed8d`. The implementations are independent.
The build wrapper, file layout and trailing whitespace have been adapted
for this repository. The original trial used a prebuilt Auteur at
`d34a857`. No project assets were supplied. Each agent drew its own
lettering, built its own articulated characters and scenery and synthesised
its own soundtrack.

The original capture archives, movies, diagnostics and trial work folders
are separate. In particular, Copper's optional media checks require those
files. The source checks above use the submitted inputs and new binaries.
A replay can prove that a strategy still works. It cannot say which fight
is more fun.
