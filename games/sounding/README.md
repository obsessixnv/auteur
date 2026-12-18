# The Last Sounding

A cut bell rope washes up on the wreck of the *Linnet*. Follow it through
Saltwake. Your sister Ora holds the chain of the last sluice. When you beat
her, you still have to decide which side of the floodgates to save.

![The diver on the wreck at low tide. Native 1280 × 720 frame from the opening.](../../docs/showcase/sounding.png)

You have one harpoon. Haul a shield out of line, swing across a collapsed
walkway or stop the wave Ora is winding up. The same action takes time to
recover. Spending it to open a guard can leave you without a defence.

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
There is no matched run without Auteur yet.

### Bronze playtest

The native Linux package matched **93,466 state hashes** across eight
recordings, including the initial state for each. Restarting at all 32
recorded checkpoints in the four cases below reproduced each continuation.

| Recording | Ticks | Save points | Outcome |
| --- | ---: | ---: | --- |
| `open` | 29,959 | 10 | The Open Sea |
| `seal` | 31,954 | 10 | The Watch |
| `defeat` | 2,328 | 1 | Defeat |
| `rematch` | 27,387 | 11 | Defeat, then victory |
| `helm`, `rail`, `wake`, `smoke` | 1,830 total | — | Camera, wall and opening checks |

The controller reads game state to issue ordinary input. It took **8:19**
and **8:53** of simulation to reach the two endings including **59.25 seconds**
of scenes each. A separate mirror counted 325 contacts and checked the
camera against 46,840 artificial views. Those checks missed an uncomfortable
overhead angle on stairs. A first-time agent playing an earlier build from
pictures also found that reading a bell twice claimed it had saved progress.
A bell now retells its own story and leaves the checkpoint and supplies alone.

One four-worker run hit the engine's 250 ms rule watchdog at tick 1,284 in
`defeat`. Three isolated reruns matched every hash. The full three-worker run
passed with the same files and limit. The timeout remains unexplained.

To repeat the package comparison, run from the generated `project/` directory

```sh
./game verify-build ../exports/local/linux/game --jobs 3 --resume-all --resume-cases seal,open,defeat,rematch
```

The original package used engine revision `83a984b`. Asset hashes can vary
with fonts and generator versions. The target is a 15–30 minute first visit
by a human. Enjoyment, combat feel and the intended visual quality still
need human judgement.
