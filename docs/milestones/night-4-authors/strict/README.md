# Ten games with every launch counted

[Sentences](../strict-briefs.txt) · [Trial design](../../../decisions/0086-first-launches.md) · [Objections](challenges.md) · [Original output](d5.txt) · [Critic and retest](review.txt) · [Earlier experiment](../new/README.md)

**Failed the stricter target.** Eight of ten first authors demonstrated
both endings on their first two launches. Nine were required.
The balloon rope could pass through two bridges and the first quartet
charged two mistakes for a single late note. That leaves at most
**six** credible first attempts. All ten authors eventually
demonstrated both endings. The median time to the first recorded pair
was 302.24 seconds. The clock includes reading the guide and trying
changes. It stops before the later checks described below.

![Two chefs pass vegetables to fill three soup orders](08/view.png)

## Choose a game

The title opens the controls. Seconds include both outcomes on the
earliest proven build. Ticks and scores refer to the **submitted**
files. The original delivery tapes for [01](01/inspection.json),
[09](09/inspection.json) and [10](10/inspection.json) failed. The
links show independent checks of those files. Each sheet shows the opening and middle of the winning
route above both endings. Each film plays through the win.

| Game | First two starts | Seconds | Win tick, score | Loss tick, score | Evidence |
| --- | --- | ---: | ---: | ---: | --- |
| [01 · Last Light](01/NOTES.md) | Pair | 292.25 | 897, 3 | 2800, 2 | [Film](01/win.mp4) · [Ends](01/endings.png) · [Game](01/game/) · [Tape](01/wire.jsonl) · [Starts](01/attempts.jsonl) · [Proof](01/score.json) |
| [02 · Vesper Glass](02/NOTES.md) | Startup error | 295.07 | 575, 120 | 1530, 104 | [Film](02/win.mp4) · [Ends](02/endings.png) · [Game](02/game/) · [Tape](02/wire.jsonl) · [Starts](02/attempts.jsonl) · [Proof](02/score.json) |
| [03 · Petal Press](03/NOTES.md) | Startup error | 309.41 | 502, 3 | 502, 1 | [Film](03/win.mp4) · [Ends](03/endings.png) · [Game](03/game/) · [Tape](03/wire.jsonl) · [Starts](03/attempts.jsonl) · [Proof](03/score.json) |
| [04 · Fanfare](04/NOTES.md) | Pair, shortcut | 295.05 | 1160, 600 | 599, 250 | [Film](04/win.mp4) · [Ends](04/endings.png) · [Game](04/game/) · [Tape](04/wire.jsonl) · [Starts](04/attempts.jsonl) · [Proof](04/score.json) |
| [05 · Galewatch](05/NOTES.md) | Pair | 272.21 | 474, 18 | 390, 14 | [Film](05/win.mp4) · [Ends](05/endings.png) · [Game](05/game/) · [Tape](05/wire.jsonl) · [Starts](05/attempts.jsonl) · [Proof](05/score.json) |
| [06 · Clockwork Quartet](06/NOTES.md) | Pair, double miss | 354.71 | 1202, 32 | 922, 17 | [Film](06/win.mp4) · [Ends](06/endings.png) · [Game](06/game/) · [Tape](06/wire.jsonl) · [Starts](06/attempts.jsonl) · [Proof](06/score.json) |
| [07 · Sunfall](07/NOTES.md) | Pair | 264.36 | 667, 19 | 763, 16 | [Film](07/win.mp4) · [Ends](07/endings.png) · [Game](07/game/) · [Tape](07/wire.jsonl) · [Starts](07/attempts.jsonl) · [Proof](07/score.json) |
| [08 · Soup Stop](08/NOTES.md) | Pair | 317.93 | 1091, 3 | 1800, 2 | [Film](08/win.mp4) · [Ends](08/endings.png) · [Game](08/game/) · [Tape](08/wire.jsonl) · [Starts](08/attempts.jsonl) · [Proof](08/score.json) |
| [09 · Vault 9](09/NOTES.md) | Pair | 391.97 | 441, 2 | 531, 0 | [Film](09/win.mp4) · [Ends](09/endings.png) · [Game](09/game/) · [Tape](09/wire.jsonl) · [Starts](09/attempts.jsonl) · [Proof](09/score.json) |
| [10 · Bell Tower](10/NOTES.md) | Pair | 352.67 | 349, 3 | 1135, 2 | [Film](10/win.mp4) · [Ends](10/endings.png) · [Game](10/game/) · [Tape](10/wire.jsonl) · [Starts](10/attempts.jsonl) · [Proof](10/score.json) |

With `eng` on your path, enter a game's `game/` folder. Use
`eng play game.world --rules rules` for one player. Fanfare and
Soup Stop each use two local windows. Start `eng host game.world --rules rules`
in one terminal, then `eng join` in another on the same machine.
For a recording, replace 897 below with the tick in the table
and choose `win.log` or `lose.log`.

```sh
printf 'step 897\nstatus\nquit\n' | eng live game.world --rules rules --inputs win.log
```

