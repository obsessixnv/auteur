from pathlib import Path
import math, wave, struct
from random import Random
random=Random(42)
g=Path('game')
out=['# Pine Junction   /   a two-train dispatch board','world.gravity 0 0 0','1.view 28.7','1.position 0 25.8 5.5','1.target 0 0 0.14']
# Colours are in linear RGB.
navy=(.032,.063,.101)
shadow=(.022,.035,.050)
cream=(1,.894,.63)
white=(.98,1,1)
aqua=(.14,.42,.42)
grass=(.17,.43,.315)
jade=(.04,.25,.185)
birch=(.59,.806,.49)
pine=(.055,.255,.145)
river=(.025,.278,.475)
gold=(1,.39,.02)
blue=(.012,.238,1)
teal=(.10,.7,.73)
yellow=(1,.87,.045)
timber=(.245,.126,.069)
steel=(.67,.76,.76)
def line(a,k,*vs):
    out.append(f'{a}.{k} '+' '.join(str(round(v,6)) if isinstance(v,float) else str(v) for v in vs))
def val(k,v): line('value',k,v)
def note(s):out.append('\n# '+s)
ident=999
def body(size,pos,col,id=None,angle=0,rough=None):
    global ident
    if id is None:
        ident+=1
        id=ident
    line(id,'body','static')
    if isinstance(size,tuple):line(id,'shape','box',*size)
    else:line(id,'shape','ball',size)
    line(id,'position',*pos)
    if angle: line(id,'rotation',0,-math.sin(angle/2),0,math.cos(angle/2))
    line(id,'colour',*col)
    if rough is not None: line(id,'roughness',rough)
    return id
def label(text,x,y,z,h):
    global ident
    ident+=1
    line(ident,'label',text)
    line(ident,'position',x,y,z)
    line(ident,'size',h)
note('Signal cabin')
for key,v in {
    'running':0,'signal':0,'delivered':0,'fault':0,'roll':0,
    'speed':3,'gold_bypass':0,'blue_bypass':0,'platform':0,
    'gold_node':100,'blue_node':200,'gold_next':101,'blue_next':201,
    'gold_progress':0,'blue_progress':0,'gold_route':0,'blue_route':0,
    'gold_angle':0,'blue_angle':0,'gold_sent':0,'blue_sent':0
}.items():val(key,v)
for key in ['points','whistle','dings','crash','arrival','wrong']:
    line('sound',key,key+'.wav')
note('River and trestle')
body((40,.45,30),(0,-.65,0),navy)
body((23.35,.35,11.06),(0,-.4,-.17),(.69,.45,.185))
body((23.12,.36,10.89),(0,-.335,-.17),shadow)
body((22.94,.27,10.68),(0,-.135,-.17),grass)
for side in [-1,1]:
    body((.42,.09,10.7),(.38+side*1.41,.006,-.17),(.59,.59,.31))
body((2.61,.12,10.76),(.38,.01,-.17),river)
for j in range(25):
    z=random.uniform(-5.25,4.92)
    if abs(z)<.95:continue
    body((.033,.02,random.uniform(.13,.74)),(random.uniform(-.72,1.49),.079,z),random.choice([aqua,(.21,.68,.65),(.08,.51,.73)]))
body((3.75,.16,1.36),(.38,.044,0),timber)
for s in [-1,1]:
    body((3.65,.105,.087),(.38,.19,s*.608),cream)
    for k in range(6):
        body((.125,.23,.145),(-1.42+.72*k,.18,s*.61),navy)
# Title board. Right of it the signal cabin gives context-sensitive instructions.
body((6.4,.15,1.25),(-8.24,.15,-5.985),gold)
body((6.25,.17,1.12),(-8.24,.20,-5.985),cream)
label('PINE JUNCTION',-8.24,.52,-5.985,.49)
note('Platform 0 is blue at the top. Platform 1 is gold at the bottom.')
for s,c,name in [(-1,blue,'BLUE'),(1,gold,'GOLD')]:
    x=8.75
    z=s*2.65
    body((4.68,.22,2.77),(x,.022,z+s*.425),navy)
    body((4.55,.23,2.64),(x,.043,z+s*.425),c)
    body((4.19,.095,1.1),(x,.177,z),shadow)
    body((3.16,.145,.83),(x,.202,z+s*1.14),cream)
    label(name,x,.531,z+s*1.14,.45)
    for dx in [-1.77,1.77]:
        body((.145,.126,.79),(x+dx,.20,z+s*1.14),white)
    body((.185,.39,1.06),(10.58,.34,z),navy)
    for dz in [-.27,.27]:
        body((.19,.16,.195),(10.58,.535,z+dz),white)
