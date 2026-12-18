"""Measure the settling weapons and the frontal space vacated by a Warden."""
import json
from pathlib import Path
from subprocess import check_output
import numpy as np
import cast
from shape import BUILD, vertices, surface

cast.build(BUILD)
src=Path('src/cast/cast.ts').read_text()+"""
const groups=[]
for(const kind of ['diver','thrall','warden','pike','smith','cantor']){
  const cases=kind==='warden'?[['idle',0],['torn',.65],['strike',.58],['bash',.47],['broken',.6]]:[['idle',0]]
  for(const [prior,moment] of cases){
    const bones={}
    const w={tick:180,body(index){return bones[index-1000]??={
      place(x,y,z){this.position={x,y,z}},
      turn(x,y,z,w){this.rotation={x,y,z,w}}
    }}}
    const base={id:1000,kind,x:0,y:0,z:0,yaw:0,vx:0,vz:0,speed:0,lean:0,phase:1,gait:0}
    castPose(w,{...base,action:prior,t:moment})
    const poses=[]
    for(let i=0;i<=88;i++){
      castPose(w,{...base,action:'dead',t:i/88})
      const out={}
      for(const [k,{position:p,rotation:q}] of Object.entries(bones)){
        out[k]=[p.x,p.y,p.z,q.x,q.y,q.z,q.w]
      }
      poses.push(out)
      w.tick++
    }
    groups.push({kind,prior,poses})
  }
}
process.stdout.write(JSON.stringify(groups))
"""
groups=json.loads(check_output(['node','--input-type=module-typescript'],input=src,text=True))
for group in groups:
    kind=group['kind']
    prior=group['prior']
    def points(k):
        rows=np.array([p[str(k)] for p in group['poses']])
        return surface(rows,vertices(dict(cast.parts(kind))[k]))
    low=points(11)[-1,:,1].min()
    print(f'{kind:8} from {prior:6} weapon minimum {low:+.3f} m')
    assert -.01<low<.06
    if kind!='warden':
        continue
    # Character centre separation while upright is .925 m. Inspect the
    # centreline after the short blend from an interrupted attack finishes.
    # Hand tools can leave this area via their outer edges as the arm falls.
    front={}
    for k in (0,1,2,9,10,12,13,14):
        pts=points(k)[13:44]
        corridor=(np.abs(pts[:,:,0])<.24)&(pts[:,:,1]>.58)
        front[k]=np.max(-pts[:,:,2],where=corridor,initial=0)
    torso=max(front[k] for k in (0,1,2))
    gear=max(front[k] for k in (9,10,12,13,14))
    print(f'  forward extent at chest level, t=.15 to .49, torso {torso:.3f} m, arms and shield {gear:.3f} m')
    assert torso<.41 and gear<.702
    heel=points(14)[-1,:,1].min()
    assert -.01<heel<.04
