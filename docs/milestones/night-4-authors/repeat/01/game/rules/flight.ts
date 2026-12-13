// The cave is played in the XY plane. All movement is rule-positioned.
const bugs = ["one", "two", "three"];
const roosts = ["first", "second", "third"];

function nearCurrent(x: number, centre: number, width: number): number {
  const offset = (x - centre) / width;
  return Math.max(0, 1 - offset * offset);
}

// An axis-aligned lantern and a tilted rectangle intersect iff their
// projections overlap along both pairs of face normals.
function stone(w: World, x: number, y: number, hx: number, hy: number): boolean {
  for (let id = 100; id <= 116; id++) {
    const rock = w.body(id);
    if (!rock || rock.shape.kind !== "box") continue;
    const dx = x - rock.position.x;
    const dy = y - rock.position.y;
    const a = rock.shape.size.x / 2;
    const b = rock.shape.size.y / 2;
    const c = 1 - 2 * rock.rotation.z * rock.rotation.z;
    const s = 2 * rock.rotation.z * rock.rotation.w;
    const u = Math.abs(c);
    const v = Math.abs(s);
    if (Math.abs(dx) > hx + a * u + b * v) continue;
    if (Math.abs(dy) > hy + a * v + b * u) continue;
    if (Math.abs(dx * c + dy * s) > a + hx * u + hy * v) continue;
    if (Math.abs(dy * c - dx * s) > b + hx * v + hy * u) continue;
    return true;
  }
  return false;
}

function lantern(w: World, frame: Body, x: number, y: number, tick: number, lit: boolean) {
  // Translate the rigid parts as a group. The flame flickers down into the base.
  for (let id = 10; id <= 18; id++) {
    const b = w.body(id);
    if (!b) continue;
    b.place(x + b.position.x - frame.position.x, y + b.position.y - frame.position.y, b.position.z);
  }
  const life = 1 - tick / w.value("duration");
  const level = y - (1 - life) * 0.090;
  const sway = .04 * Math.sin(.42 * w.tick);
  const height = .052 * Math.cos(.27 * w.tick);
  const fire = lit ? x : -40;
  w.body(19)?.place(fire, level - .13, .215);
  w.body(20)?.place(fire + sway, level + .075 + height, .247);
  w.body(21)?.place(fire, level - .17, .336);
  const seconds = Math.ceil((w.value("duration") - tick) / 60);
  w.set("seconds", seconds);
  for (let j = 0; j < w.value("duration") / 60; j++) {
    const mark = w.body(340 + j);
    if (mark) w.body(330 + j)?.place(j < seconds ? mark.position.x : -40, mark.position.y, 1.45);
  }
}

function streamers(w: World, t: number) {
  const fall = .050 * w.tick + .31 * (1 - Math.cos(t * .04));
  for (let s = 0; s < 2; s++) {
    const direction = s === 0 ? -1 : 1;
    const start = 60 + s * 20;
    for (let j = 0; j < 12; j++) {
      const dash = w.body(start + j);
      if (!dash) continue;
      const at = j < 6 ? Math.floor(j/2) * 2.3 : (j - 6) * 1.15;
      const move = j < 6 ? fall : fall * (1.2 + .09 * (j % 3));
      const y = direction * ((at + move + 1.15) % 6.9 - 3.45);
      dash.place(dash.position.x, y, dash.position.z);
    }
  }
}

function fly(w: World, n: number, t: number, x: number, y: number, hide: boolean) {
  const head = 30 + 10 * n;
  const flap = .72 + .47 * Math.sin(t * .38 + 2 * n);
  if (hide) x = 40;
  w.body(head)?.place(x, y, 0);
  w.body(head + 1)?.place(x, y, .127);
  for (let k = 0; k < 2; k++) {
    const side = 2 * k - 1;
    const wing = w.body(head + 2 + k);
    wing?.place(x + side * (.12 + .110 * Math.sin(flap)), y + .175 + .14 * Math.cos(flap), -.036);
    wing?.turn(0, 0, -side * Math.sin(flap/2), Math.cos(flap/2));
  }
  w.body(head + 4)?.place(x, y + .212, .088);
  w.body(head + 5)?.place(x - .036, y + .021, .284);
  w.body(head + 6)?.place(x - .445, y - .07 + .13 * Math.sin(.071 * t), -.008);
  w.body(head + 7)?.place(x + .39, y + .221 + .13 * Math.cos(.081 * t), -.014);
}

