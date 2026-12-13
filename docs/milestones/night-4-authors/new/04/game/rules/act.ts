// LUNA DUO. Swing, release along the tangent, then intercept on the lit rail.
// The pose and its landing guide both use the same metre / second coordinates.
function piece(w: World, i: number, x: number, y: number, z: number, angle = 0) {
  const b = w.body(i)!;
  b.place(x,y,z);
  b.turn(0,0,Math.sin(angle/2),Math.cos(angle/2));
}

function extent(w: World, i: number) {
  const shape = w.body(i)!.shape;
  if (shape.kind !== "box") throw new Error("Expected a box");
  return shape.size;
}

function rig(w: World, anchor: Vec3, theta: number, rope: number) {
  const c = Math.cos(theta), s = Math.sin(theta);
  const x = anchor.x + rope*s, y = anchor.y - rope*c;
  const half = extent(w,152).x/2;
  for (let j = 0; j < 2; j++) {
    const d = 2*j-1;
    const spread = .4*d;
    piece(w,150+j,(x+anchor.x+spread*c)/2,(y+anchor.y+spread*s)/2,
      -.169,theta+Math.atan2(spread,rope));
    piece(w,153+j,x+d*half*c,y+d*half*s,.069,theta);
  }
  piece(w,152,x,y,.048,theta);
}

function artist(w: World, i: number, x: number, y: number, angle: number, spread: number, planted = false) {
  const c = Math.cos(angle), s = Math.sin(angle);
  const hand = w.value("reach");
  function local(n: number, u: number, v: number, z: number, a = 0) {
    piece(w, i+n, x+u*c-v*s, y+u*s+v*c, z, angle+a);
  }
  local(0,0,0,-.01);
  local(1,0,.356,.02);
  local(2,0,.465,-.09);
  local(3,0,.49,.18);
  local(4,0,-.102,.155);
  local(5,0,.094,.161,Math.PI/4);
  for (let j = 0; j < 2; j++) {
    const d = 2*j-1, n = 6+6*j;
    const arm = .4 + spread*1.14;
    const leg = .184 + (planted ? 0 : spread)*(j===0 ? .8 : -.44);
    const ox = d*.153;
    local(n,d*.082,.365,.216);
    local(n+1,ox+d*.32*Math.sin(arm),.148+.32*Math.cos(arm),.002,-d*arm);
    local(n+2,ox+d*.64*Math.sin(arm),.148+(hand-.148)*Math.cos(arm)/Math.cos(.4),.167);
    local(n+3,d*(.1+.26*Math.sin(leg)),-.16-.26*Math.cos(leg),0,leg*d);
    local(n+4,d*(.1+.52*Math.sin(leg)),-.16-.52*Math.cos(leg),.055,planted ? 0 : spread*d*.43);
    local(n+5,ox,.148,.025);
  }
  local(18,0,.642,-.056);
}

function drawCatcher(w: World, x: number, y: number) {
  const h = y+w.value("reach");
  const half = extent(w,243).x/2;
  artist(w,220,x,y,0,0);
  piece(w,240,x,-3.033,.045);
  piece(w,243,x,h,.052);
  for (let j = 0; j < 2; j++) {
    const d = 2*j-1;
    piece(w,241+j,x+d*.36,-3.093,.26);
    piece(w,244+j,x+d*half,h,.09);
  }
}

function guidance(w: World, show: boolean, ready: boolean, side: number, x: number,
                  y: number, vx: number, vy: number, seconds: number,
                  targetX: number, targetY: number) {
  const center = w.value("lane")*side;
  const shaft = extent(w,124).x;
  piece(w,124,center,-3.19,.30);
  for (let i=0; i<7; i++)
    piece(w,125+i,center+(i-3)*shaft*.15,-3.39,.51,Math.PI/4);
  for (let i=0; i<6; i++) {
    const t = seconds*(i+1)/7;
    const py = y+vy*t-.5*w.value("gravity")*t*t;
    if (show && seconds-t>.105 && t>.08) piece(w,250+i,x+vx*t,py,-.36);
    else w.body(250+i)!.place(0,20+i,-.36);
  }
  for (let i=0; i<4; i++) {
    const d = 2*(i%2)-1;
    if (show && (i>=2)===ready) {
      piece(w,256+i,targetX+.098*d,targetY-.409,.49,d*.79);
    } else w.body(256+i)!.place(0,30+i,.49);
  }
}

