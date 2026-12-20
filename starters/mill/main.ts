// West bank, east bank, then the lantern in the crown of the mill.
const windows=[1.31,-1.31,0];
const names=["WEST","EAST","CROWN"];
function onRim(angle:number,r:number) {
  return {x:-r*Math.sin(angle),y:2.06+r*Math.cos(angle),z:.67};
}
function headline(w:World,n:number,seconds:number) {
  w.button("title","WILLOW MILL  "+n+"/3  R RESET",{x:10,y:8,width:326,height:24});
  w.button("aim",n<3?"LIGHT "+names[n]:"ALL LIT",{x:345,y:8,width:174,height:24});
  w.button("clock",seconds+" S",{x:528,y:8,width:102,height:24});
}
// One more sample elapses before a brake can follow this picture.
// The viscous brake is torque-limited above torque/damping. Integrate both
// regimes with the box inertia and motor parameters from the generator.
function millStop(w:World,angle:number,speed:number) {
  const inertia=w.value("inertia"), limit=w.value("max_turn");
  const torque=w.value("torque"), damping=w.value("damping");
  const excess=Math.max(0,Math.abs(speed)-torque/damping);
  const travel=speed*inertia/damping+Math.sign(speed)*excess*excess*inertia/(2*torque);
  return Math.max(-limit,Math.min(limit,angle+speed/60+travel));
}

function millPointer(w:World,angle:number,show:boolean,near:boolean) {
  const pos=onRim(angle,1.045);
  w.body(25)!.place(pos.x,show && !near?pos.y:-8,.765);
  w.body(26)!.place(pos.x,show && near?pos.y:-8,.765);
}

rule("mill",w=>{
  if(w.value("mill")!==1)return;
  if(w.tick && w.player(1).pressed("retry")){w.set("restart",1);return;}
  if(!w.tick)w.ambience("water",.65);
  w.body(23)!.place(.251*Math.sin(.047*w.tick),0,.068*Math.cos(.127*w.tick));
  const left=w.value("night")-w.tick;
  const brake=w.player(2).held("grab");
  const ride=paddle(w,brake || !!w.outcome);
  w.body(21)!.place(0,brake?2.06:-8,.79);
  const jet=w.body(24)!;
  jet.turn(0,ride.jet<0?1:0,0,ride.jet<0?0:1);
  jet.place(0,ride.jet ? .029*Math.sin(w.tick*.47):-8,.55);
  let n=w.value("lights");
  if(w.outcome){
    w.body(27)!.place(0,-8,0);
    millPointer(w,0,false,false);
    w.body(22)!.place(0,-8,0);
    w.button("end",n===3?"WILLOW MILL   ALL LANTERNS LIT":"DAWN   "+n+"/3 LIT   R RETRY",{x:94,y:319,width:452,height:29});
    return;
  }
  const angle=windows[n];
  const gap=angle-ride.angle;
  const ok=Math.abs(gap)<=w.value("width");
  const slow=Math.abs(ride.speed)<=w.value("still");
  // Follow the measured spin, even while coasting or reversing the drive.
  // Leave the hub to the red brake as soon as the keeper presses Enter.
  const arrow=w.body(27)!;
  arrow.turn(0,ride.speed<0?1:0,0,ride.speed<0?0:1);
  arrow.place(0,brake || slow?-8:2.06,.81);
  const lock=ok && slow && brake ? w.value("lock")+1 : 0;
  w.set("gap",gap);
  w.set("lock",lock);
  const beam=onRim(angle,1.57+.83*lock/w.value("dwell"));
  w.body(22)!.place(beam.x,lock?beam.y:-8,.9);
  const mark=w.body(20)!;
  mark.place(0,2.06,.74);
  mark.turn(0,0,Math.sin(angle/2),Math.cos(angle/2));
  if(lock>=w.value("dwell")){
    const pos=onRim(angle,2.4);
    w.body(30+n)!.place(pos.x,pos.y,pos.z);
    w.effect("sparks",pos);
    w.soundAt(n===0?"sun":n===1?"moon":"finale",pos,.9);
    n++;
    w.set("lights",n);
    w.set("lock",0);
    if(n===3){
      mark.place(0,-8,0);
      w.report("won",30);
    }
  }else if(left<=1){
    w.sound("oops");
    w.report("lost",10*n);
  }
  headline(w,n,Math.ceil(left/60));
  // Predict only the cue. Catching still requires the measured angle and rate.
  const landing=millStop(w,ride.angle,ride.speed);
  const stop=angle-landing;
  const margin=w.value("width")-.025;
  const near=(ok && slow) || Math.abs(stop)<margin;
  const steady=!ride.jet || (ride.speed*ride.jet>0 && Math.abs(ride.speed)>.94);
  millPointer(w,landing,steady && !brake && !slow,near);
  const dir=gap>0?"A":"D";
  let pilot="TAP "+dir+" TO TURN";
  let keeper="ENTER BRAKES";
  if(n!==w.value("lights")){pilot="LANTERN LIT";keeper="RELEASE ENTER";}
  else if(brake){
    if(lock){pilot="ON TARGET";keeper="HOLD ENTER   "+Math.floor(100*lock/w.value("dwell"))+" PCT";}
    else if(!slow){pilot="LET IT STOP";keeper="KEEP HOLDING ENTER";}
    else {pilot="NEXT TAP "+dir;keeper="RELEASE ENTER";}
  }else if(near){
    pilot="READY TO CATCH";
    keeper="HOLD ENTER NOW";
  }else if(ride.speed*gap>0 && !slow){
    pilot="COAST TO "+names[n];
    if(steady){
      // Count to the first green cue. Round up so zero never invites an early brake.
      const seconds=(Math.abs(stop)-margin)/Math.abs(ride.speed);
      keeper="ENTER IN "+(Math.max(1,Math.ceil(10*seconds))/10).toFixed(1)+" S";
    }
  }else if(ride.speed*gap<0 && !slow){pilot="REVERSE   TAP "+dir;}
  w.button("pilot","1  "+pilot,{x:8,y:319,width:300,height:29});
  w.button("keeper","2  "+keeper,{x:316,y:319,width:316,height:29},2);
});
