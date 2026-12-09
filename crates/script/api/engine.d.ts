// The game-author API. Rule files are checked against this file.
//
// A rule is a function of the world. It runs once per tick, before the tick is
// simulated. It reads the world as it is at the start of the tick and asks for
// changes; the changes of all rules are applied together after the last rule
// has run. Rules run in the order of their names.
//
// A rule must not keep state of its own. Everything it needs is in the world,
// so a rule file can be replaced at any tick and nothing is lost.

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
  /** Adds to the velocity of the body, in metres per second. */
  push(x: number, y: number, z: number): void;
}

interface World {
  /** The number of ticks simulated so far. There are 60 ticks in a second. */
  readonly tick: number;
  /** The input record of this tick. */
  readonly input: Vec3;
  /** The body with this stable ID, if there is one. */
  body(id: number): Body | undefined;
  /** Every body, in the order of their stable IDs. */
  readonly bodies: readonly Body[];
}

/** Defines a rule. Each rule needs a name of its own. */
declare function rule(name: string, run: (world: World) => void): void;
