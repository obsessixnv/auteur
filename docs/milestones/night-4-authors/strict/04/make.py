"""Generate the promenade, fabric panels and three short acoustic cues."""
from pathlib import Path
import math, struct, random, json, base64, wave
from math import sin,cos,pi
out=Path('game')
rng=random.Random(274)
rows=[]
def fmt(*args): return ' '.join(f'{a:.7g}' if isinstance(a,float) else str(a) for a in args)
def emit(*args): rows.append(fmt(*args))
def body(i,x,y,z,shape,c,a=0):
    emit(f'{i}.body static')
    emit(f'{i}.shape',shape)
    emit(f'{i}.position',x,y,z)
    emit(f'{i}.colour',*(int(c[n:n+2],16)/255 for n in (0,2,4)))
    if a: emit(f'{i}.rotation',0,0,sin(a/2),cos(a/2))
def box(i,x,y,z,w,h,d,c,a=0):
    body(i,x,y,z,fmt('box',w,h,d),c,a)
def ball(i,x,y,z,r,c):
    body(i,x,y,z,fmt('ball',r),c)
def label(i,x,y,z,s,h):
    emit(f'{i}.label',s)
    emit(f'{i}.position',x,y,z)
    emit(f'{i}.size',h)
def cue(name,notes,duration):
    data=[]
    for j in range(int(24000*duration)):
        t=j/24000
        sig=0
        for start,f in notes:
            u=t-start
            if u>=0:
                sig+=min(1,u*190)*math.exp(-7*u)*(sin(2*pi*u*f)+.32*sin(4*pi*u*f))
        data.append(round(8800*sig*min(1,(duration-t)*25)))
    with wave.open(str(out/f'sound/{name}.wav'),'wb') as wav:
        wav.setparams((1,2,24000,0,'NONE',''))
        wav.writeframes(struct.pack(f'<{len(data)}h',*data))
    emit(f'sound.{name} sound/{name}.wav')
def fabric():
    # A scalloped cloth gore, repeated around a vertical axis.
    v=[]; n=[]; f=[]
    around=8
    for j in range(19):
        lat=-1.52+j*(3.04/18)
        for k in range(around+1):
            lng=2*pi/10*(k/around-.5)
            puff=.96+.04*sin(pi*k/around)
            radius=.79*cos(lat)*puff
            v.append([radius*sin(lng),.79*sin(lat),radius*cos(lng)])
            n.append([cos(lat)*sin(lng),sin(lat),cos(lat)*cos(lng)])
            if j and k:
                a=len(v)-1
                b=a-around-1
                f.extend([b-1,b,a,b-1,a,a-1])
    raw=bytearray(); views=[]; accessors=[]
    for data,form,kind in [(v,'fff','VEC3'),(n,'fff','VEC3'),([(x,) for x in f],'H','SCALAR')]:
        offset=len(raw)
        for vals in data: raw.extend(struct.pack('<'+form,*vals))
        views.append(dict(buffer=0,byteOffset=offset,byteLength=len(raw)-offset))
        accessors.append(dict(bufferView=len(views)-1,componentType=5123 if form=='H' else 5126,count=len(data),type=kind))
    accessors[0].update(min=list(map(min,zip(*v))),max=list(map(max,zip(*v))))
    model=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0)],
               meshes=[dict(primitives=[dict(attributes=dict(POSITION=0,NORMAL=1),indices=2)])],
               buffers=[dict(byteLength=len(raw),uri='data:application/octet-stream;base64,'+base64.b64encode(raw).decode())],
               bufferViews=views,accessors=accessors)
    (out/'models/silk.gltf').write_text(json.dumps(model))
    (out/'models/silk.recipe').write_text('provider fixture\nprompt Scalloped silk panel for a circus balloon\nseed 0\nscale 1\ntriangles 288\n')
fabric()
emit('# Fanfare   /   a two-seat parade above the canal')
emit('world.gravity 0 0 0')
emit('9000.view 5.72481045')
emit('9000.position 4.5 0 90')
emit('9000.target 4.5 0 0')
for name,v in dict(distance=0,altitude=.12,climb=0,line=2.44,started=0,gates=0,bells=0,first=0,second=0,hit=0,points=0,speed=.04,max_height=2.58,min_height=-.83,short_line=1.43,long_line=2.44).items():
    emit(f'value.{name}',v)
