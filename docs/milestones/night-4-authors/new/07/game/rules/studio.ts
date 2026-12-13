// A heat unit on the printed dial is ten units internally. Each tool
// is continuous. Breath is banked separately in each half of the glass.
const WORK = 0;
const SOLD = 1;
const BURNT = 2;
const BURST = 3;
const FINISHED = 4;
const PARTS = ["neck", "belly"];
const KEYS = ["heat", "neck", "belly", "cool"];
const TIPS = [
  "A HEATS. BLOW ABOVE 30. AT 100 IT CRACKS.  1/3",
  "S AND D BLOW. ONE MARK TOO FAR CRACKS IT.  2/3",
  "MATCH BOTH. HOLD SPACE TO COOL TO ZERO.   3/3"
];

function slide(w: World, id: number, x: number, y?: number): void {
  // Project logical pixels at the existing depth of the piece.
  const b = w.body(id)!;
  const p = b.position;
  const size = (24 - p.z) / 960;
  const px = (x - 320) * size;
  const py = y === undefined ? p.y : (180 - y) * size;
  if (Math.abs(px - p.x) + Math.abs(py - p.y) > 0.00001) b.place(px, py, p.z);
}

function showShape(w: World, neck: number, belly: number, temp: number, broken: boolean): void {
  const color = temp < 300 ? 0 : temp < 850 ? 1 : 2;
  for (let section = 0; section < 2; ++section) {
    const current = section === 0 ? neck : belly;
    for (let band = 0; band < 3; ++band) {
      for (let k = 0; k <= 6; ++k) {
        const on = !broken && band === color && k === current;
        slide(w, 400 + section * 30 + band * 10 + k, on ? 299 : 1100);
      }
    }
  }
  slide(w, 48, broken ? 1100 : 299);
}

function fragments(w: World, broken: boolean, t: number): void {
  for (let i = 0; i < 15; ++i) {
    if (!broken) {
      slide(w, 500 + i, 1100);
      continue;
    }
    const progress = Math.min(1, t / (26 + i % 11));
    const dx = (i * 56) % 137 - 68;
    const start = 110 + (i * 53) % 120;
    const end = 249 - (i * 19) % 15;
    const height = start + (end - start) * progress * progress - 92 * progress * (1 - progress);
    slide(w, 500 + i, 299 + dx * (0.32 + 0.68 * progress), height);
    const a = i * 0.8 + progress * (i % 5 - 2);
    if (t <= 37) w.body(500 + i)!.turn(0, 0, Math.sin(a), Math.cos(a));
  }
}

function statusLine(phase: number, cracks: number, temp: number, tip: number, tool: number,
                    neckDone: boolean, bellyDone: boolean): string {
  if (phase === SOLD) return "PEAR DELIVERED!  ENTER FOR THE TULIP";
  if (phase === FINISHED) return "YOU WON!  PEAR + TULIP  /  ENTER TO REPLAY";
  if (phase === BURNT || phase === BURST) {
    const why = phase === BURNT ? "TOO HOT!" : "OVERBLOWN!";
    return cracks >= 2 ? "LOST!  " + why + "  ENTER TO REPLAY" : why + "  ONE CRACK LEFT. ENTER TO RETRY";
  }
  if (tip > 0) return TIPS[tip - 1];
  if (tool === -2) return "USE ONE TOOL AT A TIME.  ENTER FOR TIPS";
  if (temp >= 850 && tool === 0) return "RELEASE A!  HEAT 100 CRACKS THE VASE";
  if ((tool === 1 && neckDone) || (tool === 2 && bellyDone)) return "STOP BLOWING!  THE GOLD MARK IS FULL";
  if (neckDone && bellyDone) return "MATCH!  HOLD SPACE TO COOL TO ZERO";
  if (temp <= 300 && tool !== 0 && (neckDone || bellyDone || temp === 300)) return "REHEAT WITH A.  BLOWING NEEDS HEAT ABOVE 30";
  if (temp <= 300) return "HOLD A PAST 30.  100 CRACKS IT.  ENTER FOR TIPS";
  if (neckDone) return "BLOW WITH D.  STOP ON THE GOLD MARK";
  if (bellyDone) return "BLOW WITH S.  STOP ON THE GOLD MARK";
  return "BLOW WITH S OR D.  STOP ON GOLD.  ENTER FOR TIPS";
}

