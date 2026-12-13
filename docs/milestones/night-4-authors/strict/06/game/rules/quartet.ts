// A player-piano roll in beats, with zero-based columns from left to right.
const verse = [[0,0],[1,1],[2,2],[3,3],[4,0],[5,1],[6,2],[6.5,1],
               [8,0],[9,2],[10,3],[11,2],[12,0],[13,1],[14,2],[15,3]];
const finale = [[0,0],[1,1],[2,2],[3,3],[4,0],[5,2],[5.5,1],[6,3],
                [8,0],[8.5,1],[9,2],[10,3],[12,2],[13,1],[14,3],[15,0]];
const voices = ["drum","wood","bell","pipe"];
const centres = [260,362,464,566];
const messages = ["FOLLOW THE ROLL","PERFECT!","ON BEAT!","MISSED!","WRONG KEY","OFF BEAT","FASTER!"];
const footer = {x: 210, y: 322, width: 406, height: 26};

function put(w:World, id:number, x:number, y:number) {
  const part = w.body(id)!;
  const z = part.position.z;
  const scale = (24-z)/960;
  part.place((x-320)*scale,(180-y)*scale,z);
}
function angle(w:World,id:number,a:number) {
  w.body(id)!.turn(0,0,Math.sin(a/2),Math.cos(a/2));
}
function burst(w:World,x:number,y:number,good:boolean) {
  w.effect(good ? "sparks" : "dust",{x:(x-320)*23/960,y:(180-y)*23/960,z:1});
}

