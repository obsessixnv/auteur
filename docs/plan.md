# The plan for Auteur

Auteur is a game engine for a person and a coding agent working together.
The person, called the **director**, decides what matters and what counts
as a good result. The agent edits a text file describing the world and
writes game rules in TypeScript. It can run the game, replay a player's
inputs and ask the engine for pictures and measurements.

A **tick** is one step of the simulation. A **judge** checks a claim about
what happened, such as whether a planted foot slid. An **intent** says
what a character should achieve, such as keeping a hand on a handle.
MCP, the Model Context Protocol, is how an agent talks to a running game.
The [author guide](game-author.md) explains how to try this.

## 1. Where we stand on 2026-12-12

These are the director's scores out of 10. **Overall, about 7 as an agent
test rig and about 3 as a game engine.** These are separate judgements.

| Area | Score |
| --- | ---: |
| Determinism and replay | 9 |
| Proof that cannot be faked | 8 |
| Agent interface and guide | 7 |
| Review by the director | 6 |
| Scale and speed | 6 |
| Game-author API | 5 |
| Networking | 5 |
| Looks | 2 |
| Assets | 2 |
| Audio | 2 |
| Characters and animation | 1 |
| Played by a human | 1 |
| Shipping a game | 1 |

A replay can answer a precise question. For example, the
[scale test](milestones/night-3-report.md#12-scale-test) compared 601
states per world across three operating systems. Whether a person
enjoys playing is a different question. The [first author trial](milestones/night-3-author/README.md)
and [games](../games/) show what an agent could make and test.
The [night 3 report](milestones/night-3-report.md) also records failures.

## 2. Competitors

The director checked these on **2026-12-12**. These are the director's notes.

- Godot MCP servers such as Beckett, Open Godot MCP and Godot MCP Enhanced
  now offer deterministic playtesting, screenshots and interface checks
  on top of a complete engine.
- Open Terrain Engine is an AI-native desktop engine in development.
  An agent writes C# and verifies the result through a deterministic
  headless loop over MCP. This is the closest rival to our pitch.
- Unreal 5.8 has a first-party experimental MCP plugin.
- Unity AI has an official MCP server in open beta.

The director's conclusion is that an agent that can run and check a game
is now the baseline. They have full engines under it. We do not.

## 3. How we win

In order of importance, we aim to deliver the following.

1. **Trust.** A pass on this engine cannot be faked. Publish the attacks
   we ran so others can try them.
2. **Physical characters driven from intent.** Ask a character to carry
   a box and let its muscles, balance and contact with the floor determine
   whether it can.
3. **Sentence to playable.** Measure how often an agent turns a single
   sentence into a playable game and publish that score.
4. **Co-op play verified in one process.** Test the players together in a
   single simulation before real players join.

Looks only need to reach a standard good enough for a stylised indie game.

## 4. Work in progress on night 4

Each mission has five rungs of increasing difficulty. The [night 4
report](milestones/night-4-report.md) tracks which tests passed, which
failed and which have yet to run. The rungs below are goals.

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

## 5. Gaps outside the missions

These gaps are ranked in the director's order. Each pass test describes
the evidence a reviewer should be able to check.

### 1. Director play notes

**Gap.** While playing in a window, the director needs to pause and
speak or type a note. Save it with the tick, a snapshot and a picture.
Show it on the review page and make it available to the agent over MCP.

**Why it matters.** A bad landing can last a fraction of a second. A
developer needs the moment the director meant, even after the level
has changed.

**Pass test.** Pause twice in one session, speak one note and type the
other. Move the camera and a body between pauses. Close the program.
From both the review page and MCP, retrieve each note, its distinct
picture and tick. Replay the spoken note. Restore each snapshot and
match its state and view to that pause. Swapping the two pictures or
snapshots must fail the check.

### 2. Visual judge

**Gap.** Check pictures without an AI model for bodies that are off
screen or hidden, unreadable text at the game view, and unintended
overlap with the interface. When judgement needs an agent, state the
question and provide the pictures.

**Why it matters.** A game can calculate the right score while the
player cannot see the ball, the score or the next move.

**Pass test.** At the actual play resolution, move the target out of
frame, put a wall in front of it, reduce label size and contrast, and
cover a button. Each fault must be identified in the affected frame
and clear after repair. Vary the camera and text after authoring the
test. For an ambiguous silhouette, return a specific question with the
relevant pictures and keep the verdict open.

### 3. Play judge

**Gap.** Each game needs scripted players that report win rate, time
to finish, where they got stuck and where nothing happened for too long.

**Why it matters.** A single winning recording can conceal a level most
players cannot finish or a long wait after the outcome is inevitable.

**Pass test.** Run a capable player and a novice across a set of starts
chosen before play. Beforehand, define progress and a maximum idle time
for that game. Independently recount wins and finish times from replays.
Block a route, then introduce a wait during which scenery continues
moving. The report must locate the blocked route and give the tick range
of the wait. Repair both and show that the warnings disappear.

### 4. Levels and reuse

**Gap.** Many bodies should share a template. A game needs several
levels, transitions between them and saved progress that survives a restart.

**Why it matters.** Repeating a fix by hand in every level invites
inconsistency. Players should be able to come back where they left off.

**Pass test.** Use the same template in three levels. Change one shared
property once and verify it on every instance while preserving a local
override. Unlock the next level by playing. Exit halfway through it,
restart in a new process and finish from the saved checkpoint. A new
profile must still start in level one with later levels locked.

### 5. A game build

**Gap.** One command should produce a game folder for Windows and one
for Linux. Each folder must run without the repository or Rust toolchain.

**Why it matters.** A player needs the game, its rules, assets and controls
together. The [engine artifacts](decisions/0036-ci-artifacts.md) alone
still require a matching checkout for the examples.

**Pass test.** Copy only the output folders to clean machines of the two
systems. Disconnect them from the network and move the folders to paths
containing spaces. Launch from a different working directory, hear a
cue, see a model, win and lose using real input, then restart. Remove a
required asset and verify that the build names the missing file.

### 6. Real assets

**Gap.** Models need textures, materials and skinned meshes whose surface
deforms with the skeleton. Asset recipes need a provider interface for
outside generators.

**Why it matters.** A character's look should survive animation and
rebuilding. Changing suppliers should leave the game rules alone.

**Pass test.** Use a local test provider through the same interface.
Rebuild a textured figure from its recipe in a clean folder. Bend a
joint and compare the surface, texture landmarks and material response
under two lights. Reject missing textures and invalid bone weights.
Substitute another test provider without editing game code and verify
that the imported result changes.

**Director's decision.** Connecting a real generator requires the
director's account and explicit approval.

### 7. Internet play

**Gap.** Two computers on different networks need to play one world.

**Why it matters.** Two local windows cannot establish whether people
in different homes can finish a session together.

**Pass test.** Use separate internet connections with no shared local
network. Each player must make an independent move essential to a shared
outcome. Interrupt one connection, rejoin and finish the game. Compare
the final authoritative state and outcome on both machines with a replay
of the host's log. Retain the timing and disconnection evidence.

**Director's decision.** Steam lobbies and voice require the director's
Steam account and explicit approval.

### 8. Director's viewer

**Gap.** The director needs to fly the view around a running world and
select a body to see its values, intents and the judges watching it.

**Why it matters.** The director needs to distinguish an awkward camera
angle from a real gap between a hand and a handle.

**Pass test.** Fly behind the character while it moves. Select two
overlapping bodies in turn from different angles. Compare their IDs,
values, intents and judge readings at the same tick against independent
queries. Break a grip and see the relevant reading change live. The
simulation hashes must match a replay without the viewer.

### 9. Game feel library

**Gap.** Build camera follow and shake, easing, input buffering and
pathfinding on the author API, outside the core crates.

**Why it matters.** Authors should be able to reuse responsive controls
and motion across different games without engine changes.

**Pass test.** Use the same library in two games with different controls.
Change an obstacle during play and verify the character reroutes without
crossing it. Test presses just inside and outside the buffer window.
Measure the easing curve, camera lag and return after shake against
predeclared limits. Replays must agree. Check that the core diff is empty.

### 10. Outside users

**Gap.** Choose a licence, write a guide for people and make the first
run work on a clean machine.

**Why it matters.** New users need to know what they can reuse and be
able to play and change a game without its creator beside them.

**Pass test.** Give two newcomers clean machines and only the published
materials. Each must find the licence, explain whether they can share a
modified example, play it, change one rule and demonstrate the effect
after restarting. Record their steps and every time they need help.
Any undocumented setup or intervention fails the trial.

## 6. Rules for this plan

- Only the director may raise a score.
- Every item needs a pass test before work starts and a sceptic's
  objection before it is closed.
- Do not start anything marked **Director's decision** without the director.
