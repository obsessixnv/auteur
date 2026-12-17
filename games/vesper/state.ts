// One scratch object per tick. Only explicitly named values persist across ticks.
interface Place { x:number; y:number; z:number }
interface FoeHome extends Place {
  kind:string; watch:number; seal:number; yaw:number; range:number; roam:number
}
interface Memory extends Place {
  name:string; kind:string; watch:number; seal:number; requires:number
}
interface Door extends Place { width:number; depth:number; side:boolean; need:number }
interface District {
  name:string; spawn:number[]; ground:number[][]; block:number[][]; posts:number[][]; enemies:FoeHome[];
  shrines:number[][]; memories:Memory[]; doors:Door[]; exit:number[]; props:Record<string,number>
}
interface State { [k:string]:number }
interface Agent extends State, Place {
  x:number; y:number; z:number; yaw:number; vx:number; vz:number; phase:number;
  hp:number; mode:number; age:number; lock:number; flash:number; guard:number; wait:number
}
interface Chime { name:string; p:Place; level:number }
interface Hit {
  p:Place; kind:string; yaw:number; amount:number
}
interface Frame {
  w:World; key:Player; area:District; s:State; hero:Agent; foes:Agent[];
  shot?:{eye:Place; focus:Place}
  sounds:Chime[]; hits:Hit[]; blocks:number[][]; newCheckpoint:boolean
}
const TAU=6.283185307179586;
const RAD=.017453292519943295;
const STOP=0, DASH=1, QUICK=2, CHIME=3, TONIC=4, STUNG=5, LOST=6, TOUCH=7;
const PARRY=8, RIPOSTE=9;
const PATROL=0, SEEK=1, RITE=2, STUN=3, FADING=4, MOLT=5, RECOVER=6;
const INTRO=1, BEGIN_BOSS=2, REVEAL=3, LAMENT=4, DAWN=5, RETURN=6, OPEN=7;
const aTimers=["guard","flash","wait"];
const sTimers=["shake","hush","message_age","grace","closing","perfect","reclaim","buffer_time",
  "echo_hold","charge_mark","chord","lock_grace","obituary","rest_delay","camera_relax","target_timer",
  "glance","grace_toll","reply"];
const duties=["idle","evade","light","heavy","heal","hurt","fall","channel","parry","light"];
const durations=[0,28,32,58,98,21,153,49,38,32];
const foePace:Record<string,number>={hound:3.85,votary:2.08,beadle:1.75,singer:1.64,cantor:2.7};
const foeSize:Record<string,number>={hound:.42,votary:.38,singer:.43,beadle:.65,cantor:1.37};
const foeStride:Record<string,number>={hound:2.8,votary:1.8,singer:2.6,beadle:2.4,cantor:5.2};

function vec(x:number,y:number,z:number):Place { return {x,y,z} }
function copyPoint(p:Place):Place { return vec(p.x,p.y,p.z) }
function above(p:Place,h:number):Place { return vec(p.x,p.y+h,p.z) }
function xyz(a:number[]):Place { return vec(a[0],a[1],a[2]) }
function length2(x:number,z:number) { return Math.sqrt(x*x+z*z) }
function dist(a:Place,b:Place) { return length2(a.x-b.x,a.z-b.z) }
function sat(x:number,a=0,b=1) { return Math.min(b,Math.max(a,x)) }
function lerp(x:number,y:number,t:number) { return x+(y-x)*t }
function slide(a:Place,b:Place,t:number):Place {
  return vec(lerp(a.x,b.x,t),lerp(a.y,b.y,t),lerp(a.z,b.z,t));
}
function ease(t:number) { const u=sat(t); return u*u*(3-2*u) }
function wrap(a:number) { return a-TAU*Math.floor((a+Math.PI)/TAU) }
function direction(x:number,z:number) { return Math.atan2(-x,-z) }
function headingTo(a:Place,b:Place) { return direction(b.x-a.x,b.z-a.z) }
function turnHeading(a:number,b:number,limit:number) { return wrap(a+sat(wrap(b-a),-limit,limit)) }
function relative(p:Place,yaw:number,side:number,height:number,advance:number):Place {
  const c=Math.cos(yaw),s=Math.sin(yaw);
  return vec(p.x+side*c-advance*s,p.y+height,p.z-side*s-advance*c);
}
function follows(p:Place,q:Place,yaw:number,angle:number) {
  return Math.abs(wrap(headingTo(p,q)-yaw))<=angle;
}
function has(bits:number,flags:number) { return (bits&flags)===flags }
function ding(g:Frame,name:string,p:Place,level=1) {
  if(g.sounds.length<12)g.sounds.push({name,p:copyPoint(p),level:sat(level)});
}
function flare(g:Frame,kind:string,p:Place,yaw:number,amount=1) {
  if(g.hits.length<6)g.hits.push({kind,p:copyPoint(p),yaw,amount});
}
function rumble(s:State,frames:number) { s.shake=Math.max(s.shake,frames) }
function say(s:State,id:number,frames=175) { s.message=id; s.message_age=frames }
function reduce(s:State,fields:string[]) {
  for(const name of fields) if(s[name]>0) s[name]--;
}
function mode(a:Agent,n:number) { a.mode=n; a.age=0 }
function blink(g:Frame,film:number) { g.s.film=film;g.s.elapsed=0;g.s.message_age=0 }
function maxHealth(s:State) { return 120+lifePerRemnant*s.graces }
function heard(w:World,keys:string[],prefix="") {
  const result:State={};
  for(const k of keys)result[k]=w.value(prefix+k);
  return result;
}
function saveFields(w:World,values:State,keys:string[],prefix="") {
  for(const field of keys) {
    const key=prefix+field;
    if(w.value(key)!==values[field])w.set(key,values[field]);
  }
}
function beginFrame(w:World):Frame {
  const s=heard(w,ledger.scene);
  const area=areas[s.stage];
  const hero=heard(w,ledger.player) as Agent;
  const foes=area.enemies.map((_,i)=>heard(w,ledger.actor,"e"+i+"_") as Agent);
  const blocks=area.block.slice();
  for(let i=0;i<area.doors.length;i++) {
    const d=area.doors[i];
    if(s["open"+i]>.77)continue;
    const dx=.5*(d.side?d.depth:d.width);
    const dz=.5*(d.side?d.width:d.depth);
    blocks.push([d.x-dx,d.z-dz,d.x+dx,d.z+dz,d.y,d.y+9]);
  }
  return {w,s,hero,foes,area,key:w.player(1),sounds:[],hits:[],blocks,newCheckpoint:false};
}
function writeFrame(g:Frame) {
  saveFields(g.w,g.s,ledger.scene);
  saveFields(g.w,g.hero,ledger.player);
  g.foes.forEach((f,i)=>saveFields(g.w,f,ledger.actor,"e"+i+"_"));
}
