"""Build the toy railway from track nodes and measured rolling stock."""
import math
from pathlib import Path
lines = []
game = Path('game')
def emit(s):
    lines.append(s)
def nums(*values):
    return ' '.join(f'{v:.7g}' for v in values)
def color(hexcode):
    return nums(*(int(hexcode[i:i+2],16)/255 for i in [0,2,4]))
nextid=1000
def body(form, x,y,z,c,angle=0, ident=None):
    global nextid
    if ident==None:
        ident=nextid
        nextid+=1
    emit(f"{ident}.body static\n{ident}.shape {form}\n{ident}.position {nums(x,y,z)}")
    if angle!=0:
        emit(f"{ident}.rotation 0 {nums(-math.sin(angle/2))} 0 {nums(math.cos(angle/2))}")
    emit(f"{ident}.colour {color(c)}")
    return ident
def box(x,y,z,l,h,w,c,angle=0,ident=None):
    return body("box "+nums(l,h,w),x,y,z,c,angle,ident)
def ball(x,y,z,r,c):
    return body("ball "+nums(r),x,y,z,c)
def label(n,t,x,y,z,size):
    emit(f"{n}.label {t}\n{n}.position {nums(x,y,z)}\n{n}.size {size}")
emit("""# RIDGE LINE
world.gravity 0 0 0
1.view 20
1.position 0 49 19
1.target 0 0 0
value.running 0
value.travel 0
value.speed 3
value.ridge 0
value.red_route 0
value.blue_route 0
value.exit_blue 0
value.entered 0
value.delivered 0
value.miss 0
value.crash 0""")
red='f44022'
blue='1473f0'
dark='1b3042'
cream='fff7de'
gold='ffbf10'
silver='dce6e6'
emit('# Green banks and a narrow river')
box(0,-0.65,0,45,0.2,28,'3ba8c0')
box(-10.8,-0.32,0,20,0.64,28,'9ec87e')
box(12.1,-0.32,0,19.5,0.64,28,'9ec87e')
for side in [-1,1]:
    x=0.775+1.6*side
    box(x,-0.30,0,0.44,0.2,20,'d8ca97')
for x,z,s in [(-0.15,-3,1),(.85,-2,0.6),(1.6,-4.8,1.8),(.65,-6,1),(-.25,4,1.5),(.7,3,.6),(1.5,5.2,1.6),(1.3,1.7,.45)]:
    box(x,-0.53,z,.067,.017,s,'9fe6d9')
emit('# Hardwood viaduct')
for x in [-.94,2.50]:
    box(x,-.1,0,.7,.41,2.08,'727976')
box(.78,.05,0,3.8,.12,1.86,'865a42')
for z in [-.92,.92]:
    box(.78,.24,z,3.8,.36,.15,'663e32')
    for x in [-.98,-.10,.78,1.66,2.54]:
        box(x,.31,z,.20,.55,.20,'a86b40')
emit('# Stops and route markers. The rules read the centre of each numbered tie.')
nodes={
  20:(-12.65,-1.7),21:(-9,-1.7),22:(-5,-1.7),23:(-7.7,-5.2),24:(-4.5,-5.2),
  25:(-12.65,1.7),26:(-5,1.7),27:(-2,0),28:(4,0),
  29:(7,-2.8),30:(7,2.8),31:(12.25,-2.8),32:(12.25,2.8)}
for k,(x,z) in nodes.items():
    box(x,0.184,z,.23,.076,1.14,'775841',ident=k)
def rail(a,b,j):
    x,z=nodes[a]
    x2,z2=nodes[b]
    dx,dz=x2-x,z2-z
    d=math.hypot(dx,dz)
    yaw=math.atan2(dz,dx)
    y=.138+.001*j
    box(x+dx/2,y,z+dz/2,d+.13,.088,1.17,'526065',yaw)
    n=round(d/.63)
    for i in range(n):
        t=(i+.45)/n
        box(x+t*dx,y+.069,z+t*dz,.218,.055,1.03,'957359',yaw)
    for u in [-.357,.357]:
        box(x+dx/2-u*dz/d,y+.113,z+dz/2+u*dx/d,d+.26,.068,.084,silver,yaw)
for j,(a,b) in enumerate([(20,21),(21,22),(22,27),(21,23),(23,24),(24,27),(25,26),(26,27),
                            (27,28),(28,29),(28,30),(29,31),(30,32)]):
    rail(a,b,j)
