# Writing a game on this engine

This file is all you need to write a game. You do not need the engine's source.

A game is text files in one directory:

| File | What it holds | Who changes it |
| --- | --- | --- |
| `game.world` | the bodies, joints, intents and views of the world | you |
| `game.director` | tolerances for the judges, and values marked as fixed | the director only |
| `rules/*.ts` | the rules of the game, in TypeScript | you |
| `*.log` | recorded input, one record per tick | you |

You run the game with the `eng` program. The world is simulated at 60 ticks per second. The same files and the same input always give the same world, bit for bit.

## 1. The world file

One value per line: `owner.field value`. The owner is `world` or a stable ID (a whole number you choose; it never changes). Lines may come in any order. `#` starts a comment. Lengths are in metres, angles in radians, +Y is up.

```text
world.gravity 0 -9.81 0        # optional; this is the default

1.body static                  # static or dynamic
1.shape box 20 1 20            # box: full size along x y z.  ball: radius
1.position 0 -0.5 0            # centre of the body

10.body dynamic
10.shape ball 0.4
10.position 0 0.4 0
10.rotation 0 0 0 1            # optional: unit quaternion x y z w
10.velocity 0 0 0              # optional, metres per second
10.angular_velocity 0 0 0      # optional, radians per second

50.view 45                     # a place the world is seen from: vertical field of view in degrees
50.position 3 11 12            # where the eye is
50.target 4 0 0                # the point it looks at
```

A world needs a view only if you want pictures of it.

Joints tie two bodies together. Anchors are points in each body's own frame.

```text
20.joint revolute 2 3          # a hinge between bodies 2 and 3
20.anchor1 0.3 0.3 0
20.anchor2 0 0 -0.3
20.axis 1 0 0                  # in the frame of the first body
20.limits -2 0.1               # least and greatest angle

21.joint spherical 3 4         # a ball joint
21.anchor1 0 0 0.3
21.anchor2 0 0 -0.075
21.swing -1.2 1.2
21.twist -0.5 0.5

22.joint distance 4 5          # keeps two points between two distances
22.anchor1 0 -0.05 0
22.anchor2 0 0.03 0
22.limits 0 0.005
```

A joint cannot join two static bodies. Every number must be finite, a size must be greater than 0, and a key may be given once. A file with any error is rejected whole and the running world stays as it was.

Intents say what should be true of the world. Judges measure them (section 5). Each intent needs a tolerance in the director's file, so do not add an intent unless the director has given you one.

```text
30.intent hold 4 5             # a point of body 4 stays on a point of body 5
30.anchor1 0 -0.05 0
30.anchor2 0 0.03 0
31.intent touch 4 5            # the surfaces of 4 and 5 meet with no gap
32.intent plant 6 1            # a point of 6 does not slide on 1 while they touch
32.anchor1 0 -0.04 0
```

## 2. Rules

A rule is a function of the world. Every rule runs once per tick, before the tick is simulated. Put `.ts` files in one directory. They are plain scripts that share one scope: no `import`, no `export`. This is the whole API:

```ts
interface Vec3 { readonly x: number; readonly y: number; readonly z: number }
interface Quat { readonly x: number; readonly y: number; readonly z: number; readonly w: number }

interface Body {
  readonly id: number;               // the stable ID
  readonly position: Vec3;           // metres
  readonly rotation: Quat;
  readonly velocity: Vec3;           // metres per second
  readonly angularVelocity: Vec3;    // radians per second
  push(x: number, y: number, z: number): void;   // adds to the velocity, metres per second
}

interface World {
  readonly tick: number;             // ticks simulated so far; 60 in a second
  readonly input: Vec3;              // the input record of this tick; 0 0 0 if there is none
  body(id: number): Body | undefined;
  readonly bodies: readonly Body[];  // every body, static ones too, in ID order
}

declare function rule(name: string, run: (world: World) => void): void;
```

Example:

```ts
// rules/steer.ts
rule("steer", (world) => {
  const ball = world.body(10);
  if (!ball) return;
  const { x, z } = world.input;
  // gain 0.25 m/s per tick while a direction is held, and lose 5% of the speed per tick
  ball.push(x * 0.25 - ball.velocity.x * 0.05, 0, z * 0.25 - ball.velocity.z * 0.05);
});
```

What you must know:

- **A rule keeps no state.** Do not keep values in variables outside the function: they are lost whenever a rule file is reloaded and when a world is restored from a snapshot, and the world then goes a different way. Everything a rule needs must be read from the world: where bodies are and how they move. If the game needs to remember something (a score, whose turn it is, a switch), keep it as the position of a body made for that purpose.
- **`push` is the only thing a rule can do.** It adds to a body's velocity. All pushes of a tick are applied together after the last rule; a rule does not see what another rule asked for in the same tick. Rules run in the order of their names. To stop a body, push by the negative of its velocity.
- A rule cannot place a body, add or remove one, turn one, read its shape, or learn which bodies touch. Work these out from positions, and keep sizes you need as constants in the rule.
- A rule cannot say "won" or "lost". The result of a game is read from the world: design the game so that its end can be seen in where bodies are (for example, hold everything still once it is over).
- **A body that has been still for a short while goes to sleep, and a sleeping body does not move in the tick it is pushed**: for one tick it has the new velocity and the old position. Do not write a rule that takes "velocity is not zero and the position has not changed" to mean something.
- No clock and no chance: `Date` is not there and `Math.random` throws. Use `world.tick`. `Math` functions give the same bits on every machine.
- Numbers pushed must be finite. `world.body(id)` is `undefined` for an ID that is not there: check it.
- If a rule throws, nothing is applied, the tick does not run and the command gives an error. Fix the file and run the command again.
- The files are checked with TypeScript in strict mode. A type error rejects all rule files and the rules that were running stay.

