/// <reference path="../footwork.ts" />

// Each record describes the centre of one proposed footprint and its yaw.
// It is a request to the legs, never an edit to a rigid body.
function steer(w:World, player:number, base:number) {
  const who=w.player(player);
  const pace=who.held("slow")?w.value("slow"):w.value("travel");
  const prefix="p"+player+"_";
  const get=(name:string)=>w.value(prefix+name);
  const put=(name:string, x:number)=>w.set(prefix+name,x);
  const period=w.value("period"), ready=w.value("ready");
  const t=w.tick+w.value("lead")-ready;
  const live=t/period, s=Math.floor(live);
  const preview=t+w.value("preview"), newest=Math.floor(preview/period);
  const commit=newest>=0 && Math.floor(preview)%period===0;
  // A tap between the two decisions still gets one step. Releasing
  // a held key lets the rear shoe catch the front one, then stops.
  // Stick axes are thousandths of travel. Pad up is negative.
  const forward=cap(Number(who.held("forward"))-Number(who.held("back"))-
                    who.value("throttle")/1000,-1,1);
  const turn=cap(Number(who.held("left"))-Number(who.held("right"))-
                 who.value("steer")/1000,-1,1);
  // A signed axis can go straight from + to - without a release.
  // Remember direction separately from the step awaiting a decision.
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
  const move=pending("drive","move",forward,who.held("forward")||who.held("back"));
  const yaw=pending("yaw","turn",turn,who.held("left")||who.held("right"));

  const history:number[][]=[];
  for(let i=0;i<11;i++)history.push([get("x"+i),0,get("z"+i),get("a"+i),0]);
  if(commit) {
    const [x,,z,a]=history[0];
    // A tap already released by decision time is a fine adjustment.
    const distance=move*(forward?pace:get("pace")*w.value("tap"));
    const delta=yaw*w.value(move?"curve":"angle")*(turn?1:w.value("tap"));
    const goal=[x+distance*Math.sin(a+delta/2),0,z+distance*Math.cos(a+delta/2),a+delta,0];
    history.unshift(goal);
    for(let i=0;i<11;i++) {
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
  const result=follow(w,route,base,route[0][0],undefined,undefined,u);
  return {route,...result};
}
