// Stage the beacon, cut to the crew, then pull out to the steering view.
// The second shot follows the actual cargo, including a restart.
function shoot(w:World, sun:Body, stage:number, dawn:number):void {
  const view=w.view(90)!, tick=w.tick;
  if(stage===1 && tick<78) {
    const eye=view.position;
    view.look({x:eye.x+.012,y:eye.y+.003,z:eye.z-.007},view.target);
    return;
  }
  const pull=stage===1 ? Math.min(1,Math.max(0,(tick-100)/80)) : 1;
  const near=1-pull*pull*(3-2*pull);
  const end=dawn ? Math.min(1,(tick-dawn)/140) : 0;
  const zoom=end*end*(3-2*end);
  const q=sun.position, a=w.body(1)!.position, b=w.body(2)!.position;
  // Ease back to the chart if the two players split up. No changes to steering.
  const extent=Math.max(separation(a,q),separation(b,q));
  const wanted=w.value("close") ? Math.min(1,Math.max(0,(3.25-extent)/1.44)) : 0;
  const old=w.value("focus"), focus=old+clampThrust(wanted-old,.04);
  if(focus!==old) w.set("focus",focus);
  const close=focus*focus*(3-2*focus)*(1-near)*(1-zoom);
  const wide=1-zoom-near-close;
  const x=(q.x*2+a.x+b.x)/4, z=(q.z*2+a.z+b.z)/4+.24;
  view.look({x:(q.x+2.65)*near+5.25*zoom+x*close,y:1.2*near+15.4*wide+2.7*zoom+3.18*close,
             z:(q.z+3.46)*near+9.1*wide+6.6*zoom+(z+4.42)*close},
            {x:q.x*near+8.54*zoom+x*close,y:.31*near+1.52*zoom+.17*close,z:q.z*near-1.8*zoom+z*close});
}

function flock(w:World):void {
  for(let i=0;i<3;i++) {
    const angle=w.tick*.0056+i*.07;
    const gull=w.body(80+i)!;
    gull.place(5+6*Math.sin(angle)+i*.4,3.18+i*.16+.17*Math.sin(angle*5),
               -2-i*.66-4*(1-Math.cos(angle)));
    const yaw=angle-Math.PI/2, bank=.22*Math.sin(angle*4+i);
    const c=Math.cos(yaw/2), s=Math.sin(yaw/2);
    gull.turn(s*Math.sin(bank/2),s*Math.cos(bank/2),c*Math.sin(bank/2),c*Math.cos(bank/2));
  }
}

function signboard(w:World,key:string,text:string,x:number,y:number,width:number):void {
  w.button(key,text,{x,y,width,height:24});
}

