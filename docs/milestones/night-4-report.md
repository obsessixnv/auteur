# Night 4

| Mission | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- |
| A · A character that moves like a body | Not reached | Not reached | Not reached | Not reached | Not reached |
| B · Three playable game prototypes | Not reached | Not reached | Not reached | Not reached | Not reached |
| C · Make it look like a game | Not reached | Not reached | Not reached | Not reached | Not reached |
| D · From one sentence to a playable game | Not reached | Not reached | Not reached | Not reached | Not reached |
| E · No red left | Not reached | Not reached | Not reached | Not reached | Not reached |

Started on 13 December 2026 on `night/4`, from `night/3` at `f06d633`.
The cutoff is 09:00 Europe/Prague, 08:00 UTC. Work is local only.
Each round takes the lowest unfinished rung of A through E in that order.
A fresh critic then tests that round's changes. A pass requires evidence
and an answer to the sceptic's objection.

## Missions and rungs

### A. A character that moves like a body

Every motor has a force limit that a person of that size could produce. No rule sets a pose or moves a body part directly.

- **A1.** Stands for 30 seconds and recovers from a sideways push of 100 newtons for a quarter second.
- **A2.** Walks 10 metres on flat ground at 1 metre per second or faster and stops within half a metre of a target.
- **A3.** Turns and walks to five targets in a row, on a floor with a 10 degree slope and a 15 centimetre step.
- **A4.** Falls when hit hard, and gets back up unaided within 10 seconds, ten times out of ten.
- **A5.** Picks up a 5 kilogram box, carries it 10 metres and puts it on a table. Then two characters carry one 20 kilogram object 10 metres together.

### B. Three playable game prototypes for the director to choose from

Each is a co-op physics comedy game for two to four players, built only on the author API, and different in its main action from the other two and from every existing game in `games/`. Use Mission A's character in the prototypes as soon as rung A2 passes.

- **B1.** Each has one level, a win and a loss, and plays in a window with keyboard and controller.
- **B2.** Each plays with four players over local sockets on this machine, with all clients ending on the host's outcome.
- **B3.** Each has three levels of rising difficulty, sound, a menu, and a readable interface.
- **B4.** Each has a scripted player that can finish every level and one that fails, run 100 times, with the win rate reported.
- **B5.** Each has a 30 second highlight film cut by the engine, and a one-page pitch covering the idea in one sentence, why it is funny, and what it needs from the engine that is missing.

### C. Make it look like a game

The same world and inputs must still give identical pictures twice on this machine.

- **C1.** Shadows, and materials with colour and roughness set in the world file.
- **C2.** A sky, ambient light, and a stylised look defined in one place and applied to every world.
- **C3.** Skinned meshes, with a low-polygon humanoid made in code, bound to Mission A's character, with no gaps at the joints.
- **C4.** Particles and simple effects a rule can ask for, including dust on landing and sparks on impact.
- **C5.** 1920 by 1080 at 60 frames per second on this machine with 500 moving bodies and four characters, with the frame time reported.

### D. From one sentence to a playable game

Write ten one-sentence game briefs of different kinds. For each, start a fresh agent process that has only `docs/game-author.md` and the MCP server.

- **D1.** Three of ten produce a game that runs and can be won and lost.
- **D2.** Six of ten do.
- **D3.** Nine of ten do, and the median time from brief to first playable is reported.
- **D4.** Every place an agent stumbled is fixed in the guide or the API, and the ten are run again from scratch.
- **D5.** Ten new briefs, never seen before, reach nine of ten on the first run.

### E. No red left

- **E1.** Fix the failing three-client test at 100 milliseconds each way without loosening it.
- **E2.** Fix the two Windows process timeouts.
- **E3.** Every claim marked passed in the night 3 report is re-run by the critic. List any that do not reproduce.
- **E4.** Twenty more deliberate breaks across the whole engine. Every break is caught by a test by the end.
- **E5.** A one-hour soak with four clients, random inputs, joins and leaves, with no crash, no stuck session and memory use reported at the start and end.

## Round 1

