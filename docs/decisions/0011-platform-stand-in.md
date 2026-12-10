# 0011: Lobby and voice behind one module, against a local stand-in

Status: **groundwork for M6, built without an account** (item l of the director's list). Nothing here has touched Steam: no account, no SDK, no request to any Steam address. Three choices are mine and are marked **for the director**. Date: 2026-12-10.

## What is built (`crates/net`)

- **`platform`** is the one module that knows a platform exists. It has the trait `Platform` and one implementation, `Local`.
- **`room`** is the lobby and voice code. It is written against the trait only and does not name `Local`.

`Platform` asks for what a room needs and no more:

| Need | Calls |
| --- | --- |
| A lobby with seats and one owner | `create_lobby`, `join_lobby`, `leave_lobby`, `lobby` |
| Bytes to one player of the same lobby, on one of two channels | `send`, `receive` |
| Voice as compressed frames | `voice_capture`, `voice_read`, `voice_decode` |

The two channels differ in what they promise. On `Game`, every message arrives once and in order. On `Voice`, a message may be lost.

`Local` is the stand-in. Every player made from one `Hub` can meet the others; all of them are in one process. A test can tell the hub to lose every n-th voice message. When the owner of a lobby leaves, the member who joined first becomes the owner.

`Room` gives the game:

- `open` and `join`, with four seats; `lobby`, `is_host`, `leave`.
- Lines of text to one member or to all (`send`, `send_all`, `lines`). These are the lines that `Host` and `Client` of decision 0010 exchange.
- Voice: `talk(on)`, and `voice_frame()` once per 20 ms. It sends what this player spoke, takes in what arrived, and returns one frame per speaker to play now. `mix` adds the frames of several speakers.

## How voice is handled

A frame is 20 ms: 320 samples at 16 000 per second, one channel. Each speaker numbers its frames. A listener holds two frames of a speaker (40 ms) before it plays the first, then plays one per call. If a frame's turn comes and it has not arrived while later ones have, the listener plays silence in its place and counts it as lost. A frame that arrives after its turn, or twice, is dropped and counted as late. When nothing of a speaker waits, the speaker has stopped, and the next frames gather again before they are played.

The stand-in's voice format is one byte per sample on a logarithmic scale (the mu-law of telephone lines), written in the module. It stands in for whatever format the real platform uses: a room only passes the bytes on and asks the platform to decode them.

## Measured

`cargo test -p net --test platform --lib`, on this machine:

| Test | Tolerance or budget | Measured |
| --- | --- | --- |
| Four seats; the fifth player is refused | exact | members 1 2 3 4, owner 1; the fifth gets "lobby 1 is full: all 4 seats are taken" |
| 100 lines to all and 100 to one, while every second voice message is lost | every line once, in order | all 400 arrived once, in order |
| The host leaves | exact | owner becomes player 2 for all three; lines go on; the free seat can be taken; an empty lobby is gone |
| One second of a 440 Hz tone to three listeners | all 50 frames heard, none lost; signal over error at least 30 dB; pitch within 2 Hz; half of the voice steps under 2 ms | 50 heard, 0 lost, 39.6 dB, 439 Hz; median step 1.1 µs, longest 5.3 µs |
| Every 7th voice frame lost | exact: 43 heard, 7 lost, silence in the 7 places, the rest sample for sample | 43 heard, 7 lost, 50 frames played |
| Microphone off | nothing sent, counts stay 0 | nothing sent, counts 0 |
| Two speakers at once (300 Hz and 700 Hz) | each alone at least 30 dB and within 2 Hz; the mix is the exact sum | 36.2 dB each, 298 Hz and 698 Hz; the mix is the sum |
| The voice format, all 65 536 sample values | error at most 1/16 of the sample plus 4 | holds |

The time budget is two thousand times the measured cost; it is there to catch a mistake of kind, not to tune.

## For the director

1. **The trait was written from what such a service is known to offer, not from Steam's documentation**, because the instruction was not to contact Steam. The shape (lobby with an owner, messages to a player, voice the platform captures and decodes) should fit, but the first task of M6 is to read the Steamworks documentation and correct the trait. The room and its tests then stay as they are.
2. **The Steam implementation needs a dependency that is not in section 3 of AGENTS.md** (a Steamworks binding, or Lightyear's `steam` feature, which brings one). I have added none. This is a decision for M6.
3. **Voice does not go through the deterministic kernel, and is not recorded in the input log.** It is sound for people, not state of the world (invariant 2 is about the world). A replay of a session is therefore silent.

## Rejected

- **A voice codec from a crate (Opus).** A new dependency, and on Steam the platform's own voice calls compress and decode. The stand-in needs only some format.
- **Voice frames on the reliable channel.** A frame that arrives late is of no use; resending it delays the ones after it.
- **Filling a lost frame by repeating the one before.** It sounds better than silence, but it hides the loss from a test. Silence is what is measured here; concealment can be added when a person listens.

## Limits

- Not connected to `Host` and `Client` yet: those still talk over `link::End` (Lightyear's in-memory channel). Carrying their lines through a `Room` is a small change, since both are lines of text. Left for M6, where the transport is chosen.
- When the host leaves, the lobby names a new owner, but the state of the game does not move with it. Decision 0010 has one host for the life of a session.
- The stand-in has no lag and no jitter: a voice frame is there in the same call or lost. The listener's handling of late frames is written but only a lost frame was measured.
- No microphone and no speaker. `Local::speak` stands for the microphone and the test reads the samples that would be played.
- No push-to-talk key, no volume by distance, no muting of one player. These are game rules, not groundwork.
- One process. Nothing has gone over a network.
