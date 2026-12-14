/// <reference path="../burden.ts" />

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
