// Six fireflies keep two little stations alight.
const stops=[-1,1,1,-1,1,-1];

function display(w:World,left:string,right:string,done:number,sun:number,moon:number) {
  w.button("name","FIREFLY JUNCTION "+done+"/"+stops.length+"  R RESET",{x:140,y:8,width:360,height:25});
  w.button("west","SUN  "+sun+"/3",{x:10,y:8,width:125,height:25});
  w.button("east","MOON  "+moon+"/3",{x:505,y:8,width:125,height:25});
  w.button("keeper","1  "+left,{x:7,y:319,width:289,height:29});
  w.button("driver","2  "+right,{x:302,y:319,width:331,height:29},2);
}

function depot(w:World,done:number,lost:boolean) {
  const text=lost?(w.outcome?"WRONG STOP   LIGHT LOST":"WRONG STOP   R TO RESTART"):"BOTH LANTERNS LIT";
  w.button("result",text,{x:93,y:319,width:454,height:29});
  w.button("title","FIREFLY JUNCTION    "+done+"/"+stops.length,{x:148,y:8,width:344,height:25});
}

rule("main",w=>{
  const amber=w.player(1),red=w.player(2);
  let done=w.value("lights");
  const fault=w.value("fault");
  if(w.outcome || fault){
    depot(w,done,!!fault);
    if(fault && !w.outcome){
      if(amber.pressed("retry"))w.set("restart",1);
      else if(w.tick-fault>=180)w.report("lost",done*10);
    }
    return;
  }
  if(w.tick && amber.pressed("retry")){w.set("restart",1);return;}
  const wanted=stops[done];
  let sun=w.value("sun"),moon=w.value("moon");
  let choice=w.value("choice");
  if(amber.pressed("left")!==amber.pressed("right")){
    choice=amber.pressed("left")?-1:1;
    w.sound("switch");
  }
  const ready=setTurnout(w,choice);
  if(ready && ready!==w.value("ready"))w.sound("click");
  const throttle=Number(red.held("forward"))-Number(red.held("back"));
  let delivered=w.value("served")===1;
  const ride=driveToy(w,throttle,ready,delivered);
  if(ride.crossed)delivered=false;
  let outbound=!!ride.side && !delivered;
  if(outbound && !w.value("side")){
    w.set("turns",w.value("turns")+1);
    w.sound("roll");
  }
  const wrong=outbound && ride.side!==wanted;
  const transfer=red.pressed("grab") && ride.parked && outbound;
  if(wrong && transfer){
    w.set("fault",w.tick);
    w.sound("oops");
    depot(w,done,true);
    return;
  }
  if(transfer){
    delivered=true;
    const lamp=wanted<0?"sun":"moon";
    const count=w.value(lamp);
    w.set(lamp,count+1);
    if(wanted<0)sun++;else moon++;
    outbound=false;
    done++;
    w.set("lights",done);
    const x=2.75*wanted+.58*(count-1);
    w.body((wanted<0?20:30)+count)!.place(x,.365,1.02);
    w.effect("sparks",{x,y:.56,z:1.02});
    w.sound(wanted<0?"sun":"moon");
    // The operator must make a fresh choice on each pass.
    w.set("choice",0);
    w.set("ready",0);
    choice=0;
    if(done===stops.length){
      w.body(40)!.place(0,-2,0);
      w.report("won",done*10);
      w.sound("finale");
      depot(w,done,false);
      return;
    }
  }
  w.set("served",Number(delivered));
  const next=stops[done];
  // The travelling light hovers over the next empty socket.
  const slot=next<0?sun:moon;
  w.body(40)!.place(2.75*next+.58*(slot-1)+.086*Math.sin(w.tick*.074),.95+.13*Math.cos(w.tick*.14),1.02);
  const repeat=done>0 && stops[done-1]===next;
  const aim=(next<0?"A":"D")+(repeat?" AGAIN":"")+(next<0?" FOR SUN":" FOR MOON");
  let left=choice===next ? ready===choice ? (choice<0?"SUN READY":"MOON READY") : "TURNING   WAIT" : "TAP "+aim;
  if(outbound){
    if(wrong)left=choice===wanted?"BACK TO FORK":"TAP "+aim;
    else left=ride.parked?"READY TO LIGHT":"ON "+(wanted<0?"SUN":"MOON")+" LINE";
  }
  const landing=ride.gap-ride.coast;
  const cruising=throttle>0 && ride.speed>0 && ride.speed===w.value("limit");
  // Round to the nearest input tick first. Two decimal places preserve that
  // same tick across pictures, including the wrap back onto the shared stem.
  const ticks=cruising?Math.round(60*landing/ride.speed):0;
  const timing=ticks>0?"UP   RELEASE IN "+(ticks/60).toFixed(2)+" S":"";
  let drive="HOLD UP TO DRIVE";
  if(outbound){
    const stripe=w.value("stripe");
    if(wrong)drive="WRONG WAY   HOLD DOWN";
    else if(ride.parked)drive="TAP ENTER TO LIGHT";
    else if(Math.abs(landing)<stripe-.06)drive=throttle?"RELEASE ARROWS":"BRAKING";
    else if(landing<0)drive="DOWN TO BACK UP";
    else if(timing)drive=timing;
    else drive="HOLD UP TO STRIPES";
  }else if(throttle<0 && !delivered)drive="RELEASE DOWN";
  else if(!ready && !delivered)drive="WAIT FOR TURN";
  else if(ready!==next && !delivered)drive="WAIT FOR "+(next<0?"SUN":"MOON");
  else if(timing && ready===next && choice===next)drive=timing;
  else if(throttle>0)drive="KEEP HOLDING UP";
  display(w,left,drive,done,sun,moon);
});
