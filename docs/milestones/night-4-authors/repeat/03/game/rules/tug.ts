// Angles in degrees, measured clockwise from the green berth.
const fittings = [
  [0, .22, 0], [-.04, .47, 0], [-.04, .59, 0], [.02, .84, 0],
  [.02, 1.15, 0], [.02, 1.33, 0], [.25, 1.48, 0], [-.76, .92, 0],
  [-.76, 1.3, 0], [-.76, 1.43, 0], [.89, .71, 0], [1.15, .62, 0],
  [1.19, .927, 0], [-.87, .38, -.625], [.79, .38, -.625], [.48, .98, -.48],
  [-.87, .38, .625], [.79, .38, .625], [.48, .98, .48]
];

function tug(w: World, x: number, z: number, heading: number, speed: number) {
  const rad = heading * Math.PI / 180;
  const c = Math.cos(rad), s = Math.sin(rad);
  for (let i=0; i<fittings.length; i++) {
    const [u,h,v] = fittings[i];
    const part = w.body(100+i)!;
    part.place(x+c*u-s*v,h,z+s*u+c*v);
    part.turn(0,-Math.sin(rad/2),0,Math.cos(rad/2));
  }
  // Prop wash flares outward as the tug picks up speed.
  for (let i=0; i<5; i++) {
    const wash = w.body(140+i)!;
    const u = -Math.sign(speed)*(1.55+i*.24+(w.tick%10)/42);
    const v = ((i%2)-.5)*(.48+i*.13);
    wash.place(x+c*u-s*v,Math.abs(speed)>.22+i*.68 ? .055 : -2,z+s*u+c*v);
    wash.turn(0,-Math.sin(rad/2),0,Math.cos(rad/2));
  }
}

// Check the hull and each quay on all four independent separating axes.
function blocked(w: World, x: number, z: number, heading: number): boolean {
  const hull = w.body(100)!.shape;
  if (hull.kind !== "box") return true;
  const a = hull.size.x/2, b = hull.size.z/2;
  const rad = heading*Math.PI/180;
  const c = Math.cos(rad), s = Math.sin(rad);
  const ac = Math.abs(c), as = Math.abs(s);
  for (let id=10; id<=19; id++) {
    const wall = w.body(id)!;
    if (wall.shape.kind !== "box") continue;
    const l = wall.shape.size.x/2, d = wall.shape.size.z/2;
    const u = x-wall.position.x, v = z-wall.position.z;
    if (Math.abs(u)>l+ac*a+as*b || Math.abs(v)>d+as*a+ac*b) continue;
    if (Math.abs(u*c+v*s)>a+ac*l+as*d || Math.abs(v*c-u*s)>b+as*l+ac*d) continue;
    return true;
  }
  return false;
}

function telegraph(w: World, angle: number, speed: number, left: number, message: string) {
  w.button("title","WHISTLE BAY",{x:8,y:6,width:154,height:26});
  w.button("time","TIDE "+Math.ceil(left/60)+" S",{x:166,y:6,width:132,height:26});
  const bearing = Math.round(angle+450)%360;
  const rose = ["N","NE","E","SE","S","SW","W","NW"];
  const direction = rose[Math.round(bearing/45)%8]+" "+("00"+bearing).slice(-3);
  w.button("course",direction,{x:302,y:6,width:110,height:26});
  w.button("speed",speed.toFixed(1)+" M/S",{x:416,y:6,width:128,height:26});
  w.button("orders",message,{x:8,y:322,width:624,height:30});
}

