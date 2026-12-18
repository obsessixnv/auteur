
// Initial actor transforms. Run only on the editing machine during export.
const initial={}
for(let id=1000;id<10000;id+=200) {
  const block={}
  for(const kind of ['diver','thrall','warden','pike','ora','smith','cantor']) {
    const bones={}
    const world={tick:0,body(index){return {
      place(x,y,z){bones[index-id]=[x,y,z]},
      turn(x,y,z,w){bones[index-id].push(x,y,z,w)}
    }}}
    const action=kind==='diver'||kind==='ora'?'rise':'idle'
    castPose(world,{id,kind,x:0,y:0,z:0,yaw:0,vx:0,vz:0,speed:0,gait:0,lean:0,phase:1,action,t:0})
    block[kind]=bones
  }
  initial[id]=block
}
process.stdout.write(JSON.stringify(initial))
