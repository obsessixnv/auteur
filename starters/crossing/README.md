# Night Crossing

Guide the last cable car across a mountain pass. A driver controls speed and braking. A second rider can lean against five gusts, or the driver can do both jobs. A good run lasts about 42 seconds.

## Play

After [building Auteur](../../BUILD.md), run these commands from the repository root. Generation uses Python's standard library and local modelling tools. Use a new destination each time.

```sh
python3 starters/crossing/make.py projects/night-crossing
cd projects/night-crossing
./game play --fresh
```

[Controls and scoring](PLAY.md) are also in the generated project. To watch a recorded attempt, use `./game demo --case newcomer`. Add `--audio off` to mute the window.

## Investigate a lost lamp

The first player saw the cabin lean 1° at picture 870. The next picture they requested was 1,170. By then the cabin was already swinging back. They thought a pylon might have cost them a lamp.

```sh
./game trace --case newcomer --event value:damage --values travel,angle,force,weight --radius 2
./game screens 870,990,1065,1170 --case newcomer --out ../lost-lamp
./game soundcheck --case newcomer --start 865 --end 1290 --sound distress --out ../horn
```

At picture 1,065 the route has reached 59 m. The second gust is pushing left, the passenger counterweight is neutral and the measured angle has passed −18°. The lamp goes out. Open `../horn/index.html` to compare the soundtrack with and without the horn. The revised game keeps a written warning on screen for 210 ticks. The original player's log is unchanged. The new pictures show the revised feedback.

## Change the wind

```sh
./game tools
./game tool balance.crossing
./game tool balance.recovery --case newcomer
./game panel balance.wind ../crosswind.html --jobs 2
```

Select 5 in the panel. The recorded pair can still earn 300 points while exceeding the authored 9° target. The actual lamp cutoff is 18°. The panel explains both the failed check and its picture. Export a patch from the page to try a different setting. Inspect it with `./game apply FILE --dry-run` and preserve the original takes.

## Replay coverage

```sh
./game batch --jobs 2
./game film ../pass-film --case duo
./game release ../pass-release --resume
```

The last command checks the two extracted ZIPs across all ten routes, including the first checkpoint on each. On Linux, unzip `../pass-release/linux.zip` and launch `./linux/game --from 0` for a fresh crossing. The editable game is in `source.zip`.

| Take | Expected behavior |
| --- | --- |
| duo | The passenger counters every gust. Check five warnings, five gusts, five clear bells, brake and arrival. |
| solo | The driver performs the same corrections with the same score. |
| still | Driving straight without leaning costs all three lamps. |
| fast | The riders keep all three lamps and miss the stop. |
| miss | The first gust takes a lamp. Two reach the station. |
| newcomer | Replay a screen-only player's first crossing, including the missed second gust. |
| retry | Restart during the trip and finish with three lamps. |
| late | A second player recovers from a gust and brakes too late. |
| limit | Start a four-second brake at the last successful tick. |
| beyond | Shift the same four-second brake one tick later. The cabin misses the platform. |

The score on a win counts lamps in hundreds. A failed run records distance travelled in whole metres for comparison. These numbers have different units.

## How it works

The physical simulation uses a frame moving with the trolley. Body 10 hangs from body 1 on revolute joint 11. Gravity and the joint determine the swing. The balance extension adds lateral velocity from wind, shifting weight, damping and trolley acceleration each tick. The driver changes the trolley's velocity along the route. Supports and platforms move through the view. Their decorative meshes do not decide whether the car docks.

The initial values in `scene.world` set the route length, braking, acceleration, gust strength and safety limits. The game rules own the gust locations and result. The station accepts a stopped car within two metres of the target after 45 consecutive ticks below 5° of roll. A lamp cannot go out again until the cabin swings back inside 7°.

The build scripts generate the cabin, stations, cable hardware, layered valley art, music and sound effects. The generated game runs offline. No special cable-car code lives in the engine.

## Control just the passenger with poses

From the repository root, export a synthetic pose recording and check it against the original two-player run.

```sh
python3 starters/crossing/lean.py > projects/passenger.json
./auteur gestures projects/night-crossing projects/passenger.json --case duo --player 2 --out projects/lean
```

Open `projects/lean/index.html`. The reference point is the hips. Move the head to the left or right of that point in the image. The driver still follows the original recording. This fixture derives both points from the passenger's control timing to check the round trip. It contains no observations of a real person. To try footage, [mark a local clip or supply timestamped poses](../../authoring/AGENT.md#convert-poses-to-controls).

### Save one lamp with a two-second clip

The `miss` recording lacks the first left lean. Try just that movement on the passenger's seat.

```sh
python3 starters/crossing/lean.py --first > projects/first-lean.json
./auteur gestures projects/night-crossing projects/first-lean.json --case miss --player 2 --at 525 --for 124 --out projects/rescue
```

This command deliberately exits 1. Open `projects/rescue/index.html`. The score improves from 200 to 300 and the first changed picture is 526. The original check still requires a lost lamp. At tick 649 the recording controls both seats again. Run the same command with `--case duo` and a new output directory. It passes with zero changed inputs and produces the same merged recording.

## Inspect the last possible stop

The second player started braking at tick 2,262. On that run the last safe start was 2,250. The two boundary takes hold the brake for exactly 240 ticks each. Their press and release times both differ by one tick. No other input differs between those takes.

```sh
./game align --case beyond --other limit --event sound:brake --values speed,travel,angle
./game review-takes beyond limit ../at-the-platform --at 2370 --radius 260
./game sweep 1:brake --case late --start 2248 --end 2252 --duration 240 --goal won --out ../braking
```

Open `../at-the-platform/index.html`. Jump to input 2,250, then inspect picture 2,251 and the two endings. The `late` take includes extra settling time after the last input. The sweep replaces one control and preserves the other keys. The first three starts succeed. A different approach speed or weight distribution may change the result.

## Find the brake prompt

```sh
./game layout --case duo --at 2208 --x 480 --y 441
./game requests --case duo --at 2208 --query control:brake_hold
```

The position is on a 960×540 picture. The first command finds the control that replaced the countdown. The second identifies the crossing rule that requested it. While S is held, the timer estimates time until the car stops. A stop inside the target shows IN BAY while the car settles. If you stop short, release S before holding W to close the gap.

### What happened before a player took over?

In `late`, one lamp has already gone out when the next player takes control. A short warning identifies the incident. After it expires the latest cause stays below the lamp count. A loss outside a gust reads **EXCESS TILT**. Each new loss replaces the old message. The receipt only counts surviving lamps.

```sh
./game layout --case late --query lamp_loss
./game screens 598,599,808,809,1935,2220 --case late --out ../handoff
./game takeover --case late --player 1 --at 1935 --record ../my-stop.log
```

Look at the upper and lower prompts separately. At 1,935 the car is leaving gust 4. The lost lamp belongs to gust 1. Its cause is still visible during the brake prompt. Try keeping your hands off the lean keys while the car slows. This is worth testing on your own approach because earlier steering changes the swing.
