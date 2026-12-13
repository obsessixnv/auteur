// Match the printed range at the front. Go over the cup to see the inlay,
// then follow the mountain print at close range and pull back to the stand.
rule("show",w=>{
  const cam=w.view(90)!;
  // tick, yaw, horizontal radius, eye height, target height
  const keys=[
    [0,-.10868,.783624,.289,.189],
    [96,.205,.761,.307,.188],
    [174,.34,.15,.620,.353],
    [216,.12,.099,.609,.354],
    [291,-.43,.345,.216,.147],
    [377,.14,.367,.176,.149],
    [472,.064,.78,.28,.189],
    [510,-.10868,.783624,.289,.189]
  ];
  const t=(w.tick+1)%510;
  let i=1;
  while(keys[i][0]<t)i++;
  const [a,b]=[keys[i-1],keys[i]];
  const u=(t-a[0])/(b[0]-a[0]);
  const smooth=u*u*(3-2*u);
  const at=(column:number)=>a[column]+(b[column]-a[column])*smooth;
  const yaw=at(1),r=at(2);
  cam.look({x:r*Math.sin(yaw),y:at(3),z:r*Math.cos(yaw)},{x:0,y:at(4),z:0});
});
