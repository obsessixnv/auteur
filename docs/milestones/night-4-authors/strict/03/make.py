"""Generate Petal Press artwork. Run with python3 -B ../../make.py in game/models."""
import base64
import json
import math
import random
import struct
import wave
from pathlib import Path
from math import cos, sin, pi

def orient(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])

def solid(name,outline,scale=1):
    points=[(x*scale/40,-y*scale/40) for x,y in outline]
    n=len(points)
    if sum(orient((0,0),a,b) for a,b in zip(points,points[1:]+points[:1]))<0:
        points.reverse()
    rest=list(range(n))
    indices=[]
    while len(rest)>2:
        for j,k in enumerate(rest):
            i,m=rest[j-1],rest[(j+1)%len(rest)]
            if orient(points[i],points[k],points[m])<=1e-10: continue
            if any(min(orient(points[a],points[b],points[t]) for a,b in [(i,k),(k,m),(m,i)])>=-1e-10 for t in rest if t not in (i,k,m)): continue
            indices.extend([i,k,m,n+m,n+k,n+i])
            del rest[j]
            break
        else: raise ValueError(name)
    for i in range(n):
        k=(i+1)%n
        indices.extend([i,n+i,n+k,i,n+k,k])
    pos=[(x,y,z) for z in [.001,-.001] for x,y in points]
    norm=[(0,0,1)]*n+[(0,0,-1)]*n
    minimum=[min(v) for v in zip(*pos)]
    maximum=[max(v) for v in zip(*pos)]
    data=b''.join(struct.pack('<3f',*p) for p in pos+norm)+struct.pack('<%dH'%len(indices),*indices)
    size=12*len(pos)
    gltf={'asset':{'version':'2.0'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0}],
        'buffers':[{'byteLength':len(data),'uri':'data:application/octet-stream;base64,'+base64.b64encode(data).decode()}],
        'bufferViews':[{'buffer':0,'byteOffset':s,'byteLength':e,'target':t} for s,e,t in [(0,size,34962),(size,size,34962),(size*2,len(indices)*2,34963)]],
        'accessors':[{'bufferView':0,'componentType':5126,'count':2*n,'type':'VEC3','min':minimum,'max':maximum},
            {'bufferView':1,'componentType':5126,'count':2*n,'type':'VEC3'},
            {'bufferView':2,'componentType':5123,'count':len(indices),'type':'SCALAR'}],
        'meshes':[{'primitives':[{'attributes':{'POSITION':0,'NORMAL':1},'indices':2,'mode':4}]}]}
    Path(name+'.gltf').write_text(json.dumps(gltf,separators=(',',':'))+'\n')
    Path(name+'.recipe').write_text(f'provider fixture\nprompt Cut paper {name} profile\nseed 0\nscale 1\ntriangles {len(indices)//3}\n')

def polar(count,rad):
    return [(cos(a)*rad(a),sin(a)*rad(a)) for a in (2*pi*i/count for i in range(count))]
sun=polar(72,lambda a:51)
bloom=polar(128,lambda a:38+17*(.5+.5*cos(8*a))**.45)
leaf=[(42*sin(a)*(1-.18*cos(a)),-57*cos(a)) for a in (pi*i/36 for i in range(72))]
fan=[(-2,50)]
for i in range(81):
    t=(i-40)/40
    a=t*1.15
    radius=94-36*t*t+4*cos(5*pi*t)
    fan.append((radius*sin(a),50-radius*cos(a)))
fan.append((2,50))
for name,pts in [('sun',sun),('fan',fan),('leaf',leaf),('bloom',bloom)]:
    solid(name,pts)
    solid(name+'key',pts,.29)
for r in [1.8,2.8,4,5,10,19,40,44]:
    solid('disc'+str(round(r*10)),polar(64 if r>15 else 28,lambda a:r))
solid('spark',[(0,-11),(2.6,-2.5),(9,0),(2.6,2.5),(0,11),(-2.6,2.5),(-9,0),(-2.6,-2.5)])
solid('vein',[(-1.6,0),(0,-31),(1.6,0),(0,31)])
solid('rib',[(-1.8,-19),(1,-18),(1.6,10),(.1,19),(-1.4,8)])

