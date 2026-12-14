# Last Post

[The yard and bell tower](../../docs/milestones/night-5/films/last-post-supported.mp4)
are a work in progress. This is the walk, carry and dispatch sequence.
The opening scene is still to come.

Run from the root of a [built checkout](../../README.md#build-the-command-line-program).
Use a new folder for the first command and the same folder to play
again. Building the scenery uses the local yard and parcel recipes.

```sh
p=scenes/last-post
out=target/last-post
python3 -B "$p/dispatch.py" --out "$out"
target/release/eng play "$out/yard.world" --levels "$out/post.levels" --rules "$p/rules" --progress "$out/progress.save" --render pbr --size 1280x720
```

**Take the order.** Amber walks from the station. Hold W and use
A and D to turn. S backs up. Hold Q for shorter steps. Go through
the flags. Face the parcel beside Red and release the controls. Both
boots have to settle. The view cuts to the front of the rack.

**Carry together.** Hold E for Amber and Enter for Red. Keep holding
both grips. Watch the workers squat and lift. W and Up together advance
one pace at a time. S and Down together back up. If you disagree, the
team finishes its current step and waits. At zero remaining steps release
the direction keys, then let go of the parcel. The delivery counts
when the parcel settles across both green stands with all four arms clear.
Reopen the game after dropping a load. It saves when you change scenes.

**Ring the departure signal.** At the tower, follow the count. During
RING tap E for Amber, Enter for Red, or both for a chord. A missed or
extra note costs a point and repeats that bar. Six correct calls
dispatch the mail. Red can use the selected gamepad's south button
and the up and down directions of the D-pad or left stick instead.

To watch a complete scripted pair without changing a save, use

```sh
python3 -B "$p/players.py" 0 > "$out/duo.log"
target/release/eng play "$out/yard.world" --levels "$out/post.levels" --rules "$p/rules" --inputs "$out/duo.log" --for 3130 --render pbr --size 1280x720
```

The two people share a window. The carry is constrained to one straight
lane. The move from the gate to the rack is a change of scene and
restarts the two rigs. It is possible to spoil a delivery by dropping
the parcel early or walking too far. There is no instant retry.
[Current measurements](../../docs/milestones/night-5-report.md#second-correction-round--passing-the-parcel)
include the full trip and the remaining limitations. The
[original measurements](../../docs/milestones/night-5/round-5/post/README.md)
record the earlier sliding and contact failures.
