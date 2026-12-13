"""Generate this game's rink and original turned stone geometry."""
import base64, json, math, struct
from pathlib import Path
out=Path('game')
def lathe(name, profile, segments=48):
    positions=[]
    normals=[]
    triangles=[]
    # Profile runs from the underside centre to the top centre.
    for (r0,h0),(r1,h1) in zip(profile,profile[1:]):
        dr=r1-r0
        dh=h1-h0
        length=math.hypot(dr,dh)
        start=len(positions)
        for i in range(segments):
            c=math.cos(math.tau*i/segments)
            s=math.sin(math.tau*i/segments)
            for r,h in [(r0,h0),(r1,h1)]:
                positions.append([r*c,h,r*s])
                normals.append([dh*c/length,-dr/length,dh*s/length])
            a=start+2*i
            b=start+2*((i+1)%segments)
            if r0: triangles.append([a,a+1,b])
            if r1: triangles.append([b,a+1,b+1])
    raw=bytearray()
    views=[]
    access=[]
    for j,vals in enumerate((positions,normals,triangles)):
        fmt='<HHH' if j==2 else '<fff'
        buf=b''.join(struct.pack(fmt,*v) for v in vals)
        views.append(dict(buffer=0,byteOffset=len(raw),byteLength=len(buf),target=34963 if j==2 else 34962))
        access.append(dict(bufferView=j,componentType=5123 if j==2 else 5126,count=len(vals)*(3 if j==2 else 1),type='SCALAR' if j==2 else 'VEC3'))
        if j==0:
            access[-1].update(min=list(map(min,zip(*vals))),max=list(map(max,zip(*vals))))
        raw.extend(buf)
    data=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0)],meshes=[dict(primitives=[dict(attributes=dict(POSITION=0,NORMAL=1),indices=2)])],accessors=access,bufferViews=views,buffers=[dict(uri='data:application/octet-stream;base64,'+base64.b64encode(raw).decode(),byteLength=len(raw))])
    (out/'models'/f'{name}.gltf').write_text(json.dumps(data,separators=(',',':'))+'\n')
    (out/'models'/f'{name}.recipe').write_text(f'provider fixture\nprompt Hand turned {name} for the curling rink\nseed 0\nscale 1\ntriangles {len(triangles)}\n')
def plate(name,r,h,n):
    lathe(name,[(0,-h/2),(r,-h/2),(r,h/2),(0,h/2)],n)
for i,r in enumerate([2.2,1.67,1.13,.575]):
    plate('ring'+str(i),r,.008,80)
lathe('granite',[(0,-.116),(.306,-.116),(.367,-.07),(.37,.005),(.353,.055),(.298,.103),(.255,.116),(0,.116)])
lathe('bonnet',[(0,-.036),(.272,-.036),(.277,-.016),(.257,.02),(.204,.036),(0,.036)],32)
plate('pip',.12,.025,20)
plate('bead',.065,.024,16)

world=['# LAST STONE  /  west hack, east house','world.gravity 0 0 0','900.view 21.239311','900.position 0 24 0.02','900.target 0 0 0','']
def num(n): return f'{n:.7g}'
def vec(*v):return ' '.join(map(num,v))
def body(i,x,y,z,shape,c,model=None,a=0,rough=.8):
    world.extend([f'{i}.body static',f'{i}.position '+vec(x,y,z),f'{i}.shape '+shape,f'{i}.colour '+vec(*c)])
    if a:world.append(f'{i}.rotation '+vec(0,math.sin(a/2),0,math.cos(a/2)))
    if model:world.append(f'{i}.model models/{model}.gltf')
    if rough!=.8:world.append(f'{i}.roughness {rough}')
def box(i,x,y,z,w,h,d,c,a=0):body(i,x,y,z,'box '+vec(w,h,d),c,a=a)
def rect(i,x,y,z,w,d,c):box(i,x,y-.02,z,w,.04,d,c)
def panel(i,x,z,w,d,c):rect(i,(x-320)/40,0,(z-180)/40,w/40,d/40,c)
def label(i,x,z,h,t):
    world.extend([f'{i}.label {t}',f'{i}.size '+num(h/40),f'{i}.position '+vec((x-320)/40,.048,(z-180)/40)])
def disk(i,x,y,z,r,c,m,rough=.8):body(i,x,y,z,'ball '+num(r),c,m,rough=rough)
navy=(.012,.03,.076)
teal=(.04,.43,.54)
mint=(.29,.79,.78)
line=(.47,.72,.81)
ice=(.78,.936,.976)
white=(.98,.995,1)
gold=(1,.65,.023)
blue=(.02,.16,.99)
red=(.93,.11,.18)
slate=(.105,.18,.27)
metal=(.17,.235,.32)
amber=(.94,.39,.015)
rect(1,0,-.16,0,24,16,navy)
rect(2,0,0,0,14.95,5.25,ice)
rect(3,0,-.086,0,15.34,5.69,teal)
rect(4,0,-.052,0,15.17,5.49,white)
for i,(r,c) in enumerate(zip([2.2,1.67,1.13,.575],[teal,white,red,white])):
    disk(5+i,4.4,.004+i*.008,0,r,c,'ring'+str(i))
