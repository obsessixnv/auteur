// Route nodes are actual sleepers in the model. The same geometry guides both engines.
interface Engine {
  key: string;
  chassis: number;
  node: number;
  next: number;
  progress: number;
  angle: number;
  bypass: number;
  sent: number;
  route: number; // 0 pending, 1 blue, 2 gold
  x: number;
  z: number;
}

function readEngine(w: World, gold: boolean, reset: boolean): Engine {
  const key = gold ? "gold" : "blue";
  const chassis = gold ? 500 : 520;
  const start = gold ? 100 : 200;
  const pos = w.body(reset ? start : chassis)!.position;
  function get(field: string, initial: number): number {
    return reset ? initial : w.value(key + "_" + field);
  }
  return {
    key, chassis, x: pos.x, z: pos.z,
    node: get("node", start), next: get("next", start + 1),
    progress: get("progress", 0), angle: get("angle", 0),
    bypass: get("bypass", 0), sent: get("sent", 0), route: get("route", 0)
  };
}

function positionEngine(w: World, t: Engine) {
  w.set(t.key + "_node", t.node);
  w.set(t.key + "_next", t.next);
  w.set(t.key + "_progress", t.progress);
  w.set(t.key + "_angle", t.angle);
  w.set(t.key + "_bypass", t.bypass);
  w.set(t.key + "_sent", t.sent);
  w.set(t.key + "_route", t.route);
  // Offsets on the locomotive, measured from the chassis.
  const offsets = [[0,0],[0,0],[-.429,0],[-.445,0],[.22,0],[.698,0],[.34,0],
                   [.34,0],[.34,0],[-.67,0],[.806,0],[-.041,-.301],[-.041,.301]];
  const c = Math.cos(t.angle), s = Math.sin(t.angle);
  for (let i=0; i<offsets.length; i++) {
    const part = w.body(t.chassis + i)!;
    const dx = offsets[i][0], dz = offsets[i][1];
    part.place(t.x + c*dx - s*dz, part.position.y, t.z + s*dx + c*dz);
    part.turn(0, -Math.sin(t.angle/2), 0, Math.cos(t.angle/2));
  }
}

function successor(t: Engine): number {
  const n = t.node;
  if (n === 101 || n === 201) return t.bypass ? n + 9 : n + 1;
  if (n === 116 || n === 216) return n - 14;
  if (n === 106 || n === 206) return 300;
  if (n === 302) return t.route === 1 ? 303 : 313;
  if (n === 306 || n === 316) return 0;
  return n + 1;
}

function moveTrain(w: World, t: Engine) {
  let travel = w.value("speed") / 60;
  while (travel > 0 && t.next) {
    const p = w.body(t.node)!.position, q = w.body(t.next)!.position;
    const dx = q.x-p.x, dz = q.z-p.z;
    const length = Math.sqrt(dx*dx + dz*dz);
    const step = Math.min(travel, length - t.progress);
    t.progress += step;
    travel -= step;
    t.x = p.x + dx*t.progress/length;
    t.z = p.z + dz*t.progress/length;
    t.angle += (Math.atan2(dz,dx)-t.angle)*.35;
    if (t.progress < length) break;
    t.node = t.next;
    t.progress = 0;
    t.next = successor(t);
    // Stop at the home signal, before the facing points. Send locks in the route.
    if (t.node === 301) break;
  }
}

// Project the two chassis onto both pairs of local axes, including on the bends.
function overlap(w: World, a: Engine, b: Engine): boolean {
  const shapeA = w.body(a.chassis)!.shape;
  const shapeB = w.body(b.chassis)!.shape;
  if (shapeA.kind !== "box" || shapeB.kind !== "box") return false;
  const ca=Math.cos(a.angle), sa=Math.sin(a.angle);
  const cb=Math.cos(b.angle), sb=Math.sin(b.angle);
  for (const axis of [[ca,sa],[-sa,ca],[cb,sb],[-sb,cb]]) {
    const u=axis[0], v=axis[1];
    const dist=Math.abs((b.x-a.x)*u + (b.z-a.z)*v);
    const ra=(shapeA.size.x*Math.abs(ca*u+sa*v)+shapeA.size.z*Math.abs(ca*v-sa*u))/2;
    const rb=(shapeB.size.x*Math.abs(cb*u+sb*v)+shapeB.size.z*Math.abs(cb*v-sb*u))/2;
    if (dist > ra+rb) return false;
  }
  return true;
}

function blade(w: World, id: number, at: number, toward: number) {
  const p=w.body(at)!.position, q=w.body(toward)!.position;
  const lever=w.body(id)!;
  const a=Math.atan2(q.z-p.z,q.x-p.x);
  lever.place(p.x+.46*Math.cos(a), lever.position.y, p.z+.46*Math.sin(a));
  lever.turn(0,-Math.sin(a/2),0,Math.cos(a/2));
}

