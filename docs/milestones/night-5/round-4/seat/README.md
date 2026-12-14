# After the cut

[Before](../../films/missed-cut.mp4) · [Same cue, four more seconds](../../films/stay.mp4) · [Another gesture from the bench](../../films/second-point.mp4)

The [earlier result](../../round-3/critique/unsupported.txt) was
0 of 40. Mara jumped out of her seat as soon as the rule took
away the last goal. The [game rule](../../../../../scenes/body/signal/rules/perform.ts)
now remembers the last *request* from the asset when both thighs
touch the bench. [0108](../../../../decisions/0108-seated.md) explains
when the game gives up that request. The clip, camera cut, bench,
torque limits, physical character, judges and engine are unchanged.

## Measurements

- [Earlier controls](controls.txt) passed 40/40 across 240 worlds.
  Three full strokes and 69–98 ticks of pointing. Two loaded boots
  and two loaded thighs, never a seated pose in empty space. The
  same wall still blocked the same hand. The same change to the
  point in the model still lowered the hand. All 32,010 replay and
  17,488 seek hashes matched.
- [Comparison with the previous run](same.txt). Every hash changed
  because 24 new world values are present. All 124,680 corresponding
  rows agreed on every other field at recorded precision, including
  positions, rotations, requested motor goals, loads and torques.
  [The comparison](same.py) expects two observation folders produced
  before the fix followed by their two current counterparts.
- [Critic's test](after1.txt). 40/40 supported through the extra
  180 ticks. All 39,210 observer states and 24,688 seek states
  matched. [Check every rolling second](support.txt), including
  those straddling the cut. 7,240/7,240 held.
- [Thirty seconds longer](longer.txt). 40/40, 104,010 observed
  states, 31,940 matching states after 40 late seeks, 72,040/72,040
  rolling seconds. The weakest boot and thigh averaged 14.695 N
  and 124.867 N over their worst second. Maximum error in combined
  support was 0.761 N. Peak hip or chest speed was 0.02227 m/s.
  Every target component remained exactly equal to its final sample.
- *Could a rule be replaying a hard-coded pose?* An independent
  agent [changed the nod in the final key](retake.py) in a further
  20 examples. The second point requested zero for the head and
  raised a glove 26.77–33.26 cm while the other joints kept their
  goals. On release the original request took over again. The
  [20 performances](retake.txt) passed with 27,237 matching states
  and 19,929 from seek. All [11,235 rolling seconds](observed.txt)
  passed. The largest anchor separation was 0.153 mm against a 5 mm
  limit. The [tested sources](version1.sha) can be checked with
  `sha256sum -c` at `09c3192`. The [subsequent adjustment](../critique/)
  affects the two standing gestures when played from the bench.

## What to watch

In [the first film](close.txt) the original clip ends at tick 755,
6.92 seconds into this extract. The camera keeps rolling to 995.
In [the second film](again.txt) the sit ends at 796, the new point
starts at 976 and ends at 1189. The camera rolls through 1369.
Every filmed state matched the corresponding headless state.
The mittens still float in front of the knees. The character is
balancing with arms forward. There is no finger motion, interaction
with an object in the hands or automatic transition back to walking.

## Reproduce

Run at the repository root with a fresh destination below `target`.
The observer checks the 12 drives and all four support contacts.
The two films require a GPU and FFmpeg.

```sh
cargo build --locked --offline -p cli --bin eng --example gesture
export ENG="$PWD/target/debug/eng" OBSERVER="$PWD/target/debug/examples/gesture"
export JOBS=5 PYTHONDONTWRITEBYTECODE=1
p=docs/milestones/night-5
q="$p/round-4/seat"
s=scenes/body/signal
d=target/test-seat
mkdir "$d"
python3 "$p/signal/takes.py" "$d/controls"
python3 "$p/signal/score.py" "$d/controls"
python3 "$p/signal/fresh.py" "$d/additional"
python3 "$p/round-3/critique/after.py" "$d/actors"
python3 "$q/support.py" "$d/actors/contact.csv"
python3 "$q/longer.py" "$d/actors"
python3 "$q/retake.py" "$d/new-keys"
python3 "$s/build.py" --out "$d/station" --film
"$ENG" film "$d/station/game.world" --timeline "$d/station/show.timeline" --rules "$s/rules" --from 340 --ticks 655 --size 1280x720 --render pbr --out "$d/close" --hashes "$d/drawn"
"$ENG" run "$d/station/game.world" --timeline "$d/station/show.timeline" --rules "$s/rules" --ticks 995 --hashes "$d/all"
tail -656 "$d/all" | cmp - "$d/drawn"
python3 "$q/film.py" "$d/again"
```
