# 0096. Sound in each window

**provisional, chosen unattended**

A rule may play a note, place it in the world or change either of
two looping tracks for music and ambience. Repeat the same name to
change volume without restarting the loop. Stop with null. Changing
the name starts the next recording at its beginning. Keep the world
assets local and the rule transaction atomic.

Use the current camera as the listener, with +Y up. A positioned
recording is a mono source. Split its power between the two ears
according to horizontal direction. Reduce its amplitude by the factor
1 / sqrt(1 + (distance / 6 metres)²). A moving camera can hear a
note move after its attack. Music, ambience and simple cues keep
their stereo image and ignore camera distance.

Mix at 48 kHz on the presentation clock, 800 stereo sample frames
per tick. Preserve the start tick and fractional phase across cuts.
Share that arithmetic between film and live playback. Keep the host
authoritative for cues. Guests receive committed events and camera
changes in order on the existing local socket and mix their own
samples. A silent guest can use `--audio off` if two windows
share speakers. Neither audio hardware nor its clock feeds physics.

## Pass tests set before the first full run

- Twenty seeded pairs of real processes, with separate captures of
  what each sends to the audio device. Vary inputs, timing, position
  and levels. Check the final host hash at both ends.
- On both devices distinguish music and ambience by frequency after
  multiple loops. Require the stronger side of each off-centre
  effect to beat the other by at least 2 to 1 in amplitude. Hear
  both players' actions exactly once, hear the nearer source more
  strongly, and check that stopping the tracks leaves silence.
- Turn a listener during a sustained sound. Check phase, clipping,
  silence, replacement, independent gains and stopping across at
  least twenty starts. Retain the pre-existing window and highlight
  checks. Compare rendered sound against raw samples across seeks.
- Play a duet with three guests and record a film of the session.
  Check the encoded track and the composition as well as the events.

Undo by restoring clip playback and removing the mixer, rule
extensions and local cue stream together. Worlds using only
`sound(name)` need no edits. No new dependency.