emit('# Gold moving blades')
for k,a,b in [(40,21,22),(41,28,30)]:
    x,z=nodes[a]
    x2,z2=nodes[b]
    a=math.atan2(z2-z,x2-x)
    length=1.89
    box(x+length/2*math.cos(a),.345,z+length/2*math.sin(a),length,.084,.425,gold,a,k)
    box(x,.349,z,.46,.085,.46,'ffe283',a)
emit('# Station platforms, canopies and buffers')
for direction,c,n,caption in [(-1,blue,50,"BLUE"),(1,red,51,"RED")]:
    z=direction*2.8
    box(11.45,.07,z,5.25,.078,1.89,c)
    box(11.45,.248,z+direction*1.35,5.25,.45,1.37,c)
    box(11.45,.485,z+direction*1.35,4.90,.046,1.03,cream)
    label(n,caption,11.45,.79,z+direction*1.35+.117,.53)
    box(13.78,.52,z,.27,.68,1.61,dark)
    for p in [-.5,0,.5]:
        box(13.78,.87,z+p,.28,.05,.255,gold)
    for x in [9.44,10,10.56,11.12,11.68,12.24,12.8,13.36]:
        box(x,.494,z+direction*.75,.34,.05,.094,cream)
emit('# Locomotives with cab windows, longitudinal stripe and twin lamps')
def train(k,start,c):
    x,z=nodes[start]
    pieces=[
      (0,.466,0,2.36,.265,1.14,dark),
      (0,.796,0,2.32,.497,1.23,c),
      (-.21,1.136,0,1.62,.24,1.105,'16324b'),
      (-.29,1.292,0,1.57,.14,1.14,c),
      (-.55,1.381,0,.66,.07,.63,cream),
      (.449,1.234,0,.301,.083,.977,'83d0ec'),
      (.832,1.052,0,.395,.034,1.19,c),
      (.987,1.076,-.407,.236,.043,.267,'fff593'),
      (.987,1.076,.407,.236,.043,.267,'fff593'),
      (-1.10,1.051,0,.104,.085,1.19,cream),
      (-.15,.783,0,1.95,.11,1.246,cream)]
    for i,(dx,y,dz,l,h,w,paint) in enumerate(pieces):
        box(x+dx,y,z+dz,l,h,w,paint,0,k+i)
train(100,20,red)
train(120,25,blue)
emit('# Small spinneys on the ridge')
def pine(x,z,s):
    box(x,.29*s,z,.17*s,.59*s,.17*s,'73482e')
    ball(x,.75*s,z,.475*s,'1e674e')
    ball(x,1.12*s,z,.365*s,'34885b')
    ball(x,1.49*s,z,.239*s,'60a55d')
for x,z,s in [(-12,-4.3,1.22),(-13.1,-4,.79),(-11.25,-5.1,.71),(-6.48,-3.18,1.09),
              (-5.58,-3.24,.75),(-3.8,4.8,1.27),(-4.77,4.41,.84),(-3.18,3.69,.75),
              (4.42,-4.6,1.16),(3.52,-4.04,.74),(6.09,4.79,.94),(7.15,4.84,1.16),
              (-12.81,4.85,.94),(-11.97,4.52,.68)]:
    pine(x,z,s)
for x,z,r in [(-1.51,-4.54,.384),(-1.36,-5,.23),(3.32,4,.34),(-1.34,2.8,.47),(-1.63,3.29,.21),(6.21,3.85,.19),(-6,4,.23)]:
    ball(x,.04,z,r,'8c9482')
emit('# Clearings for the signal keys and the timetable')
for k,text,x,z in [(60,'A',-9,-.35),(61,'D',4,1.97)]:
    box(x,.08,z,1.13,.14,1.11,cream)
    label(k,text,x,.49,z+.126,.645)
box(0,.15,-7.58,30.7,.25,1.62,cream)
box(-14.76,.29,-7.51,.34,.06,1.15,red)
box(-14.35,.29,-7.51,.34,.06,1.15,blue)
label(62,'RIDGE LINE',-10.52,.70,-7.35,.654)
label(63,'MATCH THE TRAINS TO THEIR PLATFORMS',1,.70,-7.35,.455)
label(64,'IN  {delivered}/2',12.22,.70,-7.35,.538)
emit("world.complete")
(game/'game.world').write_text('\n'.join(lines)+'\n')
