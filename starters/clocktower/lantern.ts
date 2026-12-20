rule("lantern",w=>{
  if(w.value("stage")!==6)return;
  if(!w.tick){
    w.music("waltz",.56);
    w.ambience("valley",.32);
  }
  const amber=w.player(1),red=w.player(2);
  const leg=w.value("passes");
  // The tower uses the same keys to strike. Never cross with a key down.
  if(w.value("hold")===24){
    w.button("release",leg===3?"LAMP EARNED   RELEASE E AND ENTER":"DELIVERED   RELEASE E AND ENTER",
      {x:95,y:301,width:450,height:34});
    if(!amber.held("grab")&&!red.held("grab")){
      w.set("hold",0);
      if(leg===3)w.set("returned",1);
    }
    return;
  }
  if(amber.pressed("partner")&&!amber.held("grab")&&!red.held("grab")){
    w.set("returned",1);
    return;
  }
  const row=lanternRoute[leg],d=leg===1?-1:1;
  const dx=(amber.held("right")?2:0)-(amber.held("left")?2:0);
  const dy=(red.held("forward")?3:0)-(red.held("back")?3:0);
  const cart=w.value("cart"),hook=w.value("hook");
  let x=Math.max(-600,Math.min(600,cart+dx));
  let y=Math.max(-190,Math.min(145,hook+dy));
  let snag=false;
  // A gate arrests the cart at its face. While inside, the brass lips
  // limit the winch. Both operators can still reverse their controls.
  for(let k=0;k<2;k++){
    const post=d*(400*k-200);
    if(Math.abs(x-post)<=40 && Math.abs(y-row[k])>48){
      if(Math.abs(cart-post)<=40)y=Math.max(row[k]-48,Math.min(row[k]+48,y));
      else {x=cart;snag=true;}
    }
  }
  w.set("cart",x);
  w.set("hook",y);
  w.set("blocked",snag?1:0);
  if(snag&&!w.value("blocked")){
    w.set("snags",w.value("snags")+1);
    w.sound("miss");
    w.effect("sparks",{x:x/100,y:y/100,z:.4});
  }
  lanternRig(w,x/100,y/100,d,row,leg);
  const gate=x*d<=-160?0:x*d<=240?1:2;
  if(gate>w.value("gate"))w.sound("chime");
  const inReach=x*d>=575,delta=row[gate]-y;
  const level=Math.abs(delta)<=(gate===2?32:48);
  const ready=inReach&&level;
  const both=amber.held("grab")&&red.held("grab");
  const hold=ready&&both?w.value("hold")+1:0;
  if(hold>=24){
    w.set("passes",leg+1);
    w.set("hold",24);
    w.set("gate",0);
    w.sound(leg===2?"arrival":"stamp");
    w.effect("sparks",{x:x/100,y:y/100,z:.4});
    if(leg===2){
      w.set("lamps",w.value("lamps")+1);
    }else w.set(leg===0?"first_drop":"second_drop",1);
  }else{
    w.set("gate",gate);
    w.set("hold",hold);
  }
  const drive=d===1?"HOLD D   RIGHT":"HOLD A   LEFT";
  const lift=level?"RELEASE ARROWS":delta>0?"HOLD UP":"HOLD DOWN";
  w.button("run","LANTERN RUN   "+(leg+1)+" OF 3",{x:12,y:10,width:304,height:26});
  w.button("leave","B   SKIP TO BELLS",{x:379,y:10,width:249,height:26});
  const target=gate===2?"BASKET":"GATE "+(gate+1);
  const hint=snag?"SNAG   ADJUST HEIGHT TO PASS":ready?"HOLD TOGETHER   "+Math.floor(100*hold/24)+"%":
    level?target+"   HEIGHT OK":"RED   LINE UP WITH "+target;
  w.button("aim",hint,{x:115,y:279,width:410,height:25});
  w.button("cart","AMBER   "+(ready?"HOLD E":inReach?"RELEASE":drive),{x:12,y:312,width:301,height:32});
  w.button("hook","RED   "+(ready?"HOLD ENTER":lift),{x:327,y:312,width:301,height:32});
});