rule("perform", w => {
  const player = w.player(1);
  const x = player.value("pointer_x"), y = player.value("pointer_y");
  const click = player.held("pointer_click") && player.held("pointer_inside") &&
    x>=footer.x && y>=footer.y && x<footer.x+footer.width && y<footer.y+footer.height;
  const cue = player.pressed("conduct") || click;
  // 0 is the rehearsal, 1 is live, and 2 freezes the performance between notes.
  let mode = w.value("started");
  let end = w.value("curtain");
  const reset = cue && (end !== 0 || mode === 0);
  if (reset) {
    if (end !== 0) w.report("playing");
    end = 0;
    mode = 1;
  } else if (cue) mode = mode===1 ? 2 : 1;
  const live = mode===1 && end===0;
  const rehearse = mode===0;
  const t = reset ? 0 : w.value("playhead");
  const change = w.value("switch_at");
  const phase = t>=change ? 1 : 0;
  const speeds = [w.value("slow_speed"),w.value("fast_speed")];
  const beats = [w.value("slow_beat"),w.value("fast_beat")];
  const pulse = (t-(phase ? change : 0))/beats[phase];
  const rail = w.value("rail");
  const limit = w.value("limit");
  const lead = w.value("lead");
  const radius = w.value("radius");
  const resolved = reset ? [0,0] : [w.value("resolved_a"),w.value("resolved_b")];
  let hits = reset ? 0 : w.value("hits");
  let misses = reset ? 0 : w.value("misses");
  let streak = reset ? 0 : w.value("streak");
  let best = reset ? 0 : w.value("best");
  let perfect = reset ? 0 : w.value("perfect");
  let verdict = reset ? 0 : w.value("verdict");
  let hold = reset ? 0 : w.value("hold");
  const hammer = [0,0,0,0], light = [0,0,0,0], taps = [false,false,false,false];
  for (let i=0;i<voices.length;i++) {
    if (!reset) {
      hammer[i]=Math.max(0,w.value("hammer"+i)-Number(live||rehearse));
      light[i]=w.value("light"+i);
      if (live || rehearse) light[i]-=Math.sign(light[i]);
    }
    if ((live || rehearse) && player.pressed(voices[i])) {
      taps[i]=true;
      hammer[i]=12;
      w.sound(voices[i]);
      if (rehearse) {
        light[i]=10;
        burst(w,centres[i],rail,true);
      }
    }
  }
  if (live) {
    if (hold>0) hold--;
    if (hold===0) verdict=0;
    if (t===change) {verdict=6;hold=44;}
    if (pulse%1===0 && pulse<lead+16) w.sound("tick");
  }
  // Match the pressed lane independently in overlapping windows. A wrong
  // strike inside the window spends that note, so the expiry cannot charge it twice.
  const roll = [verse,finale];
  const slots = [0,0,0,0];
  const notes:{part:number,index:number,lane:number,dy:number}[]=[];
  for (let part=0;part<2;part++) {
    for (let j=0;j<roll[part].length;j++) {
      if ((resolved[part] & (1<<j))!==0) continue;
      const event=roll[part][j];
      const due=(part===0 ? 0 : change)+(lead+event[0])*beats[part];
      const dy=(t-due)*speeds[part];
      if (rail+dy>20) notes.push({part:part,index:j,lane:event[1],dy:dy});
    }
  }
  if (live) {
    let bad=false;
    for (const n of notes) {
      if (misses>=limit) break;
      if (n.dy>radius) {
        resolved[n.part]|=1<<n.index;
        misses++;
        verdict=3;hold=32;streak=0;bad=true;
        light[n.lane]=-14;
        burst(w,centres[n.lane],rail,false);
      } else if (n.dy>=-radius && taps[n.lane]) {
        taps[n.lane]=false;
        resolved[n.part]|=1<<n.index;
        hits++;streak++;best=Math.max(best,streak);
        const precise=Math.abs(n.dy)<=radius*.45;
        if (precise) perfect++;
        verdict=precise ? 1 : 2;hold=32;
        light[n.lane]=12;
        burst(w,centres[n.lane],rail,true);
      }
    }
    for (let i=0;i<4 && misses<limit;i++) {
      // A late tap while the same lane is still flashing red belongs to
      // the expired note. The hammer plays but it cannot cost a second miss.
      if (!taps[i] || light[i]<0) continue;
      misses++;streak=0;verdict=5;hold=32;bad=true;
      light[i]=-14;
      for (const n of notes) {
        if ((resolved[n.part] & (1<<n.index))!==0 || Math.abs(n.dy)>radius) continue;
        resolved[n.part]|=1<<n.index;
        verdict=4;
        light[n.lane]=-14;
        break;
      }
      burst(w,centres[i],rail,false);
    }
    if (bad) w.sound("clash");
    if (misses>=limit) {
      end=-1;
      w.sound("halt");
      w.report("lost",hits);
    } else if (t>=change+(lead+16)*beats[1]) {
      end=1;
      w.sound("bow");
      for (let i=0;i<4;i++) burst(w,centres[i],rail,true);
      w.report("won",hits);
    }
  }
  for (const n of notes) {
    if ((resolved[n.part] & (1<<n.index))!==0) continue;
    const id=1000+30*n.lane+5*slots[n.lane]++;
    const cx=centres[n.lane], cy=rail+n.dy;
    put(w,id,cx,cy);put(w,id+1,cx,cy);
    put(w,id+2,cx-24,cy);put(w,id+3,cx+24,cy);
  }
  for (let i=0;i<4;i++) {
    for (let j=slots[i];j<3;j++) {
      const id=1000+i*30+5*j;
      if (w.body(id)!.position.x<9) {
        for (let k=0;k<4;k++) put(w,id+k,735,80);
      }
    }
    const cx=centres[i];
    const a=1.48-.94*hammer[i]/12;
    const id=900+3*i;
    put(w,id,cx+31-17.5*Math.cos(a),303-17.5*Math.sin(a));
    angle(w,id,Math.PI/2-a);
    put(w,id+1,cx+31-35*Math.cos(a),303-35*Math.sin(a));
    put(w,840+i,light[i]>0||end>0 ? cx : 730,rail);
    put(w,850+i,light[i]<0||end<0 ? cx : 730,rail);
    put(w,830+i,misses>i ? 55+30*i : 730,301);
    w.set("light"+i,light[i]);
    w.set("hammer"+i,hammer[i]);
  }
  const clock = rehearse ? w.tick/beats[0] : pulse;
  const sad = end<0 || (verdict>=3 && verdict<=5 && hold>19);
  for (let i=0;i<2;i++) {
    angle(w,800+i,(i ? -1 : 1)*clock*Math.PI/6);
    put(w,810+i,sad ? 730 : 79+38*i,126);
    put(w,812+i,sad ? 79+38*i : 730,126);
  }
  const swing = sad ? -.74 : .1+.27*Math.cos(2*Math.PI*clock);
  put(w,820,151+27*Math.sin(swing),180-27*Math.cos(swing));
  angle(w,820,-swing);
  put(w,821,151+54*Math.sin(swing),180-54*Math.cos(swing));

  let caption = "SPACE TO START   TRY D F J K";
  if (end>0) caption = "WON! "+perfect+" PERFECT   SPACE REPLAY";
  else if (end<0) caption = "LOST! 4 MISSES   SPACE REPLAY";
  else if (mode===2) caption = "PAUSED   SPACE TO RESUME";
  else if (live) {
    const prompt = pulse<lead ? (phase===0 ? "READY " : "FASTER ")+Math.ceil(lead-pulse) : messages[verdict];
    caption=prompt+"  X"+streak+"  SPACE PAUSE";
  }
  w.button("transport",caption,footer);
  w.set("started",mode);
  w.set("curtain",end);
  w.set("playhead",live && !end ? t+1 : t);
  w.set("phrase",phase+1);
  w.set("bpm",3600/beats[phase]);
  w.set("hits",hits);w.set("misses",misses);
  w.set("streak",streak);w.set("best",best);
  w.set("perfect",perfect);
  w.set("verdict",verdict);w.set("hold",hold);
  w.set("resolved_a",resolved[0]);w.set("resolved_b",resolved[1]);
});
