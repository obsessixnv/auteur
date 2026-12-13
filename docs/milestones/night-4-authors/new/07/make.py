"""Generate original fluted revolved meshes and a front-facing glassworks."""
from pathlib import Path
import math, struct, base64, json
from math import sin, cos, pi
game=Path('game')
world=[]
def write(*lines): world.extend(lines)
def nums(*vs): return ' '.join(f'{v:.7g}' for v in vs)
def xyz(x,y,z):
    return nums((x-320)*(24-z)/960,(180-y)*(24-z)/960,z)
def box(n,x,y,w,h,z,c,depth=.05, angle=0):
    write(f'{n}.body static',f'{n}.shape box '+nums(w*(24-z)/960,h*(24-z)/960,depth),f'{n}.position '+xyz(x,y,z),f'{n}.colour '+c)
    if angle: write(f'{n}.rotation 0 0 '+nums(sin(angle/2),cos(angle/2)))
def label(n,x,y,height,caption,z=3.0):
    write(f'{n}.label {caption}',f'{n}.position '+xyz(x,y,z),f'{n}.size '+nums(height*(24-z)/960))
def mesh(name,profile,scale=1,facets=48):
    # Each ring is radius, elevation, fluting. Use a single fan at each pole.
    rings=profile[1:-1]
    vertices=[(0,profile[0][1]*scale*.025,0)]
    faces=[]
    for r,h,f in rings:
        for i in range(facets):
            a=2*pi*i/facets
            rr=(r+f*cos(12*a+.015*h))*scale*.025
            vertices.append((rr*cos(a),h*scale*.025,rr*sin(a)))
    vertices.append((0,profile[-1][1]*scale*.025,0))
    for j in range(len(rings)):
        for i in range(facets):
            a=1+i+j*facets
            b=1+(i+1)%facets+j*facets
            if j==0: faces.append((0,a,b))
            if j==len(rings)-1: faces.append((a,len(vertices)-1,b))
            else: faces.extend([(a,a+facets,b),(b,a+facets,b+facets)])
    normals=[[0.,0.,0.] for v in vertices]
    for tri in faces:
        a,b,c=(vertices[i] for i in tri)
        ab=[t-s for s,t in zip(a,b)]
        ac=[t-s for s,t in zip(a,c)]
        x,y,z=ab
        d,e,f=ac
        nv=(y*f-z*e,z*d-x*f,x*e-y*d)
        length=math.hypot(*nv)
        for i in tri:
            for k in range(3): normals[i][k]+=nv[k]/length
    norms=[[v/math.hypot(*ns) for v in ns] for ns in normals]
    data=b''
    views=[]
    attrs=[]
    for arr in [vertices,norms,faces]:
        isface=arr is faces
        raw=b''.join(struct.pack('<3H' if isface else '<3f',*row) for row in arr)
        attrs.append(dict(bufferView=len(views),componentType=5123 if isface else 5126,count=len(arr)*(3 if isface else 1),type='SCALAR' if isface else 'VEC3'))
        if arr is vertices:
            attrs[-1].update(min=[min(v) for v in zip(*arr)],max=[max(v) for v in zip(*arr)])
        views.append(dict(buffer=0,byteOffset=len(data),byteLength=len(raw)))
        data+=raw
    gltf=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0)],meshes=[dict(primitives=[dict(attributes={'POSITION':0,'NORMAL':1},indices=2)])],accessors=attrs,bufferViews=views,buffers=[dict(byteLength=len(data),uri='data:application/octet-stream;base64,'+base64.b64encode(data).decode())])
    path=game/'models'/name
    path.with_suffix('.gltf').write_text(json.dumps(gltf,separators=(',',':')))
    path.with_suffix('.recipe').write_text(f'provider fixture\nprompt Glasshouse {name} turned on a ribbed mold\nseed 0\nscale 1\ntriangles {len(faces)}\n')
def form(n,name,x,y,c,z=0):
    write(f'{n}.body static',f'{n}.shape ball 0.1',f'{n}.position '+xyz(x,y,z),f'{n}.colour '+c,f'{n}.roughness 0.13',f'{n}.model models/{name}.gltf')
def neck(k):
    r=11+k*5.7
    return [(0,0,0),(30,0,0),(30,3,0),(29,9,.2),(.55*30+.45*r,18,.5),(r,35,.7),(r,50,.6),(r+2,61,.4),(r+6,71,.1),(r+10,73,0),(r+11,76,0),(r+10,79,0),(r+6,81,0),(r+4,81,0),(r+2,79,0),(r,73,0),(0,72,0)]