# Track nodes are the dark sleepers under each waypoint. Read their X and Z in the rules.
nodes={}
edges=[]
for base,s in [(100,-1),(200,1)]:
    nodes[base]=(-9.8,s*1.72)
    nodes[base+1]=(-7.75,s*1.72)
    nodes[base+2]=(-3.95,s*1.72)
    for i,(x,z) in enumerate([(-3.45,1.64),(-3.05,1.41),(-2.05,.37),(-1.65,.1)]):
        nodes[base+3+i]=(x,z*s)
    for i,(x,z) in enumerate([(-7.05,2.43),(-6.8,3.5),(-6.5,4.15),(-5.85,4.45),(-5.2,4.15),(-4.9,3.5),(-4.65,2.43)]):
        nodes[base+10+i]=(x,z*s)
    nodes[base+20]=(-10.92,s*1.72)
    edges.append([base+20,base,base+1,base+2,base+3,base+4,base+5,base+6,300])
    edges.append([base+1]+list(range(base+10,base+17))+[base+2])
nodes.update({300:(-1.2,0),301:(1.55,0),302:(2.9,0)})
edges.append([300,301,302])
for base,s in [(303,-1),(313,1)]:
    for i,(x,z) in enumerate([(3.45,.23),(5.6,2.4),(6.2,2.65),(9.45,2.65),(10.44,2.65)]):
        nodes[base+i]=(x,z*s)
    edges.append([302]+list(range(base,base+5)))
note('Rails, ballast and ties')
marked=set()
for edge in edges:
    for a,b in zip(edge,edge[1:]):
        x,z=nodes[a]
        xp,zp=nodes[b]
        dx,dz=xp-x,zp-z
        th=math.atan2(dz,dx)
        d=math.hypot(dx,dz)
        xm,zm=(x+xp)/2,(z+zp)/2
        height=0.00006*a
        body((d+.16,.073,.816),(xm,.201+height,zm),(.135,.18,.196),angle=th)
        n=max(1,round(d/.34))
        for k in range(n+1):
            ident_tie=None
            if k in [0,n]:
                ident_tie=a if k==0 else b
                if ident_tie in marked:continue
                marked.add(ident_tie)
            body((.126,.04,.953),(x+k*dx/n,.264+height,z+k*dz/n),(.286,.172,.095),ident_tie,th)
        for s in [-1,1]:
            body((d+.135,.064,.074),(xm-s*.221*dz/d,.318+height,zm+s*.221*dx/d),steel,angle=th,rough=.42)
note('Yellow switch blades with lettered lever boxes alongside')
for i,(node,next_node,px,pz,ch) in enumerate([(101,102,-8.13,-3.04,'A'),(201,202,-8.13,3.04,'S'),(302,303,2.88,-1.32,'D')]):
    x,z=nodes[node]
    tx,tz=nodes[next_node]
    th=math.atan2(tz-z,tx-x)
    body((1.1,.07,.155),(x+.46*math.cos(th),.417,z+.46*math.sin(th)),yellow,400+i,th)
    body(.16,(x,.454,z),yellow)
    body((.94,.16,.96),(px,.13,pz),navy)
    body((.797,.16,.81),(px,.23,pz),yellow)
    label(ch,px,.60,pz,.48)
