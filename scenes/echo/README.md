# Sonnenpass

Play an eight-bar Alpine waltz with a friend. The red bell on the left
plays the low part. The turquoise bell on the right answers it. Trade
short phrases and try ringing together as the gondola crosses the dial.

Run these commands from the repository root with [eng](../../README.md)
built and the rule compiler installed.

## Play

On one keyboard, **Space** rings P1 and **Enter** rings P2. Release and
tap again to strike another note. Each end of the metronome's swing
marks a beat. Crossing the centre marks an eighth note.

```sh
target/debug/eng play scenes/echo/game.world --rules scenes/echo/rules
```

For two local windows, start the host first and run the second command
in another terminal. Each window uses **Space** or the controller's
**south button** for its own bell. Keep keyboard focus on the host
and use controller 0 for the guest. If both windows use the same
speakers, add `--audio off` to the guest command.

```sh
target/debug/eng host scenes/echo/game.world --rules scenes/echo/rules
target/debug/eng join
```

The [rule](rules/peal.ts) chooses the pitch of the nearest eighth note
at 120 beats per minute. A press sounds immediately. Holding the key
sustains no extra strikes. With both players silent, the zither, bass,
drum, wind and finches continue. Each refrain lasts 720 ticks and
play continues until Escape.

## Replay the duet

```sh
target/debug/eng film scenes/echo/game.world --rules scenes/echo/rules --inputs scenes/echo/duet.log --ticks 720 --size 1280x720 --out target/sonnenpass
```

The [duet](duet.log) has 17 low and 18 high strikes. Five are together.
The first low note starts on picture 16, the first high note on 91 and
the last octave on 661. A rule running at tick T first affects picture
T+1. Including the opening picture, the film has 721 pictures. The
stereo mix is in `target/sonnenpass/timeline.wav`. With FFmpeg the
directory also contains `film.mp4`.

To replay the same taps across local windows, use these commands
instead of the live controls. Each log contains local player 1. The
host assigns the guest to seat 2 and records the admitted inputs.

```sh
target/debug/eng host scenes/echo/game.world --rules scenes/echo/rules --for 720 --inputs scenes/echo/host.log --record target/sonnenpass.log
target/debug/eng join --inputs scenes/echo/guest.log
```

## Local recipes

Both generators use the Python 3 standard library with no service
calls or fees. Run them in order to regenerate the checked-in assets,
world and input logs. Playback only reads the results.

```sh
python3 -B scenes/echo/music.py
python3 -B scenes/echo/build.py
```

| Provider | Seed | Prompt and output | Cost |
| --- | ---: | --- | ---: |
| [Python fixture](build.py) | 50520 | Two enamel bells and a brass metronome over a mountain lake. The [24 glTF meshes](models/) each have a sibling recipe with a prompt, scale and triangle budget. Nine PNG maps include the two painted bell patterns. The landscape and lift reuse the [First Lift builder](../look/stylised/build.py). | 0 |
| [Python fixture](music.py) | 50521 | Four bars of plucked strings, bass and brushed drum in three. The stereo music loops every six seconds. Ten mono bell pitches from D4 to F sharp 5 have split resonances and four reflected arrivals. | 0 |
| [Python fixture](music.py) | 50522 | Two independent bands of mountain wind and answering finches. The stereo ambience loops every eight seconds. | 0 |

All [twelve recordings](wav/) are 24 kHz, 16-bit PCM. The two loops
start once. Only a tap emits a positioned sound, at the moving bell's
shoulder. The clapper, sparks and flying note share that strike. The
[window and film mixer](../../docs/decisions/0096-shared-audio.md)
places it relative to the camera. The metronome and the bells are
animated props. The timing comes from the players' recorded inputs.
