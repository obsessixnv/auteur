"""Measure the shared gesture against the actual gloves in the finished glTF."""
import json
from pathlib import Path
from subprocess import check_output
import sys
import numpy as np
import cast
from shape import BUILD, vertices, triangles, surface

def sample(source,heading,start,phase):
    # Physical clocks can differ between takes. Contact must be independent
    # of breathing, actor ID, world location, heading and the previous phase.
    params=json.dumps(dict(heading=heading,start=start,phase=phase))
    src=source.read_text()+'\nconst {heading,start,phase}='+params+"""
const groups=[]
for(const [id,kind] of [[1000,'diver'],[5800,'ora']]){
  const bodies={},history={},poses=[]
  const w={
    tick:start,
    body(index){return bodies[index-id]??={
      place(x,y,z){this.position={x,y,z}},
      turn(x,y,z,w){this.rotation={x,y,z,w}}
    }},
    value(key){return history[key]??-9999},
    set(key,v){history[key]=v}
  }
  const ora=kind==='ora'
  const fwd=ora?1.65:0
  const p={x:fwd*Math.sin(heading)+7.3,y:23,z:-fwd*Math.cos(heading)-49.7}
  for(let i=0;i<=300;i++) {
    w.tick=start+i
    const a=castPose(w,{id,kind,...p,yaw:heading+(ora?Math.PI:0),vx:0,vz:0,gait:0,
       phase,lean:0,speed:0,action:'accord',t:i/300})
    const parts={}
    for(const k of [2,3,6,11,12,13,14]){
      const {position:p,rotation:q}=bodies[k]
      parts[k]=[p.x,p.y,p.z,q.x,q.y,q.z,q.w]
    }
    poses.push(parts)
  }
  groups.push(poses)
}
process.stdout.write(JSON.stringify(groups))
"""
    poses=json.loads(check_output(['node','--input-type=module-typescript'],input=src,text=True))
    return [{int(i):np.array([frame[i] for frame in group]) for i in group[0]} for group in poses]

def axes(pose):
    return surface(pose,np.eye(3))-pose[:,None,:3]

def palm_frame(parts):
    # +Y points out of the diver's upturned palm. Express both models
    # in this basis to separate the travelling arc from relative motion.
    return axes(parts[14])[:,[2,0,1]]

def contact_check(d,o):
    rot=palm_frame(d)
    centre=d[14][:,:3]
    hold=slice(114,217) # t=.38 through .72, inclusive
    rel=np.einsum('ijk,ik->ij',rot,o[14][:,:3]-centre)
    turn=np.einsum('ijk,imk->ijm',axes(o[14]),rot)
    slide=np.ptp(rel[hold],axis=0).max()
    twist=np.ptp(turn[hold],axis=0).max()
    assert slide<1.e-9 and twist<1.e-9,(slide,twist)
    assert np.ptp(centre[hold,1])>.057
    assert min(np.linalg.norm(rel[[0,-1]],axis=1))>.72
    for actor,scale in ((d,1.),(o,1.465)):
        for bone,length in ((12,.324),(13,.365)):
            actual=np.linalg.norm(actor[bone+1][:,:3]-actor[bone][:,:3],axis=1)
            assert np.max(np.abs(actual-length*scale))<1.e-9
        for bone in (2,11,12,13,14):
            q=actor[bone][:,3:]
            da=np.abs(np.sum(q[1:]*q[:-1],axis=1))
            assert np.min(da)>.9988, (bone,np.min(da))
    return rel[hold][0],turn[hold][0]

def eyes(d,o):
    # The diver sights through the brass porthole. Ora's eyes are slightly
    # higher in her head. Both look at each other as the hands first meet.
    D,O=axes(d[2]),axes(o[2])
    visor=d[2][:,:3]+.078*D[:,1]-.183*D[:,2]
    face=o[2][:,:3]+.112*O[:,1]-.167*O[:,2]
    joined=(o[14][:,:3]+d[14][:,:3])*.5
    def error(a,b,direction,t0,t1):
        ray=b-a
        cosine=(ray*direction).sum(axis=1)/np.linalg.norm(ray,axis=1)
        return np.rad2deg(np.arccos(np.clip(cosine[round(t0*300):round(t1*300)+1],-1,1))).max()
    mutual=max(error(visor,face,-D[:,2],.34,.47),error(face,visor,-O[:,2],.34,.47))
    bowed=max(error(visor,joined,-D[:,2],.66,.72),error(face,joined,-O[:,2],.66,.72))
    print(f'Eye contact within {mutual:.2f}°, then heads bow to within {bowed:.2f}° of the clasp')
    assert mutual<4.2 and bowed<17.5

