function ringAward(posted:number,played:number) {
  const freight=100*posted, bells=10*played;
  return {total:freight+bells,caption:"DELIVERY +"+freight+"   "+played+" CALLS +"+bells};
}

// Misses can fall between two pictures a player sees. Keep the deduction
// visible through the next attempt and use the awarded score at the finish.
function ringScore(misses:number,score?:number) {
  const cost=misses+(misses===1?" MISS -":" MISSES -")+misses;
  if(score!==undefined)return "HOME  "+score+"/160   "+(misses?cost+(misses===1?" PT":" PTS"):"PERFECT");
  return "ONE TAP PER KEY ON GO  "+(misses?cost:"MISS -1 POINT");
}

// Keep the reason visible when the next picture falls after the window opens.
// The bells record their most recent strikes in the tower's local clock.
function ringEarly(now:number,west:number,east:number) {
  const start=now-now%90;
  return (west>=start && west<start+45) || (east>=start && east<start+45);
}

function ringCue(played:number,side:number,tick:number,left:number,right:number,last:number,early=false,late=false) {
  // At 76 the bar is judged. After that, played already includes the hit.
  if(tick>76 && last>0)return played+"/6   GOOD   WAIT";
  const bar=(played+1)+"/6   ";
  const hits=left+2*right;
  if(tick>=75 && !hits)return bar+"NO TAP   WAIT TO RETRY";
  if(late)return bar+"LATE TAP   WAIT TO RETRY";
  if(tick>76 || left===2 || right===2 || hits>side || (side===2 && left)){
    return bar+(tick<45 || early?"TOO EARLY   WAIT":"MISS   WAIT TO RETRY");
  }
  if(hits===side)return bar+"HIT   WAIT";
  // A new press can first be sampled on the next simulation tick.
  if(tick>=75)return bar+"MISS   WAIT TO RETRY";
  const remaining=side-hits;
  const keys=remaining===1?"E":remaining===2?"ENTER":"E + ENTER";
  if(tick<44)return bar+"WAIT   NEXT "+keys;
  // A tap releases first. Only an immediate key down fits the final tick.
  if(tick===74)return bar+"GO  HOLD "+keys+"  1 TICK";
  return bar+"GO   "+keys;
}

// Judge the requested stopping place. The body keeps moving after the
// keys come up, so aiming from the swinging chest invites a second turn.
function walkPrompt(w:World,through:boolean) {
  const period=w.value("period"),travel=w.value("travel"),angle=w.value("angle");
  const horizon=w.value("preview");
  const preview=Math.floor(w.tick-1+w.value("lead")-w.value("ready")+horizon);
  // During preview, slot zero includes a forecast of more held input.
  // Use the last committed stance and just the input already earned.
  const slot=preview>=0 && preview%period<horizon-1 ? 1 : 0;
  const move=w.value("p1_move"),turn=w.value("p1_turn");
  const delta=turn*mix(angle,w.value("curve"),Math.abs(move));
  const yaw=w.value("p1_a"+slot)+delta;
  const x=w.value("p1_x"+slot)+move*travel*Math.sin(yaw-delta/2);
  const z=w.value("p1_z"+slot)+move*travel*Math.cos(yaw-delta/2);
  const gx=w.value("walk_flag_x"),gz=w.value("walk_flag_z");
  let dx=-w.value("walk_lane")-x,dz=w.value("walk_z")-z;
  // Aim straight through the gate when that line clears the poles.
  if(!through && z<gz && Math.abs((x-gx)*dz+dx*(gz-z))>.24*Math.abs(dz)) {
    dx=gx-x;
    dz=gz-z;
  }
  const ahead=dx*Math.sin(yaw)+dz*Math.cos(yaw);
  const across=dx*Math.cos(yaw)-dz*Math.sin(yaw);
  const park=through && Math.abs(dx)<.10 && Math.abs(dz)<.09;
  // Once past the poles, choose the shorter turn from the requested
  // facing direction. A world-space Z test flips at the side of the rack.
  const reverse=through && ahead<-.07;
  const error=park ? Math.atan2(-Math.sin(yaw),Math.cos(yaw)) :
    reverse ? Math.atan2(-across,-ahead) : Math.atan2(across,ahead);
  if(w.tick<w.value("ready"))return "PLANTING FEET   WAIT 1 S";
  if(!through && z>gz+.48)return "MISSED FLAGS   R TO RETRY";
  if(Math.abs(error)>(park ? .10 : .055) && (park || Math.abs(across)>.07 || (ahead<0 && !reverse))) {
    const key=error>0?"A":"D";
    const action=park?"FACE BOX":error>0?"TURN LEFT":"TURN RIGHT";
    const seconds=Math.abs(error)*period/angle/60;
    return seconds<.2 ? "TAP "+key+" ONCE   "+action :
      "HOLD "+key+" ONLY  "+action+" "+seconds.toFixed(2)+"S";
  }
  if(park)return "RELEASE ALL   WAIT FOR FEET";
  const seconds=Math.abs(ahead)*period/travel/60;
  const key=reverse?"S":"W";
  return seconds<.2 ? "TAP "+key+" ONCE   THEN WAIT" :
    "HOLD "+key+" ONLY  "+(reverse?"BACK UP":"WALK")+" "+seconds.toFixed(1)+"S";
}

function guideYard(w:World,distance:number,through:boolean,guided:number,standing:boolean,gateOffset:number) {
  const player=w.player(1);
  const input=(player.held("slow")?"Q ":"")+(player.held("forward")?"W ":"")+(player.held("back")?"S ":"")+
    (player.held("left")?"A ":"")+(player.held("right")?"D ":"");
  let goal=input?"HELD  "+input:"MANUAL   NO KEYS";
  let hint=distance.toFixed(1)+(through?" M TO BOX":" M TO FLAGS");
  let keys="";
  if (guided) {
    goal=through ? "STOP BESIDE RED" : "CENTER BETWEEN FLAGS";
    // The recorded approach takes about 14 seconds, including the
    // opening pause while Yellow settles her feet on the platform.
    const wait = Math.max(1,14-Math.floor(w.tick/60));
    keys = "AUTO WALK TO BOX   WAIT "+wait+" S   R CANCELS";
  } else {
    keys=walkPrompt(w,through)+"   SPACE AUTO  R RESET";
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
  const side=turn===0?"":turn<0?(solo?" + A":" + A + LEFT"):(solo?" + D":" + D + RIGHT");
  // Catch up sideways before the last diagonal. At the dock an arm
  // can catch on a stand if the load is still well left of center.
  if(delta<=-.48 && gap>0 && turn>gap)
    return {grip,keys:grip+side,aim:"RIGHT ONLY",count:turn-gap};
  const walk=gap===0?"":gap>0?(solo?" + W":" + W + UP"):(solo?" + S":" + S + DOWN");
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
