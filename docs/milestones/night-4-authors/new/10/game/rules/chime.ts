// Front-facing artwork is composed in logical pixels at the reference plane.
// Keeping each layer at the same projected scale keeps the pips on their weights.
function pin(w: World, id: number, x: number, y: number, angle: number = 0) {
  const part = w.body(id)!;
  const z = part.position.z;
  const scale = (w.view(1)!.position.z - z) / 960;
  part.place((x - 320) * scale, (180 - y) * scale, z);
  part.turn(0, 0, Math.sin(angle / 2), Math.cos(angle / 2));
}

const dots = [
  [[0, 0]],
  [[-5, -5], [5, 5]],
  [[0, 0], [-6, -8], [6, 8]],
  [[-6, -8], [6, 8], [-6, 8], [6, -8]]
];

function drawScale(w: World, slots: number[], selected: number, tilt: number) {
  const c = Math.cos(tilt), s = Math.sin(tilt);
  const pivot = 180 - w.value("pivot") * 40, pitch = w.value("pitch") * 40;
  function fit(id: number, x: number, y: number, turn: number = 0) {
    pin(w, id, 320 + x*c - y*s, pivot - x*s - y*c, tilt + turn);
  }
  fit(120, 0, 0);
  fit(121, 0, 6);
  fit(122, 0, -7);
  const span = w.value("span");
  for (let i = -span; i <= span; i++) {
    if (i !== 0) fit(130+i, pitch*i, 0);
  }
  const rail = w.body(120)!.shape;
  if (rail.kind !== "box") return;
  const end = rail.size.x * 20 - 3.5;
  fit(137, -end, 0);
  fit(138, end, 0);
  for (let n = 1; n <= 4; n++) {
    const k = 140 + 10*n, x = slots[n-1]*pitch;
    const weight = w.body(k)!.shape;
    if (weight.kind !== "box") continue;
    const h = weight.size.y * 40, center = 9 + h/2;
    fit(k, x, center);
    fit(k+1, x, center);
    fit(k+2, x, 11);
    fit(k+3, x, 11 + h);
    fit(k+4, x, 16 + h);
    for (let i = 0; i < n; i++) {
      const pip = dots[n-1][i];
      fit(k+5+i, x+pip[0], center+pip[1]);
    }
    if (n === selected) {
      fit(193+n, x, center);
      fit(191, x, 32+h, Math.PI/4);
      fit(192, x, -13);
    } else {
      pin(w, 193+n, -100, 0);
    }
  }
}

function swing(w: World, t: number) {
  const angle = 0.56 * Math.sin(t * .31) * Math.exp(-t * .047);
  const c = Math.cos(angle), s = Math.sin(angle);
  function bell(id: number, x: number, y: number) {
    pin(w, id, 320 + x*c + y*s, 25 + y*c - x*s, angle);
  }
  bell(100, -11*Math.sin(2*angle), 44);
  bell(101, 0, 24);
  bell(102, 0, 31);
  bell(103, 0, 37);
  bell(104, 0, 41);
  bell(105, 0, 44);
  bell(106, -10, 30);
}

// Read the click before drawing so the result frame contains only the replay button.
const buttons = [
  {x: 34,y:318,width:48,height:24}, {x: 88,y:318,width:48,height:24},
  {x:142,y:318,width:48,height:24}, {x:196,y:318,width:48,height:24},
  {x:260,y:318,width:111,height:24}, {x:377,y:318,width:111,height:24},
  {x:500,y:318,width:106,height:24}, {x:108,y:318,width:424,height:24}
];
function clicked(p: Player, box: Bounds) {
  const x = p.value("pointer_x"), y = p.value("pointer_y");
  return p.held("pointer_inside") && p.held("pointer_click") &&
         x >= box.x && x < box.x+box.width && y >= box.y && y < box.y+box.height;
}
function again(w: World, won: boolean) {
  const msg = won ? "LEVEL!  YOU WON  /  R TO REPLAY" : "TIME UP!  YOU LOST  /  R TO RETRY";
  w.button("again", msg, buttons[7]);
}
function controls(w: World, pick: number) {
  for (let i=0; i<4; i++) {
    const caption = pick === i+1 ? "<"+(i+1)+">" : ""+(i+1);
    w.button("pick"+i,caption,buttons[i]);
  }
  w.button("left","< LEFT",buttons[4]);
  w.button("right","RIGHT >",buttons[5]);
  w.button("reset","R RESET",buttons[6]);
}

