from pathlib import Path
from math import *
import struct,wave,random
G=Path('game')
out=['# BELL TOWER   /   a three-bell tabletop','world.gravity 0 0 0']
def n(x):return ('%.8f'%x).rstrip('0').rstrip('.') if isinstance(x,float) else str(x)
def line(id,field,*vals):out.append(str(id)+'.'+field+' '+' '.join(map(n,vals)))
for k,v in dict(bells=0,balls=3,drains=0,stage=0,arc=0,vx=0,vy=0,left=0,right=0,lit_left=0,lit_high=0,lit_right=0,flash=0,rest=-.389,lift=.515,gravity=7.8,launch_speed=10.6,exit_speed=6.3,turn_radius=1.2,turn_y=2.4,drain_y=-4.12).items():line('value',k,v)
line(9000,'view',360*atan(4.5/60)/pi);line(9000,'position',.44,0,60);line(9000,'target',.44,0,0)
ink='0.012 0.02 0.068';blue='0.025 0.074 0.165';teal='0.032 0.20 0.25';turq='0.08 0.54 0.58';brass='0.88 0.415 0.104';gold='1 0.754 0.26';ivory='1 0.92 0.71';warm='1 0.78 0.42';bright='0.12 1 0.56';mint='0.32 0.92 0.89';rose='1 0.102 0.14';ruby='0.48 0.02 0.06';silver='0.94 0.992 1'
ids=set()
auto=1000
def obj(x,y,z,shape,c,i=None,ang=0,model='',rough=.6):
    global auto
    if i is None:i=auto;auto+=1
    assert i not in ids,i
    ids.add(i)
    line(i,'body','static'); line(i,'shape',shape);line(i,'position',x,y,z)
    if ang:line(i,'rotation',0,0,sin(ang/2),cos(ang/2))
    if model:line(i,'model','models/'+model+'.gltf')
    line(i,'colour',c);line(i,'roughness',rough)
    return i
def box(x,y,z,w,h,d,c,**kw):return obj(x,y,z,'box '+' '.join(n(q) for q in (w,h,d)),c,**kw)
def bead(x,y,z,r,c,**kw):return obj(x,y,z,'ball '+n(r),c,**kw)
def bar(x1,y1,x2,y2,z,w,d,c,**kw):
    return box((x1+x2)/2,(y1+y2)/2,z,hypot(x2-x1,y2-y1),w,d,c,ang=atan2(y2-y1,x2-x1),**kw)
li=8000
def label(x,y,s,h,z=.49):
    global li
    line(li,'label',s);line(li,'position',x,y,z);line(li,'size',h);li+=1
def gem(x,y,z,sz,c):box(x,y,z,sz,sz,.017,c,ang=pi/4)
def burst(x,y,sz,c,z=-.032):
    for k in range(4):box(x,y,z+k*.004,sz*(1 if k%2==0 else .58),sz*(.085 if k%2==0 else .061),.018,c,ang=k*pi/4)
    gem(x,y,z+.024,.21*sz,c)
# The outer case and the annular brass trim
box(.44,0,-1.03,18,11,.3,ink)
for side in [-1,1]:
    box(.44+side*7.82,0,-.8,.046,10,.05,brass)
    for yy in (-4.2,4.2):
        box(.44+side*6,yy,-.77,3.55,.04,.06,teal)
        gem(.44+side*7.82,yy,-.73,.14,gold)
box(.44,0,-.437,8.48,8.69,.55,brass)
box(.44,0,-.2,8.332,8.54,.165,ink)
box(.44,0,-.16,8.2,8.41,.148,teal)
box(0,0,-.132,7.12,8.08,.12,blue)
box(4.05,0,-.118,.858,8.05,.14,ink)
for i,x in [(20,-3.56),(21,3.56),(22,4.56)]:
    y=0 if i==20 else (-.74 if i==21 else -.72)
    h=8.13 if i==20 else (6.59 if i==21 else 6.64)
    box(x,y,.012,.16,h,.157,brass,i=i)
    box(x,y,.095,.044,h,.027,gold)
