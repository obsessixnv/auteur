from pathlib import Path
import math
w=[]
def line(s=''):
    w.append(s)

line('''# Star Choir   |   Moonlit brass and enamel
1.view 12
1.position 0 0 85.62928
1.target 0 0 0
world.gravity 0 0 0

value.round 1
value.misses 0
value.step 0
value.length 2
value.phase 0
value.timer 0
value.pulse 0
value.lit 0
value.pattern 0
value.beat 48
value.hold 31
value.entry 24
value.feedback 64
value.nrounds 5
value.limit 2
sound.ruby ruby.wav
sound.amber amber.wav
sound.jade jade.wav
sound.iris iris.wav
sound.clear clear.wav
sound.miss miss.wav
sound.finale finale.wav
''')
ink='0.026 0.047 0.095'
night='0.048 0.099 0.16'
blue='0.085 0.186 0.27'
gold='0.85 0.50 0.17'
brass='0.39 0.206 0.085'
ivory='1 0.88 0.55'
black='0.002 0.003 0.005'
aqua='0.38 1 0.88'
rose='1 0.32 0.3'
def fmt(*args):return ' '.join(f'{v:.7g}' for v in args)
def body(i,form,pos,c,rough=.72,rot=0):
    line(f'{i}.body static\n{i}.shape {form}\n{i}.position {fmt(*pos)}\n{i}.colour {c}\n{i}.roughness {rough}')
    if rot:line(f'{i}.rotation 0 0 {fmt(math.sin(rot/2),math.cos(rot/2))}')
def box(i,x,y,z,width,height,depth,c,rot=0,rough=.72):
    body(i,'box '+fmt(width,height,depth),(x,y,z),c,rough,rot)
def ball(i,x,y,z,r,c,rough=.48):
    body(i,'ball '+fmt(r),(x,y,z),c,rough)
def label(i,x,y,z,h,s):
    line(f'{i}.label {s}\n{i}.position {fmt(x,y,z)}\n{i}.size {h}')
def diamond(i,x,y,z,size,c):
    box(i,x,y,z,size,size,.05,c,math.pi/4)
line('# The cabinet')
box(10,0,0,-1.7,36,22,1,ink)
box(11,0,0,-1,31.2,17,.42,brass)
box(12,0,0,-.75,31,16.8,.26,night)
box(13,0,0,-.61,30.42,16.22,.08,gold)
box(14,0,0,-.52,30.28,16.08,.14,ink)
for j,(x,y) in enumerate([(x,y)for x in [-14.95,14.95] for y in [-7.85,7.85]]):
    diamond(15+j,x,y,-.4,.48,gold)
line('# Counters and marque')
box(20,0,6.35,-.3,27.7,1.9,.45,gold)
box(21,0,6.35,-.02,27.4,1.66,.25,ivory)
label(22,0,6.32,.2,.96,'STAR CHOIR')
label(23,-9.6,6.32,.2,.64,'ROUND {round}/{nrounds}')
label(24,9.6,6.32,.2,.64,'MISS {misses}/{limit}')
for j,x in enumerate([-5.27,5.27]):
    diamond(25+j,x,6.3,.16,.58,brass)
    diamond(27+j,x,6.3,.235,.31,ink)
line('# Four stones and their settings')
for j,(x,key,col,highlight) in enumerate(zip([-9.9,-3.3,3.3,9.9],"ASDF",['0.805 0.052 0.16','0.98 0.417 0.04','0.022 0.57 0.435','0.195 0.267 0.935'],['1 .54 .55','1 .83 .2','.22 1 .8','.51 .71 1'])):
    k=100+10*j
    box(k,x,.95,-.2,4.27,4.27,.28,brass,math.pi/4)
    box(k+1,x,.95,.02,4.1,4.1,.2,gold,math.pi/4)
    box(k+2,x,.95,.13,3.94,3.94,.15,blue,math.pi/4)
    ball(k+3,x,.95,-.02,2.4,brass)
    ball(k+4,x,.95,.26,2.32,gold)
    ball(k+5,x,.95,.59,2.23,black)
    ball(k+6,x,.95,.91,2.09,col,.22)
    ball(k+7,x*.987,30,1.55,2.42,highlight,.32)
    # A lit surround and a four point white star
    box(300+j,x,30,.4,4.50,4.50,.23,highlight,math.pi/4)
    for a in range(2):
        box(310+10*a+j,x*.957,30,4.02,.19,2.82-a*.65,.10,'1 1 1',a*math.pi/2)
    diamond(330+j,x*.957,30,4.14,.94,'1 1 .95')
    # Engraved key
    box(340+j,x*.97,-2.5,2.72,2.55,1.48,.15,brass)
    for a in [-1,1]:
        diamond(350+10*(a+1)+j,x*.97+a*1.76,-2.5,2.73,.19,gold)
    box(k+8,x*.97,-2.5,2.88,2.39,1.28,.16,ivory)
    label(k+9,x*.97,-2.5,3.03,.82,key)
line('# Constellation')
for j in range(6):
    x=1.38*(j-2.5)
    diamond(201+j,x,-4.55,.02,.60,blue)
    diamond(211+j,x,-4.55 if j<2 else 30,.17,.55,ivory)
    diamond(221+j,x,30,.29,.59,aqua)
for j,x in enumerate([-9.25,9.25]):
    box(231+j,x,-4.55,-.2,8.35,.06,.12,brass)
line('# Shuttered status lamps')
for j,(x,s,col) in enumerate(zip([-10.2,-3.4,3.4,10.2],['WATCH','REPEAT','CLEAR!','MISS!'],[ivory,aqua,aqua,rose])):
    box(400+j,.962*x,-6.18,3.21,5.86,1.47,.22,col)
    label(410+j,.962*x,-6.18,3.4,.70,s)
    box(420+j,.962*x,-6.18,3.5,5.95,1.54,.11,night)
    box(430+j,.962*x,-6.18,3.6,1.7,.08,.08,blue)
line('# Constellation inlay')
for j,x in enumerate([-13.79,-6.6,0,6.6,13.79]):
    box(500+j,x,.95,-.2,.068,.88,.13,brass)
    diamond(510+j,x,.95,-.07,.27,gold)
    for k in (-1,1):
        diamond(520+j+10*(k+1),x,.95+k*.76,-.07,.12,brass)
line('world.complete')
Path('game.world').write_text('\n'.join(w)+'\n')
