# 0025. Measuring simulation, drawing and the link

**provisional, chosen unattended**

`eng profile` counts fixed simulation ticks over three fresh runs and
reports the median. Each run includes log lookup, rule execution and
physics. Setup, type checking and hashing are outside that interval.
A separate replay ranks the existing Avian timers and complete script
dispatch including its transaction. The renderer gets one more replay.
All final hashes must be identical. Timing never drives a tick.

Measure the first world view at 640×360. Use a fixed perspective when
an old scene has no view. Warm up to stable pixels, then time one stage
update, draw and synchronous readback for each sample. Spread samples
uniformly through each run. Film encoding and convergence checks have
their own cost. The two budgets are distinct.

Count bytes where Lightyear hands packets to the in-memory link,
including headers, fragmentation, ACKs and other control packets.
Artificial loss runs upstream of that point. Count submitted payloads
including simulated losses separately. Divide each direction by
connected simulation seconds, including join and drain traffic in its
total. No IP, TCP or Ethernet overhead is estimated.

Undo by removing the profile subcommand and the link observer. Neither
controls simulation steps, inputs, packets or presentation.
