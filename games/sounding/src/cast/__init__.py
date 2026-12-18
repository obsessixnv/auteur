"""Saltwake character builder. Import cast, then build(output) and figure(...)."""
from functools import lru_cache
from pathlib import Path
import math
import os
import json
import hashlib
import shutil
import subprocess
import tempfile
import fcntl

HERE=Path(__file__).resolve().parent
WORK=HERE.parent.parent/'scratch'/'cast'
KINDS=('diver','thrall','warden','pike','ora','smith','cantor')
SIZES={'diver':1,'thrall':.96,'warden':1.12,'pike':1.095,'ora':1.465,'smith':.96,'cantor':1.095}
PIECES={0:'belt',1:'harness',2:'crown',3:'thigh_r',4:'shin_r',5:'boot_r',6:'thigh_l',7:'shin_l',8:'boot_l',
        9:'upper_r',10:'lower_r',11:'tool',12:'upper_l',13:'lower_l',14:'offhand',15:'shell_r',16:'shell_l',
        17:'skirt_r',18:'train_r',19:'skirt_l',20:'train_l',21:'bottle'}

def parts(kind):
    if kind not in KINDS: raise ValueError(f'unknown role {kind}')
    for i,name in PIECES.items():
        if i==21 and kind!='diver': continue
        if i in (18,20) and kind not in ('ora','diver'): continue
        yield i,kind+'_'+name
    if kind=='smith': yield 21,'smith_apron'
    if kind=='cantor': yield 21,'cantor_scapular'
    if kind=='ora':
        for j in range(6): yield 21+j,'ora_spoke_'+str(j)
        yield 27,'ora_porcelain'
        yield 28,'ora_scapular'

def _make(folder):
    from .tailor import (PATTERNS, Mesh, belt, breeches, greave, boot, arm, armguard, shell, bottle)
    from .crowns import crown, wing
    from .coat import harness, stormcloth, scapular
    from .effigy import porcelain
    from .steel import tool, offhand
    from . import foundry,choir
    result=[]
    for kind,d in PATTERNS.items():
        assert d.scale==SIZES[kind]
        for i,name in parts(kind):
            mesh=Mesh(name,d.scale)
            if kind=='smith' and foundry.piece(mesh,d,i): pass
            elif kind=='cantor' and choir.piece(mesh,d,i): pass
            elif i in (0,1,2,11,14):
                {0:belt,1:harness,2:crown,11:tool,14:offhand}[i](mesh,d)
            elif i<17:
                side=1 if i in (3,4,5,9,10,15) else -1
                {3:breeches,4:greave,5:boot,6:breeches,7:greave,8:boot,9:arm,10:armguard,
                  12:arm,13:armguard,15:shell,16:shell}[i](mesh,d,side)
            elif i<21:
                stormcloth(mesh,d,1 if i<19 else -1,i in (18,20))
            elif kind=='diver':
                bottle(mesh)
            elif i==27:
                with mesh.at((0,.017,-.015)): porcelain(mesh)
            elif i==28: scapular(mesh)
            else: wing(mesh,(i-21)%3,-1 if i<24 else 1)
            atlas='mask' if i==27 else 'shroud' if kind=='diver' and i in (18,20) else 'loom'
            result.append(mesh.export(folder,atlas))
    return result

def _digest(files):
    return hashlib.sha256(b''.join(p.read_bytes() for p in files)).hexdigest()

def _sync(src,dst):
    if dst.exists() and dst.stat().st_size==src.stat().st_size and dst.stat().st_mtime_ns==src.stat().st_mtime_ns:
        return
    dst.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.NamedTemporaryFile(dir=dst.parent,delete=False) as t:
        temp=Path(t.name)
    try:
        shutil.copy2(src,temp)
        temp.replace(dst)
    finally: temp.unlink(missing_ok=True)

