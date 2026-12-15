// Port has a low bell in the left ear. Starboard has a high bell in the right.
// The moment you light the beacon selects the tide. Replays use that same tide.
const tides = [
  ["ada", "ddaa", "addad"],
  ["dad", "aadd", "daada"],
  ["aad", "dada", "ddada"],
  ["dda", "adad", "aadad"],
];

function bar(w:World, name:string, text:string, x:number, y:number, width:number) {
  return w.button(name,text,{x,y,width,height:24});
}

function harbor(w:World, leg:number, since:number) {
  const sail = leg ? Math.min(1, (w.tick-since)/54) : 1;
  const travel = leg - 1 + sail*sail*(3-2*sail);
  w.body(10)!.place(-4.2 + 2.8*travel, -1.02+.055*Math.sin(w.tick*.065), 0);
  for (let i=0;i<2;i++) {
    w.body(11+i)!.place(i?5.86:-5.86,-1.34+.084*Math.sin(w.tick*.058+i*2),.2);
  }
}

rule("pilot", w=>{
  const p=w.player(1);
  let leg=w.value("leg"), wrong=w.value("wrong"), since=w.value("since");
  let chart=w.value("chart"), notes=w.value("notes"), sent=w.value("sent"), code=w.value("code");
  if (!w.tick) w.ambience("water",.45);
  if (w.outcome) {
    harbor(w,leg,since);
    bar(w,"result",w.outcome.result==="won"?"HOME IN PORT   "+w.outcome.score+" PTS":"FOG CLOSED THE HARBOR",118,18,404);
    bar(w,"exit","ESC   CLOSE",208,305,224);
    return;
  }
  const port=bar(w,"port","A   LOW LEFT",16,263,180);
  const star=bar(w,"starboard","HIGH RIGHT   D",444,263,180);
  const show=bar(w,"captions",notes?"V   HIDE NOTES":"V   SHOW NOTES",412,317,212);
  if (p.pressed("notes")||show) {
    notes=1-notes;
    w.set("notes",notes);
  }
  if (chart<0) {
    bar(w,"title","FOGLINE",204,17,232);
    bar(w,"goal","GUIDE THE BOAT   ECHO 3 CALLS",92,54,456);
    const begin=bar(w,"start","ENTER   HEAR THE FIRST CALL",16,317,380);
    harbor(w,0,since);
    if (p.pressed("start")||begin) {
      w.set("chart",Math.floor(w.tick/8)%tides.length);
      w.set("since",w.tick);
      w.sound("cast");
    }
    return;
  }
  const repeat=bar(w,"repeat","SPACE   REPLAY CALL",16,317,380);
  if (p.pressed("repeat")||repeat) {
    since=w.tick;
    code=sent=0;
    w.set("since",since);
    w.set("code",code);
    w.set("sent",sent);
    w.set("feedback",0);
    w.sound("cast");
  }
  const call=tides[chart][leg];
  const elapsed=w.tick-since;
  const beat=22, lead=32;
  const heard=Math.max(0,Math.min(call.length,1+Math.floor((elapsed-lead)/beat)));
  const ready=elapsed>=lead+beat*call.length;
  const feedback=w.value("feedback");
  const sideA=p.pressed("port")||port;
  const sideD=p.pressed("starboard")||star;
  if (!ready && elapsed>=lead && (elapsed-lead)%beat===0) {
    w.sound(call[heard-1]==="a"?"low":"high");
  }
  if (ready && elapsed===lead+beat*call.length) w.sound("turn");
  if (ready && sideA!==sideD) {
    // Defer all correctness feedback until the full answer is in.
    code=2*code+(sideD?1:0);
    sent++;
    if (sent===call.length) {
      let target=0;
      for(let i=0;i<call.length;i++) target=2*target+(call[i]==="d"?1:0);
      if (code===target) {
        leg++;
        w.set("leg",leg);
        w.set("feedback",1);
        if (leg===tides[chart].length) {
          w.sound("home");
          w.report("won",300-50*wrong);
        } else w.sound("safe");
      } else {
        wrong++;
        w.set("wrong",wrong);
        w.set("feedback",-1);
        if (wrong===3) {
          w.sound("fog");
          w.report("lost",leg*100);
        } else w.sound("miss");
      }
      w.set("since",w.tick);
      w.set("sent",0);
      w.set("code",0);
    } else {
      w.sound(sideD?"tap_high":"tap_low");
      w.set("sent",sent);
      w.set("code",code);
    }
  }
  harbor(w,w.value("leg"),since);
  bar(w,"legs","CALL "+(w.value("leg")+1)+" / 3",16,15,168);
  bar(w,"chances","LIVES "+(3-wrong),456,15,168);
  const prompt=sent===call.length ? (leg>w.value("leg")?"CLEAR":"MISSED") :
    elapsed>0 && elapsed<lead && feedback ? (feedback>0?"CLEAR   NEXT CALL":"MISSED   TRY AGAIN") :
    ready ? "REPEAT WITH A D   "+sent+"/"+call.length : "LISTEN   "+call.length+" BELLS";
  bar(w,"status",prompt,186,15,268);
  if (notes && heard>0) {
    let line="";
    for(let i=0;i<heard;i++) line+=(i?"  ":"")+(call[i]==="a"?"A":"D");
    bar(w,"score","CALL   "+line,144,54,352);
  }
});
