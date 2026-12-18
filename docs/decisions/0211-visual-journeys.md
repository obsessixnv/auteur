# 0211. Take a visual player through a full campaign

Provisional, chosen unattended.

A visitor testing a 15–30 minute game had to stop after ten minutes even when
the campaign, its [verifier](0167-whole-recordings.md) and its [film tool](0185-journey-reel.md)
could continue. Restarting at a late level loses earlier decisions. Breaking
the session also tells the visitor where the designer expects them to go.

`player-mcp --journey` keeps the same visual controls and hides the game state.
It allows up to 216,000 ticks and 1,800 replies, with both budgets supplied by
the caller. Defaults remain 3,600 ticks and 120 replies. One 30-minute test
might use one picture per second. Most games benefit from closer spacing in
fights and longer strides while exploring. A reply still advances at most
600 ticks. Time spent reading the image never advances the simulation.

The [player](../../authoring/player.py) finishes by encoding the actual duration
in the recording, validating every state from zero to the last tick, replaying
the exact controls independently and checking the original files again. The
hash of the recording covers its duration. The same two files, `take.log` and
`hashes`, can go straight to `verify-journey` and `journey-reel`. A package
check still needs an explicitly trusted executable outside the player.

Sound, full telemetry and importing editable regression cases retain their
existing budgets. Long visits can store gigabytes of pictures. The duration
limits do not promise completion within any particular disk budget. A
recording measures simulated time, which is distinct from the visitor's
wall time, attention and enjoyment.

Run `python3 -B -m unittest authoring.test_player_moves authoring.test_journey`.
The dialogue fixture spends all 1,800 replies in 108,000 ticks. A separate
native check used 181 pictures on an empty project with a single late input.
That input won at tick 107,995. All 108,001 states agreed between the visit,
the source replay and a relocated executable.
