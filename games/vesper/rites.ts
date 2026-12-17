// Combat effects only. Danger is scarlet, player gestures are gold, and
// evasion, healing and regained composure use blue-white light.
type RiteDraw = (model:string,p:Vec3,q:Quat,brightness?:number)=>void;
const riteBursts=["arc","arc_high","burst","strike","evade","dodge","heal","hurt",
                  "release","thorn","smash","wave","pillar"];

// Ground marks use the same sloping slabs as the actors. A broken edge
// leaves the floor visible, including the direction a drop points into.
function riteFloor(g:Frame,draw:RiteDraw,name:string,p:Place,angle:number,h:number) {
  for(const a of g.area.ground) {
    if(p.x<a[0]||p.z<a[1]||p.x>a[2]||p.z>a[3])continue;
    const slope=(a[5]-a[4])/(a[3]-a[1]);
    const y=a[4]+slope*(p.z-a[1]);
    if(Math.abs(y-p.y)>1.7||!free(g,p.x,p.z,y,0))return;
    // At high water the painted signal rides above the highest wave.
    const surface=g.s.stage===3?Math.max(-1.9,y):y;
    draw(name,vec(p.x,surface+h,p.z),canMul(canEuler(-Math.atan(surface>y?0:slope)),canEuler(0,angle)));
    return;
  }
}
function riteRim(g:Frame,draw:RiteDraw,p:Place,r:number,yaw:number,arc:number,lift:number,
                 source?:Place) {
  const count=Math.max(4,Math.ceil(2*arc*r/1.211));
  for(let k=0;k<count;k++){
    const a=yaw+arc*(2*(k+.5)/count-1);
    const mark=relative(p,a,0,0,r);
    if(source && !clear(g,source,mark))continue;
    riteFloor(g,draw,"rim",mark,a,lift);
  }
}

// Forecast just the remaining committed drive. Steering and crowd settling
// can change the origin on the next tick, so sample the live actor each time.
function riteLanding(g:Frame,f:Agent,i:number,left:number) {
  const dst=copyPoint(f), kind=g.area.enemies[i].kind, boss=kind==="cantor";
  const name=moves[f.move].name;
  const speed=name==="leap"?8.35:name==="sweep"?(boss?3.5:2.3):(boss?5.4:3.42);
  const steps=Math.min(name==="leap"?20:16,left-(name==="slam"?1:0));
  const dx=-Math.sin(f.yaw)*speed/60, dz=-Math.cos(f.yaw)*speed/60;
  for(let k=0;k<steps;k++)walkBy(g,dst,dx,dz,foeSize[kind]);
  return dst;
}
function riteRain(g:Frame,draw:RiteDraw,f:Agent,left:number,boss:boolean) {
  const r=moves[f.move].reach;
  for(let j=0;j<(boss?6:1);j++){
    // The central strike comes first, then three staggered pairs/singles.
    const until=left+(j===0?0:34+Math.floor((j-1)/2)*10);
    if(until<0||(j>0&&until>72))continue;
    const p=strikePoint(f,j);
    p.y=ground(g.area,p.x,p.z);
    if(!free(g,p.x,p.z,p.y,0))continue;
    // A satellite can still turn with the Cantor after the centre has
    // stopped tracking the player. Reserve the lock for fixed targets.
    const committed=left<=(j===0?(boss?69:52):31);
    const beat=1-ease(until/44);
    const turn=.031*f.age+3.06*beat+j;
    riteRim(g,draw,p,r,.026*g.s.clock,Math.PI,.04);
    riteFloor(g,draw,"sigil",p,-turn,.046);
    if(committed) {
      draw("lock",above(p,.04),canEuler(0,turn*2.08));
      // Three pointers close on the sigil in the last second of each
      // independent cast. The strike radius itself remains stationary.
      for(let k=0;k<3;k++){
        const a=turn*.61+k*TAU/3;
        const inner=.184+(r-.471)*ease(until/63);
        riteFloor(g,draw,"arrow",relative(p,a,0,0,inner),a+Math.PI,.083);
      }
    }
    if(until>0&&until<=43)draw("shower",above(p,5.63*ease(until/43)),canEuler(0,turn));
  }
}
function riteThreat(g:Frame,draw:RiteDraw,f:Agent,i:number) {
  const card=moves[f.move], left=card.impact-f.age;
  const boss=g.area.enemies[i].kind==="cantor";
  if(left>1&&(card.name==="rain"||card.name==="slam")) {
    // The palms are from the most recently committed pose. The hazard
    // remains driven by the current attack clock and the actual mark.
    const hand=boss?310:10002+i*100;
    for(let j=0;j<2;j++) {
      const p=g.w.body(hand+j)!.position;
      if(Math.abs(p.y-f.y)<7 && dist(p,f)<4.8)
        draw("charge",p,canEuler(.43*f.age,.12*f.age,j*.9+.08*left));
    }
  }
  if(card.name==="rain") {
    riteRain(g,draw,f,left,boss);
    return;
  }
  if(f.move===9 && left<=-9 && left>=-39){
    // Both lips of the advancing band are dangerous. Inside the first
    // and outside the second are the two traversable sides of the wave.
    const radius=1.2+(-left-9)*.26;
    riteRim(g,draw,f,radius-.39,-.04*left,Math.PI,.065,f);
    riteRim(g,draw,f,radius+.39,.061*left,Math.PI,.115,f);
    for(let n=0;n<16;n++){
      const a=TAU*n/16+.039*left;
      const p=relative(f,a,0,0,radius);
      if(clear(g,f,p))riteFloor(g,draw,"crest",p,a,.094+.047*Math.sin(n+left*.54));
    }
  }
  if(left>=0) {
    const dst=riteLanding(g,f,i,left);
    const flash=1-ease(left/17);
    riteRim(g,draw,dst,card.reach,f.yaw,card.angle,.037+.047*flash,dst);
    const count=Math.ceil(card.reach/.89);
    for(let side=-1;side<=1;side+=2){
      const a=f.yaw+side*card.angle;
      for(let j=0;j<count;j++){
        const point=relative(dst,a,0,0,card.reach*(j+.551+.138*Math.sin(left*.27))/count);
        if(clear(g,dst,point))riteFloor(g,draw,"arrow",point,a,.05+.066*flash);
      }
    }
    const p=relative(dst,f.yaw,0,0,card.reach*.67);
    if(card.name==="slam"){
      riteRim(g,draw,p,boss?2.45:1.4,.039*left,Math.PI,.07,dst);
      riteFloor(g,draw,"sigil",p,.056*left,.046);
    }
    if(left<17 && clear(g,dst,p))riteFloor(g,draw,"lock",p,.21*left,.046);
  }
  if(card.name==="sweep"&&left<=4&&left>=-5) {
    const model=boss?"great":f.move===4?"large":"small";
    const heat=ease((5-left)/5)*ease((6+left)/6);
    draw(model,above(f,1.076+.037*left),canEuler(.071,f.yaw-.214*left,.082),heat);
  }
}