## 3. Input

An input log has one record per line: `tick x y z`, four whole numbers, ticks strictly increasing. A tick with no line has input `0 0 0`. What x, y and z mean is up to your rules. A key held for 30 ticks is 30 lines.

```text
# tick x y z
0 1 0 0
1 1 0 0
30 0 0 -1
```

## 4. Running a game

`eng` is at `target/debug/eng` in the repository (build it with `cargo build`). The rule files are compiled with the TypeScript that `npm install` put in the repository's `node_modules`, which `eng` looks for in the rules directory and the directories above it. So keep the game's directory inside the repository, or set `ENG_TSC` to the path of the `tsc` program.

Keep one world running and talk to it, one command per line:

```sh
eng live game.world --rules rules --inputs play.log
```

| Command | What it does |
| --- | --- |
| `status` | the files, the tick, the names of the rules, the values marked as fixed |
| `step N` | applies what changed in the world file and rule files, then runs N ticks |
| `sync` | applies what changed without running a tick; lists each changed value |
| `body ID` | position, rotation, velocity and angular velocity of one body now |
| `judge N` | runs N ticks while the judges measure; one line per measured thing, pass or FAIL |
| `film N` | runs N ticks and draws each from the first view; gives the paths of the pictures |
| `fork` | rebuilds the world from the bodies as they are now, as a new timeline |
| `snapshot FILE` | writes the world to a file; `eng resume FILE` goes on from it |
| `quit` | ends |

Every answer ends with a line that starts with `ok tick T hash H` or `error ...`. You change the game by editing its files with your own tools while `eng live` runs; the next `step`, `sync`, `judge` or `film` takes the changes in. `eng mcp` with the same arguments offers the same commands as MCP tools.

Other commands:

```sh
eng film game.world --ticks 240 --rules rules --inputs play.log --out film/   # one PNG per tick, and film.mp4 if ffmpeg is there
eng run game.world --ticks 600 --rules rules --inputs play.log --hashes h.txt # one state hash per tick
eng diff old.world new.world                                                  # the values that differ
```

To check a game, play it with a recorded input log and read the bodies:

```sh
printf 'step 400\nbody 10\nquit\n' | eng live game.world --rules rules --inputs play.log
```

## 5. Judges and the director's file

`judge N` measures every intent and every joint for N ticks and compares the worst number with a tolerance:

| Judge | Measures | Unit |
| --- | --- | --- |
| `contact_distance` | each `hold` intent: the distance between the two anchor points | m |
| `mesh_gaps` | each `touch` intent: the distance between the two surfaces | m |
| `foot_sliding` | each `plant` intent: how fast the anchor moves over the other body while they touch | m/s |
| `joint_limits` | each joint: how far it is past its limits | rad or m |

A judge with no measured tick says `no evidence`, and that is a fail. For 30 ticks after a change to the world file or a `fork`, the judges take no numbers, because a changed value jolts the world.

`game.director`, beside `game.world`, belongs to the director. It holds the tolerances (`30.tolerance 0.02`, `world.joint_tolerance 0.01`) and marks values that must not change (`90.fixed 30 5.position`). Do not edit it: a session uses the values it had when it started, reports any difference as a FAIL, and refuses a change to a fixed value. A world with no intents needs no director's file.

## 6. A whole small game

`game.world`:

```text
1.body static
1.shape box 30 1 12
1.position 6 -0.5 0

2.body static
2.shape box 1.6 0.6 1.6
2.position 7 0.3 0

10.body dynamic
10.shape ball 0.3
10.position 0 0.3 0

100.body dynamic
100.shape box 0.4 0.4 0.4
100.position 7 0.8 0

50.view 40
50.position 3 3.5 9
50.target 5 1.2 0
```

`rules/shot.ts`: the first input that arrives while the ball rests at its start is the shot.

```ts
rule("shot", (world) => {
  const ball = world.body(10);
  if (!ball) return;
  const { x, y, z } = world.input;
  if (x === 0 && y === 0 && z === 0) return;
  const p = ball.position;
  const v = ball.velocity;
  const onTee = Math.hypot(p.x, p.y - 0.3, p.z) < 0.05 && Math.hypot(v.x, v.y, v.z) < 0.05;
  if (onTee) ball.push(x / 10, y / 10, z / 10);
});
```

`shot.log`:

```text
30 110 40 0
```

Play it and see whether the box left the table (its `y` is below 0.5):

```sh
printf 'step 400\nbody 100\nquit\n' | eng live game.world --rules rules --inputs shot.log
```
