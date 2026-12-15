// Pure one-tick flight dynamics. The caller owns all state and input.
// The course and the initial state are supplied by the level generator.
type Flight = ReturnType<typeof initial>
type Command = {steer:number, climb:number, brake:boolean, boost:boolean, launch:boolean}
function limit(x:number,a:number,b:number) { return Math.min(b,Math.max(a,x)) }
function timeLeft(f:Flight) { return deadline()+(f.crew===1 ? 420 : 0)-f.elapsed }
function step(s:Flight, cmd:Command) {
  const f={...s}
  if(f.end || (!cmd.launch && !s.elapsed)) return f
  f.elapsed++
  const thrust = cmd.boost && !cmd.brake && !s.locked
  f.heat = limit(s.heat+(thrust ? .53 : cmd.brake ? -.74 : s.locked ? -.245 : -.32),0,100)
  f.locked = Number(f.heat>=100 || (s.locked && f.heat>25))
  f.boost = Number(thrust)
  const target = cmd.brake ? 7 : thrust ? 23 : s.locked ? 6 : s.stun>0 ? 9 : 13
  f.speed += (target-s.speed)*.078
  f.stun = Math.max(0,s.stun-1)
  f.vx += (cmd.steer*9.2-s.vx)*.092
  f.vy += (cmd.climb*6.8-s.vy)*.107
  f.x = limit(s.x+f.vx/60,-7.42,7.42)
  f.y = limit(s.y+f.vy/60,1.15,8.35)
  if(Math.abs(f.x)===7.42) f.vx=0
  if(f.y===1.15 || f.y===8.35) f.vy=0
  f.range += f.speed/60
  let index=0
  for(const [d,x,y,kind] of course()) {
    index++
    // At most .384 m travel per step. Sweep through the whole depth of a solid.
    if(kind===2) {
      if(s.range<d && f.range>=d && ((f.x-x)/2.55)**2+((f.y-y)/2)**2<=1)
        f.crew=x<0 ? 1 : 2
      if(!s.crew && f.crew===2 && x>0) f.hull=Math.min(3,f.hull+1)
    } else if(!f.stun && f.range>=d-1.9 && s.range<=d+1.9 &&
       (kind===0 ? Math.abs(f.x-x)<2.57 : f.y>y-.35 && f.y<y+2.55)) {
      f.broken=index
      f.hull--
      f.stun=65
      f.speed=5
      f.boost=0
    }
  }
  if(f.hull<=0) f.end=2
  else if(f.range>pickup()+1 && !f.crew) f.end=3
  else if(timeLeft(f)<=0) f.end=4
  else if(f.range>=distance()) f.end=1
  return f
}