function marquee(w: World, caption: string) {
  return w.button("cue",caption,{x:228,y:325,width:184,height:30});
}
rule("trapeze", w => {
  const flyer = w.player(1);
  const partner = w.player(2);
  let mode = w.value("mode"), age = w.value("age"), side = w.value("side");
  let beat = w.value("beat"), catcher = w.value("catcher");
  let catches = w.value("catches"), falls = w.value("falls");
  let restarting = false;
  const outcome = w.outcome?.result;
  if (outcome==="won" || outcome==="lost") {
    const clicked = marquee(w, outcome==="won" ? "WIN! ENTER" : "LOST! ENTER");
    if (!clicked && !flyer.pressed("restart")) return;
    w.report("playing");
    restarting = true;
    mode = age = beat = catches = falls = 0;
    side = 1;
    catcher = 5.1;
    w.set("hit",0);
    for (const key of ["flight","start_x","start_y","start_angle","speed_x","speed_y"])
      w.set(key,0);
  }
  if (mode>=2 && age>=48) {
    if (mode===2) side = -side;
    mode = age = beat = 0;
    w.set("hit",0);
  }
  if (mode<2) {
    // Solo window hosts a second pair of hands. A network guest owns the arrows.
    const shared = flyer.value("session_players")<2;
    const right = partner.held("right") || (shared && flyer.held("right"));
    const left = partner.held("left") || (shared && flyer.held("left"));
    const dir = Number(right)-Number(left);
    const limit = w.value("limit");
    catcher = Math.max(-limit,Math.min(limit,catcher+dir*w.value("slide_speed")/60));
  }

  const anchor = w.body(side===1 ? 140 : 144)!.position;
  const period = w.value("half_period") - 3*(catches-Number(mode===2));
  const phase = beat*Math.PI/period;
  const theta = -side*w.value("sweep")*Math.cos(phase);
  const omega = side*w.value("sweep")*Math.sin(phase)*Math.PI*60/period;
  const line = extent(w,150).y;
  const rope = Math.sqrt(line*line-.4*.4);
  const r = rope+w.value("reach");
  const g = w.value("gravity");
  const base = -2.33;
  const grip = extent(w,243);
  const foot = .16+.52*Math.cos(.184)+extent(w,210).y/2;
  const targetY = base+w.value("reach")+grip.y/2+foot;
  const railStart = w.value("lane") - extent(w,124).x/2;
  const railEnd = w.value("lane") + extent(w,124).x/2;
  let x = anchor.x+r*Math.sin(theta), y = anchor.y-r*Math.cos(theta);
  let vx = r*Math.cos(theta)*omega, vy = r*Math.sin(theta)*omega;
  let seconds = (vy+Math.sqrt(vy*vy+2*g*(y-targetY)))/g;
  let landing = x+vx*seconds;
  let rotation = theta, spread = 0;
  const rigAngle = theta;
  let caption = "";
  let show = false;
  let ready = false;
  let crouch = 0;
  let finish = "";
  if (mode===0) {
    show = side*landing>=railStart && side*landing<=railEnd;
    ready = Math.abs(landing-catcher)<=grip.x/2;
    if (show && !w.value("reachable")) w.sound("chime");
    const wait = side*catcher<railStart ? (side===1 ? "P2 RIGHT >" : "< P2 LEFT") : "WAIT FOR CUE";
    const release = !restarting && marquee(w,show ? "LET GO!" : wait);
    if (!restarting && (release || flyer.pressed("release"))) {
      mode=1;
      age=0;
      w.set("start_x",x);
      w.set("start_y",y);
      w.set("start_angle",theta);
      w.set("speed_x",vx);
      w.set("speed_y",vy);
      w.set("flight",seconds);
      w.sound("leap");
    }
  } else {
    landing = w.value("landing");
    const flight = w.value("flight");
    const t = age/60;
    const progress = Math.min(1,t/flight);
    if (mode===1) {
      vx = w.value("speed_x");
      vy = w.value("speed_y")-g*t;
      x = w.value("start_x")+vx*t;
      // The soft side curtains turn back a mistimed leap before it leaves the stage.
      const wall = w.value("limit");
      if (Math.abs(x)>wall) {
        const d = Math.sign(x);
        x = d*(wall-.32*(Math.abs(x)-wall));
      }
      y = w.value("start_y")+w.value("speed_y")*t-.5*g*t*t;
      rotation = w.value("start_angle")*(1-progress) - side*Math.PI*2*progress;
      spread = Math.sin(Math.PI*progress);
      seconds = flight-t;
      show = side*landing>=railStart && side*landing<=railEnd && seconds>0;
      ready = Math.abs(landing-catcher)<=grip.x/2;
      caption = !show ? "OFF RAIL!" : ready ? "HOLD!" : landing>catcher ? "MOVE RIGHT >" : "< MOVE LEFT";
      // Test the crossing once. Interpolate both partners to the same instant.
      if (t>=flight && t-1/60<flight) {
        const at = catcher+(w.value("catcher")-catcher)*(t-flight)*60;
        if (side*landing>=railStart && side*landing<=railEnd && Math.abs(landing-at)<=grip.x/2) {
          catches++;
          w.set("hit",1);
          mode = 2;
          age = 0;
          w.sound(catches===3 ? "fanfare":"catch");
          if (catches===3) finish="won";
          for (const d of [-1,1]) {
            w.effect("sparks",{x:catcher+d*.7,y:base+.79,z:.29},{x:d*.56,y:1,z:0});
          }
        }
      }
      if (mode===1 && t>=flight) {
        caption="MISSED!";
        const netY = -2.79;
        rotation = -side*(t-flight)*4.5;
        if (y<=netY) {
          mode=3;
          age=0;
          falls++;
          if (falls===2) finish="lost";
          landing = x;
          w.set("hit",0);
          w.sound(falls===2 ? "curtain":"miss");
          w.effect("dust",{x:landing,y:-3.05,z:.28});
        }
      }
    }
    if (mode===2) {
      caption="CAUGHT!";
      crouch = -.087*Math.sin(Math.min(1,age/19)*Math.PI);
      x = catcher+(landing-catcher)*.38*Math.max(0,1-age/16);
      y = targetY+crouch;
      rotation=0;
      spread=.87;
      show=false;
    }
    if (mode===3) {
      caption="FALL "+falls+"/2";
      x=landing;
      y=-2.73+.16*Math.sin(Math.PI*Math.min(1,age/17));
      rotation=-side*Math.PI/2;
      spread=.96;
      show=false;
    }
    if (finish) {
      w.report(finish,catches);
      caption=finish==="won" ? "WIN! ENTER":"LOST! ENTER";
    }
    marquee(w,caption);
  }
  rig(w,anchor,rigAngle,rope);
  drawCatcher(w,catcher,base+crouch);
  artist(w,200,x,y,rotation,spread,mode===2);
  guidance(w,show,ready,side,x,y,vx,vy,seconds,landing,targetY);
  w.set("catcher",catcher);
  w.set("catches",catches);
  w.set("falls",falls);
  w.set("side",side);
  w.set("mode",mode);
  w.set("beat",(beat+1)%(2*period));
  w.set("landing",landing);
  w.set("reachable",Number(show));
  w.set("age",mode===0 ? 0 : age+1);
});
