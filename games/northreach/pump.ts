// The last step onto the working marks is voluntary. Asking to use the
// handle while close takes short steps with the ordinary landing planner.
// Backing off or steering sideways always overrides that request.
function approachHandle(w:World,input:Vec3) {
  return !w.value("powered") && w.player(1).held("pump") && !input.x && input.z<=0 &&
    Math.abs(w.value("walk_x"))<.58 && w.value("walk_z")< -2.29 && w.value("walk_z")> -3.2 &&
    w.value("walk_face_z")<-.982 && !!w.value("walk_stable");
}

function handleStep(w:World,origin:number[]) {
  const full=w.value("gait_travel");
  const x=cap(-origin[0],-.092,.092);
  const z=cap(-2.968-origin[2],-.235,.064);
  return v(x/full,0,z/full);
}

function pressureStroke(w:World) {
  const y=w.body(101)!.position.y;
  const left=w.touching(24,101),right=w.touching(34,101);
  const contact=left&&right?w.value("bar_contact")+1:0;
  let ready=w.value("bar_ready");
  let strokes=w.value("strokes");
  if (y>1.205) ready=1;
  // A full excursion under two real contacts ratchets the pump once.
  // Resting on the lower stop, tapping E or waving in air cannot charge it.
  if (ready && y<1.035 && contact>=5) {
    strokes=Math.min(3,strokes+1);
    ready=0;
  }
  const progress=ready&&contact>=5?cap((1.205-y)/.17,0,.98):0;
  const pressure=Math.min(1,(strokes+progress)/3);
  w.set("contact_left",Number(left));
  w.set("contact_right",Number(right));
  w.set("bar_contact",Math.min(contact,10));
  w.set("bar_ready",ready);
  w.set("bar_y",y);
  w.set("bottom",Number(y<1.035));
  w.set("strokes",strokes);
  w.set("pressure",pressure);
  w.set("dial",2.35-4.7*pressure);
  w.set("lamp1",Number(strokes>=1));
  w.set("lamp2",Number(strokes>=2));
  w.set("powered",Number(strokes===3));
}

function workPose(w:World) {
  pressureStroke(w);
  const hip=w.body(12)!.position, p=w.player(1);
  let pose=w.value("pose");
  const margin=pose>0?.05:0;
  const docked=hip.z< -2.842+margin && hip.z> -3.12 && Math.abs(hip.x)<.115+margin &&
    w.value("walk_face_z")<-.982 && !!w.value("walk_stable");
  const work=docked && p.held("pump") && !w.value("powered");
  let up=w.value("returning");
  if (pose>=135) up=1;
  if (pose<=79 || !work) up=0;
  pose=cap(pose+(work&&!up?1:-1),0,135);
  w.set("working",Number((docked&&!w.value("powered"))||pose>0));
  w.set("docked",Number(docked));
  w.set("pose",pose);
  w.set("returning",up);
  w.set("pumping",Number(work));
  if(!pose) return undefined;
  // Lift the forearms clear of the grip before reaching over it.
  const keys=[[0,0,-.23],[31,-.1,-2.29],[54,-.8,-2.29],[78,-.96,-1.47],[135,-.73,-.60]];
  let left=keys[0];
  for(let i=1;i<keys.length;i++) {
    const right=keys[i];
    if(pose<=right[0]) {
      const t=ease((pose-left[0])/(right[0]-left[0]));
      return {shoulder:mix(left[1],right[1],t), elbow:mix(left[2],right[2],t)};
    }
    left=right;
  }
  return undefined;
}