def build(output:Path):
    """Emit the three PBR maps once, the fitted meshes, and the posing rule."""
    output=Path(output)
    root=WORK/'cache'
    root.mkdir(exist_ok=True,parents=True)
    with (root/'write.lock').open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        schedule={'weave':[HERE/'loom.py',HERE/'geometry.py'],
                  'silk':[HERE/'brocade.py',HERE/'loom.py'],
                  'mask':[HERE/'effigy.py',HERE/'loom.py'],
                  'pieces':sorted(p for p in HERE.glob('*.py') if p.name not in ('loom.py','brocade.py'))}
        for target,files in schedule.items():
            parent=root/target
            parent.mkdir(exist_ok=True)
            stamp=parent/'stamp'
            checksum=_digest(files)
            if not stamp.exists() or stamp.read_text()!=checksum:
                with tempfile.TemporaryDirectory(dir=root) as tmp:
                    src=Path(tmp)
                    if target=='weave':
                        from .loom import bake
                        bake(src)
                    elif target=='silk':
                        from .brocade import bake
                        bake(src)
                    elif target=='mask':
                        from .effigy import bake
                        bake(src)
                    else:
                        info=_make(src)
                        (root/'triangles.json').write_text(json.dumps(info,indent=2))
                    for f in src.iterdir(): f.replace(parent/f.name)
                    stamp.write_text(checksum)
            for f in parent.iterdir():
                if f.name!='stamp': _sync(f,output/'models'/'cast'/f.name)
        _sync(HERE/'cast.ts',output/'rules'/'cast.ts')

@lru_cache(maxsize=1)
def _neutral():
    """Evaluate the same local rig for the unplayed starting picture."""
    data=(HERE/'cast.ts').read_text()+(HERE/'rest.mjs').read_text()
    raw=subprocess.run(['node','--input-type=module-typescript'],input=data,text=True,
                       stdout=subprocess.PIPE,check=True)
    return json.loads(raw.stdout)

def figure(id:int,kind:str,x:float=0,y:float=0,z:float=0,yaw:float=0)->list[str]:
    """World fragment at a foot origin, +yaw turning from north toward east."""
    poses=_neutral()
    bones=poses[str(id) if str(id) in poses else '1000'][kind]
    c,s=math.cos(yaw),math.sin(yaw)
    a,b=math.cos(yaw*.5),-math.sin(yaw*.5)
    scale=SIZES[kind]
    lines=[]
    if kind in ('diver','ora'):
        prefix=f'cast_{id}_'
        lines.extend([f'value.{prefix}time -9999',f'value.{prefix}heading {yaw:.12g}'])
        for side in ['r','l']:
            for axis in ['p','pv','b','bv']:
                lines.append(f'value.{prefix}{side}{axis} 0')
    if kind=='ora': lines.extend([f'value.cast_{id}_wrath .091',f'value.cast_{id}_palm .08'])
    if kind=='smith': lines.append(f'value.cast_{id}_lume .28')
    if kind=='cantor': lines.append(f'value.cast_{id}_lume .184')
    for index,name in parts(kind):
        k=id+index
        px,py,pz,qx,qy,qz,qw=bones[str(index)]
        p=(x+px*c-pz*s,y+py,z+px*s+pz*c)
        q=(a*qx+b*qz,a*qy+b*qw,a*qz-b*qx,a*qw-b*qy)
        pos=' '.join(f'{v:.9g}' for v in p)
        rot=' '.join(f'{v:.11g}' for v in q)
        lines.extend([f'{k}.body static',f'{k}.collision off',f'{k}.shape ball .075',
            f'{k}.model models/cast/{name}.gltf',f'{k}.position {pos}',f'{k}.rotation {rot}'])
        if index in (5,8):
            lines.append(f'{k}.capsule_shadow {scale*.079:g} .925 0 {-scale*.029:g} {scale*.023:g} 0 {-scale*.032:g} {-scale*.125:g}')
        if kind in ('smith','cantor') and (index in (2,11) or kind=='cantor' and index in (1,14)):
            if kind=='smith': power='28.2 4.12 .61' if index==2 else '17.35 2.66 .14'
            elif index in (11,14): power='2.61 15.18 21.3'
            else: power='1.34 6.72 8.98'
            lines.append(f'{k}.emission {power} mask')
            lines.append(f'{k}.fade cast_{id}_lume')
        elif index==2:
            emission={'diver':'2.104 .82 .224','thrall':'2.09 4.15 3.74','pike':'1.4 3.65 3.32',
                      'ora':'1.27 2.45 2.34','warden':'.95 3.55 3.79'}[kind]
            lines.append(f'{k}.emission {emission} mask')
        elif kind=='ora' and (index in (1,14) or 21<=index<=26):
            value='palm' if index==14 else 'wrath'
            power='5.24 22.07 23.88' if index==14 else '1.63 6.84 7.72'
            lines.append(f'{k}.emission {power} mask')
            lines.append(f'{k}.fade cast_{id}_{value}')
        elif kind=='ora' and index==27:
            lines.extend([f'{k}.emission 1.48 5.27 6.181 mask',f'{k}.fade cast_{id}_wrath'])
        elif index==21 and kind=='diver':
            lines.append(f'{k}.emission .31 .74 .44 mask')
    return lines
