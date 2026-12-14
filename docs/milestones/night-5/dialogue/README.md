# Last train to the pasture · D2

Two porters, one cheese and a single first-class ticket. Which one of
them gets to ride? [Play the station](../../../../scenes/look/crossing/dispatch/README.md)
with arrows and Enter or the mouse. One person can drive the luggage
cart and another can do the talking on the same keyboard.

| [Film in English](../films/pasture.mp4) | [Film in Czech](../films/pasture-cs.mp4) |
| --- | --- |
| [![Emmental asks the porters a favour](english.png)](../films/pasture.mp4) | [![Emmental asks in Czech](czech.png)](../films/pasture-cs.mp4) |

The selector moves to the passenger at the ticket counter. The
porter promises to take him home. The second player gets one chance
to catch him. Watch the highlight move, the rack tip and the cheese
settle into the cart. The music cue sounds after the catch holds
for a quarter second.

[![Carriage and luggage cart with the cheese on board](cart.png)](../films/pasture.mp4)

## Does an answer actually do anything?

*Two buttons could take the same path under different names. Even a
different score would prove very little.* [The station rule](../../../../scenes/look/crossing/dispatch/rules/station.ts)
reads a value chosen in the [dialogue](../../../../scenes/look/crossing/dispatch/dispatch.dialogue)
on that very step. It tilts the rack or takes it up the lift.
The wheel rolls under gravity. We measured its position at every
tick and required 15 consecutive ticks of contact near the middle
of the cart to claim a catch. Sending the cart the wrong way or
leaving it where it started must turn a successful journey into
a fall.

| Ending | Held | What happened to the wheel |
| --- | ---: | --- |
| Pasture | 20/20 | Landed in the right cart, X from 5.492 to 5.593 m. |
| Fondue | 20/20 | Landed in the left cart, X from −5.593 to −5.509 m. |
| Summit | 20/20 | Rose to Y between 8.498 and 8.574 m on the platform. |
| Valley | 20/20 | Fell below −11.2 m with no driver in ten games and reversed steering in ten more. |

[All runs](trials.tsv) cover 60,094 state rows and 30 distinct routes.
64 returned to the inspector before deciding. Each of the 18 links
was taken at least four times. First rehearsals caught two copies of
a camera and a hidden landscape collider that could prop up a miss.
We kept a single view and fitted the distant rock colliders below
the track. The train, rack and cart are staged pieces. The wheel
uses a ball collider. This is a story and controls example.

## What survives a translation?

[The author guide](../../../game-author.md#letting-a-player-answer)
explains input capture, values and replay. The [English](../../../../scenes/look/crossing/dispatch/dispatch.strings)
and [Czech](../../../../scenes/look/crossing/dispatch/cs.strings)
files supply every line, speaker and answer. Even the lettering
on the coach, the year and the number come from [strings](../../../../scenes/look/crossing/carriage.strings).
These three signs change when rebuilding the local models.
The [sign trial](signs.txt) reproduced all nine original maps and
produced 180 distinct variant maps from 20 other names and numbers.

- [Process tests](tests.txt) calculated the expected world hashes
  independently. All 836 matched over 20 pairs of routes, including
  different players, pointer edges, held buttons, keyboard controls
  and loops. All 20 translations worked. Removing a string on a
  branch the player never takes failed all 20 loads. All 223 seek
  rows matched. All 24 mid-answer snapshot restores held across
  different solver epoch lengths.
- A five-pixel change over a lowercase i failed the original
  six-pixel accent test. The acute and grave now have more ink.
  The final mesh has 181 distinct glyphs including space. 24/24
  long layouts fit with minimum nominal contrast 10.02 to 1 before
  tone mapping. This is a limited Latin alphabet. The loader
  refuses unsupported characters.
- [Pixel tests](panels.txt) changed the language on 20 scenes,
  then removed only the accent marks. Both changes registered
  separately in the speaker, question and every answer in every
  picture tested. All 185 frames after a seek matched the original
  PNGs exactly. The panel left no ink behind when dismissed.
- [Twenty real muted windows](windows.txt) agreed with both the
  original and the replay on 265/265 state and input rows. The
  scripted inputs went through the normal window update. There
  was no person at the keyboard.
- [20 more station games](rides.txt) sought to a point 31 ticks
  before the answer. Each real muted window started in Czech and
  recorded the complete input, including the prefix. Replaying in
  English reproduced 6,240/6,240 visible state and input rows and
  all 20 outcomes. The complete replays covered 14,570 rows.
- [First film checks](film.txt) compared 961 pictures in each language.
  Only the 631 with visible dialogue differed. Stereo WAV bytes,
  game states and event traces matched exactly. The same film
  overran the 40 ms proof budget at 43.4 and 55.4 ms per picture
  during concurrent window and graphics tests. These are capture
  costs. The 16-second movies play at 60 frames per second.
  [A repeat before review](repeat.txt) reproduced both MP4s,
  traces and soundtracks byte for byte. It took 44.6 and 51.6 ms
  per proof picture. Both still exceeded budget.

## What the critic broke

*If a wall hides the question, should the game still sell a ticket?*
[These views](../round-2/overlay.md) lost the question while keeping
its click area. The new camera keeps both rows above the scene. The
[translation test](../round-2/panels.txt) passed again on 20/20
scenes, covering 265 states. The [agent comparison](../round-2/agent-dialogue/README.md)
also checks that live, MCP and review show the same conversation
that the players saw.

*I followed the earlier prompt and lost the cheese.* Steering too
soon meant the panel captured the driver's key. The new prompt
says to release the key and press again once the choices vanish.
The [240 trials](../round-2/steering.txt) covered both directions.
No steering, reversed steering, holding from before the answer,
or starting on the tick of the answer all missed, 40/40 each.
Releasing and trying again caught 40/40. Steering after the answer
caught another 40/40. The [original routes](../round-2/routes.txt)
still reached all 80 expected endings. The pictures at the top
now show the instructions and the catch at ticks 570 and 895.

The revised films above come from a [new recording](../round-2/dispatch-a.txt).
A [repeat with the settling fix](../round-2/dispatch-b.txt)
matched [all 1,922 pictures](../round-2/takes.txt) and both encoded
movies. As before, only 631 pictures differed between languages.
Both stereo tracks, hashes and traces matched. These four runs
took 68.3, 98.2, 90.7 and 94.4 ms per picture under shared load.
All exceeded the 40 ms capture budget.

## Repeat from the repository root

Use fresh output directories. Film and panel tests use FFmpeg. The
window tests need a display. They request neither sound nor a pad.

```sh
cargo build --locked --workspace --bin eng
cargo test --locked --workspace --lib -- controls:: subtitle:: dialogue:: timeline:: --nocapture
RUST_TEST_THREADS=1 cargo test --locked --workspace --test dialogue --test timeline -- --nocapture
d=docs/milestones/night-5/dialogue
python3 -B scenes/look/crossing/dispatch/trials.py --out target/dispatch-check --jobs 3
python3 -B "$d/panels.py" --jobs 3
python3 -B "$d/panels.py" --windows
python3 -B "$d/rides.py" --jobs 3
timeout 360 python3 -B "$d/signs.py"
bash "$d/films.sh"
# Run films.sh again and use the two folders it printed.
python3 -B "$d/../round-2/takes.py" FIRST SECOND
```

[Decision 0099](../../../decisions/0099-dialogue.md) is provisional,
chosen unattended. Omit `--dialogue` and `--strings` to undo. No new
dependencies or external generation jobs.
