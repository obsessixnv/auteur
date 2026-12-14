/// <reference path="balance.ts" />

// Plan one foot placement at a time. Sample the top of each tread from
// its real corners, including the pitch of the ramp.
function deck(b:Body) {
  if(b.shape.kind!=="box")throw new Error("expected a walkway");
  const size=b.shape.size;
  const corner=(s:number)=>sum(b.position,rotate(b.rotation,v(0,.5*size.y,s*.5*size.z)));
  const start=corner(-1),end=corner(1);
  const pitch=Math.atan2(start.y-end.y,end.z-start.z);
  return {start,pitch};
}

function climbStride(w:World, treads=[2,3,4]){
  const boards=treads.map(id=>deck(w.body(id)!));
  const hip=w.body(12)!.position;

  const step=w.value("travel"), close=.001;
  function next(z:number){
    for(const [i,{start}] of boards.entries()) {
      if(start.z<z)continue;
      // Share the remaining approach between whole steps. Never place
      // the centre of a sole directly on a change of surface. The
      // ramp-side heel needs clearance from the previous board.
      // Shorten the approach to the crest to maintain knee flexion.
      const left=start.z-z-w.value(i===0?"approach":i===1?"ramp_margin":"crest");
      if(left<close)return start.z+w.value(i===0?"margin":i===1?"entry":"beyond");
      const pace=i===2?w.value("hill"):step;
      // A landing close to the riser can turn two short steps into
      // one long lunge. Use the level pace as a limit on the approach.
      const count=i===0?Math.ceil(left/pace):Math.round(left/pace);
      return z+left/Math.max(1,count);
    }
    return z+step;
  }
  function point(x:number,z:number){
    let h=0, slope=0;
    for(const {start,pitch} of boards){
      if(start.z>z)break;
      h=start.y-(z-start.z)*Math.tan(pitch);
      slope=pitch;
    }
    return [x,h,z,0,slope];
  }

  const me=w.player(1);
  const held=me.held("forward")||me.value("throttle")<0;
  const period=w.value("period");
  const t=w.tick+w.value("lead")-w.value("ready");
  const live=t/period, s=Math.floor(live);
  const preview=t+w.value("preview"), newest=Math.floor(preview/period);
  const commit=newest>=0 && Math.floor(preview)%period===0;
  // The hiker faces up the fall line throughout. Left or right moves
  // the next pair of footprints across the lane, without turning a
  // shoe across the edge. Releasing forward closes the stance.
  const sideways=cap(Number(me.held("left"))-Number(me.held("right"))-
                 me.value("steer")/1000,-1,1);
  // Ease the stick into the full lateral step. A half throw already
  // shifts the line by three quarters of its available distance.
  const side=sideways*(2-Math.abs(sideways));
  const history:number[][]=[];
  for(let i=0;i<11;i++)history.push(w.tick
      ? [w.value("lane"+i),w.value("foot"+i)] : [hip.x,hip.z]);
  let switchLeg=w.value("switch_leg");
  if(commit){
    const request=held||w.value("request");
    // A closure was booked on the previous transfer. The rear leg
    // is still in the air as the next transfer is chosen. Receive its
    // load before launching again, including a buffered short tap.
    const closing=history[0][1]===history[1][1] && history[1][1]!==history[2][1];
    const advancing=request&&!closing;
    // Restart from both soles with the same supporting leg as before
    // the pause. The lateral impulse from changing feet too early
    // amplifies over the next two strides, especially on the slope.
    if(advancing && history[0][1]===history[2][1] &&
       history[0][1]>boards[1].start.z && history[0][1]<boards[2].start.z){
      const shoe=(foot:Body)=>minus(foot.position,rotate(foot.rotation,v(0,.045,0)));
      const left=shoe(w.body(22)!),right=shoe(w.body(32)!);
      const middle=along(left,right,.5);
      const previous=history.findIndex(stone=>stone[1]!==history[0][1]);
      switchLeg=previous<0 ? (newest+Number(right.z>left.z))%2 :
                          (switchLeg+previous-1)%2;
      w.set("switch_leg",switchLeg);
      // Share both components of the creep between the planned lane
      // and the measured stance. Moving the whole lane sideways on a
      // single transfer can pull the hip away from the loaded foot.
      const centre=(actual:number,planned:number)=>actual+.5*cap(planned-actual,-.04,.04);
      history.fill([centre(middle.x,history[0][0]),centre(middle.z,history[0][1])]);
    }
    const [x,z]=history[0];
    // Ease lateral motion back in over the first two uphill strides.
    const crossing=z>boards[1].start.z && z<boards[2].start.z;
    const restarting=crossing && (history[0][1]===history[1][1] || history[1][1]===history[2][1]);
    // A lateral request shifts both feet. If released after the first
    // step, finish the pair on the next one. Reversing or stopping
    // always overrides the pending side step.
    const line=side || w.value("pair_side");
    const goal=advancing?next(z):z;
    // Near the riser the supporting shoe is about to roll onto its
    // toe. Allow a step to shift weight before moving the line. Carry
    // the requested turn forward, cancelling on a stop or reversal.
    const queued=w.value("turn_wait");
    const nearRiser=z<boards[0].start.z && goal>=boards[0].start.z-w.value("approach")-close;
    const queue=(nearRiser || queued!==0) && queued*line>=0;
    const lateral=queue?queued:line;
    w.set("turn_wait",advancing && queue?line:0);
    w.set("pair_side",advancing?side:0);
    const across=lateral*w.value("side")*(restarting?w.value("turn_in"):1);
    history.unshift(advancing?[x+across,goal]:history[0]);
    w.set("request",Number(!!request&&closing));
  } else if(me.pressed("forward") || (me.pressed("throttle") && held)){
    // A brief tap must survive until the next opportunity to lift a foot.
    w.set("request",1);
  }
  if(!w.tick||commit)for(let i=0;i<11;i++){
    w.set("lane"+i,history[i][0]);
    w.set("foot"+i,history[i][1]);
  }

  // Retain parity between the two shoes and the six previous
  // transfers for the balance calculation. Forecast a stop beyond
  // the latest committed step until a new input arrives.
  const at=6+(((s+switchLeg)%2+2)%2);
  const route:number[][]=[];
  for(let j=0;j<at+10;j++){
    const [x,z]=history[cap(newest-s+at+2-j,0,10)];
    route.push(point(x,z));
  }
  ascend(w,route,route[0][0],at+live-s,boards[1].start.z);

  const camera=w.view(90);
  if(camera){
    const target=along(camera.target,v(hip.x,hip.y,hip.z+.44),.055);
    camera.look(sum(target,minus(camera.position,camera.target)),target);
  }
}