rule("crossing",w=>{
  const a=w.body(1)!, b=w.body(2)!, sun=w.body(3)!;
  const p=w.player(1), other=w.player(2);
  const stage=w.value("stage"), score=w.value("score");
  const elapsed=w.value("elapsed"), lit=w.value("lit");
  const clock=w.tick, dawn=w.value("done");
  shoot(w,sun,stage,dawn);
  flock(w);
  if(!clock) {
    w.ambience("ocean",.62);
    w.music("tune",.42);
  }
  if(stage===1 && clock<180) {
    signboard(w,"title",clock<78?"S U N W A K E":"TOW THE SUN HOME",201,316,238);
    return;
  }
  const who=w.value("solo")>0;
  const harbour=stage===1?"SUNRISE KEY":stage===2?"THE NARROWS":"CROSSWIND";
  if(w.outcome) {
    if(dawn) {
      // The beacon relights after the third harbor is safe.
      for(let i=0;i<12;i++) {
        const angle=(clock-dawn)*.026+i*Math.PI/6;
        w.body(10+i)!.place(10.5+.66*Math.cos(angle),2.42+.1*Math.sin(angle*3),
                          -1.8+.66*Math.sin(angle));
      }
      if((clock-dawn)%32===1 && clock-dawn<140)
        w.effect("sparks",{x:10.1,y:3.37,z:-1.65},{x:0,y:1,z:0});
    }
    signboard(w,"final",dawn?"DAWN RESTORED   "+score:"TIDE OUT   TRY AGAIN",151,312,338);
    return;
  }
  signboard(w,"course",stage+"  "+harbour,10,9,180);
  const close=w.value("close");
  const swap=w.button("camera",close?"C  MAP":"C  DECK",{x:428,y:9,width:95,height:24});
  if(swap||p.pressed("camera")) w.set("close",close?0:1);
  const join=w.button("crew",who?"B  JOIN":"B  SOLO",{x:532,y:9,width:98,height:24});
  if(p.pressed("retry")) {
    w.set("reset",1);
    return;
  }
  if(join||p.pressed("crew")) w.set("solo",who?0:1);
  if(!who && !w.value("joined")) w.set("joined",1);
  const forward = helm(p);
  const mate = who ? {
    x:forward.x+clampThrust(3*(a.position.x-b.position.x),1.6), y:0,
    z:forward.z+clampThrust(3*(a.position.z+2.32-b.position.z),1.6)
  } : helm(other);
  const wind = stage===3 ? .022*Math.sin(clock/47) : 0;
  const linked=tow(w,a,b,sun,forward,mate,wind);
  if(linked!==w.value("linked")) {
    if(linked<2 && w.value("linked")===2) {
      w.soundAt("snap",sun.position,.8);
      w.set("breaks",w.value("breaks")+1);
    }
    w.set("linked",linked);
  }
  const gx=w.value("gate_x"), gz=w.value("gate_z");
  const tx=w.value("goal_x"), tz=w.value("goal_z");
  const inGate=Math.hypot(sun.position.x-gx,sun.position.z-gz)<1.17;
  const inPort=Math.hypot(sun.position.x-tx,sun.position.z-tz)<1.14;
  const toot=p.held("horn")||other.held("horn");
  if(toot&&!w.value("signal")) w.soundAt("horn",a.position,.6);
  w.set("signal",toot?1:0);
  if(!lit && inGate && linked===2 && toot) {
    w.set("lit",1);
    w.soundAt("chime",sun.position);
    w.effect("sparks",sun.position,{x:0,y:1,z:0});
    for(let i=0;i<16;i++) w.body(30+i)!.place(0,-3,0);
  }
  const quiet=Math.hypot(sun.velocity.x,sun.velocity.z)<.65;
  const docking=lit && inPort && quiet && linked===2;
  const hold=docking ? w.value("moored")+1 : 0;
  w.set("moored",hold);
  if(elapsed || Math.hypot(forward.x,forward.z,mate.x,mate.z)>.1) w.set("elapsed",elapsed+1);
  if(hold>=44) {
    const earned=100+Math.max(0,50-Math.floor(elapsed/60)-w.value("breaks")*5);
    w.set("score",score+earned);
    if(stage===3) {
      w.set("done",clock);
      a.stop();
      b.stop();
      sun.stop();
      w.sound("sunrise");
      w.effect("sparks",sun.position,{x:0,y:1,z:0});
      w.report("won",score+earned);
    } else {
      w.sound("gong");
      w.set("passed",1);
    }
    return;
  }
  if(elapsed>=3600) {
    w.sound("snap");
    w.report("lost",score);
    return;
  }
  const time=60-Math.floor(elapsed/60);
  signboard(w,"time",time+" S     "+score,245,9,150);
  const hint = linked<2 ? "RECONNECT  -  R RESET" :
    !lit ? (inGate?"SOUND HORN   SPACE":"GOLD RING   -   WASD TO TOW") :
    !inPort ? "TOW TO WHITE RING" : !quiet?"RELEASE KEYS TO MOOR":"MOORING   "+Math.floor(100*hold/44);
  if(close && linked===2 && !(lit?inPort:inGate)) {
    const dx=(lit?tx:gx)-sun.position.x, dz=(lit?tz:gz)-sun.position.z;
    const bearing=(Math.abs(dz)>.42*Math.abs(dx)?(dz<0?"N":"S"):"")+
                  (Math.abs(dx)>.42*Math.abs(dz)?(dx<0?"W":"E"):"");
    const range=Math.ceil(Math.hypot(dx,dz));
    signboard(w,"hint",(lit?"WHITE":"GOLD")+"   "+bearing+"  "+range+" M",205,325,230);
  } else signboard(w,"hint",hint,128,325,384);
});
