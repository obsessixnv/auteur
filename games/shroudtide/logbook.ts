// A Deck lasts one decision tick. Only the numeric world fields and posed
// bodies survive into the next one, including through a script reload.
type Place={x:number,y:number,z:number}
type FloorAt=(x:number,z:number)=>number
type Rect={x0:number,x1:number,z0:number,z1:number}
type Slab=Rect & {y0:number,y1:number,style:string}
type Pier=Rect & {h:number,style:string}
type Fixture=Pier & {x:number,z:number,yaw:number,slot:number,grip?:number[]}
type LockGate={x:number,z:number,w:number,key:number}
type Port={
  world:string,
  level:string,name:string,spawn:number[],exit:number[],floors:Slab[],walls:Pier[],fixtures:Fixture[],
  links:{a:number[],b:number[]}[],gates:LockGate[],rests:number[][],
  tools:[number,number,string,number][],spawnlist:number[][],veterans:number[]
}
type Row=Record<string,number> & Place
type Cue={name:string,at:Place,angle:number,amount:number,from:number}
type Deck={
  world:World,pad:Player,d:Row,map:Port,enemy:Row[],solid:Pier[],cues:Cue[],
  eye:Place,target:Place,
  hero?:{grip:Vec3,tip:Vec3,nozzle:Vec3,eyes:Vec3},
  widow?:{eyes:Vec3,tip:Vec3,hand:Vec3,core:Vec3},
  crew?:({tip:Place,ring:Place,eyes:Place}|undefined)[]
}
const pi=3.141592653589793
function bounded(n:number,a=0,b=1){return Math.max(a,Math.min(n,b))}
function curve(n:number) {const t=bounded(n);return t*t*(3-2*t)}
function pt(x:number,y:number,z:number):Place {return {x,y,z}}
function sum3(a:Vec3,b:Vec3,k=1){return pt(a.x+k*b.x,a.y+k*b.y,a.z+k*b.z)}
function towards(a:Vec3,b:Vec3,k:number){
  return pt(a.x+k*(b.x-a.x),a.y+k*(b.y-a.y),a.z+k*(b.z-a.z))
}
function offset(p:Vec3,yaw:number,side:number,rise:number,front:number){
  const u=Math.cos(yaw),v=Math.sin(yaw)
  return pt(p.x+side*u-front*v,p.y+rise,p.z-side*v-front*u)
}
function up(p:Vec3,y:number){return pt(p.x,p.y+y,p.z)}
function planGap(a:Vec3,b:Vec3){return Math.hypot(a.x-b.x,a.z-b.z)}
function bearing(a:Vec3,b:Vec3){return Math.atan2(a.x-b.x,a.z-b.z)}
function wrapAngle(a:number){return a-2*pi*Math.floor((a+pi)/(2*pi))}
function slew(a:number,b:number,speed:number){return wrapAngle(a+bounded(wrapAngle(b-a),-speed,speed))}
function inFront(a:Row,b:Vec3,angle:number){return Math.abs(wrapAngle(bearing(a,b)-a.yaw))<=angle}
function hasKey(d:Row,mask:number){return (d.flags&mask)===mask}
function fullLife(d:Row){return diverLife[d.carried&2?1:0]}
function readDeck(world:World):Deck {
  const values=(prefix:string,fields:string[])=>{
    const row:Row={x:0,y:0,z:0}
    for(const k of fields)row[k]=world.value(prefix+k)
    return row
  }
  const d=values("",names),map=maps[d.chapter]
  const enemy=map.spawnlist.map((_,i)=>values("foe"+i+"_",tags))
  const solid=map.walls.concat(map.fixtures)
  for(let i=0;i<map.gates.length;i++){
    const gate=map.gates[i],k="lift"+i
    d[k]=world.value(k)
    if(d[k]<.66)solid.push({x0:gate.x-gate.w*.5,x1:gate.x+gate.w*.5,
        z0:gate.z-.49,z1:gate.z+.49,h:5,style:"bars"})
  }
  const view=world.view(1)!
  return {world,pad:world.player(1),d,map,enemy,solid,cues:[],eye:view.position,target:view.target}
}
function saveDeck(g:Deck){
  function store(prefix:string,row:Row,keys:string[]){
    for(const k of keys) {
      const field=prefix+k
      if(row[k]!==g.world.value(field))g.world.set(field,row[k])
    }
  }
  store("",g.d,names)
  for(let i=0;i<g.enemy.length;i++)store("foe"+i+"_",g.enemy[i],tags)
  for(let i=0;i<g.map.gates.length;i++) {
    const k="lift"+i
    if(g.world.value(k)!==g.d[k])g.world.set(k,g.d[k])
  }
}
function note(g:Deck,name:string,p:Vec3,angle=0,amount=1,from=-1){
  g.cues.push({name,at:pt(p.x,p.y,p.z),angle,amount,from})
}
function notify(d:Row,n:number,t=145){d.toast=n;d.notice=t}
function elapse(row:Row,fields:string[]){
  for(const name of fields)if(row[name]>0)--row[name]
}
