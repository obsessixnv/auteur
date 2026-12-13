# E1 · Sound at every seat

[Play Sonnenpass](../../../../scenes/echo/README.md) · [Watch the four-window take](../films/sonnenpass.mp4) · [Controls and audio API](../../../game-author.md#sound) · [Decision and pass tests](../../../decisions/0096-shared-audio.md)

Two players ring a pair of bells above a mountain lake. The other
two seats listen. A low and a high part follow the two players'
timing. There are ten pitched samples, a six-second waltz and an
eight-second recording of wind and birds. All are synthesised in
the repository. No service calls, new dependencies or fees.

![The red and blue bells on either side of the passing gondola](look/preview.png)

## Could the guest have been silent?

The original guest explicitly disabled audio. A shared hash proves
nothing about either person's speakers. Each process now has a
separate output. On this Linux machine, each window ran against a
separate ALSA file device with a paced stereo reader. I compared
samples leaving each actual game process, with no sound sent to
the desk speakers. This checks the device boundary. It cannot
establish human comfort, perceived latency or the acoustics of a room.

| Probe | Held | Weakest side ratio | Weakest near to far ratio |
| --- | ---: | ---: | ---: |
| [Two windows, seeds 44121–44140](seeds.txt) | 20/20 sessions, 40 outputs | 5.193 | 2.736 |
| [Four windows, seeds 44161–44180](four.txt) | 20/20 sessions, 80 outputs | 5.676 | 2.699 |

Both players pressed their own buttons. Each row gives the seed,
three strike ticks, the music stop tick, the shared final hash and
one pair of ratios per device. The position, level, strike times
and stop time vary. Each run deliberately ends in the same world
with three notes counted. Every window and the recorded replay
had to agree on that result.

[The test](speakers.py) checks two different continuous tones
through many loop boundaries, the actual strength of both players'
shots, the exact number and timing of attacks, near and far placement,
an independent music stop and silence after the ambience stops.
A double trigger changes the absolute level. Missing, reversed or
extra cues fail. The off-centre probes require a side ratio of two.
The real bells occupy less extreme positions and use the exact
camera calculation for their test. Either player can independently
[mute a window](muted.txt) on shared speakers.

## Two failed attempts

1. [The first capture](pilot-stalled.txt) had seven bursts of music
   at the host and six at the guest. The simulation waited for each
   window to draw before exchanging input. I moved local sockets and
   the session clock onto a dedicated thread per window. The display
   still acknowledges the final frame. The input lead stays at three.
2. [The second capture](pilot-late.txt) had 111 continuous audible
   ticks at the host but only 99 at the guest. Initial drawing could
   hold more samples than the playback queue. Feed audio directly
   from the session thread. [The same seed](pilot.txt) now plays both
   tracks in full with no interruption.

An absent or stalled output device cannot stop gameplay. Its bounded
queue can drop new audio when full. Eight ticks of initial reserve
cost about 133 ms before device buffering. A window on shared
speakers should use `--audio off` if another one is already audible.
The live mix follows the host camera. There is no wall occlusion,
binaural simulation or Doppler effect.

## The recorded performance

[Inputs](concert.log) · [Cues](concert-cues.txt) · [Four independent outputs](concert.txt) · [Highlight](cut.txt) · [Twenty further takes](taps.txt)

Four processes and the undrawn replay ended at tick 720 with hash
`52a57d6ec6d26930`. A separate [Python mix](concert.py) reconstructed
all 576,800 stereo frames exactly from the original WAVs, cue positions
and listener. The two players made 17 and 18 strikes with five together.
The stronger channel on each isolated bell was 1.634 to 1.695 times
the other. [Twenty performances](taps.py) varied the two players'
button edges independently. The 700 resulting attacks matched.

Each device comparison allows a single starting offset shared by both
channels. It compares all 120 tenths of a second on both sides. The
lowest correlation was 0.998785 across the four devices and 0.998131
after AAC encoding. The highlight selected pictures 421 through 720.
All 300 pictures and 240,000 stereo frames matched the uncut interval.

The 720p film averaged **43.8 ms** per picture, over the 40 ms
budget. The [visual comparison](look/report.md) against the stylised
proposal scored 69.23/100 including [my assessment](look/assessment.md).
The forest and the bell ornaments compete for detail. This is an
agent comparison against a working brief. The director has supplied
no reference pictures.

## Reproduce

From the repository root with a display, Python 3, ALSA and FFmpeg.
Use a fresh output directory for each capture. All commands here
leave the workstation speakers silent.

```sh
cargo build --locked -p cli --bin eng
cargo test --locked -p script
cargo test --locked --workspace --lib -- --nocapture
cargo test --locked -p cli --bin eng -- --nocapture
python3 -B scenes/sound/check_play.py
python3 -B crates/cli/tests/shutdown.py
p=docs/milestones/night-5/sound
d=target/sonnenpass-test
python3 -B "$p/speakers.py" seeds "$d/pairs"
python3 -B "$p/speakers.py" four "$d/party"
python3 -B "$p/speakers.py" muted "$d/muted"
python3 -B "$p/taps.py" "$d/taps"
python3 -B "$p/concert.py" "$d/recording" record film check cut
target/debug/eng look docs/milestones/night-5/films/sonnenpass.mp4 --against scenes/look/stylised/brief --out "$d/look" --review "$p/look/assessment.md"
```

[Script tests](script.txt) cover rule validation and round trips.
[Workspace libraries and CLI](tests.txt) cover loop phase, fades
by level changes, source rates, stereo cancellation, camera turns,
network gaps, duplicated ticks, input transfer and a stalled device.
[The original window check](legacy.txt) still heard low, high and
both notes. All 24 process responses and exits held. [The timeline
test](seeks.txt) reproduced all 661 picture pairs and the original
film and audio digests. Both sets of 20 seeks matched. [Formatting
and Clippy](lint.txt) completed with nine older warnings elsewhere.

Decision [0096](../../../decisions/0096-shared-audio.md) is provisional,
chosen unattended. To undo, restore clip playback and remove the
extended rule outputs, mixer and local audio stream together. No
director decision needed.

## After independent review

The original check let a second, nine-tick strike through at the
music stop. The [stricter listener](../round-1/archive.txt)
accepted all 120 archived recordings. It rejected 40/40 extra
strikes and the deliberately damaged film track.

A second issue was that live and MCP film requests silently lost
the soundtrack. [Live and MCP results](../round-1/live.txt) now
show 20/20 sessions **per interface**, including earlier notes
and loops. Each produced 40 active clips and three silent resets.
All 275,200 stereo sample frames per interface agreed with an
independent mix. Minimum correlation after AAC encoding was
0.989175. Neither test sends audio to speakers.

```sh
p=docs/milestones/night-5/sound
python3 -B "$p/speakers.py" archive target/night5-codex/audio
python3 -B "$p/live.py" target/live-sound live
python3 -B "$p/live.py" target/mcp-sound mcp
```

For the archive command supply a directory containing the `seeds`
and `four` recordings made by the two window tests above. Use
fresh directories for the other two commands.