function ritePlayer(g:Frame,draw:RiteDraw) {
  const {w,s,hero:h}=g;
  if(h.hp<=0)return;
  const quick=h.mode===QUICK, heavy=h.mode===CHIME;
  const sign=h.combo%2===0?-1:1;
  const time=s.clock/60;
  if(quick||heavy||h.mode===TONIC) {
    const offset=h.age-(heavy?35:13);
    const swing=quick?6:9;
    if((quick||heavy)&&offset>=-swing&&offset<=swing) {
      const model=heavy?"heavy":h.combo===3?"final":"quick";
      const theta=h.yaw+sign*offset*.087;
      const pitch=heavy?.228-.023*offset:.04;
      const roll=(sign<0&&!heavy?Math.PI:0)+.07*Math.sin(offset*.321);
      const heat=1-ease(Math.abs(offset)/(swing+1));
      draw(model,above(h,1.096-.026*offset),canEuler(pitch,theta,roll),heat);
    }
    if(h.age<durations[h.mode]-7) {
      // The command buffer exposes the most recent committed wrist poses.
      for(let j=0;j<2;j++){
        if(quick && (j?1:-1)!==sign)continue;
        const wrist=w.body(j?125:115)!.position;
        const p=relative(wrist,h.yaw,0,0,.074);
        draw("hand",p,canEuler(.48*time,5.74*time+j,.37*Math.sin(5.1*time)));
      }
    }
  }
  const health=h.hp/maxHealth(s);
  if(health<.316) {
    const beat=s.clock%57;
    if(beat<14 || (beat>=21&&beat<29)){
      draw("pulse",relative(h,h.yaw,0,1.203+.079*Math.sin(beat*.27),-.072),
           canEuler(.068,7*time,.29));
    }
  }
}

