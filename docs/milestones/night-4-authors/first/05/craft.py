from math import *
from pathlib import Path
import base64, json, struct,wave
root=Path('game')
(root/'models').mkdir(exist_ok=True)
(root/'tones').mkdir(exist_ok=True)
def mesh(name,points,r,depth=0.43,crown=.48):
    # A hand-cut stone. The rings go from the back to the table.
    pts=[(x*scale*r, y*scale*r, z*depth) for scale,z in ((.8,-1),(1,-.17),(.98,0),(crown,.85)) for x,y in points]
    n=len(points)
    pts+= [(0,0,-depth),(0,0,depth)]
    faces=[]
    for i in range(n):
        j=(i+1)%n
        for k in range(3):
            a,b=i+k*n,j+k*n
            faces += [(a,b,b+n),(a,b+n,a+n)]
        faces += [(4*n,j,i),(4*n+1,i+3*n,j+3*n)]
    # Split the normals at hard edges.
    positions=[]
    normals=[]
    indices=[]
    for tri in faces:
        a,b,c=(pts[t] for t in tri)
        px,py,pz=(x-y for x,y in zip(b,a))
        qx,qy,qz=(x-y for x,y in zip(c,a))
        v=[py*qz-pz*qy,pz*qx-px*qz,px*qy-py*qx]
        normal=[f/hypot(*v) for f in v]
        for t in tri:
            indices.append(len(positions))
            positions.append(pts[t])
            normals.append(normal)
    positions=[tuple(round(f,6) for f in pt) for pt in positions]
    raw=b''.join(struct.pack('<fff',*pt) for pt in positions+normals)+struct.pack('<%dH'%len(indices),*indices)
    count=len(indices)
    little=[min(axis) for axis in zip(*positions)]
    big=[max(axis) for axis in zip(*positions)]
    gltf={
        'asset':{'version':'2.0'},'scene':0,'scenes':[{'nodes':[0]}],
        'nodes':[{'mesh':0}],
        'buffers':[{'byteLength':len(raw),'uri':'data:application/octet-stream;base64,'+base64.b64encode(raw).decode()}],
        'bufferViews':[dict(buffer=0,byteOffset=off*count,byteLength=stride*count) for off,stride in ((0,12),(12,12),(24,2))],
        'accessors':[dict(bufferView=0,componentType=5126,count=count,type='VEC3',min=little,max=big),dict(bufferView=1,componentType=5126,count=count,type='VEC3'),dict(bufferView=2,componentType=5123,count=count,type='SCALAR')],
        'meshes':[dict(primitives=[dict(attributes={'POSITION':0,'NORMAL':1},indices=2)])]}
    (root/'models'/f'{name}.gltf').write_text(json.dumps(gltf,separators=(',',':')))
    (root/'models'/f'{name}.recipe').write_text(f'provider fixture\nprompt Hand cut {name} with a beveled rim and crown\nseed 0\nscale 1\ntriangles {len(faces)}\n')
def regular(sides,rot=pi/2):
    return [(cos(a*2*pi/sides+rot),sin(a*2*pi/sides+rot)) for a in range(sides)]
mesh('rim',regular(16,pi/16),1.49,.15,.86)
mesh('socket',regular(16,pi/16),1.36,.1,.79)
forms=['ember','sun','tide','dusk']
for form,points in zip(forms,[regular(6),regular(4),regular(8,pi/8),regular(5)]):
    mesh(form,points,1.1)
mesh('spark',[(x*(1 if i%2==0 else .30),y*(1 if i%2==0 else .30)) for i,(x,y) in enumerate(regular(8))],.25,.04)
mesh('glint',[(x*(1 if i%2==0 else .35),y*(1 if i%2==0 else .35)) for i,(x,y) in enumerate(regular(8))],.13,.03)
def synth(name,notes,duration=.55):
    rate=24000
    samples=[0.]*(int(rate*(duration+max(start for start,pitch in notes)))+1)
    for start,pitch in notes:
        for i in range(int(duration*rate)):
            t=i/rate
            ring=exp(-6*t/duration)*min(1,t/.004)*min(1,(duration-t)/.03)
            phase=2*pi*pitch*t
            samples[int(start*rate)+i]+=ring*(.67*sin(phase)+.19*sin(phase*2.005)+.12*sin(phase*3.012)+.08*sin(phase*.5))
    with wave.open(str(root/'tones'/f'{name}.wav'),'wb') as out:
        out.setparams((1,2,rate,0,'NONE',''))
        out.writeframes(b''.join(struct.pack('<h',int(17900*s)) for s in samples))
    return f'sound.{name} tones/{name}.wav'
lines=[]
def wr(*args): lines.extend(str(x) for x in args)
def fmt(x):return str(round(x,5)) if isinstance(x,float) else str(x)
def v(*xs):return ' '.join(map(fmt,xs))
def col(hexcode): return v(*(int(hexcode[i:i+2],16)/255 for i in [0,2,4]))
seq=1000
def body(shape,xyz,tint,id=None,model=None,angle=0,rough=.7):
    global seq
    if id is None:seq+=1;id=seq
    wr(f'{id}.body static',f'{id}.shape {shape}',f'{id}.position '+v(*xyz),f'{id}.colour '+col(tint),f'{id}.roughness {rough}')
    if angle: wr(f'{id}.rotation 0 0 '+v(sin(angle/2),cos(angle/2)))
    if model: wr(f'{id}.model models/{model}.gltf')
