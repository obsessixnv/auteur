# 0223. Check what followed a press in a campaign

A first-time player reported that two healing attempts seemed to disappear.
The recording contained 13 presses. The game used an action code for
lifting a bottle and a separate counter for completing a drink. The
distinction mattered.

## Decision

`input-check` replays the original controls at 60 Hz. For each raw button
press it inspects consecutive states until the expected field changes,
the requested value is reached or the observation window closes. Input
N leads to picture N+1. A seat holding a button at the handoff does not
press it again. A new press closes an earlier unanswered window. A level
transition, including a restart, prevents a reset from counting as a
response. A field that was already at its target is recorded separately.

Playtests and window recordings must match every reference state, including
the prefix before the first requested input. A project case has no reference
and claims no matches. The command keeps totals for every event and bounded
examples in two groups. See the [usage notes](../../authoring/AGENT.md#investigate-a-missed-button-press).

A rising counter could have a different cause. An observed action could
have been queued earlier. Check the surrounding pictures, the reported
values and the rules before changing gameplay.

## Cost

The campaign runner already knows the hash of each picture. With
`--trace FILE --watch name,other` it keeps that hash, both clocks, the level,
raw input and only the requested values present in that level. Use
`--watch -` for the same columns with an empty values field. The selection
allows 24 distinct value names and excludes detail and physics reports.
Full traces retain their previous format.

`playtime` and `input-check` share this reader. Stream through an inherited
pipe where supported. Elsewhere spool the trace in a temporary directory.
A pinned engine that rejects the unknown option can supply a full trace
instead. Other errors still fail the command.

## Check

On the second build of *The Last Sounding*, we compared the following
selection to a full trace of the same first visit.

```text
mode,f0_act,f0_t,stamina,bottles,cool,pain,f0_hp,heals,casts,queue,buffer,freeze,aim,ui_alert,ui_hint,guard,clean
```

All 37,216 states matched the original recording. The same decoded columns
matched byte for byte. The trace shrank from 399,553,137 to 7,966,340 bytes.
The test exercised the same simulation in both runs. Concurrent elapsed
times of 45 and 48 seconds do not establish a speed advantage.

Twelve presses began the drink immediately. Eleven completed after 56 ticks.
At input 3,623 a request expired during recovery from a hit. At 26,015 the
drink began and the player took damage before completing it. Both bottles
remained. This evidence describes the earlier game. Later builds changed
the recovery window and the feedback on interruption.
