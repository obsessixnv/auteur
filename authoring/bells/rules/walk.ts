// Yellow walks freely. Red balances at the far shoulder of the load until
// yellow has crossed the dispatch gate and stopped, facing the same way.
rule("approach", w => {
  if (w.value("stage") !== 1) return;
  const lane = w.value("walk_lane"), rack = w.value("walk_z");
  const guided = w.value("guided");
  const user = w.player(1);
  if (user.pressed("retry") || (!guided && user.pressed("skip"))) {
    w.set("guided",user.pressed("retry") ? 0 : 1);
    w.set("retry",1);
    return;
  }
  const who = guided ? guide(user,w.tick) : user;
  steer({...w, player: () => who}, 1, 0, true);
  const rest: number[][] = [];
  for (let i=0; i<16; i++) rest.push([lane, 0, rack, 0, 0]);
  follow(w, rest, 100, lane, undefined, undefined, 6);

  const pelvis = w.body(12)!, chest = w.body(10)!, p = pelvis.position;
  const up = rotate(chest.rotation, v(0, 1, 0));
  const front = rotate(chest.rotation, v(0, 0, 1));
  const standing = chest.position.y > 1 && up.y > .90;
  const gx = w.value("walk_flag_x"), gz = w.value("walk_flag_z");
  const inside = Math.abs(p.x-gx) < .52 && Math.abs(p.z-gz) < .075;
  const active = standing && inside && front.z > .57 && pelvis.velocity.z > 0;
  const through = w.value("walk_gate") || active;
  if (active && !w.value("walk_gate")) {
    w.set("walk_gate", 1);
    w.soundAt("bell", v(gx,1.22,gz), .72);
    w.effect("sparks", v(gx-.74,1.22,gz));
    w.effect("sparks", v(gx+.74,1.22,gz));
  }

  const dx = (through ? -lane : gx)-p.x;
  const dz = (through ? rack : gz)-p.z;
  const distance = Math.hypot(dx, dz);
  const close = Math.abs(dx)<.135 && Math.abs(dz)<.14;
  // A contact can linger as the shoe rises. Require both centres near
  // their planted height and both leg forecasts parked before handing off.
  const feetDown = [22,32].every(id => w.touching(1,id) && w.body(id)!.position.y<.055);
  const parked = ["x","z","a"].every(key => {
    const k = "p1_"+key;
    return [1,2,3].every(i => w.value(k+i)===w.value(k+"0"));
  });
  const still = dot(pelvis.velocity,pelvis.velocity) < .16**2;
  const aligned = standing && front.z > .971;

  const steering = ["left","right","forward","back","steer","throttle"].some(k => who.held(k));
  const ready = through && close && aligned && feetDown && parked && still && !steering;
  const count = ready ? w.value("walk_ready")+1 : 0;
  if (count !== w.value("walk_ready")) w.set("walk_ready", count);
  if (count === 10) {
    w.set("order", 1);
    w.set("arrived", 1);
  }

  // The shot starts beneath the station eaves. Move clear of the roof
  // before rising above the players. Filter out the sway of each hip.
  const camera = w.view(90)!;
  const progress = cap(1+(p.z-rack+.30)/3.4,0,1);
  const rise = ease((progress-.51)/.49);
  const x = mix(-.27,p.x-.44,progress);
  const eye = v(mix(cap(x,-.95,.95),x,rise), 2.57+.95*rise, mix(-7.203,-4.75,progress));
  const mark = v(p.x+.76*(1-progress),.93-.3*progress,p.z+1-.37*progress);
  const damp = w.tick ? .064 : 1;
  camera.look(along(camera.position,eye,damp), along(camera.target,mark,damp));

  const heading = Math.atan2(front.z*dx-front.x*dz, front.x*dx+front.z*dz);
  const direction = Math.abs(heading)<.11 ? "AHEAD" : heading>0 ? "A LEFT" : "D RIGHT";
  let hint = distance.toFixed(1)+" M  "+direction;
  if (through && close) hint = aligned ? "RELEASE TO STOP" : front.x>0 ? "D  FACE THE BOX" : "A  FACE THE BOX";
  if (through && dz<-.08 && !close) hint = "S  BACK UP";
  if (!standing) hint = "OFF BALANCE";
  w.button("walk_goal",through ? "JOIN RED AT THE BOX" : "BETWEEN RED FLAGS",
           {x:9,y:9,width:254,height:24});
  w.button("walk_bearing",hint,{x:392,y:9,width:239,height:24});
  w.button("walk_keys",guided ? "GUIDED   R TO TAKE OVER" : "WASD   Q SLOW   SPACE GUIDE   R RETRY",{x:52,y:327,width:536,height:24});
});
