function signboard(w:World,key:string,text:string,x:number,y:number,width:number):void {
  w.button(key,text,{x,y,width,height:24});
}

rule("crossing",w=>{
  const a=w.body(1)!, b=w.body(2)!, sun=w.body(3)!;
  const p=w.player(1), other=w.player(2);
  const stage=w.value("stage"), score=w.value("score");
  const elapsed=w.value("elapsed"), lit=w.value("lit");
  const clock=w.tick, camera=w.view(90)!;
  const t=stage===1 ? Math.min(1,clock/180) : 1;
  const f=t*t*(3-2*t);
  const dawn=w.value("done");
  const spread=dawn ? Math.min(1,(clock-dawn)/140) : 0;
  const zoom=spread*spread*(3-2*spread);
  camera.look({x:10*(1-f)+7.9*zoom,y:4.7+10.7*f-9.05*zoom,z:6.7+2.4*f-3.15*zoom},
              {x:9*(1-f)+8.15*zoom,y:1.26*(1-f)+1.26*zoom,z:-1.8*zoom});
  if(!clock) {
    w.ambience("ocean",.62);
    w.music("tune",.42);
  }
  if(t<1) {
    signboard(w,"title",clock<93?"S U N W A K E":"TOW THE SUN HOME",168,290,304);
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
      if((clock-dawn)%32===1 && spread<1)
        w.effect("sparks",{x:10.1,y:3.37,z:-1.65},{x:0,y:1,z:0});
    }
    signboard(w,"final",dawn?"DAWN RESTORED   "+score:"TIDE OUT   TRY AGAIN",151,312,338);
    return;
  }
  signboard(w,"course",stage+"  "+harbour,10,9,180);
  signboard(w,"crew",who?"B  JOIN":"DUO  B SOLO",468,9,162);
  if(p.pressed("retry")) {
    w.set("reset",1);
    return;
  }
  if(p.pressed("crew")) w.set("solo",who?0:1);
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
  signboard(w,"hint",hint,128,325,384);
});
