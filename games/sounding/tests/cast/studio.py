"""Render turnarounds in the shipping renderer and selected sun and sky."""
from pathlib import Path
import math
import argparse
import subprocess as sp
import shutil
import json
import os
import cast
from castle.sky import LIGHTING, prepare
p=argparse.ArgumentParser()
p.add_argument('label')
p.add_argument('roles',nargs='*',default=['diver','thrall','warden','pike','smith','cantor','ora'])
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
p.add_argument('--az',type=float)
p.add_argument('--x',type=float,default=0)
p.add_argument('--fov',type=float,default=31)
p.add_argument('--no-mist',action='store_true')
p.add_argument('--stride',type=float,default=0)
p.add_argument('--direction',type=float,default=0)
p.add_argument('--gait',type=float,default=0)
p.add_argument('--batch',action='store_true')
p.add_argument('--skip-build',action='store_true')
p.add_argument('--pose-file',type=Path)
p.add_argument('--stone',type=Path,help='Exported models/stone for the sluice demonstration')
p.add_argument('--gold',action='store_true',help='Use the gold handle for the sluice')
p.add_argument('--extra-light',type=float,default=0)
a=p.parse_args()
if any(int(t)%2 for t in a.size.split('x')): p.error('Use even film dimensions for the MP4 stream.')
root=Path('scratch/cast')
if not a.skip_build: cast.build(root)
prepare(root)
scene=root/f'studio-{a.label}.world'
roles=a.roles
n=len(roles)
lever=a.stone is not None
if lever and (roles!=['diver'] or a.action!='sluice' or a.spin or a.yaw):
    p.error('Use --stone with diver -a sluice. Rotate the camera with --az.')
pair=a.action=='accord' and n==2 and set(roles)=={'diver','ora'}
size=max(cast.SIZES[key] for key in roles)
gap=2.61 if n>1 else 0
if pair:
    distance,focus,side=3.2,1.36,106
elif lever:
    distance,focus,side=3.38,1.34,-86
else:
    distance,focus,side=max(4.09*size,gap*n*1.41),1.01*size,0
dist=a.distance or distance
focus=a.height or focus
az=math.radians(a.az if a.az is not None else side)
lines=[s for s in LIGHTING if not a.no_mist or not s.startswith('world.mist')]
lines.extend([f'1.view {a.fov}',f'1.position {a.x+dist*math.sin(az)} {a.eye or focus+.27} {-dist*math.cos(az)}',f'1.target {a.x} {focus} 0',
       '2.body static','2.shape box 62 1 62','2.position 0 -.5 0',f'2.colour {a.floor} {a.floor} {a.floor}','2.roughness .421'])
if a.extra_light:
    lines.extend(['3.body static','3.collision off','3.shape ball .001','3.position -1 2.45 -1.26',f'3.light .58 .815 1 {a.extra_light} 4'])
timestamps=list(map(float,a.times.split(',')))
rules=['rule("turntable", w=>{',f'const ts={json.dumps(timestamps)}',f'const t=ts[w.tick%ts.length]']
if lever:
    # Preserve the exported mounting hierarchy, so only the parent
    # rotates. The moving crossbar is part of the bronze casting.
    handle='gold_handle' if a.gold else 'blue_handle'
    sleeve=handle+('_grip_hot' if a.gold else '_grip_cold')
    bar=handle+'_bronze'
    for name in (sleeve,bar):
        model=a.stone/(name+'.gltf')
        gltf=json.loads(model.read_bytes())
        assets=[model,model.with_suffix('.recipe')]
        for layer in ('buffers','images'):
            assets.extend(a.stone/ref['uri'] for ref in gltf.get(layer,()))
        for file in assets:
            dst=root/'models'/'stone'/file.name
            if file.resolve()!=dst.resolve(): shutil.copy2(file,dst)
    tint='0.95 0.36 0.15' if a.gold else '0.53 0.81 0.94'
    light='3.192 .648 .138' if a.gold else '.402 2.34 3.42'
    lines.extend(['4.body static','4.shape ball .03','4.collision off','4.position 0 1.07 -.549',
                 f'4.model models/stone/{sleeve}.gltf',f'4.colour {tint}',f'4.emission {light}',
                 '5.mount 4','5.position 0 0 0',f'5.model models/stone/{bar}.gltf'])
    rules.extend(['const q=.5*castSluiceAngle(t)','w.body(4)!.turn(Math.sin(q),0,0,Math.cos(q))'])
for i,kind in enumerate(roles):
    x=gap*((n-1)*.5-i)
    body=1000+i*200
    yaw=math.radians(a.yaw)
    z=0.
    xp,zp=str(x),'0'
    if lever:
        x,z=.275,.519
        xp,zp=str(x),str(z)
    if pair:
        # Keep the sisters opposed as they turn together around the
        # shared gesture, so the fingers still register with --spin.
        forward=.914 if kind=='ora' else -.736
        x,z=forward*math.sin(yaw),-forward*math.cos(yaw)
        orbit=f'({yaw}+w.tick*{math.radians(a.spin)})'
        xp,zp=f'{forward}*Math.sin{orbit}',f'{-forward}*Math.cos{orbit}'
        if kind=='ora': yaw+=math.pi
    lines.extend(cast.figure(body,kind,x,0,z,yaw))
    q=math.radians(a.direction+a.yaw)
    rules.append('const stride%d=castStrideScale("%s",%f,%f)'%(i,kind,a.stride,math.sin(q-yaw)*a.stride))
    rules.append('castPose(w,{id:%d,kind:"%s",x:%s,y:0,z:%s,yaw:%.16g+w.tick*%.16g,vx:%f,vz:%f,gait:%f+w.tick*%f/stride%d,gaitScale:stride%d,speed:%f,action:"%s",t,phase:%d,lean:0})'%(
        body,kind,xp,zp,yaw,math.radians(a.spin),math.sin(q)*a.stride,-math.cos(q)*a.stride,a.gait,a.stride/60,i,i,a.stride,a.action,a.phase))
rules.append('})')
scene.write_text('\n'.join(lines+['world.complete','']))
rule=root/f'rules-{a.label}'
rule.mkdir(exist_ok=True)
(rule/'show.ts').write_text('\n'.join(rules))
shutil.copy2(a.pose_file or root/'rules'/'cast.ts',rule/'cast.ts')
end=max(len(timestamps),a.tick)
if a.batch:
    args=['run',str(scene),'--ticks',str(end),'--rules',str(rule),'--hashes',str(root/f'{a.label}.hashes')]
else:
    folder=Path('capture/cast')/a.label
    args=['film',str(scene),'--rules',str(rule),'--ticks',str(end),'--render',a.render,'--out',str(folder),'--size',a.size]
sp.run([os.environ['AUTEUR_ENGINE'],*args],check=True)
