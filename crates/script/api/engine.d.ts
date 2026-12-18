// The game-author API, version 2 (docs/decisions/0012). Rule files are checked
// against this file.
//
// A rule is a function of the world. It runs once per tick, before the tick is
// simulated. It reads the world as it is at the start of the tick and asks for
// changes. The changes of all rules are applied together after the last rule
// has run, in a fixed order: remove, add, place and turn, stop, push and spin, set,
// look, report. Rules run in the order of their names, and no rule sees what
// another asked for in the same tick.
//
// A rule must not keep state of its own. Everything it needs is in the world:
// its bodies and its named values. So a rule file can be replaced at any tick
// and nothing is lost.

interface Vec3 {
  readonly x: number;
  readonly y: number;
  readonly z: number;
}

interface Quat {
  readonly x: number;
  readonly y: number;
  readonly z: number;
  readonly w: number;
}

/** A box has its full size along x, y and z. Lengths are in metres. */
type Shape =
  | { readonly kind: "box"; readonly size: Vec3 }
  | { readonly kind: "ball"; readonly radius: number }
  /** Local Y axis. Length excludes the two hemispheres. */
  | { readonly kind: "capsule"; readonly radius: number; readonly length: number };

/** First solid along a segment. Ties use the smaller stable body ID. */
interface RayHit {
  readonly id: number;
  /** Metres from the start. Zero when starting inside a solid. */
  readonly distance: number;
  readonly point: Vec3;
  /** World-space surface normal. Zero at distance zero. */
  readonly normal: Vec3;
}

interface Body {
  /** The stable ID of the body. */
  readonly id: number;
  /** Metres. */
  readonly position: Vec3;
  readonly rotation: Quat;
  /** Metres per second. */
  readonly velocity: Vec3;
  /** Radians per second. */
  readonly angularVelocity: Vec3;
  readonly shape: Shape;
  /** False for a body that is fixed in the world. */
  readonly moves: boolean;
  /**
   * The stable IDs of the bodies that touch this one, in order. "Touch" is
   * what the physics found in the tick before; before the first tick nothing
   * touches.
   */
  readonly touching: readonly number[];
  /** Adds to the velocity of the body, in metres per second. */
  push(x: number, y: number, z: number): void;
  /** Adds to the angular velocity about world axes, in radians per second. */
  spin(x: number, y: number, z: number): void;
  /** Puts the body at this point. Its velocity stays. */
  place(x: number, y: number, z: number): void;
  /** Gives the body this rotation. */
  turn(x: number, y: number, z: number, w: number): void;
  /** Sets the velocity and the angular velocity to zero. Pushes and spins of the same tick are added after. */
  stop(): void;
}

/** A body to add. The ID must not be in use. */
interface NewBody {
  readonly id: number;
  readonly shape: Shape;
  readonly moves: boolean;
  readonly position: Vec3;
  readonly rotation?: Quat;
  readonly velocity?: Vec3;
  readonly angularVelocity?: Vec3;
}

/** A place the world is seen from. */
interface View {
  readonly id: number;
  /** Vertical field of view, in degrees. */
  readonly fov: number;
  readonly position: Vec3;
  readonly target: Vec3;
  /** Place the eye and aim it. The optional vertical field of view is in
   * degrees (0 < fov < 180). Omit it to keep the value at tick start. */
  look(from: Vec3, at: Vec3, fov?: number): void;
}

/** What the game has said has happened. */
interface Outcome {
  readonly result: string;
  readonly score: number;
}

/** What one player does in this tick: named actions that are held. */
interface Player {
  readonly number: number;
  /** True while the action is held. */
  held(action: string): boolean;
  /** The value the action is held with: 1 unless the input gave another; 0 if it is not held. */
  value(action: string): number;
  /** True in the first tick the action is held. */
  pressed(action: string): boolean;
  /** True in the first tick the action is no longer held. */
  released(action: string): boolean;
  /** The actions held in this tick, in order. */
  readonly actions: readonly string[];
}

/** Logical pixels on a 640 by 360 surface, from the top left. */
interface Bounds {
  readonly x: number;
  readonly y: number;
  readonly width: number;
  readonly height: number;
}

