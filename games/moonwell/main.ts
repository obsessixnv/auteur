// A hand is a decision, not a timer. Only an accepted play spends a turn.
function choose(w:World, lane:number) {
  const id=face(w,lane);
  w.set("decision",w.value("decision")+1);
  w.set("choice",lane+1);
  w.set("played",id+1);
  w.set("changed",w.tick);
  if(w.value("draft")) {
    draw(w,w.value("slot"),id);
    w.set("draft",0);
    w.sound("draft");
    return;
  }
  draw(w,lane,-1);
  w.set("slot",lane);
  const effect=yieldOf(w,id);
  const cost=w.value("cost");
  let dew=w.value("dew")+effect.dew, sun=w.value("sun")+effect.sun;
  let blooms=w.value("blooms");
  const turn=w.value("turn")+1;
  const made=dew>=cost && sun>=cost;
  if(made) {
    dew-=cost;
    sun-=cost;
    blooms++;
    w.set("blooms",blooms);
    w.effect("sparks",{x:(lane-1)*w.value("spacing"),y:1.55,z:.4},{x:0,y:1,z:0});
  }
  w.set("dew",dew);
  w.set("sun",sun);
  w.set("turn",turn);
  const left=w.value("limit")-turn;
  const won=blooms>=w.value("target");
  if(won || !left) {
    w.sound(won?"morning":"night");
    const score=100*blooms+left*10+dew+sun;
    w.report(won?"won":"lost",score);
    return (won?"GARDEN AWAKE":"DAWN ARRIVED")+"   SCORE "+score;
  } else if(made) {
    w.set("draft",1);
    w.sound("bloom");
  } else w.sound(id%3===0?"rain":id%3===1?"gold":"leaf");
}

function layout(w:World, lane:number, raised:boolean) {
  const age=w.tick-w.value("changed");
  const opening=w.value("draft") || w.value("played")>3;
  const animate=age<14 && (opening || w.value("slot")===lane);
  const angle=animate?1.38*(1-age/14)**2:0;
  const x=(lane-1)*w.value("spacing");
  const y=w.value("row")+(raised?.14:0)+(animate?.24*Math.sin(age*Math.PI/14):0);
  const card=face(w,lane);
  for(let id=0;id<6;id++) {
    const body=w.body(10+lane*6+id)!;
    const z=id===card?1.9*Math.sin(angle):-5;
    if(body.position.z!==z || body.position.y!==y || (id===card && (age<=15 || body.rotation.y!==0))) {
      body.place(x,y,z);
      body.turn(0,id===card?Math.sin(angle/2):0,0,id===card?Math.cos(angle/2):1);
    }
  }
}

rule("garden",w=>{
  if(!w.tick) w.music("glass",.28);
  const p=w.player(1);
  const done=w.outcome, draft=w.value("draft");
  let chosen=-1;
  for(let i=0;i<3;i++) {
    const key=["a","s","d"][i];
    const x=320+(i-1)*40*w.value("spacing");
    const id=face(w,i), gift=yieldOf(w,id);
    const caption=(gift.dew?"+"+gift.dew+" DEW":"")+(gift.sun&&gift.dew?" ":"")+
      (gift.sun?"+"+gift.sun+" SUN":"");
    const inside=Math.abs(p.value("pointer_x")-x)<=71 && p.value("pointer_y")>=87 && p.value("pointer_y")<283;
    const click=w.button("pick"+i,key+" "+caption,{x:x-96,y:283,width:192,height:25});
    const tap=inside && (p.held("pointer_click") || p.pressed("pointer_down"));
    if(chosen<0 && (click || tap || p.pressed("slot"+i))) chosen=i;
    layout(w,i,!done && inside);
  }
  const left=w.value("limit")-w.value("turn");
  let label=done?(done.result==="won"?"GARDEN AWAKE":"DAWN ARRIVED")+"   SCORE "+done.score:
    draft?"DRAFT A CARD   /   FREE PICK":w.value("cost")+" DEW + "+w.value("cost")+" SUN = 1 BLOOM";

  if(!done && p.pressed("reset")) {
    w.set("reset",1);
    return;
  }
  if(!done && left && chosen>=0 && w.tick-w.value("changed")>=14) {
    const verdict=choose(w,chosen);
    if(verdict) label=verdict;
  }
  w.button("hint",label,{x:103,y:322,width:434,height:26});
});
