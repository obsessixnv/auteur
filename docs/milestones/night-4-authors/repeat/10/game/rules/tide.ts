// The deck and the ball are kinematic. In the deck frame the ball rolls
// downhill under gravity. The frame rotates around the centre of the deck.
function multiply(a: Quat, b: Quat): Quat {
  const x = a.w*b.x + a.x*b.w + a.y*b.z - a.z*b.y;
  const y = a.w*b.y - a.x*b.z + a.y*b.w + a.z*b.x;
  const z = a.w*b.z + a.x*b.y - a.y*b.x + a.z*b.w;
  const w = a.w*b.w - a.x*b.x - a.y*b.y - a.z*b.z;
  const length = Math.hypot(x, y, z, w);
  return {x:x/length, y:y/length, z:z/length, w:w/length};
}

function rotate(q: Quat, p: Vec3): Vec3 {
  const tx = 2*(q.y*p.z - q.z*p.y);
  const ty = 2*(q.z*p.x - q.x*p.z);
  const tz = 2*(q.x*p.y - q.y*p.x);
  return {
    x:p.x + q.w*tx + q.y*tz - q.z*ty,
    y:p.y + q.w*ty + q.z*tx - q.x*tz,
    z:p.z + q.w*tz + q.x*ty - q.y*tx
  };
}

function slope(x: number, z: number): Quat {
  const a = Math.hypot(x,z);
  const s = a ? Math.sin(a/2)/a : 0;
  return {x:z*s,y:0,z:-x*s,w:Math.cos(a/2)};
}

// A crossing must put the whole marble between the inner faces of the buoys.
function clears(a: number, b: number, oldSide: number, side: number,
                line: number, low: number, high: number, margin: number): boolean {
  if (a >= line || b < line) return false;
  const cross = oldSide + (side-oldSide)*(line-a)/(b-a);
  return cross >= low+margin && cross <= high-margin;
}