box(-.292,4.05,.008,6.69,.16,.15,brass,i=23)
box(-.292,4.055,.091,6.69,.04,.025,gold)
for j in range(10):
    a=j*pi/20;b=(j+1)*pi/20
    bar(2.88+1.68*cos(a),2.4+1.68*sin(a),2.88+1.68*cos(b),2.4+1.68*sin(b),.016+.0003*j,.128,.131,brass)
    a=(a+b)/2
    bead(2.88+1.68*cos(a),2.4+1.68*sin(a),.086,.041,gold)
for j in range(4):box(3.56,2.685+j*.254,-.014,.047,.115,.027,teal)
for j in range(7):
    a=j*pi/14;b=(j+1)*pi/14
    bar(2.88+.69*cos(a),2.4+.69*sin(a),2.88+.69*cos(b),2.4+.69*sin(b),.017+.00035*j,.073,.105,turq)
# A spring, launch lane and guide arrows
for j in range(6):
    a=-3.90+.103*j
    bar(3.90,a,4.26,a+.079,.052,.044,.04,ivory)
box(4.08,-3.235,.065,.647,.15,.197,rose,i=25)
box(4.08,-3.191,.185,.53,.037,.018,warm)
for j in range(3):
    a=-1.52+j*1.17
    for s in (-1,1):bar(4.08+.188*s,a-.192,4.08,a,-.011+s*.001,.079,.03,brass)
for s in (-1,1):
    for j in range(4):gem(s*3.18,2.95-j*1.16,-.043,.089,turq)
    bar(s*.72,2.86,s*2.48,1.71,-.049,.029,.017,teal)
    bar(s*.60,1.96,s*1.15,1.60,-.046,.029,.017,teal)
    bar(s*2.48,.5,s*.51,-.85,-.046,.033,.02,teal)
    bar(s*2.65,.32,s*.66,-1.04,-.043,.029,.017,teal)
    burst(s*2.2,3.0,.48,brass)
    burst(s*2.67,-.64,.42,turq)
    gem(s*.91,.72,-.03,.115,brass)
    gem(s*1.38,3.44,-.03,.105,turq)
    for j in range(3):gem(s*(1.71+.39*j),-3.68,-.03,.105,brass)
    # Downward chevrons at the open drain
    for y in (-3.81,-3.52):bar(s*.268,y+.16,0,y,-.021+.003*s,.074,.019,rose)
    for j in range(2):
        bar(s*(2.33+.18*j),-2.85,s*(3.28+.02*j),-2.17-.23*j,-.024,.047,.03,turq)
burst(0,.224,1.13,teal)
gem(0,.224,.002,.171,brass)
# Pivot caps, passive guides and moving bats
for i,s in enumerate((1,-1)):
    x=-s*2.21;y=-2.46
    bar(x,y,x-s*1.35,y+.93,.033,.26,.167,turq,i=30+i)
    bar(x,y,x-s*1.35,y+.93,.14,.08,.04,mint)
    a=-.389;d=s*cos(a)*1.87;e=sin(a)*1.87
    k=40+i*10
    bar(x,y,x+d,y+e,.14,.26,.19,rose,i=k)
    bar(x,y,x+d,y+e,.245,.075,.026,warm,i=k+1)
    bead(x+d,y+e,.143,.13,rose,i=k+2)
    bead(x,y,.225,.168,brass,model='button',i=k+3)
    bead(x,y,.256,.087,ivory,rough=.3)
    box(x,-3.23,.113,.52,.5,.093,ivory)
    label(x,-3.23,'AD'[i],.325,.226)
# Brass bells on a recessed dial. Each trigger ring has a separate bright overlay.
for j,(x,y) in enumerate([(-1.95,1.18),(0,2.5),(1.95,1.18)]):
    k=100+j*10
    bead(x,y,0,.553,teal,model='glow',i=k+1)
    bead(x,y,.108,.5,brass,model='rim',i=k,rough=.27)
    bead(x,y,.196,.437,ink,model='dial',i=k+2)
    bead(x,y,.369,.305,gold,model='bell',i=k+3,rough=.24)
    bead(x,y-.221,.39,.092,warm,i=k+4)
    bead(x+30,y,.067,.553,bright,model='glow',i=k+5)
    for t in range(8):
        a=t*pi/4
        bar(x+.629*cos(a),y+.629*sin(a),x+.748*cos(a),y+.748*sin(a),-.023,.036,.027,brass)
    for t in [-1,1]:bead(x+t*.367,y,.236,.029,ivory)