colours={'ink':(.024,.043,.073),'body':(.055,.185,.21),'rim':(.18,.36,.37),
         'metal':(.44,.62,.62),'cream':(1,.928,.74),'pale':(1,.969,.852),'sand':(.92,.73,.45),
         'yellow':(1,.72,.16),'sun':(1,.52,.008),'fan':(.11,.23,.82),'leaf':(.012,.43,.286),'bloom':(.95,.065,.044),
         'key':(.86,.82,.67),'frame':(.36,.26,.18),'glow':(.85,1,.46),'ok':(.30,.78,.47)}
lines=['# Petal Press','world.gravity 0 0 0','9000.view 21.239311','9000.position 0 0 24','9000.target 0 0 0']
for name,v in {'prints':0,'spoils':0,'order':1,'layer':0,'chain':0,'ready':0,'stroke':0,'hover':0,'repeat':0}.items():
    lines.append(f'value.{name} {v}')
for tone in ['sun','fan','leaf','bloom','good','bad','won','lost','feed']:
    lines.append(f'sound.{tone} {tone}.wav')
ids=set()
def fmt(v): return ('%.8f'%v).rstrip('0').rstrip('.') or '0'
def coords(*a): return ' '.join(map(fmt,a))
def loc(x,y,z):
    return coords((x-320)*(24-z)/960,(180-y)*(24-z)/960,z)
def item(i,x,y,z,c,w=1,h=1,d=.002,model='',angle=0):
    assert i not in ids,i
    ids.add(i)
    s=(24-z)/960
    lines.extend([f'{i}.body static',f'{i}.shape box '+coords(s*w,s*h,d),f'{i}.position '+loc(x,y,z),f'{i}.colour '+coords(*colours[c])])
    if model: lines.append(f'{i}.model models/{model}.gltf')
    if angle: lines.append(f'{i}.rotation 0 0 '+coords(sin(-angle*pi/360),cos(angle*pi/360)))
def label(i,x,y,text,h,z=.07):
    assert i not in ids
    ids.add(i)
    lines.extend([f'{i}.label {text}',f'{i}.position '+loc(x,y,z),f'{i}.size '+fmt(h*(24-z)/960)])
def disc(i,x,y,z,c,r): item(i,x,y,z,c,model='disc'+str(round(r*10)))
def panel(i,x,y,w,h,z,c):
    item(i,x,y+3,z-.01,'ink',w+4,h+4)
    item(i+1,x,y,z,c,w,h)
