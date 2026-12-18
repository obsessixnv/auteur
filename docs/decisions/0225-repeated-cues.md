# 0225. Find repeated one-shot sounds in a playtest

A player heard a buzzer at low health in *The Last Sounding*. The game
never asked for a low-health tone. A guard was outside the range of its
post and within striking distance. It could break pursuit, reacquire the
diver, restart a breath and reset its attack delay on the same tick.

## Decision

The local `cue-check` command groups one-shot requests by sound name on
adjacent pictures. It uses the [campaign event trace](0224-delivery-traces.md).
A playtest or recording must match every supplied state, even beyond the
last example. The report includes the recording, source and engine digests.

```sh
./game cue-check --playtest ../first-visit
./game cue-check --case rematch --min-pictures 5 --limit 4
./game cue-check --recording ../take.log --hashes ../states \
  --sound breath --watch f5_alert,f5_cd,f5_act
```

A picture with two starts contributes two starts and one picture. A silent
picture or a new level visit ends the run. A spatial cue at zero gain and
a music or ambience update do not count as one-shot starts. Positions can
change while a moving character repeats a sound. Several actors can also
play the same sample. Check the positions and game values before attributing
the pattern to any particular actor.

The default report shows up to eight runs of four or more pictures, ranked
by duration and number of starts. A steady repeated cue can be intentional.
The command describes the requests. Listen to the recording or render the
suspect passage with its original sound to assess the audible result.

## Evidence

For the first 9,819 input ticks of the visit, the command found four
runs of `breath` at pictures 7,688–7,715, 7,720–7,790, 9,320–9,328 and
9,336–9,391. It ignored 434 channel updates. The longest run had the
guard's attack delay pinned at 17 at both endpoints. The same report
came back from a pinned engine using the full trace, apart from the
engine stamp.

The completed visit matched all 50,300 states. It contained 3,410
one-shot requests. Eight runs of `breath` accounted for 348 requests,
including 84 starts over 83 consecutive pictures at 17,416–17,498.
The analyzer excluded 1,512 updates to persistent channels. The first
9,819 ticks alone would have missed the second cluster.

Giving the guard separate distances for breaking and resuming pursuit
removed all four runs in a replay of those controls. That change also
allowed the guard to finish an attack. The later combat diverged and the
player died. The comparison measures an effect of changed rules and is
separate from replay verification of the original recording.

```sh
python3 -B -m unittest authoring.test_cue_check authoring.test_playtime authoring.test_input_check
```
