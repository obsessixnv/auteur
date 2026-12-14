// The same two players choose both axes. Disagree on an axis and it waits.
function sidestep(p:Player):number {
  const x=p.value("steer");
  return Math.sign(Number(p.held("right"))-Number(p.held("left"))+(Math.abs(x)>400?x:0));
}

function sidePrints(w:World,a:Player,b:Player,book:boolean,stopping:boolean):number[] {
  const past:number[]=[];
  for(let i=0;i<11;i++)past.push(w.value("side"+i));
  if(book) {
    const turn=!stopping && sidestep(a)===sidestep(b)?sidestep(a):0;
    const lane=cap(w.value("lane_offset")+turn,-8,8);
    if(lane!==w.value("lane_offset")) w.set("lane_offset",lane);
    past.unshift(lane*w.value("sidestep"));
    for(let i=0;i<11;i++) if(past[i]!==w.value("side"+i))w.set("side"+i,past[i]);
  }
  return past;
}

function routeHint(w:World,start:number,stop:number,fallback:string):string {
  const box=w.body(4)!, post=w.body(8181)!;
  const delta=post.position.z-box.position.z, x=box.position.x;
  if(w.touching(4,8181)){
    if(!w.value("bump")) w.soundAt("miss",box.position,.66);
    w.set("bump",w.value("bump")+1);
  }
  if(Math.abs(x)>w.value("drift")) w.set("drift",Math.abs(x));
  if(w.value("dropped") || stop)return fallback;
  if(!start)return "HOLD "+(w.value("solo")?"E":"E + ENTER")+"   THEN WALK";
  const lane=w.value("lane_offset");
  const solo=w.value("solo");
  if(delta>.5 && lane>-5) return (solo?"W+A":"W+A   UP+LEFT")+"   "+(5+lane)+" LEFT";
  if(delta>-.48) return (solo?"W":"W + UP")+"   WALK PAST POST";
  if(lane<0)return (solo?"W+D":"W+D   UP+RIGHT")+"   "+(-lane)+" RIGHT";
  if(lane>0)return (solo?"W+A":"W+A   UP+LEFT")+"   "+lane+" LEFT";
  return fallback;
}