rule("tide", w => {
  const player = w.player(1);
  const result = w.outcome && w.outcome.result;
  const end = result === "won" || result === "lost";
  const clicked = end && w.button("again",result === "won" ? "DOCKED!  R TO RETRY" : "SPLASH!  R TO RETRY",
                                  {x:192,y:322,width:256,height:28});
  const fresh = player.pressed("retry") || clicked;
  if (end && !fresh) return;
  if (fresh) w.report("playing");
  const ball = w.body(80)!;
  const buoy = w.body(130)!;
  const cup = w.body(152)!;
  if (ball.shape.kind !== "ball" || buoy.shape.kind !== "ball" || cup.shape.kind !== "box") return;
  const radius = ball.shape.radius;
  const gap = radius + buoy.shape.radius;
  const cupRadius = cup.shape.size.x/2;
  const value = (key:string) => fresh ? 0 : w.value(key);
  const inverse = slope(-w.value("tilt_x"),-w.value("tilt_z"));
  const local = (id:number) => rotate(inverse,w.body(id)!.position);
  const startX = fresh ? w.value("start_x") : w.value("x");
  const startZ = fresh ? w.value("start_z") : w.value("z");
  let x = startX, z = startZ;
  let vx = value("vx"), vz = value("vz");
  let gates = value("gates"), fall = value("fall"), sink = value("sink");
  let roll = {x:value("roll_x"),y:value("roll_y"),z:value("roll_z"),w:fresh ? 1 : w.value("roll_w")};
  const brake = player.held("brake") || !!fall || !!sink;
  const dx = brake || fresh ? 0 : Number(player.held("right")) - Number(player.held("left"));
  const dz = brake || fresh ? 0 : Number(player.held("down")) - Number(player.held("up"));
  const magnitude = w.value("angle")/Math.max(1,Math.hypot(dx,dz));
  const k = fall ? 0 : w.value(brake ? "brake_stiffness" : "stiffness");
  const tx = value("tilt_x")*(1-k) + k*magnitude*dx;
  const tz = value("tilt_z")*(1-k) + k*magnitude*dz;
  const tilt = slope(tx,tz);
  const change = multiply(tilt,inverse);
  const clock = value("clock") + Number(!!(value("clock") || dx || dz));
  const goal = local(152);
  let y = radius;

  if (fall) {
    // Continue along the tangent from the rim. Gravity acts in world Y.
    ++fall;
    x += vx/60;
    z += vz/60;
    roll = multiply(slope(vx/(60*radius),vz/(60*radius)),roll);
  } else if (sink) {
    x += (goal.x-x)*.24;
    z += (goal.z-z)*.24;
    ++sink;
    y -= radius*Math.min(1,sink/15);
    if (sink >= 15) {
      w.effect("sparks",rotate(tilt,{x,y:radius,z}));
      w.report("won",clock);
    }
  } else {
    // A solid sphere has moment of inertia 2mr^2/5. Its acceleration
    // along the tilted surface is 5g sin(angle)/7 before rolling resistance.
    const a = Math.hypot(tx,tz);
    const acceleration = a ? w.value("gravity")*5*Math.sin(a)/(7*a) : 0;
    const drag = Math.exp(-w.value(brake ? "brake_drag" : "drag")/60);
    vx = (vx+acceleration*tx/60)*drag;
    vz = (vz+acceleration*tz/60)*drag;
    x += vx/60;
    z += vz/60;
    for (let id=130;id<=133;id++) {
      const post = local(id);
      const distance = Math.hypot(x-post.x,z-post.z);
      if (distance >= gap || !distance) continue;
      const nx = (x-post.x)/distance, nz = (z-post.z)/distance;
      const incident = Math.min(0,nx*vx+nz*vz);
      x = post.x+gap*nx;
      z = post.z+gap*nz;
      vx -= nx*incident*(1+w.value("bounce"));
      vz -= nz*incident*(1+w.value("bounce"));
    }
    roll = multiply(slope((x-startX)/radius,(z-startZ)/radius),roll);
    const first = local(130);
    const second = local(132);
    if ((gates === 0 && clears(startX,x,startZ,z,first.x,first.z,local(131).z,gap)) ||
        (gates === 1 && clears(-startZ,-z,startX,x,-second.z,second.x,local(133).x,gap))) {
      ++gates;
      w.effect("sparks",rotate(tilt,{x,y:radius,z}));
    }
    let supported = false;
    for (let id=100;id<=102;id++) {
      const deck = w.body(id)!;
      const center = local(id);
      if (deck.shape.kind === "box" && Math.abs(center.x-x) <= deck.shape.size.x/2 &&
                                      Math.abs(center.z-z) <= deck.shape.size.z/2) supported = true;
    }
    if (!supported) fall = 1;
    if (gates === 2 && Math.hypot(goal.x-x,goal.z-z) < cupRadius) {
      vx = vz = 0;
      sink = 1;
    }
  }

  for (const piece of w.bodies) {
    if (piece.id < 100) continue;
    const id = piece.id;
    let pos = rotate(change,piece.position);
    if (id >= 142 && id < 152) {
      const old = rotate(inverse,piece.position);
      const high = id < 146 ? (gates > Math.floor((id-142)/2) ? .53 : -.38) :
                              (gates === Math.floor((id-146)/2) ? .03 : -.15);
      pos = rotate(tilt,{x:old.x,y:high,z:old.z});
    }
    const q = multiply(change,piece.rotation);
    piece.place(pos.x,pos.y,pos.z);
    piece.turn(q.x,q.y,q.z,q.w);
  }
  const pos = {...rotate(tilt,{x,y,z})};
  if (fall) {
    pos.y -= w.value("gravity")*((fall-1)/60)*((fall-1)/60)/2;
    const sea = w.body(5)!;
    const level = sea.position.y + (sea.shape.kind === "box" ? sea.shape.size.y/2 : 0);
    if (pos.y <= level) {
      w.effect("dust",{x:pos.x,y:level+.1,z:pos.z});
      w.report("lost",gates);
    }
  }
  const q = multiply(tilt,roll);
  ball.place(pos.x,pos.y,pos.z);
  ball.turn(q.x,q.y,q.z,q.w);
  const pip = rotate(q,{x:0,y:radius*.80,z:0});
  w.body(81)!.place(pos.x+pip.x,pos.y+pip.y,pos.z+pip.z);
  w.body(82)!.place(pos.x-pip.x,pos.y-pip.y,pos.z-pip.z);
  w.set("x",x); w.set("z",z); w.set("vx",vx); w.set("vz",vz);
  w.set("tilt_x",tx); w.set("tilt_z",tz);
  w.set("roll_x",roll.x); w.set("roll_y",roll.y); w.set("roll_z",roll.z); w.set("roll_w",roll.w);
  w.set("clock",clock); w.set("seconds",Math.floor(clock/6)/10);
  w.set("gates",gates); w.set("fall",fall); w.set("sink",sink);
});
