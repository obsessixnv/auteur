/// <reference path="../../../helm/steer.ts" />

// Compare measured balance to this instant of the gait. The controller
// sees the walker's motion and knows nothing about the load stream.
function response(w:World):StepResponse {
  const shift=v(w.value("p1_shift_x"),0,w.value("p1_shift_z"));
  return {
    shift,
    catch(err,dv,face,phase){
      const side=rotate(face,v(1,0,0));
      const x=dot(err,side), speed=dot(dv,side);
      // Compare with the last few ticks of lateral speed error. A sudden
      // change calls for a wider catch even before the torso has drifted.
      const recent=w.value("p1_sway_speed");
      const change=speed-recent;
      w.set("p1_sway_speed",recent+.28*change);
      const capture=x+.32*speed+.45*change;
      // Ignore a band around the normal walking sway. A swing towards
      // the supporting foot has less room before the shoes collide.
      const weight=cap((Math.abs(capture)-.04)*24,0,1);
      const moving=Math.floor((w.tick+w.value("lead")-w.value("ready"))/w.value("period"))%2===0?1:-1;
      const gain=w.value("gain")*(moving*capture<0?w.value("inward"):1);
      const reach=cap(gain*capture,-.24,.24)*weight*ease(phase/.45);
      const waist=cap(-w.value("spine")*capture*weight,-.4,.4);

      // As the lateral speed dies away, carry part of the displacement
      // into the next footprints. Returning to the original track in
      // one step can throw the walker over the opposite shoe.
      const slowing=cap(1-5*Math.sign(x)*speed,0,1);
      const displaced=cap((Math.abs(x)-.09)*16,0,1);
      const next=sum(times(shift,.985),times(side,w.value("carry")*x*slowing*displaced));
      w.set("p1_shift_x",cap(next.x,-.5,.5));
      w.set("p1_shift_z",cap(next.z,-.5,.5));
      return {step:times(side,reach),waist};
    }
  };
}

rule("walk",w=>{
  const {route,i,f}=steer(w,1,0,true,response(w));
  const camera=w.view(90);
  if(!camera)return;
  const hip=w.body(12)!.position;
  const aim=along(camera.target,v(hip.x,camera.target.y,hip.z),.036);
  const delta=(j:number)=>route[j+1][3]-route[j][3];
  const yaw=mix(delta(i),delta(i+1),f)/w.value("period");
  const boom=rotate(qy(yaw),minus(camera.position,camera.target));
  camera.look(sum(aim,boom),aim);
});
