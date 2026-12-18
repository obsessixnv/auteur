const rows=[]
for(const speed of [.35,1.1,1.62,2.4,3.12,3.65,5.85]){
  for(const [direction,grade] of [[0,0],[90,0],[180,0],[0,.21],[0,-.21]]){
    const yaw=direction*Math.PI/180
    const dx=Math.sin(yaw),dz=-Math.cos(yaw)
    const ground=(x,z)=>-z*grade
    for(let i=0;i<120;i++){
      const bones={}
      const gaitScale=castStrideScale('diver',speed,dx*speed)
      const s=i*2.32*gaitScale/120
      const w={tick:Math.floor(s*60/speed),body(index){return {
        place(x,y,z){bones[index-1000]=[x,y,z]},
        turn(x,y,z,w){bones[index-1000].push(x,y,z,w)}
      }}}
      castPose(w,{id:1000,kind:'diver',x:dx*s,y:ground(dx*s,dz*s),z:dz*s,yaw:0,vx:dx*speed,vz:dz*speed,speed,lean:0,action:'move',t:0,phase:1,gait:s/gaitScale,gaitScale,ground})
      rows.push({speed,direction,grade,i,bones})
    }
  }
}
process.stdout.write(JSON.stringify(rows))
