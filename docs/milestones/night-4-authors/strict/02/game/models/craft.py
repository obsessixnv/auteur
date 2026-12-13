from pathlib import Path
from math import cos,sin,pi,hypot,exp
import base64, json, struct,wave

# Construct a turned profile in the dial plane. Each row is a closed loop.
def save_mesh(name,desc,verts,faces):
    normals=[[0.,0.,0.] for v in verts]
    for tri in faces:
        a,b,c=[verts[i] for i in tri]
        ab=[x-y for x,y in zip(b,a)]
        ac=[x-y for x,y in zip(c,a)]
        n=[ab[k-2]*ac[k-1]-ab[k-1]*ac[k-2] for k in range(3)]
        for i in tri:
            for k in range(3):
                normals[i][k]+=n[k]
    normals=[[x/hypot(*v) for x in v] for v in normals]
    chunks=[b''.join(struct.pack('<fff',*pt) for pt in vs) for vs in (verts,normals)]
    chunks.append(b''.join(struct.pack('<HHH',*f) for f in faces))
    raw=b''.join(chunks)
    views=[dict(buffer=0,byteOffset=sum(map(len,chunks[:i])),byteLength=len(chunk),target=34962 if i<2 else 34963) for i,chunk in enumerate(chunks)]
    maximum=list(map(max,zip(*verts)))
    minimum=list(map(min,zip(*verts)))
    attrs=[dict(bufferView=0,count=len(verts),componentType=5126,type="VEC3",min=minimum,max=maximum),
        dict(bufferView=1,count=len(normals),componentType=5126,type="VEC3"),
        dict(bufferView=2,count=len(faces)*3,componentType=5123,type="SCALAR")]
    mesh={"asset":{"version":"2.0"},"scene":0,"scenes":[{"nodes":[0]}],
        "nodes":[{"mesh":0}],"meshes":[{"primitives":[{"attributes":{"POSITION":0,"NORMAL":1},"indices":2}]}],
        "buffers":[{"uri":"data:application/octet-stream;base64,"+base64.b64encode(raw).decode(),"byteLength":len(raw)}],
        "bufferViews":views,"accessors":attrs}
    Path(name+'.gltf').write_text(json.dumps(mesh,separators=(',',':'))+'\n')
    Path(name+'.recipe').write_text(f'provider fixture\nprompt {desc}\nseed 0\nscale 1\ntriangles {len(faces)}\n')

def lathe(name,r,width,z,teeth=0):
    # Flat front face, chamfered lip, square horizontal gear teeth.
    s=(24-z)/960
    if width==0:
        profile=[(.1,-.28,0),(r-.6,-.28,0),(r,.25,0),(r-.45,.65,0),(.1,.65,0)]
    else:
        d=width/2
        profile=[(r-d,-.35,0),(r+d,-.35,1),(r+d,.36,1),(r+d-.5,.90,1),(r-d+.45,.90,0),(r-d,.36,0)]
    n=teeth*6 if teeth else 144
    m=len(profile)
    vs=[]; fs=[]
    for i in range(n):
        angle=i*2*pi/n
        h=(2.7 if r<145 else 4) if (teeth and i%6 in (2,3,4)) else 0
        for j,(radius,depth,edge) in enumerate(profile):
            x=s*(radius+edge*h)
            vs.append((x*cos(angle),x*sin(angle),s*depth))
            a=i*m+j; b=i*m+(j+1)%m; c=((i+1)%n)*m+j; d=((i+1)%n)*m+(j+1)%m
            fs.extend([(a,c,b),(b,c,d)])
    save_mesh(name,'Turned brass dial with '+str(teeth)+' teeth',vs,fs)

def sector():
    z=.083
    s=(24-z)/960
    vs=[];fs=[]
    n=20
    for i in range(n+1):
        angle=(i-10)*pi/180
        for r,depth in [(13,-.25),(134,-.25),(134,.25),(13,.25)]:
            vs.append((s*r*sin(angle),s*r*cos(angle),s*depth))
        if i<n:
            for j in range(4):
                a=i*4+j; b=i*4+(j+1)%4; c=a+4; d=b+4
                fs.extend([(a,b,c),(b,d,c)])
    end=n*4
    fs.extend([(0,2,1),(0,3,2),(end,end+1,end+2),(end,end+2,end+3)])
    save_mesh("beam","Twenty degree wedge for the aperture",vs,fs)

lathe('bezel',157,8,.10,72)
lathe('night',153,0,0)
lathe('flange',149,2,.12)
lathe('outer',110,4.8,.14,60)
lathe('middle',81,4.8,.14,48)
lathe('inner',52,4.8,.14,36)
lathe('crown',14,7,.25,16)
sector()

