const NAMES=["PIER","ADA","SOL","DEE","FINN"];
const KEYS=["SPACE","A","S","D","F"];
const CROSSING=72;

function caption(w:World,id:string,text:string,x:number,y:number,width:number):boolean{
  return w.button(id,text,{x,y,width,height:24});
}

function animation(w:World):void {
  const time=w.tick, start=w.value("sailed");
  const leave=start?Math.min(1,(time-start)/165):0;
  const pier=w.body(10)!.position, boat=w.body(40)!;
  const bx=pier.x+leave*leave*11,bz=pier.z+1.53;
  const bob=.038*Math.sin(time*.075);
  boat.place(bx,bob,bz);
  const a=w.body(10+w.value("at"))!.position;
  const dest=w.value("dest"), b=w.body(10+(dest<0?w.value("at"):dest))!.position;
  const picked=w.value("picked"), aboard=w.value("aboard");
  const elapsed=time-w.value("start");
  let rank=0;
  for(let i=0;i<5;i++){
    const body=w.body(30+i)!;
    if((aboard&(1<<i)) || (i===0 && start && !w.value("at"))){
      body.place(bx+(i-2)*.52+.22,.56+bob,bz);
    }else if(!i || (picked&(1<<i))){
      // Single file on the bridge, with room for all five on the island.
      const phase=dest<0?0:Math.max(0,Math.min(1,(elapsed-rank*6)/(CROSSING-24)));
      const f=phase*phase*(3-2*phase);
      const fan=Math.max(0,1-Math.min(f,1-f)*6);
      const side=rank%2?1:-1;
      const dx=rank?side*Math.ceil(rank/2)*.47*fan:0;
      const step=dest<0?0:.14*Math.abs(Math.sin(phase*Math.PI*7+rank*.63));
      const x=a.x+(b.x-a.x)*f, z=a.z+(b.z-a.z)*f;
      body.place(x+dx,.56+step,z+(rank?.28*fan:0));
      rank++;
    }
  }
}

function arrive(w:World,to:number):void {
  const turn=w.value("turn")+1;
  const picked=w.value("picked")|(to?1<<to:0);
  const aboard=to?w.value("aboard"):picked;
  w.set("dest",-1);
  w.set("at",to);
  w.set("picked",picked);
  w.set("aboard",aboard);
  w.set("turn",turn);
  w.set("ready",1);
  survey(w,to,turn,picked,aboard);
  const pos=w.body(10+to)!.position;
  if(to && picked!==w.value("picked")) {
    w.soundAt("chime",pos,.55);
    w.effect("sparks",{x:pos.x,y:1.75,z:pos.z});
  }
  let onward=false;
  for(let i=0;i<5;i++) if(route(to,i,turn,w.value("tide"))>=0) onward=true;
  if(count(aboard)===4 || turn>=w.value("limit") || !onward) {
    w.set("sailed",w.tick);
    w.sound("horn");
  }
}

rule("ferry",w=>{
  if(!w.tick){
    w.ambience("ocean",.56);
    w.music("tune",.42);
    survey(w,0,0,0,0);
  }
  const p=w.player(1);
  const turn=w.value("turn"), at=w.value("at"), tide=w.value("tide"), dest=w.value("dest");
  const safe=w.value("safe"), sailing=w.value("sailed");
  animation(w);
  caption(w,"title","LAST FERRY",8,8,144);
  caption(w,"hours","CROSSINGS "+turn+"/"+w.value("limit"),160,8,182);
  caption(w,"tide","TIDE "+tide,350,8,110);
  caption(w,"saved","ABOARD "+safe+"/4",468,8,164);
  if(p.pressed("reset")){
    w.set("reset",1);
    return;
  }
  if(sailing){
    const won=safe===4, elapsed=w.tick-sailing;
    if(elapsed===42 && won) w.sound("sunrise");
    if(elapsed===140) w.report(won?"won":"lost",safe*100+(won?(w.value("limit")-turn)*25:0));
    caption(w,"final",won?"ALL ABOARD    R REPLAY":"FERRY LEFT   "+(4-safe)+" ASHORE   R RETRY",92,310,456);
    return;
  }
  if(w.value("dialogue_node")!==0) return;
  const waiting=dest===-1;
  let next=(!turn && waiting)?w.value("first"):-1;
  for(let j=0;j<5;j++){
    const i=(j+1)%5;
    const allowed=route(at,i,turn,tide)>=0;
    const text=dest===i?"TO "+NAMES[i]:at===i && waiting?"AT "+NAMES[i]:
       waiting && allowed?(i?KEYS[i]+" "+NAMES[i]:"SPACE PIER"):NAMES[i];
    const click=caption(w,"go"+i,text,8+120*j,325,i?115:144);
    if(waiting && next<0 && (click || p.pressed("go"+i))) next=i;
  }
  const left=w.value("stranded");
  let text=waiting?"PICK A ROAD   R RETRY":"CROSSING TO "+NAMES[dest];
  if(waiting && w.tick-w.value("invalid")<48) text="NO ROAD FROM "+NAMES[at]+"   TRY AGAIN";
  else if(waiting && turn===tide-1) text="LAST CALL   ADA TO SOL CLOSES NEXT";
  else if(waiting && left) text=left+" CUT OFF    R RETRY";
  else if(waiting && count(w.value("picked"))===4) text="BRING EVERYONE BACK TO THE PIER";
  else if(waiting) text=count(w.value("picked"))+" OF 4 FOUND   PICK A ROAD   R RETRY";
  caption(w,"hint",text,62,293,516);
  if(!waiting){
    if(w.tick-w.value("start")>=CROSSING) arrive(w,dest);
    return;
  }
  if(next<0) return;
  const road=route(at,next,turn,tide);
  if(road<0) {
    w.set("invalid",w.tick);
    w.set("blocked",w.value("blocked")+1);
    w.sound("snap");
    return;
  }
  if(ROADS[road].key==="stairs") w.set("used_stairs",1);
  w.set("dest",next);
  w.set("start",w.tick);
});
