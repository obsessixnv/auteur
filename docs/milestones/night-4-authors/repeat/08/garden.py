"""Generate the toy garden, elbow meshes, sounds and keyboard map."""
import base64, json, math, struct, wave
from pathlib import Path
from math import sin,cos,pi

game=Path('game')
U=40
def num(x):
    return f'{x:.7f}'.rstrip('0').rstrip('.') or '0'
def coords(*a):
    return ' '.join(num(v/U) for v in a)
def emit(*args):
    lines.append(' '.join(str(v) for v in args))
def value(k,v):
    emit('value.'+k,num(v))
lines=['# Petal Pipes | scene coordinates are 40 screen pixels per metre',
       'world.gravity 0 0 0', 'world.substeps 1','1.view 10',
       '1.position 0 0 '+num(180/U/math.tan(pi/36)), '1.target 0 0 0']
def body(i,shape,x,y,z,c,gloss=.78,angle=0,model=''):
    emit(f'{i}.body static')
    emit(f'{i}.shape',shape)
    if model: emit(f'{i}.model models/{model}.gltf')
    emit(f'{i}.position',coords(x-320,180-y,z))
    if angle:
        emit(f'{i}.rotation 0 0',num(sin(-angle/2)),num(cos(-angle/2)))
    emit(f'{i}.colour',*(num(int(c[k:k+2],16)/255) for k in (0,2,4)))
    if gloss!=.78: emit(f'{i}.roughness',gloss)

def box(i,x,y,z,width,height,depth,c,**kwargs):
    body(i,'box '+coords(width,height,depth),x,y,z,c,**kwargs)
def ball(i,x,y,z,r,c,**kwargs):
    body(i,'ball '+coords(r),x,y,z,c,**kwargs)
def capsule(i,x,y,z,r,h,c,**kwargs):
    body(i,'capsule '+coords(r,h),x,y,z,c,**kwargs)
def label(i,x,y,z,size,s):
    emit(f'{i}.label',s)
    emit(f'{i}.position',coords(x-320,180-y,z))
    emit(f'{i}.size',num(size/U))

# One connected, smooth elbow, with extra rings at the two collars.
def elbow(name,radius,thick,collars):
    pos=[];norm=[];idx=[];rings=[]
    def ring(x,y,t,k=1):
        rings.append((x,y,t,k))
    ring(0,30.96,0)
    if collars:
        for y,k in [(30.25,1.13),(27,1.13),(26,1),(24.5,1.02),(23.8,1)]: ring(0,y,0,k)
    for j in range(13):
        a=j*pi/24
        ring(17-17*cos(a),17-17*sin(a),a)
    if collars:
        for x,k in [(23.8,1),(24.5,1.02),(26,1),(27,1.13),(30.25,1.13)]:ring(x,0,pi/2,k)
    ring(30.96,0,pi/2)
    around=20
    for m,(x,y,a,k) in enumerate(rings):
        for j in range(around):
            t=2*pi*j/around
            q=k*radius*cos(t)
            pos.append([x+q*cos(a),y+q*sin(a),thick*k*sin(t)])
            n=[thick*cos(t)*cos(a),thick*cos(t)*sin(a),radius*sin(t)]
            norm.append([v/math.hypot(*n) for v in n])
            if m:
                a0=(m-1)*around+j; a1=(m-1)*around+(j+1)%around
                idx.extend([a0,a1,a1+around,a0,a1+around,a0+around])
    # Cap each end using existing rim vertices.
    end=(len(rings)-1)*around
    for j in range(1,around-1):
        idx.extend([0,j+1,j,end,end+j,end+j+1])
    low=[min(c) for c in zip(*pos)]
    high=[max(c) for c in zip(*pos)]
    offset=[(a+b)/2 for a,b in zip(low,high)]
    pos=[[(x-o)/U for x,o in zip(v,offset)] for v in pos]
    scale=max(b-a for a,b in zip(low,high))/U
    data=b'';views=[];attrs=[]
    for items,typ,component,fmt,tar in [(pos,'VEC3',5126,'<fff',34962),(norm,'VEC3',5126,'<fff',34962),([[i] for i in idx],'SCALAR',5123,'<H',34963)]:
        buf=b''.join(struct.pack(fmt,*v) for v in items)
        views.append(dict(buffer=0,byteOffset=len(data),byteLength=len(buf),target=tar))
        attrs.append(dict(bufferView=len(views)-1,componentType=component,count=len(items),type=typ,min=list(map(min,zip(*items))),max=list(map(max,zip(*items)))))
        data+=buf
    obj=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0)],meshes=[dict(primitives=[dict(attributes=dict(POSITION=0,NORMAL=1),indices=2)])],accessors=attrs,bufferViews=views,buffers=[dict(byteLength=len(data),uri='data:application/octet-stream;base64,'+base64.b64encode(data).decode())])
    (game/'models'/f'{name}.gltf').write_text(json.dumps(obj,separators=(',',':'))+'\n')
    (game/'models'/f'{name}.recipe').write_text(f'provider fixture\nprompt Garden elbow {name}\nseed 8\nscale {scale}\ntriangles {len(idx)//3}\n')
    return offset[0]
