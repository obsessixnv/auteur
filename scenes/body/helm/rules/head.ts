/// <reference path="../steer.ts" />

rule("walk",w=>{
  const {route,i,f}=steer(w,1,0,true);
  const camera=w.view(90);
  if(!camera)return;

  // Track the real hips with a quarter-second half-life. The height stays
  // level as the walker transfers weight between feet on the flat floor.
  const hip=w.body(12)!.position;
  const target=along(camera.target,v(hip.x,camera.target.y,hip.z),.042);

  // Blend successive turn rates so a held turn continues through each
  // footfall. Rotate the opening view's offset, preserving its framing.
  const turn=(k:number)=>route[k+1][3]-route[k][3];
  const yaw=mix(turn(i),turn(i+1),f)/w.value("period");
  const boom=rotate(qy(yaw),minus(camera.position,camera.target));
  camera.look(sum(target,boom),target);
});