rule("studio", w => {
  const p = w.player(1);
  let phase = w.value("phase");
  let orders = w.value("orders");
  let cracks = w.value("cracks");
  let temp = w.value("temp");
  let tip = w.value("tip");
  let broke = w.value("broken_at");
  let step = [w.value("neck"), w.value("belly")];
  let air = [w.value("neckair"), w.value("bellyair")];
  const breath = w.value("breath");
  const min = w.value("working") * 10;
  const max = w.value("limit") * 10;
  let tool = -1;
  let goal = orders === 0 ? [2,6] : [6,3];
  // The bottom strip doubles as a clickable prompt on the same tick.
  const next = p.pressed("next") || (p.held("pointer_click") && p.held("pointer_inside") &&
    p.value("pointer_x") >= 12 && p.value("pointer_x") < 628 &&
    p.value("pointer_y") >= 330 && p.value("pointer_y") < 355);
  if (next && phase !== WORK) {
    if (phase === FINISHED || cracks === 2) {
      orders = 0;
      cracks = 0;
      w.report("playing");
    }
    step = [0,0];
    air = [0,0];
    temp = 0;
    phase = WORK;
    broke = 0;
    goal = orders === 0 ? [2,6] : [6,3];
  } else if (phase === WORK) {
    if (next) tip = (tip + 1) % 4;
    for (let i = 0; i < KEYS.length; ++i) {
      if (p.held(KEYS[i])) tool = tool === -1 ? i : -2;
    }
    if (tool >= 0) tip = 0;
    if (tool === 0) {
      if (p.pressed("heat")) w.sound("heat");
      temp = Math.min(max, temp + w.value("heat_rate"));
      if (temp === max) phase = BURNT;
      else if (w.tick % 23 === 0) w.effect("sparks", {x:-.525,y:-1.85,z:0.65});
    } else if (tool === 1 || tool === 2) {
      const i = tool - 1;
      if (temp > min) {
        temp = Math.max(min, temp - w.value("air_rate"));
        ++air[i];
        if (air[i] >= breath) {
          air[i] = 0;
          if (step[i] >= goal[i]) phase = BURST;
          else {
            ++step[i];
            w.sound(step[i] === goal[i] ? "chime" : "notch");
          }
        }
      }
    } else if (tool === 3 && temp > 0) {
      if (p.pressed("cool")) w.sound("cool");
      temp = Math.max(0, temp - w.value("cool_rate"));
      if (w.tick % 18 === 0) w.effect("dust", {x:-.53,y:1.55,z:.4});
      if (temp === 0 && step[0] === goal[0] && step[1] === goal[1]) {
        ++orders;
        phase = orders === 1 ? SOLD : FINISHED;
        w.sound(phase === SOLD ? "sale" : "won");
        w.effect("sparks", {x:-1.7,y:0,z:.9}, {x:-.5,y:1,z:0});
        w.effect("sparks", {x:.7,y:0,z:.9}, {x:.5,y:1,z:0});
        if (phase === FINISHED) w.report("won", orders);
      }
    }
    if (phase === BURST || phase === BURNT) {
      ++cracks;
      broke = w.tick;
      w.sound("crack");
      w.effect("sparks", {x:-.525,y:.2,z:1.1});
      if (cracks === 2) w.report("lost", orders);
    }
  }
  const broken = phase === BURNT || phase === BURST;
  const sample = orders === 0 || phase === SOLD || phase === FINISHED ? 1 : 2;
  w.set("phase",phase);
  w.set("sample",sample);
  w.set("orders",orders);
  w.set("cracks",cracks);
  w.set("tip",tip);
  w.set("temp",temp);
  w.set("heat",Math.floor(temp/10));
  w.set("broken_at",broke);
  for (let i = 0; i < 2; ++i) {
    w.set(PARTS[i],step[i]);
    w.set(PARTS[i]+"goal",goal[i]);
    w.set(PARTS[i]+"air",air[i]);
    for (let k = 0; k < 6; ++k) {
      slide(w,320+i*10+k,k < step[i] ? 463+26*k : 1100);
    }
    slide(w,340+i,463+(goal[i]-1)*26);
    slide(w,344+i,463+(goal[i]-1)*26);
    slide(w,342+i,(step[i] === goal[i] && !air[i]) || phase !== WORK ? 1100 :
          452 + 26 * Math.min(5,step[i]) + 22 * air[i]/breath);
    slide(w,68+i,sample === i+1 ? 97 : 1100);
  }
  for (let i = 0; i < 4; ++i) slide(w,364+i,tool === i && phase === WORK ? [85,239,397,554][i] : 1100);
  slide(w,90,451+154*temp/max);
  slide(w,91,451+154*temp/max);
  showShape(w,step[0],step[1],temp,broken);
  fragments(w,broken,w.tick-broke);
  const caption = statusLine(phase,cracks,temp,tip,tool,step[0]===goal[0],step[1]===goal[1]);
  w.button("prompt",caption,{x:12,y:330,width:616,height:25});
});