outer=elbow('brass',12.2,5.9,True)
inner=elbow('channel',6.8,2.1,False)
for name,px in [('brass_offset',outer),('channel_offset',inner),('cell',62),('first_x',-155),('first_y',93),('metal_depth',0),('water_depth',5.65),('ripple_depth',9),('waterline_y',-120),('rise',203),('bend',17),('face_x',253),('face_y',29),('bloom_radius',24),('bud_radius',14),('intake_depth',38)]:
    value(name,px/U)
for k,v in [('turns',0),('cursor',6),('flood',0),('seconds',30),('elapsed',0),('limit',1800),('filled',1),('travel',6),('levels',15),('columns',6),('rows',4),('inlet',6),('outlet',23)]:
    value(k,v)
for k in ['tap','turn','pour','bloom','flooded','warning']:
    emit(f'sound.{k} {k}.wav')
# Keypad, flood gauge and enamel frame.
pine='103c3b';deep='082932';paper='fff2bc';green='79bd6f';aqua='11ceff';coral='ff4838'
box(2,320,180,-25,740,444,8,deep)
box(3,320,27,-10,622,38,7,paper)
box(4,320,333,-10,622,36,7,paper)
box(5,320,180,-17,382,258,5,pine)
box(6,67,180,-17,114,250,6,'a5d992')
box(7,573,180,-17,114,250,6,'a5d992')
label(8,137,27,1,17,'PETAL PIPES')
label(9,303,27,1,14,'FLOOD {flood}%')
box(10,496,27,-4,235,22,3,'a6d795')
label(11,496,27,-1,12,'LINK TANK TO FLOWER')
box(26,496,27,-13,235,21,2,pine)
for j in range(15):
    box(30+j,388+15.4*j,27,-7,13,14,2,aqua if j<12 else coral)
for j in range(6):
    a=j*pi/3
    ball(12+j,34+9*cos(a),27+9*sin(a),0,5.2,coral)
ball(18,34,27,3,6,'ffbe23')
label(19,320,333,-4,12,'ARROWS MOVE    CLICK / SPACE TURN    Q REVERSE    R RESET')
# Water tank with its brass side outlet, gauge and feet.
label(50,67,76,-2,15,'TANK')
box(51,67,144,-8,80,98,8,'245867')
box(52,67,144,-2,68,85,5,'1bcdf9',gloss=.33)
box(53,67,108,2,67,8,2,'94efff')
box(54,67,97,2,88,10,5,'ffc24d')
box(55,67,191,2,88,10,5,'ffc24d')
for j in range(5):box(56+j,45 if j%2==0 else 42,120+14*j,4,14 if j%2==0 else 8,3,2,paper)
for j,x in enumerate([36,98]):
    box(62+j,x,201,-8,9,10,3,pine)
    for m,y in enumerate([97,191]):ball(64+2*j+m,x,y,6,2.8,pine)