function replay(w: World, won: boolean, empty: boolean): boolean {
  const line = won ? "3 SAFE!  PLAY AGAIN" : empty ? "FLAME OUT!  TRY AGAIN" : "ROCK HIT!  TRY AGAIN";
  return w.button("retry", line, {x: 177, y: 158, width: 286, height: 44});
}

rule("flight", w => {
  const frame = w.body(10);
  if (!frame || frame.shape.kind !== "box") return;
  const pilot = w.player(1);
  const finished = w.outcome?.result === "won" || w.outcome?.result === "lost";
  let reset = pilot.pressed("restart");
  if (finished && !reset) {
    reset = replay(w, w.outcome?.result === "won", w.value("seconds") === 0);
    if (!reset) return;
  }
  if (reset) w.report("playing");
  const dx = Number(pilot.held("right")) - Number(pilot.held("left"));
  const dy = Number(pilot.held("up")) - Number(pilot.held("down"));
  const moving = !reset && (w.value("flight") === 1 || dx !== 0 || dy !== 0);
  const t = moving ? w.value("elapsed") + 1 : 0;
  let x = reset ? w.value("start_x") : frame.position.x;
  let y = reset ? w.value("start_y") : frame.position.y;
  let vx = 0;
  let vy = 0;
  if (moving) {
    const down = nearCurrent(x, w.value("stream_a"), w.value("spread"));
    const up = nearCurrent(x, w.value("stream_b"), w.value("spread"));
    const gust = w.value("wind") * (1 + .25 * Math.sin(.04 * t));
    const speed = w.value("thrust") / Math.max(1, Math.sqrt(dx * dx + dy * dy));
    const targetX = dx * speed + .38 * Math.sin(t * .043);
    const targetY = dy * speed + (up - down) * gust + .32 * Math.sin(t * .059);
    vx = w.value("vx") + w.value("response") * (targetX - w.value("vx"));
    vy = w.value("vy") + w.value("response") * (targetY - w.value("vy"));
    x += vx / 60;
    y += vy / 60;
  }

  const hx = frame.shape.size.x / 2;
  const hy = frame.shape.size.y / 2;
  const crash = moving && stone(w, x, y, hx, hy);
  const empty = t >= w.value("duration");
  let total = 0;
  for (let n = 0; n < 3; n++) {
    let home = !reset && w.value(bugs[n]) === 1;
    const fx = w.value(roosts[n] + "_x") + .21 * Math.sin(.043 * t + n * 2);
    const fy = w.value(roosts[n] + "_y") + .24 * Math.sin(.066 * t + n * 3);
    const rx = Math.max(0, Math.abs(x - fx) - hx);
    const ry = Math.max(0, Math.abs(y - fy) - hy);
    const bug = w.body(30 + n * 10);
    if (!bug || bug.shape.kind !== "ball") continue;
    const radius = bug.shape.radius + w.value("reach");
    if (moving && !home && !crash && !empty && rx * rx + ry * ry <= radius * radius) {
      home = true;
      w.effect("sparks", {x:fx, y:fy, z:.5});
    }
    fly(w, n, w.tick, fx, fy, home);
    if (home) total++;
    w.set(bugs[n], Number(home));
  }
  w.set("elapsed", t);
  w.set("flight", Number(moving));
  w.set("flies", total);
  w.set("vx", vx);
  w.set("vy", vy);
  lantern(w, frame, x, y, t, !crash && !empty);
  streamers(w, t);

  if (crash || empty || total === 3) {
    const win = total === 3;
    if (!win) w.effect("dust", {x,y,z:.5});
    w.report(win ? "won" : "lost", total);
    replay(w, win, empty);
  }
});
