# 0014: Networking: the host sends state

Status: **built** (item 4 of the director's second list). Replaces [0010](0010-m5-network-design.md). Date: 2026-12-11.

The director decided: *the host simulates, clients show the host's world smoothed, and each client predicts only its own body. The run-ahead design in decision 0010 is replaced. Keep whole-world hash comparison as a debug check only.* How it is done is recorded here.

## Who does what

| | Host | Client |
| --- | --- | --- |
| Runs the rules | yes | no |
| Simulates the world | yes | no: only its own body, against the rest held still |
| Decides events and the outcome | yes | no: it is told |
| Sends | the state of every moving body, every tick | what its player holds, every tick |

A client needs neither the rule files nor the same machine arithmetic as the host. Nothing a client computes is ever sent to the host except its player's actions, so a client that is wrong cannot change the host's world.

## Two kinds of message

Both go through Lightyear's link, connection and message layers (as in 0010; its replication, prediction and interpolation are still not used, because the state is in the kernel, not in a Bevy world of Lightyear's).

- **Fast**: may be lost, may come out of order. State and inputs. A newer one replaces an older one.
- **Sure**: comes once and in order. The world at join, changes of what the world is made of, events, leaving.

| From | Kind | Line | Meaning |
| --- | --- | --- | --- |
| client | sure | `join` | asks for the world |
| host | sure | `you P B` | you are player `P`; you drive body `B` (0: none) |
| host | sure | `world T` and a scene | the whole world at tick `T` |
| host | sure | `edit ...` | a change of what the world is made of: a body added or removed, a shape, a value, a view, the outcome |
| host | sure | `event T A B` | bodies `A` and `B` began to touch at tick `T` |
| host | fast | `st T S N ...` | tick `T`; the last of your inputs used is number `S`; then `N` bodies: ID, position, rotation, velocity, angular velocity |
| client | fast | `in S N a\|b\|...` | my inputs number `S - N + 1` to `S`, oldest first |
| client | sure | `leave` | I am going |

## Inputs

A client numbers the input of each of its frames and sends the last six with every packet, so a packet that is lost costs nothing unless six in a row are lost. The host keeps them in a queue per player and uses one per tick. If the next one is not there in time, the host uses the last one again: what is held stays held. The host keeps a queue of three inputs before it starts, so that jitter does not empty it.

The host gives every input the player number of the peer it came from. A client cannot hold actions for another player.

## What a client shows

**Other bodies** are shown as the host had them, a little in the past. The client keeps the states it was sent and shows the world at `newest tick heard - 5`. Between two states it draws a straight line (for rotation, the shorter arc). A lost state is a longer line between its neighbours. If nothing has come for long enough, the bodies stand still: a client never guesses where another body went.

**Its own body** is shown where it will be. The client has a small world of its own for this: the host's world, with every other body fixed where the host last had it. On every state from the host, the client puts its body where the host says it was after input `S` and runs the inputs after `S` again. This is the prediction. Because other bodies are fixed in it, the client predicts its own body only.

When the host's state shows the prediction was wrong, the shown body does not jump. The difference is kept as an offset, and 0.85 of it is kept each frame (half is gone in about 4 frames). An offset of more than 3 m is not smoothed: the body is shown where the prediction is.

A body is "its own" if the world gives it to that player (`driven` with `player n`, decision 0013). A body that only rules move is not predicted, because a client has no rules; it is shown like any other.

## Joining and leaving

A peer may join at any tick. It is sent the world as it is, and from then on states. Nothing in the host's world waits for it.

A peer that leaves says so. A peer that has sent nothing for three seconds is taken as gone. In both cases the host lets go of everything that player held and stops sending to it. Its body stays in the world.

## The hash check, for debugging only

The host can keep a record: for every tick the input and edits it applied and the hash of its world after. `net::check` runs a fresh kernel through that record and compares every hash. It answers one question: did the host's world come from its inputs alone? It is not sent over the network and no client compares hashes.

## The test link

Lag, jitter and loss are made in front of Lightyear's in-memory channel by `net::Line`, from a seed, so every run is the same:

- lag: every message is held 12 frames (200 ms) each way;
- jitter: and 0 to 3 frames more (up to 50 ms), chosen per message;
- loss: 5 of 100 fast messages are thrown away. A sure message cannot be lost; when the draw says "lost", it comes one resend later (twice the lag and 6 frames) and holds back the sure messages after it, as a channel that resends does.

## Tolerances, and what was measured

`crates/net/tests/m5.rs`: one host and three clients on the test link, 900 frames, one client joining at frame 240 and one leaving at 480. Distances are between what a client shows and what the host had at the tick shown.

| What | Limit | Measured |
| --- | --- | --- |
| Another body, as shown 5 ticks behind the newest state | 0.05 m | 0.0095 m |
| A client's own body, nothing moving within 2 m in the last 90 ticks | 0.05 m | 0.035 m |
| Its own body near a moving body | 1.25 m | 1.05 m |
| Its own body in the 90 ticks after the host's world shoves it | 1.5 m | 0.71 m |
| The same on a link with no lag and no loss | | 0.0001 m |
| Hashes of the host's world with and without a peer that sends what it must not | equal | equal |

The third row is the price of the design: where two players' bodies meet, each client predicts against the other as it was a round trip ago.

## Rejected

- **Lightyear's replication, prediction and interpolation.** They copy components of a Bevy world. The engine's state is in the kernel, whose world must not hold network types (invariants 1 and 3). The link and message layers are used.
- **Run-ahead with rollback of the whole world (0010).** Every client had to run the rules and reach the same bits as the host. One difference in arithmetic made a client ask for the whole world again.
- **Predicting other bodies.** They are shown in the past instead. A guess that is wrong shows as a jump; lateness of 0.3 s does not.
- **States sent as changes from the last acknowledged state.** Smaller, and needed for large worlds. Not needed for the test; see limits.

## Limits

- Every state holds every moving body. At about 100 bytes per body in text, a world of 100 moving bodies is 10 kB per client per tick. Changes only, a binary form (serde and bytes are approved) and a lower rate are the next steps when a game needs them.
- Bodies pushed by rules for a player are not predicted; that player sees their body 0.4 s late at 200 ms lag.
- A client predicts against other bodies as they were one round trip ago. Where two players' bodies meet, a prediction can be wrong until the host's state arrives; the offset hides the correction.
- The host is trusted. Nothing checks it.
- Voice and the lobby are in 0011 and unchanged.
