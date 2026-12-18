# The Last Sounding

A cut bell rope washes up on the wreck of the *Linnet*. Follow it through
Saltwake. Your sister Ora holds the chain of the last sluice. When you beat
her, you still have to decide which side of the floodgates to save.

[![The diver on the wreck at low tide. Native 1280 × 720 frame from the opening.](../../docs/showcase/sounding.png)](../../docs/showcase/sounding.mp4)

[Watch High Water](../../docs/showcase/sounding.mp4) · [What changed in Undertow](UNDERTOW.md) · [Camera comparison](CAMERA.md) · [Build the game](#play-a-local-build)

You have one harpoon. Haul a shield out of line, swing across a collapsed
walkway or stop the wave Ora is winding up. The same action takes time to
recover. Spending it to open a guard can leave you without a defence.

The two bells change the order of the fights. In the blue cloister, the
cantor can send a crest across the floor. Break her cast or put the font
between you and the water. In the foundry, two wardens cover one another.
Wait for the bellfounder to commit to the downward blow before you move in.

## Play a local build

[Build Auteur on Linux](../../BUILD.md#quick-start) first. Use a recent Node
with native TypeScript support, Python with NumPy and Pillow, and Noto Serif
and Sans. See the [authoring guide](src/game/README.md#build-from-source)
for the versions and font location. From the repository root, choose a new
directory and run

```sh
python3 -B games/sounding/make.py target/sounding --package
cd target/sounding/exports/local/linux
./game
```

The packaged game works offline. Keep the executable beside `data/`.
Move with WASD, turn with the mouse, lock with Q and cast with F. Open the
field notes with Tab. Rest at a lantern before quitting. Use a separate save
when changing builds. See [all bindings and combat tips](src/game/PLAY.md).

## Change the game

The command creates an empty project, copies the editable sources to your
work folder and generates a complete Auteur game there. Run these commands
from the repository root to inspect it or replay the recorded routes.

```sh
cd target/sounding/project
./game inspect --view brief
./game batch --jobs 3
```

* Change attack timing in [systems.py](src/game/systems.py) and the authored
  motion in [cast.ts](src/cast/cast.ts). The weapon sweep uses the socket
  positions emitted by the visible figure.
* [Castle geometry](src/castle/) supplies floors, walls, sight tests and
  the paths the agent walks. [Story text](src/game/text.json) feeds the
  [interface](src/folio/). [Music and effects](src/score/) are synthesized
  offline. Regeneration needs no hosted service.
* The generated project includes its own rules, assets, controls and input
  logs. Direct edits there are playable. Keep them separately before
  reassembling from the source generators. See [rebuilding, recording
  and verification](src/game/README.md).

## A second start from the same brief

This is a new implementation of the [frozen prompt](../shroudtide/BRIEF.md#the-prompt).
At revision `83a984b`, we exported the public authoring tools
and native engine to an isolated directory and started with
`auteur new --template empty`. The workspace excluded the previous game,
its assets, helpers, controls and recordings. This tests how a new game
exercises the engine. The author knew the brief and earlier results.
The [first visit](VISIT.md) explains what a player discovered that the
automated routes missed.

### Undertow playtest

A second agent played High Water using pictures and audio. It
read the register, rang both bells and reached the last choice in
just under fourteen minutes of simulated play. Three things were hard
to explain from the screen alone. A guard buzzed, a hook left the frame
and a seemingly clear harpoon hit stone. [Read what we changed and how
we checked it](UNDERTOW.md).

The Linux package matched **96,542 states** across eight recordings. The
two-worker check also restarted the game at **32 save points** and matched
the rest of each route. The table contains spoilers.

| Recording | Ticks | Save points | Outcome |
| --- | ---: | ---: | --- |
| `open` | 30,824 | 10 | The Open Sea |
| `seal` | 33,301 | 10 | The Watch |
| `defeat` | 2,328 | 1 | Defeat and a return to the strand |
| `rematch` | 28,251 | 11 | Defeat, then victory |
| `helm`, `rail`, `wake`, `smoke` | 1,830 total | — | Camera, wall and opening checks |

The controller reads game state to issue ordinary input. Its two routes
lasted **8:34** and **9:15** of simulation. Each includes 59.52 seconds of
scenes and 1.5 seconds after the final result. A separate rule simulation
checked 353 weapon contacts and the camera's view from 1,357 locations
at 40 angles. Those tests use collision shapes and projection. They cannot
tell whether camera movement feels natural or a rendered column hides a face.

The final choice moves the handle under the diver's glove. Watch the two
sisters, then the windows of the village. Each row of lights responds to
the water reaching it. The two endings share the opening note of the same
bell. The [sound test](tests/score/harbour.py) checks when they diverge.

To repeat the package comparison, run from the generated `project/` directory

```sh
./game verify-build ../exports/local/linux/game --jobs 2 --resume-all --resume-cases seal,open,defeat,rematch
```

Undertow used the engine sources at `2636a1ca`. Asset hashes can vary
with fonts and generator versions. The target is a 15–30 minute first visit
by a human. Enjoyment, combat feel and the intended visual quality still
need human judgement.

### High Water playtest

The previous release at `90a938a0` used engine revision
`d34a857` and the same eight input recordings. Its Linux player and editable
game were byte-identical across two clean builds on the same machine.
One three-worker package check under load hit the 250 ms script limit
at tick 6,862 of `rematch`. A separate run on the second build matched
all 28,252 states and 11 restarts. The timeout remains unexplained.
