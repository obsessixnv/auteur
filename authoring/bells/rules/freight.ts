// No joint joins either worker to the parcel. The two sets of elbows
// have to arrive together and keep the load level under gravity.
function freight(w:World) {
  const box=w.body(4)!, val=(n:string)=>w.value(n);
  const solo=val("solo");
  const a=w.player(1), b=solo ? a : w.player(2);
  if(a.pressed("retry")) {
    w.set("retry",1);
    return;
  }
  const together=a.held("grab") && b.held("grab");
  const departure=val("departure"), lane=val("lane");
  const t=w.tick;
  let start=val("lift_at");
  if(!start && together){
    start=t+1;
    w.set("lift_at",start);
    w.soundAt("stamp",box.position,.66);
  }
  const clock=start?t-start+1:0;
  const period=val("period"), ready=val("ready"), ahead=40;
  const time=clock-ready, u=(time+val("lead"))/period;
  const stride=val("stride");
  const signed=(p:Player)=>Math.sign(Number(p.held("forward"))-Number(p.held("back"))-
      (Math.abs(p.value("throttle"))>400?p.value("throttle"):0));
  const lead=signed(a), other=signed(b);
  let stop=val("lower_at");
  if(start&&!stop&&(letGo(a)||letGo(b))) {
    // Finish any step already under way and bring the trailing boot up.
    stop=ready+Math.max(0,Math.ceil((time+ahead)/period)+1)*period;
    w.set("lower_at",stop);
  }
  const newest=Math.floor((time+ahead)/period);
  let steps=val("steps");
  const past:number[]=[];
  for(let i=0;i<11;i++)past.push(val("print"+i));
  if(newest>=0&&(time+ahead)%period===0) {
    const take=!stop && lead===other?lead:0;
    steps+=take;
    if(take) {
      w.set("steps",steps);
      w.soundAt(steps%2===0?"d":"a",box.position,.085);
    }
    past.unshift(steps*stride);
    for(let i=0;i<11;i++) if(past[i]!==val("print"+i))w.set("print"+i,past[i]);
  }
  const finish=stop||clock+2*ready;
  const local={...w,tick:clock};
  function porter(base:number,x:number) {
    const posture=arms(local,base,x,finish);
    const s=Math.floor(u), at=6+((s%2+2)%2);
    const path:number[][]=[];
    for(let j=0;j<at+10;j++){
      const index=cap(newest-s+at+2-j,0,10);
      path.push([x,0,departure+past[index],0,0]);
    }
    follow(local,path,base,x,posture,undefined,at+u-s);
  }
  porter(0,-lane);
  porter(100,lane);
  const hands=(n:number)=>w.touching(4,n+24)||w.touching(4,n+34);
  const table=w.touching(4,5)&&w.touching(4,8);
  const up=(n:number)=>w.body(n+12)!.position.y>.64 &&
        rotate(w.body(n+10)!.rotation,v(0,1,0)).y>.77;
  const held=hands(0)&&hands(100);
  if(held && !table && !w.touching(4,2) && !w.touching(4,3)) {
    w.set("supported",val("supported")+1);
    if(!val("loaded")){
      w.set("loaded",1);
      w.soundAt("bell",box.position,.76);
    }
  }
  const travelling=held && Math.abs(box.velocity.z)>.1;
  if(travelling)w.set("walked",val("walked")+1);
  const settled=table && !hands(0) && !hands(100) && Math.hypot(box.velocity.x,
    box.velocity.y,box.velocity.z)<.06;
  const rest=settled?val("landed")+1:0;
  if(rest!==val("landed"))w.set("landed",rest);
  if(!val("dropped") && !val("delivered")) {
    if(box.position.y<.85||!up(0)||!up(100)||(stop && clock>stop+350 && !table)) {
      w.set("dropped",1);
      w.sound("miss");
    } else if(stop && rest>=45 && val("supported")>=480 && val("walked")>=300 && val("order")){
      w.set("posted",val("posted")+1);
      w.set("delivered",1);
      w.sound("finish");
      for(const x of [-.65,.65])w.effect("sparks",v(x,box.position.y,box.position.z));
    }
  }
  const gap=Math.round((w.body(5)!.position.z-.44-(departure+stride*steps))/stride);
  const label=!start?(solo?"HOLD E":"HOLD E + ENTER"):stop?"LOWERING":clock<ready-ahead?
        "LIFT TOGETHER":gap===0?"RELEASE ALL KEYS":gap>0?
        (solo?"W   ":"W + UP   ")+gap+" STEPS":(solo?"S   ":"S + DOWN   ")+(-gap)+" BACK";
  const action=(p:Player)=>!p.held("grab")?"OPEN":signed(p)>0?"WALK":signed(p)<0?"BACK":"HOLD";
  w.button("crew_a","1  "+action(a),{x:10,y:324,width:122,height:26});
  w.button("crew_b","2  "+action(b),{x:508,y:324,width:122,height:26});
  w.button("hint",val("dropped")?"DROPPED   R TO RETRY":label,{x:136,y:324,width:368,height:26});
  w.button("title","THE BELL   20 KG   R RETRY",{x:10,y:10,width:342,height:24});
  const f=ease((clock-20)/310), walk=ease((box.position.z-departure-.3)/4.48);
  const angle=.57+.65*f-.84*walk;
  w.view(90)!.look(v(4.2*Math.sin(angle),1.69+.66*f+.55*walk,
      box.position.z+4.2*Math.cos(angle)),v(0,1.02,box.position.z+.4));
}

rule("weather",w=>{
  if(w.value("stage")===1 && !w.tick) {
    w.music("waltz",.36);
    w.ambience("valley",.68);
  }
});

rule("freight",w=>{
  if(w.value("stage")===2)freight(w);
});
