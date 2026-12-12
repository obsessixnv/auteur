# 0030. Pointer and controls

**provisional, chosen unattended**

A window has a logical 640 × 360 screen with the origin at top left.
Each dimension scales separately on resize. The same coordinates drive
hit testing and a mesh just in front of the camera in play and films.
Its glyphs come from the existing 5 by 7 alphabet.

`render::WindowInput` reads ordered window events into a bounded queue
of 256 clicks or characters. A tick consumes one click at its original
position or up to 16 characters, stopping on Enter. Pointer position,
presence and the held primary button are ordinary actions. Clicks and
text are one-tick actions. A guest input gap clears these pulses.
Only a focused field takes keyboard text. An Enter used to finish
typing stays muted as a shortcut until released. Escape still quits.

Rules name a button or field on every tick it remains visible. Omission
dismisses it. A control belongs to one player, defaults to player 1 and
uses a unique name. One field can hold focus per player. Responses are
immediate, edits commit with the other rule commands. A field fits 64
Unicode scalar values, including ones without a display glyph. Control
data travels as a scene edit and participates in the state hash, so
focus and text survive snapshots and reconnects. Text is plain game
data and can appear in the input recording.

Undo by reverting the controls and menu changes together. Old action
logs and worlds without controls need no conversion.