rect(10,0,.035,0,14.95,.023,line)
rect(11,4.4,.038,0,.026,5.25,line)
disk(12,4.4,.053,0,.12,navy,'pip')
rect(13,1.39,.012,0,.072,5.25,red)
rect(14,-5.64,.008,0,.044,5.25,line)
rect(15,-7.02,.009,0,.134,4.38,teal)
rect(16,-6.93,.02,0,.33,.79,slate)
for j,s in enumerate([-1,1]):
    rect(17+j,-6.93,.02,s*1.35,.265,.65,line)
    for k in range(10):
        rect(20+j*10+k,-5.0+.61*k,.01,2.52*s,.044,.21 if k%3==0 else .109,teal)
    for k in range(3):
        box(41+j*3+k,7.045,.0,(1.89-k*.38)*s,.42,.015,.15,line,.24*s)
world.append('\n# Four stones, each with a bevelled rim, coloured cap and rotating grip.')
for i,(x,z) in enumerate([(4.7,-.59),(-6.4,0),(-6.4,-1.35),(-6.4,1.35)]):
    k=100+10*i
    disk(k,x,.19,z,.37,metal,'granite',.26)
    disk(k+1,x,.342,z,.277,blue if i==0 else gold,'bonnet',.4)
    box(k+2,x,.403,z,.35,.05,.077,white if i==0 else navy)
    box(k+3,x-.137,.407,z,.074,.061,.14,white if i==0 else navy)
    for v in ['vx','vz','spin','rot']:world.append(f'value.{v}{i} 0')
world.append('\n# Shot guide and curl indicator')
for i in range(12):
    disk(150+i,0,-2,0,.065,amber,'bead')
for i in range(2):
    box(165+i,0,-2,0,.41,.026,.072,navy)
world.append('\n# Score strip')
panel(200,94,32,158,44,gold)
panel(201,298,32,236,44,ice)
panel(202,524,32,202,44,white)
label(210,94,32,16,'LAST STONE')
label(211,298,32,13,'GET CLOSER TO CENTRE')
for i,(x,c,t) in enumerate([(442,gold,'YOU'),(540,blue,'RIVAL')]):
    disk(215+i,(x-320)/40,.016,(32-180)/40,.12,c,'pip')
    label(217+i,x+35,23,10,t)
    label(219+i,x+35,40,11,'{best} CM' if i==0 else '{rival} CM')
rect(221,(477-320)/40,.075,(40-180)/40,1.49,.33,white)
rect(222,(477-320)/40,.09,(40-180)/40,.35,.043,slate)
world.append('\n# Control strip')
panel(230,85,328,140,44,ice)
panel(231,239,328,154,44,white)
panel(232,380,328,114,44,mint)
panel(233,535,328,180,44,gold)
label(240,85,328,13,'W/S AIM {aim}')
label(241,239,321,12,'A/D PWR {power}%')
rect(242,(239-320)/40,.01,(339-180)/40,3.21,.104,line)
rect(243,(239-320)/40+3.21*(25/55-.5),.028,(339-180)/40,.102,.28,navy)
label(244,370,328,12,'C CURL')
box(245,2.409,.014,3.7,.065,.028,.4,navy)
for i in range(2):box(246+i,0,-2,0,.255,.033,.062,navy)
label(250,535,328,12,'SPACE THROW {next}/3')
world.extend(['','value.aim 0','value.power 70','value.curl 1','value.next 1','value.thrown 0','value.moving 0','value.best 0','value.rival 66','value.repeat_aim 0','value.repeat_power 0','value.drag 5.4','value.speed 0.135','value.bend 0.19','value.bounce 0.42','value.impact 0.93','value.hack -6.4','world.complete'])
# Short cue sounds built from damped tones and a brushed-noise release.
import wave, random
rng=random.Random(2863)
def cue(name,notes):
    samples=[0.] * int(22050*(.02+max(t+d for t,d,f,v in notes)))
    for t,d,f,v in notes:
        prior=0.
        for i in range(int(22050*d)):
            age=i/22050
            prior=.78*prior+.22*rng.uniform(-1,1)
            raw=math.sin(math.tau*f*age)+.17*math.sin(math.tau*2.013*f*age) if f else prior
            samples[int(t*22050)+i]+=raw*v*min(1,i/50)*math.exp(-5*age/d)
    with wave.open(str(out/(name+'.wav')),'wb') as wav:
        wav.setparams((1,2,22050,0,'NONE','not compressed'))
        wav.writeframes(b''.join(struct.pack('<h',int(30000*s)) for s in samples))
    world.insert(-1,f'sound.{name} {name}.wav')
cue('release',[(0,.59,0,.49),(0,.12,181,.10)])
cue('tap',[(0,.18,658,.35),(0,.10,1155,.26),(0,.05,0,.8)])
cue('ready',[(0,.18,700,.14)])
cue('win',[(j*.105,.48,n,.24) for j,n in enumerate([523,659,784,1047])])
cue('loss',[(j*.17,.44,n,.22) for j,n in enumerate([392,330,247])])
world[-1:-1]=['value.rival_x 4.7','value.rival_z -0.59']
(out/'game.world').write_text('\n'.join(world)+'\n')