# Single reflective ball, with a bright glint on top
bead(4.08,-2.95,.32,.185,silver,i=10,rough=.14)
bead(4.03,-2.883,.47,.046,ivory,i=11)
# Tall ivory placards, backed away from the table's shadow.
lx=-5.665;rx=6.54
for x in (lx,rx):
    box(x,0,.077,3.17,7.47,.263,brass)
    box(x,0,.21,3.035,7.34,.126,ink)
    box(x,0,.317,2.90,7.2,.118,ivory)
    for s in (-1,1):
        for t in (-1,1):bead(x+1.305*s,t*3.44,.401,.049,brass)
    for y in (1.36,-1.00):
        for s in (-1,1):bar(x+.156*s,y,x+1.24*s,y,.392,.035,.017,brass)
        gem(x,y,.4,.136,brass)
label(lx,2.945,'BELL',.598)
label(lx,2.104,'TOWER',.518)
label(lx,.848,'RING ALL 3',.296)
for j in range(3):
    x=lx+.709*(j-1)
    bead(x,.222,.45,.168,ink,model='button')
    bead(x+30,.222,.529,.134,bright,i=200+j)
label(lx,-.529,'RUNG {bells}/3',.34)
label(lx,-1.61,'BALLS {balls}',.39)
for j in range(3):bead(lx+.666*(j-1),-2.30,.46,.159,silver,i=210+j,rough=.19)
label(lx,-2.91,'3RD DRAIN',.294)
label(lx,-3.319,'ENDS GAME',.256)
label(rx,2.916,'SPACE',.45)
label(rx,2.063,'LAUNCH',.379)
label(rx,.777,'A   D',.472)
label(rx,.151,'LEFT RIGHT',.281)
label(rx,-.505,'FLIPPERS',.34)
label(rx,-1.64,'TIP SHOT',.34)
label(rx,-2.23,'CROSSES',.35)
label(rx,-2.76,'TABLE',.35)
for s in (-1,1):bar(rx+.659*s,-3.254,rx+.107*s,-3.254,.39,.045,.02,brass)
gem(rx,-3.254,.404,.119,rose)
# Distinct clocks, a spring, a clack and descending loss cue
rate=22050
random.seed(123)
def sound(name,duration,fn):
    line('sound',name,name+'.wav')
    frames=bytearray()
    for i in range(round(duration*rate)):
        t=i/rate
        v=fn(t)*min(1,t*900,(duration-t)*130)
        frames+=struct.pack('<h',int(20000*max(-1,min(1,v))))
    with wave.open(str(G/(name+'.wav')),'wb') as wav:
        wav.setparams((1,2,rate,0,'NONE','NONE'))
        wav.writeframes(frames)
def note(t,f):
    return sum(a*sin(t*2*pi*f*m)*exp(-t*b) for m,a,b in [(1,.65,3.4),(2.005,.19,5.3),(2.71,.19,8.6),(4.17,.085,12)])
for i,f in enumerate((784,523.251,659.255)):sound(['treble','low','mid'][i],1.18,lambda t:note(t,f))
sound('launch',.26,lambda t: .63*sin(2*pi*(88*t+985*t*t))*exp(-12*t)+random.uniform(-.26,.26)*exp(-42*t))
sound('click',.084,lambda t: (random.uniform(-.37,.37)+.46*sin(2*pi*207*t))*exp(-50*t))
sound('drop',.38,lambda t:.59*sin(2*pi*(285*t-300*t*t))*exp(-6*t))
sound('victory',1.33,lambda t: sum(.61*note(t-q,f) for q,f in [(.14,784),(.27,1046.5),(.4,1318.51)] if q<t))
sound('over',.75,lambda t: .55*note(t,220)+(.7*note(t-.26,146.83) if t>.26 else 0))
out.append('world.complete')
(G/'game.world').write_text('\n'.join(out)+'\n')
print(len(ids),'bodies')