interface TextField {
  readonly text: string;
  readonly focused: boolean;
  readonly changed: boolean;
  /** Enter confirmed the text in this tick. */
  readonly submitted: boolean;
}

interface World {
  /** The number of ticks simulated so far. There are 60 ticks in a second. */
  readonly tick: number;
  /** The actions `x`, `y` and `z` of player 1, as numbers. */
  readonly input: Vec3;
  /** What a player does in this tick. Players are numbered from 1. */
  player(number: number): Player;
  /** The numbers of the players with anything held or released in this tick. */
  readonly players: readonly number[];
  /** The body with this stable ID, if there is one. */
  body(id: number): Body | undefined;
  /** First collider from one world point to another, including the end.
   * Supply the IDs of any bodies to ignore, for example the caller.
   * Uses the same start-of-tick poses as body(). Scenery with collision
   * off is invisible to this query. The two endpoints must be distinct. */
  raycast(from: Vec3, to: Vec3, ignore?: readonly number[]): RayHit | undefined;
  /** Every body, in the order of their stable IDs. */
  readonly bodies: readonly Body[];
  /** True if the two bodies touch. See `Body.touching`. */
  touching(a: number, b: number): boolean;
  /** A named value of the world file (`value.name 0`). Throws if the world has none of that name. */
  value(name: string): number;
  /** Sets a named value. The world file must declare it. */
  set(name: string, value: number): void;
  /** Adds a body. */
  add(body: NewBody): void;
  /** Removes a body. Refused if a joint names it. */
  remove(id: number): void;
  /** The view with this stable ID, if there is one. */
  view(id: number): View | undefined;
  /** The outcome, once a rule has reported one. */
  readonly outcome: Outcome | undefined;
  /**
   * States the outcome of the game: a word such as "won" or "lost", in
   * lower-case letters, and a score. The world goes on; rules decide what a
   * finished game does.
   */
  report(result: string, score?: number): void;
  /** Draw this tick. True when the player (default 1) clicks inside. */
  button(name: string, label: string, bounds: Bounds, player?: number): boolean;
  /** Draw and edit a single line of up to 64 characters. Keep calling to retain focus and text. */
  textField(name: string, placeholder: string, bounds: Bounds, player?: number): TextField;
  /** Aim an existing torque-limited hinge in radians, optionally at radians per second. */
  motor(joint: number, angle: number, speed?: number): void;
  // Both the target rotation and rate (rad/s) are relative to the first body.
  ballMotor(joint: number, target: Quat, rate?: Vec3): void;
  /**
   * Launch a short burst at a world position. At most eight per tick.
   * The surface normal defaults to up. For spray its length controls
   * launch speed, clamped to 0.125 through 2 times the default.
   */
  effect(kind: "dust" | "sparks" | "spray", position: Vec3, normal?: Vec3): void;
  /**
   * Throw material from a world position with initial velocity in m/s.
   * Shares the eight-launch budget. Pigment leaves red marks on scenery
   * for up to sixty seconds (the newest 96 launches, keeping whole ticks).
   */
  effect(kind: "pigment" | "water" | "chips" | "hotmetal", position: Vec3, velocity: Vec3): void;
  /**
   * Transfer pigment to a rigid body's surface. Both contact position (m)
   * and incoming velocity (m/s) are in the body's local frame. Counts
   * against the same eight effects per tick and 96 staining events.
   */
  stain(body: number, localPoint: Vec3, localVelocity: Vec3): void;
  /** Play a named sound once, when this tick succeeds. */
  sound(name: string): void;
  /** Play once at a world position in metres, rounded to millimetres. Gain is 0 to 1, default 1. */
  soundAt(name: string, position: Vec3, gain?: number): void;
  /** Loop music or pass null to stop it. Gain is 0 to 1, default 1. */
  music(name: string | null, gain?: number): void;
  /** Loop ambience or pass null to stop it. Gain is 0 to 1, default 1. */
  ambience(name: string | null, gain?: number): void;
}

/** Defines a rule. Each rule needs a name of its own. */
declare function rule(name: string, run: (world: World) => void): void;
