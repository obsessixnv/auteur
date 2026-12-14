# Four porters at Sonnenpass

[Build the yard](../../../../../scenes/look/yard/README.md) ·
[How the deck and the station work](../../../../decisions/0110-yard.md) ·
[Loose objects](../../../../decisions/0111-loose.md)

A gondola hangs above the freight office. The crew walk out in
staggered pairs, turn both ways and slow down. The high shot
shows the loading bays, the stairs, the ramp to the office and
the hinged red or petrol door marked 07. The same 429 bodies,
49 joints, four skinned workers, 20 loose goods and player inputs
appear in each edition. The cable car and distant trees stay fixed.

## Compare the same ten seconds

| Look and film | Measured /100 | My read /10 | Combined /100 | Capture mean ms | Warm mean ms | Warm p95 ms | Over 16.67 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Stylised](../../films/yard-stylised.mp4) | 70.48 | 8.0 | [73.33](stylised/report.md) | 39.1 | 13.142 | 19.190 | 77/600 |
| [Semi-realistic](../../films/yard-semi-realistic.mp4) | 70.26 | 7.5 | [71.68](semi-realistic/report.md) | 52.1 | 13.443 | 20.228 | 70/600 |
| [Realistic](../../films/yard-realistic.mp4) | 81.92 | 4.7 | [71.45](realistic/report.md) | 39.6 | 11.655 | 12.731 | 1/600 |

I would choose the poster for a play test. It gives the four
jackets room to move. The darker finish makes the timber convincing
but it exposes the identical faces, closed fists and evenly spaced
trees. The last look remains a material study. A high count of fine
edges rewards the fasteners and the saw-tooth ridges. It cannot say
whether the yard looks real. The three
[assessments](scores.txt) compare each film with the corresponding
proposed look using the original measurement ranges. The director
has supplied no pictures or scores for this scene.

[![Travel poster](stylised/view.png)](../../films/yard-stylised.mp4)
[![Gouache](semi-realistic/view.png)](../../films/yard-semi-realistic.mp4)
[![Daylight](realistic/view.png)](../../films/yard-realistic.mp4)

These are the actual views at tick 124, the weakest measured
poster frame. I first painted every board and every nail in the
stylised version. The floor competed with the players from above.
Grouping the planks into broad yellow bands improved measured
resemblance from [62.79](before.txt) to [70.48](print.txt).
The high frequency share dropped from 29.00% to 22.17%, still well
above the 2–9% target. The first close-up cropped a yellow sleeve.
I widened the shot. I added bright nosings and handrails to make
the height change clear in the dark version.

### What the clock counted

[Capture output](captures.txt) includes the earlier stylised deck.
Use the [last print take](print.txt) for the first row. Captures used
1280 × 720, 60 recorded frames per simulated second, the PBR path and
an RTX 3060. The game state at tick zero gives one extra frame, making
601 pictures each. The 40 ms capture budget includes setup of the
first picture. Other tests ran during capture. The semi-realistic
take exceeded that budget. Offline movie playback has its own clock.

The [timer](../../../../../crates/cli/examples/yard.rs) includes each
rule and physics update, camera placement, graphics submission, a
complete readback and state and image checks. It excludes the first
settled image, compression and display presentation. The
[warm runs](timing/summary.md) compare every state with an independent
replay and every RGBA digest with a decoded film PNG.
[Three earlier runs per look](load/summary.md) also include concurrent
CPU tests. Keep the two conditions separate. A mean under 16.67 ms
still allows late frames.

### What a sceptical director can check

*Four copies of one recorded walk could look like four players.*
The first two players use named key actions, the other two use
analogue throttle. All four have separate steering values and
footstep histories. [20 seeded takes](cast.txt) each varied all four
starts, turns, speeds and stops. All 80 workers stayed up, completed
14–15 alternating lifts and ended with both shoes down. Travel was
2.579–3.007 m. Runs omitting one player's controls held that player's
drift to 2.91 cm. All 60 neighbours reproduced their observed
measurements. The shoe lift check uses the centre of the shoe.

*A prop or a jacket might vanish at the cut without changing a hash.*
In each of the four moves, pick five seeded starts. The
[sample check](../../../../../crates/cli/examples/yard/samples.rs)
takes the real picture, changes just one player's dye to black,
measures the changed pixels and restores the original. Repeat for
each player. Require at least 250 pixels changing by 32 levels in
an RGB channel for each and margins of four pixels. A small change
in a shadow cannot satisfy that test on its own. Also restore
every byte of the picture and the original state. See
[all starts](starts.txt) and the samples in
[poster](stylised/pbr.txt), [gouache](semi-realistic/pbr.txt)
and [daylight](realistic/pbr.txt). The same check in judge mode has
[poster](stylised/judge.txt), [gouache](semi-realistic/judge.txt)
and [daylight](realistic/judge.txt) results. In each mode the 60
takes match the 20 source streams, 36,060 states in total.
An oblique view once left two cable ends hanging in the sky.
A higher ridge now covers all 2,352 tested lines of sight from
28 origins per look.

*The crew walk only on the flat deck. Can anything use those steps
or open that door?* [Independent loads](fittings.txt) rested on all
four treads and another rolled down them in order. A ball rolled
down the ramp. Twenty struck goods moved. All 400 drops landed.
The first leaf bound against the frame at 37°. The thinner one
opens to about 86° and the entire load crosses the inside face of
the wall in all 20 trials. A locked door blocks all 20 loads.
Removing the door, steps and ramp removes their effects.
[Three loads still overlapped](overlap-before.txt) the panel by
over 20 mm. The new free-body contact policy brings the worst to
4.17 mm. [The small control](touch.txt) also checks loads moving
away, restoration and active edits.

The new policy leaves [the filmed state stream](same.txt) intact.
I rebuilt each edition with it, compared all assets and inputs,
reran the seeded controls and compared every frame of the new
render against the existing captures. No character climbs a step,
carries the cargo or passes through the door in this film.
The ten-minute random player trial in A5 is still outstanding.

## Reproduce

From the repository root with the usual engine toolchain, Node,
Python 3 and FFmpeg on the path, use a fresh destination below
`target`. The timer reads each film back and refuses stale frames.
The assessment belongs to one exact fingerprint. Reassess any new
film before attaching a written mark.

```sh
cargo build --offline --locked --release -p cli --bin eng --example yard
cargo test --locked --offline -p store --test loose --test rotating -- --include-ignored --nocapture
tests=docs/milestones/night-5/round-5/yard
bash "$tests/film.sh" target/yard-check
bash "$tests/check.sh" target/yard-check
```