rule("pine_junction", w => {
  const player=w.player(1);
  const won=w.outcome?.result === "won";
  const lost=w.outcome?.result === "lost";
  const finished=won || lost;
  let running=w.value("running");
  let signal=w.value("signal"); // 1 gold waiting, 2 blue waiting
  let platform=w.value("platform");
  let roll=w.value("roll");
  let delivered=w.value("delivered");
  let fault=w.value("fault"); // 1 collision, 2 wrong platform
  let gold=readEngine(w,true,false);
  let blue=readEngine(w,false,false);

  const banner = won ? "BOTH HOME! 2/2 DELIVERED." :
                 lost ? (fault===1 ? "COLLISION! R TO TRY AGAIN." : "WRONG PLATFORM! R TO RETRY.") :
                 signal ? (signal===1 ? "GOLD" : "BLUE") + " AT D. PICK PLATFORM AND SEND." :
                 !roll ? "AVOID CRASHES. MATCH PLATFORMS." :
                 !running ? "PAUSED. SPACE TO RESUME." :
                 gold.sent && blue.sent ? "TO THE PLATFORMS. HOME " + delivered + "/2" :
                 "TRAINS STOP AT D. SPACE PAUSES.";
  const title=w.button("instructions",banner,{x:198,y:10,width:428,height:29});
  const ga=w.button("lever_a","A " + (gold.bypass ? "DETOUR" : "SHORT"),{x:8,y:324,width:112,height:29});
  const sb=w.button("lever_s","S " + (blue.bypass ? "DETOUR" : "SHORT"),{x:125,y:324,width:112,height:29});
  const dp=w.button("lever_d","D " + (platform ? "GOLD" : "BLUE"),{x:242,y:324,width:99,height:29});
  const go=w.button("start",finished ? "SPACE REPLAY" : signal ? "SPACE SEND" : running ? "SPACE PAUSE" : "SPACE GO",
                    {x:346,y:324,width:166,height:29});
  const restart=w.button("restart","R RESET",{x:517,y:324,width:115,height:29});
  const pressRun=player.pressed("run") || go || title;
  const reset=player.pressed("reset") || restart || (finished && pressRun);
  if (reset) {
    gold=readEngine(w,true,true);
    blue=readEngine(w,false,true);
    running=signal=platform=roll=delivered=fault=0;
    w.report("playing");
  } else {
    if (finished) return;
    if (gold.node===100 && (player.pressed("gold") || ga)) {
      gold.bypass=1-gold.bypass;
      w.sound("points");
    }
    if (blue.node===200 && (player.pressed("blue") || sb)) {
      blue.bypass=1-blue.bypass;
      w.sound("points");
    }
    const switchFree = !((gold.sent && gold.node<303) || (blue.sent && blue.node<303));
    if (switchFree && !(gold.sent && blue.sent) && (player.pressed("points") || dp)) {
      platform=1-platform;
      w.sound("points");
    }
    if (pressRun) {
      if (signal) {
        const waiting=signal===1 ? gold : blue;
        waiting.route=1+platform;
        waiting.sent=1;
        signal=0;
        running=1;
        w.sound("whistle");
      } else {
        running=1-running;
        if (running && !roll) w.sound("whistle");
      }
    }
    if (running) {
      roll++;
      const goldMoving=gold.next!==0, blueMoving=blue.next!==0;
      moveTrain(w,gold);
      moveTrain(w,blue);
      if (overlap(w,gold,blue)) {
        fault=1;
        w.effect("sparks",{x:(gold.x+blue.x)/2,y:1,z:(gold.z+blue.z)/2});
        w.effect("dust",{x:gold.x,y:1,z:gold.z});
        w.sound("crash");
      } else {
        for (const t of [gold,blue]) {
          if (t.node===301 && !t.sent) {
            signal=t===gold ? 1 : 2;
            running=0;
            w.sound("dings");
          }
          if (!t.next && (t===gold ? goldMoving : blueMoving)) {
            if (t.node===(t===gold ? 316 : 306)) {
              delivered++;
              w.sound(delivered===2 ? "arrival" : "dings");
              w.effect("sparks",{x:t.x,y:1,z:t.z});
            } else {
              fault=2;
              w.sound("wrong");
            }
          }
        }
      }
      if (fault || delivered===2) {
        running=0;
        w.report(fault ? "lost" : "won",delivered);
      }
    }
  }

  positionEngine(w,gold);
  positionEngine(w,blue);
  blade(w,400,101,gold.bypass ? 110 : 102);
  blade(w,401,201,blue.bypass ? 210 : 202);
  blade(w,402,302,platform ? 313 : 303);
  const stop=w.body(406)!, clear=w.body(407)!;
  stop.place(stop.position.x, running ? -2 : .35, stop.position.z);
  clear.place(clear.position.x, running ? .35 : -2, clear.position.z);
  w.set("running",running);
  w.set("signal",signal);
  w.set("roll",roll);
  w.set("fault",fault);
  w.set("delivered",delivered);
  w.set("platform",platform);
});