def belly(k):
    r=31+k*7.2
    return [(0,-91,0),(27,-91,0),(30,-89,0),(30,-86,0),(24,-84,0),(23,-81,0),(r*.5+12,-77,.5),(.82*r+3,-66,1),(.98*r,-53,1.3),(r,-42,1.6),(.98*r,-32,1.3),(.85*r+5,-22,1),(.59*r+12,-10,.6),(31,-4,.2),(30,0,0),(0,0,0)]
def finish(): (game/'game.world').write_text('\n'.join(world+['world.complete','']))
write('world.gravity 0 0 0','1.view 21.239311','1.position 0 0 24','1.target 0 0 0')
# The recipe sample and the live piece share their profile dimensions.
def full(order):
    top,bottom=[(2,6),(6,3)][order]
    return belly(bottom)[:-1]+neck(top)[2:]
def shaft(name,rad,h):
    mesh(name,[(0,-h/2,0),(rad-.8,-h/2,0),(rad,-h/2+.5,0),(rad,h/2-.5,0),(rad-.8,h/2,0),(0,h/2,0)])
def disc(n,name,x,y,z,c):
    form(n,name,x,y,c,z)
    write(f'{n}.rotation 0.70710678 0 0 0.70710678')
midnight='0.026 0.061 0.115'
slate='0.055 0.121 0.172'
paper='0.99 0.90 0.69'
cream='1 0.965 0.83'
sand='0.87 0.733 0.52'
copper='0.77 0.358 0.126'
gold='1 0.694 0.267'
mint='0.24 0.88 0.685'
azure='0.19 0.684 0.905'
red='1 0.257 0.127'
orange='1 0.457 0.093'
sea='0.056 0.392 0.443'
blank='0.60 0.611 0.552'
glass=['0.056 0.77 0.855','1 0.476 0.106','1 0.156 0.041']
write('', '# 10 heat units per point on the dial.')
for key,v in dict(orders=0,cracks=0,sample=1,heat=0,temp=0,neck=0,belly=0,neckgoal=2,bellygoal=6,neckair=0,bellyair=0,phase=0,tip=0,broken_at=0,working=30,limit=100,breath=24,heat_rate=4,air_rate=5,cool_rate=6).items():
    write('value.'+key+' '+str(v))
for name in ['heat','chime','notch','crack','cool','sale','won']:
    write(f'sound.{name} {name}.wav')
write('','# Firebrick and concentric kiln opening')
box(10,320,180,750,450,-5,midnight)
for j in range(10):
    for i in range(5):
        box(100+j*5+i,168+(j%2)*34+i*66,55+j*24,64,22,-4.8,['0.088 0.143 0.201','0.06 0.104 0.151','0.065 0.124 0.17'][(j*2+i)%3])
for i,(r,z,c) in enumerate([(127,-3.9,copper),(122,-3.7,gold),(119,-3.5,midnight),(108,-3.2,slate)]):
    shaft('round'+str(i),r,1.6)
    disc(20+i,'round'+str(i),299,164,z,c)
for i,(x,y) in enumerate([(218,105),(393,186),(242,154),(363,86),(373,126),(219,201)]):
    s=[7,5,4,4,7,3][i]
    box(30+i, x,y,s,s,-2.6, gold if i%2==0 else mint, angle=.785398)
    box(36+i,x,y,1.3,s*2.7,-2.5,gold if i%2==0 else mint)
# Table and blowpipe
box(42,299,267,181,14,-.33,midnight)
box(43,299,276,150,9,-.35,copper)
box(44,299,282,173,4,-.33,gold)
shaft('shelf',86,6)
form(45,'shelf',299,262,copper)
shaft('tube',5,52)
form(46,'tube',299,62,'0.64 0.78 0.812')
shaft('grip',10,7)
form(47,'grip',299,81.7,copper)
shaft('collar',30.7,5)
form(48,'collar',299,166,gold)
write('', '# Title and score')
box(50,320,22,702,45,2,cream)
box(51,320,46,702,4,2.1,copper)
box(52,30,22,21,21,2.14,sea,angle=.785398)
box(53,30,22,10,10,2.22,gold,angle=.785398)
label(54,130,22,16,'GLASSHOUSE')
label(55,349,22,12,'ORDERS {orders}/2')
label(56,536,22,12,'CRACKS {cracks}/2')
for i,x in enumerate((259,444)): box(57+i,x,22,2,21,2.16,sand)
write('', '# Sample on a display shelf')
box(60,97,167,165,221,.35,copper)
box(61,97,165,161,218,.51,paper)
box(62,97,163,137,142,.615,midnight)
box(63,97,165,129,130,.703,slate)
box(64,97,219,107,6,1.06,copper)
box(65,97,218,108,3,1.15,gold)
label(66,97,75,13,'ORDER 0{sample}')
label(67,97,254,10.5,'STUDIO SAMPLE')
for i in [0,1]:
    name=['pear','tulip'][i]
    mesh(name,full(i),.55)
    form(68+i,name,97+800*i,163,glass[0],1.45)
