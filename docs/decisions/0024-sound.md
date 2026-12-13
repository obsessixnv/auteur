# 0024. Named PCM sounds at rule ticks

**provisional, chosen unattended**

A world binds `sound.name` to a local 16-bit PCM WAV up to 16 MiB,
one or two channels, 8 to 96 kHz. A rule calls `world.sound("name")`.
The scheduler commits all commands before it publishes any sounds. The
tick on the request is the input tick seen by the rule. Simultaneous
requests play in order with independent cursors. No audio state, clock
or device reaches the kernel or changes a hash.

Windowless commands emit `sound TICK NAME`. A review reports each side
and keeps the cues in its record. Old scenes and snapshots do not contain
a sound bank. When resumed with rules they can still list future named
events. No past sounds are replayed on restore.

Only the play or host window with sounds opens Bevy's audio output. There
is one device for both local players. The WAV decoder feature would require
codec packages absent offline. A small PCM reader feeds Bevy's approved
audio feature through its Decodable interface. Linux builds need ALSA
headers. The test captures ALSA samples on a pipe with a silent sink.

Undo by replacing the reader in `store::sound`, the device adapter in
`render::sound` or the routing in `play::together`. Keep rule transactions
and their output order independent of the device.