// Events are recorded once, including events on a frame that kills or
// interrupts an attacker. Their visible decay continues through hit stop.
function riteFlash(g:Frame,draw:RiteDraw,kind:string,p:Place,yaw:number,power:number,age:number) {
  const spin=.303*age+yaw, u=age/24;
  if(kind==="pillar"){
    if(age<18) {
      const base=-.113-6.047*(1-ease(age/4))-8.91*ease((age-7)/11);
      draw("pillar",above(p,base),canEuler(0,-spin));
    }
    if(age<6)draw("swell",p,canEuler(.061,spin),1-ease(age/6));
    draw("shower",above(p,2.1*u),canEuler(0,spin));
  }else if(kind==="evade"||kind==="dodge"||kind==="heal"){
    if(kind!=="evade"&&age<9)draw("frost",p,canEuler(0,spin,age*.17),1-ease(age/9));
    if(kind!=="evade"||age<9)
      draw("grace",above(p,(kind==="heal"?1.5:.372)*u),canEuler(.149,spin,.34),
           1-ease(kind==="evade"?age/9:u));
  }else if(kind==="strike"||kind==="arc"||kind==="arc_high"){
    const duration=power>=1.5?8:5;
    if(age<duration)draw("gold",p,canEuler(.18*age,spin,.23*age),1-ease(age/duration));
    if(kind==="strike"&&age<15)
      draw("ash",above(p,.27+.97*u-2.06*u*u),canEuler(.177,yaw+.071*age));
  }else if(kind==="burst"){
    if(g.s.film===REVEAL){
      draw("swell",p,canEuler(1.37,spin,.11),1-ease(u));
      draw("ash",above(p,.51*u),canEuler(-.382,spin));
    }else{
      // The contact is at the wrists. Centre the larger circle on the
      // caster, preserving the position on the exact frame of the strike.
      if(power>1.5&&age<16)draw("chorus",relative(p,yaw,0,-.36*u,-.53),canEuler(.06,yaw+.031*age),1-ease(age/16));
      if(age<9)draw("gold",p,canEuler(-.17*age,spin),1-ease(age/9));
    }
  }else{
    if(age<7)draw("scar",p,canEuler(.09*age,spin),1-ease(age/7));
    if(kind==="smash"||kind==="wave") {
      if(age<12)draw("swell",p,canEuler(.031,spin),1-ease(age/12));
      draw("ash",above(p,.303+1.8*u-1.42*u*u),canEuler(.17,yaw+age*.061));
    }
    if(kind==="release"){
      draw("ash",above(p,1.1*u),canEuler(.27,spin*.5));
      draw("swell",above(p,.814*u),canEuler(.087,yaw+.089*age),1-ease(u));
    }
  }
}
function riteImpacts(g:Frame,draw:RiteDraw) {
  const w=g.w, clock=g.s.clock, capacity=w.value("rite_capacity");
  const next=w.value("rite_next");
  let added=0;
  for(const hit of g.hits) {
    const k=riteBursts.indexOf(hit.kind);
    if(k<0)continue;
    const p=hit.p, slot=(next+added++)%capacity, prefix="rite_"+slot+"_";
    w.set(prefix+"start",clock);
    w.set(prefix+"type",k);
    w.set(prefix+"x",p.x);w.set(prefix+"y",p.y);w.set(prefix+"z",p.z);
    w.set(prefix+"yaw",hit.yaw);w.set(prefix+"power",hit.amount);
    riteFlash(g,draw,hit.kind,p,hit.yaw,hit.amount,0);
    if(hit.kind!=="evade") {
      const dust=hit.kind==="release"||hit.kind==="smash"||hit.kind==="wave";
      const direction=vec(-.36*Math.sin(hit.yaw),.78,-.36*Math.cos(hit.yaw));
      if(g.s.stage===3 && hit.kind==="smash" && p.y< -1.84) {
        const splash=vec(p.x,-1.908,p.z);
        w.effect("spray",splash,vec(direction.x,1.45,direction.z));
        w.soundAt("splash",splash,.759);
      } else w.effect(dust?"dust":"sparks",p,direction);
    }
  }
  if(added)w.set("rite_next",(next+added)%capacity);
  // Current contacts are already on screen. Read older ones from newest
  // to oldest, excluding the slots replaced by this tick's commands.
  for(let j=1;j<=capacity-added;j++){
    const slot=(next+capacity-j)%capacity;
    const prefix="rite_"+slot+"_", start=w.value(prefix+"start");
    const age=clock-start;
    if(start===0||age<=0||age>=24)continue;
    const p=vec(w.value(prefix+"x"),w.value(prefix+"y"),w.value(prefix+"z"));
    riteFlash(g,draw,riteBursts[w.value(prefix+"type")],p,w.value(prefix+"yaw"),w.value(prefix+"power"),age);
  }
}

function rites(g:Frame) {
  const {w,s,hero:h}=g;
  if(s.paused)return;
  const banks:Record<string,{next:number,end:number}>={};
  const base=w.value("rite_rim"), words=w.value("rite_words");
  const visible:number[]=[];
  for(let j=0;j<words;j++)visible.push(0);
  const draw:RiteDraw=(name,p,q,brightness)=>{
    const bank=banks[name]??={next:w.value("rite_"+name),end:w.value("rite_"+name+"_end")};
    if(bank.next>=bank.end)return;
    const id=bank.next++, part=w.body(id)!;
    if(brightness!==undefined)w.set("spark_"+id,brightness);
    part.place(p.x,p.y,p.z);
    part.turn(q.x,q.y,q.z,q.w);
    visible[Math.floor((id-base)/24)]|=1<<((id-base)%24);
  };
  if(!s.film&&h.hp>0) {
    ritePlayer(g,draw);
    for(let i=0;i<g.foes.length;i++){
      const f=g.foes[i];
      if(f.hp>0&&f.mode===RITE)riteThreat(g,draw,f,i);
    }
  }
  riteImpacts(g,draw);
  // Retire only the links that just left the scene. Resting effects do
  // not enqueue hundreds of redundant transforms on a quiet frame.
  for(let j=0;j<words;j++){
    const key="rite_mask"+j, old=w.value(key);
    if(old===visible[j])continue;
    w.set(key,visible[j]);
    const hide=old&~visible[j];
    if(hide)for(let k=0;k<24;k++){
      if(hide&(1<<k))w.body(base+j*24+k)!.place(0,-97,0);
    }
  }
}
