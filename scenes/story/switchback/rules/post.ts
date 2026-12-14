// Roll the mail capsule on the bridge. Only the solver can put it on a stamp,
// a bell or the final green apron. The gold bell lanes are optional.
const NAMES = ["", "PINES", "GORGE", "SUMMIT"];

function approach(error: number, limit: number): number {
  return Math.max(-limit, Math.min(error, limit));
}

function chase(w: World, p: Vec3, view: View, radius: number): void {
  // At a missed jump, tip into a bird's-eye view through the gap. A level
  // chase camera would lose the player behind the edge of the deck.
  const drop = Math.max(0, radius - .02 - p.y);
  const scale = 1 - .9 * Math.min(1, drop / (radius + 1.8));
  const z = p.z + w.value("boom") * scale;
  view.look({x: p.x, y: view.position.y, z},
            {x: p.x, y: w.value("aim") - drop, z: z - w.value("reach") * scale});
}

function roll(w: World, ball: Body, grounded: boolean): void {
  if (ball.shape.kind !== "ball") return;
  const keys = w.player(1);
  const x = Number(keys.held("right")) - Number(keys.held("left"));
  const z = Number(keys.held("down")) - Number(keys.held("up"));
  const v = ball.velocity;
  // Steering on snow is much stronger than the air rudder. Match the spin
  // impulse to the change in speed to avoid skidding at the contact patch.
  const dx = approach(w.value("side") * x - v.x, grounded ? .4 : .045);
  const dz = approach(w.value("speed") * z - v.z, grounded ? .5 : .045);
  const jump = grounded && keys.pressed("jump");
  if (jump) {
    w.sound("hop");
    w.effect("dust", {x: ball.position.x, y: 0, z: ball.position.z});
  }
  ball.push(dx, jump ? 4.35 : 0, dz);
  ball.spin(dz / ball.shape.radius, 0, -dx / ball.shape.radius);
}

function panel(w: World, name: string, text: string, x: number, y: number, width: number): void {
  w.button(name, text, {x, y, width, height: 24});
}

rule("post", w => {
  const ball = w.body(1);
  const view = w.view(2);
  if (!ball || !view || ball.shape.kind !== "ball") return;
  const p = ball.position;
  const stage = w.value("stage");
  let mail = w.value("mail");
  let bells = w.value("bells");
  let stamped = w.value("stamped");
  let result = w.outcome?.result;
  if (!result && !w.value("delivered")) {
    chase(w, p, view, ball.shape.radius);
    const grounded = p.y > ball.shape.radius - .04 && ball.touching.some(id => id >= 10 && id < 100);
    if (!stamped && grounded && w.touching(1, 10)) {
      stamped = 1;
      w.set("stamped", stamped);
      w.effect("sparks", p);
      w.sound("stamp");
    }
    for (let tile = 12; tile <= 13; tile++) {
      const key = "rung" + tile;
      if (grounded && w.touching(1, tile) && !w.value(key)) {
        w.set(key, 1);
        bells++;
        w.set("bells", bells);
        w.effect("sparks", p);
        w.sound("bell");
      }
    }
    if (p.y < -1.8) {
      result = "lost";
      w.sound("miss");
    } else if (stamped && grounded && w.touching(1, 11)) {
      mail++;
      ball.stop();
      w.set("mail", mail);
      w.set("delivered", 1);
      if (stage === NAMES.length - 1) {
        result = "won";
        w.sound("finish");
        for (const x of [-1, 0, 1]) {
          w.effect("sparks", {x: p.x + x, y: p.y, z: p.z});
        }
      }
    } else {
      roll(w, ball, grounded);
    }
    if (result) w.report(result, mail * 100 + bells * 25);
  }

  panel(w, "stage", stage + "/3 " + NAMES[stage], 10, 9, 148);
  panel(w, "tally", "MAIL " + mail + "   BELLS " + bells, 430, 9, 200);
  let hint = stamped ? "DELIVER AT GREEN" : "STAMP AT BLUE";
  const post = w.body(10);
  if (post) {
    if (!stamped && p.z < post.position.z - 1) hint = "GO BACK FOR BLUE";
    if (stamped && Math.abs(p.z - post.position.z) < 5) hint = "STAMPED!  GO GREEN";
  }
  for (let i = 0; i < w.value("gaps"); i++) {
    const launch = w.body(w.value("ramp" + i));
    if (launch && p.z > launch.position.z - 1 && p.z < launch.position.z + 7) {
      hint = "JUMP ON YELLOW!";
    }
  }
  if (result) {
    hint = result === "won" ? "WON!  ALL MAIL DELIVERED" : "LOST!  OFF THE BRIDGE";
    panel(w, "result", hint, 146, 324, 348);
  } else {
    panel(w, "keys", "ARROWS ROLL   SPACE JUMP", 10, 324, 304);
    panel(w, "route", hint, 366, 324, 264);
  }
});
