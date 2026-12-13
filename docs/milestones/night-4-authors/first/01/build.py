"""Draw the switchback cave and its sprites from static, movable primitives."""
import math
import random
from pathlib import Path
lines=[]
def emit(s): lines.append(s)
def number(x): return f"{x:.7g}"
def xyz(*coords):return " ".join(map(number,coords))
def rgb(hexcode):return xyz(*[int(hexcode[k:k+2],16)/255 for k in (0,2,4)])
def shape(i,kind,x,y,z,c,angle=0):
    emit(f"{i}.body static\n{i}.shape {kind}\n{i}.position {xyz(x,y,z)}\n{i}.colour {rgb(c)}")
    if angle:
        a=math.radians(angle)/2
        emit(f"{i}.rotation 0 0 {xyz(math.sin(a),math.cos(a))}")
def rect(i,x,y,z,sx,sy,c,a=0,d=.04):shape(i,'box '+xyz(sx,sy,d),x,y,z,c,a)
def diamond(i,x,y,z,r,c):rect(i,x,y,z,r*math.sqrt(2),r*math.sqrt(2),c,45)
def ball(i,x,y,z,r,c):shape(i,'ball '+number(r),x,y,z,c)
def label(i,x,y,z,h,s):
    emit(f"{i}.label {s}\n{i}.position {xyz(x,y,z)}\n{i}.size {h}")
