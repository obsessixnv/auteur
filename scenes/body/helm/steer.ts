/// <reference path="../footwork.ts" />

// Each record describes the centre of one proposed footprint and its yaw.
// It is a request to the legs, never an edit to a rigid body.
function steer(w:World, player:number, base:number, manual=false, response?:StepResponse) {
  const who=w.player(player);
  const pace=who.held("slow")?w.value("slow"):w.value("travel");
  const prefix="p"+player+"_";
  const get=(name:string)=>w.value(prefix+name);
  const put=(name:string, x:number)=>w.set(prefix+name,x);
  const period=w.value("period"), ready=w.value("ready");
  const t=w.tick+w.value("lead")-ready;
  const live=t/period, s=Math.floor(live);
  const horizon=w.value("preview"), preview=t+horizon;
  const newest=Math.floor(preview/period);
  const commit=newest>=0 && Math.floor(preview)%period===0;
  // Stick axes are thousandths of travel. Pad up is negative.
  const forward=cap(Number(who.held("forward"))-Number(who.held("back"))-
                    who.value("throttle")/1000,-1,1);
  const turn=cap(Number(who.held("left"))-Number(who.held("right"))-
                 who.value("steer")/1000,-1,1);
  // A directed performance specifies one goal per step. A signed axis
  // can change direction without a neutral tick between commands.
  function pending(axis:string, slot:string, amount:number, opposed:boolean) {
    const sign=Math.sign(amount);
    const changed=sign!==get(axis);
    if(changed)put(axis,sign);
    const queued=get(slot);
    const request=amount||(opposed?0:queued);
    if(commit||(!amount&&opposed)||(amount&&(changed||queued))){
      put(slot,commit?0:request);
      if(slot==="move")put("pace",commit?0:pace);
    }
    return request;
  }
  // The next footprint is only a forecast until its swing starts.
  // Accumulate the signed request over the whole stride. While the
  // leg still supports the body, estimate the unsampled remainder
  // from the current input and revise that estimate on each tick.
  const phase=Math.floor(preview)-newest*period;
  const forecasting=manual&&newest>=0&&phase<horizon;
  function integrate(axis:string, slot:string, amount:number, opposed:boolean) {
    const sign=Math.sign(amount), last=get(axis);
    const age=!amount?0:Math.min(period,1+(sign===Math.sign(last)?Math.abs(last):0));
    if(last!==sign*age)put(axis,sign*age);
    // Pay the minimum tap on the first tick. Count each further tick
    // only once the held input has earned more than that initial share.
    const tap=w.value("tap");
    const weight=age===1?tap:cap(age/period-tap,0,1/period);
    // A reversal supersedes an unspent tap even if the stick did
    // not cross neutral on a sampled tick.
    const queued=get(slot);
    const replace=amount*queued<0 && Math.abs(queued)<=tap;
    const sum=!amount&&opposed?0:cap((replace?0:queued)+amount*weight,-1,1);
    const remaining=forecasting?horizon-1-phase:0;
    const next=forecasting&&!remaining?0:sum;
    if(next!==queued)put(slot,next);
    const extra=Math.max(0,(age+remaining)/period-Math.max(tap,age/period));
    return cap(sum+amount*extra,-1,1);
  }
  const motion=manual?integrate:pending;
  const travel=w.value("travel");
  const stride=manual?forward*pace/travel:forward;
  const move=motion("drive","move",stride,who.held("forward")||who.held("back"));
  const yaw=motion("yaw","turn",turn,who.held("left")||who.held("right"));

  const history:number[][]=[];
  for(let i=0;i<11;i++)history.push([get("x"+i),0,get("z"+i),get("a"+i),0]);
  if(commit||forecasting) {
    const [x,,z,a]=history[commit?0:1];
    const distance=manual?move*travel:move*(forward?pace:get("pace")*w.value("tap"));
    // A tiny change in throttle must not abruptly cut the turn rate.
    const delta=manual?yaw*mix(w.value("angle"),w.value("curve"),Math.abs(move)):
      yaw*w.value(move?"curve":"angle")*(turn?1:w.value("tap"));
    const goal=[x+distance*Math.sin(a+delta/2),0,z+distance*Math.cos(a+delta/2),a+delta,0];
    if(commit)history.unshift(goal);
    else history[0]=goal;
    for(let i=0;i<(commit?11:1);i++) {
      put("x"+i,history[i][0]);
      put("z"+i,history[i][2]);
      put("a"+i,history[i][3]);
    }
  }
  // Keep the side of support and enough history for the balance
  // calculation while the number of steps grows without bound.
  const at=6+((s%2+2)%2);
  const route:number[][]=[];
  for(let j=0;j<at+10;j++)
    route.push(history[cap(newest-s+at+2-j,0,10)]);
  const u=at+live-s;
  const result=follow(w,route,base,route[0][0],undefined,undefined,u,response);
  return {route,...result};
}
