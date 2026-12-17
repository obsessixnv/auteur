// The silver flash precedes contact by a third of a second. Only a
// sweep or a pounce can meet the forks. A falling strike breaks through.
const tellBefore=20, answerTime=42;
function canTurn(move:string) { return move==="sweep" || move==="leap" }
function parryWindow(age:number) { return age>=3 && age<=11 }

function parryEdge(g:Frame) {
  const {s,key}=g, pressure=key.value("parry_pull");
  const pull=!s.pulled && pressure>=550;
  if(pull)s.pulled=1;
  else if(pressure<=310)s.pulled=0;
  return !!pull||key.pressed("parry");
}

function turnBlow(g:Frame,i:number) {
  const {s,hero:h}=g,f=g.foes[i];
  if(h.mode!==PARRY||!parryWindow(h.age)||h.guard||h.hp<=0||s.reply)return false;
  if(!canTurn(moves[f.move].name)||!follows(h,f,h.yaw,1.14))return false;
  // The strike has already passed the normal reach, facing and wall
  // checks. Catch this attacker alone and give the player time to answer.
  mode(f,STUN);
  f.delay=f.broken=f.move>=5?76:65;
  f.breakage=0;f.wait=f.delay+9;f.break_resist=f.wait+24;
  h.aimed=i;h.guard=7;h.energy=sat(h.energy+12,0,100);
  s.echo=sat(s.echo+31,0,100);
  s.reply=answerTime;s.parries++;
  s.last_target=i;s.target_timer=140;s.glance=0;
  s.hush=4;
  rumble(s,8);
  return true;
}

function returnStep(g:Frame) {
  const {hero:h}=g;
  const f=g.foes[h.aimed];
  if(!f||f.hp<=0||h.age>13)return;
  h.yaw=turnHeading(h.yaw,headingTo(h,f),.31);
  // Cross only the gap the blade needs. Use the same swept steps as an
  // evade so a return can neither warp through a wall nor pass the foe.
  if(h.age>=2 && h.age<=12) {
    const radius=foeSize[g.area.enemies[h.aimed].kind];
    const gap=Math.max(0,dist(h,f)-radius-1.11);
    drive(g,h,h.yaw,Math.min(15,60*gap/(13-h.age)),.38);
  }
  if(h.age===13)strike(g,false,true);
}
