# 0130. Replace a bounded interval of one player's controls

Status is provisional, chosen unattended.

A creator can capture a response to one gust without performing an entire journey. A clip replaces one seat on input ticks from `--at` through `--at + --for - 1`. Its sample clock starts at zero. Recorded actions from every other seat survive, as do the selected seat's actions outside the clip. An existing held key may therefore resume immediately. When the clip ends with the case, the usual neutral ending rule applies.

Replay the reference and the proposal independently. Check every resulting input, require identical states through the starting picture, and expose the first changed picture. Restoring controls does not rewind the world. The original expectations still judge the changed route, including any required failure or recovery.

The inspector shades the interval and labels recorded ticks. Its sample times are relative to the clip and its input ticks are absolute. No camera, tracking provider or video decoder participates in simulation.