def section(s):emit("\n# "+s)
emit("""# Wicklight
world.gravity 0 0 0
1.view 10
1.position 0 0 77.15
1.target 0 0 0

value.flies 0
value.seconds 15
value.burn 900
value.elapsed 0
value.vx 0
value.vy 0
value.speed 5.3
value.wind 1.95
value.period 210
value.response 0.145
value.reach 0.88
value.bob 0.32
value.end_pan 1.65
value.impact 0""")
section("Cool blue limestone in the distance")
rect(10,0,0,-1.55,27,17,"24638a")
rect(11,0,0,-1.48,27,5.9,"28779b")
rect(12,0,0,-1.41,27,3.8,"3085a1")
rect(13,0,0,-1.34,27,1.9,"3891a9")
rng=random.Random(67)
for k in range(24):
    top=1 if k%2 else -1
    x=(k//2)*2.25-12+rng.uniform(-.45,.45)
    y=rng.uniform(1.7,4.9)
    diamond(20+k,x,top*(y+3),-1.22+k*.002,3,"22567e" if top==1 else "25628a")
for k in range(22):
    x=rng.uniform(-11.2,11.2)
    y=rng.uniform(-3.9,3.9)
    r=rng.uniform(.028,.062)
    diamond(50+k,x,y,-.92,r,"75cbd0")
section("Solid rock. IDs 100-115 are the inner boundaries.")
for i,d in enumerate([
    (-6.6,-5.75,6.1), (6.6,-5.75,6.1), (0,5.75,6.1),
    (-10.9,5.5,3.8), (-4.2,6.5,3.0),(4.5,6.65,3.0),
    (10.6,5.35,3.7), (0.25,-6.45,3.0),
    (-10.8,-5.35,3.8),(10.8,-5.35,3.8),
    (-12.7,0,1.85),(12.7,0,1.85)
]):
    x,y,r=d
    z=-.43+.037*i
    diamond(100+i,x,y,z,r,"96e1d6")
    diamond(120+i,x,y,z+.055,r-.12,"356a90")
    diamond(140+i,x,y,z+.102,r-.44,"202f58")
    diamond(160+i,x,y,z+.149,r-.68,"111d3e")
rect(112,0,-5.35,.105,25,1.1,"101a34")
rect(113,0,5.35,.105,25,1.1,"101a34")
# two outer edges
for side in [-1,1]:
    rect(114+(side==1),side*12.3,0,.105,1.2,15,"101a34")
section("Dark fissures and a few violet crystal seams")
for k,(x,y,r) in enumerate([(-6.6,-5.75,6.1),(6.6,-5.75,6.1),(0,5.75,6.1)]):
    s=1 if y>0 else -1
    for j,(dx,dy,size,color) in enumerate([
        (.36,1.95,.49,"344574"),(-.32,2.52,.23,"456197"),(-.6,2.83,.1,"87adc7"),
        (1.3,3.49,.18,"4e6596"),(1.04,3.8,.09,"789ac4"),(-.8,4.42,1.03,"1a284a"),
        (-1.68,3.63,.32,"303f71"),(-1.97,4.06,.15,"5871a5"),
    ]):
        diamond(200+10*k+j,x+s*dx,s*(dy-.35),.20+j*.006,size,color)
section("Flying lantern. The round central body sets the rock collision radius.")
lx,ly=-9.73,0
ball(300,lx,ly,.13,.465,"ff8711")
for i,(dx,dy,z,sx,sy,c,a) in enumerate([
    (0,.61,.22,.33,.33,'ffbd45',45),(0,.61,.27,.19,.19,'245271',45),
    (0,.42,.36,.83,.15,'572540',0),(0,.48,.41,.62,.12,'ffc244',0),
    (0,-.43,.36,.86,.17,'592539',0),(0,-.5,.4,.67,.085,'ffbd45',0),
    (-.418,0,.43,.075,.8,'75323b',0),(.418,0,.43,.075,.8,'75323b',0),
    (0,-.02,.61,.48,.55,'ffca32',0),
    (0,-.045,.675,.3,.3,'ffff9d',45),
    (0,.09,.69,.15,.15,'fffed6',45),
    (0,-.34,.73,.68,.06,'ffde72',0)
],1):
    rect(300+i,lx+dx,ly+dy,z,sx,sy,c,a)
section("Three little winged lights")
for j,(x,y) in enumerate([(-6.6,2.32),(0,-2.33),(6.6,2.32)]):
    i=400+j*10
    ball(i,x,y,.3,.268,"b3f338")
    rect(i+1,x-.255,y+.206,.13,.46,.205,"cefffb",32)
    rect(i+2,x+.255,y+.206,.13,.46,.205,"cefffb",-32)
    rect(i+3,x-.23,y+.013,.16,.34,.126,"68e0ea",-19)
    rect(i+4,x+.23,y+.013,.16,.34,.126,"68e0ea",19)
    ball(i+5,x,y+.193,.475,.128,"24335a")
    diamond(i+6,x,y-.048,.584,.145,"fffcc0")
    diamond(i+7,x,y-.45,.21,.066,"d9fa88")
    diamond(i+8,x,y-.673,.21,.041,"d9fa88")
section("Drifting blue sparks show the vertical draft")
for i,(x,y) in enumerate([(-9,1),(-8.5,.3),(-4,-.6),(-3.75,-.12),(-2.73,-1.1),
                           (2.53,-.42),(3.25,.25),(3.45,.71),(8.64,.77),(9.05,.17)]):
    rect(500+i,x,y,-.72,.058,.29 if i%2 else .2,'75d1d9')
section("Brass trim and parchment signs")
for sign in [1,-1]:
    base=600+(20 if sign<0 else 0)
    rect(base,0,sign*6.37,1.0,26,2.1,'ffca68')
    rect(base+1,0,sign*6.47,1.08,26,2.07,'fff2cf')
    rect(base+2,0,sign*7.61,1.1,26,1.45,'93fbc8' if sign==1 else 'ff996b')
    rect(base+3,0,sign*6.84,1.14,26,.17,'1e2947')
label(6010,-8.32,5.98,1.2,.51,"WICKLIGHT")
label(6011,-1.88,5.98,1.2,.409,"FLIES {flies}/3")
label(6012,4.21,5.98,1.2,.409,"FLAME {seconds}S")
label(6013,-2.05,-5.98,1.2,.366,"WASD / ARROWS TO FLY   CATCH 3 FIREFLIES   AVOID ROCK")
label(6016,8.52,-5.98,1.2,.366,"GUST")
rect(670,10.08,-5.98,1.24,.104,.68,"245271")
rect(671,9.97,-5.76,1.25,.36,.11,"245271",45)
rect(672,10.19,-5.76,1.25,.36,.11,"245271",-45)
for k in range(3):
    rect(673+k,10.53+.18*k,-5.98,1.24,.115,.22+.15*k,"24959b")
label(6014,0,7.53,1.2,.475,"ALL THREE HOME!   +   LIGHT RESTORED")
label(6015,0,-7.53,1.2,.475,"FLAME OUT   +   {flies} OF 3 RESCUED")
rect(630,9.21,5.98,1.16,4.16,.41,"7c4850")
for k in range(15):
    rect(640+k,7.39+.26*k,5.98,1.21,.222,.265,'ffb220' if k>=4 else 'ff6232')
for k,x in enumerate([-5.25,1.02]):
    diamond(660+k,x,5.98,1.24,.114,'a15631')
emit("world.complete")
Path("game/game.world").write_text("\n".join(lines)+"\n")