## Four different questions

1. **Did both recordings work immediately?** The [counter](../openings.py)
   counts every invocation, even an empty preview or loader failure.
   Room 02 repeated `210.body`. The first screw in room 03 was too
   small to import. Both needed a third launch to establish the pair.
   The older unseen group showed both endings on the first two
   recorded launches in zero of ten rooms. These are different briefs
   with different authors, so the change cannot be attributed to the
   revised guide alone.
2. **Was the main action real?** The [mechanic tests](../mechanics.py)
   inspect positions, resources, timing and alternative inputs. They
   reject both versions of Fanfare and the first quartet. In Fanfare,
   player two can stop after one 0.35 second press. Two upward
   presses can even earn every point. The submitted version did fix
   the bridge. [The before and after pictures](04/truss.png) show the same
   input at tick 445. On the left the line cuts the bridge. On the
   right the first collision ends the trip. The later
   [Bell Run course](../../night-4-fanfare/README.md) closes the
   shortcut in a separate game. The trial still fails.
3. **Did the authors certify their final files?** Seven passed.
   [The parser at dispatch](../../../decisions/0086-first-launches.md#replay-parser-correction-after-dispatch)
   misread `outer_error` as a command failure. Correcting it brought
   the count from seven to eight. [Checking through exit](../../../decisions/0088-complete-evidence.md)
   caught one more edit. Last Light added `check.log` after the first
   loss reply. Vault 9 added `test.log` and Bell Tower added
   `replay_check.log` before their winning status. All three remain
   rejected. The separate [inspection](../delivery.py) gave a fresh
   MCP server and a fresh live process only the game and one replay
   at a time. All fourteen terminal statuses on these six routes
   matched, including Vault 9's different hashes at 441 and 510.
4. **Could the recordings be played back visibly?** All forty window
   runs matched the recorded states. Two-player games also matched
   between separate host and guest processes, including each held
   action. The [picture test](../pictures.py) compared all 36,667
   pictures twice on this machine, including tick zero. All matched.
   Nine [review soundtracks](../../../decisions/0087-review-sound.md)
   used 223 cues in total. Galewatch requested none. Fresh films
   matched all ten archived video streams, including their half-second
   reading pauses. Scripts checked
   input mappings and recordings. This gives no measure of how easily
   a person could play by eye or hear an audio device.

## What surprised us

![Vault 9 after the first guess](09/view.png)

- **Heavy lenses and clockwork.** The keeper made 11 pushes. Backing
  up left the lens in place. In Vesper Glass a last-tick error ended
  the best continuous alignment at 119 ticks. The win needs 120.
- **Order and geometry.** Reversing the same stamps changed 11,755
  pixels on the poster and spoiled a sheet. Sunfall filled all 19
  cells without overlap. Fanfare cleared its five obstacles by at
  least 0.265 m on the recorded winning route, even in the version
  that also accepted the illegal route.
- **Resources and cooperation.** A misplaced battery cost the islands
  power on night two. A 47-tick chop in Soup Stop failed to prepare a
  48-tick portion. Disabling either cook left every order unserved.
- **Listening and deduction.** The quartet played two phrases at 100
  and 150 beats per minute. A sustained chord and a 300 ms delay both
  lost. The vault's visible lamps reduced the 1,296 possible answers
  to 132, 10, 2 and 1 before the winning guess. Only one letter changed
  between a last-turn win and a loss.
- **Timing.** Nine games won at the scheduled check after one player
  delayed their remaining input by one, three or six ticks. All three
  Bell Tower delays left the game unfinished at that check. The
  one-tick delay later won without another press. The other two used
  up a ball. Of [169 timing combinations](../bell_timing.py) within
  six ticks of both flipper strokes, 44 won on that ball by tick
  1,009. The right stroke needed one of four offsets. These results measure one route. Human win rates remain unknown.

## Recheck the evidence

Run each command from the repository root with a built `target/debug/eng`.
The exact author guide seen by all ten is available
with `git show 3e2824b:docs/game-author.md`. The [current guide](../../../game-author.md) also
covers the two load failures, changing text, separating neighbouring
buttons, reading the final action and finishing a proof before writing
more files. [The guide check](../check_guide.py) exercises the worked
example and reloads the original failed inputs in temporary folders.

```sh
d=docs/milestones/night-4-authors
python3 -B "$d"/timing.py strict
python3 -B "$d"/openings.py strict       # exits 1, first two launches below target
python3 -B "$d"/score.py strict          # exits 1, three final tapes rejected
python3 -B "$d"/delivery.py
python3 -B "$d"/endpoints.py
python3 -B "$d"/mechanics.py             # exits 1, both balloons and first quartet
python3 -B "$d"/review_audio.py --verify
python3 -B "$d"/check_guide.py
python3 -B "$d"/bell_timing.py
```

[Window, film, sound and control checks](../README.md#first-two-launches-including-previews)
are separate. The recorded files support independent replay. They
cannot prove the identity of an author or protect against an operator
rewriting the whole archive.
