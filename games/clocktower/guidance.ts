function ringCue(played:number,side:number,tick:number,left:number,right:number,last:number) {
  // At 76 the bar is judged. After that, played already includes the hit.
  if(tick>76 && last>0)return played+"/6   GOOD   WAIT";
  const bar=(played+1)+"/6   ";
  const hits=left+2*right;
  if(tick>76 || left===2 || right===2 || hits>side || (side===2 && left)){
    return bar+(tick<45?"TOO EARLY   WAIT":"MISS   WAIT TO RETRY");
  }
  if(hits===side)return bar+"HIT   WAIT";
  // A new press can first be sampled on the next simulation tick.
  if(tick>=75)return bar+"MISS   WAIT TO RETRY";
  const remaining=side-hits;
  const keys=remaining===1?"E":remaining===2?"ENTER":"E + ENTER";
  if(tick<44)return bar+keys+" IN "+Math.ceil((44-tick)/6)/10+" S";
  return bar+"GO   "+keys;
}

function guideYard(w:World,heading:number,distance:number,through:boolean,close:boolean,
                   aligned:boolean,facing:number,dz:number,guided:number,standing:boolean,gateOffset:number) {
  const near = through && distance<.9;
  const direction = Math.abs(heading)<.11 ? (near?"Q+W SLOW":"HOLD W") :
    heading>0 ? "TAP A LEFT" : "TAP D RIGHT";
  let hint = distance.toFixed(1)+" M  "+direction;
  if (through && close) hint = aligned ? "RELEASE TO STOP" : facing>0 ? "D  FACE THE BOX" : "A  FACE THE BOX";
  if (through && dz<-.08 && !close) hint = "S  BACK UP";
  let goal = through ? "STOP BESIDE RED" : "CENTER BETWEEN FLAGS";
  let keys = "W WALK   A/D TURN   Q SLOW   SPACE AUTO   R RETRY";
  if (guided) {
    // The recorded approach takes about 14 seconds, including the
    // opening pause while Yellow settles her feet on the platform.
    const wait = Math.max(1,14-Math.floor(w.tick/60));
    keys = "AUTO WALK TO BOX   WAIT "+wait+" S   R CANCELS";
    hint = distance.toFixed(1)+(through?" M TO BOX":" M TO FLAGS");
  }
  if (!standing) {
    goal = !through || Math.abs(gateOffset)<1 ? "KEEP CLEAR OF POLES" : "STOP SHORT OF RED";
    hint = "OFF BALANCE";
    keys = guided ? "R TO RETRY" : "R RETRY   SPACE WALKS YOU TO THE BOX";
  }
  w.button("walk_goal",goal,{x:9,y:9,width:254,height:24});
  w.button("walk_bearing",hint,{x:392,y:9,width:239,height:24});
  w.button("walk_keys",keys,{x:10,y:327,width:620,height:24});
}

function stepCount(n:number):string {
  return n+(n===1?" STEP":" STEPS");
}

function directions(w:World,delta:number,gap:number,lane:number) {
  // The key list always includes the grips. On the last step let the
  // crew correct its lateral position without walking off the dock.
  const turn=delta>.5 && lane>-5 ? -5-lane : delta>-.48 ? 0 : -lane;
  const solo=w.value("solo");
  const grip=solo?"E":"E + ENTER";
  const walk=gap===0?"":gap>0?(solo?" + W":" + W + UP"):(solo?" + S":" + S + DOWN");
  const side=turn===0?"":turn<0?(solo?" + A":" + A + LEFT"):(solo?" + D":" + D + RIGHT");
  // Stop a diagonal at the first axis to reach its target. The physical
  // post clearance depends on the load, so it has no fixed deadline.
  const count=turn ? (gap ? Math.min(Math.abs(turn),Math.abs(gap)) : Math.abs(turn)):
      delta>-.48 ? 0 : Math.abs(gap);
  const aim=turn ? (turn<0?"LEFT":"RIGHT")+(gap===0?" ONLY":""):
      delta>-.48?"PASS POST   CHECK EVERY 2 S":gap<0?"BACK UP":"FORWARD";
  return {grip,keys:grip+walk+side,aim,count};
}

function deliveryMode(w:World) {
  const solo=w.value("solo");
  const mode=solo?"SOLO":"DUO";
  const tip=w.value("lift_at")?"   "+Math.round(w.value("period")*100/60)/100+" S/STEP":solo?"   B FOR DUO":"   B FOR SOLO";
  w.button("partner",mode+tip,{x:196,y:37,width:248,height:23});
}

function guideLift(w:World,gap:number,lane:number,start:number,stop:number,
                   untilFirst:number,moving:number) {
  const period=w.value("period");
  const route=directions(w,observePost(w),gap,lane);
  const dock=gap===0 && lane===0;
  let keys="HOLD "+route.keys;
  let hint=route.aim;
  if(untilFirst>0){
    hint="LIFTING   STEP IN "+Math.ceil(untilFirst/6)/10+" S";
  }else if(route.count){
    // Time to the last requested footprint if the displayed keys stay
    // held. Account for the part of this step that has already elapsed.
    const ticks=route.count*period-(-untilFirst)%period;
    hint+="  "+stepCount(route.count)+"  "+Math.ceil(ticks/6)/10+" S";
  }
  if(w.value("dropped") || (stop && !dock)){
    keys=w.value("dropped")?"BELL DROPPED":"GRIP RELEASED OFF TARGET";
    hint="R TO RETRY THE LIFT";
  }else if(stop){
    keys="LOWERING AT THE DOCK";
    hint="HANDS OFF   WAIT";
  }else if(!start){
    keys="KEEP "+route.grip+" DOWN UNTIL THE DOCK";
    hint="HOLD "+route.grip+" TO LIFT";
  }else if(dock){
    keys=moving?"STOP WALKING   HOLD ONLY "+route.grip:"AT THE DOCK   RELEASE ALL KEYS";
    hint=moving?"LET GO OF DIRECTION KEYS":"LOWER THE BELL";
  }else if(w.value("brace_for")){
    keys="PARTNER SLIPPED   RESTORE BOTH GRIPS";
  }
  w.button("goal",gap<0?"PAST DOCK "+(-gap):dock?"DOCK":gap===0?"LINE UP AT DOCK":"DOCK IN "+stepCount(gap),
      {x:356,y:10,width:274,height:24});
  w.button("keys",keys,{x:10,y:295,width:620,height:26});
  return stop||w.value("dropped")?hint:rescueHint(w,hint);
}
