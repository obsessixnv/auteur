// In the test copy only. Sample the view paired with the current poses before
// any rule commits this tick's changes. At each screen edge the magnitude is 1.
rule("observe",w=>{
  const camera=w.view(90)!;
  const dir=minus(camera.target,camera.position);
  const reach=Math.hypot(dir.x,dir.z);
  const front=times(dir,1/Math.sqrt(dot(dir,dir)));
  const right=times(cross(dir,v(0,1,0)),1/reach);
  const up=cross(right,front);
  const scale=Math.tan(camera.fov*Math.PI/360);
  let vert=0,horiz=0;
  function see(point:Vec3){
    const d=minus(point,camera.position);
    const depth=dot(d,front);
    if(depth<=0){
      vert=2; // Behind the eye, even if the perspective divide looks valid.
      return;
    }
    vert=Math.max(vert,Math.abs(dot(d,up)/(depth*scale)));
    horiz=Math.max(horiz,Math.abs(dot(d,right)/(depth*scale*(16/9))));
  }

  for(const body of w.bodies)if(body.moves)see(body.position);
  // A point above the helmet and the four lower corners of each rotated shoe.
  see(sum(w.body(11)!.position,v(0,.19,0)));
  for(const id of [22,32]){
    const shoe=w.body(id)!;
    if(shoe.shape.kind!=="box")return; // Fail the sample count.
    const half=times(shoe.shape.size,.5);
    for(const x of [-half.x,half.x])for(const z of [-half.z,half.z]){
      see(sum(shoe.position,rotate(shoe.rotation,v(x,-half.y,z))));
    }
  }

  const peak=(key:string,n:number)=>w.set(key,Math.max(w.value(key),n));
  peak("proj_vert",vert);
  peak("proj_horiz",horiz);
  const hip=minus(w.body(12)!.position,camera.target);
  peak("proj_lag",Math.hypot(hip.x,hip.z));

  // Measure signed rotation through the wrap at either end of atan2.
  const yaw=Math.atan2(dir.x,dir.z);
  const delta=yaw-w.value("proj_last");
  const speed=w.tick===0?0:Math.atan2(Math.sin(delta),Math.cos(delta));
  peak("proj_yaw",Math.abs(speed));
  peak("proj_accel",Math.abs(speed-w.value("proj_speed")));
  w.set("proj_last",yaw);
  w.set("proj_speed",speed);
  if(w.tick===0)w.set("proj_reach",reach);
  else peak("proj_drift",Math.abs(reach-w.value("proj_reach")));
  w.set("proj_samples",w.value("proj_samples")+1);
});
