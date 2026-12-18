// Runs once in every new script context, before any rule file. It defines the
// game-author API of engine.d.ts on top of two calls from the host:
//   __seal()                              after the last rule file; returns the rule names
//   __tick(state, tick, x, y, z, extras, observe)  runs the rules; returns their commands
//
// `state` holds 19 numbers per body, in ID order: id, position, rotation,
// velocity, angular velocity, kind (0 static, 1 dynamic), shape (0 box, 1
// ball) and three sizes (a box's full size; a ball's radius, then 0 0).
// The tail holds all named numbers in the most recent column order.
//
// `extras` is text, one item per line:
//   columns [names in order]   only when the ordered names change
//   touch <id> <id>
//   view <id> <fov> <position x y z> <target x y z>
//   outcome <result> <score>
//   held <player> <action> <value> <1 if it was not held the tick before>
//   released <player> <action>
//
// The commands are text, one per line, in the order the rules made them:
//   push <id> x y z | place <id> x y z | turn <id> x y z w | stop <id>
//   add <a body in the words of a kernel scene> | remove <id>
//   set <name> <number> | look <id> <position> <target> <fov> | report <result> <score>
//   sound <name> [at x y z gain | music gain | ambience gain]
"use strict";
(() => {
  const enter = globalThis.__enter;
  delete globalThis.__enter;
  const cast = globalThis.__raycast;
  delete globalThis.__raycast;
  const STRIDE = 19;
  const rules = new Map();
  let order = null;
  let state = new Float64Array(0);
  let tick = 0;
  let input = null;
  let out = [];
  // Dense animation uses two channels. Each single-letter row in out
  // consumes its fields from these doubles at the same spot in the
  // transaction. The usual text form remains available for observations
  // or if the reusable buffer fills up.
  let scratch = new Float64Array(0);
  let used = 0;
  let limit = 0;
  let columns = new Map();
  let numbers = new Float64Array(0);
  let touches = new Map();
  let views = new Map();
  let outcome = undefined;
  let players = new Map();
  let fields = new Map();
  let controls = new Set();

  const vec3 = (i) => Object.freeze({ x: state[i], y: state[i + 1], z: state[i + 2] });
  const finite = (what, ...numbers) => {
    for (const n of numbers) {
      if (typeof n !== "number" || !Number.isFinite(n)) {
        throw new TypeError(`${what}: needs finite numbers, got ${numbers.join(", ")}`);
      }
    }
  };
  const isName = (word) => typeof word === "string" && /^[a-z_][a-z0-9_]*$/.test(word);
  const isId = (id) => Number.isSafeInteger(id) && id >= 0;
  const NONE = Object.freeze([]);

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
    get moves() {
      return state[this.#at + 14] === 1;
    }
    get shape() {
      const i = this.#at + 16;
      if (state[this.#at + 15] === 2) {
        return Object.freeze({ kind: "capsule", radius: state[i], length: state[i + 1] });
      }
      return state[this.#at + 15] === 1
        ? Object.freeze({ kind: "ball", radius: state[i] })
        : Object.freeze({ kind: "box", size: vec3(i) });
    }
    get touching() {
      return touches.get(this.id) ?? NONE;
    }
    push(x, y, z) {
      if (![x, y, z].every((n) => typeof n === "number" && Number.isFinite(n))) {
        throw new TypeError(`push(${x}, ${y}, ${z}) on body ${this.id}: needs three finite numbers`);
      }
      out.push(`push ${this.id} ${x} ${y} ${z}`);
    }
    spin(x, y, z) {
      finite(`spin on body ${this.id}`, x, y, z);
      out.push(`spin ${this.id} ${x} ${y} ${z}`);
    }
    place(x, y, z) {
      finite(`place on body ${this.id}`, x, y, z);
      if (used + 4 <= limit && Number.isSafeInteger(this.id)) {
        out.push("p");
        scratch[used++] = this.id; scratch[used++] = x; scratch[used++] = y; scratch[used++] = z;
      } else {
        out.push(`place ${this.id} ${x} ${y} ${z}`);
      }
    }
    turn(x, y, z, w) {
      finite(`turn on body ${this.id}`, x, y, z, w);
      const length = Math.sqrt(x * x + y * y + z * z + w * w);
      if (!(length > 1e-6)) throw new TypeError(`turn on body ${this.id}: the rotation has no length`);
      if (used + 5 <= limit && Number.isSafeInteger(this.id)) {
        out.push("t");
        scratch[used++] = this.id; scratch[used++] = x / length; scratch[used++] = y / length; scratch[used++] = z / length; scratch[used++] = w / length;
      } else {
        out.push(`turn ${this.id} ${x / length} ${y / length} ${z / length} ${w / length}`);
      }
    }
    stop() {
      out.push(`stop ${this.id}`);
    }
  }

  const find = (id) => {
    // The bodies are in ID order.
    let low = 0;
    let high = state.length / STRIDE - 1;
    while (low <= high) {
      const mid = (low + high) >> 1;
      const found = state[mid * STRIDE];
      if (found === id) return mid * STRIDE;
      if (found < id) low = mid + 1;
      else high = mid - 1;
    }
    return -1;
  };

  const words3 = (what, v) => {
    if (v === null || typeof v !== "object") throw new TypeError(`${what}: needs { x, y, z }`);
    finite(what, v.x, v.y, v.z);
    return `${v.x} ${v.y} ${v.z}`;
  };

  const millimetres = (metres) => {
    finite("soundAt position", metres);
    // Round halfway cases away from zero on both sides of the listener.
    const mm = Math.sign(metres) * Math.round(Math.abs(metres) * 1000);
    if (mm < -2147483648 || mm > 2147483647) {
      throw new RangeError("soundAt position must fit in signed 32-bit millimetres");
    }
    return mm;
  };
  const cue = (method, args) => {
    // Keep an invalid command in this transaction if a rule catches a cue error.
    const index = out.push("sound") - 1;
    const at = method === "soundAt";
    const loop = method === "music" || method === "ambience";
    if (args.length > (at ? 3 : loop ? 2 : 1)) throw new TypeError(`${method}: too many arguments`);
    const name = args[0];
    const stop = loop && name === null;
    if (!stop && !isName(name)) throw new TypeError(`${method}: expected a lower-case name`);
    if (method === "sound") {
      out[index] = `sound ${name}`;
      return;
    }
    const level = args[at ? 2 : 1];
    const gain = level === undefined ? 1 : level;
    finite(`${method} gain`, gain);
    if (gain < 0 || gain > 1) throw new RangeError(`${method} gain must be between 0 and 1`);
    const volume = Math.round(gain * 1000);
    if (at) {
      const position = args[1];
      if (position === null || typeof position !== "object") throw new TypeError("soundAt: needs { x, y, z }");
      const { x, y, z } = position;
      out[index] = `sound ${name} at ${millimetres(x)} ${millimetres(y)} ${millimetres(z)} ${volume}`;
    } else {
      out[index] = stop ? `sound - ${method} 0` : `sound ${name} ${method} ${volume}`;
    }
  };

  const NO_PLAYER = Object.freeze({ held: new Map(), released: new Set() });
  const player = (number) => {
    const p = players.get(number) ?? NO_PLAYER;
    return Object.freeze({
      number,
      held: (action) => p.held.has(action),
      value: (action) => p.held.get(action)?.value ?? 0,
      pressed: (action) => p.held.get(action)?.pressed ?? false,
      released: (action) => p.released.has(action),
      get actions() {
        return Object.freeze([...p.held.keys()]);
      },
    });
  };

  const encode = (text) => [...text].map(c => c.codePointAt(0).toString(16)).join(",") || "-";
  const decode = (word) => word === "-" ? "" :
    word.split(",").map(n => String.fromCodePoint(parseInt(n, 16))).join("");

  // A rule draws a control and gets its response in a single call. Inputs
  // are replayable named actions. No window handle or mutable widget escapes.
  const control = (name, label, bounds, number) => {
    if (!isName(name) || controls.has(name)) throw new Error("give each control a unique name: " + name);
    if (!Number.isInteger(number) || number < 1 || number > 0xffffffff) throw new Error(name + ": invalid player");
    if (typeof label !== "string" || [...label].length > 64 || /[\x00-\x1f\x7f-\x9f]/.test(label))
      throw new Error(name + ": use a single line of at most 64 characters");
    const { x, y, width, height } = bounds;
    if (![x, y, width, height].every(Number.isInteger) || x < 0 || y < 0
        || width < 1 || height < 1 || x + width > 640 || y + height > 360)
      throw new Error(name + ": control bounds must be inside 640x360");
    controls.add(name);
    const me = player(number);
    const px = me.value("pointer_x"), py = me.value("pointer_y");
    const click = me.held("pointer_click") || me.pressed("pointer_down");
    const hover = (me.held("pointer_inside") || click || me.held("pointer_down"))
      && px >= x && px < x + width && py >= y && py < y + height;
    const emit = (active, kind) => {
      out.push(`control ${name} ${number} ${x} ${y} ${width} ${height} ${+hover} ${+active} ${encode(label)} ${kind}`);
    };
    return { me, hover, click, emit };
  };

  const world = Object.freeze({
    get tick() {
      return tick;
    },
    button(name, label, bounds, number = 1) {
      const { me, hover, click, emit } = control(name, label, bounds, number);
      emit(hover && (click || me.held("pointer_down")), "button");
      return hover && click;
    },
    textField(name, prompt, bounds, number = 1) {
      const { me, hover, click, emit } = control(name, prompt, bounds, number);
      const old = fields.get(name);
      const same = old?.player === number;
      const before = same ? old.text : "";
      const chars = [...before];
      let focused = click ? hover : same && old.focused;
      let submitted = false;
      for (let i = 0; focused && i < 16; ++i) {
        const code = me.value("text_" + i);
        if (!code) break;
        if (code === -2) { submitted = true; focused = false; }
        else if (code === -1) chars.pop();
        else if (chars.length < 64 && code >= 32 && code <= 0x10ffff
          && !(code >= 127 && code <= 159) && !(code >= 0xd800 && code <= 0xdfff))
          chars.push(String.fromCodePoint(code));
      }
      const text = chars.join("");
      emit(focused, "field " + encode(text));
      return Object.freeze({ text, focused, submitted, changed: text !== before });
    },
    get input() {
      return input;
    },
    body(id) {
      const at = find(id);
      return at < 0 ? undefined : new Body(at);
    },
    raycast(from, to, ignore = NONE) {
      const segment = [from.x, from.y, from.z, to.x, to.y, to.z];
      finite("raycast endpoints", ...segment);
      if (!Array.isArray(ignore)) throw new TypeError("raycast: ignore must be a list of body IDs");
      for (const id of ignore) {
        if (!isId(id)) throw new TypeError("raycast: ignore must contain stable body IDs");
      }
      const hit = cast(...segment, ...ignore);
      if (hit === null) throw new RangeError("raycast needs distinct finite endpoints at physics precision");
      if (hit === undefined) return undefined;
      const [id, distance, x, y, z, nx, ny, nz] = hit;
      return Object.freeze({
        id, distance, point: Object.freeze({ x, y, z }),
        normal: Object.freeze({ x: nx, y: ny, z: nz }),
      });
    },
    get bodies() {
      const all = [];
      for (let at = 0; at < state.length; at += STRIDE) all.push(new Body(at));
      return all;
    },
    value(name) {
      const v = columns.get(name);
      if (v === undefined) throw new Error(`the world has no value "${name}": add \`value.${name} 0\` to the world file`);
      return numbers[v];
    },
    set(name, number) {
      if (!columns.has(name)) throw new Error(`the world has no value "${name}": add \`value.${name} 0\` to the world file`);
      finite(`set("${name}")`, number);
      if (used + 2 <= limit) {
        out.push("s");
        scratch[used++] = columns.get(name); scratch[used++] = number;
      } else {
        out.push(`set ${name} ${number}`);
      }
    },
    touching(a, b) {
      return (touches.get(a) ?? NONE).includes(b);
    },
    add(body) {
      if (body === null || typeof body !== "object") throw new TypeError("add: needs a body");
      const { id, shape, moves } = body;
      if (!isId(id)) throw new TypeError(`add: ${id} is not a stable ID`);
      if (typeof moves !== "boolean") throw new TypeError(`add body ${id}: \`moves\` is true or false`);
      let line = `add ${id} ${moves ? "dynamic" : "static"}`;
      if (shape && shape.kind === "ball") {
        finite(`add body ${id}: radius`, shape.radius);
        line += ` ball ${shape.radius}`;
      } else if (shape && shape.kind === "capsule") {
        finite(`add body ${id}: capsule`, shape.radius, shape.length);
        line += ` capsule ${shape.radius} ${shape.length}`;
      } else if (shape && shape.kind === "box") {
        line += ` box ${words3(`add body ${id}: size`, shape.size)}`;
      } else {
        throw new TypeError(`add body ${id}: the shape is a capsule, a box or a ball`);
      }
      line += ` at ${words3(`add body ${id}: position`, body.position)}`;
      if (body.rotation !== undefined) {
        const r = body.rotation;
        finite(`add body ${id}: rotation`, r.x, r.y, r.z, r.w);
        line += ` rot ${r.x} ${r.y} ${r.z} ${r.w}`;
      }
      if (body.velocity !== undefined) line += ` vel ${words3(`add body ${id}: velocity`, body.velocity)}`;
      if (body.angularVelocity !== undefined) {
        line += ` angvel ${words3(`add body ${id}: angular velocity`, body.angularVelocity)}`;
      }
      out.push(line);
    },
    remove(id) {
      if (!isId(id)) throw new TypeError(`remove: ${id} is not a stable ID`);
      out.push(`remove ${id}`);
    },
    view(id) {
      const v = views.get(id);
      if (!v) return undefined;
      return Object.freeze({
        id,
        fov: v.fov,
        position: v.position,
        target: v.target,
        look(from, at, fov = v.fov) {
          finite(`field of view ${id}`, fov);
          if (!(fov > 0 && fov < 180)) {
            throw new RangeError(`field of view ${id}: expected degrees between 0 and 180`);
          }
          out.push(`look ${id} ${words3(`look of view ${id}: from`, from)} ${words3(`look of view ${id}: at`, at)} ${fov}`);
        },
      });
    },
    get outcome() {
      return outcome;
    },
    ballMotor(joint, q, rate = {x: 0, y: 0, z: 0}) {
      if (!isId(joint)) throw new TypeError("ballMotor needs a joint ID");
      finite("ballMotor", q.x, q.y, q.z, q.w);
      out.push(`ball_motor ${joint} ${q.x} ${q.y} ${q.z} ${q.w} ${words3("ballMotor rate", rate)}`);
    },
    motor(joint, angle, speed = 0) {
      if (!isId(joint)) throw new TypeError("motor needs a joint ID");
      finite("motor", angle, speed);
      out.push(`motor ${joint} ${angle} ${speed}`);
    },
    effect(kind, position, normal = {x: 0, y: 1, z: 0}) {
      const impact = kind === "pigment" || kind === "water" || kind === "chips" || kind === "hotmetal";
      if (!impact && kind !== "dust" && kind !== "sparks" && kind !== "spray") {
        throw new TypeError("effect: expected dust, sparks or spray, pigment, water, chips or hotmetal");
      }
      if (impact && arguments[2] === undefined) throw new TypeError("effect: expected a velocity");
      out.push(`effect ${kind} ${words3("effect position", position)} ${words3(impact ? "effect velocity" : "effect normal", normal)}`);
    },
    stain(body, point, velocity) {
      if (arguments.length !== 3 || !isId(body)) {
        throw new TypeError("stain needs a body ID, local position and local velocity");
      }
      for (const v of [point, velocity]) {
        if (v && Object.keys(v).some(k => k !== "x" && k !== "y" && k !== "z")) {
          throw new TypeError("stain vectors accept only x, y, z");
        }
      }
      out.push(`effect stain ${body} ${words3("stain local position", point)} ${words3("stain local velocity", velocity)}`);
    },
    sound(name) {
      cue("sound", arguments);
    },
    soundAt(name, position, gain) {
      cue("soundAt", arguments);
    },
    music(name, gain) {
      cue("music", arguments);
    },
    ambience(name, gain) {
      cue("ambience", arguments);
    },
    report(result, score = 0) {
      if (!isName(result)) throw new TypeError(`report: "${result}" is not a word of lower-case letters, digits and _`);
      finite(`report("${result}")`, score);
      out.push(`report ${result} ${score}`);
    },
    player,
    get players() {
      return Object.freeze([...players.keys()].sort((a, b) => a - b));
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

  globalThis.__seal = (bindings) => {
    const seen = new Set();
    function freeze(value) {
      if (value === null || (typeof value !== "object" && typeof value !== "function") || seen.has(value)) return;
      seen.add(value);
      for (const child of Object.values(value)) freeze(child);
      Object.freeze(value);
    }
    for (const value of [...bindings, ...rules.values(), Body.prototype, Math, Array.prototype, Object.prototype]) freeze(value);
    order = [...rules.keys()].sort();
    return order.join("\n");
  };

  const read = (extras) => {
    touches = new Map();
    views = new Map();
    outcome = undefined;
    players = new Map();
    fields = new Map();
    controls = new Set();
    const of = (number) => {
      let p = players.get(number);
      if (!p) players.set(number, (p = { held: new Map(), released: new Set() }));
      return p;
    };
    for (const line of extras.split("\n")) {
      const w = line.split(" ");
      switch (w[0]) {
        case "field":
          fields.set(w[1], { player: Number(w[2]), focused: w[3] === "1", text: decode(w[4]) });
          break;
        case "columns":
          columns = new Map();
          for (let i = 1; i < w.length; ++i) columns.set(w[i], i - 1);
          break;
        case "touch": {
          const [a, b] = [Number(w[1]), Number(w[2])];
          for (const [from, to] of [[a, b], [b, a]]) {
            if (!touches.has(from)) touches.set(from, []);
            touches.get(from).push(to);
          }
          break;
        }
        case "view": {
          const n = w.slice(1).map(Number);
          views.set(n[0], {
            fov: n[1],
            position: Object.freeze({ x: n[2], y: n[3], z: n[4] }),
            target: Object.freeze({ x: n[5], y: n[6], z: n[7] }),
          });
          break;
        }
        case "outcome":
          outcome = Object.freeze({ result: w[1], score: Number(w[2]) });
          break;
        case "held":
          of(Number(w[1])).held.set(w[2], { value: Number(w[3]), pressed: w[4] === "1" });
          break;
        case "released":
          of(Number(w[1])).released.add(w[2]);
          break;
      }
    }
    for (const list of touches.values()) Object.freeze(list.sort((a, b) => a - b));
  };

  globalThis.__tick = (newState, newTick, x, y, z, extras, observe) => {
    tick = newTick;
    input = Object.freeze({ x, y, z });
    read(extras);
    const end = newState.length - columns.size;
    if (end < 0 || end % STRIDE) throw new Error("invalid world data");
    state = newState.subarray(0, end);
    numbers = newState.subarray(end);
    out = [];
    used = 0;
    limit = observe ? 0 : Math.min(65536, 9 * (end / STRIDE) + columns.size * 2);
    if (limit > scratch.length) scratch = new Float64Array(limit);
    // Only the host can request boundaries. Capture command counts in rule
    // order, including empty rules, without inserting any game commands.
    const ends = observe ? [] : null;
    for (const name of order) {
      enter(name);
      try {
        rules.get(name)(world);
        if (ends) ends.push(out.length);
      } catch (e) {
        throw new Error(`rule "${name}": ${e instanceof Error ? e.message : e}`);
      }
    }
    const text = (ends ? ends.join(" ") + "\n" : "") + out.join("\n");
    return used === 0 ? text : [text, scratch.subarray(0, used)];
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
