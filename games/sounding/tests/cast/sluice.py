"""Measure the moving crossbar through the diver's actual glTF hand."""
import argparse
import json
from pathlib import Path
from subprocess import check_output
import numpy as np
import cast
from shape import BUILD, vertices, triangles, surface

PIVOT=np.array([0.,1.07,0.])
RADIUS=.0175
FACETS=10

def sample(source):
    # Include half ticks to exercise the approach, catch and withdrawal.
    code=source.read_text()+"""
const groups=[],history={},bodies={}
const w={
  tick:0,
  body(index){return bodies[index-1000]??={
    place(x,y,z){this.position={x,y,z}},
    turn(x,y,z,w){this.rotation={x,y,z,w}}
  }},
  value(key){return history[key]??-9999},
  set(key,v){history[key]=v}
}
for(let i=0;i<=190;i++) {
  w.tick=i
  const t=i/190
  castPose(w,{id:1000,kind:'diver',x:.275,y:0,z:1.068,yaw:0,vx:0,vz:0,gait:0,
       phase:1,lean:0,speed:0,action:'sluice',t})
  const parts={}
  for(const [k,{position:p,rotation:q}] of Object.entries(bodies)){
    parts[k]=[p.x,p.y,p.z,q.x,q.y,q.z,q.w]
  }
  groups.push([castSluiceAngle(t),parts])
}
process.stdout.write(JSON.stringify(groups))
"""
    rows=json.loads(check_output(['node','--input-type=module-typescript'],input=code,text=True))
    angle=np.array([r[0] for r in rows])
    parts={int(i):np.array([frame[1][i] for frame in rows]) for i in rows[0][1]}
    return angle,parts

def check_assembly(stone):
    # Check both scene meshes, including the ferrules on each side.
    for name in ['blue_handle_bronze','gold_handle_bronze']:
        model=(stone/name).resolve()
        p=vertices(model)
        for side in (-1,1):
            sel=p[np.abs(p[:,0]-.101*side)<.00001]
            rim=np.unique(sel,axis=0)
            assert len(rim)==FACETS,(model,len(rim))
            assert np.max(np.abs(rim[:,1:].mean(axis=0)-[.62,.27]))<.00001
            radius=np.linalg.norm(rim[:,1:]-[.62,.27],axis=1)
            assert np.max(abs(radius-RADIUS))<.00001
        print(f'{name} has a {RADIUS*2000:g} mm grip at the measured pivot offset')

def axis_distance(p,faces):
    # Project each hand triangle into YZ perpendicular to the bar. Find
    # the distance from the rod axis to that triangle, including its edges.
    tri=p[:,faces,1:]
    d=np.roll(tri,-1,axis=2)-tri
    length=np.einsum('ijkm,ijkm->ijk',d,d)
    t=np.clip(-np.einsum('ijkm,ijkm->ijk',d,tri)/np.maximum(1e-18,length),0.,1.)
    cross=d[:,:,:,0]*tri[:,:,:,1]-d[:,:,:,1]*tri[:,:,:,0]
    inside=((cross>0).all(axis=2)|(cross<0).all(axis=2)).any(axis=1)
    closest=np.linalg.norm(tri+d*t[:,:,:,None],axis=-1).min(axis=(1,2))
    closest[inside]=0
    return closest

def frame(model):
    return surface(model,np.eye(3))-model[:,None,:3]

def evaluate(source):
    angle,bones=sample(source)
    c,s=np.cos(angle),np.sin(angle)
    bar=PIVOT+np.column_stack([np.zeros(len(s)),.62*c-.27*s,.62*s+.27*c])
    assert np.max(angle[:58])==0 and .928<angle.max()<.95
    assert np.ptp(angle[161:])<1.e-10 and abs(angle[-1]-.906)<1.e-10
    assert abs(angle.argmax()/190-.753)<.009
    assert np.allclose(np.ptp(bar[:,1:],axis=0),[.47,.39],atol=.003)
    # The rod physically lies between the inscribed and circumscribed
    # circles. The glove must meet the smaller circle at every pull angle,
    # and remain within a soft leather allowance on the larger one.
    hold=slice(47,156)
    local=np.array([[.0244,-.034,0.]])
    path=surface(bones[14],local)[:,0]
    error=np.linalg.norm(path-bar,axis=1)
    assert error[hold].max()<1.e-10 and error[0]>.4 and error[-1]>.11
    hand=surface(bones[14],vertices('diver_offhand'))-bar[:,None,:]
    radius=axis_distance(hand,triangles('diver_offhand'))
    assert np.max(abs(hand[hold,:,0]))<.101
    assert radius[hold].max()<RADIUS*np.cos(np.pi/FACETS)
    assert radius.min()>RADIUS-.0018
    assert radius[0]>.35 and radius[-1]>.05
    print(f'{len(angle)} samples, {error[hold].max()*1000:.5f} mm grip drift, '
          f'at most {1000*(RADIUS-radius.min()):.3f} mm of compression')
    # No wrist reversal or elbow snap through the catch.
    for index in (2,9,10,11,12,13,14,16):
        q=bones[index][:,3:]
        dot=np.abs(np.sum(q[2:]*q[:-2],axis=1))
        assert np.min(dot)>np.cos(np.deg2rad(4)),(index,np.min(dot))
    agreement=(frame(bones[13])[:,1]*frame(bones[14])[:,1]).sum(axis=1)
    assert np.min(agreement)>np.cos(np.deg2rad(32))
    for k,size in ((12,.324),(13,.365)):
        lengths=np.linalg.norm(bones[k][:,:3]-bones[k+1][:,:3],axis=1)
        assert np.max(np.abs(lengths-size))<1.e-10
    for k,name in [(13,'lower_l'),(12,'upper_l'),(16,'shell_l'),(1,'harness'),
                   (2,'crown'),(11,'tool'),(5,'boot_r'),(8,'boot_l')]:
        p=surface(bones[k],vertices('diver_'+name))
        delta=p-bar[:,None,:]
        x=np.abs(delta[:,:,0])
        distance=np.linalg.norm(delta[:,:,1:],axis=-1)
        inner=np.min(distance,where=x<.102,initial=2.)-RADIUS
        profile=np.interp(x,[.101,.15,.45],[RADIUS,.106,.106])
        outer=np.min(distance-profile,where=(x>=.102)&(x<.45),initial=2.)
        assert min(inner,outer)>.002,(name,inner,outer)
        if k==13: print(f'Launcher clears the bar by at least {min(inner,outer)*1000:.1f} mm at sampled vertices')
        if k==11: assert p[:,:,1].min()>.05
        if k in (5,8):
            assert (np.abs(p[:,:,1].min(axis=1))<.007).all()
            assert p[:,:,2].min()>.675

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('source',type=Path,nargs='?',default='src/cast/cast.ts')
    parser.add_argument('--stone',type=Path,help='Optional exported models/stone folder with both handles')
    args=parser.parse_args()
    cast.build(BUILD)
    if args.stone: check_assembly(args.stone)
    evaluate(args.source)
