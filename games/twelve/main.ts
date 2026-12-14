rule("midnight",w=>{
  const wire=w.value("room")===1;
  const node=w.value("dialogue_node");
  if(wire && !w.tick) w.music("nocturne",.25);
  if(node!==w.value("previous")) {
    if(node>0) w.sound("switch");
    w.set("previous",node);
  }
  if(wire) {
    if(w.value("heard_bell")&&!w.value("bell_played")) {
      w.sound("bells");
      w.set("bell_played",1);
    }
    if(w.value("heard_horn")&&!w.value("horn_played")) {
      w.sound("horn");
      w.set("horn_played",1);
    }
  }
  const done=!wire && w.value("mix")>0;
  if(done){
    const ending=dispatch(w);
    const age=w.outcome?w.tick-w.value("arrived"):0;
    if(!w.outcome){
      w.set("arrived",w.tick);
      w.music(null);
      w.sound(ending.cue);
      w.report(ending.score>=200?"won":"lost",ending.score);
    }
    w.button("ending",ending.title+"   /   "+ending.score,{x:146,y:226,width:348,height:28});
    w.button("epilogue",ending.line,{x:20,y:264,width:600,height:28});
    if(w.value("line")===2) {
      const t=Math.max(0,1-age/140);
      w.body(10)!.place(1-15*t*t,1.08,0);
    }
  }
});
