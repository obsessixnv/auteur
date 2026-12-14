// The gondola needs two calls and a chord on each half of its trip.
// The baton counts down three beats before each strike. Extra blows
// anywhere in that round force a retry on the next bar.
rule("board",w=>{
  if(w.value("stage")!==3)return;
  refrain(w);
  const call=[1,2,3,2,1,3];
  const played=w.value("played");
  const side=call[played];
  const a=w.player(1).pressed("fire"), b=w.player(2).pressed("fire");
  const tick=w.tick%90;
  const left=tick===0?0:w.value("west_call");
  const right=tick===0?0:w.value("east_call");
  const soon=tick>=45 && tick<=75;
  const first=a?(soon && !left?1:2):left;
  const second=b?(soon && !right?1:2):right;
  const signal=(code:number)=>code===1?"AMBER E":code===2?"RED ENTER":"BOTH";
  const flags=first+2*second;
  let prompt="";
  if(w.outcome) {
    prompt="HOME   "+w.outcome.score+" / 160";
  } else {
    w.set("west_call",first);
    w.set("east_call",second);
    if(tick===76){
      const correct=first<2 && second<2 && flags===side;
      w.set("last_bar",correct?1:-1);
      const n=played+(correct?1:0);
      if(correct){
        w.set("played",n);
        if(n===call.length && w.value("posted")===1) {
          w.sound("finish");
          w.set("sent",w.tick);
          w.report("won",100*w.value("posted")+10*n-w.value("errors"));
        }
      } else {
        w.set("errors",Math.min(99,w.value("errors")+1));
      }
    }
    const now=tick>76?(w.value("last_bar")>0?"GOOD":"RETRY"):
      tick<15?"3":tick<30?"2":tick<45?"1":"RING";
    prompt=(played+1)+"/6  "+signal(side)+"   "+now;
  }
  const elapsed=w.tick-w.value("sent");
  if(w.outcome && (elapsed===68 || elapsed===98)) w.sound("answer");
  const title=w.outcome ? (elapsed < 68 ? "LISTEN" : "TWO BELLS BACK FROM THE SUMMIT") : "RING TO SEND THE BELL HOME";
  w.button("station",title,{x:97,y:10,width:446,height:24});
  w.button("bar",prompt,{x:117,y:320,width:406,height:29});
});