rule("harbour", w => {
  const helm = w.player(1);
  const guest = w.player(2);
  // One keyboard supplies both stations when no guest is connected.
  const engine = helm.value("session_players")>1 || guest.actions.length ? guest : helm;
  const rudder = Number(helm.held("starboard")) - Number(helm.held("port"));
  const throttle = Number(engine.held("ahead")) - Number(engine.held("astern"));
  const duration = w.value("limit")*60;
  let elapsed = w.value("elapsed"), angle = w.value("angle"), speed = w.value("speed");
  let moored = w.value("moored"), reason = w.value("reason");
  let {x,z} = w.body(100)!.position;
  let warning = "";
  const done = w.outcome && w.outcome.result!=="playing";
  const retry = w.button("again","RETRY",{x:548,y:6,width:84,height:26});
  const restart = retry || helm.pressed("retry") || guest.pressed("retry");
  if (restart) {
    elapsed = speed = angle = moored = reason = 0;
    x = w.value("spawn_x"); z = w.value("spawn_z");
    w.report("playing");
  } else if (!done && (elapsed || rudder || throttle)) {
    elapsed++;
    const next = (angle+540+rudder*w.value("turn_rate")/60)%360-180;
    if (!blocked(w,x,z,next)) angle = next;
    if (throttle) {
      const rate = throttle*speed<0 ? w.value("braking") : w.value("accel");
      speed = Math.max(-w.value("reverse"), Math.min(w.value("full"),speed+rate*throttle/60));
    } else {
      speed *= 1-w.value("drag")/60;
      if (Math.abs(speed)<.05) speed = 0;
    }
    const nx = x + speed*Math.cos(angle*Math.PI/180)/60;
    const nz = z + speed*Math.sin(angle*Math.PI/180)/60;
    if (blocked(w,nx,nz,angle)) {
      if (Math.abs(speed)>w.value("impact")) {
        reason = 1;
        w.effect("sparks",{x:nx,y:1,z:nz});
      } else {
        speed = 0;
        warning = "QUAY CONTACT  /  REVERSE CLEAR";
      }
    } else {
      x = nx; z = nz;
    }
    const zone = w.body(20)!, hull = w.body(100)!.shape;
    if (zone.shape.kind!=="box" || hull.kind!=="box") return;
    const dx = Math.abs(x-zone.position.x), dz = Math.abs(z-zone.position.z);
    const ready = dx<=(zone.shape.size.x-hull.size.x)/2 && dz<=(zone.shape.size.z-hull.size.z)/2;
    const aligned = Math.abs(angle)<=w.value("heading_limit");
    const slow = Math.abs(speed)<=w.value("safe");
    moored = ready && aligned && slow ? moored+1 : 0;
    if (moored) warning = "SECURING LINES  "+Math.floor(100*moored/w.value("hold"))+"%";
    else if (ready && !aligned) warning = "TURN THE RED BOW RIGHT  /  FACE EAST";
    else if (ready && !slow) warning = "BRAKE WITH DOWN  /  SLOW TO "+w.value("safe")+" M/S";
    else if (x>4 && z<-.6 && !warning) warning = "CENTER ON DOCK 7  /  FACE EAST  /  MAX "+w.value("safe")+" M/S";
    if (elapsed>=duration && !reason) reason = 2;
    if (!reason && moored>=w.value("hold")) reason = 3;
    if (reason) {
      if (reason===3) speed = 0;
      w.report(reason===3 ? "won" : "lost",reason===3 ? Math.ceil((duration-elapsed)/60) : 0);
      w.sound(reason===3 ? "whistle" : reason===1 ? "crunch" : "bell");
    } else if (elapsed===1 || (duration-elapsed<=300 && elapsed%60===0)) w.sound("bell");
  }
  let message = warning || "P1 A/D STEER    P2 UP AHEAD / DOWN BRAKE-REVERSE";
  if (reason===1) message="HULL BREACHED!  /  R TO RETRY";
  if (reason===2) message="TIDE TURNED!  /  R TO RETRY";
  if (reason===3) message="DOCK 7 SECURE!  /  "+Math.ceil((duration-elapsed)/60)+" S LEFT  /  R TO REPLAY";
  telegraph(w,angle,speed,duration-elapsed,message);
  if (done && !restart) return;
  for (let i=0; i<10; i++) {
    const lamp = w.body(160+i)!;
    lamp.place(lamp.position.x,(duration-elapsed)>i*duration/10 ? .898 : -2,lamp.position.z);
  }
  tug(w,x,z,angle,reason===1 ? 0 : speed);
  w.set("angle",angle);
  w.set("speed",speed);
  w.set("elapsed",elapsed);
  w.set("moored",moored);
  w.set("reason",reason);
});