def floor(d,o):
    for actor,name in ((d,'diver'),(o,'ora')):
        pts=surface(actor[11],vertices(name+'_tool'))
        base=pts[:,:,1].min(axis=1)-23
        # The blade end stays on the outer side of the actor's root.
        model=vertices(name+'_tool')
        edge=pts[:,model[:,2]<model[:,2].min()+.01,2]
        assert np.min(edge)>-49.7 if name=='diver' else np.max(edge)<-51.35
        assert np.min(base)>-.002 and np.max(base)<.124,(name,base.min(),base.max())
        print(f'{name:6} weapon clears the floor by {base.min():.3f}–{base.max():.3f} m')
    for k,side in ((3,'r'),(6,'l')):
        pts=surface(o[k],vertices('ora_thigh_'+side))
        bed=pts[:,:,1].min(axis=1)-23
        assert np.max(bed)<.047 and np.min(bed)>-.034,(side,bed.min(),bed.max())

def relief(model,points,normal):
    """Project triangles on a millimetre grid along the shared palm normal."""
    # The region includes the entire diver glove and both wrist plates.
    p=points[:,[0,2,1]]*1000.
    p[:,:2]+=180
    depth=np.full((360,360),-np.inf)
    for a,b,c in p[triangles(model)]:
        u,v=b-a,c-a
        det=u[0]*v[1]-u[1]*v[0]
        if abs(det)<.00001: continue
        lo=np.maximum(0,np.ceil(np.minimum(np.minimum(a,b),c)[:2])).astype(int)
        hi=np.minimum(360,np.floor(np.maximum(np.maximum(a,b),c)[:2])+1).astype(int)
        if np.any(hi<=lo): continue
        x=np.arange(lo[0],hi[0])[:,None]-a[0]
        z=np.arange(lo[1],hi[1])[None,:]-a[1]
        alpha=(x*v[1]-z*v[0])/det
        beta=(z*u[0]-x*u[1])/det
        y=normal*(a[2]+alpha*u[2]+beta*v[2])
        dst=depth[lo[0]:hi[0],lo[1]:hi[1]]
        np.maximum(dst,y,out=dst,where=(alpha>=-1.e-7)&(beta>=-1.e-7)&(alpha+beta<=1.0000001))
    return depth

def fit(d,o):
    # The contact check proved the glove transform is constant throughout
    # the lift. The wrist guards move independently, so sample them again.
    glove=relief('diver_offhand',vertices('diver_offhand')[:,[2,0,1]],1)
    rot=palm_frame(d)
    def grid(actor,k,name,i,side):
        points=surface(actor[k][i:i+1],vertices(name))[0]
        return relief(name,(points-d[14][i,:3])@rot[i].T,side)
    keeper=grid(o,14,'ora_offhand',114,-1)
    pressure=glove+keeper
    depth=pressure.max()
    area=(pressure>0).sum()
    print(f'Gloves meet over {area} mm² with {depth:.2f} mm compression and no drift')
    assert .05<depth<3.1 and area>20,(depth,area)
    for i in (114,162,216):
        l=grid(d,13,'diver_lower_l',i,1)
        r=grid(o,13,'ora_lower_l',i,-1)
        assert np.max(keeper+l)<0 and np.max(glove+r)<0 and np.max(l+r)<0,i
    for i in (93,101,108,222,230,238):
        front=grid(o,14,'ora_offhand',i,-1)
        assert np.max(glove+front)<0,(i,np.max(glove+front))

def main():
    cast.build(BUILD)
    src=Path(sys.argv[1] if len(sys.argv)>1 else 'src/cast/cast.ts')
    first=sample(src,0,0,1)
    baseline=contact_check(*first)
    eyes(*first)
    floor(*first)
    fit(*first)
    for yaw,clock in ((.97,135),(2.749,453),(-1.964,6941)):
        cast_pair=sample(src,yaw,clock,2)
        alternate=contact_check(*cast_pair)
        for actual,expected in zip(alternate,baseline):
            assert np.max(np.abs(actual-expected))<1.e-9
        eyes(*cast_pair)

if __name__=='__main__': main()
