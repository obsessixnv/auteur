// The simulation runs in the frame of the trolley. The hinge supplies
// gravity and the restoring torque. A lateral push changes velocity in m/s.
function balance(w:World, acceleration:number, wind:number) {
  const passenger=w.player(2),driver=w.player(1);
  const crew=passenger.held("left")||passenger.held("right") ? passenger : driver;
  const input=(crew.held("right")?1:0)-(crew.held("left")?1:0);
  const weight=w.value("weight");
  const shift=weight+Math.min(.04,Math.max(-.04,input-weight));
  const car=w.body(10)!;
  car.push((wind+shift*w.value("leverage")-acceleration-w.value("damper")*car.velocity.x)/60,0,0);
  const angle=2*Math.atan2(car.rotation.z,car.rotation.w)*180/Math.PI;
  // A correct lean can arrive while the cabin is still swinging out.
  // Show the accepted direction separately from the measured tilt trend.
  if(wind){
    const effort=!input?"NO LEAN":input*wind<0?"LEAN OK":"WRONG WAY";
    const change=Math.abs(angle)-w.value("tilt");
    const trend=change<-.01?"EASING":change>.01?"RISING":"STEADY";
    w.button("response",effort+"   TILT "+trend,{x:318,y:38,width:310,height:22});
  }
  w.set("weight",shift);
  w.set("angle",angle);
  w.set("tilt",Math.abs(angle));
  if(crew===passenger)w.set("partner",1);
  return angle;
}

function gale(metres:number) {
  // Gaps in the ridge channel wind across the cable. One metre at either
  // edge gives a gradual change of pressure, even with the brake on.
  const stations=[23,54,76,108,124];
  const directions=[1,-1,1,1,-1];
  for(let i=0;i<stations.length;i++){
    const d=stations[i]-metres;
    const untilClear=9+d;
    if(untilClear<=0)continue;
    return {distance:d,untilClear,direction:directions[i],number:i+1,
            pressure:directions[i]*Math.max(0,Math.min(1,-d,untilClear))};
  }
  return {distance:1000,untilClear:0,direction:0,number:0,pressure:0};
}
