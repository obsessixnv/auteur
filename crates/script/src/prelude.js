// Runs once in every new script context, before any rule file. It defines the
// game-author API of engine.d.ts on top of two calls from the host:
//   __seal()                       after the last rule file; returns the rule names
//   __tick(state, tick, x, y, z)   runs the rules; returns their commands
// `state` holds 14 numbers per body, in ID order: id, position, rotation,
// velocity, angular velocity. A command is 5 numbers: kind, body ID, x, y, z.
"use strict";
(() => {
  const STRIDE = 14;
  const PUSH = 1;
  const rules = new Map();
  let order = null;
  let state = new Float64Array(0);
  let tick = 0;
  let input = null;
  let out = [];

  const vec3 = (i) => Object.freeze({ x: state[i], y: state[i + 1], z: state[i + 2] });

  class Body {
    #at;
    constructor(at) {
      this.#at = at;
    }
    get id() {
      return state[this.#at];
    }
    get position() {
      return vec3(this.#at + 1);
    }
    get rotation() {
      const i = this.#at + 4;
      return Object.freeze({ x: state[i], y: state[i + 1], z: state[i + 2], w: state[i + 3] });
    }
    get velocity() {
      return vec3(this.#at + 8);
    }
    get angularVelocity() {
      return vec3(this.#at + 11);
    }
    push(x, y, z) {
      if (!Number.isFinite(x) || !Number.isFinite(y) || !Number.isFinite(z)) {
        throw new TypeError(`push(${x}, ${y}, ${z}) on body ${this.id}: needs three finite numbers`);
      }
      out.push(PUSH, this.id, x, y, z);
    }
  }

  const world = Object.freeze({
    get tick() {
      return tick;
    },
    get input() {
      return input;
    },
    body(id) {
      // The bodies are in ID order.
      let low = 0;
      let high = state.length / STRIDE - 1;
      while (low <= high) {
        const mid = (low + high) >> 1;
        const found = state[mid * STRIDE];
        if (found === id) return new Body(mid * STRIDE);
        if (found < id) low = mid + 1;
        else high = mid - 1;
      }
      return undefined;
    },
    get bodies() {
      const all = [];
      for (let at = 0; at < state.length; at += STRIDE) all.push(new Body(at));
      return all;
    },
  });

  globalThis.rule = (name, run) => {
    if (order) throw new Error("rule() can only be called while a rule file is loading");
    if (typeof name !== "string" || name === "" || typeof run !== "function") {
      throw new TypeError("rule(name, run) needs a name and a function");
    }
    if (rules.has(name)) throw new Error(`rule "${name}" is defined twice`);
    rules.set(name, run);
  };

  globalThis.__seal = () => {
    order = [...rules.keys()].sort();
    return order.join("\n");
  };

  globalThis.__tick = (newState, newTick, x, y, z) => {
    state = newState;
    tick = newTick;
    input = Object.freeze({ x, y, z });
    out = [];
    for (const name of order) {
      try {
        rules.get(name)(world);
      } catch (e) {
        throw new Error(`rule "${name}": ${e instanceof Error ? e.message : e}`);
      }
    }
    return new Float64Array(out);
  };

  // A rule must give the same bits on every machine. The engine's own math
  // functions and the C library's do not, so the host gives its own (from the
  // Rust `libm` crate) and they replace the ones on `Math`. The `**` operator
  // cannot be replaced; the compile step turns it into `Math.pow`.
  const host = globalThis.__math;
  delete globalThis.__math;
  for (const name of Object.keys(host)) {
    if (name !== "pow" && name !== "hypot") Math[name] = host[name];
  }
  // C and JavaScript disagree on two cases of `pow`; these are JavaScript's.
  Math.pow = (x, y) => {
    x = +x;
    y = +y;
    if (y !== y || ((x === 1 || x === -1) && (y === Infinity || y === -Infinity))) return NaN;
    return host.pow(x, y);
  };
  Math.hypot = (...values) => {
    let all = 0;
    let nan = false;
    for (let v of values) {
      v = +v;
      if (v === Infinity || v === -Infinity) return Infinity;
      if (v !== v) nan = true;
      all = host.hypot(all, v);
    }
    return nan ? NaN : all;
  };

  // A rule must give the same result on every machine and in every run, so it
  // gets no clock and no source of chance.
  delete globalThis.Date;
  Math.random = () => {
    throw new Error("Math.random is not available: a rule must give the same result every time");
  };
})();
