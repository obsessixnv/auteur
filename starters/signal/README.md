# Firefly Junction

Two players bring six fireflies home on a tabletop railway. A little light hovers over the next socket. Look for the sun on the red roof or the crescent on the blue one. Each station needs three lights. The recorded delivery takes 53 seconds.

## Play together

Generate a new editable project from the engine checkout. The generator uses Python's standard library and the public Auteur CLI. Use a fresh destination.

```sh
./auteur new projects/firefly --template firefly-junction
cd projects/firefly
./game play --fresh
```

| Role | Controls |
| --- | --- |
| 1 · Switch | Tap **A** for Sun or **D** for Moon. Watch the brass arrow turn. A click means the branch is ready. Set a new direction after each delivery, even for a repeat visit. |
| 2 · Driver | Hold **Up**. Release when prompted so the engine coasts to a stop between the stripes. Tap **Enter** once at rest to light a socket. Hold **Up** again to return around the loop. |

**Down** backs up. If you enter the wrong branch, reverse to the fork while your partner sets the new route. A light delivered at the wrong stop ends the attempt after a three-second grace period. Press **R** during play or that countdown to restart. Each delivery earns ten points.

## Change the order

[Alternate the two stations](EDIT.md). Watch the instruction change after delivery two, find the old recording’s incorrect turn, then repair the switch operator’s inputs while keeping the driver’s exact timing.

## Inspect the moving parts

The generator calls `auteur new --template empty` and `auteur extend`. It writes original miniature models, enamel textures and PCM cues inside the generated project. The scripts need no downloaded assets.

[turnout.ts](turnout.ts) drives a torque-limited hinge. The route locks when the carriage reaches the fork and the arrow has settled within 0.05 radians of its target at less than 0.22 radians per second. An unset switch holds the engine at the fork.

At full speed with the correct switch ready, the driver's countdown includes the rest of the return loop, the shared stem and the next approach. It subtracts the coasting distance. Convert the seconds to the next release input by rounding to the nearest tick at 60 Hz and adding the picture number. The estimate assumes continued full throttle and an unchanged turnout.

The miniature is a dynamic body. The extension follows two rounded loops using velocity impulses and orients the model along the track. The rails are scenery. [main.ts](main.ts) checks the engine's physical position, height and speed before accepting a light. Edit the destination order there. [make.py](make.py) writes the world, controls, recordings and extension checks. [art.py](art.py) and [sound.py](sound.py) build the pieces and tones.

Inspect the short delayed-switch recording from inside the project.

```sh
./game demo --case late
./game trace --case late --at 231 --radius 2 --body 10 --values pointer,side,ready
./game tool turnout.board --case reverse
./game tool turnout.lit --case retry
```

In `late`, the switch command arrives at tick 174. The driver is already holding Up at the fork. The branch opens on picture 231. The click and the first motion share that picture.

## Check the game headlessly

Run from the engine checkout. This creates a temporary game, checks all ten recordings with one worker and verifies the switch delay and positions of every successful stop on the main route.

```sh
python3 -B starters/signal/test_game.py
```

| Recording | Expected result |
| --- | --- |
| light | Six deliveries for 60, win at picture 3184 |
| visitor | Recover from a wrong turn and an overshoot using the original keyboard playtest, win at 4507 |
| wrong | The first light goes to the wrong station, loss with zero |
| retry | One reset at picture 425, then a win at 3609 |
| reverse | Back out of the wrong branch, seven branch entries and six deliveries |
| overshoot | Back onto the missed pad and win |
| late | Wait for the motor, enter one branch and leave the delivery unfinished |
| first | A single switch setting only delivers one light |
| keeper, driver | Neither player alone completes a delivery |

The board check rejects unexpected carriage contacts, clipped or overlapping controls and controls covering the centers of the engine or switch. Inspect silhouettes and readability in a native window.
