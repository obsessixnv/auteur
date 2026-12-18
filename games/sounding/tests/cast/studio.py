"""Render turnarounds in the shipping renderer and selected sun and sky."""
from pathlib import Path
import math
import argparse
import subprocess as sp
import shutil
import json
import os
import cast
from castle.sky import LIGHTING
p=argparse.ArgumentParser()
p.add_argument('label')
p.add_argument('roles',nargs='*',default=['diver','thrall','warden','pike','ora'])
p.add_argument('-s','--size',default='1456x920')
p.add_argument('-r','--render',default='pbr')
p.add_argument('-a','--action',default='idle')
p.add_argument('-t','--times',default='0')
p.add_argument('-y','--yaw',type=float,default=0)
p.add_argument('--spin',type=float,default=0)
p.add_argument('--phase',type=int,default=1)
p.add_argument('--tick',type=int,default=1)
p.add_argument('--floor',type=float,default=.228)
p.add_argument('--distance',type=float,default=0)
p.add_argument('--height',type=float,default=0)
p.add_argument('--eye',type=float,default=0)
p.add_argument('--az',type=float,default=0)
p.add_argument('--x',type=float,default=0)
p.add_argument('--fov',type=float,default=31)
p.add_argument('--no-mist',action='store_true')
p.add_argument('--stride',type=float,default=0)
p.add_argument('--direction',type=float,default=0)
p.add_argument('--gait',type=float,default=0)
p.add_argument('--batch',action='store_true')
p.add_argument('--skip-build',action='store_true')
p.add_argument('--extra-light',type=float,default=0)
a=p.parse_args()
if any(int(t)%2 for t in a.size.split('x')): p.error('Use even film dimensions for the MP4 stream.')
root=Path('scratch/cast')
if not a.skip_build: cast.build(root)
model=root/'models'/'stone'/'windward.png'
if not model.exists():
    model.parent.mkdir(exist_ok=True,parents=True)
    shutil.copy2('scratch/castle/models/stone/windward.png',model)
scene=root/f'studio-{a.label}.world'
roles=a.roles
n=len(roles)
size=max(cast.SIZES[key] for key in roles)
gap=2.61 if n>1 else 0
dist=a.distance or max(4.09*size,gap*n*1.41)
focus=a.height or 1.01*size
az=math.radians(a.az)
lines=[s for s in LIGHTING if not a.no_mist or not s.startswith('world.mist')]
lines.extend([f'1.view {a.fov}',f'1.position {a.x+dist*math.sin(az)} {a.eye or focus+.27} {-dist*math.cos(az)}',f'1.target {a.x} {focus} 0',
       '2.body static','2.shape box 62 1 62','2.position 0 -.5 0',f'2.colour {a.floor} {a.floor} {a.floor}','2.roughness .421'])
if a.extra_light:
    lines.extend(['3.body static','3.collision off','3.shape ball .001','3.position -1 2.45 -1.26',f'3.light .58 .815 1 {a.extra_light} 4'])
timestamps=list(map(float,a.times.split(',')))
rules=['rule("turntable", w=>{',f'const ts={json.dumps(timestamps)}',f'const t=ts[w.tick%ts.length]']
for i,kind in enumerate(roles):
    x=gap*((n-1)*.5-i)
    body=1000+i*200
    yaw=math.radians(a.yaw)
    lines.extend(cast.figure(body,kind,x,0,0,yaw))
    q=math.radians(a.direction+a.yaw)
    rules.append('const stride%d=castStrideScale("%s",%f)'%(i,kind,a.stride))
    rules.append('castPose(w,{id:%d,kind:"%s",x:%f,y:0,z:0,yaw:%f+w.tick*%f,vx:%f,vz:%f,gait:%f+w.tick*%f/stride%d,gaitScale:stride%d,speed:%f,action:"%s",t,phase:%d,lean:0})'%(
        body,kind,x,yaw,math.radians(a.spin),math.sin(q)*a.stride,-math.cos(q)*a.stride,a.gait,a.stride/60,i,i,a.stride,a.action,a.phase))
rules.append('})')
scene.write_text('\n'.join(lines+['world.complete','']))
rule=root/f'rules-{a.label}'
rule.mkdir(exist_ok=True)
(rule/'show.ts').write_text('\n'.join(rules))
shutil.copy2(root/'rules'/'cast.ts',rule/'cast.ts')
end=max(len(timestamps),a.tick)
if a.batch:
    args=['run',str(scene),'--ticks',str(end),'--rules',str(rule),'--hashes',str(root/f'{a.label}.hashes')]
else:
    folder=Path('capture/cast')/a.label
    args=['film',str(scene),'--rules',str(rule),'--ticks',str(end),'--render',a.render,'--out',str(folder),'--size',a.size]
sp.run([os.environ['AUTEUR_ENGINE'],*args],check=True)