# A red/green lamp at the stop line.
body((.51,.18,.51),(1.6,.19,1.042),navy)
body(.175,(1.6,.35,1.042),(.95,.025,.02),406)
body(.175,(1.6,-2,1.042),(.04,1,.28),407)
note('Locomotives with cab windows, smokestacks, lamps and white roof bands')
for num,s,c in [(500,-1,gold),(520,1,blue)]:
    x,z=-9.8,s*1.72
    for i,(size,dx,y,dz,col) in enumerate([
        ((1.69,.2,.827),0,.498,0,shadow),
        ((1.59,.25,.784),0,.675,0,c),
        ((.598,.45,.745),-.429,.879,0,navy),
        ((.698,.136,.845),-.445,1.132,0,c),
        ((.746,.318,.57),.22,.904,0,c),
        ((.118,.301,.71),.698,.893,0,cream),
        ((.277,.383,.276),.34,1.151,0,shadow),
        ((.345,.096,.338),.34,1.353,0,navy),
        (.095,.34,1.409,0,(.331,.38,.38)),
        ((.116,.065,.75),-.67,1.197,0,white),
        (.103,.806,.822,0,yellow),
        ((.403,.093,.119),-.041,.989,-.301,cream),
        ((.403,.093,.119),-.041,.989,.301,cream)
    ]):
        body(size,(x+dx,y,z+dz),col,num+i,rough=.35)
note('Pine groves, drift rocks and riverbanks')
def tree(x,z,r):
    body((r*.46,r*.79,r*.46),(x,r*.4,z),timber)
    body((r*1.47,r*.76,r*1.47),(x,r*.88,z),pine,angle=.66)
    body((r*1.05,r*.8,r*1.05),(x,r*1.43,z),jade,angle=.66)
    body((r*.56,r*.48,r*.56),(x,r*1.98,z),(.23,.53,.21),angle=.66)
for x,z,r in [
    (-10.43,-3.68,.64),(-9.55,-4.04,.482),(-9.77,-3.18,.34),
    (-10.32,3.64,.52),(-9.71,4.13,.37),(-8.92,4.23,.51),
    (-2.43,-3.93,.75),(-3.37,-3.45,.45),(-1.79,-3.03,.46),
    (-2.11,3.7,.76),(-2.92,3.21,.43),(-1.73,2.73,.42),
    (3.01,-4.47,.66),(3.98,-3.92,.48),(2.54,-3.58,.35),
    (3.29,3.39,.66),(4.34,4.12,.51),(2.56,4.22,.35),
    (6.14,0,.43),(6.78,.41,.38),(10.1,.26,.56),(9.4,-.33,.4)
]:tree(x,z,r)
for x,z in [(-1.41,-2.16),(-1.42,-2.5),(-1.25,3.74),(2.17,-2.62),(2.39,-2.93),(2.32,2.55),(2.5,2.62),(-9.99,0),(-9.57,.14),(-3.42,-4.86),(-3.16,-4.51)]:
    body(random.uniform(.13,.22),(x,.077,z),random.choice([(.38,.46,.39),(.55,.61,.515)]))
out.append('world.complete')
(g/'game.world').write_text('\n'.join(out)+'\n')
# Small original bell, whistle, lever and impact sounds.
def play(name,seq):
    rate=22050
    pcm=[0.0]*int((max(t+d for t,d,f,a,f2 in seq)+.012)*rate)
    for t,d,f,a,f2 in seq:
        for i in range(int(d*rate)):
            s=i/rate
            tone=math.sin(2*math.pi*(f*s+(f2-f)*s*s/(2*d))) if f else random.uniform(-1,1)
            pcm[int(t*rate)+i]+=min(1,s*.6*rate/60)*((1-s/d)**1.68)*a*tone
    with wave.open(str(g/(name+'.wav')),'wb') as audio:
        audio.setparams((1,2,rate,0,'NONE',''))
        audio.writeframes(b''.join(struct.pack('<h',int(27000*max(-1,min(1,s)))) for s in pcm))
play('points',[(0,.08,0,.5,0),(.04,.11,620,.31,270)])
play('whistle',[(0,.46,586,.19,692),(0,.43,780,.14,886),(.19,.42,645,.12,699)])
play('dings',[(0,.35,880,.33,880),(.145,.435,1174,.26,1174)])
play('crash',[(0,.61,0,.62,0),(0,.56,186,.54,51),(.04,.425,283,.31,40)])
play('arrival',[(i*.099,.425,f,.285,f) for i,f in enumerate([523,659,784,1047])])
play('wrong',[(i*.16,.37,f,.31,f*.75) for i,f in enumerate([370,294,220])])
