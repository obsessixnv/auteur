/// <reference path="../footwork.ts" />

// Start under the work surface. Slide the arms in from below, straighten
// the legs, then walk. At the far table reverse the lifting motion.
function arms(w:World,base:number,offset:number,finish:number):Burden {
  const box=w.body(4)!, chest=w.body(base+10)!;
  const offsetOnBox=rotate(box.rotation,v(offset,0,0));
  const centre=sum(box.position,offsetOnBox);
  const velocity=sum(box.velocity,cross(box.angularVelocity,offsetOnBox));
  const val=(name:string)=>w.value(name);
  const t=Math.min(w.tick+val("lead"),finish+324-w.tick-val("lead"));
  const bend=ease((t-20)/78), slide=ease((t-84)/79), lift=ease((t-171)/105);
  const retreat=ease((w.tick-finish-166)/52)*ease((finish+522-w.tick)/74);
  const lean=val("lean")*bend-.045*retreat;
  const heightTarget=mix(.81-.053*retreat,mix(val("squat"),val("leg"),lift),bend);
  // Reach past the rack centre when this end of the box sits farther
  // away. The shoulder turns through the extra horizontal distance
  // while the elbow keeps the forearm level. Relax the reach on lift.
  const reach=val("reach"), rack=w.body(2)!.position.z;
  // Leave the first millimetre of settling alone. The extra quarter
  // compensates for the hips moving back as the arms go forward.
  const depth=centre.z-rack;
  const extra=w.tick<val("ready") ? 1.25*cap(depth-.001,0,.022) : 0;
  const extended=extra>0 ? Math.asin(cap(Math.sin(reach)+extra/.32,-1,1)) : reach;
  const alpha=mix(lean,-mix(extended,val("hold"),lift),slide);
  // Crouch by the amount that the reaching shoulder raises the elbow.
  const neutral=mix(lean,-mix(reach,val("hold"),lift),slide);
  const length=heightTarget+.32*(Math.cos(alpha)-Math.cos(neutral));
  const pitch=rotate(chest.rotation,v(0,1,0)).z;
  const level=val("level")*cap(pitch-lean,-.17,.17);
  const beta=mix(lean,-Math.PI/2+val("trim")-level,slide);

  // The expected pressure point lies on the horizontal forearm. Ramp up
  // the anticipated weight while passing the height of the supports.
  const down=(a:number,r:number)=>v(0,-r*Math.cos(a),-r*Math.sin(a));
  const pivot=rotate(qx(lean),v(0,.439,0));
  const upper=down(alpha,.32), lower=down(beta,.34);
  const contact=times(lower,val("support_z")/.34);
  const seat=sum(sum(pivot,upper),contact);
  const height=.175+length+seat.y+.055;
  const kg=val("share")*slide*ease((height-val("seat")+.018)/.036);

  // Upper body moments in kg m. Shoulder and elbow offsets supply the
  // torque to resist gravity within the same bounds as the unloaded walk.
  const armMoment=sum(times(upper,2.45/2+2.05),times(lower,2.05/2));
  const headAndTorso=rotate(qx(lean),v(0,9.815,0));
  const moment=sum(sum(headAndTorso,times(sum(times(pivot,4.5),armMoment),2)),
                   times(sum(seat,v(0,.17,0)),kg));
  const shoulderMoment=armMoment.z+kg*.5*(upper.z+contact.z);
  const elbowMoment=lower.z*2.05/2+kg*.5*contact.z;
  const shoulder=alpha-lean-val("shoulder_gain")*9.81*shoulderMoment/380;
  const elbow=beta-alpha-val("elbow_gain")*9.81*elbowMoment/340;
  return {kg,centre,velocity,moment,length,lean,shoulder,elbow};
}

rule("deliver",w=>{
  const steps=w.value("steps"), stride=w.value("stride");
  const ready=w.value("ready"), period=w.value("period");
  const finish=ready+(steps+1)*period;
  const lane=w.value("lane");
  function carry(base:number, offset:number) {
    const posture=arms(w,base,offset,finish);
    if(w.tick>finish+179) {
      // Step back from the table after both forearms are clear.
      const last=steps*stride;
      const back=[last,last,last-.2,last-.2].map(z=>[offset,0,z,0,0]);
      return follow(w,back,base,offset,posture,finish+337);
    }
    const path=[[offset,0,0,0,0],[offset,0,0,0,0]];
    for(let i=1;i<=steps+1;i++)path.push([offset,0,stride*Math.min(i,steps),0,0]);
    return follow(w,path,base,offset,posture);
  }
  const route=carry(0,-lane);
  if(lane)carry(100,lane);
  const cam=w.view(90);
  if(cam) {
    const lift=ease((w.tick-80)/172), side=ease((w.tick-330)/320);
    const across=ease((w.tick-890)/800), table=ease((w.tick-finish+420)/340);
    const retire=ease((w.tick-finish-100)/360);
    const profile=lane ? .70:.24;
    const orbit=1.02+.35*lift+(profile-1.37)*side+(1.33-profile)*across
                +((lane ? .79:.30)-1.33)*table+.48*retire;
    const height=1.53-.52*lift+.94*side+.43*across-1.14*table+.9*retire;
    const radius=lane?3.85:3.45;
    const z=route.ref.z+.16;
    cam.look(v(radius*Math.cos(orbit),height,z+radius*Math.sin(orbit)),v(0,.91,z));
  }
});
