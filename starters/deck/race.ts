// A hand has four face-up cards and a three-card queue. The last play
// before the pit stop also decides which slot receives the new part.
const NITRO = 8;
const HEAT_LIMIT = 5;
const PACE = [4,5,4,4,5,4,5,5,5];
const BENDS = [0,1,0,1,0,0,1,1,0];
const PIT = 4;
const PARTS = ["COAST","REV","APEX","TOW","NITRO","ICE"];

function draft(lead:number):boolean {
  return lead<0 && lead>=-3;
}

function forecast(w:World,card:number) {
  const close=draft(w.value("lead"));
  const bend=BENDS[w.value("sector")];
  const base=[3,6,bend?6:2,3,NITRO,4][card];
  const bonus=close ? (card===3?4:1) : 0;
  const delta=[-2,2,0,1,3,-4][card];
  const heat=Math.max(0,w.value("heat")+delta);
  const hot=heat>HEAT_LIMIT;
  return {delta,hot,heat:hot?2:heat,speed:hot?1:base+bonus};
}

function race(w:World,slot:number):void {
  const sector=w.value("sector"),lead=w.value("lead");
  const card=w.value("card"+slot), play=forecast(w,card);
  const next=lead+play.speed-PACE[sector];
  const passed=lead<0 && next>0;
  const slip=draft(lead) && !play.hot;
  w.set("lead",next);
  w.set("previous",lead);
  w.set("speed",play.speed);
  w.set("heat",play.heat);
  w.set("sector",sector+1);
  w.set("leg",Math.min(PACE.length,sector+2));
  w.set("played",card);
  w.set("lane",slot);
  w.set("pace",PACE[Math.min(sector+1,PACE.length-1)]);
  w.set("hot",Number(play.hot));
  w.set("drafted",Number(slip));
  if(play.hot) {
    w.set("stalls",w.value("stalls")+1);
    w.sound("boil");
  } else {
    w.sound(card===4?"turbo":slip?"whoosh":"rev");
    if(passed){
      w.set("passes",w.value("passes")+1);
      w.sound("passby");
    }
    if(card===3 && slip) w.set("tows",w.value("tows")+1);
    if(card===2 && BENDS[sector]) w.set("bends",w.value("bends")+1);
  }
  if(card>=4) w.set("uses",w.value("uses")+1);
  w.set("card"+slot,w.value("card4"));
  w.set("card4",w.value("card5"));
  w.set("card5",w.value("card6"));
  w.set("card6",card);
  if(sector+1===PIT) {
    w.set("pit",1);
    w.set("ready",1);
    w.sound("jack");
  }
  if(sector+1===PACE.length) w.set("flag",w.tick+1);
}

function decide(w:World,slot:number):void {
  w.set("decision",w.value("decision")+1);
  w.set("changed",w.tick);
  if(w.value("pit")){
    w.set("card"+w.value("lane"),4+slot);
    w.set("fitted",4+slot);
    w.set("pit",0);
    w.sound("fit");
  }else race(w,slot);
}
