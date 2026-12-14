// A crossing that has already started can finish when the tide changes.
function openRoad(road:number,turn:number,tide:number):boolean {
  return ROADS[road].rise===null || turn<tide+ROADS[road].rise!;
}

function nextStop(road:number,at:number):number {
  const edge=ROADS[road];
  return edge.a===at?edge.b:edge.b===at?edge.a:-1;
}

function route(at:number,to:number,turn:number,tide:number):number {
  for(let i=0;i<ROADS.length;i++)
    if(nextStop(i,at)===to && openRoad(i,turn,tide)) return i;
  return -1;
}

// A home is reachable if we can pick up that resident AND get them to the
// pier before departure. Union over successful walks, including return trips.
// This does not claim that all reachable homes fit on a single walk.
function reachable(at:number,turn:number,tide:number,limit:number):number {
  let bits=at===0?1:0;
  if(turn<limit) {
    for(let i=0;i<ROADS.length;i++){
      const to=nextStop(i,at);
      if(to>=0 && openRoad(i,turn,tide)) bits|=reachable(to,turn+1,tide,limit);
    }
  }
  return bits?bits|(1<<at):0;
}

function count(bits:number):number {
  let total=0;
  for(let i=1;i<=4;i++) if(bits&(1<<i)) total++;
  return total;
}

function survey(w:World,at:number,turn:number,picked:number,aboard:number):void {
  const tide=w.value("tide"), limit=w.value("limit");
  if(limit<1 || limit>7 || !Number.isInteger(limit)) throw new Error("Use one to seven crossings");
  const possible=reachable(at,turn,tide,limit);
  let stranded=0;
  for(let i=0;i<5;i++){
    const bit=1<<i;
    const state=aboard&bit?3:picked&bit?(possible?2:0):possible&bit?1:0;
    w.set("home"+i,state);
    if(i>0 && !state) stranded++;
  }
  for(let i=0;i<ROADS.length;i++){
    const pass=openRoad(i,turn,tide);
    w.set(ROADS[i].key,Number(pass));
    if(!pass) {
      const deck=w.body(20+i)!;
      deck.place(deck.position.x,-1,deck.position.z);
    }
  }
  w.set("stranded",stranded);
  w.set("safe",count(aboard));
  // One crossing of advance warning. React to arrival, never to wall time.
  if(turn===tide-1) {
    w.soundAt("gong",w.body(21)!.position,.9);
    w.set("warning",turn);
  }
  if(turn===tide && w.value("warning")!==turn-1) w.set("silent",1);
}
