// The moving tray is a static body. A tap selects a neighbouring place
// and a held direction repeats after enough time to finish one slide.
function moveTray(w: World, step: number) {
  const p = w.player(1);
  const dir = Number(p.held("right")) - Number(p.held("left"));
  let lane = w.value("lane"), wait = w.value("repeat");
  if (!dir) wait = 0;
  else if (p.pressed("left") || p.pressed("right") || !wait) {
    lane = Math.max(-2, Math.min(2, lane + dir));
    wait = 16;
  } else wait--;
  w.set("lane", lane);
  w.set("repeat", wait);
  const tray = w.body(10)!;
  const x = tray.position.x + Math.max(-step, Math.min(step, lane*w.value("spacing") - tray.position.x));
  tray.place(x, tray.position.y, 0);
  return x;
}

// One star per order. A pepper reaches the same place before every
// star except the first. Late arrivals can slip past without a lid.
const orders = [0,-1,1,2,-1,-2,0,1];
const firstStar = 140;
const interval = 130;

// Start below the counter. Each item enters with downward velocity so
// the earlier pepper clears the next star before their paths meet.
const flight = 90;
function falling(w: World, clock: number, spicy: boolean) {
  const food = w.body(spicy ? 21 : 20)!;
  const first = firstStar - (spicy ? w.value("lead") : 0);
  const wave = Math.max(0, Math.ceil((clock-first)/interval));
  const remaining = first + interval*wave - clock;
  if (wave >= orders.length || (spicy && !wave) || remaining > flight) {
    food.place(0, 10, .1);
    return;
  }
  const progress = 1 - remaining/flight;
  const radius = food.shape.kind === "ball" ? food.shape.radius : 0;
  const ground = w.body(10)!.position.y + radius;
  const y = ground + (2.95-ground)*(1-progress*(.4+.6*progress));
  const target = orders[wave]*w.value("spacing");
  const sway = .13*Math.sin(progress*Math.PI*2);
  food.place(target+sway, y, .1);
  food.turn(0, 0, Math.sin(sway), Math.cos(sway));
  if (remaining === 0) return {x:target, y, z:.2};
}