cue('bell',[(0,1050),(.08,1580)],.52)
cue('finish',[(0,523),(.1,659),(.2,784),(.32,1046),(.48,1318),(.48,1568)],1.2)
cue('snag',[(0,294),(.1,220),(.21,146),(.4,110)],1.1)
cream='fff4bf'; gold='ffb019'; red='f32929'; navy='19213e'; plum='442645'; pink='fc7448'
teal='106979'; mint='79ece2'; aqua='35b7b2'; sky='78def8'; white='fffce1'
emit('# The ten cloth panels share one bounding sphere.')
for i in range(10):
    ball(10+i,0,.12,0,.79,red if i%2==0 else gold)
    emit(f'{10+i}.model models/silk.gltf')
    emit(f'{10+i}.rotation 0',sin(pi*i/10),0,cos(pi*i/10))
ball(20,0,.9,0,.073,gold)
box(21,0,-.565,0,.62,.125,.32,red)
box(22,0,-.647,0,.5,.065,.33,gold)
box(23,0,-.719,0,.41,.09,.26,navy)
ball(24,0,.12,.756,.238,cream)
box(25,0,.12,1.005,.217,.217,.025,red,pi/4)
ball(26,0,.12,1.036,.067,gold)
ball(27,0,-20,.27,.112,gold)
ball(28,0,-20,.34,.071,cream)
for i in range(10):
    box(30+i,(-1 if i<5 else 1)*.19,-1-(i%5)*.24,.05+i*.009,.036,.305,.035,plum)
box(40,0,-2.32,0,.79,.53,.44,plum)
box(41,0,-2.32,.231,.71,.42,.045,'d56c19')
box(42,0,-2.13,.265,.83,.11,.08,gold)
box(43,0,-2.51,.26,.70,.065,.082,gold)
for i in range(3): box(44+i,(i-1)*.23,-2.32,.28,.05,.30,.05,gold)
ball(47,-.02,-1.99,.1,.132,cream)
ball(48,.085,-2,.224,.061,red)
box(49,-.05,-1.86,.1,.23,.09,.17,navy,-.12)
emit('# The five solid spans. Their body shapes define the course.')
for idx,top in enumerate([.35,.52,.62]):
    x=7.5+16*idx
    i=1000+idx*100
    wall=['ee7341','dd5261','ee794d'][idx]
    box(100+2*idx,x,top-2.25,0,3,4.5,.58,wall)
    box(i,x,top-.25,.35,2.98,.42,.17,plum)
    box(i+1,x,top-.045,.46,3,.09,.13,gold)
    box(i+2,x,top-.46,.48,2.98,.065,.12,cream)
    for k in range(9): ball(i+3+k,x+(k-4)*.322,top-.25,.468,.069,cream)
    for k in range(3):
        for j in range(3):
            cx=x+(k-1)*.89; cy=top-1.10-j*1.03; a=i+15+5*(j*3+k)
            box(a,cx,cy,.315,.57,.74,.1,cream)
            box(a+1,cx,cy,.38,.46,.64,.06,navy)
            box(a+2,cx,cy+.1,.44,.36,.33,.07,'ffc85f' if (j+k)%2 else mint)
            box(a+3,cx,cy-.39,.49,.67,.085,.14,plum)
            box(a+4,cx,cy+.1,.48,.042,.38,.06,plum)