# Metallophone cues. The sharp attack is short enough for closely spaced taps.
def chime(name,notes,duration):
    sample_rate=22050
    pcm=bytearray()
    for i in range(int(duration*sample_rate)):
        t=i/sample_rate
        y=0
        for when,f in notes:
            a=t-when
            if a>=0:
                y+=min(1,a*500)*exp(-a*6/duration)*(sin(2*pi*f*a)+.18*sin(2*pi*f*2.013*a))
        pcm.extend(struct.pack('<h',int(6500*y*min(1,(duration-t)*500))))
    with wave.open('../'+name+'.wav','wb') as out:
        out.setparams((1,2,sample_rate,0,'NONE','NONE'))
        out.writeframes(pcm)

chime('tooth',[(0,996)],.055)
chime('steady',[(0,523),(.12,784)],.5)
chime('plate',[(0,523),(.11,659),(.22,784),(.33,1047)],1.35)
chime('dusk',[(0,392),(.22,294),(.45,196)],1.5)

# Dimensions in the 640 x 360 design grid, projected at each part's own depth.
world=["# VESPER GLASS  /  a sidereal plate camera","world.gravity 0 0 0",
       "9000.view 21.239311","9000.position 0 0 24","9000.target 0 0 0"]
def fmt(x):return f'{x:.8f}'.rstrip("0").rstrip(".") or '0'
def pos(x,y,z):
    s=(24-z)/960
    return ' '.join(map(fmt,[(x-320)*s,(180-y)*s,z]))
def body(i,x,y,z,w,h,color,turn=0,model=None,depth=.014,gloss=.65):
    s=(24-z)/960
    shape=f'box {fmt(w*s)} {fmt(h*s)} {fmt(depth)}' if h else f'ball {fmt(w*s/2)}'
    world.extend([f'{i}.body static',f'{i}.shape {shape}',f'{i}.position {pos(x,y,z)}',f'{i}.colour {color}',f'{i}.roughness {gloss}'])
    if model:world.append(f'{i}.model models/{model}.gltf')
    if turn:world.append(f'{i}.rotation 0 0 {fmt(sin(turn/2))} {fmt(cos(turn/2))}')
def label(i,x,y,z,size,words):
    world.extend([f'{i}.label {words}',f'{i}.position {pos(x,y,z)}',f'{i}.size {fmt(size*(24-z)/960)}'])
def rt(angle,r):
    a=angle*pi/180
    return 176+sin(a)*r,180-cos(a)*r

dark="0.012 0.024 0.05"
blue="0.033 0.07 0.145"
ink="0.032 0.054 0.079"
gold="1 0.64 0.17"
bronze="0.49 0.244 0.085"
cream="1 0.945 0.765"
paper="0.96 0.83 0.55"
light="1 1 0.98"
glow="0.38 1 0.59"
teal="0.065 0.97 0.84"
pink="1 0.22 0.14"
violet="0.53 0.42 1"
colors=[teal,pink,violet]
body(1,320,180,-.17,670,390,dark)
body(2,176,180,0,305,305,blue,model="night")
body(3,176,180,.10,330,330,bronze,model="bezel",gloss=.4)
body(4,176,180,.12,302,302,gold,model="flange",gloss=.4)
body(5,176,180,.083,41,134,'0.62 0.30 0.055',pi/2,model='beam')
body(6,*rt(-90,76),.185,2.4,127,gold,pi/2)
for i,t in enumerate([-100,-80]):
    body(7+i,*rt(t,75),.19,1.3,119,gold,-t*pi/180)
body(9,176,180,.25,40,40,gold,model='crown',gloss=.35)
body(10,176,180,.293,21,21,ink,pi/4)
body(11,176,180,.333,11,11,cream,pi/4)
body(12,-100,180,.37,11,11,glow,pi/4)
for i in range(60):
    body(100+i,*rt(i*6,145 if i%5 else 143),.158,1.4 if i%5 else 2.4,5 if i%5 else 9,
         "0.68 0.58 0.36" if i%5 else cream,-i*pi/30)
for i in range(12):
    body(180+i,*rt(i*30,157),.18,4,4,gold,pi/4)
