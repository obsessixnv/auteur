/// <reference path="steps.ts" />
/// <reference path="../footwork.ts" />

function course(w:World){
  const {i,f,u,N}=follow(w,STONES);
  const cam=w.view(90);
  if(cam) {
    // Keep the eye on the approach side of the rise. Follow the
    // middle of the lane to keep footfalls from shaking the view.
    const midway=(n:number)=>.5*(STONES[i+1][n]+mix(STONES[i][n],STONES[i+2][n],f));
    const x=midway(0), y=midway(1)+.89, z=midway(2);
    const lookBack=ease((u/N-.12)/.40);
    const orbit=mix(.26,-.46,lookBack);
    cam.look({x:x+3.82*Math.cos(orbit),y:y+1.06,z:z+3.82*Math.sin(orbit)},{x,y,z});
  }
}

rule("cross",course);
