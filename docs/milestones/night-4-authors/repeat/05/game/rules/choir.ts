// Star Choir. The growing melody is packed as base-four digits, first note first.
const VOICES = ["ruby", "amber", "jade", "iris"];
const IDLE = 0;
const WATCH = 1;
const REPEAT = 2;
const CLEAR = 3;
const MISS = 4;
const WON = 5;
const LOST = 6;

function compose(tick: number): number {
  // Start timing varies the tune, but a recorded performance is reproducible.
  let seed = tick % 65521;
  const notes = [0, 1, 2, 3];
  for (let i = 0; i < 2; i++) {
    seed = (seed * 25173 + 13849) % 65521;
    notes.push(seed % 4);
  }
  for (let i = notes.length - 1; i > 0; i--) {
    seed = (seed * 25173 + 13849) % 65521;
    const j = seed % (i + 1);
    const swap = notes[i];
    notes[i] = notes[j];
    notes[j] = swap;
  }
  if (notes[0] === notes[1]) {
    const j = notes[2] === notes[0] ? 3 : 2;
    notes[1] = notes[j];
    notes[j] = notes[0];
  }
  let tune = 0;
  for (let i = notes.length - 1; i >= 0; i--) tune = tune * 4 + notes[i];
  return tune;
}

function voice(tune: number, index: number): number {
  return 1 + Math.floor(tune / Math.pow(4, index)) % 4;
}

// All four keycaps and the stones themselves accept pointer presses.
function hear(p: Player): number {
  const x = p.value("pointer_x"), y = p.value("pointer_y");
  const click = p.held("pointer_click") && p.held("pointer_inside") && y >= 100 && y < 250;
  let choice = 0;
  for (let i = 0; i < VOICES.length; i++) {
    if (p.pressed(VOICES[i]) || (click && Math.abs(x - (122 + 132 * i)) <= 60)) {
      if (choice) return -1;
      choice = i + 1;
    }
  }
  return choice;
}

function lift(w: World, id: number, y: number) {
  const b = w.body(id);
  if (b && b.position.y !== y) b.place(b.position.x, y, b.position.z);
}

function display(w: World, phase: number, lit: number, step: number, length: number) {
  for (let i = 0; i < 4; i++) {
    const active = lit === i + 1 || phase === WON;
    const y = active ? .95 : 30;
    lift(w, 107 + 10 * i, y);
    for (let j = 0; j < 4; j++) lift(w, 300 + 10 * j + i, y);
    const shutter = phase === i + WATCH ? 30 : -6.18;
    lift(w, 420 + i, shutter);
    lift(w, 430 + i, shutter);
  }
  for (let i = 0; i < 6; i++) {
    lift(w, 211 + i, i < length ? -4.55 : 30);
    lift(w, 221 + i, i < step ? -4.55 : 30);
  }
}

function banner(w: World, phase: number): boolean {
  const copy = phase === WON ? "YOU WON!   /   SPACE TO PLAY AGAIN" :
    phase === LOST ? "YOU LOST!   /   SPACE TO TRY AGAIN" :
    "SPACE TO START   /   COPY THE FLASHES";
  return w.button("play", copy, {x: 40, y: 291, width: 560, height: 36});
}

rule("choir", w => {
  const p = w.player(1);
  let phase = w.value("phase");
  let round = w.value("round");
  let timer = w.value("timer");
  let misses = w.value("misses");
  let step = w.value("step");
  let tune = w.value("pattern");
  let pulse = Math.max(0, w.value("pulse") - 1);
  let lit = pulse > 0 ? w.value("lit") : 0;

  if (phase === IDLE || phase === WON || phase === LOST) {
    if (!banner(w, phase) && !p.pressed("start")) return;
    if (phase !== IDLE) w.report("playing");
    tune = compose(w.tick);
    phase = WATCH;
    timer = -w.value("entry");
    round = 1;
    misses = step = pulse = lit = 0;
  } else if (phase === WATCH) {
    const beat = w.value("beat");
    const index = Math.floor(timer / beat);
    if (index >= round + 1) {
      phase = REPEAT;
      step = 0;
    } else if (timer >= 0 && timer % beat === 0) {
      lit = voice(tune, index);
      pulse = w.value("hold");
      step = index + 1;
      w.sound(VOICES[lit - 1]);
    }
    timer++;
  } else if (phase === REPEAT) {
    const note = hear(p);
    if (note !== 0) {
      lit = Math.max(0, note);
      pulse = 13;
      timer = w.value("feedback");
      if (note !== voice(tune, step)) {
        w.sound("miss");
        misses++;
        phase = misses >= w.value("limit") ? LOST : MISS;
        if (phase === LOST) {
          lit = pulse = 0;
          w.report("lost", round - 1);
          banner(w, phase);
        }
      } else {
        w.sound(VOICES[note - 1]);
        step++;
        if (step === round + 1) {
          phase = round === w.value("nrounds") ? WON : CLEAR;
          if (phase === WON) {
            w.report("won", round);
            w.sound("finale");
            banner(w, phase);
          }
        }
      }
    }
  } else {
    if (phase === CLEAR && timer === w.value("feedback") - 15) w.sound("clear");
    timer--;
    if (timer <= 0) {
      if (phase === CLEAR) round++;
      phase = WATCH;
      timer = -w.value("entry");
      step = pulse = lit = 0;
    }
  }

  display(w, phase, lit, step, round + 1);
  w.set("phase", phase);
  w.set("timer", timer);
  w.set("pattern", tune);
  w.set("lit", lit);
  w.set("pulse", pulse);
  w.set("step", step);
  w.set("length", round + 1);
  w.set("round", round);
  w.set("misses", misses);
});
