// A replay is an observation. Keep its poses out of the source-editing path.
playback=(()=>{
  const {frames,at,case:take}=scene.replay, slider=$("seek");
  const lookup=new Map([...objects,...scene.preview.implicit].map(o=>[o.id,o]));
  const first=frames[0].picture,last=frames.at(-1).picture;
  let index=-1,following=true,request=0;
  const camera={};
  document.body.classList.add("playback");
  document.querySelector("header .small").textContent="/ Replay";
  document.querySelector("footer .desktop").textContent="Read-only replay";
  $("kind").querySelector('[value="changed"]').remove();
  $("transport").hidden=$("observed").hidden=false;
  $("snap").hidden=true;
  $("changed").textContent=take+" · Replay";
  $("camera").textContent="Follow camera";
  slider.min=first;slider.max=last;
  $("play").disabled=last===first;
  function inspect(){
    const sample=frames[index],details=$("observed");
    const others=[];
    for(const pair of sample.contacts){
      const [a,b]=pair.split(":");
      if(a===current?.id||b===current?.id)others.push(a===current.id?b:a);
    }
    details.replaceChildren();
    function field(name,value){
      if(!value)return;
      node("dt",name,details);node("dd",value,details).className="mono";
    }
    field("Authored position",current?.original);
    field("Touching selection",others.join(", ")||"—");
    field("Level tick",String(sample.local));
    field("State hash",sample.hash);
    field("Event",sample.event);
    field("Sound cues",sample.sounds.join(", "));
    field("Controls",sample.controls.join(", "));
    $("notice").textContent="Recorded position · Read only";
    $("scale").textContent=take+" · "+sample.picture+" / "+last;
  }
  function seek(tick){
    const target=Math.min(last,Math.max(first,tick))-first;
    // The window begins with a complete pose. Later static updates are sparse.
    if(target<index)index=-1;
    while(index<target){
      const sample=frames[++index];
      for(const row of sample.updates){
        const o=lookup.get(row[0]);
        if(!o)continue;
        o.position=row.slice(1,4);
        o.quaternion=row.slice(4,8);
        const [x,y,z,w]=o.quaternion;
        o.angle=Math.atan2(2*(x*z-w*y),1-2*(y*y+z*z));
      }
      Object.assign(camera,sample.camera);
      const view=lookup.get(camera.id);
      if(view?.kind==="camera")Object.assign(view,camera);
    }
    const now=frames[index].picture;
    slider.value=now;$("picture").textContent=now;
    $("prev").disabled=now===first;$("next").disabled=now===last;
    if(current)inputs.forEach((field,i)=>field.value=current.position[i]);
    if(width&&height){draw();inspect()}
  }
  function stop(){
    cancelAnimationFrame(request);request=0;$("play").textContent="Play";
  }
  $("play").onclick=()=>{
    if(request){stop();return}
    if(index===frames.length-1)seek(first);
    const start=performance.now(),from=frames[index].picture;
    $("play").textContent="Pause";
    function step(time){
      const target=from+Math.floor(Math.max(0,time-start)*60/1000);
      if(target>frames[index].picture)seek(target);
      if(target>=last)stop();else request=requestAnimationFrame(step);
    }
    request=requestAnimationFrame(step);
  };
  slider.oninput=()=>{stop();seek(slider.valueAsNumber)};
  $("prev").onclick=()=>{stop();seek(slider.valueAsNumber-1)};
  $("next").onclick=()=>{stop();seek(slider.valueAsNumber+1)};
  seek(at);
  return {camera,inspect,following:()=>following,follow(){following=true;draw()},detach(){following=false}};
})();
