// Book the detour at the rack. Let go of G for the rest of the delivery.
function chooseHoist(w:World,amber:Player,solo:number):boolean {
  const booked=!!w.value("via_hoist");
  if(solo || amber.pressed("partner")) {
    if(booked)w.set("via_hoist",0);
    return false;
  }
  if(w.value("lift_at")) {
    if(booked)w.button("route","VIA HOIST",{x:452,y:37,width:178,height:23});
    return booked;
  }
  const route=amber.pressed("hoist")?!booked:booked;
  if(route!==booked)w.set("via_hoist",Number(route));
  w.button("detour",route?"HOIST ON   TAP G TO SKIP":"TAP G TO ADD HOIST AFTER THE DOCK",
    {x:98,y:65,width:444,height:24});
  return route;
}

// Steer returns planned footprints. Aim from the last booked stance so
// the prompt accounts for the steps that finish after a key comes up.
function plateCue(w:World,seat:number,goal:number[],pad:Body,ready:boolean):string {
  const first=seat===1;
  if(ready) {
    const key=first?"E":"ENTER";
    return (w.player(seat).held("grab")?"KEEP ":"HOLD ")+key;
  }
  const base=first?0:100;
  const chest=w.body(base+10)!;
  if(chest.position.y<1)return "FELL   R RETRY";
  if(w.tick<w.value("ready"))return "WAIT FOR FEET";
  const [x,,z,yaw]=goal;
  const dx=pad.position.x-x,dz=pad.position.z-z;
  if(Math.abs(dx)<.32 && Math.abs(dz)<.38)return "STOP   WAIT";
  const ahead=dx*Math.sin(yaw)+dz*Math.cos(yaw);
  const side=dx*Math.cos(yaw)-dz*Math.sin(yaw);
  const reverse=ahead<0;
  const angle=Math.atan2(reverse?-side:side,Math.abs(ahead));
  const turn=Math.abs(side)>.24;
  const key=turn?(angle>0?(first?"A":"LEFT"):(first?"D":"RIGHT")):
    (reverse?(first?"S":"DOWN"):(first?"W":"UP"));
  const steps=turn ? Math.abs(angle)/w.value("angle") : Math.abs(ahead)/w.value("travel");
  const seconds=steps*w.value("period")/60;
  return seconds<.2?"TAP "+key:key+" ONLY "+seconds.toFixed(1)+" S";
}

rule("counterweights",w=>{
  if(w.value("stage")!==4)return;
  if(w.player(1).pressed("retry")) {
    w.set("retry",1);
    return;
  }
  function wind(seat:number,base:number,pad:number,key:string) {
    const {route}=steer(w,seat,base,true);
    const chest=w.body(base+10)!, pelvis=w.body(base+12)!;
    const planted=w.touching(base+22,pad) && w.touching(base+32,pad) &&
      rotate(chest.rotation,v(0,1,0)).y>.9 && chest.position.y>1 &&
      dot(pelvis.velocity,pelvis.velocity)<.15**2;
    const active=planted && w.player(seat).held("grab");
    const plate=w.body(pad)!;
    if(active!==!!w.value(key)) {
      w.set(key,Number(active));
      if(active)w.soundAt(seat===1?"a":"d",plate.position,.75);
    }
    return {active,planted,cue:plateCue(w,seat,route[route.length-1],plate,planted)};
  }
  const amber=wind(1,0,202,"amber_winding"),red=wind(2,100,203,"red_winding");
  const load=w.body(4)!, engaged=amber.active && red.active;
  const drive=cap(w.value("drive")+(engaged?1:-2),0,100);
  if(drive!==w.value("drive"))w.set("drive",drive);
  w.motor(201,.298+.91*ease(drive/100));

  // The actual lever must rise and settle. Either player can let go.
  const raised=w.value("raised");
  if(load.position.y>1.55 && engaged && !raised) {
    w.set("raised",1);
    w.soundAt("bell",load.position,.65);
  }
  const stable=engaged && raised && load.position.y>1.95 && Math.abs(load.velocity.y)<.05;
  const docked=stable ? w.value("docked")+1:0;
  if(docked!==w.value("docked"))w.set("docked",docked);
  if(docked===20 && w.value("posted")===1) {
    w.sound("finish");
    w.set("latched",1);
  }
  const goal=engaged?"KEEP E AND ENTER DOWN UNTIL TOWER":
    drive?"SLIPPING   HOLD BOTH KEYS":
    amber.planted && red.planted?"BOTH READY   HOLD E AND ENTER":"STAND ON YOUR PAD   R RETRY";
  w.button("winch",goal,{x:92,y:9,width:456,height:24});
  w.button("amber","1 AMBER  "+amber.cue,{x:8,y:322,width:308,height:24});
  w.button("red","2 RED  "+red.cue,{x:324,y:322,width:308,height:24},2);
});
