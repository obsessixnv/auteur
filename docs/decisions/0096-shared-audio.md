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

## Timing in a local session

The first pair played the music in fragments. An unfocused window
could stall both the input exchange and the sound supply. Give each
window one session thread. Keep input order and the three-tick lead.
Transfer all click and text edges since the last update, and hand the
most recent pose to the renderer. The exact final pose waits for a
display acknowledgement. Do not send the host a receipt before that
frame has been presented to the window.

Separating only the clocks left a guest twelve ticks short during
shader startup. Feed the player directly from the session. Reserve
eight ticks for jitter and queue up to 24. A stopped output device
cannot block the simulation. A full device queue drops new audio.
Allow up to one second for the final samples to drain. The same
mixer renders the selected interval for a film without a device.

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

## Live session sound

The independent critic caught silent agent previews and a check
that missed an extra strike as the score stopped. Run the existing
mixer on each committed live or MCP tick, with rendering only on
a film command. Preserve the phase across commands. A fork or a
successful rule or sound change clears active voices. Rejected edits
leave playback alone. A clip in a world with a sound bank includes
a stereo track, even when the expected output is silence. Check
all notes near the stop against the recorded output.

This is provisional, chosen unattended. To undo, move `mcp::mix`
back into the CLI and remove audio generation from session films.
