"""Verify the blade plant and the Keeper’s last gesture against the exported meshes."""
import json
from pathlib import Path
from subprocess import check_output
import sys
import numpy as np
from accord import axes, relief
from shape import BUILD, vertices, surface
import cast

def sample_last(source,start=0,phase=2):
    src=source.read_text()+'\nconst clock='+str(start)+',stage='+str(phase)+"""
const bodies={},history={},poses=[]
const w={
  tick:0,
  body(index){return bodies[index-5800]??={
    place(x,y,z){this.position={x,y,z}},
    turn(x,y,z,w){this.rotation={x,y,z,w}}
  }},
  value(key){return history[key]??-9999},
  set(key,v){history[key]=v}
}
for(let i=0;i<=253;i++) {
  w.tick=clock+i
  castPose(w,{id:5800,kind:'ora',x:0,y:0,z:0,yaw:0,vx:0,vz:0,gait:0,
       phase:stage,lean:0,speed:0,action:'farewell',t:i/253})
  const parts={}
  for(const [k,{position:p,rotation:q}] of Object.entries(bodies)){
    parts[k]=[p.x,p.y,p.z,q.x,q.y,q.z,q.w]
  }
  poses.push(parts)
}
process.stdout.write(JSON.stringify(poses))
"""
    poses=json.loads(check_output(['node','--input-type=module-typescript'],input=src,text=True))
    return {int(i):np.array([frame[i] for frame in poses]) for i in poses[0]}

def support(parts):
    # The silver bevel's lowest corner and both boot soles must stay
    # planted while the two knee plates carry the weight shift.
    for k,name in ((3,'thigh_r'),(6,'thigh_l'),(5,'boot_r'),(8,'boot_l'),(11,'tool')):
        pts=surface(parts[k],vertices('ora_'+name))
        y=pts[:,:,1].min(axis=1)
        assert np.max(abs(y))<.013,(name,y.min(),y.max())
        print(f'{name:8} clearance {y.min()*1000:.3f} through {y.max()*1000:.3f} mm')
        if k in (5,8,11):
            corner=pts[:,np.argmin(pts[0,:,1])]
            assert np.ptp(corner,axis=0).max()<1.e-6
            assert np.max(abs(y))<(.0008 if k==11 else .008)
            if k==11:
                assert np.max(abs(corner-[2.01291,.000396,-.32816]))<1.e-6

def gesture(parts):
    # The final clasp travels with the weapon. Project into the weapon
    # basis and verify that the two gloves have no relative drift.
    right=parts[11][:,:3]
    left=parts[14][:,:3]
    ref=axes(parts[11])
    glove=axes(parts[14])
    rel=np.einsum('ij,ikj->ik',left-right,ref)
    turn=np.einsum('ijk,imk->ijm',glove,ref)
    for project in (turn,rel):
        assert np.ptp(project[164:],axis=0).max()<1.e-9
    for bone,length in ((9,.324),(10,.365),(12,.324),(13,.365)):
        actual=np.linalg.norm(parts[bone+1][:,:3]-parts[bone][:,:3],axis=1)
        assert np.max(np.abs(actual-length*1.465))<1.e-9
    bend=np.rad2deg(np.arccos(np.clip(np.einsum('ij,ij->i',axes(parts[13])[:,1],glove[:,1]),-1,1)))
    assert np.max(bend)<49
    peak=0
    for k in (0,1,2,9,10,11,12,13,14,16):
        q=parts[k][:,3:]
        cosine=np.abs(np.einsum('ij,ij->i',q[1:],q[:-1]))
        peak=max(peak,2*np.degrees(np.arccos(np.clip(cosine,0,1))).max())
    assert peak<4.
    head=axes(parts[2])
    eyes=parts[2][:,:3]+.112*head[:,1]-.167*head[:,2]
    assert 1.59<eyes[0,1]<1.68 and np.min(eyes[78:115,1])>1.82 and eyes[-1,1]<1.58
    print(f'Wrist bend up to {bend.max():.2f}°, maximum turn per tick {peak:.2f}°')
    for i in [0,78,114,162,208,253]:
        print(f'{i:3} eye level {eyes[i,1]:.3f} m, forward {-eyes[i,2]:.3f} m')
    print('Last clasp centre in metres',np.round((left[-1]+right[-1])*.5,4))
    return rel[-1],turn[-1]

def pommel(parts):
    # The gate hook has two perpendicular counterweight rings. Check
    # every glove and cuff vertex against their circular tube envelopes.
    for k,name in ((13,'lower_l'),(14,'offhand')):
        model=np.unique(vertices('ora_'+name),axis=0)
        points=surface(parts[k],model)-parts[11][:,None,:3]
        local=np.einsum('ijk,imk->ijm',points,axes(parts[11]))/1.465
        x,y,z=np.moveaxis(local,2,0)
        saddle=np.hypot(x,np.hypot(y,z-.331)-.062).min()-.014
        counter=np.hypot(y,np.hypot(x,z-.408)-.041).min()-.009
        print(f'{name:8} vertex clearance from each ring {saddle*1465:.1f} and {counter*1465:.1f} mm')
        assert min(saddle,counter)*1.465>.004

def contact(parts):
    # On a 1 mm grid compare the glove with the upper surface of the
    # closed right hand on the haft. Check the wrist plate separately.
    def grid(k,name,i,side):
        points=surface(parts[k][i:i+1],vertices('ora_'+name))[0]
        return relief('ora_'+name,points-parts[11][i,:3],side)
    for i in [154,165,216,253]:
        base=grid(11,'tool',i,1)
        assert np.max(base+grid(13,'lower_l',i,-1))<0
        h=base+grid(14,'offhand',i,-1)
        depth=h.max()
        if i==154:
            assert depth<0
            continue
        area=(h>0).sum()
        assert 0<depth<3.25 and area>90,(i,depth,area)
        print(f'{i:3} overlap covers {area} mm² with {depth:.2f} mm compression')

def main():
    cast.build(BUILD)
    src=Path(sys.argv[1] if len(sys.argv)>1 else 'src/cast/cast.ts')
    first=sample_last(src)
    support(first)
    baseline=gesture(first)
    pommel(first)
    contact(first)
    other=sample_last(src,6941,1)
    support(other)
    for expected,actual in zip(baseline,gesture(other)):
        assert np.max(np.abs(actual-expected))<1.e-9
    pommel(other)

if __name__=='__main__': main()
