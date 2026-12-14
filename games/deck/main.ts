// The virtual camera sees 40 logical pixels per metre at Z=0.
function place(w:World,id:number,x:number,y:number,scale:number):void {
  const body=w.body(id)!;
  const z=24*(1-1/scale);
  body.place((x-320)/(40*scale),(180-y)/(40*scale),z);
}

function highway(w:World):void {
  const t=w.tick;
  const age=Math.max(0,t-w.value("changed"));
  const r=Math.min(1,age/42), ease=r*r*(3-2*r);
  const lead=w.value("previous")*(1-ease)+w.value("lead")*ease;
  const sector=Math.min(w.value("sector"),PACE.length-1);
  const turn=BENDS[sector]?(sector%2?1:-1):0;
  for(const id of [2,5,6]){
    const layer=w.body(id)!;
    const active=turn===0?2:turn<0?5:6;
    if(id===active && layer.position.z<-.6)layer.place(0,0,-.5);
    else if(id!==active && layer.position.z>-.6)layer.place(0,0,-6-id);
  }
  const bank=turn*w.value("radius")*.98;
  const rate=w.value("speed");
  const d=w.value("distance");
  w.set("distance",(d+.013+rate*.0028)%1);
  // Paint moves toward the camera. Each lane post accelerates
  // as its distance to the viewer decreases.
  for(let i=0;i<5;i++){
    const u=((i/5+d)%1)**2;
    const y=87+94*u;
    const center=320+bank*(1-u)**2;
    place(w,50+i,center,y,1.02+u*1.6);
    for(let side=0;side<2;side++){
      const x=center+(side?1:-1)*(26+246*u);
      place(w,55+5*side+i,x,y-4-10*u,1.02+u*3);
    }
  }
  const bob=Math.cos(t*.43)*.45;
  // Red tucks in for a tow, then pulls outside as the gap closes.
  const tuck=Math.min(1,Math.max(0,-lead*.4));
  const gap=Math.min(1,Math.max(-1,lead/4));
  const red=130-19*gap+bob, blue=130+19*gap-bob;
  const x=259+tuck*(36-18*(1-ease))+bank*((181-red)/94)**2;
  const other=Math.max(x+85,381+bank*((181-blue)/94)**2);
  place(w,3,x,red,4*(1.27-.18*gap));
  place(w,4,other,blue,4*(1.27+.18*gap));
}

function signed(n:number):string {
  return (n>=0?"+":"")+n;
}

function deal(w:World,slot:number,pit:boolean):boolean {
  const player=w.player(1);
  const x=95+(slot+(pit?1:0))*150;
  const show=!pit || slot<2;
  const face=pit?4+slot:w.value("card"+slot);
  const age=w.tick-w.value("changed");
  const inside=show && player.held("pointer_inside") &&
    Math.abs(player.value("pointer_x")-x)<=70 &&
    player.value("pointer_y")>=209 && player.value("pointer_y")<317;
  for(let i=0;i<PARTS.length;i++){
    const b=w.body(10+slot*PARTS.length+i)!;
    const active=show && face===i;
    if(active) {
      const tilt=(slot===w.value("lane") && age<16)?(1-age/16)**2:0;
      const scale=inside?1.034:1.012;
      place(w,b.id,x,263-(inside?2:0),scale);
      b.turn(0,Math.sin(.57*tilt),0,Math.cos(.57*tilt));
    }else if(b.position.z!==-5) b.place(0,0,-5);
  }
  if(!show)return false;
  if(w.value("flag")){
    const stats=["PASS "+w.value("passes"),"BEND "+w.value("bends"),
      "TOW "+w.value("tows"),"STALL "+w.value("stalls")];
    w.button("result"+slot,stats[slot],{x:x-70,y:322,width:140,height:25});
    return false;
  }
  const p=forecast(w,face);
  const key=["A","S","D","F"][slot];
  const text=key+" "+(!pit && p.hot?"HOT  1":"+"+p.speed+" H"+signed(p.delta));
  const pressed=w.button("gear"+slot,text,{x:x-70,y:322,width:140,height:25});
  return pressed || player.pressed("slot"+slot) || (inside && player.held("pointer_click"));
}

rule("race",w=>{
  if(!w.tick){
    w.music("run",.4);
    w.ambience("engine",.33);
    w.set("pace",PACE[0]);
  }
  const player=w.player(1);
  const sector=w.value("sector"),lead=w.value("lead");
  const pit=!!w.value("pit"), flag=w.value("flag");
  if(player.pressed("retry") && !w.outcome){
    w.set("reset",1);
    return;
  }
  highway(w);
  let picked=-1;
  for(let slot=0;slot<4;slot++)if(deal(w,slot,pit) && picked<0)picked=slot;
  const onTow=draft(lead), stage=Math.min(sector,PACE.length-1);
  const road=BENDS[stage]?"BEND":"STRAIGHT";
  w.button("road",flag?"FLAG":road,{x:18,y:91,width:120,height:24});
  w.button("wind",flag?(lead>0?"RED":"BLUE"):onTow?"IN TOW":"OPEN AIR",{x:502,y:91,width:120,height:24});
  let note="RED MUST LEAD AT THE FLAG    H IS HEAT";
  if(flag){
    const age=w.tick-flag;
    note=lead>0?"RED WINS   +"+lead+" AT THE FLAG":lead===0?"DEAD HEAT   BLUE KEEPS THE CUP":"BLUE WINS   "+(-lead)+" AT THE FLAG";
    if(age===38)w.sound(lead>0?"crown":"late");
    if(!w.outcome && age>=54) w.report(lead>0?"won":"lost",100+lead);
  }else if(pit){
    note="PIT STOP   FIT A CARD IN SLOT "+["A","S","D","F"][w.value("lane")];
  }else if(w.tick-w.value("changed")<45 && w.value("hot")){
    note="OVERHEATED   ONLY 1   HEAT RESET TO 2";
  }else if(onTow){
    note="IN TOW   +1 TO ALL   TOW GETS +4 INSTEAD";
  }else if(sector){
    note=BENDS[stage]?"BEND   APEX GETS +4   STAY UNDER 6 HEAT":"STRAIGHT   STAY UNDER 6 HEAT";
  }
  w.button("radio",note,{x:50,y:178,width:540,height:24});
  if(!flag && picked>=0)decide(w,picked);
});
