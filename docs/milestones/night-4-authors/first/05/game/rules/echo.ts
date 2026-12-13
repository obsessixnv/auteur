// Each row is a six-note melody. When play begins the beat of the
// space press chooses a row. Each new round reveals one more note.
const songs = [
  [2,0,3,1,1,3], [0,3,2,1,3,0], [1,2,0,3,2,2], [3,0,1,1,2,0],
  [2,1,3,2,0,3], [3,2,0,1,3,3], [1,0,2,2,3,0], [0,2,1,3,1,2]
];
const stones = ["ember","sun","tide","dusk"];
const READY = 0;
const WATCH = 1;
const ECHO = 2;
const CLEAR = 3;
const RETRY = 4;
const WON = 5;
const LOST = 6;

function front(w: World, id: number, z: number) {
  const b = w.body(id);
  if (b && b.position.z !== z) b.place(b.position.x, b.position.y, z);
}

function lightStone(w: World, i: number, lit: boolean) {
  // The cut itself changes colour. A gold halo and four starbursts
  // make the same cue legible without distinguishing the hues.
  front(w,100+i,lit ? -3 : .1);
  front(w,110+i,lit ? .43 : -3);
  front(w,120+i,lit ? .01 : -3);
  for (let j = 0; j < 4; ++j) front(w,130+10*j+i,lit ? .22 : -3);
}

function notePressed(p: Player) {
  for (let i=0; i<stones.length; i++) {
    if (p.pressed(stones[i])) return i;
  }
  if (p.held("pointer_inside") && p.held("pointer_click")) {
    const x = p.value("pointer_x"), y = p.value("pointer_y");
    for (let i=0; i<stones.length; i++) {
      if (Math.abs(x - (116+136*i)) <= 56 && y >= 100 && y < 242) return i;
    }
  }
  return -1;
}

rule("echo",w => {
  const p = w.player(1);
  let phase = w.value("phase");
  let age = w.value("age");
  let melody = w.value("melody");
  let round = w.value("round");
  let misses = w.value("misses");
  let length = w.value("length");
  let beat = w.value("beat");
  let tail = Math.max(0, w.value("tail") - 1);
  let light = tail > 0 ? w.value("light") : -1;
  let message = "";
  const period = w.value("period");
  const rounds = w.value("rounds");

  if (phase === READY) {
    const begin = w.button("begin","START  /  SPACE",{x:190,y:282,width:260,height:36});
    if (begin || p.pressed("start")) {
      phase = WATCH;
      melody = (w.tick + 2) % songs.length;
    } else {
      return;
    }
  }

  if (phase === CLEAR || phase === RETRY) {
    if (age === w.value("feedback") && phase === CLEAR) w.sound("clear");
    if (age >= w.value("interlude")) {
      if (phase === CLEAR) {
        round++;
        length++;
      }
      beat = 0;
      age = 0;
      phase = WATCH;
    }
  }

  if (phase === WATCH) {
    const time = age - w.value("rest");
    if (time >= length*period) {
      phase = ECHO;
      beat = 0;
      age = 0;
    } else if (time >= 0) {
      const cursor = Math.floor(time/period);
      beat = cursor+1;
      if (time % period < w.value("show")) light = songs[melody][cursor];
      if (time % period === 0) w.sound(stones[light]);
    }
  }

  if (phase === ECHO) {
    const hit = notePressed(p);
    if (hit !== -1) {
      light = hit;
      tail = w.value("feedback");
      if (hit !== songs[melody][beat]) {
        misses++;
        phase = misses >= w.value("limit") ? LOST : RETRY;
        age = 0;
        w.sound(phase === LOST ? "loss" : "miss");
        if (phase === LOST) w.report("lost",round-1);
      } else {
        beat++;
        if (beat === length) {
          phase = round === rounds ? WON : CLEAR;
          age = 0;
          if (phase === WON) w.report("won",round);
        }
        w.sound(phase === WON ? "win" : stones[hit]);
      }
    }
  }

  if (phase === WATCH) message = "WATCH THE LIGHTS";
  if (phase === ECHO) message = "REPEAT   " + beat + "/" + length;
  if (phase === CLEAR) message = "IN TUNE!";
  if (phase === RETRY) message = "MISS!  WATCH AGAIN";
  if (phase === WON) message = "YOU WON!   " + round + "/" + rounds;
  if (phase === LOST) message = "YOU LOST!   " + (round-1) + "/" + rounds;
  // This field doubles as a status panel. Only the initial button starts play.
  if (w.value("phase") !== READY) {
    w.button("status",message,{x:190,y:282,width:260,height:36});
  }

  const before = w.value("light");
  if (phase === WON && w.value("phase") !== WON) {
    for (let i=0; i<stones.length; i++) lightStone(w,i,true);
    light = -1;
    tail = 0;
  } else if (before !== light) {
    if (before >= 0) lightStone(w,before,false);
    if (light >= 0) lightStone(w,light,true);
  }
  for (let i=0; i<rounds+1; i++) {
    front(w,210+i, i<length ? -.19 : -3);
    front(w,220+i, i<beat ? -.04 : -3);
  }
  const lamp = (phase === RETRY || phase === LOST) ? 2 : phase === WATCH ? 0 : 1;
  for (let i=0; i<6; i++) front(w,300+i,Math.floor(i/2) === lamp ? -.1 : -3);

  w.set("phase",phase);
  w.set("age",phase === WATCH || phase === RETRY || phase === CLEAR ? age+1 : 0);
  w.set("round",round);
  w.set("length",length);
  w.set("beat",beat);
  w.set("misses",misses);
  w.set("melody",melody);
  w.set("tail",tail);
  w.set("light",light);
});
