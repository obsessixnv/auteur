# 0010: Two peers: the host owns the state, the client predicts

Status: **replaced by [0014](0014-host-sends-state.md) on 2026-12-11** by the director's decision ("the host sends state"). Kept as the record of what was built first and why it was left. Before that: **the model was decided by the director on 2026-12-10** ("one host owns the state, with prediction for the local player"). How it is built is recorded here; three choices in it are mine and are marked **for the director**. Date: 2026-12-10.

## What is built (`crates/net`)

Both peers run the same kernel. The kernel is deterministic (M1, T1 to T4), so two peers that apply the same inputs at the same ticks have the same world, bit for bit.

- **The host** runs one tick per frame. It decides which input is applied at which tick. After every tick it says: the tick, the input it applied, the hash of its world, and the events of that tick.
- **The client** runs its own kernel **ahead** of the newest tick it has heard of from the host, and applies its own inputs at once. This is the prediction: the local player's body moves in the frame the input is made. Each input is sent to the host with the tick it is for.
- **Confirmation.** For every tick the host reports, the client compares the host's input, hash and events with what it had itself for that tick. Equal: the tick is confirmed. Not equal: the client was wrong.
- **When the client is wrong, the host's state stands.** The client throws its own world away and asks for the state. The host makes its world a cold fork of itself (decision 0002) and sends that as a snapshot; the client restores it. Both then hold the same cold-built world and are bit-equal again.
- **A late joiner** gets state from the host in exactly this way. There is no other way to join.
- **An event** is two dynamic bodies beginning to touch, found by each peer in its own world with the same code. The peers agree on an event when both have it at the same tick with the same bodies.

How far ahead the client runs: `2 * lag + 4` ticks past the newest tick heard of. That news is `lag` frames old and an input needs `lag` frames more; the 4 covers the frames Lightyear and the order of work inside a frame can add.

## How Lightyear 0.31 is used

Only its **link, connection and message layers**: each peer has a small Bevy app of its own with `ClientPlugins` or `ServerPlugins`, joined by Lightyear's in-memory channel (`CrossbeamIo::new_pair`), with `RawClient` and `RawServer` and one ordered reliable channel. A message is one `String`: a line of text. Cargo features: `std`, `client`, `server`, `crossbeam`, `raw_connection`; replication, prediction and interpolation are off.

**For the director (1): Lightyear's own replication and prediction are not used.** Reasons:

- Our state is in kernels, apart from any app Lightyear runs in. Lightyear replicates components of the app it is added to. Putting Lightyear into the kernel's app would put a clock, a task pool and its schedules into the simulation (invariant 3).
- Lightyear's prediction works by rolling components back and running ticks again. Avian's solver state cannot be rolled back (decision 0002), so the result would not be exact.
- With a deterministic kernel, hashes of whole worlds can be compared, which is a stronger check than comparing replicated components.

The cost: prediction, confirmation and resync are about 300 lines of our own, and Lightyear's lobby-free transports (UDP, WebTransport, Steam) still fit under the same `link::End`.

## How the lag is simulated

**For the director (2): the lag is waited out above Lightyear, not inside it.** Every line carries the frame it was sent in, and the receiving end holds it until 12 frames later. A frame stands for 1/60 s, so 12 frames are 200 ms, exactly, in every run. Lightyear itself brings a line in one or two frames.

Lightyear has a link conditioner that delays packets, but it reads the machine's clock (`std::time::Instant`), not Bevy's time, so a test that steps frames as fast as it can would get a lag of many frames that changes from run to run. Rejected for that reason. Delaying the raw packets under Lightyear with our own channel would also be exact, but needs `crossbeam-channel` and `bytes` as direct dependencies, which are not in section 3 of AGENTS.md. If the director approves those two, the delay can move below Lightyear.

**For the director (3): "200 ms of simulated lag" is taken as 200 ms each way**, so 400 ms there and back. This is the harder reading.

## Rejected

- **The host sends body state every tick and the client shows it.** Agreement would then be true by construction and prove nothing, and a client world built from body state alone is never equal to the host's (decision 0002).
- **Rebuilding the client's world from the host's state on every tick and running the unconfirmed inputs again.** A cold build each tick: slow, and the world would jolt all the time.
- **serde for messages.** Lightyear needs a message type that is `Serialize`; `String` is. A message type of our own would need `serde` as a direct dependency.

## Limits

- One client. The kernel takes one input per tick for every input-driven body, so two peers cannot yet each drive a body of their own. That needs inputs per body in the kernel, which is a change to M1's input log.
- Inputs made while the client waits for the host's state are lost.
- When any client is wrong, the host's world is cold-forked: every peer's world jolts, and judges take no numbers for 30 ticks.
- The lead is a fixed number from a known lag. Nothing measures the lag or adapts to it.
- The link loses nothing and has no jitter. Lost packets are Lightyear's to resend; this was not tested.
- Both peers ran in one process on one machine. Two machines rest on T4 (same hashes on Linux, Windows and macOS).
- Agreement was shown for contact events. Nothing else is an event yet.