shaft('samplecollar',16.95,2.7)
form(74,'samplecollar',97,163,gold,1.45)
for i,(x,y) in enumerate([(50,142),(138,117),(56,109),(147,164)]):
    box(70+i,x,y,5,5,1.19,mint if i%2 else gold,angle=.785398)
write('','# Heat dial with the working range, and two six-step gauges')
box(80,528,167,196,221,.35,copper)
box(81,528,165,192,218,.51,paper)
label(82,528,78,13,'HEAT   {heat}%')
box(83,528,105,159,18,.6,midnight)
box(84,474,105,46,12,.67,azure)
box(85,540,105,86,12,.67,'0.12 0.679 0.45')
box(86,594,105,22,12,.67,red)
label(87,458,128,9,'0')
label(88,497,128,9,'30')
label(89,594,128,9,'100')
box(90,451,105,6,25,.75,midnight)
box(91,451,105,2,18,.82,cream)
box(92,528,145,163,2,.59,sand)
for i,(row,desc) in enumerate([(166,'NECK   {neck}/{neckgoal}'),(226,'BELLY  {belly}/{bellygoal}')]):
    label(93+i,528,row,12,desc)
    box(95+i,528,row+24,158,17,.6,midnight)
    for k in range(6):
        x=463+26*k
        box(300+i*10+k,x,row+24,22,11,.67,'0.231 0.273 0.301')
        box(320+i*10+k,x+800,row+24,22,11,.74,mint)
    box(340+i,463+(1 if i==0 else 5)*26,row+37,19,6,.60,midnight)
    box(344+i,463+(1 if i==0 else 5)*26,row+37,15,4,.65,gold)
    box(342+i,452,row+24,3,11,.81,gold)
write('','# Keys, with a bright line over the held tool')
for i,(x,c,s) in enumerate([(85,orange,'A  HEAT'),(239,paper,'S  NECK'),(397,paper,'D  BELLY'),(554,azure,'SPACE COOL')]):
    box(360+i,x,307,146,34,2,c)
    box(364+i,x+800,290,146,5,2.06,cream)
    label(368+i,x,307,12,s)
write('','# Blown vessel. Store the alternatives outside the frame.')
for j,name in enumerate(['neck','belly']):
    for k in range(7):
        mesh(name+str(k),[neck,belly][j](k))
        for band,c in enumerate(glass):
            form(400+30*j+band*10+k,name+str(k),299 if k==band==0 else 1100,166,c)
# Cracked glass
for i in range(15):
    box(500+i,1100,231,8+(i*3)%17,7+(i*5)%9,.061*i, [azure,glass[0],gold,mint,sea][i%5],angle=1.6*i)
finish()
# Short acoustic cues from damped partials and filtered noise.
import wave, random
def audio(name, duration, freqs,noise=0,decay=4):
    rng=random.Random(44)
    data=bytearray()
    last=0
    for i in range(int(duration*22050)):
        t=i/22050
        last=.66*last+.34*rng.uniform(-1,1)
        sig=last*noise+sum(a*sin(2*pi*hz*max(0,t-offset))*math.exp(-max(0,t-offset)*3.2) for hz,a,offset in freqs)
        env=min(1.,t*500)*math.exp(-decay*t/duration)*min(1,(duration-t)*55)
        data+=struct.pack('<h', int(18000*max(-1,min(1,sig*env))))
    with wave.open(str(game/(name+'.wav')),'wb') as out:
        out.setparams((1,2,22050,0,'NONE',''))
        out.writeframes(data)
audio('heat',.4,[(94,.32,0)],1,2)
audio('cool',.39,[(2100,.03,0)],.82,1.7)
audio('notch',.15,[(598,.36,0),(1781,.09,0)])
audio('crack',.58,[(hz,.14,(hz%7)*.016) for hz in [3323,1679,1757,2775,1142,1337,4601,4831]],1.5,5)
for name,notes in [('chime',[660,988]),('sale',[660,830,990]),('won',[660,830,990,1320,1660])]:
    audio(name,.25+.11*len(notes),[(hz,.45,i*.09) for i,hz in enumerate(notes)],decay=1.1)