for i in range(4):
    x=23+(i%2)*306;y=25+(i//2)*310
    body(210+i,x,y,.04,8,8,bronze,pi/4)
    body(215+i,x,y,.065,3,3,gold,pi/4)
    body(220+i,x,y+(-13 if i//2 else 13),.04,1.5,10,bronze)
    body(225+i,x+(-13 if i%2 else 13),y,.04,10,1.5,bronze)
for i in range(78):
    radius=24+(i*83%109)
    x,y=rt(i*137.506,radius)
    size=1+(i%5)*.24
    body(300+i,x,y,.036,size,size,["0.36 0.48 0.72","0.20 0.38 0.55",cream][i%3],pi/4)
    if i%11==3:
        body(400+i,x,y,.052,6.5,1.25,cream)
        body(500+i,x,y,.065,1.25,7,cream)

for i,(name,angle,r,clr) in enumerate(zip(['outer','middle','inner'],[30,-30,-125],[110,81,52],colors)):
    k=600+i*10
    body(k,176,180,.14,2*r,2*r,clr,-angle*pi/180,model=name,gloss=.47)
    body(k+1,*rt(angle,r),.218,17,17,dark,pi/4)
    body(k+2,*rt(angle,r),.247,13.8,13.8,clr,pi/4)
    body(k+3,*rt(angle,r),.275,6.2,6.2,ink,pi/4)
    body(k+4,-100,180,.304,7.8,7.8,light,pi/4)
    body(k+5,-100,180,.207,20.5,20.5,cream,pi/4)
# Comet trail along the preceding arc, compact head over the gold beam.
for i in range(10):
    body(650+i,*rt(-90-(10-i)*1.58,137-(10-i)**2*.038),.226+i*.006,5.9,1+i*.82, 
        ["0.25 0.35 0.55","0.38 0.66 0.86","0.63 0.89 1",light][i//3],pi/2+(10-i)*1.58*pi/180,depth=.004)
body(660,*rt(-90,137),.297,15,15,"0.36 0.79 1",pi/4)
body(661,*rt(-90,137),.32,22,2,light)
body(662,*rt(-90,137),.342,2,25,light)
body(663,*rt(-90,137),.373,10,10,light,pi/4)
# Brass enclosure, vellum inscription and a separate sliding indicator for each ring.
body(700,492,180,.37,282,344,bronze)
body(701,492,180,.398,277,339,ink)
body(702,492,180,.423,271,333,paper)
body(703,492,180,.447,265,327,cream)
for i,xy in enumerate([(366,23),(618,23),(366,337),(618,337)]):
    body(705+i,*xy,.474,5,5,bronze,pi/4)
label(1000,492,34,.50,17.4,'VESPER GLASS')
label(1001,492,58,.50,10.8,'MATCH 3 GEMS TO THE BEAM')
label(1002,492,73,.50,10.5,'KEEP ALL LIT FOR 2 SECONDS')
for i,y in enumerate([86,132,178,242,300]):
    body(710+i,492,y,.476,238,1.1,bronze)
for i,(name,keys,clr) in enumerate(zip(['OUTER','MIDDLE','INNER'],['QE','AD','ZC'],colors)):
    y=108+46*i
    k=740+i*20
    body(k,380,y,.485,14,14,ink,pi/4)
    body(k+1,380,y,.508,11,11,clr,pi/4)
    body(k+2,-100,y,.53,5,5,light,pi/4)
    label(1010+i,426,y,.508,10.3,name)
    for j,key in enumerate(keys):
        x=[478,598][j]
        body(k+3+j,x,y,.482,26,27,ink)
        body(k+5+j,x,y,.513,22,23,paper)
        body(k+7+j,-100,y,.541,22,23,clr)
        label(1020+i*2+j,x,y,.567,13,key)
    body(k+9,538,y,.488,82,12,ink)
    body(k+10,538,y,.517,21,12,"0.16 0.63 0.39")
    body(k+11,538,y-9,.488,2,5,bronze)
    body(k+12,538,y+9,.488,2,5,bronze)
    body(k+13,538,y,.542,6,16,dark)
    body(k+14,538,y,.562,3,13,light)
label(1030,492,227,.515,10.4,'TAP OR HOLD TO CENTER BARS')
label(1031,431,262,.52,11.8,'LOCK {focus} S')
label(1032,565,262,.52,11.8,'SKY {sky} S')
body(805,492,284,.485,230,14,ink)
for i in range(20):
    body(810+i,387.5+11*i,284,.511,9,10,blue)
    body(840+i,-100,284,.535,9,10,'0.19 0.95 0.59')
label(1040,492,322,.517,12.2,'BEST {best_time} / 2 S')
for sound in ['tooth','steady','plate','dusk']:world.append(f'sound.{sound} {sound}.wav')
for name,value in [('active',0),('elapsed',0),('duration',1440),('limit',10),('nudge',10),
                   ('need',120),('sky',24),('focus',0),('streak',0),('best',0),('best_time',0),('bearing',-90)]:
    world.append(f'value.{name} {value}')
for i,(name,init,rate) in enumerate(zip(['outer','middle','inner'],[30,-30,-125],[-4,11.5,2.5])):
    for field,v in [('',init),('_start',init),('_rate',rate),('_hold',0),('_error',init+90),('_lit',0)]:
        world.append(f'value.{name+field} {v}')
world.append('world.complete')
Path('../game.world').write_text('\n'.join(world)+'\n')