for idx in range(2):
    x=15.5+16*idx; bottom=[.52,.25][idx]; i=1400+idx*100
    box(101+2*idx,x,bottom+.415,0,3,.83,.66,teal)
    box(i,x,bottom+.09,.406,3,.18,.18,navy)
    box(i+1,x,bottom+.745,.415,3,.17,.16,navy)
    box(i+2,x,bottom+.039,.524,3,.078,.075,gold)
    for k in range(5):
        cx=x+(k-2)*.586
        box(i+3+k,cx,bottom+.415,.373,.61,.104,.082,mint,.8 if k%2 else -.8)
        ball(i+9+k,cx,bottom+.118,.51,.054,gold)
    for k in range(2):
        px=x+(k-.5)*2.45
        box(i+15+k,px,bottom+2.6,-.1,.38,3.8,.4,teal)
        box(i+17+k,px,bottom+2.6,.14,.12,3.8,.12,aqua)
        box(i+19+k,px,bottom+1,.24,.53,.31,.12,navy)
        box(i+21+k,x,bottom+2.38,-.27,.15,3.62,.15,aqua,.73 if k else -.73)
    box(i+23,x,bottom+1.52,.27,2.13,.61,.2,navy)
    box(i+24,x,bottom+1.52,.43,1.96,.49,.15,cream)
    label(9100+idx,x,bottom+1.52,.55,'BRIDGE '+str(1+idx),.241)
    j=200+idx*10
    ball(j,x,-3.15,.2,.29,gold)
    ball(j+1,x,-2.875,.2,.091,plum)
    box(j+2,x,-3.32,.38,.66,.097,.09,cream)
    ball(j+3,x,-3.415,.24,.084,gold)
    ball(j+4,x-.082,-3.06,.431,.073,cream)
emit('# Finish line and the striped big top')
box(150,44,-3.38,-.66,.08,.8,.2,plum)
box(1622,44.36,2.71,-1.15,.85,.10,.10,gold)
for j in range(13):
    box(1600+j,44,-3.13+j*.525,-.91,.068,.274,.14,cream)
box(1620,46.13,2.71,-1.2,2.87,.81,.21,plum)
box(1621,46.13,2.71,-1.01,2.68,.64,.15,gold)
label(9105,46.13,2.71,-.84,'FINISH',.355)
for j in range(11):
    c=red if j%2==0 else cream
    box(1630+j,48.5+(j-5)*.46,-2.79,-1.5,.461,2.6,.42,c)
    box(1650+j,48.5+(j-5)*.23,-.52,-1.58+.012*j,.38,math.hypot((j-5)*.46,2.2),.24,c,math.atan2((j-5)*.46,2.2))
    ball(1670+j,48.5+(j-5)*.46,-1.58,-1.16,.237,c)
box(1681,48.5,.89,-1.42,.054,.92,.07,plum)
box(1682,48.87,1.18,-1.42,.78,.37,.075,gold)
box(1683,48.5,-3.04,-1.16,1.38,1.67,.18,plum)
emit('# Painted sky and the far bank')
box(3000,24,0,-18,85,16,.22,sky)
box(3001,24,-2.13,-17.6,84,5.51,.2,'9ee7ee')
box(3002,24,-2.68,-17.3,84,4.4,.2,'d9f4dc')
ball(3010,10.43,2.4,-14,1.01,'ffda64')
for j in range(17):
    x=-5+j*4.05; y=rng.uniform(1.16,3.54)
    for k in range(4): ball(3030+j*4+k,x+k*.47,y+.095*(k%2),-10+.21*k,[.338,.552,.41,.26][k],white)
for j in range(44):
    x=-6+1.52*j; t=rng.uniform(-1.88,-.28)
    c=rng.choice(['77b7c9','6098bb','8dcac1','719cbe'])
    box(3200+j*3,x,t-2.36,-7.2,1.55,4.72,.72,c)
    box(3201+j*3,x-.12,t-.14,-7.69,1.04,.98,.44,c)
    box(3202+j*3,x-.12,t+.39,-7.62,1.15,.115,.47,'b3e1d6')
for j in range(31):
    x=-5+2.08*j; t=rng.uniform(-2.87,-1.67)
    c=rng.choice(['498599','7084ad','8f789a'])
    box(3400+j*6,x,t-1.48,-4.7,2.07,2.96,.58,c)
    for k in range(4):
        box(3401+j*6+k,x+(k-1.5)*.43,t-.41,-4.36,.213,.38,.11,rng.choice(['ffdd8d','aedcdf']))
    box(3405+j*6,x,t,-4.5,2.07,.091,.65,'ffd593')
box(3900,24,-4.29,-.6,80,1.34,.4,'239fac')
box(3901,24,-3.64,-.33,80,.063,.17,'bef5e4')
for j in range(59):
    box(3910+j,-5+j*1.08,-3.74-.04*(j%3),-.22,rng.uniform(.24,.92),.045,.066,mint)
emit('world.complete')
(out/'game.world').write_text('\n'.join(rows)+'\n')