rule("chime", w => {
  const p = w.player(1);
  const result = w.outcome && w.outcome.result;
  const over = result === "won" || result === "lost";
  const reset = p.pressed("reset") || clicked(p, buttons[over ? 7 : 6]);
  if (over) {
    if (!reset) {
      again(w, result === "won");
      const t = w.value("ring") + 1;
      if (t <= 150) { swing(w, t === 150 ? 0 : t); w.set("ring", t); }
      return;
    }
    w.report("playing");
  }

  const slots = reset ? [1,-4,3,-6] : [1,2,3,4].map(n => w.value("slot"+n));
  let pick = reset ? 4 : w.value("pick");
  let time = reset ? 0 : w.value("time");
  let count = reset ? 0 : w.value("repeat");
  const limit = w.value("limit"), needed = w.value("needed");
  const actions = ["one","two","three","four"];
  if (!reset && p.pressed("next")) pick = pick % 4 + 1;
  for (let i=0; i<4; i++) {
    if (!reset && (p.pressed(actions[i]) || clicked(p,buttons[i]))) pick = i+1;
  }
  const tap = Number(clicked(p,buttons[5])) - Number(clicked(p,buttons[4]));
  const held = Number(p.held("right")) - Number(p.held("left"));
  let step = tap;
  if (!held) count=0;
  else if (p.pressed("right") || p.pressed("left") || count === 0) {
    step=held;
    count=(p.pressed("right") || p.pressed("left")) ? 20 : 10;
  } else count--;
  let moved = false;
  if (reset) {
    count=0;
    w.set("ring",0); swing(w,0);
  } else if (step) {
    // At most one weight per socket. Skip the pivot and any occupied sockets.
    let target = slots[pick-1]+step;
    while (target === 0 || slots.includes(target)) target+=step;
    if (Math.abs(target)<=w.value("span")) {
      slots[pick-1]=target;
      moved=true;
      w.sound("click");
    }
  }
  if (time || moved) time++;
  let left = 0, right = 0;
  for (let i=0; i<4; i++) {
    const moment = (i+1)*slots[i];
    if (moment<0) left-=moment; else right+=moment;
    w.set("slot"+(i+1),slots[i]);
  }
  // The torsion spring limits travel. Angular inertia carries the arm past level.
  const target = w.value("max_tilt") * Math.tanh((left-right)/10);
  let angle = reset ? 0 : w.value("angle");
  let rate = (reset ? 0 : w.value("rate")) * w.value("drag")
             + (target-angle) * w.value("spring");
  if (Math.abs(rate)<1e-8 && Math.abs(angle-target)<1e-8) {
    angle=target;
    rate=0;
  }
  angle += rate;
  const level = left === right && Math.abs(angle)<w.value("level") && Math.abs(rate)<w.value("speed");
  const hold = level && !moved && !reset ? w.value("hold")+1 : 0;
  if (hold === 10) w.sound("lock");
  const seconds = Math.ceil((limit-time)/60);
  w.set("hold",hold);
  w.set("still",Math.floor(10*hold/60)/10);
  w.set("time",time);
  w.set("seconds",seconds);
  w.set("pick",pick);
  w.set("distance", Math.abs(slots[pick-1]));
  w.set("moment", Math.abs(slots[pick-1])*pick);
  w.set("repeat",count);
  w.set("arm_left",left);
  w.set("arm_right",right);
  w.set("rate",rate);
  w.set("angle",angle);
  drawScale(w,slots,pick,angle);
  for (let i=0;i<20;i++) pin(w,70+i, i<seconds ? 430.25+8.5*i : -100,62);
  for (let i=0;i<12;i++) pin(w,214+i, (i+1)*needed<=hold*12 ? 320+(i-5.5)*14.5 : -100,302);

  if (time>=limit || hold>=needed) {
    const won = time<limit;
    w.report(won ? "won" : "lost",won ? seconds : 0);
    again(w,won);
    w.sound(won ? "bell" : "dull");
    w.set("ring",0);
    if (won) {
      w.effect("sparks",{x:-.55,y:2.9,z:.6},{x:-1,y:1,z:0});
      w.effect("sparks",{x:.55,y:2.9,z:.6},{x:1,y:1,z:0});
    }
  } else controls(w,pick);
});