box(68,114,149,0,40,24,7,'ffc450')
box(69,114,149,5,40,13,4,aqua)
box(70,98,149,3,6,30,5,'ffe287')
box(71,67,252,-10,100,86,3,paper)
label(72,67,226,0,11.8,'SEC LEFT')
label(73,67,253,0,23,'{seconds}')
label(74,67,282,0,10,'TURNS {turns}')
# Garden.
label(80,573,76,-2,15,'FLOWER')
box(81,573,288,-9,100,20,4,'609845')
box(82,573,279,-6,111,12,3,'79bb30')
box(83,573,273,-3,56,40,5,'eb5d32')
box(84,573,250,1,70,12,4,'ff9c3e')
box(85,525.5,271.5,32,46,24,7,'ffc450')
box(86,525.5,271.5,37,46,13,4,'244555')
box(87,525.5,271.5,-50,46,13,4,aqua)
box(88,545.5,271.5,39,6,28,5,'ffe287')
box(89,573,206,-3,7,82,3,'126238')
capsule(90,556,218,-2,8,24,'27933d',angle=-.92)
capsule(91,590,202,-2,8,24,'3da236',angle=.87)
for j in range(8):
    a=pi*j/4
    capsule(100+j,573+14*sin(a),151-14*cos(a),1,10,10,'ff385b' if j%2 else 'ff7688',angle=a)
ball(108,573,151,7,15,'ffbd14',gloss=.5)
for j in range(2): ball(109+j,568+10*j,150,21,2.1,deep)
# Flood water occupies the flower bed from bottom up.
for j in range(15):
    box(120+j,570,300-(j+.5)*203/15,-50,106,14.2,1.5,'108dd8' if j%2 else '159be0')
box(135,570,300,-50,106,4,1,'90f4ff')
for j in range(3):box(136+j,540+30*j,300,-50,17,3,1,'6ed9ff')
for j in range(7):
    ball(140+j,534+(37*j)%74,480,29,2.4+(j%3),'62dfff',gloss=.23)
# Initial quarter-turns, clockwise from an elbow joining north and east.
# -1 is a fixed patch of mint leaves.
tiles=[1,-1,2,2,0,2,
       2,0,2,0,0,1,
       3,3,-1,1,1,2,
       0,1,-1,3,2,2]
for j,d in enumerate(tiles):
    x=165+62*(j%6);y=87+62*(j//6)
    value(f'pipe_{j}',d)
    value(f'start_{j}',d)
    base=200+5*j
    box(base,x,y,-10,59,59,4,('408076' if (j//6+j%6)%2 else '488b7a') if d>=0 else '236345')
    if d<0:
        capsule(base+1,x-8,y+5,-1,6,13,'78bd35',angle=-.85)
        capsule(base+2,x+7,y-4,-1,7,18,'a3de38',angle=.57)
        continue
    for k,offset,model,c,z in [(1,outer,'brass','ffd671',0),(2,inner,'channel','112f3e',5.65),(3,inner,'channel',aqua,5.65)]:
        u=[1,1,-1,-1][d];v=[1,-1,-1,1][d]
        active=(k==1 or (k==3)==(j==6))
        box(base+k,x+offset*u,y-offset*v if active else 600,z,20,20,5,c,angle=d*pi/2,gloss=.37,model=model)
# The cursor is a gold border, with a warmer tile face.
box(330,165,149,-7.5,61,61,1,'ffb307')
box(331,165,149,-6.5,52,52,1,'b85825')
for j in range(3):
    ball(340+j,320,600,9.3,3.8,'acffff',gloss=.26)
emit('world.complete')
(game/'game.world').write_text('\n'.join(lines)+'\n')
(game/'play.keys').write_text('''left left
right right
up up
down down
a left
d right
w up
s down
space turn
e turn
q back
r reset
pad_left left
pad_right right
pad_up up
pad_down down
pad_south turn
pad_east back
pad_start reset
''')

def audio(name,tones):
    frames=[]
    for freq,duration,glide in tones:
        count=int(24000*duration)
        for t in range(count):
            x=t/count
            a=2*pi*freq*duration*x*(1+glide*x*.5)
            v=(sin(a)+.21*sin(2*a)+.08*sin(3*a))*min(1,x*15)*(1-x)**1.6
            frames.append(int(11000*v))
    with wave.open(str(game/(name+'.wav')),'wb') as f:
        f.setparams((1,2,24000,0,'NONE','NONE'))
        f.writeframes(struct.pack('<'+'h'*len(frames),*frames))
audio('tap',[(420,.05,.22)])
audio('turn',[(355,.042,-.2),(235,.066,-.18)])
audio('pour',[(590,.085,.25),(770,.14,.12)])
audio('bloom',[(f,d,.012) for f,d in [(523,.11),(659,.11),(784,.11),(1046,.38)]])
audio('flooded',[(f,.23,-.25) for f in [392,330,262,196]])
audio('warning',[(630,.10,-.1)])
