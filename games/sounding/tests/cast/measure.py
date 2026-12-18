"""Measure the occupied space of the fitted characters while standing and falling."""
import json
from pathlib import Path
from subprocess import check_output
import sys
import numpy as np
import cast
from shape import BUILD, vertices, surface

# Standing height used by the game and intended pursuit pace. The art includes
# several helms, crests and weapons protruding beyond the targetable body.
target = dict(diver=1.80, thrall=1.76, warden=2.04, pike=2.02,
              ora=2.70, smith=1.75, cantor=2.18)
pace = dict(diver=3.65, thrall=2.82, warden=1.68, pike=2.04,
            ora=2.47, smith=1.98, cantor=1.79)
assert set(target)==set(pace)==set(cast.KINDS)
cast.build(BUILD)
source=Path(sys.argv[1] if len(sys.argv)>1 else 'src/cast/cast.ts')
src=source.read_text()+'\nconst speeds='+json.dumps(pace)+"""
const groups=[]
for(const [kind,speed] of Object.entries(speeds)){
  const bones={},history={}
  const w={
    tick:0,
    body(index){return bones[index-1000]??={
      place(x,y,z){this.position={x,y,z}},
      turn(x,y,z,w){this.rotation={x,y,z,w}}
    }},
    value(key){return history[key]??-9999},
    set(key,v){history[key]=v}
  }
  const base={id:1000,kind,x:0,y:0,z:0,yaw:0,vx:0,vz:0,speed:0,lean:0,phase:1,gait:0}
  const poses=[]
  const n=kind==='ora'?105:88
  function pose(a){
    castPose(w,{...base,...a})
    const parts={}
    for(const [k,{position:p,rotation:q}] of Object.entries(bones)){
      parts[k]=[p.x,p.y,p.z,q.x,q.y,q.z,q.w]
    }
    poses.push(parts)
    w.tick++
  }
  for(let i=0;i<16;i++){
    w.tick=i*11
    pose({action:'idle',t:0})
  }
  for(let i=0;i<16;i++){
    const gait=i*2.32*castScale[kind]/16
    pose({action:'move',speed,vz:-speed,gait,gaitScale:castStrideScale(kind,speed),t:0})
  }
  for(let i=0;i<=n;i++){
    pose({action:kind==='ora'?'kneel':'dead',t:i/n})
  }
  groups.push({kind,n,poses})
}
process.stdout.write(JSON.stringify(groups))
"""
groups=json.loads(check_output(['node','--input-type=module-typescript'],input=src,text=True))
for group in groups:
    kind,n=group['kind'],group['n']
    scale=cast.SIZES[kind]
    # Include belt, harness and head. Add limbs and all accessories in
    # separate measurements so the mace, veil, and wheel remain visible.
    body={0,1,2}
    head={2,27}
    limbs={3,4,5,6,7,8,9,10,12,13,15,16}
    hi,lo,front={}, {}, {}
    for k,name in cast.parts(kind):
        rows=np.array([p[str(k)] for p in group['poses']])
        points=surface(rows,vertices(name))
        hi[k]=points[:,:,1].max(axis=1)
        lo[k]=points[:,:,1].min(axis=1)
        # A player approaching from in front at chest level. Ignore the first
        # .15 of the fall, while the interruption carries the previous action.
        band=points[32+round(n*.15):32+round(n*.49)+1]
        corridor=(np.abs(band[:,:,0])<.24)&(band[:,:,1]>.58)
        front[k]=np.max(-band[:,:,2],where=corridor,initial=0)
        del band,points
    def highest(indices):
        return np.maximum.reduce([hi[k] for k in indices if k in hi])
    idle=highest(head)[:16]
    walking=highest(head)[16:32]
    full=highest(hi.keys())[:16].max()
    chest=highest(body)[32:]
    limbs_at_rest=highest(limbs|body)[-1]
    widest=max(front[k] for k in body)
    print(f'{kind:8} head {idle.min():.3f}–{idle.max():.3f} m, walk {walking.min():.3f}–{walking.max():.3f} m, '
          f'with gear {full:.3f} m, target {target[kind]:.3f} m')
    print(f'  fall torso reach {widest:.3f} m, heights at .49/.72/1.0 '
          f'{chest[round(n*.49)]:.3f}/{chest[round(n*.72)]:.3f}/{chest[-1]:.3f} m, '
          f'with limbs {limbs_at_rest:.3f} m')
    print('  lowest parts',', '.join(f'{k} {lo[k][-1]:+.3f}' for k in sorted(lo,key=lambda k:lo[k][-1])[:6]))
    # Crested helmets can extend beyond the collision height. Keep the
    # moving head near the standing line, then verify the body clears the
    # centre lane as the separation radius diminishes.
    assert idle.min()>target[kind]-.14 and idle.max()<target[kind]+.22
    assert walking.min()>target[kind]-.21 and walking.max()<target[kind]+.22
    feet=np.minimum(lo[5],lo[8])
    assert np.abs(feet[:16]).max()<.013*scale
    assert -.015<min(row[-1] for row in lo.values())<.015
    assert min(row[32:].min() for row in lo.values())>-.045
    if kind=='ora':
        assert widest<.9 and 1.86<chest[-1]<2.19
        assert min(lo[k][-1] for k in (3,6))<.035
    else:
        assert widest<.18 and chest[round(n*.72)]<.67
        assert chest[-1]<.59 and limbs_at_rest<.81