def ruleline(i,x,y,w,h,z,c): item(i,x,y,z,c,w,h)
# Enamel casing, paper ticket and totals
item(1,320,180,-.185,'ink',680,400)
item(2,320,180,-.165,'body',630,350)
panel(3,320,28,614,36,-.105,'cream')
for i,c in enumerate(['sun','bloom','fan','leaf']):
    disc(10+i,32+12*(i%2),22+12*(i//2),-.09,c,5)
label(8001,157,28,'PETAL PRESS',19)
label(8002,372,28,'PRINTS {prints}/3',14)
label(8003,540,28,'SPOILS {spoils}/2',14)
for i,x in enumerate([275,455]):
    item(15+i,x,28,-.09,'frame',2,22)
# Order ticket and platen
for j,x in enumerate([116,334]):
    b=30+40*j
    panel(b,x,180,200,242,-.12,'sand' if j==0 else 'metal')
    item(b+2,x,180,-.098,'frame' if j==0 else 'ink',188,190)
    item(b+3,x,180,-.08,'pale',184,186)
    for k in range(4):
        sx=1 if k%2 else -1
        sy=1 if k//2 else -1
        item(b+4+k*2,x+sx*85,180+sy*85,-.07,'frame',8,1.5)
        item(b+5+k*2,x+sx*88,180+sy*82,-.066,'frame',1.5,8)
    for k in range(2):
        disc(b+12+k,x+(-87 if k==0 else 87),72,-.09,'ink',4)
        disc(b+14+k,x+(-87 if k==0 else 87),72,-.081,'metal',1.8)
label(8004,116,72,'ORDER 0{order}',14)
label(8005,334,72,'SHEET {layer}/4',14)
label(8006,116,288,'BACK TO FRONT',11)
for k in range(4):
    item(115+k,277+38*k,288,-.082,'ink',30,14)
    item(119+k,277+38*k,288,-.068,'body',26,10)
    for j,c in enumerate(['sun','fan','leaf','bloom']):
        item(200+k*4+j,-120,288,-.05,c,26,10)
# Vertical rails and roller on the sheet press
for k in range(2):
    item(130+k,237+194*k,180,-.068,'ink',4,188)
    item(132+k,237+194*k,180,-.063,'rim',2,186)
for k,(x,w,h,z,c) in enumerate([(334,200,12,.078,'ink'),(334,186,8,.084,'metal'),(334,174,3,.091,'pale'),(237,10,18,.095,'yellow'),(431,10,18,.095,'yellow')]):
    item(140+k,x,-100,z,c,w,h)
# A coloured die, plunger and lettered key for each ink
panel(150,538,180,176,242,-.12,'rim')
item(152,538,72,-.095,'yellow',162,21)
label(8007,538,72,'STAMPS',13)
for k,c in enumerate(['sun','fan','leaf','bloom']):
    y=112+51*k
    i=300+20*k
    item(i,538,y+2,-.103,'ink',164,46)
    item(i+1,538,y+2,-.092,'frame',158,40)
    item(i+2,538,y,-.079,'cream',158,38)
    item(i+3,480,y,-.056,c,model=c+'key')
    item(i+4,601,y,-.06,'sand',21,24)
    label(8050+k,545,y,c.upper(),14)
    label(8060+k,601,y,str(k+1),12)
    item(i+5,-120,y,-.086,'glow',166,44)
    item(i+6,-120,y,.11,'body',162,42)
    item(i+7,-120,y,.118,c,model=c+'key')
    item(i+8,-120,y,.123,'cream',7,3,angle=43)
    item(i+9,-120,y,.126,'cream',15,3,angle=-48)
# Pull bar at bottom
panel(165,320,331,616,38,-.108,'ink')
# Each die is one silhouette with registration details on top.
# Offsets are local to the die, so one pose describes a whole print.
layers=[]
for i,c in enumerate(['sun','fan','leaf','bloom']):
    pieces=[(c,c,0,0,0,0)]
    def cut(model,x=0,y=0,angle=0,t=1,c='pale'): pieces.append((model,c,x,y,angle,t))
    if c=='sun':
        cut('disc440')
        cut('disc400',t=2,c='sun')
        cut('spark',-13,-14,t=3)
        cut('disc28',7,-23,t=3)
        cut('disc18',-25,5,t=3)
    if c=='fan':
        for a in [-49,-25,0,25,49]:
            r=41 if abs(a)>40 else 48
            cut('vein',sin(a*pi/180)*r,50-cos(a*pi/180)*r,a)
    if c=='leaf':
        cut('vein',0,-11)
        cut('vein',0,16,t=2)
        for side in (-1,1):
            for y in [-12,11,33]:
                cut('rib',side*15,y-11,side*46)
    if c=='bloom':
        cut('disc190')
        cut('disc100',t=2,c='bloom')
        cut('disc40',t=3)
    layers.append([[round(x,4),round(y,4),a,t] for _,_,x,y,a,t in pieces])
    for copy in range(2):
        for j,(model,colour,x,y,a,t) in enumerate(pieces):
            item(1000+copy*100+i*20+j,-180,180,.005*t,colour,model=model)
lines.append('world.complete')
Path('../game.world').write_text('\n'.join(lines)+'\n')
Path('../rules/art.ts').write_text('// Local x, y, clockwise degrees and relief of the parts on each stamp.\nconst details = '+json.dumps(layers,indent=None)+';\n')

# A short wooden tap with a pitched resonator for each stamp.
for name,notes in {'sun':[392],'fan':[494],'leaf':[587],'bloom':[784],'good':[659,988],'bad':[220,147],'won':[523,659,784,1047],'lost':[294,220,147],'feed':[330,440]}.items():
    rng=random.Random(44)
    rate=22050
    frames=[]
    for i in range(int(rate*(.29+.095*(len(notes)-1)))):
        value=0
        for n,f in enumerate(notes):
            t=i/rate-.095*n
            if t<0: continue
            value+=min(1,400*t)*math.exp(-t*18)*(.28*sin(2*pi*f*t)+.06*sin(2*pi*f*2.01*t))
            if n==0: value+=.16*math.exp(-100*t)*rng.uniform(-1,1)
        frames.append(int(32767*value))
    with wave.open('../'+name+'.wav','wb') as sound:
        sound.setparams((1,2,rate,0,'NONE','not compressed'))
        sound.writeframes(struct.pack('<%dh'%len(frames),*frames))
