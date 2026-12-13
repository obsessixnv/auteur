// BELL TOWER. The front table lives in XY. Its short time steps sweep the
// moving flipper tips and the ball together, independently of the 3D trim.
function radius(b: Body): number {
  return b.shape.kind === "ball" ? b.shape.radius : 0;
}
function width(b: Body): number {
  return b.shape.kind === "box" ? b.shape.size.x : 0;
}
function thickness(b: Body): number {
  return b.shape.kind === "box" ? b.shape.size.y : 0;
}
function clipped(x: number, top: number): number {
  return Math.max(0, Math.min(top,x));
}
function moveBat(w: World, i: number, angle: number) {
  const id = 40 + i*10, pivot = w.body(id+3)!.position;
  const a = i === 0 ? angle : Math.PI-angle;
  const dx = Math.cos(a)*width(w.body(id)!);
  const dy = Math.sin(a)*width(w.body(id)!);
  for (let j=0; j<2; ++j) {
    const b = w.body(id+j)!;
    b.place(pivot.x+dx/2,pivot.y+dy/2,b.position.z);
    b.turn(0,0,Math.sin(a/2),Math.cos(a/2));
  }
  const cap = w.body(id+2)!;
  cap.place(pivot.x+dx,pivot.y+dy,cap.position.z);
}
function aimButton(p: Player, box: Bounds): boolean {
  const x = p.value("pointer_x"), y = p.value("pointer_y");
  return p.held("pointer_inside") && p.held("pointer_click") &&
    x >= box.x && x < box.x+box.width && y >= box.y && y < box.y+box.height;
}
const REPLAY = {x:175,y:186,width:256,height:32};
function finalCaption(w: World, won: boolean) {
  w.button("replay",won ? "WON! ENTER TO REPLAY" : "LOST! ENTER TO RETRY",REPLAY);
}
rule("tower", w => {
  const p = w.player(1);
  const finished = w.outcome && w.outcome.result !== "playing";
  const restart = finished && (p.pressed("restart") || aimButton(p,REPLAY));
  if (finished && !restart) {
    finalCaption(w,w.outcome!.result === "won");
    return;
  }
  if (restart) w.report("playing");
  const ball = w.body(10)!, spring = w.body(25)!.position;
  const r = radius(ball);
  const wall = w.body(21)!.position.x-width(w.body(21)!)/2-r;
  const roof = w.body(23)!.position.y-thickness(w.body(23)!)/2-r;
  const names = ["lit_left","lit_high","lit_right"];
  const notes = ["treble","low","mid"];
  let lit = names.map(k => restart ? 0 : w.value(k));
  let bells = restart ? 0 : w.value("bells");
  let balls = restart ? 3 : w.value("balls");
  let stage = restart ? 0 : w.value("stage");
  let arc = w.value("arc"), vx = w.value("vx"), vy = w.value("vy");
  let x = ball.position.x, y = ball.position.y;
  let left = restart ? 0 : w.value("left"), right = restart ? 0 : w.value("right");
  let flash = restart ? 0 : Math.max(0,w.value("flash")-1);
  const rest = w.value("rest"), sweep = w.value("lift")-rest;
  const gravity = w.value("gravity"), turn = w.value("turn_radius");
  const exitSpeed = w.value("exit_speed"), shoulder = w.value("turn_y");
  const launch = {x:233,y:156,width:140,height:29};
  if (stage === 0) {
    arc = 0; vx = 0; vy = 0;
    x = spring.x; y = spring.y+.285;
    if (!restart && (p.pressed("launch") || aimButton(p,launch))) {
      stage = 1; vy = w.value("launch_speed"); flash = 0;
      w.sound("launch");
    }
  }
  if (p.pressed("left") || p.pressed("right")) w.sound("click");

  // Resolve a round contact. The normal comes from the nearest point of
  // a rail or bat, or the centre of a bell. Only a rising bat adds energy.
  function hit(cx:number,cy:number,size:number,e:number,
               bell=-1,side=0,q=0,speed=0,length=1) {
    const dx=x-cx, dy=y-cy, reach=r+size;
    const d2=dx*dx+dy*dy;
    if (d2 >= reach*reach) return;
    const d = Math.sqrt(d2);
    const nx = d>0 ? dx/d : 0, ny = d>0 ? dy/d : 1;
    x=cx+reach*nx; y=cy+reach*ny;
    const dot=nx*vx+ny*vy;
    if (side && speed>0 && ny>.15 && vy<3 && dot<speed*q) {
      // The heel drives up its own lane, the tip crosses the table.
      const boost=9.85+1.35*q/length;
      const aim=side*(-.118+1.3*Math.max(0,q/length-.48)+.17*Math.atan2(-nx*side,ny));
      vx=boost*Math.sin(aim); vy=boost*Math.cos(aim);
      w.effect("sparks",{x,y:y-r,z:.35},{x:nx,y:ny,z:.15});
    } else if (dot<0) {
      const impulse=-(1+e)*dot;
      vx+=nx*impulse; vy+=ny*impulse;
      if (bell>=0 && (!lit[bell] || dot<-.3)) {
        w.sound(notes[bell]);
        w.effect("sparks",{x:cx+nx*size,y:cy+ny*size,z:.48},{x:nx,y:ny,z:.25});
        if (!lit[bell]) { lit[bell]=1; ++bells; }
      }
    }
  }

  // Three microsteps per frame. The ball advances in small fractions of its radius.
  const dt=1/240;
  for (let j=0; j<3 && bells<3 && balls>0; ++j) {
    const oldLeft=left, oldRight=right;
    left=clipped(left+(p.held("left") ? 1/8 : -1/11)/4,1);
    right=clipped(right+(p.held("right") ? 1/8 : -1/11)/4,1);
    if (stage===1) {
      vy-=gravity*dt; y+=vy*dt;
      if (y>=shoulder) { stage=2; arc=0; }
    } else if (stage===2) {
      arc+=exitSpeed*dt/turn;
      x=spring.x-turn+turn*Math.cos(arc); y=shoulder+turn*Math.sin(arc);
      if (arc>=Math.PI/2) { stage=3; vx=-exitSpeed; vy=0; }
    } else if (stage===3) {
      vy-=gravity*dt; y+=vy*dt; x+=vx*dt;
      if (Math.abs(x)>wall) { x=Math.sign(x)*wall; vx*=-.75; }
      if (y>roof) { y=roof; vy*=-.75; }
      for (let i=0; i<3; ++i) {
        const bell=w.body(100+10*i)!;
        hit(bell.position.x,bell.position.y,radius(bell),.74,i);
      }
      for (let i=0; i<2; ++i) {
        const side=i ? -1 : 1, id=40+10*i;
        const pivot=w.body(id+3)!.position, bat=w.body(id)!, rail=w.body(30+i)!;
        const a=pivot.x, b=pivot.y;
        let dx=2*(rail.position.x-a), dy=2*(rail.position.y-b);
        let q=clipped(((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy),1);
        hit(a+q*dx,b+q*dy,thickness(rail)/2,.35);
        const val=i ? right : left, prev=i ? oldRight : oldLeft;
        const angle=rest+sweep*val;
        dx=side*Math.cos(angle); dy=Math.sin(angle);
        q=clipped((x-a)*dx+(y-b)*dy,width(bat));
        hit(a+q*dx,b+q*dy,thickness(bat)/2,.26,-1,side,q,(val-prev)/dt*sweep,width(bat));
      }
      if (y<w.value("drain_y")) {
        --balls; stage=0; flash=30; vx=0; vy=0;
        w.sound(balls ? "drop" : "over");
        w.effect("dust",{x,y:-4,z:.19});
        break;
      }
    }
  }
  // Persistent lights follow the three distinct hits, even after a drain.
  for (let i=0; i<3; ++i) {
    const at=w.body(100+10*i)!.position;
    const led=w.body(200+i)!, life=w.body(210+i)!;
    w.body(105+10*i)!.place(at.x+(lit[i]?0:30),at.y,.067);
    led.place(w.body(211)!.position.x+.709*(i-1),lit[i] ? .222 : 30,.529);
    life.place(life.position.x,i<balls?-2.30:30,.46);
    w.set(names[i],lit[i]);
  }
  if (stage===0 && flash>0) { x=30; y=-4; }
  ball.place(x,y,ball.position.z);
  w.body(11)!.place(x-.05,y+.067,.47);
  moveBat(w,0,rest+sweep*left); moveBat(w,1,rest+sweep*right);
  w.set("left",left); w.set("right",right);
  w.set("vx",vx); w.set("vy",vy); w.set("arc",arc);
  w.set("stage",stage); w.set("flash",flash);
  w.set("bells",bells); w.set("balls",balls); w.set("drains",3-balls);

  if (bells===3 || !balls) {
    const won=bells===3;
    w.report(won ? "won" : "lost",bells);
    if (won) w.sound("victory");
    finalCaption(w,won);
  } else if (stage===0) {
    w.button("serve",flash>0 ? "DRAIN! NEXT" : balls===3 ? "LAUNCH" : "NEXT BALL",launch);
  }
});