def box(x,y,z,w,h,d,c,**kwargs): body('box '+v(w,h,d),(x,y,z),c,**kwargs)
def gem(x,y,z,m,c,**kwargs): body('ball 0.1',(x,y,z),c,model=m,**kwargs)
def ball(x,y,z,r,c,**kwargs): body('ball '+v(r),(x,y,z),c,**kwargs)
def label(x,y,z,h,s):
    global seq
    seq+=1
    wr(f'{seq}.label {s}',f'{seq}.position '+v(x,y,z),f'{seq}.size {h}')
wr('# STAR ECHO    |    tabletop memory instrument','world.gravity 0 0 0','1.view 28.07','1.position 0 0 20','1.target 0 0 0','')
wr('# All intervals are in ticks at 60 Hz.')
for name,num in dict(round=1,rounds=5,misses=0,limit=2,length=2,phase=0,melody=0,beat=0,age=0,light=-1,tail=0,rest=24,show=34,period=49,feedback=14,interlude=63).items(): wr(f'value.{name} {num}')
for name,f in zip(forms,[392,493.88,587.33,783.99]):wr(synth(name,[(0,f)]))
for name,notes in dict(clear=[587,784],miss=[220,165],win=[392,494,587,784,988,1175],loss=[330,247,196,147]).items():
    wr(synth(name,[(i*.115,f) for i,f in enumerate(notes)],.66))
ink='0F2236';night='132D43';teal='28576C';brass='C38B4A';bright='FFE9A7';cream='FFF1C7';gold='FCBF60'
wr('\n# Brass case and inlaid face')
box(0,0,-1.55,24,16,.22,'061628')
box(0,0,-1.14,17.4,9.44,.35,'745032')
box(0,0,-.96,17.18,9.24,.15,brass)
box(0,0,-.84,16.98,9.04,.15,ink)
box(0,0,-.71,16.51,8.58,.12,teal)
box(0,0,-.60,16.42,8.48,.10,night)
for side in [-1,1]:
    for level in [-1,1]:
        ball(side*8.13,level*4.12,-.49,.092,gold)
wr('\n# Enamelled nameplate')
box(0,3.55,-.42,15.6,1.12,.19,brass)
box(0,3.55,-.28,15.42,1.02,.16,cream)
label(0,3.53,-.11,.57,'STAR ECHO')
label(-5.41,3.53,-.11,.36,'ROUND {round}/{rounds}')
label(5.41,3.53,-.11,.36,'MISS {misses}/{limit}')
for side in [-1,1]:
    gem(side*3.08,3.55,-.11,'spark',brass)
    gem(side*7.35,3.55,-.11,'glint',brass)
wr('\n# Mounted stones, key legends, reflected stars')
for i,(x,tint,lit,key) in enumerate(zip((-5.7,-1.9,1.9,5.7),('EA4638','EE9A1D','21BEBB','9273F7'),('FFB5A2','FFF995','8AFFFD','E5C5FF'),'ASDF')):
    y=.68
    gem(x,y,-.32,'rim',brass,rough=.33)
    gem(x,y,-.15,'socket',ink)
    gem(x,y,.10,forms[i],tint,id=100+i,rough=.19)
    gem(x,y,-3,forms[i],lit,id=110+i,rough=.19)
    gem(x,y,-3,'rim',bright,id=120+i,rough=.25)
    for j,(dx,dy,m) in enumerate([(-1.18,.97,'spark'),(.95,1.26,'glint'),(1.37,-.79,'spark'),(-1.23,-.88,'glint')]):
        gem(x+dx,y+dy,-3,m,'FFFFE5',id=130+10*j+i)
    box(x,-1.29,-.29,1.50,.79,.18,brass)
    box(x,-1.26,-.13,1.41,.71,.13,cream)
    label(x,-1.26,.01,.46,key)
    for side in (-1,1):
        box(x+side*1,-1.29,-.18,.28,.09,.08,tint)
wr('\n# Six sockets show the length of the tune and its progress')
for i in range(6):
    x=(i-2.5)*.8
    for layer,z,tint in [(200,-.34,ink),(210,-3,teal),(220,-3,bright)]:
        box(x,-2.25,z,.35,.35,.1,tint,id=layer+i,angle=pi/4)
for s in [-1,1]:
    box(s*4.98,-2.27,-.28,4.52,.055,.05,brass)
    gem(s*7.44,-2.27,-.14,'glint',gold)
    box(s*5.82,-3.38,-.3,2.1,.07,.07,brass)
    for i,c in enumerate([gold,'80FAF4','FF6058']):
        gem(s*4.35,-3.38,-.1 if i==0 else -3,'spark',c,id=300+i*2+int(s==1))
wr('world.complete')
(root/'game.world').write_text('\n'.join(lines)+'\n')
